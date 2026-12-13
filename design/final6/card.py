"""책 처방 카드 v6 (디자이너 직접 작업).
레이아웃: final5/P5 (네이비 면 전체 문장 + 표지가 종이 띠 경계에 걸침). 시각 마감을 바꿈:
 - 문장: 자간 정상화(글자 충돌 제거), 본문 SemiBold + 키워드는 Black + 포인트색 글자 + 가는 밑줄(마커 블록 폐기)
 - 배경: 네이비 수직 그라데이션 + 표지 뒤 은은한 빛 + 필름 그레인, 종이 띠도 미세 그라데이션/그레인
 - 표지: 파란 띠와 월계관 영역을 잘라 흰 포스터 부분만(표지 크롭), 2겹 그림자
 - 종이 띠: 헤어라인과 짧은 포인트 선으로 위계 정리
"""
import io, os, sys
import numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))) if 'final' in __file__ else __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageFilter

UF = r'C:\Users\USER\AppData\Local\Microsoft\Windows\Fonts'
NB = '\u00a0'
NAVY_T = (12, 20, 42)
NAVY_B = (24, 38, 74)
PAPER = (233, 236, 240)
INK = (16, 26, 52)
ON_NAVY = (240, 242, 247)
MUTE_NAVY = (140, 154, 186)
MUTE_PAPER = (98, 108, 130)
ACC = (242, 132, 86)
RULE = (196, 202, 214)

FAMS = {
    'pretendard': lambda w: os.path.join(UF, f'Pretendard-{w}.otf'),
    'suit': lambda w: os.path.join(UF, f'SUIT-{ {"Regular":"Regular","Medium":"Medium","SemiBold":"SemiBold","Bold":"Bold","ExtraBold":"ExtraBold","Black":"Heavy"}[w] }.otf'),
    'paperlogy': lambda w: os.path.join(UF, f'Paperlogy-{ {"Regular":"4Regular","Medium":"5Medium","SemiBold":"6SemiBold","Bold":"7Bold","ExtraBold":"8ExtraBold","Black":"9Black"}[w] }.ttf'),
}


def make_F(fam):
    def F(sz, w='Regular'):
        return ImageFont.truetype(FAMS[fam](w), sz)
    return F


def tw(font, s, tr=0):
    return sum(font.getlength(c) + tr for c in s) - (tr if s else 0)


def draw_t(d, xy, s, font, fill, tr=0):
    x, y = xy
    for c in s:
        d.text((x, y), c, font=font, fill=fill)
        x += font.getlength(c) + tr
    return x


def wrap(s, font, maxw, tr=0, maxlines=None):
    words = s.split(' ')
    n = len(words)
    sp = font.getlength(' ') + tr

    pre = [0.0]
    for w_ in words:
        pre.append(pre[-1] + tw(font, w_, tr))

    def wlen(i, j):
        return pre[j] - pre[i] + sp * (j - i - 1)
    INF = 1e18
    K = maxlines or n
    best = [[INF] * (n + 1) for _ in range(K + 1)]
    prv = [[0] * (n + 1) for _ in range(K + 1)]
    best[0][0] = 0
    for k in range(1, K + 1):
        for j in range(1, n + 1):
            for i in range(j - 1, -1, -1):
                L = wlen(i, j)
                if L > maxw:
                    break  # 더 앞에서 시작할수록 길어지니 여기서 멈춘다
                if best[k - 1][i] >= INF:
                    continue
                cost = (maxw - L) ** 2
                if j < n:
                    if len(words[j - 1].replace(',', '')) == 1:
                        cost += (maxw * 0.6) ** 2
                    if words[j - 1].endswith(','):
                        cost -= (maxw * 0.3) ** 2
                else:
                    cost = (maxw - L) ** 2 * 0.6
                    if j - i == 1 and n > 1:
                        cost += 1e12
                if best[k - 1][i] + cost <= best[k][j]:
                    best[k][j] = best[k - 1][i] + cost; prv[k][j] = i
    cands = [(best[k][n], k) for k in range(1, K + 1) if best[k][n] < INF]
    if not cands:
        return None
    _, k = min(cands)
    lines = []; j = n
    while k > 0:
        i = prv[k][j]; lines.append(' '.join(words[i:j])); j = i; k -= 1
    return lines[::-1]


