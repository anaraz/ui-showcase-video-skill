"""Tessera cover film, composite. Studio stage with a soft rainbow light (ref: glass product film), a frosted glass frame
around the screen, the Arc UI image-compare slider for before → after, a drawn cursor, and a slow keyframed camera
(smootherstep, log-zoom). Usage: python3 composite_tessera.py out.mp4 [scale] [first last]   scale 1 = 1920x1080, 2 = 4K"""
import json, math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
OW, OH = round(1920 * S), round(1080 * S)
DSF_IN = sys.argv[6] if len(sys.argv) > 6 else '2.5'
meta = json.load(open(f"meta_v3_{DSF_IN}.json")); FPS = meta["fps"]; DSF = meta["dsf"]
FR_DIR = f"frames_v3_{DSF_IN}"
END = 26.7
OFF = 0.5                               # the film starts here (capture time): the slider is already on screen
N = round((END - OFF) * FPS)
f0, f1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, N)
if f1 <= 0: f1 = N

# ---- stage geometry, in stage px at scale 1 (1920x1080); everything is drawn at 2x and cropped by the camera
K = 2                                   # stage oversampling
F = 0.86                                # CSS px -> stage px
SW, SH = 1440 * F, 900 * F
OX, OY = (1920 - SW) / 2, 104           # screen sits a little high, floor below
BEZ, RS, RB = 14, 14, 26                # glass bezel width, screen radius, bezel radius

def smoother(u): u = min(max(u, 0.0), 1.0); return u * u * u * (u * (u * 6 - 15) + 10)

