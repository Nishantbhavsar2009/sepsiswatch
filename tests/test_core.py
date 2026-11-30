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
