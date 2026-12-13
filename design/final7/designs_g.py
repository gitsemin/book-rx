import os
from lib import *
from designs_e import face
from designs_f import ring, FD, FL, FF

HAND = os.path.join(os.path.expanduser('~'), 'AppData', 'Local', 'Microsoft', 'Windows', 'Fonts', '온글잎 콘콘체.ttf')


def hand(sz):
    return ImageFont.truetype(HAND, sz)


INK, MU, AC = (30, 36, 38), (96, 102, 100), (14, 122, 110)
DESK = ((208, 218, 212), (196, 208, 201))
PAPER = (252, 250, 245)


def paste_rot(cv, im, center, angle, shadow=(40, 56, 48), sh_alpha=0.3, sh_blur=10, sh_off=(4, 10)):
    r = im.rotate(angle, expand=True, resample=Image.BICUBIC)
    x, y = int(center[0] - r.width / 2), int(center[1] - r.height / 2)
    pad = sh_blur * 3
    a = Image.new('L', (r.width + 2 * pad, r.height + 2 * pad), 0)
    a.paste(r.split()[3], (pad, pad))
    sh = Image.new('RGBA', a.size, tuple(shadow) + (0,))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(sh_blur)).point(lambda v: int(v * sh_alpha)))
    cv.img.paste(sh, (x - pad + sh_off[0], y - pad + sh_off[1]), sh)
    cv.img.paste(r, (x, y), r)
    cv.refresh()


def tape(cv, cx, cy, w, h, angle, col=(150, 200, 188), alpha=0.72):
    im = Image.new('RGBA', (w, h), tuple(col) + (int(255 * alpha),))
    d = ImageDraw.Draw(im)
    for x in range(0, w, 8):
        d.line([x, 0, x, h], fill=tuple(col) + (int(255 * alpha * 0.55),), width=1)
    # 찢어진 양끝
    for yy in range(0, h, 6):
        d.polygon([(0, yy), (4, yy + 3), (0, yy + 6)], fill=(0, 0, 0, 0))
        d.polygon([(w, yy), (w - 4, yy + 3), (w, yy + 6)], fill=(0, 0, 0, 0))
    paste_rot(cv, im, (cx, cy), angle, shadow=(40, 60, 52), sh_alpha=0.18, sh_blur=3, sh_off=(1, 2))


def polaroid(c, w=186, h=228, calm=False):
    ss = 2
    im = Image.new('RGBA', (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], 10 * ss, fill=(255, 254, 250, 255))
    pw = (w - 32) * ss
    pr = person_tint(c, (pw, pw), FD, FL, 1.0, crop=person_box(c))
    tile = Image.new('RGBA', (pw, pw), tuple(FF) + (255,))
    tile.alpha_composite(pr)
    im.paste(tile, (16 * ss, 16 * ss))
    im = im.resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    f = sans(19, 'SemiBold') if calm else hand(30)
    s = c['author'] if calm else '— ' + c['author']
    d.text(((w - f.getlength(s)) / 2, h - (40 if calm else 46)), s, font=f, fill=INK + (255,))
    return im


