"""Radio-dial animation for 'emotion is a frequency' (1920x1080, 30 fps).
usage: gfx_radio_dial.py out.mp4 [seconds]
The needle slides from the dull, anxious end to the warm, excited end while the
background warms and the wave above the dial turns from jagged noise into a smooth wave."""
import subprocess, sys, math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
OUT = sys.argv[1]
SEC = float(sys.argv[2]) if len(sys.argv) > 2 else 9.0
N = int(SEC * FPS)
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
LABELS = [("불안", 0.10), ("조급함", 0.37), ("평온", 0.63), ("설렘", 0.90)]
PX0, PX1, PY0, PY1 = 260, 1660, 560, 800          # dial panel box
S = 2                                               # supersample factor for static layers


def grad(c0, c1):
    t = np.linspace(0, 1, H)[:, None, None]
    g = (np.array(c0)[None, None, :] * (1 - t) + np.array(c1)[None, None, :] * t)
    return np.repeat(g, W, axis=1).astype(np.uint8)


bg_cold = grad((40, 48, 62), (24, 28, 36))
bg_warm = grad((236, 168, 92), (120, 62, 34))

# static dial panel, drawn at 2x then reduced (smooth edges and text)
panel = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
d = ImageDraw.Draw(panel)
d.rounded_rectangle([PX0 * S - 14, PY0 * S - 14, PX1 * S + 14, PY1 * S + 14], 60, fill=(28, 22, 18, 235))
d.rounded_rectangle([PX0 * S, PY0 * S, PX1 * S, PY1 * S], 48, fill=(240, 228, 202, 255))
for k in range(61):  # tick marks
    x = (PX0 + 90 + k * (PX1 - PX0 - 180) / 60) * S
    long_ = k % 5 == 0
    d.line([x, (PY0 + 30) * S, x, (PY0 + (70 if long_ else 50)) * S], fill=(70, 56, 44, 255), width=(5 if long_ else 3))
f = ImageFont.truetype(FONT, 50 * S, index=1)
for name, pos in LABELS:
    x = (PX0 + 90 + pos * (PX1 - PX0 - 180)) * S
    tw = d.textlength(name, font=f)
    d.text((x - tw / 2, (PY0 + 110) * S), name, font=f, fill=(60, 46, 36, 255))
panel = panel.resize((W, H), Image.LANCZOS)
pan = np.array(panel).astype(np.float32)
pa, prgb = pan[..., 3:4] / 255.0, pan[..., :3][..., ::-1]  # to BGR


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


rng = np.random.default_rng(7)
noise = rng.normal(0, 1, 400)
proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                         "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
for i in range(N):
    t = i / FPS
    p = ease((t - 1.2) / 5.0)
    frame = cv2.addWeighted(bg_cold, 1 - p, bg_warm, p, 0)
    frame = (frame.astype(np.float32)[..., ::-1] * (1 - pa) + prgb * pa).astype(np.uint8)  # BGR + panel
    frame = np.ascontiguousarray(frame)
    # wave above the dial: jagged when anxious, smooth and slow when excited
    strip = np.zeros((300 * S, W * S, 3), np.uint8)
    pts = []
    for k in range(0, W * S, 6):
        x = k / S
        smooth = math.sin(x / 95.0 - t * 2.2) * 70
        jag = (math.sin(x / 23.0 + t * 9) * 45 + noise[int(x / 5 + t * 40) % 400] * 28)
        y = 150 + (jag * (1 - p) + smooth * p)
        pts.append((k, int(y * S)))
    col = (int(170 * (1 - p) + 120 * p), int(176 * (1 - p) + 225 * p), int(184 * (1 - p) + 255 * p))  # BGR
    cv2.polylines(strip, [np.array(pts, np.int32)], False, col, 7 * S, cv2.LINE_AA)
    strip = cv2.resize(strip, (W, 300), interpolation=cv2.INTER_AREA)
    glow = cv2.GaussianBlur(strip, (0, 0), 9)
    roi = frame[200:500]
    roi[:] = cv2.add(roi, cv2.add(strip, glow))
    # needle
    xn = int(PX0 + 90 + (0.10 + 0.80 * p) * (PX1 - PX0 - 180))
    cv2.rectangle(frame, (xn - 5, PY0 + 18), (xn + 5, PY0 + 98), (40, 40, 215), -1, cv2.LINE_AA)
    cv2.circle(frame, (xn, PY0 + 18), 12, (40, 40, 215), -1, cv2.LINE_AA)
    proc.stdin.write(frame.tobytes())
proc.stdin.close()
proc.wait()
print("ok", OUT)
