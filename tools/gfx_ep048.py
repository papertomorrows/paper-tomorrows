"""EP048 hand-drawn motion graphics on warm paper (free, Pillow).
usage: gfx_ep046.py MODE out.mp4 [seconds] [W H]
MODE: flip, timeline, door_close, door_open, memo, levelup, three, reflect"""
import math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

MODE, OUT = sys.argv[1], sys.argv[2]
SEC = float(sys.argv[3]) if len(sys.argv) > 3 else 8
W, H = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1080, 1920)
FPS, N = 30, int(SEC * 30)
VERT = H > W
PEN = "assets/fonts/NanumPenScript-Regular.ttf"
GAE = "assets/fonts/Gaegu-Bold.ttf"
DARKINK = (43, 38, 34, 255)
LIGHT = (246, 238, 222, 255)
# dark desk background so white captions stay readable; paper objects keep dark ink
INK = DARKINK if MODE in ("calc", "weekly", "memo") else LIGHT
RED = (238, 116, 92, 255) if INK == LIGHT else (214, 92, 70, 255)
YEL = (255, 206, 84, 150)
SS = 2  # supersample for smooth strokes
TS = 1.0 if H > W else 1.4  # landscape text scale
# content box: shorts keep clear of the hook (top) and captions (lower middle)
if VERT:
    BX, BY, BW, BH = 40, 470, 1000, 690
else:
    BX, BY, BW, BH = 160, 90, 1600, 760


def paper():
    rng = np.random.default_rng(7)
    base = np.zeros((H, W, 3), np.float32) + np.array([46, 41, 37], np.float32)
    n = rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32)
    n = np.asarray(Image.fromarray(((n * 20) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) - 128
    base += n[..., None] * 0.18
    yy, xx = np.mgrid[0:H, 0:W]
    v = 1 - 0.30 * (((xx - W / 2) / (W / 1.3)) ** 2 + ((yy - H / 2) / (H / 1.3)) ** 2)
    base *= v[..., None]
    return Image.fromarray(base.clip(0, 255).astype(np.uint8)).convert("RGBA")


BG = paper()
if MODE == "pen":
    _im = Image.open(os.environ["IMG"]).convert("RGB")
    if os.environ.get("IMG_FIT"):
        _bg = _im.resize((W, int(_im.height * W / _im.width))).crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(40))
        _bg = Image.eval(_bg, lambda v: int(v * 0.45))
        _fg = _im.resize((int(_im.width * H / _im.height), H), Image.LANCZOS)
        _bg.paste(_fg, ((W - _fg.width) // 2, 0))
        _im = _bg
    _sc = max(W / _im.width, H / _im.height)
    _im = _im.resize((int(_im.width * _sc) + 1, int(_im.height * _sc) + 1), Image.LANCZOS)
    _ox, _oy = (_im.width - W) // 2, int((_im.height - H) * float(os.environ.get("IMG_Y", 0.5)))
    BG = _im.crop((_ox, _oy, _ox + W, _oy + H)).convert("RGBA")
    BX, BY, BW, BH = 0, 0, W, H


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def wob(pts, seed, amp=2.2, step=6):
    """resample a polyline into many points with a gentle hand wobble"""
    rnd = random.Random(seed)
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        k = max(2, int(L / step))
        for i in range(k):
            t = i / k
            out.append([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t])
    out.append(list(pts[-1]))
    ph1, ph2 = rnd.uniform(0, 6), rnd.uniform(0, 6)
    for i, p in enumerate(out):
        p[0] += amp * math.sin(i * 0.11 + ph1) + rnd.uniform(-0.5, 0.5)
        p[1] += amp * math.sin(i * 0.13 + ph2) + rnd.uniform(-0.5, 0.5)
    return out


def circle_pts(cx, cy, r, seed, over=1.08):
    rnd = random.Random(seed)
    a0 = rnd.uniform(0, 6.28)
    k = 90
    return [(cx + r * (1 + 0.04 * math.sin(i * 0.2)) * math.cos(a0 + 6.283 * over * i / k),
             cy + r * 0.92 * (1 + 0.04 * math.cos(i * 0.17)) * math.sin(a0 + 6.283 * over * i / k)) for i in range(k + 1)]


class C:
    """supersampled drawing canvas for the content box"""
    def __init__(s):
        s.im = Image.new("RGBA", (BW * SS, BH * SS), (0, 0, 0, 0))
        s.d = ImageDraw.Draw(s.im)

    def line(s, pts, frac=1.0, col=INK, w=6, seed=0, raw=False):
        p = pts if raw else wob(pts, seed)
        n = max(2, int(len(p) * min(1, max(0, frac))))
        if frac <= 0:
            return
        s.d.line([(x * SS, y * SS) for x, y in p[:n]], fill=col, width=int(w * SS), joint="curve")

    def text(s, xy, txt, size, col=INK, font=PEN, frac=1.0, anchor="mm", alpha=1.0):
        if frac <= 0 or alpha <= 0:
            return
        k = max(0, int(round(len(txt) * min(1, frac))))
        f = ImageFont.truetype(font, int(size * TS * SS * (1.3 if font == PEN else 1)))
        full = s.d.textbbox((0, 0), txt, font=f)
        x, y = xy[0] * SS, xy[1] * SS
        if anchor == "mm":
            x -= (full[2] - full[0]) / 2
        c = (col[0], col[1], col[2], int(col[3] * alpha))
        s.d.text((x, y), txt[:k], font=f, fill=c, anchor="lm")

    def tw(s, txt, size, font=PEN):
        f = ImageFont.truetype(font, int(size * TS * SS * (1.3 if font == PEN else 1)))
        b = s.d.textbbox((0, 0), txt, font=f)
        return (b[2] - b[0]) / SS

    def marker(s, x0, y, x1, frac, h=34, col=YEL):
        if frac <= 0:
            return
        xe = x0 + (x1 - x0) * min(1, frac)
        ov = Image.new("RGBA", s.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).rounded_rectangle([x0 * SS, (y - h / 2) * SS, xe * SS, (y + h / 2) * SS], int(10 * SS), fill=col)
        s.im = Image.alpha_composite(s.im, ov)
        s.d = ImageDraw.Draw(s.im)

    def out(s):
        return s.im.resize((BW, BH), Image.LANCZOS)


def face(c, cx, cy, r, mood, frac, seed):
    c.line(circle_pts(cx, cy, r, seed, 1.02), ease(frac * 2), w=5, seed=seed, raw=True)
    f2 = ease(frac * 2 - 1)
    if f2 <= 0:
        return
    c.d.ellipse([(cx - r * .35 - 6) * SS, (cy - r * .2 - 6) * SS, (cx - r * .35 + 6) * SS, (cy - r * .2 + 6) * SS], fill=INK)
    c.d.ellipse([(cx + r * .35 - 6) * SS, (cy - r * .2 - 6) * SS, (cx + r * .35 + 6) * SS, (cy - r * .2 + 6) * SS], fill=INK)
    sgn = -1 if mood == "sad" else 1
    m = [(cx - r * .38 + i * r * .76 / 20, cy + r * .35 + sgn * r * .22 * (1 - ((i - 10) / 10) ** 2) - (sgn * r * .1)) for i in range(21)]
    c.line(m, f2, w=5, seed=seed + 1)


def heart(c, cx, cy, s, frac, col=RED, seed=3):
    pts = [(cx + s * 16 * math.sin(t) ** 3, cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)))
           for t in np.linspace(0, 6.283, 80)]
    c.line(pts, frac, col=col, w=6, seed=seed, raw=True)


def arrow(c, p0, p1, frac, seed, col=INK, w=6):
    c.line([p0, p1], ease(frac * 1.3), col=col, w=w, seed=seed)
    if frac > 0.75:
        a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        for s_ in (+1, -1):
            q = (p1[0] - 26 * math.cos(a + s_ * 0.5), p1[1] - 26 * math.sin(a + s_ * 0.5))
            c.line([p1, q], ease((frac - 0.75) * 4), col=col, w=w, seed=seed + 5 + s_, raw=True)


def door(c, cx, by, dw, dh, openness, glow, seed):
    """door frame + panel; openness 0 closed .. 1 wide open (panel swings toward viewer)"""
    x0, x1, y0 = cx - dw / 2, cx + dw / 2, by - dh
    if glow > 0 and openness > 0.02:
        ov = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
        g = int(150 * glow * min(1, openness * 2))
        ImageDraw.Draw(ov).rectangle([x0 * SS, y0 * SS, x1 * SS, by * SS], fill=(255, 214, 120, g))
        ray = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(ray).polygon([(x0 * SS, by * SS), (x1 * SS, by * SS), ((x1 + dw * .9) * SS, (by + 120) * SS), ((x0 - dw * .9) * SS, (by + 120) * SS)], fill=(255, 214, 120, int(g * .55)))
        ray = ray.filter(ImageFilter.GaussianBlur(18 * SS))
        c.im = Image.alpha_composite(Image.alpha_composite(c.im, ray), ov)
        c.d = ImageDraw.Draw(c.im)
    c.line([(x0 - 14, by), (x0 - 14, y0 - 14), (x1 + 14, y0 - 14), (x1 + 14, by)], 1, w=7, seed=seed)
    c.line([(x0 - 70, by + 4), (x1 + 70, by + 4)], 1, w=5, seed=seed + 1)
    # panel hinged on the left edge, its free edge moves left as it opens
    sx = 1 - openness * 0.85
    fx = x0 + dw * sx
    persp = 40 * openness
    panel = [(x0, by), (x0, y0), (fx, y0 - persp), (fx, by + persp)]
    c.d.polygon([(x * SS, y * SS) for x, y in panel], fill=(122, 92, 68, 255) if INK == LIGHT else (232, 216, 190, 255))
    c.line(panel + [panel[0]], 1, w=6, seed=seed + 2)
    kx = x0 + (fx - x0) * 0.85
    c.d.ellipse([(kx - 10) * SS, (by - dh * .48 - 10) * SS, (kx + 10) * SS, (by - dh * .48 + 10) * SS], fill=INK)


def gauge(c, cx, cy, r, val, frac, seed, left="닫힘", right="열림"):
    arc = [(cx + r * math.cos(math.pi + math.pi * i / 60), cy + r * math.sin(math.pi + math.pi * i / 60)) for i in range(61)]
    c.line(arc, ease(frac * 2), w=6, seed=seed)
    if frac > .3:
        c.text((cx - r, cy + 38), left, 40, alpha=ease((frac - .3) * 3))
        c.text((cx + r, cy + 38), right, 40, col=RED, alpha=ease((frac - .3) * 3))
        a = math.pi + math.pi * val
        c.line([(cx, cy), (cx + r * .82 * math.cos(a), cy + r * .82 * math.sin(a))], 1, col=RED, w=7, seed=seed + 3, raw=True)
        c.d.ellipse([(cx - 12) * SS, (cy - 12) * SS, (cx + 12) * SS, (cy + 12) * SS], fill=RED)


def card(c, cx, cy, w, h, sx, fill):
    ww = w * abs(sx)
    pts = [(cx - ww / 2, cy - h / 2), (cx + ww / 2, cy - h / 2), (cx + ww / 2, cy + h / 2), (cx - ww / 2, cy + h / 2)]
    c.d.rounded_rectangle([(cx - ww / 2) * SS, (cy - h / 2) * SS, (cx + ww / 2) * SS, (cy + h / 2) * SS], int(26 * SS), fill=fill)
    if ww > 20:
        c.line(pts + [pts[0]], 1, w=5, seed=11)


GOLD = (255, 206, 84, 255)
PAPER = (252, 247, 236, 255)
E = os.environ.get


def glowrect(c, box, a, col=(255, 214, 120), blur=22):
    if a <= 0:
        return
    ov = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    x0, y0, x1, y1 = box
    ImageDraw.Draw(ov).rectangle([(x0 - 20) * SS, (y0 - 20) * SS, (x1 + 20) * SS, (y1 + 20) * SS], fill=col + (int(110 * a),))
    ov = ov.filter(ImageFilter.GaussianBlur(blur * SS))
    c.im = Image.alpha_composite(c.im, ov)
    ImageDraw.Draw(c.im).rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=col + (int(235 * a),))
    c.d = ImageDraw.Draw(c.im)