def build_stage():
    W, H = 1920 * K, 1080 * K
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); yy /= K; xx /= K
    wall_top, wall_bot = np.array([236, 238, 243.]), np.array([222, 226, 235.])
    floor_top, floor_bot = np.array([176, 188, 212.]), np.array([152, 166, 196.])
    horizon = OY + SH + BEZ + 26
    tw = np.clip(yy / horizon, 0, 1)[..., None]; wall = wall_top * (1 - tw) + wall_bot * tw
    tf = np.clip((yy - horizon) / (1080 - horizon), 0, 1)[..., None]; floor = floor_top * (1 - tf) + floor_bot * tf
    blend = (1 / (1 + np.exp(np.clip(-(yy - horizon) / 3.0, -60, 60))))[..., None]
    img = wall * (1 - blend) + floor * blend
    # rainbow light: a soft diagonal band across the wall, spectrum across its width
    d = (xx * 0.42 + yy * 0.91 - 980) / 115.0        # signed distance across the band
    band = np.exp(-d ** 2)[..., None] * (1 - blend) * 0.55
    hue = np.clip((d + 1.6) / 3.2, 0, 1)
    spec = np.stack([np.interp(hue, [0, .25, .5, .75, 1], c) for c in ([255, 255, 140, 120, 200], [170, 235, 230, 160, 150], [190, 150, 170, 255, 255])], -1)
    img = img * (1 - band) + spec * band
    glow = np.exp(-(((xx - 1500) / 520) ** 2 + ((yy - 120) / 300) ** 2))[..., None] * (1 - blend) * 0.35   # warm light patch
    img = img * (1 - glow) + np.array([255, 252, 248.]) * glow
    stage = Image.fromarray(img.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
    # contact + ambient shadow of the frame on the floor and wall
    sh = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(sh)
    dr.rounded_rectangle([(OX - BEZ + 30) * K, (OY + SH + BEZ - 12) * K, (OX + SW + BEZ - 30) * K, (OY + SH + BEZ + 30) * K], 40 * K, fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(34 * K))
    amb = Image.new('L', (W, H), 0); ImageDraw.Draw(amb).rounded_rectangle([(OX - BEZ) * K, (OY - BEZ + 30) * K, (OX + SW + BEZ) * K, (OY + SH + BEZ + 40) * K], RB * K, fill=70)
    amb = amb.filter(ImageFilter.GaussianBlur(60 * K))
    stage = Image.composite(Image.new('RGB', (W, H), (70, 82, 110)), stage, Image.fromarray(np.maximum(np.asarray(sh), np.asarray(amb))))
    # frosted glass bezel: blurred, brightened backdrop + rim light
    bx0, by0, bx1, by1 = [round(v * K) for v in (OX - BEZ, OY - BEZ, OX + SW + BEZ, OY + SH + BEZ)]
    glass = stage.crop((bx0 - 80, by0 - 80, bx1 + 80, by1 + 80)).filter(ImageFilter.GaussianBlur(28 * K)).crop((80, 80, 80 + bx1 - bx0, 80 + by1 - by0))
    g = np.asarray(glass).astype(np.float32); gy = np.linspace(0, 1, g.shape[0])[:, None, None]
    g = g * 0.55 + np.array([250, 251, 255.]) * 0.45 - gy * 10          # milky, slightly darker at the bottom
    glass = Image.fromarray(g.clip(0, 255).astype(np.uint8))
    m = Image.new('L', glass.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, glass.width - 1, glass.height - 1], RB * K, fill=235)
    stage.paste(glass, (bx0, by0), m)
    rim = Image.new('RGBA', (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(rim)
    rd.rounded_rectangle([bx0, by0, bx1 - 1, by1 - 1], RB * K, outline=(255, 255, 255, 210), width=2 * K)
    rd.rounded_rectangle([bx0 + 2 * K, by0 + 2 * K, bx1 - 1 - 2 * K, by1 - 1 - 2 * K], (RB - 2) * K, outline=(150, 160, 185, 60), width=K)
    stage = Image.alpha_composite(stage.convert('RGBA'), rim).convert('RGB')
    # the screen sits slightly inset into the glass: soft inner shadow under its rim
    ins = Image.new('L', (W, H), 0); ImageDraw.Draw(ins).rounded_rectangle([OX * K, (OY + 2) * K, (OX + SW) * K, (OY + SH + 4) * K], RS * K, fill=110)
    stage = Image.composite(Image.new('RGB', (W, H), (90, 100, 125)), stage, ins.filter(ImageFilter.GaussianBlur(5 * K)))
    return stage
stage = build_stage()

# ---- camera: (t, centre x CSS, centre y CSS, zoom)
CAM = [(0.0, 720, 470, 1.00), (0.5, 720, 470, 1.00), (4.4, 726, 462, 1.10),     # slow push through the before/after slider
       (5.9, 962, 347, 2.00), (6.6, 962, 350, 2.06),                   # results: survey signals + response rate, close
       (8.0, 1000, 385, 1.65), (8.7, 1000, 388, 1.70),                 # page scrolls: demographics rows, Age card opens its sheet
       (9.8, 1180, 235, 2.35), (10.75, 1180, 240, 2.45),               # into the Age sheet; its close button is already in frame
       (12.2, 1000, 360, 1.72), (14.9, 1010, 365, 1.82),               # findings table + Workload sheet in one frame, slow push
       (16.1, 760, 260, 1.90), (17.3, 705, 283, 2.20),                 # risk: sub-nav → Human rights, slow push onto the gauge
       (18.75, 720, 450, 1.15), (19.25, 720, 452, 1.16),                 # wide: All suppliers → Filters
       (20.6, 1205, 600, 2.05), (21.65, 1210, 610, 2.12),               # filter drawer: Risk exposure → Severe → Show
       (22.8, 850, 545, 1.70), (25.5, 860, 550, 1.85),                 # select all → all 161 → Request → sent toast, one frame
       (END, 720, 470, 1.10)]
from scipy.interpolate import PchipInterpolator
_ct = np.array([c[0] for c in CAM]); _cv = np.array([[c[1], c[2], math.log(c[3])] for c in CAM])
_cam = PchipInterpolator(_ct, _cv, axis=0)      # one continuous path: no stop-and-go between keyframes, no overshoot
def camera(t):
    x, y, lz = _cam(min(max(t, 0.0), END)); return float(x), float(y), math.exp(float(lz))

# ---- before/after slider (Arc UI image-compare), positions in % of the screen width
SL_IN, SL_GRAB, SL_DRAG0, SL_DRAG1, SL_REL, SL_OUT0, SL_OUT1 = 0.9, 1.45, 1.6, 3.55, 3.7, 3.95, 4.45
P0, P1 = 94.0, 6.0
HANDLE_Y = 450                          # CSS, the frame's vertical centre
def slider(t):
    if t > SL_OUT1: return None
    p = P0 + (P1 - P0) * smoother((t - SL_DRAG0) / (SL_DRAG1 - SL_DRAG0))
    p *= 1 - smoother((t - SL_OUT0) / (SL_OUT1 - SL_OUT0))          # as the slider fades, the last sliver of before slides out
    alpha = 1 - smoother((t - SL_OUT0) / (SL_OUT1 - SL_OUT0))      # present from the first frame, fades after the reveal
    press = smoother((t - SL_GRAB - 0.08) / 0.22) * (1 - smoother((t - SL_REL) / 0.22))
    return p, alpha, press
before = Image.open(f'before_{DSF_IN}.png').convert('RGB')

# ---- cursor
def slider_cursor(t):
    hx = 1440 * P0 / 100
    pts = [(0.0, (1150, 760)), (SL_IN, (1150, 760)), (SL_GRAB, (hx, HANDLE_Y + 18))]
    if t <= SL_GRAB:
        u = smoother((t - SL_IN) / (SL_GRAB - SL_IN)); a, b = pts[1][1], pts[2][1]
        return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
    p = P0 + (P1 - P0) * smoother((t - SL_DRAG0) / (SL_DRAG1 - SL_DRAG0))   # the hand stays where it let go
    y = HANDLE_Y + 18 + (meta['mouse']['0'][1] - HANDLE_Y - 18) * smoother((t - SL_REL) / (4.6 - SL_REL))
    return 1440 * p / 100, y
def cursor_sprite():
    big = 8
    pts = [(0, 0), (0, 17), (4.2, 13.2), (7.0, 19.6), (9.6, 18.5), (6.9, 12.2), (12.4, 12.2)]
    P = [((x + 2) * big, (y + 2) * big) for x, y in pts]
    im = Image.new('RGBA', (18 * big, 26 * big), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.line(P + [P[0]], fill=(255, 255, 255, 255), width=int(2.6 * big), joint='curve'); d.polygon(P, fill=(255, 255, 255, 255))
    ImageDraw.Draw(im).polygon(P, fill=(18, 18, 20, 255))
    shadow = Image.new('RGBA', im.size, (0, 0, 0, 0)); shadow.putalpha(im.getchannel('A').point(lambda a: a * .3).filter(ImageFilter.GaussianBlur(big)))
    out = Image.new('RGBA', (im.width + 3 * big, im.height + 3 * big), (0, 0, 0, 0)); out.alpha_composite(shadow, (big, 2 * big)); out.alpha_composite(im, (0, 0))
    return out, 2 * big                   # sprite, hotspot in sprite px
CUR, CUR_HOT = cursor_sprite()
CUR_CSS = 1.0 / 8                       # sprite px -> CSS px

# ---- slider chrome, drawn in output px
FONT = '/usr/share/fonts/opentype/inter/Inter-Medium.otf'
def chevrons(d, cx, cy, s, spread, col):
    for sgn in (-1, 1):
        x = cx + sgn * (4 + spread) * s
        pts = [(x - sgn * 2.5 * s, cy - 5 * s), (x + sgn * 2.5 * s, cy), (x - sgn * 2.5 * s, cy + 5 * s)]
        d.line(pts, fill=col, width=max(1, round(1.75 * s)), joint='curve')
def draw_slider(img, sx, sy, z, p, alpha, press, site_box):
    """sx, sy: output px of screen origin; z: output px per CSS px."""
    if alpha <= 0.01: return img
    over = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(over)
    lx = sx + 1440 * p / 100 * z
    d.rectangle([lx - 1 * z, sy, lx + 1 * z, sy + 900 * z], fill=(255, 255, 255, 255))
    w = (40 + 16 * press) * z; h = (40 - 4 * press) * z; cy = sy + HANDLE_Y * z
    hs = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(hs).rounded_rectangle([lx - w / 2, cy - h / 2 + 2 * z, lx + w / 2, cy + h / 2 + 2 * z], min(w, h) / 2 - 0.5, fill=(0, 0, 0, 60))
    over.alpha_composite(hs.filter(ImageFilter.GaussianBlur(4 * z)))
    d = ImageDraw.Draw(over)
    d.rounded_rectangle([lx - w / 2, cy - h / 2, lx + w / 2, cy + h / 2], min(w, h) / 2 - 0.5, fill=(255, 255, 255, 255), outline=(222, 222, 226, 255), width=max(1, round(z)))
    chevrons(d, lx, cy, z * 0.8, 4 * press, (20, 20, 22, 255))
    # captions on frosted chips; each fades as the divider reaches it
    f = ImageFont.truetype(FONT, max(6, round(12 * z)))
    for label, left in (("Before", True), ("After", False)):
        tw = d.textlength(label, font=f); cw, ch = tw + 20 * z, 22 * z
        x0 = sx + 12 * z if left else sx + 1440 * z - 12 * z - cw; y0 = sy + 12 * z
        room = (lx - (x0 + cw) - 8 * z) if left else (x0 - lx - 8 * z)
        a = alpha * min(max(room / (28 * z), 0), 1)
        if a <= 0.01: continue
        box = tuple(round(v) for v in (x0, y0, x0 + cw, y0 + ch))
        patch = img.crop(box).filter(ImageFilter.GaussianBlur(6 * z)); pa = np.asarray(patch).astype(np.float32) * .26 + 255 * .74
        chip = Image.fromarray(pa.astype(np.uint8)).convert('RGBA'); m = Image.new('L', chip.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, chip.width - 1, chip.height - 1], chip.height / 2, fill=round(255 * a)); chip.putalpha(m)
        over.alpha_composite(chip, box[:2])
        ImageDraw.Draw(over).text((x0 + 10 * z, y0 + ch / 2), label, font=f, fill=(17, 17, 20, round(255 * a)), anchor='lm')
    if alpha < 1:
        over.putalpha(over.getchannel('A').point(lambda v: v * alpha))
    return Image.alpha_composite(img.convert('RGBA'), over).convert('RGB')

# ---- render: everything that belongs to the screen is drawn into the site frame first, then ONE resample with a
# fractional box places it; the stage is one more fractional-box resample. Nothing is rounded to output pixels, so slow
# moves glide instead of stepping. SB sub-samples across the shutter give a light motion blur.
SB = int(sys.argv[5]) if len(sys.argv) > 5 else 3
PAD = 8
_alpha = {}
def screen_alpha(size):          # rounded corners, antialiased, computed once
    if size not in _alpha:
        am = Image.new('L', (size[0] * 2, size[1] * 2), 0)
        ImageDraw.Draw(am).rounded_rectangle([0, 0, size[0] * 2 - 1, size[1] * 2 - 1], RS / F * DSF * 2, fill=255)
        _alpha[size] = am.resize(size, Image.LANCZOS)
    return _alpha[size]
def site_rgba(fr, t):
    site = Image.open(f'{FR_DIR}/{min(fr, meta["frames"] - 1):05d}.jpg').convert('RGB')
    sl = slider(t)
    if sl:
        cut = sl[0] / 100 * site.width
        b = before
        m = Image.new('L', site.size, 0); ImageDraw.Draw(m).rectangle([0, 0, cut, site.height], fill=255)
        site.paste(b, (0, 0), m.resize(site.size) if False else m)
        site = draw_slider(site, 0, 0, DSF, *sl, None)
    elif t < SL_IN:
        site = before.copy()
    if t < 4.6: mx, my = slider_cursor(t); pressed = 1 if SL_GRAB + .05 <= t <= SL_REL else 0
    else: mx, my = meta['mouse'][str(fr)]; pressed = meta['press'][str(fr)]
    cs = DSF * CUR_CSS * (0.9 if pressed else 1.0)
    spr = CUR.resize((max(1, round(CUR.width * cs)), max(1, round(CUR.height * cs))), Image.LANCZOS)
    out = Image.new('RGBA', (site.width + 2 * PAD, site.height + 2 * PAD), (0, 0, 0, 0))
    rgba = site.convert('RGBA'); rgba.putalpha(screen_alpha(site.size))
    out.paste(rgba, (PAD, PAD))
    px, py = round(PAD + mx * DSF - CUR_HOT * cs), round(PAD + my * DSF - CUR_HOT * cs)
    l, tp = max(0, -px), max(0, -py); r, bt = min(spr.width, out.width - px), min(spr.height, out.height - py)
    if r > l and bt > tp: out.alpha_composite(spr.crop((l, tp, r, bt)), (px + l, py + tp))
    return out
def render(site, t):
    cx, cy, z = camera(t)
    vw, vh = 1920 / z, 1080 / z
    x0 = min(max(OX + cx * F - vw / 2, 0), 1920 - vw); y0 = min(max(OY + cy * F - vh / 2, 0), 1080 - vh)
    img = stage.resize((OW, OH), Image.BICUBIC, box=(x0 * K, y0 * K, (x0 + vw) * K, (y0 + vh) * K)).convert('RGBA')
    q = OW / vw; zc = F * q
    k_ = DSF / zc                                       # site px per output px
    sx, sy = (OX - x0) * q, (OY - y0) * q                # screen origin, output px (fractional)
    ex0, ey0 = sx - PAD / k_, sy - PAD / k_; ex1, ey1 = ex0 + site.width / k_, ey0 + site.height / k_
    ix0, iy0, ix1, iy1 = max(0, math.ceil(ex0)), max(0, math.ceil(ey0)), min(OW, math.floor(ex1)), min(OH, math.floor(ey1))   # inside the transparent pad
    if ix1 > ix0 and iy1 > iy0:
        box = ((ix0 - ex0) * k_, (iy0 - ey0) * k_, (ix1 - ex0) * k_, (iy1 - ey0) * k_)
        part = site.resize((ix1 - ix0, iy1 - iy0), Image.LANCZOS, box=box)
        img.alpha_composite(part, (ix0, iy0))
    return np.asarray(img.convert('RGB'), dtype=np.float32)

ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'veryfast' if S == 1 else 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', sys.argv[1]], stdin=subprocess.PIPE)
OFFN = round(OFF * FPS)
SHUTTER = 0.75                                           # 270° shutter: visible, soft blur on moves, none on holds
def cam_px(t):
    cx, cy, z = camera(t); return np.array([cx * F * z, cy * F * z, math.log(z) * 1100])   # ~output px of travel
for vf in range(f0, f1):
    fr = vf + OFFN; t = fr / FPS                       # capture frame / capture time
    site = site_rgba(fr, t)
    span = SHUTTER / FPS
    travel = float(np.abs(cam_px(t + span / 2) - cam_px(t - span / 2)).max()) * S
    n = int(min(11, max(1, math.ceil(travel / 1.0))))   # ≤1 output px between sub-samples
    ts = [t] if n == 1 else [t + (k / (n - 1) - 0.5) * span for k in range(n)]
    acc = sum(render(site, tt) for tt in ts) / len(ts)
    ff.stdin.write(acc.clip(0, 255).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait()
print('done', sys.argv[1])
