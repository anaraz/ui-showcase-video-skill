"""Capture the live portfolio frame by frame on a paused page clock (60 fps), following a scripted story.
Usage: python3 capture.py [step]   step>1 saves every Nth frame only (dry run for a contact sheet)."""
import json, os, sys, time
import numpy as np
from scipy.interpolate import PchipInterpolator
from playwright.sync_api import sync_playwright

FPS, BASE = 60, 'http://localhost:8766/'  # rserve.py: Range requests, so videos can seek
OUT = 'frames_closeup'; os.makedirs(OUT, exist_ok=True)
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
  # Who am I, 18.2 s: figures enter one by one (wide gaps), long close-up on them, Movement photos, LinkedIn quote, Learning photos
  dict(url='values.html', dur=18.2, figures=(0.1, 5.5),
       scroll=[(0, 0), (8.0, 0), (8.7, 900), (13.0, 900), (13.6, 1800), (14.8, 1800), (15.9, 3600)],
       mouse=[(0, 1250, 470), (5.5, 1180, 480), (7.6, 1100, 520), (8.6, 400, 600), (9.00, '.value:nth-of-type(1) .kw@0'), (9.60, '.value:nth-of-type(1) .kw@0'), (10.00, '.value:nth-of-type(1) .kw@1'), (10.60, '.value:nth-of-type(1) .kw@1'), (11.00, '.value:nth-of-type(1) .kw@2'), (11.60, '.value:nth-of-type(1) .kw@2'), (12.00, '.value:nth-of-type(1) .kw@3'), (12.60, '.value:nth-of-type(1) .kw@3'),
              (13.0, 300, 760), (13.8, '.value:nth-of-type(2) .kw@0'), (14.7, '.value:nth-of-type(2) .kw@0'), (15.3, 600, 620), (16.10, '.value:nth-of-type(4) .kw@0'), (16.42, '.value:nth-of-type(4) .kw@0'), (16.60, '.value:nth-of-type(4) .kw@1'), (16.92, '.value:nth-of-type(4) .kw@1'), (17.10, '.value:nth-of-type(4) .kw@2'), (17.42, '.value:nth-of-type(4) .kw@2'), (17.60, '.value:nth-of-type(4) .kw@3'), (17.92, '.value:nth-of-type(4) .kw@3'), (18.2, '.value:nth-of-type(4) .kw@3')]),
]

CAM_JS = "() => { const im = [...document.querySelectorAll('.v-img.on')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }); const s = document.querySelector('.sports'); const r = s ? s.getBoundingClientRect() : null; return {img: im, strip: r ? [r.left, r.top, r.width, r.height] : null}; }"
FIG_JS = """() => [...document.querySelectorAll('canvas.sport')].map(c => { const r = c.getBoundingClientRect();
  return (r.right > -200 && r.left < innerWidth + 200) ? [r.left, r.top, r.width, r.height, c.toDataURL()] : null })"""

def main():
    meta = {'fps': FPS, 'size': [1440, 900], 'scenes': [], 'figures': {}}
    t_start = time.time(); n = 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=4)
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
                meta.setdefault('cam', {})[n] = [mx, my, pg.evaluate(CAM_JS)]
                if n % STEP == 0: pg.screenshot(path=f'{OUT}/{n:05d}.jpg', type='jpeg', quality=95)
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
                            if n % STEP == 0: pg.screenshot(path=f'{OUT}/{n:05d}.jpg', type='jpeg', quality=95)
                            n += 1; k += 1
                        except Exception as e:
                            break
                    meta['scenes'][-1]['frames'] += k
                pg.wait_for_load_state('networkidle'); time.sleep(0.3)
            print(f'scene {si} done, frame {n}, {time.time()-t_start:.0f}s', flush=True)
        b.close()
    meta['frames'] = n
    meta['fig_window'] = [meta['scenes'][0]['start'] + round(x * FPS) for x in SCENES[0]['figures']]
    json.dump(meta, open('meta_closeup.json', 'w'))

main()
