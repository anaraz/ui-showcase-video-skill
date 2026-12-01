"""Capture the live portfolio frame by frame on a paused page clock (60 fps), following a scripted story.
Usage: python3 capture.py [step]   step>1 saves every Nth frame only (dry run for a contact sheet)."""
import json, os, sys, time
import numpy as np
from scipy.interpolate import PchipInterpolator
from playwright.sync_api import sync_playwright

FPS, BASE = 60, 'http://localhost:8766/'  # rserve.py: Range requests, so videos can seek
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
  # hero: the cursor rests on "digital products" (blue words lean on hover) and leaves; the first case (InteleTravel) holds
  # until its video has played 4 s, the next cards swipe by at ~1.6 s each
  dict(url='index.html', dur=23.4, click=(1269, 29),
       scroll=[(0, 0), (3.2, 0), (4.6, 1250), (5.6, 2340), (9.3, 2380), (10.3, 3240), (10.9, 3290), (11.9, 4140), (12.5, 4190), (13.5, 5040), (14.1, 5090), (14.9, 5640), (15.5, 6156), (17.8, 9000), (18.4, 9600), (18.971, 10150), (19.8, 10230), (20.6, 10750), (21.0, 10900), (21.7, 11900), (22.3, 12100), (22.9, 12720)],
       mouse=[(0, 1200, 640), (0.7, 1190, 630), (1.5, 560, 168), (2.1, 640, 170), (2.9, 700, 172), (3.4, 760, 330), (4.6, 760, 520), (14.8, 780, 520), (15.5, 1000, 600), (18.6, 1000, 600), (19.179, 540, 330), (19.8, 575, 340), (20.7, 1000, 300), (21.0, 1060, 320), (21.8, 720, 600), (22.4, 735, 610), (23.1, 1269, 29)]),
  # Who am I: figures run in, then every Movement photo, the LinkedIn quote, every Learning photo
  dict(url='values.html', dur=11.1, click=(1356, 29), figures=(0.1, 2.2),
       scroll=[(0, 0), (2.3, 0), (3.1, 900), (5.5, 900), (6.2, 1800), (7.1, 1800), (8.0, 3600)],
       mouse=[(0, 1269, 29), (0.3, 1269, 29), (1.6, '.v-desc .hl'), (2.3, '.v-desc .hl'), (3.0, 600, 640), (3.3, '.value:nth-of-type(1) .kw@0'), (3.66, '.value:nth-of-type(1) .kw@0'), (3.86, '.value:nth-of-type(1) .kw@1'), (4.22, '.value:nth-of-type(1) .kw@1'), (4.42, '.value:nth-of-type(1) .kw@2'), (4.78, '.value:nth-of-type(1) .kw@2'), (4.98, '.value:nth-of-type(1) .kw@3'), (5.34, '.value:nth-of-type(1) .kw@3'), (5.7, 300, 760), (6.35, '.value:nth-of-type(2) .kw@0'), (7.05, '.value:nth-of-type(2) .kw@0'), (7.45, 400, 600), (8.2, '.value:nth-of-type(4) .kw@0'), (8.56, '.value:nth-of-type(4) .kw@0'), (8.76, '.value:nth-of-type(4) .kw@1'), (9.12, '.value:nth-of-type(4) .kw@1'), (9.32, '.value:nth-of-type(4) .kw@2'), (9.68, '.value:nth-of-type(4) .kw@2'), (9.88, '.value:nth-of-type(4) .kw@3'), (10.24, '.value:nth-of-type(4) .kw@3'), (11.0, 1356, 29)]),
  # Testing opens on hover, then a click on Discovery: the stack plays its leave animation (480 ms) and loads the folder page
  dict(url='skills.html', dur=2.7, click='[data-s=discovery] .sf-tab', soft=True,
       scroll=[(0, 0), (0.5, 0), (1.2, 330)],
       mouse=[(0, 1356, 29), (0.7, 1000, 330), (1.2, '[data-s=testing] .sf-tab'), (1.7, '[data-s=testing] .sf-tab'), (2.3, '[data-s=discovery] .sf-tab'), (2.7, '[data-s=discovery] .sf-tab')]),
  # the sticky notes lift as the cursor runs over them
  dict(url='skill-discovery.html', dur=2.6,
       scroll=[(0, 0), (0.4, 0), (0.9, 220)],
       mouse=[(0, 206, 470), (0.45, 230, 420), (0.9, '.note@0'), (1.3, '.note@1'), (1.7, '.note@2'), (2.1, '.note@3'), (2.6, '.note@3')]),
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
