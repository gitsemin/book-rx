"""데이터 소스. 도서관 정보나루 승인이 나면 아래 두 함수만 실제 구현으로 바꾸면 됩니다.

- tools.py는 이 파일의 함수만 부르고, 실패하면 글로 돌려줍니다.
- 카카오 책 검색 키는 환경변수 KAKAO_REST_KEY, 없으면 ~/.kakao-rest-key 파일에서 읽습니다.
"""

import os
import pathlib

import httpx

# httpx 클라이언트 생성(SSL 인증서 로드)이 이 PC에서 10초 넘게 걸려서, 시작할 때 한 번만 만든다.
_http = httpx.Client(timeout=10.0)

NOT_READY = "도서관 데이터 연결 준비 중이에요. 지금은 이 기능을 쓸 수 없어요."


def _kakao_key() -> str:
    k = os.environ.get("KAKAO_REST_KEY", "").strip()
    if k:
        return k
    p = pathlib.Path.home() / ".kakao-rest-key"
    return p.read_text(encoding="utf-8").strip() if p.exists() else ""


def kakao_book(query: str) -> dict | None:
    """카카오 책 검색에서 가장 그럴듯한 1권. 없으면 None. 키가 없거나 통신 실패면 예외."""
    key = _kakao_key()
    if not key:
        raise RuntimeError("책 검색 연결 설정이 없어요")
    r = _http.get(
        "https://dapi.kakao.com/v3/search/book",
        params={"query": query, "size": 1},
        headers={"Authorization": "KakaoAK " + key},
    )
    r.raise_for_status()
    docs = r.json().get("documents", [])
    if not docs:
        return None
    d = docs[0]
    isbns = d.get("isbn", "").split()
    isbn13 = next((i for i in isbns if len(i) == 13), isbns[-1] if isbns else "")
    return {
        "title": d.get("title", ""),
        "authors": ", ".join(d.get("authors") or []),
        "publisher": d.get("publisher", ""),
        "isbn13": isbn13,
        "summary": (d.get("contents") or "")[:150],
    }


# ---------- 공개 프록시(k-skill-proxy) + 성북구립도서관 ----------
import html as _html
import re as _re
import time as _time

_PROXY = "https://k-skill-proxy.nomadamas.org/v1/data4library"
_PROXY_FAIL = "잠시 연결이 안 돼요. 조금 뒤에 다시 해 보세요."
_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36"}
_SB_URL = "https://www.sblib.seoul.kr/library/menu/10012/program/30003/searchResultList.do"
_cache: dict = {}
_TTL = 300


def _clean_isbn(isbn13: str) -> str:
    return _re.sub(r"[^0-9Xx]", "", isbn13)


_D4L = "https://data4library.kr/api"
_D4L_PATH = {"book-detail": "srchDtlList", "libraries-by-book": "libSrchByBook", "book-exists": "bookExist"}


def _d4l_key() -> str:
    k = os.environ.get("DATA4LIBRARY_KEY", "").strip()
    if not k:
        p = pathlib.Path.home() / ".data4library-key"
        if p.exists():
            k = p.read_text(encoding="utf-8").strip()
    return k


def _proxy_get(path: str, params: dict) -> dict | None:
    """정보나루 직접 호출(키 있을 때), 안 되면 공개 프록시. 타임아웃 8초, 5분 캐시. 실패하면 None."""
    k = (path, tuple(sorted(params.items())))
    hit = _cache.get(k)
    if hit and _time.time() - hit[0] < _TTL:
        return hit[1]
    data = None
    key = _d4l_key()
    if key and path in _D4L_PATH:
        try:
            dp = {("libCode" if n == "libraryCode" else n): v for n, v in params.items()}
            r = _http.get(f"{_D4L}/{_D4L_PATH[path]}", params={**dp, "authKey": key, "format": "json"}, timeout=8.0)
            r.raise_for_status()
            data = r.json()
            if not isinstance(data, dict) or "response" not in data:
                data = None
        except Exception:
            data = None
    if data is None:
        try:
            r = _http.get(f"{_PROXY}/{path}", params=params, timeout=8.0)
            r.raise_for_status()
            data = r.json()
        except Exception:
            return None
    _cache[k] = (_time.time(), data)
    return data


