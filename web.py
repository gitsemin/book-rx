"""책 처방 모바일 웹. 대화는 Claude API(Sonnet)가 하고, 도구는 tools.py 함수를 서버 안에서 바로 부른다.

실행: PORT=8090 python web.py   (키는 환경변수 ANTHROPIC_API_KEY, 없으면 .env 또는 ~/.claude-api-key)
하루 총액 상한(DAILY_CAP_USD, 기본 10달러)을 넘으면 그날은 새 요청을 받지 않는다.
"""
import asyncio
import datetime
import json
import os
import pathlib
import secrets
import threading
import time

import httpx
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, PlainTextResponse
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.routing import Route

HERE = pathlib.Path(__file__).resolve().parent
_env = HERE / ".env"
if _env.exists():
    for _l in _env.read_text(encoding="utf-8").splitlines():
        _k, _s, _v = _l.partition("=")
        if _s and _k.strip() and not _k.lstrip().startswith("#"):
            os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

import tools as T  # noqa: E402
import gemini_fallback as G  # noqa: E402
import runyour_llm as RY  # noqa: E402

MODEL = os.environ.get("WEB_MODEL", "claude-sonnet-5-5")
DAILY_CAP = float(os.environ.get("DAILY_CAP_USD", "10"))
IP_SESSIONS_PER_DAY = int(os.environ.get("IP_SESSIONS_PER_DAY", "6"))
# 제작자 테스트 IP: 하루 한도(비용·IP별 세션 수)에 넣지 않는다. 쉼표로 이은 글.
EXEMPT_IPS = set(x.strip() for x in os.environ.get("EXEMPT_IPS", "127.0.0.1").split(",") if x.strip())
MAX_TURNS = 40
BLANK = chr(10) * 2  # 빈 줄(문단 구분)
# 보수적으로 잡은 단가(달러/백만 토큰). 실제보다 높게 잡아 상한을 일찍 건다.
P_IN, P_OUT, P_CW, P_CR = 3.0, 15.0, 3.75, 0.30

SYSTEM = (HERE / "web" / "system_prompt.md").read_text(encoding="utf-8")
CARDS = HERE / "cards"
USAGE = pathlib.Path(os.environ.get("USAGE_FILE", str(HERE / "usage.json")))
_lock = threading.Lock()
SESSIONS: dict = {}  # sid -> {"msgs": [...], "t": float, "ip": str, "turns": int}
SESS_FILE = pathlib.Path(os.environ.get("SESS_FILE", str(HERE / "sessions.json")))


def _clean_msgs(msgs: list) -> None:
    """이전 턴 기록을 API가 받아 주는 모양으로 고친다.
    - thinking 블록은 지운다(서명이 대화·지침에 묶여 있어 재시작 뒤에는 거부된다).
    - tool_use 뒤에 tool_result가 바로 이어지지 않는 토막은 그 지점부터 버린다.
    """
    i = 0
    while i < len(msgs):
        m = msgs[i]
        c = m.get("content")
        if m.get("role") == "assistant" and isinstance(c, list):
            c = [b for b in c if b.get("type") not in ("thinking", "redacted_thinking")]
            if not c:
                msgs.pop(i)
                continue
            m["content"] = c
            ids = [b.get("id") for b in c if b.get("type") == "tool_use"]
            if ids:
                nxt = msgs[i + 1] if i + 1 < len(msgs) else None
                got = {b.get("tool_use_id") for b in (nxt.get("content") if nxt and isinstance(nxt.get("content"), list) else []) if b.get("type") == "tool_result"}
                if not nxt or nxt.get("role") != "user" or not set(ids) <= got:
                    del msgs[i:]
                    break
        i += 1
    while msgs and msgs[-1].get("role") == "user" and isinstance(msgs[-1].get("content"), str):
        msgs.pop()  # 답 없이 남은 사용자 말은 다시 보내게 둔다


def _sess_load():
    try:
        d = json.loads(SESS_FILE.read_text(encoding="utf-8"))
        now = time.time()
        for k, v in d.items():
            if now - v.get("t", 0) < 6 * 3600:
                try:
                    _clean_msgs(v.get("msgs", []))
                except Exception:
                    v["msgs"] = []
                SESSIONS[k] = v
    except Exception:
        pass


def _sess_save():
    try:
        tmp = SESS_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(SESSIONS, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, SESS_FILE)
    except Exception:
        pass


_sess_load()


def _key() -> str:
    k = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not k:
        p = pathlib.Path.home() / ".claude-api-key"
        if p.exists():
            k = p.read_text(encoding="utf-8").strip()
    return k


def _today() -> str:
    return (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).strftime("%Y-%m-%d")


