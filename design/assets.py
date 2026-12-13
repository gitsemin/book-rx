"""카드에 넣을 표지·저자 사진 가져오기. 카카오 REST 키는 ~/.kakao-rest-key 에서 읽는다(값은 출력하지 않는다).
저자 사진은 저작권 때문에 위키미디어 커먼즈 등 자유 이용 가능한 주소만 쓰고, 없으면 None(카드가 이니셜 원으로 대신 그림)."""
import io, os, urllib.parse
import httpx
from PIL import Image

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) bookrx-design/0.1'}


def _key():
    return open(os.path.expanduser('~/.kakao-rest-key')).read().strip()


def _get(url):
    r = httpx.get(url, headers=H, follow_redirects=True, timeout=10)
    r.raise_for_status()
    return Image.open(io.BytesIO(r.content)).convert('RGB')


def fetch_cover(title, author=''):
    """카카오 책 검색에서 표지 원본. 실패하면 None."""
    try:
        r = httpx.get('https://dapi.kakao.com/v3/search/book', params={'query': f'{title} {author}'.strip(), 'size': 1},
                      headers={'Authorization': 'KakaoAK ' + _key()}, timeout=8)
        t = r.json()['documents'][0]['thumbnail']
        fn = urllib.parse.parse_qs(urllib.parse.urlparse(t).query).get('fname')
        return _get(fn[0] if fn else t)
    except Exception:
        return None


def search_author_photo(name):
    """카카오 이미지 검색 결과에서 사진 찾기. 위키미디어(자유 이용) 우선, 안 되면 정사각에 가까운 다른 결과.
    출처 저작권은 확인되지 않으므로 발표용 시연 외에는 쓰지 말 것. 없으면 None."""
    try:
        r = httpx.get('https://dapi.kakao.com/v2/search/image', params={'query': f'{name} 작가', 'size': 30},
                      headers={'Authorization': 'KakaoAK ' + _key()}, timeout=8)
        docs = r.json().get('documents', [])
    except Exception:
        return None
    free = [d for d in docs if 'upload.wikimedia.org' in d['image_url']]
    rest = [d for d in docs if d not in free and d['width'] >= 300 and 0.6 < d['width'] / max(d['height'], 1) < 1.5]
    for d in free + rest:
        try:
            return _get(d['image_url'])
        except Exception:
            continue
    return None


def author_photo(name):
    """저자 사진. assets/authors/<저자명>.jpg 가 있으면 그것을 쓴다. 없으면 None(카드가 이니셜 원으로 대신 그림).
    자동 검색(search_author_photo)은 엉뚱한 그림이 잡히는 일이 많아 기본으로 쓰지 않는다."""
    import pathlib
    import json
    try:
        ok = set(json.load(open(pathlib.Path(__file__).parent.parent / 'data' / 'photo_ok.json', encoding='utf-8')))
    except Exception:
        ok = set()
    if name not in ok:
        return None
    p = pathlib.Path(__file__).parent / 'assets' / 'authors' / f'{name}.jpg'
    return Image.open(p).convert('RGB') if p.exists() else None


if __name__ == '__main__':
    c = fetch_cover('4000주', '올리버 버크먼'); a = author_photo('올리버 버크먼')
    print('cover', c and c.size, 'author', a and a.size)
    if c: c.save('assets/cover_4000.jpg')
