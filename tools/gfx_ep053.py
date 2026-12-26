"""EP053 explainer graphics (witch bottle). usage: gfx_ep053.py MODE out.(mp4|png) [seconds] [W H] [still_t]
usage: gfx_ep052.py MODE out.(mp4|png) [seconds] [W H] [still_t]
MODE: chalk, split, chat, jamo, sigil, soil, phone, sticky, breath2, stamp, notebook, comments
text params come from env vars (see each mode)."""
import math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

MODE, OUT = sys.argv[1], sys.argv[2]
SEC = float(sys.argv[3]) if len(sys.argv) > 3 else 7
W, H = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1080, 1920)
STILL = [float(x) for x in sys.argv[6].split(",")] if len(sys.argv) > 6 else None
FPS, N = 30, int(SEC * 30)
VERT = H > W
SS = 2
E = os.environ.get
FD = os.path.join(os.path.dirname(__file__), "..", "assets", "fonts")
PEN, GAE = f"{FD}/NanumPenScript-Regular.ttf", f"{FD}/Gaegu-Bold.ttf"
UI, UIB = f"{FD}/Pretendard-Regular.otf", f"{FD}/Pretendard-SemiBold.otf"
INK = (43, 38, 34, 255)
LIGHT = (246, 238, 222, 255)
CHALK = (240, 240, 232, 255)
CYEL = (250, 224, 120, 255)
CPINK = (250, 160, 150, 255)
CBLUE = (150, 205, 240, 255)
GOLD = (255, 206, 84, 255)
RED = (214, 92, 70, 255)
GREY = (150, 142, 132, 255)
PAPER = (252, 247, 236, 255)
# content box: shorts keep clear of the hook (top) and captions (lower middle)
if VERT:
    BX, BY, BW, BH = 40, 460, 1000, 720
else:
    BX, BY, BW, BH = 120, 70, 1680, 800
K = 1.0 if VERT else 1.25  # text scale


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def pop(x):
    """overshoot pop-in 0..1"""
    x = min(1.0, max(0.0, x))
    return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2 if x < 1 else 1.0


_F = {}


def font(path, size):
    k = (path, int(size))
    if k not in _F:
        _F[k] = ImageFont.truetype(path, int(size))
    return _F[k]


