from lib import *
from designs_a import label


# ───────────────────────── 11 벤토 타일 (세이지/샌드/웜그레이)
def d11(c):
    LIN, SAGE, SAND, DARK, OLV = (236, 229, 218), (168, 181, 156), (221, 207, 180), (96, 84, 80), (84, 98, 70)
    cv = Canvas(LIN, 2.6, 11)
    cream = (250, 246, 236); inkd = (40, 36, 34)
    g, R = 20, 40
    # 명언 타일(올리브)
    cv.rrect((50, 50, 710, 660), R, OLV)
    label(cv, 90, 90, c['user_name'] + '님을 위한 책 처방', (190, 200, 168), 19)
    quote_block(cv, c, 90, 150, 580, 470, 'kopub', cream, (232, 218, 150), 'color', sizes=range(62, 34, -2), maxlines=7, weights=('Medium', 'Bold'))
    # 표지 타일
    cv.rrect((730, 50, 1030, 660), R, cream)
    im = cover_img(c, 236)
    cv.cover(im, (762, 50 + (610 - im.height) // 2), (60, 50, 30), 0.4, 18, (6, 16))
    # 저자 타일
    cv.rrect((50, 680, 350, 1010), R, SAGE)
    pr = person_tint(c, (300, 330), (60, 76, 56), (226, 232, 214), 1.0, crop=(40, 10, 270, 250))
    m = rr_mask((50, 680, 350, 1010), R)
    tmp = Image.new('RGB', (W, H), SAGE); tmp.paste(pr, (50, 680), pr)
    cv.put(tmp, (0, 0), m)
    cv.text((70, 1030 - 70), c['author'], sans(22, 'Bold'), cream) if False else None
    # 처방 타일
    cv.rrect((370, 680, 1030, 1010), R, (255, 254, 252))
    label(cv, 410, 720, '2분 처방', OLV, 19)
    para(cv, 410, 764, c['action'], kopub(36, 'Medium'), inkd, 580, 54, 0, 4)
    # 부작용
    cv.rrect((50, 1030, 540, 1300), R, SAND)
    label(cv, 90, 1070, '부작용', (110, 96, 70), 18)
    para(cv, 90, 1108, c['side_effect'], sans(25, 'SemiBold'), inkd, 410, 38, 0, 4)
    # 저자·책·빌릴 곳
    cv.rrect((560, 1030, 1030, 1300), R, DARK)
    cv.text((600, 1070), c['author'], sans(28, 'Bold'), cream)
    cv.text((600, 1112), '「' + c['book'] + '」', sans(21, 'Medium'), (206, 196, 186))
    label(cv, 600, 1190, '빌릴 곳', (206, 196, 186), 17)
    cv.text((600, 1220), c['library'], sans(22, 'Medium'), cream)
    return cv


# ───────────────────────── 12 표지 번짐 배경 + 유리 카드
def d12(c):
    cv = Canvas((20, 40, 80), 0, 12)
    im = c['cover']
    s = max(W / im.width, H / im.height) * 1.1
    bgim = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    bgim = bgim.crop(((bgim.width - W) // 2, (bgim.height - H) // 2, (bgim.width + W) // 2, (bgim.height + H) // 2))
    bgim = bgim.filter(ImageFilter.GaussianBlur(70))
    arr = np.asarray(bgim).astype(float) * 0.80 + np.array((6, 16, 44)) * 0.20
    cv.img = Image.fromarray(Canvas._grain(arr, 3, 3).astype('uint8'), 'RGB'); cv.refresh()
    ink, mute = (248, 250, 255), (190, 206, 232)
    # 유리 카드
    box = (60, 400, 1020, 1000)
    reg = cv.img.crop(box).filter(ImageFilter.GaussianBlur(6))
    reg = Image.blend(reg, Image.new('RGB', reg.size, (8, 22, 58)), 0.38)
    reg = Image.blend(reg, Image.new('RGB', reg.size, (255, 255, 255)), 0.06)
    m = rr_mask((0, 0, 960, 600), 48, (960, 600))
    cv.shadow(rr_mask(box, 48), (0, 10, 30), 0.35, 30, (0, 20))
    cv.put(reg, (60, 400), m)
    border = ImageChops.subtract(rr_mask(box, 48), rr_mask((61, 401, 1019, 999), 47))
    cv.fill(border, (255, 255, 255), 0.4)
    imc = cover_img(c, 300)
    cv.cover(imc, (90, 120), (0, 10, 30), 0.55, 30, (10, 30))
    label(cv, 440, 150, c['user_name'] + '님을 위한 책 처방', mute, 21)
    cv.text((440, 200), c['author'], sans(34, 'Bold'), ink)
    cv.text((440, 248), '「' + c['book'] + '」', sans(22, 'Medium'), mute)
    cv.text((440, 330), c['fact_line'], sans(22, 'Medium'), ink)
    quote_block(cv, c, 100, 440, 880, 520, 'kopub', ink, (255, 224, 150), 'color', sizes=range(70, 36, -2), maxlines=5, weights=('Medium', 'Bold'))
    label(cv, 80, 1060, '2분 처방', (255, 224, 150), 18)
    para(cv, 80, 1096, c['action'], kopub(32, 'Medium'), ink, 920, 46, 0, 2)
    cv.text((80, 1250), c['side_effect'], sans(20, 'Medium'), mute)
    return cv


# ───────────────────────── 13 줄마다 폭 맞춘 타이포 포스터
def d13(c):
    cv = Canvas((18, 18, 20), 2.6, 13)
    ink, mute, acc = (244, 242, 236), (140, 138, 132), (255, 106, 56)
    label(cv, 70, 64, c['user_name'] + '님을 위한 책 처방', mute, 21)
    q = c['quote']; kw = c['keyword']
    parts = ['좋아하는 일은', '다 끝낸 다음이', '아니라,', '끝나지 않는 지금', '해도 된다고', '이 책은 말해요.']
    y = 120
    wmax = W - 140
    for p in parts:
        for fs_ in range(150, 40, -2):
            f = paper(fs_, '9Black')
            if tw(f, p, -fs_ * 0.04) <= wmax:
                break
        asc, desc = f.getmetrics()
        col = acc if p == kw else (ink if p not in ('아니라,',) else mute)
        cv.text((70, y - int(asc * 0.14)), p, f, col, -fs_ * 0.04)
        y += int(fs_ * 0.94)
    y += 20
    cv.rect([70, y, W - 70, y], (70, 70, 72))
    im = cover_img(c, 200, crop=True)
    cv.cover(im, (70, y + 40), (0, 0, 0), 0.6, 18, (4, 12))
    x = 70 + 200 + 40
    label(cv, x, y + 40, '2분 처방', acc, 18)
    para(cv, x, y + 72, c['action'], sans(26, 'SemiBold'), ink, W - x - 70, 38, 0, 3)
    cv.text((x, y + 200), c['author'] + ' · ' + c['book'], sans(19, 'Medium'), mute)
    return cv


# ───────────────────────── 14 틸 아치 인물창
def d14(c):
    cv = Canvas((24, 70, 80), 2.8, 14)
    cv.gradient((16, 52, 60), (44, 105, 117))
    ink, mute, acc = (240, 248, 244), (160, 204, 198), (170, 226, 200)
    ab = (500, 120, 1010, 780)
    m = arch_mask(ab)
    pr = person_tint(c, (640, 533), (14, 56, 62), (190, 232, 220), 1.0, crop=None)
    tile = Image.new('RGB', (W, H), (30, 86, 96))
    tile.paste(pr, (430, 780 - 533 + 10), pr)
    cv.shadow(m, (0, 20, 24), 0.4, 28, (0, 18))
    cv.put(tile, (0, 0), m)
    imc = cover_img(c, 290, crop=True)
    cv.cover(imc, (250, 420), (0, 24, 28), 0.55, 28, (10, 26))
    label(cv, 70, 70, c['user_name'] + '님을 위한 책 처방', mute, 21)
    cv.text((70, 130), c['author'], sans(30, 'Bold'), ink)
    cv.text((70, 174), '「' + c['book'] + '」', sans(21, 'Medium'), mute)
    quote_block(cv, c, 70, 900, 940, 270, 'kopub', ink, acc, 'color', sizes=range(62, 38, -2), maxlines=4, weights=('Medium', 'Bold'))
    label(cv, 70, 1200, '2분 처방', acc, 18)
    para(cv, 70, 1232, c['action'], sans(24, 'SemiBold'), ink, 940, 34, 0, 2)
    return cv


# ───────────────────────── 15 시그널 블루 그리드 (스위스 격자)
def d15(c):
    BL, INK, GR = (37, 82, 252), (23, 23, 26), (200, 202, 208)
    cv = Canvas((250, 250, 249), 2.0, 15)
    for x in (70, 540, 1010):
        cv.rect([x, 50, x, 1300], GR)
    for y in (70, 700, 1090, 1280):
        cv.rect([40, y, 1040, y], GR)
    cv.rect([71, 71, 539, 699], BL)
    im = cover_img(c, 330, crop=True)
    cv.cover(im, (70 + (470 - 330) // 2, 71 + (628 - im.height) // 2), (0, 0, 60), 0.5, 26, (10, 26))
    label(cv, 560, 90, '[ ' + c['user_name'] + '님을 위한 책 처방 ]', (110, 112, 120), 17, 'Medium', 0.6)
    cv.text((560, 150), c['author'], sans(46, 'ExtraBold'), INK, -1)
    cv.text((560, 212), '「' + c['book'] + '」', sans(26, 'Medium'), (96, 98, 106))
    label(cv, 560, 560, '[ 어제에서 읽은 것 ]', BL, 17, 'Medium', 0.6)
    para(cv, 560, 596, c['fact_line'], sans(26, 'SemiBold'), INK, 440, 38, 0, 2)
    quote_block(cv, c, 70, 740, 940, 330, 'sans', INK, BL, 'color', sizes=range(78, 40, -2), lh=1.22, maxlines=4, tr_ratio=-0.03)
    for i, (lab, txt) in enumerate([('2분 처방', c['action']), ('부작용', c['side_effect']), ('빌릴 곳', c['library'])]):
        xx = 70 + i * 313
        label(cv, xx + (0 if i == 0 else 16), 1112, '[ ' + lab + ' ]', BL if i == 0 else (110, 112, 120), 16, 'Medium', 0.6)
        para(cv, xx + (0 if i == 0 else 16), 1146, txt, sans(20, 'SemiBold' if i == 0 else 'Medium'), INK if i == 0 else (96, 98, 106), 285, 29, 0, 4)
        if i:
            cv.rect([xx, 1090, xx, 1280], GR)
    return cv


# ───────────────────────── 16 겹친 종이 (세이지/린넨/웜그레이)
def d16(c):
    WG, LIN, SAGE, SAND = (112, 100, 96), (238, 231, 220), (166, 180, 154), (222, 208, 182)
    cv = Canvas(WG, 2.8, 16)
    cv.gradient((122, 110, 106), (96, 84, 80))
    ink = (44, 38, 36)
    # 뒤에 깔린 두 장
    cv.rrect((120, 40, 960, 700), 56, SAGE)
    cv.rrect((86, 62, 994, 720), 56, SAND)
    cv.shadow(rr_mask((50, 90, 1030, 760), 56), (30, 24, 20), 0.3, 26, (0, 18))
    cv.rrect((50, 90, 1030, 760), 56, LIN)
    label(cv, 110, 140, c['user_name'] + '님을 위한 책 처방', (130, 118, 104), 20)
    quote_block(cv, c, 110, 210, 560, 480, 'kopub', ink, (96, 118, 82), 'underline', sizes=range(58, 34, -2), maxlines=7, weights=('Medium', 'Bold'))
    im = cover_img(c, 300)
    cv.cover(im, (690, 150), (40, 30, 20), 0.5, 28, (10, 24))
    cv.text((690, 150 + im.height + 30), c['author'], sans(24, 'Bold'), ink)
    cv.text((690, 150 + im.height + 66), '「' + c['book'] + '」', sans(19, 'Medium'), (130, 118, 104))
    # 아래 흰 시트
    cv.shadow(rr_mask((50, 800, 1030, 1300), 56), (20, 14, 10), 0.35, 26, (0, 14))
    cv.rrect((50, 800, 1030, 1300), 56, (252, 250, 245))
    label(cv, 110, 850, '2분 처방', (96, 118, 82), 19)
    para(cv, 110, 888, c['action'], kopub(36, 'Medium'), ink, 860, 54, 0, 2)
    cv.rect([110, 1020, 970, 1020], (222, 214, 200))
    label(cv, 110, 1050, '부작용', (140, 126, 110), 17)
    para(cv, 110, 1082, c['side_effect'], sans(23, 'Medium'), (96, 86, 78), 860, 34, 0, 2)
    label(cv, 110, 1190, '빌릴 곳', (140, 126, 110), 17)
    cv.text((210, 1186), c['library'], sans(24, 'SemiBold'), ink)
    return cv


# ───────────────────────── 17 세로쓰기 명조
def d17(c):
    cv = Canvas((241, 235, 223), 2.8, 17)
    cv.gradient((246, 241, 230), (234, 226, 211))
    ink, mute, acc = (34, 28, 24), (134, 122, 108), (176, 60, 36)
    q = c['quote']; kw = c['keyword']
    cols = ['좋아하는 일은 다', '끝낸 다음이', '아니라,', '끝나지 않는 지금', '해도 된다고', '이 책은 말해요.']
    sz = 64; step = int(sz * 1.14); colw = int(sz * 1.5)
    x = W - 70 - sz
    ytop = 130
    f = kopub(sz, 'Medium'); fk = kopub(sz, 'Bold')
    for col in cols:
        y = ytop
        use = acc if col == kw else ink
        for ch in col:
            if ch == ' ':
                y += step * 0.45; continue
            ff = fk if col == kw else f
            off = (sz * 0.28, -sz * 0.30) if ch in ',.' else (0, 0)
            cv.d.text((x + off[0], y + off[1]), ch, font=ff, fill=use)
            y += step
        if col == kw:
            cv.rect([x - 16, ytop, x - 13, y - 10], acc)
        x -= colw
    im = cover_img(c, 330)
    cv.cover(im, (70, 130), (60, 40, 20), 0.4, 26, (8, 20))
    cv.text((70, 130 + im.height + 34), c['author'], sans(26, 'Bold'), ink)
    cv.text((70, 130 + im.height + 74), '「' + c['book'] + '」', sans(20, 'Medium'), mute)
    cv.rect([70, 1000, W - 70, 1000], (200, 190, 172))
    label(cv, 70, 1030, c['user_name'] + '님을 위한 책 처방', mute, 18)
    label(cv, 70, 1090, '2분 처방', acc, 18)
    para(cv, 70, 1122, c['action'], kopub(30, 'Medium'), ink, 520, 44, 0, 3)
    label(cv, 640, 1090, '부작용', mute, 18)
    para(cv, 640, 1122, c['side_effect'], sans(21, 'Medium'), (100, 90, 78), 370, 32, 0, 4)
    return cv


# ───────────────────────── 18 표지 색을 뽑은 배경, 표지가 아래로 번짐
def d18(c):
    cv = Canvas((76, 124, 184), 3.0, 18)
    cv.gradient((98, 148, 206), (44, 84, 144))
    ink, cream = (255, 255, 255), (255, 236, 168)
    label(cv, 70, 66, c['user_name'] + '님을 위한 책 처방', (220, 232, 250), 21)
    quote_block(cv, c, 70, 130, 940, 340, 'kopub', ink, cream, 'color', sizes=range(80, 40, -2), maxlines=5, weights=('Medium', 'Bold'))
    im = cover_img(c, 420)
    cv.cover(im, (70, 600), (10, 30, 70), 0.5, 34, (0, -10))
    x = 70 + 420 + 50
    label(cv, x, 620, '2분 처방', cream, 18)
    para(cv, x, 654, c['action'], kopub(30, 'Medium'), ink, W - x - 70, 44, 0, 5)
    label(cv, x, 960, '부작용', (200, 218, 244), 17)
    para(cv, x, 990, c['side_effect'], sans(21, 'Medium'), (232, 240, 252), W - x - 70, 31, 0, 5)
    return cv


# ───────────────────────── 19 하늘색 바닥 반사
def d19(c):
    cv = Canvas((234, 244, 249), 2.4, 19)
    cv.gradient((244, 250, 252), (214, 232, 241))
    ink, mute, acc = (2, 40, 54), (88, 130, 146), (6, 120, 156)
    cv.glow(540, 520, 460, 420, (186, 220, 234), 0.9)
    cv.circle(540, 520, 300, (200, 227, 238), 0.55)
    label(cv, 70, 66, c['user_name'] + '님을 위한 책 처방', mute, 21)
    quote_block(cv, c, 90, 130, 900, 290, 'kopub', ink, acc, 'color', sizes=range(66, 38, -2), align='c', maxlines=4, weights=('Medium', 'Bold'))
    # 바닥
    floor_y = 1010
    cv.gradient((204, 224, 234), (186, 210, 222), box=(0, floor_y, W, H))
    im = cover_img(c, 400, crop=True)
    cx = 540 - 200; cy = floor_y - im.height
    refl = im.transpose(Image.FLIP_TOP_BOTTOM).convert('RGBA')
    refl = refl.crop((0, 0, refl.width, 150)); a = np.linspace(0.38, 0, refl.height)[:, None] * 255
    refl.putalpha(Image.fromarray(np.broadcast_to(a, (refl.height, refl.width)).astype('uint8'), 'L'))
    refl = refl.filter(ImageFilter.GaussianBlur(1.2))
    cv.img.paste(refl, (cx, floor_y + 3), refl); cv.refresh()
    cv.shadow(rr_mask((cx, floor_y - 6, cx + 400, floor_y + 10), 6), (0, 40, 60), 0.5, 14, (0, 6))
    cv.cover(im, (cx, cy), (0, 40, 60), 0.35, 24, (6, 16))
    cv.text_center(540, 1210, '2분 처방', sans(18, 'SemiBold'), acc, 1.5)
    ls = wrap_lines(c['action'], kopub(27, 'Medium'), 860, 0, 2)
    yy = 1242
    for ln in ls:
        cv.text_center(540, yy, ln, kopub(27, 'Medium'), ink); yy += 38
    return cv


# ───────────────────────── 20 올리브 링
def d20(c):
    cv = Canvas((22, 34, 26), 2.8, 20)
    cv.gradient((16, 26, 20), (56, 72, 50))
    ink, mute, acc = (248, 244, 228), (168, 180, 150), (214, 228, 140)
    for r, a in ((470, 0.30), (380, 0.45), (290, 0.7)):
        ring = ImageChops.subtract(ell_mask((540 - r, 470 - r, 540 + r, 470 + r)), ell_mask((540 - r + 2, 470 - r + 2, 540 + r - 2, 470 + r - 2)))
        cv.fill(ring, (150, 170, 120), a)
    cv.glow(540, 470, 300, 300, (84, 108, 66), 0.6)
    im = cover_img(c, 340)
    cv.cover(im, (540 - 170, 470 - im.height // 2), (0, 0, 0), 0.6, 30, (0, 26))
    label(cv, 70, 66, c['user_name'] + '님을 위한 책 처방', mute, 21)
    cv.text_right(W - 70, 62, c['author'] + ' · ' + c['book'], sans(21, 'Medium'), mute)
    quote_block(cv, c, 80, 840, 920, 300, 'kopub', ink, acc, 'color', sizes=range(64, 38, -2), align='c', maxlines=4, weights=('Medium', 'Bold'))
    cv.rect([70, 1176, W - 70, 1176], (84, 100, 76))
    label(cv, 70, 1204, '2분 처방', acc, 18)
    para(cv, 70, 1236, c['action'], sans(24, 'SemiBold'), ink, 560, 34, 0, 2)
    label(cv, 690, 1204, '부작용', mute, 17)
    para(cv, 690, 1236, c['side_effect'], sans(20, 'Medium'), (200, 208, 184), 320, 30, 0, 3)
    return cv


ALL_B = dict(d11=d11, d12=d12, d13=d13, d14=d14, d15=d15, d16=d16, d17=d17, d18=d18, d19=d19, d20=d20)
