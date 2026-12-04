"""Tessera cover film v3, capture. Results deep dive → risk → suppliers bulk request, filmed frame by frame on a paused clock.
Pre-roll (real time): open Vasto Footwear's profile. Then every frame is scripted: mouse path, clicks, page scroll, metrics
build-in (metrics_in.js), and a hidden request flow so a single Request click shows the 'sent' toast.
Usage: python3 capture3.py DSF [step]"""
import json, os, sys, time
import numpy as np
from scipy.interpolate import PchipInterpolator
from playwright.sync_api import sync_playwright

URL = 'https://tessera-prototype-kohl.vercel.app/'
FPS, DUR = 60, 26.7
DSF = float(sys.argv[1]) if len(sys.argv) > 1 else 2.5
STEP = int(sys.argv[2]) if len(sys.argv) > 2 else 1
OUT = f'frames_v3_{DSF:g}'; os.makedirs(OUT, exist_ok=True)
SHIM = '/home/claude/showcase/shim.js'
PARK = (86, 470)

MOUSE = [(0.0, PARK), (4.6, PARK), (5.8, (700, 360)), (6.6, (760, 380)), (7.4, (790, 300)),
         (8.2, 'cls:.demo-age'), (8.45, 'cls:.demo-age'),                                   # Age card → sheet
         (9.2, (1150, 170)), (9.85, (1250, 120)), (10.05, 'dlgaria:Close'), (10.25, 'dlgaria:Close'),
         (11.4, (700, 560)), (11.95, 'ftr:Workload and shifts'), (12.2, 'ftr:Workload and shifts'),   # findings row → sheet
         (12.9, (1150, 300)), (13.6, (1120, 450)), (14.15, 'dlgaria:Close'), (14.4, 'dlgaria:Close'),
         (14.95, 'subnav:Exposure'), (15.15, 'subnav:Exposure'), (15.4, 'btn:Human rights'), (15.6, 'btn:Human rights'),  # risk
         (16.2, (665, 300)), (16.9, (760, 270)),
         (17.6, 'btn:All suppliers'), (17.85, 'btn:All suppliers'),                          # suppliers
         (18.4, 'btn:Filters'), (18.65, 'btn:Filters'), (19.35, 'dlg:Risk exposure'), (19.6, 'dlg:Risk exposure'),
         (20.05, 'aria:Risk exposure: Severe'), (20.3, 'aria:Risk exposure: Severe'), (20.6, 'dlgbtn:Show '), (20.85, 'dlgbtn:Show '),
         (21.45, 'txt:Select all on this page'), (21.65, 'txt:Select all on this page'), (22.0, 'btn:Select all 161 suppliers'), (22.2, 'btn:Select all 161 suppliers'),
         (22.85, 'bulk:Request'), (23.1, 'bulk:Request'), (24.2, (1150, 700)), (25.8, (1120, 690))]
