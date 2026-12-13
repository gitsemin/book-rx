"""책 처방 도구. 책장 사진에서 읽은 책을 확정하고, 처방 카드 그림을 만든다.

- 책 확정: 카카오 책 검색. 처방 카드: Pillow로 그린 PNG(이미지 콘텐츠 + 주소).
- 도서관 데이터(book_profile, where_to_borrow)는 sources.py의 자리표시. 정보나루 승인 후 교체.
"""

import io
import json
import pathlib
import secrets

from mcp.server.mcpserver import Image, MCPServer
from starlette.requests import Request
from starlette.responses import FileResponse, PlainTextResponse

import sources

mcp = MCPServer("book-rx")

HERE = pathlib.Path(__file__).parent
CARDS = HERE / "cards"
_FONT_DIRS = [str(HERE / "fonts") + "/", "C:/Windows/Fonts/", "/usr/share/fonts/truetype/nanum/", "/usr/share/fonts/opentype/noto/",
              "/System/Library/Fonts/"]
_FONT_REG = ["Pretendard-Medium.otf", "malgun.ttf", "NanumGothic.ttf", "NotoSansCJK-Regular.ttc", "AppleSDGothicNeo.ttc"]
_FONT_BOLD = ["Pretendard-Bold.otf", "malgunbd.ttf", "NanumGothicBold.ttf", "NotoSansCJK-Bold.ttc", "AppleSDGothicNeo.ttc"]


def _public_base() -> str:
    """카드 주소의 앞부분. 환경변수 PUBLIC_URL, 없으면 dev.py가 적어 둔 .vooy-url, 없으면 로컬."""
    import os
    u = os.environ.get("PUBLIC_URL", "").strip()
    if not u:
        f = HERE / ".vooy-url"
        if f.exists():
            u = f.read_text(encoding="utf-8").strip()
    if u:
        u = u.rstrip("/")
        return u[:-4] if u.endswith("/mcp") else u
    return f"http://127.0.0.1:{os.environ.get('PORT', '8000')}"


def _font(size: int, bold: bool = False):
    from PIL import ImageFont
    for d in _FONT_DIRS:
        for n in (_FONT_BOLD if bold else _FONT_REG):
            p = pathlib.Path(d + n)
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def _wrap(draw, text, font, width):
    lines = []
    for para in (text or "").split("\n"):
        line = ""
        for ch in para:
            if draw.textlength(line + ch, font=font) > width:
                lines.append(line)
                line = ch
            else:
                line += ch
        lines.append(line)
    return lines


