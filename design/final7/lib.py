"""final7 공용 도구: 캔버스, 글자(자간/키워드 강조/줄바꿈), 표지·인물 처리, 그림자, 그라데이션."""
import io, os, sys
import numpy as np
D0 = __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))) if 'final' in __file__ else __import__('os').path.dirname(__import__('os').path.abspath(__file__))
sys.path.insert(0, D0); sys.path.insert(0, os.path.join(D0, 'final6'))
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from card import wrap as _wrap, tw, crop_cover
from card_light import fpath, person_gray

W, H = 1080, 1350
NB = '\u00a0'


# ---------- 폰트
def sans(sz, w='Medium'):
    return ImageFont.truetype(fpath(f'Pretendard-{w}.otf'), sz)


def kopub(sz, w='Medium'):
    return ImageFont.truetype(fpath(f'KoPubWorld Batang {w}.ttf'), sz)


def noto(sz, w=500):
    f = ImageFont.truetype(fpath('NotoSerifKR-VF.ttf'), sz)
    try:
        f.set_variation_by_axes([w])
    except Exception:
        pass
    return f


def paper(sz, w='8ExtraBold'):
    return ImageFont.truetype(fpath(f'Paperlogy-{w}.ttf'), sz)


def suit(sz, w='Bold'):
    return ImageFont.truetype(fpath(f'SUIT-{w}.otf'), sz)


# ---------- 색
def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


