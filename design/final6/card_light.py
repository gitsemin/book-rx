"""책 처방 카드 · 라이트 버전. 레퍼런스: 따뜻한 회백 바탕, 큰 라운드 패널, 검정 큰 타이포, 그레인.
반경 규칙: 패널 64, 카드 40, 알약/원 풀라운드, 표지 6. 포인트 색은 테라코타 하나.
폰트는 font= 로 고른다(명조: kopub, noto, chosun, hanbatang / 고딕: pretendard).
"""
import io, os, sys, glob
import numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))) if 'final' in __file__ else __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from card import wrap, tw, draw_t, crop_cover

DIRS = [os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts'), r'C:\Users\USER\AppData\Local\Microsoft\Windows\Fonts', r'C:\Windows\Fonts']
NB = '\u00a0'
BG = (226, 225, 221)
PANEL = (246, 246, 243)
INK = (22, 22, 24)
MUTE = (120, 120, 122)
ACC = (205, 84, 46)
CARD = (255, 255, 254)


def fpath(name):
    for d in DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(name)


def _vf(path, w):
    def mk(sz):
        f = ImageFont.truetype(path, sz)
        try:
            f.set_variation_by_axes([w])
        except Exception:
            pass
        return f
    return mk


def _st(name):
    return lambda sz: ImageFont.truetype(fpath(name), sz)


FONTS = {
    'pretendard': (_st('Pretendard-Bold.otf'), _st('Pretendard-ExtraBold.otf')),
    'kopub': (_st('KoPubWorld Batang Medium.ttf'), _st('KoPubWorld Batang Bold.ttf')),
    'noto': (_vf(fpath('NotoSerifKR-VF.ttf'), 500), _vf(fpath('NotoSerifKR-VF.ttf'), 800)),
    'chosun': (_st('ChosunCentennial_otf.otf'), _st('ChosunCentennial_otf.otf')),
    'hanbatang': (_st('HANBatang.ttf'), _st('HANBatangB.ttf')),
}
SANS = lambda sz, w='Medium': ImageFont.truetype(fpath(f'Pretendard-{w}.otf'), sz)


def rr_mask(size, box, r, ss=4):
    m = Image.new('L', (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle([v * ss for v in box], r * ss, fill=255)
    return m.resize(size, Image.LANCZOS)


def rr(img, box, r, fill, shadow=None):
    W, H = img.size
    if shadow:
        off, blur, a = shadow
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        m = rr_mask((W, H), (box[0], box[1] + off, box[2], box[3] + off), r)
        sh.paste((40, 36, 30, a), (0, 0), m)
        sh = sh.filter(ImageFilter.GaussianBlur(blur))
        img.paste(sh, (0, 0), sh)
    img.paste(Image.new('RGB', (W, H), fill), (0, 0), rr_mask((W, H), box, r))


def person_gray(photo):
    p = photo.convert('RGB')
    a = np.asarray(p).astype(int)
    green = (a[..., 1] - np.maximum(a[..., 0], a[..., 2])) > 14
    al = Image.fromarray(((~green) * 255).astype('uint8'), 'L').filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    al = al.point(lambda v: 0 if v < 90 else (255 if v > 170 else int((v - 90) * 255 / 80)))
    g = Image.eval(p.convert('L'), lambda v: int(255 * min(max((v / 255 - 0.1) / 0.8, 0), 1)))
    return g, al


def avatar(photo, d=96):
    g, al = person_gray(photo)
    S = 4
    big = Image.new('RGB', (d * S, d * S), (206, 205, 200))
    # 얼굴 중심 (155,110) 주변 정사각 크롭
    cx, cy, half = 155, 118, 105
    box = (cx - half, cy - half, cx + half, cy + half)
    gg = g.crop(box).resize((d * S, d * S), Image.LANCZOS)
    aa = al.crop(box).resize((d * S, d * S), Image.LANCZOS)
    big.paste(Image.merge('RGB', (gg, gg, gg)), (0, 0), aa)
    m = Image.new('L', (d * S, d * S), 0)
    ImageDraw.Draw(m).ellipse([0, 0, d * S - 1, d * S - 1], fill=255)
    out = big.resize((d, d), Image.LANCZOS)
    return out, m.resize((d, d), Image.LANCZOS)


def grain(arr, amt, seed):
    rng = np.random.default_rng(seed)
    return np.clip(arr + rng.normal(0, amt, arr.shape[:2])[:, :, None], 0, 255)


def render_card(book, author, quote, diagnosis, action, side_effect, library='', fact_line='', cover=None,
                author_photo=None, ratio='4x5', keyword=None, font='kopub', cover_crop=True):
    BODY, KWF = FONTS[font]
    W = 1080; H = 1350 if ratio == '4x5' else 1080
    sq = ratio != '4x5'
    PM = 28; M = 84
    bg = np.ones((H, W, 3)) * np.array(BG)
    img = Image.fromarray(grain(bg, 3.0, 3).astype('uint8'), 'RGB')
    # 패널(그레인 포함)
    panel = Image.fromarray(grain(np.ones((H, W, 3)) * np.array(PANEL), 2.4, 5).astype('uint8'), 'RGB')
    pbox = (PM, PM, W - PM, H - PM)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.paste((60, 56, 48, 60), (0, 0), rr_mask((W, H), (PM, PM + 10, W - PM, H - PM + 10), 64))
    sh = sh.filter(ImageFilter.GaussianBlur(18)); img.paste(sh, (0, 0), sh)
    img.paste(panel, (0, 0), rr_mask((W, H), pbox, 64))
    d = ImageDraw.Draw(img)

    # ---- 헤더: 아바타 + 이름 알약
    y = 74 + 10
    if author_photo is not None:
        av, am = avatar(author_photo, 92)
        img.paste(av, (M, y), am)
        nf = SANS(21, 'SemiBold')
        label = f'{author}  ·  {book}'
        nw = int(tw(nf, label)) + 44
        pb = (M + 92 - 14, y + 26, M + 92 - 14 + nw, y + 26 + 44)
        rr(img, pb, 22, CARD, shadow=(4, 8, 45))
        d = ImageDraw.Draw(img)
        d.text((pb[0] + 22, pb[1] + 9), label, font=nf, fill=INK)
        hy = y + 92
    else:
        nf = SANS(21, 'SemiBold')
        d.text((M, y + 20), f'{author}  ·  {book}', font=nf, fill=INK)
        hy = y + 70

    # ---- 사실 한 줄
    if fact_line:
        d.text((M, hy + 26), '어제에서 읽은 것', font=SANS(19, 'SemiBold'), fill=MUTE)
        d.text((M + tw(SANS(19, 'SemiBold'), '어제에서 읽은 것') + 18, hy + 26), fact_line, font=SANS(19, 'Medium'), fill=INK)
        qtop = hy + 84
    else:
        qtop = hy + 30

    # ---- 표지 / 처방 카드 자리
    cw = 430 if not sq else 300
    if cover is not None:
        cv0 = crop_cover(cover) if cover_crop else cover
        ch = int(cw * cv0.height / cv0.width)
        cv = cv0.convert('RGB').resize((cw, ch), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 50, 2))
    else:
        ch = int(cw * 0.95); cv = Image.new('RGB', (cw, ch), (236, 238, 240))
    cx = W - M - cw
    cbot = H - PM - 56
    cy = cbot - ch

    # ---- 조언 문장(검정 명조/고딕, 키워드는 포인트색 + 굵게)
    kw = keyword if (keyword and keyword in quote) else None
    q = quote.replace(kw, kw.replace(' ', NB), 1) if kw else quote
    maxw = W - 2 * M
    limit = cy - 50
    sizes = range(104, 63, -2) if not sq else range(88, 55, -2)
    for qs in sizes:
        qf = BODY(qs); qk = KWF(qs)
        qtr = -qs * 0.012; qlh = int(qs * 1.34)
        lines = wrap(q, qf, maxw, qtr, maxlines=4)
        if lines is None or len(lines) < 3 and len(q) > 24:
            continue
        bottom = qtop + (len(lines) - 1) * qlh + qs
        if bottom <= limit:
            break
    render_card.quote_size = qs
    kws = kw.replace(' ', NB) if kw else None
    asc, desc = qf.getmetrics()
    y = qtop - int(asc * 0.14)
    for ln in lines:
        x = M
        if kws and kws in ln:
            a, _, b = ln.partition(kws)
            if a:
                x = draw_t(d, (x, y), a, qf, INK, qtr) + qtr
            x = draw_t(d, (x, y), kws.replace(NB, ' '), qk, ACC, qtr)
            if b:
                draw_t(d, (x + qf.getlength(' ') * 0.5, y), b.lstrip(), qf, INK, qtr)
        else:
            draw_t(d, (x, y), ln.replace(NB, ' '), qf, INK, qtr)
        y += qlh
    render_card.quote_end = y

    # ---- 표지(그림자 2겹, 반경 6)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.paste((60, 52, 44, 110), (0, 0), rr_mask((W, H), (cx + 14, cy + 34, cx + cw + 14, cy + ch + 34), 6))
    sh = sh.filter(ImageFilter.GaussianBlur(26)); img.paste(sh, (0, 0), sh)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.paste((60, 52, 44, 120), (0, 0), rr_mask((W, H), (cx + 4, cy + 8, cx + cw + 4, cy + ch + 8), 6))
    sh = sh.filter(ImageFilter.GaussianBlur(7)); img.paste(sh, (0, 0), sh)
    cm = rr_mask((cw, ch), (0, 0, cw, ch), 6)
    img.paste(cv, (cx, cy), cm)
    d = ImageDraw.Draw(img)

    # ---- 처방 카드(왼쪽 아래 흰 라운드 카드)
    kx0, kx1 = M, cx - 34
    ky1 = cbot - (0 if library else 0) - 62
    ky0 = max(qtop + 0, render_card.quote_end + 28)
    ky0 = min(ky0, cy + 24)
    box = (kx0, ky0, kx1, ky1)
    rr(img, box, 40, CARD, shadow=(10, 22, 40))
    d = ImageDraw.Draw(img)
    pad = 34
    pf = SANS(20, 'SemiBold')
    pw_ = int(tw(pf, '2분 처방')) + 40
    rr(img, (kx0 + pad, ky0 + pad, kx0 + pad + pw_, ky0 + pad + 40), 20, INK)
    d = ImageDraw.Draw(img)
    d.text((kx0 + pad + 20, ky0 + pad + 8), '2분 처방', font=pf, fill=(255, 255, 255))
    ay = ky0 + pad + 64
    afs = 33 if not sq else 25
    af = BODY(afs); alh = int(afs * 1.5)
    LW = kx1 - kx0 - 2 * pad
    for ln in wrap(action, af, LW, 0) or [action]:
        draw_t(d, (kx0 + pad, ay), ln, af, INK, 0); ay += alh
    render_card.action_end = ay
    # 부작용
    sf = SANS(18, 'Medium'); sfb = SANS(18, 'SemiBold')
    lab = tw(sfb, '부작용') + 12
    words = side_effect.split(' '); sl = ['']
    for w_ in words:
        cand = (sl[-1] + ' ' + w_).strip()
        avail = LW - (lab if len(sl) == 1 else 0)
        if tw(sf, cand) <= avail or not sl[-1]:
            sl[-1] = cand
        else:
            sl.append(w_)
    sy = ky1 - pad - len(sl) * 27 + 2
    d.rectangle([kx0 + pad, sy - 18, kx1 - pad, sy - 18], fill=(222, 222, 218))
    d.text((kx0 + pad, sy), '부작용', font=sfb, fill=MUTE)
    for i, ln in enumerate(sl):
        d.text((kx0 + pad + (lab if i == 0 else 0), sy + i * 27), ln, font=sf, fill=MUTE)
    render_card.overlap = ay > sy - 24

    # ---- 맨 아래: 빌릴 곳 한 줄(카드 아래)
    if library:
        d.text((M, cbot - 24), '빌릴 곳', font=SANS(18, 'SemiBold'), fill=MUTE)
        d.text((M + tw(SANS(18, 'SemiBold'), '빌릴 곳') + 16, cbot - 24), library, font=SANS(18, 'Medium'), fill=INK)

    bio = io.BytesIO(); img.save(bio, 'PNG')
    return bio.getvalue()


if __name__ == '__main__':
    from assets import fetch_cover, author_photo
    here = os.path.dirname(os.path.abspath(__file__))
    cover = fetch_cover('4000주', '올리버 버크먼'); photo = author_photo('올리버 버크먼')
    base = dict(book='4000주', author='올리버 버크먼', fact_line='알람 7개 · 어제 3시 취침',
                diagnosis='', quote='좋아하는 일은 다 끝낸 다음이 아니라, 끝나지 않는 지금 해도 된다고 이 책은 말해요.',
                keyword='끝나지 않는 지금', action='지금 켜져 있는 알람 하나를 지우고, 그 시간에 그림 낙서를 2분만 하기.',
                side_effect='할 일이 줄지 않는 걸 보고 처음엔 불안해질 수 있어요.', library='성북구립도서관 · 대출 가능',
                cover=cover, author_photo=photo)
    names = sys.argv[1:] or list(FONTS)
    for f in names:
        b = render_card(**{**base, 'font': f})
        open(os.path.join(here, f'light_{f}.png'), 'wb').write(b)
        print(f, render_card.quote_size, render_card.quote_end, render_card.action_end, render_card.overlap)
