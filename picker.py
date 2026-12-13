"""Deterministic tag -> book picker. Same tags (+ same raw answers) -> same ranking."""
import hashlib, json, math, pathlib

DB_PATH = pathlib.Path(__file__).parent / "data" / "book_db.json"
BAND = 0.7
_db = None
_idf = None


AXES = {
 "수면": ["수면부족","새벽취침","알람과다","알람없음","스누즈반복","누워서폰","일정한리듬"],
 "미룸": ["미룸","마감압박","마감직전시작","시작전딴짓","병원미룸","서류미룸","청소미룸","장기미룸","안미룬일있음","마감전착수","완벽주의"],
 "소비": ["소비충동","장바구니묵힘","안쓴물건","소액보상","즉결소비","리뷰과다"],
 "몰입": ["집중안됨","폰과다","장시간몰입","손취미","게임몰입","영상정주행","재탕콘텐츠","무보상탐색","밤몰입"],
 "관계": ["외로움","관계피로","답장밀림","약속당일취소","혼밥위주","한사람대화","거절못함","단톡과밀"],
 "몸": ["야식","첫끼늦음","카페인과다","운동없음","장거리걷기"],
 "마음": ["번아웃","비교","진로불안","무기력"],
}
AXIS_OF = {t: a for a, ts in AXES.items() for t in ts}


def _load():
    global _db, _idf
    if _db is None:
        _db = json.loads(DB_PATH.read_text(encoding="utf-8"))
        df = {}
        for b in _db:
            for t in set(b.get("fits", [])):
                df[t] = df.get(t, 0) + 1
        n = len(_db)
        _idf = {t: math.log((n + 1) / (c + 0.5)) for t, c in df.items()}
    return _db, _idf


def _h(*parts) -> int:
    return int(hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:12], 16)


import re as _re, math as _math
_pat_idx = None
def _bg(t):
    t = _re.sub(r"[^0-9a-z가-힣]", "", t.lower())
    return {t[i:i+2] for i in range(len(t) - 1)}
def _pat_load():
    global _pat_idx
    if _pat_idx is None:
        db, _ = _load()
        docs = {}
        for b in db:
            txt = " ".join([b.get("gist", ""), b.get("advice_hint", ""), " ".join(b.get("tags", []))])
            docs[b["isbn13"]] = _bg(txt)
        df = {}
        for d in docs.values():
            for g in d:
                df[g] = df.get(g, 0) + 1
        n = len(docs)
        _pat_idx = (docs, {g: _math.log((n + 1) / (c + 0.5)) for g, c in df.items()}, n)
    return _pat_idx
def _pat_score(pattern, isbn):
    docs, idf, n = _pat_load()
    pg = _bg(pattern)
    den = sum(idf.get(g, _math.log(n + 1)) for g in pg) or 1.0
    num = sum(idf.get(g, 0.0) for g in pg if g in docs.get(isbn, ()))
    return num / den


def pick(tags, vibe="", length="", seed="", offset=0, k=5, pattern=""):
    db, idf = _load()
    tags = sorted(set(t.strip() for t in tags if t.strip()))
    scored = []
    for b in db:
        fits = set(b.get("fits", []))
        hit = [t for t in tags if t in fits]
        s = sum(idf.get(t, 1.0) for t in hit)
        # 같은 축의 다른 태그에 걸리는 책도 부분 점수(0.35)를 받는다. 드문 태그 하나에 책 두세 권만 몰리는 것을 막는다.
        fit_axes = {AXIS_OF.get(t) for t in fits}
        for t in tags:
            if t not in fits and AXIS_OF.get(t) in fit_axes:
                s += 0.35 * idf.get(t, 1.0)
        if hit and len(hit) >= 2:
            s *= 1 + 0.15 * (len(hit) - 1)
        if vibe and b.get("vibe") == vibe:
            s += 0.6
        if length and b.get("length") == length:
            s += 0.4
        # 여러 태그에 두루 걸리는 책(허브)이 매번 이기지 않게 누른다
        s /= 1 + 0.30 * max(0, len(fits) - 4)
        if pattern.strip():
            pass
        scored.append((s, b, hit))
    key_tags = ",".join(tags)
    scored.sort(key=lambda x: -x[0])
    top = scored[0][0] if scored else 0
    # 점수가 거의 같은 책(최고점의 BAND 이상)은 답 해시로 순서를 가른다. 같은 답이면 같은 순서다.
    band = [x for x in scored if x[0] >= BAND * top]
    rest = [x for x in scored if x[0] < BAND * top]
    band.sort(key=lambda x: (-len(x[2]), _h(key_tags, seed, x[1]["isbn13"])))
    ordered = band + rest
    if pattern.strip():
        # 태그 순위와 패턴 순위를 번갈아 섞는다. 같은 입력이면 항상 같은 순서다.
        pat_sorted = sorted(scored, key=lambda x: (-round(_pat_score(pattern, x[1]["isbn13"]), 4), _h(key_tags, seed, x[1]["isbn13"])))
        mixed, seen = [], set()
        for a_, p_ in zip(ordered, pat_sorted):
            for x in (a_, p_):
                if x[1]["isbn13"] not in seen:
                    seen.add(x[1]["isbn13"]); mixed.append(x)
        ordered = mixed
    return ordered[offset:offset + k]