def _usage_load() -> dict:
    try:
        return json.loads(USAGE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _usage_add(cost: float = 0.0, sessions: int = 0, ip: str = ""):
    with _lock:
        d = _usage_load()
        day = d.setdefault(_today(), {"cost": 0.0, "calls": 0, "sessions": 0, "ips": {}})
        day["cost"] = round(day["cost"] + cost, 4)
        if cost:
            day["calls"] += 1
        if sessions:
            day["sessions"] += sessions
            day["ips"][ip] = day["ips"].get(ip, 0) + sessions
        keep = sorted(d)[-14:]
        USAGE.write_text(json.dumps({k: d[k] for k in keep}, ensure_ascii=False), encoding="utf-8")
        if cost:
            lvl = int(day["cost"])  # 1달러 넘을 때마다
            if lvl >= 1:
                _notify("cost%d" % lvl, "[책 처방] 오늘 사용료(추정) %.2f달러, 대화 %d번, 호출 %d번" % (day["cost"], day["sessions"], day["calls"]), every=3600 * 20)


CREDIT_OUT_UNTIL = 0.0   # 크레딧 부족 오류를 받으면 이 시각까지 새 요청을 막는다(5분마다 다시 시험한다)
_ALERT_AT: dict = {}


def _notify(key: str, msg: str, every: int = 1800):
    """디스코드 웹훅으로 알린다. 같은 key는 every초 안에 한 번만. 실패해도 서비스에는 영향이 없다."""
    url = os.environ.get("DISCORD_WEBHOOK_URL", "")
    now = time.time()
    if not url or now - _ALERT_AT.get(key, 0) < every:
        return
    _ALERT_AT[key] = now

    def _go():
        try:
            httpx.post(url, json={"content": msg[:1800]}, timeout=10)
        except Exception:
            pass
    threading.Thread(target=_go, daemon=True).start()


def _over_cap() -> bool:
    return _usage_load().get(_today(), {}).get("cost", 0.0) >= DAILY_CAP


def _credit_out() -> bool:
    return time.time() < CREDIT_OUT_UNTIL


TOOLS = [
    {"name": "first_questions", "description": "처음 두 질문을 서로 다른 영역에서 무작위로 골라 준다. 대화 맨 처음에 한 번만 부른다.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "next_question", "description": "질문 단계에서 4번째 질문(그리고 '더 얘기할래요'를 고른 뒤의 추가 질문)을 고를 때 부른다. 지금까지의 상황 태그와 이미 물은 영역을 넘기면, 아직 단서가 없는 축을 겨냥한 다음 질문 하나를 돌려준다. 돌려준 질문을 사용자의 말투에 맞게 가볍게 다듬어 그대로 묻는다.",
     "input_schema": {"type": "object", "properties": {
         "tags": {"type": "string", "description": "지금까지 확정한 상황 태그를 쉼표로 이은 글. 없으면 빈 글"},
         "asked_areas": {"type": "string", "description": "이미 물은 질문들의 영역(body, work, spend, people, things, content, absorb, choices, open)을 순서대로 쉼표로 이은 글"},
         "asked_texts": {"type": "string", "description": "이미 한 질문 문장들을 이어 붙인 글"}},
         "required": ["tags", "asked_areas"]}},
    {"name": "look_up", "description": "사용자가 말한 낯선 이름(게임, 드라마, 노래, 제품, 줄임말 등)이 무엇인지 모를 때 한 번 찾아본다. 검색했다는 말은 하지 않는다.",
     "input_schema": {"type": "object", "properties": {"term": {"type": "string"}}, "required": ["term"]}},
    {"name": "pick_candidates", "description": "상황 태그와 패턴으로 큐레이션된 책 풀(약 36권)을 돌려준다. 처방할 책은 이 안에서만 고른다. 태그가 확정된 뒤 한 번만 부른다.",
     "input_schema": {"type": "object", "properties": {
         "tags": {"type": "string", "description": "상황 태그를 쉼표로 이은 글"},
         "vibe": {"type": "string"}, "length": {"type": "string"},
         "answers": {"type": "string", "description": "사용자의 답을 순서대로 이어 붙인 글"},
         "offset": {"type": "string"},
         "pattern": {"type": "string", "description": "사용자의 말들 밑에 흐르는 패턴 한두 문장"}},
         "required": ["tags", "answers", "pattern"]}},
    {"name": "prescription_card", "description": "처방이 정해진 마지막에 한 번만 부른다. 고른 책의 처방 카드 그림을 만든다.",
     "input_schema": {"type": "object", "properties": {
         "book": {"type": "string"}, "author": {"type": "string"},
         "quote": {"type": "string", "description": "이 사용자에게 새로 쓴 한 문장, 45자 안팎"},
         "diagnosis": {"type": "string"}, "action": {"type": "string"}, "side_effect": {"type": "string"},
         "meaning": {"type": "string", "description": "카드 명언 바로 아래 줄. '[저자]가 책에서 전하는 말이야. (사용자 사실 2개 이상을 엮어) …라는 뜻이야.' 형식, 첫 문장 뒤 70자 안팎"}, "advice": {"type": "string", "description": "카드 맨 아래 '이 책이 건네는 조언' 칸. 이 사람의 패턴에 맞춘 조언 두세 문장, 100자 안팎"}, "fact_line": {"type": "string"}, "tags": {"type": "string"},
         "evidence": {"type": "string"}, "keyword": {"type": "string"}, "name": {"type": "string", "description": "사용자가 알려 준 이름(님 없이). 카드 위쪽에 'OO님을 위한 책은 바로'로 나온다. 모르면 빈칸."},
         "message": {"type": "string", "description": "카드 앞에 사용자에게 보여 줄 진단 메시지. 첫 줄은 '다 들었어. 이제 엮어서 말해 줄게.', 이어서 사용자의 사실을 엮은 한 문장, 밑에 흐르는 패턴 문단, 마지막 줄은 '맞춤 카드를 처방하는 중이야. 1분만 기다려줘.' 책 소개는 여기 쓰지 않는다. 줄바꿈은 문단 사이에만."},
         "commentary": {"type": "string", "description": "카드 아래에 보여 줄 해설 한 문단, 3~4문장. 이 책에서 저자가 한 말을 내 말로 풀고(저자 소개 한 구절은 확실한 것만), 그 말이 이 사람의 상황에 어떻게 닿는지 이어서 쓴다. 책이 무엇인지 소개하는 글이 아니다. 예: 'OO가 이 책에서 한 말이야. ~라는 거지. 네 경우엔 ~.'"}},
         "required": ["book", "author", "quote", "diagnosis", "action", "side_effect", "advice", "meaning", "message", "commentary"],
         "cache_control": None}},
]
TOOLS[-1]["input_schema"].pop("cache_control", None)
TOOLS[-1]["cache_control"] = {"type": "ephemeral"}


def _fn(name):
    f = getattr(T, name)
    return getattr(f, "fn", f)


_POOL = None


def _pool():
    """카드 그리기는 CPU를 오래 쓴다. 별도 프로세스로 돌려 서버가 멈추지 않게 한다."""
    global _POOL
    if _POOL is None:
        import concurrent.futures as cf
        import multiprocessing as mp
        _POOL = cf.ProcessPoolExecutor(max_workers=2, mp_context=mp.get_context("spawn"))
    return _POOL


def run_tool(name: str, args: dict, ctx: dict):
    """도구 하나를 실행해 (모델에게 줄 글, 화면에 띄울 카드 주소 또는 None)를 돌려준다."""
    try:
        if name == "first_questions":
            return _fn("first_questions")(), None
        if name == "next_question":
            return T._next_question(str(args.get("tags", "")), str(args.get("asked_areas", "")), str(args.get("asked_texts", ""))), None
        if name == "look_up":
            return _fn("look_up")(str(args.get("term", ""))), None
        if name == "pick_candidates":
            return _fn("pick_candidates")(str(args.get("tags", "")), str(args.get("vibe", "")), str(args.get("length", "")),
                                          str(args.get("answers", "")), str(args.get("offset", "0")), str(args.get("pattern", ""))), None
        if name == "where_to_borrow":
            return _fn("where_to_borrow")(str(args.get("isbn13", "")), str(args.get("region_code", "11") or "11")), None
        if name == "prescription_card":
            a = {k: str(args.get(k, "") or "") for k in ("book", "author", "quote", "diagnosis", "action", "side_effect",
                                                        "advice", "fact_line", "tags", "evidence", "keyword", "name", "meaning")}
            _tc = time.time()
            T._log("web_card", user_name=a["name"], **{k: v for k, v in a.items() if k != "name"})
            global _POOL
            import concurrent.futures as cf
            png = None
            for _try in range(3):
                try:
                    png = _pool().submit(T._render_card, a["book"], a["author"], a["quote"], a["diagnosis"], a["action"], a["side_effect"],
                                         "", a["fact_line"], a["tags"], a["evidence"], a["keyword"], a["advice"], a["name"][:12], True, a["meaning"]).result(timeout=150)
                    break
                except cf.process.BrokenProcessPool:
                    T._log("card_pool_reset", n=_try)
                    _POOL = None  # 워커가 죽었으면 풀을 새로 만들어 다시 시도한다
                    if _try == 2:
                        raise
            CARDS.mkdir(exist_ok=True)
            fname = "w_" + secrets.token_urlsafe(12) + ".png"
            if isinstance(png, tuple):  # (공유용 전체 그림, 화면용 배경 없는 카드)
                (CARDS / fname.replace(".png", ".t.png")).write_bytes(png[1])
                png = png[0]
            (CARDS / fname).write_bytes(png)
            try:  # 어떤 책이 처방됐는지 남긴다(이름은 안 남김). 대시보드가 이 파일을 읽는다.
                LOGDIR.mkdir(exist_ok=True)
                with (LOGDIR / "cards.jsonl").open("a", encoding="utf-8") as _f:
                    _f.write(json.dumps({"day": _today(), "t": time.strftime("%H:%M:%S", time.gmtime(time.time() + 9 * 3600)),
                                         "file": fname, "sid": ctx.get("sid", ""), "ms": int((time.time() - _tc) * 1000), "book": a["book"], "author": a["author"], "tags": a["tags"],
                                         "keyword": a["keyword"], "diagnosis": a["diagnosis"]}, ensure_ascii=False) + chr(10))
            except Exception:
                pass
            return "카드를 화면에 보여 줬어. 마무리 한 문장만 해.", "/card/" + fname
        return "알 수 없는 도구예요.", None
    except Exception as e:  # 도구 오류는 대화를 끊지 않는다
        if name == "prescription_card":
            T._log("card_fail", err=repr(e)[:200])
            return "카드를 만들지 못했어. 같은 도구를 다시 부르지 말고, 사과 한 문장과 함께 '다시 해 볼래?'라고만 물어봐.", None
        _evlog({"src": "srv", "k": "tool_fail", "tool": name, "sid": ctx.get("sid", ""), "err": repr(e)[:160]})
        return f"도구가 실패했어요: {str(e)[:80]}. 그 부분만 빼고 계속해.", None


LOGDIR = pathlib.Path(os.environ.get("LOG_DIR", str(HERE / "logs")))


def _iph(ip: str) -> str:
    import hashlib
    return hashlib.sha1(str(ip).encode()).hexdigest()[:8]


def _chatlog(rec: dict):
    """대화 기록을 하루 한 파일(logs/chat-날짜.jsonl)에 쌓는다. 재시작해도 남는다."""
    try:
        LOGDIR.mkdir(exist_ok=True)
        rec = {"t": time.strftime("%H:%M:%S", time.gmtime(time.time() + 9 * 3600)), **rec}
        with (LOGDIR / ("chat-" + _today() + ".jsonl")).open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + chr(10))
    except Exception:
        pass


