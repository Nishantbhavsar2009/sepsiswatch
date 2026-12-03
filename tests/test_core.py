import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sepsiswatch import metrics as M  # noqa: E402
from sepsiswatch.baselines import news2, qsofa  # noqa: E402
from sepsiswatch.data import DYNAMIC, LABS, STATIC  # noqa: E402
from sepsiswatch.features import add_features  # noqa: E402
from sepsiswatch.names import pretty  # noqa: E402


def test_qsofa_news2_known_values():
    nan = np.nan
    assert list(qsofa(np.array([22, 20, nan]), np.array([100, 120, nan]))) == [2, 0, 0]
    # normal vitals -> 0
    z = news2(np.array([70.0]), np.array([16.0]), np.array([120.0]), np.array([37.0]), np.array([98.0]))
    assert z[0] == 0
    # RR 25 (3) + SpO2 90 (3) + SBP 85 (3) + HR 135 (3) + Temp 39.5 (2) = 14
    w = news2(np.array([135.0]), np.array([25.0]), np.array([85.0]), np.array([39.5]), np.array([90.0]))
    assert w[0] == 14


def _toy(n=30, seed=0):
    rng = np.random.default_rng(seed)
    d = {c: rng.normal(size=n).astype("float32") for c in DYNAMIC}
    d.update({c: np.full(n, 60.0, dtype="float32") for c in STATIC})
    df = pd.DataFrame(d)
    df.loc[rng.random(n) < 0.5, DYNAMIC[:10]] = np.nan
    df["pid"] = "A:p1"
    df["t"] = np.arange(n)
    return df


def test_features_are_causal():
    df = _toy()
    f1 = add_features(df)
    df2 = df.copy()
    df2.loc[df2.t >= 20, DYNAMIC] = 999.0  # change the future only
    f2 = add_features(df2)
    pd.testing.assert_frame_equal(f1.iloc[:20], f2.iloc[:20])


def test_lab_value_count_counts_recorded_cells_not_orders():
    df = _toy(n=5)
    df[DYNAMIC] = 80.0
    df[LABS] = np.nan
    df["pid"] = ["A:p1"] * 4 + ["A:p2"]
    df["t"] = [0, 1, 2, 3, 0]
    # Two results in one hour count twice; missing/forward-filled values do not.
    df.loc[0, ["Lactate", "WBC"]] = [2.0, 10.0]
    df.loc[2, "Lactate"] = 2.0  # another recorded cell, even with the same value
    df.loc[4, "WBC"] = 10.0
    assert add_features(df)["n_labs_measured"].tolist() == [2, 2, 3, 3, 1]
    assert pretty("n_labs_measured") == "Lab values recorded so far"


def test_exported_lab_drivers_describe_recorded_values():
    path = Path(__file__).resolve().parents[1] / "web/data/patients.json"
    data = json.loads(path.read_text())
    labels = [name for patient in data["patients"] for hour in patient["drivers"]
              for name, contribution, value in hour]
    assert "Lab tests ordered so far" not in labels
    assert "Lab values recorded so far" in labels


def test_onset_lead_and_window():
    pid = np.array(["a"] * 100 + ["b"] * 24)
    t = np.r_[np.arange(100), np.arange(24)]
    label = np.zeros(124)
    label[60:100] = 1  # patient a: first label 60 -> onset 66
    c = M.make_cohort(pid, t, label)
    assert list(c.onset) == [66, -1]
    assert list(c.observed_hours) == [67, 24]
    score = np.zeros(124)
    score[5] = 1.0  # too early for a (66-48=18) -> false alert
    score[50] = 1.0  # inside window, lead 16
    score[80] = 1.0  # after onset -> unobserved, ignored
    score[100 + 3] = 1.0  # false alert for b
    a = M.alerts(c, score, 0.5)
    s = M.summarize(c, a)
    assert list(a.firings) == [2, 1]
    assert s["sensitivity_early"] == 1.0 and s["median_lead_h"] == 16
    assert abs(s["alerts_per_100_patient_days"] - 3 / ((67 + 24) / 24) * 100) < 1e-9
    assert abs(s["false_alerts_per_100_patient_days"] - 2 / ((67 + 24) / 24) * 100) < 1e-9


def test_refractory_period():
    c = M.make_cohort(np.array(["a"] * 60), np.arange(60), np.zeros(60))
    a = M.alerts(c, np.ones(60), 0.5, refractory=24)
    assert a.firings[0] == 3  # hours 0, 24, 48


