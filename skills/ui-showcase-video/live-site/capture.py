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
  # hero: the cursor rests on "digital products" (blue words lean on hover) and leaves; case cards get ~1.6 s each
  dict(url='index.html', dur=21.7, click=(1269, 29),
       scroll=[(0, 0), (3.2, 0), (4.6, 1250), (6.0, 2240), (6.6, 2290), (7.6, 3140), (8.2, 3190), (9.2, 4040), (9.8, 4090), (10.8, 4940), (11.4, 4990), (12.2, 5640), (12.8, 6156), (15.1, 9000), (15.7, 9600), (16.271, 10150), (17.7, 10230), (18.5, 10750), (19.3, 10900), (20.0, 11900), (20.6, 12100), (21.2, 12720)],
       mouse=[(0, 1200, 640), (0.7, 1190, 630), (1.5, 560, 168), (2.1, 640, 170), (2.9, 700, 172), (3.4, 760, 330), (4.6, 760, 520), (12.1, 780, 520), (12.8, 1000, 600), (15.9, 1000, 600), (16.629, 540, 330), (17.7, 575, 340), (18.7, 1000, 300), (19.3, 1060, 320), (20.1, 720, 600), (20.7, 735, 610), (21.4, 1269, 29)]),
  # Who am I: figures run in, then every Movement photo, the LinkedIn quote, every Learning photo
  dict(url='values.html', dur=12.1, click=(1356, 29), figures=(0.1, 2.2),
       scroll=[(0, 0), (2.3, 0), (3.1, 900), (6.0, 900), (6.7, 1800), (7.7, 1800), (8.6, 3600)],
       mouse=[(0, 1269, 29), (0.3, 1269, 29), (1.6, '.v-desc .hl'), (2.3, '.v-desc .hl'), (3.0, 600, 640), (3.3, '.value:nth-of-type(1) .kw@0'), (3.75, '.value:nth-of-type(1) .kw@0'), (4.0, '.value:nth-of-type(1) .kw@1'), (4.45, '.value:nth-of-type(1) .kw@1'), (4.7, '.value:nth-of-type(1) .kw@2'), (5.15, '.value:nth-of-type(1) .kw@2'), (5.4, '.value:nth-of-type(1) .kw@3'), (5.85, '.value:nth-of-type(1) .kw@3'), (6.2, 300, 760), (6.9, '.value:nth-of-type(2) .kw@0'), (7.6, '.value:nth-of-type(2) .kw@0'), (8.0, 400, 600), (8.8, '.value:nth-of-type(4) .kw@0'), (9.25, '.value:nth-of-type(4) .kw@0'), (9.5, '.value:nth-of-type(4) .kw@1'), (9.95, '.value:nth-of-type(4) .kw@1'), (10.2, '.value:nth-of-type(4) .kw@2'), (10.65, '.value:nth-of-type(4) .kw@2'), (10.9, '.value:nth-of-type(4) .kw@3'), (11.35, '.value:nth-of-type(4) .kw@3'), (12.0, 1356, 29)]),
  # Testing opens on hover, then a click on Discovery: the stack plays its leave animation (480 ms) and loads the folder page
  dict(url='skills.html', dur=3.0, click='[data-s=discovery] .sf-tab', soft=True,
       scroll=[(0, 0), (0.6, 0), (1.4, 330)],
       mouse=[(0, 1356, 29), (0.8, 1000, 330), (1.4, '[data-s=testing] .sf-tab'), (2.0, '[data-s=testing] .sf-tab'), (2.6, '[data-s=discovery] .sf-tab'), (3.0, '[data-s=discovery] .sf-tab')]),
  # the sticky notes lift as the cursor runs over them
  dict(url='skill-discovery.html', dur=2.9,
       scroll=[(0, 0), (0.4, 0), (1.0, 220)],
       mouse=[(0, 206, 470), (0.5, 230, 420), (1.0, '.note@0'), (1.45, '.note@1'), (1.9, '.note@2'), (2.35, '.note@3'), (2.9, '.note@3')]),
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