def crop_cover(cv):
    """표지에서 파란 띠(월계관·카피) 시작 위에서 잘라 흰 포스터 부분만 남긴다. 못 찾으면 그대로."""
    a = np.asarray(cv.convert('RGB')).astype(int)
    for y in range(int(cv.height * 0.45), cv.height):
        r, g, b = a[y].mean(0)
        if b - r > 60:
            return cv.crop((0, 0, cv.width, max(60, y - 2)))
    return cv


def _gradient(W, H, top, bot):
    t = np.linspace(0, 1, H)[:, None, None]
    arr = np.array(top)[None, None, :] * (1 - t) + np.array(bot)[None, None, :] * t
    return np.repeat(arr, W, axis=1)


def _grain(arr, amt, seed):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, amt, arr.shape[:2])[:, :, None]
    return np.clip(arr + n, 0, 255)


def author_arch(photo, aw=300, ah=240, pop=44, accent=(232, 116, 70), sc=1.28):
    """초록 배경 사진을 키잉해 흑백 인물만 따고, 포인트색 아치 앞에 세운다. 머리는 아치 위로 살짝 튀어나온다."""
    p = photo.convert('RGB')
    a = np.asarray(p).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = (g - np.maximum(r, b)) > 14
    alpha = Image.fromarray(((~green) * 255).astype('uint8'), 'L')
    alpha = alpha.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    alpha = alpha.point(lambda v: 0 if v < 90 else (255 if v > 170 else int((v - 90) * 255 / 80)))
    gray = p.convert('L')
    gray = Image.eval(gray, lambda v: int(255 * (min(max((v / 255 - 0.12) / 0.78, 0), 1) ** 1.05)))
    pw, ph = int(p.width * sc), int(p.height * sc)
    gray = gray.resize((pw, ph), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.4, 70, 2))
    alpha = alpha.resize((pw, ph), Image.LANCZOS)
    person = Image.merge('RGBA', (gray, gray, gray, alpha))
    H2 = ah + pop
    layer = Image.new('RGBA', (aw, H2), (0, 0, 0, 0))
    m = Image.new('L', (aw * 4, H2 * 4), 0)
    md = ImageDraw.Draw(m)
    md.rectangle([0, (pop + aw // 2) * 4, aw * 4, H2 * 4], fill=255)
    md.pieslice([0, pop * 4, aw * 4, (pop + aw) * 4], 180, 360, fill=255)
    arch_m = m.resize((aw, H2), Image.LANCZOS)
    solid = Image.new('RGBA', (aw, H2), accent + (255,))
    layer.paste(solid, (0, 0), arch_m)
    # 인물: 아래 정렬, 가로 가운데(얼굴 중심 약간 왼쪽 보정)
    px = (aw - pw) // 2 + 6
    py = H2 - ph + 4
    pl = Image.new('RGBA', (aw, H2), (0, 0, 0, 0))
    pl.paste(person, (px, py), person)
    allow = Image.new('L', (aw * 4, H2 * 4), 0)
    ad = ImageDraw.Draw(allow)
    ad.rectangle([0, 0, aw * 4, (pop + aw // 2) * 4], fill=255)
    ad.rectangle([0, (pop + aw // 2) * 4, aw * 4, H2 * 4], fill=255)
    allow = allow.resize((aw, H2), Image.LANCZOS)
    pa = pl.split()[3]
    from PIL import ImageChops
    pl.putalpha(ImageChops.multiply(pa, allow))
    layer = Image.alpha_composite(layer, pl)
    return layer


def render_card(book, author, quote, diagnosis, action, side_effect, library='', fact_line='', cover=None,
                author_photo=None, ratio='4x5', keyword=None, font='pretendard', cover_crop=True):
    F = make_F(font)
    W = 1080; H = 1350 if ratio == '4x5' else 1080
    sq = ratio != '4x5'
    M = 68

    # ---- 표지
    if cover is not None:
        cv0 = crop_cover(cover) if cover_crop else cover
        cw = 560 if not sq else 400
        ch = int(cw * cv0.height / cv0.width)
        cv = cv0.convert('RGB').resize((cw, ch), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 50, 2))
    else:
        cw = 560 if not sq else 400
        ch = int(cw * 0.95); cv = Image.new('RGB', (cw, ch), (236, 238, 240))
    cx = W - M - cw
    cbot = H - M
    cy = cbot - ch
    SPLIT = cy + int(ch * 0.30)

    # ---- 배경: 네이비 그라데이션 + 빛 + 그레인, 종이 띠
    navy = _gradient(W, SPLIT, NAVY_T, NAVY_B)
    yy, xx = np.mgrid[0:SPLIT, 0:W]
    gcx, gcy = cx + cw * 0.5, cy + ch * 0.1
    glow = np.exp(-(((xx - gcx) / 420) ** 2 + ((yy - gcy) / 360) ** 2))[:, :, None]
    navy = navy + glow * np.array([22, 34, 70])[None, None, :] * 0.9
    navy = _grain(navy, 2.6, 7)
    paper = _gradient(W, H - SPLIT, (238, 240, 244), (226, 230, 236))
    paper = _grain(paper, 2.0, 11)
    img = Image.fromarray(np.vstack([navy, paper]).astype('uint8'), 'RGB')

    # ---- 표지 그림자 2겹(네이비 틴트) + 표지 + 1px 안쪽 경계
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rectangle([cx + 6, cy + 14, cx + cw + 6, cy + ch + 14], fill=(6, 12, 30, 150))
    sh1 = sh.filter(ImageFilter.GaussianBlur(10))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([cx + 22, cy + 46, cx + cw + 22, cy + ch + 46], fill=(6, 12, 30, 120))
    sh2 = sh.filter(ImageFilter.GaussianBlur(34))
    img.paste(sh2, (0, 0), sh2); img.paste(sh1, (0, 0), sh1)
    img.paste(cv, (cx, cy))
    d = ImageDraw.Draw(img)
    d.rectangle([cx, cy, cx + cw - 1, cy + ch - 1], outline=(255, 255, 255, 0))

    # ---- 저자 얼굴: 포인트색 아치 앞 흑백 인물, 문장 아래 빈 네이비 자리에 종이 띠 위로 세운다
    if author_photo is not None and not sq:
        aw_, ah_, pop_ = (300, 232, 32) if not sq else (230, 170, 36)
        al = author_arch(author_photo, aw_, ah_, pop_)
        ax = M
        ay = SPLIT - ah_ - pop_
        shd = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(shd).rectangle([ax + 4, ay + pop_ + 30, ax + aw_ - 4, SPLIT + 6], fill=(6, 12, 30, 90))
        shd = shd.filter(ImageFilter.GaussianBlur(18))
        img.paste(shd, (0, 0), shd)
        img.paste(al, (ax, ay), al)
        d = ImageDraw.Draw(img)

    # ---- 맨 위: 사실 한 줄
    y = M
    if fact_line:
        lf = F(19, 'SemiBold')
        d.rectangle([M, y + 9, M + 22, y + 11], fill=ACC)
        x = draw_t(d, (M + 36, y), '어제에서 읽은 것', lf, MUTE_NAVY, 1.2)
        draw_t(d, (x + 20, y), fact_line, F(19, 'Medium'), ON_NAVY, 0)
        qtop = y + 76
    else:
        qtop = y + 12

    # ---- 조언 문장
    kw = keyword if (keyword and keyword in quote) else None
    q = quote.replace(kw, kw.replace(' ', NB), 1) if kw else quote
    maxw = W - 2 * M
    limit = cy - 44
    sizes = range(128, 83, -2) if not sq else range(112, 71, -2)
    qf_body = None
    for qs in sizes:
        qf = F(qs, 'SemiBold'); qfk = F(qs, 'Black')
        qtr = -qs * 0.018; qlh = int(qs * 1.2)
        lines = wrap(q, qfk if False else qf, maxw, qtr, maxlines=4)
        if lines is None or len(lines) < 3 and len(q) > 24:
            continue
        asc, desc = qf.getmetrics()
        bottom = qtop + (len(lines) - 1) * qlh + int(asc * 0.98)
        ok = True
        for i, ln in enumerate(lines):
            ly1 = qtop + i * qlh + int(asc * 0.98)
            if ly1 > limit and M + tw(qf, ln, qtr) + 16 > cx - 36:
                ok = False
        if ok and bottom <= SPLIT - 40:
            break
    render_card.quote_size = qs
    asc, desc = qf.getmetrics()
    kws = kw.replace(' ', NB) if kw else None
    y = qtop - int(asc * 0.16)
    for ln in lines:
        x = M
        if kws and kws in ln:
            a, _, b = ln.partition(kws)
            if a:
                x = draw_t(d, (x, y), a, qf, ON_NAVY, qtr) + qtr
            kx0 = x
            x = draw_t(d, (x, y), kws.replace(NB, ' '), qfk, ACC, qtr)
            ub = y + asc + int(desc * 0.62)
            d.rectangle([kx0, ub, x, ub + max(4, qs // 22)], fill=ACC)
            if b:
                draw_t(d, (x + qf.getlength(' ') * 0.55, y), b.lstrip(' ') if b.startswith(' ') else b, qf, ON_NAVY, qtr)
        else:
            draw_t(d, (x, y), ln.replace(NB, ' '), qf, ON_NAVY, qtr)
        y += qlh
    render_card.quote_end = y - qlh + int(asc * 1.14)

    # ---- 종이 띠: 2분 처방
    LW = cx - 40 - M
    y = SPLIT + (40 if not sq else 30)
    d.rectangle([M, y, M + 30, y + 3], fill=ACC)
    y += 18
    draw_t(d, (M, y), '2분 처방', F(20, 'SemiBold'), MUTE_PAPER, 1.5)
    y += 38
    afs = 29 if not sq else 26
    af = F(afs, 'Bold'); alh = int(afs * 1.5)
    for ln in wrap(action, af, LW, -0.3) or [action]:
        draw_t(d, (M, y), ln, af, INK, -0.3); y += alh
    render_card.action_end = y

    # ---- 맨 아래: 헤어라인 + 부작용(최대 2줄) + 책 정보
    fs = 18
    sf = F(fs, 'Medium'); sfb = F(fs, 'SemiBold')
    by = cbot - 19
    lab_w = tw(sfb, '부작용', 1.2) + 14
    words = side_effect.split(' '); se_lines = ['']; 
    for w_ in words:
        cur = se_lines[-1]; cand = (cur + ' ' + w_).strip()
        avail = LW - (lab_w if len(se_lines) == 1 else 0)
        if tw(sf, cand) <= avail or not cur:
            se_lines[-1] = cand
        else:
            se_lines.append(w_)
    nl = len(se_lines)
    sy = by - 28 - 36 - (nl - 1) * 28
    d.rectangle([M, sy - 22, M + LW, sy - 22], fill=RULE)
    draw_t(d, (M, sy), '부작용', sfb, MUTE_PAPER, 1.2)
    for i, ln in enumerate(se_lines):
        draw_t(d, (M + (lab_w if i == 0 else 0), sy + i * 28), ln, sf, MUTE_PAPER, 0)
    if library:
        x = draw_t(d, (M, by - 28), book, F(19, 'Bold'), INK, 0)
        draw_t(d, (x + 16, by - 28), author, sf, MUTE_PAPER, 0)
        draw_t(d, (M, by), library, sf, MUTE_PAPER, 0)
    else:
        x = draw_t(d, (M, by), book, F(19, 'Bold'), INK, 0)
        draw_t(d, (x + 16, by), author, sf, MUTE_PAPER, 0)
    render_card.overlap = render_card.action_end > sy - 40

    bio = io.BytesIO(); img.save(bio, 'PNG')
    return bio.getvalue()


if __name__ == '__main__':
    from assets import fetch_cover, author_photo
    here = os.path.dirname(os.path.abspath(__file__))
    cover = fetch_cover('4000주', '올리버 버크먼'); photo = author_photo('올리버 버크먼')
    kw = dict(book='4000주', author='올리버 버크먼', fact_line='알람 7개 · 어제 3시 취침',
              diagnosis='알람은 늘 맞춰 두면서 방 청소와 치과는 미루고, 8900원짜리 야식 떡볶이에서 제일 행복해하는 사람이에요.',
              quote='좋아하는 일은 다 끝낸 다음이 아니라, 끝나지 않는 지금 해도 된다고 이 책은 말해요.', keyword='끝나지 않는 지금',
              action='지금 켜져 있는 알람 하나를 지우고, 그 시간에 그림 낙서를 2분만 하기.',
              side_effect='할 일이 줄지 않는 걸 보고 처음엔 불안해질 수 있어요.', library='성북구립도서관 · 대출 가능',
              cover=cover, author_photo=photo)
    variants = {'sample.png': {}, 'sample_suit.png': {'font': 'suit'}, 'sample_paperlogy.png': {'font': 'paperlogy'},
                'sample_nolib.png': {'library': ''}, 'sample_nofact.png': {'fact_line': ''},
                'sample_nokeyword.png': {'keyword': None}, 'sample_1x1.png': {'ratio': '1x1'}}
    sel = sys.argv[1:] or list(variants)
    for fn in sel:
        b = render_card(**{**kw, **variants[fn]})
        open(os.path.join(here, fn), 'wb').write(b)
        print(fn, 'qs', render_card.quote_size, 'quote_end', render_card.quote_end, 'action_end', render_card.action_end, 'overlap', render_card.overlap)
