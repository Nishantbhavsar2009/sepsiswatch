"""Export replay data for the static web demo: held-out hospital-B patients scored by the saved model.

Patients are a seeded random draw (seed 7) filtered for presentation (30-120 h stays, 12 septic / 8 non-septic); the web app then opens on a selected illustrative case (disclosed on the page). Outcomes, including misses and false alarms, are shown as-is.
Usage: python scripts/export_demo.py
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
from sepsiswatch.names import pretty  # noqa: E402

SEED, N_SEPTIC, N_CONTROL = 7, 12, 8  # filters below: stay 30-120 h; septic onset >= 24 h
cfg = json.load(open(ROOT / "configs/default.json"))
res = json.load(open(ROOT / "results/results.json"))
df = pd.read_pickle(ROOT / "data/processed/setB.pkl")
X = add_features(df)
base = add_baselines(df)
coh = M.make_cohort(df["pid"].to_numpy(), df["t"].to_numpy(), df["SepsisLabel"].to_numpy())
pids = df["pid"].to_numpy()[coh.starts]
booster = lgb.Booster(model_file=str(ROOT / f"models/model_seed{cfg['primary_seed']}.txt"))
rng = np.random.default_rng(SEED)
ok_sep = np.flatnonzero((coh.onset >= 24) & (coh.lengths >= 30) & (coh.lengths <= 120))
ok_ctl = np.flatnonzero((coh.onset < 0) & (coh.lengths >= 30) & (coh.lengths <= 120))
chosen = list(rng.choice(ok_sep, N_SEPTIC, replace=False)) + list(rng.choice(ok_ctl, N_CONTROL, replace=False))
names = list(X.columns)
vit = {"hr": "HR", "rr": "Resp", "sbp": "SBP", "map": "MAP", "temp": "Temp", "spo2": "O2Sat", "lactate": "Lactate", "wbc": "WBC"}


def clean(a, nd=1):
    return [None if np.isnan(v) else round(float(v), nd) for v in a]


out = []
for i in chosen:
    s, n = coh.starts[i], coh.lengths[i]
    rows = slice(s, s + n)
    Xi = X.iloc[rows]
    contrib = booster.predict(Xi, pred_contrib=True)[:, :-1]
    risk = 1 / (1 + np.exp(-(contrib.sum(1) + booster.predict(Xi, pred_contrib=True)[:, -1])))
    drivers = []
    for h in range(n):
        top = np.argsort(-contrib[h])[:4]
        drivers.append([[pretty(names[j]), round(float(contrib[h, j]), 3),
                         None if np.isnan(Xi.iloc[h, j]) else round(float(Xi.iloc[h, j]), 1)] for j in top if contrib[h, j] > 0])
    rec = {"id": pids[i].split(":")[1], "n_hours": int(n), "onset": int(coh.onset[i]) if coh.onset[i] >= 0 else None,
           "age": float(df["Age"].iloc[s]), "sex": "F" if df["Gender"].iloc[s] == 0 else "M",
           "risk": [round(float(v), 4) for v in risk],
           "qsofa": base["qsofa"].iloc[rows].tolist(), "news2": base["news2"].iloc[rows].tolist(),
           "drivers": drivers}
    for k, c in vit.items():
        rec[k] = clean(Xi[c].to_numpy(), 2 if k in ("lactate",) else 1)  # carried-forward values
    out.append(rec)
# sanity: saved-model scores must equal the evaluation scores
sB = np.load(ROOT / "data/processed/primary_scores_B.npy")
i0 = chosen[0]
assert np.allclose(sB[coh.starts[i0]: coh.starts[i0] + coh.lengths[i0]], out[0]["risk"], atol=1e-3), "score mismatch"

presets = [{"key": "low", "label": "Low-noise", "threshold": res["budget_points"][0]["threshold"], "target": res["budget_points"][0]["target_A_val_rate"]},
           {"key": "balanced", "label": "Balanced", "threshold": res["budget_points"][1]["threshold"], "target": res["budget_points"][1]["target_A_val_rate"]},
           {"key": "sensitive", "label": "Sensitive", "threshold": res["budget_points"][2]["threshold"], "target": res["budget_points"][2]["target_A_val_rate"]},
           {"key": "news5", "label": "Matches NEWS2>=5 workload (threshold locked on hospital A)", "threshold": res["locked_matched_B"]["NEWS2>=5"]["threshold"], "target": None}]
# Python-computed scored alert accounting for every exported patient (JS parity test compares against this)
for rec, i in zip(out, chosen):
    sl = slice(coh.starts[i], coh.starts[i] + coh.lengths[i])
    one = M.make_cohort(df["pid"].to_numpy()[sl], df["t"].to_numpy()[sl], df["SepsisLabel"].to_numpy()[sl])
    rec["py"] = {}
    series = {pr["key"]: (np.array(rec["risk"]), pr["threshold"]) for pr in presets}
    series["base_qsofa2"] = (np.array(rec["qsofa"], dtype=float), 2)
    series["base_news2_5"] = (np.array(rec["news2"], dtype=float), 5)
    for k, (sc, th) in series.items():
        a = M.alerts(one, sc, th)
        rec["py"][k] = {"first_win": int(a.first_win[0]), "firings": int(a.firings[0]), "true_firings": int(a.true_firings[0])}
web = ROOT / "web/data"
web.mkdir(parents=True, exist_ok=True)
json.dump({"seed": SEED, "patients": out, "presets": presets}, open(web / "patients.json", "w"), separators=(",", ":"))
json.dump(res, open(web / "results.json", "w"), separators=(",", ":"))
print("exported", len(out), "patients;", (web / "patients.json").stat().st_size // 1024, "KB")
