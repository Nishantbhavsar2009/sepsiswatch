"""Paired-bootstrap analysis of the locked-threshold hospital-B comparison.

Uses saved primary-seed scores and A-validation-selected thresholds; no retraining.
Importing this module performs no artifact reads or writes. Run it as a script to
write results/extra_analysis.json and merge the analysis into results.json and its
web copy. The certain-onset subset excludes first-row-positive septic patients
and inferred onsets beyond the recorded stay; it retains non-septic patients.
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
COMPARATORS = {"NEWS2>=5": ("news2", 5), "NEWS2>=7": ("news2", 7), "qSOFA>=2": ("qsofa", 2)}


def _per_patient(c, series, threshold, min_lead):
    a = M.alerts(c, series, threshold, min_lead=min_lead)
    return (c.septic & (a.first_win >= 0)).astype(float), a.firings.astype(float)


def _comparison(c, ev_m, ev_b, fi_m, fi_b, idx, rng, n_boot):
    def stats(ix):
        s = max(c.septic[ix].sum(), 1)
        d = c.observed_hours[ix].sum() / 24.0
        return (ev_m[ix].sum() / s, ev_b[ix].sum() / s,
                fi_m[ix].sum() / d * 100, fi_b[ix].sum() / d * 100)

    pt = stats(idx)
    # A single resampled patient index is shared by model and baseline.
    boots = np.array([stats(idx[rng.integers(0, len(idx), len(idx))]) for _ in range(n_boot)])

    def ci(v):
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]

    return {
        "n_patients": int(len(idx)), "n_sepsis": int(c.septic[idx].sum()),
        "model_sensitivity": float(pt[0]), "model_sensitivity_ci95": ci(boots[:, 0]),
        "baseline_sensitivity": float(pt[1]), "baseline_sensitivity_ci95": ci(boots[:, 1]),
        "sensitivity_difference": float(pt[0] - pt[1]), "sensitivity_difference_ci95": ci(boots[:, 0] - boots[:, 1]),
        "model_alerts_per_100_patient_days": float(pt[2]), "baseline_alerts_per_100_patient_days": float(pt[3]),
        "alert_rate_difference": float(pt[2] - pt[3]), "alert_rate_difference_ci95": ci(boots[:, 2] - boots[:, 3]),
    }


def build_analysis(c, score, base, res, n_boot=N_BOOT, seed=0):
    """Return the paired-bootstrap report without modifying input artifacts.

    Traversal and RNG order match the original analysis: comparator, endpoint,
    then all-patient/certain-onset subset. Defaults reproduce the stored report.
    """
    uncertain = c.septic & ((c.onset == 6) | (c.onset >= c.lengths))
    subsets = {"all_patients": np.arange(len(c.starts)), "certain_onset_only": np.flatnonzero(~uncertain)}
    rng = np.random.default_rng(seed)
    out = {"n_boot": n_boot, "uncertain_onset_septic_excluded": int(uncertain.sum()), "protocol":
           "model thresholds selected on hospital-A validation only; baselines at their natural thresholds; paired patient bootstrap on hospital B"}
    for cname, (col, k) in COMPARATORS.items():
        thr = res["locked_matched_B"][cname]["threshold"]
        out[cname] = {"model_threshold": thr}
        for endpoint, min_lead in (("warning_ge_6h", 6), ("window_48h", 0)):
            ev_m, fi_m = _per_patient(c, score, thr, min_lead)
            ev_b, fi_b = _per_patient(c, base[col].to_numpy(), k, min_lead)
            out[cname][endpoint] = {
                sname: _comparison(c, ev_m, ev_b, fi_m, fi_b, idx, rng, n_boot)
                for sname, idx in subsets.items()
            }
    return out


def _print_analysis(out):
    for cname in COMPARATORS:
        for endpoint in ("warning_ge_6h", "window_48h"):
            for subset, r in out[cname][endpoint].items():
                print(f"{cname:9s} {endpoint:14s} {subset:19s} n_sep={r['n_sepsis']:4d} "
                      f"model {r['model_sensitivity']:.3f} vs {r['baseline_sensitivity']:.3f} "
                      f"diff {r['sensitivity_difference']:+.3f} {['%.3f' % x for x in r['sensitivity_difference_ci95']]} "
                      f"alerts {r['model_alerts_per_100_patient_days']:.1f} vs {r['baseline_alerts_per_100_patient_days']:.1f} "
                      f"diff CI {['%.1f' % x for x in r['alert_rate_difference_ci95']]}")


def main():
    res = json.loads((ROOT / "results/results.json").read_text())
    df = pd.read_pickle(ROOT / "data/processed/setB.pkl")
    base = add_baselines(df)
    c = M.make_cohort(df["pid"].to_numpy(), df["t"].to_numpy(), df["SepsisLabel"].to_numpy())
    score = np.load(ROOT / "data/processed/primary_scores_B.npy")
    out = build_analysis(c, score, base, res)
    (ROOT / "results/extra_analysis.json").write_text(json.dumps(out, indent=2))
    merged = {**res, "six_hour": out}
    (ROOT / "results/results.json").write_text(json.dumps(merged, indent=2))
    web = ROOT / "web/data/results.json"
    if web.parent.exists():
        web.write_text(json.dumps(merged, separators=(",", ":")))
    _print_analysis(out)


if __name__ == "__main__":
    main()
