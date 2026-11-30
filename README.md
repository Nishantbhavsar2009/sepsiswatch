# SepsisWatch

**An early sepsis warning model for ICU patients, judged the way a hospital would judge it: against qSOFA and NEWS2, on a hospital it never saw, in alerts per 100 patient-days and hours of warning.**

- Live demo (no install, plays on load): see the link in SUBMISSION_PACKAGE.md / repo "About"
- Built for the *AI for Medicine* student hackathon. **Research prototype, not a medical device. No claim of clinical validity.**

> Built with Claude Code and Codex; the team reviewed, directed and tested all code.

## What it does

A LightGBM model reads each ICU patient's hourly vitals and labs (carried forward, with 6-hour trends and "hours since measured") and emits a risk score every hour. The web demo replays held-out patients hour by hour (risk curve, top drivers, qSOFA and NEWS2 side by side, outcome revealed only at the end) and shows the false-alarm cost next to every alert setting.

## Evaluation (all numbers from `results/results.json`)

Train on hospital A (PhysioNet/CinC 2019 set A, 20,336 patients, 80/20 patient-level split for early stopping and thresholds). **Test on hospital B (20,000 patients, 1,142 septic, 31,631 observed patient-days), never used for training or tuning.**

Rules (identical for model and baselines): onset = first septic label hour + 6 h; septic patients observed up to onset; an alert re-fires only after 24 h; *early catch* = alert within 48 h before onset; alerts earlier than that count as false alerts.

| Hospital B, same alert burden | Septic caught early (95% CI) | Alerts / 100 patient-days | Alerts per early catch |
|---|---|---|---|
| **SepsisWatch**, matched to NEWS2 >= 5 | **80.6%** (78 to 83) | 49.1 | 16.9 |
| NEWS2 >= 5 | 68.3% (65 to 71) | 49.1 | 19.9 |
| **SepsisWatch**, matched to NEWS2 >= 7 | **55.3%** (53 to 58) | 17.5 | 8.8 |
| NEWS2 >= 7 | 37.1% (34 to 40) | 17.5 | 13.1 |
| **SepsisWatch**, matched to qSOFA >= 2 | **58.5%** (56 to 61) | 19.6 | 9.3 |
| qSOFA >= 2 | 31.3% (29 to 34) | 19.6 | 17.3 |

- Hour-level AUROC on hospital B: 0.782 +/- 0.004 over 5 seeds (internal validation 0.836, so there is a real external drop).
- With a stricter 12 h window: 51% (SepsisWatch) vs 41% (NEWS2 >= 5) vs 17% (qSOFA >= 2).
- Thresholds fixed on hospital-A validation transfer imperfectly: a threshold giving 10 alerts/100 patient-days on A gave 6.0 on B, catching 32% (vs 48% on A). Local recalibration would be required.
- Ablation without time-in-stay, lab-ordering and "hours since measured" features: AUROC 0.759, 78.6% at NEWS2 >= 5 burden.
- Normalised CinC-2019 utility (our re-implementation, not the official scorer): 0.286 vs 0.049 (NEWS2 >= 5). Modest in absolute terms.
- qSOFA/NEWS2 are computed without consciousness and oxygen items (not in the data), so they are weaker than bedside versions.

## Reproduce

```
uv venv --python 3.12 .venv && uv pip install -r requirements.txt   # or pip
sh scripts/download_data.sh            # ~40k small files from PhysioNet (open access)
.venv/bin/python scripts/prepare_data.py
.venv/bin/python scripts/train_eval.py # ~40 s on a laptop; writes results/results.json, models/
.venv/bin/python scripts/export_demo.py
.venv/bin/python -m pytest -q tests
cd web && python3 -m http.server 8000  # open http://localhost:8000
```

Seeds (0-4) and every hyper-parameter are in `configs/default.json`; the primary seed (0) was fixed before looking at hospital B. `requirements.lock.txt` pins the environment used.

## Layout

`src/sepsiswatch/` data loading, causal features, qSOFA/NEWS2, metrics (numba kernel) · `scripts/` pipeline · `tests/` unit tests (feature causality, scores, alert accounting) · `web/` static demo (vanilla JS, SVG, precomputed JSON) · `results/` evaluation output · `models/` trained model.

## Limitations

Retrospective, two US hospital systems, ICU only; label is rule-derived (Sepsis-3 style), not clinician adjudicated; no fairness audit; web demo replays precomputed scores (no live inference, no user data entered); no prospective or workflow study. See the Method tab and SUBMISSION_PACKAGE.md.

## Data and credits

PhysioNet/Computing in Cardiology Challenge 2019 (Reyna et al., *Crit Care Med* 2020), https://physionet.org/content/challenge-2019/1.0.0/, open data under the ODbL / CC BY 4.0 terms on that page. Raw data is not committed. Model: LightGBM. Baselines: qSOFA (Sepsis-3), NEWS2 (Royal College of Physicians), re-implemented from published rules. All code was written during the hackathon.
