"""Tessera cover film, capture: the live prototype filmed frame by frame on a paused clock.
Pre-roll (not filmed, real time): open Vasto Footwear's full profile. Then the clock pauses and every frame is scripted:
results → breadcrumb Suppliers → Filters → Risk exposure: Severe → Show → select all 161 → Request → Worker Pulse survey →
Share existing results → Next → Next → Send request → toast.
Usage: python3 capture_tessera.py DSF [step]"""
import json, os, sys, time
from playwright.sync_api import sync_playwright

URL = 'https://tessera-prototype-kohl.vercel.app/'
FPS, DUR = 60, 22.0
DSF = int(sys.argv[1]) if len(sys.argv) > 1 else 2
STEP = int(sys.argv[2]) if len(sys.argv) > 2 else 1
OUT = f'frames_t{DSF}'; os.makedirs(OUT, exist_ok=True)
SHIM = '/home/claude/showcase/shim.js'

# targets: (x, y) in CSS px, or a resolver string (see FIND_JS)
PARK = (86, 470)                       # where the composite's slider cursor ends: the capture cursor takes over from here
MOUSE = [(0.0, PARK), (4.6, PARK), (5.6, (600, 330)), (6.6, (470, 190)), (7.25, (308, 44)), (7.6, (308, 44)),
         (8.05, 'btn:Filters'), (8.4, 'btn:Filters'), (9.2, 'dlg:Risk exposure'), (9.55, 'dlg:Risk exposure'),
         (10.15, 'aria:Risk exposure: Severe'), (10.6, 'aria:Risk exposure: Severe'), (11.1, 'dlgbtn:Show '), (11.45, 'dlgbtn:Show '),
         (12.2, 'txt:Select all on this page'), (12.5, 'txt:Select all on this page'), (13.0, 'btn:Select all 161 suppliers'), (13.25, 'btn:Select all 161 suppliers'),
         (13.95, 'btn:Request'), (14.25, 'btn:Request'), (14.65, 'role:menuitem'), (14.95, 'role:menuitem'),
         (15.4, 'role:menuitem'), (15.85, 'dlgtxt:Share existing results'), (16.1, 'dlgtxt:Share existing results'), (16.65, 'dlgbtn:Next'), (16.95, 'dlgbtn:Next'),
         (17.45, 'dlgbtn:Next'), (17.8, 'dlgbtn:Next'), (18.3, 'dlgbtn:Send request'), (18.6, 'dlgbtn:Send request'), (19.7, (1080, 640)), (22.0, (1110, 620))]
CLICKS = [7.45, 8.25, 9.4, 10.4, 11.3, 12.35, 13.1, 14.1, 14.8, 16.0, 16.8, 17.65, 18.45]

FIND_JS = """s => {
  // the element the user would actually hit: visible, on screen, and on top at its centre (no stale dialogs, no backdrops)
  const hit = e => { const r = e.getBoundingClientRect(); if (r.width <= 0 || r.height <= 0 || r.bottom < 0 || r.top > innerHeight) return false;
    const x = r.left + r.width / 2, y = r.top + r.height / 2, h = document.elementFromPoint(x, y); return !!h && (h === e || e.contains(h) || h.contains(e)); };
  const txt = e => (e.innerText || '').trim();
  const own = e => [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();   // text of the element itself, not its badges
  const [kind, ...rest] = s.split(':'); const q = rest.join(':');
  const dlgs = [...document.querySelectorAll('[role=dialog],[role=alertdialog],dialog,[aria-modal=true]')];
  const inDlg = sel => { const r = dlgs.flatMap(d => [...d.querySelectorAll(sel)]); return r.length ? r : [...document.querySelectorAll(sel)]; };
  let c = [];
  if (kind === 'btn') c = [...document.querySelectorAll('button')].filter(e => txt(e) === q || e.getAttribute('aria-label') === q);
  if (kind === 'aria') c = [...document.querySelectorAll('[aria-label]')].filter(e => e.getAttribute('aria-label') === q);
  if (kind === 'txt') c = [...document.querySelectorAll('body *')].filter(e => own(e) === q);
  if (kind === 'role') c = [...document.querySelectorAll(`[role=${q}]`)];
  if (kind === 'dlg' || kind === 'dlgtxt') c = inDlg('*').filter(e => own(e) === q);
  if (kind === 'dlgbtn') c = inDlg('button').filter(e => txt(e).startsWith(q));
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight; };
  const e = c.filter(hit)[0] || c.filter(vis)[0]; if (!e) return null;   // mid-animation the hit test can fail: still head for it
  const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2];
}"""

