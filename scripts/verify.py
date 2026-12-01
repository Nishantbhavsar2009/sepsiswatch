"""Read-only verification of the shipped artifacts (no training, no writes).

Rebuilds hospital-B features from data/processed, scores them with the shipped model (models/model_seed0.txt) and checks:
  1. scores equal the cached evaluation scores,
  2. the locked-threshold headline numbers in results/results.json are reproduced,
  3. the web copy of results equals results/results.json.
Usage: python scripts/verify.py   (needs data/processed/setB.pkl and results/results.json)
"""
import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sepsiswatch import metrics as M  # noqa: E402
from sepsiswatch.features import add_baselines, add_features  # noqa: E402

res = json.load(open(ROOT / "results/results.json"))
df = pd.read_pickle(ROOT / "data/processed/setB.pkl")
X, base = add_features(df), add_baselines(df)
c = M.make_cohort(df["pid"].to_numpy(), df["t"].to_numpy(), df["SepsisLabel"].to_numpy())
booster = lgb.Booster(model_file=str(ROOT / "models/model_seed0.txt"))
score = booster.predict(X)
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += 0 if ok else 1
    print(("PASS " if ok else "FAIL ") + name + (f"  {detail}" if detail else ""))


cached = np.load(ROOT / "data/processed/primary_scores_B.npy")
check("shipped model reproduces cached hospital-B scores", np.allclose(score, cached, atol=1e-9), f"max abs diff {np.abs(score - cached).max():.2e}")
for name, col, k in [("NEWS2>=5", "news2", 5), ("NEWS2>=7", "news2", 7), ("qSOFA>=2", "qsofa", 2)]:
    thr = res["locked_matched_B"][name]["threshold"]
    m = M.summarize(c, M.alerts(c, score, thr))
    b = M.summarize(c, M.alerts(c, base[col].to_numpy(), k))
    ref_m, ref_b = res["locked_matched_B"][name]["model_B"], res["baselines"]["B"][name]
    check(f"locked model vs {name}: sensitivity {m['sensitivity_early']:.3f} (stored {ref_m['sensitivity_early']:.3f}), "
          f"{m['alerts_per_100_patient_days']:.1f} alerts/100pd", abs(m["sensitivity_early"] - ref_m["sensitivity_early"]) < 1e-9
          and abs(m["alerts_per_100_patient_days"] - ref_m["alerts_per_100_patient_days"]) < 1e-9)
    check(f"baseline {name}: sensitivity {b['sensitivity_early']:.3f} (stored {ref_b['sensitivity_early']:.3f})",
          abs(b["sensitivity_early"] - ref_b["sensitivity_early"]) < 1e-9)
web = ROOT / "web/data/results.json"
if web.exists():
    check("web/data/results.json equals results/results.json", json.load(open(web)) == res)
print("ALL CHECKS PASSED" if not fails else f"{fails} CHECK(S) FAILED")
sys.exit(1 if fails else 0)