import re as _re


def _dev(ua: str) -> dict:
    """UA 문자열을 기기 종류로 줄인다(원문은 160자만 남김)."""
    u = ua or ""
    os_ = "ios" if _re.search(r"iPhone|iPad|iPod", u) else "android" if "Android" in u else "windows" if "Windows" in u else "mac" if "Macintosh" in u else "linux" if "Linux" in u else "?"
    inapp = ("instagram" if "Instagram" in u else "kakao" if "KAKAOTALK" in u else "facebook" if _re.search(r"FBAN|FBAV", u) else
             "naver" if "NAVER(inapp" in u else "line" if "Line/" in u else "")
    br = ("edge" if "Edg/" in u else "samsung" if "SamsungBrowser" in u else "chrome" if ("Chrome/" in u or "CriOS" in u) else
          "firefox" if "Firefox" in u else "safari" if "Safari" in u else "?")
    bot = bool(_re.search(r"bot|crawl|spider|preview|HeadlessChrome|Playwright", u, _re.I))
    return {"os": os_, "br": br, "inapp": inapp, "mobile": bool(_re.search(r"Mobi|iPhone|Android", u)), "bot": bot, "ua": u[:160]}


def _ctx(request: Request) -> dict:
    h = request.headers
    ref = h.get("referer", "") or h.get("origin", "")
    try:
        from urllib.parse import urlparse
        ref = urlparse(ref).netloc
    except Exception:
        ref = ""
    return {**_dev(h.get("user-agent", "")), "lang": (h.get("accept-language", "") or "")[:12], "ref": ref[:60]}


