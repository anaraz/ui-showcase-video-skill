// Deterministic capture shim: CSS/WAAPI animations and videos follow the (fake) page clock.
(() => {
  const st = () => { const s = document.createElement('style'); s.textContent = 'html{scroll-behavior:auto!important}'; (document.head||document.documentElement).append(s); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', st); else st();
  const P = HTMLMediaElement.prototype;
  P.play = function () { if (!this.__on) { this.__on = true; this.__t0 = performance.now() - (this.currentTime || 0) * 1000;
      this.dispatchEvent(new Event('play')); this.dispatchEvent(new Event('playing')); } return Promise.resolve(); };
  P.pause = function () { if (this.__on) { this.__on = false; this.dispatchEvent(new Event('pause')); } };
  Object.defineProperty(P, 'paused', { get() { return !this.__on; }, configurable: true });
  const seek = (v, t) => new Promise(r => { if (Math.abs(v.currentTime - t) < 1e-3) return r(); const done = () => { v.removeEventListener('seeked', done); r(); };
    v.addEventListener('seeked', done); v.currentTime = t; setTimeoutReal(done, 400); });
  const setTimeoutReal = window.setTimeout.bind(window); // captured before the clock fakes it? (clock installs first; fine either way)
  window.__sync = async () => {
    const now = performance.now();
    for (const a of document.getAnimations()) {
      if (a.__t0 === undefined) a.__t0 = now - Math.min(a.currentTime || 0, 34); // anything that ran in real time while the clock was paused (page load) starts from 0
      const ct = now - a.__t0, end = a.effect && a.effect.getComputedTiming().endTime;
      if (isFinite(end) && ct >= end) { try { a.finish(); } catch (e) {} continue; }
      if (a.playState !== 'paused') a.pause();
      a.currentTime = ct;
    }
    const vs = [...document.querySelectorAll('video')].filter(v => v.__on && v.readyState >= 1);
    await Promise.all(vs.map(v => { const d = v.duration || 1; let t = (now - v.__t0) / 1000; t = Math.min(t % d, d - 0.05);
      return seek(v, t).then(() => v.dispatchEvent(new Event('timeupdate'))); }));
    return vs.length;
  };
})();
