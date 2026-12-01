"""Paired-bootstrap analysis of the locked-threshold comparison on hospital B, centred on the >= 6 h warning endpoint.

Uses the saved primary-seed model scores (data/processed/primary_scores_B.npy) and thresholds already stored in
results/results.json (selected on hospital-A validation only). No retraining. Writes results/extra_analysis.json
and merges it into results.json under "six_hour" (and web/data/results.json if present).

Onset sensitivity: 'certain_onset' drops septic patients whose inferred onset is unreliable (labelled from their first
recorded row, or onset beyond the recorded stay); non-septic patients are kept.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sepsiswatch import metrics as M  # noqa: E402
from sepsiswatch.features import add_baselines  # noqa: E402

N_BOOT = 1000
res = json.load(open(ROOT / "results/results.json"))
df = pd.read_pickle(ROOT / "data/processed/setB.pkl")
base = add_baselines(df)
c = M.make_cohort(df["pid"].to_numpy(), df["t"].to_numpy(), df["SepsisLabel"].to_numpy())
score = np.load(ROOT / "data/processed/primary_scores_B.npy")
uncertain = c.septic & ((c.onset == 6) | (c.onset >= c.lengths))
subsets = {"all_patients": np.arange(len(c.starts)), "certain_onset_only": np.flatnonzero(~uncertain)}
comparators = {"NEWS2>=5": ("news2", 5), "NEWS2>=7": ("news2", 7), "qSOFA>=2": ("qsofa", 2)}


def per_patient(series, thr, min_lead):
    a = M.alerts(c, series, thr, min_lead=min_lead)
    return (c.septic & (a.first_win >= 0)).astype(float), a.firings.astype(float)


rng = np.random.default_rng(0)
out = {"n_boot": N_BOOT, "uncertain_onset_septic_excluded": int(uncertain.sum()), "protocol":
       "model thresholds selected on hospital-A validation only; baselines at their natural thresholds; paired patient bootstrap on hospital B"}
for cname, (col, k) in comparators.items():
    thr = res["locked_matched_B"][cname]["threshold"]
    out[cname] = {"model_threshold": thr}
    for endpoint, min_lead in (("warning_ge_6h", 6), ("window_48h", 0)):
        ev_m, fi_m = per_patient(score, thr, min_lead)
        ev_b, fi_b = per_patient(base[col].to_numpy(), k, min_lead)
        out[cname][endpoint] = {}
        for sname, idx in subsets.items():
            sep = c.septic[idx]
            days = c.observed_hours[idx] / 24.0

            def stats(ix):
                s = max(c.septic[ix].sum(), 1)
                d = c.observed_hours[ix].sum() / 24.0
                return (ev_m[ix].sum() / s, ev_b[ix].sum() / s, fi_m[ix].sum() / d * 100, fi_b[ix].sum() / d * 100)

            pt = stats(idx)
            boots = np.array([stats(idx[rng.integers(0, len(idx), len(idx))]) for _ in range(N_BOOT)])
            ci = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
            out[cname][endpoint][sname] = {
                "n_patients": int(len(idx)), "n_sepsis": int(sep.sum()),
                "model_sensitivity": float(pt[0]), "model_sensitivity_ci95": ci(boots[:, 0]),
                "baseline_sensitivity": float(pt[1]), "baseline_sensitivity_ci95": ci(boots[:, 1]),
                "sensitivity_difference": float(pt[0] - pt[1]), "sensitivity_difference_ci95": ci(boots[:, 0] - boots[:, 1]),
                "model_alerts_per_100_patient_days": float(pt[2]), "baseline_alerts_per_100_patient_days": float(pt[3]),
                "alert_rate_difference": float(pt[2] - pt[3]), "alert_rate_difference_ci95": ci(boots[:, 2] - boots[:, 3]),
            }
json.dump(out, open(ROOT / "results/extra_analysis.json", "w"), indent=2)
res["six_hour"] = out
json.dump(res, open(ROOT / "results/results.json", "w"), indent=2)
w = ROOT / "web/data/results.json"
if w.parent.exists():
    json.dump(res, open(w, "w"), separators=(",", ":"))
for cname in comparators:
    for e in ("warning_ge_6h", "window_48h"):
        for s in subsets:
            r = out[cname][e][s]
            print(f"{cname:9s} {e:14s} {s:19s} n_sep={r['n_sepsis']:4d} model {r['model_sensitivity']:.3f} vs {r['baseline_sensitivity']:.3f} "
                  f"diff {r['sensitivity_difference']:+.3f} {['%.3f' % x for x in r['sensitivity_difference_ci95']]} "
                  f"alerts {r['model_alerts_per_100_patient_days']:.1f} vs {r['baseline_alerts_per_100_patient_days']:.1f} "
                  f"diff CI {['%.1f' % x for x in r['alert_rate_difference_ci95']]}")
