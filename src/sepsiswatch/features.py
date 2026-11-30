"""Causal feature construction: every feature at hour t uses only rows <= t of the same patient."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .baselines import news2, qsofa
from .data import DYNAMIC, STATIC, VITALS

ROLL_VARS = ["HR", "O2Sat", "Temp", "SBP", "MAP", "Resp"]
ROLL_WINDOW = 6


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Return a feature frame aligned row-for-row with `df` (which must be grouped by pid, ordered by t)."""
    g = df.groupby("pid", sort=False)
    ff = g[DYNAMIC].ffill()  # last observation carried forward (causal)
    feats = {}
    for c in DYNAMIC:
        feats[c] = ff[c].to_numpy(dtype="float32")
    # hours since each variable was last measured (NaN-free: large value if never)
    for c in DYNAMIC:
        obs = df[c].notna()
        last_t = df["t"].where(obs)
        last_t = last_t.groupby(df["pid"], sort=False).ffill()
        feats[f"{c}_age"] = (df["t"] - last_t).fillna(999).to_numpy(dtype="float32")
    ffd = pd.DataFrame(feats, index=df.index)
    ffd["pid"] = df["pid"].to_numpy()
    gg = ffd.groupby("pid", sort=False)
    for c in ROLL_VARS:
        stack = np.stack([gg[c].shift(k).to_numpy(dtype="float32") for k in range(ROLL_WINDOW)])
        with np.errstate(all="ignore"):
            ffd[f"{c}_mean6"] = np.nanmean(stack, axis=0)
            ffd[f"{c}_min6"] = np.nanmin(stack, axis=0)
            ffd[f"{c}_max6"] = np.nanmax(stack, axis=0)
        ffd[f"{c}_d6"] = (ffd[c] - gg[c].shift(ROLL_WINDOW)).astype("float32")
    ffd["shock_index"] = (ffd["HR"] / ffd["SBP"]).astype("float32")
    ffd["n_labs_measured"] = df[DYNAMIC[len(VITALS):]].notna().groupby(df["pid"], sort=False).cumsum().sum(axis=1).astype("float32")
    for c in STATIC:
        ffd[c] = df[c].to_numpy(dtype="float32")
    ffd["ICULOS"] = df["t"].to_numpy(dtype="float32")
    return ffd.drop(columns="pid")


def add_baselines(df: pd.DataFrame) -> pd.DataFrame:
    """Hourly qSOFA / NEWS2 using carried-forward vitals."""
    ff = df.groupby("pid", sort=False)[["HR", "O2Sat", "Temp", "SBP", "Resp"]].ffill()
    out = pd.DataFrame(index=df.index)
    out["qsofa"] = qsofa(ff["Resp"].to_numpy(), ff["SBP"].to_numpy())
    out["news2"] = news2(ff["HR"].to_numpy(), ff["Resp"].to_numpy(), ff["SBP"].to_numpy(),
                         ff["Temp"].to_numpy(), ff["O2Sat"].to_numpy())
    return out