def test_utility_bounds():
    pid = np.array(["a"] * 30)
    t = np.arange(30)
    label = np.zeros(30)
    label[14:] = 1  # onset 20
    c = M.make_cohort(pid, t, label)
    none = M.utility(c, np.zeros(30))["utility_normalised"]
    allp = M.utility(c, np.ones(30))["utility_normalised"]
    assert abs(none) < 1e-9 and 0 < allp <= 1.0


def test_threshold_matching_label_free():
    pid = np.repeat(np.arange(50), 24)
    t = np.tile(np.arange(24), 50)
    c = M.make_cohort(pid, t, np.zeros(len(t)))
    score = np.random.default_rng(0).random(len(t))
    thr = M.threshold_for_alert_rate(c, score, 50.0)
    assert M.alert_rate(c, score, thr) <= 50.0
    assert M.alert_rate(c, score, 0.0) > 50.0


def test_news2_fractional_values_not_scored_normal():
    # review finding: values between integer bands used to score 0
    z = news2(np.array([130.5]), np.array([24.5]), np.array([120.0]), np.array([39.05]), np.array([95.5]))
    # HR 130.5->130 (2)... rounding: 130.5 rounds to 130 (banker's) -> 2; RR 24.5->24 (2); SpO2 95.5->96 (0); temp 39.05->39.0 (1)
    assert z[0] >= 4
    for hr in np.arange(30, 200, 0.5):
        assert news2(np.array([hr]), np.array([16.0]), np.array([120.0]), np.array([37.0]), np.array([98.0]))[0] >= (0 if 51 <= round(hr) <= 90 else 1)
    for rr in np.arange(5, 40, 0.5):
        r = news2(np.array([70.0]), np.array([rr]), np.array([120.0]), np.array([37.0]), np.array([98.0]))[0]
        assert (r == 0) == (12 <= round(rr) <= 20)
    for sp in np.arange(80, 100, 0.5):
        r = news2(np.array([70.0]), np.array([16.0]), np.array([120.0]), np.array([37.0]), np.array([sp]))[0]
        assert (r == 0) == (round(sp) >= 96)
    for sb in np.arange(60, 260, 0.5):
        r = news2(np.array([70.0]), np.array([16.0]), np.array([sb]), np.array([37.0]), np.array([98.0]))[0]
        assert (r == 0) == (111 <= round(sb) <= 219)
    for tp in np.arange(33, 41, 0.05):
        r = news2(np.array([70.0]), np.array([16.0]), np.array([120.0]), np.array([tp]), np.array([98.0]))[0]
        assert (r == 0) == (36.1 <= round(tp, 1) <= 38.0)


def test_label_free_matching_ignores_labels():
    pid = np.repeat(np.arange(40), 30)
    t = np.tile(np.arange(30), 40)
    score = np.random.default_rng(1).random(len(t))
    lab0 = np.zeros(len(t))
    lab1 = lab0.copy()
    lab1[::30 * 3] = 1  # some septic patients
    c0, c1 = M.make_cohort(pid, t, lab0), M.make_cohort(pid, t, lab1)
    assert M.threshold_for_alert_rate(c0, score, 40.0, full_stay=True) == M.threshold_for_alert_rate(c1, score, 40.0, full_stay=True)


