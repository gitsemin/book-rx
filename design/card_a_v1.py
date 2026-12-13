"""책 처방 카드. render_card(book, author, quote, diagnosis, action, side_effect, library) -> PNG bytes.
vooy-shelf/server.py 의 render_card 와 같은 인자. import 만 하면 바꿔 끼울 수 있다."""
import io
from PIL import Image, ImageDraw, ImageFont

FONT = r'C:\Windows\Fonts\malgun.ttf'
FONT_B = r'C:\Windows\Fonts\malgunbd.ttf'
BG, INK, SUB, MUTE = '#fbf6ee', '#1f1a14', '#4a4239', '#8a7f72'
ORANGE, ORANGE_SOFT, LINE = '#e8590c', '#fde7d6', '#ead9c4'
W, P = 1080, 80


def _f(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def _wrap(d, text, font, width):
    """픽셀 폭 기준 줄바꿈. 공백에서 끊고, 한 단어가 너무 길면 글자 단위로 끊는다."""
    lines = []
    for para in str(text).split('\n'):
        cur = ''
        for word in para.split(' '):
            trial = (cur + ' ' + word).strip()
            if d.textlength(trial, font=font) <= width:
                cur = trial
                continue
            if cur:
                lines.append(cur)
                cur = ''
            for ch in word:
                if d.textlength(cur + ch, font=font) <= width:
                    cur += ch
                else:
                    lines.append(cur)
                    cur = ch
        lines.append(cur)
    return lines


def _render_tall(book, author, quote, diagnosis, action, side_effect, library=''):
    meas = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    inner = W - 2 * P
    lh = lambda fo, k=1.5: int(fo.size * k)

    f_tag, f_book, f_auth = _f(30, True), _f(54, True), _f(34)
    f_diag, f_quote = _f(36), _f(58, True)
    f_lab, f_act, f_side, f_foot = _f(30, True), _f(40, True), _f(34), _f(30)

    book_ls = _wrap(meas, f'『{book}』', f_book, inner)
    diag_ls = _wrap(meas, diagnosis, f_diag, inner)
    quote_ls = _wrap(meas, f'“{quote}”', f_quote, inner - 50)
    box_in = inner - 80
    act_ls = _wrap(meas, action, f_act, box_in)
    side_ls = _wrap(meas, side_effect, f_side, box_in)

    H = 120  # 위 띠
    H += len(book_ls) * lh(f_book, 1.35) + lh(f_auth) + 50
    H += len(diag_ls) * lh(f_diag) + 60
    H += len(quote_ls) * lh(f_quote, 1.45) + 70
    H += 40 + lh(f_lab) + len(act_ls) * lh(f_act) + 40 + 40   # 2분 처방 상자
    H += 28 + lh(f_lab) + len(side_ls) * lh(f_side) + 40       # 부작용 상자
    H += 70 + (lh(f_foot) + 40 if library else 0) + 60

    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 90], fill=ORANGE)
    d.text((P, 26), 'Rx  이번 주의 처방', font=f_tag, fill='#fff')
    d.text((W - P, 26), '책 처방', font=f_tag, fill='#fff', anchor='ra')

    y = 90 + 50
    for l in book_ls:
        d.text((P, y), l, font=f_book, fill=INK); y += lh(f_book, 1.35)
    d.text((P, y), author, font=f_auth, fill=MUTE); y += lh(f_auth) + 50

    for l in diag_ls:
        d.text((P, y), l, font=f_diag, fill=SUB); y += lh(f_diag)
    y += 60

    qh = len(quote_ls) * lh(f_quote, 1.45)
    d.rounded_rectangle([P, y, P + 10, y + qh], 5, fill=ORANGE)
    for l in quote_ls:
        d.text((P + 40, y), l, font=f_quote, fill=INK); y += lh(f_quote, 1.45)
    y += 70

    # 2분 처방
    bh = 40 + lh(f_lab) + len(act_ls) * lh(f_act) + 40
    d.rounded_rectangle([P, y, W - P, y + bh], 28, fill='#fff', outline=LINE, width=3)
    d.rounded_rectangle([P + 40, y + 40, P + 40 + 150, y + 40 + 46], 23, fill=ORANGE)
    d.text((P + 115, y + 63), '2분 처방', font=f_lab, fill='#fff', anchor='mm')
    yy = y + 40 + lh(f_lab) + 4
    for l in act_ls:
        d.text((P + 40, yy), l, font=f_act, fill=INK); yy += lh(f_act)
    y += bh + 28

    # 부작용
    sh = 28 + lh(f_lab) + len(side_ls) * lh(f_side) + 12
    d.rounded_rectangle([P, y, W - P, y + sh], 28, fill=ORANGE_SOFT)
    d.text((P + 40, y + 24), '부작용', font=f_lab, fill=ORANGE)
    yy = y + 24 + lh(f_lab)
    for l in side_ls:
        d.text((P + 40, yy), l, font=f_side, fill=SUB); yy += lh(f_side)
    y += sh + 50

    if library:
        d.line([P, y, W - P, y], fill=LINE, width=3)
        d.text((P, y + 28), f'빌릴 곳  {library}', font=f_foot, fill=MUTE)

    buf = io.BytesIO(); img.save(buf, 'PNG')
    return buf.getvalue()



RATIOS = {'4x5': (1080, 1350), '1x1': (1080, 1080)}
M = 60  # 가장자리 여백


