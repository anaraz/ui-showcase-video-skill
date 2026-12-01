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
RECT_JS = "s => { const [q, i] = s.split('@'); const e = document.querySelectorAll(q)[+(i || 0)]; if (!e) return null; const r = e.getClientRects()[0]; return [r.left + r.width / 2, r.top + r.height / 2]; }"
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
  dict(url='index.html', dur=17.11, click=(1269, 29),
       scroll=[(0.0, 0), (1.84, 0), (3.128, 1250), (4.232, 2240), (5.244, 3140), (6.256, 4040), (7.268, 4940), (8.004, 5640), (8.556, 6156), (10.672, 9000), (11.224, 9600), (11.776, 10150), (13.432, 10230), (14.168, 10750), (14.904, 10900), (15.548, 11900), (16.1, 12100), (16.652, 12720)],
       mouse=[(0.0, 1200, 640), (0.736, 1190, 630), (1.38, 330, 165), (2.208, 345, 168), (3.128, 760, 520), (7.912, 780, 520), (8.556, 1000, 600), (11.408, 1000, 600), (12.236, 540, 330), (13.432, 575, 340), (14.352, 1000, 300), (14.904, 1060, 320), (15.64, 720, 600), (16.192, 735, 610), (16.836, 1269, 29)]),
  dict(url='values.html', dur=6.58, click=(1356, 29), figures=(0.1, 2.2),
       scroll=[(0, 0), (2.3, 0), (3.119, 900), (4.393, 900), (5.121, 1800)],
       mouse=[(0, 1269, 29), (0.3, 1269, 29), (1.6, '.v-desc .hl'), (2.3, '.v-desc .hl'), (3.21, 700, 650), (3.665, '.value .kw'), (4.393, '.value .kw'), (4.757, 200, 760), (5.303, '.value:nth-of-type(2) .kw'), (6.031, '.value:nth-of-type(2) .kw'), (6.486, 1356, 29)]),
  # Testing opens on hover, then a click on Discovery: the stack plays its leave animation (480 ms) and loads the folder page
  dict(url='skills.html', dur=3.0, click='[data-s=discovery] .sf-tab', soft=True,
       scroll=[(0, 0), (0.6, 0), (1.4, 330)],
       mouse=[(0, 1356, 29), (0.8, 1000, 330), (1.4, '[data-s=testing] .sf-tab'), (2.0, '[data-s=testing] .sf-tab'), (2.6, '[data-s=discovery] .sf-tab'), (3.0, '[data-s=discovery] .sf-tab')]),
  # the sticky notes lift as the cursor runs over them
  dict(url='skill-discovery.html', dur=3.0,
       scroll=[(0, 0), (0.4, 0), (1.0, 220)],
       mouse=[(0, 206, 470), (0.5, 230, 420), (1.0, '.note@0'), (1.45, '.note@1'), (1.9, '.note@2'), (2.35, '.note@3'), (3.0, '.note@3')]),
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
                c = sc['click']; xy = pg.evaluate(RECT_JS, c) if isinstance(c, str) else c
                if not sc.get('soft'):
                    with pg.expect_navigation(): pg.mouse.click(*xy)
                else:  # the page animates before it navigates: keep filming until the URL changes
                    url0 = pg.url; pg.mouse.click(*xy); k = 0
                    while pg.url == url0 and k < 90:
                        try:
                            target = round((n + 1) * 1000 / FPS); pg.clock.run_for(target - clock_ms); clock_ms = target
                            if pg.url != url0: break
                            pg.evaluate("window.__sync()")
                            if n % STEP == 0: pg.screenshot(path=f'{OUT}/{n:05d}.png')
                            n += 1; k += 1
                        except Exception as e:
                            break
                    meta['scenes'][-1]['frames'] += k
                pg.wait_for_load_state('networkidle'); time.sleep(0.3)
            print(f'scene {si} done, frame {n}, {time.time()-t_start:.0f}s', flush=True)
        b.close()
    meta['frames'] = n
    meta['fig_window'] = [meta['scenes'][1]['start'] + round(x * FPS) for x in SCENES[1]['figures']]
    json.dump(meta, open('meta.json', 'w'))

main()