def test_prepare_data_creates_processed_dir(tmp_path):
    """Behavioural fresh-checkout test: tiny raw dirs, no data/processed beforehand."""
    import subprocess
    head = "HR|O2Sat|Temp|SBP|MAP|DBP|Resp|EtCO2|BaseExcess|HCO3|FiO2|pH|PaCO2|SaO2|AST|BUN|Alkalinephos|Calcium|Chloride|Creatinine|Bilirubin_direct|Glucose|Lactate|Magnesium|Phosphate|Potassium|Bilirubin_total|TroponinI|Hct|Hgb|PTT|WBC|Fibrinogen|Platelets|Age|Gender|Unit1|Unit2|HospAdmTime|ICULOS|SepsisLabel\n"
    rows = head + "|".join(["80"] * 41) + "\n"
    for h in ("A", "B"):
        d = tmp_path / "data/raw" / f"set{h}"
        d.mkdir(parents=True)
        (d / "p000001.psv").write_text(rows)
    script = Path(__file__).resolve().parents[1] / "scripts/prepare_data.py"
    r = subprocess.run([sys.executable, str(script), "--root", str(tmp_path), "--skip-count-check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "data/processed/setA.pkl").exists() and (tmp_path / "data/processed/setB.pkl").exists()


def _reference_utility(labels, predictions, dt_early=-12, dt_optimal=-6, dt_late=3.0, max_u_tp=1, min_u_fn=-2, u_fp=-0.05, u_tn=0):
    """Independent loop-based transcription of the published PhysioNet/CinC 2019 per-patient utility
    (physionetchallenges/evaluation-2019, compute_prediction_utility), written by hand for this test."""
    septic = bool(np.any(labels))
    t_sepsis = int(np.argmax(labels)) - dt_optimal if septic else float("inf")
    m1 = max_u_tp / (dt_optimal - dt_early); b1 = -m1 * dt_early
    m2 = -max_u_tp / (dt_late - dt_optimal); b2 = -m2 * dt_late
    m3 = min_u_fn / (dt_late - dt_optimal); b3 = -m3 * dt_optimal
    u = np.zeros(len(labels))
    for t in range(len(labels)):
        if t <= t_sepsis + dt_late:
            if septic and predictions[t]:
                if t <= t_sepsis + dt_optimal:
                    u[t] = max(m1 * (t - t_sepsis) + b1, u_fp)
                else:
                    u[t] = m2 * (t - t_sepsis) + b2
            elif not septic and predictions[t]:
                u[t] = u_fp
            elif septic and not predictions[t]:
                if t <= t_sepsis + dt_optimal:
                    u[t] = 0
                else:
                    u[t] = m3 * (t - t_sepsis) + b3
    return u.sum()


def test_utility_matches_reference_implementation_on_random_patients():
    rng = np.random.default_rng(123)
    for i in range(60):
        n = int(rng.integers(20, 80))
        lab = np.zeros(n)
        if i % 3:
            lab[int(rng.integers(0, n - 1)):] = 1
        pred = (rng.random(n) < rng.choice([0.0, 0.05, 0.3, 0.7, 1.0])).astype(int)
        coh = M.make_cohort(np.array(["p"] * n), np.arange(n), lab)
        assert abs(M.utility(coh, pred)["utility_raw"] - _reference_utility(lab, pred)) < 1e-9


@pytest.mark.parametrize("hours, raw, normalised", [
    ([], -10.0, 0.0),                         # missed: nine FN penalties sum to -10
    ([0], -10.05, -1 / 350),                  # very early alert: extra -0.05
    ([14], -9.0, 2 / 35),                     # optimal hour: reward 1, no FN penalty
    ([20], -25 / 3, 2 / 21),                  # at onset: replaces -4/3 with +1/3
    ([23], -8.0, 4 / 35),                     # latest scored hour: replaces -2 with 0
    ([24], -10.0, 0.0),                       # after the utility window: no value
    (list(range(8, 24)), 7.5, 1.0),           # ideal: triangular rewards sum to 7.5
    (list(range(30)), 7.1, 171 / 175),        # always on: eight extra early penalties
])
def test_utility_numerical_timing_fixtures(hours, raw, normalised):
    """Fixed values from the official scorer's default piecewise equations.

    Source (inspected 2026-12-02): https://github.com/physionetchallenges/
    evaluation-2019/blob/master/evaluate_sepsis_score.py, compute_prediction_utility.
    First positive label at 14 => inferred onset 20. Never-alert = -10,
    ideal = 7.5; normalization denominator = 17.5. No scorer code is vendored.
    """
    label, pred = np.zeros(30), np.zeros(30)
    label[14:] = 1
    pred[hours] = 1
    c = M.make_cohort(np.repeat("p", 30), np.arange(30), label)
    got = M.utility(c, pred)
    assert got["utility_raw"] == pytest.approx(raw)
    assert got["utility_normalised"] == pytest.approx(normalised)


def test_utility_official_documented_example_and_nonseptic_normalization():
    # The example printed in compute_prediction_utility's own documentation.
    c = M.make_cohort(np.repeat("p", 6), np.arange(6), np.array([0, 0, 0, 0, 1, 1]))
    assert M.utility(c, np.array([0, 0, 1, 1, 1, 1]))["utility_raw"] == pytest.approx(3.388888888888889)
    control = M.make_cohort(np.repeat("c", 30), np.arange(30), np.zeros(30))
    got = M.utility(control, np.ones(30))
    assert got["utility_raw"] == pytest.approx(-1.5)
    assert np.isnan(got["utility_normalised"])
