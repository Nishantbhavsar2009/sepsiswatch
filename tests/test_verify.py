"""Small adversarial fixtures for the read-only artifact verifier."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def verifier():
    path = Path(__file__).resolve().parents[1] / "scripts/verify.py"
    # Import must not start expensive inference or write/exit during test collection.
    spec = importlib.util.spec_from_file_location("artifact_verify", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def toy(v):
    df = pd.DataFrame({"pid": ["B:p1"] * 36 + ["B:p2"] * 36,
                       "t": np.tile(np.arange(36), 2),
                       "SepsisLabel": np.r_[np.zeros(24), np.ones(12), np.zeros(36)]})
    cohort = v.cohort(df)
    scores = np.zeros(72)
    scores[[12, 40]] = 0.6
    base = pd.DataFrame({"news2": scores * 10, "qsofa": scores * 4})
    return df, cohort, scores, base


def test_missing_web_is_failure_before_model_loading(verifier, tmp_path, capsys):
    for path in ("results/results.json", "results/extra_analysis.json", "web/data/patients.json",
                 "data/processed/setA.pkl", "data/processed/setB.pkl", "data/processed/primary_scores_B.npy"):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.touch()
    assert verifier.main(["--root", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "web/data/results.json" in out and "Missing prerequisite" in out


def test_score_comparison_disallows_default_relative_tolerance(verifier):
    checks = verifier.Checks()
    verifier.check_scores(checks, np.array([0.9]), np.array([0.90000001]))
    assert checks.failures == 1


def test_empty_saved_scores_are_not_verification_success(verifier):
    checks = verifier.Checks()
    verifier.check_scores(checks, np.array([]), np.array([]))
    assert checks.failures == 1


@pytest.mark.parametrize("key", ["false_alerts_fraction", "sensitivity_min6h", "n_sepsis", "median_lead_h"])
def test_full_summary_tampering_is_caught(verifier, key):
    _, c, score, _ = toy(verifier)
    ref = verifier.summary(c, score, 0.5, boot=8)
    ref[key] += 0.1
    checks = verifier.Checks()
    verifier.compare(checks, "locked", verifier.summary(c, score, 0.5, boot=8), ref)
    assert checks.failures == 1


def test_six_hour_all_comparisons_endpoints_subsets_and_counts(verifier):
    _, c, score, base = toy(verifier)
    locked = {name: {"threshold": 0.5} for name, _, _ in verifier.COMPARATORS}
    expected = verifier.six_hour_points(c, score, base, locked)
    assert len(expected) == 3 and len(expected["NEWS2>=5"]) == 3
    checks = verifier.Checks()
    verifier.check_six_hour(checks, c, score, base, locked, expected)
    assert checks.failures == 0
    expected["qSOFA>=2"]["window_48h"]["certain_onset_only"]["n_sepsis"] += 1
    verifier.check_six_hour(checks, c, score, base, locked, expected)
    assert checks.failures == 1


def replay(v):
    df, c, score, base = toy(v)
    records = []
    for i, pid in enumerate(["p1", "p2"]):
        sl = slice(c.starts[i], c.starts[i] + c.lengths[i])
        one = v.cohort(df.iloc[sl])
        rec = {"id": pid, "n_hours": 36, "onset": 30 if i == 0 else None,
               "risk": score[sl].tolist(), "news2": base.news2.iloc[sl].tolist(),
               "qsofa": base.qsofa.iloc[sl].tolist(), "py": {}}
        for key, sc, thr in [("balanced", score[sl], 0.5), ("base_news2_5", base.news2.iloc[sl], 5),
                             ("base_qsofa2", base.qsofa.iloc[sl], 2)]:
            rec["py"][key] = v.alert_record(one, sc, thr)
        records.append(rec)
    return df, c, score, base, {"patients": records, "presets": [{"key": "balanced", "threshold": 0.5}]}


def test_replay_checks_saved_scores_not_only_self_consistent_rounded_fixtures(verifier):
    df, c, score, base, export = replay(verifier)
    # A rounding-boundary change creates a firing absent from the actual saved score.
    score[0] = 0.49996
    export["patients"][0]["risk"][0] = 0.5
    one = verifier.cohort(df.iloc[:36])
    export["patients"][0]["py"]["balanced"] = verifier.alert_record(one, export["patients"][0]["risk"], 0.5)
    checks = verifier.Checks()
    verifier.check_replay(checks, df, c, score, base, export, expected_patients=2, expected_presets=1)
    assert checks.failures >= 1


def test_replay_baseline_and_patient_completeness(verifier):
    df, c, score, base, export = replay(verifier)
    checks = verifier.Checks()
    verifier.check_replay(checks, df, c, score, base, export, expected_patients=2, expected_presets=1)
    assert checks.failures == 0
    export["patients"][1]["news2"][0] = 9
    verifier.check_replay(checks, df, c, score, base, export, expected_patients=2, expected_presets=1)
    assert checks.failures >= 1


def test_rounding_cannot_silently_shift_control_firing_with_identical_counts(verifier):
    df, c, score, base, export = replay(verifier)
    score[40:42] = [0.49996, 0.6]
    export["patients"][1]["risk"][4:6] = [0.5, 0.6]
    # Both versions fire once on a control; summary-only parity would miss the shift.
    one = verifier.cohort(df.iloc[36:])
    assert verifier.alert_record(one, score[36:], 0.5) == export["patients"][1]["py"]["balanced"]
    checks = verifier.Checks()
    verifier.check_replay(checks, df, c, score, base, export, expected_patients=2, expected_presets=1)
    assert checks.failures == 1


def test_ci_tampering_and_missing_fields_fail(verifier):
    checks = verifier.Checks()
    verifier.compare(checks, "CI", {"ci95": [0.1, 0.2]}, {"ci95": [0.1, 0.3]})
    verifier.compare(checks, "missing", {"n_sepsis": 4}, {})
    assert checks.failures == 2


def test_a_validation_split_preserves_whole_patients_and_seed(verifier):
    df = pd.DataFrame({"pid": np.repeat(["A:one", "A:two", "A:three", "A:four"], 3)})
    cfg = {"primary_seed": 0, "val_frac": 0.5}
    selected = verifier.validation_frame(df, cfg)
    assert selected.pid.unique().tolist() == ["A:three", "A:four"]
    assert selected.groupby("pid").size().tolist() == [3, 3]


def test_a_validation_cutoff_tampering(verifier):
    _, c, score, base = toy(verifier)
    locked = {}
    for name, col, threshold in verifier.COMPARATORS:
        rate = verifier.M.alert_rate(c, base[col].to_numpy(), threshold, full_stay=True)
        cutoff = verifier.M.threshold_for_alert_rate(c, score, rate, full_stay=True)
        locked[name] = {"target_rate_A_val": rate, "threshold": cutoff,
                        "model_A_val": verifier.summary(c, score, cutoff)}
    checks = verifier.Checks()
    verifier.check_a_validation(checks, c, score, base, locked)
    assert checks.failures == 0
    locked["NEWS2>=5"]["threshold"] += 0.01
    verifier.check_a_validation(checks, c, score, base, locked)
    assert checks.failures >= 1
