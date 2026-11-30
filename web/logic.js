/* Alert accounting shared by the demo and its parity test. Mirrors src/sepsiswatch/metrics.py exactly:
   septic patients are observed only up to onset; an alert re-fires after a 24 h refractory period;
   a firing is "in window" if it falls in [onset-48, onset]. */
(function (root) {
  "use strict";
  const REFRACTORY = 24, WINDOW = 48;
  function scored(series, thr, onset, upto) {
    const end = onset === null ? upto : Math.min(upto, onset);
    const out = []; let last = -1e9;
    for (let k = 0; k <= end; k++) { const v = series[k]; if (v !== null && v >= thr && k - last >= REFRACTORY) { out.push(k); last = k; } }
    return out;
  }
  function summary(f, onset) {
    const inWin = onset === null ? [] : f.filter((k) => k >= onset - WINDOW && k <= onset);
    return { all: f, inWin: inWin, firstWin: inWin.length ? inWin[0] : -1, falseCount: f.length - inWin.length };
  }
  const api = { REFRACTORY, WINDOW, scored, summary };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.SWLogic = api;
})(typeof window !== "undefined" ? window : globalThis);