_EVCAP = 60_000_000  # 하루 이벤트 파일 상한(디스크 보호)
_EVRATE: dict = {}


def _evlog(rec: dict):
    """화면·서버 이벤트를 logs/events-날짜.jsonl 에 쌓는다."""
    try:
        LOGDIR.mkdir(exist_ok=True)
        p = LOGDIR / ("events-" + _today() + ".jsonl")
        if p.exists() and p.stat().st_size > _EVCAP:
            return
        rec = {"ts": int(time.time()), "kst": time.strftime("%H:%M:%S", time.gmtime(time.time() + 9 * 3600)), **rec}
        with p.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + chr(10))
    except Exception:
        pass


async def ev(request: Request):
    """브라우저가 보내는 사용 기록(sendBeacon/fetch keepalive, text/plain). 항상 204로 답한다."""
    from starlette.responses import Response
    try:
        ip = _ip(request)
        now = time.time()
        w = _EVRATE.get(ip)
        if not w or now - w[0] > 60:
            w = _EVRATE[ip] = [now, 0]
        w[1] += 1
        if w[1] > 300 or len(_EVRATE) > 5000 and w[1] > 1:
            return Response(status_code=204)
        raw = (await request.body())[:16000]
        d = json.loads(raw.decode("utf-8", "ignore"))
        evs = d.get("evs") if isinstance(d, dict) else None
        if not isinstance(evs, list):
            return Response(status_code=204)
        base = {"src": "web", "cid": str(d.get("cid", ""))[:16], "pv": str(d.get("pv", ""))[:10], "nv": d.get("nv") if isinstance(d.get("nv"), int) else 0,
                "ip": _iph(ip)}
        first = not _EVRATE.get("seen_" + base["pv"])
        for e in evs[:40]:
            if not isinstance(e, dict) or not isinstance(e.get("k"), str):
                continue
            rec = {k: (v if isinstance(v, (int, float, bool)) or v is None else str(v)[:120]) for k, v in list(e.items())[:24] if isinstance(k, str) and len(k) <= 20}
            _evlog({**base, **rec})
        if first and len(_EVRATE) < 5000:
            _EVRATE["seen_" + base["pv"]] = 1
            _evlog({**base, "k": "srv_ctx", **_ctx(request)})
    except Exception:
        pass
    return Response(status_code=204)


