"""손그림 스케치 레이아웃: 위 띠 「○○님을 위한 책 처방」, 큰 카드 안 왼쪽 책 표지 + 오른쪽 명언(저자 얼굴이 카드 윗변을 넘어 튀어나옴, 아래 — 저자),
그 아래 내용 줄(사실, 진단, 2분 처방, 부작용, 빌릴 곳). 라이트 테마(card_light와 같은 반경·색 규칙)."""
import io, os, sys
import numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))) if 'final' in __file__ else __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from card import wrap, tw, draw_t, author_arch
from card_light import (FONTS, SANS, rr, rr_mask, grain, BG, PANEL, INK, MUTE, ACC, CARD, NB)


def render_card(book, author, quote, diagnosis, action, side_effect, library='', fact_line='', cover=None,
                author_photo=None, ratio='4x5', keyword=None, font='kopub', user_name=''):
    BODY, KWF = FONTS[font]
    W = 1080; H = 1350
    PM = 28; M = 84
    img = Image.fromarray(grain(np.ones((H, W, 3)) * np.array(BG), 3.0, 3).astype('uint8'), 'RGB')
    panel = Image.fromarray(grain(np.ones((H, W, 3)) * np.array(PANEL), 2.4, 5).astype('uint8'), 'RGB')
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.paste((60, 56, 48, 60), (0, 0), rr_mask((W, H), (PM, PM + 10, W - PM, H - PM + 10), 64))
    sh = sh.filter(ImageFilter.GaussianBlur(18)); img.paste(sh, (0, 0), sh)
    img.paste(panel, (0, 0), rr_mask((W, H), (PM, PM, W - PM, H - PM), 64))
    d = ImageDraw.Draw(img)

    # ---- 위 띠
    name = (user_name or '당신') + '님을 위한 책 처방'
    bar = (M, 72, W - M, 134)
    rr(img, bar, 31, INK)
    d = ImageDraw.Draw(img)
    nf = SANS(25, 'SemiBold')
    d.text((M + 34, 72 + 31 - 17), name, font=nf, fill=(255, 255, 255))
    d.ellipse([W - M - 44, 72 + 31 - 6, W - M - 32, 72 + 31 + 6], fill=ACC)

    # ---- 큰 카드: 왼쪽 표지, 오른쪽 명언
    hy0 = 190
    cw = 330
    if cover is not None:
        ch = int(cw * cover.height / cover.width)
        cv = cover.convert('RGB').resize((cw, ch), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 50, 2))
    else:
        ch = int(cw * 1.48); cv = Image.new('RGB', (cw, ch), (236, 238, 240))
    hy1 = hy0 + ch + 56
    hbox = (M, hy0, W - M, hy1)
    rr(img, hbox, 40, CARD, shadow=(10, 24, 40))
    cx = M + 30; cy = hy0 + 28
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.paste((60, 52, 44, 120), (0, 0), rr_mask((W, H), (cx + 8, cy + 18, cx + cw + 8, cy + ch + 18), 6))
    sh = sh.filter(ImageFilter.GaussianBlur(14)); img.paste(sh, (0, 0), sh)
    img.paste(cv, (cx, cy), rr_mask((cw, ch), (0, 0, cw, ch), 6))

    rx0 = cx + cw + 36; rx1 = W - M - 34
    rw = rx1 - rx0
    # 저자 얼굴: 카드 윗변을 넘어 튀어나온 주황 아치
    top_free = hy0 + 30
    if author_photo is not None:
        aw_, ah_, pop_ = 170, 130, 62
        al = author_arch(author_photo, aw_, ah_, pop_, sc=0.82)
        ax = rx1 - aw_ + 6; ay = hy0 - 50
        img.paste(al, (ax, ay), al)
        top_free = ay + pop_ + ah_ + 22
    d = ImageDraw.Draw(img)

    # 명언
    kw = keyword if (keyword and keyword in quote) else None
    q = quote.replace(kw, kw.replace(' ', NB), 1) if kw else quote
    foot_h = 64
    avail = hy1 - 30 - foot_h - top_free
    for qs in range(58, 29, -2):
        qf = BODY(qs); qk = KWF(qs)
        qlh = int(qs * 1.4); qtr = -qs * 0.01
        lines = wrap(q, qf, rw, qtr, maxlines=7)
        if lines and len(lines) * qlh <= avail + 10:
            break
    render_card.quote_size = qs
    kws = kw.replace(' ', NB) if kw else None
    asc, _ = qf.getmetrics()
    y = top_free - int(asc * 0.1)
    for ln in lines:
        x = rx0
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
    # — 저자 / 책
    fy = hy1 - 30 - 40
    d.rectangle([rx0, fy + 14, rx0 + 28, fy + 15], fill=INK)
    d.text((rx0 + 40, fy), author, font=SANS(24, 'Bold'), fill=INK)
    d.text((rx0 + 40, fy + 32), book, font=SANS(19, 'Medium'), fill=MUTE)

    # ---- 내용 줄들
    rows = []
    if fact_line:
        rows.append(('어제에서 읽은 것', fact_line, SANS(24, 'Medium'), INK, 26))
    if diagnosis:
        rows.append(('진단', diagnosis, SANS(22, 'Medium'), MUTE, 24))
    rows.append(('2분 처방', action, BODY(32), INK, 34))
    rows.append(('부작용', side_effect, SANS(22, 'Medium'), MUTE, 24))
    if library:
        rows.append(('빌릴 곳', library, SANS(22, 'Medium'), INK, 24))
    tx = M + 190
    tw_max = W - M - tx
    laid = []
    for lab, txt, f, col, lh in rows:
        ls = wrap(txt, f, tw_max, 0, maxlines=3) or [txt]
        laid.append((lab, ls, f, col, lh))
    area0 = hy1 + 36
    area1 = H - PM - 54
    need = sum(len(ls) * lh + 40 for _, ls, _, _, lh in laid)
    extra = max(0, (area1 - area0 - need) / max(1, len(laid)))
    y = area0
    for i, (lab, ls, f, col, lh) in enumerate(laid):
        d.rectangle([M, y, W - M, y], fill=(218, 218, 213))
        yy = y + 20 + extra / 2
        d.text((M, yy + 4), lab, font=SANS(19, 'SemiBold'), fill=MUTE if lab != '2분 처방' else ACC)
        for ln in ls:
            draw_t(d, (tx, yy), ln, f, col, 0); yy += lh
        y += len(ls) * lh + 40 + extra
    render_card.rows_end = y

    bio = io.BytesIO(); img.save(bio, 'PNG')
    return bio.getvalue()


