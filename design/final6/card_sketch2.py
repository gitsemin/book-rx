"""스케치 구도 v2. 위쪽은 가장자리까지 꽉 찬 블록 띠, 표지 뒤에 큰 원(원 위로 글자가 지나감),
저자는 뒤에서 옅은 불투명도로 깔림. 팔레트는 레퍼런스 5장에서 가져옴. 명언은 코펍 바탕, 나머지 Pretendard."""
import io, os, sys
import numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))) if 'final' in __file__ else __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from card import wrap, tw, draw_t
from card_light import FONTS, SANS, grain, person_gray, rr_mask

NB = '\u00a0'
# 이름: (배경, 띠, 원, 잉크, 포인트)
PAL = {
    'sage':    dict(bg=(236, 231, 221), bar=(84, 74, 72),   circ=(168, 181, 156), ink=(44, 40, 38),  acc=(88, 120, 78)),
    'olive':   dict(bg=(246, 242, 228), bar=(85, 99, 71),   circ=(222, 209, 178), ink=(38, 44, 32),  acc=(112, 138, 60)),
    'cyan':    dict(bg=(244, 249, 251), bar=(2, 76, 95),    circ=(174, 211, 225), ink=(1, 40, 51),   acc=(8, 128, 160)),
    'teal':    dict(bg=(238, 245, 239), bar=(44, 105, 117), circ=(196, 222, 207), ink=(24, 52, 58),  acc=(30, 134, 124)),
    'signal':  dict(bg=(250, 250, 249), bar=(23, 23, 26),   circ=(222, 230, 255), ink=(23, 23, 26),  acc=(37, 82, 252)),
    'navy':    dict(bg=(233, 236, 240), bar=(20, 33, 61),   circ=(205, 212, 226), ink=(20, 33, 61),  acc=(205, 84, 46)),
}


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def faded_author(photo, ink, size, alpha=0.42):
    """초록 배경을 지운 인물을 잉크색 단색으로, 옅게."""
    g, al = person_gray(photo)
    w, h = size
    g = g.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))
    al = al.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6))
    # 어두운 부분일수록 진하게
    shade = Image.eval(g, lambda v: int(255 - v * 0.8))
    a = ImageChops.multiply(al, shade).point(lambda v: int(v * alpha * 1.6))
    solid = Image.new('RGBA', (w, h), tuple(ink) + (255,))
    solid.putalpha(a)
    return solid