def _render_card_old(book, author, quote, diagnosis, action, side_effect, library, fact_line="", tags="", evidence="") -> bytes:
    from PIL import Image as PImage, ImageDraw
    W, P = 1080, 90
    rows = [  # (글, 글꼴, 색, 아래 여백)
        ("이번 주의 처방", _font(34, True), "#e8590c", 18),
        (f"『{book}』 {author}", _font(40, True), "#222", 24),
        ((f"근거 · {evidence}" if evidence else ""), _font(26), "#888", 40),
        ((("#" + "  #".join(t.strip() for t in tags.replace("，", ",").split(",") if t.strip())) if tags.strip() else ""), _font(28, True), "#e8590c", 30),
        ((f"네가 한 말 · {fact_line}" if fact_line else ""), _font(30), "#777", 24),
        (diagnosis, _font(36), "#444", 50),
        ("책이 건네는 말", _font(30, True), "#e8590c", 10),
        (quote.strip().strip('"“”'), _font(52, True), "#111", 60),
        ("2분 처방", _font(30, True), "#e8590c", 10),
        (action, _font(38, True), "#222", 40),
        ("부작용", _font(30, True), "#e8590c", 10),
        (side_effect.strip().removeprefix("부작용:").removeprefix("부작용 :").strip(), _font(34), "#555", 50),
        (f"빌릴 곳 · {library}" if library else "", _font(30), "#777", 0),
    ]
    tmp = ImageDraw.Draw(PImage.new("RGB", (1, 1)))
    blocks = [(_wrap(tmp, t, fo, W - 2 * P), fo, c, gap) for t, fo, c, gap in rows if t]
    lh = lambda fo: int(getattr(fo, "size", 30) * 1.45)
    H = P * 2 + sum(len(ls) * lh(fo) + gap for ls, fo, c, gap in blocks)
    img = PImage.new("RGB", (W, H), "#fbf6ee")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 14], fill="#e8590c")
    y = P
    for ls, fo, c, gap in blocks:
        for line in ls:
            d.text((P, y), line, font=fo, fill=c)
            y += lh(fo)
        y += gap
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def _render_card(book, author, quote, diagnosis, action, side_effect, library, fact_line="", tags="", evidence="", keyword="", advice="", user_name="", also_card=False, meaning=""):
    """최종 디자인(design/card_a.py)으로 그린다. 실패하면 옛 단순 카드로 대신한다."""
    try:
        import sys
        d = str(pathlib.Path(__file__).with_name("design"))
        if d not in sys.path:
            sys.path.insert(0, d)
        import card_a
        cover = None
        try:
            from concurrent.futures import ThreadPoolExecutor
            import assets as _assets
            with ThreadPoolExecutor(1) as ex:
                cover = ex.submit(_assets.fetch_cover, book, author).result(timeout=8)
        except Exception:
            cover = None
        photo = None
        try:
            photo = _assets.author_photo(author)
        except Exception:
            photo = None
        import re as _re
        lib = (library or "").strip()
        if lib:
            name, _, status = lib.partition(" · ")
            name = _re.sub(r"\(.*?\)", "", name).strip()[:16]
            st = status.strip()
            if not st:
                lib = name
            else:
                if _re.search(r"불가|대출 ?중|없", st):
                    st = "대출 중"
                elif "가능" in st:
                    st = "대출 가능"
                else:
                    st = _re.sub(r"\(.*?\)", "", st).strip()[:8]
                lib = f"{name} · {st}"
        se = side_effect.strip().removeprefix("부작용:").removeprefix("부작용 :").strip()
        return card_a.render_card(book, author, quote.strip().strip('"“”'), diagnosis, action, se,
                                  library=lib, fact_line=fact_line, cover=cover, author_photo=photo, keyword=(keyword or '').strip() or None, advice=(advice or '').strip(), user_name=(user_name or '').strip(), also_card=also_card, meaning=(meaning or '').strip())
    except Exception:
        import traceback as _tb
        _log("card_error", err=_tb.format_exc()[-900:], book=book, library=library, keyword=keyword)
        return _render_card_old(book, author, quote, diagnosis, action, side_effect, library, fact_line, tags, evidence)


def _log(name, **kw):
    try:
        import datetime
        p = pathlib.Path(__file__).with_name("calls.log")
        with p.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": datetime.datetime.now().strftime("%H:%M:%S"), "tool": name, **kw}, ensure_ascii=False) + "\n")
    except Exception:
        pass


@mcp.custom_route("/card/{name}", methods=["GET"])
async def serve_card(request: Request):
    """만들어 둔 처방 카드 PNG를 주소로 내준다. 이름은 추측할 수 없는 난수다."""
    f = CARDS / pathlib.Path(request.path_params["name"]).name  # .name: 경로 탈출 막기
    types = {".png": "image/png", ".gif": "image/gif", ".webp": "image/webp", ".mp4": "video/mp4", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".pdf": "application/pdf"}
    if f.suffix in types and f.exists():
        return FileResponse(f, media_type=types[f.suffix])
    return PlainTextResponse("not found", status_code=404)


