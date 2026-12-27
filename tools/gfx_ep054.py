"""EP054 explainer graphics (dream pouch). usage: gfx_ep054.py MODE out.(mp4|png) [seconds] [W H] [still_t]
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




# ---------------- EP054 modes (dream pouch) ----------------
NAVY = (44, 52, 96, 255)
MOON = (252, 238, 186, 255)
LAV = (196, 168, 236, 255)
MINT = (140, 214, 170, 255)
SKY = (150, 196, 240, 255)
LINEN = (236, 222, 196, 255)
LEAF = (118, 156, 92, 255)
WHITE = (250, 250, 246, 255)
DIM = (120, 116, 128, 255)


def A(col, a):
    return col[:3] + (int(col[3] * max(0, min(1, a))),)


def T(key, default):
    return [float(x) for x in E(key, default).split(",")]


def title(c, t, key, default=""):
    s = E(key, default)
    if s:
        c.text((BW / 2, BH * .04), s, 58, col=GOLD, f=GAE, alpha=ease(t / .4))


# ---- small icons (centered at x,y; s = scale) ----
def ic_pouch(c, x, y, s, a=1.0, col=LINEN):
    cc = A(col, a)
    c.d.rounded_rectangle([*c.P(x - 70 * s, y - 40 * s), *c.P(x + 70 * s, y + 90 * s)], int(40 * s * SS), fill=cc)
    c.d.polygon([c.P(x - 50 * s, y - 40 * s), c.P(x + 50 * s, y - 40 * s), c.P(x + 34 * s, y - 72 * s), c.P(x - 34 * s, y - 72 * s)], fill=cc)
    c.d.line([c.P(x - 46 * s, y - 44 * s), c.P(x + 46 * s, y - 44 * s)], fill=A((170, 130, 90, 255), a), width=int(7 * s * SS))
    c.d.arc([*c.P(x - 2 * s, y - 70 * s), *c.P(x + 40 * s, y - 34 * s)], 180, 20, fill=A((170, 130, 90, 255), a), width=int(5 * s * SS))
    c.d.arc([*c.P(x - 40 * s, y - 70 * s), *c.P(x + 2 * s, y - 34 * s)], 160, 360, fill=A((170, 130, 90, 255), a), width=int(5 * s * SS))


def ic_leaf(c, x, y, s, a=1.0, ang=0.0, col=LEAF):
    pts = []
    for k in range(21):
        u = k / 20
        w = math.sin(u * math.pi) * 22 * s * (1 + .12 * math.sin(u * 30))
        pts.append((u * 90 * s, -w))
    for k in range(20, -1, -1):
        u = k / 20
        w = math.sin(u * math.pi) * 22 * s * (1 + .12 * math.sin(u * 30 + 1))
        pts.append((u * 90 * s, w))
    ca, sa = math.cos(ang), math.sin(ang)
    P = [c.P(x + px * ca - py * sa - 45 * s * ca, y + px * sa + py * ca - 45 * s * sa) for px, py in pts]
    c.d.polygon(P, fill=A(col, a))
    c.d.line([c.P(x - 45 * s * ca, y - 45 * s * sa), c.P(x + 45 * s * ca, y + 45 * s * sa)], fill=A((80, 110, 60, 255), a), width=int(3 * s * SS))


def ic_bundle(c, x, y, s, a=1.0):
    for k, ang in enumerate((-1.9, -1.55, -1.25, -2.2, -1.05)):
        ic_leaf(c, x + (k - 2) * 8 * s, y - 20 * s, s * .9, a, ang)
    c.d.line([c.P(x, y + 30 * s), c.P(x, y + 80 * s)], fill=A((90, 120, 60, 255), a), width=int(8 * s * SS))


def ic_note(c, x, y, s, a=1.0, col=NOTEY, q=True):
    c.d.rectangle([*c.P(x - 60 * s, y - 60 * s), *c.P(x + 60 * s, y + 60 * s)], fill=A(col, a))
    if q:
        c.text((x, y), "?", 70 * s, col=A(INK, a), f=GAE)


def ic_book(c, x, y, s, a=1.0, col=(120, 150, 210, 255)):
    c.d.rounded_rectangle([*c.P(x - 62 * s, y - 80 * s), *c.P(x + 62 * s, y + 80 * s)], int(10 * s * SS), fill=A(col, a))
    c.d.rectangle([*c.P(x - 40 * s, y - 60 * s), *c.P(x + 48 * s, y + 60 * s)], fill=A(PAPER, a))
    for k in range(5):
        yy = y - 40 * s + k * 22 * s
        c.d.line([c.P(x - 30 * s, yy), c.P(x + 38 * s, yy)], fill=A((190, 180, 165, 255), a), width=int(3 * s * SS))
    for k in range(6):
        c.d.ellipse([*c.P(x - 70 * s, y - 70 * s + k * 26 * s), *c.P(x - 54 * s, y - 56 * s + k * 26 * s)], fill=A((90, 90, 100, 255), a))


def ic_phone(c, x, y, s, a=1.0, col=(70, 74, 86, 255)):
    c.d.rounded_rectangle([*c.P(x - 46 * s, y - 84 * s), *c.P(x + 46 * s, y + 84 * s)], int(16 * s * SS), fill=A(col, a))
    c.d.rounded_rectangle([*c.P(x - 38 * s, y - 70 * s), *c.P(x + 38 * s, y + 66 * s)], int(8 * s * SS), fill=A((130, 150, 190, 255), a))


def ic_bulb(c, x, y, s, a=1.0, on=1.0):
    if on > 0:
        glow(c, x, y - 10 * s, 120 * s, GOLD, on * a)
    col = (255, 232, 140, 255) if on > .5 else (220, 220, 210, 255)
    c.ell(x, y - 20 * s, 52 * s, fill=A(col, a))
    c.d.rectangle([*c.P(x - 24 * s, y + 24 * s), *c.P(x + 24 * s, y + 58 * s)], fill=A((170, 170, 175, 255), a))
    for k in range(3):
        c.d.line([c.P(x - 24 * s, y + 32 * s + k * 9 * s), c.P(x + 24 * s, y + 32 * s + k * 9 * s)], fill=A((120, 120, 128, 255), a), width=int(3 * s * SS))


def ic_moon(c, x, y, r, a=1.0, bg=(30, 34, 70, 255)):
    glow(c, x, y, r * 2.2, MOON, .5 * a)
    c.ell(x, y, r, fill=A(MOON, a))
    c.ell(x + r * .45, y - r * .25, r * .86, fill=A(bg, a))


def ic_sun(c, x, y, r, a=1.0):
    glow(c, x, y, r * 2.4, (255, 200, 110, 255), .6 * a)
    c.ell(x, y, r, fill=A((255, 196, 96, 255), a))
    for k in range(10):
        an = k * math.pi / 5
        c.d.line([c.P(x + r * 1.25 * math.cos(an), y + r * 1.25 * math.sin(an)), c.P(x + r * 1.6 * math.cos(an), y + r * 1.6 * math.sin(an))],
                 fill=A((255, 196, 96, 255), a), width=int(6 * SS))


def ic_pillow(c, x, y, s, a=1.0):
    c.d.rounded_rectangle([*c.P(x - 90 * s, y - 50 * s), *c.P(x + 90 * s, y + 50 * s)], int(40 * s * SS), fill=A(WHITE, a))
    c.d.line([c.P(x - 60 * s, y), c.P(x + 60 * s, y)], fill=A((210, 210, 220, 255), a), width=int(3 * s * SS))


def guard(c, x, y, s, sleep=0.0, a=1.0, alarm=0.0):
    """round friendly gatekeeper: body, head, hat; sleep 0..1 closes eyes and tilts"""
    tilt = 10 * sleep * s
    c.rrect(x - 70 * s, y - 20 * s, x + 70 * s, y + 170 * s, 50 * s, fill=A((90, 110, 170, 255), a))
    c.d.rectangle([*c.P(x - 70 * s, y + 70 * s), *c.P(x + 70 * s, y + 86 * s)], fill=A((240, 200, 90, 255), a))
    hx, hy = x + tilt, y - 70 * s + tilt * .5
    c.ell(hx, hy, 58 * s, fill=A((246, 214, 182, 255), a))
    c.d.rectangle([*c.P(hx - 60 * s, hy - 70 * s), *c.P(hx + 60 * s, hy - 40 * s)], fill=A((70, 86, 140, 255), a))
    c.d.rectangle([*c.P(hx - 40 * s, hy - 104 * s), *c.P(hx + 40 * s, hy - 66 * s)], fill=A((70, 86, 140, 255), a))
    c.ell(hx, hy - 86 * s, 10 * s, fill=A(GOLD, a))
    for ex in (-22, 22):
        if sleep > .5:
            c.d.arc([*c.P(hx + ex * s - 12 * s, hy - 6 * s), *c.P(hx + ex * s + 12 * s, hy + 10 * s)], 0, 180, fill=A(INK, a), width=int(4 * s * SS))
        else:
            r = 7 * s * (1 + alarm * .8)
            c.ell(hx + ex * s, hy, r, fill=A(INK, a))
    if sleep > .5:
        c.d.ellipse([*c.P(hx - 8 * s, hy + 22 * s), *c.P(hx + 8 * s, hy + 34 * s)], fill=A((180, 90, 80, 255), a))
    else:
        c.d.line([c.P(hx - 16 * s, hy + 26 * s), c.P(hx + 16 * s, hy + 26 * s)], fill=A(INK, a), width=int(4 * s * SS))
    if alarm > 0:
        c.text((hx + 80 * s, hy - 80 * s), "!", 90 * s * pop(alarm), col=A(RED, alarm), f=GAE)


def door(c, x, y, w, h, op=0.0, a=1.0):
    """door frame at x (left edge) .. x+w; op 0 closed .. 1 open (swing inward, shown narrowing)"""
    c.d.rectangle([*c.P(x - 14, y - 14), *c.P(x + w + 14, y + h)], fill=A((86, 62, 44, 255), a))
    c.d.rectangle([*c.P(x, y), *c.P(x + w, y + h)], fill=A((250, 226, 160, 255), a * (.25 + .75 * op)))
    if op > 0:
        glow(c, x + w / 2, y + h / 2, w * .9, (255, 220, 140, 255), op * .7 * a)
    dw = w * (1 - .82 * op)
    c.d.polygon([c.P(x, y), c.P(x + dw, y + 18 * op), c.P(x + dw, y + h - 18 * op), c.P(x, y + h)], fill=A((150, 104, 70, 255), a))
    c.ell(x + dw - 22, y + h * .55, 9, fill=A(GOLD, a))


def bubble(c, x, y, txt, size, col=WHITE, a=1.0, tcol=INK):
    tw = c.tw(txt, size, GAE)
    w, h = tw + 60, size * K * 1.6
    c.rrect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, h / 2, fill=A(col, a))
    c.d.polygon([c.P(x - 20, y + h / 2 - 4), c.P(x + 6, y + h / 2 - 4), c.P(x - 26, y + h / 2 + 22)], fill=A(col, a))
    c.text((x, y), txt, size, col=A(tcol, a), f=GAE)


def stamp(c, x, y, txt, size, t, col=RED, rot=-8, a=1.0):
    if t <= 0 or a <= 0:
        return
    col = A(col, a)
    s = 1 + 1.4 * (1 - pop(t)) if t < 1 else 1
    lay = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ft = font(UIB, size * K * s * SS)
    bb = d.textbbox((0, 0), txt, font=ft)
    px, py = c.P(x, y)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad = 18 * SS
    d.rounded_rectangle([px - tw / 2 - pad, py - th / 2 - pad, px + tw / 2 + pad, py + th / 2 + pad], 14 * SS, outline=A(col, min(1, t * 2)), width=7 * SS)
    d.text((px, py), txt, font=ft, fill=A(col, min(1, t * 2)), anchor="mm")
    lay = lay.rotate(rot, center=(px, py), resample=Image.BICUBIC)
    c.im = Image.alpha_composite(c.im, lay)
    c.d = ImageDraw.Draw(c.im)


# ---------------- modes ----------------
def m_drop(c, t):
    """prep items drop onto a table. env DRL labels, DRK kinds (pouch,leaf,note,book), DRT start,gap"""
    labs = L("DRL", "천 주머니|말린 쑥|쪽지 한 장|수첩 하나")
    kinds = L("DRK", "pouch|leaf|note|book")
    t0, gap = T("DRT", ".3,.7")
    n = len(labs)
    title(c, t, "DRTT", "준비물")
    ty = BH * (.86 if VERT else .80)
    c.d.rectangle([*c.P(-20, ty), *c.P(BW + 20, ty + 16)], fill=(120, 86, 58, 255))
    cols = 2 if VERT and n > 3 else n
    for k in range(n):
        tk = t - (T("DRX", "0")[k] if E("DRX") else t0 + k * gap)
        if tk <= 0:
            continue
        r_, q = divmod(k, cols)
        x = BW * (q + .5) / cols
        rows = (n + cols - 1) // cols
        yb = ty - 130 - (rows - 1 - r_) * (BH * .44)
        y = yb - (1 - ease(tk / .5)) * 500
        sq = 1 + .25 * max(0, 1 - abs(tk - .5) * 6)
        s = (1.3 if VERT else 1.3) / sq ** .5
        {"pouch": ic_pouch, "leaf": ic_bundle, "note": ic_note, "book": ic_book, "phone": ic_phone}[kinds[k]](c, x, y - 40, s)
        c.text((x, yb + 95), labs[k], 52, col=WHITE, f=GAE, alpha=ease((tk - .4) / .3))


def m_pouch(c, t):
    """pouch cross-section filling with mugwort, lavender pinch, open-top arrow. env POT note, POL lav (1/0)"""
    title(c, t, "POTT", "꿈 주머니 만들기")
    cx, cy = BW / 2, BH * .58
    pw, ph = (420, 440) if VERT else (460, 520)
    x0, y0, x1, y1 = cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2
    fill = ease((t - .6) / 2.6)
    # contents
    rnd = random.Random(4)
    top = y1 - 30 - fill * (ph * .62)
    for k in range(int(140 * fill)):
        px = rnd.uniform(x0 + 40, x1 - 40)
        py = rnd.uniform(top, y1 - 40)
        ic_leaf(c, px, py, .34, 1, rnd.uniform(0, 6.3), col=(rnd.randint(100, 135), rnd.randint(140, 170), rnd.randint(80, 100), 255))
    if E("POL", "1") == "1":
        la = ease((t - 3.4) / .6)
        for k in range(26):
            px = cx + rnd.uniform(-pw * .3, pw * .3)
            c.ell(px, top + rnd.uniform(0, 50) - 20 * (1 - la), 8, fill=A(LAV, la))
    # falling leaves
    for k in range(10):
        tk = (t * 1.2 + k * .37) % 1.6
        if .6 < t < 3.3:
            ic_leaf(c, cx + (k - 5) * 22, y0 - 160 + tk * 260, .4, 1 - tk / 1.6, k + t * 2)
    # pouch outline (cross-section)
    c.line([(x0, y0 + 30), (x0 - 10, y1 - 60), (x0 + 40, y1), (x1 - 40, y1), (x1 + 10, y1 - 60), (x1, y0 + 30)], col=LINEN, w=10, seed=3)
    c.line([(x0 - 20, y0 + 20), (x0 + 40, y0 + 40)], col=(170, 130, 90, 255), w=8, seed=1)
    c.line([(x1 + 20, y0 + 20), (x1 - 40, y0 + 40)], col=(170, 130, 90, 255), w=8, seed=2)
    na = ease((t - 4.0) / .5)
    if na > 0:
        nt = E("POT", "입구는 열어 두기")
        ax = x1 + (90 if VERT else 140)
        c.line([(ax, y0 - 60), (x1 - 10, y0 + 10)], frac=na, col=GOLD, w=7, seed=8)
        c.text((min(BW - 170, ax + 10), y0 - 100), nt, 50, col=GOLD, f=GAE, alpha=na)


def m_qflip(c, t):
    """question card flips red 'why' -> green 'how'. env QA, QB (| pairs), QT0, QG"""
    qa, qb = L("QA", "왜 나는 안 될까?"), L("QB", "어떻게 하면 될까?")
    t0, gap = float(E("QT0", "1.2")), float(E("QG", "3.0"))
    n = len(qa)
    cw = 820 if VERT else 1300
    ch = (170 if n == 2 else 120) if n > 1 else 220
    for k in range(n):
        cy = BH * (.5 if n == 1 else ((.30 + .42 * k) if n == 2 else (.13 + .27 * k)))
        app = ease((t - (T("QAX", "0")[k] if E("QAX") else .2 + (k * gap if n > 1 else 0))) / .4)
        if app <= 0:
            continue
        ft = t - (T("QTX", "0")[k] if E("QTX") else t0 + k * gap)
        ph = min(1, max(0, ft / .7))
        sx = abs(math.cos(ph * math.pi))
        front = ph < .5
        col = (200, 80, 70, 255) if front else (70, 160, 110, 255)
        w = cw * max(.02, sx)
        fast_shadow(c, BW / 2 - w / 2, cy - ch / 2, BW / 2 + w / 2, cy + ch / 2, r=24, a=90)
        c.rrect(BW / 2 - w / 2, cy - ch / 2, BW / 2 + w / 2, cy + ch / 2, 24, fill=A(col, app))
        if sx > .3:
            txt = qa[k] if front else qb[k]
            sz = c.fit(txt, 60, cw - 80, GAE)
            lay = c.layer()
            lay.text((BW / 2, cy), txt, sz, col=WHITE, f=GAE)
            if sx < .99:
                im = lay.im
                bx0, bx1 = c.P(BW / 2 - cw / 2, 0)[0], c.P(BW / 2 + cw / 2, 0)[0]
                crop = im.crop((int(bx0), 0, int(bx1), im.height)).resize((max(2, int((bx1 - bx0) * sx)), im.height))
                im2 = Image.new("RGBA", im.size, (0, 0, 0, 0))
                im2.paste(crop, (int((bx0 + bx1) / 2 - crop.width / 2), 0))
                lay.im = im2
            c.paste(lay, alpha=app)
        if not front and ph >= 1:
            c.text((BW / 2 + cw / 2 - 40, cy - ch / 2 - 30), "✓", 60, col=MINT, f=UIB, alpha=ease((ft - .7) / .3))
    title(c, t, "QTT", "")


def m_fold(c, t):
    """question note folds twice, drops into the pouch, string ties. env FDT text"""
    txt = E("FDT", "어떻게 하면 될까?")
    cx = BW / 2
    py = BH * (.78 if VERT else .76)
    ic_pouch(c, cx, py, 1.8 if VERT else 1.7)
    f1, f2 = ease((t - 1.0) / .6), ease((t - 1.9) / .6)
    drop = ease((t - 2.8) / .7)
    w = 520 * (1 - .5 * f2)
    h = 360 * (1 - .5 * f1)
    s = 1 - .55 * drop
    ny = BH * .34 + drop * (py - 70 - BH * .34)
    a = 1 - ease((t - 3.4) / .2)
    if a > 0:
        w2, h2 = w * s, h * s
        c.rrect(cx - w2 / 2, ny - h2 / 2, cx + w2 / 2, ny + h2 / 2, 6, fill=A(NOTEY, a))
        if f1 < .05:
            c.text((cx, ny), txt, c.fit(txt, 56, 460, GAE), col=A(INK, a), f=GAE)
        else:
            c.d.line([c.P(cx - w2 / 2 + 10, ny), c.P(cx + w2 / 2 - 10, ny)], fill=A((210, 180, 110, 255), a), width=3 * SS)
            if f2 > .05:
                c.d.line([c.P(cx, ny - h2 / 2 + 8), c.P(cx, ny + h2 / 2 - 8)], fill=A((210, 180, 110, 255), a), width=3 * SS)
    tie = ease((t - 3.6) / .8)
    if tie > 0:
        s2 = 1.8 if VERT else 1.7
        c.line(circ(cx - 38 * s2, py - 64 * s2, 22 * s2, 3, 1.0), tie, col=(170, 120, 80, 255), w=7, raw=True)
        c.line(circ(cx + 38 * s2, py - 64 * s2, 22 * s2, 4, 1.0), tie, col=(170, 120, 80, 255), w=7, raw=True)
        c.text((cx, BH * .08), E("FDTT", "꼭 묶기"), 54, col=GOLD, f=GAE, alpha=tie)


def m_breath(c, t):
    """breathe three times: circle grows and shrinks, dots count. env BRP period, BRT0 start, BRL label"""
    per, t0 = float(E("BRP", "3.2")), float(E("BRT0", ".6"))
    cx, cy = BW / 2, BH * .52
    u = max(0, t - t0)
    k = min(3, int(u / per))
    ph = (u % per) / per if k < 3 else 1
    grow = math.sin(ph * math.pi) if k < 3 else 0
    r = (150 if VERT else 190) * (1 + .55 * grow)
    glow(c, cx, cy, r * 1.3, SKY, .35 + .3 * grow)
    c.ell(cx, cy, r, fill=(120, 170, 230, 120))
    c.ell(cx, cy, r * .72, fill=(170, 205, 245, 160))
    lab = "들이쉬고" if (k < 3 and ph < .5) else ("내쉬며" if k < 3 else E("BRE", "내려놓기"))
    c.text((cx, cy), lab, 64, col=WHITE, f=GAE)
    for q in range(3):
        on = q < k or (q == k and ph > .5)
        c.ell(cx - 80 + q * 80, cy + (330 if VERT else 360), 22, fill=GOLD if on else (90, 90, 100, 255))
        c.text((cx - 80 + q * 80, cy + (330 if VERT else 360)), str(q + 1), 28, col=INK if on else (170, 170, 180, 255), f=UIB)
    title(c, t, "BRL", "질문을 세 번, 숨과 함께")


def m_order(c, t):
    """morning order: 1 notebook first, 2 phone later (greyed). env ORT title"""
    title(c, t, "ORT", "아침엔 이 순서")
    if VERT:
        p1, p2 = (BW / 2, BH * .29), (BW / 2, BH * .71)
    else:
        p1, p2 = (BW * .3, BH * .55), (BW * .7, BH * .55)
    a1, a2 = ease((t - .4) / .4), ease((t - 1.6) / .4)
    s = 1.25 if VERT else 1.7
    if a1 > 0:
        c.ell(p1[0] - 170 * s, p1[1] - 60 * s, 34 * s, fill=A(GOLD, a1))
        c.text((p1[0] - 170 * s, p1[1] - 60 * s), "1", 40 * s, col=INK, f=UIB, alpha=a1)
        glow(c, p1[0], p1[1], 160 * s, GOLD, .4 * a1)
        ic_book(c, p1[0], p1[1], s * pop(min(1, (t - .4) / .4)), a1)
        c.text((p1[0], p1[1] + 115 * s), "수첩 먼저", 54, col=WHITE, f=GAE, alpha=a1)
    if a2 > 0:
        c.ell(p2[0] - 170 * s, p2[1] - 60 * s, 34 * s, fill=A((150, 150, 160, 255), a2))
        c.text((p2[0] - 170 * s, p2[1] - 60 * s), "2", 40 * s, col=INK, f=UIB, alpha=a2)
        ic_phone(c, p2[0], p2[1], s * .9, a2 * .55)
        c.text((p2[0], p2[1] + 115 * s), "휴대폰은 그다음", 54, col=DIM, f=GAE, alpha=a2)
        stamp(c, p2[0], p2[1], E("ORS", "나중에"), 40, (t - 2.3) / .4, col=RED)


def m_stairs(c, t):
    """3-zone sleep bar: awake / half-dream / deep sleep; pointer slides to the middle"""
    labs = L("STL", "깨어 있음|반쯤 꿈|깊은 잠")
    cols = [(250, 214, 120, 255), (170, 140, 220, 255), (60, 70, 140, 255)]
    title(c, t, "STT", "잠이 드는 길")
    y = BH * .55
    bw = BW - 60
    seg = bw / 3
    x0 = 30
    for k in range(3):
        a = ease((t - .2 - k * .35) / .4)
        c.rrect(x0 + k * seg + 6, y - 70, x0 + (k + 1) * seg - 6, y + 70, 26, fill=A(cols[k], a))
        c.text((x0 + (k + .5) * seg, y), labs[k], c.fit(labs[k], 46, seg - 30, GAE), col=WHITE if k else INK, f=GAE, alpha=a)
    mv = ease((t - 1.8) / 1.2)
    px = x0 + seg * .5 + seg * mv
    if t > 1.5:
        c.d.polygon([c.P(px - 28, y - 150), c.P(px + 28, y - 150), c.P(px, y - 92)], fill=GOLD)
    if mv >= 1:
        g = .5 + .3 * math.sin(t * 4)
        glow(c, x0 + seg * 1.5, y, 230, LAV, g)
        c.text((x0 + seg * 1.5, y + 150), E("STH", "바로 여기!"), 62, col=GOLD, f=GAE, alpha=ease((t - 3.0) / .4))
        for q in range(3):
            zz = (t * .6 + q * .33) % 1
            c.text((x0 + seg * 1.5 + 120 + zz * 40, y - 120 - zz * 110), "z", 40 + q * 8, col=WHITE, f=GAE, alpha=1 - zz)


def m_guard(c, t):
    """gatekeeper stamps incoming idea bubbles 'no'. env GDL ideas, GDS stamp"""
    ideas = L("GDL", "새로운 생각|엉뚱한 아이디어|진짜 답")
    st = E("GDS", "말이 안 돼")
    title(c, t, "GDT", "머릿속 문지기")
    dx = BW * (.68 if VERT else .72)
    dw, dh = (220, 420) if VERT else (240, 520)
    base = BH * (.92 if VERT else .84)
    dy = base - dh
    door(c, dx, dy, dw, dh, 0)
    gx = dx - (110 if VERT else 150)
    guard(c, gx, base - 195, 1.0 if VERT else 1.15)
    for k, idea in enumerate(ideas):
        tk = t - .5 - k * 1.5
        if tk < 0:
            continue
        go = ease(tk / .8)
        bx = -120 + (gx - 330 - (-120)) * go
        by = BH * (.16 + .13 * k)
        fall = ease((tk - 1.4) / .6)
        bubble(c, bx + 100, by + fall * 400, idea, 38 if VERT else 50, a=1 - fall)
        if tk > .8:
            stamp(c, bx + 100, by + fall * 400, st, 30, (tk - .8) / .35, rot=-10 + 6 * k, a=1 - fall)


def m_doze(c, t):
    """gatekeeper dozes, door opens, glowing fragments drift out and link up. env DZL labels, DZA final"""
    labs = L("DZL", "기억|느낌|장면|생각")
    title(c, t, "DZT", "문지기가 조는 순간")
    dx = BW * (.68 if VERT else .72)
    dw, dh = (220, 420) if VERT else (240, 520)
    base = BH * (.92 if VERT else .84)
    dy = base - dh
    op = ease((t - 1.6) / 1.0)
    door(c, dx, dy, dw, dh, op)
    gx = dx - (110 if VERT else 150)
    guard(c, gx, base - 195, 1.0 if VERT else 1.15, sleep=ease((t - .3) / .8))
    for q in range(3):
        zz = (t * .5 + q * .33) % 1
        if t > .8:
            c.text((gx + 60 + zz * 60, base - 320 - zz * 160), "Z", 44 + q * 10, col=WHITE, f=GAE, alpha=(1 - zz) * .9)
    pts = []
    rnd = random.Random(9)
    for k, lb in enumerate(labs):
        tk = t - 2.2 - k * .5
        if tk < 0:
            continue
        go = ease(tk / 1.4)
        tx = BW * (.12 + .22 * k) if not VERT else BW * (.14 + .2 * k)
        ty = BH * (.22 + .18 * (k % 2))
        x = dx + dw / 2 + (tx - dx - dw / 2) * go
        y = dy + dh / 2 + (ty - dy - dh / 2) * go
        pts.append((x, y))
        glow(c, x, y, 70, LAV, .7)
        c.ell(x, y, 16, fill=WHITE)
        c.text((x, y + 50), lb, 38, col=WHITE, f=GAE, alpha=go)
    lk = ease((t - 2.2 - len(labs) * .5 - .6) / 1.0)
    for k in range(len(pts) - 1):
        f = min(1, max(0, lk * (len(pts) - 1) - k))
        if f > 0:
            (x0, y0), (x1, y1) = pts[k], pts[k + 1]
            c.d.line([c.P(x0, y0), c.P(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f)], fill=(220, 200, 255, 220), width=4 * SS)
    if lk >= 1 and E("DZA", "아!"):
        c.text((BW * .42, BH * .06 + 70), E("DZA", "아!"), 80, col=GOLD, f=GAE, alpha=ease((t - 2.2 - len(labs) * .5 - 1.7) / .3))


def m_edison(c, t):
    """dozing figure in a chair, steel ball drops into a pan: clang! bulb lights. env EDT drop time"""
    td = float(E("EDT", "2.2"))
    title(c, t, "EDTT", "쇠구슬 낮잠")
    cx = BW * (.42 if VERT else .38)
    base = BH * .90
    s = .95 if VERT else 1.1
    sil = (60, 56, 70, 255)
    # chair
    c.d.rectangle([*c.P(cx - 150 * s, base - 300 * s), *c.P(cx - 120 * s, base)], fill=(110, 80, 60, 255))
    c.d.rectangle([*c.P(cx - 150 * s, base - 140 * s), *c.P(cx + 110 * s, base - 110 * s)], fill=(110, 80, 60, 255))
    c.d.rectangle([*c.P(cx + 80 * s, base - 110 * s), *c.P(cx + 110 * s, base)], fill=(110, 80, 60, 255))
    # sitting figure
    nod = 12 * math.sin(min(t, td) * 2) * s if t < td else -20 * s * (1 - ease((t - td) / .3))
    c.rrect(cx - 110 * s, base - 330 * s, cx + 10 * s, base - 140 * s, 40 * s, fill=sil)
    c.ell(cx - 40 * s + nod * .4, base - 380 * s + abs(nod) * .3, 52 * s, fill=sil)
    c.rrect(cx - 10 * s, base - 160 * s, cx + 150 * s, base - 120 * s, 18 * s, fill=sil)
    c.rrect(cx + 120 * s, base - 160 * s, cx + 156 * s, base, 16 * s, fill=sil)
    # hanging arm + ball
    ax, ay = cx + 30 * s, base - 300 * s
    hx, hy = cx + 70 * s, base - 170 * s
    c.d.line([c.P(ax, ay), c.P(hx, hy)], fill=sil, width=int(30 * s * SS))
    pan_y = base - 10 * s
    c.d.ellipse([*c.P(hx - 70 * s, pan_y - 14 * s), *c.P(hx + 70 * s, pan_y + 14 * s)], fill=(170, 170, 180, 255))
    if t < td:
        by = hy + 26 * s
    else:
        by = min(pan_y - 18 * s, hy + 26 * s + 2200 * s * ((t - td) ** 2))
    c.ell(hx, by, 18 * s, fill=(190, 196, 210, 255))
    if t > td + .25:
        k = (t - td - .25)
        c.text((hx + 150 * s, pan_y - 120 * s), E("EDS", "땡!"), 90 * pop(min(1, k / .3)), col=GOLD, f=GAE, alpha=1 - ease((k - 1.2) / .4))
        for q in range(6):
            an = q * math.pi / 3 + .3
            r0, r1 = 40 * s + k * 200, 70 * s + k * 220
            c.d.line([c.P(hx + r0 * math.cos(an), pan_y + r0 * math.sin(an) * .5), c.P(hx + r1 * math.cos(an), pan_y + r1 * math.sin(an) * .5)],
                     fill=A(GOLD, 1 - ease(k / .6)), width=5 * SS)
    on = ease((t - td - .6) / .5)
    ic_bulb(c, cx + 200 * s, base - 470 * s, 1.1 * s, a=on, on=on)


def m_bar3(c, t):
    """two bars: awake vs woke after 1 min of sleep onset; x3 stamp. env B3A, B3B"""
    la, lb = E("B3A", "계속 깨어 있던 사람"), E("B3B", "잠이 막 들었다 깬 사람")
    title(c, t, "B3T", "숨은 답을 찾을 확률")
    base = BH * (.80 if VERT else .70)
    unit = BH * (.16 if VERT else .15)
    xs = (BW * .28, BW * .72)
    g1, g2 = ease((t - .5) / .8), ease((t - 1.3) / 1.3)
    bw = 200 if VERT else 240
    for x, g, k, col in ((xs[0], g1, 1, (150, 150, 165, 255)), (xs[1], g2, 3, (170, 140, 230, 255))):
        h = unit * k * g
        c.rrect(x - bw / 2, base - h, x + bw / 2, base, 18, fill=col)
    c.d.line([c.P(20, base), c.P(BW - 20, base)], fill=(200, 200, 205, 255), width=4 * SS)
    c.text((xs[0], base + 50), la, c.fit(la, 38, BW * .44, GAE), col=WHITE, f=GAE, alpha=g1)
    c.text((xs[1], base + 50), lb, c.fit(lb, 38, BW * .44, GAE), col=WHITE, f=GAE, alpha=ease((t - 1.3) / .4))
    stamp(c, xs[1], base - unit * 3 - 70, E("B3S", "×3"), 64, (t - 2.8) / .4, col=GOLD, rot=-6)


def m_moon(c, t):
    """worry bubble rises into the night and becomes the moon, then morning: a bulb. env MNA worry, MNB answer"""
    sky = ease((t - 1.0) / 1.0) * (1 - ease((t - 4.2) / 1.0))
    if sky > 0:
        c.rrect(-60, -60, BW + 60, BH + 60, 0, fill=(30, 34, 70, int(200 * sky)))
        rnd = random.Random(3)
        for k in range(40):
            c.ell(rnd.uniform(0, BW), rnd.uniform(0, BH * .7), rnd.uniform(2, 5), fill=(255, 255, 240, int(200 * sky * (.5 + .5 * math.sin(t * 3 + k)))))
    cx = BW / 2
    rise = ease((t - .9) / 1.6)
    y = BH * .62 - rise * BH * .36
    if t < 2.2:
        bubble(c, cx, y, E("MNA", "답이 안 나오는 고민"), 44, a=1 - ease((t - 1.9) / .3))
        c.text((cx, y - 90), "?", 70, col=WHITE, f=GAE, alpha=1 - ease((t - 1.9) / .3))
    elif t < 4.6:
        ic_moon(c, cx, y, 80, a=ease((t - 2.0) / .4) * (1 - ease((t - 4.2) / .4)))
        c.text((cx, BH * .80), E("MNM", "자는 동안"), 56, col=MOON, f=GAE, alpha=ease((t - 2.4) / .4) * (1 - ease((t - 4.2) / .4)))
    if t > 4.4:
        on = ease((t - 4.6) / .6)
        ic_bulb(c, cx, BH * .40, 1.6, a=ease((t - 4.4) / .3), on=on)
        c.text((cx, BH * .80), E("MNB", "답이 떠오르는 아침"), 56, col=GOLD, f=GAE, alpha=on)


def m_game(c, t):
    """closed eyelid with block afterimages that turn into one glowing question mark"""
    title(c, t, "GMT", "")
    cx, cy = BW / 2, BH * .52
    rnd = random.Random(5)
    fade = 1 - ease((t - 3.0) / 1.0)
    shapes = [[(0, 0), (1, 0), (2, 0), (1, 1)], [(0, 0), (0, 1), (1, 1), (2, 1)], [(0, 0), (1, 0), (0, 1), (1, 1)], [(0, 0), (1, 0), (2, 0), (3, 0)]]
    cols = [(240, 120, 120, 255), (120, 200, 240, 255), (250, 210, 100, 255), (150, 220, 140, 255)]
    for k in range(9):
        sh = shapes[k % 4]
        bx = rnd.uniform(60, BW - 220)
        by = (rnd.uniform(0, BH) + t * 60 * (1 + k % 3)) % (BH * .9)
        a = fade * .75 * ease((t - k * .15) / .4)
        for (u, v) in sh:
            c.rrect(bx + u * 46, by + v * 46, bx + u * 46 + 42, by + v * 46 + 42, 6, fill=A(cols[k % 4], a))
    # eyelid
    ew = 380 if VERT else 640
    c.d.arc([*c.P(cx - ew / 2, cy - 120), *c.P(cx + ew / 2, cy + 120)], 20, 160, fill=(240, 230, 220, 255), width=10 * SS)
    for q in range(7):
        an = math.radians(30 + q * 20)
        x0, y0 = cx + ew / 2 * math.cos(an), cy + 120 * math.sin(an)
        c.d.line([c.P(x0, y0), c.P(x0 + 26 * math.cos(an), y0 + 30 * math.sin(an))], fill=(240, 230, 220, 255), width=6 * SS)
    q = ease((t - 3.4) / .8)
    if q > 0:
        glow(c, cx, cy - 230, 170, GOLD, .6 * q)
        c.text((cx, cy - 230), "?", 160 * (.6 + .4 * q), col=GOLD, f=GAE, alpha=q)
        c.text((cx, cy + 220), E("GMQ", "잠들기 직전, 질문 하나"), 52, col=WHITE, f=GAE, alpha=ease((t - 4.0) / .4))


def m_grip(c, t):
    """squeeze the question and the gatekeeper wakes; set it down gently and he dozes again"""
    if E("GPO") == "2":
        t = t + 2.8
    title(c, t, "GPT", "")
    s = .8 if VERT else 1.7
    if VERT:
        L1, L2 = (BW / 2, BH * .26), (BW / 2, BH * .72)
    else:
        L1, L2 = (BW * .27, BH * .40), (BW * .73, BH * .40)
    a1, a2 = ease((t - .3) / .4), ease((t - 3.0) / .4)
    if E("GPO") == "2":
        a1, a2 = 0, ease((t - 3.0) / .4)
        L2 = (BW / 2, BH * (.5 if VERT else .40))
    if a1 > 0:
        x, y = L1
        sq = .5 + .5 * math.sin(t * 8) if t < 2.6 else 1
        c.text((x - 150 * s, y), "?", 110 * s * (1 - .2 * sq), col=A(GOLD, a1), f=GAE)
        c.rrect(x - 210 * s, y - 50 * s * (1 + .1 * sq), x - 90 * s, y + 70 * s, 40 * s, fill=A((246, 214, 182, 255), a1))
        for q in range(4):
            c.d.line([c.P(x - 200 * s + q * 30 * s, y - 40 * s), c.P(x - 200 * s + q * 30 * s, y + 10 * s)], fill=A((200, 160, 130, 255), a1), width=int(4 * SS))
        guard(c, x + 110 * s, y - 20 * s, .75 * s, sleep=0, a=a1, alarm=ease((t - 1.2) / .4))
        c.text((x, y + 190 * s), E("GPA", "꽉 붙잡으면"), 56, col=A(RED, a1), f=GAE)
    if a2 > 0:
        x, y = L2
        c.rrect(x - 240 * s, y + 20 * s, x - 60 * s, y + 70 * s, 26 * s, fill=A((246, 214, 182, 255), a2))
        glow(c, x - 150 * s, y - 30 * s, 90 * s, GOLD, .5 * a2)
        c.text((x - 150 * s, y - 30 * s), "?", 100 * s, col=A(GOLD, a2), f=GAE)
        guard(c, x + 110 * s, y - 20 * s, .75 * s, sleep=ease((t - 3.6) / .6), a=a2)
        if t > 4.2:
            zz = (t * .5) % 1
            c.text((x + 170 * s + zz * 40, y - 160 * s - zz * 80), "Z", 40, col=WHITE, f=GAE, alpha=(1 - zz) * a2)
        c.text((x, y + 190 * s), E("GPB", "살짝 놓아두면"), 56, col=A(MINT, a2), f=GAE)


def m_check(c, t):
    """notebook checklist ticks + sticky tips. env CKL items, CKS tips, CKT0, CKG"""
    items = L("CKL", "천 주머니|말린 쑥 한 줌|질문 쪽지 한 장|머리맡 수첩과 펜")
    tips = L("CKS", "티백은 통째로|라벤더 오일 한 방울도 OK")
    t0, gap = T("CKT", ".6,.8")
    pw = 760 if VERT else 900
    px = BW * (.5 if VERT else .40) - pw / 2
    py0, ph = BH * .08, BH * .84
    fast_shadow(c, px, py0, px + pw, py0 + ph, r=12)
    c.rrect(px, py0, px + pw, py0 + ph, 12, fill=PAPER)
    c.d.line([c.P(px + 90, py0), c.P(px + 90, py0 + ph)], fill=(230, 150, 150, 255), width=3 * SS)
    for k, it in enumerate(items):
        y = py0 + 110 + k * (ph - 160) / len(items)
        c.d.line([c.P(px + 30, y + 46), c.P(px + pw - 30, y + 46)], fill=(200, 215, 235, 255), width=2 * SS)
        c.rrect(px + 120, y - 26, px + 172, y + 26, 8, outline=INK, w=4)
        tk = t - (T("CKX", "0")[k] if E("CKX") else t0 + k * gap)
        if tk > 0:
            mark(c, "v", px + 146, y, 24, ease(tk / .4), RED, w=8, seed=k)
        c.text((px + 200, y), it, c.fit(it, 50, pw - 240, GAE), col=INK, f=GAE, anchor="lm", alpha=ease((t - .2 - k * .15) / .3))
    for k, tp in enumerate(tips):
        tk = t - (T("CKY", "0")[k] if E("CKY") else t0 + len(items) * gap + .3 + k * .7)
        if tk <= 0:
            continue
        sw = 360 if VERT else 420
        sx = px + pw - sw + 60 if VERT else px + pw + 40
        sy = py0 + ph * (.52 + .26 * k) if VERT else py0 + 60 + k * 250
        if VERT:
            sx = BW - sw - 10
        rot_y = (1 - ease(tk / .4)) * -60
        fast_shadow(c, sx, sy + rot_y, sx + sw, sy + 170 + rot_y, r=6, a=80)
        c.rrect(sx, sy + rot_y, sx + sw, sy + 170 + rot_y, 6, fill=NOTEY if k == 0 else (190, 225, 170, 255))
        c.text((sx + sw / 2, sy + 85 + rot_y), tp, c.fit(tp, 40, sw - 30, GAE), col=INK, f=GAE)


def m_herb(c, t):
    """vintage herbarium card for mugwort. env HBN name, HBS sub, HBL line"""
    cw, ch = (720, 640) if VERT else (980, 680)
    x0, y0 = BW / 2 - cw / 2, BH / 2 - ch / 2
    app = ease(t / .5)
    fast_shadow(c, x0, y0, x0 + cw, y0 + ch, r=10)
    c.rrect(x0, y0 + (1 - app) * 80, x0 + cw, y0 + ch + (1 - app) * 80, 10, fill=A((244, 234, 210, 255), app))
    c.rrect(x0 + 18, y0 + 18, x0 + cw - 18, y0 + ch - 18, 6, outline=A((150, 120, 80, 255), app), w=3)
    sx = x0 + (cw * .28 if not VERT else cw * .5)
    sy = y0 + (ch * .80 if not VERT else ch * .62)
    gro = ease((t - .5) / 1.4)
    stem_top = sy - (ch * .62 if not VERT else ch * .40) * gro
    c.d.line([c.P(sx, sy), c.P(sx, stem_top)], fill=(90, 120, 60, 255), width=6 * SS)
    for k in range(7):
        u = k / 7
        if gro < u:
            break
        ly = sy - (sy - stem_top) * (u + .06) / max(.01, gro) * gro
        side = 1 if k % 2 else -1
        ic_leaf(c, sx + side * 50, ly, .9 - .07 * k, 1, (-0.5 if side > 0 else math.pi + .5))
    tx = x0 + (cw * .46 if not VERT else cw * .5)
    al = ease((t - 1.6) / .5)
    if VERT:
        c.text((tx, y0 + 80), E("HBN", "쑥"), 90, col=A(INK, al), f=GAE)
        c.text((tx, y0 + 170), E("HBS", "영국의 옛 풍습"), 40, col=A((140, 110, 70, 255), al), f=GAE)
        c.text((tx, y0 + ch - 80), E("HBL", "베개 속에 넣으면 꿈이 생생해진다고 믿은 풀"), c.fit(E("HBL", "베개 속에 넣으면 꿈이 생생해진다고 믿은 풀"), 38, cw - 80, GAE), col=A(INK, al), f=GAE)
    else:
        c.text((tx, y0 + 140), E("HBN", "쑥"), 110, col=A(INK, al), f=GAE, anchor="lm")
        c.text((tx, y0 + 260), E("HBS", "영국의 옛 풍습"), 46, col=A((140, 110, 70, 255), al), f=GAE, anchor="lm")
        for k, ln in enumerate(L("HBX", "베개 속에 넣고 자면|꿈이 생생해지고|아침에 더 잘 기억난다")):
            c.text((tx, y0 + 370 + k * 76), ln, 36, col=A(INK, ease((t - 2.2 - k * .5) / .4)), f=GAE, anchor="lm")


def m_head(c, t):
    """worries swirl in a head, then fly onto a notebook; the head calms. env HDL items"""
    items = L("HDL", "은행 가기|엄마한테 전화|택배 보내기|보고서 마감")
    hx, hy = (BW * .32, BH * .36) if not VERT else (BW * .5, BH * .30)
    nx, ny = (BW * .76, BH * .45) if not VERT else (BW * .5, BH * .78)
    R = 190 if not VERT else 170
    calm = ease((t - 3.6) / 1.0)
    hcol = (int(200 - 60 * calm), int(160 + 30 * calm), int(150 + 80 * calm), 255)
    c.rrect(hx - R * 1.3, hy + R * .75, hx + R * 1.3, hy + R * 1.9, R * .6, fill=(70, 66, 80, 255))
    c.rrect(hx - R * .35, hy + R * .6, hx + R * .35, hy + R * 1.1, 20, fill=(70, 66, 80, 255))
    c.ell(hx, hy, R, fill=(70, 66, 80, 255))
    c.ell(hx, hy, R - 18, fill=(hcol[0] // 3, hcol[1] // 3, hcol[2] // 3, 255))
    glow(c, hx, hy, R * .8, hcol, .35)
    s = 1.6 if not VERT else 1.2
    ic_book(c, nx, ny, s)
    for k, it in enumerate(items):
        tf = 1.4 + k * .5
        fly = ease((t - tf) / .7)
        an = t * 2.2 + k * 1.57
        x = hx + (R * .55) * math.cos(an)
        y = hy + (R * .45) * math.sin(an)
        tx_, ty_ = nx + (0), ny - 90 * s + k * 34 * s
        X, Y = x + (tx_ - x) * fly, y + (ty_ - y) * fly
        sz = 46 * (1 - .45 * fly)
        c.text((X, Y), it, sz, col=WHITE if fly < 1 else INK, f=GAE)
    c.text((hx, hy + R * 2.15), E("HDA", "빙빙 도는 할 일") if calm < .5 else E("HDB", "휴, 비었다"), 44, col=WHITE, f=GAE)


def m_strike(c, t):
    """vague task struck through, specific task handwritten. env SKA, SKB"""
    a, b = E("SKA", "일 처리하기"), E("SKB", "오전에 은행 다녀오기")
    pw = 800 if VERT else 1000
    px = BW / 2 - pw / 2
    fast_shadow(c, px, BH * .18, px + pw, BH * .86, r=12)
    c.rrect(px, BH * .18, px + pw, BH * .86, 12, fill=PAPER)
    ya, yb = BH * .38, BH * .66
    c.text((BW / 2, ya), a, 70, col=GREY, f=GAE, frac=ease((t - .2) / .6) * 1.01)
    sk = ease((t - 1.2) / .5)
    w = c.tw(a, 70, GAE)
    c.line([(BW / 2 - w / 2 - 20, ya + 4), (BW / 2 + w / 2 + 20, ya - 4)], sk, col=RED, w=9, seed=4)
    c.text((BW / 2, yb), b, c.fit(b, 70, pw - 80, GAE), col=INK, f=GAE, frac=ease((t - 2.0) / 1.0) * 1.01)
    if t > 3.2:
        mark(c, "v", BW / 2 + pw / 2 - 70, yb - 60, 34, ease((t - 3.2) / .4), (60, 160, 100, 255), w=9)
    c.text((BW / 2, BH * .10), E("SKT", "최대한 구체적으로"), 56, col=GOLD, f=GAE, alpha=ease(t / .4))


def clock(c, x, y, r, mins, a=1.0, done=False):
    c.ell(x, y, r, fill=A((240, 236, 226, 255), a))
    c.ell(x, y, r - 8, fill=A((252, 250, 244, 255), a))
    for k in range(12):
        an = k * math.pi / 6
        c.d.line([c.P(x + (r - 26) * math.cos(an), y + (r - 26) * math.sin(an)), c.P(x + (r - 12) * math.cos(an), y + (r - 12) * math.sin(an))],
                 fill=A(INK, a), width=3 * SS)
    an = -math.pi / 2 + mins / 60 * 2 * math.pi
    c.d.line([c.P(x, y), c.P(x + (r - 40) * math.cos(an), y + (r - 40) * math.sin(an))], fill=A(RED, a), width=6 * SS)
    c.d.line([c.P(x, y), c.P(x + (r * .45) * math.cos(an / 12 - math.pi / 3), y + (r * .45) * math.sin(an / 12 - math.pi / 3))], fill=A(INK, a), width=8 * SS)
    c.ell(x, y, 10, fill=A(INK, a))


def m_clocks(c, t):
    """two clocks run; the to-do-list sleeper falls asleep 9 min sooner"""
    la, lb = E("CLA", "오늘 한 일 적기"), E("CLB", "내일 할 일 적기")
    title(c, t, "CLT", "잠들기까지 걸린 시간")
    r = 170 if VERT else 200
    if VERT:
        p = [(BW / 2, BH * .32), (BW / 2, BH * .74)]
    else:
        p = [(BW * .28, BH * .45), (BW * .72, BH * .45)]
    run = min(1, max(0, (t - .6) / 3.0))
    total = [30, 21]
    for k in range(2):
        m = min(total[k], 30 * run)
        clock(c, p[k][0], p[k][1], r, m)
        c.text((p[k][0], p[k][1] + r + 50), (la, lb)[k], 44, col=WHITE, f=GAE)
    if run * 30 >= 21:
        q = ease((t - .6 - 2.1 - .2) / .4)
        x, y = p[1]
        c.rrect(x + r * .4, y - r - 40, x + r * .4 + 200, y - r + 30, 30, fill=A((140, 120, 210, 255), q))
        c.text((x + r * .4 + 100, y - r - 5), "잠듦 zz", 36, col=WHITE, f=GAE, alpha=q)
    if t > 3.9:
        stamp(c, BW / 2, BH * (.53 if VERT else .20), E("CLS", "평균 9분 더 빨리"), 46, (t - 3.9) / .4, col=GOLD, rot=-4)


def m_pillow(c, t):
    """side cross-section: head on pillow, pouch right under it, scent waves rising"""
    title(c, t, "PLT", "머리 바로 아래")
    base = BH * .80
    c.rrect(-40, base, BW + 40, base + 160, 30, fill=(200, 205, 225, 255))
    px0, px1 = BW * .18, BW * .70
    c.rrect(px0, base - 150, px1, base + 6, 70, fill=WHITE)
    pu = ease((t - .4) / .8)
    pc = (px0 + px1) / 2
    ic_pouch(c, pc, base - 40 + (1 - pu) * 260, .55 if VERT else .7, a=pu)
    hx, hy = pc - 40, base - 205
    c.rrect(hx + 40, hy - 10, BW + 60, base - 30, 70, fill=(170, 150, 220, 255))
    c.ell(hx, hy, 95, fill=(246, 214, 182, 255))
    c.d.chord([*c.P(hx - 100, hy - 100), *c.P(hx + 100, hy + 100)], 150, 330, fill=(50, 44, 52, 255))
    c.d.arc([*c.P(hx - 40, hy + 5), *c.P(hx - 4, hy + 30)], 0, 180, fill=INK, width=4 * SS)
    for q in range(3):
        zz = (t * .5 + q * .33) % 1
        c.text((hx + 60 + zz * 50, hy - 140 - zz * 90), "z", 40, col=WHITE, f=GAE, alpha=1 - zz)
    for k in range(4):
        u = ((t * .5 + k * .25) % 1)
        if t < 1.3:
            continue
        y = base - 60 - u * 200
        pts = [(pc - 60 + q * 10 + 20 * math.sin(q * .5 + t * 2 + k), y - q * 2) for q in range(13)]
        c.line(pts, col=A(LAV, (1 - u) * .9), w=5, raw=True)


def m_polaroid(c, t):
    """a polaroid of a small good moment (coffee) drops in and glows. env PLC caption"""
    pw, ph = (560, 640) if VERT else (560, 660)
    cx, cy = BW / 2, BH * .52
    d = ease(t / .7)
    rot = -8 * (1 - d) + 3
    lay = c.layer()
    y0 = cy - ph / 2 - (1 - d) * 300
    lay.rrect(cx - pw / 2, y0, cx + pw / 2, y0 + ph, 8, fill=(252, 252, 248, 255))
    lay.rrect(cx - pw / 2 + 30, y0 + 30, cx + pw / 2 - 30, y0 + ph - 130, 4, fill=(240, 196, 140, 255))
    ix, iy = cx, y0 + 30 + (ph - 160) / 2 + 40
    lay.d.ellipse([*lay.P(ix - 140, iy + 60), *lay.P(ix + 140, iy + 110)], fill=(250, 246, 236, 255))
    lay.rrect(ix - 90, iy - 60, ix + 90, iy + 80, 30, fill=(250, 250, 246, 255))
    lay.ell(ix, iy - 56, 88, fill=(120, 76, 50, 255))
    lay.d.arc([*lay.P(ix + 70, iy - 30), *lay.P(ix + 140, iy + 40)], -90, 90, fill=(250, 250, 246, 255), width=14 * SS)
    for k in range(3):
        pts = [(ix - 40 + k * 40 + 12 * math.sin(q * .6 + t * 3 + k), iy - 100 - q * 9) for q in range(12)]
        lay.line(pts, col=(255, 255, 255, 180), w=5, raw=True)
    lay.text((cx, y0 + ph - 65), E("PLC", "오늘 좋았던 장면 하나"), 42, col=INK, f=GAE)
    im = lay.im.rotate(rot, center=c.P(cx, cy), resample=Image.BICUBIC)
    glow(c, cx, cy, 420, GOLD, .35 * ease((t - .8) / .6))
    c.im = Image.alpha_composite(c.im, im)
    c.d = ImageDraw.Draw(c.im)


def m_fade(c, t):
    """dream cloud gets buried under phone notifications and fades. env FDL notes"""
    notes = L("FDL", "새 메시지 3개|알림|좋아요 12개|뉴스 속보|광고")
    cx, cy = BW / 2, BH * .50
    fa = 1 - .85 * ease((t - 1.2) / 3.0)
    glow(c, cx, cy, 320, LAV, .5 * fa)
    for (dx, dy, r) in ((-120, 20, 110), (0, -40, 140), (130, 10, 110), (40, 60, 120), (-60, 70, 100)):
        c.ell(cx + dx, cy + dy, r, fill=(235, 230, 250, int(255 * fa)))
    ic_moon(c, cx - 30, cy - 10, 40, a=fa, bg=(235, 230, 250, 255))
    c.text((cx + 60, cy + 10), "✦", 50, col=GOLD, f=UI, alpha=fa)
    c.text((cx, cy + 210), E("FDA", "꿈"), 48, col=WHITE, f=GAE, alpha=fa)
    rnd = random.Random(7)
    for k, n in enumerate(notes):
        tk = t - 1.0 - k * .5
        if tk < 0:
            continue
        x = cx + rnd.uniform(-BW * .36, BW * .2)
        y = cy + rnd.uniform(-BH * .38, BH * .25)
        s = pop(min(1, tk / .35))
        w = c.tw(n, 34, UIB) + 90
        fast_shadow(c, x, y, x + w * s, y + 80 * s, r=20, a=70)
        c.rrect(x, y, x + w * s, y + 80 * s, 20, fill=(250, 250, 252, 255))
        c.ell(x + 34 * s, y + 40 * s, 18 * s, fill=(230, 90, 80, 255))
        if s > .9:
            c.text((x + 64, y + 40), n, 34, col=INK, f=UIB, anchor="lm")
    c.text((BW / 2, BH * .05), E("FDT", "휴대폰을 먼저 보면"), 54, col=GOLD, f=GAE, alpha=ease(t / .4))


def m_pages(c, t):
    """three notebook pages; a repeated word is highlighted on each and linked by a thread. env PGL pages (; lines / ), PGW word"""
    pages = E("PGL", "바다 냄새;파란 문;엄마 목소리|파란 문;큰 창문;웃음|새벽 공기;파란 문;걸어가는 나").split("|")
    word = E("PGW", "파란 문")
    labs = L("PGD", "1일째|2일째|3일째")
    n = len(pages)
    if VERT:
        pw, ph = 300, 520
    else:
        pw, ph = 460, 560
    gapx = (BW - n * pw) / (n + 1)
    hits = []
    for k, pg in enumerate(pages):
        x0 = gapx + k * (pw + gapx)
        y0 = BH * .06
        a = ease((t - .2 - k * .35) / .4)
        fast_shadow(c, x0, y0, x0 + pw, y0 + ph, r=10, a=int(90 * a))
        c.rrect(x0, y0, x0 + pw, y0 + ph, 10, fill=A(PAPER, a))
        c.text((x0 + pw / 2, y0 + 50), labs[k], 36, col=A((140, 120, 100, 255), a), f=GAE)
        for q, ln in enumerate(pg.split(";")):
            y = y0 + 150 + q * (ph - 200) / 3
            if ln == word:
                h = ease((t - 1.8 - k * .5) / .4)
                tw = c.tw(ln, 40, GAE)
                c.rrect(x0 + pw / 2 - tw / 2 - 12, y - 30, x0 + pw / 2 - tw / 2 - 12 + (tw + 24) * h, y + 30, 8, fill=(255, 226, 90, 200))
                hits.append((x0 + pw / 2, y))
            c.text((x0 + pw / 2, y), ln, c.fit(ln, 40, pw - 30, GAE), col=A(INK, a), f=GAE)
    lk = ease((t - 3.4) / 1.0)
    for k in range(len(hits) - 1):
        f = min(1, max(0, lk * (len(hits) - 1) - k))
        if f > 0:
            (x0, y0), (x1, y1) = hits[k], hits[k + 1]
            c.line([(x0 + 60, y0 + 40), ((x0 + x1) / 2, y0 + 120), (x1 - 60, y1 + 40)], f, col=RED, w=5, seed=k)
    c.text((BW / 2, BH * .92), E("PGA", "답의 실마리"), 60, col=GOLD, f=GAE, alpha=ease((t - 4.4) / .4))


def m_path(c, t):
    """night-to-morning path with five steps lighting in turn. env PTL labels, PTT start,gap"""
    labs = L("PTL", "쑥 주머니|할 일 적기|질문 쪽지|세 번 말하고 잠들기|아침에 적기")
    t0, gap = T("PTT", ".6,1.6")
    n = len(labs)
    for k in range(18):
        u = k / 17
        col = (int(40 + 200 * u), int(46 + 150 * u), int(96 + 40 * u), 90)
        c.rrect(BW * u - 60, -40, BW * u + 60, BH + 40, 0, fill=col)
    ic_moon(c, 90, 90, 46, bg=(60, 60, 110, 255))
    ic_sun(c, BW - 90, 90, 44, a=ease((t - (T("PTX", "0")[-1] if E("PTX") else t0 + (n - 1) * gap)) / .6))
    pts = []
    for k in range(n):
        u = (k + .5) / n
        x = BW * u
        y = BH * (.62 + (.12 if k % 2 else -.06)) if not VERT else BH * (.60 + (.14 if k % 2 else -.08))
        pts.append((x, y))
    c.line([(-20, pts[0][1] + 40)] + pts + [(BW + 20, pts[-1][1] - 40)], col=(255, 255, 255, 80), w=10, seed=2)
    for k, (x, y) in enumerate(pts):
        tk = t - (T("PTX", "0")[k] if E("PTX") else t0 + k * gap)
        on = ease(tk / .4)
        glow(c, x, y, 90, GOLD, .6 * on)
        c.ell(x, y, 44, fill=GOLD if on > .5 else (90, 90, 110, 255))
        c.text((x, y), ["첫째", "둘째", "셋째", "넷째", "다섯째"][k] if n == 5 else str(k + 1), 26, col=INK if on > .5 else WHITE, f=UIB)
        sz = c.fit(labs[k], 38, BW / n - 10, GAE)
        c.text((x, y + (90 if k % 2 == 0 else -90)), labs[k], sz, col=WHITE, f=GAE, alpha=.35 + .65 * on)


def m_clock24(c, t):
    """24h ring; a third (sleep) glows; then a comment bubble types. env C24A, C24B"""
    cx, cy = (BW * .34, BH * .52) if not VERT else (BW / 2, BH * .36)
    r = 250 if not VERT else 200
    g = ease((t - .6) / 1.2)
    for k in range(48):
        a0 = -90 + k * 7.5
        j = (k - 44) % 48
        lit = j < 16 and j / 16 < g
        col = (176, 150, 236, 255) if lit else ((120, 110, 150, 255) if j < 16 else (90, 92, 110, 255))
        c.d.arc([*c.P(cx - r, cy - r), *c.P(cx + r, cy + r)], a0 + 1, a0 + 6.5, fill=col, width=int(46 * SS))
    if g >= 1:
        glow(c, cx, cy - r * .6, 200, LAV, .4)
    c.text((cx, cy - 20), E("C24A", "하루의"), 46, col=WHITE, f=GAE)
    c.text((cx, cy + 50), E("C24B", "3분의 1"), 70, col=LAV, f=GAE, alpha=ease((t - 1.6) / .4))
    if t > 2.6:
        q = E("C24Q", "내 질문은…")
        bx, by = ((BW * .76, BH * .52) if not VERT else (BW / 2, BH * .82))
        bubble(c, bx, by, q[:max(1, int((t - 2.8) / .12))], 46, col=WHITE, a=ease((t - 2.6) / .3))


MODES = {"drop": m_drop, "pouch": m_pouch, "qflip": m_qflip, "fold": m_fold, "breath": m_breath, "order": m_order,
         "stairs": m_stairs, "guard": m_guard, "doze": m_doze, "edison": m_edison, "bar3": m_bar3, "moon": m_moon,
         "game": m_game, "grip": m_grip, "check": m_check, "herb": m_herb, "head": m_head, "strike": m_strike,
         "clocks": m_clocks, "pillow": m_pillow, "polaroid": m_polaroid, "fade": m_fade, "pages": m_pages,
         "path": m_path, "clock24": m_clock24}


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
