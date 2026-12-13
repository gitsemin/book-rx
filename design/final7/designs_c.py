from lib import *
from designs_a import label

BURG, RED, CREAM, PINK, DRED = (122, 8, 12), (172, 14, 20), (255, 246, 236), (252, 228, 216), (132, 10, 14)


def ticket_mask(box, sep, r=20, nr=15):
    x0, y0, x1, y1 = box
    m = rr_mask(box, r)
    cut = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(cut)
    for yy in (y0, y1):
        d.ellipse([sep - nr, yy - nr, sep + nr, yy + nr], fill=255)
    cut = cut.filter(ImageFilter.GaussianBlur(0.6))
    return ImageChops.subtract(m, cut)


def dashed_v(cv, x, y0, y1, col, dash=9, gap=7):
    y = y0 + 22
    while y < y1 - 22:
        cv.rect([x, y, x, min(y + dash, y1 - 22)], col)
        y += dash + gap


def barcode_v(cv, x0, x1, y0, y1, col, seed=3):
    rng = np.random.default_rng(seed)
    y = y0
    while y < y1:
        t = int(rng.integers(2, 9)); g = int(rng.integers(2, 7))
        cv.rect([x0, y, x1, min(y + t, y1)], col)
        y += t + g


def vtext(cv, x, y, s, font, fill, tr=0.5):
    w = int(tw(font, s, tr)) + 4
    h = font.size + 12
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    xx = 0
    for ch in s:
        d.text((xx, 2), ch, font=font, fill=tuple(fill) + (255,))
        xx += font.getlength(ch) + tr
    r = im.rotate(90, expand=True)
    cv.img.paste(r, (x, y), r); cv.refresh()


def outline_pill(cv, box, col, lw=2, r=None):
    x0, y0, x1, y1 = box
    r = r or (y1 - y0) // 2
    cv.fill(ImageChops.subtract(rr_mask(box, r), rr_mask((x0 + lw, y0 + lw, x1 - lw, y1 - lw), max(1, r - lw))), col)