def render_card(book, author, quote, diagnosis, action, side_effect, library='', fact_line='', cover=None,
                author_photo=None, ratio='4x5', keyword=None, palette='navy', mirror=False, user_name='', font='kopub'):
    P = PAL[palette]
    BG, BAR, CIRC, INK, ACC = P['bg'], P['bar'], P['circ'], P['ink'], P['acc']
    MUTE = mix(INK, BG, 0.45)
    RULE = mix(INK, BG, 0.82)
    BODY, KWF = FONTS[font]
    W, H = 1080, 1350
    M = 70
    img = Image.fromarray(grain(np.ones((H, W, 3)) * np.array(BG), 2.6, 3).astype('uint8'), 'RGB')

    HERO0, HERO1 = 150, 800
    cw = 340
    if cover is not None:
        ch = int(cw * cover.height / cover.width)
        cv = cover.convert('RGB').resize((cw, ch), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 50, 2))
    else:
        ch = int(cw * 1.48); cv = Image.new('RGB', (cw, ch), (236, 238, 240))
    cy = HERO0 + 64
    cx = M if not mirror else W - M - cw

    # ---- 원(표지 뒤): 지름 640, 화면 가장자리로 번진다
    D = 330
    ccx = cx + cw - 30 if not mirror else cx + 30
    ccy = cy + int(ch * 0.34)
    S = 3
    m = Image.new('L', (D * S, D * S), 0)
    ImageDraw.Draw(m).ellipse([0, 0, D * S - 1, D * S - 1], fill=255)
    m = m.resize((D, D), Image.LANCZOS)
    img.paste(Image.new('RGB', (D, D), CIRC), (ccx - D // 2, ccy - D // 2), m)

    # ---- 저자(뒤, 옅게): 히어로 영역 안으로 잘라 깐다
    if author_photo is not None:
        pw, ph = 760, 633
        fa = faded_author(author_photo, INK, (pw, ph))
        px = (W - pw - 10) if not mirror else -150
        py = HERO1 - ph + 20
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        layer.paste(fa, (px, py), fa)
        clip = Image.new('L', (W, H), 0)
        ImageDraw.Draw(clip).rectangle([0, HERO0, W, HERO1], fill=255)
        layer.putalpha(ImageChops.multiply(layer.split()[3], clip))
        img.paste(layer, (0, 0), layer)

    # ---- 표지(원 앞) + 그림자
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.paste(INK + (120,), (0, 0), rr_mask((W, H), (cx + 12, cy + 26, cx + cw + 12, cy + ch + 26), 4))
    sh = sh.filter(ImageFilter.GaussianBlur(20)); img.paste(sh, (0, 0), sh)
    img.paste(cv, (cx, cy))
    d = ImageDraw.Draw(img)

    # ---- 위 띠: 가장자리까지 꽉 찬 블록
    d.rectangle([0, 0, W, 138], fill=BAR)
    nf = SANS(30, 'SemiBold')
    d.text((M, 138 // 2 - 20), (user_name or '당신') + '님을 위한 책 처방', font=nf, fill=(250, 250, 248))
    d.rectangle([W - M - 56, 138 // 2 - 1, W - M, 138 // 2 + 1], fill=ACC if palette != 'signal' else (250, 250, 248))

    # ---- 명언(원 위로)
    if not mirror:
        qx0 = cx + cw + 44; qx1 = W - M
    else:
        qx0 = M; qx1 = cx - 44
    rw = qx1 - qx0
    kw = keyword if (keyword and keyword in quote) else None
    q = quote.replace(kw, kw.replace(' ', NB), 1) if kw else quote
    foot = 78
    top = HERO0 + 70
    avail = HERO1 - 56 - foot - top
    for qs in range(58, 29, -2):
        qf = BODY(qs); qk = KWF(qs)
        qlh = int(qs * 1.42); qtr = -qs * 0.01
        lines = wrap(q, qf, rw, qtr, maxlines=7)
        if lines and len(lines) * qlh <= avail + 12:
            break
    render_card.quote_size = qs
    kws = kw.replace(' ', NB) if kw else None
    asc, _ = qf.getmetrics()
    y = top - int(asc * 0.1)
    for ln in lines:
        x = qx0
        if kws and kws in ln:
            a, _, b = ln.partition(kws)
            if a:
                x = draw_t(d, (x, y), a, qf, INK, qtr) + qtr
            x = draw_t(d, (x, y), kws.replace(NB, ' '), qk, ACC, qtr)
            if b:
                draw_t(d, (x + qf.getlength(' ') * 0.5, y), b.lstrip(), qf, INK, qtr)
        else:
            draw_t(d, (x, y), ln.replace(NB, ' '), qf, INK, qtr)
        y += qlh
    fy = y + 14
    d.rectangle([qx0, fy + 15, qx0 + 28, fy + 16], fill=INK)
    d.text((qx0 + 40, fy), author, font=SANS(25, 'Bold'), fill=INK)
    d.text((qx0 + 40, fy + 34), book, font=SANS(20, 'Medium'), fill=MUTE)

    # ---- 내용 줄
    rows = []
    if fact_line:
        rows.append(('어제에서 읽은 것', fact_line, SANS(24, 'Medium'), INK, 26))
    if diagnosis:
        rows.append(('진단', diagnosis, SANS(22, 'Medium'), MUTE, 24))
    rows.append(('2분 처방', action, BODY(32), INK, 34))
    rows.append(('부작용', side_effect, SANS(22, 'Medium'), MUTE, 24))
    if library:
        rows.append(('빌릴 곳', library, SANS(22, 'Medium'), INK, 24))
    tx = M + 190; tmax = W - M - tx
    laid = [(l, wrap(t, f, tmax, 0, maxlines=3) or [t], f, c, lh) for l, t, f, c, lh in rows]
    a0 = HERO1 + 12; a1 = H - 50
    need = sum(len(ls) * lh + 40 for _, ls, _, _, lh in laid)
    extra = max(0, (a1 - a0 - need) / len(laid))
    y = a0
    for lab, ls, f, col, lh in laid:
        d.rectangle([M, y, W - M, y], fill=RULE)
        yy = y + 20 + extra / 2
        d.text((M, yy + 4), lab, font=SANS(19, 'SemiBold'), fill=ACC if lab == '2분 처방' else MUTE)
        for ln in ls:
            draw_t(d, (tx, yy), ln, f, col, 0); yy += lh
        y += len(ls) * lh + 40 + extra
    render_card.rows_end = y

    bio = io.BytesIO(); img.save(bio, 'PNG')
    return bio.getvalue()


BASE = dict(book='4000주', author='올리버 버크먼', fact_line='알람 7개 · 어제 3시 취침',
            diagnosis='알람은 늘 맞춰 두면서 방 청소와 치과는 미루고, 야식 떡볶이에서 제일 행복해하는 사람이에요.',
            quote='좋아하는 일은 다 끝낸 다음이 아니라, 끝나지 않는 지금 해도 된다고 이 책은 말해요.',
            keyword='끝나지 않는 지금', action='지금 켜져 있는 알람 하나를 지우고, 그 시간에 그림 낙서를 2분만 하기.',
            side_effect='할 일이 줄지 않는 걸 보고 처음엔 불안해질 수 있어요.', library='성북구립도서관 · 대출 가능',
            user_name='지인')

if __name__ == '__main__':
    from assets import fetch_cover, author_photo
    here = os.path.dirname(os.path.abspath(__file__))
    cover = fetch_cover('4000주', '올리버 버크먼'); photo = author_photo('올리버 버크먼')
    jobs = [('s_sage', dict(palette='sage')), ('s_olive', dict(palette='olive')), ('s_cyan', dict(palette='cyan')),
            ('s_teal', dict(palette='teal')), ('s_signal', dict(palette='signal')), ('s_navy', dict(palette='navy')),
            ('s_olive_mirror', dict(palette='olive', mirror=True)), ('s_cyan_mirror', dict(palette='cyan', mirror=True))]
    sel = sys.argv[1:]
    for name, ov in jobs:
        if sel and name not in sel:
            continue
        open(os.path.join(here, name + '.png'), 'wb').write(render_card(**{**BASE, **ov, 'cover': cover, 'author_photo': photo}))
        print(name, render_card.quote_size, int(render_card.rows_end))