def _render_fixed(size, book, author, quote, diagnosis, action, side_effect, library):
    """고정 비율. 책 제목·명언·2분 처방은 위쪽 60% 안, 진단·부작용·빌릴 곳은 아래.
    글자 크기는 안 들어가면 단계적으로 줄인다(본문 최소 약 26px)."""
    Wd, Ht = size
    meas = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    inner = Wd - 2 * M
    lh = lambda fo, k=1.5: int(fo.size * k)
    band = 70
    for step in range(0, 70):
        k = 1.5 - step * 0.01
        fs = lambda v, b=False: _f(max(int(v * k), 24), b)
        f_tag, f_book, f_auth = fs(28, True), fs(50, True), fs(30)
        f_quote, f_lab, f_act = fs(52, True), fs(26, True), fs(36, True)
        f_diag, f_side, f_foot = fs(30), fs(30), fs(26)
        book_ls = _wrap(meas, f'『{book}』', f_book, inner)
        quote_ls = _wrap(meas, f'“{quote}”', f_quote, inner - 44)
        act_ls = _wrap(meas, action, f_act, inner - 64)
        diag_ls = _wrap(meas, diagnosis, f_diag, inner)
        side_ls = _wrap(meas, side_effect, f_side, inner - 64)
        gap = int(28 * k)
        y = band + gap
        y += len(book_ls) * lh(f_book, 1.3) + lh(f_auth, 1.4) + gap
        y += len(quote_ls) * lh(f_quote, 1.4) + gap
        abh = 24 + lh(f_lab, 1.4) + len(act_ls) * lh(f_act, 1.4) + 24
        top_end = y + abh
        y = max(top_end + gap, int(Ht * 0.6) + 0) if False else top_end + gap
        y += len(diag_ls) * lh(f_diag, 1.45) + gap
        sh = 20 + lh(f_lab, 1.4) + len(side_ls) * lh(f_side, 1.4) + 20
        y += sh + gap
        if library:
            y += lh(f_foot, 1.4)
        if top_end <= Ht * 0.6 and y <= Ht - M:
            break
    img = Image.new('RGB', (Wd, Ht), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, Wd, band], fill=ORANGE)
    d.text((M, band // 2), 'Rx  이번 주의 처방', font=f_tag, fill='#fff', anchor='lm')
    d.text((Wd - M, band // 2), '책 처방', font=f_tag, fill='#fff', anchor='rm')
    y = band + gap
    for l in book_ls:
        d.text((M, y), l, font=f_book, fill=INK); y += lh(f_book, 1.3)
    d.text((M, y), author, font=f_auth, fill=MUTE); y += lh(f_auth, 1.4) + gap
    qh = len(quote_ls) * lh(f_quote, 1.4)
    d.rounded_rectangle([M, y + 6, M + 9, y + qh - 6], 4, fill=ORANGE)
    for l in quote_ls:
        d.text((M + 36, y), l, font=f_quote, fill=INK); y += lh(f_quote, 1.4)
    y += gap
    d.rounded_rectangle([M, y, Wd - M, y + abh], 24, fill='#fff', outline=LINE, width=3)
    pw = int(d.textlength('2분 처방', font=f_lab)) + 40
    d.rounded_rectangle([M + 28, y + 20, M + 28 + pw, y + 20 + lh(f_lab, 1.3)], 20, fill=ORANGE)
    d.text((M + 28 + pw // 2, y + 20 + lh(f_lab, 1.3) // 2), '2분 처방', font=f_lab, fill='#fff', anchor='mm')
    yy = y + 24 + lh(f_lab, 1.4)
    for l in act_ls:
        d.text((M + 32, yy), l, font=f_act, fill=INK); yy += lh(f_act, 1.4)
    y += abh + gap
    for l in diag_ls:
        d.text((M, y), l, font=f_diag, fill=SUB); y += lh(f_diag, 1.45)
    y += gap
    d.rounded_rectangle([M, y, Wd - M, y + sh], 24, fill=ORANGE_SOFT)
    d.text((M + 32, y + 18), '부작용', font=f_lab, fill=ORANGE)
    yy = y + 18 + lh(f_lab, 1.4)
    for l in side_ls:
        d.text((M + 32, yy), l, font=f_side, fill=SUB); yy += lh(f_side, 1.4)
    y += sh + gap
    if library:
        d.text((M, y), f'빌릴 곳  {library}', font=f_foot, fill=MUTE)
    buf = io.BytesIO(); img.save(buf, 'PNG')
    return buf.getvalue()


def render_card(book, author, quote, diagnosis, action, side_effect, library='', ratio='4x5'):
    """ratio: '4x5'(1080x1350, 기본), '1x1'(1080x1080), 'tall'(내용 길이만큼 세로로 길어짐)"""
    if ratio == 'tall':
        return _render_tall(book, author, quote, diagnosis, action, side_effect, library)
    return _render_fixed(RATIOS.get(ratio, RATIOS['4x5']), book, author, quote, diagnosis, action, side_effect, library)


if __name__ == '__main__':
    args = ('4000주', '올리버 버크먼',
                      '할 일은 끝나지 않으니, 좋아하는 일은 나중이 아니라 지금 해야 한다.',
                      '알람은 늘 맞춰 두면서 방 청소와 치과는 미루고, 8900원짜리 야식 떡볶이에서 제일 행복해하는 사람이에요. 기말이 끝나면 하겠다는 목록에 잠, 게임, 그림이 들어 있고요.',
                      '지금 켜져 있는 알람 하나를 지우고, 그 시간에 그림 낙서를 2분만 하기.',
                      '할 일이 줄지 않는 걸 보고 처음엔 불안해질 수 있어요.',
                      '성북구립도서관 · 대출 가능')
    for r in ('tall', '4x5', '1x1'):
        png = render_card(*args, ratio=r)
        open('sample_card_a.png' if r == 'tall' else f'sample_card_a_{r}.png', 'wb').write(png)
        print(r, Image.open(io.BytesIO(png)).size)