def stamp(sz=190, col=AC, calm=False, t1='2분', t2='처방'):
    ss = 2
    n = sz * ss
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = n // 2
    d.ellipse([6, 6, n - 6, n - 6], outline=col + (255,), width=8 * ss // 2)
    d.ellipse([34, 34, n - 34, n - 34], outline=col + (255,), width=3 * ss // 2)
    f1, f2 = (noto(70 * ss // 2 + 10, 700), sans(26 * ss // 2 + 6, 'SemiBold')) if calm else (hand(104 * ss // 2 + 20), hand(60))
    d.text((cx, int(n * 0.40)), t1, font=f1, fill=col + (255,), anchor='mm')
    d.text((cx, int(n * 0.68)), t2, font=f2, fill=col + (255,), anchor='mm')
    im = im.resize((sz, sz), Image.LANCZOS)
    rng = np.random.default_rng(7)
    a = np.asarray(im.split()[3]).astype(float)
    noise = rng.random(a.shape)
    a = a * (np.where(noise > 0.05, 1.0, 0.5) * 0.9 if calm else np.where(noise > 0.12, 1.0, 0.25) * 0.88)
    im.putalpha(Image.fromarray(a.astype('uint8')))
    return im


def perf(cv, y, x0, x1, desk):
    x = x0 + 40
    while x < x1 - 40:
        cv.rect([x, y, min(x + 9, x1 - 40), y + 1], (170, 176, 170))
        x += 17
    for xx in (x0, x1):
        cv.circle(xx, y, 15, desk)


# ───────── 39 실물 카드 목업: 데스크 위의 종이 카드, 테이프·폴라로이드·도장
def d39(c):
    desk = (202, 213, 206)
    cv = Canvas(desk, 2.6, 39)
    cv.gradient(*DESK)
    cb = (60, 86, 1020, 1262)
    m = rr_mask(cb, 30)
    cv.shadow(m, (40, 60, 52), 0.3, 30, (0, 20))
    cv.rrect(cb, 30, PAPER)
    X0, X1 = 110, 970
    # 헤더
    cv.circle(X0 + 6, 160, 7, AC)
    cv.text((X0 + 26, 144), c['user_name'] + '님을 위한 책 속 조언', sans(25, 'Bold'), INK, 0.5)
    cw = 370
    im = cover_img(c, cw)
    ct = 190
    cv.cover(im, (X0, ct), (40, 56, 48), 0.3, 20, (6, 14))
    x = X0 + cw + 46
    cv.text((x, ct + 2), '명언', sans(19, 'Bold'), AC, 2)
    quote_block(cv, c, x, ct + 40, X1 - x, 320, 'kopub', INK, AC, 'marker', sizes=range(48, 32, -2), maxlines=8, weights=('Bold', 'Bold'), lh=1.34, marker_alpha=0.4)
    # 폴라로이드 (기울임)
    pol = polaroid(c)
    pcx, pcy = x + 104, ct + im.height - 114
    paste_rot(cv, pol, (pcx, pcy), 5)
    tape(cv, pcx - 4, pcy - 112, 84, 28, -8)
    cv.text((x + 222, pcy - 40), '『' + c['book'] + '』', sans(24, 'Bold'), INK)
    cv.text((x + 222, pcy - 4), '중에서', sans(20, 'Medium'), MU)
    # 점선 + 처방
    y1 = ct + im.height + 56
    perf(cv, y1, cb[0], cb[2], desk)
    label_y = y1 + 36
    cv.text((X0, label_y), '지금 해보기', sans(21, 'Bold'), AC, 1.2)
    para(cv, X0, label_y + 36, c['action'], kopub(37, 'Bold'), INK, 640, 54, 0, 3)
    st = stamp(176)
    paste_rot(cv, st, (X1 - 90, label_y + 78), -13, shadow=AC, sh_alpha=0.0)
    y2 = label_y + 36 + 54 * 2 + 52
    perf(cv, y2, cb[0], cb[2], desk)
    gap = 36
    col = (X1 - X0 - 2 * gap) // 3
    yb = y2 + 34
    for k, (lab, txt, f) in enumerate([('어제에서 읽은 것', c['fact_line'], sans(27, 'Bold')), ('부작용', c['side_effect'], sans(24, 'SemiBold')), ('빌릴 곳', c['library'], sans(27, 'Bold'))]):
        xx = X0 + k * (col + gap)
        cv.text((xx, yb), lab, hand(30), AC)
        if lab == '빌릴 곳':
            for q, part in enumerate(txt.split(' · ')):
                cv.text((xx, yb + 42 + q * 40), part, f, INK)
        else:
            para(cv, xx, yb + 42, txt, f, INK, col, int(f.size * 1.42), 0, 4)
    # 클립 대신 위쪽 테이프
    tape(cv, W // 2, 86, 150, 38, 2, (150, 200, 188), 0.75)
    return cv


def d40(c):
    desk = (202, 213, 206)
    cv = Canvas(desk, 2.6, 40)
    cv.gradient(*DESK)
    cb = (60, 70, 1020, 1280)
    cv.shadow(rr_mask(cb, 26), (40, 60, 52), 0.3, 30, (0, 20))
    cv.rrect(cb, 26, PAPER)
    X0, X1 = 110, 970
    cv.text((X0, 128), c['user_name'] + '님을 위한 책 속 조언', sans(25, 'Bold'), INK, 0.5)
    cw = 380
    im = cover_img(c, cw)
    ct = 180
    cv.cover(im, (X0, ct), (40, 56, 48), 0.3, 20, (6, 14))
    x = X0 + cw + 46
    quote_block(cv, c, x, ct + 2, X1 - x, 350, 'kopub', INK, AC, 'marker', sizes=range(48, 32, -2), maxlines=8, weights=('Bold', 'Bold'), lh=1.34, marker_alpha=0.4)
    pol = polaroid(c, calm=True)
    pcx, pcy = x + 93, ct + im.height - 114
    paste_rot(cv, pol, (pcx, pcy), 0, sh_alpha=0.25)
    cv.text((x + 222, pcy - 40), '『' + c['book'] + '』', sans(24, 'Bold'), INK)
    cv.text((x + 222, pcy - 4), '중에서', sans(20, 'Medium'), MU)
    y1 = ct + im.height + 56
    perf(cv, y1, cb[0], cb[2], desk)
    ly = y1 + 38
    cv.text((X0, ly), '오늘 해볼 것', sans(21, 'Bold'), AC, 1.2)
    para(cv, X0, ly + 38, c['action'], kopub(37, 'Bold'), INK, 660, 54, 0, 3)
    paste_rot(cv, stamp(150, calm=True), (X1 - 76, ly + 82), -8, shadow=AC, sh_alpha=0.0)
    y2 = ly + 38 + 54 * 2 + 54
    perf(cv, y2, cb[0], cb[2], desk)
    gap = 36
    col = (X1 - X0 - 2 * gap) // 3
    yb = y2 + 38
    for k, (lab, txt, f) in enumerate([('어제의 나', c['fact_line'], sans(27, 'Bold')), ('부작용', c['side_effect'], sans(24, 'SemiBold')), ('빌릴 곳', c['library'], sans(27, 'Bold'))]):
        xx = X0 + k * (col + gap)
        cv.text((xx, yb), lab, sans(20, 'SemiBold'), AC, 1)
        if lab == '빌릴 곳':
            for q, part in enumerate(txt.split(' · ')):
                cv.text((xx, yb + 42 + q * 40), part, f, INK)
        else:
            para(cv, xx, yb + 42, txt, f, INK, col, int(f.size * 1.42), 0, 4)
    return cv


ALL_G = dict(d39=d39, d40=d40)
