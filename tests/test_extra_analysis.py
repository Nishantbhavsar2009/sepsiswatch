"""Small synthetic checks for the paired external-hospital analysis."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sepsiswatch import metrics as M

ROOT = Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location("extra_analysis", ROOT / "scripts/extra_analysis.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_import_has_no_artifact_reads_or_writes(tmp_path):
    # Import a copy with no results/data at all. Importing must need only src/.
    (tmp_path / "scripts").mkdir()
    shutil.copy(ROOT / "scripts/extra_analysis.py", tmp_path / "scripts/extra_analysis.py")
    (tmp_path / "src").symlink_to(ROOT / "src", target_is_directory=True)
    result = subprocess.run(
        [sys.executable, "-c", "import scripts.extra_analysis"],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert not (tmp_path / "results").exists()
    assert not (tmp_path / "web").exists()


def test_six_hour_window_includes_both_boundaries():
    # Independent patients avoid a preceding alert suppressing a boundary firing.
    n = 80
    pid = np.repeat(np.arange(4), n)
    t = np.tile(np.arange(n), 4)
    labels = np.zeros(4 * n)
    score = np.zeros(4 * n)
    for i, lead in enumerate([48, 6, 49, 5]):
        labels[i * n + 54:(i + 1) * n] = 1  # inferred onset 60
        score[i * n + 60 - lead] = 1
    c = M.make_cohort(pid, t, labels)
    a = M.alerts(c, score, .5, min_lead=6)
    assert a.first_win.tolist() == [12, 54, -1, -1]
    assert a.firings.tolist() == [1, 1, 1, 1]
    assert a.true_firings.tolist() == [1, 1, 0, 0]


def _cohort():
    lengths = [20, 20, 20, 20]
    pid = np.repeat(np.arange(4), lengths)
    t = np.concatenate([np.arange(n) for n in lengths])
    labels = np.zeros(sum(lengths))
    labels[:20] = 1          # first-row positive: onset 6
    labels[20 + 14:40] = 1  # onset 20, beyond final recorded hour 19
    labels[40 + 5:60] = 1   # reliable inferred onset 11
    # fourth patient is a retained control
    return M.make_cohort(pid, t, labels)


def test_subset_pairing_determinism_and_input_preservation():
    module = _module()
    c = _cohort()
    score = np.tile(np.array([1.] + [0.] * 19), 4)
    # All comparators give identical threshold crossings to the model.
    base = pd.DataFrame({"news2": score * 7, "qsofa": score * 2})
    res = {"locked_matched_B": {k: {"threshold": .5}
           for k in ("NEWS2>=5", "NEWS2>=7", "qSOFA>=2")}}
    score_before, base_before = score.copy(), base.copy(deep=True)
    res_before = {"locked_matched_B": {k: dict(v) for k, v in res["locked_matched_B"].items()}}
    onset_before = c.onset.copy()
    out = module.build_analysis(c, score, base, res, n_boot=25, seed=7)
    assert out == module.build_analysis(c, score, base, res, n_boot=25, seed=7)
    assert out["uncertain_onset_septic_excluded"] == 2
    for comparator in ("NEWS2>=5", "NEWS2>=7", "qSOFA>=2"):
        for endpoint in ("warning_ge_6h", "window_48h"):
            all_patients = out[comparator][endpoint]["all_patients"]
            subset = out[comparator][endpoint]["certain_onset_only"]
            assert (all_patients["n_patients"], all_patients["n_sepsis"]) == (4, 3)
            assert (subset["n_patients"], subset["n_sepsis"]) == (2, 1)
            for row in (all_patients, subset):
                assert row["sensitivity_difference"] == 0
                assert row["sensitivity_difference_ci95"] == [0., 0.]
                assert row["alert_rate_difference"] == 0
                assert row["alert_rate_difference_ci95"] == [0., 0.]
    np.testing.assert_array_equal(score, score_before)
    np.testing.assert_array_equal(c.onset, onset_before)
    pd.testing.assert_frame_equal(base, base_before)
    assert res == res_before