def _cost(u: dict) -> float:
    return (u.get("input_tokens", 0) * P_IN + u.get("output_tokens", 0) * P_OUT
            + u.get("cache_creation_input_tokens", 0) * P_CW + u.get("cache_read_input_tokens", 0) * P_CR) / 1e6


async def call_claude(msgs: list) -> dict:
    msgs = [dict(m, content=[{k: v for k, v in b.items() if k != "_sig"} for b in m["content"]] if isinstance(m.get("content"), list) else m.get("content")) for m in msgs]
    body = {"model": MODEL, "max_tokens": 3500,
            "system": [{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
            "tools": TOOLS, "messages": msgs}
    headers = {"x-api-key": _key(), "anthropic-version": "2023-06-01", "content-type": "application/json"}
    async with httpx.AsyncClient(timeout=120) as c:
        for attempt in range(3):
            r = await c.post("https://api.anthropic.com/v1/messages", headers=headers, json=body)
            if r.status_code in (429, 500, 502, 503, 529):
                await asyncio.sleep(2 + attempt * 3)
                continue
            break
    if r.status_code != 200:
        global CREDIT_OUT_UNTIL
        if "credit balance is too low" in r.text.lower():
            CREDIT_OUT_UNTIL = time.time() + 300
            if not _fallback_ok():  # 대체 AI로 넘어가면 gem_on 알림이 대신 나간다
                _notify("credit_out", "[책 처방] Anthropic API 크레딧이 떨어졌어요. 새 대화를 막아 두었고 5분마다 다시 시험해요. 충전하면 자동으로 다시 열려요.", every=3600)
            raise RuntimeError("credit_out")
        raise RuntimeError(f"api {r.status_code}: {r.text[:200]}")
    return r.json()


GEMINI_FIRST = os.environ.get("GEMINI_FIRST", "1") != "0"  # 기본: Gemini 먼저
FORCE_GEMINI = os.environ.get("FORCE_GEMINI") == "1"  # 시험용: Claude를 건너뛰고 Gemini만 쓴다
GEM_OUT_UNTIL = 0.0  # Gemini 무료 한도에 걸리면 이 시각까지 쉰다


def _gem_ok() -> bool:
    return G.available() and time.time() >= GEM_OUT_UNTIL


async def _gem(msgs: list) -> dict:
    global GEM_OUT_UNTIL
    if _credit_out():
        _notify("gem_on", "[책 처방] Claude 크레딧이 없어서 Gemini(무료)로 답하고 있어요. 충전하면 자동으로 Claude로 돌아와요.", every=3600)
    try:
        return await G.call_gemini(SYSTEM, TOOLS, msgs)
    except RuntimeError as e:
        if str(e) == "gemini_limit":
            GEM_OUT_UNTIL = time.time() + 600
            _notify("gem_out", "[책 처방] Gemini 무료 한도도 찼어요. 10분 뒤에 다시 시험해요.", every=1800)
            raise RuntimeError("credit_out")
        raise


RY_OUT_UNTIL = 0.0  # RunYour가 연속으로 막히면 이 시각까지 쉰다
LLM_ORDER = [x.strip() for x in os.environ.get("LLM_ORDER", "claude,runyour,gemini").split(",") if x.strip()]


def _ry_ok() -> bool:
    return RY.available() and time.time() >= RY_OUT_UNTIL


def _fallback_ok() -> bool:
    return _gem_ok() or _ry_ok()


async def call_llm(msgs: list) -> dict:
    """LLM_ORDER 순서(기본 claude → runyour → gemini)로 시도하고, 막히면 다음으로 넘긴다."""
    global RY_OUT_UNTIL
    order = ["gemini"] if FORCE_GEMINI else LLM_ORDER
    last = None
    for p in order:
        try:
            if p == "claude":
                if _credit_out():
                    continue
                r = await call_claude(msgs)
                r["_via"] = "claude"
                return r
            if p == "runyour":
                if not _ry_ok():
                    continue
                try:
                    r = await RY.call_runyour(SYSTEM, TOOLS, msgs)
                except RuntimeError as e:
                    RY_OUT_UNTIL = time.time() + 120
                    raise
                r["_via"] = "runyour"
                if _credit_out():
                    _notify("ry_on", "[책 처방] Claude 크레딧이 없어서 RunYour(luna)로 답하고 있어요. 충전하면 자동으로 Claude로 돌아와요.", every=3600)
                return r
            if p == "gemini":
                if not _gem_ok():
                    continue
                r = await _gem(msgs)
                r["_via"] = "gemini"
                return r
        except RuntimeError as e:
            last = e
            _evlog({"src": "srv", "k": "llm_step_fail", "provider": p, "err": repr(e)[:150]})
    _evlog({"src": "srv", "k": "llm_fail", "err": repr(last)[:150] if last else "no_provider"})
    raise last if last else RuntimeError("credit_out")


def _ip(request: Request) -> str:
    xf = request.headers.get("x-forwarded-for", "")
    return (xf.split(",")[0].strip() if xf else (request.client.host if request.client else "?")) or "?"


def _gc():
    now = time.time()
    for k in [k for k, v in SESSIONS.items() if now - v["t"] > 6 * 3600]:
        SESSIONS.pop(k, None)


async def chat(request: Request):
    try:
        data = await request.json()
    except Exception:
        return JSONResponse({"error": "bad request"}, status_code=400)
    if not _key():
        return JSONResponse({"error": "서버 설정이 아직 끝나지 않았어요."}, status_code=503)
    if _credit_out() and not _fallback_ok():
        _evlog({"src": "srv", "k": "reject", "why": "credit_out_closed", "ip": _iph(_ip(request))})
        return JSONResponse({"error": "지금 AI 사용료가 바닥나서 잠깐 닫았어. 개발자가 채워 두면 바로 다시 열려. 조금 뒤에 다시 와 줘!"}, status_code=429)
    if _over_cap():
        _evlog({"src": "srv", "k": "reject", "why": "daily_cap", "ip": _iph(_ip(request))})
        return JSONResponse({"error": "오늘 쓸 수 있는 AI 사용료를 다 썼어요. 개발자가 파산하지 않게 오늘은 서버를 닫았어. 밤 12시 지나고 다시 와 줘!"}, status_code=429)
    _gc()
    sid = str(data.get("sid", ""))
    text = str(data.get("text", "")).strip()[:1500]
    ip = _ip(request)
    t_req = time.time()
    _cx = _ctx(request)
    s = SESSIONS.get(sid)
    if s is None:
        day_ips = _usage_load().get(_today(), {}).get("ips", {})
        if ip not in EXEMPT_IPS and day_ips.get(ip, 0) >= IP_SESSIONS_PER_DAY:
            _evlog({"src": "srv", "k": "reject", "why": "ip_daily_limit", "ip": _iph(ip), **_cx})
            return JSONResponse({"error": "한 사람이 하루에 받을 수 있는 처방은 여기까지야. 밤 12시 지나면 다시 받을 수 있어!"}, status_code=429)
        sid = secrets.token_urlsafe(10)
        s = SESSIONS[sid] = {"msgs": [], "t": time.time(), "ip": ip, "turns": 0, "sid": sid, "t0": time.time(), "cx": _cx}
        _evlog({"src": "srv", "k": "session_new", "sid": sid, "ip": _iph(ip), "dayn": _usage_load().get(_today(), {}).get("sessions", 0), **_cx})
        _usage_add(sessions=0 if ip in EXEMPT_IPS else 1, ip=ip)
        text = text or "시작"
    if not text:
        return JSONResponse({"error": "empty"}, status_code=400)
    if s["turns"] >= MAX_TURNS:
        _evlog({"src": "srv", "k": "reject", "why": "max_turns", "sid": sid, "ip": _iph(ip)})
        return JSONResponse({"error": "이 대화는 여기까지야. 새로 시작해 줘!"}, status_code=429)
    s["turns"] += 1
    s["t"] = time.time()
    msgs = s["msgs"]
    try:
        _clean_msgs(msgs)
    except Exception:
        pass
    msgs.append({"role": "user", "content": text})
    out = []
    tcalls = []
    llm = []
    _gap = round(t_req - s.get("lt", t_req), 1) if s.get("lt") else 0
    s["lt"] = t_req

    def _m(err=False):
        """이 턴의 측정값: 걸린 시간, 모델별 호출, 토큰·비용, 앞 턴과의 간격, 세션 나이."""
        m = {"ms": int((time.time() - t_req) * 1000), "gap": _gap, "age": int(t_req - s.get("t0", t_req)), "llm": llm,
             "cost": round(sum(x.get("cost", 0) for x in llm), 4), "len": len(text), "msgs": len(msgs)}
        if s["turns"] == 1:
            m["cx"] = s.get("cx") or _cx
        return m
    if s["turns"] == 1 and text == "시작":
        # 첫 인사는 고정 문구라 모델을 부르지 않고 바로 보여 준다
        greet = ["안녕! 질문 4~5개에만 답하면 네게 딱 필요한 책 한 권을 처방해줄게.", "먼저 이름(별명도 좋아)이랑 나이를 가볍게 알려줄래?"]
        msgs.append({"role": "assistant", "content": [{"type": "text", "text": BLANK.join(greet)}]})
        out = [{"type": "text", "text": g} for g in greet]
        _sess_save()
        _chatlog({"sid": sid, "ip": _iph(ip), "turn": s["turns"], "user": text, "parts": out, "tools": [], **_m()})
        return JSONResponse({"sid": sid, "parts": out})
    try:
        for _ in range(8):
            # 매 호출마다 마지막 메시지에 캐시 표시(앞쪽은 자동으로 캐시 적중)
            for m in msgs:
                if isinstance(m["content"], list):
                    for b in m["content"]:
                        b.pop("cache_control", None)
            last = msgs[-1]
            if isinstance(last["content"], str):
                last["content"] = [{"type": "text", "text": last["content"]}]
            last["content"][-1]["cache_control"] = {"type": "ephemeral"}
            _t1 = time.time()
            res = await call_llm(msgs)
            _u = res.get("usage", {}) or {}
            llm.append({"via": res.get("_via", "?"), "ms": int((time.time() - _t1) * 1000), "in": _u.get("input_tokens", 0), "out": _u.get("output_tokens", 0),
                        "cr": _u.get("cache_read_input_tokens", 0), "cw": _u.get("cache_creation_input_tokens", 0), "cost": round(_cost(_u), 5),
                        "stop": res.get("stop_reason", "")})
            if s.get("ip") not in EXEMPT_IPS:
                _usage_add(cost=_cost(res.get("usage", {})))
            blocks = res.get("content", [])
            if os.environ.get("WEB_DEBUG"):
                print("BLOCKS", [(b.get("type"), (b.get("text") or b.get("name") or "")[:60]) for b in blocks], flush=True)
            if not any((b.get("type") == "tool_use") or (b.get("type") == "text" and b.get("text", "").strip()) for b in blocks):
                # 빈 응답(거절·안전 필터 등): 대화가 망가지지 않게 이 턴은 기록하지 않는다
                while msgs and not (msgs[-1]["role"] == "assistant" and not any(b.get("type") == "tool_use" for b in (msgs[-1]["content"] if isinstance(msgs[-1]["content"], list) else []))):
                    msgs.pop()
                out.append({"type": "text", "text": "그 말엔 내가 답하기 어려워. 다른 이야기로 이어가 볼까? 아까 질문 하나만 다시 답해 줘."})
                break
            msgs.append({"role": "assistant", "content": blocks})
            for b in blocks:
                if b.get("type") == "text" and b.get("text", "").strip():
                    for seg in [x.strip() for x in b["text"].strip().split(BLANK) if x.strip()]:  # 문단마다 말풍선 하나
                        out.append({"type": "text", "text": seg})
            uses = [b for b in blocks if b.get("type") == "tool_use"]
            if uses and res.get("stop_reason") != "tool_use":
                msgs.pop()  # 잘린 도구 호출: 세션이 망가지지 않게 이 응답은 버린다
                out.append({"type": "text", "text": "잠깐 말이 끊겼어. 한 번만 더 보내 줘."})
                break
            if res.get("stop_reason") != "tool_use" or not uses:
                break
            results = []
            for u in uses:
                if u["name"] == "prescription_card":
                    pm = str(u.get("input", {}).get("message", "")).strip()
                    if pm:
                        out.append({"type": "text", "text": pm})
                _t2 = time.time()
                txt, card = await asyncio.to_thread(run_tool, u["name"], u.get("input", {}), s)
                tcalls.append({"tool": u["name"], "input": u.get("input", {}), "result": txt[:1500], "card": card, "ms": int((time.time() - _t2) * 1000)})
                if card:
                    out.append({"type": "card", "url": card})
                    cm = str(u.get("input", {}).get("commentary", "")).strip()
                    if cm:
                        out.append({"type": "text", "text": cm})
                results.append({"type": "tool_result", "tool_use_id": u["id"], "content": txt[:12000]})
            msgs.append({"role": "user", "content": results})
            if _over_cap():
                break
    except Exception as e:
        print("chat error:", repr(e)[:300], flush=True)
        while msgs and msgs[-1]["role"] == "assistant" and any(b.get("type") == "tool_use" for b in (msgs[-1]["content"] if isinstance(msgs[-1]["content"], list) else [])):
            msgs.pop()
        _sess_save()
        _chatlog({"sid": sid, "ip": _iph(ip), "turn": s["turns"], "user": text, "error": repr(e)[:300], "tools": tcalls, **_m()})
        if _credit_out() and not _fallback_ok():
            return JSONResponse({"sid": sid, "error": "지금 AI 사용료가 바닥나서 잠깐 닫았어. 개발자가 채워 두면 바로 다시 열려. 조금 뒤에 다시 와 줘!"}, status_code=429)
        return JSONResponse({"sid": sid, "error": "지금 잠깐 막혔어. 조금 있다가 다시 보내 줘."}, status_code=502)
    _sess_save()
    if out and out[-1].get("type") == "text" and "결과를 볼래요" in out[-1]["text"]:
        out.append({"type": "choices", "options": ["더 얘기해볼래요", "결과 볼래요"]})
    _chatlog({"sid": sid, "ip": _iph(ip), "turn": s["turns"], "user": text, "parts": out, "tools": tcalls, **_m()})
    return JSONResponse({"sid": sid, "parts": out})


ENTRY_FILE = pathlib.Path(os.environ.get("ENTRY_FILE", str(HERE / "entries.jsonl")))
_EMAIL_RE = __import__("re").compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s.]{2,}$")


async def enter(request: Request):
    """초대권 응모. 이메일만 따로 쌓고 대화 기록과는 잇지 않는다(세션 id도 저장하지 않는다)."""
    try:
        d = await request.json()
    except Exception:
        return JSONResponse({"ok": False, "err": "bad"}, status_code=400)
    email = str(d.get("email", "")).strip().lower()
    if len(email) > 254 or not _EMAIL_RE.match(email):
        return JSONResponse({"ok": False, "err": "email"}, status_code=400)
    if d.get("consent") is not True:
        return JSONResponse({"ok": False, "err": "consent"}, status_code=400)
    ip = _iph(_ip(request))
    with _lock:
        rows = []
        if ENTRY_FILE.exists():
            for l in ENTRY_FILE.read_text(encoding="utf-8").splitlines():
                try:
                    rows.append(json.loads(l))
                except Exception:
                    pass
        if any(r.get("email") == email for r in rows):
            return JSONResponse({"ok": True, "dup": True})
        if sum(1 for r in rows if r.get("ip") == ip and r.get("day") == _today()) >= 5:
            return JSONResponse({"ok": False, "err": "many"}, status_code=429)
        with ENTRY_FILE.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"email": email, "ip": ip, "day": _today(), "t": int(time.time())}, ensure_ascii=False) + chr(10))
    return JSONResponse({"ok": True})


