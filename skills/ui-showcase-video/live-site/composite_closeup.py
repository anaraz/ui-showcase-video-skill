"""Who am I clip, 4:5 in 4K (2160x2700). The site is captured at DSF 4, so the camera can push in to ~2.3x and stay
sharp. Camera = keyframed shots (centre in CSS px + zoom) eased with smootherstep in log-zoom space: slow pushes and
pulls with soft starts and stops, no target-following pans (ref: calm product-film camera).
Usage: python3 composite_v4k.py out.mp4 [first last]"""
import base64, io, json, math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OW, OH = 2160, 2700                    # output = stage size at zoom 1
F = 1.44                               # CSS px -> stage px (screen spans 96% of the width)
SW, SH = round(1440 * F), round(900 * F)
OX, OY = (OW - SW) // 2, (OH - SH) // 2
R = 32                                 # screen corner radius (stage px)
DSF = 4                                # capture scale: site px per CSS px
BLUE = (0, 39, 191)

meta = json.load(open('meta_closeup.json'))
FPS = meta['fps']; N = meta['frames']
f0, f1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, N)

# ---- backdrop with the screen shadow baked in (smooth, so upscaling it under zoom is invisible)
yy, xx = np.mgrid[0:OH, 0:OW]
d = np.sqrt(((xx - OW / 2) / (OW * .62)) ** 2 + ((yy - OH / 2) / (OH * .62)) ** 2)
k = np.clip(1.0 - 0.38 * d ** 1.6, 0.55, 1.0)[..., None]
bg = (np.array(BLUE, float) * k + np.array([18, 52, 210], float) * (1 - d.clip(0, 1))[..., None] * .35).clip(0, 255).astype(np.uint8)
backdrop = Image.fromarray(bg)
sh = Image.new('L', (OW, OH), 0); ImageDraw.Draw(sh).rounded_rectangle([OX, OY + 48, OX + SW, OY + SH + 48], R, fill=120)
backdrop = Image.composite(Image.new('RGB', (OW, OH), (0, 10, 60)), backdrop, sh.filter(ImageFilter.GaussianBlur(80)))

# ---- camera keyframes: (t, centre x CSS, centre y CSS, zoom)
CAM = [(0.0, 720, 450, 1.0), (4.0, 720, 450, 1.0),     # wide while the figures run in one by one
       (5.8, 720, 770, 2.2), (7.6, 720, 780, 2.32),    # slow push onto the figures (heading and intro text out of frame), long drift
       (9.0, 560, 500, 1.4),                           # ease back while the page scrolls to Movement
       (10.2, 366, 460, 2.05), (12.8, 380, 455, 2.12), # push onto the photo area, slow drift across the four photos
       (14.2, 720, 450, 1.0), (18.2, 720, 450, 1.0)]   # pull out, wide for the quote and Learning
def smoother(u): u = min(max(u, 0.0), 1.0); return u * u * u * (u * (u * 6 - 15) + 10)
def camera(t):
    for a, b in zip(CAM, CAM[1:]):
        if t <= b[0]:
            w = smoother((t - a[0]) / (b[0] - a[0]))
            return (a[1] + (b[1] - a[1]) * w, a[2] + (b[2] - a[2]) * w, math.exp(math.log(a[3]) + (math.log(b[3]) - math.log(a[3])) * w))
    return CAM[-1][1:]
def view(t):  # crop box in stage px, kept inside the stage
    cx, cy, z = camera(t); w, h = OW / z, OH / z
    sx = min(max(OX + cx * F, w / 2), OW - w / 2); sy = min(max(OY + cy * F, h / 2), OH - h / 2)
    return sx - w / 2, sy - h / 2, z

# ---- figures entrance (huge, slow, bouncy), drawn straight into output pixels
w0, w1 = meta['fig_window']
figs = {int(k): v for k, v in meta['figures'].items()}
land = figs[w1]
slots = sorted([i for i, f in enumerate(land) if f and f[0] + f[2] > 0 and f[0] < 1440], key=lambda i: land[i][0])
n = len(slots); DUR, SHIFT, BIG = 2.1, 2000, 7.0
STAG = max(0.1, ((w1 - w0) / FPS - DUR - 0.05) / max(1, n - 1))   # ~4x the old gap: they enter one after another
sprites = {}
def sprite(url):
    if url not in sprites: sprites[url] = Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGBA')
    return sprites[url]
