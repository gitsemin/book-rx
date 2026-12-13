from lib import *
from designs_a import label
from designs_c import vtext


def face(cv, c, box, dark, light, fill, shape='rr', r=16, shadow=None):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    m = ell_mask(box) if shape == 'circle' else rr_mask(box, r)
    pr = person_tint(c, (w, h), dark, light, 1.0, crop=person_box(c))
    tile = Image.new('RGB', (W, H), fill); tile.paste(pr, (x0, y0), pr)
    if shadow:
        cv.shadow(m, shadow, 0.3, 12, (0, 8))
    cv.put(tile, (0, 0), m)


def chip(cv, x, y, s, font, fg, bg=None, line=None, pad=22, h=46, tr=1.0, right=False):
    w = int(tw(font, s, tr)) + pad * 2
    if right:
        x = x - w
    box = (x, y, x + w, y + h)
    if bg:
        cv.rrect(box, h // 2, bg)
    if line:
        cv.fill(ImageChops.subtract(rr_mask(box, h // 2), rr_mask((x + 2, y + 2, x + w - 2, y + h - 2), h // 2 - 2)), line)
    cv.text((x + pad, y + (h - font.size) // 2 - 3), s, font, fg, tr)
    return w


# ───────── 28 칩 헤더 + 표지 오른쪽 + 파란 처방 패널
def d28(c):
    BL, INK, MU = (37, 82, 252), (22, 22, 26), (122, 124, 132)
    cv = Canvas((246, 246, 244), 2.0, 28)
    chip(cv, 70, 62, '책 처방', sans(22, 'Bold'), (255, 255, 255), bg=BL)
    chip(cv, W - 70, 62, c['user_name'] + '님을 위한', sans(20, 'Medium'), INK, line=(190, 192, 198), right=True)
    cw = 440
    im = cover_img(c, cw)
    cx, cy = W - 70 - cw, 170
    cv.cover(im, (cx, cy), (40, 50, 90), 0.35, 26, (8, 22))
    qw = cx - 44 - 70
    cv.text((70, cy + 4), '명언', sans(18, 'SemiBold'), BL, 2)
    quote_block(cv, c, 70, cy + 44, qw, 330, 'sans', INK, BL, 'color', sizes=range(52, 30, -2), maxlines=8, weights=('SemiBold', 'ExtraBold'), lh=1.34)
    fb = (70, cy + im.height - 132, 70 + 132, cy + im.height)
    face(cv, c, fb, (14, 34, 130), (232, 238, 255), (30, 66, 214), 'circle')
    cv.text((70 + 156, cy + im.height - 100), '— ' + c['author'], sans(24, 'Bold'), INK)
    cv.text((70 + 156, cy + im.height - 62), c['book'], sans(19, 'Medium'), MU)
    py0 = cy + im.height + 40
    cv.rrect((70, py0, W - 70, py0 + 260), 34, BL)
    label(cv, 110, py0 + 36, '2분 처방', (190, 208, 255), 19)
    para(cv, 110, py0 + 76, c['action'], sans(32, 'SemiBold'), (255, 255, 255), 560, 46, 0, 3)
    cv.rect([730, py0 + 40, 730, py0 + 220], (110, 140, 255))
    label(cv, 770, py0 + 36, '부작용', (190, 208, 255), 19)
    para(cv, 770, py0 + 76, c['side_effect'], sans(21, 'Medium'), (235, 240, 255), 220, 32, 0, 5)
    yb = py0 + 300
    label(cv, 70, yb, '어제에서 읽은 것', MU, 18)
    cv.text((70, yb + 32), c['fact_line'], sans(24, 'SemiBold'), INK)
    label(cv, 560, yb, '빌릴 곳', MU, 18)
    cv.text((560, yb + 32), c['library'], sans(24, 'SemiBold'), INK)
    return cv


# ───────── 29 웜그레이 + 흰 라운드 패널 + 타일
def d29(c):
    INK, MU, AC = (30, 36, 38), (126, 130, 128), (14, 122, 110)
    cv = Canvas((231, 229, 224), 2.2, 29)
    cv.shadow(rr_mask((60, 52, 1020, 124), 36), (60, 56, 40), 0.12, 14, (0, 8))
    cv.rrect((60, 52, 1020, 124), 36, (250, 249, 246))
    cv.circle(100, 88, 8, AC)
    cv.text((124, 71), '책 처방', sans(24, 'Bold'), INK, 1)
    cv.text_right(990, 74, c['user_name'] + '님을 위한', sans(20, 'Medium'), MU)
    pb = (60, 148, 1020, 800)
    cv.shadow(rr_mask(pb, 40), (60, 56, 40), 0.14, 22, (0, 12))
    cv.rrect(pb, 40, (250, 249, 246))
    cw = 340
    im = cover_img(c, cw)
    cv.cover(im, (104, 190), (60, 56, 40), 0.3, 22, (6, 16))
    x = 104 + cw + 46
    cv.text((x, 196), '명언', sans(18, 'SemiBold'), AC, 2)
    ye, _, _ = quote_block(cv, c, x, 236, 1020 - 44 - x, 360, 'kopub', INK, AC, 'marker', sizes=range(54, 32, -2), maxlines=8, weights=('Medium', 'Bold'), lh=1.36)
    face(cv, c, (x, 190 + im.height - 100, x + 100, 190 + im.height), (24, 52, 50), (226, 240, 234), (58, 96, 90), 'circle')
    cv.text((x + 124, 190 + im.height - 80), '— ' + c['author'], sans(24, 'Bold'), INK)
    cv.text((x + 124, 190 + im.height - 44), c['book'], sans(19, 'Medium'), MU)
    ty = 826
    cw3 = (960 - 2 * 20) // 3
    for i, (lab, txt, f) in enumerate([('어제에서 읽은 것', c['fact_line'], sans(24, 'SemiBold')), ('2분 처방', c['action'], kopub(27, 'Medium')), ('부작용', c['side_effect'], sans(22, 'Medium'))]):
        xx = 60 + i * (cw3 + 20)
        hl = lab == '2분 처방'
        cv.shadow(rr_mask((xx, ty, xx + cw3, ty + 330), 30), (60, 56, 40), 0.1, 16, (0, 8))
        cv.rrect((xx, ty, xx + cw3, ty + 330), 30, AC if hl else (250, 249, 246))
        label(cv, xx + 28, ty + 30, lab, (200, 240, 232) if hl else MU, 18)
        para(cv, xx + 28, ty + 72, txt, f, (255, 255, 255) if hl else INK, cw3 - 56, int(f.size * 1.5), 0, 7)
    cv.rrect((60, ty + 350, 1020, ty + 350 + 74), 37, INK)
    cv.text((96, ty + 350 + 21), '빌릴 곳', sans(18, 'SemiBold'), (150, 160, 158), 1.2)
    cv.text((200, ty + 350 + 18), c['library'], sans(24, 'Medium'), (240, 244, 242))
    return cv


# ───────── 30 꽉 찬 상단 블록 + 표지가 경계에 걸침
def d30(c):
    GN, CR, INK, MU, AC = (58, 80, 66), (240, 238, 229), (34, 48, 40), (120, 132, 118), (86, 120, 84)
    cv = Canvas(CR, 2.4, 30)
    cv.rect([0, 0, W, 560], GN)
    cv.glow(540, 300, 520, 300, (84, 112, 92), 0.6)
    cv.text((70, 56), '책 처방', noto(28, 700), CR, 2)
    cv.text_right(W - 70, 62, c['user_name'] + '님을 위한', sans(20, 'Medium'), (190, 208, 190))
    cw = 340
    im = cover_img(c, cw)
    cv.cover(im, (W // 2 - cw // 2, 120), (14, 30, 20), 0.5, 28, (8, 24))
    qy = 120 + im.height + 34
    ye, _, _ = quote_block(cv, c, 110, qy, W - 220, 170, 'noto', INK, AC, 'underline', sizes=range(46, 30, -2), align='c', maxlines=3, lh=1.36)
    ay = ye + 36
    fx = W // 2 - 190
    face(cv, c, (fx, ay, fx + 72, ay + 72), (38, 54, 42), (228, 234, 216), (62, 84, 66), 'circle')
    cv.text((fx + 92, ay + 6), '— ' + c['author'], sans(24, 'Bold'), INK)
    cv.text((fx + 92, ay + 42), c['book'], sans(19, 'Medium'), MU)
    y0 = ay + 124
    cv.rect([70, y0, W - 70, y0], (200, 208, 192))
    col = (W - 140 - 2 * 36) // 3
    for i, (lab, txt, f) in enumerate([('어제에서 읽은 것', c['fact_line'], sans(23, 'SemiBold')), ('2분 처방', c['action'], noto(29, 500)), ('부작용', c['side_effect'], sans(24, 'Medium'))]):
        xx = 70 + i * (col + 36)
        label(cv, xx, y0 + 28, lab, AC if lab == '2분 처방' else MU, 18)
        para(cv, xx, y0 + 64, txt, f, INK if lab != '부작용' else MU, col, int(f.size * 1.5), 0, 6)
    cv.text((70, 1236), '빌릴 곳   ' + c['library'], sans(22, 'Medium'), MU)
    return cv


# ───────── 31 네이비 다크 + 링 얼굴
def d31(c):
    cv = Canvas((14, 22, 44), 3.0, 31)
    cv.gradient((12, 18, 38), (24, 38, 74))
    CR, AC, MU = (244, 240, 232), (255, 176, 112), (140, 158, 196)
    cv.rect([70, 70, 110, 73], AC)
    cv.text((70, 92), '책 처방', sans(24, 'Bold'), CR, 3)
    cv.text_right(W - 70, 96, c['user_name'] + '님을 위한', sans(19, 'Medium'), MU)
    cw = 420
    im = cover_img(c, cw)
    cv.glow(70 + cw // 2, 190 + im.height // 2, 380, 440, (60, 90, 170), 0.5)
    cv.cover(im, (70, 190), (0, 0, 10), 0.6, 30, (10, 28))
    x = 70 + cw + 48
    cv.text((x, 196), '명언', sans(18, 'SemiBold'), AC, 2)
    quote_block(cv, c, x, 236, W - 70 - x, 380, 'noto', CR, AC, 'color', sizes=range(52, 30, -2), maxlines=8, lh=1.38)
    fs = 140
    fy = 190 + im.height - fs
    cv.circle(x + fs // 2, fy + fs // 2, fs // 2 + 7, AC)
    face(cv, c, (x, fy, x + fs, fy + fs), (16, 24, 52), (236, 238, 250), (40, 60, 120), 'circle')
    cv.text((x + fs + 24, fy + 38), '— ' + c['author'], sans(24, 'Bold'), CR)
    cv.text((x + fs + 24, fy + 76), c['book'], sans(19, 'Medium'), MU)
    y0 = 190 + im.height + 40
    col = (W - 140 - 2 * 20) // 3
    for i, (lab, txt, f) in enumerate([('어제에서 읽은 것', c['fact_line'], sans(23, 'SemiBold')), ('2분 처방', c['action'], noto(26, 500)), ('부작용', c['side_effect'], sans(21, 'Medium'))]):
        xx = 70 + i * (col + 20)
        cv.fill(ImageChops.subtract(rr_mask((xx, y0, xx + col, y0 + 330), 26), rr_mask((xx + 2, y0 + 2, xx + col - 2, y0 + 328), 24)), AC if lab == '2분 처방' else (56, 72, 118))
        label(cv, xx + 26, y0 + 28, lab, AC if lab == '2분 처방' else MU, 18)
        para(cv, xx + 26, y0 + 68, txt, f, CR, col - 52, int(f.size * 1.5), 0, 7)
    cv.text((70, 1240), '빌릴 곳   ' + c['library'], sans(22, 'Medium'), MU)
    return cv


# ───────── 32 왼쪽 세로 띠 + 행 목록
def d32(c):
    BL, INK, MU, RULE = (37, 82, 252), (22, 22, 26), (122, 124, 132), (212, 214, 220)
    cv = Canvas((250, 250, 248), 2.0, 32)
    cv.rect([0, 0, 170, H], BL)
    vtext(cv, 34, 70, '책 처방', sans(34, 'Bold'), (255, 255, 255), 6)
    vtext(cv, 112, 70, c['user_name'] + '님을 위한', sans(19, 'Medium'), (190, 208, 255), 2)
    x0 = 220
    cw = 380
    im = cover_img(c, cw)
    cv.cover(im, (x0, 90), (40, 50, 90), 0.35, 24, (8, 20))
    ax = x0 + cw + 40
    face(cv, c, (ax, 90, ax + 170, 260), (14, 34, 130), (232, 238, 255), (30, 66, 214), 'rr', 22, (30, 40, 100))
    cv.text((ax, 284), '— ' + c['author'], sans(24, 'Bold'), INK)
    cv.text((ax, 322), c['book'], sans(19, 'Medium'), MU)
    cv.text((ax, 400), c['user_name'] + '님의 어제', sans(17, 'SemiBold'), BL, 2)
    para(cv, ax, 432, c['fact_line'], sans(22, 'SemiBold'), INK, W - 70 - ax, 32, 0, 2)
    qy = 90 + im.height + 36
    cv.text((x0, qy), '명언', sans(18, 'SemiBold'), BL, 2)
    ye, _, _ = quote_block(cv, c, x0, qy + 38, W - 70 - x0, 230, 'sans', INK, BL, 'color', sizes=range(52, 32, -2), maxlines=4, weights=('SemiBold', 'ExtraBold'), lh=1.34)
    y = ye + 36
    rows = [('2분 처방', c['action'], sans(30, 'SemiBold')), ('부작용', c['side_effect'], sans(24, 'Medium')), ('빌릴 곳', c['library'], sans(24, 'Medium'))]
    for lab, txt, f in rows:
        cv.rect([x0, y, W - 70, y], RULE)
        label(cv, x0, y + 24, lab, BL if lab == '2분 처방' else MU, 18)
        para(cv, x0 + 190, y + 18, txt, f, INK, W - 70 - x0 - 190, int(f.size * 1.45), 0, 3)
        y += 118 if lab != '2분 처방' else 150
    return cv


# ───────── 33 탭 헤더 + 가운데 표지 + 작은 원
def d33(c):
    INK, MU, AC = (8, 52, 60), (96, 140, 146), (0, 150, 170)
    cv = Canvas((236, 246, 246), 2.0, 33)
    cv.gradient((242, 250, 250), (226, 240, 241))
    tabw = 170
    cv.rrect((70, 0, 70 + tabw, 74), 22, INK)
    cv.rect([70, 0, 70 + tabw, 40], INK)
    cv.text((70 + 28, 22), '책 처방', sans(24, 'Bold'), (236, 246, 246), 2)
    cv.rect([70 + tabw, 72, W - 70, 73], INK)
    cv.text_right(W - 70, 36, c['user_name'] + '님을 위한', sans(19, 'Medium'), MU)
    cw = 380
    im = cover_img(c, cw)
    cx = W // 2 - cw // 2
    cy = 130
    cv.circle(W // 2, cy + im.height // 2, 190, (190, 226, 228), 0.8)
    cv.cover(im, (cx, cy), (6, 40, 48), 0.4, 26, (8, 24))
    fy = cy + im.height - 120
    face(cv, c, (cx + cw - 52, fy, cx + cw - 52 + 120, fy + 120), (6, 40, 48), (222, 244, 244), (30, 90, 100), 'circle', shadow=(6, 40, 48))
    qy = cy + im.height + 36
    ye, _, _ = quote_block(cv, c, 110, qy, W - 220, 200, 'kopub', INK, AC, 'marker', sizes=range(48, 32, -2), align='c', maxlines=3, weights=('Medium', 'Bold'), lh=1.36)
    cv.text_center(W // 2, ye + 18, '— ' + c['author'] + ' · ' + c['book'], sans(21, 'SemiBold'), MU, 1)
    y0 = ye + 80
    col = (W - 140 - 2 * 30) // 3
    for i, (lab, txt, f) in enumerate([('어제에서 읽은 것', c['fact_line'], sans(23, 'SemiBold')), ('2분 처방', c['action'], kopub(29, 'Medium')), ('부작용', c['side_effect'], sans(24, 'Medium'))]):
        xx = 70 + i * (col + 30)
        cv.rect([xx, y0, xx + col, y0 + 3], AC if lab == '2분 처방' else (170, 200, 204))
        label(cv, xx, y0 + 22, lab, AC if lab == '2분 처방' else MU, 18)
        para(cv, xx, y0 + 58, txt, f, INK, col, int(f.size * 1.5), 0, 6)
    cv.text((70, 1236), '빌릴 곳   ' + c['library'], sans(22, 'Medium'), MU)
    return cv


ALL_E = dict(d28=d28, d29=d29, d30=d30, d31=d31, d32=d32, d33=d33)
