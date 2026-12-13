from lib import *


def label(cv, x, y, s, col, size=19, w='SemiBold', tr=1.2):
    cv.text((x, y), s, sans(size, w), col, tr)


# ───────────────────────── 01 무대: 어두운 스포트라이트 + 단상
def d01(c):
    cv = Canvas((10, 18, 38), 2.6, 1)
    cv.gradient((8, 14, 30), (24, 38, 74))
    cv.glow(540, 800, 520, 480, (62, 92, 170), 0.55)
    ink, mute, acc = (240, 242, 247), (138, 152, 184), (246, 140, 92)
    cv.text_center(540, 70, c['user_name'] + '님을 위한 책 처방', sans(22, 'SemiBold'), mute, 1.2)
    quote_block(cv, c, 90, 150, 900, 380, 'kopub', ink, acc, 'color', sizes=range(76, 40, -2), align='c', maxlines=4, weights=('Medium', 'Bold'))
    im = cover_img(c, 470, crop=True)
    cx, cy = 540 - 235, 590
    cv.rrect((cx - 70, cy + im.height - 12, cx + 540, cy + im.height + 56), 8, (28, 44, 84))
    cv.shadow(ell_mask((cx - 20, cy + im.height + 30, cx + 490, cy + im.height + 90)), (0, 0, 0), 0.5, 22, (0, 10))
    cv.rrect((cx - 70, cy + im.height - 12, cx + 540, cy + im.height + 18), 8, (52, 72, 124))
    cv.cover(im, (cx, cy), (0, 0, 0), 0.55, 30, (0, 30))
    y = cy + im.height + 100
    cv.text_center(540, y, '2분 처방', sans(19, 'SemiBold'), acc, 1.5)
    para(cv, 150, y + 34, c['action'], kopub(30, 'Medium'), ink, 780, 44, 0, 2) if False else None
    ls = wrap_lines(c['action'], kopub(30, 'Medium'), 800, 0, 2)
    yy = y + 36
    for ln in ls:
        cv.text_center(540, yy, ln, kopub(30, 'Medium'), ink); yy += 42
    cv.text_center(540, H - 54, c['author'] + ' · ' + c['book'], sans(19, 'Medium'), mute)
    return cv