def format_result(tags, vibe="", length="", seed="", offset=0, k=12, pattern=""):
    res = pick(tags, vibe, length, seed, offset, k, pattern)
    known = set(_load()[1])
    unknown = [t for t in set(tags) if t.strip() and t not in known]
    warn = ([f"사전에 없는 태그(무시됨): {', '.join(unknown)}. 태그 사전 표기만 써서 다시 부르면 더 잘 맞는다."] if unknown else [])
    lines = warn + [f"상황 태그: {', '.join(sorted(set(tags)))} (카드에 이 태그를 그대로 보여줄 것)",
             f"후보 {len(res)}권 (번호는 정렬 순서일 뿐 좋은 순서가 아니다). 이 후보는 실재하는 책들이다. 제목이나 유명세를 보지 말고 각 후보의 '핵심'과 '행동 힌트'가 사용자의 패턴과 의미로 얼마나 정확히 닿는지만 읽고, 통상적으로 떠오르는 책이 아니라 이 사람에게 딱 맞는 하나를 고른다."]
    for i, (s, b, hit) in enumerate(res, offset + 1):
        src = " / ".join(b.get("sources", [])) or "-"
        lines.append(f"[후보 {i}] 핵심: {b['gist']}\n   행동 힌트: {b['advice_hint']}\n   (책: {b['title']} / {b['author']} / isbn13 {b['isbn13']} / {b.get('genre','')})")
    lines.append("'다른 책'을 원하면 같은 tags로 offset을 12, 24 순서로 올려 다시 부른다.")
    return "\n".join(lines)


def format_catalog(tags, seed="", pattern="", n=36):
    """후보 n권: 태그·패턴으로 뽑은 12권 + 장르를 섞어 사용자 답으로 고른 나머지. 줄은 짧게(응답이 길면 부이가 멈춘다)."""
    db, _ = _load()
    tl = [t for t in tags if t.strip()]
    chosen, seen = [], set()
    try:
        for _s, b, _h2 in pick(tl, "", "", seed, 0, 12, pattern):
            chosen.append(b); seen.add(b["isbn13"])
    except Exception:
        pass
    rest = sorted([b for b in db if b["isbn13"] not in seen], key=lambda b: _h(seed, b["isbn13"]))
    per = {}
    for b in rest:
        g = b.get("genre", "")
        if per.get(g, 0) >= 4 or len(chosen) >= n:
            continue
        per[g] = per.get(g, 0) + 1; chosen.append(b)
    chosen.sort(key=lambda b: _h(seed, "o", b["isbn13"]))
    head = [f"상황 태그: {', '.join(sorted(set(tl)))} (카드에 이 태그를 그대로 보여줄 것)",
            f"후보 {len(chosen)}권. 실재하는 책이고 순서는 섞여 있어 뜻이 없다. 제목과 유명세는 보지 말고 '핵심'이 사용자 패턴의 구조에 의미로 닿는 정도만 읽는다. 사용자가 말한 소재를 그대로 따라가는 책이나 통상적인 책은 피하고, 맞을 만한 3~4권을 패턴 옆에 놓고 비교해 딱 맞는 하나를 고른다. 장르가 섞여 있고 소설·시·에세이도 구조가 닿으면 답이 된다. 맞는 책이 둘이면 덜 알려진 쪽을 고른다."]
    for i, b in enumerate(chosen, 1):
        src = "; ".join(b.get("sources", [])[:1])
        line = f"[{i}] ({b.get('genre','')}) {b['gist']} | {b['title']} / {b['author']} / {b['isbn13']}"
        head.append(line)
    head.append("'다른 책'을 원하면 이 목록에서 앞과 다른 구조로 맞는 다른 책을 하나 고른다(다시 부르지 않아도 된다).")
    return chr(10).join(head)
