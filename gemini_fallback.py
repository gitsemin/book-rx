"""Claude 크레딧이 떨어졌을 때 쓰는 Gemini 대체 호출.

web.py의 call_claude와 같은 모양(Anthropic 메시지 형식)으로 받고 돌려준다.
대화 기록·도구 정의는 Anthropic 형식 그대로 두고 여기서만 Gemini 형식으로 바꾼다.
키는 환경변수 GEMINI_API_KEY (서버 .env). 무료 한도에 걸리면 RuntimeError("gemini_limit").
"""
import asyncio
import os
import time
import uuid

import httpx

MODELS = [m.strip() for m in os.environ.get("GEMINI_MODELS", "gemini-3.5-flash,gemini-3.6-flash,gemini-3.5-flash-lite,gemini-3.1-flash-lite").split(",") if m.strip()]
MODEL = None  # 시험용: 값을 넣으면 이 모델만 쓴다
_COOL: dict = {}  # 모델 -> 이 시각까지 쉬기(한도·과부하에 걸린 모델)
URL = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
_SKIP = {"additionalProperties", "$schema", "default", "examples", "title"}


def available() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


def _schema(s):
    """JSON Schema에서 Gemini가 거부하는 키를 뺀다."""
    if isinstance(s, dict):
        return {k: _schema(v) for k, v in s.items() if k not in _SKIP}
    if isinstance(s, list):
        return [_schema(x) for x in s]
    return s


def _tools(tools):
    decls = []
    for t in tools:
        d = {"name": t["name"], "description": t.get("description", "")}
        sch = _schema(t.get("input_schema") or {})
        if sch.get("properties"):
            d["parameters"] = sch
        decls.append(d)
    return [{"functionDeclarations": decls}]


def _contents(msgs):
    names = {}  # tool_use_id -> 도구 이름 (tool_result를 functionResponse로 바꿀 때 필요)
    for m in msgs:
        if isinstance(m.get("content"), list):
            for b in m["content"]:
                if b.get("type") == "tool_use":
                    names[b["id"]] = b["name"]
    out = []
    for m in msgs:
        role = "model" if m["role"] == "assistant" else "user"
        c = m["content"]
        parts = []
        if isinstance(c, str):
            if c.strip():
                parts.append({"text": c})
        else:
            for b in c:
                t = b.get("type")
                if t == "text" and b.get("text", "").strip():
                    parts.append({"text": b["text"]})
                elif t == "tool_use":
                    p = {"functionCall": {"name": b["name"], "args": b.get("input") or {}}}
                    if b.get("_sig"):
                        p["thoughtSignature"] = b["_sig"]
                    parts.append(p)
                elif t == "tool_result":
                    parts.append({"functionResponse": {"name": names.get(b.get("tool_use_id"), "tool"),
                                                       "response": {"result": b.get("content", "")}}})
        if not parts:
            continue
        if out and out[-1]["role"] == role:
            out[-1]["parts"].extend(parts)  # 같은 역할이 이어지면 합친다
        else:
            out.append({"role": role, "parts": parts})
    return out


def _force(msgs):
    """'결과 볼래요'를 고른 턴에는 pick_candidates를 꼭 부르게 한다(빠른 모델이 도구 없이 카드 내용을 지어내는 것을 막는다)."""
    for m in msgs:
        if isinstance(m.get("content"), list) and any(b.get("type") == "tool_use" and b.get("name") == "pick_candidates" for b in m["content"]):
            return None
    last = msgs[-1] if msgs else None
    if not last or last.get("role") != "user":
        return None
    c = last.get("content")
    if isinstance(c, list):
        c = " ".join(b.get("text", "") for b in c if b.get("type") == "text")
    if isinstance(c, str) and "결과" in c and "볼래" in c:
        return "pick_candidates"
    return None


async def call_gemini(system: str, tools: list, msgs: list) -> dict:
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        raise RuntimeError("gemini_nokey")
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": _contents(msgs),
        "tools": _tools(tools),
        "generationConfig": {"maxOutputTokens": 3500},
    }
    fn = _force(msgs)
    if fn:
        body["toolConfig"] = {"functionCallingConfig": {"mode": "ANY", "allowedFunctionNames": [fn]}}
    headers = {"x-goog-api-key": key, "content-type": "application/json"}
    r = None
    limited = False
    now = time.time()
    t0 = now
    order = [MODEL] if MODEL else MODELS
    # 쉬는 중인 모델은 뒤로 미룬다(전부 쉬는 중이면 그대로 다 시도)
    order = [m for m in order if _COOL.get(m, 0) <= now] + [m for m in order if _COOL.get(m, 0) > now]
    async with httpx.AsyncClient(timeout=httpx.Timeout(40, connect=10)) as c:
        for rnd in range(3):  # 모델 전체가 잠깐 과부하면 쉬었다가 한 바퀴 더
            transient = False
            for m in order:
                if time.time() - t0 > 80:  # 전체 대기가 너무 길어지면 그만
                    break
                try:
                    r = await c.post(URL % m, headers=headers, json=body)
                except httpx.TimeoutException:
                    # 한 모델이 멈추면 다음 모델로 넘어간다(전부 멈추면 아래에서 오류)
                    transient = True
                    _COOL[m] = time.time() + 120
                    r = None
                    continue
                if r.status_code == 200:
                    break
                if r.status_code == 429:
                    limited = True
                    _COOL[m] = time.time() + 60
                    continue
                if r.status_code in (500, 502, 503, 504):
                    transient = True
                    _COOL[m] = time.time() + 20
                    continue
                if r.status_code == 404:
                    _COOL[m] = time.time() + 3600
                    continue
                raise RuntimeError("gemini %s: %s" % (r.status_code, r.text[:200]))
            if (r is not None and r.status_code == 200) or not transient or time.time() - t0 > 70:
                break
            await asyncio.sleep(2 + rnd * 2)
    if r is None or r.status_code != 200:
        if limited:
            raise RuntimeError("gemini_limit")
        if r is None:
            raise RuntimeError("gemini_timeout")
        raise RuntimeError("gemini %s: %s" % (getattr(r, "status_code", "?"), getattr(r, "text", "")[:200]))
    d = r.json()
    cand = (d.get("candidates") or [{}])[0]
    blocks = []
    for p in (cand.get("content") or {}).get("parts", []):
        if p.get("thought"):
            continue
        if "functionCall" in p:
            fc = p["functionCall"]
            b = {"type": "tool_use", "id": "gem_" + uuid.uuid4().hex[:16], "name": fc["name"], "input": fc.get("args") or {}}
            if p.get("thoughtSignature"):
                b["_sig"] = p["thoughtSignature"]
            blocks.append(b)
        elif p.get("text"):
            blocks.append({"type": "text", "text": p["text"]})
    stop = "tool_use" if any(b["type"] == "tool_use" for b in blocks) else "end_turn"
    return {"content": blocks, "stop_reason": stop, "usage": {}}