def stub_face(cv, c, tb, sep, ticket_col=RED):
    """티켓 오른쪽 칸: 저자 얼굴 + 이름."""
    x0, x1 = sep + 24, tb[2] - 24
    bw = x1 - x0
    box = (x0, tb[1] + 22, x1, tb[1] + 22 + bw)
    m = rr_mask(box, 18)
    pr = person_tint(c, (bw, bw), (84, 4, 8), (255, 226, 214), 1.0, crop=person_box(c))
    tile = Image.new('RGB', (W, H), (92, 6, 10))
    tile.paste(pr, (box[0], box[1]), pr)
    cv.put(tile, (0, 0), m)
    cv.text_center((x0 + x1) // 2, box[3] + 10, c['author'], sans(17, 'SemiBold'), (255, 214, 204))


def attrib(cv, c, x, y, w, align='l', col=DRED):
    f = sans(21, 'SemiBold')
    s_ = '— ' + c['author']
    if align == 'c':
        cv.text_center(x + w // 2, y, s_, f, col, 1)
    else:
        cv.text((x, y), s_, f, col, 1)

# ───────────────────────── 21 버건디 + 크림 패널 + 거대 제목 위의 표지 + 티켓
def d21(c):
    cv = Canvas(BURG, 3.0, 21)
    cv.gradient((132, 10, 14), (108, 6, 10))
    px0, py0, px1, py1 = 80, 60, 1000, 1290
    cv.shadow(rr_mask((px0, py0, px1, py1), 6), (20, 0, 0), 0.4, 30, (0, 16))
    cv.rrect((px0, py0, px1, py1), 6, CREAM)
    # 내비
    cv.text((px0 + 44, py0 + 36), '책 처방', noto(20, 700), DRED, 1)
    cv.text_right(px1 - 44, py0 + 40, c['user_name'] + '님을 위한', sans(17, 'Medium'), DRED, 1)
    # 거대 제목
    t = c['book']
    for fs_ in range(380, 160, -10):
        f = noto(fs_, 700)
        if tw(f, t, -fs_ * 0.03) <= px1 - px0 - 60:
            break
    wt = tw(f, t, -fs_ * 0.03)
    cv.text(((W - wt) / 2, py0 + 40), t, f, RED, -fs_ * 0.03)
    im = cover_img(c, 270, crop=False)
    cv.cover(im, (W // 2 - 135, 346), (60, 0, 0), 0.5, 26, (8, 24))
    # 알약
    pb = (W // 2 - 150, 566, W // 2 + 150, 612)
    ye, _, _ = quote_block(cv, c, px0 + 90, 760, px1 - px0 - 180, 124, 'noto', DRED, RED, 'underline', sizes=range(42, 28, -2), align='c', maxlines=3, lh=1.34)
    attrib(cv, c, px0 + 90, ye + 10, px1 - px0 - 180, 'c')
    # 티켓
    tb = (px0 + 50, 938, px1 - 50, 1142)
    sep = px1 - 50 - 200
    cv.shadow(ticket_mask(tb, sep), (60, 0, 0), 0.3, 18, (0, 12))
    cv.fill(ticket_mask(tb, sep), RED)
    dashed_v(cv, sep, tb[1], tb[3], (255, 200, 190))
    cv.text((tb[0] + 34, tb[1] + 30), '2분 처방', sans(22, 'SemiBold'), (255, 214, 204), 1)
    para(cv, tb[0] + 34, tb[1] + 72, c['action'], noto(30, 500), CREAM, sep - tb[0] - 68, 42, 0, 3)
    stub_face(cv, c, tb, sep)
    # 아웃라인 카드
    ob = (px0 + 50, 1160, px1 - 50, 1262)
    outline_pill(cv, ob, DRED, 2, 20)
    label(cv, ob[0] + 34, ob[1] + 18, '부작용', RED, 17)
    para(cv, ob[0] + 34, ob[1] + 46, c['side_effect'], sans(20, 'Medium'), DRED, 360, 30, 0, 2)
    label(cv, ob[0] + 460, ob[1] + 18, '빌릴 곳', RED, 17)
    para(cv, ob[0] + 460, ob[1] + 46, c['library'], sans(20, 'Medium'), DRED, 300, 30, 0, 2)
    return cv



def _d21_side(c, side, seed):
    cv = Canvas(BURG, 3.0, seed)
    cv.gradient((132, 10, 14), (108, 6, 10))
    px0, py0, px1, py1 = 80, 60, 1000, 1290
    cv.shadow(rr_mask((px0, py0, px1, py1), 6), (20, 0, 0), 0.4, 30, (0, 16))
    cv.rrect((px0, py0, px1, py1), 6, CREAM)
    cv.text((px0 + 44, py0 + 36), '책 처방', noto(20, 700), DRED, 1)
    cv.text_right(px1 - 44, py0 + 40, c['user_name'] + '님을 위한', sans(17, 'Medium'), DRED, 1)
    t = c['book']
    for fs_ in range(380, 160, -10):
        f = noto(fs_, 700)
        if tw(f, t, -fs_ * 0.03) <= px1 - px0 - 60:
            break
    wt = tw(f, t, -fs_ * 0.03)
    cv.text(((W - wt) / 2, py0 + 40), t, f, RED, -fs_ * 0.03)
    cw = 290
    im = cover_img(c, cw)
    cx = px0 + 60 if side == 'l' else px1 - 60 - cw
    cy = 380
    cv.cover(im, (cx, cy), (60, 0, 0), 0.5, 26, (8, 24))
    qx = px0 + 60 + cw + 44 if side == 'l' else px0 + 60
    qw = px1 - px0 - 120 - cw - 44
    ye, _, _ = quote_block(cv, c, qx, 450, qw, cy + im.height - 450 - 46, 'noto', DRED, RED, 'underline', sizes=range(52, 30, -2), align='l', maxlines=7, lh=1.38)
    attrib(cv, c, qx, cy + im.height - 34, qw, 'l')
    ty = cy + im.height + 44
    tb = (px0 + 50, ty, px1 - 50, ty + 232)
    sep = px1 - 50 - 230
    cv.shadow(ticket_mask(tb, sep), (60, 0, 0), 0.3, 18, (0, 12))
    cv.fill(ticket_mask(tb, sep), RED)
    dashed_v(cv, sep, tb[1], tb[3], (255, 200, 190))
    cv.text((tb[0] + 34, tb[1] + 28), '2분 처방', sans(22, 'SemiBold'), (255, 214, 204), 1)
    para(cv, tb[0] + 34, tb[1] + 80, c['action'], noto(32, 500), CREAM, sep - tb[0] - 68, 46, 0, 3)
    stub_face(cv, c, tb, sep)
    ob = (px0 + 50, tb[3] + 22, px1 - 50, py1 - 30)
    outline_pill(cv, ob, DRED, 2, 20)
    label(cv, ob[0] + 34, ob[1] + 22, '부작용', RED, 17)
    para(cv, ob[0] + 34, ob[1] + 50, c['side_effect'], sans(20, 'Medium'), DRED, 360, 30, 0, 3)
    label(cv, ob[0] + 460, ob[1] + 22, '빌릴 곳', RED, 17)
    para(cv, ob[0] + 460, ob[1] + 50, c['library'], sans(20, 'Medium'), DRED, 300, 30, 0, 2)
    return cv


def d21b(c): return _d21_side(c, 'l', 211)
def d21c(c): return _d21_side(c, 'r', 212)


# ───────────────────────── 22 크림 바탕 + 큰 버건디 티켓(명언)
def d22(c):
    cv = Canvas(CREAM, 2.4, 22)
    cv.gradient((255, 248, 239), (250, 238, 226))
    cv.text((70, 62), '책 처방', noto(24, 700), DRED, 1)
    cv.text_right(W - 70, 66, c['user_name'] + '님을 위한', sans(18, 'Medium'), DRED, 1)
    tb = (50, 120, 1030, 800)
    sep = 1030 - 190
    cv.shadow(ticket_mask(tb, sep, 26, 22), (60, 0, 0), 0.35, 28, (0, 18))
    cv.fill(ticket_mask(tb, sep, 26, 22), RED)
    dashed_v(cv, sep, tb[1], tb[3], (255, 196, 186), 11, 8)
    cv.text((90, 160), '명언', sans(19, 'SemiBold'), (255, 206, 196), 2)
    quote_block(cv, c, 90, 214, sep - 90 - 50, 520, 'noto', CREAM, (255, 226, 150), 'color', sizes=range(66, 36, -2), maxlines=7, lh=1.36)
    barcode_v(cv, sep + 76, sep + 128, tb[1] + 50, tb[3] - 50, (34, 0, 2), 5)
    vtext(cv, sep + 138, tb[1] + 54, c['author'] + ' · ' + c['book'], sans(19, 'SemiBold'), (255, 206, 196))
    im = cover_img(c, 320)
    cv.cover(im, (90, 640), (60, 0, 0), 0.5, 28, (8, 26))
    x = 90 + 320 + 50
    outline_pill(cv, (x, 860, x + 190, 906), DRED, 2)
    cv.text_center(x + 95, 871, '2분 처방', sans(19, 'SemiBold'), DRED, 1.5)
    para(cv, x, 936, c['action'], noto(34, 500), DRED, W - x - 70, 50, 0, 4)
    outline_pill(cv, (x, 1170, W - 70, 1262), DRED, 2, 18)
    cv.text((x + 28, 1186), c['side_effect'], sans(19, 'Medium'), DRED) if tw(sans(19, 'Medium'), c['side_effect']) < W - 70 - x - 56 else para(cv, x + 28, 1184, c['side_effect'], sans(18, 'Medium'), DRED, W - 70 - x - 56, 27, 0, 2)
    return cv


# ───────────────────────── 23 버건디 전면 + 인물 아치창 + 크림 글자
def d23(c):
    cv = Canvas(BURG, 3.0, 23)
    cv.gradient((136, 10, 14), (96, 4, 8))
    cv.glow(540, 330, 520, 420, (176, 24, 28), 0.7)
    t = '책 처방'
    for fs_ in range(260, 120, -10):
        f = noto(fs_, 700)
        if tw(f, t, -fs_ * 0.02) <= W - 140:
            break
    cv.text((70, 60), t, f, (200, 40, 40), -fs_ * 0.02)
    # 인물 아치창
    ab = (640, 230, 1010, 830)
    m = arch_mask(ab)
    pr = person_tint(c, (560, 466), (70, 4, 8), (255, 226, 214), 1.0)
    tile = Image.new('RGB', (W, H), (96, 6, 10)); tile.paste(pr, (560, 830 - 466 + 6), pr)
    cv.shadow(m, (30, 0, 0), 0.4, 26, (0, 16))
    cv.put(tile, (0, 0), m)
    im = cover_img(c, 300, crop=True)
    cv.cover(im, (400, 420), (30, 0, 0), 0.6, 30, (10, 28))
    cv.text((70, 262), c['user_name'] + '님을 위한', sans(21, 'Medium'), (255, 214, 204), 1)
    cv.text((70, 304), c['author'], noto(34, 700), CREAM)
    cv.text((70, 354), '「' + c['book'] + '」', sans(21, 'Medium'), (255, 214, 204))
    quote_block(cv, c, 70, 900, 940, 270, 'noto', CREAM, (255, 226, 150), 'color', sizes=range(60, 36, -2), maxlines=4, lh=1.36)
    outline_pill(cv, (70, 1190, 330, 1240), (255, 214, 204), 2)
    cv.text_center(200, 1203, '2분 처방', sans(19, 'SemiBold'), (255, 214, 204), 1.5)
    para(cv, 360, 1194, c['action'], sans(22, 'SemiBold'), CREAM, 650, 32, 0, 2)
    return cv


ALL_C = dict(d21=d21, d21b=d21b, d21c=d21c, d22=d22, d23=d23)