def ease(u): u = min(max(u, 0.0), 1.0); return u * u * u * (u * (u * 6 - 15) + 10)
def mouse_at(pg, t, cache):
    def pt(v):
        if isinstance(v, tuple): return list(v)
        p = pg.evaluate(FIND_JS, v)
        if p: cache[v] = p
        return cache.get(v, cache.get('_last', [720, 450]))   # target not on screen yet: stay put
    if t <= MOUSE[0][0]: return pt(MOUSE[0][1])
    for (ta, a), (tb, b) in zip(MOUSE, MOUSE[1:]):
        if t <= tb:
            u = ease((t - ta) / (tb - ta)); pa, pb = pt(a), pt(b)
            return [pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u]
    return pt(MOUSE[-1][1])

def main():
    meta = {'fps': FPS, 'dsf': DSF, 'mouse': {}, 'press': {}}
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=DSF)
        pg = ctx.new_page(); pg.add_init_script(path=SHIM); pg.clock.install()
        pg.goto(URL, wait_until='networkidle', timeout=60000); pg.wait_for_timeout(1200)
        # pre-roll, real time: open Vasto Footwear's profile
        pg.locator('article', has_text='Vasto Footwear').locator('button.name').click(); pg.wait_for_timeout(1200)
        pg.get_by_role('button', name='Open full profile').click(); pg.wait_for_timeout(2500)
        pg.mouse.move(*PARK); pg.wait_for_timeout(600)
        # from here on time only moves frame by frame
        now = pg.evaluate('Date.now()'); pg.clock.pause_at(now + 50)
        cdp = ctx.new_cdp_session(pg); cdp.send('Animation.enable'); cdp.send('Animation.setPlaybackRate', {'playbackRate': 0})
        # metrics build in on the new UI as the before/after divider passes them (composite draws the divider on the same schedule)
        pg.evaluate('() => { ' + open('metrics_in.js').read() + '\n; return 1; }')   # a bare function string would be called with null
        n_counters = pg.evaluate('''() => {
          const P0 = 94, P1 = 6, D0 = 1.6, D1 = 3.55, TMIN = 1.0;
          const sm = u => { u = Math.min(Math.max(u, 0), 1); return u * u * u * (u * (u * 6 - 15) + 10); };
          const p = t => P0 + (P1 - P0) * sm((t - D0) / (D1 - D0));
          const when = e => { const r = e.getBoundingClientRect(), q = (r.left + r.width / 2) / innerWidth * 100;
            if (q >= P0) return TMIN; let lo = D0, hi = D1; for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (p(m) > q) lo = m; else hi = m; }
            return Math.max(TMIN, hi + 0.05); };
          return window.__metricsIn({ when,
            numbers: '.big-num, .mid-num, .panel.overall .legend b, .kv b, .dlegend b',
            bars: '.vcol i', barsX: '.progress-fill', dots: '.waffle i', rings: '.donut-seg', fades: '.progress-target' });
        }''')
        print('counters', n_counters, flush=True)
        clock_ms, cache, down_until = 0, {}, -1
        N = round(DUR * FPS); t0 = time.time()
        clicks = {round(c * FPS): c for c in CLICKS}
        for n in range(N):
            t = n / FPS
            mx, my = mouse_at(pg, t, cache); cache['_last'] = [mx, my]; pg.mouse.move(mx, my)
            if n in clicks: pg.mouse.down(); down_until = n + 5
            if n == down_until: pg.mouse.up()
            target = round((n + 1) * 1000 / FPS); pg.clock.run_for(target - clock_ms); clock_ms = target
            pg.evaluate('window.__sync()')
            meta['mouse'][n] = [round(mx, 2), round(my, 2)]; meta['press'][n] = 1 if down_until >= n else 0
            if n % STEP == 0: pg.screenshot(path=f'{OUT}/{n:05d}.jpg', type='jpeg', quality=95)
            if n % 120 == 0: print(n, f'{time.time() - t0:.0f}s', flush=True)
        b.close()
    meta['frames'] = N
    json.dump(meta, open(f'meta_t{DSF}.json', 'w'))
    print('done', N)

main()
