"""Put captured site frames on the stage (brand-blue backdrop, rounded screen, soft shadow) and draw the sport
figures entering the Who am I page from outside the screen. Pipes 1920x1080 RGB to ffmpeg.
Usage: python3 composite.py out.mp4 [first last]"""
import base64, io, json, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080
S = 0.9                                   # screen scale: 1440x900 -> 1296x810
SW, SH = round(1440 * S), round(900 * S)
OX, OY = (W - SW) // 2, (H - SH) // 2     # 312, 135
R = 16                                    # screen corner radius
BLUE = (0, 39, 191)                       # the site blue (#0027BF), also the figures' colour

meta = json.load(open('meta.json'))
FPS = meta['fps']; N = meta['frames']
f0, f1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, N)

# backdrop: site blue with a soft vignette, a little lighter behind the screen
yy, xx = np.mgrid[0:H, 0:W]
d = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2)
k = np.clip(1.0 - 0.38 * d ** 1.6, 0.55, 1.0)[..., None]
bg = (np.array(BLUE, float) * k + np.array([18, 52, 210], float) * (1 - d.clip(0, 1))[..., None] * .35).clip(0, 255).astype(np.uint8)
stage = Image.fromarray(bg)
mask = Image.new('L', (SW, SH), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, SW - 1, SH - 1], R, fill=255)
sh = Image.new('L', (W, H), 0); ImageDraw.Draw(sh).rounded_rectangle([OX, OY + 24, OX + SW, OY + SH + 24], R, fill=120)
sh = sh.filter(ImageFilter.GaussianBlur(40))
stage = Image.composite(Image.new('RGB', (W, H), (0, 10, 60)), stage, sh)
inside = Image.new('L', (W, H), 0); ImageDraw.Draw(inside).rounded_rectangle([OX, OY, OX + SW - 1, OY + SH - 1], R, fill=255)
inside_np = np.asarray(inside) > 127

# figures: the strip is hidden on the page during [w0, w1); each figure runs in from the left, big and white on the
# backdrop, turns site blue where it crosses into the screen, shrinks into its slot and hands over to the real strip at w1
w0, w1 = meta['fig_window']
figs = {int(k): v for k, v in meta['figures'].items()}
land = figs[w1]
slots = [i for i, f in enumerate(land) if f and f[0] + f[2] > 0 and f[0] < 1440]   # visible in the strip at landing
slots.sort(key=lambda i: land[i][0])
n = len(slots); DUR = 1.5; STAG = 0.07; SHIFT = 1400; BIG = 4.0
sprites = {}
def sprite(url):
    if url not in sprites: sprites[url] = Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGBA')
    return sprites[url]
ease = lambda p: 1 - (1 - p) ** 3
smooth = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))

def draw_figures(img, fr):
    t = (fr - w0) / FPS
    cur = figs.get(fr)
    if not cur: return img
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for rank, i in enumerate(slots):
        if not cur[i]: continue
        delay = (n - 1 - rank) * STAG                       # the rightmost slot runs in first
        p = ease(float(np.clip((t - delay) / DUR, 0, 1)))
        tx, ty, tw, th = land[i][:4]
        # target box in stage coords (bottom-centre anchored)
        cx1, by1, sz1 = OX + (tx + tw / 2) * S, OY + (ty + th) * S, tw * S
        cx0, by0, sz0 = cx1 - SHIFT, H - 18, sz1 * BIG
        q = smooth(0.25, 1.0, p)                          # size and height lag the run: big while crossing the edge, then settle
        cx, by, sz = cx0 + (cx1 - cx0) * p, by0 + (by1 - by0) * q, sz0 + (sz1 - sz0) * q
        sp = sprite(cur[i][4]).resize((max(1, round(sz)), max(1, round(sz))), Image.NEAREST)
        paste_clip(canvas, sp, round(cx - sz / 2), round(by - sz))
        canvas.info.setdefault('p', []).append(p)
    a = np.asarray(canvas)[..., 3].astype(float) / 255
    out_fade = 1 - smooth(.85, 1.0, min(canvas.info.get('p', [0]) or [0]))   # white parts outside go as they settle
    col = np.where(inside_np[..., None], np.array(BLUE, float), np.array([255, 255, 255], float))
    alpha = np.where(inside_np, a, a * out_fade)[..., None]
    base = np.asarray(img).astype(float)
    return Image.fromarray((base * (1 - alpha) + col * alpha).astype(np.uint8))

def paste_clip(dst, sp, x, y):
    l, t = max(0, -x), max(0, -y); r, b = min(sp.width, W - x), min(sp.height, H - y)
    if r > l and b > t: dst.alpha_composite(sp.crop((l, t, r, b)), (x + l, y + t))

out = sys.argv[1]
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
for fr in range(f0, f1):
    site = Image.open(f'frames/{fr:05d}.png').convert('RGB').resize((SW, SH), Image.LANCZOS)
    img = stage.copy(); img.paste(site, (OX, OY), mask)
    if w0 <= fr < w1: img = draw_figures(img, fr)
    ff.stdin.write(img.tobytes())
ff.stdin.close(); ff.wait()
print('done', out)
