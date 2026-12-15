"""EP046 hand-drawn motion graphics on warm paper (free, Pillow).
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
INK = LIGHT if MODE in ("vote", "trynow", "tags", "box", "box_open", "timeline", "door_close", "door_open", "levelup", "three", "three1", "three2", "three3") else DARKINK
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


def draw(i):
    t = i / FPS * float(os.environ.get("SPEED", 1))
    c = C()
    cx, cy = BW / 2, BH / 2
    if MODE == "flip":
        T = 2.2  # flip moment
        a = min(1, max(0, (t - T) / 0.7))
        sx = math.cos(a * math.pi)
        front = sx >= 0
        w, h = (620, 520) if VERT else (900, 700)
        card(c, cx, cy, w, h, sx, (255, 251, 242, 255) if front else (255, 240, 208, 255))
        if abs(sx) > 0.15:
            al = min(1, abs(sx) * 1.4)
            if front:
                c.text((cx, cy - (170 if VERT else 240)), os.environ.get("FLIP_A1", "그때는"), 64, alpha=al * ease(t * 2))
                face(c, cx, cy - 10, 95, "sad", min(1, t / 1.0), 21)
                c.text((cx, cy + (165 if VERT else 230)), os.environ.get("FLIP_A2", "최악이었던 일"), 80, alpha=al * ease(t * 2 - .4))
            else:
                k = t - T - 0.35
                c.text((cx, cy - (170 if VERT else 240)), os.environ.get("FLIP_B1", "지나고 보니"), 64, alpha=al)
                if os.environ.get("FLIP_ICON", "heart") == "heart":
                    heart(c, cx, cy - 5, 5.6 if VERT else 7, ease(k / 1.0))
                c.marker(cx - (240 if VERT else 330), cy + (172 if VERT else 238), cx + (240 if VERT else 330), ease((k - .8) / .6), h=60)
                c.text((cx, cy + (165 if VERT else 230)), os.environ.get("FLIP_B2", "고마운 일"), 88, col=RED, alpha=al * ease(k * 2))
    elif MODE == "timeline":
        ys = cy + 40
        xs = [cx - BW * .34, cx, cx + BW * .34] if VERT else [cx - 520, cx, cx + 520]
        labels = os.environ.get("TL_LABELS", "약속 취소|혼자 간 전시|소중한 사람").split("|")
        icons = os.environ.get("TL_ICONS", "sad,frame,heart").split(",")
        c.text((cx, 90), os.environ.get("TL_TITLE", "그 일이 없었다면?"), 76, frac=ease(t / 1.1) * 1.01)
        for k, x in enumerate(xs):
            t0 = 0.6 + k * 1.15
            col = RED if k == 2 else INK
            c.line(circle_pts(x, ys, 92, 40 + k), ease((t - t0) / .6), col=col, w=6, raw=True)
            ic = icons[k]
            if ic == "sad":
                face(c, x, ys, 52, "sad", ease((t - t0) / .8), 61)
            elif ic == "sprout":
                fr = ease((t - t0) / .7)
                c.line([(x, ys + 40), (x, ys - 20)], fr, col=(70, 130, 80, 255), w=6, seed=73)
                c.line([(x, ys - 5), (x - 30, ys - 30), (x - 45, ys - 12), (x, ys - 5)], fr, col=(70, 130, 80, 255), w=5, seed=74)
                c.line([(x, ys - 18), (x + 32, ys - 42), (x + 46, ys - 22), (x, ys - 18)], fr, col=(70, 130, 80, 255), w=5, seed=75)
                c.line([(x - 45, ys + 40), (x + 45, ys + 40)], fr, w=5, seed=76)
            elif ic == "star":
                pts = [(x + (48 if j % 2 == 0 else 20) * math.cos(-math.pi / 2 + j * math.pi / 5), ys + (48 if j % 2 == 0 else 20) * math.sin(-math.pi / 2 + j * math.pi / 5)) for j in range(11)]
                c.line(pts, ease((t - t0) / .7), col=RED, w=6, seed=77)
            elif ic == "frame":  # tiny framed picture
                fr = ease((t - t0) / .7)
                c.line([(x - 45, ys - 34), (x + 45, ys - 34), (x + 45, ys + 34), (x - 45, ys + 34), (x - 45, ys - 34)], fr, w=5, seed=71)
                c.line([(x - 35, ys + 22), (x - 8, ys - 8), (x + 10, ys + 10), (x + 22, ys - 2), (x + 35, ys + 22)], fr, w=4, seed=72)
            else:
                heart(c, x, ys + 2, 2.9, ease((t - t0) / .7))
            c.text((x, ys + 150), labels[k], 54 if VERT else 60, col=col, alpha=ease((t - t0 - .3) * 2.5))
            if k < 2:
                arrow(c, (x + 105, ys), (xs[k + 1] - 105, ys), ease((t - t0 - .55) / .55), 80 + k)
        if t > 4.4:
            hw = c.tw(labels[2], 54 if VERT else 60) / 2 + 16
            c.marker(xs[2] - hw, ys + 152, xs[2] + hw, ease((t - 4.4) / .5), h=58 * TS, col=(255, 206, 84, 235) if INK == LIGHT else YEL)
            c.text((xs[2], ys + 150), labels[2], 54 if VERT else 60, col=DARKINK if INK == LIGHT else RED)
    elif MODE in ("door_close", "door_open"):
        dh = 500 if VERT else 640
        dcx = cx if VERT else cx - 260
        by = cy + dh / 2 + (70 if VERT else 0)
        if MODE == "door_close":
            op = 1 - ease((t - 1.6) / .5)
            # slam shake
            sh = 6 * math.sin(t * 60) * max(0, 1 - (t - 2.1) * 4) if t > 2.1 else 0
            door(c, dcx + sh, by, 270 if VERT else 330, dh, op, 0.6, 5)
            tx = cx if VERT else cx + 380
            ty = 40 if VERT else cy - 120
            c.text((tx, ty), "망했다.", 84, col=RED, frac=ease(t / .6) * 1.01)
            c.text((tx, ty + (0 if VERT else 120)) if not VERT else (tx, ty), "", 10)
            if not VERT:
                c.text((tx, ty + 120), "끝났다.", 84, col=RED, frac=ease((t - .6) / .6) * 1.01)
            if t > 2.4 and not VERT:
                c.text((tx, (BH - 30) if VERT else cy + 200), "마음의 문이 닫혀요", 60 if VERT else 66, alpha=ease((t - 2.4) * 2))
        else:
            op = ease((t - 1.2) / 1.6) * 0.75
            door(c, dcx, by, 270 if VERT else 330, dh, op, 1.0, 5)
            tx = cx if VERT else cx + 380
            c.text((tx, 40 if VERT else cy - 140), "아직 몰라", 92, col=RED, frac=ease(t / .8) * 1.01)
            if not VERT:
                gauge(c, tx, cy + 190, 190, ease((t - 1.4) / 1.8) * 0.8, ease((t - .8) / 1.2), 91)
    elif MODE == "memo":
        pw, ph = (860, 600) if VERT else (1450, 680)
        x0, y0 = cx - pw / 2, cy - ph / 2
        c.d.rounded_rectangle([x0 * SS, y0 * SS, (x0 + pw) * SS, (y0 + ph) * SS], int(18 * SS), fill=(255, 253, 246, 255))
        for k in range(1, 6):
            yy = y0 + k * ph / 6
            c.d.line([(x0 + 30) * SS, yy * SS, (x0 + pw - 30) * SS, yy * SS], fill=(150, 180, 210, 140), width=2 * SS)
        c.d.line([(x0 + 90) * SS, y0 * SS, (x0 + 90) * SS, (y0 + ph) * SS], fill=(220, 120, 120, 150), width=2 * SS)
        for k in range(7):
            hx = x0 + 60 + k * (pw - 120) / 6
            c.line(circle_pts(hx, y0 - 2, 14, 100 + k, 1.0), 1, w=4, raw=True)
        l1, l2 = os.environ.get("MEMO", "근데 이게 어떻게 될지는|아직 몰라.").split("|")
        r1 = ease((t - .3) / 1.8)
        r2 = ease((t - 2.3) / .9)
        c.text((cx + 20, y0 + ph * .36), l1, 76 if VERT else 86, frac=r1 * 1.01)
        s2 = int(os.environ.get("MEMO_SIZE2", 120))
        w2 = c.tw(l2, s2)
        if t > 3.4:
            c.marker(cx + 20 - w2 / 2 - 14, y0 + ph * .68 + 8, cx + 20 + w2 / 2 + 14, ease((t - 3.4) / .5), h=74)
        c.text((cx + 20, y0 + ph * .68), l2, s2, col=RED, frac=r2 * 1.01)
    elif MODE == "levelup":
        # XP bar filling with three hard stages
        x0, x1 = cx - BW * .4, cx + BW * .4
        yb = cy + 60
        c.text((cx, 70), "힘든 판 = 경험치", 82, frac=ease(t / 1.0) * 1.01)
        c.line([(x0, yb - 40), (x1, yb - 40), (x1, yb + 40), (x0, yb + 40), (x0, yb - 40)], ease((t - .4) / .8), w=6, seed=7)
        fill = ease((t - 1.2) / 3.0)
        if fill > 0:
            ov = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).rectangle([(x0 + 10) * SS, (yb - 30) * SS, (x0 + 10 + (x1 - x0 - 20) * fill) * SS, (yb + 30) * SS], fill=(255, 196, 70, 230))
            c.im = Image.alpha_composite(c.im, ov); c.d = ImageDraw.Draw(c.im)
        stg = ["거절", "혼자 버틴 시기", "관계의 상처"]
        for k, s_ in enumerate(stg):
            xx = x0 + (x1 - x0) * (0.17 + 0.33 * k)
            c.text((xx, yb - 110), s_, 50, alpha=ease((t - 1.4 - k * .9) * 2))
            arrow(c, (xx, yb - 80), (xx, yb - 48), ease((t - 1.6 - k * .9) / .4), 200 + k, w=5)
        c.text((cx, yb + 140), "LEVEL UP", 96, col=RED, font=GAE, alpha=ease((t - 4.3) * 2))
    elif MODE in ("three", "three1", "three2", "three3"):
        items = os.environ.get("THREE", "감정은 다 느끼고 + 아직 몰라|또 얼마나 좋은 일이 생기려고?|좋은 일엔 조용히 감사").split("|")
        hi = {"three": 3, "three1": 0, "three2": 1, "three3": 2}[MODE]
        for k, s_ in enumerate(items):
            yy = (120 if VERT else 150) + k * (BH - (200 if VERT else 280)) / 2.0
            on = ease((t - .3 - k * .7) * 2) if hi == 3 else 1
            col = RED if k == hi else INK
            al = on if (hi == 3 or k == hi) else 0.35
            c.text((110 if VERT else 260, yy), f"{k+1}.", 74, col=col, anchor="lm", alpha=al)
            c.text((190 if VERT else 370, yy), s_, 70, col=col, anchor="lm", alpha=al)
            if k == hi:
                c.line(circle_pts(140 if VERT else 300, yy, 46 * TS, 300 + k), ease((t - .6) / .6), col=RED, w=5, raw=True)
    elif MODE == "reflect":
        qs = ["그 일 덕분에 만난 사람은?", "그 일 덕분에 시작된 건?", "나는 어떻게 달라졌지?"]
        pw, ph = BW * (.8 if VERT else .9), BH * .9
        x0, y0 = cx - pw / 2, cy - ph / 2
        c.d.rounded_rectangle([x0 * SS, y0 * SS, (x0 + pw) * SS, (y0 + ph) * SS], int(18 * SS), fill=(255, 253, 246, 255))
        for k, q in enumerate(qs):
            yy = y0 + ph * (0.22 + k * 0.28)
            col = RED if k == 2 else INK
            c.line([(x0 + 70, yy - 22), (x0 + 112, yy - 22), (x0 + 112, yy + 20), (x0 + 70, yy + 20), (x0 + 70, yy - 22)], ease((t - .3 - k * 1.4) * 3), w=5, seed=500 + k)
            c.text((x0 + 140, yy), q, 72, col=col, anchor="lm", frac=ease((t - .4 - k * 1.4) / 1.0) * 1.01)
            if t > .4 + k * 1.4 + 1.1:
                c.line([(x0 + 76, yy - 4), (x0 + 92, yy + 14), (x0 + 122, yy - 26)], ease((t - .4 - k * 1.4 - 1.1) / .3), col=RED, w=6, seed=400 + k)
        if t > 4.8:
            c.marker(x0 + 130, y0 + ph * .78 + 6, x0 + 140 + c.tw(qs[2], 72) + 10, ease((t - 4.8) / .5), h=64)
            c.text((x0 + 140, y0 + ph * .78), qs[2], 72, col=RED, anchor="lm")
    elif MODE == "letter":
        # handwritten letter: plain ink part, then a red "filled-in" part on an underline
        lines = os.environ.get("LETTER", "1년 전의 나에게.|나 드디어 [책이 나왔어].|고마워, 그때 [한 줄씩 써 줘서].").split("|")
        pw, ph = (980, 680) if VERT else (1400, 700)
        x0, y0 = cx - pw / 2, cy - ph / 2
        c.d.rounded_rectangle([x0 * SS, y0 * SS, (x0 + pw) * SS, (y0 + ph) * SS], int(14 * SS), fill=(252, 247, 236, 255))
        n = len(lines)
        for k in range(1, n + 1):
            yy = y0 + 40 + k * (ph - 60) / (n + 0.6)
            c.d.line([(x0 + 40) * SS, (yy + 32) * SS, (x0 + pw - 40) * SS, (yy + 32) * SS], fill=(170, 190, 215, 150), width=2 * SS)
        per = float(os.environ.get("LINE_T", 1.3))
        sz = int(os.environ.get("LETTER_SIZE", 74 if VERT else 72))
        for k, ln in enumerate(lines):
            yy = y0 + 40 + (k + 1) * (ph - 60) / (n + 0.6)
            t0 = 0.3 + k * per
            if "[" in ln:
                a, rest = ln.split("[", 1); b, tail = rest.split("]", 1)
            else:
                a, b, tail = ln, "", ""
            xa = x0 + 70
            fa = ease((t - t0) / (per * 0.45))
            c.text((xa, yy), a, sz, anchor="lm", frac=fa * 1.01)
            if b:
                wa = c.tw(a, sz)
                wb = c.tw(b, sz)
                ub = ease((t - t0 - per * 0.4) / 0.25)
                c.line([(xa + wa + 8, yy + 30), (xa + wa + wb + 24, yy + 30)], ub, col=RED, w=4, seed=600 + k)
                c.text((xa + wa + 14, yy - 2), b, sz, col=RED, anchor="lm", frac=ease((t - t0 - per * 0.5) / (per * 0.45)) * 1.01)
                c.text((xa + wa + wb + 28, yy), tail, sz, anchor="lm", frac=ease((t - t0 - per * 0.95) / 0.2) * 1.01)
    elif MODE == "trynow":
        ttl = os.environ.get("TRY_TITLE", "지금 따라 해 보세요")
        ph_ = os.environ.get("TRY_TEXT", "아, 나 지금 ___구나")
        c.d.rounded_rectangle([(cx - BW * .44) * SS, 20 * SS, (cx + BW * .44) * SS, 130 * SS], int(60 * SS), fill=(238, 116, 92, 255))
        c.text((cx, 72), ttl, 60, col=LIGHT, alpha=ease(t * 3))
        c.text((cx, 230), ph_, 78, frac=ease((t - .5) / 1.0) * 1.01)
        # breathing circle: grows 0-3s (inhale), shrinks 3-6s (exhale)
        ph2 = (t - 1.2) % 6
        r0 = 100 + 150 * (math.sin(min(ph2, 3) / 3 * math.pi / 2) if ph2 < 3 else math.cos((ph2 - 3) / 3 * math.pi / 2))
        if t > 1.2:
            ov = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).ellipse([(cx - r0) * SS, (cy + 140 - r0) * SS, (cx + r0) * SS, (cy + 140 + r0) * SS], fill=(255, 206, 84, 70))
            c.im = Image.alpha_composite(c.im, ov.filter(ImageFilter.GaussianBlur(6 * SS))); c.d = ImageDraw.Draw(c.im)
            c.line(circle_pts(cx, cy + 140, r0, 700, 1.0), 1, w=5, raw=True)
            c.text((cx, cy + 140), "들이쉬고" if ph2 < 3 else "내쉬고", 70, col=LIGHT)
    elif MODE == "steps":
        items = os.environ.get("STEPS", "알아차리기|이름 붙이기|받아들이기").split("|")
        per = float(os.environ.get("STEP_T", 1.4))
        pw, ph = (860, 620) if VERT else (1300, 700)
        x0, y0 = cx - pw / 2, cy - ph / 2
        c.d.rounded_rectangle([x0 * SS, y0 * SS, (x0 + pw) * SS, (y0 + ph) * SS], int(14 * SS), fill=(252, 247, 236, 255))
        c.text((x0 + 60, y0 + 70), os.environ.get("STEPS_TITLE", "감정 받아들이기"), 60, col=RED, anchor="lm", frac=ease(t / .6) * 1.01)
        c.line([(x0 + 60, y0 + 112), (x0 + 60 + c.tw(os.environ.get("STEPS_TITLE", "감정 받아들이기"), 60), y0 + 112)], ease((t - .5) / .4), col=RED, w=4, seed=650)
        for k, it in enumerate(items):
            yy = y0 + 200 + k * (ph - 240) / max(1, len(items) - 0.4)
            t0 = 0.7 + k * per
            c.text((x0 + 70, yy), f"{k+1}.", 70, anchor="lm", alpha=ease((t - t0) * 3))
            c.text((x0 + 150, yy), it, 70, anchor="lm", frac=ease((t - t0) / (per * .5)) * 1.01)
            if t > t0 + per * .7:
                xe = x0 + 150 + c.tw(it, 70) + 40
                c.line([(xe, yy), (xe + 18, yy + 20), (xe + 52, yy - 26)], ease((t - t0 - per * .7) / .25), col=RED, w=7, seed=660 + k)
    elif MODE == "checklist":
        items = os.environ.get("CHECK", "1년 뒤의 나에게 편지 쓰기|걱정이에게 운전은 내가|2분짜리 한 표").split("|")
        pw, ph = (880, 640) if VERT else (1300, 720)
        x0, y0 = cx - pw / 2, cy - ph / 2
        c.d.rounded_rectangle([x0 * SS, y0 * SS, (x0 + pw) * SS, (y0 + ph) * SS], int(14 * SS), fill=(252, 247, 236, 255))
        c.text((cx, y0 + 80), os.environ.get("CHECK_TITLE", "오늘 할 일"), 70, col=RED, frac=ease(t / .6) * 1.01)
        for k, it in enumerate(items):
            yy = y0 + 210 + k * (ph - 260) / max(1, len(items) - 0.5)
            t0 = 0.6 + k * 1.0
            c.line([(x0 + 70, yy - 26), (x0 + 122, yy - 26), (x0 + 122, yy + 26), (x0 + 70, yy + 26), (x0 + 70, yy - 26)], ease((t - t0) * 3), w=5, seed=700 + k)
            c.text((x0 + 150, yy), it, 60, anchor="lm", frac=ease((t - t0) / .7) * 1.01)
            if t > t0 + .8:
                c.line([(x0 + 76, yy - 2), (x0 + 94, yy + 18), (x0 + 130, yy - 34)], ease((t - t0 - .8) / .25), col=RED, w=7, seed=710 + k)
    elif MODE == "tags":
        names = os.environ.get("TAGS", "불안|질투|서운함").split("|")
        td0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        cols = [(255, 236, 190, 255), (220, 236, 255, 255), (255, 214, 214, 255)]
        for k, nm in enumerate(names):
            t0 = 0.3 + k * 0.9
            a = ease((t - t0) / .45)
            if a <= 0:
                continue
            tx = cx + (k - 1) * (BW * .31 if VERT else float(os.environ.get("TAG_GAP", 520)))
            ty = cy - 30 + (k % 2) * 90 - (1 - a) * 160
            ang = (-6, 5, -3)[k % 3]
            f = ImageFont.truetype(PEN, int(float(os.environ.get("TAG_SIZE", 78)) * TS * SS * 1.3))
            tw_ = (td0.textbbox((0, 0), nm, font=f)[2]) / SS
            tgw = max(280, tw_ + 110)
            tg = Image.new("RGBA", (int(tgw * SS), int(150 * SS)), (0, 0, 0, 0)); td = ImageDraw.Draw(tg)
            td.rounded_rectangle([0, 0, tgw * SS - 1, 150 * SS - 1], int(16 * SS), fill=cols[k % 3])
            td.ellipse([24 * SS, 60 * SS, 44 * SS, 80 * SS], fill=(46, 41, 37, 255))
            td.text(((tgw / 2 + 25) * SS, 75 * SS), nm, font=f, fill=DARKINK, anchor="mm")
            tg = tg.rotate(ang, resample=Image.BICUBIC, expand=True)
            m = tg.split()[3].point(lambda v: int(v * a))
            tg.putalpha(m)
            c.im.alpha_composite(tg, (int((tx - tg.width / SS / 2) * SS), int((ty - tg.height / SS / 2) * SS)))
            c.d = ImageDraw.Draw(c.im)
        if t > 3.2:
            c.text((cx, BH - 70), os.environ.get("TAGS_TEXT", "좋든 싫든, 일단 인정해요"), 66, frac=ease((t - 3.2) / .8) * 1.01)
    elif MODE in ("box", "box_open"):
        bx, by_ = cx - (BW * .22 if VERT else 360), cy + 120
        op = ease((t - 1.5) / 1.0) if MODE == "box_open" else 0
        # box body
        c.line([(bx - 110, by_ - 120), (bx + 110, by_ - 120), (bx + 110, by_ + 90), (bx - 110, by_ + 90), (bx - 110, by_ - 120)], ease(t * 2), w=6, seed=800)
        lid_up = 120 * op
        c.line([(bx - 125, by_ - 120 - lid_up), (bx + 125, by_ - 120 - lid_up - 40 * op)], ease(t * 2), w=7, seed=801)
        c.text((bx, by_ - 10), "덮어 둔", 50, alpha=ease((t - .4) * 2))
        c.text((bx, by_ + 45), "감정", 50, alpha=ease((t - .4) * 2))
        # stick figure
        fx = cx + (BW * .2 if VERT else 320) - (0 if MODE == "box_open" else 60 * ease((t - 1.6) / 1.2)) + (90 * ease((t - 2.6) / 1.4) if MODE == "box_open" else 0)
        fy = by_ - 40
        c.line(circle_pts(fx, fy - 120, 34, 810, 1.0), ease((t - .6) * 2), w=5, raw=True)
        c.line([(fx, fy - 86), (fx, fy + 20)], ease((t - .7) * 2), w=6, seed=811)
        c.line([(fx, fy + 20), (fx - 30, fy + 100)], ease((t - .8) * 2), w=6, seed=812)
        c.line([(fx, fy + 20), (fx + 30, fy + 100)], ease((t - .8) * 2), w=6, seed=813)
        c.line([(fx, fy - 50), (fx + 45, fy - 10)], ease((t - .8) * 2), w=6, seed=814)
        c.line([(fx, fy - 50), (fx - 45, fy - 30)], ease((t - .8) * 2), w=6, seed=815)
        if MODE == "box":
            # rope from box pulling the figure back
            c.line([(bx + 110, by_ - 30), (fx - 45, fy - 30)], ease((t - 1.1) / .6), col=RED, w=5, seed=820)
            if t > 2.4:
                arrow(c, (fx + 10, fy - 200), (fx - 110, fy - 200), ease((t - 2.4) / .5), 830, col=RED)
                c.text((cx, float(os.environ.get("BOX_TY", 110))), os.environ.get("BOX_TEXT", "예전의 선택으로 다시"), 66, col=RED, frac=ease((t - 2.4) / .8) * 1.01)
        else:
            if op > 0:
                ov = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
                ImageDraw.Draw(ov).polygon([((bx - 100) * SS, (by_ - 120) * SS), ((bx + 100) * SS, (by_ - 120) * SS), ((bx + 230) * SS, (by_ - 460) * SS), ((bx - 230) * SS, (by_ - 460) * SS)], fill=(255, 206, 84, int(120 * op)))
                c.im = Image.alpha_composite(c.im, ov.filter(ImageFilter.GaussianBlur(14 * SS))); c.d = ImageDraw.Draw(c.im)
            if t > 2.6:
                arrow(c, (fx - 60, fy - 200), (fx + 80, fy - 200), ease((t - 2.6) / .5), 840, col=RED)
                c.text((cx, float(os.environ.get("BOX_TY", 110))), os.environ.get("BOX_TEXT", "그 빈자리에서 새로운 선택을"), 66, col=RED, frac=ease((t - 2.6) / .8) * 1.01)
    elif MODE == "pen":
        # hand-drawn annotation over a photo: circle at PX,PY (fractions), arrow + label
        px, py = float(os.environ.get("PX", .5)) * W, float(os.environ.get("PY", .5)) * H
        r = float(os.environ.get("PR", .12)) * W
        c.line(circle_pts(px, py, r, 900, 1.1), ease((t - .3) / .7), col=(255, 214, 70, 255), w=8, raw=True)
        lx, ly = float(os.environ.get("LX", .5)) * W, float(os.environ.get("LY", .2)) * H
        if t > 1.0:
            arrow(c, (lx, ly + 40), (px + (r * .7 if lx > px else -r * .7), py - r * .7), ease((t - 1.0) / .5), 910, col=(255, 214, 70, 255), w=7)
            lab = os.environ.get("PEN_TEXT", "몸이 먼저 신호를 보내요")
            wl = c.tw(lab, 64)
            c.d.rounded_rectangle([(lx - wl / 2 - 24) * SS, (ly - 52) * SS, (lx + wl / 2 + 24) * SS, (ly + 44) * SS], int(18 * SS), fill=(20, 18, 16, int(190 * ease((t - 1.2) * 3))))
            c.text((lx, ly - 4), lab, 64, col=(255, 214, 70, 255), frac=ease((t - 1.3) / .7) * 1.01)
    elif MODE == "vote":
        # ballot box: small slips drop in one by one, each a tiny action
        bx, byb = cx, cy + 60
        bw, bh = 360, 230
        c.line([(bx - bw / 2, byb - bh / 2), (bx + bw / 2, byb - bh / 2), (bx + bw / 2, byb + bh / 2), (bx - bw / 2, byb + bh / 2), (bx - bw / 2, byb - bh / 2)], ease(t * 2), w=6, seed=950)
        c.d.line([(bx - 90) * SS, (byb - bh / 2) * SS, (bx + 90) * SS, (byb - bh / 2) * SS], fill=(20, 18, 16, 255), width=int(14 * SS))
        c.text((bx, byb + 20), os.environ.get("VOTE_BOX", "새로운 나"), 70, col=RED, alpha=ease((t - .4) * 2))
        slips = os.environ.get("VOTES", "한 문장 쓰기|천 원 넣기|운동복 입기").split("|")
        for k, sl in enumerate(slips):
            t0 = 0.9 + k * 1.2
            a_ = ease((t - t0) / .9)
            if a_ <= 0:
                continue
            sx_ = bx + (k - 1) * 330 * (1 - a_)
            sy_ = (byb - bh / 2 - 330) + 300 * a_
            if a_ < 1:
                w_ = c.tw(sl, 50) + 50
                c.d.rounded_rectangle([(sx_ - w_ / 2) * SS, (sy_ - 40) * SS, (sx_ + w_ / 2) * SS, (sy_ + 40) * SS], int(10 * SS), fill=(252, 247, 236, 255))
                c.text((sx_, sy_), sl, 50, col=DARKINK)
            else:
                c.text((bx - BW * .36 + k * 0, 110 + k * 90), "✓ " if False else "", 10)
                c.text((cx + (k - 1) * 540, 60), "+1 " + sl, 54, alpha=ease((t - t0 - .9) * 3))
        if t > 4.8:
            c.text((cx, BH - 20), os.environ.get("VOTE_TEXT", "행동 하나 = 한 표"), 72, col=RED, frac=ease((t - 4.8) / .6) * 1.01)
    return c.out()


p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
for i in range(N):
    fr = BG.copy()
    lay = draw(i)
    Z = float(os.environ.get("ZOOM", 1))
    if Z != 1:
        big = lay.resize((int(BW * Z), int(BH * Z)), Image.LANCZOS)
        ox, oy = (big.width - BW) // 2, (big.height - BH) // 2
        lay = big.crop((ox, oy, ox + BW, oy + BH))
    fr.alpha_composite(lay, (BX, BY))
    p.stdin.write(fr.convert("RGB").tobytes())
p.stdin.close(); p.wait()
print("ok", OUT)