@mcp.tool()
def identify_books(titles: str) -> str:
    """책장 사진이나 사용자 말에서 읽은 책 제목을 실제 책 정보로 확정할 때 쓴다.
    책장 사진 속 책을 모두 모아 쉼표나 줄바꿈으로 이어 한 번에 부른다(여러 번 나눠 부르지 않는다).
    책마다 제목, 저자, 출판사, ISBN13, 소개 일부를 한 줄 글로 돌려준다.
    글씨를 잘못 읽었을 수 있으니 결과 제목이 읽은 것과 많이 다르면 그 책은 빼고 판단한다.

    Args:
        titles: 책 제목 목록. 쉼표 또는 줄바꿈으로 구분. 저자를 알면 '제목 저자'도 된다. 예: 아몬드, 불편한 편의점 김호연
    """
    try:
        items = [t.strip() for t in titles.replace("\n", ",").split(",") if t.strip()][:20]
        if not items:
            return "책 제목이 비어 있어요. 읽은 제목을 알려 주세요."
        def one(t):
            try:
                b = sources.kakao_book(t)
            except Exception as e:  # 한 권 실패가 전체를 막지 않게
                return f"- '{t}': 검색 중 문제가 생겼어요 ({str(e)[:60]})"
            if not b:
                return f"- '{t}': 찾지 못했어요"
            return f"- '{t}' → 『{b['title']}』 {b['authors']} | {b['publisher']} | ISBN13 {b['isbn13']} | {b['summary']}"
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=6) as ex:
            lines = list(ex.map(one, items))
        return "\n".join(lines)
    except Exception as e:
        return f"책을 확인하지 못했어요: {str(e)[:80]}"


_OPENERS = [
    ("body", "어제 몇 시에 잤어?"), ("body", "오늘 알람 몇 개 맞춰 놨어?"), ("body", "오늘 첫 끼 뭐 먹었어?"),
    ("absorb", "이번 주에 시간 가는 줄 모르고 한 거 하나만 말해 봐."), ("absorb", "요즘 자꾸 다시 보게 되는 영상이나 노래가 뭐야?"),
    ("people", "지금 폰 대화방 맨 위에 있는 사람이 누구야?"), ("people", "오늘 제일 오래 얘기한 사람이 누구야?"),
    ("things", "지금 책상 위에 있는 물건 하나만 말해 봐."), ("things", "지금 이 창 말고, 켜 둔 다른 앱이나 탭 하나만 말해 봐."),
    ("content", "요즘 보고 재밌었던 영화나 드라마 제목 하나만 말해 줘."), ("spend", "요즘 산 것 중에 마음에 든 거 하나만 말해 봐."),
    ("work", "가장 가까운 마감이 뭐고 언제야?"), ("work", "요즘 미루고 있는 일 하나만 이름으로 말해 줘."),
]


@mcp.tool()
def first_questions() -> str:
    """처음 두 질문을 서로 다른 영역에서 무작위로 골라 준다. 대화 맨 처음에 한 번만 부른다. 돌려준 두 질문을 그대로 1번, 2번 질문으로 한다."""
    import random
    _log("first_questions")
    a = random.choice(_OPENERS)
    b = random.choice([o for o in _OPENERS if o[0] != a[0]])
    return f"1번 질문: {a[1]}\n2번 질문: {b[1]}\n(두 질문의 영역: {a[0]}, {b[0]}. 이 영역은 이미 물었으니 다음 질문은 다른 영역에서 고른다.)"


