"""다크 구도(예전 6번 느낌): 표지 + 저자 카드(얼굴·이름·책) + 진단, 큰 명언(코펍), 2분 처방, 부작용/빌릴 곳 줄. 팔레트 교체 가능."""
import io, os, sys
import numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))) if 'final' in __file__ else __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter
from card import wrap, tw, draw_t
from card_light import FONTS, SANS, grain, avatar, rr_mask

NB = '\u00a0'
# 배경 위, 배경 아래, 글자, 흐린 글자, 포인트
DPAL = {
    'navy':   dict(top=(11, 19, 40),  bot=(26, 40, 78),  ink=(240, 242, 247), mute=(138, 152, 184), acc=(244, 132, 86),  tile=(58, 74, 112)),
    'teal':   dict(top=(18, 52, 60),  bot=(44, 105, 117), ink=(240, 246, 244), mute=(150, 190, 190), acc=(150, 214, 186), tile=(70, 128, 138)),
    'olive':  dict(top=(40, 50, 33),  bot=(85, 99, 71),   ink=(246, 242, 228), mute=(176, 186, 156), acc=(214, 226, 140), tile=(110, 124, 92)),
    'cyan':   dict(top=(1, 30, 40),   bot=(2, 76, 95),    ink=(238, 248, 251), mute=(140, 186, 202), acc=(126, 208, 232), tile=(40, 108, 130)),
    'signal': dict(top=(14, 14, 16),  bot=(30, 30, 34),   ink=(246, 246, 246), mute=(150, 150, 156), acc=(106, 140, 255), tile=(70, 70, 78)),
}


def render_card(book, author, quote, diagnosis, action, side_effect, library='', fact_line='', cover=None,
                author_photo=None, ratio='4x5', keyword=None, palette='navy', user_name='', font='kopub'):
    P = DPAL[palette]
    INK, MUTE, ACC = P['ink'], P['mute'], P['acc']
    BODY, KWF = FONTS[font]
    W, H = 1080, 1350
    M = 70
    t = np.linspace(0, 1, H)[:, None, None]
    arr = np.array(P['top'])[None, None] * (1 - t) + np.array(P['bot'])[None, None] * t
    arr = np.repeat(arr, W, axis=1)
    img = Image.fromarray(grain(arr, 2.6, 9).astype('uint8'), 'RGB')
    d = ImageDraw.Draw(img)

    d.text((M, 62), (user_name or '당신') + '님을 위한 책 처방', font=SANS(22, 'SemiBold'), fill=MUTE)

    # ---- 표지 + 저자 카드
    cw = 300
    if cover is not None:
        ch = int(cw * cover.height / cover.width)
        cv = cover.convert('RGB').resize((cw, ch), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 50, 2))
    else:
        ch = int(cw * 1.48); cv = Image.new('RGB', (cw, ch), (236, 238, 240))
    cx, cy = M, 118
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 150), (0, 0), rr_mask((W, H), (cx + 10, cy + 24, cx + cw + 10, cy + ch + 24), 4))
    sh = sh.filter(ImageFilter.GaussianBlur(18)); img.paste(sh, (0, 0), sh)
    img.paste(cv, (cx, cy))
    d = ImageDraw.Draw(img)

    rx = cx + cw + 44
    ry = cy + 6
    if author_photo is not None:
        av, am = avatar(author_photo, 132)
        # 아바타 배경을 팔레트 톤으로
        tile = Image.new('RGB', (132, 132), P['tile'])
        g = av.convert('L')
        av2 = Image.composite(av, tile, Image.eval(g, lambda v: 255))
        img.paste(av, (rx, ry), am)
        tx = rx + 132 + 28
    else:
        tx = rx
    d = ImageDraw.Draw(img)
    d.text((tx, ry + 30), author, font=SANS(34, 'Bold'), fill=INK)
    d.text((tx, ry + 78), f'「{book}」', font=SANS(22, 'Medium'), fill=MUTE)
    dy = ry + 132 + 40
    d.rectangle([rx, dy, W - M, dy], fill=tuple(int(MUTE[i] * 0.55 + P['bot'][i] * 0.45) for i in range(3)))
    d.text((rx, dy + 24), '처방', font=SANS(20, 'SemiBold'), fill=ACC)
    if diagnosis:
        df = SANS(26, 'Medium')
        yy = dy + 62
        for ln in (wrap(diagnosis, df, W - M - rx, 0, maxlines=5) or [diagnosis]):
            draw_t(d, (rx, yy), ln, df, INK, 0); yy += 40
        diag_end = yy
    else:
        diag_end = dy + 62
    top_end = max(cy + ch, diag_end)

    # ---- 큰 명언(코펍)
    kw = keyword if (keyword and keyword in quote) else None
    q = quote.replace(kw, kw.replace(' ', NB), 1) if kw else quote
    qtop = top_end + 56
    limit = 1020
    for qs in range(78, 43, -2):
        qf = BODY(qs); qk = KWF(qs)
        qlh = int(qs * 1.42); qtr = -qs * 0.01
        lines = wrap(q, qf, W - 2 * M, qtr, maxlines=4)
        if lines and qtop + len(lines) * qlh <= limit:
            break
    render_card.quote_size = qs
    kws = kw.replace(' ', NB) if kw else None
    asc, _ = qf.getmetrics()
    y = qtop - int(asc * 0.1)
    for ln in lines:
        x = M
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
    y = max(y + 44, qtop + 12)

    # ---- 2분 처방
    d.text((M, y), '2분 처방', font=SANS(20, 'SemiBold'), fill=ACC)
    y += 40
    af = BODY(34)
    for ln in (wrap(action, af, W - 2 * M, 0, maxlines=3) or [action]):
        draw_t(d, (M, y), ln, af, INK, 0); y += 50
    render_card.action_end = y

    # ---- 맨 아래 줄: 부작용 / 빌릴 곳
    rows = [('부작용', side_effect)] + ([('빌릴 곳', library)] if library else [])
    by = H - 56 - 38 * len(rows)
    rule = tuple(int(MUTE[i] * 0.4 + P['bot'][i] * 0.6) for i in range(3))
    d.rectangle([M, by - 18, W - M, by - 18], fill=rule)
    for i, (lab, txt) in enumerate(rows):
        d.text((M, by + i * 38 + 3), lab, font=SANS(19, 'SemiBold'), fill=MUTE)
        d.text((M + 120, by + i * 38), txt, font=SANS(23, 'Medium'), fill=INK)
    render_card.overlap = y > by - 24

    bio = io.BytesIO(); img.save(bio, 'PNG')
    return bio.getvalue()


if __name__ == '__main__':
    from assets import fetch_cover, author_photo
    from card_sketch2 import BASE
    here = os.path.dirname(os.path.abspath(__file__))
    cover = fetch_cover('4000주', '올리버 버크먼'); photo = author_photo('올리버 버크먼')
    for p in (sys.argv[1:] or list(DPAL)):
        open(os.path.join(here, f'd_{p}.png'), 'wb').write(render_card(**{**BASE, 'cover': cover, 'author_photo': photo, 'palette': p}))
        print(p, render_card.quote_size, render_card.action_end, render_card.overlap)
