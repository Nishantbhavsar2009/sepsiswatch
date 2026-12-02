"""Read-only saved-artifact audit; no training or artifact writes.

Usage: python scripts/verify.py [--root PATH]
Requires prepared A/B data, saved primary model/scores, results and web exports.
Recomputes locked summaries and CIs, six-hour point/paired-CI summaries, A-only
cutoffs, and full-precision versus rounded replay behavior. Other seeds are not rescored.
"""
import argparse
import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sepsiswatch import metrics as M  # noqa: E402
from sepsiswatch.features import add_baselines, add_features  # noqa: E402

COMPARATORS = [("NEWS2>=5", "news2", 5), ("NEWS2>=7", "news2", 7), ("qSOFA>=2", "qsofa", 2)]


class Checks:
    def __init__(self):
        self.failures = 0
        self.passes = 0

    def check(self, name, ok, detail=""):
        self.failures += int(not ok)
        self.passes += int(bool(ok))
        print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail else ""), flush=True)


def read_json(path):
    with path.open() as handle:
        return json.load(handle)


def cohort(df):
    return M.make_cohort(df["pid"].to_numpy(), df["t"].to_numpy(), df["SepsisLabel"].to_numpy())


def compare(checks, name, actual, stored):
    """Compare every recomputed field, never letting missing stored fields pass."""
    if isinstance(actual, dict):
        if not isinstance(stored, dict):
            checks.check(name, False, "missing or invalid object")
            return
        for key, value in actual.items():
            compare(checks, f"{name}.{key}", value, stored.get(key))
        return
    if isinstance(actual, str):
        ok = actual == stored
    else:
        try:
            ok = stored is not None and np.shape(actual) == np.shape(stored) and np.allclose(
                actual, stored, atol=1e-9, rtol=0, equal_nan=True)
        except (TypeError, ValueError):
            ok = False
    checks.check(name, bool(ok), "" if ok else f"computed {actual}, stored {stored}")


def check_scores(checks, score, cached):
    ok = score.size > 0 and score.shape == cached.shape and np.allclose(score, cached, atol=1e-9, rtol=0)
    detail = f"max absolute difference {np.max(np.abs(score - cached)):.2e}" if score.shape == cached.shape and score.size else "score shape mismatch or empty scores"
    checks.check("shipped model reproduces cached hospital-B scores (atol=1e-9, rtol=0)", ok, detail)


def summary(c, score, threshold, boot=0, seed=0):
    a = M.alerts(c, score, threshold)
    out = M.summarize(c, a)
    out["threshold"] = float(threshold)
    out["sensitivity_min6h"] = M.summarize(c, M.alerts(c, score, threshold, min_lead=6))["sensitivity_early"]
    out["false_alerts_fraction"] = out["false_alerts_per_100_patient_days"] / out["alerts_per_100_patient_days"] if a.firings.sum() else float("nan")
    if boot:
        out["ci95"] = M.bootstrap(c, a, boot, seed)
    return out


def six_hour_points(c, score, base, locked):
    uncertain = c.septic & ((c.onset == 6) | (c.onset >= c.lengths))
    subsets = {"all_patients": np.arange(len(c.starts)), "certain_onset_only": np.flatnonzero(~uncertain)}
    out = {}
    for name, col, threshold in COMPARATORS:
        cutoff = locked[name]["threshold"]
        out[name] = {"model_threshold": cutoff}
        for endpoint, lead in (("warning_ge_6h", 6), ("window_48h", 0)):
            model = M.alerts(c, score, cutoff, min_lead=lead)
            baseline = M.alerts(c, base[col].to_numpy(), threshold, min_lead=lead)
            out[name][endpoint] = {}
            for subset, idx in subsets.items():
                m, b = M.summarize(c, model, idx), M.summarize(c, baseline, idx)
                out[name][endpoint][subset] = {
                    "n_patients": len(idx), "n_sepsis": int(c.septic[idx].sum()),
                    "model_sensitivity": m["sensitivity_early"], "baseline_sensitivity": b["sensitivity_early"],
                    "sensitivity_difference": m["sensitivity_early"] - b["sensitivity_early"],
                    "model_alerts_per_100_patient_days": m["alerts_per_100_patient_days"],
                    "baseline_alerts_per_100_patient_days": b["alerts_per_100_patient_days"],
                    "alert_rate_difference": m["alerts_per_100_patient_days"] - b["alerts_per_100_patient_days"],
                }
    return out


def check_six_hour(checks, c, score, base, locked, stored):
    compare(checks, "six_hour", six_hour_points(c, score, base, locked), stored)


def alert_record(c, score, threshold):
    a = M.alerts(c, np.asarray(score), threshold)
    return {key: int(getattr(a, key)[0]) for key in ("first_win", "firings", "true_firings")}


def firing_hours(c, score, threshold):
    """One replay patient's complete onset-censored firing schedule."""
    hours, last = [], -1000000
    for hour in range(int(c.observed_hours[0])):
        if score[hour] >= threshold and hour - last >= 24:
            hours.append(hour)
            last = hour
    return hours


