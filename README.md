# SepsisWatch

**An early sepsis warning model for ICU patients, judged the way a hospital would judge it: against qSOFA and NEWS2, on a hospital it never saw, in alerts per 100 patient-days and hours of warning.**

- Live demo (no install, plays on load): https://sepsiswatch.vercel.app
- Built for the *AI for Medicine* student hackathon.

> **NOT FOR CLINICAL USE.** Research prototype, not a medical device. No claim of clinical validity. Nothing here should guide patient care.

![SepsisWatch replay: model alert 7 h before sepsis onset, with qSOFA and NEWS2 on the same timeline](gallery/1-replay-alert-before-onset.png)

> Built with Claude Code and Codex; the team reviewed, directed and tested all code. (Claude Code built the project; Codex did an independent review, see `REVIEW.md`.)

## What it does

A LightGBM model reads each ICU patient's hourly vitals and labs (carried forward, with 6-hour trends and "hours since measured") and emits a risk score every hour. The web demo replays held-out patients hour by hour (risk curve, top drivers, qSOFA and NEWS2 side by side, outcome revealed only at the end). Replay patients are a seeded random draw filtered to 30-120 h stays (12 septic, 8 non-septic; septic onset >= 24 h), and the opening patient is a selected illustrative case. Next to every alert setting the demo shows the false-alarm cost across all 20,000 held-out patients. The evidence is that full evaluation, not the replay.

## Evaluation (all numbers from `results/results.json`)

**The benchmark in plain words.** qSOFA and NEWS2 are simple bedside scores hospitals already use to flag deteriorating patients. Any warning system can catch more sepsis by alerting more often, so a fair test compares systems *at the same alert workload*. We set SepsisWatch's threshold so it fires about as often as each bedside score, using hospital A only, then counted on hospital B (never used for training) how many septic patients each system flagged in the 48 h before onset and how many alerts that cost per 100 patient-days. **Headline:** at a slightly lower alert rate than NEWS2 >= 5 (44.0 vs 49.0 alerts per 100 patient-days), SepsisWatch flagged 78.4% of septic patients vs 68.0%.

**What touched hospital B.** Model weights and early stopping: hospital A only (20,336 patients; patient-level 80/20 split). **Locked external test:** every alert threshold is chosen on hospital-A validation data and applied unchanged to hospital B (20,000 patients, 1,142 septic, 5.7% prevalence, 31,631 observed patient-days). A second, separately labelled comparison adjusts thresholds on hospital-B *scores* (no labels) to match baseline alert rates; that is threshold adaptation on the test hospital, not an external test.

Rules (identical for model and baselines): onset = first septic label hour + 6 h; septic patients observed up to onset; an alert re-fires only after 24 h; *caught* = at least one alert within the 48 h up to onset (the "6 h warning" column requires the alert to precede onset by 6 h or more); earlier alerts count as false.

**Table 1: locked thresholds (from hospital-A validation), hospital B**

| | Septic caught in 48 h window | ... with >= 6 h warning | Alerts / 100 patient-days | of which false |
|---|---|---|---|---|
| SepsisWatch, matched to NEWS2 >= 5 rate on A | **78.4%** | 62.8% | 44.0 | 39.8 |
| NEWS2 >= 5 | 68.0% | 52.3% | 49.0 | 45.8 |
| SepsisWatch, matched to NEWS2 >= 7 rate on A | **46.7%** | 37.6% | 11.9 | 9.4 |
| NEWS2 >= 7 | 37.1% | 27.5% | 17.4 | 15.8 |
| SepsisWatch, matched to qSOFA >= 2 rate on A | **52.5%** | 41.9% | 15.4 | 12.5 |
| qSOFA >= 2 | 31.3% | 24.1% | 19.6 | 18.3 |

95% bootstrap intervals are in `results.json` and the site's Evaluation tab. **Table 2** (thresholds matched on hospital-B scores, label-free, retrospective): NEWS2>=5 workload 80.6% vs 68.0%; NEWS2>=7 workload 54.9% vs 37.1%; qSOFA>=2 workload 58.5% vs 31.3%.

