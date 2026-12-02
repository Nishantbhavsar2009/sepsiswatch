"""Stress test of the locked NEWS2>=5-matched hospital-B result against alert-policy choices (secondary analysis).

Experiment (all cells): SepsisWatch with its hospital-A-validation-selected cutoff (results.json locked_matched_B["NEWS2>=5"])
vs NEWS2>=5, hospital B, paired patient bootstrap. Qualifying warning = alert 6 h to W h before inferred onset, with an alert
cooldown of R h. The CUTOFFS ARE NOT re-selected for the new policy ("fixed_cutoff" block), so workload can change.
The "rematched_B_retrospective" block re-matches the model cutoff on hospital-B scores (label-free, whole stays) to NEWS2>=5's
alert rate under each cooldown: retrospective threshold adaptation, not an external test.
The primary endpoint (W=48, R=24) is unchanged and remains the headline. Writes results/policy_sensitivity.json and merges it
into results.json / web results under "policy_sensitivity".
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
from extra_analysis import _comparison  # noqa: E402
from sepsiswatch import metrics as M  # noqa: E402
from sepsiswatch.features import add_baselines  # noqa: E402

WINDOWS = (12, 24, 48)
COOLDOWNS = (6, 12, 24, 48)
MIN_LEAD = 6


def _arrays(c, series, thr, refractory, window):
    a = M.alerts(c, series, thr, refractory=refractory, window=window, min_lead=MIN_LEAD)
    return (c.septic & (a.first_win >= 0)).astype(float), a.firings.astype(float)


def build(c, score, base, res, n_boot=1000, seed=0):
    thr = res["locked_matched_B"]["NEWS2>=5"]["threshold"]
    news = base["news2"].to_numpy()
    idx = np.arange(len(c.starts))
    out = {"experiment": "locked NEWS2>=5-matched cutoff (selected on hospital-A validation) vs NEWS2>=5, hospital B, paired bootstrap; "
                         "warning = alert 6 h to W h before inferred onset; cooldown R h",
           "n_boot": n_boot, "model_threshold": thr, "windows_h": list(WINDOWS), "cooldowns_h": list(COOLDOWNS),
           "fixed_cutoff": {}, "rematched_B_retrospective": {}}
    rng = np.random.default_rng(seed)
    for R in COOLDOWNS:
        for W in WINDOWS:
            em, fm = _arrays(c, score, thr, R, W)
            eb, fb = _arrays(c, news, 5, R, W)
            out["fixed_cutoff"][f"R{R}_W{W}"] = _comparison(c, em, eb, fm, fb, idx, rng, n_boot)
    for R in COOLDOWNS:
        rate = M.alert_rate(c, news, 5, full_stay=True, refractory=R)
        thr_r = M.threshold_for_alert_rate(c, score, rate, full_stay=True, refractory=R)
        for W in WINDOWS:
            em, fm = _arrays(c, score, thr_r, R, W)
            eb, fb = _arrays(c, news, 5, R, W)
            cell = _comparison(c, em, eb, fm, fb, idx, rng, n_boot)
            cell["rematched_threshold"] = thr_r
            out["rematched_B_retrospective"][f"R{R}_W{W}"] = cell
    return out


def main():
    res = json.loads((ROOT / "results/results.json").read_text())
    df = pd.read_pickle(ROOT / "data/processed/setB.pkl")
    base = add_baselines(df)
    c = M.make_cohort(df["pid"].to_numpy(), df["t"].to_numpy(), df["SepsisLabel"].to_numpy())
    score = np.load(ROOT / "data/processed/primary_scores_B.npy")
    out = build(c, score, base, res)
    (ROOT / "results/policy_sensitivity.json").write_text(json.dumps(out, indent=2))
    merged = {**res, "policy_sensitivity": out}
    (ROOT / "results/results.json").write_text(json.dumps(merged, indent=2))
    web = ROOT / "web/data/results.json"
    if web.parent.exists():
        web.write_text(json.dumps(merged, separators=(",", ":")))
    for blk in ("fixed_cutoff", "rematched_B_retrospective"):
        print(blk)
        for k, v in out[blk].items():
            print(f" {k:8s} model {v['model_sensitivity']:.3f} vs {v['baseline_sensitivity']:.3f} diff {v['sensitivity_difference']:+.3f} "
                  f"[{v['sensitivity_difference_ci95'][0]:+.3f},{v['sensitivity_difference_ci95'][1]:+.3f}] alerts {v['model_alerts_per_100_patient_days']:.1f} vs {v['baseline_alerts_per_100_patient_days']:.1f}")


if __name__ == "__main__":
    main()
