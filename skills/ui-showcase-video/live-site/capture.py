"""Capture the live portfolio frame by frame on a paused page clock (60 fps), following a scripted story.
Usage: python3 capture.py [step]   step>1 saves every Nth frame only (dry run for a contact sheet)."""
import json, os, sys, time
import numpy as np
from scipy.interpolate import PchipInterpolator
from playwright.sync_api import sync_playwright

FPS, BASE = 60, 'http://localhost:8765/'
OUT = 'frames'; os.makedirs(OUT, exist_ok=True)
STEP = int(sys.argv[1]) if len(sys.argv) > 1 else 1

def ease(u): return u * u * (3 - 2 * u)
RECT_JS = "s => { const e = document.querySelector(s); if (!e) return null; const r = e.getClientRects()[0]; return [r.left + r.width / 2, r.top + r.height / 2]; }"
def mouse_at(pg, kf, t):
    kf = sorted(kf, key=lambda k: k[0])
    pt = lambda k: (pg.evaluate(RECT_JS, k[1]) or [720, 450]) if isinstance(k[1], str) else [k[1], k[2]]
    if t <= kf[0][0]: return pt(kf[0])
    for a, b in zip(kf, kf[1:]):
        if t <= b[0]:
            u = ease((t - a[0]) / (b[0] - a[0])); pa, pb = pt(a), pt(b)
            return [pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u]
    return pt(kf[-1])

def curve(kf):  # [(t, v...)] -> f(t) smooth, monotone between keyframes, flat before/after
    kf = sorted(kf); ts = np.array([k[0] for k in kf]); vs = np.array([k[1:] for k in kf], float)
    if len(kf) == 1: return lambda t: vs[0]
    f = PchipInterpolator(ts, vs, axis=0)
    return lambda t: vs[0] if t <= ts[0] else vs[-1] if t >= ts[-1] else f(t)

# story: each scene runs from its start until the click that leaves it (relative seconds)
SCENES = [
  dict(url='index.html', dur=18.6, click=(1269, 29),
       scroll=[(0, 0), (2.0, 0), (3.4, 1250), (4.6, 2240), (5.7, 3140), (6.8, 4040), (7.9, 4940), (8.7, 5640), (9.3, 6156),
               (11.6, 9000), (12.2, 9600), (12.8, 10150), (14.6, 10230), (15.4, 10750), (16.2, 10900), (16.9, 11900), (17.5, 12100), (18.1, 12720)],
       mouse=[(0, 1200, 640), (0.8, 1190, 630), (1.5, 330, 165), (2.4, 345, 168), (3.4, 760, 520), (8.6, 780, 520), (9.3, 1000, 600), (12.4, 1000, 600),
              (13.3, 540, 330), (14.6, 575, 340), (15.6, 1000, 300), (16.2, 1060, 320), (17.0, 720, 600), (17.6, 735, 610), (18.3, 1269, 29)]),
  dict(url='values.html', dur=7.0, click=(1356, 29), figures=(0.1, 2.2),
       scroll=[(0, 0), (2.3, 0), (3.2, 900), (4.6, 900), (5.4, 1800)],
       mouse=[(0, 1269, 29), (0.3, 1269, 29), (1.6, '.v-desc .hl'), (2.3, '.v-desc .hl'), (3.3, 700, 650), (3.8, '.value .kw'), (4.6, '.value .kw'),
              (5.0, 200, 760), (5.6, '.value:nth-of-type(2) .kw'), (6.4, '.value:nth-of-type(2) .kw'), (6.9, 1356, 29)]),
  dict(url='skills.html', dur=4.4,
       scroll=[(0, 0), (0.8, 0), (1.8, 330)],
       mouse=[(0, 1356, 29), (1.0, 1000, 330), (1.7, '[data-s=testing] .sf-tab'), (2.6, '[data-s=testing] .sf-tab'), (3.2, '[data-s=craft] .sf-tab'), (4.4, '[data-s=craft] .sf-tab')]),
]

FIG_JS = """() => [...document.querySelectorAll('canvas.sport')].map(c => { const r = c.getBoundingClientRect();
  return (r.right > -200 && r.left < innerWidth + 200) ? [r.left, r.top, r.width, r.height, c.toDataURL()] : null })"""

def main():
    meta = {'fps': FPS, 'size': [1440, 900], 'scenes': [], 'figures': {}}
    t_start = time.time(); n = 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=1)
        pg = ctx.new_page()
        cdp = ctx.new_cdp_session(pg); cdp.send('Animation.enable'); cdp.send('Animation.setPlaybackRate', {'playbackRate': 0})  # CSS time only moves via __sync
        pg.clock.install(time=0); pg.clock.pause_at(1000); pg.add_init_script(path='shim.js')
        pg.goto(BASE + SCENES[0]['url']); pg.wait_for_load_state('networkidle')
        clock_ms = 0
        for si, sc in enumerate(SCENES):
            sc_frames = round(sc['dur'] * FPS); S = curve(sc['scroll'])
            meta['scenes'].append({'url': sc['url'], 'start': n, 'frames': sc_frames})
            fig = sc.get('figures')
            if fig: pg.evaluate("document.documentElement.classList.add('fig-hold');const s=document.createElement('style');s.textContent='.fig-hold canvas.sport{opacity:0!important}';document.head.append(s)")
            for i in range(sc_frames):
                t = i / FPS
                y = float(np.ravel(S(t))[0])
                pg.evaluate(f"scrollTo({{top:{y:.1f},behavior:'instant'}});dispatchEvent(new Event('scroll'))")
                mx, my = mouse_at(pg, sc['mouse'], t); pg.mouse.move(float(mx), float(my))
                target = round((n + 1) * 1000 / FPS); pg.clock.run_for(target - clock_ms); clock_ms = target
                if fig and t >= fig[1]: pg.evaluate("document.documentElement.classList.remove('fig-hold')"); fig_done = True
                pg.evaluate("window.__sync()")
                if fig and t < fig[1] + 0.1: meta['figures'][n] = pg.evaluate(FIG_JS)
                if n % STEP == 0: pg.screenshot(path=f'{OUT}/{n:05d}.png')
                n += 1
            if 'click' in sc:
                with pg.expect_navigation(): pg.mouse.click(*sc['click'])
                pg.wait_for_load_state('networkidle'); time.sleep(0.3)
            print(f'scene {si} done, frame {n}, {time.time()-t_start:.0f}s', flush=True)
        b.close()
    meta['frames'] = n
    meta['fig_window'] = [meta['scenes'][1]['start'] + round(x * FPS) for x in SCENES[1]['figures']]
    json.dump(meta, open('meta.json', 'w'))

main()
