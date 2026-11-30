"""Train on hospital A (patient-level train/val split), evaluate on A-val (internal) and hospital B (external).

Usage: python scripts/train_eval.py [--config configs/default.json]
Writes results/results.json and models/model_seed{primary}.txt
"""
import argparse
import json
import sys
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sepsiswatch import metrics as M  # noqa: E402
from sepsiswatch.features import add_baselines, add_features  # noqa: E402


def prep(h):
    df = pd.read_pickle(ROOT / "data/processed" / f"set{h}.pkl")
    X = add_features(df)
    base = add_baselines(df)
    coh = M.make_cohort(df["pid"].to_numpy(), df["t"].to_numpy(), df["SepsisLabel"].to_numpy())
    return df, X, base, coh


def subset(df, X, base, rows):
    d = df.iloc[rows]
    coh = M.make_cohort(d["pid"].to_numpy(), d["t"].to_numpy(), d["SepsisLabel"].to_numpy())
    return d, X.iloc[rows], base.iloc[rows], coh


def at_thr(coh, score, thr, boot=0, seed=0, window=48):
    a = M.alerts(coh, score, thr, window=window)
    out = M.summarize(coh, a)
    out["threshold"] = float(thr)
    out["sensitivity_min6h"] = M.summarize(coh, M.alerts(coh, score, thr, window=window, min_lead=6))["sensitivity_early"]
    out["false_alerts_fraction"] = out["false_alerts_per_100_patient_days"] / out["alerts_per_100_patient_days"]
    if boot:
        out["ci95"] = M.bootstrap(coh, a, boot, seed)
    return out


CARE_PROCESS = ["ICULOS", "HospAdmTime", "n_labs_measured"]