# ---- 웹 전용: 다음 질문 고르기 (MCP 도구가 아니다. Vooy 도구 목록은 그대로 둔다) ----
_QBANK = {
    "수면": [("body", "어제 몇 시에 잤어?"), ("body", "오늘 알람 몇 개 맞춰 놨어?")],
    "미룸": [("work", "가장 가까운 마감이 뭐고 언제야?"), ("work", "요즘 미루고 있는 일 하나만 이름으로 말해 줘."),
             ("work", "이번 주에 미루지 않고 바로 해치운 일 하나만 말해 봐.")],
    "소비": [("spend", "요즘 산 것 중에 마음에 든 거 하나만 말해 봐."), ("spend", "장바구니에 담아 놓고 아직 안 산 게 있으면 이름만 말해 줘.")],
    "몰입": [("absorb", "이번 주에 시간 가는 줄 모르고 한 거 하나만 말해 봐."), ("absorb", "요즘 자꾸 다시 보게 되는 영상이나 노래가 뭐야?"),
             ("things", "지금 이 창 말고, 켜 둔 다른 앱이나 탭 하나만 말해 봐."), ("content", "요즘 보고 재밌었던 영화나 드라마 제목 하나만 말해 줘.")],
    "관계": [("people", "지금 폰 대화방 맨 위에 있는 사람이 누구야?"), ("people", "오늘 제일 오래 얘기한 사람이 누구야?"),
             ("choices", "최근에 누구한테 뭘 부탁했는지 하나만 말해 줘."), ("choices", "이번 주에 하기 싫은데 알겠다고 한 거 하나만 말해 줘.")],
    "몸": [("body", "오늘 첫 끼 뭐 먹었어?"), ("body", "어제 야식 먹었어? 먹었으면 뭐야?")],
    "마음": [("choices", "시작했다가 그만둔 거 하나만 말해 줘."), ("choices", "최근에 둘 중 하나를 골라야 했던 일이 뭐였고 뭘 골랐어?"),
             ("things", "지금 책상 위에 있는 물건 하나만 말해 봐.")],
}


def _next_question(tags: str = "", asked_areas: str = "", asked_texts: str = "") -> str:
    """지금까지의 태그와 이미 물은 영역을 보고, 아직 단서가 없는 축을 겨냥한 다음 질문 하나를 고른다.
    책 후보가 많이 걸려 있는 축일수록 먼저 묻는다(그 축의 답이 책을 가장 많이 갈라 준다)."""
    import hashlib
    try:
        import picker
        db, _ = picker._load()
        axis_of = picker.AXIS_OF
        weight = {}
        for b in db:
            for ax in {axis_of[x] for x in b.get("fits", []) if x in axis_of}:
                weight[ax] = weight.get(ax, 0) + 1
    except Exception:
        axis_of, weight = {}, {a: 1 for a in _QBANK}
    tg = [x.strip() for x in tags.replace("，", ",").split(",") if x.strip()]
    covered = {axis_of[x] for x in tg if x in axis_of}
    used = [x.strip() for x in asked_areas.replace("，", ",").split(",") if x.strip()]
    asked = asked_texts or ""
    last_area = used[-1] if used else ""
    body_used = sum(1 for u in used if u == "body")
    best = None
    for ax, qs in _QBANK.items():
        for area, q in qs:
            if q in asked:
                continue
            if area == last_area:
                continue  # 같은 영역을 연달아 묻지 않는다
            if area == "body" and body_used >= 2:
                continue  # 몸 질문은 전체에서 두 번까지
            score = weight.get(ax, 1) * (0.25 if ax in covered else 1.0) * (0.5 if area in used else 1.0)
            score *= 1 + (int(hashlib.sha256((asked + tags + q).encode()).hexdigest()[:4], 16) % 100) / 400  # 가벼운 흩뿌림
            if best is None or score > best[0]:
                best = (score, ax, area, q)
    NL = chr(10)
    if best is None:
        return "다음 질문: 요즘 보고 재밌었던 영화나 드라마 제목 하나만 말해 줘." + NL + "영역: content" + NL + "겨냥한 축: 몰입"
    _, ax, area, q = best
    note = "겨냥한 축: " + ax + ("" if ax in covered else " (아직 단서가 없는 축)")
    return "다음 질문: " + q + NL + "영역: " + area + NL + note


