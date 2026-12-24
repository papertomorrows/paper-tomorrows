"""EP052 explainer graphics in new formats (free, Pillow).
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


BGMODE = {"chalk": "board", "recap": "board"}.get(MODE, "desk")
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


# ---------------- hangul helpers ----------------
CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
JONG = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]


def split_syl(ch):
    o = ord(ch) - 0xAC00
    if not 0 <= o < 11172:
        return [ch]
    j = [CHO[o // 588], JUNG[(o % 588) // 28]]
    if JONG[o % 28]:
        j.append(JONG[o % 28])
    return j


# ---------------- modes ----------------
def m_chalk(c, t):
    """chalkboard lesson. env: CT title, CL lines 'a|b|c' (prefix * = yellow, ! = pink), CU underline title"""
    title = E("CT", "시길이란?")
    lines = E("CL", "*나만 아는 소원 암호|소원 문장 > 그림 기호|1913년, 화가 스페어").split("|")
    ch = c.layer()
    ty = BH * (.12 if not VERT else .10)
    tsz = 96 if not VERT else 104
    ch.text((BW / 2, ty), title, tsz, col=CHALK, f=PEN, frac=ease(t / 1.0) * 1.01)
    tw = ch.tw(title, tsz)
    ch.line([(BW / 2 - tw / 2 - 10, ty + 70 * K), (BW / 2 + tw / 2 + 20, ty + 64 * K)], ease((t - .9) / .5), col=CYEL, w=6, seed=3)
    n = len(lines)
    gap = (BH * .78) / max(n, 1)
    for k, ln in enumerate(lines):
        col = CHALK
        if ln.startswith("*"):
            col, ln = CYEL, ln[1:]
        elif ln.startswith("!"):
            col, ln = CPINK, ln[1:]
        y = BH * float(E("CY0", .30)) + k * gap * (.95 if VERT else .85)
        t0 = [float(x) for x in E("CTS").split(",")][k] if E("CTS") else 1.4 + k * float(E("CDT", 1.3))
        sz = ch.fit(ln, float(E("CSZ", 74 if not VERT else 80)), BW - 120)
        if " > " in ln:  # drawn arrow (pen font has no arrow glyph)
            a_, b_ = ln.split(" > ")
            wa, wb = ch.tw(a_, sz), ch.tw(b_, sz)
            gap_ = 150
            xa = BW / 2 - (wa + wb + gap_) / 2
            ch.text((xa + wa / 2, y), a_, sz, col=col, frac=ease((t - t0) / .5) * 1.01)
            fa = ease((t - t0 - .5) / .4)
            ax0, ax1 = xa + wa + 25, xa + wa + gap_ - 25
            ch.line([(ax0, y), (ax1, y)], fa, col=CYEL, w=6, seed=70 + k)
            if fa > .8:
                ch.line([(ax1 - 24, y - 18), (ax1, y), (ax1 - 24, y + 18)], 1, col=CYEL, w=6, seed=71 + k)
            ch.text((xa + wa + gap_ + wb / 2, y), b_, sz, col=col, frac=ease((t - t0 - .8) / .5) * 1.01)
        else:
            ch.text((BW / 2, y), ln, sz, col=col, frac=ease((t - t0) / .9) * 1.01)
        if k == 0 and col == CYEL:
            w_ = ch.tw(ln, sz)
            ch.line(circ(BW / 2, y + 6, w_ / 2 + 50, 9, 1.06, ry=56 * K), ease((t - t0 - 1.0) / .7), col=CPINK, w=5, raw=True)
    c.paste(ch, chalk=True)
    # chalk dust specks at the writing tip
    rnd = random.Random(int(t * 30))
    for _ in range(6):
        x, y = rnd.uniform(BW * .2, BW * .8), rnd.uniform(BH * .2, BH * .9)
        c.ell(x, y, rnd.uniform(1, 2.5), fill=(240, 240, 230, 60))


def m_split(c, t):
    """left/right compare. env: LT, RT titles; LI, RI items '|'; LM, RM marks (x/v/none); LC/RC tint (red/gold/grey)"""
    LT, RT = E("LT", "붙잡으면"), E("RT", "놓아주면")
    LI, RI = E("LI", "아직 없어|왜 안 와?|언제 돼?").split("|"), E("RI", "심고 덮어 두기|내 할 일 하기|자기 속도로 온다").split("|")
    LM, RM = E("LM", "x"), E("RM", "v")
    tints = {"red": (238, 116, 92, 255), "gold": GOLD, "grey": GREY, "blue": CBLUE, "light": LIGHT}
    LC, RC = tints[E("LC", "red")], tints[E("RC", "gold")]
    a = ease(t / .5)
    mid = BW / 2
    # divider draws top -> bottom
    c.line([(mid, BH * .02), (mid, BH * .98)], ease((t - .2) / .8), col=(246, 238, 222, 150), w=4, seed=40)
    # tinted panels
    for side, col in ((-1, LC), (1, RC)):
        x0 = 20 if side < 0 else mid + 20
        x1 = mid - 20 if side < 0 else BW - 20
        c.rrect(x0, 10, x1, BH - 10, 30, fill=col[:3] + (int(26 * a),))
    hy = BH * (.10 if not VERT else .09)
    hs = 76 if not VERT else 70
    c.text((mid / 2, hy), LT, hs, col=LC, f=GAE, alpha=ease((t - .3) / .5))
    c.text((mid * 1.5, hy), RT, hs, col=RC, f=GAE, alpha=ease((t - 1.0) / .5))
    for side, items, col, mk, t0s in ((-1, LI, LC, LM, .9), (1, RI, RC, RM, 1.6)):
        xc = mid / 2 if side < 0 else mid * 1.5
        for k, it in enumerate(items):
            t0 = t0s + k * 1.0 + (0 if side < 0 else len(LI) * .6)
            f = ease((t - t0) / .5)
            if f <= 0:
                continue
            y = BH * .30 + k * BH * (.20 if not VERT else .21)
            sz = c.fit(it, 60 if not VERT else 56, mid - 150)
            # paper chip
            w_ = c.tw(it, sz) + 70
            sh = 14 * (1 - f)
            c.rrect(xc - w_ / 2, y - 48 * K + sh, xc + w_ / 2, y + 48 * K + sh, 22, fill=(252, 247, 236, int(235 * f)))
            c.text((xc, y + sh), it, sz, col=INK, alpha=f)
            if mk in ("x", "v"):
                mark(c, mk, xc - w_ / 2 - 34, y, 18, ease((t - t0 - .3) / .4), col=(214, 70, 60, 255) if mk == "x" else (70, 170, 90, 255), w=7, seed=60 + k)
            if side < 0 and E("SHAKE", "1") == "1" and f >= 1:
                pass


def m_chat(c, t):
    """messenger chat between 'head' and 'deep mind'. env: CHAT 'R:msg|L:msg|L:#sigil', HN header name"""
    msgs = [m.split(":", 1) for m in E("CHAT", "R:나는 부자다!|L:음… 근데 아직 없잖아?|R:나는 부자다!!|L:아직 없다니까…|R:#sigil|L:오, 이건 알겠다").split("|")]
    pw, ph = (760, 700) if VERT else (820, 780)
    x0, y0 = BW / 2 - pw / 2, BH / 2 - ph / 2
    c.shadow(x0, y0, x0 + pw, y0 + ph, 40)
    c.rrect(x0, y0, x0 + pw, y0 + ph, 40, fill=(186, 206, 224, 255))
    c.rrect(x0, y0, x0 + pw, y0 + 100, 40, fill=(250, 250, 250, 255))
    c.d.rectangle([*c.P(x0, y0 + 60), *c.P(x0 + pw, y0 + 100)], fill=(250, 250, 250, 255))
    c.ell(x0 + 60, y0 + 50, 28, fill=(120, 96, 160, 255))
    c.text((x0 + 60, y0 + 50), "무", 30, col=(255, 255, 255, 255), f=UIB)
    c.text((x0 + 110, y0 + 50), E("HN", "내 마음 깊은 곳 (무의식)"), 34, col=(30, 30, 30, 255), f=UIB, anchor="lm")
    # schedule: each message appears at T; L messages preceded by typing dots
    T = []
    tt = .6
    for side, _ in msgs:
        if side == "L":
            tt += .7
        T.append(tt)
        tt += 1.0
    if E("CHT"):
        T = [float(x) for x in E("CHT").split(",")]
    # stack from bottom, scroll up as new messages arrive
    bubbles = []
    for (side, msg), t0 in zip(msgs, T):
        if t < t0:
            break
        bubbles.append((side, msg, t0))
    typing = None
    for (side, msg), t0 in zip(msgs, T):
        if side == "L" and t0 - .7 <= t < t0:
            typing = t0
    y = y0 + ph - 40
    items = list(reversed(bubbles))
    if typing:
        items = [("L", "…", None)] + items
    for side, msg, t0 in items:
        f = 1 if t0 is None else pop((t - t0) / .35)
        if msg == "#sigil":
            bh_, bw_ = 230, 230
        else:
            sz = 40
            bw_ = c.tw(msg, sz, UI) + 60
            bh_ = 84
        y -= bh_
        if y < y0 + 110:
            break
        if side == "R":
            bx1 = x0 + pw - 30; bx0 = bx1 - bw_
            fill = (254, 229, 0, 255)
        else:
            bx0 = x0 + 100; bx1 = bx0 + bw_
            fill = (255, 255, 255, 255)
            c.ell(x0 + 58, y + 30, 26, fill=(120, 96, 160, 255))
        cxb, cyb = (bx0 + bx1) / 2, y + bh_ / 2
        s_ = max(.2, f)
        hw, hh = bw_ / 2 * s_, bh_ / 2 * s_
        c.rrect(cxb - hw, cyb - hh, cxb + hw, cyb + hh, 26 * s_, fill=fill)
        if msg == "#sigil":
            sig = sigil_pts(cxb, cyb, 70 * s_)
            for k, st in enumerate(sig):
                c.line(st, 1, col=(60, 50, 90, 255), w=6 * s_, raw=True)
        elif msg == "…":
            for k in range(3):
                ph_ = (math.sin(t * 8 - k * .9) + 1) / 2
                c.ell(cxb - 22 + k * 22, cyb, 7, fill=(150, 150, 150, int(120 + 135 * ph_)))
        else:
            c.text((cxb, cyb), msg, 40 * s_, col=(25, 25, 25, 255), f=UI)
        y -= 26


def sigil_pts(cx, cy, r):
    """the example sigil for 나는 자유롭다 (ㄴㅈㅇㄹㅂㄷ): ㅇ circle in the centre, other jamo hung on it"""
    o = [(cx + r * .55 * math.cos(a), cy + r * .55 * math.sin(a)) for a in np.linspace(0, 6.283, 50)]
    ji = [(cx - r * .45, cy - r * 1.05), (cx + r * .45, cy - r * 1.05)]  # ㅈ on top: bar + two legs
    ji2 = [(cx + r * .05, cy - r * 1.05), (cx - r * .4, cy - r * .62)]
    ji3 = [(cx - r * .12, cy - r * .86), (cx + r * .32, cy - r * .5)]
    n_ = [(cx - r * 1.05, cy - r * .2), (cx - r * 1.05, cy + r * .55), (cx - r * .5, cy + r * .55)]  # ㄴ left
    ri = [(cx + r * .55, cy), (cx + r * 1.0, cy), (cx + r * 1.0, cy + r * .25), (cx + r * .7, cy + r * .25), (cx + r * .7, cy + r * .5), (cx + r * 1.05, cy + r * .5)]  # ㄹ right
    bi = [(cx - r * .3, cy + r * .55), (cx - r * .3, cy + r * 1.05), (cx + r * .3, cy + r * 1.05), (cx + r * .3, cy + r * .55)]  # ㅂ bottom
    bi2 = [(cx - r * .3, cy + r * .8), (cx + r * .3, cy + r * .8)]
    di = [(cx - r * .55, cy - r * .55), (cx - r * 1.0, cy - r * .55), (cx - r * 1.0, cy - r * .2)]  # ㄷ shares ㄴ's spine
    return [o, ji, ji2, ji3, n_, di, ri, bi, bi2]


def m_jamo(c, t):
    """step-by-step: sentence -> jamo -> strike vowels & repeats -> survivors. env: JW sentence"""
    word = E("JW", "나는자유롭다")
    syl = [ch for ch in word if ch != " "]
    n = len(syl)
    colw = BW / n
    y1 = BH * (.13 if VERT else .12)
    y2 = BH * (.42 if VERT else .44)
    y3 = BH * (.82 if VERT else .84)
    # phase timings
    T1, T2, T3, T4, T5 = [float(x) for x in E("JT", ".3,1.6,3.0,4.4,5.6").split(",")]
    JC = [float(x) for x in E("JC", "").split(",")] if E("JC") else None
    JD = float(E("JD", .9))
    for i, ch in enumerate(syl):
        x = colw * (i + .5)
        f = pop((t - T1 - i * .12) / .4)
        c.rrect(x - colw * .42, y1 - 66 * K, x + colw * .42, y1 + 66 * K, 18, fill=(252, 247, 236, int(255 * min(1, f))))
        c.text((x, y1), ch, 96 * max(.3, f), col=INK, f=GAE)
    seen = set()
    survivors = []
    for i, ch in enumerate(syl):
        x = colw * (i + .5)
        jm = split_syl(ch)
        fa = ease((t - T2 - i * .15) / .4)
        if fa <= 0:
            continue
        c.line([(x, y1 + 80 * K), (x, y2 - 90 * K)], fa, col=(246, 238, 222, 120), w=3, seed=i)
        m_ = len(jm)
        js = 64 if VERT else 66
        step = min(colw * .32, 64 * K)
        for j, jj in enumerate(jm):
            yy = y2 + (j - (m_ - 1) / 2) * step * 1.25
            vowel = jj in JUNG
            dup = (not vowel) and jj in seen
            keep = (not vowel) and not dup
            dim = ease((t - T3 - (0 if vowel else JD - .2)) / .4) if not keep else 0
            col = LIGHT if keep else tuple(int(LIGHT[q] * (1 - dim) + GREY[q] * dim * .7) for q in range(3)) + (255,)
            c.text((x, yy), jj, js * 1.7, col=col, f=GAE, alpha=fa)
            if vowel:
                fx = ease((t - T3 - i * .08) / .35)
                c.line([(x - 26, yy + 26), (x + 26, yy - 26)], fx, col=(238, 116, 92, 255), w=6, seed=100 + i * 7 + j, raw=True)
            elif dup:
                mark(c, "x", x, yy, 22, ease((t - T3 - JD) / .5), col=(238, 116, 92, 255), w=6, seed=200 + i)
            else:
                c.line(circ(x, yy, 38, 300 + i, 1.08), ease((t - (JC[len(survivors)] if JC else T4 + len(survivors) * .12)) / .4), col=GOLD, w=5, raw=True)
                survivors.append((x, yy, jj))
            if not vowel:
                seen.add(jj)
    # survivors drop to the bottom row
    m_ = len(survivors)
    if t > T5 - .2:
        gw = min(140 * K, BW * .9 / max(m_, 1))
        for k, (x, yy, jj) in enumerate(survivors):
            f = ease((t - T5 - k * .12) / .6)
            tx = BW / 2 + (k - (m_ - 1) / 2) * gw
            px, py = x + (tx - x) * f, yy + (y3 - yy) * f
            if f > 0:
                c.text((px, py), jj, 84 * 1.8, col=GOLD, f=GAE, alpha=min(1, f * 2))
        lab = E("JL", f"{m_}개만 남았어요")
        c.text((BW / 2, y3 + 100 * K if not VERT else y3 - 110), lab, 52, col=LIGHT, frac=ease((t - T5 - 1.0) / .6) * 1.01) if not VERT else None


def m_soil(c, t):
    """seed cross-section: dig it up daily (nothing grows) vs cover it (sprout). env: S1, S2"""
    gy = BH * .42
    x0, x1 = 40, BW - 40
    # soil block
    c.rrect(x0, gy, x1, BH - 20, 26, fill=(92, 64, 44, 255))
    rnd = random.Random(4)
    for _ in range(140):
        x, y = rnd.uniform(x0 + 20, x1 - 20), rnd.uniform(gy + 20, BH - 40)
        c.ell(x, y, rnd.uniform(2, 6), fill=(120, 88, 62, 255) if rnd.random() < .6 else (70, 48, 32, 255))
    c.line([(x0, gy), (x1, gy)], 1, col=(140, 110, 70, 255), w=8, seed=5)
    sx, sy = BW / 2, gy + BH * .26
    ph1, ph2 = 3.6, 4.3  # dig phase ends / cover phase starts
    S1, S2 = E("S1", "매일 파 보면"), E("S2", "덮어 두면")
    if t < ph1:
        c.text((BW / 2, BH * .10), S1, 72, col=(238, 116, 92, 255), f=GAE, alpha=ease(t / .4))
        # hole opens and closes three times
        dig = max(0.0, math.sin(min(t, ph1) / ph1 * math.pi * 3)) ** .6
        hw = 120 * dig
        if hw > 2:
            c.d.polygon([c.P(sx - hw, gy - 2), c.P(sx + hw, gy - 2), c.P(sx + hw * .5, sy + 10), c.P(sx - hw * .5, sy + 10)], fill=(46, 41, 37, 255))
            for k in range(3):  # flying dirt
                a_ = (t * 5 + k * 2.1) % 1
                c.ell(sx + (k - 1) * 90 * a_ + 60, gy - 80 * math.sin(a_ * math.pi), 9, fill=(120, 88, 62, int(255 * dig)))
            c.text((sx + 150, gy - 70), "?", 70, col=(246, 238, 222, 255), f=GAE, alpha=dig)
        day = 1 + int(t / ph1 * 6.9)
        c.text((BW - 130, BH * .24), f"{day}일째", 44, col=LIGHT, f=GAE, alpha=ease(t / .4))
        grow = 0.0
    else:
        c.text((BW / 2, BH * .10), S2, 72, col=GOLD, f=GAE, alpha=ease((t - ph1) / .4))
        grow = ease((t - ph2) / 2.6)
        day = 1 + int(min(1, max(0, (t - ph1) / 3.0)) * 6.9)
        c.text((BW - 130, BH * .24), f"{day}일째", 44, col=LIGHT, f=GAE, alpha=1)
    # seed
    c.d.ellipse([*c.P(sx - 22, sy - 14), *c.P(sx + 22, sy + 14)], fill=(200, 160, 90, 255), outline=(120, 90, 50, 255), width=3 * SS)
    if grow > 0:
        # roots
        for k, ang in enumerate((-.6, 0, .55)):
            L = 110 * grow
            pts = [(sx + math.sin(ang) * L * q + 8 * math.sin(q * 9 + k), sy + 10 + math.cos(ang) * L * q) for q in np.linspace(0, 1, 20)]
            c.line(pts, 1, col=(230, 210, 170, 255), w=4, raw=True)
        top = sy - (sy - gy + 170) * grow
        c.line([(sx, sy - 8), (sx + 6, (sy + top) / 2), (sx, top)], 1, col=(110, 190, 90, 255), w=9, seed=7)
        if grow > .55:
            g = ease((grow - .55) / .45)
            for sgn in (-1, 1):
                lx = sx + sgn * 70 * g
                c.d.ellipse([*c.P(min(sx, lx) - 4, top + 10 - 26 * g), *c.P(max(sx, lx) + 4, top + 10 + 14 * g)], fill=(120, 200, 100, 255))


def m_sigil(c, t):
    """jamo fly onto a paper card and become the sigil. env: SJ jamo order, SL label"""
    jam = E("SJ", "ㄴㅈㅇㄹㅂㄷ")
    pw, ph = (720, 640) if VERT else (760, 700)
    x0, y0 = BW / 2 - pw / 2, BH / 2 - ph / 2
    c.shadow(x0, y0, x0 + pw, y0 + ph, 20)
    c.rrect(x0, y0, x0 + pw, y0 + ph, 20, fill=PAPER)
    cx, cy, r = BW / 2, BH / 2 + 10, 210
    st = sigil_pts(cx, cy, r)
    groups = {"ㅇ": [0], "ㅈ": [1, 2, 3], "ㄴ": [4], "ㄷ": [5], "ㄹ": [6], "ㅂ": [7, 8]}
    order = [ch for ch in jam if ch in groups]
    rowy = y0 + 80
    n = len(order)
    for k, ch in enumerate(order):
        t0 = .8 + k * .75
        hx = x0 + pw * (k + .5) / n
        # anchor = first point of its first stroke
        ax, ay = st[groups[ch][0]][0]
        f = ease((t - t0) / .45)
        if f < 1:
            px, py = hx + (ax - hx) * f, rowy + (ay - rowy) * f
            c.text((px, py), ch, 120 * (1 - .5 * f), col=(140, 96, 60, 255), f=GAE, alpha=1 - f * .9)
        for gi in groups[ch]:
            c.line(st[gi], ease((t - t0 - .35) / .5), col=INK, w=8, raw=True)
    tl = .8 + n * .75 + .4
    g = ease((t - tl) / .6)
    if g > 0:
        c.text((BW / 2, y0 + ph - 50), E("SL", "나만의 시길 완성"), c.fit(E("SL", "나만의 시길 완성"), 54, pw - 80), col=RED, frac=g * 1.01)


def m_breath(c, t):
    """breath gauge around the sigil: inhale (fill) - hold (pulse) - exhale (burst). env: B1 B2 B3"""
    lab = [E("B1", "깊게 들이마시고"), E("B2", "멈추고, 바라보기"), E("B3", "후-")]
    cx, cy, R = BW / 2, BH * .52, (250 if VERT else 270)
    T0, T1, T2 = [float(x) for x in E("BT", "0,2.2,4.6").split(",")]
    if t < T0:
        fill, k = 0.0, -1
    elif t < T1:
        fill, k = ease((t - T0) / (T1 - T0)), 0
    elif t < T2:
        fill, k = 1.0, 1
    else:
        fill, k = max(0.0, 1 - ease((t - T2) / .8)), 2
    c.line([(cx + R * math.cos(a_), cy + R * math.sin(a_)) for a_ in np.linspace(0, 6.3, 160)], 1, col=(246, 238, 222, 60), w=14, raw=True)
    arc = [(cx + R * math.cos(-math.pi / 2 + 6.283 * q), cy + R * math.sin(-math.pi / 2 + 6.283 * q)) for q in np.linspace(0, fill, max(2, int(120 * fill)))]
    if fill > .01:
        c.line(arc, 1, col=GOLD if k < 2 else CBLUE, w=14, raw=True)
    pul = 1 + (.04 * math.sin(t * 6) if k == 1 else 0)
    for s_ in sigil_pts(cx, cy, 120 * pul):
        c.line(s_, 1, col=LIGHT, w=7, raw=True)
    if k == 2:  # exhale: soft white flash = blank mind
        a_ = max(0.0, 1 - (t - T2) / 1.6)
        soft_disc(c, cx, cy, R * 1.4, (255, 250, 235), a_ * .8)
    for i, L in enumerate(lab):
        on = i == k
        c.text((BW / 2, BH * .07 if VERT else BH * .06), L, 66, col=GOLD if i < 2 else CBLUE, f=GAE, alpha=1.0 if on else 0)
    if k == -1:
        c.text((BW / 2, BH * .07 if VERT else BH * .06), E("B0", "시길을 눈앞에"), 66, col=LIGHT, f=GAE, alpha=ease(t / .5))
    if k == 1:
        c.text((cx, cy + R + 70), E("B4", "편하게 참을 수 있는 만큼만"), 44, col=LIGHT, alpha=ease((t - T1) / .5))


def soft_disc(c, x, y, r, col, a):
    if a <= 0:
        return
    lay = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse([*c.P(x - r * .6, y - r * .6), *c.P(x + r * .6, y + r * .6)], fill=col + (int(220 * a),))
    lay = lay.resize((lay.width // 8, lay.height // 8)).filter(ImageFilter.GaussianBlur(r * SS / 8 * .35)).resize(lay.size)
    c.im = Image.alpha_composite(c.im, lay)
    c.d = ImageDraw.Draw(c.im)


def m_thought(c, t):
    """worry bubbles growing around a head. env: TB bubbles '|', TT bottom text"""
    bub = E("TB", "아직 없어|아직 안 됐어|왜 안 오지?").split("|")
    hx, hy = BW / 2, BH * .62
    r = 120 if VERT else 140
    # head + shoulders silhouette
    c.ell(hx, hy - r * .2, r * .8, fill=(90, 80, 72, 255))
    c.d.chord([*c.P(hx - r * 1.6, hy + r * .7), *c.P(hx + r * 1.6, hy + r * 3.2)], 180, 360, fill=(90, 80, 72, 255))
    pos = [(-1, -.9), (1, -1.05), (0, -1.75)] if not VERT else [(-.9, -1.3), (.9, -1.45), (0, -2.1)]
    for k, b in enumerate(bub):
        t0 = .5 + k * 1.0
        g = pop((t - t0) / .4)
        if g <= 0:
            continue
        grow = 1 + .25 * ease((t - t0 - .4) / 3.0)
        px, py = pos[k % 3]
        bx, by = hx + px * BW * (.30 if not VERT else .26), hy + py * r * 1.6
        sz = 58 * g * grow
        w_ = c.tw(b, sz, GAE) + 70 * g
        h_ = 100 * g * grow * K
        c.rrect(bx - w_ / 2, by - h_ / 2, bx + w_ / 2, by + h_ / 2, h_ / 2, fill=(252, 247, 236, 255))
        for q, rr in enumerate((14, 9)):
            tx = bx + (hx - bx) * (.55 + q * .2)
            ty = by + h_ / 2 + 20 + q * 26
            c.ell(tx, ty, rr * g, fill=(252, 247, 236, 255))
        c.text((bx, by), b, sz, col=(200, 70, 55, 255), f=GAE)
    tt = E("TT", "소원이 걱정이 되는 순간")
    c.text((BW / 2, BH * .96 if not VERT else BH * .98), tt, 56, col=GOLD, frac=ease((t - 3.8) / .7) * 1.01)


def m_iceberg(c, t):
    """iceberg: small 'head' above water, huge 'deep mind' below. env: IA above label, IB below label, IC sub"""
    wy = BH * .34
    # water
    c.rrect(0, wy, BW, BH, 30, fill=(28, 60, 90, int(255 * ease(t / .5))))
    for k in range(4):
        pts = [(x, wy + 6 * math.sin(x / 40 + t * 2 + k)) for x in range(0, int(BW), 12)]
        c.line(pts, 1, col=(120, 180, 220, 140), w=3, raw=True)
    cx = BW / 2
    up = ease((t - .4) / .8)
    top = [(cx - 110, wy), (cx - 50, wy - 150 * up), (cx + 10, wy - 110 * up), (cx + 60, wy - 170 * up), (cx + 120, wy)]
    c.d.polygon([c.P(*p) for p in top], fill=(235, 245, 252, 255))
    dn = ease((t - 1.6) / 1.2)
    deep = BH * .62 * dn
    Sx = 1.0 if VERT else 1.75
    body = [(cx - 110, wy), (cx - 330 * Sx, wy + deep * .45), (cx - 260 * Sx, wy + deep * .9), (cx - 60 * Sx, wy + deep), (cx + 200 * Sx, wy + deep * .85), (cx + 340 * Sx, wy + deep * .4), (cx + 120, wy)]
    if dn > 0:
        c.d.polygon([c.P(*p) for p in body], fill=(150, 195, 225, 200))
    c.text((cx + 300 if not VERT else cx + 250, wy - 90), E("IA", "머리 (생각)"), 56, col=LIGHT, f=GAE, alpha=ease((t - 1.0) / .5))
    c.text((cx, wy + deep * .5 if dn > 0 else wy + 50), E("IB", "무의식"), 84, col=(20, 40, 70, 255), f=GAE, alpha=ease((t - 2.6) / .5))
    c.text((cx, wy + deep * .5 + 90 * K), E("IC", "잠잘 때도 일하는 또 다른 나"), 48, col=(20, 40, 70, 255), frac=ease((t - 3.3) / .8) * 1.01)


def m_notebook(c, t):
    """lined notebook page with numbered rules ticked off. env: NT title, NL lines '|'"""
    title = E("NT", "소원 문장 규칙")
    lines = E("NL", "짧게, 한 줄로|이미 이뤄진 것처럼 (현재형)|안, 못 빼기").split("|")
    pw, ph = (860, 660) if VERT else (1100, 720)
    x0, y0 = BW / 2 - pw / 2, BH / 2 - ph / 2
    c.shadow(x0, y0, x0 + pw, y0 + ph, 12)
    c.rrect(x0, y0, x0 + pw, y0 + ph, 12, fill=(250, 248, 240, 255))
    for k in range(9):
        y = y0 + 150 + k * 64
        if y < y0 + ph - 30:
            c.d.line([c.P(x0 + 30, y), c.P(x0 + pw - 30, y)], fill=(170, 200, 230, 255), width=2 * SS)
    c.d.line([c.P(x0 + 110, y0 + 20), c.P(x0 + 110, y0 + ph - 20)], fill=(235, 140, 140, 255), width=3 * SS)
    for k in range(5):  # spiral holes
        c.ell(x0 + 45, y0 + 90 + k * (ph - 180) / 4, 12, fill=(46, 41, 37, 255))
    c.text((x0 + pw / 2 + 40, y0 + 85), title, 70, col=INK, frac=ease(t / .8) * 1.01)
    for k, ln in enumerate(lines):
        y = y0 + 230 + k * 150 * (1 if not VERT else .95)
        t0 = 1.0 + k * 1.4
        c.text((x0 + 150, y), f"{k + 1}.", 62, col=RED, f=PEN, anchor="lm", alpha=ease((t - t0) / .3))
        c.text((x0 + 220, y), ln, c.fit(ln, 62, pw - 320), col=INK, anchor="lm", frac=ease((t - t0) / .7) * 1.01)
        mark(c, "v", x0 + pw - 80, y, 26, ease((t - t0 - .8) / .4), col=(70, 160, 90, 255), w=8, seed=30 + k)
        if E("NHI", "") == str(k + 1):
            w_ = c.tw(ln, c.fit(ln, 62, pw - 320))
            if t > t0 + 1.0:
                lay = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
                ImageDraw.Draw(lay).rounded_rectangle([*c.P(x0 + 210, y - 30), *c.P(x0 + 230 + w_ * ease((t - t0 - 1.0) / .5), y + 30)], 10 * SS, fill=(255, 210, 80, 120))
                c.im = Image.alpha_composite(c.im, lay); c.d = ImageDraw.Draw(c.im)


def m_phone(c, t):
    """phone lock screen with the sigil as wallpaper; daily glances counter. env: PT caption"""
    pw, ph = (420, 820) if not VERT else (400, 700)
    x0, y0 = BW / 2 - pw / 2, BH / 2 - ph / 2 + (0 if not VERT else 0)
    sl = ease(t / .6)
    y0 += (1 - sl) * 300
    c.shadow(x0, y0, x0 + pw, y0 + ph, 56)
    c.rrect(x0, y0, x0 + pw, y0 + ph, 56, fill=(20, 20, 24, 255))
    c.rrect(x0 + 14, y0 + 14, x0 + pw - 14, y0 + ph - 14, 44, fill=(40, 34, 70, 255))
    glow = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    c.rrect(x0 + pw / 2 - 60, y0 + 28, x0 + pw / 2 + 60, y0 + 56, 14, fill=(10, 10, 12, 255))
    wake = .55 + .45 * abs(math.sin(t * 1.2))
    c.text((x0 + pw / 2, y0 + 150), "7:30", 96, col=(255, 255, 255, int(255 * wake)), f=UIB)
    for s_ in sigil_pts(x0 + pw / 2, y0 + ph * .6, 95):
        c.line(s_, 1, col=(255, 214, 120, int(255 * wake)), w=6, raw=True)
    day = 1 + int(min(1, t / (SEC * .8)) * 29)
    c.text((x0 + pw + (230 if not VERT else 0), y0 + ph / 2 if not VERT else y0 - 50), f"{day}일째", 64, col=GOLD, f=GAE, alpha=sl) if not VERT else c.text((BW / 2, y0 - 40), f"{day}일째", 56, col=GOLD, f=GAE, alpha=sl)
    if not VERT:
        c.text((x0 - 260, y0 + ph / 2), E("PT", "그냥 익숙한 무늬"), 56, col=LIGHT, frac=ease((t - 3.0) / .8) * 1.01)


def m_stamp(c, t):
    """a note card gets a big stamp. env: ST card text, SP stamp text"""
    cw, ch = (900, 520) if not VERT else (860, 520)
    x0, y0 = BW / 2 - cw / 2, BH / 2 - ch / 2
    c.shadow(x0, y0, x0 + cw, y0 + ch, 16)
    c.rrect(x0, y0, x0 + cw, y0 + ch, 16, fill=PAPER)
    lines = E("ST", "이뤄졌나?|아직인가?|오늘은?").split("|")
    tl = Cv()
    for k, ln in enumerate(lines):
        tl.text((x0 + cw / 2, y0 + 110 + k * 140), ln, 66, col=INK, alpha=ease((t - .3 - k * .5) / .4))
    c.paste(tl, alpha=1 - .8 * ease((t - 2.2) / .3))
    g = (t - 2.2) / .25
    if g > 0:
        sc = 1 + 1.6 * max(0, 1 - g)
        a_ = min(1, g)
        sp = E("SP", "확인 금지")
        lay = Cv()
        rw, rh = 560 * sc, 200 * sc
        lay.rrect(BW / 2 - rw / 2, BH / 2 - rh / 2, BW / 2 + rw / 2, BH / 2 + rh / 2, 30 * sc, outline=(214, 60, 50, 255), w=12 * sc)
        lay.text((BW / 2, BH / 2), sp, 110 * sc, col=(214, 60, 50, 255), f=GAE)
        im = lay.im.rotate(-8, center=c.P(BW / 2, BH / 2), resample=Image.BICUBIC)
        a = np.asarray(im.getchannel("A"), np.float32) * a_
        a *= (noise(im.width, im.height, 31, 2, 60) * 1.2 + 215).clip(80, 255) / 255.0
        im.putalpha(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
        c.im = Image.alpha_composite(c.im, im); c.d = ImageDraw.Draw(c.im)


def m_sticky(c, t):
    """sticky notes popping onto a cork board. env: SN notes '|', STT title"""
    notes = E("SN", "오늘 발표 편안하게 잘한다|이번 주 잠을 푹 잔다|소원 하나에 시길 하나").split("|")
    cols = [(255, 236, 140, 255), (190, 230, 200, 255), (250, 200, 210, 255), (190, 215, 245, 255)]
    c.rrect(20, 20, BW - 20, BH - 20, 24, fill=(160, 120, 80, 255))
    rnd = random.Random(5)
    for _ in range(300):
        c.ell(rnd.uniform(40, BW - 40), rnd.uniform(40, BH - 40), rnd.uniform(1.5, 4), fill=(130, 95, 60, 255))
    n = len(notes)
    for k, nt in enumerate(notes):
        t0 = .4 + k * 1.1
        g = pop((t - t0) / .35)
        if g <= 0:
            continue
        if VERT:
            cx, cy = BW / 2 + (k % 2 - .5) * 260, 140 + k * 200
        else:
            cx, cy = BW * (k + .5) / n, BH / 2 + (k % 2 - .5) * 120
        sz = 470 * g if not VERT else 400 * g
        lay = Cv()
        lay.shadow(cx - sz / 2, cy - sz / 2 * .8, cx + sz / 2, cy + sz / 2 * .8, 4, a=90, off=8, blur=8)
        lay.rrect(cx - sz / 2, cy - sz / 2 * .8, cx + sz / 2, cy + sz / 2 * .8, 4, fill=cols[k % 4])
        lay.ell(cx, cy - sz * .34, 12 * g, fill=(214, 60, 50, 255))
        ws = nt.split(" ")
        half = (len(ws) + 1) // 2
        l1, l2 = " ".join(ws[:half]), " ".join(ws[half:])
        fs = lay.fit(max(l1, l2, key=len), 74 * g, sz - 60)
        lay.text((cx, cy - 30 * g), l1, fs, col=INK)
        lay.text((cx, cy + 70 * g), l2, fs, col=INK)
        im = lay.im.rotate((k % 3 - 1) * 4, center=lay.P(cx, cy), resample=Image.BICUBIC)
        c.im = Image.alpha_composite(c.im, im); c.d = ImageDraw.Draw(c.im)


def m_comments(c, t):
    """comment list filling with the same one-liner. env: CM comment, CN count"""
    cm = E("CM", "시길 완성")
    names = ["별빛", "하루", "숲길", "온기", "새벽"]
    pw = 1000 if not VERT else 900
    x0 = BW / 2 - pw / 2
    c.text((x0 + 20, 70), E("CH", "댓글"), 56, col=LIGHT, f=UIB, anchor="lm", alpha=ease(t / .4))
    for k, nm in enumerate(names):
        t0 = .6 + k * .7
        g = ease((t - t0) / .35)
        if g <= 0:
            continue
        y = 190 + k * 128 + (1 - g) * 30
        c.ell(x0 + 50, y, 42, fill=[(120, 96, 160, 255), (200, 120, 90, 255), (90, 150, 120, 255), (90, 130, 190, 255), (190, 150, 80, 255), (160, 90, 130, 255)][k])
        c.text((x0 + 50, y), nm[0], 34, col=(255, 255, 255, 255), f=UIB)
        c.text((x0 + 120, y - 24), nm, 30, col=(190, 182, 170, int(255 * g)), f=UI, anchor="lm")
        c.text((x0 + 120, y + 24), cm, 46, col=(246, 238, 222, int(255 * g)), f=UI, anchor="lm")
        c.text((x0 + pw - 40, y + 5), "♡", 46, col=(238, 116, 92, int(255 * g)), f=UI)


MODES = {"chalk": m_chalk, "split": m_split, "chat": m_chat, "jamo": m_jamo, "soil": m_soil, "sigil": m_sigil, "breath2": m_breath, "thought": m_thought, "iceberg": m_iceberg, "notebook": m_notebook, "phone": m_phone, "stamp": m_stamp, "sticky": m_sticky, "comments": m_comments}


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
