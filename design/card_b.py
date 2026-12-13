"""팀플 공강 후보 카드. render_schedule(...) -> PNG bytes.
busy: {이름: [(요일0~4, 시작분, 끝분), ...]}  예: (1, 9*60, 10*60+30) = 화 9:00~10:30
confirmed: (요일, 시작분, 끝분) 또는 None"""
import io
from PIL import Image, ImageDraw, ImageFont

FONT = r'C:\Windows\Fonts\malgun.ttf'
FONT_B = r'C:\Windows\Fonts\malgunbd.ttf'
BG, INK, MUTE, LINE = '#fbf6ee', '#1f1a14', '#8a7f72', '#ead9c4'
ORANGE = '#e8590c'
DAYS = ['월', '화', '수', '목', '금']
START, END, STEP = 9 * 60, 18 * 60, 30
W, P = 1080, 40
LABEL_W = 90
CELL_W = (W - 2 * P - LABEL_W) // 5
CELL_H = 54


def _f(s, b=False):
    return ImageFont.truetype(FONT_B if b else FONT, s)


def _hm(m):
    return f'{m // 60}:{m % 60:02d}'


def free_count(busy, day, t0):
    t1 = t0 + STEP
    return sum(1 for spans in busy.values()
               if not any(d == day and s < t1 and e > t0 for d, s, e in spans))


def best_slots(busy, min_minutes=90, top=3):
    """모두 또는 가장 많이 비는 연속 구간 후보. [(count, day, start, end)]"""
    n = len(busy)
    out = []
    for day in range(5):
        t = START
        while t < END:
            c = free_count(busy, day, t)
            u = t
            while u < END and free_count(busy, day, u) == c:
                u += STEP
            if u - t >= min_minutes:
                out.append((c, day, t, u))
            t = u
    out.sort(key=lambda x: (-x[0], -(x[3] - x[2])))
    return out[:top]


def _shade(c, n):
    """비는 사람 수에 따라 색. 전원이면 진한 주황."""
    if c == n: return '#f08a4b'
    if c == n - 1: return '#fde3cf'
    return '#f1ece4'


def render_schedule(title, busy, confirmed=None):
    n = len(busy)
    names = list(busy)
    f_t, f_h, f_c, f_s, f_n = _f(44, True), _f(30, True), _f(24), _f(32, True), _f(28)
    rows = (END - START) // STEP
    grid_h = 56 + rows * CELL_H
    cands = best_slots(busy)
    H = 150 + grid_h + 40 + 70 + len(cands) * 84 + 90
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 14], fill=ORANGE)
    d.text((P, 44), title, font=f_t, fill=INK)
    d.text((W - P, 56), '  '.join(names), font=f_n, fill=MUTE, anchor='ra')

    gx, gy = P + LABEL_W, 150
    for i, dn in enumerate(DAYS):
        d.text((gx + i * CELL_W + CELL_W // 2, gy + 26), dn, font=f_h, fill=INK, anchor='mm')
    gy += 56
    for r in range(rows):
        t = START + r * STEP
        y = gy + r * CELL_H
        if t % 60 == 0:
            d.text((gx - 14, y + 4), str(t // 60), font=f_c, fill=MUTE, anchor='ra')
        for i in range(5):
            c = free_count(busy, i, t)
            x = gx + i * CELL_W
            d.rectangle([x, y, x + CELL_W, y + CELL_H], fill=_shade(c, n), outline=LINE)
    # 확정 시간 강조
    if confirmed:
        cd, cs, ce = confirmed
        x = gx + cd * CELL_W
        y0 = gy + (cs - START) // STEP * CELL_H
        y1 = gy + (ce - START) // STEP * CELL_H
        d.rounded_rectangle([x + 4, y0 + 4, x + CELL_W - 4, y1 - 4], 14, outline=INK, width=8)
        d.text((x + CELL_W // 2, (y0 + y1) // 2), '확정', font=f_s, fill=INK, anchor='mm')

    y = gy + rows * CELL_H + 30
    # 범례
    lx = P
    for col, txt in [('#f08a4b', f'{n}명 모두 공강'), ('#fde3cf', f'{n - 1}명 공강'), ('#f1ece4', '수업 있는 사람 많음')]:
        d.rounded_rectangle([lx, y + 6, lx + 30, y + 36], 8, fill=col, outline=LINE)
        d.text((lx + 42, y + 4), txt, font=f_c, fill=MUTE)
        lx += 270
    y += 70
    for k, (c, day, s, e) in enumerate(cands):
        top = y + k * 84
        hot = confirmed and confirmed == (day, s, e)
        d.rounded_rectangle([P, top, W - P, top + 72], 20,
                            fill='#fff', outline=ORANGE if k == 0 else LINE, width=4 if k == 0 else 2)
        d.ellipse([P + 18, top + 14, P + 62, top + 58], fill=ORANGE if k == 0 else LINE)
        d.text((P + 40, top + 36), str(k + 1), font=f_h, fill='#fff' if k == 0 else INK, anchor='mm')
        d.text((P + 90, top + 16), f'{DAYS[day]}요일  {_hm(s)} ~ {_hm(e)}', font=f_s, fill=INK)
        d.text((W - P - 24, top + 20), f'{c}/{n}명', font=f_s, fill=ORANGE if c == n else MUTE, anchor='ra')
    buf = io.BytesIO(); img.save(buf, 'PNG')
    return buf.getvalue()


if __name__ == '__main__':
    H = 60
    busy = {
        '지인': [(0, 9*H, 12*H), (0, 13*H, 15*H), (1, 13*H, 16*H), (2, 9*H, 12*H), (2, 15*H, 17*H), (3, 13*H, 15*H+30), (4, 9*H, 11*H)],
        '민수': [(0, 10*H+30, 12*H), (1, 9*H, 10*H+30), (1, 15*H, 17*H), (2, 13*H, 16*H), (3, 10*H, 12*H), (4, 9*H, 12*H)],
        '서연': [(0, 13*H, 15*H), (0, 16*H, 18*H), (1, 10*H+30, 12*H), (2, 9*H, 11*H), (3, 9*H, 12*H), (4, 14*H, 16*H)],
        '하준': [(0, 9*H, 10*H+30), (1, 12*H, 14*H), (2, 10*H+30, 12*H), (4, 13*H, 15*H), (4, 16*H, 18*H)],
    }
    best = best_slots(busy)
    print(best)
    open('sample_card_b.png', 'wb').write(render_schedule('디자인생각 팀플 · 이번 주 공강', busy, confirmed=best[0][1:] if best else None))
    print('ok')