@mcp.tool()
def look_up(term: str) -> str:
    """사용자가 말한 낯선 이름(게임, 드라마, 노래, 제품, 사람, 줄임말 등)이 무엇인지 모를 때 한 번 찾아본다. 결과는 부이가 이해하는 데만 쓰고, 검색했다는 말은 하지 않는다.

    Args:
        term: 찾을 말. 예: 쪽팔려게임
    """
    import httpx
    _log("look_up", term=term)
    try:
        key = open(pathlib.Path.home().joinpath(".kakao-rest-key"), encoding="utf-8").read().strip()
        r = httpx.get("https://dapi.kakao.com/v2/search/web", params={"query": term.strip(), "size": 5},
                      headers={"Authorization": "KakaoAK " + key}, timeout=6)
        docs = r.json().get("documents", [])[:4]
        import re as _re
        out = [_re.sub(r"<[^>]+>", "", (d.get("title", "") + ": " + d.get("contents", "")))[:140] for d in docs]
        return chr(10).join(out) if out else "찾은 게 없어요. 아는 만큼만 이해하고 넘어가요."
    except Exception as e:
        return "지금 찾아볼 수 없어요. 아는 만큼만 이해하고 넘어가요."


@mcp.tool()
def pick_candidates(tags: str, vibe: str = "", length: str = "", answers: str = "", offset: str = "0", pattern: str = "") -> str:
    """사용자 답에서 뽑은 상황 태그 3~5개로, 큐레이션된 책 풀에서 지금 상황에 맞는 후보 12권을 돌려준다.
    같은 태그와 같은 답이면 항상 같은 순서로 돌려준다. 후보에는 책 핵심, 행동 힌트, 근거(도서관·기관 추천 정보)가 들어 있다.
    처방할 책은 이 후보 안에서만 고른다.

    Args:
        tags: 상황 태그를 쉼표로 이은 글. 예: 새벽취침,마감직전시작,청소미룸. 태그 사전에 있는 이름만 쓴다.
        vibe: 사용자 말투에서 뽑은 어조 하나. 다정함, 담담함, 유머, 냉정함, 응원 중 하나 또는 빈칸.
        length: 사용자 답 길이에서 뽑은 분량. 짧음, 보통, 긺 중 하나 또는 빈칸.
        answers: 사용자의 원래 답을 이어 붙인 글. 점수가 같을 때 순서를 가르는 데만 쓴다.
        offset: 0이면 1~12번. 다른 책을 원하면 12, 24 처럼 올린다.
        pattern: 사용자의 말들 밑에 흐르는 패턴을 쉬운 한국어 한두 문장으로 쓴 것(진단에 쓸 그 패턴). 사실 나열이 아니라 구조를 쓴다. 예: 좋아하는 일을 전부 시험이 끝난 뒤로 미뤄 두고 지금은 버티기만 한다. 이 글과 책의 핵심 아이디어가 닿는 책이 위로 올라온다. 없으면 빈칸.
    """
    try:
        _log("pick_candidates", tags=tags, pattern=pattern, vibe=vibe, offset=offset, answers=answers[:400])
        import picker
        tl = [t for t in tags.replace("，", ",").split(",") if t.strip()]
        return picker.format_catalog(tl, (answers or pattern).strip(), pattern.strip())
    except Exception as e:
        return f"후보를 고르지 못했어요: {str(e)[:80]}"


@mcp.tool()
def book_profile(isbn13: str) -> str:
    """후보를 2~3권으로 좁힌 뒤, 그 책의 분류와 책 소개 재료를 보고 싶을 때 쓴다.
    후보 책마다 한 번씩 부른다. 최종 후보에만 부르는 것을 권한다.
    분류와 책 소개 앞부분을 글로 돌려준다. 연령대별 대출이나 함께 읽는 책 정보는 아직 없다.

    Args:
        isbn13: 13자리 ISBN. identify_books 결과에서 가져온다. 예: 9788936434267
    """
    try:
        return sources.book_profile_text(isbn13.strip())
    except Exception as e:
        return f"도서관 정보를 가져오지 못했어요: {str(e)[:80]}"


