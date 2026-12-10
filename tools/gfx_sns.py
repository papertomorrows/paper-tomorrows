"""Phone-feed animation for the 'someone who started after me already made it' scene (1920x1080, 30 fps).
usage: gfx_sns.py background.jpg out.mp4 [seconds]
An invented social app (no real brand): the feed scrolls up to a friend's success post,
then the like counter keeps ticking while the phone drifts slightly closer."""
import subprocess, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 30
BG, OUT = sys.argv[1], sys.argv[2]
SEC = float(sys.argv[3]) if len(sys.argv) > 3 else 8.5
N = int(SEC * FPS)
B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
S = 2
PW, PH = 520, 940            # phone screen size on the final frame
FW = PW * S                  # feed canvas width (2x)


def font(path, size):
    return ImageFont.truetype(path, size * S, index=1)


# ---- background: the protagonist's dark room, blurred and dimmed
bg = Image.open(BG).convert("RGB")
r = max(W / bg.width, H / bg.height)
bg = bg.resize((int(bg.width * r) + 1, int(bg.height * r) + 1), Image.LANCZOS)
bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
bg = bg.filter(ImageFilter.GaussianBlur(18))
bgn = (np.array(bg).astype(np.float32) * 0.45).astype(np.uint8)[..., ::-1].copy()

# ---- feed canvas (tall, drawn once at 2x)
FH = 2600 * S
feed = Image.new("RGB", (FW, FH), (18, 18, 20))
d = ImageDraw.Draw(feed)
y = 0
d.rectangle([0, 0, FW, 110 * S], fill=(24, 24, 27))
d.text((28 * S, 32 * S), "moment", font=font(B, 38), fill=(245, 245, 245))
y = 120 * S


def post(y, name, line, card, card_cols, likes_y_store=None, sub=None):
    d.ellipse([24 * S, y, 84 * S, y + 60 * S], fill=card_cols[0])
    d.text((100 * S, y + 4 * S), name, font=font(B, 26), fill=(240, 240, 240))
    d.text((100 * S, y + 36 * S), sub or "방금 전", font=font(R, 20), fill=(150, 150, 155))
    y += 80 * S
    ch = 480 * S
    g = np.linspace(0, 1, ch)[:, None, None]
    c0, c1 = np.array(card_cols[0]), np.array(card_cols[1])
    grad = (c0 * (1 - g) + c1 * g).astype(np.uint8)
    feed.paste(Image.fromarray(np.repeat(grad, FW, axis=1)), (0, y))
    for k, (txt, sz) in enumerate(card):
        f = font(B, sz)
        tw = d.textlength(txt, font=f)
        d.text(((FW - tw) / 2, y + ch / 2 - (len(card) * 70 * S) / 2 + k * 80 * S), txt, font=f, fill=(255, 255, 255))
    y += ch + 18 * S
    ly = y
    y += 56 * S
    d.text((24 * S, y), line, font=font(R, 24), fill=(225, 225, 228))
    y += 46 * S
    return y + 60 * S, ly


y, _ = post(y, "daily.jin", "오늘도 출근 완료", [("월요일", 64)], [(70, 74, 86), (44, 46, 56)], sub="3시간 전")
y_post = y
y, likes_y = post(y, "yuna.makes", "시작한 지 6개월, 진짜 감사해요", [("첫 달 매출", 64), ("1,000만 원 달성", 70)],
                  [(245, 150, 90), (214, 72, 110)], sub="10분 전")
d.text((24 * S, y - 40 * S), "와 대박 축하해요  ·  부럽다 진짜", font=font(R, 22), fill=(150, 150, 155))
feed_np = np.array(feed.resize((PW, FH // S), Image.LANCZOS))[..., ::-1].copy()
like_font = ImageFont.truetype(B, 26, index=1)

# rounded phone mask and frame
mask = Image.new("L", (PW, PH), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, PW - 1, PH - 1], 54, fill=255)
mask = np.array(mask).astype(np.float32)[..., None] / 255.0
bez = Image.new("L", (PW + 28, PH + 28), 0)
ImageDraw.Draw(bez).rounded_rectangle([0, 0, PW + 27, PH + 27], 66, fill=255)
bez = np.array(bez).astype(np.float32)[..., None] / 255.0


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


scroll_to = (y_post // S) - 120
proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                         "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
for i in range(N):
    t = i / FPS
    off = int(scroll_to * ease((t - 0.6) / 1.8))
    screen = feed_np[off:off + PH].copy()
    if screen.shape[0] < PH:
        screen = np.vstack([screen, np.zeros((PH - screen.shape[0], PW, 3), np.uint8)])
    # like counter ticks up after the post lands
    likes = 2481 + int(max(0.0, t - 2.6) * 37)
    lyy = likes_y // S - off
    if 0 < lyy < PH - 40:
        im = Image.fromarray(screen[..., ::-1].copy())
        dd = ImageDraw.Draw(im)
        dd.rectangle([0, lyy, PW, lyy + 44], fill=(18, 18, 20))
        dd.text((24, lyy + 4), f"♥ {likes:,}   댓글 312", font=like_font, fill=(240, 90, 110))
        screen = np.array(im)[..., ::-1].copy()
    z = 1.0 + 0.06 * ease(t / SEC)
    sw, sh = int(PW * z), int(PH * z)
    scr = cv2.resize(screen, (sw, sh), interpolation=cv2.INTER_AREA)
    m = cv2.resize(mask, (sw, sh))[..., None]
    frame = bgn.copy()
    x0, y0 = (W - sw) // 2, (H - sh) // 2 - 10
    # bezel
    bm = cv2.resize(bez, (sw + 28, sh + 28))[..., None]
    br = frame[y0 - 14:y0 + sh + 14, x0 - 14:x0 + sw + 14].astype(np.float32)
    frame[y0 - 14:y0 + sh + 14, x0 - 14:x0 + sw + 14] = (br * (1 - bm) + 12 * bm).astype(np.uint8)
    roi = frame[y0:y0 + sh, x0:x0 + sw].astype(np.float32)
    frame[y0:y0 + sh, x0:x0 + sw] = (roi * (1 - m) + scr.astype(np.float32) * m).astype(np.uint8)
    proc.stdin.write(frame.tobytes())
proc.stdin.close()
proc.wait()
print("ok", OUT)
