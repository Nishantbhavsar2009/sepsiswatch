"""Bedside-score baselines computed from the same hourly vitals the model sees.

Limits (reported in the write-up): the dataset has no Glasgow Coma Scale / AVPU and no
supplemental-oxygen flag. So qSOFA can score at most 2 (RR>=22, SBP<=100) and NEWS2 treats
consciousness as normal and oxygen as room air. Missing values are carried forward (causal);
if never measured they score 0.
"""
from __future__ import annotations

import numpy as np


def _score(x, edges_scores):
    """Piecewise scoring helper: edges_scores = [(predicate, score), ...] applied in order."""
    out = np.zeros(len(x), dtype=np.int16)
    done = np.zeros(len(x), dtype=bool)
    ok = ~np.isnan(x)
    for pred, s in edges_scores:
        m = ok & ~done & pred(x)
        out[m] = s
        done |= m
    return out


def qsofa(resp, sbp):
    """qSOFA without mental status: +1 RR>=22, +1 SBP<=100."""
    r = (np.nan_to_num(resp, nan=0) >= 22).astype(np.int16)
    s = ((~np.isnan(sbp)) & (sbp <= 100)).astype(np.int16)
    return r + s


def news2(hr, resp, sbp, temp, spo2):
    """Royal College of Physicians NEWS2 (SpO2 scale 1), without consciousness / O2 supplementation."""
    # Measurement-resolution policy: charted whole-number vitals (HR, RR, SBP, SpO2) are rounded to integers and
    # temperature to 0.1 C, so the RCP bands (which are written for integers / 0.1 C) cover every value.
    hr, resp, sbp, spo2 = (np.round(np.asarray(a, dtype=float)) for a in (hr, resp, sbp, spo2))
    temp = np.round(np.asarray(temp, dtype=float), 1)
    rr = _score(resp, [(lambda x: x <= 8, 3), (lambda x: x <= 11, 1), (lambda x: x <= 20, 0),
                       (lambda x: x <= 24, 2), (lambda x: x >= 25, 3)])
    sp = _score(spo2, [(lambda x: x <= 91, 3), (lambda x: x <= 93, 2), (lambda x: x <= 95, 1),
                       (lambda x: x >= 96, 0)])
    sb = _score(sbp, [(lambda x: x <= 90, 3), (lambda x: x <= 100, 2), (lambda x: x <= 110, 1),
                      (lambda x: x <= 219, 0), (lambda x: x >= 220, 3)])
    pu = _score(hr, [(lambda x: x <= 40, 3), (lambda x: x <= 50, 1), (lambda x: x <= 90, 0),
                     (lambda x: x <= 110, 1), (lambda x: x <= 130, 2), (lambda x: x >= 131, 3)])
    tp = _score(temp, [(lambda x: x <= 35.0, 3), (lambda x: x <= 36.0, 1), (lambda x: x <= 38.0, 0),
                       (lambda x: x <= 39.0, 1), (lambda x: x >= 39.1, 2)])
    return rr + sp + sb + pu + tp
