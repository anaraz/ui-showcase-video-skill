// Metrics build-in for UI showcase films: numbers count up, bars grow, rings sweep, dot grids fill, progress fills.
// Runs under the paused Playwright clock (WAAPI for shapes, rAF for numbers), so every frame is deterministic.
// window.__metricsIn(cfg)
//   cfg.when(el) -> seconds from now at which this element starts (e.g. when a before/after divider passes it)
//   cfg.numbers / bars / barsX / dots / rings / fades: CSS selectors
window.__metricsIn = (cfg) => {
  const now = performance.now();
  const EASE = 'cubic-bezier(.22,1,.36,1)';
  const at = (e, extra = 0) => (cfg.when(e) + extra) * 1000;
  const ownText = e => [...e.childNodes].find(n => n.nodeType === 3 && n.textContent.trim());
  const q = s => s ? [...document.querySelectorAll(s)] : [];

  // numbers: fade in and count from 0 to the shown value, keeping its format (decimals, thousands, %, $)
  const counters = [];
  for (const e of q(cfg.numbers)) {
    const tn = ownText(e); if (!tn) continue;
    const raw = tn.textContent.trim(), m = raw.match(/^([^\d-]*)(-?[\d,]*\.?\d+)(.*)$/);
    if (!m) { e.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 450, delay: at(e), easing: EASE, fill: 'both' }); continue; }
    const val = parseFloat(m[2].replace(/,/g, '')), dec = (m[2].split('.')[1] || '').length, comma = m[2].includes(',');
    e.style.fontVariantNumeric = 'tabular-nums';
    counters.push({ tn, pre: m[1], suf: m[3], val, dec, comma, start: now + at(e), dur: 1000 });
    e.animate([{ opacity: 0, transform: 'translateY(6px)' }, { opacity: 1, transform: 'none' }], { duration: 450, delay: at(e), easing: EASE, fill: 'both' });
  }
  const fmt = (c, v) => { let s = v.toFixed(c.dec); if (c.comma) s = Number(s).toLocaleString('en-US', { minimumFractionDigits: c.dec, maximumFractionDigits: c.dec }); return c.pre + s + c.suf; };
  const tick = () => {
    const t = performance.now();
    for (const c of counters) { const u = Math.min(Math.max((t - c.start) / c.dur, 0), 1); const k = 1 - Math.pow(1 - u, 3); c.tn.textContent = fmt(c, c.val * k); }
    if (counters.some(c => t < c.start + c.dur)) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);

  // vertical bars grow from the baseline, one after another
  q(cfg.bars).forEach((e, i) => { e.style.transformOrigin = '50% 100%';
    e.animate([{ transform: 'scaleY(0)' }, { transform: 'scaleY(1)' }], { duration: 800, delay: at(e, i * 0.07), easing: EASE, fill: 'both' }); });
  // horizontal fills (progress) grow from the left
  q(cfg.barsX).forEach(e => { e.style.transformOrigin = '0 50%';
    e.animate([{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], { duration: 1000, delay: at(e), easing: EASE, fill: 'both' }); });
  // dot / waffle grids fill in reading order
  q(cfg.dots).forEach((e, i, all) => e.animate([{ opacity: 0, transform: 'scale(.4)' }, { opacity: 1, transform: 'none' }],
    { duration: 300, delay: at(all[0], i * 0.006), easing: EASE, fill: 'both' }));
  // ring segments sweep around (SVG circles with stroke-dasharray "len gap")
  q(cfg.rings).forEach((e, i) => { const da = e.getAttribute('stroke-dasharray'); if (!da) return;
    const C = da.split(/[ ,]+/).map(Number).reduce((a, b) => a + b, 0);
    e.animate([{ strokeDasharray: `0 ${C}` }, { strokeDasharray: da }], { duration: 900, delay: at(e, i * 0.15), easing: EASE, fill: 'both' }); });
  // anything else that should just fade up
  q(cfg.fades).forEach(e => e.animate([{ opacity: 0, transform: 'translateY(6px)' }, { opacity: 1, transform: 'none' }], { duration: 450, delay: at(e), easing: EASE, fill: 'both' }));
  return counters.length;
};