if __name__ == '__main__':
    from assets import fetch_cover, author_photo
    here = os.path.dirname(os.path.abspath(__file__))
    cover = fetch_cover('4000주', '올리버 버크먼'); photo = author_photo('올리버 버크먼')
    base = dict(book='4000주', author='올리버 버크먼', fact_line='알람 7개 · 어제 3시 취침',
                diagnosis='알람은 늘 맞춰 두면서 방 청소와 치과는 미루고, 야식 떡볶이에서 제일 행복해하는 사람이에요.',
                quote='좋아하는 일은 다 끝낸 다음이 아니라, 끝나지 않는 지금 해도 된다고 이 책은 말해요.',
                keyword='끝나지 않는 지금', action='지금 켜져 있는 알람 하나를 지우고, 그 시간에 그림 낙서를 2분만 하기.',
                side_effect='할 일이 줄지 않는 걸 보고 처음엔 불안해질 수 있어요.', library='성북구립도서관 · 대출 가능',
                cover=cover, author_photo=photo, user_name='지인')
    for f in (sys.argv[1:] or ['noto', 'kopub']):
        open(os.path.join(here, f'sketch_{f}.png'), 'wb').write(render_card(**{**base, 'font': f}))
        print(f, render_card.quote_size, render_card.rows_end)