def rect(c, x0, y0, x1, y1, frac, seed, col=None, w=6):
    c.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], frac, col=col or INK, w=w, seed=seed)


def fit(c, txt, size, maxw, font=PEN):
    while size > 20 and c.tw(txt, size, font) > maxw:
        size -= 2
    return size


def papercard(c, x0, y0, x1, y1, r=14, fill=PAPER):
    c.d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], int(r * SS), fill=fill)


def draw(i):
    t = i / FPS * float(E("SPEED", 1))
    c = C()
    cx, cy = BW / 2, BH / 2
    if MODE == "hanok":
        labels = E("HANOK", "방|부엌|장독대|뒷간").split("|")
        n = len(labels)
        c.text((cx, 40), E("TOP", "한 해의 마지막 밤"), 64, frac=ease(t / .8) * 1.01)
        hw = BW * (.74 if VERT else .72)
        x0, x1 = cx - hw / 2, cx + hw / 2
        yb = BH - (120 if VERT else 90)
        yt = yb - (330 if VERT else 300)
        # roof curve
        roof = [(x0 - 70 + (hw + 140) * k / 40, yt - 40 - 70 * math.sin(math.pi * k / 40) + 30 * (abs(k - 20) / 20) ** 3) for k in range(41)]
        c.line(roof, ease(t / 1.2), w=7, seed=11)
        c.line([(x0, yt), (x0, yb), (x1, yb), (x1, yt)], ease((t - .3) / 1.0), w=6, seed=12)
        ww = hw / n
        for k, lb in enumerate(labels):
            wx0 = x0 + ww * k + ww * .18
            wx1 = x0 + ww * (k + 1) - ww * .18
            wy0, wy1 = yt + 60, yb - 70
            t0 = 1.4 + k * float(E("STEP", 0.9))
            on = ease((t - t0) / .5)
            glowrect(c, (wx0, wy0, wx1, wy1), on)
            rect(c, wx0, wy0, wx1, wy1, ease((t - .8) / .6), 20 + k, w=5)
            c.line([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], ease((t - .9) / .5), w=3, seed=30 + k)
            c.text(((wx0 + wx1) / 2, yb + 45), lb, 46, col=GOLD if on > .5 else INK, alpha=ease((t - 1.0) * 2))
        c.line(circle_pts(x1 + (30 if VERT else 120), 40 + (50 if VERT else 20), 30, 9, 1.0), ease((t - .2) / .8), col=GOLD, w=5, raw=True)
    elif MODE == "cup":
        words = E("CUP", "서운함|지친 마음|못 끝낸 일").split("|")
        w0, w1 = (300, 230) if VERT else (300, 220)
        h = 420 if VERT else 520
        yt, yb = cy - h / 2 + 30, cy + h / 2 + 30
        c.line([(cx - w0 / 2, yt), (cx - w1 / 2, yb), (cx + w1 / 2, yb), (cx + w0 / 2, yt)], ease(t / .8), w=7, seed=40)
        T1 = float(E("DRAIN", 3.0))
        lvl = 0.92 if t < T1 else 0.92 * (1 - ease((t - T1) / 1.6))
        if lvl > .01:
            ly = yb - (yb - yt) * lvl
            fr = (ly - yt) / (yb - yt)
            xl = cx - (w0 / 2 + (w1 / 2 - w0 / 2) * fr)
            xr = cx + (w0 / 2 + (w1 / 2 - w0 / 2) * fr)
            ov = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).polygon([(xl * SS, ly * SS), (xr * SS, ly * SS), ((cx + w1 / 2 - 6) * SS, (yb - 6) * SS), ((cx - w1 / 2 + 6) * SS, (yb - 6) * SS)], fill=(120, 170, 220, 120))
            c.im = Image.alpha_composite(c.im, ov); c.d = ImageDraw.Draw(c.im)
        for k, wd in enumerate(words):
            t0 = .8 + k * .6
            y = yt + 90 + k * (h - 160) / max(1, len(words) - 1) * .9
            rise = 0 if t < T1 else ease((t - T1 - k * .15) / 1.2) * (y - 20 + 60)
            al = ease((t - t0) * 2) * (1 - ease((t - T1 - .6 - k * .15) / .8))
            c.text((cx + (k - 1) * 30, y - rise), wd, 52, alpha=al)
        c.text((cx, BH - 30 if VERT else BH - 25), E("CUP_END", "비워야 들어와요"), 70, col=GOLD, frac=ease((t - T1 - 1.6) / .7) * 1.01)
    elif MODE == "baskets":
        names = E("BASKETS", "5분이면 끝|날짜 정하기|지우기").split("|")
        notes = [x.split(":") for x in E("NOTES", "답장:0|반품:1|약속:2|예약:1|정리:0").split("|")]
        nb = len(names)
        gap = BW / nb
        byb = BH - 70
        bw, bh = gap * .62, 230
        for k, nm in enumerate(names):
            bx = gap * (k + .5)
            c.line([(bx - bw / 2, byb - bh), (bx - bw / 2 + 20, byb), (bx + bw / 2 - 20, byb), (bx + bw / 2, byb - bh)], ease((t - k * .2) / .6), w=6, seed=50 + k)
            for j in range(1, 3):
                yy = byb - bh * j / 3
                c.line([(bx - bw / 2 + 8 * j, yy), (bx + bw / 2 - 8 * j, yy)], ease((t - k * .2 - .3) / .6), w=3, seed=55 + k * 3 + j)
            c.text((bx, byb + 40), nm, 44, col=GOLD, alpha=ease((t - .6) * 2))
        per = float(E("PER", 0.8))
        cnt = [0] * nb
        for j, (tx, b) in enumerate(notes):
            b = int(b)
            t0 = 1.2 + j * per
            if t < t0:
                continue
            a = ease((t - t0 - .35) / .5)
            sx_ = cx + (j % 2 * 2 - 1) * 60
            sy_ = 80
            tx_ = gap * (b + .5) + (cnt[b] % 2 * 2 - 1) * 70
            ty_ = byb - bh * .7 - cnt[b] * 40
            x = sx_ + (tx_ - sx_) * a
            y = sy_ + (ty_ - sy_) * a
            w_ = c.tw(tx, 54) + 50
            papercard(c, x - w_ / 2, y - 42, x + w_ / 2, y + 42, 8)
            c.text((x, y), tx, 54, col=DARKINK)
            cnt[b] += 1
    elif MODE == "compass":
        words = E("WORDS", "풍요|설렘|평화").split("|")
        r = 210 if VERT else 230
        ccx, ccy = (cx, cy + 20) if VERT else (cx - 330, cy + 10)
        c.line(circle_pts(ccx, ccy, r, 61, 1.02), ease(t / 1.0), w=6, raw=True)
        c.line(circle_pts(ccx, ccy, r * .82, 62, 1.02), ease((t - .3) / 1.0), w=3, raw=True)
        for k, d_ in enumerate("북동남서"):
            a = -math.pi / 2 + k * math.pi / 2
            c.text((ccx + r * 1.14 * math.cos(a), ccy + r * 1.14 * math.sin(a) - 14), d_, 34, alpha=ease((t - .8) * 2))
        ang = -math.pi / 2 + 1.3 * math.sin(t * 3.2) * math.exp(-t * .55)
        tip = (ccx + r * .74 * math.cos(ang), ccy + r * .74 * math.sin(ang))
        tail = (ccx - r * .5 * math.cos(ang), ccy - r * .5 * math.sin(ang))
        nx, ny = -math.sin(ang) * 18, math.cos(ang) * 18
        if t > .6:
            c.d.polygon([(tip[0] * SS, tip[1] * SS), ((ccx + nx) * SS, (ccy + ny) * SS), ((ccx - nx) * SS, (ccy - ny) * SS)], fill=RED)
            c.d.polygon([(tail[0] * SS, tail[1] * SS), ((ccx + nx) * SS, (ccy + ny) * SS), ((ccx - nx) * SS, (ccy - ny) * SS)], fill=INK)
        c.text((cx if VERT else cx + 330, 50), E("CTITLE", "내년의 나침반"), 62, frac=ease((t - .4) / .8) * 1.01)
        for k, wd in enumerate(words):
            t0 = 2.2 + k * .8
            if VERT:
                pos = (cx + (k - 1) * 300, BH - 60)
            else:
                pos = (cx + 330, 200 + k * 170)
            c.text(pos, wd, 84, col=GOLD, frac=ease((t - t0) / .5) * 1.01)
    elif MODE == "rooms":
        labels = E("ROOMS", "돈과 일|건강|사랑과 관계|나만의 즐거움").split("|")
        hw = BW * (.9 if VERT else .62)
        hh = BH * (.72 if VERT else .74)
        x0, x1 = cx - hw / 2, cx + hw / 2
        y1 = BH - 20
        y0 = y1 - hh
        c.line([(x0 - 30, y0), (cx, y0 - (150 if VERT else 120)), (x1 + 30, y0)], ease(t / .8), w=7, seed=70)
        rect(c, x0, y0, x1, y1, ease((t - .3) / .9), 71, w=6)
        c.line([(cx, y0), (cx, y1)], ease((t - .8) / .6), w=5, seed=72)
        my = (y0 + y1) / 2
        c.line([(x0, my), (x1, my)], ease((t - .9) / .6), w=5, seed=73)
        for k, lb in enumerate(labels):
            rx = x0 + hw * (.25 + .5 * (k % 2))
            ry = y0 + hh * (.25 + .5 * (k // 2))
            t0 = 1.5 + k * .8
            on = ease((t - t0) / .4)
            if on > 0:
                ov = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
                ImageDraw.Draw(ov).rectangle([(x0 + hw / 2 * (k % 2) + 8) * SS, (y0 + hh / 2 * (k // 2) + 8) * SS, (x0 + hw / 2 * (k % 2 + 1) - 8) * SS, (y0 + hh / 2 * (k // 2 + 1) - 8) * SS], fill=(255, 214, 120, int(60 * on)))
                c.im = Image.alpha_composite(c.im, ov); c.d = ImageDraw.Draw(c.im)
            c.text((rx, ry), lb, 56 if VERT else 60, col=GOLD, frac=ease((t - t0) / .5) * 1.01)
    elif MODE == "quest":
        main = E("QMAIN", "부수입 30만 원 만들기")
        sides = E("QSIDE", "매일 스트레칭|주말에 산책").split("|")
        pw, ph = (940, 640) if VERT else (1180, 700)
        x0, y0 = cx - pw / 2, cy - ph / 2
        a = ease(t / .4)
        c.d.rounded_rectangle([x0 * SS, y0 * SS, (x0 + pw) * SS, (y0 + ph) * SS], int(22 * SS), fill=(24, 28, 44, int(235 * a)))
        c.d.rounded_rectangle([x0 * SS, y0 * SS, (x0 + pw) * SS, (y0 + ph) * SS], int(22 * SS), outline=GOLD, width=int(5 * SS))
        c.text((x0 + 50, y0 + 70), E("QTITLE", "퀘스트 · 시즌 1"), 54, col=GOLD, font=GAE, anchor="lm", alpha=a)
        c.d.line([(x0 + 40) * SS, (y0 + 125) * SS, (x0 + pw - 40) * SS, (y0 + 125) * SS], fill=(255, 206, 84, 120), width=2 * SS)
        rows = [("★ 메인", main, True)] + [("· 사이드", s_, False) for s_ in sides]
        for k, (tag, txt, mn) in enumerate(rows):
            yy = y0 + 200 + k * (ph - 260) / max(1, len(rows) - .3)
            t0 = .8 + k * .9
            al = ease((t - t0) * 2.5)
            c.text((x0 + 60, yy), tag, 44 if mn else 36, col=GOLD if mn else (200, 200, 210, 255), font=GAE, anchor="lm", alpha=al)
            c.text((x0 + (250 if VERT else 260), yy), txt, 50 if mn else 40, col=LIGHT, font=GAE, anchor="lm", frac=ease((t - t0) / .6) * 1.01)
            bx0, bx1 = x0 + (250 if VERT else 260), x0 + pw - 70
            byy = yy + 48
            prog = (.35 if mn else .15) * ease((t - t0 - .6) / 1.2)
            if al > 0:
                c.d.rounded_rectangle([bx0 * SS, (byy - 8) * SS, bx1 * SS, (byy + 8) * SS], int(8 * SS), fill=(70, 74, 92, int(255 * al)))
                if prog > 0:
                    c.d.rounded_rectangle([bx0 * SS, (byy - 8) * SS, (bx0 + (bx1 - bx0) * prog) * SS, (byy + 8) * SS], int(8 * SS), fill=GOLD if mn else (130, 200, 160, 255))
    elif MODE == "cut":
        parts = [p.split("~") for p in E("CUT", "시즌 목표~부수입 30만 원|이번 주~해 줄 수 있는 것 3가지|오늘 20분~하는 사람 3명 찾기").split("|")]
        n = len(parts)
        for k, (hd, sub) in enumerate(parts):
            t0 = .3 + k * 1.3
            s_ = 1 - k * .2
            if VERT:
                bw, bh = 860 - k * 60, 190
                bx, by = cx, 90 + k * 230
            else:
                bw, bh = 500 - k * 30, 300 - k * 40
                bx, by = 270 + k * 530, cy
            a = ease((t - t0) / .5)
            if a <= 0:
                continue
            papercard(c, bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2, 16, fill=(252, 247, 236, int(255 * a)))
            c.text((bx, by - bh * .18), hd, fit(c, hd, 52, bw - 40), col=RED, alpha=a)
            c.text((bx, by + bh * .2), sub, fit(c, sub, 42, bw - 40), col=DARKINK, frac=ease((t - t0 - .3) / .6) * 1.01)
            if k < n - 1 and t > t0 + .8:
                if VERT:
                    arrow(c, (bx, by + bh / 2 + 8), (bx, by + 230 - 190 / 2 - 8), ease((t - t0 - .8) / .4), 80 + k)
                else:
                    arrow(c, (bx + bw / 2 + 12, by), (bx + 530 - (500 - (k + 1) * 30) / 2 - 12, by), ease((t - t0 - .8) / .4), 80 + k)
    elif MODE == "daybar":
        blocks = [b.split(":") for b in E("DAY", "7-8:준비|8-9:이동|9-18:일|18-19:이동|19-21:집안일|23-24:잠").split("|")]
        gapsel = E("GAP", "22-22.33:퀘스트 20분")
        H0, H1 = 7, 24
        x0, x1 = (60, BW - 60)
        yb = cy - 20
        bh = 120 if VERT else 140
        def X(h):
            return x0 + (x1 - x0) * (h - H0) / (H1 - H0)
        c.text((cx, 50), E("DTITLE", "평일 하루"), 60, frac=ease(t / .6) * 1.01)
        rect(c, x0, yb - bh / 2, x1, yb + bh / 2, ease((t - .2) / .8), 90, w=5)
        for hh in range(H0, H1 + 1, 3):
            c.text((X(hh), yb + bh / 2 + 40), str(hh), 34, alpha=ease((t - .6) * 2))
        cols = [(120, 140, 170), (150, 130, 170), (110, 150, 140), (170, 140, 110)]
        for k, (rg, lb) in enumerate(blocks):
            a_, b_ = map(float, rg.split("-"))
            t0 = 1.0 + k * .45
            p = ease((t - t0) / .4)
            if p <= 0:
                continue
            ov = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).rectangle([(X(a_) + 3) * SS, (yb - bh / 2 + 3) * SS, (X(a_) + (X(b_) - X(a_)) * p - 3) * SS, (yb + bh / 2 - 3) * SS], fill=cols[k % 4] + (220,))
            c.im = Image.alpha_composite(c.im, ov); c.d = ImageDraw.Draw(c.im)
            if X(b_) - X(a_) > 90:
                c.text(((X(a_) + X(b_)) / 2, yb - 4), lb, 36, alpha=p)
        tg = 1.0 + len(blocks) * .45 + .3
        rg, lb = gapsel.split(":")
        a_, b_ = map(float, rg.split("-"))
        pulse = (0.6 + 0.4 * math.sin((t - tg) * 6)) * ease((t - tg) / .4)
        if pulse > 0:
            glowrect(c, (X(a_), yb - bh / 2 + 4, max(X(b_), X(a_) + 14), yb + bh / 2 - 4), pulse)
            arrow(c, (X(a_) - 60, yb - bh / 2 - 150), (X(a_) + 4, yb - bh / 2 - 12), ease((t - tg) / .5), 95, col=GOLD)
            c.text((X(a_) - 70, yb - bh / 2 - 190), lb, 56, col=GOLD, frac=ease((t - tg - .3) / .5) * 1.01)
    elif MODE in ("calc", "weekly", "memo"):
        pw, ph = (880, 620) if VERT else (1300, 700)
        x0, y0 = cx - pw / 2, cy - ph / 2
        papercard(c, x0, y0, x0 + pw, y0 + ph, 16)
        for k in range(1, 6):
            yy = y0 + k * ph / 6
            c.d.line([(x0 + 30) * SS, yy * SS, (x0 + pw - 30) * SS, yy * SS], fill=(150, 180, 210, 120), width=2 * SS)
        for k in range(7):
            hx = x0 + 60 + k * (pw - 120) / 6
            c.line(circle_pts(hx, y0 - 2, 14, 100 + k, 1.0), 1, w=4, raw=True)
        if MODE in ("calc", "memo"):
            lines = E("LINES", "하루 20분 × 석 달|= 1,800분|= 30시간").split("|")
            for k, ln in enumerate(lines):
                t0 = .3 + k * 1.2
                last = k == len(lines) - 1
                sz = fit(c, ln, (110 if VERT else 120) if last else (70 if VERT else 80), pw - 80)
                yy = y0 + ph * (.25 + .27 * k) if len(lines) == 3 else y0 + ph * (.3 + .4 * k)
                if last and t > t0 + .8:
                    w2 = c.tw(ln, sz)
                    c.marker(cx - w2 / 2 - 14, yy + 8, cx + w2 / 2 + 14, ease((t - t0 - .8) / .5), h=70)
                c.text((cx, yy), ln, sz, col=RED if last else DARKINK, frac=ease((t - t0) / .8) * 1.01)
        else:
            days = "월화수목금토일"
            marks = E("MARKS", "OOTOOTO")
            c.text((cx, y0 + 80), E("WTITLE", "이번 주 퀘스트"), 66, col=RED, frac=ease(t / .6) * 1.01)
            cw = (pw - 80) / 7
            for k, dd in enumerate(days):
                xx = x0 + 40 + cw * (k + .5)
                c.text((xx, y0 + 210), dd, 54, alpha=ease((t - .4) * 2))
                rect(c, xx - cw * .42, y0 + 270, xx + cw * .42, y0 + 270 + cw * .84, ease((t - .5) / .6), 120 + k, col=DARKINK, w=3)
                t0 = 1.2 + k * .45
                my = y0 + 270 + cw * .42
                if marks[k] == "O":
                    c.line(circle_pts(xx, my, cw * .28, 130 + k, 1.1), ease((t - t0) / .35), col=RED, w=6, raw=True)
                elif marks[k] == "T":
                    rr = cw * .3
                    c.line([(xx, my - rr), (xx + rr, my + rr * .7), (xx - rr, my + rr * .7), (xx, my - rr)], ease((t - t0) / .35), col=(222, 160, 40, 255), w=6, seed=140 + k)
            c.text((cx, y0 + ph - 80), E("WEND", "세모도 성공"), 76, col=RED, frac=ease((t - 4.6) / .6) * 1.01)
    elif MODE == "umbrella":
        L = E("UL", "보통 날~20분 퀘스트").split("~")
        R = E("UR", "망한 날~아이디어 한 줄").split("~")
        for k, (hd, sub) in enumerate((L, R)):
            t0 = .2 + k * 1.6
            a = ease((t - t0) / .5)
            if a <= 0:
                continue
            if VERT:
                bx, by, bw, bh = cx, 170 + k * 380, 800, 320
            else:
                bx, by, bw, bh = cx + (k * 2 - 1) * 390, cy, 660, 560
            papercard(c, bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2, 18, fill=(252, 247, 236, int(255 * a)))
            ix, iy = (bx - bw * .3, by) if VERT else (bx, by - bh * .18)
            if k == 0:
                c.line(circle_pts(ix, iy, 44, 150, 1.02), ease((t - t0 - .3) / .5), col=(230, 160, 40, 255), w=6, raw=True)
                for j in range(8):
                    a2 = j * math.pi / 4
                    c.line([(ix + 62 * math.cos(a2), iy + 62 * math.sin(a2)), (ix + 84 * math.cos(a2), iy + 84 * math.sin(a2))], ease((t - t0 - .6) / .4), col=(230, 160, 40, 255), w=5, seed=151 + j)
            else:
                arc = [(ix + 80 * math.cos(math.pi + math.pi * q / 30), iy + 80 * math.sin(math.pi + math.pi * q / 30)) for q in range(31)]
                c.line(arc, ease((t - t0 - .3) / .5), col=(80, 120, 200, 255), w=7, seed=160)
                c.line([(ix - 80, iy), (ix + 80, iy)], ease((t - t0 - .5) / .3), col=(80, 120, 200, 255), w=5, seed=161)
                c.line([(ix, iy), (ix, iy + 80), (ix - 20, iy + 96)], ease((t - t0 - .6) / .4), col=(80, 120, 200, 255), w=6, seed=162)
                for j in range(5):
                    dx = ix - 110 + j * 55
                    c.line([(dx, iy - 150 + (j % 2) * 20), (dx - 8, iy - 125 + (j % 2) * 20)], ease((t - t0 - .8) / .3), col=(80, 120, 200, 255), w=4, seed=170 + j)
            tx = (bx + bw * .12, by - 50) if VERT else (bx, by + bh * .12)
            c.text(tx, hd, 64, col=RED if k else DARKINK, alpha=a)
            c.text((tx[0], tx[1] + 95), sub, 50, col=DARKINK, frac=ease((t - t0 - .5) / .6) * 1.01)
    elif MODE == "stage":
        n = int(E("STAGE", 1))
        tot = int(E("STAGES", 4))
        a = ease(t / .5)
        c.text((cx, cy - (140 if VERT else 150)), f"STAGE {n}", 150 if VERT else 170, col=GOLD, font=GAE, alpha=a)
        c.text((cx, cy + 30), E("STITLE", "머릿속 비우기"), 90 if VERT else 96, frac=ease((t - .5) / .7) * 1.01)
        gap = 120
        for k in range(tot):
            dx = cx + (k - (tot - 1) / 2) * gap
            dy = cy + (200 if VERT else 190)
            if k < n - 1 or (k == n - 1 and t > 1.3):
                c.d.ellipse([(dx - 22) * SS, (dy - 22) * SS, (dx + 22) * SS, (dy + 22) * SS], fill=GOLD)
            c.line(circle_pts(dx, dy, 26, 200 + k, 1.02), ease((t - .3 - k * .15) / .4), w=4, raw=True)
            if k < tot - 1:
                c.line([(dx + 34, dy), (dx + gap - 34, dy)], ease((t - .5) / .5), w=3, seed=210 + k)
    elif MODE == "domino":
        labels = E("DOMINO", "돈|마음 여유|건강|관계|즐거움").split("|")
        n = len(labels)
        x0 = 120 if not VERT else 90
        dh, dw = (300, 70) if not VERT else (240, 56)
        span = (BW - 2 * x0 - dh * .9) / (n - 1)
        yb = BH - 120
        dh, dw = (300, 70) if not VERT else (260, 60)
        T0 = float(E("PUSH", 1.6))
        for k, lb in enumerate(labels):
            px = x0 + k * span
            ang = ease((t - T0 - k * .35) / .45) * 1.05
            pts = [(-dw / 2, 0), (dw / 2, 0), (dw / 2, -dh), (-dw / 2, -dh)]
            rot = [(px + dw / 2 + (x - dw / 2) * math.cos(ang) - y * math.sin(ang), yb + (x - dw / 2) * math.sin(ang) + y * math.cos(ang)) for x, y in pts]
            col = GOLD if k == 0 else PAPER
            c.d.polygon([(x * SS, y * SS) for x, y in rot], fill=col)
            c.line(rot + [rot[0]], ease(t / .6), w=4, seed=230 + k, raw=True)
            c.text((px, yb + 50), lb, 40 if VERT else 44, col=GOLD if k == 0 else INK, alpha=ease((t - .4) * 2))
        c.line([(20, yb + 4), (BW - 20, yb + 4)], ease(t / .6), w=5, seed=250)
        c.text((cx, 50), E("DTOP", "첫 번째 도미노"), 66, col=GOLD, frac=ease((t - .3) / .7) * 1.01)
    elif MODE == "seasons":
        names = E("SEASONS", "시즌 1~1~3월|시즌 2~4~6월|시즌 3~7~9월|시즌 4~10~12월").split("|")
        gw = BW * (.92 if VERT else .7)
        gh = BH * (.74 if VERT else .78)
        x0, y0 = cx - gw / 2, 0
        for k, nm in enumerate(names):
            hd, m0, m1 = nm.split("~")
            qx = x0 + gw / 2 * (k % 2)
            qy = y0 + gh / 2 * (k // 2)
            t0 = .2 + k * .5
            a = ease((t - t0) / .4)
            if a <= 0:
                continue
            papercard(c, qx + 10, qy + 10, qx + gw / 2 - 10, qy + gh / 2 - 10, 14, fill=(252, 247, 236, int(255 * a)))
            c.text((qx + gw / 4, qy + gh * .12), hd, 56, col=RED, alpha=a)
            c.text((qx + gw / 4, qy + gh * .22), f"{m0}~{m1}", 38, col=DARKINK, alpha=a)
            t1 = 2.4 + k * .7
            s_ = ease((t - t1) / .4)
            if s_ > 0:
                sx, sy, R = qx + gw / 4, qy + gh * .36, 46
                star = [(sx + (R if q % 2 == 0 else R * .45) * math.cos(-math.pi / 2 + q * math.pi / 5), sy + (R if q % 2 == 0 else R * .45) * math.sin(-math.pi / 2 + q * math.pi / 5)) for q in range(11)]
                c.d.polygon([(x * SS, y * SS) for x, y in star], fill=(255, 196, 60, int(255 * s_)))
        c.text((cx, BH - 45), E("SEND", "한 시즌에 메인 퀘스트 하나"), 54, col=GOLD, frac=ease((t - 4.4) / .7) * 1.01)
    elif MODE == "bokjori":
        # door with a game-map sheet taped on it
        dw, dh = (520, 660) if VERT else (460, 680)
        dx0, dy1 = cx - dw / 2 - (0 if VERT else 260), BH - 10
        rect(c, dx0, dy1 - dh, dx0 + dw, dy1, ease(t / .8), 260, w=6)
        c.d.ellipse([(dx0 + dw - 60) * SS, (dy1 - dh / 2 - 12) * SS, (dx0 + dw - 36) * SS, (dy1 - dh / 2 + 12) * SS], fill=INK)
        a = ease((t - .8) / .5)
        sx0, sy0, sw, sh = dx0 + dw * .1, dy1 - dh * .8, dw * .8, dh * .55
        if a > 0:
            papercard(c, sx0, sy0, sx0 + sw, sy0 + sh, 6, fill=(252, 247, 236, int(255 * a)))
            for q in (0, 1):
                tx = sx0 + sw * (.2 + .6 * q)
                c.d.rectangle([(tx - 30) * SS, (sy0 - 12) * SS, (tx + 30) * SS, (sy0 + 12) * SS], fill=(255, 230, 150, int(200 * a)))
            for k, ln in enumerate(E("MAP", "내년 게임 지도|★ 시즌 1|망한 날 버전").split("|")):
                c.text((sx0 + sw / 2, sy0 + 60 + k * 85), ln, fit(c, ln, 46 if k else 52, sw - 40), col=RED if k == 0 else DARKINK, frac=ease((t - 1.3 - k * .6) / .6) * 1.01)
        if not VERT:
            c.text((cx + 330, cy - 60), E("BTOP", "나만의 복조리"), 96, col=GOLD, frac=ease((t - 2.8) / .7) * 1.01)
            c.text((cx + 330, cy + 70), E("BSUB", "매일 보이는 곳에"), 60, frac=ease((t - 3.6) / .7) * 1.01)
        else:
            c.text((cx, 50), E("BTOP", "나만의 복조리"), 80, col=GOLD, frac=ease((t - 2.8) / .7) * 1.01)
    elif MODE in ("candles", "mirrors", "tarot", "bodymap", "cross", "potions", "scale", "stairs", "path", "river", "breath", "vessel", "akasha"):
        draw49(c, t, cx, cy)
    elif MODE in ("four", "gap", "nights", "ladder", "wishfix", "rules3", "boat", "smoke", "slips"):
        draw50(c, t, cx, cy)
    elif MODE in ("dial", "train", "signals", "door", "wear", "muscle"):
        draw51(c, t, cx, cy)
    return c.out()


ELC = {"불": (240, 110, 70, 255), "물": (90, 160, 235, 255), "공기": (235, 225, 150, 255), "흙": (170, 130, 80, 255)}
ELS = ["불", "물", "공기", "흙"]


def elsym(c, x, y, r, el, frac=1.0, w=6):
    col = ELC[el]
    up = el in ("불", "공기")
    if up:
        pts = [(x, y - r), (x + r * .87, y + r * .5), (x - r * .87, y + r * .5), (x, y - r)]
    else:
        pts = [(x, y + r), (x + r * .87, y - r * .5), (x - r * .87, y - r * .5), (x, y + r)]
    c.line(pts, frac, col=col, w=w, seed=int(x + y) % 997)
    if el in ("공기", "흙"):
        yy = y + (r * .05 if up else -r * .05)
        c.line([(x - r * .55, yy), (x + r * .55, yy)], frac, col=col, w=w, seed=int(x * 3 + y) % 997)


_SOFT = {}


def soft(c, x, y, r, col, a):
    """blurred glow, drawn on a small patch (cached sprite) instead of the whole canvas"""
    if a <= 0:
        return
    key = (int(r), col[:3])
    spr = _SOFT.get(key)
    if spr is None:
        m = int(r * SS * 2.2)
        spr = Image.new("RGBA", (m * 2, m * 2), (0, 0, 0, 0))
        ImageDraw.Draw(spr).ellipse([m - r * SS, m - r * SS, m + r * SS, m + r * SS], fill=col[:3] + (170,))
        spr = spr.filter(ImageFilter.GaussianBlur(r * SS * .45))
        _SOFT[key] = spr
    s2 = spr
    if a < 1:
        al = s2.getchannel("A").point(lambda v: int(v * a))
        s2 = s2.copy(); s2.putalpha(al)
    m = spr.width // 2
    c.im.alpha_composite(s2, (int(x * SS - m), int(y * SS - m))) if 0 <= int(x * SS - m) and 0 <= int(y * SS - m) and int(x * SS + m) <= c.im.width and int(y * SS + m) <= c.im.height else _soft_clip(c, s2, int(x * SS - m), int(y * SS - m))
    c.d = ImageDraw.Draw(c.im)


def _soft_clip(c, s2, ox, oy):
    lay = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    lay.paste(s2, (ox, oy))
    c.im = Image.alpha_composite(c.im, lay)


def draw49(c, t, cx, cy):
    if MODE == "candles":
        n = int(E("CN", 5)); lit = int(E("CLIT", 1))
        gap = BW / (n + 1)
        by = BH * .72
        for k in range(n):
            x = gap * (k + 1)
            on = k < lit - 1 or (k == lit - 1 and t > 1.0)
            fl = ease((t - 1.0) / .5) if k == lit - 1 else (1 if on else 0)
            c.d.rounded_rectangle([(x - 26) * SS, (by - 150) * SS, (x + 26) * SS, by * SS], int(8 * SS), fill=(240, 232, 214, 255))
            c.line([(x, by - 150), (x, by - 170)], 1, w=4, seed=300 + k)
            if fl > 0:
                fy = by - 200 + 3 * math.sin(t * 9 + k)
                soft(c, x, fy, 60, (255, 190, 90), fl)
                c.d.ellipse([(x - 13) * SS, (fy - 26) * SS, (x + 13) * SS, (fy + 22) * SS], fill=(255, 214, 120, int(255 * fl)))
                c.d.ellipse([(x - 6) * SS, (fy - 8) * SS, (x + 6) * SS, (fy + 16) * SS], fill=(255, 250, 230, int(255 * fl)))
            c.text((x, by + 50), str(k + 1), 46, col=GOLD if on else (150, 150, 160, 255), font=GAE, alpha=ease(t * 2))
        c.text((cx, 70), E("CTXT", "영혼의 거울"), 96 if not VERT else 80, col=GOLD, frac=ease((t - 1.3) / .7) * 1.01)
    elif MODE == "mirrors":
        b = E("MB", "화|걱정|미룸").split("|"); wv = E("MW", "용기|다정함|끝까지").split("|")
        for side in (0, 1):
            x = BW * (.27 + .46 * side); y = cy + 20
            rw, rh = (240, 320) if not VERT else (200, 280)
            a = ease((t - side * .6) / .6)
            if a <= 0:
                continue
            fill = (18, 18, 24, int(255 * a)) if side == 0 else (245, 242, 235, int(255 * a))
            c.d.ellipse([(x - rw) * SS, (y - rh) * SS, (x + rw) * SS, (y + rh) * SS], fill=fill)
            c.d.ellipse([(x - rw) * SS, (y - rh) * SS, (x + rw) * SS, (y + rh) * SS], outline=GOLD, width=int(8 * SS))
            c.text((x, y - rh - 50), "검은 거울" if side == 0 else "하얀 거울", 56, col=GOLD, alpha=a)
            words = b if side == 0 else wv
            for k, wd in enumerate(words):
                t0 = 1.4 + side * 1.2 + k * .45
                c.text((x, y - rh * .45 + k * rh * .45), wd, 60, col=LIGHT if side == 0 else DARKINK, alpha=ease((t - t0) * 2.5))
    elif MODE == "tarot":
        descs = E("TDESC", "난로|강물|바람|땅").split("|")
        n = 4; cw, ch = ((BW - 120) / 4 - 30, 520) if not VERT else (210, 380)
        for k in range(n):
            x = 60 + (BW - 120) / 4 * (k + .5); y = cy + 10
            t0 = .3 + k * .9
            p = ease((t - t0) / .5)
            sx = abs(math.cos(math.pi * p))
            front = p > .5
            w2 = cw / 2 * max(sx, .02)
            col = (36, 30, 52, 255) if not front else (252, 247, 236, 255)
            c.d.rounded_rectangle([(x - w2) * SS, (y - ch / 2) * SS, (x + w2) * SS, (y + ch / 2) * SS], int(16 * SS), fill=col, outline=GOLD, width=int(5 * SS))
            if not front and sx > .3:
                c.d.ellipse([(x - 30 * sx) * SS, (y - 30) * SS, (x + 30 * sx) * SS, (y + 30) * SS], outline=GOLD, width=int(4 * SS))
            if front and sx > .5:
                el = ELS[k]
                elsym(c, x, y - ch * .18, 62 if not VERT else 46, el, 1, w=7)
                c.text((x, y + ch * .14), el, 66 if not VERT else 50, col=DARKINK)
                c.text((x, y + ch * .32), descs[k], 44 if not VERT else 34, col=ELC[el][:3] + (255,))
    elif MODE == "bodymap":
        hx = cx - (260 if not VERT else 0); top = 40
        a = ease(t / .6)
        c.line(circle_pts(hx, top + 80, 62, 400, 1.02), a, w=6, raw=True)
        body = [(hx - 70, top + 160), (hx - 120, top + 380), (hx - 70, top + 400), (hx - 60, top + 640), (hx + 60, top + 640), (hx + 70, top + 400), (hx + 120, top + 380), (hx + 70, top + 160), (hx - 70, top + 160)]
        c.line(body, ease((t - .2) / .8), w=6, seed=401)
        spots = [("공기", hx, top + 80, "머리가 바쁘면"), ("불", hx - 22, top + 250, "가슴이 뜨거우면"), ("물", hx + 26, top + 300, "가슴이 젖어 들면"), ("흙", hx, top + 560, "몸이 무겁거나 꾸준하면")]
        for k, (el, x, y, lb) in enumerate(spots):
            t0 = 1.1 + k * .9
            g = ease((t - t0) / .4)
            soft(c, x, y, 70, ELC[el], g * (0.75 + .25 * math.sin(t * 5)))
            if g > 0:
                tx = hx + 230 if not VERT else (60 if k % 2 == 0 else BW - 60)
                ty = 90 + k * 165 if not VERT else (top + 40 + k * 160)
                ty = 120 + k * 170
                c.line([(x + 40, y), (tx - 20, ty)], g, col=ELC[el], w=3, seed=410 + k)
                c.text((tx, ty), lb, 50, anchor="lm", alpha=g)
                c.text((tx + c.tw(lb, 50) + 30, ty), "→ " + el, 60, col=ELC[el], anchor="lm", alpha=g)
    elif MODE == "cross":
        items = [x.split(":") for x in E("ITEMS", "욱했다:0|걱정:2|곱씹기:2|계획만:2").split("|")]
        pw, ph = (1100, 640) if not VERT else (900, 600)
        x0, y0 = cx - pw / 2, cy - ph / 2 + 55
        papercard(c, x0, y0, x0 + pw, y0 + ph, 16)
        c.line([(cx, y0 + 20), (cx, y0 + ph - 20)], ease(t / .5), col=DARKINK, w=5, seed=420)
        c.line([(x0 + 20, y0 + ph / 2), (x0 + pw - 20, y0 + ph / 2)], ease((t - .2) / .5), col=DARKINK, w=5, seed=421)
        c.text((cx, y0 - 50), E("XTITLE", "검은 거울"), 60, col=GOLD, alpha=ease(t * 2))
        cnt = [0] * 4
        for k, el in enumerate(ELS):
            qx = x0 + pw * (.25 + .5 * (k % 2)); qy = y0 + ph * (.12 + .5 * (k // 2))
            c.text((qx, qy), el, 50, col=ELC[el][:3] + (255,), alpha=ease((t - .5) * 2))
        for j, (tx, q) in enumerate(items):
            q = int(q); t0 = 1.0 + j * .9
            a = ease((t - t0) / .5)
            if a <= 0:
                continue
            ex = x0 + pw * (.25 + .5 * (q % 2)); ey = y0 + ph * (.24 + .5 * (q // 2)) + cnt[q] * 70
            sx_, sy_ = cx, y0 - 120
            c.text((sx_ + (ex - sx_) * a, sy_ + (ey - sy_) * a), tx, 48, col=DARKINK, alpha=min(1, a * 2))
            cnt[q] += 1
    elif MODE == "potions":
        lv = [float(x) for x in E("LEVELS", ".35,.45,1.0,.05").split(",")]
        gap = BW / 4.4
        for k, el in enumerate(ELS):
            x = gap * (k + .7); yb = BH - 120; h = 420 if not VERT else 360; w = 130 if not VERT else 110
            a = ease((t - k * .2) / .5)
            c.line([(x - w / 2, yb - h * .55), (x - w / 2, yb), (x + w / 2, yb), (x + w / 2, yb - h * .55)], a, w=6, seed=430 + k)
            c.line([(x - w / 2, yb - h * .55), (x - w * .2, yb - h * .78), (x - w * .2, yb - h), (x + w * .2, yb - h), (x + w * .2, yb - h * .78), (x + w / 2, yb - h * .55)], a, w=6, seed=440 + k)
            L = lv[k] * ease((t - 1.0 - k * .3) / 1.2)
            if L > 0:
                top = yb - 6 - (h * .55 - 12) * min(L, 1)
                ov = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
                ImageDraw.Draw(ov).rectangle([(x - w / 2 + 7) * SS, top * SS, (x + w / 2 - 7) * SS, (yb - 6) * SS], fill=ELC[el][:3] + (200,))
                c.im = Image.alpha_composite(c.im, ov); c.d = ImageDraw.Draw(c.im)
                if lv[k] >= 1 and t > 2.6:
                    for q in range(5):
                        by_ = yb - h - ((t * 120 + q * 60) % 160)
                        c.d.ellipse([(x - 10 + q * 5 - 12) * SS, (by_ - 9) * SS, (x - 10 + q * 5 + 2) * SS, (by_ + 5) * SS], fill=ELC[el][:3] + (200,))
            c.text((x, yb + 50), el, 54, col=ELC[el], alpha=a)
        c.text((cx, 40), E("PTXT", "넘치는 공기, 텅 빈 흙"), 70, col=GOLD, frac=ease((t - 3.4) / .7) * 1.01)
    elif MODE == "scale":
        T = 2.6
        ang = (-0.28 if t < T else -0.28 * (1 - ease((t - T) / 1.2)))
        px, py = cx, cy - 80; L = 420 if not VERT else 360
        c.line([(px, py), (px, BH - 60)], 1, w=7, seed=450)
        c.line([(px - 120, BH - 60), (px + 120, BH - 60)], 1, w=7, seed=451)
        lx, ly = px - L * math.cos(ang), py - L * math.sin(ang)
        rx, ry = px + L * math.cos(ang), py + L * math.sin(ang)
        c.d.line([lx * SS, ly * SS, rx * SS, ry * SS], fill=INK, width=int(7 * SS))
        for (x, y, lab, el) in ((lx, ly, E("SL", "공기"), "공기"), (rx, ry, E("SR", "흙"), "흙")):
            c.line([(x, y), (x - 70, y + 140), (x + 70, y + 140), (x, y)], 1, w=4, seed=int(x) % 97)
            c.d.ellipse([(x - 90) * SS, (y + 134) * SS, (x + 90) * SS, (y + 150) * SS], fill=(200, 200, 210, 255))
            if el == "공기" or t > T - .4:
                aa = 1 if el == "공기" else ease((t - T + .4) / .4)
                drop = 0 if el == "공기" else (1 - aa) * -160
                c.d.ellipse([(x - 55) * SS, (y + 70 + drop) * SS, (x + 55) * SS, (y + 134 + drop) * SS], fill=ELC[el][:3] + (int(230 * aa),))
                c.text((x, y + 102 + drop), lab, 44, col=DARKINK, alpha=aa)
        c.text((cx, 40), E("STXT", "안과 같이, 밖도"), 80, col=GOLD, frac=ease((t - 3.8) / .7) * 1.01)
    elif MODE == "stairs":
        steps = E("STEPS3", "참았던 말 하기|미뤄 둔 도전|거절당할 수도 있는 시도").split("|")
        el = E("SEL", "불")
        sw = (BW - 160) / 3; sh = 150 if not VERT else 140
        for k, lb in enumerate(steps):
            x0 = 80 + sw * k; y0 = BH - 40 - sh * (k + 1)
            a = ease((t - .3 - k * .9) / .5)
            if a <= 0:
                continue
            c.d.rectangle([x0 * SS, y0 * SS, (x0 + sw - 10) * SS, (BH - 40) * SS], fill=ELC[el][:3] + (int(60 + 50 * k),))
            c.d.rectangle([x0 * SS, y0 * SS, (x0 + sw - 10) * SS, (y0 + 8) * SS], fill=ELC[el])
            c.text((x0 + sw / 2, y0 - 60), lb, fit(c, lb, 46, sw - 20), alpha=a)
            c.text((x0 + sw / 2, y0 + 50), f"{k + 1}", 60, col=LIGHT, font=GAE, alpha=a)
        k = min(2, int(max(0, t - .5) / .9))
        fx = 80 + sw * (k + .5); fy = BH - 40 - sh * (k + 1) - 130
        soft(c, fx, fy, 50, ELC[el], .8)
        elsym(c, fx, fy, 34, el, 1, w=6)
        c.text((cx, 34), E("STITLE3", "불을 키우는 세 걸음"), 66, col=GOLD, alpha=ease(t * 2))
    elif MODE == "path":
        ms = E("MILES", "1월~15분 걷기|봄~주 3번 30분|여름~5km 완주").split("|")
        pts = [(100 + (BW - 200) * q / 60, BH * .75 - (BH * .5) * (q / 60) + 60 * math.sin(q / 60 * math.pi * 2)) for q in range(61)]
        fr = ease((t - .2) / 3.2)
        n = int(60 * fr)
        for q in range(0, n, 2):
            c.d.line([pts[q][0] * SS, pts[q][1] * SS, pts[q + 1][0] * SS, pts[q + 1][1] * SS], fill=GOLD, width=int(6 * SS))
        for k, m in enumerate(ms):
            q = int(60 * (k + 1) / len(ms)) - (1 if k == len(ms) - 1 else 0)
            if n >= q:
                x, y = pts[q]
                c.d.ellipse([(x - 16) * SS, (y - 16) * SS, (x + 16) * SS, (y + 16) * SS], fill=ELC["흙"])
                hd, sub = m.split("~")
                c.text((x, y - 110), hd, 50, col=GOLD)
                c.text((x, y - 58), sub, 44)
        c.d.ellipse([(pts[0][0] - 12) * SS, (pts[0][1] - 12) * SS, (pts[0][0] + 12) * SS, (pts[0][1] + 12) * SS], fill=LIGHT)
    elif MODE == "river":
        words = E("LEAVES", "걱정|할 일|그 말|내일 일").split("|")
        yb = cy + 40
        for band in range(5):
            yy = yb - 90 + band * 45
            pts = [(x, yy + 10 * math.sin(x / 90 + t * 2 + band)) for x in range(0, int(BW) + 20, 20)]
            c.line(pts, 1, col=(90, 150, 210, 140), w=3, seed=460 + band, raw=True)
        for k, wd in enumerate(words):
            x = ((t * 230 + k * BW / len(words)) % (BW + 300)) - 150
            y = yb + 20 * math.sin(t * 2 + k) - 10
            c.d.ellipse([(x - 70) * SS, (y - 28) * SS, (x + 70) * SS, (y + 28) * SS], fill=(130, 170, 90, 230))
            c.text((x, y - 70), wd, 46)
        c.text((cx, 40), E("RTXT", "나는 강가에 앉은 사람"), 70, col=GOLD, frac=ease((t - 1.5) / .8) * 1.01)
    elif MODE == "breath":
        cyc = 5.0
        ph = (t % cyc) / cyc
        r = 120 + 150 * (math.sin(ph * math.pi) if True else 0)
        inhale = ph < .5
        soft(c, cx, cy + 20, r * 1.25, ELC[E("BEL", "흙")], .6)
        c.line(circle_pts(cx, cy + 20, r, 480, 1.0), 1, col=GOLD, w=6, raw=True)
        c.text((cx, cy + 20), "들이쉬기" if inhale else "내쉬기", 76, col=LIGHT)
        c.text((cx, cy + 110), E("BIN", "꾸준함") if inhale else E("BOUT", "미루는 마음"), 50, col=GOLD if inhale else (180, 180, 190, 255))
        c.text((cx, 40), E("BTOP", "7번 따라 하기"), 56, col=GOLD, alpha=ease(t * 2))
    elif MODE == "vessel":
        bowl = E("VTYPE", "glass") == "bowl"
        words = E("VWORDS", "꾸준함").split("|")
        x, yb = cx, BH - 90
        if bowl:
            arc = [(x + 230 * math.cos(math.pi * q / 30), yb - 160 + 150 * math.sin(math.pi * q / 30)) for q in range(31)]
            c.line(arc, ease(t / .7), w=7, seed=490)
            c.line([(x - 230, yb - 160), (x + 230, yb - 160)], ease((t - .3) / .5), w=6, seed=491)
            c.d.ellipse([(x - 80) * SS, (yb - 10) * SS, (x + 80) * SS, (yb + 10) * SS], fill=INK)
            top = yb - 170
        else:
            c.line([(x - 110, yb - 360), (x - 85, yb), (x + 85, yb), (x + 110, yb - 360)], ease(t / .7), w=7, seed=492)
            ov = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).polygon([((x - 100) * SS, (yb - 260) * SS), ((x + 100) * SS, (yb - 260) * SS), ((x + 85) * SS, (yb - 6) * SS), ((x - 85) * SS, (yb - 6) * SS)], fill=(120, 170, 230, 110))
            c.im = Image.alpha_composite(c.im, ov); c.d = ImageDraw.Draw(c.im)
            top = yb - 280
        for q in range(4):
            sy = top - ((t * 70 + q * 55) % 220)
            sx = x - 90 + q * 60 + 14 * math.sin(t * 2 + q)
            soft(c, sx, sy, 26, (255, 230, 170), .6 * (1 - ((t * 70 + q * 55) % 220) / 220))
        for k, wd in enumerate(words):
            t0 = 1.4 + k * .8
            c.text((x + (k - (len(words) - 1) / 2) * 260, top - 260), wd, 74, col=GOLD, frac=ease((t - t0) / .6) * 1.01)
    elif MODE == "akasha":
        R = 300 if not VERT else 260
        T = 3.0
        conv = ease((t - T) / 1.0)
        for k, el in enumerate(ELS):
            ang = t * .9 + k * math.pi / 2
            rr = R * (1 - conv)
            x, y = cx + rr * math.cos(ang), cy + 20 + rr * math.sin(ang)
            soft(c, x, y, 60, ELC[el], .7)
            elsym(c, x, y, 50, el, ease((t - k * .3) / .5), w=6)
        c.line(circle_pts(cx, cy + 20, R, 500, 1.0), ease(t / 1.2), col=(255, 214, 120, 160), w=3, raw=True)
        if conv > 0:
            soft(c, cx, cy + 20, 120 + 160 * conv, (255, 245, 210), conv)
        c.text((cx, BH - 50), E("ATXT", "아카샤, 모든 것을 품는 근원"), 70, col=GOLD, frac=ease((t - 4.0) / .7) * 1.01)


def flame(c, x, y, s, a=1.0, t=0.0):
    if a <= 0:
        return
    fy = y + 3 * math.sin(t * 9)
    soft(c, x, fy, 55 * s, (255, 170, 70), a)
    c.d.polygon([((x) * SS, (fy - 60 * s) * SS), ((x + 26 * s) * SS, (fy) * SS), ((x) * SS, (fy + 26 * s) * SS), ((x - 26 * s) * SS, (fy) * SS)], fill=(255, 180, 70, int(255 * a)))
    c.d.ellipse([(x - 11 * s) * SS, (fy - 14 * s) * SS, (x + 11 * s) * SS, (fy + 18 * s) * SS], fill=(255, 245, 210, int(255 * a)))


def slip(c, x, y, s, a=1.0, ang=0.0):
    if a <= 0:
        return
    w, h = 70 * s, 46 * s
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    ca, sa = math.cos(ang), math.sin(ang)
    P = [((x + px * ca - py * sa) * SS, (y + px * sa + py * ca) * SS) for px, py in pts]
    c.d.polygon(P, fill=(250, 244, 230, int(255 * a)), outline=(120, 100, 80, int(255 * a)))
    c.d.line([P[0], P[2]], fill=(170, 150, 120, int(200 * a)), width=2 * SS)


def draw50(c, t, cx, cy):
    if MODE == "four":
        W4 = E("W4", "열고|뽑고|태우고|감사하기").split("|")
        n = len(W4)
        gap = BW / n
        for k, wd in enumerate(W4):
            t0 = .3 + k * 1.0
            a = ease((t - t0) / .5)
            if a <= 0:
                continue
            if VERT:
                x = BW * (.27 + .46 * (k % 2)); y = BH * (.22 + .50 * (k // 2)); r = 105
            else:
                x = gap * (k + .5); y = BH * .42; r = min(gap * .40, 150)
            hot = int(min(n - 1, max(0, (t - .3) / 1.0))) == k and t < .3 + n * 1.0
            soft(c, x, y, r * 1.1, (255, 200, 110), (.8 if hot else .35) * a)
            c.line(circle_pts(x, y, r, 700 + k, 1.03), a, col=GOLD, w=6, raw=True)
            if k == 0:  # window
                rect(c, x - r * .45, y - r * .5, x + r * .45, y + r * .5, a, 710, col=LIGHT, w=5)
                c.line([(x, y - r * .5), (x, y + r * .5)], a, col=LIGHT, w=4, seed=711)
                c.line([(x - r * .45, y), (x + r * .45, y)], a, col=LIGHT, w=4, seed=712)
            elif k == 1:
                slip(c, x, y, r / 70, a, -0.2)
            elif k == 2:
                flame(c, x, y + r * .25, r / 80, a, t)
            else:
                heart(c, x, y + 4, r * .032, a, col=RED, seed=720)
            c.text((x, y + r + (50 if VERT else 70)), wd, 70 if VERT else 80, col=GOLD if hot or t > .3 + n * 1.0 else LIGHT, frac=ease((t - t0 - .2) / .5) * 1.01)
        if t > .3 + n * 1.0:
            if not VERT: c.text((cx, 50), E("FTOP", "매일 밤 5분"), 66, col=GOLD, frac=ease((t - .3 - n) / .6) * 1.01)
    elif MODE == "gap":
        x0, x1 = BW * .12, BW * .88
        L1 = x1 - x0
        y1, y2 = BH * .30, BH * .55
        a = ease(t / .8)
        sun_len = L1; moon_len = L1 * 354 / 365
        c.text((x0 - 10, y1 - 70), "달의 1년  354일", 58, col=(200, 215, 255, 255), anchor="lm", alpha=a)
        c.d.rounded_rectangle([x0 * SS, (y1 - 18) * SS, (x0 + moon_len * ease((t - .3) / 1.2)) * SS, (y1 + 18) * SS], 14 * SS, fill=(150, 175, 235, 255))
        c.text((x0 - 10, y2 - 70), "해의 1년  365일", 58, col=GOLD, anchor="lm", alpha=ease((t - 1.0) / .6))
        c.d.rounded_rectangle([x0 * SS, (y2 - 18) * SS, (x0 + sun_len * ease((t - 1.2) / 1.2)) * SS, (y2 + 18) * SS], 14 * SS, fill=(240, 190, 90, 255))
        g = ease((t - 2.8) / .6)
        if g > 0:
            gx0 = x0 + moon_len
            soft(c, (gx0 + x1) / 2, (y1 + y2) / 2, 120, (255, 220, 150), g)
            rect(c, gx0 - 8, y1 - 40, x1 + 8, y2 + 40, g, 730, col=RED, w=5)
            c.text((x1 - 220, y2 + 110), E("GTXT", "남는 틈 = 12밤"), 72, col=RED, frac=ease((t - 3.2) / .6) * 1.01)
    elif MODE == "nights":
        R = (BH * .36) if not VERT else 260
        oy = cy + 10
        for k in range(12):
            ang = -math.pi / 2 + k * math.pi * 2 / 12
            x, y = cx + R * math.cos(ang), oy + R * math.sin(ang)
            t0 = .2 + k * .28
            a = ease((t - t0) / .4)
            if a <= 0:
                continue
            soft(c, x, y, 40, (200, 210, 255), .5 * a)
            c.d.ellipse([(x - 22) * SS, (y - 22) * SS, (x + 22) * SS, (y + 22) * SS], fill=(235, 232, 210, int(255 * a)))
            c.d.ellipse([(x - 12) * SS, (y - 26) * SS, (x + 28) * SS, (y + 16) * SS], fill=(46, 41, 37, int(255 * a)))
            c.text((x + (x - cx) * .24, y + (y - oy) * .22), f"{k + 1}월", 44, col=GOLD, font=GAE, alpha=ease((t - t0 - .2) / .4))
        c.text((cx, oy - 30), E("NT1", "열두 밤"), 66, col=LIGHT, frac=ease((t - 3.6) / .6) * 1.01)
        c.text((cx, oy + 40), E("NT2", "= 새해 열두 달"), 46, col=GOLD, frac=ease((t - 4.1) / .6) * 1.01)
    elif MODE == "ladder":
        n = 12
        lx0, lx1 = cx - (150 if VERT else 120), cx + (150 if VERT else 120)
        ytop, ybot = 40, BH - 30
        step = (ybot - ytop) / n
        a = ease(t / .8)
        c.line([(lx0, ybot), (lx0, ytop)], a, col=LIGHT, w=6, seed=740)
        c.line([(lx1, ybot), (lx1, ytop)], a, col=LIGHT, w=6, seed=741)
        climb = min(n, max(0, (t - 1.0) / .3))
        for k in range(n):
            y = ybot - (k + .5) * step
            on = k < climb
            c.line([(lx0, y), (lx1, y)], ease((t - .5 - k * .05) / .3), col=GOLD if on else LIGHT, w=5, seed=750 + k)
            if k in (0, 5, 11):
                c.text((lx0 - 30, y), f"{k + 1}월", 44, col=GOLD if on else LIGHT, font=GAE, anchor="lm" if False else "mm", alpha=a) if False else c.text((lx0 - 70, y), f"{k + 1}월", 42, col=GOLD if on else LIGHT, font=GAE, alpha=a)
        labs = [E("LB", "매일 5분 한 문장"), E("LM", "한 달에 한 계단"), E("LT", "소원을 이룬 나")]
        for j, (k, lab) in enumerate(((0, labs[0]), (5, labs[1]), (11, labs[2]))):
            y = ybot - (k + .5) * step
            sz = fit(c, lab, 60, BW / 2 - (lx1 - cx) - 60)
            c.text((lx1 + 40, y), lab, sz, col=GOLD if k == 11 else LIGHT, anchor="lm", frac=ease((t - 1.2 - j * 1.1) / .6) * 1.01) if False else c.text((lx1 + 40 + c.tw(lab, sz) / 2, y), lab, sz, col=GOLD if k == 11 else LIGHT, frac=ease((t - 1.2 - j * 1.1) / .6) * 1.01)
        if climb > 0:
            k = min(n - 1, int(climb))
            y = ybot - (k + .5) * step
            soft(c, cx, y, 50, (255, 220, 150), 1)
    elif MODE == "wishfix":
        A, B = E("WA", "돈을 많이 벌고 싶다"), E("WB", "나는 한 달에 100만 원 더 벌고 있다")
        pw, ph = (900, 600) if VERT else (1300, 660)
        x0, y0 = cx - pw / 2, cy - ph / 2
        papercard(c, x0, y0, x0 + pw, y0 + ph, 16)
        ya, yb = y0 + ph * .28, y0 + ph * .70
        sa = fit(c, A, 72, pw - 90); sb = fit(c, B, 72, pw - 90)
        c.text((cx, ya), A, sa, col=DARKINK, frac=ease((t - .3) / .8) * 1.01)
        wa = c.tw(A, sa)
        c.line([(cx - wa / 2 - 10, ya + 6), (cx + wa / 2 + 10, ya + 2)], ease((t - 1.5) / .4), col=RED, w=7, seed=760)
        c.text((cx + wa / 2 - 20, ya - 80), E("WAN", "아직 없다는 느낌"), 40, col=RED, frac=ease((t - 1.8) / .5) * 1.01)
        c.line([(cx, ya + 60), (cx, yb - 70)], ease((t - 2.4) / .4), col=DARKINK, w=5, seed=761)
        c.line([(cx - 18, yb - 92), (cx, yb - 70), (cx + 18, yb - 92)], ease((t - 2.7) / .3), col=DARKINK, w=5, seed=762)
        if t > 3.6:
            wb = c.tw(B, sb)
            c.marker(cx - wb / 2 - 14, yb + 8, cx + wb / 2 + 14, ease((t - 3.6) / .5), h=70)
        c.text((cx, yb), B, sb, col=(40, 110, 70, 255), frac=ease((t - 2.9) / .8) * 1.01)
    elif MODE == "rules3":
        R3 = E("R3", "이미 이룬 것처럼|눈에 보이게|가슴이 설레게").split("|")
        for k, rl in enumerate(R3):
            t0 = .3 + k * 1.2
            a = ease((t - t0) / .5)
            if a <= 0:
                continue
            if VERT:
                bx, by, bw, bh = cx, 110 + k * 230, 880, 190
            else:
                bx, by, bw, bh = cx + (k - 1) * 520, cy, 470, 520
            papercard(c, bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2, 18, fill=(252, 247, 236, int(255 * a)))
            nx, ny = (bx - bw / 2 + 80, by) if VERT else (bx, by - bh * .25)
            c.line(circle_pts(nx, ny, 46, 770 + k, 1.05), a, col=RED, w=6, raw=True)
            c.text((nx, ny), str(k + 1), 60, col=RED, font=GAE, alpha=a)
            tx, ty = (bx + 50, by) if VERT else (bx, by + bh * .15)
            sz = fit(c, rl, 66 if VERT else 70, (bw - 200) if VERT else (bw - 60))
            c.text((tx, ty), rl, sz, col=DARKINK, frac=ease((t - t0 - .3) / .6) * 1.01)
    elif MODE == "boat":
        wy = BH * .72
        for k in range(3):
            pts = [(x, wy + 18 * k + 8 * math.sin(x / 40 + t * 2 + k)) for x in range(20, BW - 20, 12)]
            c.line(pts, ease(t / .8), col=(120, 170, 230, 255), w=4, raw=True)
        bx = cx - 40 + 30 * math.sin(t * .8)
        a = ease((t - .4) / .6)
        c.line([(bx - 170, wy - 10), (bx + 170, wy - 10), (bx + 120, wy + 40), (bx - 120, wy + 40), (bx - 170, wy - 10)], a, col=LIGHT, w=6, seed=780)
        c.line([(bx, wy - 10), (bx, wy - 300)], a, col=LIGHT, w=6, seed=781)
        sw = 1 + .12 * math.sin(t * 1.6)
        c.line([(bx + 8, wy - 290), (bx + 8 + 170 * sw, wy - 120), (bx + 8, wy - 60)], ease((t - .8) / .6), col=LIGHT, w=6, seed=782)
        for k in range(3):
            yy = wy - 260 + k * 60
            xs = 60 + ((t * 120 + k * 80) % 200)
            c.line([(xs, yy), (xs + 140, yy - 10)], ease((t - 1.4) / .4), col=GOLD, w=5, seed=783 + k)
        c.text((260, wy - 340), E("BW", "바람은 우주가"), 60, col=GOLD, frac=ease((t - 1.8) / .6) * 1.01)
        ox = bx + 120; oa = .5 * math.sin(t * 2.4)
        c.line([(ox, wy - 60), (ox + 110 * math.cos(1.0 + oa), wy - 60 + 110 * math.sin(1.0 + oa))], ease((t - 2.4) / .4), col=RED, w=8, seed=786)
        c.text((BW - 230, wy - 340), E("BO", "노는 내가"), 60, col=RED, frac=ease((t - 2.8) / .6) * 1.01)
    elif MODE == "smoke":
        mid = cx
        a = ease(t / .6)
        c.line([(mid, 40), (mid, BH - 40)], a, col=(180, 170, 160, 160), w=3, seed=790)
        c.text((mid - BW * .25, 60), E("SL", "보이는 세계"), 60, col=LIGHT, alpha=a)
        c.text((mid + BW * .25, 60), E("SR", "보이지 않는 세계"), 60, col=GOLD, alpha=a)
        burn = ease((t - 1.0) / 1.2)
        px, py = mid - BW * .25, BH * .62
        if burn < 1:
            slip(c, px, py, 1.6, 1 - burn, -0.1)
            flame(c, px, py - 10, .9, ease((t - .8) / .3) * (1 - burn), t)
        for k in range(14):
            ph = ((t - 1.2) * .45 + k / 14)
            if t < 1.2:
                break
            ph = ph % 1.0
            x = px + (mid + BW * .25 - px) * ph + 30 * math.sin(ph * 9 + k)
            y = py - 40 - 260 * math.sin(ph * math.pi) * .8
            soft(c, x, y, 34 + 20 * ph, (220, 220, 230) if x < mid else (255, 225, 150), .55 * (1 - abs(ph - .5)))
        g = ease((t - 3.4) / .8)
        if g > 0:
            soft(c, mid + BW * .25, BH * .55, 110, (255, 220, 140), g)
            c.text((mid + BW * .25, BH * .55 + 150), E("ST", "먼저 만들어지는 곳"), 52, col=GOLD, frac=ease((t - 3.8) / .6) * 1.01)
    elif MODE == "slips":
        n = 13
        bxc, byc = cx, BH * .70
        c.d.chord([(bxc - 260) * SS, (byc - 140) * SS, (bxc + 260) * SS, (byc + 140) * SS], 0, 180, fill=(200, 160, 120, 255))
        c.d.ellipse([(bxc - 260) * SS, (byc - 40) * SS, (bxc + 260) * SS, (byc + 40) * SS], fill=(150, 110, 80, 255))
        R = random.Random(5)
        for k in range(n):
            t0 = .3 + k * .25
            f = ease((t - t0) / .5)
            if f <= 0:
                continue
            tx, ty = bxc - 180 + R.random() * 360, byc - 20 + R.random() * 30
            sx, sy = cx - BW * .4 + (k % 7) * BW * .13, 90 + (k // 7) * 110
            x, y = sx + (tx - sx) * f, sy + (ty - sy) * f
            slip(c, x, y, 1.1, 1.0, R.uniform(-.6, .6))
        c.text((cx, BH * .30), E("STXT", "소원 13장, 똑같이 접기"), 72, col=GOLD, frac=ease((t - 3.8) / .6) * 1.01)


def draw51(c, t, cx, cy):
    if MODE == "dial":
        CH = E("CH", "이번 생|다른 생|되고 싶은 나").split("|")
        rw, rh = (940, 640) if VERT else (1100, 560)
        x0, y0 = cx - rw / 2, cy - rh / 2 + (20 if VERT else 30)
        a = ease(t / .6)
        c.d.rounded_rectangle([x0 * SS, y0 * SS, (x0 + rw) * SS, (y0 + rh) * SS], 40 * SS, fill=(92, 62, 44, int(255 * a)), outline=(200, 160, 110, int(255 * a)), width=5 * SS)
        for i in range(5 if not VERT else 9):
            for j in range(4 if not VERT else 3):
                gx, gy = (x0 + 90 + i * 46, y0 + 120 + j * 46) if not VERT else (x0 + 100 + i * 46, y0 + 400 + j * 46)
                c.d.ellipse([(gx - 12) * SS, (gy - 12) * SS, (gx + 12) * SS, (gy + 12) * SS], fill=(50, 34, 24, int(255 * a)))
        sx0, sx1, sy = (x0 + 470, x0 + rw - 190, y0 + 170) if not VERT else (x0 + 210, x0 + rw - 210, y0 + 170)
        c.d.rounded_rectangle([(sx0 - 115) * SS, (sy - 90) * SS, (sx1 + 115) * SS, (sy + 110) * SS], 18 * SS, fill=(245, 225, 170, int(255 * a)))
        n = len(CH)
        xs = [sx0 + (sx1 - sx0) * k / (n - 1) for k in range(n)]
        for k in range(21):
            x = sx0 + (sx1 - sx0) * k / 20
            c.d.line([(x * SS, (sy + 30 - (14 if k % 5 == 0 else 6)) * SS), (x * SS, (sy + 30) * SS)], fill=(80, 60, 40, int(255 * a)), width=3 * SS)
        seg = 1.6
        ph = max(0, t - .8)
        k = min(n - 1, int(ph / seg)); f = ease((ph - k * seg) / .7)
        nx = xs[0] if ph <= 0 else (xs[k - 1] + (xs[k] - xs[k - 1]) * f if k > 0 else xs[0])
        if ph > 0 and k == 0:
            nx = xs[0]
        for j, (x, lab) in enumerate(zip(xs, CH)):
            on = abs(nx - x) < 8
            c.text((x, sy - 45), lab, fit(c, lab, 40 if not VERT else 52, (sx1 - sx0) / (n - 1) - 10), col=(214, 92, 70, 255) if on else (80, 60, 40, 255), alpha=a)
        c.d.line([(nx * SS, (sy - 15) * SS), (nx * SS, (sy + 80) * SS)], fill=(214, 60, 50, int(255 * a)), width=6 * SS)
        kx, ky = x0 + rw - 170, y0 + rh - 130
        c.d.ellipse([(kx - 60) * SS, (ky - 60) * SS, (kx + 60) * SS, (ky + 60) * SS], fill=(60, 40, 28, int(255 * a)), outline=(200, 160, 110, int(255 * a)), width=4 * SS)
        ang = -math.pi / 2 + (nx - sx0) / (sx1 - sx0) * math.pi * 1.5
        c.d.line([(kx * SS, ky * SS), ((kx + 48 * math.cos(ang)) * SS, (ky + 48 * math.sin(ang)) * SS)], fill=(245, 225, 170, int(255 * a)), width=6 * SS)
        wy = y0 - 60
        pts = [(x, wy + 22 * math.sin(x / 30 + t * 5) * (0.4 + 0.6 * (j % 2))) for j, x in enumerate(range(int(x0 + 40), int(x0 + rw - 40), 8))]
        c.line(pts, a, col=GOLD, w=4, raw=True)
        c.text((x0 + 230, y0 + rh - 80), E("DT", "다이얼만 돌리면"), 44, col=LIGHT, frac=ease((t - 4.2) / .6) * 1.01)
    elif MODE == "train":
        a = ease(t / .6)
        yl = BH * (.30 if not VERT else .25)
        x0, x1 = BW * .08, BW * .92
        c.line([(x0, yl), (x1, yl)], a, col=LIGHT, w=6, seed=800)
        for k, lab in enumerate(E("TL", "과거|현재|미래").split("|")):
            x = x0 + (x1 - x0) * (k + .5) / 3
            c.d.ellipse([(x - 16) * SS, (yl - 16) * SS, (x + 16) * SS, (yl + 16) * SS], fill=GOLD)
            c.text((x, yl + 60), lab, 50, col=LIGHT, alpha=ease((t - .4 - k * .3) / .4))
        tx = x0 + (x1 - x0) * min(1, ease((t - .6) / 2.0))
        c.d.rounded_rectangle([(tx - 60) * SS, (yl - 70) * SS, (tx + 10) * SS, (yl - 20) * SS], 10 * SS, fill=(214, 92, 70, 255))
        c.text((cx, 40), E("TT1", "기차 = 한 줄"), 56, col=LIGHT, alpha=a)
        g = ease((t - 2.8) / .6)
        if g > 0:
            yb = BH * (.70 if not VERT else .68)
            c.text((cx, yb - 150), E("TT2", "라디오 = 동시에"), 60, col=GOLD, alpha=g)
            for k in range(4):
                yy = yb - 60 + k * 45
                pts = [(x, yy + 12 * math.sin(x / (25 + k * 7) + t * (3 + k))) for x in range(int(x0), int(x1), 10)]
                c.line(pts, g, col=[GOLD, RED, (140, 190, 240, 255), LIGHT][k], w=4, raw=True)
    elif MODE == "signals":
        S4 = E("S4", "처음인데 잘 되는 것|이유 없이 끌리는 것|처음인데 편한 사람|부러움").split("|")
        for k, lab in enumerate(S4):
            t0 = .3 + k * .9
            a = ease((t - t0) / .5)
            if a <= 0:
                continue
            if VERT:
                bx, by, bw, bh = cx, 80 + k * 165, 900, 140
            else:
                bx, by, bw, bh = cx + ((k % 2) - .5) * 720, cy + ((k // 2) - .5) * 300, 660, 240
            hot = k == 3 and t > 4.0
            papercard(c, bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2, 18, fill=(252, 247, 236, int(255 * a)))
            nx = bx - bw / 2 + 70
            c.line(circle_pts(nx, by, 40, 810 + k, 1.05), a, col=RED, w=6, raw=True)
            c.text((nx, by), str(k + 1), 54, col=RED, font=GAE, alpha=a)
            sz = fit(c, lab, 62, bw - 190)
            c.text((bx + 40, by), lab, sz, col=RED if hot else DARKINK, frac=ease((t - t0 - .2) / .6) * 1.01)
            if hot:
                c.marker(bx + 40 - c.tw(lab, sz) / 2 - 10, by + 8, bx + 40 + c.tw(lab, sz) / 2 + 10, ease((t - 4.0) / .5), h=60)
    elif MODE == "door":
        dw, dh = (360, 600) if not VERT else (380, 620)
        x0, y0 = cx - dw / 2, cy - dh / 2 + 20
        op = ease((t - 1.2) / 1.6)
        g = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
        if op > 0:
            soft(c, cx, cy + 20, 300 * (.4 + op), (255, 215, 140), op)
            c.d.rectangle([x0 * SS, y0 * SS, (x0 + dw) * SS, (y0 + dh) * SS], fill=(255, 236, 190, int(255 * op)))
        c.d.rectangle([(x0 - 14) * SS, (y0 - 14) * SS, (x0 + dw + 14) * SS, (y0 + dh) * SS], outline=(200, 160, 110, 255), width=8 * SS)
        wv = dw * (1 - .78 * op)
        c.d.polygon([(x0 * SS, y0 * SS), ((x0 + wv) * SS, (y0 + 30 * op) * SS), ((x0 + wv) * SS, (y0 + dh - 30 * op) * SS), (x0 * SS, (y0 + dh) * SS)], fill=(110, 72, 48, 255), outline=(70, 46, 30, 255))
        kx = x0 + wv - 40 * (1 - op) - 10
        c.d.ellipse([(kx - 12) * SS, (cy + 20 - 12) * SS, (kx + 12) * SS, (cy + 20 + 12) * SS], fill=GOLD)
        f = ease((t - 2.6) / .8)
        if f > 0:
            hx, hy = cx + dw * .12, y0 + dh * .30
            col = (120, 90, 60, int(220 * f))
            c.d.ellipse([(hx - 40) * SS, (hy - 40) * SS, (hx + 40) * SS, (hy + 40) * SS], fill=col)
            c.d.polygon([((hx - 75) * SS, (hy + 55) * SS), ((hx + 75) * SS, (hy + 55) * SS), ((hx + 95) * SS, (y0 + dh) * SS), ((hx - 95) * SS, (y0 + dh) * SS)], fill=col)
        c.text((cx, y0 - 70), E("DTX", "문 너머, 이미 그 능력을 가진 나"), fit(c, E("DTX", "문 너머, 이미 그 능력을 가진 나"), 56, BW - 80), col=GOLD, frac=ease((t - 3.4) / .7) * 1.01)
    elif MODE == "wear":
        W3 = E("W3", "1주 자세|2주 말투|3주 선택").split("|")
        n = len(W3)
        for k, lab in enumerate(W3):
            t0 = .3 + k * 1.1
            a = ease((t - t0) / .5)
            if a <= 0:
                continue
            if VERT:
                x, y, s_ = cx, 130 + k * 220, 1.0
            else:
                x, y, s_ = cx + (k - 1) * 480, cy - 40, 1.25
            # simple hanger + shirt outline
            c.line([(x - 70 * s_, y - 40 * s_), (x, y - 80 * s_), (x + 70 * s_, y - 40 * s_)], a, col=GOLD, w=5, seed=830 + k)
            c.line([(x, y - 80 * s_), (x, y - 100 * s_)], a, col=GOLD, w=5, seed=835 + k)
            shirt = [(x - 70 * s_, y - 40 * s_), (x - 110 * s_, y), (x - 85 * s_, y + 25 * s_), (x - 62 * s_, y + 5 * s_), (x - 62 * s_, y + 90 * s_), (x + 62 * s_, y + 90 * s_), (x + 62 * s_, y + 5 * s_), (x + 85 * s_, y + 25 * s_), (x + 110 * s_, y), (x + 70 * s_, y - 40 * s_)]
            c.line(shirt, a, col=[LIGHT, GOLD, RED][k], w=6, seed=840 + k)
            tx = (x + 160, y + 20) if VERT else (x, y + 160)
            c.text((tx[0] + (c.tw(lab, 62) / 2 if VERT else 0), tx[1]), lab, 62, col=[LIGHT, GOLD, RED][k], frac=ease((t - t0 - .3) / .6) * 1.01)
    elif MODE == "muscle":
        a = ease(t / .6)
        bx0, bx1 = cx - BW * .32, cx + BW * .32
        by = BH * .40
        c.line([(bx0, by), (bx1, by)], a, col=LIGHT, w=10, seed=850)
        grow = min(1, max(0, (t - .6) / 3.2))
        for side in (-1, 1):
            for k in range(1 + int(grow * 3.99)):
                x = (bx0 if side < 0 else bx1) - side * (20 + k * 34)
                h = 90 + k * 26
                c.d.rounded_rectangle([(x - 14) * SS, (by - h / 2) * SS, (x + 14) * SS, (by + h / 2) * SS], 6 * SS, fill=[GOLD, RED, (140, 190, 240, 255), LIGHT][k])
        days = int(1 + grow * 29)
        c.text((cx, by + 140), f"{days}일째", 72, col=GOLD, font=GAE, alpha=a)
        c.text((cx, by + 250), E("MT", "근육도 마음도, 연습할수록"), fit(c, E("MT", "근육도 마음도, 연습할수록"), 60, BW - 60), col=LIGHT, frac=ease((t - 3.8) / .7) * 1.01)


p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
for i in range(N):
    fr = BG.copy()
    fr.alpha_composite(draw(i), (BX, BY))
    p.stdin.write(fr.convert("RGB").tobytes())
p.stdin.close(); p.wait()
print("ok", OUT)