def check_replay(checks, df, c, score, base, export, expected_patients=20, expected_presets=4):
    records, presets = export["patients"], export["presets"]
    checks.check("replay has all patients and presets", len(records) == expected_patients and len(presets) == expected_presets)
    by_id = {str(df["pid"].iloc[start]).split(":")[-1]: i for i, start in enumerate(c.starts)}
    checks.check("replay patient IDs unique", len({r["id"] for r in records}) == len(records))
    for record in records:
        pid = record["id"]
        if pid not in by_id:
            checks.check(f"replay {pid} exists in B", False)
            continue
        i = by_id[pid]
        sl = slice(c.starts[i], c.starts[i] + c.lengths[i])
        one = cohort(df.iloc[sl])
        expected_onset = int(c.onset[i]) if c.septic[i] else None
        checks.check(f"replay {pid} cohort metadata", record["n_hours"] == c.lengths[i] and record["onset"] == expected_onset)
        rounded = np.asarray(record["risk"])
        correct_shape = rounded.shape == score[sl].shape
        checks.check(f"replay {pid} rounded model scores", correct_shape and np.allclose(rounded, score[sl], atol=0.00005, rtol=0))
        if not correct_shape:
            continue
        for preset in presets:
            key, threshold = preset["key"], preset["threshold"]
            full = alert_record(one, score[sl], threshold)
            checks.check(f"replay {pid}/{key} full vs rounded firing hours",
                         firing_hours(one, score[sl], threshold) == firing_hours(one, rounded, threshold))
            compare(checks, f"replay {pid}/{key} full vs rounded", full, alert_record(one, rounded, threshold))
            compare(checks, f"replay {pid}/{key} full vs exported fixture", full, record["py"].get(key))
        for col, threshold, key in (("news2", 5, "base_news2_5"), ("qsofa", 2, "base_qsofa2")):
            values = base[col].iloc[sl].to_numpy()
            checks.check(f"replay {pid} {col} source values", np.array_equal(values, record[col]))
            compare(checks, f"replay {pid}/{key} saved behavior", alert_record(one, values, threshold), record["py"].get(key))


def check_a_validation(checks, c, score, base, locked):
    for name, col, threshold in COMPARATORS:
        rate = M.alert_rate(c, base[col].to_numpy(), threshold, full_stay=True)
        cutoff = M.threshold_for_alert_rate(c, score, rate, full_stay=True)
        compare(checks, f"A-validation {name} rate/cutoff", {"target_rate_A_val": rate, "threshold": cutoff}, locked[name])
        compare(checks, f"A-validation {name} summary", summary(c, score, cutoff), locked[name]["model_A_val"])


def validation_frame(df, cfg):
    pids = df["pid"].unique()
    selected = np.random.default_rng(cfg["primary_seed"]).choice(pids, int(len(pids) * cfg["val_frac"]), replace=False)
    return df.loc[df["pid"].isin(selected)]


def verify(root, checks):
    res = read_json(root / "results/results.json")
    checks.check("web/data/results.json equals results/results.json", res == read_json(root / "web/data/results.json"))
    checks.check("extra_analysis.json equals six_hour", read_json(root / "results/extra_analysis.json") == res["six_hour"])
    cfg = res["config"]
    model_path = root / "models" / f"model_seed{cfg['primary_seed']}.txt"
    if not model_path.is_file():
        raise FileNotFoundError(f"Missing prerequisite: {model_path}")
    booster = lgb.Booster(model_file=str(model_path))
    df = pd.read_pickle(root / "data/processed/setB.pkl")
    c, base = cohort(df), add_baselines(df)
    score = booster.predict(add_features(df))
    check_scores(checks, score, np.load(root / "data/processed/primary_scores_B.npy"))
    for name, col, threshold in COMPARATORS:
        locked = res["locked_matched_B"][name]
        compare(checks, f"locked B {name}", summary(c, score, locked["threshold"], cfg["bootstrap_iters"], cfg["primary_seed"]), locked["model_B"])
        compare(checks, f"baseline B {name}", summary(c, base[col].to_numpy(), threshold, cfg["bootstrap_iters"], cfg["primary_seed"]), res["baselines"]["B"][name])
    check_six_hour(checks, c, score, base, res["locked_matched_B"], res["six_hour"])
    # The independently computed point summaries above also audit the analysis helper.
    from extra_analysis import build_analysis
    compare(checks, "six_hour paired bootstrap", build_analysis(c, score, base, res, n_boot=res["six_hour"]["n_boot"], seed=0), res["six_hour"])
    export = read_json(root / "web/data/patients.json")
    expected_thresholds = {key: p["threshold"] for key, p in zip(("low", "balanced", "sensitive"), res["budget_points"])}
    expected_thresholds["news5"] = res["locked_matched_B"]["NEWS2>=5"]["threshold"]
    checks.check("replay preset names and thresholds", {p["key"]: p["threshold"] for p in export["presets"]} == expected_thresholds)
    check_replay(checks, df, c, score, base, export)
    del df, c, base, score
    df_a = validation_frame(pd.read_pickle(root / "data/processed/setA.pkl"), cfg)
    check_a_validation(checks, cohort(df_a), booster.predict(add_features(df_a)), add_baselines(df_a), res["locked_matched_B"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    root = parser.parse_args(argv).root
    checks = Checks()
    prerequisites = ["results/results.json", "results/extra_analysis.json", "web/data/results.json", "web/data/patients.json",
                     "data/processed/setA.pkl", "data/processed/setB.pkl", "data/processed/primary_scores_B.npy"]
    missing = [path for path in prerequisites if not (root / path).is_file()]
    if missing:
        print("FAIL Missing prerequisite(s): " + ", ".join(missing))
        print("Use the documented preparation steps and shipped artifacts; this verifier never downloads or trains.")
        return 1
    try:
        verify(root, checks)
    except (OSError, ValueError, KeyError, TypeError, IndexError, lgb.basic.LightGBMError) as exc:
        checks.check("artifact verification completed", False, str(exc))
    print(f"{checks.passes} checks passed; {checks.failures} failed.")
    return int(checks.failures > 0)


if __name__ == "__main__":
    sys.exit(main())