# ---------- 마스크
def rr_mask(box, r, size=(W, H), ss=3):
    m = Image.new('L', (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle([v * ss for v in box], r * ss, fill=255)
    return m.resize(size, Image.LANCZOS)


def ell_mask(box, size=(W, H), ss=3):
    m = Image.new('L', (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(m).ellipse([v * ss for v in box], fill=255)
    return m.resize(size, Image.LANCZOS)


def arch_mask(box, size=(W, H), ss=3):
    x0, y0, x1, y1 = box
    r = (x1 - x0) / 2
    m = Image.new('L', (size[0] * ss, size[1] * ss), 0)
    d = ImageDraw.Draw(m)
    d.pieslice([v * ss for v in (x0, y0, x1, y0 + 2 * r)], 180, 360, fill=255)
    d.rectangle([x0 * ss, (y0 + r) * ss, x1 * ss, y1 * ss], fill=255)
    return m.resize(size, Image.LANCZOS)


# ---------- 캔버스
class Canvas:
    def __init__(self, bg=(255, 255, 255), grain_amt=2.4, seed=1, size=(W, H)):
        self.w, self.h = size
        arr = np.ones((self.h, self.w, 3)) * np.array(bg)
        self.img = Image.fromarray(self._grain(arr, grain_amt, seed).astype('uint8'), 'RGB')
        self.grain_amt = grain_amt
        self.d = ImageDraw.Draw(self.img)

    @staticmethod
    def _grain(arr, amt, seed):
        if not amt:
            return arr
        rng = np.random.default_rng(seed)
        return np.clip(arr + rng.normal(0, amt, arr.shape[:2])[:, :, None], 0, 255)

    def refresh(self):
        self.d = ImageDraw.Draw(self.img)

    def gradient(self, top, bot, box=None, angle=0, seed=2):
        x0, y0, x1, y1 = box or (0, 0, self.w, self.h)
        w, h = x1 - x0, y1 - y0
        t = np.linspace(0, 1, h)[:, None, None]
        if angle:
            xx = np.linspace(0, 1, w)[None, :, None]
            t = np.clip(t * (1 - angle) + xx * angle, 0, 1)
        arr = np.array(top)[None, None] * (1 - t) + np.array(bot)[None, None] * t
        arr = np.broadcast_to(arr, (h, w, 3))
        arr = self._grain(arr, self.grain_amt, seed)
        self.img.paste(Image.fromarray(arr.astype('uint8'), 'RGB'), (x0, y0))
        self.refresh()

    def fill(self, mask, color, alpha=1.0):
        a = mask if alpha >= 1 else mask.point(lambda v: int(v * alpha))
        self.img.paste(Image.new('RGB', self.img.size, tuple(color)), (0, 0), a)
        self.refresh()

    def glow(self, cx, cy, rx, ry, color, strength=1.0, power=1.6):
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        g = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) ** (power / 2 * 1.0))
        a = Image.fromarray(np.clip(g * 255 * strength, 0, 255).astype('uint8'), 'L')
        self.fill(a, color)

    def rect(self, box, fill):
        self.d.rectangle(box, fill=tuple(fill))

    def rrect(self, box, r, fill, alpha=1.0):
        self.fill(rr_mask(box, r, (self.w, self.h)), fill, alpha)

    def circle(self, cx, cy, r, fill, alpha=1.0):
        self.fill(ell_mask((cx - r, cy - r, cx + r, cy + r), (self.w, self.h)), fill, alpha)

    def shadow(self, mask, color=(0, 0, 0), alpha=0.35, blur=24, off=(0, 20)):
        a = mask.point(lambda v: int(v * alpha))
        a = ImageChops.offset(a, off[0], off[1]).filter(ImageFilter.GaussianBlur(blur))
        self.img.paste(Image.new('RGB', self.img.size, tuple(color)), (0, 0), a)
        self.refresh()

    def put(self, im, xy, mask=None):
        self.img.paste(im, xy, mask)
        self.refresh()

    def put_rgba(self, im, xy):
        self.img.paste(im, xy, im.split()[3] if im.mode == 'RGBA' else None)
        self.refresh()

    def cover(self, im, xy, shadow=(0, 0, 0), alpha=0.4, blur=22, off=(10, 26), radius=4):
        x, y = xy
        w, h = im.size
        m = rr_mask((x, y, x + w, y + h), radius, (self.w, self.h))
        if shadow is not None:
            self.shadow(m, shadow, alpha, blur, off)
            self.shadow(m, shadow, alpha * 0.6, 5, (off[0] // 3, off[1] // 4))
        self.img.paste(im, (x, y), rr_mask((0, 0, w, h), radius, (w, h)))
        self.refresh()

    def rot_cover(self, im, center, angle, shadow=(0, 0, 0), alpha=0.4, blur=26, off=(14, 30)):
        w, h = im.size
        rgba = im.convert('RGBA')
        rgba.putalpha(rr_mask((0, 0, w, h), 4, (w, h)))
        r = rgba.rotate(angle, resample=Image.BICUBIC, expand=True)
        x = int(center[0] - r.width / 2); y = int(center[1] - r.height / 2)
        a = Image.new('L', (self.w, self.h), 0)
        a.paste(r.split()[3], (x, y))
        self.shadow(a, shadow, alpha, blur, off)
        self.img.paste(r, (x, y), r.split()[3])
        self.refresh()

    # ----- 글자
    def text(self, xy, s, font, fill, tr=0.0):
        x, y = xy
        if not tr:
            self.d.text((x, y), s, font=font, fill=tuple(fill))
            return x + font.getlength(s)
        for ch in s:
            self.d.text((x, y), ch, font=font, fill=tuple(fill))
            x += font.getlength(ch) + tr
        return x - tr

    def text_right(self, xr, y, s, font, fill, tr=0.0):
        self.text((xr - tw(font, s, tr), y), s, font, fill, tr)

    def text_center(self, xc, y, s, font, fill, tr=0.0):
        self.text((xc - tw(font, s, tr) / 2, y), s, font, fill, tr)

    def save(self, path):
        self.img.save(path)


def wrap_lines(s, font, maxw, tr=0.0, maxlines=None):
    return _wrap(s, font, maxw, tr, maxlines)


def para(cv, x, y, s, font, fill, w, lh, tr=0.0, maxlines=4):
    ls = wrap_lines(s, font, w, tr, maxlines) or [s]
    for ln in ls:
        cv.text((x, y), ln, font, fill, tr)
        y += lh
    return y


# ---------- 명언 블록(키워드 강조)
def quote_block(cv, c, x, y, w, h, fam='kopub', ink=(20, 20, 20), acc=(200, 80, 40), mode='color',
                sizes=range(110, 30, -2), lh=1.34, maxlines=6, align='l', tr_ratio=-0.012, marker_alpha=0.35,
                min_lines=1, dry=False, marker_text=None, weights=('Medium', 'Bold')):
    """w,h 안에 들어가는 가장 큰 글자로 명언을 쓴다. 반환: (끝 y, 글자 크기, 줄 수)."""
    q = c['quote']; kw = c.get('keyword')
    if kw and kw not in q:
        kw = None
    qq = q.replace(kw, kw.replace(' ', NB), 1) if kw else q
    kws = kw.replace(' ', NB) if kw else None

    def fonts(sz):
        if fam == 'kopub':
            return kopub(sz, weights[0]), kopub(sz, weights[1])
        if fam == 'noto':
            return noto(sz, 500), noto(sz, 800)
        if fam == 'sans':
            return sans(sz, 'SemiBold'), sans(sz, 'ExtraBold')
        if fam == 'paper':
            return paper(sz, '6SemiBold'), paper(sz, '9Black')
        if fam == 'suit':
            return suit(sz, 'SemiBold'), suit(sz, 'Heavy')
        raise ValueError(fam)
    for sz in sizes:
        f, fk = fonts(sz)
        tr = sz * tr_ratio
        ls = wrap_lines(qq, f, w, tr, maxlines)
        if not ls or len(ls) < min_lines:
            continue
        if len(ls) * int(sz * lh) <= h + int(sz * 0.2):
            break
    if not ls:
        ls = wrap_lines(qq, f, w, tr, None) or [qq]
        if len(ls) > maxlines:
            ls = ls[:maxlines]
            ls[-1] = ls[-1].rstrip()[:-1] + '…'
    lhp = int(sz * lh)
    if dry:
        return y + len(ls) * lhp, sz, len(ls)
    asc, desc = f.getmetrics()
    yy = y - int(asc * 0.1)
    for ln in ls:
        segs = []
        if kws and kws in ln:
            a, _, b = ln.partition(kws)
            if a:
                segs.append((a, f, ink, False))
            segs.append((kws.replace(NB, ' '), fk, acc if mode in ('color', 'underline') else ink, True))
            if b:
                segs.append((b, f, ink, False))
        else:
            segs.append((ln.replace(NB, ' '), f, ink, False))
        total = sum(tw(sf, st, tr) for st, sf, _, _ in segs) + sum(f.getlength(' ') * 0.5 for _ in segs[1:]) * 0
        gap = f.getlength(' ') * 0.45
        total += gap * (len(segs) - 1)
        xx = x if align == 'l' else (x + (w - total) / 2 if align == 'c' else x + w - total)
        for st, sf, col, ishl in segs:
            if ishl and mode == 'marker':
                x1 = xx + tw(sf, st, tr)
                pad = int(sz * 0.08)
                mk = Image.new('L', (cv.w, cv.h), 0)
                ImageDraw.Draw(mk).rectangle([xx - pad, yy + asc * 0.28, x1 + pad, yy + asc + desc * 0.35], fill=255)
                cv.fill(mk, acc, 1.0 if marker_alpha >= 1 else marker_alpha)
                col = marker_text or ink
            xe = cv.text((xx, yy), st, sf, col, tr)
            if ishl and mode == 'underline':
                ub = yy + asc + int(desc * 0.5)
                cv.rect([xx, ub, xe, ub + max(4, sz // 22)], acc)
            xx = xe + gap
        yy += lhp
    return yy - lhp + int(sz * 1.15), sz, len(ls)


# ---------- 에셋
def load_assets():
    from assets import fetch_cover, author_photo
    cover = fetch_cover('4000주', '올리버 버크먼').convert('RGB')
    photo = author_photo('올리버 버크먼')
    return cover, photo


def cover_img(c, w, crop=False):
    im = c['cover']
    # 표지는 절대 자르지 않는다 (crop 인자는 무시)
    h = int(w * im.height / im.width)
    return im.resize((w, h), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 50, 2))


def person_tint(c, size, dark, light, alpha=1.0, flip=False, blur=0.0, crop=None):
    """키잉한 인물을 두 색 사이로 매핑한 RGBA."""
    g, al = person_gray(c['photo'])
    if crop:
        g = g.crop(crop); al = al.crop(crop)
    w, h = size
    g = g.resize((w, h), Image.LANCZOS)
    al = al.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.4))
    if blur:
        g = g.filter(ImageFilter.GaussianBlur(blur))
    if flip:
        g = g.transpose(Image.FLIP_LEFT_RIGHT); al = al.transpose(Image.FLIP_LEFT_RIGHT)
    ga = np.asarray(g).astype(float)[..., None] / 255
    arr = np.array(dark)[None, None] * (1 - ga) + np.array(light)[None, None] * ga
    out = Image.fromarray(arr.astype('uint8'), 'RGB').convert('RGBA')
    out.putalpha(al.point(lambda v: int(v * alpha)))
    return out


def person_box(c):
    """얼굴이 중심에 오는 정사각 크롭 박스(원본 300x250 기준)."""
    ph = c.get('photo')
    if ph is None or ph.size == (300, 250):
        return (50, 15, 260, 225)
    w, h = ph.size
    s = min(w, h)
    x0 = (w - s) // 2
    y0 = max(0, (h - s) // 2)
    return (x0, y0, x0 + s, y0 + s)


CONTENT = dict(
    book='4000주', author='올리버 버크먼', user_name='지인', fact_line='알람 7개 · 어제 3시 취침',
    diagnosis='알람은 늘 맞춰 두면서 방 청소와 치과는 미루고, 야식 떡볶이에서 제일 행복해하는 사람이에요.',
    quote='“좋아하는 일은 다 끝낸 다음이 아니라, 끝나지 않는 지금 해도 돼요.”',
    keyword='끝나지 않는 지금', action='지금 켜져 있는 알람 하나를 지우고, 그 시간에 그림 낙서를 2분만 하기.',
    side_effect='할 일이 줄지 않는 걸 보고 처음엔 불안해질 수 있어요.', library='성북구립도서관 · 대출 가능')
