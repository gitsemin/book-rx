"""책 처방 카드 v2: 책 표지 + 명언 한 줄 + 저자명·얼굴 + 아래 처방 내용.
render_card(book, author, quote, diagnosis, action, side_effect, library='', cover=None, author_photo=None, ratio='4x5')
cover, author_photo: PIL.Image 또는 None(없으면 표지 자리 틀 / 저자 이니셜 원)."""
import io
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SANS, SANS_B = r'C:\Windows\Fonts\malgun.ttf', r'C:\Windows\Fonts\malgunbd.ttf'
SERIF = r'C:\Windows\Fonts\NotoSerifKR-VF.ttf'
BG, PANEL, INK, SUB, MUTE = '#efe9dd', '#fffdf9', '#1c1812', '#4a4239', '#8a7f72'
ORANGE, SOFT, LINE = '#e8590c', '#fde7d6', '#e6dccb'
RATIOS = {'4x5': (1080, 1350), '1x1': (1080, 1080)}
M = 60


def _sans(s, b=False):
    return ImageFont.truetype(SANS_B if b else SANS, s)


def _serif(s, weight=600):
    f = ImageFont.truetype(SERIF, s)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def _wrap(d, text, font, width):
    lines = []
    for para in str(text).split('\n'):
        cur = ''
        for word in para.split(' '):
            t = (cur + ' ' + word).strip()
            if d.textlength(t, font=font) <= width:
                cur = t; continue
            if cur: lines.append(cur); cur = ''
            for ch in word:
                if d.textlength(cur + ch, font=font) <= width: cur += ch
                else: lines.append(cur); cur = ch
        lines.append(cur)
    return lines


