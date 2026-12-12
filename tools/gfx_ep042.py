"""EP042 free motion graphics (1920x1080, 30 fps) on a blurred, dimmed episode still.
usage: gfx_ep042.py MODE background.jpg out.mp4 [seconds]
MODE: four (what a player knows), timer (3-second pause), ladder (why x3), compare (soul-mood two sentences)"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 30
MODE, BG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
SEC = float(sys.argv[4]) if len(sys.argv) > 4 else {"four": 12, "timer": 5, "ladder": 14, "compare": 10}[MODE]
N = int(SEC * FPS)
B = "assets/fonts/Pretendard-SemiBold.otf"
R = "assets/fonts/Pretendard-Regular.otf"
GOLD = (255, 214, 120)
WHITE = (250, 250, 250)


def F(p, s):
    return ImageFont.truetype(p, s)


bg = Image.open(BG).convert("RGB")
r = max(W / bg.width, H / bg.height)
bg = bg.resize((int(bg.width * r) + 1, int(bg.height * r) + 1), Image.LANCZOS)
bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
bg = bg.filter(ImageFilter.GaussianBlur(22))
bg = Image.fromarray((np.asarray(bg).astype(np.float32) * 0.38).astype(np.uint8)).convert("RGBA")


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def text_img(txt, font, fill):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, rr, b = d.textbbox((0, 0), txt, font=font)
    im = Image.new("RGBA", (rr - l + 8, b - t + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - l, 4 - t), txt, font=font, fill=fill)
    return im


def put(frame, im, x, y, a, dy=0):
    if a <= 0:
        return
    im2 = im.copy()
    im2.putalpha(Image.eval(im.getchannel("A"), lambda v: int(v * a)))
    frame.alpha_composite(im2, (int(x), int(y + dy)))


def rrect(d, box, rad, fill, outline=None, width=2):
    d.rounded_rectangle(box, rad, fill=fill, outline=outline, width=width)


def frames():
    if MODE == "four":
        title = text_img("플레이어가 아는 네 가지", F(B, 64), GOLD)
        items = ["지금 뭘 하고 있는지", "이걸 왜 하는지", "이걸로 뭘 경험하고 싶은지", "지금 상황이 어떤지"]
        rows = [(text_img(str(k + 1), F(B, 54), (30, 30, 30)), text_img(s, F(B, 56), WHITE)) for k, s in enumerate(items)]
        for i in range(N):
            t = i / FPS
            fr = bg.copy()
            put(fr, title, (W - title.width) / 2, 150, ease(t / 0.6), 20 * (1 - ease(t / 0.6)))
            for k, (num, lab) in enumerate(rows):
                a = ease((t - 0.9 - k * 2.2) / 0.5)
                if a <= 0:
                    continue
                y = 330 + k * 160
                ov = layer()
                d = ImageDraw.Draw(ov)
                x0 = 520 - 40 * (1 - a)
                d.ellipse([x0, y, x0 + 96, y + 96], fill=GOLD + (int(255 * a),))
                fr.alpha_composite(ov)
                put(fr, num, x0 + 48 - num.width / 2, y + 48 - num.height / 2, a)
                put(fr, lab, x0 + 140, y + 48 - lab.height / 2, a)
            yield fr
    elif MODE == "timer":
        q = text_img("나 지금 이거, 왜 하지?", F(B, 72), WHITE)
        nums = {n: text_img(str(n), F(B, 220), GOLD) for n in (3, 2, 1)}
        for i in range(N):
            t = i / FPS
            fr = bg.copy()
            ov = layer()
            d = ImageDraw.Draw(ov)
            cx, cy, rad = W / 2, 430, 210
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(255, 255, 255, 70), width=14)
            prog = min(1.0, t / 3.0)
            if prog < 1:
                d.arc([cx - rad, cy - rad, cx + rad, cy + rad], -90, -90 + 360 * (1 - prog), fill=GOLD + (255,), width=14)
            fr.alpha_composite(ov)
            n = 3 - int(min(2.999, t))
            if t < 3:
                ph = t - int(t)
                im = nums[n]
                put(fr, im, cx - im.width / 2, cy - im.height / 2 - 10, min(1, ph / 0.15) * (1 - max(0, ph - 0.8) / 0.2))
            put(fr, q, (W - q.width) / 2, 760, ease((t - 3.0) / 0.5) if t >= 3 else 0.35, 0)
            yield fr
    elif MODE == "ladder":
        steps = [("왜 늘 맞춰 주지?", "싸우기 싫어서"), ("싸우는 게 왜 싫은데?", "이 관계 잃을까 봐"),
                 ("이 관계가 왜 소중한데?", "편하게 연결되고 싶어서")]
        imgs = [(text_img(q, F(R, 46), (225, 225, 230)), text_img(a, F(B, 54), WHITE)) for q, a in steps]
        top = text_img("겉에 있는 이유", F(R, 36), (190, 190, 195))
        bot = text_img("진짜 원하는 것", F(B, 40), GOLD)
        for i in range(N):
            t = i / FPS
            fr = bg.copy()
            for k, (qi, ai) in enumerate(imgs):
                a = ease((t - 0.4 - k * 3.6) / 0.6)
                if a <= 0:
                    continue
                x, y = 330 + k * 230, 170 + k * 250
                ov = layer()
                d = ImageDraw.Draw(ov)
                last = k == 2
                rrect(d, [x, y + 20 * (1 - a), x + 900, y + 190 + 20 * (1 - a)], 28,
                      (255, 214, 120, int(60 * a)) if last else (255, 255, 255, int(28 * a)),
                      outline=(GOLD + (int(255 * a),)) if last else (255, 255, 255, int(80 * a)), width=4 if last else 2)
                if k:
                    d.line([x - 120, y - 40, x - 30, y + 40], fill=(255, 255, 255, int(120 * a)), width=4)
                fr.alpha_composite(ov)
                put(fr, qi, x + 40, y + 28, a, 20 * (1 - a))
                put(fr, ai, x + 40, y + 98, ease((t - 1.4 - k * 3.6) / 0.5), 20 * (1 - a))
            put(fr, top, 1300, 200, ease((t - 0.8) / 0.6))
            put(fr, bot, 1460, 900, ease((t - 9.6) / 0.6))
            yield fr
    elif MODE == "compare":
        cards = [("좋아,", "이거 계속하기로 정했어."), ("좋아,", "이거 내려놓기로 정했어.")]
        tl = [(text_img(a, F(R, 44), (220, 220, 225)), text_img(b, F(B, 52), WHITE)) for a, b in cards]
        q = text_img("말한 직후, 내 마음은 어때?", F(B, 54), GOLD)
        lab_l = text_img("가벼움", F(R, 30), (230, 230, 230))
        lab_r = text_img("무거움", F(R, 30), (230, 230, 230))
        for i in range(N):
            t = i / FPS
            fr = bg.copy()
            put(fr, q, (W - q.width) / 2, 120, ease((t - 0.2) / 0.6))
            for k, (ai, bi) in enumerate(tl):
                a = ease((t - 0.9 - k * 3.4) / 0.6)
                if a <= 0:
                    continue
                x = 170 + k * 830
                ov = layer()
                d = ImageDraw.Draw(ov)
                rrect(d, [x, 300 + 30 * (1 - a), x + 750, 760 + 30 * (1 - a)], 36, (255, 255, 255, int(26 * a)),
                      outline=(255, 255, 255, int(90 * a)))
                bx0, bx1, by = x + 80, x + 670, 640 + 30 * (1 - a)
                d.line([bx0, by, bx1, by], fill=(255, 255, 255, int(110 * a)), width=6)
                fr.alpha_composite(ov)
                put(fr, ai, x + 70, 360, a, 30 * (1 - a))
                put(fr, bi, x + 70, 430, a, 30 * (1 - a))
                put(fr, lab_l, bx0 - 10, by + 22, a)
                put(fr, lab_r, bx1 - lab_r.width + 10, by + 22, a)
                # a soft marker that drifts as if feeling it out
                s = max(0.0, t - 1.6 - k * 3.4)
                pos = 0.5 + 0.28 * np.sin(s * 1.7) * np.exp(-s * 0.35)
                ov2 = layer()
                d2 = ImageDraw.Draw(ov2)
                mx = bx0 + (bx1 - bx0) * pos
                d2.ellipse([mx - 20, by - 20, mx + 20, by + 20], fill=GOLD + (int(255 * a),))
                fr.alpha_composite(ov2)
            yield fr


p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                      "-r", str(FPS), "-i", "-", "-vf", ("null" if os.environ.get("NOFADE") else "fade=t=in:d=0.4,fade=t=out:st=%.2f:d=0.4" % (SEC - 0.4)),
                      "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
for fr in frames():
    p.stdin.write(fr.convert("RGB").tobytes())
p.stdin.close()
p.wait()
print("ok", OUT)