# ───────────────────────── 02 거대 제목 뒤에 표지 (Silvana)
def d02(c):
    cv = Canvas((234, 232, 228), 2.8, 2)
    cv.gradient((240, 238, 235), (226, 224, 219))
    ink, acc = (22, 22, 24), (214, 86, 44)
    label(cv, 70, 62, c['user_name'] + '님을 위한 책 처방', (110, 108, 104), 21)
    t = c['book']
    for fs_ in range(460, 200, -10):
        f = paper(fs_, '9Black')
        if tw(f, t, -fs_ * 0.03) <= W - 100:
            break
    wtxt = tw(f, t, -fs_ * 0.03)
    cv.text(((W - wtxt) / 2, 40), t, f, ink, -fs_ * 0.03)
    im = cover_img(c, 340, crop=True)
    cv.rot_cover(im, (W // 2 + 150, 400), -5, (40, 36, 30), 0.45, 30, (16, 34))
    quote_block(cv, c, 70, 930, 940, 230, 'kopub', ink, acc, 'color', sizes=range(60, 36, -2), maxlines=3, weights=('Medium', 'Bold'))
    cv.rect([70, 1180, W - 70, 1181], (190, 188, 183))
    label(cv, 70, 1204, '2분 처방', acc, 18)
    para(cv, 70, 1236, c['action'], sans(25, 'SemiBold'), ink, 560, 36, 0, 2)
    label(cv, 690, 1204, '부작용', (110, 108, 104), 18)
    para(cv, 690, 1236, c['side_effect'], sans(21, 'Medium'), (96, 94, 90), 320, 32, 0, 3)
    return cv


# ───────────────────────── 03 인물 포스터: 저자가 뒤에서 크게
def d03(c):
    cv = Canvas((16, 24, 48), 3.2, 3)
    cv.gradient((10, 16, 34), (30, 46, 90))
    ink, mute, acc = (244, 244, 246), (150, 164, 196), (246, 146, 96)
    pw, ph = 1000, 833
    pr = person_tint(c, (pw, ph), (20, 30, 58), (200, 214, 240), 0.9, blur=1.6)
    cv.put_rgba(pr, (W - pw + 140, H - ph - 120))
    cv.glow(760, 700, 520, 520, (70, 100, 180), 0.35)
    # 아래로 어두워지는 바닥
    ov = Image.new('L', (W, H), 0)
    ovd = np.linspace(0, 1, 520)[:, None] ** 1.4 * 235
    ov.paste(Image.fromarray(np.repeat(ovd, W, axis=1).astype('uint8'), 'L'), (0, H - 520))
    cv.fill(ov, (10, 16, 34))
    label(cv, 70, 70, c['user_name'] + '님을 위한 책 처방', mute, 21)
    quote_block(cv, c, 70, 150, 700, 600, 'kopub', ink, acc, 'color', sizes=range(86, 40, -2), maxlines=6, weights=('Medium', 'Bold'))
    im = cover_img(c, 260, crop=True)
    cv.cover(im, (70, 900), (0, 0, 0), 0.6, 26, (6, 22))
    x = 70 + 260 + 36
    label(cv, x, 905, c['author'] + ' · ' + c['book'], mute, 20, 'Medium', 0)
    label(cv, x, 960, '2분 처방', acc, 18)
    para(cv, x, 992, c['action'], kopub(29, 'Medium'), ink, W - x - 70, 42, 0, 3)
    cv.text((70, H - 62), c['side_effect'], sans(20, 'Medium'), mute)
    return cv


# ───────────────────────── 04 컬러 블록 포스터
def d04(c):
    bg = (212, 90, 52)
    cv = Canvas(bg, 3, 4)
    cv.gradient((220, 98, 58), (196, 76, 42))
    ink, cream = (255, 247, 238), (252, 238, 220)
    label(cv, 70, 64, c['user_name'] + '님을 위한 책 처방', cream, 21)
    cv.circle(540, 500, 330, (226, 112, 70), 1.0)
    cv.circle(540, 500, 250, (232, 126, 84), 1.0)
    im = cover_img(c, 400)
    cv.cover(im, (340, 150), (90, 30, 10), 0.5, 30, (12, 30))
    quote_block(cv, c, 70, 880, 940, 290, 'kopub', ink, cream, 'marker', sizes=range(68, 38, -2), maxlines=4,
                weights=('Medium', 'Bold'), marker_alpha=1.0, marker_text=(60, 20, 8))
    # 마커 위 글자는 어둡게
    cv.rect([0, 1228, W, H], cream)
    label(cv, 70, 1258, '2분 처방', (190, 70, 30), 18)
    para(cv, 70, 1288, c['action'], sans(24, 'Bold'), (60, 24, 12), 940, 32, 0, 1)
    return cv


# ───────────────────────── 05 크림 에디토리얼 2단
def d05(c):
    cv = Canvas((244, 239, 229), 2.8, 5)
    cv.gradient((248, 243, 234), (238, 232, 220))
    ink, mute, acc = (36, 30, 26), (130, 120, 108), (176, 70, 40)
    rule = (206, 198, 184)
    cv.rect([70, 70, W - 70, 71], ink); cv.rect([70, 78, W - 70, 78], ink)
    cv.text((70, 94), '책 처방', kopub(26, 'Bold'), ink, 2)
    cv.text_right(W - 70, 100, c['user_name'] + '님을 위해', sans(19, 'Medium'), mute)
    cv.rect([70, 140, W - 70, 140], rule)
    im = cover_img(c, 360)
    cv.cover(im, (70, 190), (60, 40, 20), 0.35, 24, (8, 20))
    x = 70 + 360 + 50
    cv.text((x, 196), '명언', sans(18, 'SemiBold'), acc, 2)
    quote_block(cv, c, x, 236, W - 70 - x, 440, 'kopub', ink, acc, 'underline', sizes=range(60, 34, -2), maxlines=7, weights=('Medium', 'Bold'))
    # 저자 서명
    cv.rect([x, 702, x + 40, 703], ink)
    cv.text((x + 54, 690), c['author'], sans(24, 'Bold'), ink)
    cv.text((x + 54, 724), c['book'], sans(19, 'Medium'), mute)
    y0 = 790
    cv.rect([70, y0, W - 70, y0], rule)
    # 세 칸
    col = (W - 140 - 2 * 36) // 3
    items = [('어제에서 읽은 것', c['fact_line'], sans(22, 'SemiBold')), ('2분 처방', c['action'], kopub(27, 'Medium')), ('부작용', c['side_effect'], sans(21, 'Medium'))]
    for i, (lab, txt, f) in enumerate(items):
        xx = 70 + i * (col + 36)
        label(cv, xx, y0 + 30, lab, acc if lab == '2분 처방' else mute, 18)
        para(cv, xx, y0 + 66, txt, f, ink if lab != '부작용' else (96, 88, 78), col, int(f.size * 1.5), 0, 6)
        if i:
            cv.rect([xx - 18, y0 + 30, xx - 18, y0 + 330], rule)
    cv.rect([70, 1180, W - 70, 1180], rule)
    cv.text((70, 1210), '빌릴 곳', sans(18, 'SemiBold'), mute, 1.2)
    cv.text((170, 1206), c['library'], sans(23, 'Medium'), ink)
    return cv


# ───────────────────────── 06 아치 창 + 단상
def d06(c):
    cv = Canvas((226, 226, 224), 2.8, 6)
    cv.gradient((234, 234, 232), (216, 216, 213))
    ink, mute, acc = (28, 30, 38), (118, 120, 128), (196, 98, 60)
    # 아치 창(밝은 면)
    m = arch_mask((200, 100, 880, 900))
    win = Image.new('RGB', (W, H))
    arr = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array((252, 252, 250)), np.array((236, 236, 234))
    win = Image.fromarray((np.broadcast_to(top * (1 - arr) + bot * arr, (H, W, 3))).astype('uint8'), 'RGB')
    cv.shadow(m, (60, 60, 70), 0.18, 28, (0, 14))
    cv.put(win, (0, 0), m)
    cv.glow(540, 380, 300, 340, (255, 255, 255), 0.7)
    # 원형 단상
    for i, (w_, col) in enumerate([(520, (244, 244, 242)), (470, (252, 252, 251))]):
        pass
    cv.shadow(ell_mask((300, 790, 780, 880)), (40, 40, 50), 0.35, 24, (0, 14))
    cv.rrect((300, 760, 780, 850), 8, (240, 240, 238))
    cv.fill(ell_mask((300, 722, 780, 800)), (250, 250, 249))
    cv.fill(ell_mask((320, 730, 760, 792)), (255, 255, 254))
    cv.rect([300, 760, 780, 790], (240, 240, 238)) if False else None
    im = cover_img(c, 330)
    cv.cover(im, (540 - 165, 760 - im.height + 16), (30, 34, 48), 0.5, 22, (12, 18))
    cv.text_center(540, 50, c['user_name'] + '님을 위한 책 처방', sans(21, 'SemiBold'), mute, 1.2)
    quote_block(cv, c, 120, 940, 840, 270, 'kopub', ink, acc, 'color', sizes=range(52, 32, -2), align='c', maxlines=4, weights=('Medium', 'Bold'))
    cv.text_center(540, 1232, '— ' + c['author'], sans(21, 'Bold'), ink)
    cv.text_center(540, 1278, c['action'], sans(20, 'Medium'), mute) if len(c['action']) < 40 else None
    return cv


# ───────────────────────── 07 방사형 글로우 (Problem)
def d07(c):
    cv = Canvas((250, 250, 248), 2.4, 7)
    ink, mute, acc = (22, 22, 26), (130, 130, 134), (255, 98, 52)
    cx, cy = 620, 430
    cv.glow(cx, cy, 380, 380, (255, 120, 72), 1.0, 2.4)
    cv.glow(cx, cy, 250, 250, (255, 160, 120), 0.8, 2.4)
    for r in (300, 380, 460):
        m = ell_mask((cx - r, cy - r, cx + r, cy + r))
        m2 = ell_mask((cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2))
        ring = ImageChops.subtract(m, m2)
        cv.fill(ring, (255, 150, 110), 0.7)
    im = cover_img(c, 380, crop=True)
    cv.cover(im, (cx - 190, cy - im.height // 2), (160, 40, 10), 0.5, 34, (0, 30))
    label(cv, 70, 70, c['user_name'] + '님을 위한 책 처방', mute, 21)
    label(cv, 70, 140, '어제에서 읽은 것', mute, 18)
    para(cv, 70, 172, c['fact_line'], sans(24, 'SemiBold'), ink, 320, 34, 0, 3)
    quote_block(cv, c, 70, 780, 940, 340, 'sans', ink, acc, 'color', sizes=range(76, 40, -2), lh=1.22, maxlines=4, tr_ratio=-0.03)
    cv.rect([70, 1176, W - 70, 1176], (214, 214, 210))
    label(cv, 70, 1204, '2분 처방', acc, 18)
    para(cv, 70, 1234, c['action'], sans(25, 'SemiBold'), ink, 940, 36, 0, 2)
    return cv


# ───────────────────────── 08 대각 투톤 + 표지 걸침 (cyan)
def d08(c):
    cv = Canvas((236, 245, 249), 2.6, 8)
    cv.gradient((240, 248, 251), (224, 238, 245))
    deep, ink, acc = (3, 70, 92), (2, 36, 48), (8, 124, 160)
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([(0, 760), (W, 600), (W, H), (0, H)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(0.6))
    cv.gradient((4, 76, 98), (2, 46, 62), box=(0, 0, W, H)) if False else None
    g = Canvas((3, 70, 92), 2.6, 9)
    g.gradient((6, 84, 108), (2, 44, 60))
    cv.put(g.img, (0, 0), m)
    label(cv, 70, 70, c['user_name'] + '님을 위한 책 처방', (84, 120, 134), 21)
    quote_block(cv, c, 70, 150, 940, 400, 'kopub', ink, acc, 'color', sizes=range(80, 40, -2), maxlines=5, weights=('Medium', 'Bold'))
    im = cover_img(c, 400, crop=True)
    cv.cover(im, (W - 70 - 400, 640), (0, 20, 30), 0.6, 30, (10, 28))
    x = 70
    label(cv, x, 860, '2분 처방', (120, 214, 232), 18)
    para(cv, x, 892, c['action'], kopub(31, 'Medium'), (240, 250, 252), 460, 46, 0, 4)
    label(cv, x, 1130, '부작용', (110, 160, 174), 17)
    para(cv, x, 1160, c['side_effect'], sans(21, 'Medium'), (190, 220, 228), 460, 31, 0, 3)
    cv.text_right(W - 70, H - 64, c['author'] + ' · ' + c['book'], sans(20, 'Medium'), (150, 196, 210))
    return cv


# ───────────────────────── 09 석양 그라데이션 + 기운 표지
def d09(c):
    cv = Canvas((240, 160, 110), 3, 10)
    cv.gradient((250, 200, 140), (196, 66, 76), angle=0.0)
    cv.glow(540, 380, 560, 420, (255, 236, 190), 0.8)
    ink = (255, 250, 244)
    label(cv, 70, 66, c['user_name'] + '님을 위한 책 처방', (255, 232, 206), 21)
    im = cover_img(c, 400)
    cv.rot_cover(im, (540, 480), -6, (110, 20, 30), 0.55, 34, (16, 36))
    # 글자 그림자
    sh = Canvas((0, 0, 0), 0, 0)
    quote_block(cv, c, 70, 860, 940, 290, 'kopub', ink, (255, 224, 150), 'color', sizes=range(66, 38, -2), align='c', maxlines=4, weights=('Medium', 'Bold'))
    cv.text_center(540, 1200, '2분 처방', sans(18, 'SemiBold'), (255, 226, 186), 1.5)
    ls = wrap_lines(c['action'], kopub(28, 'Medium'), 860, 0, 2)
    yy = 1234
    for ln in ls:
        cv.text_center(540, yy, ln, kopub(28, 'Medium'), ink); yy += 40
    return cv


# ───────────────────────── 10 모노 + 극강 볼드 산세리프
def d10(c):
    cv = Canvas((251, 251, 250), 2.0, 11)
    ink, mute, acc = (14, 14, 16), (128, 128, 130), (37, 82, 252)
    label(cv, 70, 64, c['user_name'] + '님을 위한 책 처방', mute, 21)
    im = cover_img(c, 230)
    cv.cover(im, (W - 70 - 230, 70), (30, 30, 40), 0.3, 18, (6, 14))
    quote_block(cv, c, 70, 470, 940, 540, 'paper', ink, acc, 'color', sizes=range(112, 48, -2), lh=1.2, maxlines=5, tr_ratio=-0.045)
    y = 1070
    cv.rect([70, y, W - 70, y], ink)
    col = (W - 140) // 3
    items = [('2분 처방', c['action']), ('부작용', c['side_effect']), (c['author'], c['book'] + ' · ' + c['library'])]
    for i, (lab, txt) in enumerate(items):
        xx = 70 + i * col
        label(cv, xx, y + 24, lab, acc if i == 0 else mute, 18, 'SemiBold', 0.6 if i < 2 else 0)
        para(cv, xx, y + 58, txt, sans(22, 'SemiBold' if i == 0 else 'Medium'), ink if i == 0 else (96, 96, 100), col - 30, 33, 0, 5)
    return cv


ALL_A = dict(d01=d01, d02=d02, d03=d03, d04=d04, d05=d05, d06=d06, d07=d07, d08=d08, d09=d09, d10=d10)
