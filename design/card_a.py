"""책 처방 카드 (최종: d40 '책상 위 종이 카드').
render_card(book, author, quote, diagnosis, action, side_effect, library='', fact_line='', cover=None,
            author_photo=None, ratio='4x5', keyword=None, user_name='', checked_at=None) -> PNG bytes

- cover / author_photo: PIL.Image 또는 이미지 bytes. 없으면 자리표시로 대체.
- quote: 따옴표 없이 줄 것. keyword 가 quote 안에 있으면 형광펜으로 강조한다.
- library: '성북구립도서관 · 대출 가능' 처럼 '이름 · 상태'. 비우면 조회 스트립을 뺀다.
- diagnosis 는 이 디자인에서 쓰지 않는다(자리 없음). 시그니처 호환용.
- ratio 는 4x5(1080x1350)만 지원한다. 다른 값도 4x5로 그린다.
"""
import io, re
import pathlib, os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
F7 = os.path.join(HERE, 'final7')
if F7 not in sys.path:
    sys.path.insert(0, F7)
from PIL import Image, ImageDraw
from lib import *
from designs_g import polaroid, stamp, perf, paste_rot, DESK, PAPER, INK, MU, AC


def _paper_texture(cv, mask, amp=3.5, seed=5):
    """엠보싱 종이(코튼지) 질감: 고른 알갱이 높이맵에 왼쪽 위 빛을 비춰 볼록오목만 살린다. 얼룩, 섬유결은 없다."""
    w, h = cv.img.size
    rng = np.random.default_rng(seed)
    base = rng.normal(0, 1, (h, w)).astype(np.float32)
    g1 = np.asarray(Image.fromarray(((base - base.min()) / np.ptp(base) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), np.float32)
    g2 = np.asarray(Image.fromarray(((base - base.min()) / np.ptp(base) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3.2)), np.float32)
    hmap = (g1 - g1.mean()) / g1.std() * 0.65 + (g2 - g2.mean()) / g2.std() * 0.35
    gy, gx = np.gradient(hmap)
    shade = -(gx * 0.7071 + gy * 0.7071)
    shade = shade / (np.abs(shade).std() + 1e-6)
    t = shade * amp * 0.35
    m = np.asarray(mask, np.float32)[..., None] / 255
    a = np.asarray(cv.img, np.float32) + t[..., None] * m
    cv.img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')
    cv.refresh()


def _perf(cv, y, x0, x1):
    x = x0 + 40
    while x < x1 - 40:
        cv.rect([x, y, min(x + 9, x1 - 40), y + 1], (170, 176, 170))
        x += 17


def _clean(t):
    """카드에 보이는 글에서 하이픈·줄표·가운뎃점을 뺀다."""
    if not t:
        return t
    for a, b in ((' · ', ', '), ('·', ' '), (' — ', ', '), ('—', ', '), (' - ', ', '), (' – ', ', ')):
        t = t.replace(a, b)
    return t


def _img(x):
    if x is None:
        return None
    if isinstance(x, (bytes, bytearray)):
        return Image.open(io.BytesIO(x)).convert('RGB')
    return x.convert('RGB')


def _placeholder_cover(book, w=300, h=444):
    im = Image.new('RGB', (w, h), (236, 238, 236))
    d = ImageDraw.Draw(im)
    f = noto(44, 700)
    d.text((w / 2 - f.getlength(book) / 2, h / 2 - 30), book, font=f, fill=(60, 70, 66))
    return im


def _live_strip(cv, box, library, stamp_txt):
    """도서관 조회 결과: 장식 없이 이름 + 상태 + 조회 시각만. 위에 가는 선 하나."""
    x0, y0, x1, y1 = box
    cv.rect([x0, y0, x1, y0], (176, 184, 178))
    name, _, status = library.partition(' · ')
    cv.text((x0, y0 + 22), '빌릴 곳', sans(20, 'SemiBold'), AC, 1)
    nf = sans(30, 'Bold')
    cv.text((x0, y0 + 56), name, nf, INK)
    if status:
        ok = not any(k in status for k in ('불가', '대출중', '대출 중', '없'))
        sx = x0 + int(tw(nf, name)) + 24
        pf = sans(24, 'Bold')
        pw = int(tw(pf, status)) + 40
        cv.rrect((sx, y0 + 54, sx + pw, y0 + 98), 22, (206, 234, 224) if ok else (240, 222, 216))
        cv.text((sx + 20, y0 + 60), status, pf, AC if ok else (150, 80, 70))
    cv.text_right(x1, y0 + 62, stamp_txt.replace(' 기준', ' 조회'), sans(20, 'Medium'), MU)


def _clip(text, font, width, maxlines):
    """글이 정해진 줄 수를 넘으면 끝을 줄이고 …를 붙인다. 카드 밖으로 나가거나 그리기가 실패하지 않게."""
    t = text or ''
    while len(t) > 4 and wrap_lines(t, font, width, 0, maxlines) is None:
        t = t[:-4].rstrip(' ,.!?') + '…'
    return t


def _cover_bg(cover):
    """표지에서 대표색 둘을 뽑아 부드러운 배경 그라데이션 (위, 아래)을 만든다. 실패하면 기본 배경."""
    try:
        import colorsys
        im = cover.convert('RGB').resize((60, 90))
        q = im.quantize(8, method=Image.MEDIANCUT)
        pal = q.getpalette()[:24]
        cnt = sorted(q.getcolors(), reverse=True)
        cands = []
        for n, i in cnt:
            r, g, b = pal[i * 3:i * 3 + 3]
            h, sa, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if v < 0.18 or (v > 0.9 and sa < 0.12) or sa < 0.12:
                continue
            cands.append((n * (0.25 + sa), (r, g, b), h))
        if not cands:
            return DESK
        cands.sort(reverse=True)
        c1 = cands[0][1]
        c2 = next((c for _, c, h in cands[1:] if abs(h - cands[0][2]) > 0.06 and abs(h - cands[0][2]) < 0.94), None)
        if c2 is None:
            c2 = tuple(int(v * 0.8) for v in c1)
        def soft(c, k):
            return tuple(int(v * k + 232 * (1 - k)) for v in c)
        return soft(c1, 0.55), soft(c2, 0.62)
    except Exception:
        return DESK


def _bind(t):
    """한 글자 말('건','게')과 '뜻이야' 같은 끝말이 줄 머리에 혼자 떨어지지 않게 앞 말에 붙인다."""
    t = re.sub(r' (?=\S( |$))', NB, t)
    t = re.sub(r' (?=(는|라는) 뜻이야\.?$)', NB, t)
    t = re.sub(r' (?=뜻이야\.?$)', NB, t)
    return t


def render_card(book, author, quote, diagnosis, action, side_effect, library='', fact_line='', cover=None,
                author_photo=None, ratio='4x5', keyword=None, user_name='', checked_at=None, advice='', also_card=False, meaning=''):
    quote, action, side_effect, fact_line, author, book = [_clean(v) for v in (quote, action, side_effect, fact_line, author, book)]
    advice = _clean(advice) if advice else ''
    cover = _img(cover) or _placeholder_cover(book)
    photo = _img(author_photo)
    q = quote.strip()
    if not q.startswith('“'):
        q = '“' + q.strip('"') + '”'
    kw = keyword if keyword and keyword in q else None
    c = dict(book=book, author=author, quote=q, keyword=kw, cover=cover, photo=photo, user_name=(user_name or '').strip())
    now = checked_at or datetime.datetime.now()
    stamp_txt = now.strftime('%m.%d %H:%M 기준') if hasattr(now, 'strftime') else str(now)

    desk = (202, 213, 206)
    cb = (60, 70, 1020, 1280)
    X0, X1 = 110, 970
    cw = 318 if advice else 350
    im = cover_img(c, cw)
    ct = 166
    y1 = ct + im.height + 46
    ly = y1 + 34
    # '이 책이 주는 답': 잘라 내지 않는다. 글자를 줄여 가며(37→22) 세 줄, 그래도 넘치면 네 줄까지 허용한다
    fs_a = 37
    while True:
        _n = len(wrap_lines(action, kopub(fs_a, 'Bold'), 660, 0, 12) or [action] * 12)
        if _n <= (2 if fs_a > 28 else 3 if fs_a > 25 else 4) or fs_a <= 22:
            break
        fs_a -= 1
    fa = kopub(fs_a, 'Bold')
    action = _clip(action, fa, 660, 4)
    n_act = len(wrap_lines(action, fa, 660, 0, 4) or [action])
    y2 = ly + 38 + int(fs_a * 1.46) * max(n_act, 2) + 30
    # 아래 두 칸(근거·부작용)도 두 줄을 넘으면 세 줄까지 쓴다
    _cf = sans(24, 'Bold')
    _cc = 1 + (1 if fact_line else 0)
    _cw = (X1 - X0 - 40 * (_cc - 1)) // _cc
    n_col = 2
    for _t, _f in ([(fact_line, sans(24, 'Bold'))] if fact_line else []) + [(side_effect, sans(22, 'SemiBold'))]:
        if wrap_lines(_t, _f, _cw, 0, 2) is None:
            n_col = 3
    _clh = int(_cf.size * 1.4)
    if advice:
        # 조언 줄 수까지 계산해 카드 아래 여백이 모자라면 표지를 조금 줄인다
        advice = _clip(advice, kopub(22, 'Medium'), X1 - X0, 3)
        n_adv = min(3, len(wrap_lines(advice, kopub(24, 'Medium'), X1 - X0, 0, 6) or [0, 0, 0]))
        while cw > 200 and (y2 + 26 + 38 + n_col * _clh + 22 + 54 + n_adv * int(24 * 1.4)) > 1280 - 46:
            cw -= 10
            im = cover_img(c, cw)
            y1 = ct + im.height + 46
            ly = y1 + 34
            y2 = ly + 38 + int(fs_a * 1.46) * max(n_act, 2) + 30
    elif library:
        while cw > 200 and (y2 + 26 + 38 + n_col * _clh + 30) > 1280 - 30 - 108 - 34:
            cw -= 10
            im = cover_img(c, cw)
            y1 = ct + im.height + 46
            ly = y1 + 34
            y2 = ly + 38 + int(fs_a * 1.46) * max(n_act, 2) + 30
    # 카드 본체: 절취선 양끝을 실제로 도려낸 모양
    cardm = rr_mask(cb, 26)
    cut = Image.new('L', (W, H), 0)
    dcut = ImageDraw.Draw(cut)
    for yy in (y1, y2):
        for xx in (cb[0], cb[2]):
            dcut.ellipse([xx - 15, yy - 15, xx + 15, yy + 15], fill=255)
    cardm = ImageChops.subtract(cardm, cut.filter(ImageFilter.GaussianBlur(0.6)))
    cv = Canvas(desk, 2.6, 40)
    _bgt, _bgb = _cover_bg(cover)
    cv.gradient(_bgt, _bgb, angle=0.55)
    cv.shadow(cardm, (40, 60, 52), 0.3, 30, (0, 20))
    cv.fill(cardm, PAPER)
    _paper_texture(cv, cardm)
    cv.text((X0, 118), (c['user_name'][:8] + '님을 위한 책은 바로') if c['user_name'] else '나를 위한 책 속 조언', sans(25, 'Bold'), INK, 0.5)

    cv.cover(im, (X0, ct), (40, 56, 48), 0.3, 20, (6, 14))
    x = X0 + cw + 46
    tsz = 19 if photo is not None else 27
    tw_max = X1 - x
    tf = sans(tsz, 'SemiBold' if photo is not None else 'Bold')
    ttxt = '『' + book + '』'
    while tsz > 14 and tw(tf, ttxt) > tw_max:
        tsz -= 1
        tf = sans(tsz, 'SemiBold' if photo is not None else 'Bold')
    qy, ty_off, by_off = ct + 2 + 42, ct + 4, None
    if photo is None:
        # 오른쪽 묶음(책 제목, 문장, 저자)은 문장이 짧아도 표지 높이의 세로 가운데에 놓는다
        qh = quote_block(cv, c, x, 0, X1 - x, 298, 'kopub', INK, AC, 'marker', sizes=range(48, 30, -2), maxlines=8,
                         weights=('Bold', 'Bold'), lh=1.34, marker_alpha=0.22, dry=True)[0]
        th, g1, g2, ah = int(tsz * 1.3), 38, 44, 70
        total = th + g1 + qh + g2 + ah
        top = ct + max(0, (im.height - total) // 2)
        ty_off, qy, by_off = top, top + th + g1, top + th + g1 + qh + g2
    cv.text((x, ty_off), ttxt, tf, INK)
    qh_max = 298
    if photo is not None:
        pol = polaroid(c, calm=True)
        pcx, pcy = x + 93, ct + im.height - 114
        # 문장이 폴라로이드(저자 사진) 위로 내려오지 않게, 사진 윗변까지만 쓴다
        qh_max = max(120, min(228, (pcy - pol.height // 2) - qy - 18))
    quote_block(cv, c, x, qy, X1 - x, qh_max, 'kopub', INK, AC, 'marker', sizes=range(48, 24, -2), maxlines=8,
                weights=('Bold', 'Bold'), lh=1.34, marker_alpha=0.22)
    if photo is not None:
        paste_rot(cv, pol, (pcx, pcy), 0, sh_alpha=0.25)
        if meaning:
            _head, _, _rest = meaning.strip().partition('. ')
            if not _rest:
                _head, _rest = '', meaning.strip()
            _y = pcy - 104
            if _head:
                para(cv, x + 222, _y, _head.rstrip('.') + '.', sans(20, 'Medium'), MU, X1 - (x + 222), 29, 0, 2)
                _y += 29 * 2 + 10
            _parts = _rest.split(', ')
            for _i, _cl in enumerate(_parts):
                _t = _cl + (',' if _i < len(_parts) - 1 else '')
                _y = para(cv, x + 222, _y, _bind(_t), sans(21, 'Bold'), AC, X1 - (x + 222), 30, 0, 4)
        else:
            cv.text((x + 222, pcy - 40), '『' + book + '』', sans(24, 'Bold'), INK)
            cv.text((x + 222, pcy - 4), '이 책의 생각을 담아', sans(20, 'Medium'), MU)
    else:
        by = by_off if by_off is not None else ct + im.height - 96
        if meaning:
            _head, _, _rest = meaning.strip().partition('. ')
            if not _rest:
                _head, _rest = '', meaning.strip()
            _y = by - (14 if photo is None else 70)
            _hx = x
            if photo is not None:
                # 저자 사진은 작은 동그라미로 '~가 전하는 말이야' 줄 앞에 둔다
                from PIL import ImageOps as _IO, ImageDraw as _ID
                _d = 52
                _ph = _IO.fit(photo.convert('RGB'), (_d, _d), Image.LANCZOS)
                _m = Image.new('L', (_d * 4, _d * 4), 0); _ID.Draw(_m).ellipse((0, 0, _d * 4 - 1, _d * 4 - 1), fill=255)
                _m = _m.resize((_d, _d), Image.LANCZOS)
                _rg = Image.new('RGBA', (_d + 6, _d + 6), (255, 255, 255, 0)); _ID.Draw(_rg).ellipse((0, 0, _d + 5, _d + 5), fill=(255, 255, 255, 255))
                _rg.paste(_ph, (3, 3), _m)
                paste_rot(cv, _rg, (x + 29, _y + 22), 0, sh_alpha=0.18)
                _hx = x + 68
            if _head:
                para(cv, _hx, _y + (8 if photo is not None else 0), _head.rstrip('.') + '.', sans(20, 'Medium'), MU, X1 - _hx, 28, 0, 1); _y += 36 if photo is None else 64
            para(cv, x, _y, _bind(_rest), sans(22, 'Bold'), AC, X1 - x, 31, 0, 5)
        else:
            cv.text((x, by), author, sans(27, 'Bold'), INK)
            cv.text((x, by + 40), '『' + book + '』의 생각을 담아', sans(21, 'Medium'), MU)

    _perf(cv, y1, cb[0], cb[2])
    cv.text((X0, ly), '이 책이 주는 답', sans(21, 'Bold'), AC, 1.2)
    para(cv, X0, ly + 38, action, fa, INK, 660, int(fs_a * 1.46), 0, 4)
    try:
        from PIL import Image as _PI
        _st = _PI.open(pathlib.Path(__file__).with_name('stamp_buy') / 'stamp_A_line.png').convert('RGBA').resize((150, 150), _PI.LANCZOS)
    except Exception:
        _st = stamp(140, calm=True, t1='책 속', t2='처방')
    paste_rot(cv, _st, (X1 - 72, ly + 78), -9, shadow=AC, sh_alpha=0.0)
    _perf(cv, y2, cb[0], cb[2])

    cols = []
    if fact_line:
        cols.append(('이 책을 고른 근거', fact_line, sans(24, 'Bold')))
    cols.append(('부작용', side_effect, sans(22, 'SemiBold')))
    gap = 40
    col = (X1 - X0 - gap * (len(cols) - 1)) // len(cols)
    yb = y2 + 26
    for k, (lab, txt, f) in enumerate(cols):
        xx = X0 + k * (col + gap)
        cv.text((xx, yb), lab, sans(20, 'SemiBold'), AC, 1)
        para(cv, xx, yb + 38, _clip(txt, f, col, n_col), f, INK, col, int(f.size * 1.4), 0, n_col)
    if advice and not library:
        hy = yb + 38 + n_col * _clh + 22
        cv.rect([X0, hy, X1, hy], (176, 184, 178))
        cv.text((X0, hy + 20), '이 책이 건네는 조언', sans(20, 'SemiBold'), AC, 1)
        fs_v = 26
        while fs_v > 22 and len(wrap_lines(advice, kopub(fs_v, 'Medium'), X1 - X0, 0, 6)) > 3:
            fs_v -= 1
        para(cv, X0, hy + 54, advice, kopub(fs_v, 'Medium'), INK, X1 - X0, int(fs_v * 1.4), 0, 3)
    elif library:
        sb = (X0, 1280 - 30 - 108 - 34, X1, 1280 - 30 - 34)
        _live_strip(cv, sb, library, stamp_txt)
    cv.text_right(X1, 1226, 'by semin', sans(22, 'Light'), MU)  # 카드 오른쪽 아래에 고정

    buf = io.BytesIO()
    cv.img.save(buf, 'PNG', compress_level=3)
    if also_card:  # 웹 화면용: 배경 없이 카드 모양만(절취선 홈도 뚫림)
        rgba = cv.img.convert('RGBA')
        rgba.putalpha(cardm)
        rgba = rgba.crop(cb)
        b2 = io.BytesIO()
        rgba.save(b2, 'PNG', compress_level=3)
        return buf.getvalue(), b2.getvalue()
    return buf.getvalue()


if __name__ == '__main__':
    sys.path.insert(0, os.path.join(HERE, 'final6'))
    from lib import load_assets
    cover, photo = load_assets()
    base = dict(book='4000주', author='올리버 버크먼', quote='좋아하는 일은 다 끝낸 다음이 아니라, 끝나지 않는 지금 해도 돼요.',
                diagnosis='', action='지금 켜져 있는 알람 하나를 지우고, 그 시간에 그림 낙서를 2분만 하기.',
                side_effect='할 일이 줄지 않는 걸 보고 처음엔 불안해질 수 있어요.', library='성북구립도서관 · 대출 가능',
                fact_line='알람 7개 · 어제 3시 취침', cover=cover, author_photo=photo, keyword='끝나지 않는 지금', user_name='지인')
    out = os.path.join(HERE, 'final7')
    open(os.path.join(out, 'card_a_sample.png'), 'wb').write(render_card(**base))
    open(os.path.join(out, 'card_a_nolib.png'), 'wb').write(render_card(**dict(base, library='', fact_line='')))
    open(os.path.join(out, 'card_a_nophoto.png'), 'wb').write(render_card(**dict(base, author_photo=None, library='서울도서관 · 대출 중')))
    open(os.path.join(out, 'card_a_long.png'), 'wb').write(render_card(**dict(base, quote='해야 할 일은 영원히 줄지 않으니, 가장 아끼는 것부터 오늘 먼저 하고 나머지는 남겨 두어도 된다고 오래 말해 왔어요.', keyword='오늘 먼저', action='핸드폰 알람 일곱 개 중에서 오늘 쓰지 않는 것을 전부 끄고, 그 자리에 좋아하는 일을 십 분만 넣어 보기.')))
    print('ok')
