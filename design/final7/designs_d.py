from lib import *
from designs_a import label

PALS = dict(
    burg=dict(bg=((255, 248, 239), (250, 238, 226)), ink=(110, 6, 10), mute=(160, 100, 96), acc=(172, 14, 20), rule=(232, 208, 196),
              fd=(84, 4, 8), fl=(255, 226, 214), ff=(110, 8, 12), serif='noto'),
    warm=dict(bg=((248, 243, 234), (238, 232, 220)), ink=(36, 30, 26), mute=(130, 120, 108), acc=(176, 70, 40), rule=(206, 198, 184),
              fd=(54, 40, 32), fl=(240, 226, 206), ff=(90, 66, 50), serif='kopub'),
    sage=dict(bg=((240, 242, 233), (228, 232, 220)), ink=(34, 48, 38), mute=(120, 134, 118), acc=(84, 112, 82), rule=(200, 208, 192),
              fd=(38, 54, 42), fl=(228, 234, 216), ff=(62, 84, 66), serif='kopub'),
    blue=dict(bg=((251, 251, 250), (243, 243, 242)), ink=(23, 23, 26), mute=(120, 122, 130), acc=(37, 82, 252), rule=(208, 210, 216),
              fd=(16, 36, 120), fl=(230, 236, 255), ff=(30, 66, 214), serif='sans'),
)


def _editorial(c, p, seed):
    P = PALS[p]
    ink, mute, acc, rule = P['ink'], P['mute'], P['acc'], P['rule']
    cv = Canvas(P['bg'][0], 2.8, seed)
    cv.gradient(*P['bg'])
    cv.rect([70, 70, W - 70, 71], ink); cv.rect([70, 78, W - 70, 78], ink)
    cv.text((70, 94), '책 처방', noto(26, 700) if P['serif'] == 'noto' else kopub(26, 'Bold'), ink, 2)
    cv.text_right(W - 70, 100, c['user_name'] + '님을 위해', sans(19, 'Medium'), mute)
    cv.rect([70, 140, W - 70, 140], rule)
    # 표지 (전체)
    cw = 436
    im = cover_img(c, cw)
    cv.cover(im, (70, 190), tuple(int(v * 0.5) for v in ink), 0.35, 24, (8, 20))
    x = 70 + cw + 44
    cv.text((x, 196), '명언', sans(18, 'SemiBold'), acc, 2)
    qh = 420
    quote_block(cv, c, x, 236, W - 70 - x, qh, P['serif'], ink, acc, 'underline', sizes=range(54, 30, -2), maxlines=9,
                weights=('Medium', 'Bold'), lh=1.36)
    # 저자: 얼굴 + 서명
    fs = 128
    fy = 190 + im.height - fs
    box = (x, fy, x + fs, fy + fs)
    m = rr_mask(box, 16)
    pr = person_tint(c, (fs, fs), P['fd'], P['fl'], 1.0, crop=person_box(c))
    tile = Image.new('RGB', (W, H), P['ff']); tile.paste(pr, (box[0], box[1]), pr)
    cv.shadow(m, tuple(int(v * 0.5) for v in ink), 0.3, 12, (0, 8))
    cv.put(tile, (0, 0), m)
    cv.rect([x + fs + 24, fy + 40, x + fs + 64, fy + 41], ink)
    cv.text((x + fs + 78, fy + 24), c['author'], sans(26, 'Bold'), ink)
    cv.text((x + fs + 78, fy + 64), c['book'], sans(20, 'Medium'), mute)
    y0 = 190 + im.height + 36
    cv.rect([70, y0, W - 70, y0], rule)
    col = (W - 140 - 2 * 36) // 3
    f2 = noto(30, 500) if P['serif'] == 'noto' else kopub(30, 'Medium')
    items = [('어제에서 읽은 것', c['fact_line'], sans(25, 'SemiBold')), ('2분 처방', c['action'], f2), ('부작용', c['side_effect'], sans(23, 'Medium'))]
    for i, (lab, txt, f) in enumerate(items):
        xx = 70 + i * (col + 36)
        label(cv, xx, y0 + 30, lab, acc if lab == '2분 처방' else mute, 18)
        para(cv, xx, y0 + 66, txt, f, ink if lab != '부작용' else mute, col, int(f.size * 1.5), 0, 6)
        if i:
            cv.rect([xx - 18, y0 + 30, xx - 18, y0 + 230], rule)
    yb = 1180
    cv.rect([70, yb, W - 70, yb], rule)
    cv.text((70, yb + 30), '빌릴 곳', sans(18, 'SemiBold'), mute, 1.2)
    cv.text((170, yb + 26), c['library'], sans(23, 'Medium'), ink)
    return cv


def d24(c): return _editorial(c, 'burg', 24)
def d25(c): return _editorial(c, 'warm', 25)
def d26(c): return _editorial(c, 'sage', 26)
def d27(c): return _editorial(c, 'blue', 27)


ALL_D = dict(d24=d24, d25=d25, d26=d26, d27=d27)