- AUROC over all recorded patient-hours on hospital B (includes post-onset hours): 0.782 +/- 0.004 over 5 seeds (internal validation 0.836), a real external drop.
- At the 12 h window (alert in the final 12 h up to onset, not 12 h of warning): 51% vs 41% (NEWS2 >= 5) vs 17% (qSOFA >= 2).
- Dataset shift: a threshold giving 10 alerts/100 patient-days on A fired 6.0 on B and caught 32% (48% on A). Local recalibration would be required.
- Onset uncertainty: 223 of 1,142 septic B patients are labelled septic from their first recorded row (true onset may be earlier); 13 inferred onsets fall after the recorded stay.
- Ablation without time-in-stay, lab-ordering and "hours since measured" features: AUROC 0.759, 78.6% at the table-2 NEWS2 >= 5 setting.
- CinC-2019 normalised utility (our re-implementation, not the official scorer; reviewer checked the formulas by inspection): 0.286 vs 0.049 (NEWS2 >= 5).
- qSOFA/NEWS2 are computed without consciousness and oxygen items (not in the data); NEWS2 vitals are rounded to charting resolution before scoring. They are weaker than bedside versions.
- "Firings per patient caught" in `results.json` (`alerts_per_early_catch`) is all firings divided by patients caught; it is not a false-alarm ratio. Use `false_alerts_per_100_patient_days`.

## Reproduce

```
uv venv --python 3.12 .venv && uv pip install -r requirements.lock.txt   # or: pip install -r requirements.txt
sh scripts/download_data.sh            # ~40k small files from PhysioNet (open access); skip if data/raw already has 20336 + 20000 files
.venv/bin/python scripts/prepare_data.py   # creates data/processed/
.venv/bin/python scripts/train_eval.py     # ~45 s; writes results/results.json, models/
.venv/bin/python scripts/export_demo.py    # writes web/data/
.venv/bin/python -m pytest -q tests && node web/test_parity.js
cd web && python3 -m http.server 8000  # open http://localhost:8000
```

Seeds (0-4) and every hyper-parameter are in `configs/default.json`; the primary seed (0) was fixed before looking at hospital B. `node web/test_parity.js` checks that the web replay's alert accounting equals the Python evaluator for every exported patient and setting.

## Layout

`src/sepsiswatch/` data loading, causal features, qSOFA/NEWS2, metrics (numba kernel) · `scripts/` pipeline · `tests/` unit tests (feature causality, NEWS2 boundaries, alert accounting, label-free matching) · `web/` static demo (vanilla JS, SVG, precomputed JSON) · `results/` evaluation output · `models/` trained model.

## Limitations

Retrospective, two US hospital systems, ICU only; label is rule-derived (Sepsis-3 style), not clinician adjudicated; no fairness audit; web demo replays precomputed scores (no live inference, no user data entered); no prospective or workflow study. The hourly percentage is an uncalibrated score, not a probability. The locked hospital-A-selected thresholds (Table 1) were added during an independent review, after earlier hospital-B results had been seen; they use hospital-A data only but were not pre-registered. See also the Method tab on the live site.

## Licence

Code: MIT (see `LICENSE`). Raw data is not included. The 20-stay demo file `web/data/patients.json` is a derived database under ODbL v1.0 (see `web/data/NOTICE.md`).

## Data and credits

PhysioNet/Computing in Cardiology Challenge 2019 (Reyna et al., *Crit Care Med* 2020), https://physionet.org/content/challenge-2019/1.0.0/. The project page lists CC BY 4.0; the data files carry the ODbL v1.0. Original raw files are not committed. The demo file `web/data/patients.json` is a transformed, de-identified subset of 20 stays, offered under ODbL v1.0 with attribution; see `web/data/NOTICE.md` for transformations. Model: LightGBM. Baselines re-implemented from published rules: qSOFA (Singer et al., *JAMA* 2016, Sepsis-3; Seymour et al., *JAMA* 2016) and NEWS2 (Royal College of Physicians, *National Early Warning Score 2*, 2017). All code was written during the hackathon.