def back(u, s=0.9): u -= 1; return 1 + (s + 1) * u ** 3 + s * u ** 2
def sstep(a, b, x): u = min(max((x - a) / (b - a), 0.0), 1.0); return u * u * u * (u * (u * 6 - 15) + 10)
def paste_clip(dst, sp, x, y):
    l, t = max(0, -x), max(0, -y); r, b = min(sp.width, dst.width - x), min(sp.height, dst.height - y)
    if r > l and b > t: dst.alpha_composite(sp.crop((l, t, r, b)), (x + l, y + t))
def draw_figures(img, fr, x0, y0, z, inside_np):
    t = (fr - w0) / FPS; cur = figs.get(fr)
    if not cur: return img
    canvas = Image.new('RGBA', (OW, OH), (0, 0, 0, 0)); us = []
    for rank, i in enumerate(slots):
        if not cur[i]: continue
        u = min(max((t - (n - 1 - rank) * STAG) / DUR, 0.0), 1.0); p = back(u); q = sstep(0.0, 0.8, u); us.append(u)
        tx, ty, tw, th = land[i][:4]
        cx1, by1, sz1 = OX + (tx + tw / 2) * F, OY + (ty + th) * F, tw * F
        cx0, by0, sz0 = cx1 - SHIFT, OH - 18, sz1 * BIG
        cx, by, sz = cx0 + (cx1 - cx0) * p, by0 + (by1 - by0) * q, sz0 + (sz1 - sz0) * q
        by -= abs(math.sin(math.pi * 4 * u)) * 0.10 * sz * (1 - q)
        s = max(1, round(sz * z)); sp = sprite(cur[i][4]).resize((s, s), Image.NEAREST)
        paste_clip(canvas, sp, round((cx - sz / 2 - x0) * z), round((by - sz - y0) * z))
    a = np.asarray(canvas)[..., 3].astype(float) / 255
    out_fade = 1 - sstep(.85, 1.0, min(us or [0]))
    col = np.where(inside_np[..., None], np.array(BLUE, float), np.array([255, 255, 255], float))
    alpha = np.where(inside_np, a, a * out_fade)[..., None]
    return Image.fromarray((np.asarray(img).astype(float) * (1 - alpha) + col * alpha).astype(np.uint8))

out = sys.argv[1]
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
for fr in range(f0, f1):
    x0, y0, z = view(fr / FPS)
    img = backdrop.resize((OW, OH), Image.BICUBIC, box=(x0, y0, x0 + OW / z, y0 + OH / z))
    # screen rect in output px, and the part of it inside the frame
    rx0, ry0, rx1, ry1 = (OX - x0) * z, (OY - y0) * z, (OX + SW - x0) * z, (OY + SH - y0) * z
    ix0, iy0, ix1, iy1 = max(0, math.floor(rx0)), max(0, math.floor(ry0)), min(OW, math.ceil(rx1)), min(OH, math.ceil(ry1))
    mask = Image.new('L', (OW, OH), 0); ImageDraw.Draw(mask).rounded_rectangle([rx0, ry0, rx1 - 1, ry1 - 1], max(1, round(R * z)), fill=255)
    if ix1 > ix0 and iy1 > iy0:
        site = Image.open(f'frames_closeup/{fr:05d}.jpg').convert('RGB')
        k_ = 1440 * DSF / (rx1 - rx0)                       # site px per output px
        box = (max(0.0, (ix0 - rx0) * k_), max(0.0, (iy0 - ry0) * k_), min(site.width, (ix1 - rx0) * k_), min(site.height, (iy1 - ry0) * k_))
        part = site.resize((ix1 - ix0, iy1 - iy0), Image.LANCZOS, box=box)
        img.paste(part, (ix0, iy0), mask.crop((ix0, iy0, ix1, iy1)))
    if w0 <= fr < w1: img = draw_figures(img, fr, x0, y0, z, np.asarray(mask) > 127)
    ff.stdin.write(img.tobytes())
ff.stdin.close(); ff.wait()
print('done', out)