def _circle(img, size):
    w, h = img.size
    m = min(w, h)
    img = img.crop(((w - m) // 2, 0, (w - m) // 2 + m, m)).resize((size, size), Image.LANCZOS)  # 위쪽 기준(얼굴)
    mask = Image.new('L', (size * 3, size * 3), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size * 3 - 1, size * 3 - 1], fill=255)
    out = Image.new('RGBA', (size, size)); out.paste(img, (0, 0), mask.resize((size, size), Image.LANCZOS))
    return out


def _shadowed(base, cover, x, y):
    """표지에 부드러운 그림자."""
    sh = Image.new('RGBA', (cover.width + 120, cover.height + 120), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([60, 70, 60 + cover.width, 70 + cover.height], fill=(40, 30, 15, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    base.paste(sh, (x - 60, y - 60), sh)
    base.paste(cover, (x, y))


def render_card(book, author, quote, diagnosis, action, side_effect, library='',
                cover=None, author_photo=None, ratio='4x5'):
    W, H = RATIOS.get(ratio, RATIOS['4x5'])
    meas = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    inner = W - 2 * M
    pin = 40                       # 흰 패널 안쪽 여백
    for step in range(0, 60):
        k = 1.25 - step * 0.01
        fs = lambda v: max(int(v * k), 24)
        f_tag, f_q, f_name, f_book = _sans(fs(26), True), _serif(fs(54), 650), _sans(fs(32), True), _sans(fs(26))
        f_lab, f_act, f_body, f_foot = _sans(fs(24), True), _sans(fs(34), True), _sans(fs(28)), _sans(fs(24))
        q_ls = _wrap(meas, f'“{quote}”', f_q, inner - 20)
        a_ls = _wrap(meas, action, f_act, inner - 2 * pin)
        d_ls = _wrap(meas, diagnosis, f_body, inner - 2 * pin)
        s_ls = _wrap(meas, side_effect, f_body, inner - 2 * pin - 30)
        lh = lambda f, c=1.45: int(f.size * c)
        q_h = len(q_ls) * lh(f_q, 1.4)
        author_h = 100
        panel_in = (len(d_ls) * lh(f_body) + 22 +
                    lh(f_lab) + len(a_ls) * lh(f_act, 1.4) + 22 +
                    lh(f_lab) + len(s_ls) * lh(f_body) + (26 + lh(f_foot) if library else 0))
        panel_h = panel_in + 2 * 30
        fixed = 84 + q_h + 26 + author_h + 36 + panel_h + M       # 라벨띠 + 명언 + 저자 + 패널 + 아래 여백
        cover_h = H - fixed - 40
        top_end = 84 + cover_h + 26 + q_h + 26 + author_h
        if cover_h >= 300 and top_end <= H * 0.62:
            break
        if cover_h >= 300 and k <= 0.9:
            cover_h = min(cover_h, int(H * 0.62) - (84 + 26 + q_h + 26 + author_h)); 
            if cover_h >= 240: break
    cover_h = max(min(cover_h, int((H * 0.62) - (84 + 26 + q_h + 26 + author_h))), 240)

    img = Image.new('RGBA', (W, H), BG)
    d = ImageDraw.Draw(img)
    # 라벨
    d.rounded_rectangle([M, 36, M + 180, 36 + 44], 22, fill=ORANGE)
    d.text((M + 90, 58), 'Rx 책 처방', font=f_tag, fill='#fff', anchor='mm')
    # 표지
    y = 100
    if cover is not None:
        cw = int(cover.width * cover_h / cover.height)
        c = cover.resize((cw, cover_h), Image.LANCZOS).convert('RGBA')
        _shadowed(img, c, (W - cw) // 2, y)
    else:
        cw = int(cover_h * 0.68)
        d.rounded_rectangle([(W - cw) // 2, y, (W + cw) // 2, y + cover_h], 14, fill='#d9cdb8')
        d.text((W // 2, y + cover_h // 2), f'『{book}』', font=f_name, fill=SUB, anchor='mm')
    y += cover_h + 36
    # 명언
    d = ImageDraw.Draw(img)
    for l in q_ls:
        d.text((W // 2, y), l, font=f_q, fill=INK, anchor='ma'); y += lh(f_q, 1.4)
    y += 24
    # 저자 행 (가운데 정렬: 원 + 이름 + 책)
    name_w = max(d.textlength(author, font=f_name), d.textlength(f'『{book}』', font=f_book))
    row_w = 72 + 20 + name_w
    x0 = int((W - row_w) // 2)
    if author_photo is not None:
        img.paste(_circle(author_photo, 72), (x0, y + 6), _circle(author_photo, 72))
    else:
        d.ellipse([x0, y + 6, x0 + 72, y + 78], fill=SOFT)
        d.text((x0 + 36, y + 42), author[:1], font=f_name, fill=ORANGE, anchor='mm')
    d.ellipse([x0, y + 6, x0 + 72, y + 78], outline='#fff', width=3)
    d.text((x0 + 92, y + 10), author, font=f_name, fill=INK)
    d.text((x0 + 92, y + 10 + lh(f_name, 1.3)), f'『{book}』', font=f_book, fill=MUTE)
    y += author_h + 26
    # 흰 패널
    py = H - M - panel_h
    d.rounded_rectangle([M, py, W - M, H - M], 32, fill=PANEL, outline=LINE, width=2)
    yy = py + 30
    for l in d_ls:
        d.text((M + pin, yy), l, font=f_body, fill=SUB); yy += lh(f_body)
    yy += 22
    d.text((M + pin, yy), '2분 처방', font=f_lab, fill=ORANGE); yy += lh(f_lab)
    for l in a_ls:
        d.text((M + pin, yy), l, font=f_act, fill=INK); yy += lh(f_act, 1.4)
    yy += 22
    d.text((M + pin, yy), '부작용', font=f_lab, fill=ORANGE); yy += lh(f_lab)
    for l in s_ls:
        d.text((M + pin, yy), l, font=f_body, fill=SUB); yy += lh(f_body)
    if library:
        d.text((M + pin, yy + 26), f'빌릴 곳  {library}', font=f_foot, fill=MUTE)
    buf = io.BytesIO(); img.convert('RGB').save(buf, 'PNG')
    return buf.getvalue()


if __name__ == '__main__':
    from assets import fetch_cover, author_photo
    cv, ph = fetch_cover('4000주', '올리버 버크먼'), author_photo('올리버 버크먼')
    args = ('4000주', '올리버 버크먼', '할 일은 끝나지 않으니, 좋아하는 일은 나중이 아니라 지금.',
            '알람은 늘 맞춰 두면서 방 청소와 치과는 미루고, 8900원짜리 야식 떡볶이에서 제일 행복해하는 사람이에요.',
            '지금 켜져 있는 알람 하나를 지우고, 그 시간에 그림 낙서를 2분만 하기.',
            '할 일이 줄지 않는 걸 보고 처음엔 불안해질 수 있어요.', '성북구립도서관 · 대출 가능')
    for r in ('4x5', '1x1'):
        open(f'sample_card_a2_{r}.png', 'wb').write(render_card(*args, cover=cv, author_photo=ph, ratio=r))
    open('sample_card_a2_4x5_noimg.png', 'wb').write(render_card(*args, ratio='4x5'))
    print('ok')