@mcp.tool()
def where_to_borrow(isbn13: str, region_code: str = "11") -> str:
    """처방한 책을 어디서 빌릴 수 있는지, 소장한 공공도서관과 대출 가능 여부를 알려 줄 때 쓴다.
    책 한 권당 한 번 부른다. 지역을 모르면 서울(11)로 부른다.
    도서관별 대출 가능 여부와 운영시간을 글로 돌려준다. 성북구립도서관을 먼저 보고, 없으면 서울 소장 도서관(대출 여부는 전일 기준)을 알려 준다.

    Args:
        isbn13: 13자리 ISBN. 예: 9788936434267
        region_code: 지금은 쓰지 않는다. 기본 11
    """
    try:
        import concurrent.futures as cf
        with cf.ThreadPoolExecutor(1) as ex:
            return ex.submit(sources.where_to_borrow_text, isbn13.strip(), region_code.strip() or "11").result(timeout=12)
    except cf.TimeoutError:
        return "도서관 정보를 제때 가져오지 못했어요. 이 부분은 빼고 진행하세요."
    except Exception as e:
        return f"도서관 정보를 가져오지 못했어요: {str(e)[:80]}"


@mcp.tool()
def prescription_card(book: str, author: str, quote: str, diagnosis: str, action: str,
                      side_effect: str, library: str = "", fact_line: str = "", tags: str = "", evidence: str = "", keyword: str = ""):
    """처방이 정해진 마지막에 한 번만 부른다. 고른 책의 처방 카드를 그림(PNG)으로 만들 때 쓴다.
    여러 번 부르지 않는다. 카드 내용을 글로 다시 풀어 쓰지 않고 그림을 그대로 보여 준다.
    카드 그림과 함께 그림 주소 한 줄을 돌려준다.

    Args:
        book: 처방할 책 제목. 예: 아몬드
        author: 저자. 예: 손원평
        quote: 이 사용자에게 부이가 새로 쓴 한 문장. 40자 안팎, 한 문장, 쉬운 말
        diagnosis: 사용자의 답을 엮은 진단 1~2문장
        action: 이 책이 이 사용자의 패턴에 어떤 식으로 답을 주는지 2문장 안(저자의 생각을 내 말로 풀어서. 행동 지시가 아니다). 카드의 '이 책이 주는 답' 칸에 들어간다
        side_effect: 부작용 한 줄. 가볍고 재치 있게
        library: where_to_borrow 결과로 "도서관이름 · 대출 가능"(또는 "대출 중") 형식. 모르면 빈칸
        fact_line: 이 책을 고른 근거 한 줄. 후보 목록의 '근거'(기관·도서관 추천)가 있으면 그대로 짧게, 없으면 빈칸. 카드의 '이 책을 고른 근거' 칸에 들어간다
        tags: pick_candidates에 넘긴 상황 태그를 쉼표로 이은 글. 없으면 빈칸
        evidence: 후보 결과의 근거 줄에서 가져온 한 줄. 없으면 빈칸
        keyword: quote 안에서 형광펜으로 칠할 말. quote에 있는 말 그대로 2~5어절. 없으면 빈칸
    """
    _log("prescription_card", book=book, author=author, quote=quote, diagnosis=diagnosis, action=action, side_effect=side_effect, library=library, fact_line=fact_line, tags=tags)
    try:
        png = _render_card(book, author, quote, diagnosis, action, side_effect, library, fact_line, tags, evidence, keyword)
    except Exception as e:
        return f"처방 카드를 그리지 못했어요: {str(e)[:80]}"
    try:
        CARDS.mkdir(exist_ok=True)
        name = secrets.token_urlsafe(12) + ".png"
        (CARDS / name).write_bytes(png)
        url = _public_base() + "/card/" + name
        tail = json.dumps({"image_url": url}, ensure_ascii=False)
    except Exception:
        tail = "카드 주소는 만들지 못했어요. 위 그림을 그대로 보여 주세요."
    return [Image(data=png, format="png"), tail]



