import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sepsiswatch import metrics as M  # noqa: E402
from sepsiswatch.baselines import news2, qsofa  # noqa: E402
from sepsiswatch.data import DYNAMIC, STATIC  # noqa: E402
from sepsiswatch.features import add_features  # noqa: E402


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


def test_prepare_data_creates_processed_dir():
    src = (Path(__file__).resolve().parents[1] / "scripts/prepare_data.py").read_text()
    assert 'mkdir(parents=True, exist_ok=True)' in src and "data/processed" in src
