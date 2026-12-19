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
            tx_ = gap * (b + .5) + (cnt[b] % 2 * 2 - 1) * 40
            ty_ = byb - bh * .62 - cnt[b] * 22
            x = sx_ + (tx_ - sx_) * a
            y = sy_ + (ty_ - sy_) * a
            w_ = c.tw(tx, 44) + 46
            papercard(c, x - w_ / 2, y - 34, x + w_ / 2, y + 34, 8)
            c.text((x, y), tx, 44, col=DARKINK)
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
        c.text((cx, BH - 45), E("SEND", "한 시즌에 메인 퀘스트 하나"), 54, col=GOLD, frac=ease((t - 5.4) / .7) * 1.01)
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
    return c.out()


p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
for i in range(N):
    fr = BG.copy()
    fr.alpha_composite(draw(i), (BX, BY))
    p.stdin.write(fr.convert("RGB").tobytes())
p.stdin.close(); p.wait()
print("ok", OUT)
