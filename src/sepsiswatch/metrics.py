"""Patient-level, clinically-framed evaluation (identical rules for the model and both baselines).

Definitions (repeated in README / write-up):
  * onset        = first hour with SepsisLabel==1, plus 6 (the challenge labels start 6 h before onset).
  * observed     = non-septic patients: the whole stay. Septic patients: hours up to and including onset
                   (after onset sepsis is clinically recognised, so later alerts have no value).
  * alert firing = score >= threshold at hour t and no firing in the previous `refractory` hours (default 24 h).
  * early catch  = septic patient with >=1 firing in [onset - W, onset] (default W = 48 h).
                   lead time = onset - first such firing, in hours.
  * false alert  = any firing that is not inside a septic patient's [onset - W, onset] window.
  * alert rate   = firings per 100 observed patient-days (all firings, true and false).
  * alerts per early catch = all firings / early catches  (the work-up cost of each true catch).
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from numba import njit

BIG = 10**9


@dataclass
class Cohort:
    starts: np.ndarray  # row index where each patient begins
    lengths: np.ndarray  # hours per patient
    t: np.ndarray  # hour index per row
    label: np.ndarray  # SepsisLabel per row
    onset: np.ndarray  # per patient, -1 if never septic

    @property
    def septic(self):
        return self.onset >= 0

    @property
    def observed_hours(self):
        return np.where(self.onset >= 0, np.minimum(self.onset + 1, self.lengths), self.lengths)

    @property
    def patient_days(self):
        return self.observed_hours.sum() / 24.0


def make_cohort(pid: np.ndarray, t: np.ndarray, label: np.ndarray) -> Cohort:
    change = np.r_[True, pid[1:] != pid[:-1]]
    starts = np.flatnonzero(change)
    lengths = np.diff(np.r_[starts, len(pid)])
    first_pos = np.minimum.reduceat(np.where(label > 0, t, BIG), starts)
    onset = np.where(first_pos < BIG, first_pos + 6, -1)
    return Cohort(starts, lengths, t, label, onset)


@njit(cache=True)
def _kernel(score, starts, lengths, onset, thr, refractory, window, min_lead):
    n = len(starts)
    firings = np.zeros(n, np.int64)
    first_win = np.full(n, -1, np.int64)
    true_firings = np.zeros(n, np.int64)
    for i in range(n):
        s, on = starts[i], onset[i]
        end = lengths[i] if on < 0 else min(on + 1, lengths[i])
        last = -1000000
        for k in range(end):
            v = score[s + k]
            if v >= thr and k - last >= refractory:
                firings[i] += 1
                last = k
                if on >= 0 and k >= on - window and k <= on - min_lead:
                    true_firings[i] += 1
                    if first_win[i] < 0:
                        first_win[i] = k
    return firings, first_win, true_firings


@dataclass
class Alerts:
    firings: np.ndarray
    first_win: np.ndarray
    true_firings: np.ndarray


def alerts(c: Cohort, score: np.ndarray, thr: float, refractory: int = 24, window: int = 48, min_lead: int = 0) -> Alerts:
    f, fw, tf = _kernel(np.asarray(score, dtype=np.float64), c.starts, c.lengths, c.onset, float(thr), refractory, window, min_lead)
    return Alerts(f, fw, tf)


def summarize(c: Cohort, a: Alerts, idx: np.ndarray | None = None) -> dict:
    if idx is None:
        idx = np.arange(len(c.starts))
    sep = c.onset[idx] >= 0
    early = sep & (a.first_win[idx] >= 0)
    lead = (c.onset[idx] - a.first_win[idx])[early]
    n_fire = a.firings[idx].sum()
    n_false = n_fire - a.true_firings[idx].sum()
    days = c.observed_hours[idx].sum() / 24.0
    return {
        "sensitivity_early": float(early.sum() / max(sep.sum(), 1)),
        "median_lead_h": float(np.median(lead)) if len(lead) else float("nan"),
        "alerts_per_100_patient_days": float(n_fire / days * 100),
        "false_alerts_per_100_patient_days": float(n_false / days * 100),
        "alerts_per_early_catch": float(n_fire / early.sum()) if early.sum() else float("nan"),
        "n_patients": int(len(idx)),
        "n_sepsis": int(sep.sum()),
    }


def alert_rate(c: Cohort, score: np.ndarray, thr: float, full_stay: bool = False, **kw) -> float:
    """Firings per 100 patient-days. full_stay=True uses whole stays and ignores onset, so it needs no labels."""
    if full_stay:
        c = replace(c, onset=-np.ones_like(c.onset))
    a = alerts(c, score, thr, **kw)
    return float(a.firings.sum() / c.patient_days * 100)


def threshold_for_alert_rate(c: Cohort, score: np.ndarray, target_per_100pd: float, iters: int = 40, **kw) -> float:
    """Lowest threshold whose alert rate is <= target (bisection). Pass full_stay=True for a label-free rate."""
    lo, hi = float(np.nanmin(score)), float(np.nanmax(score)) + 1e-6
    for _ in range(iters):
        mid = (lo + hi) / 2
        if alert_rate(c, score, mid, **kw) > target_per_100pd:
            lo = mid
        else:
            hi = mid
    return float(hi)


def bootstrap(c: Cohort, a: Alerts, n: int = 1000, seed: int = 0) -> dict:
    """95% percentile CI, resampling patients with replacement."""
    rng = np.random.default_rng(seed)
    keys = ("sensitivity_early", "median_lead_h", "alerts_per_100_patient_days", "alerts_per_early_catch")
    vals = {k: [] for k in keys}
    for _ in range(n):
        idx = rng.integers(0, len(c.starts), len(c.starts))
        s = summarize(c, a, idx)
        for k in keys:
            vals[k].append(s[k])
    return {k: [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))] for k, v in vals.items()}


# ---- PhysioNet/CinC 2019 utility (our re-implementation; not the official scorer) ----
U_FP, U_FN = -0.05, -2.0


def utility(c: Cohort, pred: np.ndarray) -> dict:
    """Normalised utility: 0 = never alert, 1 = ideal per-hour policy. `pred` is a 0/1 array per row."""
    pid_idx = np.repeat(np.arange(len(c.starts)), c.lengths)
    on = c.onset[pid_idx]
    sep = on >= 0
    rel = c.t - on
    tp = np.where(rel <= -6, np.maximum(rel / 6.0 + 2.0, U_FP), np.where(rel <= 3, -rel / 9.0 + 1.0 / 3.0, 0.0))
    fn = np.where(rel <= -6, 0.0, np.where(rel <= 3, -2.0 / 9.0 * rel - 4.0 / 3.0, 0.0))
    u = np.where(sep, np.where(pred > 0, tp, fn), np.where(pred > 0, U_FP, 0.0))
    u_none = np.where(sep, fn, 0.0).sum()
    u_best = np.where(sep, np.maximum(tp, fn), 0.0).sum()
    if u_best == u_none:  # no septic patients: normalisation undefined
        return {"utility_raw": float(u.sum()), "utility_normalised": float("nan")}
    return {"utility_raw": float(u.sum()), "utility_normalised": float((u.sum() - u_none) / (u_best - u_none))}
