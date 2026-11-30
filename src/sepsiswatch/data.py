"""Load the PhysioNet/CinC Challenge 2019 .psv files into one long DataFrame."""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

VITALS = ["HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp", "EtCO2"]
LABS = [
    "BaseExcess", "HCO3", "FiO2", "pH", "PaCO2", "SaO2", "AST", "BUN", "Alkalinephos", "Calcium",
    "Chloride", "Creatinine", "Bilirubin_direct", "Glucose", "Lactate", "Magnesium", "Phosphate",
    "Potassium", "Bilirubin_total", "TroponinI", "Hct", "Hgb", "PTT", "WBC", "Fibrinogen", "Platelets",
]
DYNAMIC = VITALS + LABS  # 34 time-varying measurements
STATIC = ["Age", "Gender", "HospAdmTime"]  # Unit1/Unit2 deliberately dropped (hospital-specific)


def load_set(directory: str | os.PathLike, hospital: str) -> pd.DataFrame:
    """Read every patient file in `directory`; adds `pid` (e.g. 'A:p000001'), `t` (0-based hour row)."""
    files = sorted(Path(directory).glob("p*.psv"))
    if not files:
        raise FileNotFoundError(f"no .psv files in {directory}")
    frames = []
    for f in files:
        df = pd.read_csv(f, sep="|")
        df["pid"] = f"{hospital}:{f.stem}"
        df["t"] = range(len(df))
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    for c in out.columns:
        if c not in ("pid",):
            out[c] = out[c].astype("float32") if c not in ("t",) else out[c]
    return out