def best_utility_threshold(coh, score):
    grid = np.unique(np.quantile(score, np.linspace(0.80, 0.9995, 60)))
    best = max(grid, key=lambda th: M.utility(coh, (score >= th).astype(int))["utility_normalised"])
    return float(best)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "configs/default.json"))
    cfg = json.load(open(ap.parse_args().config))
    t0 = time.time()
    dfA, XA, baseA, cohA = prep("A")
    dfB, XB, baseB, cohB = prep("B")
    print(f"features ready {time.time()-t0:.0f}s  A={XA.shape} B={XB.shape}", flush=True)
    pids_A = dfA["pid"].unique()
    yB = dfB["SepsisLabel"].to_numpy()
    resB = {}
    per_seed = []
    for seed in cfg["seeds"]:
        rng = np.random.default_rng(seed)
        val_p = set(rng.choice(pids_A, int(len(pids_A) * cfg["val_frac"]), replace=False))
        is_val = dfA["pid"].isin(val_p).to_numpy()
        tr, va = np.flatnonzero(~is_val), np.flatnonzero(is_val)
        dTr, XTr, _, _ = subset(dfA, XA, baseA, tr)
        dVa, XVa, bVa, cVa = subset(dfA, XA, baseA, va)
        params = dict(cfg["lgbm"], random_state=seed)
        model = lgb.LGBMClassifier(**params)
        model.fit(XTr, dTr["SepsisLabel"], eval_set=[(XVa, dVa["SepsisLabel"])], eval_metric="auc",
                  callbacks=[lgb.early_stopping(cfg["early_stopping_rounds"], verbose=False)])
        sVa = model.predict_proba(XVa)[:, 1]
        sB = model.predict_proba(XB)[:, 1]
        rec = {"seed": seed, "best_iteration": int(model.best_iteration_),
               "auroc_hour_A_val": float(roc_auc_score(dVa["SepsisLabel"], sVa)),
               "auroc_hour_B_external": float(roc_auc_score(yB, sB)),
               "auprc_hour_B_external": float(average_precision_score(yB, sB))}
        # matched-alert-rate comparison on B (label-free threshold match)
        match = {}
        for name, col, k in [("NEWS2>=5", "news2", 5), ("NEWS2>=7", "news2", 7), ("qSOFA>=2", "qsofa", 2)]:
            sb = baseB[col].to_numpy()
            rate = M.alert_rate(cohB, sb, k, full_stay=True)  # label-free exposure: whole stays, no onset censoring
            thr = M.threshold_for_alert_rate(cohB, sB, rate, full_stay=True)
            match[name] = {"target_rate": rate, "model": at_thr(cohB, sB, thr)}
        rec["matched_B"] = match
        per_seed.append(rec)
        print(f"seed {seed}: iters={rec['best_iteration']} AUROC A-val {rec['auroc_hour_A_val']:.3f} B {rec['auroc_hour_B_external']:.3f}"
              f"  early-sens@NEWS2>=5-rate {match['NEWS2>=5']['model']['sensitivity_early']:.3f}", flush=True)
        if seed == cfg["primary_seed"]:
            model.booster_.save_model(str(ROOT / "models" / f"model_seed{seed}.txt"))
            primary = {"model": model, "sVa": sVa, "sB": sB, "cVa": cVa, "bVa": bVa, "dVa": dVa}

    P = primary
    cVa, cB, sVa, sB = P["cVa"], cohB, P["sVa"], P["sB"]
    boot, bseed = cfg["bootstrap_iters"], cfg["primary_seed"]
    res = {"config": cfg, "data": {
        "A_patients": int(len(cohA.starts)), "A_sepsis": int(cohA.septic.sum()),
        "B_patients": int(len(cohB.starts)), "B_sepsis": int(cohB.septic.sum()),
        "B_patient_days": float(cohB.patient_days), "A_val_patients": int(len(cVa.starts)),
        "A_val_sepsis": int(cVa.septic.sum()),
        "B_septic_labelled_from_first_row": int(sum(1 for i in np.flatnonzero(cohB.septic) if cohB.onset[i] == 6)),
        "B_onset_beyond_recorded_stay": int(((cohB.onset >= cohB.lengths) & cohB.septic).sum()),
        "B_prevalence": float(cohB.septic.mean())}, "per_seed": per_seed}
    # baselines at natural thresholds, on B and A-val
    res["baselines"] = {"B": {}, "A_val": {}}
    for name, col, k in [("NEWS2>=5", "news2", 5), ("NEWS2>=7", "news2", 7), ("qSOFA>=2", "qsofa", 2), ("qSOFA>=1", "qsofa", 1)]:
        res["baselines"]["B"][name] = at_thr(cohB, baseB[col].to_numpy(), k, boot, bseed)
        res["baselines"]["A_val"][name] = at_thr(cVa, P["bVa"][col].to_numpy(), k)
    # primary seed: matched-rate model operating points on B with CIs
    res["matched_primary_B"] = {}
    for name, v in per_seed[cfg["seeds"].index(cfg["primary_seed"])]["matched_B"].items():
        res["matched_primary_B"][name] = {"target_rate": v["target_rate"],
                                          "model": at_thr(cohB, sB, v["model"]["threshold"], boot, bseed)}
    # LOCKED external test: threshold matched to each baseline's alert rate on hospital-A validation (full stays), applied unchanged to B
    res["locked_matched_B"] = {}
    for name, col, k in [("NEWS2>=5", "news2", 5), ("NEWS2>=7", "news2", 7), ("qSOFA>=2", "qsofa", 2)]:
        rateA = M.alert_rate(cVa, P["bVa"][col].to_numpy(), k, full_stay=True)
        thr = M.threshold_for_alert_rate(cVa, sVa, rateA, full_stay=True)
        res["locked_matched_B"][name] = {"target_rate_A_val": rateA, "threshold": thr,
                                         "model_B": at_thr(cohB, sB, thr, boot, bseed), "model_A_val": at_thr(cVa, sVa, thr)}
    # budget operating points chosen on A-val, applied unchanged to B
    res["budget_points"] = []
    for bud in cfg["budgets_per_100_patient_days"]:
        thr = M.threshold_for_alert_rate(cVa, sVa, bud)
        res["budget_points"].append({"target_A_val_rate": bud, "threshold": thr,
                                     "A_val": at_thr(cVa, sVa, thr), "B": at_thr(cohB, sB, thr, boot, bseed)})
    # window sensitivity (alert thresholds fixed at the NEWS2>=5-matched point)
    thr5 = res["matched_primary_B"]["NEWS2>=5"]["model"]["threshold"]
    res["window_sensitivity_B"] = {str(w): {
        "model_at_NEWS2>=5_rate": at_thr(cohB, sB, thr5, window=w),
        "NEWS2>=5": at_thr(cohB, baseB["news2"].to_numpy(), 5, window=w),
        "qSOFA>=2": at_thr(cohB, baseB["qsofa"].to_numpy(), 2, window=w)} for w in (12, 24, 48)}
    # ablation: drop time-in-stay / care-process proxies (and all "hours since measured" features)
    drop = [c for c in XA.columns if c in CARE_PROCESS or c.endswith("_age")]
    keep = [c for c in XA.columns if c not in drop]
    rng = np.random.default_rng(cfg["primary_seed"])
    val_p = set(rng.choice(pids_A, int(len(pids_A) * cfg["val_frac"]), replace=False))
    is_val = dfA["pid"].isin(val_p).to_numpy()
    m2 = lgb.LGBMClassifier(**dict(cfg["lgbm"], random_state=cfg["primary_seed"]))
    m2.fit(XA.loc[~is_val, keep], dfA.loc[~is_val, "SepsisLabel"], eval_set=[(XA.loc[is_val, keep], dfA.loc[is_val, "SepsisLabel"])],
           eval_metric="auc", callbacks=[lgb.early_stopping(cfg["early_stopping_rounds"], verbose=False)])
    sB2 = m2.predict_proba(XB[keep])[:, 1]
    rate5 = res["matched_primary_B"]["NEWS2>=5"]["target_rate"]  # full-stay rate
    res["ablation_no_care_process_features"] = {
        "dropped": drop[:3] + ["...(all *_age)"], "n_features": len(keep),
        "auroc_hour_B_external": float(roc_auc_score(yB, sB2)),
        "matched_NEWS2>=5": at_thr(cohB, sB2, M.threshold_for_alert_rate(cohB, sB2, rate5, full_stay=True))}
    # curve for the UI: sensitivity vs alert rate on B
    curve = []
    for thr in np.unique(np.quantile(sB, np.linspace(0.80, 0.9995, 40))):
        s = at_thr(cohB, sB, thr)
        curve.append({k: s[k] for k in ("threshold", "sensitivity_early", "alerts_per_100_patient_days", "median_lead_h", "alerts_per_early_catch")})
    res["curve_B"] = curve
    # utility: threshold picked on A-val only
    ut = best_utility_threshold(cVa, sVa)
    res["utility"] = {"threshold_from_A_val": ut,
                      "model_B": M.utility(cB, (sB >= ut).astype(int)),
                      "model_A_val": M.utility(cVa, (sVa >= ut).astype(int)),
                      "note": "our re-implementation of the CinC-2019 utility, not the official scorer; 0 = never alert, 1 = ideal"}
    res["utility"]["baselines_B"] = {n: M.utility(cB, (baseB[c].to_numpy() >= k).astype(int))
                                     for n, c, k in [("NEWS2>=5", "news2", 5), ("NEWS2>=7", "news2", 7), ("qSOFA>=2", "qsofa", 2)]}
    # seed stability on the headline comparison
    def agg(key, getter):
        v = np.array([getter(r) for r in per_seed])
        return {"mean": float(np.nanmean(v)), "sd": float(np.nanstd(v)), "values": [float(x) for x in v]}
    res["seed_summary"] = {
        "auroc_hour_B_external": agg("a", lambda r: r["auroc_hour_B_external"]),
        "sens_early_at_NEWS2>=5_rate": agg("a", lambda r: r["matched_B"]["NEWS2>=5"]["model"]["sensitivity_early"]),
        "median_lead_h_at_NEWS2>=5_rate": agg("a", lambda r: r["matched_B"]["NEWS2>=5"]["model"]["median_lead_h"]),
    }
    imp = pd.Series(P["model"].booster_.feature_importance("gain"), index=P["model"].booster_.feature_name())
    res["top_features_gain"] = {k: float(v) for k, v in imp.sort_values(ascending=False).head(15).items()}
    (ROOT / "results").mkdir(exist_ok=True)
    json.dump(res, open(ROOT / "results/results.json", "w"), indent=2)
    np.save(ROOT / "data/processed/primary_scores_B.npy", sB)
    print("done", f"{time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