CLICKS = [8.35, 10.15, 12.1, 14.3, 15.05, 15.5, 17.75, 18.55, 19.5, 20.2, 20.75, 21.55, 22.1, 23.0]
# longer holds so the camera rests between moves: +0.5 s from the Age sheet on, +0.9 s from the risk page on
def retime(t): return t + (0.0 if t <= 9.0 else 0.5 if t <= 16.0 else 0.9)
MOUSE = [(retime(t), v) if t < 25.8 else (DUR, v) for t, v in MOUSE]
CLICKS = [retime(c) for c in CLICKS]
REQUEST_CLICK = CLICKS[-1]
SCROLL = [(0, 0), (6.6, 0), (8.0, 520), (10.8, 520), (12.1, 1139), (15.4, 1139)]   # scripted until the risk page swaps in
SCROLL_UNTIL = 15.4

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
  if (kind === 'cls') c = [...document.querySelectorAll(q)];
  if (kind === 'ftr') c = [...document.querySelectorAll('.ftr')].filter(e => (e.querySelector('.ftr-name') || {}).innerText === q);
  if (kind === 'dlgaria') c = inDlg('[aria-label]').filter(e => e.getAttribute('aria-label') === q);
  if (kind === 'subnav') c = [...document.querySelectorAll('button')].filter(e => txt(e) === q && e.getBoundingClientRect().left > 260);
  if (kind === 'bulk') c = [...document.querySelectorAll('.bulk-r button')].filter(e => txt(e) === q);
  if (kind === 'dlg' || kind === 'dlgtxt') c = inDlg('*').filter(e => own(e) === q);
  if (kind === 'dlgbtn') c = inDlg('button').filter(e => txt(e).startsWith(q));
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight; };
  const e = c.filter(hit)[0] || c.filter(vis)[0]; if (!e) return null;   // mid-animation the hit test can fail: still head for it
  const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2];
}"""
HIDE_CSS = "[role=menu],.dd-content,.overlay,.modal{opacity:0!important;transition:none!important}"
FLOW_JS = """(step) => {
  const own = e => [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
  const d = [...document.querySelectorAll('[role=dialog]')].pop();
  const btn = (t, root) => [...(root || document).querySelectorAll('button')].find(b => (b.innerText || '').trim().startsWith(t));
  if (step === 0) { const m = document.querySelector('[role=menuitem]'); if (m) { m.click(); return 1; } return 0; }
  if (!d) return 0;
  if (step === 1) { const e = [...d.querySelectorAll('*')].find(e => own(e) === 'Share existing results'); if (e) { e.click(); return 1; } return 0; }
  if (step === 2 || step === 3) { const b = btn('Next', d); if (b) { b.click(); return 1; } return 0; }
  if (step === 4) { const b = btn('Send request', d); if (b) { b.click(); return 1; } return 0; }
  return 0;
}"""
# the bulk bar's Request sends straight away: no chevron on the button
CHEVRON_JS = """() => { const loop = () => { for (const b of document.querySelectorAll('.bulk-r button')) if ((b.innerText || '').trim() === 'Request') { const i = b.querySelector('.i8'); if (i) i.style.display = 'none'; } requestAnimationFrame(loop); }; loop(); return 1; }"""

def ease(u): u = min(max(u, 0.0), 1.0); return u * u * u * (u * (u * 6 - 15) + 10)
def mouse_at(pg, t, cache):
    def pt(v):
        if isinstance(v, tuple): return list(v)
        p = pg.evaluate(FIND_JS, v)
        if p: cache[v] = p
        return cache.get(v, cache.get('_last', [720, 450]))
    if t <= MOUSE[0][0]: return pt(MOUSE[0][1])
    for (ta, a), (tb, b) in zip(MOUSE, MOUSE[1:]):
        if t <= tb:
            u = ease((t - ta) / (tb - ta)); pa, pb = pt(a), pt(b)
            return [pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u]
    return pt(MOUSE[-1][1])
_st = np.array([s[0] for s in SCROLL]); _sv = np.array([s[1] for s in SCROLL], float)
SCROLL_F = PchipInterpolator(_st, _sv)

def main():
    meta = {'fps': FPS, 'dsf': DSF, 'mouse': {}, 'press': {}}
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=DSF)
        pg = ctx.new_page(); pg.add_init_script(path=SHIM); pg.clock.install()
        pg.goto(URL, wait_until='networkidle', timeout=60000); pg.wait_for_timeout(1200)
        pg.locator('article', has_text='Vasto Footwear').locator('button.name').click(); pg.wait_for_timeout(1200)
        pg.get_by_role('button', name='Open full profile').click(); pg.wait_for_timeout(2500)
        pg.mouse.move(*PARK); pg.wait_for_timeout(600)
        now = pg.evaluate('Date.now()'); pg.clock.pause_at(now + 50)
        cdp = ctx.new_cdp_session(pg); cdp.send('Animation.enable'); cdp.send('Animation.setPlaybackRate', {'playbackRate': 0})
        pg.evaluate('() => { ' + open('metrics_in.js').read() + '\n; return 1; }')
        print('counters', pg.evaluate('''() => {
          const P0 = 94, P1 = 6, D0 = 1.6, D1 = 3.55, TMIN = 1.0;
          const sm = u => { u = Math.min(Math.max(u, 0), 1); return u * u * u * (u * (u * 6 - 15) + 10); };
          const p = t => P0 + (P1 - P0) * sm((t - D0) / (D1 - D0));
          const when = e => { const r = e.getBoundingClientRect(), q = (r.left + r.width / 2) / innerWidth * 100;
            if (q >= P0) return TMIN; let lo = D0, hi = D1; for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (p(m) > q) lo = m; else hi = m; }
            return Math.max(TMIN, hi + 0.05); };
          return window.__metricsIn({ when, viewDelay: 0.15,
            numbers: '.big-num, .mid-num, .panel.overall .legend b, .kv b, .dlegend b, .seglegend b, .lang-chips b, .curve-labels b, .ftr b, .hrow b, .kv-r b',
            bars: '.vcol i', barsX: '.progress-fill, .hrow .track i', wipes: '.segbar, .stackbar, .balance, .curve svg',
            dots: '.waffle i', pops: '.lang-chips li, .curve-pts span, .seglegend li', rings: '.donut-seg', arcs: 'svg.gauge path.on',
            fades: '.progress-target, .gauge-t' });
        }'''), flush=True)
        pg.evaluate(CHEVRON_JS)
        clock_ms, cache, down_until = 0, {}, -1
        N = round(DUR * FPS); t0 = time.time()
        clicks = {round(c * FPS): c for c in CLICKS}; req_n = round(REQUEST_CLICK * FPS)
        flow_step, hidden = -1, False
        for n in range(N):
            t = n / FPS
            if t <= SCROLL_UNTIL:
                pg.evaluate(f"scrollTo({{top:{float(SCROLL_F(min(t, SCROLL[-1][0]))):.2f},behavior:'instant'}});dispatchEvent(new Event('scroll'))")
            mx, my = mouse_at(pg, t, cache); cache['_last'] = [mx, my]; pg.mouse.move(mx, my)
            if n == req_n:                                   # hide menu + modal before Request opens them
                pg.add_style_tag(content=HIDE_CSS); hidden = True; flow_step = 0
            if n in clicks: pg.mouse.down(); down_until = n + 5
            if n == down_until: pg.mouse.up()
            if 0 <= flow_step <= 4 and n > req_n + 6:
                flow_step += pg.evaluate(FLOW_JS, flow_step)
            if hidden and flow_step > 4 and pg.evaluate("!document.querySelector('.overlay,.modal,[role=menu]')"):
                pg.evaluate("document.querySelectorAll('style').forEach(s => { if (s.textContent.includes('.overlay,.modal')) s.remove(); })"); hidden = False
                print('flow done at', round(t, 2), flush=True)
            target = round((n + 1) * 1000 / FPS); pg.clock.run_for(target - clock_ms); clock_ms = target
            pg.evaluate('window.__sync()')
            meta['mouse'][n] = [round(mx, 2), round(my, 2)]; meta['press'][n] = 1 if down_until >= n else 0
            if n % STEP == 0: pg.screenshot(path=f'{OUT}/{n:05d}.jpg', type='jpeg', quality=94)
            if n % 120 == 0: print(n, f'{time.time() - t0:.0f}s', flush=True)
        b.close()
    meta['frames'] = N
    json.dump(meta, open(f'meta_v3_{DSF:g}.json', 'w'))
    print('done', N)

main()