def noise(w, h, seed, scale=1, amp=20):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (max(1, h // scale), max(1, w // scale))).astype(np.float32)
    im = Image.fromarray(((n * amp) + 128).clip(0, 255).astype(np.uint8))
    return np.asarray(im.resize((w, h), Image.BICUBIC), np.float32) - 128


def desk():
    base = np.zeros((H, W, 3), np.float32) + np.array([46, 41, 37], np.float32)
    base += noise(W, H, 7, 4)[..., None] * 0.18
    yy, xx = np.mgrid[0:H, 0:W]
    v = 1 - 0.30 * (((xx - W / 2) / (W / 1.3)) ** 2 + ((yy - H / 2) / (H / 1.3)) ** 2)
    return base * v[..., None]


def board_bg():
    """green chalkboard; full frame in landscape, a framed panel inside the content box for shorts"""
    base = desk()
    if VERT:
        x0, y0, x1, y1 = BX - 10, BY - 30, BX + BW + 10, BY + BH + 30
    else:
        x0, y0, x1, y1 = 0, 0, W, H
    g = np.zeros((y1 - y0, x1 - x0, 3), np.float32) + np.array([40, 66, 54], np.float32)
    g += noise(x1 - x0, y1 - y0, 11, 3, 24)[..., None] * 0.22
    g += noise(x1 - x0, y1 - y0, 12, 90, 30)[..., None] * 0.16  # smudges of old chalk
    base[y0:y1, x0:x1] = g
    fr = 26 if not VERT else 18
    wood = np.array([112, 78, 50], np.float32)
    for (a, b, c_, d) in ((y0, y0 + fr, x0, x1), (y1 - fr, y1, x0, x1), (y0, y1, x0, x0 + fr), (y0, y1, x1 - fr, x1)):
        base[a:b, c_:d] = wood + noise(d - c_, b - a, 13, 2, 18)[..., None] * .3
    if not VERT:  # chalk tray
        base[y1 - fr - 14:y1 - fr, x0 + fr:x1 - fr] = np.array([90, 62, 40], np.float32)
    return base


BGMODE = "desk"
BG = Image.fromarray((board_bg() if BGMODE == "board" else desk()).clip(0, 255).astype(np.uint8)).convert("RGBA")
CHALKMASK = None
if BGMODE == "board":
    m = (noise(W * SS, H * SS, 21, 1, 60) * 1.6 + 200).clip(60, 255) / 255.0
    CHALKMASK = m.astype(np.float32)


def wob(pts, seed, amp=2.0, step=6):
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
        p[0] += amp * math.sin(i * 0.11 + ph1) + rnd.uniform(-0.4, 0.4)
        p[1] += amp * math.sin(i * 0.13 + ph2) + rnd.uniform(-0.4, 0.4)
    return out


def circ(cx, cy, r, seed=1, over=1.1, ry=None):
    rnd = random.Random(seed)
    a0 = rnd.uniform(0, 6.28)
    k = 90
    ry = ry or r * .92
    return [(cx + r * (1 + .04 * math.sin(i * .2)) * math.cos(a0 + 6.283 * over * i / k),
             cy + ry * (1 + .04 * math.cos(i * .17)) * math.sin(a0 + 6.283 * over * i / k)) for i in range(k + 1)]


class Cv:
    def __init__(s):
        s.im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        s.d = ImageDraw.Draw(s.im)

    def P(s, x, y):  # content-box coords -> canvas px
        return ((BX + x) * SS, (BY + y) * SS)

    def line(s, pts, frac=1.0, col=INK, w=6, seed=0, raw=False):
        if frac <= 0:
            return
        p = pts if raw else wob(pts, seed)
        n = max(2, int(len(p) * min(1, frac)))
        s.d.line([s.P(x, y) for x, y in p[:n]], fill=col, width=int(w * SS), joint="curve")

    def text(s, xy, txt, size, col=INK, f=PEN, frac=1.0, alpha=1.0, anchor="mm", scale=1.0):
        if frac <= 0 or alpha <= 0 or not txt:
            return
        sz = size * K * scale * (1.3 if f == PEN else 1)
        ft = font(f, sz * SS)
        k = max(0, int(round(len(txt) * min(1, frac))))
        bb = s.d.textbbox((0, 0), txt, font=ft)
        x, y = s.P(*xy)
        if anchor == "mm":
            x -= (bb[2] - bb[0]) / 2
        elif anchor == "rm":
            x -= (bb[2] - bb[0])
        c = col[:3] + (int(col[3] * alpha),)
        s.d.text((x, y), txt[:k], font=ft, fill=c, anchor="lm")

    def tw(s, txt, size, f=PEN):
        sz = size * K * (1.3 if f == PEN else 1)
        b = s.d.textbbox((0, 0), txt, font=font(f, sz * SS))
        return (b[2] - b[0]) / SS

    def fit(s, txt, size, maxw, f=PEN):
        while size > 18 and s.tw(txt, size, f) > maxw:
            size -= 2
        return size

    def rrect(s, x0, y0, x1, y1, r, fill=None, outline=None, w=0):
        s.d.rounded_rectangle([*s.P(x0, y0), *s.P(x1, y1)], int(r * SS), fill=fill, outline=outline, width=int(w * SS))

    def ell(s, x, y, r, fill=None, outline=None, w=0):
        s.d.ellipse([*s.P(x - r, y - r), *s.P(x + r, y + r)], fill=fill, outline=outline, width=int(w * SS))

    def shadow(s, x0, y0, x1, y1, r=18, a=110, off=10, blur=16):
        sh = Image.new("RGBA", s.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([*s.P(x0 + off * .4, y0 + off), *s.P(x1 + off * .4, y1 + off)], int(r * SS), fill=(0, 0, 0, a))
        sh = sh.filter(ImageFilter.GaussianBlur(blur * SS))
        s.im = Image.alpha_composite(s.im, sh)
        s.d = ImageDraw.Draw(s.im)

    def layer(s):
        """sub-canvas sharing coords (for chalk texture / alpha fades)"""
        c2 = Cv()
        return c2

    def paste(s, c2, alpha=1.0, chalk=False):
        im = c2.im
        if chalk or alpha < 1:
            a = np.asarray(im.getchannel("A"), np.float32)
            if chalk:
                a = a * CHALKMASK
            a *= alpha
            im = im.copy()
            im.putalpha(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
        s.im = Image.alpha_composite(s.im, im)
        s.d = ImageDraw.Draw(s.im)


def mark(c, kind, x, y, r, frac, col, w=7, seed=5):
    """hand-drawn check / cross / circle"""
    if kind == "o":
        c.line(circ(x, y, r, seed, 1.08), frac, col=col, w=w, raw=True)
    elif kind == "v":
        c.line([(x - r, y), (x - r * .25, y + r * .7), (x + r, y - r * .8)], frac, col=col, w=w, seed=seed)
    else:
        c.line([(x - r, y - r), (x + r, y + r)], min(1, frac * 2), col=col, w=w, seed=seed)
        c.line([(x + r, y - r), (x - r, y + r)], max(0, frac * 2 - 1), col=col, w=w, seed=seed + 1)


# ---------------- EP053 modes (witch bottle) ----------------
CREAM = (250, 243, 228, 255)
SALT = (236, 236, 232, 255)
BEAN = (150, 40, 40, 255)
HERB = (110, 150, 80, 255)
NOTEY = (255, 226, 130, 255)
GLASS = (200, 225, 235, 255)
PURP = (170, 110, 220, 255)


def fast_shadow(c, x0, y0, x1, y1, r=18, a=110, off=10, blur=16):
    q = 4
    w, h = c.im.size
    sh = Image.new("L", (w // q, h // q), 0)
    p0 = c.P(x0 + off * .4, y0 + off); p1 = c.P(x1 + off * .4, y1 + off)
    ImageDraw.Draw(sh).rounded_rectangle([p0[0] / q, p0[1] / q, p1[0] / q, p1[1] / q], int(r * SS / q), fill=a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur * SS / q)).resize((w, h), Image.BILINEAR)
    blk = Image.new("RGBA", (w, h), (0, 0, 0, 255)); blk.putalpha(sh)
    c.im = Image.alpha_composite(c.im, blk); c.d = ImageDraw.Draw(c.im)


def glow(c, x, y, r, col, a):
    if a <= 0:
        return
    q = 8
    w, h = c.im.size
    g = Image.new("L", (w // q, h // q), 0)
    px, py = c.P(x, y)
    ImageDraw.Draw(g).ellipse([(px - r * SS) / q, (py - r * SS) / q, (px + r * SS) / q, (py + r * SS) / q], fill=int(200 * a))
    g = g.filter(ImageFilter.GaussianBlur(r * SS / q * .5)).resize((w, h), Image.BILINEAR)
    lay = Image.new("RGBA", (w, h), col[:3] + (255,)); lay.putalpha(g)
    c.im = Image.alpha_composite(c.im, lay); c.d = ImageDraw.Draw(c.im)


def L(key, default):
    return E(key, default).split("|")


def jug(c, cx, cy, s, col=(120, 84, 56, 255), alpha=1.0):
    """bulbous stoneware 'bellarmine' jug silhouette"""
    a = int(255 * alpha)
    cc = col[:3] + (a,)
    c.d.ellipse([*c.P(cx - 110 * s, cy - 60 * s), *c.P(cx + 110 * s, cy + 150 * s)], fill=cc)
    c.d.rectangle([*c.P(cx - 34 * s, cy - 150 * s), *c.P(cx + 34 * s, cy - 40 * s)], fill=cc)
    c.d.ellipse([*c.P(cx - 42 * s, cy - 168 * s), *c.P(cx + 42 * s, cy - 138 * s)], fill=cc)
    c.d.arc([*c.P(cx + 20 * s, cy - 130 * s), *c.P(cx + 110 * s, cy + 10 * s)], -80, 80, fill=cc, width=int(14 * s * SS))
    hi = (255, 230, 190, int(60 * alpha))
    c.d.ellipse([*c.P(cx - 80 * s, cy - 30 * s), *c.P(cx - 40 * s, cy + 60 * s)], fill=hi)


def m_museum(c, t):
    """museum display: spotlight, jug on pedestal, placard typing in. env: MT title, MS subtitle, ML lines"""
    cx = BW / 2
    a = ease(t / .8)
    glow(c, cx, BH * .30, 300, (255, 230, 170), .55 * a)
    PY = 0 if VERT else -BH * .06
    # pedestal
    c.rrect(cx - 170, BH * .52 + PY, cx + 170, BH * .60 + PY, 8, fill=(70, 62, 56, int(255 * a)))
    c.rrect(cx - 140, BH * .60 + PY, cx + 140, BH * .66 + PY, 6, fill=(56, 50, 45, int(255 * a)))
    up = ease((t - .4) / .9)
    jug(c, cx, BH * .52 + PY - 150 * .9 + (1 - up) * 40, .9, alpha=up)
    # placard
    pw, ph = (760, 230) if VERT else (900, 230)
    px0, py0 = cx - pw / 2, BH * (.70 if VERT else .63)
    f = ease((t - 1.3) / .5)
    if f > 0:
        fast_shadow(c, px0, py0, px0 + pw, py0 + ph, 10, a=90, off=8, blur=10)
        c.rrect(px0, py0, px0 + pw, py0 + ph, 10, fill=CREAM[:3] + (int(255 * f),))
        c.d.line([c.P(px0 + 30, py0 + 112), c.P(px0 + pw - 30, py0 + 112)], fill=(180, 160, 130, 255), width=2 * SS)
        c.text((px0 + 40, py0 + 60), E("MT", "마녀의 병"), 52, col=INK, f=UIB, anchor="lm", frac=ease((t - 1.6) / .5) * 1.01)
        c.text((px0 + pw - 40, py0 + 60), E("MS", "17세기 · 영국"), 34, col=(120, 100, 80, 255), f=UI, anchor="rm", alpha=ease((t - 2.0) / .4))
        for k, ln in enumerate(L("ML", "집을 지키려고 문지방 아래 묻은 병|안에는 못, 핀, 머리카락")):
            c.text((px0 + 40, py0 + 150 + k * 46), ln, 32, col=(70, 60, 50, 255), f=UI, anchor="lm", frac=ease((t - 2.4 - k * .8) / .7) * 1.01)


def mouse(c, x, y, s=1.0, col=(150, 140, 135, 255)):
    c.d.ellipse([*c.P(x - 40 * s, y - 22 * s), *c.P(x + 40 * s, y + 22 * s)], fill=col)
    c.d.ellipse([*c.P(x + 22 * s, y - 34 * s), *c.P(x + 44 * s, y - 12 * s)], fill=col)
    c.ell(x + 44 * s, y - 4 * s, 4 * s, fill=(40, 30, 30, 255))
    c.line([(x - 40 * s, y), (x - 70 * s, y - 14 * s), (x - 92 * s, y + 4 * s)], 1, col=col, w=4 * s, seed=3)


def person(c, x, y, s=1.0, col=(200, 190, 175, 255)):
    c.ell(x, y - 120 * s, 34 * s, fill=col)
    c.d.chord([*c.P(x - 70 * s, y - 80 * s), *c.P(x + 70 * s, y + 80 * s)], 180, 360, fill=col)


def m_trap(c, t):
    """mousetrap + cheese -> bottle + hair as decoy; curse flies into the bottle instead of the person"""
    T2 = float(E("TT2", 3.4))
    gy = BH * .62
    S = 1.0 if VERT else 1.6
    if t < T2 + .4:
        a = 1 - ease((t - T2) / .4)
        tx = BW * .62
        c.rrect(tx - 170 * S, gy - 20 * S, tx + 170 * S, gy + 20 * S, 6, fill=(190, 150, 100, int(255 * a)))
        c.d.polygon([c.P(tx + 40 * S, gy - 20 * S), c.P(tx + 110 * S, gy - 20 * S), c.P(tx + 75 * S, gy - 70 * S)], fill=(255, 210, 90, int(255 * a)))
        snap = ease((t - 2.4) / .15)
        ang = math.pi * (1 - snap)
        bx = tx - 150 * S + 140 * S * math.cos(ang); by = gy - 20 * S - 140 * S * math.sin(ang) * .6
        c.line([(tx - 150 * S, gy - 20 * S), (bx, by)], 1, col=(170, 170, 175, int(255 * a)), w=8, raw=True)
        mx = BW * .12 + (tx - 40 * S - BW * .12) * ease(t / 2.3)
        if a > 0:
            mouse(c, mx, gy - 50 * S, S, col=(150, 140, 135, int(255 * a)))
        c.text((BW / 2, BH * .12), E("TA", "쥐덫에 치즈를 올려 두면"), 60, col=GOLD, f=GAE, alpha=ease(t / .4) * a)
        if snap >= 1:
            c.text((tx, gy - 170 * S), "딸깍!", 60, col=LIGHT, f=GAE, alpha=a)
    if t >= T2:
        b = ease((t - T2) / .5)
        c.text((BW / 2, BH * .12), E("TB", "병에 머리카락을 넣으면"), 60, col=GOLD, f=GAE, alpha=b)
        bx, by = BW * .40, gy - 60 * S
        # bottle
        c.rrect(bx - 80 * S, by - 110 * S, bx + 80 * S, by + 110 * S, 34 * S, fill=(200, 225, 235, int(110 * b)), outline=(220, 240, 250, int(230 * b)), w=5)
        c.rrect(bx - 34 * S, by - 150 * S, bx + 34 * S, by - 108 * S, 8, fill=(150, 110, 70, int(255 * b)))
        for k in range(5):  # pins
            x0 = bx - 50 * S + k * 25 * S
            c.d.line([c.P(x0, by + 90 * S), c.P(x0 + 12 * S, by + 20 * S)], fill=(150, 150, 160, int(255 * b)), width=3 * SS)
        hair = [(bx - 40 * S + q * 4 * S, by - 30 * S + 14 * S * math.sin(q * .6)) for q in range(21)]
        c.line(hair, 1, col=(60, 40, 30, int(255 * b)), w=4, raw=True)
        px = BW * .80
        person(c, px, gy, S * .9, col=(200, 190, 175, int(255 * b)))
        # curse arrow: starts toward person, curves into bottle
        f = ease((t - T2 - .9) / 1.4)
        if f > 0:
            pts = []
            for q in np.linspace(0, f, 40):
                x = BW * .05 + (bx - BW * .05) * q
                y = by - 260 + 260 * q * q + 26 * math.sin(q * 14)
                pts.append((x, y))
            c.line(pts, 1, col=PURP, w=7, raw=True)
            hx, hy = pts[-1]
            c.ell(hx, hy, 12, fill=PURP)
        if t > T2 + 2.4:
            sh = 4 * math.sin(t * 40) * max(0, 1 - (t - T2 - 2.4) / .6)
            c.text((bx + sh, by + 165 * S), E("TC", "가짜 나"), 56, col=PURP[:3] + (255,), f=GAE, alpha=ease((t - T2 - 2.4) / .4))
            c.text((px, gy + 110 * S * .8), E("TD", "진짜 나는 안전"), 44, col=LIGHT, alpha=ease((t - T2 - 2.9) / .4))


def m_blueprint(c, t):
    """blueprint house plan with X marks on threshold and hearth"""
    x0, y0, x1, y1 = 30, 30, BW - 30, BH - 30
    c.rrect(x0, y0, x1, y1, 16, fill=(28, 70, 130, 255))
    for gx in range(int(x0), int(x1), 40):
        c.d.line([c.P(gx, y0), c.P(gx, y1)], fill=(60, 105, 170, 255), width=1 * SS)
    for gy in range(int(y0), int(y1), 40):
        c.d.line([c.P(x0, gy), c.P(x1, gy)], fill=(60, 105, 170, 255), width=1 * SS)
    WL = (230, 240, 255, 255)
    hx0, hy0, hx1, hy1 = BW * .18, BH * .22, BW * .82, BH * .82
    f = ease(t / 1.4)
    walls = [[(BW * .44, hy1), (hx0, hy1), (hx0, hy0), (hx1, hy0), (hx1, hy1), (BW * .56, hy1)],
             [(BW * .5, hy0), (BW * .5, BH * .55)], [(hx0, BH * .55), (BW * .36, BH * .55)]]
    for k, wpts in enumerate(walls):
        c.line(wpts, ease((t - k * .3) / 1.0), col=WL, w=6, seed=11 + k)
    # door swing
    if f > .9:
        c.d.arc([*c.P(BW * .44, hy1 - BW * .12), *c.P(BW * .44 + BW * .24, hy1 + BW * .12)], 180, 270, fill=WL, width=2 * SS)
    # fireplace
    fx, fy = BW * .70, hy0 + 10
    c.rrect(fx - 60, fy, fx + 60, fy + 50, 4, outline=WL, w=4)
    c.text((BW / 2, BH * .10), E("BT", "덫을 놓는 자리"), 58, col=LIGHT, f=GAE, alpha=ease(t / .4))
    for k, (mx, my, lab, ly) in enumerate([(BW * .5, hy1, E("B1", "문지방"), hy1 + 60), (fx, fy + 25, E("B2", "벽난로"), fy + 95)]):
        t0 = 1.8 + k * 1.1
        g = pop((t - t0) / .35)
        if g > 0:
            pulse = 1 + .08 * math.sin(t * 6)
            mark(c, "x", mx, my, 34 * g * pulse, 1, col=(255, 90, 80, 255), w=10, seed=70 + k)
            c.text((mx, ly), lab, 46, col=(255, 210, 120, 255), f=GAE, alpha=min(1, g))
    # incoming bad energy arrow
    fa = ease((t - 4.0) / 1.0)
    if fa > 0:
        pts = [(BW * .5, BH + 40 - 120 * q) for q in np.linspace(0, fa, 20)]
        pts = [(x + 10 * math.sin(i * .8), y) for i, (x, y) in enumerate(pts)]
        c.line([(x, y - 40) for x, y in pts], 1, col=PURP, w=6, raw=True)


def m_battery(c, t):
    """battery 'me' charging at home; messy home -> charger glitches"""
    T2 = float(E("YT2", 3.6))
    bx, by = BW / 2 - 40, BH * .55
    bw, bh = (280, 470) if VERT else (300, 520)
    if not VERT:
        bh = 480
    x0, y0 = bx - bw / 2, by - bh / 2
    c.rrect(x0, y0, x0 + bw, y0 + bh, 30, outline=LIGHT, w=10)
    c.rrect(bx - 50, y0 - 34, bx + 50, y0, 8, fill=LIGHT)
    if t < T2:
        lvl = .18 + .72 * ease((t - 1.0) / 2.2)
        col = (90, 200, 110, 255) if lvl > .5 else (240, 170, 70, 255) if lvl > .3 else (230, 80, 70, 255)
        lab = E("Y1", "집에 오면 충전")
    else:
        g = (t - T2)
        lvl = .38 + .04 * math.sin(t * 30) if int(t * 7) % 3 else .30
        col = (230, 80, 70, 255)
        lab = E("Y2", "어수선하면 충전 고장")
    inner = bh - 40
    h = inner * lvl
    c.rrect(x0 + 20, y0 + 20 + inner - h, x0 + bw - 20, y0 + bh - 20, 18, fill=col)
    c.text((bx, by), f"{int(lvl * 100)}%", 74, col=(255, 255, 255, 255), f=UIB)
    c.text((bx, y0 + bh + 60), E("Y0", "나"), 56, col=LIGHT, f=GAE)
    # plug / bolt
    px = bx + bw / 2 + 140
    if t < T2:
        c.d.polygon([c.P(px, by - 80), c.P(px - 40, by + 10), c.P(px - 5, by + 10), c.P(px - 25, by + 90), c.P(px + 40, by - 10), c.P(px + 5, by - 10)], fill=GOLD if int(t * 4) % 2 else (255, 240, 170, 255))
    else:
        for k in range(4):
            rnd = random.Random(int(t * 12) + k)
            sx, sy = px + rnd.uniform(-40, 40), by + rnd.uniform(-60, 60)
            c.line([(sx, sy), (sx + rnd.uniform(-30, 30), sy + rnd.uniform(-30, 30))], 1, col=(255, 230, 120, 255), w=4, raw=True)
        c.text((px, by + 120), "지직", 44, col=(255, 230, 120, 255), f=GAE)
    c.text((BW / 2, BH * .07), lab, 58, col=GOLD if t < T2 else (238, 116, 92, 255), f=GAE)


def pin(c, x, y, col, g):
    c.ell(x, y - 46 * g, 30 * g, fill=col)
    c.d.polygon([c.P(x - 20 * g, y - 34 * g), c.P(x + 20 * g, y - 34 * g), c.P(x, y)], fill=col)
    c.ell(x, y - 46 * g, 11 * g, fill=(255, 255, 255, 255))


def bowl(c, x, y, s):
    c.d.chord([*c.P(x - 70 * s, y - 50 * s), *c.P(x + 70 * s, y + 50 * s)], 0, 180, fill=(235, 230, 220, 255))
    c.d.ellipse([*c.P(x - 66 * s, y - 14 * s), *c.P(x + 66 * s, y + 12 * s)], fill=(140, 40, 45, 255))


def m_map(c, t):
    """two pins: UK (bottle) and Korea (red bean), joined by an arc: same heart"""
    ux, kx = BW * .2, BW * .8
    py = BH * .55
    c.rrect(20, 20, BW - 20, BH - 20, 26, fill=(36, 52, 70, 255))
    rnd = random.Random(3)
    for _ in range(120):  # dotted world feel
        c.ell(rnd.uniform(60, BW - 60), rnd.uniform(60, BH - 60), 3, fill=(70, 95, 120, 255))
    for k, (x, nm, col) in enumerate([(ux, E("M1", "영국"), (120, 170, 240, 255)), (kx, E("M2", "한국"), (240, 110, 100, 255))]):
        g = pop((t - .3 - k * .9) / .4)
        if g > 0:
            pin(c, x, py, col, g)
            c.text((x, py + 50), nm, 54, col=LIGHT, f=GAE, alpha=min(1, g))
    # icons
    ga = ease((t - 1.8) / .5)
    if ga > 0:
        c.rrect(ux - 40, py - 260, ux + 40, py - 140, 18, fill=(200, 225, 235, int(140 * ga)), outline=(230, 245, 255, int(255 * ga)), w=4)
        c.rrect(ux - 18, py - 284, ux + 18, py - 258, 6, fill=(150, 110, 70, int(255 * ga)))
        c.text((ux, py - 310), E("M3", "병으로"), 42, col=GOLD, f=GAE, alpha=ga)
        bowl(c, kx, py - 180, .9)
        c.text((kx, py - 310), E("M4", "팥으로"), 42, col=GOLD, f=GAE, alpha=ga)
    fa = ease((t - 2.6) / 1.2)
    if fa > 0:
        pts = [(ux + (kx - ux) * q, py - 100 - 220 * math.sin(math.pi * q)) for q in np.linspace(0, fa, 60)]
        for i in range(0, len(pts) - 1, 2):
            c.d.line([c.P(*pts[i]), c.P(*pts[i + 1])], fill=(255, 220, 140, 255), width=5 * SS)
    c.text((BW / 2, BH * .86), E("M5", "같은 마음"), 70, col=(255, 220, 140, 255), f=GAE, alpha=ease((t - 3.8) / .5))


def m_cards(c, t):
    """three cards flip from '?' to tasks; first one has a running timer. env: CDS 'a|b|c'"""
    items = L("CDS", "창문 열기 10분|현관 정리|하나 버리기")
    n = len(items)
    cw, ch_ = (280, 400) if VERT else (380, 500)
    for k, it in enumerate(items):
        cx = BW * (k + .5) / n
        cy = BH * .52
        t0 = [float(x) for x in E("CFT").split(",")][k] if E("CFT") else .5 + k * 1.2
        ph = min(1, max(0, (t - t0) / .5))
        sx = abs(math.cos(ph * math.pi))
        front = ph < .5
        w2 = cw / 2 * max(.04, sx)
        fast_shadow(c, cx - w2, cy - ch_ / 2, cx + w2, cy + ch_ / 2, 22, a=80, off=8, blur=10) if sx > .3 else None
        c.rrect(cx - w2, cy - ch_ / 2, cx + w2, cy + ch_ / 2, 22, fill=(90, 70, 150, 255) if front else CREAM)
        if front:
            c.text((cx, cy), "?", 120 * sx, col=(255, 230, 160, 255), f=GAE)
        elif sx > .2:
            c.text((cx, cy - ch_ * .32), str(k + 1), 64 * sx, col=RED, f=GAE)
            sz = c.fit(it, 54, cw - 50, GAE)
            c.text((cx, cy + ch_ * .30), it, sz * sx, col=INK, f=GAE)
            if k == 0:
                prog = min(1, max(0, (t - t0 - .6) / float(E("CTM", 3.0))))
                r = 70 * sx
                c.ell(cx, cy, r, outline=(200, 190, 175, 255), w=8)
                arc = [(cx + r * math.cos(-math.pi / 2 + 6.283 * q), cy + r * math.sin(-math.pi / 2 + 6.283 * q)) for q in np.linspace(0, prog, 60)]
                if prog > .01:
                    c.line(arc, 1, col=(90, 170, 220, 255), w=8, raw=True)
                c.text((cx, cy), f"{int(prog * 10)}분", 34 * sx, col=INK, f=UIB)
            elif k == 1:  # shoes lined up
                for q in range(3):
                    c.rrect(cx - 80 + q * 55, cy - 20, cx - 40 + q * 55, cy + 30, 12, fill=(120, 100, 80, 255))
            else:  # trash bin
                c.rrect(cx - 45, cy - 40, cx + 45, cy + 50, 8, fill=(140, 150, 160, 255))
                c.rrect(cx - 55, cy - 56, cx + 55, cy - 40, 6, fill=(110, 120, 130, 255))
    c.text((BW / 2, BH * .06), E("CT", "묵은 기운 비우기"), 58, col=GOLD, f=GAE, alpha=ease(t / .4))


def m_receipt(c, t):
    """receipt printing out the supply list"""
    items = L("RI", "작은 유리병|굵은 소금|팥 (또는 쌀)|말린 허브|쪽지 2장")
    pw = 560 if VERT else 600
    cx = BW / 2
    # printer slot
    c.rrect(cx - pw / 2 - 40, 10, cx + pw / 2 + 40, 70, 14, fill=(60, 60, 66, 255))
    c.rrect(cx - pw / 2 - 10, 50, cx + pw / 2 + 10, 62, 4, fill=(20, 20, 22, 255))
    full = 140 + len(items) * 90 + 120
    out = full * ease(t / (1.0 + len(items) * .55))
    y0 = 56
    c.d.rectangle([*c.P(cx - pw / 2, y0), *c.P(cx + pw / 2, y0 + out)], fill=(252, 250, 245, 255))
    # zigzag bottom
    zz = []
    for k in range(0, pw + 1, 20):
        zz += [c.P(cx - pw / 2 + k, y0 + out), c.P(cx - pw / 2 + k + 10, y0 + out + 12)]
    c.d.polygon(zz + [c.P(cx + pw / 2, y0 + out - 1), c.P(cx - pw / 2, y0 + out - 1)], fill=(252, 250, 245, 255))
    def row(y, txt, sz, f=UI, col=INK, anchor="mm", x=cx):
        if y + 20 < y0 + out:
            c.text((x, y), txt, sz, col=col, f=f, anchor=anchor)
    row(y0 + 60, E("RT", "마녀의 병 준비물"), 40, f=UIB)
    row(y0 + 110, "- - - - - - - - - - - - - - - -", 24, col=GREY)
    for k, it in enumerate(items):
        y = y0 + 170 + k * 80
        row(y, f"{k + 1}.  {it}", 36, anchor="lm", x=cx - pw / 2 + 50)
        if y + 20 < y0 + out:
            mark(c, "v", cx + pw / 2 - 60, y, 16, ease((t - 1.2 - k * .55) / .3), col=(70, 160, 90, 255), w=6, seed=k)
    yb = y0 + 170 + len(items) * 80
    row(yb, "- - - - - - - - - - - - - - - -", 24, col=GREY)
    row(yb + 50, E("RB", "총 5가지, 부엌에 다 있어요"), 32, f=UIB, col=(150, 60, 50, 255))


def jar_layers():
    return [("note1", .10, CREAM), ("salt", .26, SALT), ("bean", .14, BEAN), ("herb", .10, HERB), ("note2", .08, NOTEY)]


def draw_jar(c, cx, cy, jw, jh, n_full, frac_last, labels=None, lab_alpha=None, nums=False):
    """glass jar cross-section; layers fill from the bottom"""
    x0, y0, x1, y1 = cx - jw / 2, cy - jh / 2, cx + jw / 2, cy + jh / 2
    c.rrect(x0, y0, x1, y1, 50, fill=(200, 225, 235, 60))
    lay = jar_layers()
    ybot = y1 - 18
    rnd = random.Random(9)
    for i, (nm, hfrac, col) in enumerate(lay):
        if i > n_full:
            break
        fr = 1.0 if i < n_full else frac_last
        if fr <= 0:
            continue
        hh = jh * hfrac * fr
        ya = ybot - hh
        xa, xb = x0 + 18, x1 - 18
        if nm in ("note1", "note2") and hh < 10:
            pass
        elif nm in ("note1", "note2"):
            w_ = (xb - xa) * .62
            c.rrect(cx - w_ / 2, ya + 4, cx + w_ / 2, ybot - 2, 6, fill=col)
            c.d.line([c.P(cx - w_ / 2 + 10, (ya + ybot) / 2), c.P(cx + w_ / 2 - 10, (ya + ybot) / 2)], fill=(200, 170, 120, 255), width=2 * SS)
        else:
            c.rrect(xa, ya, xb, ybot, 14 if i == 1 else 6, fill=col)
            for _ in range(int(60 * fr)):
                gx, gy = rnd.uniform(xa + 6, xb - 6), rnd.uniform(ya + 4, ybot - 4)
                if nm == "salt":
                    c.ell(gx, gy, 3, fill=(255, 255, 255, 255))
                elif nm == "bean":
                    c.d.ellipse([*c.P(gx - 7, gy - 5), *c.P(gx + 7, gy + 5)], fill=(120, 25, 30, 255))
                else:
                    c.d.line([c.P(gx - 8, gy), c.P(gx + 8, gy - 4)], fill=(80, 120, 60, 255), width=3 * SS)
        if labels and i < len(labels) and labels[i]:
            la = 1.0 if lab_alpha is None else lab_alpha[i]
            if la > 0:
                ly = (ya + ybot) / 2
                lx = x1 + 40
                c.d.line([c.P(x1 - 10, ly), c.P(lx - 6, ly)], fill=(246, 238, 222, int(200 * la)), width=3 * SS)
                txt = (f"{i + 1}. " if nums else "") + labels[i]
                c.text((lx, ly), txt, 46 if not VERT else 40, col=GOLD if i == 4 else LIGHT, f=GAE, anchor="lm", alpha=la)
        ybot = ybot - hh
    # glass outline + cork
    c.rrect(x0, y0, x1, y1, 50, outline=(225, 240, 250, 255), w=6)
    c.d.line([c.P(x0 + 30, y0 + 60), c.P(x0 + 30, y1 - 80)], fill=(255, 255, 255, 120), width=6 * SS)
    c.rrect(cx - jw * .32, y0 - 70, cx + jw * .32, y0 + 6, 16, fill=(170, 125, 80, 255))


def m_jar(c, t):
    """jar fills up to layer JN (1..5) with the newest layer animating in; labels JLB"""
    n = int(E("JN", 5))
    labs = L("JLB", "미끼 (막고 싶은 쪽지)|감옥 (굵은 소금)|액막이 (팥)|좋은 향 (허브)|부르는 쪽지")
    jw, jh = (300, 560) if VERT else (340, 620)
    cx = BW * (.34 if not VERT else .30)
    cy = BH * .55
    fr = ease((t - .4) / 1.4)
    la = [1.0] * (n - 1) + [ease((t - 1.6) / .4)] + [0] * 5
    draw_jar(c, cx, cy, jw, jh, n - 1, fr, labels=labs, lab_alpha=la)
    if E("JT"):
        c.text((BW / 2, BH * .05), E("JT"), 58, col=GOLD, f=GAE, alpha=ease(t / .4))


def m_jarsum(c, t):
    """summary: all five layers, numbered labels pop one by one. env: JST timings"""
    labs = L("JLB", "막고 싶은 쪽지 = 미끼|굵은 소금 = 감옥|팥 = 액막이|허브 = 좋은 향|들이고 싶은 쪽지")
    ts = [float(x) for x in E("JST", "0.8,1.8,2.8,3.8,4.8").split(",")]
    jw, jh = (300, 560) if VERT else (340 * float(E("JSC", 1)), 620 * float(E("JSC", 1)))
    cx, cy = BW * (.30 if not VERT else .26), BH * (.55 if VERT else float(E("JCY", .55)))
    la = [ease((t - x) / .4) for x in ts]
    draw_jar(c, cx, cy, jw, jh, 5, 1, labels=labs, lab_alpha=la, nums=E("JNUM", "1") == "1")
    c.text((BW / 2, BH * .05), E("JT", "아래에서 위로, 층층이"), 58, col=GOLD, f=GAE, alpha=ease(t / .4))


def m_swap(c, t):
    """substitute cards flip: 팥 -> 쌀, 허브 -> 녹차 티백"""
    pairs = [p.split(">") for p in L("SW", "팥>쌀|허브>녹차 티백")]
    n = len(pairs)
    cw, ch_ = (380, 240) if VERT else (460, 300)
    for k, (a, b) in enumerate(pairs):
        cx = BW / 2
        cy = BH * (.30 + k * .42) if VERT else BH * (.28 + k * .44)
        if not VERT:
            cx = BW * (.27 + k * .46); cy = BH * .52
        t0 = 1.0 + k * 1.6
        ph = min(1, max(0, (t - t0) / .5))
        sx = abs(math.cos(ph * math.pi))
        front = ph < .5
        w2 = cw / 2 * max(.04, sx)
        c.rrect(cx - w2, cy - ch_ / 2, cx + w2, cy + ch_ / 2, 24, fill=CREAM if front else (200, 235, 205, 255))
        txt = a if front else b
        if sx > .15:
            c.text((cx, cy), txt, c.fit(txt, 76, cw - 60, GAE) * sx, col=INK, f=GAE)
        c.text((cx, cy - ch_ / 2 - 50), f"{a} 없으면?" if front else f"{b}도 괜찮아요", 46, col=LIGHT, f=GAE, alpha=ease((t - .3) / .4))
        if not front:
            mark(c, "v", cx + cw / 2 - 30, cy - ch_ / 2 + 30, 22, ease((t - t0 - .5) / .3), col=(70, 160, 90, 255), w=8, seed=k)


def m_note(c, t):
    """torn paper note, handwriting appears, then it folds up. env: NOL lines, NOT title, NOC color"""
    lines = L("NOL", "걱정|다툼|이유 없는 피곤함")
    col = (255, 226, 130, 255) if E("NOC") == "y" else CREAM
    pw, ph = (620, 560) if VERT else (700, 600)
    cx, cy = BW / 2, BH * .53
    tf = float(E("NOF", 4.6))
    fold = ease((t - tf) / .7)
    hh = ph * (1 - .82 * fold)
    x0, y0 = cx - pw / 2 * (1 - .4 * fold), cy - hh / 2 + 200 * ease((t - tf - .7) / .6)
    x1 = cx + pw / 2 * (1 - .4 * fold)
    # torn top edge
    pts = [c.P(x0, y0 + 10)]
    rnd = random.Random(2)
    for k in range(1, 20):
        pts.append(c.P(x0 + (x1 - x0) * k / 20, y0 + rnd.uniform(0, 14)))
    pts += [c.P(x1, y0 + 10), c.P(x1, y0 + hh), c.P(x0, y0 + hh)]
    a = 1 - ease((t - tf - 1.0) / .3) * .0
    c.d.polygon(pts, fill=col)
    if fold < .3:
        for k, ln in enumerate(lines):
            y = y0 + 150 + k * (ph - 200) / max(1, len(lines))
            c.text((cx, y), ln, c.fit(ln, 76, pw - 80), col=INK, frac=ease((t - float(E("NOD", .5)) - k * float(E("NOG", 1.1))) / .8) * 1.01, alpha=1 - fold * 3)
    else:
        c.d.line([c.P(x0 + 20, y0 + hh / 2), c.P(x1 - 20, y0 + hh / 2)], fill=(200, 170, 120, 255), width=3 * SS)
    if E("NOT"):
        c.text((BW / 2, BH * .05), E("NOT"), 56, col=GOLD, f=GAE, alpha=ease(t / .4))


def m_convert(c, t):
    """present-tense converter machine. env: CVA input, CVB output"""
    A, B = E("CVA", "웃음이 많았으면 좋겠다"), E("CVB", "우리 집에는 웃음이 가득하다")
    mx, my = (BW / 2 if VERT else BW * .30), BH * .50
    mw, mh = (360, 260) if VERT else (520, 400)
    run = 1.2 < t < 3.4
    shake = 5 * math.sin(t * 45) if run else 0
    c.rrect(mx - mw / 2 + shake, my - mh / 2, mx + mw / 2 + shake, my + mh / 2, 30, fill=(110, 90, 170, 255))
    c.text((mx + shake, my - mh / 2 + 50), E("CVT", "현재형 변환기"), 36, col=(255, 240, 200, 255), f=UIB)
    for k, gx in enumerate((-70, 70)):
        r = 50 if VERT else 70
        ang = t * (4 if run else .5) * (1 if k == 0 else -1)
        gcx, gcy = mx + gx + shake, my + 30
        c.ell(gcx, gcy, r, fill=(255, 205, 90, 255))
        for q in range(8):
            a = ang + q * math.pi / 4
            c.d.line([c.P(gcx + (r - 6) * math.cos(a), gcy + (r - 6) * math.sin(a)), c.P(gcx + (r + 14) * math.cos(a), gcy + (r + 14) * math.sin(a))], fill=(255, 205, 90, 255), width=12 * SS)
        c.ell(gcx, gcy, 16, fill=(110, 90, 170, 255))
    cw = 600 if VERT else 560
    # input card
    if t < 1.6:
        if VERT:
            iy = BH * .08 + (my - BH * .08) * ease((t - .2) / 1.2)
            ix = mx
        else:
            ix = BW * .02 + cw / 2 + (mx - BW * .02 - cw / 2) * ease((t - .2) / 1.2); iy = my
        a = 1 - ease((t - 1.2) / .3)
        c.rrect(ix - cw / 2, iy - 50, ix + cw / 2, iy + 50, 16, fill=(235, 230, 222, int(255 * a)))
        c.text((ix, iy), A, c.fit(A, 44, cw - 40, GAE), col=(120, 110, 100, int(255 * a)), f=GAE)
    if t > 3.2:
        g = ease((t - 3.2) / .8)
        if VERT:
            ox, oy = mx, my + (BH * .92 - my) * g
        else:
            ox, oy = mx + (BW * .98 - cw / 2 - mx) * g, my
        cw2 = cw + 40
        c.rrect(ox - cw2 / 2, oy - 54, ox + cw2 / 2, oy + 54, 16, fill=NOTEY)
        c.text((ox, oy), B, c.fit(B, 46 if VERT else 40, cw2 - 40, GAE), col=INK, f=GAE)
        if g >= 1:
            for q in range(6):
                a = t * 2 + q
                c.text((ox + (cw2 / 2 + 20) * math.cos(a) * .9, oy + 80 * math.sin(a)), "✦", 26, col=GOLD, f=UI, alpha=.8)


def m_choice(c, t):
    """game-style choice: A / B options, cursor alternates, then both glow 'OK'"""
    opts = L("CHO", "보이게 두기|숨겨 두기")
    subs = L("CHS", "현관 선반, 신발장 위|신발장 안, 화분 흙 속")
    c.rrect(20, 20, BW - 20, BH - 20, 22, fill=(20, 18, 40, 235), outline=(150, 130, 255, 255), w=4)
    c.text((BW / 2, BH * .13), E("CHT", "어디에 둘까?"), 64, col=(255, 240, 200, 255), f=GAE, alpha=ease(t / .4))
    sel = 0 if (t % 2.4) < 1.2 else 1
    done = t > float(E("CHD", 4.8))
    for k, (o, sb) in enumerate(zip(opts, subs)):
        y = BH * (.42 + k * .28)
        g = ease((t - .4 - k * .3) / .4)
        on = done or sel == k
        bw_ = BW * .78
        c.rrect(BW / 2 - bw_ / 2, y - 70, BW / 2 + bw_ / 2, y + 70, 20, fill=(90, 70, 190, int(255 * g)) if on else (50, 46, 80, int(255 * g)), outline=(255, 230, 140, int(255 * g)) if on else None, w=4)
        c.text((BW / 2 - bw_ / 2 + 70, y), "AB"[k], 60, col=(255, 230, 140, 255), f=UIB, alpha=g)
        c.text((BW / 2 - bw_ / 2 + 150, y - 18), o, 50, col=(255, 255, 255, 255), f=GAE, anchor="lm", alpha=g)
        c.text((BW / 2 - bw_ / 2 + 150, y + 34), sb, 30, col=(200, 195, 230, 255), f=UI, anchor="lm", alpha=g)
        if on and not done:
            c.d.polygon([c.P(BW / 2 - bw_ / 2 - 40, y - 20), c.P(BW / 2 - bw_ / 2 - 10, y), c.P(BW / 2 - bw_ / 2 - 40, y + 20)], fill=(255, 230, 140, 255))
    if done:
        c.text((BW / 2, BH * .92), E("CHE", "어느 쪽이든 OK"), 50, col=(140, 230, 160, 255), f=GAE, alpha=ease((t - float(E("CHD", 4.8))) / .4))


def m_calendar(c, t):
    """tear-off calendar flipping 12 months, then 'make a new one'"""
    cx, cy = BW / 2, BH * .52
    pw, ph = (440, 460) if VERT else (460, 500)
    m = min(12, 1 + int(max(0, t - .6) / .28))
    c.rrect(cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2, 20, fill=(250, 248, 242, 255))
    c.rrect(cx - pw / 2, cy - ph / 2, cx + pw / 2, cy - ph / 2 + 110, 20, fill=(214, 92, 70, 255))
    c.d.rectangle([*c.P(cx - pw / 2, cy - ph / 2 + 80), *c.P(cx + pw / 2, cy - ph / 2 + 110)], fill=(214, 92, 70, 255))
    c.text((cx, cy - ph / 2 + 58), E("CAT", "만든 날부터"), 40, col=(255, 255, 255, 255), f=UIB)
    c.text((cx, cy + 40), f"{m}달", 150, col=INK, f=UIB)
    # flying torn page
    ph_ = (max(0, t - .6) % .28) / .28
    if m < 12 and t > .6:
        c.rrect(cx - pw / 2 + 200 * ph_, cy - ph / 2 + 110 - 120 * ph_, cx + pw / 2 + 200 * ph_, cy + ph / 2 - 120 * ph_, 20, fill=(250, 248, 242, int(200 * (1 - ph_))))
    if m >= 12:
        g = pop((t - (.6 + 11 * .28) - .3) / .4)
        if g > 0:
            c.rrect(cx - 300 * g, cy + ph / 2 + 30, cx + 300 * g, cy + ph / 2 + 130, 20, fill=GOLD)
            c.text((cx, cy + ph / 2 + 80), E("CAE", "병 비우고 새로 만들기"), 44 * g, col=INK, f=GAE)


def m_words(c, t):
    """word cloud of things to invite home, floating up"""
    words = L("WD", "웃음|편안한 잠|좋은 소식|넉넉함|평안|건강|사랑|설렘|여유")
    cols = [GOLD, (250, 170, 160, 255), (160, 210, 250, 255), (180, 230, 170, 255), LIGHT, (230, 190, 250, 255)]
    rnd = random.Random(7)
    for k, wd in enumerate(words):
        t0 = .3 + k * .45
        g = ease((t - t0) / .6)
        if g <= 0:
            continue
        slots = [(.25, .34), (.72, .32), (.50, .48), (.20, .60), (.80, .58), (.38, .74), (.66, .74), (.20, .88), (.80, .88)]
        sx_, sy_ = slots[k % len(slots)]
        x = BW * sx_ + rnd.uniform(-20, 20)
        y0 = BH * sy_
        sz = rnd.uniform(48, 86)
        y = y0 - 6 * (t - t0) + 8 * math.sin(t * 1.3 + k)
        c.text((x, y), wd, sz, col=cols[k % len(cols)], f=GAE, alpha=g)
    c.text((BW / 2, BH * .06), E("WT", "우리 집에 들이고 싶은 것"), 56, col=LIGHT, f=GAE, alpha=ease(t / .4))


def m_prison(c, t):
    """curse trapped inside the bottle among pins; lid clicks shut with a padlock"""
    cx, cy = BW / 2, BH * .68
    bw_, bh_ = (380, 420) if VERT else (420, 440)
    x0, y0 = cx - bw_ / 2, cy - bh_ / 2
    c.rrect(x0, y0, x0 + bw_, y0 + bh_, 60, fill=(200, 225, 235, 60), outline=(225, 240, 250, 255), w=6)
    rnd = random.Random(4)
    pins = []
    for k in range(14):
        px = rnd.uniform(x0 + 50, x0 + bw_ - 50); py = rnd.uniform(y0 + 120, y0 + bh_ - 40)
        ang = rnd.uniform(-1.2, 1.2)
        pins.append((px, py, ang))
        L_ = 70
        c.d.line([c.P(px, py), c.P(px + L_ * math.sin(ang), py - L_ * math.cos(ang))], fill=(170, 170, 180, 255), width=4 * SS)
        c.ell(px + L_ * math.sin(ang), py - L_ * math.cos(ang), 6, fill=(200, 80, 80, 255))
    # curse blob bouncing inside
    ent = ease(t / 1.0)
    bx = cx + (bw_ * .32) * math.sin(t * 2.3) * ent
    by = (y0 - 200) * (1 - ent) + (cy + (bh_ * .25) * math.sin(t * 3.1)) * ent
    r = 34
    c.ell(bx, by, r, fill=PURP)
    c.ell(bx - 10, by - 6, 6, fill=(255, 255, 255, 255)); c.ell(bx + 10, by - 6, 6, fill=(255, 255, 255, 255))
    if t > 1.6 and int(t * 3) % 2 == 0:
        c.text((bx + 60, by - 50), "콕!", 40, col=(255, 210, 120, 255), f=GAE)
    # lid closes
    lf = ease((t - 1.2) / .4)
    ly = y0 - 80 - 120 * (1 - lf)
    c.rrect(cx - bw_ * .3, ly, cx + bw_ * .3, ly + 76, 16, fill=(170, 125, 80, 255))
    if lf >= 1:
        g = pop((t - 1.7) / .3)
        c.rrect(cx - 30 * g, ly - 50 * g, cx + 30 * g, ly + 10 * g, 8, fill=GOLD)
        c.d.arc([*c.P(cx - 20 * g, ly - 86 * g), *c.P(cx + 20 * g, ly - 34 * g)], 180, 360, fill=GOLD, width=int(8 * g * SS))
    c.text((BW / 2, BH * .05), E("PRT", "들어가면 못 나와요"), 58, col=GOLD, f=GAE, alpha=ease((t - .3) / .4))


MODES = {"prison": m_prison, "museum": m_museum, "trap": m_trap, "blueprint": m_blueprint, "battery": m_battery, "map": m_map, "cards": m_cards,
         "receipt": m_receipt, "jar": m_jar, "jarsum": m_jarsum, "swap": m_swap, "note": m_note, "convert": m_convert,
         "choice": m_choice, "calendar": m_calendar, "words": m_words}

def frame(t):
    c = Cv()
    MODES[MODE](c, t * float(E("SPEED", 1)))
    out = BG.copy()
    out.alpha_composite(c.im.resize((W, H), Image.LANCZOS))
    return out.convert("RGB")


if OUT.endswith(".png"):
    ims = [frame(x) for x in (STILL or [SEC - .2])]
    if len(ims) == 1:
        ims[0].save(OUT)
    else:
        sw = ims[0].width // 2
        sh = ims[0].height // 2
        sheet = Image.new("RGB", (sw * len(ims), sh))
        for k, im in enumerate(ims):
            sheet.paste(im.resize((sw, sh)), (k * sw, 0))
        sheet.save(OUT)
else:
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
    for i in range(N):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
print("ok", OUT)
