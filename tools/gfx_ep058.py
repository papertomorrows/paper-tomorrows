"""EP058 explainer graphics (word habit / spell). EP057 (cord cutting). EP056 (new name rebirth ritual). EP055 graphics (energy cleansing). usage: gfx_ep055.py MODE out.(mp4|png) [seconds] [W H] [still_t]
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
K = 1.15 if VERT else 1.25  # text scale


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
BGS = BG.resize((W * SS, H * SS)).convert("RGB")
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
        s.im = BGS.copy()
        s.d = ImageDraw.Draw(s.im, "RGBA")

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
        s.im.paste(sh, (0, 0), sh)
        s.d = ImageDraw.Draw(s.im, "RGBA")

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
        s.im.paste(im, (0, 0), im)
        s.d = ImageDraw.Draw(s.im, "RGBA")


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
    c.im.paste(blk, (0, 0), blk); c.d = ImageDraw.Draw(c.im, "RGBA")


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
    c.im.paste(lay, (0, 0), lay); c.d = ImageDraw.Draw(c.im, "RGBA")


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
    c.im.paste(lay, (0, 0), lay)
    c.d = ImageDraw.Draw(c.im, "RGBA")


# ---------------- modes ----------------
# ---------------- EP055 modes (clear the energy you bring home) ----------------
FOG = (150, 150, 158, 255)
FLOOR = (236, 228, 212, 255)
WALL = (112, 98, 84, 255)
WATER = (120, 190, 240, 255)
WARM = (255, 150, 90, 255)
SALTW = (245, 245, 240, 255)
SKIN = (246, 214, 182, 255)


def ripples(c, x, y, tk, col=SKY, n=3, rmax=150, dur=1.0):
    """expanding rings starting at tk=0"""
    for q in range(n):
        u = (tk - q * .12) / dur
        if 0 < u < 1:
            r = 20 + rmax * ease(u)
            c.ell(x, y, r, outline=A(col, 1 - u), w=6 * (1 - u) + 2)


def room_geo():
    if VERT:
        return 110, 110, BW - 110, BH - 30
    return BW / 2 - 420, 90, BW / 2 + 420, BH - 20


def room(c, a=1.0, win2=False):
    x0, y0, x1, y1 = room_geo()
    c.rrect(x0, y0, x1, y1, 8, fill=A(FLOOR, a), outline=A(WALL, a), w=14)
    wx = (x0 + x1) / 2
    c.d.line([c.P(wx - 110, y0), c.P(wx + 110, y0)], fill=A(SKY, a), width=int(16 * SS))
    if win2:
        wy = (y0 + y1) / 2
        c.d.line([c.P(x0, wy - 90), c.P(x0, wy + 90)], fill=A(SKY, a), width=int(16 * SS))
        c.d.line([c.P(x1, wy - 90), c.P(x1, wy + 90)], fill=A(SKY, a), width=int(16 * SS))
    c.d.line([c.P(wx - 70, y1), c.P(wx + 70, y1)], fill=A(FLOOR, a), width=int(18 * SS))
    c.d.arc([*c.P(wx - 70, y1 - 140), *c.P(wx + 70, y1 + 140)], 180, 270, fill=A(WALL, a * .6), width=int(4 * SS))
    return x0, y0, x1, y1


def corners():
    x0, y0, x1, y1 = room_geo()
    m = 46
    return [(x0 + m, y0 + m), (x1 - m, y0 + m), (x1 - m, y1 - m), (x0 + m, y1 - m)]


_RP = None


def parts():
    global _RP
    if _RP is None:
        rnd = random.Random(55)
        x0, y0, x1, y1 = room_geo()
        cs = corners()
        _RP = []
        for k in range(48):
            sx, sy = rnd.uniform(x0 + 80, x1 - 80), rnd.uniform(y0 + 80, y1 - 80)
            ci = min(range(4), key=lambda i: (cs[i][0] - sx) ** 2 + (cs[i][1] - sy) ** 2)
            _RP.append((sx, sy, ci, rnd.uniform(-30, 30), rnd.uniform(-30, 30), rnd.uniform(0, .8), rnd.uniform(7, 14)))
    return _RP


def m_fog(c, t):
    """particles drift to the 4 corners and pile up as haze. env FGT title, FGT0 start, FGL labels"""
    title(c, t, "FGT", "구석에 고이는 기운")
    room(c)
    t0 = float(E("FGT0", ".8"))
    cs = corners()
    got = [0] * 4
    for sx, sy, ci, jx, jy, dl, r in parts():
        u = ease((t - t0 - dl) / 2.2)
        x = sx + (cs[ci][0] + jx - sx) * u
        y = sy + (cs[ci][1] + jy - sy) * u
        c.ell(x, y, r, fill=A(FOG, .75))
        got[ci] += u
    for k, (x, y) in enumerate(cs):
        glow(c, x, y, 120, FOG, min(.9, got[k] / 10))
    labs = L("FGL", "피로|걱정")
    x0, y0, x1, y1 = room_geo()
    for k, lb in enumerate(labs):
        a = ease((t - t0 - .2 - k * .5) / .4) * (1 - ease((t - t0 - 2.6) / .5))
        c.text(((x0 + x1) / 2 + (-140 if k == 0 else 140), (y0 + y1) / 2 + (k * 40)), lb, 50, col=A(GREY, a), f=GAE)


def m_roomclear(c, t):
    """haze sits in corners; ripples clear each corner in turn; air flows out the window. env RCX corner times, RCW flow time"""
    title(c, t, "RCT", "네 귀퉁이를 다 돌면")
    x0, y0, x1, y1 = room(c)
    cs = corners()
    tx = T("RCX", ".6,1.6,2.6,3.6")
    for k, (x, y) in enumerate(cs):
        tk = t - tx[k]
        clr = ease(tk / .9)
        glow(c, x, y, 120, FOG, .85 * (1 - clr))
        for q in range(6):
            ang = q * 1.05 + k
            c.ell(x + 26 * math.cos(ang), y + 26 * math.sin(ang), 10, fill=A(FOG, .8 * (1 - clr)))
        for j in range(3):
            ripples(c, x, y, tk - j * .25, col=SKY, n=1, rmax=110, dur=.8)
        if tk > 0:
            c.text((x + (90 if k in (0, 3) else -90), y), "짝", 40, col=A(GOLD, 1 - ease((tk - .9) / .4)), f=GAE)
    tw = float(E("RCW", str(tx[-1] + 1.0)))
    u = t - tw
    if u > 0:
        wx = (x0 + x1) / 2
        for q in range(7):
            ph = (u * .8 + q / 7) % 1
            px = wx + (q - 3) * 50
            py = y1 - 120 - (y1 - y0 - 80) * ph
            c.line([(px, py + 50), (px, py)], col=A(SKY, .8 * (1 - ph)), w=6, raw=True)
            c.d.polygon([c.P(px - 14, py + 8), c.P(px + 14, py + 8), c.P(px, py - 12)], fill=A(SKY, .8 * (1 - ph)))
        c.text((wx, y0 + 60), E("RCO", "창문 밖으로"), 44, col=A((80, 140, 200, 255), ease(u / .5)), f=GAE)


def mitt(c, x, y, s, flip=1, a=1.0, ang=0.0):
    """simple mitten hand (palm toward centre)"""
    lay = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    px, py = c.P(x, y)
    col = A(SKIN, a)
    d.rounded_rectangle([px - 55 * s * SS, py - 110 * s * SS, px + 55 * s * SS, py + 90 * s * SS], int(52 * s * SS), fill=col)
    tx = px - flip * 52 * s * SS
    d.ellipse([tx - 26 * s * SS, py - 10 * s * SS, tx + 26 * s * SS, py + 60 * s * SS], fill=col)
    d.rounded_rectangle([px - 40 * s * SS, py + 80 * s * SS, px + 40 * s * SS, py + 170 * s * SS], int(20 * s * SS), fill=A((200, 190, 180, 255), a))
    for k in range(3):
        fx = px + (k - 1) * 28 * s * SS
        d.line([(fx, py - 96 * s * SS), (fx, py - 40 * s * SS)], fill=A((222, 186, 156, 255), a), width=int(4 * s * SS))
    lay = lay.rotate(ang * flip, center=(px, py), resample=Image.BICUBIC)
    c.im.paste(lay, (0, 0), lay); c.d = ImageDraw.Draw(c.im, "RGBA")


def m_clap(c, t):
    """two hands clap three times with big stamps and ripples. env CLX clap times, CLT title"""
    title(c, t, "CLT", "위쪽 구석을 향해 세 번")
    cx, cy = BW / 2, BH * (.56 if VERT else .58)
    tx = T("CLX", "1.0,1.8,2.6")
    s = 1.15 if VERT else 1.3
    gap = 170
    for k, tk in enumerate(tx):
        d = t - tk
        if -.35 < d < .25:
            gap = 170 * min(1, abs(d) / (.35 if d < 0 else .25))
    if t > tx[-1] + .25:
        gap = 170 * min(1, (t - tx[-1] - .25) / .4)
    mitt(c, cx - 58 * s - gap, cy, s, flip=1, ang=-8)
    mitt(c, cx + 58 * s + gap, cy, s, flip=-1, ang=-8)
    for k, tk in enumerate(tx):
        d = t - tk
        ripples(c, cx, cy - 20, d, col=GOLD, n=3, rmax=260 if VERT else 300, dur=.9)
        if d > 0:
            xx = cx + (k - 1) * (300 if VERT else 420)
            stamp(c, xx, BH * (.17 if VERT else .2), "짝", 86, d / .25, col=GOLD, rot=(-8, 4, -4)[k])


def gauge(c, cx, cy, r, v, lab0, lab1, col0, col1, a=1.0):
    for k in range(30):
        u = k / 29
        col = tuple(int(col0[i] + (col1[i] - col0[i]) * u) for i in range(3)) + (255,)
        a0 = 180 + u * 180
        c.d.arc([*c.P(cx - r, cy - r), *c.P(cx + r, cy + r)], a0, a0 + 6.5, fill=A(col, a), width=int(40 * SS))
    ang = math.radians(180 + 180 * v)
    c.line([(cx, cy), (cx + (r - 50) * math.cos(ang), cy + (r - 50) * math.sin(ang))], col=A(INK if False else WHITE, a), w=12, raw=True)
    c.ell(cx, cy, 24, fill=A(WHITE, a))
    c.text((cx - r, cy + 60), lab0, 50, col=A(tuple(col0[:3]) + (255,), a), f=GAE)
    c.text((cx + r, cy + 60), lab1, 50, col=A(tuple(col1[:3]) + (255,), a), f=GAE)


def m_meter(c, t):
    """sound gauge: dull -> clear with each clap. env MTX clap times, MTT title"""
    title(c, t, "MTT", "소리가 맑아질 때까지")
    tx = T("MTX", "1.2,2.4,3.6,4.8")
    cx, cy = BW / 2, BH * (.66 if VERT else .7)
    r = 330 if VERT else 360
    v = .08
    for k, tk in enumerate(tx):
        v += .23 * ease((t - tk) / .5)
    gauge(c, cx, cy, r, min(.95, v), "둔함", "맑음", (150, 142, 132), (150, 205, 240))
    for tk in tx:
        ripples(c, cx, cy - r * .55, t - tk, col=SKY if v > .6 else GREY, n=2, rmax=140, dur=.7)
    if v > .85:
        c.text((cx, cy - r * .45), "맑게 울려요", 60, col=SKY, f=GAE, alpha=ease((t - tx[-1] - .4) / .4))


def person(c, x, y, s, col=(232, 222, 210, 255), a=1.0, glowa=0.0):
    """front silhouette; y = waist line. head top ~ y-300s, feet ~ y+270s"""
    if glowa > 0:
        glow(c, x, y - 40 * s, 300 * s, (255, 240, 200, 255), glowa)
    cc = A(col, a)
    c.ell(x, y - 250 * s, 50 * s, fill=cc)
    c.rrect(x - 22 * s, y - 210 * s, x + 22 * s, y - 180 * s, 6, fill=cc)
    c.rrect(x - 80 * s, y - 190 * s, x + 80 * s, y + 30 * s, 40 * s, fill=cc)
    c.rrect(x - 112 * s, y - 175 * s, x - 78 * s, y + 20 * s, 17 * s, fill=cc)
    c.rrect(x + 78 * s, y - 175 * s, x + 112 * s, y + 20 * s, 17 * s, fill=cc)
    c.rrect(x - 70 * s, y + 10 * s, x - 8 * s, y + 270 * s, 26 * s, fill=cc)
    c.rrect(x + 8 * s, y + 10 * s, x + 70 * s, y + 270 * s, 26 * s, fill=cc)


def body_geo():
    if VERT:
        return BW * .40, BH * .62, .82
    return BW * .38, BH * .66, 1.0


def showerhead(c, x, y, s, a=1.0, on=1.0, t=0.0):
    c.rrect(x - 20 * s, y - 70 * s, x + 20 * s, y, 8, fill=A((190, 196, 204, 255), a))
    c.d.chord([*c.P(x - 80 * s, y - 40 * s), *c.P(x + 80 * s, y + 40 * s)], 0, 180, fill=A((210, 216, 224, 255), a))
    if on > 0:
        for k in range(9):
            sx = x + (k - 4) * 16 * s
            for j in range(5):
                ph = (t * 1.6 + j / 5 + k * .13) % 1
                yy = y + 40 * s + ph * 160 * s
                c.d.line([c.P(sx + (k - 4) * ph * 6, yy), c.P(sx + (k - 4) * ph * 6, yy + 24 * s)], fill=A(WATER, a * on * (1 - ph)), width=int(4 * SS))


def m_body(c, t):
    """water travels head -> shoulders -> back -> feet; labels light up. env BDX label times"""
    title(c, t, "BDT", "물줄기를 따라 천천히")
    x, y, s = body_geo()
    person(c, x, y, s)
    showerhead(c, x, y - 370 * s, s, t=t)
    labs = L("BDL", "정수리|어깨|등|발끝")
    ys = [y - 300 * s, y - 175 * s, y - 60 * s, y + 262 * s]
    tx = T("BDX", ".8,2.0,3.0,4.0")
    lit = 0
    for k, tk in enumerate(tx):
        if t > tk:
            lit = k + 1
    yy = ys[0]
    for k in range(len(tx)):
        u = ease((t - tx[k]) / .9)
        if u > 0:
            yy = ys[k - 1] + (ys[k] - ys[k - 1]) * u if k else ys[0]
    if t > tx[0]:
        top = ys[0]
        for k in range(3):
            c.line([(x + (k - 1) * 46 * s, top), (x + (k - 1) * 46 * s * 1.4, yy)], col=A(WATER, .7), w=10, raw=True)
        c.ell(x, yy, 20, fill=WATER)
    lx = x + 220 * s if not VERT else x + 210 * s
    for k, lb in enumerate(labs):
        on = ease((t - tx[k]) / .4)
        c.line([(x + 60 * s, ys[k]), (lx - 20, ys[k])], col=A(WATER, .35 + .65 * on), w=4, raw=True)
        c.text((lx, ys[k]), lb, 54, col=A(WHITE if on > .5 else DIM, .4 + .6 * on), f=GAE, anchor="lm")


_DP = None


def m_dust(c, t):
    """grey dust on the body washes down and away; body brightens. env DST0 start, DSD duration"""
    global _DP
    title(c, t, "DST", "회색 먼지처럼 씻겨 내려가요")
    x, y, s = body_geo()
    if VERT:
        x = BW / 2
    t0, dur = float(E("DST0", ".8")), float(E("DSD", "3.5"))
    g = ease((t - t0) / dur)
    person(c, x, y, s, glowa=.45 * g)
    showerhead(c, x, y - 370 * s, s, t=t)
    if _DP is None:
        rnd = random.Random(9)
        _DP = []
        while len(_DP) < 70:
            px, py = rnd.uniform(-100, 100), rnd.uniform(-300, 260)
            if abs(px) < (50 if py < -200 else 100):
                _DP.append((px, py, rnd.uniform(0, 1), rnd.uniform(7, 13)))
    for px, py, dl, r in _DP:
        u = ease((t - t0 - dl * dur * .6) / (dur * .5))
        fy = y + py * s + u * (y + 300 * s - (y + py * s)) * 1.0
        c.ell(x + px * s * (1 + .3 * u), fy, r * (1 - .4 * u), fill=A(FOG, .85 * (1 - u)))
    c.rrect(x - 160 * s, y + 280 * s, x + 160 * s, y + 296 * s, 6, fill=A(WATER, .6))


def m_drain(c, t):
    """top view drain: grey dots spiral in and vanish. env DRT text time"""
    title(c, t, "DRTT", "")
    cx, cy = BW / 2, BH * .5
    R = 300 if VERT else 340
    c.ell(cx, cy, R + 40, fill=(214, 220, 226, 255))
    for k in range(10):
        a0 = t * 70 + k * 36
        c.d.arc([*c.P(cx - R + k * 20, cy - R + k * 20), *c.P(cx + R - k * 20, cy + R - k * 20)], a0, a0 + 80, fill=A(WATER, .55), width=int(8 * SS))
    c.ell(cx, cy, 70, fill=(150, 156, 166, 255))
    for k in range(5):
        c.d.line([c.P(cx - 50, cy - 40 + k * 20), c.P(cx + 50, cy - 40 + k * 20)], fill=(110, 116, 126, 255), width=int(5 * SS))
    rnd = random.Random(4)
    for k in range(40):
        a0, r0, dl = rnd.uniform(0, 6.28), rnd.uniform(.5, 1) * R, rnd.uniform(0, 2.2)
        u = ease((t - .4 - dl) / 1.6)
        if u >= 1:
            continue
        rr = r0 * (1 - u)
        an = a0 + u * 5
        c.ell(cx + rr * math.cos(an), cy + rr * math.sin(an), 11 * (1 - .6 * u) + 2, fill=A(FOG, .9))
    tt = float(E("DRT", "3.2"))
    if t > tt:
        c.text((cx, cy + R + 100 if VERT else cy), E("DRL", "다 내려갔어요"), 64 if VERT else 72, col=WHITE, f=GAE, alpha=ease((t - tt) / .4)) if VERT else \
            c.text((cx + R + 280, cy), E("DRL", "다 내려갔어요"), 72, col=WHITE, f=GAE, alpha=ease((t - tt) / .4))


def m_dial(c, t):
    """temperature dial warm -> cool, then a 30s ring fills. env DLT turn time, DLR ring start"""
    title(c, t, "DLTT", "마지막 30초")
    cx, cy = (BW / 2, BH * .52) if VERT else (BW * .32, BH * .62)
    r = 260 if VERT else 300
    v = .12 + .76 * ease((t - float(E("DLT", "1.0"))) / .9)
    gauge(c, cx, cy, r, v, "따뜻", "시원", (255, 150, 90), (150, 205, 240))
    rs = float(E("DLR", "2.2"))
    if t > rs:
        rx, ry = (BW / 2, BH * .86) if VERT else (BW * .74, BH * .5)
        rr = 90 if VERT else 150
        g = ease((t - rs) / 2.0)
        c.d.arc([*c.P(rx - rr, ry - rr), *c.P(rx + rr, ry + rr)], -90, -90 + 360 * g, fill=SKY, width=int(22 * SS))
        c.text((rx, ry), "30초", 44 if VERT else 60, col=WHITE, f=GAE)
        if not VERT:
            c.text((rx, ry + rr + 70), "개운하게", 56, col=SKY, f=GAE, alpha=ease((t - rs - 2) / .4))


# ---- longform-only ----
def m_timeline(c, t):
    """six-step day timeline; TLI current index (0-based) pops, earlier ones dimmed-checked"""
    labs = L("TLL", "나가기 전|밖에서|문 앞|씻기|잠들기 전|다음 날 아침")
    cur = int(E("TLI", "0"))
    n = len(labs)
    for k in range(n):
        x = BW * (k + .5) / n
        y = BH * .5
        on = k == cur
        past = k < cur
        a = ease((t - .1 - k * .08) / .3)
        sc = pop(min(1, (t - .5) / .4)) if on else 1
        r = (78 if on else 58) * sc
        if on:
            glow(c, x, y, 160, GOLD, .55)
        if k < n - 1:
            c.line([(x + 70, y), (BW * (k + 1.5) / n - 70, y)], col=A((200, 190, 170, 255), .5 * a), w=6, raw=True)
        c.ell(x, y, r, fill=A(GOLD if on else ((120, 160, 130, 255) if past else (90, 90, 104, 255)), a))
        c.text((x, y), str(k + 1), 44 if on else 34, col=A(INK if on else WHITE, a), f=UIB)
        if past:
            mark(c, "v", x + 46, y - 46, 20, 1, A(WHITE, a), w=6)
        c.text((x, y + 130), labs[k], 46 if on else 38, col=A(WHITE if on else DIM, a), f=GAE)


def m_two(c, t):
    """two sources: people (emotion) / places (stagnant). env TWX appear times"""
    tx = T("TWX", ".4,3.0")
    for k in range(2):
        a = ease((t - tx[k]) / .5)
        if a <= 0:
            continue
        x = BW * (.27 if k == 0 else .73)
        y = BH * .45
        c.rrect(x - 360, y - 260, x + 360, y + 300, 30, fill=A((60, 56, 64, 255), a * .85))
        if k == 0:
            for j, hx in enumerate((-110, 110)):
                c.ell(x + hx, y - 60, 70, fill=A(SKIN, a))
                c.rrect(x + hx - 90, y + 20, x + hx + 90, y + 160, 50, fill=A((120, 150, 200, 255) if j == 0 else (200, 150, 130, 255), a))
            ph = (t - tx[0]) % 2.2 / 2.2
            c.ell(x - 110 + 220 * ph, y - 160 - 30 * math.sin(ph * 3.14), 26, fill=A(FOG, a * (1 - ph)))
            c.text((x, y + 230), "사람에게서 옮아오는 감정", 46, col=A(WHITE, a), f=GAE)
        else:
            for j in range(6):
                bx = x - 250 + j * 100
                c.rrect(bx - 30, y - 40, bx + 30, y + 150, 20, fill=A((140, 140, 150, 255), a))
                c.ell(bx, y - 70, 26, fill=A((170, 170, 178, 255), a))
            glow(c, x, y + 20, 280, FOG, .6 * a)
            c.text((x, y + 230), "장소에 고여 있는 기운", 46, col=A(WHITE, a), f=GAE)


def face(c, x, y, r, smile, a=1.0, col=SKIN):
    c.ell(x, y, r, fill=A(col, a))
    for ex in (-.35, .35):
        c.ell(x + ex * r, y - .15 * r, r * .08, fill=A(INK, a))
    w = r * .45
    if smile >= 0:
        c.d.arc([*c.P(x - w, y - w * .2 - smile * 0), *c.P(x + w, y + w * (.2 + .6 * smile))], 20, 160, fill=A(INK, a), width=int(7 * SS))
    else:
        c.d.arc([*c.P(x - w, y + w * .5), *c.P(x + w, y + w * 1.2)], 200, 340, fill=A(INK, a), width=int(7 * SS))


def m_mimic(c, t):
    """left face smiles, right face copies 'in a blink'; then a sigh passes over. env MMX smile,copy,sigh times"""
    tx = T("MMX", ".6,1.4,4.2")
    lx, rx, y = BW * .26, BW * .74, BH * .45
    s0 = ease((t - tx[0]) / .4)
    s1 = ease((t - tx[1]) / .25)
    sg = ease((t - tx[2]) / .6)
    face(c, lx, y, 150, s0 * (1 - sg) - sg * .9)
    face(c, rx, y, 150, s1 * (1 - ease((t - tx[2] - .8) / .5)) - ease((t - tx[2] - .8) / .5) * .9)
    if tx[0] < t < tx[1] + .6:
        c.text((BW / 2, y - 40), "눈 깜빡할 사이", 56, col=GOLD, f=GAE, alpha=ease((t - tx[0] - .2) / .3) * (1 - ease((t - tx[1] - .3) / .3)))
        c.line([(lx + 190, y + 30), (rx - 190, y + 30)], frac=ease((t - tx[0] - .2) / .5), col=GOLD, w=8, seed=3)
    if t > tx[2]:
        u = ease((t - tx[2]) / 1.2)
        cx = lx + (rx - lx) * u
        for k in range(5):
            c.ell(cx - 40 + k * 22, y - 210 - 16 * math.sin(k + t * 3), 30, fill=A(FOG, .8))
        c.text((BW / 2, y + 260), E("MML", "한숨, 짜증, 불안도"), 54, col=A(GREY, 1), f=GAE, alpha=ease((t - tx[2] - .3) / .4))


def m_signal(c, t):
    """4-item checklist of signals. env SGL labels, SGX tick times, SGT title"""
    title(c, t, "SGT", "기운이 넘어오는 신호")
    labs = L("SGL", "나도 모르게 한숨|괜히 불안해짐|숨이 얕아짐|어깨가 올라감")
    tx = T("SGX", ".8,1.8,2.8,3.6")
    x0, w = BW / 2 - 420, 840
    for k, lb in enumerate(labs):
        y = BH * .22 + k * 150
        a = ease((t - tx[k] + .3) / .3)
        c.rrect(x0, y - 52, x0 + w, y + 52, 20, fill=A(PAPER, .92 * a))
        c.rrect(x0 + 30, y - 30, x0 + 90, y + 30, 8, outline=A(INK, a), w=5)
        mark(c, "v", x0 + 60, y, 26, ease((t - tx[k]) / .3), RED, w=8, seed=k)
        c.text((x0 + 130, y), lb, 50, col=A(INK, a), f=GAE, anchor="lm")


def footprint(c, x, y, s, a=1.0):
    c.d.ellipse([*c.P(x - 40 * s, y - 60 * s), *c.P(x + 40 * s, y + 80 * s)], fill=A(SKIN, a))
    for k, (dx, dy, r) in enumerate(((-34, -82, 15), (-10, -94, 13), (12, -92, 11), (30, -82, 10), (44, -66, 9))):
        c.ell(x + dx * s, y + dy * s, r * s, fill=A(SKIN, a))


def m_trio(c, t):
    """three quick moves: foot press, salt squeeze, long breath. env TRX appear times"""
    tx = T("TRX", ".4,1.4,2.4")
    labs = L("TRL", "발바닥 꾹|소금 한 번 쥐기|숨 길게 한 번")
    for k in range(3):
        a = ease((t - tx[k]) / .4)
        if a <= 0:
            continue
        x, y = BW * (k + .5) / 3, BH * .45
        sc = pop(min(1, (t - tx[k]) / .4))
        c.rrect(x - 240, y - 240, x + 240, y + 300, 30, fill=A((60, 56, 64, 255), .85 * a))
        if k == 0:
            footprint(c, x, y, 1.4 * sc, a)
            ripples(c, x, y + 120, (t - tx[k] - .3) % 1.6, col=GOLD, n=1, rmax=120)
        elif k == 1:
            c.rrect(x - 90 * sc, y - 70 * sc, x + 90 * sc, y + 70 * sc, 16, fill=A(WHITE, a))
            for j in range(14):
                c.ell(x - 60 + (j * 37) % 120, y - 40 + (j * 23) % 80, 7, fill=A((200, 200, 196, 255), a))
        else:
            ph = ((t - tx[k]) % 2.4) / 2.4
            for j in range(3):
                c.line([(x - 150, y - 40 + j * 40), (x + 150, y - 40 + j * 40 + 10 * math.sin(ph * 6 + j))], frac=min(1, ph * 1.5), col=A(SKY, a), w=8, seed=j)
        c.text((x, y + 220), labs[k], 48, col=A(WHITE, a), f=GAE)


def duck(c, x, y, s, flap, a=1.0, flip=1):
    c.d.ellipse([*c.P(x - 90 * s, y - 40 * s), *c.P(x + 90 * s, y + 50 * s)], fill=A(WHITE, a))
    hx = x + flip * 80 * s
    c.ell(hx, y - 70 * s, 38 * s, fill=A(WHITE, a))
    c.d.polygon([c.P(hx + flip * 30 * s, y - 76 * s), c.P(hx + flip * 74 * s, y - 66 * s), c.P(hx + flip * 30 * s, y - 56 * s)], fill=A((250, 170, 60, 255), a))
    c.ell(hx + flip * 10 * s, y - 80 * s, 6 * s, fill=A(INK, a))
    for side in (-1, 1):
        ang = (-60 if side < 0 else -120) + side * 0 + (40 * math.sin(flap)) * side
        L_ = 120 * s
        ex, ey = x + L_ * math.cos(math.radians(ang)), y - 10 * s + L_ * math.sin(math.radians(ang)) * .9
        c.d.polygon([c.P(x - 10 * s, y - 10 * s), c.P(ex, ey), c.P(x + 30 * s, y + 10 * s)], fill=A((236, 236, 232, 255), a))


def m_duck(c, t):
    """two ducks flap hard, droplets fly, then calm ripples. env DKF flap end, DKL label"""
    fe = float(E("DKF", "3.0"))
    for k, (x, fl) in enumerate(((BW * .38, 1), (BW * .62, -1))):
        y = BH * .5
        on = 1 if t < fe else max(0, 1 - (t - fe) / .5)
        duck(c, x, y + 6 * math.sin(t * 2 + k), 1.4, t * 18 * on + k, flip=fl)
        if on > 0:
            rnd = random.Random(int(t * 10) + k)
            for j in range(8):
                c.ell(x + rnd.uniform(-180, 180), y - rnd.uniform(40, 220), 7, fill=A(WATER, .8 * on))
    for q in range(4):
        u = ((t * .5) + q / 4) % 1
        c.d.ellipse([*c.P(BW / 2 - 200 - 400 * u, BH * .62 - 20 - 30 * u), *c.P(BW / 2 + 200 + 400 * u, BH * .62 + 20 + 30 * u)], outline=A(SKY, .6 * (1 - u)), width=int(5 * SS))
    if t > fe + .3:
        c.text((BW / 2, BH * .86), E("DKL", "털고 나면, 다시 평화롭게"), 58, col=WHITE, f=GAE, alpha=ease((t - fe - .3) / .5))


def m_shake(c, t):
    """body silhouette; shaking parts light up in order. env SHX times, SHL labels"""
    title(c, t, "SHT", "30초 온몸 털기")
    x, y, s = BW * .36, BH * .56, 1.1
    labs = L("SHL", "어깨 탁탁|손목 털털|팔 전체|다리 한 발씩|온몸 부르르")
    tx = T("SHX", ".6,2.0,3.2,4.4,5.8")
    cur = -1
    for k, tk in enumerate(tx):
        if t > tk:
            cur = k
    jit = 6 * math.sin(t * 40) if cur >= 0 else 0
    person(c, x + (jit if cur == 4 else 0), y, s)
    zones = [(y - 180 * s, 0), (y + 15 * s, 105), (y - 80 * s, 100), (y + 160 * s, 40), (y - 40 * s, 0)]
    if cur >= 0:
        zy, zx = zones[cur]
        for sd in ((-1, 1) if zx else (0,)):
            for q in range(3):
                xx = x + sd * (zx * s + 40 + q * 18) if zx else x + (q - 1) * 120 * s
                c.line([(xx - 10, zy - 30 + jit), (xx + 10, zy + 30 - jit)], col=GOLD, w=6, raw=True)
        if cur == 4:
            glow(c, x, y, 330, GOLD, .35)
    for k, lb in enumerate(labs):
        on = 1 if k == cur else (.55 if k < cur else .25)
        c.text((BW * .62, BH * .2 + k * 120), f"{k + 1}  {lb}", 50, col=A(GOLD if k == cur else WHITE, on), f=GAE, anchor="lm")


def m_foot(c, t):
    """foot basin with dissolving salt, 5-min ring. env FTS salt time, FTR ring time"""
    title(c, t, "FTT", "소금 족욕 5분")
    cx, cy = BW * .38, BH * .58
    c.d.ellipse([*c.P(cx - 330, cy - 90), *c.P(cx + 330, cy + 170)], fill=(150, 110, 76, 255))
    c.d.ellipse([*c.P(cx - 300, cy - 70), *c.P(cx + 300, cy + 120)], fill=A(WATER, .85))
    for dx in (-90, 90):
        c.d.ellipse([*c.P(cx + dx - 55, cy - 150), *c.P(cx + dx + 55, cy + 70)], fill=A(SKIN, .9))
    ts = float(E("FTS", ".8"))
    rnd = random.Random(2)
    for k in range(26):
        dl = rnd.uniform(0, .8)
        u = (t - ts - dl) / .7
        if u <= 0:
            continue
        x = cx + rnd.uniform(-220, 220)
        yy = cy - 300 + min(1, u) * 300
        a = 1 - ease((u - 1) / 1.5)
        if a > 0:
            c.ell(x, yy, 8, fill=A(SALTW, a))
    for k in range(3):
        u = ((t * .4) + k / 3) % 1
        c.d.arc([*c.P(cx - 40 * k - 20, cy - 220 - 120 * u), *c.P(cx + 40 * k + 20, cy - 120 - 120 * u)], 200, 340, fill=A(WHITE, .4 * (1 - u)), width=int(4 * SS))
    tr = float(E("FTR", "2.4"))
    if t > tr:
        rx, ry, rr = BW * .78, BH * .5, 150
        g = ease((t - tr) / 2.5)
        c.d.arc([*c.P(rx - rr, ry - rr), *c.P(rx + rr, ry + rr)], -90, -90 + 360 * g, fill=GOLD, width=int(22 * SS))
        c.text((rx, ry), "5분", 64, col=WHITE, f=GAE)


def m_note(c, t):
    """notepad: one line gets written (typing). env NTL lines, NTX times"""
    lines = L("NTL", "그 말을 듣고 서운했다|하고 싶은 말을 참았다")
    tx = T("NTX", ".8,3.2")
    x0, y0, x1, y1 = BW / 2 - 520, BH * .1, BW / 2 + 520, BH * .9
    fast_shadow(c, x0, y0, x1, y1)
    c.rrect(x0, y0, x1, y1, 16, fill=PAPER)
    c.rrect(x0, y0, x1, y0 + 70, 16, fill=(250, 210, 110, 255))
    for k in range(6):
        yy = y0 + 170 + k * 100
        c.line([(x0 + 60, yy + 30), (x1 - 60, yy + 30)], col=(200, 190, 170, 255), w=3, raw=True)
    c.text((x0 + 70, y0 + 130), E("NTH", "지금 남아 있는 마음 한 줄"), 40, col=GREY, f=GAE, anchor="lm")
    for k, ln in enumerate(lines):
        n = int(max(0, t - tx[k]) / .09)
        if n > 0:
            c.text((x0 + 80, y0 + 250 + k * 200), ln[:n], 64, col=INK, f=PEN, anchor="lm")
            if k > 0 or len(lines) == 1:
                pass
    if len(lines) > 1 and t > tx[1] - .2:
        c.text((x0 + 80, y0 + 250 + 100), "또는", 34, col=GREY, f=GAE, anchor="lm", alpha=ease((t - tx[1] + .2) / .3))


def m_cup(c, t):
    """bedside glass: salt pinch drops & dissolves; warning stamp. env CPS salt time, CPW stamp time"""
    title(c, t, "CPT", "")
    cx, cy = BW * .36, BH * .55
    ic_moon(c, BW * .12, BH * .16, 50, bg=(46, 41, 37, 255))
    c.rrect(cx - 360, cy + 190, cx + 360, cy + 220, 8, fill=(140, 100, 70, 255))
    c.d.polygon([c.P(cx - 120, cy - 220), c.P(cx + 120, cy - 220), c.P(cx + 95, cy + 190), c.P(cx - 95, cy + 190)], fill=(220, 235, 245, 90))
    c.d.polygon([c.P(cx - 112, cy - 120), c.P(cx + 112, cy - 120), c.P(cx + 95, cy + 186), c.P(cx - 95, cy + 186)], fill=A(WATER, .55))
    c.d.line([c.P(cx - 120, cy - 220), c.P(cx - 95, cy + 190)], fill=(255, 255, 255, 160), width=int(4 * SS))
    ts = float(E("CPS", ".8"))
    rnd = random.Random(3)
    for k in range(12):
        dl = rnd.uniform(0, .4)
        u = (t - ts - dl) / .6
        if u <= 0:
            continue
        x = cx + rnd.uniform(-50, 50)
        yy = cy - 360 + min(1, u) * (240 + rnd.uniform(0, 200))
        a = 1 - ease((u - 1) / 1.2)
        if a > 0:
            c.ell(x, yy, 7, fill=A(SALTW, a))
    glow(c, cx + 380, cy - 60, 140, GOLD, .5)
    tw = float(E("CPW", "2.6"))
    stamp(c, BW * .74, BH * .45, E("CPL", "마시지 마세요"), 64, (t - tw) / .35, col=RED, rot=-6)


def m_wind(c, t):
    """room with two opposite windows: air arrows flow across, haze pushed out. env WDT start"""
    title(c, t, "WDTT", "바람이 지나가는 길")
    x0, y0, x1, y1 = room(c, win2=True)
    t0 = float(E("WDT", ".6"))
    wy = (y0 + y1) / 2
    u0 = max(0, t - t0)
    for q in range(5):
        for j in range(4):
            ph = (u0 * .45 + j / 4) % 1
            px = x0 + (x1 - x0) * ph
            py = wy + (q - 2) * 60
            a = min(1, u0 / .6) * math.sin(ph * math.pi)
            c.line([(px - 60, py), (px, py)], col=A(SKY, .9 * a), w=7, raw=True)
            c.d.polygon([c.P(px, py - 14), c.P(px + 22, py), c.P(px, py + 14)], fill=A(SKY, .9 * a))
    fade = ease(u0 / 3.0)
    for k, (x, y) in enumerate(corners()):
        glow(c, x, y, 120, FOG, .7 * (1 - fade))


def m_shield(c, t):
    """warm hands sweep down; translucent layers wrap the body. env SDX sweep start, SDD sweep dur"""
    title(c, t, "SDT", "투명한 막 한 겹씩")
    x, y, s = BW / 2, BH * .58, 1.05
    t0, dd = float(E("SDX", ".6")), float(E("SDD", "3.0"))
    person(c, x, y, s)
    u = ease((t - t0) / dd)
    hy = y - 320 * s + u * 600 * s
    if 0 < u < 1:
        for sd in (-1, 1):
            c.ell(x + sd * 150 * s, hy, 34, fill=A(GOLD, .85))
            glow(c, x + sd * 150 * s, hy, 80, GOLD, .5)
    for k in range(3):
        lu = ease((t - t0 - dd * (k + 1) / 3.2) / .6)
        if lu > 0:
            rx, ry = 230 * s + k * 34, 360 * s + k * 30
            c.d.ellipse([*c.P(x - rx, y - 30 * s - ry), *c.P(x + rx, y - 30 * s + ry)], outline=A(SKY, .55 * lu), width=int(6 * SS))
            glow(c, x, y - 30 * s, rx * .9, SKY, .12 * lu)


def m_path(c, t):
    """recap path with N steps lighting in turn. env PTL labels, PTX times"""
    labs = L("PTL", "나가기 전|밖에서|문 앞|씻기|잠들기 전|아침")
    tx = T("PTX", ",".join(str(.6 + 1.6 * k) for k in range(len(labs))))
    n = len(labs)
    for k in range(18):
        u = k / 17
        col = (int(40 + 200 * u), int(46 + 150 * u), int(96 + 40 * u), 70)
        c.rrect(BW * u - 60, -40, BW * u + 60, BH + 40, 0, fill=col)
    pts = [(BW * (k + .5) / n, BH * (.58 + (.12 if k % 2 else -.06))) for k in range(n)]
    c.line([(-20, pts[0][1] + 40)] + pts + [(BW + 20, pts[-1][1] - 40)], col=(255, 255, 255, 80), w=10, seed=2)
    for k, (x, y) in enumerate(pts):
        on = ease((t - tx[k]) / .4)
        glow(c, x, y, 90, GOLD, .6 * on)
        c.ell(x, y, 44, fill=GOLD if on > .5 else (90, 90, 110, 255))
        c.text((x, y), str(k + 1), 30, col=INK if on > .5 else WHITE, f=UIB)
        sz = c.fit(labs[k], 40, BW / n - 10, GAE)
        c.text((x, y + (90 if k % 2 == 0 else -90)), labs[k], sz, col=WHITE, f=GAE, alpha=.35 + .65 * on)



# ---------------- EP056 modes (new name, rebirth ritual) ----------------
CANDLE = (255, 196, 110, 255)
INKB = (70, 110, 200, 255)


def candle(c, x, y, s, t, a=1.0, lit=1.0):
    """small candle; y = base"""
    c.rrect(x - 34 * s, y - 120 * s, x + 34 * s, y, 10 * s, fill=A(CREAM, a))
    c.line([(x, y - 120 * s), (x, y - 140 * s)], col=A(INK, a), w=4, raw=True)
    if lit > 0:
        fl = 1 + .08 * math.sin(t * 17) + .05 * math.sin(t * 29)
        glow(c, x, y - 170 * s, 260 * s, CANDLE, .55 * lit * a)
        pts = [(x + 22 * s * math.sin(u * math.pi) * (1 if k == 0 else -1), y - 140 * s - 70 * s * fl * u)
               for k in range(2) for u in ([i / 12 for i in range(13)] if k == 0 else [1 - i / 12 for i in range(13)])]
        c.d.polygon([c.P(px + 3 * s * math.sin(t * 11), py) for px, py in pts], fill=A((255, 220, 140, 255), lit * a))
        c.ell(x, y - 160 * s, 9 * s, fill=A(WHITE, lit * a))


def dark(c, v, col=(8, 8, 18)):
    if v <= 0:
        return
    lay = Image.new("RGBA", c.im.size, col + (int(235 * min(1, v)),))
    c.im.paste(lay, (0, 0), lay)
    c.d = ImageDraw.Draw(c.im, "RGBA")


def lamp(c, x, y, s, on, a=1.0):
    c.line([(x, y - 300 * s), (x, y - 120 * s)], col=A(GREY, a), w=5, raw=True)
    c.d.polygon([c.P(x - 70 * s, y - 40 * s), c.P(x + 70 * s, y - 40 * s), c.P(x + 40 * s, y - 120 * s), c.P(x - 40 * s, y - 120 * s)], fill=A((240, 230, 200, 255), a))
    if on > 0:
        glow(c, x, y + 40 * s, 230 * s, GOLD, .5 * on * a)


def m_lightdial(c, t):
    """room lights dim, one candle remains. env LDT title"""
    u = ease((t - 1.0) / 2.2)
    for k, x in enumerate((BW * .18, BW * .5, BW * .82)):
        lamp(c, x, BH * .32, .9, 1 - u)
    dark(c, u * .85)
    candle(c, BW / 2, BH * .80, 1.2, t, lit=ease((t - 2.2) / .8))
    # dimmer slider
    x0, x1, y = BW * .14, BW * .86, BH * .96
    c.rrect(x0, y - 10, x1, y + 10, 10, fill=A(WHITE, .35))
    kx = x1 - (x1 - x0) * u
    c.rrect(x0, y - 10, kx, y + 10, 10, fill=A(GOLD, .9))
    c.ell(kx, y, 26, fill=WHITE)
    c.text((BW / 2, BH * .05), E("LDT", "불은 끄고, 작은 불빛 하나만"), 56, col=GOLD, f=GAE, alpha=ease(t / .5))


def m_breath(c, t):
    """3 slow breaths with expanding circle"""
    n, per = 3, (SEC - 1.0) / 3
    k = min(n - 1, int(max(0, t - .5) / per))
    ph = ((t - .5) - k * per) / per if t > .5 else 0
    r = 120 + 190 * (math.sin(min(1, max(0, ph)) * math.pi))
    cx, cy = BW / 2, BH * .55
    glow(c, cx, cy, r * 1.5, SKY, .35)
    c.ell(cx, cy, r, fill=A((150, 196, 240, 255), .25), outline=A(WHITE, .8), w=5)
    c.text((cx, cy), str(k + 1), 120, col=WHITE, f=UIB, alpha=ease(t / .4))
    lab = "들이쉬고" if ph < .5 else "내쉬고"
    c.text((cx, BH * .06), lab, 64, col=GOLD, f=GAE, alpha=ease(t / .4))
    for q in range(n):
        c.ell(cx + (q - 1) * 70, BH * .97, 16, fill=GOLD if q <= k else A(WHITE, .3))


def m_threshold(c, t):
    """glowing line between old self and new self, a figure steps across"""
    cx = BW / 2
    a = ease((t - .3) / .8)
    glow(c, cx, BH * .5, 300, GOLD, .45 * a)
    c.rrect(cx - 6, BH * .5 - BH * .42 * a - 1, cx + 6, BH * .5 + BH * .42 * a + 1, 6, fill=A(GOLD, a))
    c.text((BW * .23, BH * .08), "예전의 나", 54, col=A(GREY, 1), f=GAE, alpha=ease((t - .6) / .5))
    c.text((BW * .77, BH * .08), "새로운 나", 54, col=GOLD, f=GAE, alpha=ease((t - .9) / .5))
    w = ease((t - 1.6) / 2.4)
    x = BW * .23 + (BW * .77 - BW * .23) * w
    col = tuple(int(GREY[i] + (GOLD[i] - GREY[i]) * ease((w - .45) / .2)) for i in range(3)) + (255,)
    person(c, x, BH * .58, .55, col=col, glowa=.5 * ease((w - .5) / .3))


def glass(c, x, y, s, lvl=1.0, a=1.0):
    """glass; y = bottom"""
    gw, gh = 170 * s, 300 * s
    if lvl > 0:
        top = y - gh * .85 * lvl
        c.d.polygon([c.P(x - gw / 2 + 8 * s + (1 - lvl) * 10 * s, top), c.P(x + gw / 2 - 8 * s - (1 - lvl) * 10 * s, top),
                     c.P(x + gw / 2 * .82, y - 8 * s), c.P(x - gw / 2 * .82, y - 8 * s)], fill=A((120, 180, 230, 150), a))
    c.line([(x - gw / 2, y - gh), (x - gw / 2 * .82, y), (x + gw / 2 * .82, y), (x + gw / 2, y - gh)], col=A(WHITE, .9 * a), w=6, raw=True)


def m_dissolve(c, t):
    """old words fall into the glass and dissolve. env DSW words"""
    words = E("DSW", "나는 원래 이래")
    gx, gy, s = BW / 2, BH * .95, 1.5
    glass(c, gx, gy, s)
    chars = list(words)
    n = len(chars)
    for i, ch in enumerate(chars):
        if ch == " ":
            continue
        x0 = BW / 2 + (i - (n - 1) / 2) * 62
        u = ease((t - .8 - i * .06) / 1.2)
        rnd = random.Random(i)
        x = x0 + (gx + rnd.uniform(-50, 50) - x0) * u
        y = BH * .18 + (gy - 160 - BH * .18) * u
        d = ease((t - 2.3 - i * .05) / 1.6)
        if d > 0:
            x += rnd.uniform(-70, 70) * d
            y += rnd.uniform(-60, 40) * d
        al = 1 - d
        sz = 64 * (1 + .6 * d)
        if al > 0:
            c.text((x, y), ch, sz, col=A(INKB if u > .9 else WHITE, al), f=GAE)
            if d > 0:
                glow(c, x, y, 70, INKB, .35 * d * (1 - d) * 3)
    c.text((BW / 2, BH * .04), "예전의 말은, 물에 풀어 보내요", 52, col=GOLD, f=GAE, alpha=ease((t - 2.6) / .6))


def m_breathname(c, t):
    """breath particles reach the paper, letters of the new name light up. env BNN name"""
    nm = E("BNN", "새 이름")
    px0, px1, py0, py1 = BW * .12, BW * .88, BH * .22, BH * .92
    fast_shadow(c, px0, py0, px1, py1, 8)
    c.rrect(px0, py0, px1, py1, 8, fill=PAPER)
    for k in range(3):
        c.line([(px0 + 60, py0 + 330 + k * 50), (px1 - 60, py0 + 330 + k * 50)], col=A(GREY, .4), w=3, raw=True)
    # breath wisps from left
    for q in range(14):
        u = ((t - .4) * .7 - q * .07) % 1.4
        if 0 < u < 1 and t > .4 and t < SEC - 1.2:
            x = -40 + (BW * .5 + 40) * u
            y = BH * .45 + 50 * math.sin(u * 7 + q) + (q % 5 - 2) * 18
            c.ell(x, y, 9 * (1 - u * .5), fill=A(SKY, .7 * math.sin(u * math.pi)))
    n = len(nm)
    k = 0
    for i, ch in enumerate(nm):
        if ch == " ":
            continue
        on = ease((t - 1.4 - k * .45) / .5)
        k += 1
        x = BW / 2 + (i - (n - 1) / 2) * 130
        y = py0 + 190
        if on > 0:
            glow(c, x, y, 110, GOLD, .45 * on)
        c.text((x, y), ch, 110, col=A((214, 120, 40, 255) if on > .5 else (170, 160, 150, 255), 1), f=GAE, scale=1 + .15 * (1 - pop(on)) if on < 1 else 1)
    c.text((BW / 2, BH * .07), "숨을 불어 넣으면, 이름이 깨어나요", 50, col=GOLD, f=GAE, alpha=ease((t - 2.5) / .6))


def m_lighton(c, t):
    """switch click, room fills with warm light"""
    on = ease((t - 1.2) / .9)
    if on > 0:
        lay = Image.new("RGBA", c.im.size, (255, 196, 120, int(150 * on)))
        c.im.paste(lay, (0, 0), lay); c.d = ImageDraw.Draw(c.im, "RGBA")
        glow(c, BW / 2, BH * .45, 520, GOLD, .7 * on)
    dark(c, .6 * (1 - on))
    sx, sy = BW / 2, BH * .42
    c.rrect(sx - 90, sy - 140, sx + 90, sy + 140, 22, fill=A(WHITE, .95))
    ky = sy + 50 - 100 * ease((t - 1.0) / .2)
    c.rrect(sx - 40, ky - 45, sx + 40, ky + 45, 14, fill=(225, 220, 210, 255))
    ripples(c, sx, sy, t - 1.15, col=GOLD, n=3, rmax=260, dur=.9)
    c.text((BW / 2, BH * .86), E("LOT", "이제, 새 이름의 나"), 70, col=A(INK if on > .5 else WHITE, 1), f=GAE, alpha=ease((t - 1.8) / .6))


def crown(c, x, y, s, a=1.0):
    c.d.polygon([c.P(x - 90 * s, y + 40 * s), c.P(x - 90 * s, y - 40 * s), c.P(x - 45 * s, y), c.P(x, y - 70 * s), c.P(x + 45 * s, y), c.P(x + 90 * s, y - 40 * s), c.P(x + 90 * s, y + 40 * s)], fill=A(GOLD, a))


def beads(c, x, y, s, a=1.0):
    for k in range(18):
        ang = k / 18 * 6.283
        c.ell(x + 80 * s * math.cos(ang), y + 70 * s * math.sin(ang), 13 * s, fill=A((150, 100, 70, 255), a))
    c.ell(x, y + 92 * s, 18 * s, fill=A((150, 100, 70, 255), a))


def m_namecards(c, t):
    """two cards (crown / beads) flip from old name to new name"""
    for k, (cx, ic, lab) in enumerate(((BW * .27, crown, "교황"), (BW * .73, beads, "스님"))):
        st = 1.4 + k * .5
        f = (t - st) / .6
        sx = abs(math.cos(min(1, max(0, f)) * math.pi)) if 0 < f < 1 else 1
        side = f >= .5
        w, h = 190 * max(.04, sx), 280
        y = BH * .52
        fast_shadow(c, cx - w, y - h, cx + w, y + h, 24)
        c.rrect(cx - w, y - h, cx + w, y + h, 24, fill=GOLD if side else CREAM)
        if sx > .3:
            if side:
                c.ell(cx, y - 90, 120 * sx, fill=A(WHITE, .9))
            ic(c, cx, y - 90, .9 * sx)
            c.text((cx, y + 70), lab, 54, col=INK, f=GAE, scale=sx)
            c.text((cx, y + 170), "새 이름" if side else "원래 이름", 50, col=RED if side else GREY, f=GAE, scale=sx)
        if side:
            glow(c, cx, y, 200, GOLD, .3 * ease(f - .5))
    c.text((BW / 2, BH * .05), "다시 태어날 땐, 이름부터", 56, col=GOLD, f=GAE, alpha=ease((t - 2.4) / .6))


def m_notepad(c, t):
    """memo pad with typed sentences. env NPL lines, NPX start times"""
    lines = L("NPL", "1. 나는 싫은 건 싫다고 말하는 사람|2. 나는 내 생각을 자신 있게 말하는 사람|3. 나는 끌리는 일에 시간을 쓰는 사람")
    tx = T("NPX", "0.6,2.0,3.4")
    x0, y0, x1, y1 = 30, 40, BW - 30, BH - 20
    fast_shadow(c, x0, y0, x1, y1, 14)
    c.rrect(x0, y0, x1, y1, 14, fill=(255, 241, 170, 255))
    c.rrect(x0, y0, x1, y0 + 80, 14, fill=(255, 214, 90, 255))
    c.text((BW / 2, y0 + 40), "새로 태어날 나", 46, col=INK, f=UIB)
    for k, ln in enumerate(lines):
        y = y0 + 170 + k * 170
        c.line([(x0 + 40, y + 50), (x1 - 40, y + 50)], col=A(GREY, .5), w=3, raw=True)
        fr = (t - tx[k]) / 1.2
        sz = c.fit(ln, 52, x1 - x0 - 100, PEN)
        c.text((x0 + 50, y), ln, sz, col=INK, f=PEN, frac=fr, anchor="lm")


def m_cards(c, t):
    """3 cards flip to feeling words, last one glows. env CDW words, CDP pick index"""
    ws = L("CDW", "단단함|자유|빛")
    pick = int(E("CDP", "2"))
    for k, wd in enumerate(ws):
        cx = BW * (.18 + .32 * k)
        st = .6 + k * .5
        f = (t - st) / .5
        sx = abs(math.cos(min(1, max(0, f)) * math.pi)) if 0 < f < 1 else 1
        side = f >= .5
        sel = ease((t - 2.6) / .5) if k == pick else 0
        lift = 70 * sel
        y = BH * .55 - lift
        w, h = 140 * max(.04, sx) * (1 + .05 * sel), 230 * (1 + .05 * sel)
        if sel > 0:
            glow(c, cx, y, 260, GOLD, .6 * sel)
        fast_shadow(c, cx - w, y - h, cx + w, y + h, 20)
        c.rrect(cx - w, y - h, cx + w, y + h, 20, fill=CREAM if side else (90, 80, 140, 255))
        if not side and sx > .3:
            c.text((cx, y), "?", 90, col=GOLD, f=GAE, scale=sx)
        if side and sx > .3:
            c.text((cx, y), wd, c.fit(wd, 84, 230, GAE), col=INK, f=GAE, scale=sx)
        if k != pick and sel > 0:
            c.rrect(cx - w, y - h, cx + w, y + h, 20, fill=A((10, 10, 20, 255), .45 * sel))
    c.text((BW / 2, BH * .05), "느낌 한 단어를 골라요", 56, col=GOLD, f=GAE, alpha=ease(t / .5))


def m_luxmorph(c, t):
    """빛 -> LUX -> LUXIA"""
    cx, cy = BW / 2, BH * .52
    lx = T("LXT", "0.4,2.0,3.6")
    st = [(lx[0], "빛", GAE, 200), (lx[1], "LUX", UIB, 170), (lx[2], "LUXIA", UIB, 160)]
    for i, (t0, w, f, sz) in enumerate(st):
        t1 = st[i + 1][0] if i + 1 < len(st) else 99
        a = ease((t - t0) / .5) * (1 - ease((t - t1 + .2) / .4))
        if a > 0:
            sc = 1 + .25 * (1 - pop(min(1, (t - t0) / .5)))
            if i == 2:
                glow(c, cx, cy, 380, GOLD, .6 * a)
            c.text((cx, cy), w, sz, col=A(GOLD if i == 2 else WHITE, a), f=f, scale=sc)
    sub = "빛" if t < lx[1] else ("라틴어로 '빛'" if t < lx[2] else "나만의 새 이름")
    c.text((cx, BH * .86), sub, 54, col=CYEL, f=GAE, alpha=ease((t - .6) / .4))
    if t > lx[2]:
        rnd = random.Random(3)
        for q in range(16):
            u = ((t - lx[2]) * .8 + rnd.random()) % 1
            ang = rnd.uniform(0, 6.28)
            r = 200 + 260 * u
            c.ell(cx + r * math.cos(ang), cy + r * .6 * math.sin(ang), 8 * (1 - u), fill=A(GOLD, 1 - u))


def m_mood(c, t):
    """call the name silently -> mood gauge rises. env MDN name"""
    nm = E("MDN", "룩시아")
    v = .12 + .8 * ease((t - 1.4) / 1.8)
    gauge(c, BW / 2, BH * .84, 290, v, "그저 그래", "기분 좋아", (150, 142, 132), (255, 206, 84))
    bubble(c, BW / 2, BH * .08, f"(속으로) {nm}…", 56, a=ease((t - .4) / .5))
    if v > .8:
        c.text((BW / 2, BH * .30), "이 이름이에요", 62, col=GOLD, f=GAE, alpha=ease((t - 3.3) / .5))


def hand(c, x, y, s, close, a=1.0):
    """simple front hand icon; close 0 open -> 1 fist"""
    cc = A(SKIN, a)
    c.rrect(x - 85 * s, y - 70 * s, x + 85 * s, y + 90 * s, 50 * s, fill=cc)
    for k in range(4):
        fx = x - 64 * s + k * 43 * s
        ln = (150 - (abs(k - 1.5) * 20)) * s * (1 - .72 * close)
        c.rrect(fx - 19 * s, y - 70 * s - ln, fx + 19 * s, y - 40 * s, 19 * s, fill=cc)
        if close > .5:
            c.line([(fx - 14 * s, y - 50 * s), (fx + 14 * s, y - 50 * s)], col=A((210, 170, 140, 255), a), w=4, raw=True)
    if close < .5:
        c.line([(x - 70 * s, y + 40 * s), (x - 150 * s, y - 40 * s)], col=cc, w=int(40 * s), raw=True)
        c.ell(x - 150 * s, y - 40 * s, 20 * s, fill=cc)
    else:
        c.rrect(x - 95 * s, y - 40 * s, x + 30 * s, y + 4 * s, 22 * s, fill=A((240, 200, 168, 255), a))


def m_hand(c, t):
    """hand closes gently (pulse) -> question bubble. env HDQ"""
    cl = ease((t - .8) / .5)
    s = 1.3 * (1 + .05 * math.sin(max(0, t - 1.3) * 6) * ease((t - 1.3) / .3))
    hand(c, BW / 2, BH * .66, s, cl)
    if cl > .9:
        ripples(c, BW / 2, BH * .62, t - 1.3, col=GOLD, n=3, rmax=300, dur=1.0)
        ripples(c, BW / 2, BH * .62, t - 2.6, col=GOLD, n=2, rmax=300, dur=1.0)
    bubble(c, BW / 2, BH * .14, E("HDQ", "이 이름의 나라면, 지금 뭘 고를까?"), 50, a=ease((t - 1.8) / .5))


MODES = {"lightdial": m_lightdial, "breath": m_breath, "threshold": m_threshold, "dissolve": m_dissolve,
         "breathname": m_breathname, "lighton": m_lighton, "namecards": m_namecards, "notepad": m_notepad,
         "cards": m_cards, "luxmorph": m_luxmorph, "mood": m_mood, "hand": m_hand}


def m_labels(c, t):
    """names we call ourselves stick on a figure, then a repeat loop. env LBL"""
    labs = L("LBL", "나는 원래 이래|나는 늘 이 모양이야|또 참는 사람|또 미루는 사람")
    cx, cy = BW / 2, BH * .56
    person(c, cx, cy, .9 if not VERT else .7, col=(150, 142, 132, 255))
    pos = [(-.30, -.30), (.30, -.22), (-.32, .18), (.31, .26)]
    for k, lb in enumerate(labs):
        u = ease((t - .5 - k * .55) / .4)
        if u <= 0:
            continue
        px, py = cx + pos[k % 4][0] * BW, cy + pos[k % 4][1] * BH
        w = c.tw(lb, 46, GAE) + 50
        sc = pop(u)
        fast_shadow(c, px - w / 2, py - 40, px + w / 2, py + 40, 8)
        c.rrect(px - w / 2 * sc, py - 40 * sc, px + w / 2 * sc, py + 40 * sc, 8, fill=NOTEY)
        c.text((px, py), lb, 46, col=INK, f=GAE, scale=sc)
    lu = ease((t - 3.0) / .8)
    if lu > 0:
        r = 140 if VERT else 120
        ang0 = t * 2.2
        pts = [(cx + r * 2.2 * math.cos(ang0 + a * 5.5 * lu), cy - 300 * (.7 if VERT else .9) + r * .35 * math.sin(ang0 + a * 5.5 * lu)) for a in [i / 40 for i in range(41)]]
        c.line(pts, col=A(RED, .9), w=7, raw=True)
        c.text((cx, BH * .04), "그래서 같은 일이 반복돼요", 56, col=CPINK, f=GAE, alpha=lu)


def m_fork(c, t):
    """karma: the worn path vs the path never chosen"""
    a = ease((t - .2) / .6)
    bx, by = BW / 2, BH * .95
    jx, jy = BW / 2, BH * .55
    c.line([(bx, by), (jx, jy)], col=A((170, 160, 150, 255), a), w=46, raw=True)
    u1 = ease((t - .8) / .8)
    c.line([(jx, jy), (jx - BW * .25 * u1, jy - BH * .36 * u1)], col=A((170, 160, 150, 255), a), w=46, raw=True)
    for k in range(5):
        fx = bx + (jx - bx) * (k / 5) + (k % 2) * 14 - 7
        fy = by + (jy - by) * (k / 5)
        c.ell(fx, fy, 9, fill=A((120, 110, 100, 255), a))
    u2 = ease((t - 1.8) / .9)
    if u2 > 0:
        ex, ey = jx + BW * .25 * u2, jy - BH * .36 * u2
        glow(c, ex, ey, 200, GOLD, .55 * u2)
        c.line([(jx, jy), (ex, ey)], col=A(GOLD, .95), w=46, raw=True)
    fk = L("FKL", "늘 고르던 길|아직 안 골라 본 길")
    c.text((BW * .25, BH * .08), fk[0], 50, col=A((190, 180, 170, 255), 1), f=GAE, alpha=u1)
    c.text((BW * .75, BH * .08), fk[1], 50, col=GOLD, f=GAE, alpha=u2)
    c.text((BW / 2, BH * .99), E("FKT", "카르마는 벌이 아니에요"), 60, col=WHITE, f=GAE, alpha=ease((t - 2.6) / .6))


def m_newgame(c, t):
    """game character select: old self -> new name, new game"""
    c.text((BW / 2, BH * .0), "캐릭터 선택", 56, col=CYEL, f=UIB, alpha=ease(t / .4))
    sel = ease((t - 1.6) / .4)
    for k, (cx, lab, sub, col) in enumerate(((BW * .3, "예전의 나", "늘 참는 사람", GREY), (BW * .7, "새 이름", "새로 태어난 나", GOLD))):
        on = sel if k == 1 else 1 - sel
        w, h = (190, 300) if not VERT else (180, 290)
        y = BH * .47
        if k == 1 and on > 0:
            glow(c, cx, y, 300, GOLD, .5 * on)
        c.rrect(cx - w, y - h, cx + w, y + h, 26, fill=(40, 38, 60, 255), outline=A(col, .4 + .6 * on), w=4 + 6 * on)
        person(c, cx, y - 20, .55, col=col)
        c.text((cx, y + 200), lab, 50, col=col, f=GAE)
        c.text((cx, y + 255), sub, 36, col=A(WHITE, .7), f=GAE)
    cx = BW * .3 + BW * .4 * sel
    c.d.polygon([c.P(cx, BH * .47 - 320), c.P(cx - 26, BH * .47 - 360), c.P(cx + 26, BH * .47 - 360)], fill=WHITE)
    b = ease((t - 2.6) / .4)
    if b > 0:
        blink = .6 + .4 * math.sin(t * 8)
        c.rrect(BW / 2 - 170, BH * 1.0 - 40, BW / 2 + 170, BH * 1.0 + 40, 40, fill=A(GOLD, b * blink))
        c.text((BW / 2, BH * 1.0), "새 판 시작", 46, col=INK, f=UIB, alpha=b)


def pen_ic(c, x, y, s, a=1.0, ang=-0.6):
    ca, sa = math.cos(ang), math.sin(ang)
    P = lambda u, v: c.P(x + u * ca - v * sa, y + u * sa + v * ca)
    c.d.polygon([P(-110 * s, -12 * s), P(80 * s, -12 * s), P(80 * s, 12 * s), P(-110 * s, 12 * s)], fill=A((60, 70, 110, 255), a))
    c.d.polygon([P(80 * s, -12 * s), P(118 * s, 0), P(80 * s, 12 * s)], fill=A(CREAM, a))


def m_props(c, t):
    """paper x2, pen, glass of water pop in; then their roles"""
    items = [(.2, "종이 두 장"), (.5, "펜 하나"), (.8, "물 한 컵")]
    y = BH * .55
    for k, (fx, lab) in enumerate(items):
        u = ease((t - .4 - k * .5) / .4)
        if u <= 0:
            continue
        x = BW * fx
        sc = pop(u)
        if k == 0:
            for q in range(2):
                c.rrect(x - 90 * sc + q * 24, y - 130 * sc + q * 18, x + 90 * sc + q * 24, y + 110 * sc + q * 18, 6, fill=PAPER if q else CREAM)
        elif k == 1:
            pen_ic(c, x, y, 1.1 * sc)
        else:
            glass(c, x, y + 130 * sc, 1.1 * sc)
        c.text((x, y + 220), lab, 50, col=WHITE, f=GAE, alpha=u)
    r = ease((t - 2.4) / .5)
    if r > 0:
        c.text((BW * .8, y - 230), "예전의 나를 데려가요", 42, col=SKY, f=GAE, alpha=r)
        c.text((BW / 2, BH * .04), "그리고 숨결은, 새 이름을 깨워요", 54, col=GOLD, f=GAE, alpha=ease((t - 3.2) / .5))


def m_choice(c, t):
    """share the name or keep it: both are fine"""
    c.text((BW / 2, BH * .04), "알릴까, 간직할까", 60, col=GOLD, f=GAE, alpha=ease(t / .4))
    for k, (cx, ic, lab, sub) in enumerate(((BW * .28, "mic", "세상에 알리기", "무대 이름 · 브랜드 이름"), (BW * .72, "lock", "나만 간직하기", "처음엔 이쪽을 추천"))):
        u = ease((t - .6 - k * .6) / .4)
        if u <= 0:
            continue
        y = BH * .52
        w, h = 260, 260
        if k == 1:
            glow(c, cx, y, 280, GOLD, .4 * ease((t - 2.6) / .5))
        fast_shadow(c, cx - w, y - h, cx + w, y + h, 26)
        c.rrect(cx - w, y - h, cx + w, y + h, 26, fill=CREAM)
        if ic == "mic":
            c.rrect(cx - 34, y - 190, cx + 34, y - 80, 34, fill=INK)
            c.line([(cx, y - 80), (cx, y - 30)], col=INK, w=8, raw=True)
            c.line([(cx - 50, y - 30), (cx + 50, y - 30)], col=INK, w=8, raw=True)
        else:
            c.d.arc([*c.P(cx - 46, y - 200), *c.P(cx + 46, y - 110)], 180, 360, fill=INK, width=int(14 * SS))
            c.rrect(cx - 70, y - 160, cx + 70, y - 40, 14, fill=GOLD)
            c.ell(cx, y - 100, 14, fill=INK)
        c.text((cx, y + 60), lab, 56, col=INK, f=GAE)
        c.text((cx, y + 150), sub, 40, col=RED if k == 1 else GREY, f=GAE)
    c.text((BW / 2, BH * .52), "or", 50, col=A(WHITE, .6), f=UIB, alpha=ease((t - 1.4) / .4))


MODES.update({"labels": m_labels, "fork": m_fork, "newgame": m_newgame, "props": m_props, "choice": m_choice})


# ---------------- EP057 modes (cutting the invisible cord) ----------------
REDT = (226, 58, 62, 255)
HEART = (240, 120, 140, 255)


def titl(c, t, txt, t0=0.0, y=None, col=GOLD, sz=58):
    if txt:
        c.text((BW / 2, BH * .04 if y is None else y), txt, sz, col=col, f=GAE, alpha=ease((t - t0) / .5))


def m_balloon(c, t):
    """'잊어야지' thought balloon grows the more it is pushed"""
    cx, cy = BW / 2, BH * .78
    person(c, cx, cy, .55 if VERT else .6, col=(150, 142, 132, 255))
    hy = cy - 300 * (.55 if VERT else .6)
    n = 0
    for k, tk in enumerate((1.0, 1.9, 2.8)):
        n += ease((t - tk) / .4)
    r = 90 + 55 * n + 6 * math.sin(t * 5)
    by = hy - 80 - r
    for q, (dx, dy, rr) in enumerate(((-20, 40, 12), (-10, 70, 18))):
        c.ell(cx + dx, hy - dy + 30, rr, fill=A(WHITE, .9))
    c.ell(cx, by, r, fill=A(WHITE, .95))
    c.text((cx, by), "잊어야지", 50 + 14 * n, col=INK, f=GAE)
    for k, tk in enumerate((1.0, 1.9, 2.8)):
        u = (t - tk) / .5
        if 0 < u < 1:
            hx = cx + r + 60 - 40 * math.sin(u * math.pi)
            c.rrect(hx - 30, by - 40, hx + 30, by + 40, 20, fill=SKIN)
            c.text((hx + 70, by - 60), "꾹!", 46, col=RED, f=GAE, alpha=1 - u)
    titl(c, t, "누를수록 커져요", 3.2, y=BH * .99, col=CPINK)


def m_spring(c, t):
    """hand presses a spring down, it trembles storing force"""
    cx, by = BW / 2, BH * .92
    p = ease((t - .5) / 1.0)
    top = BH * .25 + BH * .35 * p
    shake = 6 * math.sin(t * 40) * ease((t - 1.5) / .4)
    pts = []
    n = 9
    for k in range(n * 2 + 1):
        y = by - (by - top) * k / (n * 2)
        x = cx + (90 if k % 2 else -90) + shake
        pts.append((x, y))
    c.line(pts, col=A((200, 205, 215, 255), 1), w=12, raw=True)
    c.rrect(cx - 140, by, cx + 140, by + 24, 10, fill=GREY)
    c.rrect(cx - 130 + shake, top - 30, cx + 130 + shake, top, 10, fill=GREY)
    c.rrect(cx - 70 + shake, top - 160, cx + 70 + shake, top - 30, 40, fill=SKIN)
    if t > 1.6:
        c.text((cx + 260, top + 40), "감정", 54, col=CPINK, f=GAE, alpha=ease((t - 1.6) / .4))
        for q in range(4):
            a = ease((t - 1.8 - q * .1) / .3)
            ang = -0.6 + q * .4
            c.line([(cx + 170 * math.cos(ang) + 120, top + 100 + 60 * math.sin(ang)), (cx + 230 * math.cos(ang) + 120, top + 100 + 90 * math.sin(ang))], col=A(CYEL, a), w=6, raw=True)
    titl(c, t, "사라지지 않고, 안에 남아요", 2.2)


def m_ball(c, t):
    """ball pushed under water pops up the moment the hand lets go"""
    wy = BH * .45
    c.rrect(-40, wy, BW + 40, BH + 60, 0, fill=(70, 130, 190, 200))
    for k in range(5):
        x0 = (t * 80 + k * 260) % (BW + 200) - 100
        c.line([(x0 + u * 12, wy + 6 * math.sin(u * .5 + t * 3)) for u in range(0, 18)], col=A(WHITE, .5), w=4, raw=True)
    cx = BW / 2
    push = ease((t - .3) / .8)
    rel = (t - 2.0)
    if rel < 0:
        y = wy - 40 + 280 * push
    else:
        u = min(1, rel / .5)
        y = wy + 240 - (wy + 240 - (wy - 230)) * (1 - (1 - u) ** 2) if rel < .5 else wy - 230 + 190 * ease((rel - .5) / .6)
    r = 95
    c.ell(cx, y, r, fill=(250, 210, 90, 255))
    c.d.chord([*c.P(cx - r, y - r), *c.P(cx + r, y + r)], 200, 340, fill=(230, 90, 80, 255))
    if rel < 0:
        c.rrect(cx - 60, y - r - 130, cx + 60, y - r + 4, 40, fill=SKIN)
    else:
        ripples(c, cx, wy, rel, col=WHITE, n=3, rmax=260, dur=.9)
        c.text((cx + 230, wy - 200), "퐁!", 80, col=CYEL, f=GAE, alpha=ease(rel / .2) * (1 - ease((rel - 1.2) / .4)))
    titl(c, t, "밀어낼수록, 더 튀어나와요", 2.4)


def clockface(c, cx, cy, r, frac, lab, col=GOLD, a=1.0):
    c.ell(cx, cy, r, fill=A((40, 40, 60, 255), a), outline=A(WHITE, .8 * a), w=6)
    if frac > 0:
        c.d.pieslice([*c.P(cx - r + 14, cy - r + 14), *c.P(cx + r - 14, cy + r - 14)], -90, -90 + 360 * frac, fill=A(col, .85 * a))
    c.ell(cx, cy, r * .62, fill=A((40, 40, 60, 255), a))
    c.text((cx, cy), lab, 72, col=A(WHITE, a), f=UIB)


def m_timer10(c, t):
    """arrow flips to 'opposite', 10:00 timer starts"""
    f = ease((t - .3) / .6)
    ax = BW / 2
    ang = math.pi * f
    L_ = 220
    p0 = (ax - L_ * math.cos(ang), BH * .16)
    p1 = (ax + L_ * math.cos(ang), BH * .16)
    c.line([p0, p1], col=CPINK if f < .5 else MINT, w=14, raw=True)
    tip = p1
    d = 1 if math.cos(ang) >= 0 else -1
    c.d.polygon([c.P(tip[0], tip[1]), c.P(tip[0] - 40 * d, tip[1] - 30), c.P(tip[0] - 40 * d, tip[1] + 30)], fill=CPINK if f < .5 else MINT)
    c.text((ax, BH * .16 - 70), "밀어내기" if f < .5 else "제대로 느끼기", 50, col=CPINK if f < .5 else MINT, f=GAE)
    run_ = ease((t - 1.3) / .5)
    sec = max(0, 600 - max(0, t - 1.6) * 30)
    clockface(c, BW / 2, BH * .63, 230, (600 - sec) / 600 if t > 1.6 else 0, f"{int(sec // 60):02d}:{int(sec % 60):02d}", MINT, a=max(.2, run_))


def m_tags(c, t):
    """emotion name tags stick onto a heart"""
    cx, cy = BW / 2, BH * .56
    s = 1.0 + .03 * math.sin(t * 4)
    pts = []
    for k in range(61):
        u = k / 60 * 2 * math.pi
        x = 16 * math.sin(u) ** 3
        y = -(13 * math.cos(u) - 5 * math.cos(2 * u) - 2 * math.cos(3 * u) - math.cos(4 * u))
        pts.append(c.P(cx + x * 14 * s, cy + y * 14 * s))
    c.d.polygon(pts, fill=HEART)
    tags = L("TGL", "서운함|화남|그리움")
    pos = [(-.26, -.28), (.27, -.08), (-.16, .26)]
    tx = T("TGX", "0.5,1.4,2.3")
    for k, tg in enumerate(tags):
        u = ease((t - tx[k]) / .35)
        if u <= 0:
            continue
        px, py = cx + pos[k][0] * BW, cy + pos[k][1] * BH
        sc = pop(u)
        w = c.tw(tg, 52, GAE) + 70
        fast_shadow(c, px - w / 2, py - 45, px + w / 2, py + 45, 10)
        c.rrect(px - w / 2 * sc, py - 45 * sc, px + w / 2 * sc, py + 45 * sc, 12, fill=CREAM)
        c.ell(px - w / 2 * sc + 26, py, 9, fill=GREY)
        c.text((px + 10, py), tg, 52, col=INK, f=GAE, scale=sc)
    titl(c, t, "감정에 이름 붙이기", 0.0)


def m_wave(c, t):
    """emotion wave rises high then settles"""
    y0 = BH * .62
    c.line([(0, y0), (BW, y0)], col=A(WHITE, .25), w=3, raw=True)
    prog = min(1, t / max(.1, SEC * .8 * float(E("SPEED", 1))))
    n = 140
    pts = []
    for k in range(n + 1):
        x = BW * k / n
        u = k / n
        if u > prog:
            break
        env = math.exp(-((u - .28) / .16) ** 2) * 1.0 + .12
        env = env if u > .28 else min(env, .12 + u * 3.2)
        y = y0 - (BH * .42) * env * math.sin(u * 22) ** 2
        pts.append((x, y))
    if len(pts) > 1:
        c.line(pts, col=SKY, w=8, raw=True)
        glow(c, pts[-1][0], pts[-1][1], 60, SKY, .6)
    c.text((BW * .28, BH * .08), "감정이 차오르고", 46, col=CPINK, f=GAE, alpha=ease((t - .8) / .4))
    c.text((BW * .75, BH * .40), "천천히 잔잔해져요", 46, col=MINT, f=GAE, alpha=ease((t - 2.6) / .4))


def m_timer3(c, t):
    """10:00 softly shrinks to 3:00 then '충분해요' stamp"""
    u = ease((t - .4) / 1.2)
    m = 10 - 7 * u
    clockface(c, BW / 2, BH * .52, 230 - 50 * u, m / 10, f"{int(round(m))}:00", MINT)
    stamp(c, BW / 2 + 170, BH * .52 + 170, "충분해요", 54, (t - 1.9) / .4, col=RED, rot=-10)
    titl(c, t, "힘들면, 멈춰도 괜찮아요", 0.2)


def m_cloud(c, t):
    """dark cloud drifts away, sunlight returns"""
    u = ease((t - .5) / 3.6)
    sunA = ease((t - 1.6) / 1.2)
    ic_sun(c, BW / 2, BH * .45, 120, a=sunA)
    glow(c, BW / 2, BH * .45, 360, GOLD, .5 * sunA)
    cx = BW / 2 + (BW * .8) * u
    for dx, dy, r in ((-120, 20, 110), (0, -40, 140), (130, 10, 115), (60, 60, 100), (-60, 70, 100)):
        c.ell(cx + dx, BH * .45 + dy, r, fill=(90, 94, 110, 255))
    for k in range(6):
        if sunA > .3:
            ang = k / 6 * 6.28 + t * .3
            c.line([(BW / 2 + 170 * math.cos(ang), BH * .45 + 170 * math.sin(ang)), (BW / 2 + 230 * math.cos(ang), BH * .45 + 230 * math.sin(ang))], col=A(GOLD, sunA), w=8, raw=True)
    titl(c, t, "끝까지 느낀 감정은, 지나가요", 2.2)


def m_cord(c, t):
    """two silhouettes linked by a faint glowing cord, my light leaking away"""
    lx, rx, y = BW * .2, BW * .8, BH * .62
    s = .55
    person(c, lx, y, s, col=(232, 222, 210, 255), glowa=.25)
    person(c, rx, y, s, col=(110, 106, 120, 255))
    a = ease((t - .3) / .8)
    py = y - 120
    pts = [(lx + 70 + (rx - lx - 140) * k / 40, py + 30 * math.sin(k / 40 * math.pi) * -1 + 6 * math.sin(k * .7 + t * 3)) for k in range(41)]
    c.line(pts, col=A(GOLD, .55 * a), w=6, raw=True)
    for q in range(10):
        u = ((t - .8) * .45 + q * .1) % 1
        if t > .8:
            k = int(u * 40)
            x, yy = pts[min(40, k)]
            c.ell(x, yy, 10, fill=A(CYEL, .9 * math.sin(u * math.pi)))
    c.text((lx, y + 210), "나", 50, col=WHITE, f=GAE)
    c.text((rx, y + 210), "그 사람", 50, col=A(WHITE, .7), f=GAE)
    titl(c, t, "보이지 않는 끈", 1.4)


def scissors(c, x, y, s, open_, a=1.0, ang=0.0):
    for sd in (-1, 1):
        aa = ang + sd * open_ * .35
        ca, sa = math.cos(aa), math.sin(aa)
        P = lambda u, v: c.P(x + u * ca - v * sa, y + u * sa + v * ca)
        c.d.polygon([P(0, -6 * s * sd), P(150 * s, -2 * s * sd), P(150 * s, 4 * s * sd), P(0, 8 * s * sd)], fill=A((215, 220, 228, 255), a))
        hx, hy = x - 60 * s * math.cos(aa + sd * .5), y - 60 * s * math.sin(aa + sd * .5)
        c.ell(hx, hy, 34 * s, outline=A(RED, a), w=12 * s)
    c.ell(x, y, 8 * s, fill=A(GREY, a))


def spool(c, x, y, s, a=1.0):
    c.rrect(x - 70 * s, y - 90 * s, x + 70 * s, y - 70 * s, 6, fill=A(LINEN, a))
    c.rrect(x - 70 * s, y + 70 * s, x + 70 * s, y + 90 * s, 6, fill=A(LINEN, a))
    c.rrect(x - 55 * s, y - 70 * s, x + 55 * s, y + 70 * s, 10, fill=A(REDT, a))
    for k in range(6):
        yy = y - 60 * s + k * 24 * s
        c.line([(x - 55 * s, yy), (x + 55 * s, yy + 10 * s)], col=A((180, 40, 46, 255), a), w=3, raw=True)


def m_props3(c, t):
    """red thread, scissors, letter pop in"""
    y = BH * .55
    items = [(.2, "빨간 실"), (.5, "가위"), (.8, "편지")]
    for k, (fx, lab) in enumerate(items):
        u = ease((t - .4 - k * .6) / .4)
        if u <= 0:
            continue
        x, sc = BW * fx, pop(u)
        if k == 0:
            spool(c, x, y, 1.2 * sc)
        elif k == 1:
            scissors(c, x - 60, y + 40, 1.1 * sc, .6, ang=-.9)
        else:
            c.rrect(x - 90 * sc, y - 120 * sc, x + 90 * sc, y + 120 * sc, 8, fill=PAPER)
            for q in range(2):
                c.line([(x - 90 * sc + (q + 1) * 60 * sc, y - 120 * sc), (x - 90 * sc + (q + 1) * 60 * sc, y + 120 * sc)], col=A(GREY, .6), w=3, raw=True)
        c.text((x, y + 200), lab, 50, col=WHITE, f=GAE, alpha=u)
    titl(c, t, "준비물은 딱 세 가지", 0.1)


def m_legend(c, t):
    """moon, two pinkies tied by a red thread"""
    ic_moon(c, BW / 2, BH * .17, 90, a=ease(t / .6), bg=(26, 24, 40, 255))
    glow(c, BW / 2, BH * .17, 220, MOON, .3 * ease(t / .6))
    u = ease((t - .6) / 1.6)
    lx, rx, y = BW * .18, BW * .82, BH * .70
    for x, d in ((lx, 1), (rx, -1)):
        c.rrect(x - 60, y - 40, x + 60, y + 120, 40, fill=SKIN)
        c.rrect(x + d * 40 - 16, y - 120, x + d * 40 + 16, y - 20, 16, fill=SKIN)
    pts = []
    for k in range(61):
        v = k / 60
        x = lx + 40 + (rx - lx - 80) * v
        yy = y - 90 + 120 * math.sin(v * math.pi) ** 1.2 * 1 + 14 * math.sin(v * 18 + t * 2)
        pts.append((x, yy))
    n = max(2, int(61 * u))
    c.line(pts[:n], col=REDT, w=8, raw=True)
    titl(c, t, "월하노인의 붉은 실", 1.2, y=BH * .38, col=CPINK)


def m_roll(c, t):
    """letter with writing rolls up, thread wraps around it"""
    cx, cy = BW / 2, BH * .55
    u = ease((t - .9) / 1.2)
    w = 520 * (1 - u) + 70
    h = 380
    c.rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 10 if u < .9 else 35, fill=PAPER)
    if u < .6:
        for k in range(5):
            c.line([(cx - w / 2 + 40, cy - 130 + k * 60), (cx + w / 2 - 40, cy - 130 + k * 60)], col=A(INKB, 1 - u / .6), w=5, raw=True)
        c.text((cx, cy - 165), "서운했던 것들", 40, col=A(RED, 1 - u / .6), f=GAE)
    if u > .1:
        c.ell(cx + w / 2, cy, 40, fill=(230, 222, 205, 255))
    v = ease((t - 2.2) / .8)
    for k in range(3):
        if v > k / 3:
            yy = cy - 60 + k * 60
            c.line([(cx - 40, yy - 12), (cx + 40, yy + 12)], col=REDT, w=10, raw=True)
    if v > .9:
        c.line([(cx + 40, cy + 70), (cx + 160, cy + 260), (BW * .9, BH * .97)], col=REDT, w=6, raw=True)
    titl(c, t, "돌돌 말아, 실로 묶어요", 0.2)


def m_link(c, t):
    """thread from finger to rolled paper glows, labels me <-> them"""
    lx, rx, y = BW * .16, BW * .84, BH * .62
    c.rrect(lx - 55, y - 10, lx + 55, y + 150, 40, fill=SKIN)
    c.rrect(lx + 20, y - 120, lx + 50, y + 10, 15, fill=SKIN)
    c.rrect(rx - 40, y - 60, rx + 40, y + 60, 35, fill=PAPER)
    pts = [(lx + 35 + (rx - 40 - lx - 35) * k / 50, y - 90 + 150 * math.sin(k / 50 * math.pi) ** .8 + 0 * k) for k in range(51)]
    pts[-1] = (rx - 40, y)
    g = ease((t - .8) / .8)
    c.line(pts, col=REDT, w=7, raw=True)
    if g > 0:
        for p_ in pts[::6]:
            glow(c, p_[0], p_[1], 50, REDT, .25 * g * (.7 + .3 * math.sin(t * 4)))
    c.text((lx + 30, y + 220), "나", 50, col=WHITE, f=GAE, alpha=g)
    c.text((rx, y + 220), "그 사람", 50, col=WHITE, f=GAE, alpha=g)
    c.text((BW / 2, y - 210), "↔", 80, col=A(GOLD, g), f=UIB)
    titl(c, t, "이 실이, 나와 그 사람을 이어 온 끈", 1.4, sz=52)


def m_snip(c, t):
    """scissors cut the thread in the middle, two halves fly apart"""
    y = BH * .55
    cut = 1.4
    rel = t - cut
    sep = ease(rel / .6) if rel > 0 else 0
    for sd in (-1, 1):
        x0 = BW / 2 + sd * (BW / 2 + 40)
        x1 = BW / 2 + sd * (6 + 180 * sep)
        yy = y + 60 * sep * (1 if sd < 0 else -1) * 0.6
        pts = [(x0 + (x1 - x0) * k / 30, y + (yy - y) * (k / 30) ** 2 + 4 * math.sin(k + t * 6) * sep) for k in range(31)]
        c.line(pts, col=REDT, w=9, raw=True)
    if rel < .2:
        ap = ease(t / 1.2)
        sx = BW / 2 + 380 * (1 - ap)
        op = .9 * (1 - ease((t - 1.0) / .35))
        scissors(c, sx + 150, y, 1.4, op, ang=math.pi)
    else:
        scissors(c, BW / 2 + 200 + 60 * sep, y - 40 * sep, 1.4, 0.05, a=1 - ease((rel - .6) / .4), ang=math.pi)
    if rel > 0:
        c.text((BW / 2, y - 220), "싹둑!", 110 * (1 + .3 * (1 - pop(min(1, rel / .3)))), col=CYEL, f=GAE, alpha=1 - ease((rel - 1.4) / .4))
        for q in range(8):
            ang = q / 8 * 6.283
            r = 40 + 160 * ease(rel / .4)
            c.line([(BW / 2 + r * .6 * math.cos(ang), y + r * .6 * math.sin(ang)), (BW / 2 + r * math.cos(ang), y + r * math.sin(ang))], col=A(CYEL, 1 - ease(rel / .5)), w=7, raw=True)


def m_wind(c, t):
    """wind streams through the gap, thread bits fly out the window"""
    wx0, wy0, wx1, wy1 = BW * .62, BH * .14, BW * .95, BH * .70
    c.rrect(wx0, wy0, wx1, wy1, 10, fill=(30, 40, 70, 255), outline=A(LINEN, 1), w=14)
    c.line([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], col=LINEN, w=10, raw=True)
    for k in range(5):
        c.ell(wx0 + 40 + k * 55, wy0 + 60 + (k % 2) * 40, 4, fill=A(WHITE, .8))
    for q in range(7):
        u = ((t * .5) + q * .14) % 1
        y = BH * (.30 + .07 * q)
        x = -100 + (wx1 + 150) * u
        pts = [(x + k * 18, y + 18 * math.sin((x + k * 18) * .012 + q)) for k in range(14)]
        c.line(pts, col=A(SKY, .6 * math.sin(u * math.pi)), w=5, raw=True)
    for k in range(2):
        u = ease((t - .6 - k * .4) / 2.0)
        x = BW * .25 + (wx0 + 150 - BW * .25) * u
        y = BH * .62 - BH * .3 * u + 30 * math.sin(u * 9 + k)
        c.line([(x - 30, y), (x, y - 10), (x + 30, y + 6)], col=A(REDT, 1 - ease((u - .85) / .15)), w=6, raw=True)
    titl(c, t, "끊긴 자리로, 바람이 지나가요", 1.2)


def m_outdoor(c, t):
    """door opens, bundle goes out, door closes"""
    hx, hy = BW * .5, BH * .62
    c.d.polygon([c.P(hx - 330, hy - 150), c.P(hx, hy - 400), c.P(hx + 330, hy - 150)], fill=(150, 110, 90, 255))
    c.rrect(hx - 300, hy - 150, hx + 300, hy + 260, 10, fill=CREAM)
    op = ease((t - .5) / .4) * (1 - ease((t - 2.4) / .4))
    dw = 160 * (1 - op)
    c.rrect(hx - 80, hy + 20, hx + 80, hy + 260, 6, fill=(60, 50, 50, 255))
    c.rrect(hx - 80, hy + 20, hx - 80 + max(8, dw), hy + 260, 6, fill=(170, 120, 80, 255))
    u = ease((t - .9) / 1.2)
    bx = hx + (BW * .9 - hx) * u
    by = hy + 180 - 260 * math.sin(u * math.pi) + 40 * u
    if t > .9:
        c.ell(bx, by, 40, fill=PAPER)
        c.line([(bx - 36, by - 10), (bx + 36, by + 12)], col=REDT, w=6, raw=True)
        c.line([(bx - 30, by + 18), (bx + 30, by - 18)], col=REDT, w=6, raw=True)
    titl(c, t, "오늘 안에, 집 밖으로", 2.6)


MODES.update({"balloon": m_balloon, "spring": m_spring, "ball": m_ball, "timer10": m_timer10, "tags": m_tags,
              "wave": m_wave, "timer3": m_timer3, "cloud": m_cloud, "cord": m_cord, "props3": m_props3,
              "legend": m_legend, "roll": m_roll, "link": m_link, "snip": m_snip, "wind": m_wind, "outdoor": m_outdoor})



def m_letter3(c, t):
    """letter folded in 3 columns; columns fill with lines and labels; middle one glows"""
    x0, x1, y0, y1 = BW * .18, BW * .82, BH * .10, BH * .95
    fast_shadow(c, x0, y0, x1, y1, 10)
    c.rrect(x0, y0, x1, y1, 10, fill=PAPER)
    w = (x1 - x0) / 3
    labs = [("고마웠던 것", MINT, "간직"), ("아팠던 것", CPINK, "보내기"), ("배운 것", SKY, "간직")]
    for k, (lab, col, tag) in enumerate(labs):
        cx = x0 + w * (k + .5)
        if k:
            c.line([(x0 + w * k, y0 + 10), (x0 + w * k, y1 - 10)], col=A(GREY, .5), w=3, raw=True)
        u = ease((t - .5 - k * 1.0) / .6)
        c.text((cx, y0 + 50), lab, 40, col=A(INK, u), f=GAE)
        for q in range(5):
            fr = (t - .8 - k * 1.0 - q * .12) / .3
            c.line([(cx - w * .36, y0 + 130 + q * 80), (cx - w * .36 + w * .72 * min(1, max(0, fr)), y0 + 130 + q * 80)], col=A(col, .9), w=6, raw=True)
        tg = ease((t - 3.6 - k * .2) / .4)
        if tg > 0:
            c.rrect(cx - 70, y1 - 90, cx + 70, y1 - 30, 30, fill=A(col, tg))
            c.text((cx, y1 - 60), tag, 34, col=INK, f=UIB, alpha=tg)
    hl = ease((t - 4.4) / .5)
    if hl > 0:
        c.rrect(x0 + w + 8, y0 + 8, x0 + 2 * w - 8, y1 - 8, 8, outline=A(RED, hl), w=7)


def m_roles(c, t):
    """two role cards flip: what this person taught me"""
    cards = E("RLL", "사랑받는 법을|알려 준 사람#나를 지키는 법을|배우게 한 사람").split("#")
    for k, cd in enumerate(cards):
        cx = BW * (.3 + .4 * k)
        st = .6 + k * 1.2
        f = (t - st) / .6
        sx = abs(math.cos(min(1, max(0, f)) * math.pi)) if 0 < f < 1 else 1
        side = f >= .5
        w, h = 300 * max(.04, sx), 250
        y = BH * .5
        if side:
            glow(c, cx, y, 280, GOLD, .3)
        fast_shadow(c, cx - w, y - h, cx + w, y + h, 24)
        c.rrect(cx - w, y - h, cx + w, y + h, 24, fill=CREAM if side else (90, 80, 140, 255))
        if sx > .3:
            if side:
                for q, ln in enumerate(cd.split('|')):
                    c.text((cx, y - 40 + q * 80), ln, 52, col=INK, f=GAE, scale=sx)
                c.text((cx, y - 170), "역할", 40, col=RED, f=UIB, scale=sx)
            else:
                c.text((cx, y), "?", 110, col=GOLD, f=GAE, scale=sx)
    titl(c, t, "그 사람은 어떤 역할이었을까?", 0.0)


def m_keepgo(c, t):
    """memories sort into 'keep' and 'let go'"""
    lx, rx = BW * .25, BW * .75
    for x, lab, col in ((lx, "간직해요", MINT), (rx, "내려놓아요", CPINK)):
        c.rrect(x - 300, BH * .55, x + 300, BH * .98, 30, fill=A(col, .25), outline=A(col, 1), w=6)
        c.text((x, BH * .62), lab, 54, col=col, f=GAE)
    items = [("같이 웃었던 순간", 0), ("알게 된 것들", 0), ("미련", 1), ("원망", 1), ("그때 이렇게 했더라면", 1)]
    P_ = [(lx, BH * .74), (lx, BH * .86), (rx - 130, BH * .72), (rx + 130, BH * .72), (rx, BH * .86)]
    for k, (txt, side) in enumerate(items):
        st = .5 + k * .7
        u = ease((t - st) / .7)
        if t < st:
            continue
        sx, sy = BW / 2, BH * .12
        ex, ey = P_[k]
        x, y = sx + (ex - sx) * u, sy + (ey - sy) * u - 120 * math.sin(u * math.pi)
        w = c.tw(txt, 40, GAE) + 50
        c.rrect(x - w / 2, y - 34, x + w / 2, y + 34, 16, fill=CREAM)
        c.text((x, y), txt, 40, col=INK, f=GAE)


def m_fourways(c, t):
    """four paths a cord reconnects through"""
    labs = [("손끝", "프로필"), ("물건", "선물·사진"), ("장소", "카페·길"), ("머릿속", "하지 못한 말")]
    cx, cy = BW / 2, BH * .55
    c.ell(cx, cy, 70, fill=HEART)
    c.text((cx, cy), "나", 50, col=WHITE, f=GAE)
    pos = [(-.36, -.30), (.36, -.30), (-.36, .32), (.36, .32)]
    for k, (a, b) in enumerate(labs):
        u = ease((t - .5 - k * .6) / .5)
        if u <= 0:
            continue
        px, py = cx + pos[k][0] * BW, cy + pos[k][1] * BH
        c.line([(cx, cy), (cx + (px - cx) * u, cy + (py - cy) * u)], col=A(REDT, .8), w=6, raw=True)
        if u > .9:
            c.rrect(px - 170, py - 70, px + 170, py + 70, 26, fill=CREAM)
            c.text((px, py - 18), f"{k + 1}. {a}", 46, col=INK, f=GAE)
            c.text((px, py + 34), b, 34, col=GREY, f=GAE)
    titl(c, t, "끈이 다시 이어지는 네 가지 길", 0.0)


def m_phonepause(c, t):
    """finger approaches the profile, stops; question bubble"""
    px, py = BW * .62, BH * .55
    c.rrect(px - 170, py - 320, px + 170, py + 320, 40, fill=(40, 42, 54, 255))
    c.rrect(px - 150, py - 290, px + 150, py + 290, 26, fill=(70, 80, 110, 255))
    c.ell(px, py - 150, 70, fill=(150, 160, 190, 255))
    c.rrect(px - 110, py - 50, px + 110, py - 20, 10, fill=(150, 160, 190, 255))
    c.rrect(px - 90, py + 120, px + 90, py + 180, 30, fill=(110, 130, 220, 255))
    c.text((px, py + 150), "프로필", 32, col=WHITE, f=UIB)
    u = ease((t - .4) / 1.0)
    hx, hy = BW * .05 + (px - BW * .05 - 40) * u, py + 400 - 230 * u
    c.rrect(hx - 70, hy, hx + 70, hy + 200, 50, fill=SKIN)
    c.rrect(hx + 30, hy - 120, hx + 66, hy + 20, 18, fill=SKIN)
    if t > 1.5:
        stamp(c, px - 10, py + 150, "잠깐", 46, (t - 1.5) / .3, col=RED, rot=-6)
    bubble(c, BW * .30, BH * .14, "지금 정말 확인하고 싶은 게 뭐지?", 46, a=ease((t - 2.0) / .5))


def m_box(c, t):
    """photos and gifts drop into a box, lid closes"""
    bx, by = BW / 2, BH * .78
    for k, (ic_, dx) in enumerate((("photo", -120), ("gift", 0), ("photo", 120))):
        u = ease((t - .3 - k * .5) / .6)
        y = BH * .05 + (by - 60 - BH * .05) * u
        x = bx + dx * (1 - .4 * u)
        if ic_ == "photo":
            c.rrect(x - 60, y - 75, x + 60, y + 75, 6, fill=WHITE)
            c.rrect(x - 48, y - 62, x + 48, y + 40, 4, fill=(150, 180, 210, 255))
        else:
            c.rrect(x - 60, y - 55, x + 60, y + 55, 8, fill=CPINK)
            c.line([(x, y - 55), (x, y + 55)], col=GOLD, w=10, raw=True)
            c.line([(x - 60, y), (x + 60, y)], col=GOLD, w=10, raw=True)
    c.rrect(bx - 300, by - 60, bx + 300, by + 180, 12, fill=(196, 150, 100, 255))
    lid = ease((t - 2.0) / .6)
    ly = by - 300 + 240 * lid
    ang = (1 - lid) * .5
    c.rrect(bx - 320, ly - 30, bx + 320, ly + 30, 10, fill=(176, 130, 84, 255))
    titl(c, t, "버리지 말고, 상자에 닫아 두기", 2.4)


def m_place(c, t):
    """'그 사람의 장소' → '내 장소'"""
    cx, cy = BW / 2, BH * .52
    c.rrect(cx - 260, cy - 160, cx + 260, cy + 220, 20, fill=CREAM)
    c.d.polygon([c.P(cx - 290, cy - 160), c.P(cx + 290, cy - 160), c.P(cx + 250, cy - 260), c.P(cx - 250, cy - 260)], fill=(200, 110, 90, 255))
    for q in range(5):
        c.line([(cx - 250 + q * 125, cy - 260), (cx - 250 + q * 125 - 20, cy - 160)], col=A(WHITE, .7), w=10, raw=True)
    c.rrect(cx - 70, cy + 40, cx + 70, cy + 220, 8, fill=(110, 80, 60, 255))
    c.text((cx, cy - 60), "카페", 60, col=INK, f=GAE)
    old = 1 - ease((t - 1.6) / .5)
    c.text((cx, BH * .06), "그 사람의 장소", 54, col=A(GREY, old), f=GAE)
    if t > 1.0:
        c.line([(cx - 200, BH * .06), (cx + 200, BH * .06)], col=A(RED, old), w=7, raw=True)
    stamp(c, cx + 220, cy - 220, "내 장소", 60, (t - 2.0) / .4, col=MINT, rot=-8)
    if t > 2.0:
        glow(c, cx, cy, 380, GOLD, .25 * ease((t - 2.0) / .5))


def m_note1(c, t):
    """thought bubbles loop, then one line goes into a notebook which closes"""
    hx, hy = BW * .22, BH * .55
    person(c, hx, hy + 120, .5, col=(200, 190, 180, 255))
    for k in range(3):
        u = ((t * .9) + k * .33) % 1
        if t < 1.6:
            ang = u * 6.28
            c.ell(hx + 120 * math.cos(ang), hy - 230 + 50 * math.sin(ang), 24, fill=A(WHITE, .8))
    nx, ny = BW * .65, BH * .55
    cl = ease((t - 2.6) / .5)
    w = 300 * (1 - .5 * cl)
    c.rrect(nx - w, ny - 200, nx + w, ny + 200, 12, fill=(120, 150, 210, 255))
    c.rrect(nx - w + 14, ny - 186, nx + w - 14, ny + 186, 8, fill=PAPER)
    if cl < .5:
        fr = (t - 1.6) / .8
        c.text((nx - w + 40, ny - 120), "하지 못한 말, 한 줄", 40, col=INK, f=PEN, frac=fr, anchor="lm")
    else:
        c.rrect(nx - w, ny - 200, nx + w, ny + 200, 12, fill=(120, 150, 210, 255))
    if t > 1.6:
        u = ease((t - 1.6) / .6)
        c.line([(hx + 60, hy - 230), (hx + 60 + (nx - w - hx - 60) * u, hy - 230 + (ny - 120 - hy + 230) * u)], col=A(GOLD, .7), w=5, raw=True)
    titl(c, t, "머릿속에서 굴리지 말고, 종이에 내려놓기", 2.8, sz=50)


MODES.update({"letter3": m_letter3, "roles": m_roles, "keepgo": m_keepgo, "fourways": m_fourways,
              "phonepause": m_phonepause, "box": m_box, "place": m_place, "note1": m_note1})


# ---------------- EP058 modes ----------------
VIOLET = (170, 120, 255, 255)
GREEN = (90, 200, 120, 255)


def m_magic(c, t):
    """glowing magic circle with rotating runes"""
    cx, cy, R = BW / 2, BH * .55, min(BW, BH) * .36
    a = ease(t / .8)
    glow(c, cx, cy, R * 1.4, VIOLET, .45 * a)
    for k, rr in enumerate((R, R * .78, R * .5)):
        c.ell(cx, cy, rr, outline=A(GOLD if k != 1 else VIOLET, .9 * a), w=5 - k)
    n = 12
    for q in range(n):
        ang = q / n * 6.283 + t * .6
        x, y = cx + R * .89 * math.cos(ang), cy + R * .89 * math.sin(ang)
        c.text((x, y), "ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃ"[q], 40, col=A(GOLD, a), f=UIB) if False else c.ell(x, y, 9, fill=A(GOLD, a))
    pts = []
    for q in range(6):
        ang = q / 6 * 6.283 - t * .4
        pts.append((cx + R * .78 * math.cos(ang), cy + R * .78 * math.sin(ang)))
    for q in range(6):
        c.line([pts[q], pts[(q + 2) % 6]], col=A(VIOLET, .7 * a), w=3, raw=True)
    titl(c, t, E("MGT", "내 운을 막는 주문"), 1.2, col=CPINK)


def m_smoke(c, t):
    """three speech bubbles pop, turn to grey smoke, sucked into circle"""
    ws = L("SMW", "아, 피곤해|어차피 안 될 거야|나는 원래 이래")
    cx, cy = BW / 2, BH * .78
    c.ell(cx, cy, 150, outline=A(VIOLET, .8), w=5)
    glow(c, cx, cy, 200, VIOLET, .3)
    for k, w in enumerate(ws):
        st = .3 + k * .7
        u = ease((t - st) / .35)
        if u <= 0:
            continue
        x0, y0 = BW * (.22 + .28 * k), BH * (.18 + .08 * (k % 2))
        s = (t - st - 1.0) / 1.0
        if s < 0:
            bubble(c, x0, y0, w, 46, a=u)
        else:
            s = min(1, s)
            x, y = x0 + (cx - x0) * ease(s), y0 + (cy - y0) * ease(s)
            for q in range(6):
                rr = 40 * (1 - s) + 10
                c.ell(x + 30 * math.sin(q * 1.7 + t * 3), y + 20 * math.cos(q * 2.1 + t * 3), rr, fill=A((130, 130, 140, 255), .5 * (1 - s)))


def m_counter(c, t):
    """odometer 10 -> 3,650"""
    u = ease((t - .6) / 1.8)
    v = int(10 + (3650 - 10) * u)
    s = f"{v:,}"
    c.rrect(BW * .12, BH * .32, BW * .88, BH * .72, 30, fill=(30, 30, 46, 255))
    c.text((BW / 2, BH * .52), s, 150, col=CYEL if u >= 1 else WHITE, f=UIB, scale=1 + .12 * (1 - pop(min(1, max(0, (t - 2.4) / .3)))) if u >= 1 else 1)
    c.text((BW / 2, BH * .20), "하루 10번 × 365일", 54, col=WHITE, f=GAE, alpha=ease(t / .4))
    c.text((BW / 2, BH * .84), "번의 주문", 60, col=CPINK, f=GAE, alpha=ease((t - 2.4) / .4))


def m_dict(c, t):
    """dictionary card SPELL with two meanings"""
    f = (t - .6) / .6
    sx = abs(math.cos(min(1, max(0, f)) * math.pi)) if 0 < f < 1 else 1
    side = f >= .5
    cx, cy = BW / 2, BH * .52
    w, h = 380 * max(.04, sx), 300
    fast_shadow(c, cx - w, cy - h, cx + w, cy + h, 20)
    c.rrect(cx - w, cy - h, cx + w, cy + h, 20, fill=CREAM)
    if sx > .3:
        c.text((cx, cy - 190), "SPELL", 110, col=INK, f=UIB, scale=sx)
        if side:
            for k, (n, m) in enumerate((("①", "마법 주문"), ("②", "글자를 쓰다"))):
                a = ease((t - 1.3 - k * .8) / .4)
                c.text((cx, cy - 20 + k * 130), f"{n} {m}", 64, col=A(VIOLET if k == 0 else RED, a), f=GAE, scale=sx)
    titl(c, t, "주문 = 내가 쓰는 말", 2.9, y=BH * .08)


def phone(c, x, y, s=1.0):
    c.rrect(x - 230 * s, y - 420 * s, x + 230 * s, y + 420 * s, 50 * s, fill=(30, 32, 42, 255))
    c.rrect(x - 205 * s, y - 390 * s, x + 205 * s, y + 390 * s, 32 * s, fill=(246, 246, 250, 255))


def card(c, x, y, w, h, txt, col, a=1.0, sz=46):
    c.rrect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, 18, fill=A(col, a))
    c.text((x, y), txt, sz, col=A(INK, a), f=GAE)


def m_like(c, t):
    """finger presses like on '어차피 안 돼' post"""
    px, py = BW / 2, BH * .55
    phone(c, px, py, .78)
    card(c, px, py - 100, 290, 180, E("LKP", "어차피 안 돼"), (225, 225, 232, 255), sz=52)
    hx, hy = px + 60, py + 120
    pr = ease((t - 1.0) / .3)
    heart_col = RED if t > 1.3 else (190, 190, 200, 255)
    c.text((hx, hy), "♥", 90 + 20 * (1 - pop(min(1, max(0, (t - 1.3) / .3)))) if t > 1.3 else 90, col=heart_col, f=UIB)
    fy = hy + 200 - 150 * pr + (40 * ease((t - 1.4) / .3) if t > 1.4 else 0)
    c.rrect(hx + 10, fy, hx + 60, fy + 170, 25, fill=SKIN)
    if t > 1.3:
        ripples(c, hx, hy, t - 1.3, col=RED, n=2, rmax=160, dur=.6)
    titl(c, t, "말 한마디 = 좋아요 한 번", 1.8)


def m_feed(c, t):
    """grey feed scrolls: worry, disappointment, tired"""
    items = L("FDI", "걱정|실망|피곤|안 되는 이유|걱정|피곤")
    col = tuple(int(x) for x in E("FDC", "200,200,206").split(",")) + (255,)
    px, py = BW / 2, BH * .55
    phone(c, px, py, .78)
    off = (t * 120) % 230
    for k in range(6):
        y = py - 320 + k * 230 - off
        if py - 300 < y < py + 300:
            card(c, px, y, 290, 160, items[k % len(items)], col, sz=48)
    c.rrect(px - 180, py - 330, px + 180, py - 300, 0, fill=(30, 32, 42, 255))
    titl(c, t, E("FDT", "안 되는 이유만 추천해요"), .6, col=E("FDTC", "") and GOLD or CPINK)


def m_refresh(c, t):
    """refresh spinner, feed turns bright"""
    px, py = BW / 2, BH * .55
    phone(c, px, py, .78)
    sp = ease((t - .3) / 1.2)
    if t < 1.6:
        for k in range(4):
            card(c, px, py - 230 + k * 160, 290, 130, "…", (200, 200, 206, 255), a=1 - sp * .5)
        ang = t * 8
        for q in range(8):
            a = (q + 1) / 8
            x = px + 60 * math.cos(ang + q * .5)
            y = py - 330 + 60 * math.sin(ang + q * .5)
            c.ell(x, y, 10, fill=A(SKY, a))
    else:
        cols = [(255, 214, 120, 255), (150, 220, 170, 255), (160, 200, 255, 255), (255, 180, 200, 255)]
        labs = L("RFL", "기회|좋은 사람|에너지|좋은 소식")
        for k in range(4):
            u = ease((t - 1.6 - k * .2) / .35)
            card(c, px, py - 230 + k * 160 + 30 * (1 - u), 290, 130, labs[k], cols[k], a=u, sz=50)
        glow(c, px, py, 380, GOLD, .25 * ease((t - 1.6) / .5))
    titl(c, t, "피드가 바뀌기 시작해요", 2.2)


def m_stampgr(c, t):
    stamp(c, BW / 2, BH * .52, E("SGT", "그래서?"), 170, (t - .3) / .35, col=RED, rot=-8)
    titl(c, t, E("SGS", "불평 끝에, 딱 한 마디"), 1.0)


def m_lamp(c, t):
    """warning lamp blinks then becomes a wrench"""
    cx, cy = BW / 2, BH * .48
    u = ease((t - 1.4) / .5)
    if u < 1:
        bl = .5 + .5 * math.sin(t * 10)
        glow(c, cx, cy, 260, RED, .5 * bl * (1 - u))
        c.ell(cx, cy, 130 * (1 - u * .5), fill=A(RED, 1 - u))
        c.text((cx, cy), "!", 140, col=A(WHITE, 1 - u), f=UIB)
    if u > 0:
        s = pop(u)
        c.line([(cx - 120 * s, cy + 120 * s), (cx + 70 * s, cy - 70 * s)], col=A((200, 205, 215, 255), u), w=int(46 * s) + 1, raw=True)
        c.ell(cx + 100 * s, cy - 100 * s, 70 * s, fill=A((200, 205, 215, 255), u))
        c.ell(cx + 120 * s, cy - 120 * s, 34 * s, fill=(30, 30, 46, 255))
    c.text((BW * .25, BH * .9), "문제 발견", 56, col=CPINK, f=GAE, alpha=ease((t - .4) / .4))
    c.text((BW / 2, BH * .9), "→", 56, col=WHITE, f=UIB, alpha=ease((t - 1.2) / .4))
    c.text((BW * .75, BH * .9), "고치기", 56, col=MINT, f=GAE, alpha=ease((t - 1.8) / .4))
    titl(c, t, "불평은 문제를 알려 줘요", 0.2)


def m_loop(c, t):
    """'또 이래' spins on a loop, faster and faster"""
    cx, cy, R = BW / 2, BH * .55, min(BW, BH) * .3
    c.ell(cx, cy, R, outline=A((150, 150, 160, 255), 1), w=10)
    ang = 1.2 * t * t
    x, y = cx + R * math.cos(ang), cy + R * math.sin(ang)
    for q in range(5):
        a2 = ang - q * .25
        c.ell(cx + R * math.cos(a2), cy + R * math.sin(a2), 14 - q * 2, fill=A(CPINK, .6 - q * .1))
    bubble(c, x, y - 60, E("LPW", "또 이래"), 44)
    c.d.polygon([c.P(cx + R + 20, cy), c.P(cx + R - 20, cy), c.P(cx + R, cy + 36)], fill=(150, 150, 160, 255))
    titl(c, t, "아무것도 안 바뀌는 반복", 1.0, y=BH * .98)


def m_chat(c, t):
    """grey bubble -> '그래서?' -> green action bubble with check. env CHA, CHB"""
    a_, b_ = E("CHA", "아, 짜증 나"), E("CHB", "오늘은 이것만 끝내고 일찍 쉬자")
    px, py = BW / 2, BH * .55
    phone(c, px, py, .8)
    u1 = ease((t - .3) / .3)
    if u1 > 0:
        w = c.tw(a_, 46, GAE) + 60
        c.rrect(px - 160, py - 270, px - 160 + w, py - 180, 40, fill=A((210, 210, 216, 255), u1))
        c.text((px - 160 + w / 2, py - 225), a_, 46, col=A(INK, u1), f=GAE)
    u2 = ease((t - 1.0) / .3)
    if u2 > 0:
        stamp(c, px, py - 110, "그래서?", 64, (t - 1.0) / .3, col=RED, rot=-4)
    u3 = ease((t - 1.8) / .4)
    if u3 > 0:
        sz = c.fit(b_, 44, 360, GAE)
        if c.tw(b_, 42, GAE) < 340:
            lines = [b_]
        else:
            sp = [i for i, ch in enumerate(b_) if ch == " "]
            m = min(sp, key=lambda i: abs(i - len(b_) / 2)) if sp else len(b_) // 2
            lines = [b_[:m], b_[m + 1:]]
        h = 70 + 56 * (len(lines) - 1)
        c.rrect(px - 165, py + 10, px + 165, py + 10 + h + 20, 40, fill=A((150, 220, 160, 255), u3))
        for k, ln in enumerate(lines):
            c.text((px, py + 50 + k * 56), ln, 42, col=A(INK, u3), f=GAE)
        ck = ease((t - 2.4) / .3)
        if ck > 0:
            c.ell(px + 120, py + 110 + h, 40, fill=A(GREEN, ck))
            c.text((px + 120, py + 110 + h), "✓", 50, col=A(WHITE, ck), f=UIB)


def m_cloudcard(c, t):
    """dark thought cloud folds into a to-do card"""
    cx, cy = BW / 2, BH * .48
    u = ease((t - 1.0) / .8)
    if u < 1:
        s = 1 - u
        for dx, dy, r in ((-110, 10, 90), (0, -40, 120), (110, 10, 95), (40, 50, 80), (-50, 55, 80)):
            c.ell(cx + dx * s, cy + dy * s, r * s, fill=(90, 94, 110, 255))
        c.text((cx, cy), E("CCA", "역시 나는 안 돼"), 44, col=A(WHITE, s), f=GAE)
    if u > 0:
        w, h = 420 * u, 300 * u
        c.rrect(cx - w, cy - h / 2, cx + w, cy + h / 2, 20, fill=PAPER)
        if u > .8:
            c.text((cx, cy - 70), "TO DO", 40, col=RED, f=UIB)
            c.ell(cx - 330, cy + 30, 22, outline=GREEN, w=5)
            c.text((cx + 20, cy + 30), E("CCB", "다음엔 이 부분만 바꾸기"), 46, col=INK, f=GAE)
    titl(c, t, "생각을, 할 일로", 2.0, y=BH * .98)


def m_balloon2(c, t):
    """stone tied to a balloon; hand lets go, stone drops"""
    cx = BW / 2
    rel = t - 1.2
    by = BH * .25 - (BH * .4 * ease(rel / 1.5) if rel > 0 else 0)
    c.ell(cx, by, 90, fill=(255, 140, 160, 255))
    sy = BH * .62 + (BH * .5 * (ease(rel / .6) ** 2) if rel > 0 else 0)
    if rel < 0:
        c.line([(cx, by + 90), (cx, sy - 50)], col=WHITE, w=3, raw=True)
        c.rrect(cx - 40, BH * .48, cx + 40, BH * .56, 20, fill=SKIN)
    else:
        c.line([(cx, by + 90), (cx + 10 * math.sin(t * 5), by + 300)], col=WHITE, w=3, raw=True)
    c.ell(cx, sy, 70, fill=(120, 116, 110, 255))
    c.text((cx, sy), "짐", 46, col=WHITE, f=GAE)
    titl(c, t, "바꿀 수 없다면, 내려놓기", 1.6, y=BH * .98)


def m_train(c, t):
    """track switch: 불평역 -> 행동역"""
    y0 = BH * .7
    jx = BW * .45
    c.line([(0, y0), (jx, y0)], col=GREY, w=14, raw=True)
    sw = ease((t - 1.0) / .4)
    c.line([(jx, y0), (BW, y0 - 40)], col=A(GREY, 1 - .6 * sw), w=14, raw=True)
    c.line([(jx, y0), (BW, y0 - BH * .45)], col=A(MINT, .4 + .6 * sw), w=14, raw=True)
    c.rrect(BW * .82, y0 - 120, BW * .98, y0 - 50, 14, fill=(150, 150, 160, 255))
    c.text((BW * .9, y0 - 85), "불평역", 40, col=WHITE, f=GAE)
    c.rrect(BW * .82, y0 - BH * .45 - 80, BW * .98, y0 - BH * .45 - 10, 14, fill=GREEN)
    c.text((BW * .9, y0 - BH * .45 - 45), "행동역", 40, col=WHITE, f=GAE)
    u = ease((t - .2) / 2.6)
    x = BW * .05 + (BW * .85) * u
    y = y0 if x < jx else y0 - (x - jx) / (BW - jx) * BH * .45
    c.rrect(x - 70, y - 70, x + 70, y - 10, 14, fill=CYEL)
    c.ell(x - 40, y - 5, 14, fill=INK)
    c.ell(x + 40, y - 5, 14, fill=INK)
    titl(c, t, "'그래서' 한 마디로 선로 변경", 0.4)


def m_magnet(c, t):
    """people icons drawn toward a center figure"""
    cx, cy = BW / 2, BH * .58
    glow(c, cx, cy, 260, GOLD, .4)
    person(c, cx, cy + 80, .5, col=GOLD)
    rnd = random.Random(5)
    for k in range(7):
        ang = k / 7 * 6.283 + .3
        u = ease((t - .4 - k * .2) / 1.0)
        r = 520 - 260 * u
        x, y = cx + r * math.cos(ang), cy + r * .55 * math.sin(ang)
        person(c, x, y + 40, .28, col=(200, 220, 255, 255))
    titl(c, t, "움직이는 사람 곁엔, 움직이는 사람", 1.5, sz=52)


# --- longform extras ---
def m_seal(c, t):
    """paper slides under an upturned bowl, glow seals it"""
    cx, cy = BW / 2, BH * .62
    u = ease((t - .3) / 1.0)
    px = cx - 500 * (1 - u)
    c.rrect(px - 160, cy + 40, px + 160, cy + 90, 6, fill=PAPER)
    b = ease((t - 1.3) / .6)
    by = cy - 300 * (1 - b)
    c.d.chord([*c.P(cx - 230, by - 160), *c.P(cx + 230, by + 160)], 180, 360, fill=(230, 220, 205, 255))
    c.rrect(cx - 230, by - 6, cx + 230, by + 20, 8, fill=(210, 198, 180, 255))
    if b >= 1:
        g = ease((t - 1.9) / .5)
        glow(c, cx, cy, 300, VIOLET, .45 * g)
        c.text((cx, BH * .12), "봉인", 80, col=VIOLET, f=GAE, alpha=g)


def m_coinswap(c, t):
    """coin hops between left and right pocket"""
    lx, rx, y = BW * .25, BW * .75, BH * .62
    for x, lab in ((lx, "왼쪽"), (rx, "오른쪽")):
        c.rrect(x - 180, y - 80, x + 180, y + 200, 40, fill=(70, 90, 140, 255))
        c.d.arc([*c.P(x - 180, y - 160), *c.P(x + 180, y)], 0, 180, fill=(110, 130, 180, 255), width=int(10 * SS))
        c.text((x, y + 260), lab, 46, col=WHITE, f=GAE)
    period = float(E("CSP", "1.6"))
    k = int(max(0, t - .5) / period)
    ph = (max(0, t - .5) % period) / period
    a, b = (lx, rx) if k % 2 == 0 else (rx, lx)
    u = ease(min(1, ph / .6))
    x = a + (b - a) * u
    yy = y - 60 - 260 * math.sin(u * math.pi)
    c.ell(x, yy, 46, fill=GOLD, outline=A((200, 150, 40, 255), 1), w=5)
    c.text((x, yy), "₩", 40, col=(150, 100, 20, 255), f=UIB)
    if 0 < ph < .3 and t > .5:
        c.text((BW / 2, BH * .1), "말버릇 감지!", 56, col=CPINK, f=GAE, alpha=1 - ph / .3)


def m_bag2(c, t):
    """bag with inner and outer pocket, coin moves between them"""
    cx, cy = BW / 2, BH * .66
    c.rrect(cx - 340, cy - 220, cx + 340, cy + 260, 30, fill=(200, 180, 150, 255))
    c.d.arc([*c.P(cx - 160, cy - 380), *c.P(cx + 160, cy - 140)], 180, 360, fill=(170, 150, 120, 255), width=int(18 * SS))
    c.rrect(cx - 300, cy - 160, cx - 20, cy + 40, 16, fill=(170, 150, 120, 255))
    c.rrect(cx + 20, cy + 60, cx + 300, cy + 230, 16, fill=(180, 160, 130, 255))
    c.text((cx - 160, cy - 60), "안쪽 칸", 40, col=WHITE, f=GAE)
    c.text((cx + 160, cy + 145), "바깥 칸", 40, col=WHITE, f=GAE)
    u = ease(((t - .8) % 2.4) / .8) if t > .8 else 0
    k = int(max(0, t - .8) / 2.4)
    a, b = ((cx - 160, cy - 10), (cx + 160, cy + 190)) if k % 2 == 0 else ((cx + 160, cy + 190), (cx - 160, cy - 10))
    x = a[0] + (b[0] - a[0]) * u
    y = a[1] + (b[1] - a[1]) * u - 200 * math.sin(u * math.pi)
    c.ell(x, y, 36, fill=GOLD)
    titl(c, t, "주머니가 없는 날엔, 가방 두 칸", 0.2)


def m_clear(c, t):
    """game 'DAY CLEAR' screen"""
    u = ease((t - .3) / .5)
    glow(c, BW / 2, BH * .5, 420, GOLD, .5 * u)
    c.text((BW / 2, BH * .30), E("CLD", "DAY 3"), 70, col=WHITE, f=UIB, alpha=u)
    c.text((BW / 2, BH * .52), "CLEAR!", 170, col=CYEL, f=UIB, scale=1 + .25 * (1 - pop(min(1, max(0, (t - .5) / .4)))) if t > .5 else 1, alpha=ease((t - .5) / .2))
    for k in range(3):
        a = ease((t - 1.2 - k * .25) / .3)
        x = BW / 2 + (k - 1) * 160
        c.text((x, BH * .78), "★", 110 * (1 + .3 * (1 - pop(a))) if a > 0 else 110, col=A(GOLD, a), f=UIB)
    c.text((BW / 2, BH * .96), "동전이 한 번도 안 움직인 날", 48, col=WHITE, f=GAE, alpha=ease((t - 2.0) / .4))


def m_tear(c, t):
    """folded paper tears into pieces that drift and fade"""
    cx, cy = BW / 2, BH * .5
    u = ease((t - .8) / .6)
    rnd = random.Random(9)
    if u <= 0:
        c.rrect(cx - 240, cy - 160, cx + 240, cy + 160, 8, fill=PAPER)
        for k in range(3):
            c.line([(cx - 180, cy - 80 + k * 70), (cx + 180, cy - 80 + k * 70)], col=A(INKB, .7), w=5, raw=True)
    else:
        for k in range(14):
            dx, dy = rnd.uniform(-1, 1), rnd.uniform(-1, .4)
            x = cx + dx * 240 * (.5 + u * 1.4)
            y = cy + dy * 160 * (.5 + u * 1.4) + 260 * u * u
            s = rnd.uniform(40, 90)
            c.rrect(x - s / 2, y - s / 3, x + s / 2, y + s / 3, 4, fill=A(PAPER, 1 - ease((t - 1.8) / 1.0)))
        glow(c, cx, cy, 300, VIOLET, .4 * (1 - ease((t - 1.6) / .8)))
    titl(c, t, "낡은 주문이 풀려요", 1.4)


MODES.update({"magic": m_magic, "smoke": m_smoke, "counter": m_counter, "dict": m_dict, "like": m_like,
              "feed": m_feed, "refresh": m_refresh, "stampgr": m_stampgr, "lamp": m_lamp, "loop": m_loop,
              "chat": m_chat, "cloudcard": m_cloudcard, "balloon2": m_balloon2, "train": m_train, "magnet": m_magnet,
              "seal": m_seal, "coinswap": m_coinswap, "bag2": m_bag2, "clear": m_clear, "tear": m_tear})

def frame(t):
    c = Cv()
    MODES[MODE](c, max(0.0, t - float(E("OFF", 0))) * float(E("SPEED", 1)))
    return c.im.resize((W, H), Image.LANCZOS)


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