def book_profile_text(isbn13: str) -> str:
    """책 소개 재료: 분류 + 정보나루 책소개(프록시) + 카카오 소개."""
    isbn = _clean_isbn(isbn13)
    if len(isbn) != 13:
        return "ISBN13(13자리 숫자)이 필요해요. 먼저 책을 확정해 ISBN을 알아 주세요."
    d = _proxy_get("book-detail", {"isbn13": isbn, "loaninfoYN": "Y"})
    book = {}
    if d:
        try:
            book = d["response"]["detail"][0]["book"]
        except Exception:
            book = {}
    desc = _re.sub(r"\s+", " ", _html.unescape(book.get("description", "") or "")).strip()
    cls = (book.get("class_nm") or "").strip()
    title = (book.get("bookname") or "").strip()
    kakao = ""
    try:
        kb = kakao_book(title or isbn)
        if kb:
            kakao = kb["summary"]
            title = title or kb["title"]
    except Exception:
        pass
    if not (desc or cls or kakao):
        return _PROXY_FAIL if d is None else "이 책의 소개 정보를 찾지 못했어요."
    lines = [f"책 소개 재료: {title or isbn}"]
    if cls:
        lines.append(f"- 분류: {cls}")
    if desc:
        lines.append(f"- 소개(정보나루): {desc[:300]}")
    if kakao:
        lines.append(f"- 소개(카카오): {kakao}")
    lines.append("- 연령대별 대출·함께 읽는 책 정보는 아직 연결되지 않았어요(없음).")
    return "\n".join(lines)


def _sb_html(isbn: str) -> str | None:
    """성북구립도서관 통합검색 HTML. 0건·실패면 None."""
    try:
        r = _http.get(_SB_URL, params={"query": isbn}, headers=_UA, timeout=8.0)
        r.raise_for_status()
    except Exception:
        return None
    text = _html.unescape(_re.sub(r"\s+", " ", _re.sub(r"<[^>]+>", " ", r.text))).strip()
    items = _re.findall(r"도서관: (\S+) 자료실: (.+?) 자료상태 : (.+?) 도서예약", text)
    if not items:
        return None
    avail = [x for x in items if x[2].startswith("대출가능")]
    lines = [f"- {lib} {room}: {st}" for lib, room, st in items[:8]]
    head = f"성북구립도서관 소장 {len(items)}건, 대출 가능 {len(avail)}건(지금 기준)."
    return head + "\n" + "\n".join(lines)


def _proxy_libs(isbn: str) -> str | None:
    """프록시로 서울 소장 도서관. 성북구 우선. 실패면 None, 0건이면 빈 문자열."""
    d = _proxy_get("libraries-by-book", {"isbn": isbn, "region": "11", "pageSize": "100"})
    if d is None:
        return None
    try:
        libs = [x["lib"] for x in d["response"]["libs"]]
    except Exception:
        return None
    if not libs:
        return ""
    sb = [l for l in libs if "성북구" in (l.get("address") or "")]
    pick = (sb[:5] if sb else libs[:5])
    where = "성북구" if sb else "서울(성북구 소장 없음, 순서 무관 5곳)"
    lines = [f"서울 공공도서관 소장 {d['response'].get('numFound', len(libs))}곳 중 {where} 안내(대출 여부는 전일 기준):"]
    for l in pick:
        st = ""
        e = _proxy_get("book-exists", {"libraryCode": l.get("libCode", ""), "isbn13": isbn})
        if e:
            try:
                res = e["response"]["result"]
                la = res.get("loanAvailable")
                st = " | 대출 " + ("가능" if la == "Y" else "불가(대출중)" if la == "N" else "확인 불가")                     if res.get("hasBook") == "Y" else " | 소장 확인 안 됨"
            except Exception:
                pass
        lines.append(f"- {l.get('libName','').strip()} ({(l.get('address') or '').strip()}) 운영 {l.get('operatingTime','-')} / 휴관 {l.get('closed','-')}{st}")
    return "\n".join(lines)


def where_to_borrow_text(isbn13: str, region_code: str) -> str:
    """1순위 성북구립도서관 HTML(지금 기준), 없거나 실패하면 프록시(서울 소장, 전일 기준)."""
    isbn = _clean_isbn(isbn13)
    if len(isbn) != 13:
        return "ISBN13(13자리 숫자)이 필요해요. 먼저 책을 확정해 ISBN을 알아 주세요."
    hit = _cache.get(("wtb", isbn))
    if hit and _time.time() - hit[0] < _TTL:
        return hit[1]
    out = _sb_html(isbn)
    if out is None:
        out = _proxy_libs(isbn)
        if out is None:
            return _PROXY_FAIL
        if out == "":
            out = "서울 공공도서관에서 이 책의 소장 정보를 찾지 못했어요."
    _cache[("wtb", isbn)] = (_time.time(), out)
    return out