async def serve_card(request: Request):
    f = CARDS / pathlib.Path(request.path_params["name"]).name
    if f.suffix == ".png" and f.exists():
        return FileResponse(f, media_type="image/png", headers={"Cache-Control": "private, max-age=86400"})
    return PlainTextResponse("not found", status_code=404)


async def index(request: Request):
    return FileResponse(HERE / "web" / "index.html", headers={"Cache-Control": "no-cache"})


async def og(request: Request):
    return FileResponse(HERE / "web" / "og.png", media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})


async def health(request: Request):
    d = _usage_load().get(_today(), {})
    return JSONResponse({"ok": True, "today_cost": d.get("cost", 0), "sessions": d.get("sessions", 0), "cap": DAILY_CAP})


# GitHub Pages(화면)에서 이 서버의 API와 카드 이미지를 부를 수 있게 한다. 허용 출처는 환경변수 CORS_ORIGINS(쉼표)로 바꾼다.
CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "https://gitsemin.github.io").split(",") if o.strip()]

app = Starlette(middleware=[Middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["content-type"], max_age=3600)], routes=[
    Route("/", index),
    Route("/api/chat", chat, methods=["POST"]),
    Route("/api/enter", enter, methods=["POST"]),
    Route("/api/ev", ev, methods=["POST"]),
    Route("/card/{name}", serve_card),
    Route("/og.png", og),
    Route("/health", health),
])

if __name__ == "__main__":
    import uvicorn
    _pool().submit(pow, 2, 2)  # 카드 프로세스를 미리 띄워 둔다
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8090")), proxy_headers=True, forwarded_allow_ips="*")
