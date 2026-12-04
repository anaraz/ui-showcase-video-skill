// Metrics build-in for UI showcase films: numbers count up, bars grow, rings and arcs sweep, charts wipe in, dot grids
// and chips pop in. Runs under the paused Playwright clock (WAAPI for shapes, rAF for numbers), so frames are deterministic.
//
// window.__metricsIn(cfg)
//   cfg.when(el) -> seconds from now for elements on screen at injection (e.g. when a before/after divider uncovers them)
//   every other matching element builds in the first frame it becomes visible: scrolled into view, a drawer opened,
//   a new page rendered (cfg.viewDelay seconds later, default 0.12)
//   groups (CSS selectors): numbers, bars (grow up), barsX (grow right), wipes (reveal left→right), dots (fast stagger),
//   pops (slow stagger), rings (SVG circle dash), arcs (SVG path dash), fades
window.__metricsIn = (cfg) => {
  const EASE = 'cubic-bezier(.22,1,.36,1)';
  const seen = new WeakSet();
  const sib = e => e.parentElement ? Array.prototype.indexOf.call(e.parentElement.children, e) : 0;
  const ownText = e => [...e.childNodes].find(n => n.nodeType === 3 && n.textContent.trim());
  const visible = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight * 0.95 && r.right > 0 && r.left < innerWidth; };
  const counters = [];
  const fadeUp = (e, d) => e.animate([{ opacity: 0, transform: 'translateY(6px)' }, { opacity: 1, transform: 'none' }], { duration: 450, delay: d, easing: EASE, fill: 'both' });
  const build = {
    numbers(e, d) {
      const tn = ownText(e); if (!tn) return;
      const m = tn.textContent.trim().match(/^([^\d-]*)(-?[\d,]*\.?\d+)(%?)$/);
      fadeUp(e, d); if (!m) return;
      const val = parseFloat(m[2].replace(/,/g, '')), dec = (m[2].split('.')[1] || '').length, comma = m[2].includes(',');
      e.style.fontVariantNumeric = 'tabular-nums';
      counters.push({ tn, pre: m[1], suf: m[3], val, dec, comma, start: performance.now() + d, dur: 1000 });
    },
    bars(e, d) { e.style.transformOrigin = '50% 100%';
      e.animate([{ transform: 'scaleY(0)' }, { transform: 'scaleY(1)' }], { duration: 800, delay: d + sib(e) * 70, easing: EASE, fill: 'both' }); },
    barsX(e, d) { e.style.transformOrigin = '0 50%';
      e.animate([{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], { duration: 900, delay: d + sib(e.closest('.hrow') || e) * 70, easing: EASE, fill: 'both' }); },
    wipes(e, d) { e.animate([{ clipPath: 'inset(0 100% 0 0)' }, { clipPath: 'inset(0 0 0 0)' }], { duration: 1000, delay: d, easing: EASE, fill: 'both' }); },
    dots(e, d) { e.animate([{ opacity: 0, transform: 'scale(.4)' }, { opacity: 1, transform: 'none' }], { duration: 300, delay: d + sib(e) * 6, easing: EASE, fill: 'both' }); },
    pops(e, d) { e.animate([{ opacity: 0, transform: 'translateY(6px) scale(.92)' }, { opacity: 1, transform: 'none' }], { duration: 450, delay: d + sib(e) * 80, easing: EASE, fill: 'both' }); },
    rings(e, d) { const da = e.getAttribute('stroke-dasharray'); if (!da) return;
      const C = da.split(/[ ,]+/).map(Number).reduce((a, b) => a + b, 0);
      e.animate([{ strokeDasharray: `0 ${C}` }, { strokeDasharray: da }], { duration: 900, delay: d + sib(e) * 150, easing: EASE, fill: 'both' }); },
    arcs(e, d) { const L = e.getTotalLength ? e.getTotalLength() : 0; if (!L) return;
      e.style.strokeDasharray = `${L} ${L}`;
      e.animate([{ strokeDashoffset: L }, { strokeDashoffset: 0 }], { duration: 500, delay: d + sib(e) * 180, easing: 'cubic-bezier(.4,0,.2,1)', fill: 'both' }); },
    fades(e, d) { fadeUp(e, d); },
  };
  const groups = Object.keys(build).filter(k => cfg[k]);
  const scan = (initial) => {
    for (const k of groups) for (const e of document.querySelectorAll(cfg[k])) {
      if (seen.has(e) || !visible(e)) continue;
      seen.add(e);
      const d = (initial && cfg.when ? cfg.when(e) : (cfg.viewDelay ?? 0.12)) * 1000;
      build[k](e, d);
    }
  };
  const fmt = (c, v) => { let s = v.toFixed(c.dec); if (c.comma) s = Number(s).toLocaleString('en-US', { minimumFractionDigits: c.dec, maximumFractionDigits: c.dec }); return c.pre + s + c.suf; };
  const tick = () => {
    scan(false);
    const t = performance.now();
    for (const c of counters) { if (!c.tn.isConnected) continue; const u = Math.min(Math.max((t - c.start) / c.dur, 0), 1); c.tn.textContent = fmt(c, c.val * (1 - Math.pow(1 - u, 3))); }
    requestAnimationFrame(tick);
  };
  scan(true);
  requestAnimationFrame(tick);
  return counters.length;
};
