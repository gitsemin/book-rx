from lib import *
from designs_a import label
from designs_e import face

BG = ((233, 231, 226), (226, 224, 218))
INK, MU, AC, WH = (30, 36, 38), (126, 130, 128), (14, 122, 110), (250, 249, 246)
FD, FL, FF = (24, 52, 50), (226, 240, 234), (58, 96, 90)
SH = (60, 56, 40)


def base(seed):
    cv = Canvas(BG[0], 2.2, seed)
    cv.gradient(*BG)
    return cv


def fphoto(cv, c, cx, cy, d, ring=True):
    if ring:
        cv.circle(cx, cy, d // 2 + 6, WH)
    face(cv, c, (cx - d // 2, cy - d // 2, cx + d // 2, cy + d // 2), FD, FL, FF, 'circle', shadow=SH)


# ───────── 34 번호 목록형 → 리듬 정리판 (여백 70 / 간격 56·48 규칙)
MU2 = (88, 94, 92)
RULE2 = (176, 174, 168)


def ring(cv, cx, cy, r, lw, col, alpha=1.0):
    cv.fill(ImageChops.subtract(ell_mask((cx - r, cy - r, cx + r, cy + r)), ell_mask((cx - r + lw, cy - r + lw, cx + r - lw, cy + r - lw))), col, alpha)


def ghost(cv, xy, s, font, col, alpha):
    w = int(font.getlength(s)) + 20
    im = Image.new('RGBA', (w, font.size + 80), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), s, font=font, fill=tuple(col) + (int(255 * alpha),))
    cv.img.paste(im, xy, im); cv.refresh()


def d34(c):
    M = 70
    cv = base(34)
    cv.circle(M, 78, 7, AC)
    cv.text((92, 62), c['user_name'] + '님을 위한 책 속 조언', sans(26, 'Bold'), INK, 0.5)
    cw = 420
    im = cover_img(c, cw)
    ct = 150
    cb = ct + im.height
    x = M + cw + 50
    # ── 그래픽 장식 (콘텐츠 뒤)
    cv.glow(880, 260, 560, 420, (200, 226, 218), 0.9)
    for rr_ in (260, 340, 420):
        ring(cv, W + 40, H + 40, rr_, 2, AC, 0.14)
    for i_ in range(5):
        for j_ in range(3):
            cv.circle(W - 70 - i_ * 22, 110 + j_ * 22 - 0, 3, AC, 0.45)
    cv.circle(M + cw - 40, cb - 70, 190, (176, 210, 200), 0.85)
    ghost(cv, (x - 36, ct - 130), '“', noto(420, 700), AC, 0.09)
    cv.cover(im, (M, ct), SH, 0.3, 24, (8, 20))
    cv.text((x, ct + 4), '명언', sans(20, 'Bold'), AC, 2)
    quote_block(cv, c, x, ct + 44, W - M - x, 300, 'kopub', INK, AC, 'marker', sizes=range(60, 34, -2), maxlines=8, weights=('Bold', 'Bold'), lh=1.34, marker_alpha=0.4)
    fd = 116
    fcy = cb - fd // 2
    ring(cv, x + fd // 2 + 2, fcy, fd // 2 + 18, 3, AC, 0.55)
    fphoto(cv, c, x + fd // 2 + 2, fcy, fd)
    cv.text((x + fd + 26, fcy - 30), '— ' + c['author'], sans(27, 'Bold'), INK)
    cv.text((x + fd + 26, fcy + 8), c['book'], sans(21, 'Medium'), MU2)
    # A. 2분 처방 (링 + 큰 글씨)
    ya = cb + 60
    cv.rect([M, ya, W - M, ya], RULE2)
    ya += 40
    ring(cv, M + 46, ya + 74, 60, 2, AC, 0.35)
    ring(cv, M + 46, ya + 74, 46, 4, AC)
    cv.circle(M + 46 + 46 * 0.7071, ya + 74 - 46 * 0.7071, 7, AC)
    cv.text_center(M + 46, ya + 74 - 17, '2분', sans(32, 'Bold'), AC)
    ax = M + 46 * 2 + 36
    label(cv, ax, ya, '지금 해보기', AC, 21)
    para(cv, ax, ya + 36, c['action'], kopub(38, 'Bold'), INK, W - M - ax, 54, 0, 3)
    # B. 세 칸 (같은 폭·같은 시작선)
    yb = ya + 36 + 54 * 2 + 56
    cv.rect([M, yb, W - M, yb], RULE2)
    yb += 36
    gap = 44
    col = (W - 2 * M - 2 * gap) // 3
    cols = [('어제에서 읽은 것', c['fact_line'], sans(27, 'Bold')), ('부작용', c['side_effect'], sans(25, 'SemiBold')), ('빌릴 곳', c['library'], sans(27, 'Bold'))]
    for k, (lab, txt, f) in enumerate(cols):
        xx = M + k * (col + gap)
        cv.circle(xx + 5, yb + 11, 5, AC)
        label(cv, xx + 20, yb, lab, MU2, 20)
        para(cv, xx, yb + 44, txt, f, INK, col, int(f.size * 1.42), 0, 4)
        if k:
            cv.rect([xx - gap // 2, yb, xx - gap // 2, yb + 124], RULE2)
    return cv


# ───────── 35 가운데 정렬 타이포 (원 + 표지)
def d35(c):
    cv = base(35)
    cv.text_center(W // 2, 64, '책 처방', sans(22, 'Bold'), INK, 4)
    cv.circle(W // 2 - 70, 70 + 30, 0, AC)
    cv.text_center(W // 2, 98, c['user_name'] + '님을 위한', sans(17, 'Medium'), MU, 1)
    cw = 370
    im = cover_img(c, cw)
    cx, cy = W // 2 - cw // 2, 160
    cv.circle(W // 2, cy + im.height // 2, 200, (215, 226, 220), 0.9)
    cv.cover(im, (cx, cy), SH, 0.35, 26, (8, 24))
    fphoto(cv, c, cx + cw + 6, cy + im.height - 40, 128)
    qy = cy + im.height + 40
    ye, _, _ = quote_block(cv, c, 110, qy, W - 220, 190, 'kopub', INK, AC, 'marker', sizes=range(50, 32, -2), align='c', maxlines=3, weights=('Medium', 'Bold'), lh=1.36)
    cv.text_center(W // 2, ye + 18, '— ' + c['author'] + '  ·  ' + c['book'], sans(21, 'SemiBold'), MU, 1)
    y = ye + 90
    cv.rect([W // 2 - 30, y, W // 2 + 30, y + 2], AC)
    cv.text_center(W // 2, y + 24, '2분 처방', sans(18, 'SemiBold'), AC, 2)
    lines = wrap_lines(c['action'], kopub(38, 'Medium'), W - 240, 0, 3)
    yy = y + 62
    for ln in lines:
        cv.text_center(W // 2, yy, ln, kopub(38, 'Medium'), INK)
        yy += 56
    cv.text_center(W // 2, yy + 26, '부작용   ' + c['side_effect'], sans(21, 'Medium'), MU)
    cv.text_center(W // 2, yy + 66, '빌릴 곳   ' + c['library'], sans(21, 'Medium'), MU)
    return cv


# ───────── 36 풀쿼트 처방 (표지 오른쪽)
def d36(c):
    cv = base(36)
    cv.text((70, 62), '책 처방', sans(24, 'Bold'), INK, 1)
    cv.rect([200, 76, W - 70 - 150, 76], (190, 188, 182))
    cv.text_right(W - 70, 66, c['user_name'] + '님을 위한', sans(20, 'Medium'), MU)
    cw = 420
    im = cover_img(c, cw)
    cx, cy = W - 70 - cw, 150
    cv.cover(im, (cx, cy), SH, 0.3, 24, (8, 20))
    qw = cx - 44 - 70
    cv.text((70, cy + 2), '명언', sans(18, 'SemiBold'), AC, 2)
    quote_block(cv, c, 70, cy + 40, qw, 360, 'kopub', INK, AC, 'marker', sizes=range(54, 32, -2), maxlines=9, weights=('Medium', 'Bold'), lh=1.36)
    fphoto(cv, c, cx + 10, cy + im.height - 20, 150)
    cv.text((70, cy + im.height - 64), '— ' + c['author'], sans(24, 'Bold'), INK)
    cv.text((70, cy + im.height - 26), c['book'], sans(19, 'Medium'), MU)
    y = cy + im.height + 70
    cv.text((70, y), '2분 처방', sans(18, 'SemiBold'), AC, 2)
    cv.rect([70, y + 38, 74, y + 38 + 130], AC)
    para(cv, 100, y + 34, c['action'], kopub(40, 'Medium'), INK, W - 170, 60, 0, 3)
    y2 = y + 220
    cv.rect([70, y2, W - 70, y2], (200, 198, 192))
    label(cv, 70, y2 + 24, '어제에서 읽은 것', MU, 17); cv.text((70, y2 + 54), c['fact_line'], sans(23, 'SemiBold'), INK)
    label(cv, 400, y2 + 24, '부작용', MU, 17); para(cv, 400, y2 + 54, c['side_effect'], sans(21, 'Medium'), INK, 330, 30, 0, 3)
    label(cv, 780, y2 + 24, '빌릴 곳', MU, 17); para(cv, 780, y2 + 54, c['library'], sans(21, 'Medium'), INK, 230, 30, 0, 3)
    return cv


# ───────── 37 세로 타임라인
def d37(c):
    cv = base(37)
    cv.text_center(W // 2, 62, '책  처  방', sans(22, 'Bold'), INK, 6)
    cv.text_center(W // 2, 98, c['user_name'] + '님을 위한', sans(17, 'Medium'), MU, 1)
    cw = 360
    im = cover_img(c, cw)
    cv.cover(im, (70, 150), SH, 0.3, 24, (8, 20))
    ax = 70 + cw + 60
    fphoto(cv, c, ax + 100, 150 + 100, 200)
    cv.text((ax, 380), '— ' + c['author'], sans(26, 'Bold'), INK)
    cv.text((ax, 420), c['book'], sans(20, 'Medium'), MU)
    cv.text((ax, 480), '명언', sans(18, 'SemiBold'), AC, 2)
    ye, _, _ = quote_block(cv, c, 70, 150 + im.height + 36, W - 140, 220, 'kopub', INK, AC, 'marker', sizes=range(52, 34, -2), maxlines=3, weights=('Medium', 'Bold'), lh=1.36)
    # ax 쪽 빈 공간에 어제
    para(cv, ax, 516, c['fact_line'], sans(22, 'SemiBold'), INK, W - 70 - ax, 32, 0, 2)
    y0 = ye + 56
    tx = 90
    steps = [('2분 처방', c['action'], kopub(32, 'Medium'), 150), ('부작용', c['side_effect'], sans(24, 'Medium'), 110), ('빌릴 곳', c['library'], sans(24, 'Medium'), 90)]
    cv.rect([tx, y0 + 14, tx + 1, y0 + sum(s[3] for s in steps[:-1]) + 14], (180, 190, 184))
    y = y0
    for lab, txt, f, hh in steps:
        cv.circle(tx, y + 14, 9, AC if lab == '2분 처방' else MU)
        label(cv, 130, y, lab, AC if lab == '2분 처방' else MU, 18)
        para(cv, 130, y + 32, txt, f, INK, W - 70 - 130, int(f.size * 1.45), 0, 3)
        y += hh
    return cv


# ───────── 38 큰 명언 포스터 + 하단 표지
def d38(c):
    cv = base(38)
    cv.text((70, 62), c['user_name'] + '님을 위한 책 처방', sans(20, 'SemiBold'), MU, 1)
    ye, _, _ = quote_block(cv, c, 70, 130, W - 140, 520, 'kopub', INK, AC, 'marker', sizes=range(92, 40, -2), maxlines=6, weights=('Medium', 'Bold'), lh=1.3)
    cv.text((70, ye + 24), '— ' + c['author'], sans(26, 'Bold'), INK)
    cw = 330
    im = cover_img(c, cw)
    cy = 1290 - 60 - im.height
    cv.cover(im, (70, cy), SH, 0.3, 24, (8, 20))
    fphoto(cv, c, 70 + cw - 10, cy + im.height - 30, 120)
    x = 70 + cw + 70
    y = cy + 6
    label(cv, x, y, '어제에서 읽은 것', MU, 17); cv.text((x, y + 28), c['fact_line'], sans(22, 'SemiBold'), INK)
    y += 90
    label(cv, x, y, '2분 처방', AC, 17); para(cv, x, y + 28, c['action'], kopub(28, 'Medium'), INK, W - 70 - x, 40, 0, 3)
    y += 170
    label(cv, x, y, '부작용', MU, 17); para(cv, x, y + 28, c['side_effect'], sans(21, 'Medium'), INK, W - 70 - x, 30, 0, 3)
    y += 110
    label(cv, x, y, '빌릴 곳', MU, 17); cv.text((x, y + 28), c['library'], sans(21, 'Medium'), INK)
    return cv


ALL_F = dict(d34=d34, d35=d35, d36=d36, d37=d37, d38=d38)
