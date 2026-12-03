# SepsisWatch

**A retrospective ICU sepsis-warning benchmark: 62.8% of septic patients warned 6–48 h before inferred onset versus 52.3% for incomplete NEWS2, at 44.0 versus 49.0 alerts per 100 patient-days on hospital B.**

- Live demo (no install, plays on load): https://sepsiswatch.vercel.app
- Built for the *AI for Medicine* student hackathon.

**Try it in 30 seconds.** The replay opens on the headline setting (threshold locked on hospital A to match NEWS2 >= 5's alert workload) with a selected illustrative stay (Patient 5). Press **Skip to end**: SepsisWatch first alerts at hour 58, NEWS2 >= 5 at hour 68, qSOFA never, and inferred onset is hour 75 (17 h vs 7 h of warning). Then pick Patient 13 to see a false alarm from both, and open **Evaluation** for the evidence.

| At the headline setting, hospital B (20,000 stays) | SepsisWatch | Incomplete NEWS2 >= 5 |
|---|---|---|
| Septic patients warned 6-48 h before inferred onset | 62.8% | 52.3% |
| Alerts per 100 patient-days (onset-censored) | 44.0 | 49.0 |
| ...of which false (outside the 0-48 h window) | 39.8 | 45.8 |

Most alerts from both systems are still false; the model trades a modest cut in alarm load for more early catches, it does not remove alarm fatigue. **What the model sees:** hourly vitals, up to 26 lab values, age, sex and time in hospital/ICU, carried forward with 6 h summaries and "hours since measured". It sees no notes, medications, cultures or consciousness level. **Why it alerted:** each hour the demo lists the top TreeSHAP contributors and tags timing/charting signals (time in ICU, lab-value counts, hours since a test) as *care-process* features, which reflect how a patient is monitored rather than their physiology.

> **NOT FOR CLINICAL USE.** Research prototype, not a medical device. No claim of clinical validity. Nothing here should guide patient care.

![Replay of a selected held-out ICU stay: scrubbing to hour 68, where SepsisWatch and NEWS2 alert 7 h before inferred onset and qSOFA does not fire](media/hero.gif)

*Selected illustrative case (Patient 5, Balanced setting, recorded before the demo switched its default to the headline setting); not a representative sample. More screenshots: [`media/gallery/`](media/gallery/CAPTIONS.md).*

> Built with Claude Code and Codex. Claude Code generated the initial implementation; Codex independently reviewed it and implemented further code, tests and documentation corrections (see `REVIEW.md`, `REVIEW2.md`, and `CODEX_CHANGES.md`). The owner directed the work; automated test evidence is reported below, and clinical validation remains outstanding.

## What it does

A LightGBM model reads each ICU patient's hourly vitals and labs (carried forward, with 6-hour trends and "hours since measured") and emits a risk score every hour. The web demo replays held-out patients hour by hour (risk curve, top drivers, qSOFA and NEWS2 side by side, outcome revealed only at the end). Replay patients are a seeded random draw filtered to 30-120 h stays (12 septic, 8 non-septic; septic onset >= 24 h), and the opening patient is a selected illustrative case. Next to every alert setting the demo shows the false-alarm cost across all 20,000 held-out patients. The evidence is that full evaluation, not the replay.

## Evaluation (all numbers from `results/results.json`)

**The benchmark in plain words.** An early-warning model must be judged alongside its alarm workload. We selected model thresholds to match each baseline's full-stay alert rate on hospital-A validation data, then applied them unchanged to hospital B. The central endpoint requires 6–48 h of warning before inferred onset; the secondary 0–48 h endpoint includes alerts at onset. Workloads need not remain equal on the new hospital. These are retrospective comparisons with incomplete bedside baselines, not evidence of clinical benefit.

**What touched hospital B.** Model weights and early stopping: hospital A only (20,336 patients; patient-level 80/20 split). **Locked external test:** every alert threshold is chosen on hospital-A validation data and applied unchanged to hospital B (20,000 patients, 1,142 septic, 5.7% prevalence, 31,631 observed patient-days). A second, separately labelled comparison adjusts thresholds on hospital-B *scores* (no labels) to match baseline alert rates; that is threshold adaptation on the test hospital, not an external test.

Rules (identical for model and baselines): onset = first septic label hour + 6 h; septic patients observed up to onset; an alert re-fires only after 24 h; *caught* = at least one alert within the 48 h up to onset (the "6 h warning" column requires the alert to precede onset by 6 h or more); earlier alerts count as false.

**Central result: warning at least 6 hours before inferred onset (locked thresholds, hospital B).** SepsisWatch alerts at least 6 h (and at most 48 h) before inferred onset for **62.8%** of septic patients versus **52.3%** for NEWS2 >= 5 (difference +10.5 points, paired-bootstrap 95% CI 7.6 to 13.3), while firing **fewer** alerts (44.0 vs 49.0 per 100 patient-days; difference CI -5.8 to -4.2). The model threshold is selected on hospital-A validation data only and applied unchanged. Excluding the 236 septic patients whose inferred onset is unreliable (labelled from the first recorded row, or onset beyond the recorded stay) leaves 906 septic patients: 75.4% vs 64.7%. That subset is a robustness check, not a replacement headline.

| Locked thresholds, >= 6 h warning | SepsisWatch (95% CI) | Baseline (95% CI) | Difference, points (95% CI) | Alerts / 100 patient-days (model vs baseline) |
|---|---|---|---|---|
| vs NEWS2 >= 5, all patients (1142 septic) | 62.8% (60.0 to 65.4) | 52.3% (49.5 to 55.0) | +10.5 (7.6 to 13.3) | 44.0 vs 49.0 (diff CI -5.8 to -4.2) |
| vs NEWS2 >= 5, certain-onset only (906 septic) | 75.4% (72.5 to 78.2) | 64.7% (61.6 to 67.7) | +10.7 (7.2 to 14.1) | 43.7 vs 48.8 (diff CI -5.9 to -4.4) |
| vs NEWS2 >= 7, all patients (1142 septic) | 37.6% (34.9 to 40.2) | 27.5% (24.9 to 30.3) | +10.1 (7.0 to 13.3) | 11.9 vs 17.4 (diff CI -6.2 to -4.8) |
| vs NEWS2 >= 7, certain-onset only (906 septic) | 46.4% (43.0 to 49.7) | 34.2% (30.8 to 37.2) | +12.1 (8.0 to 16.1) | 11.8 vs 17.4 (diff CI -6.2 to -5.0) |
| vs qSOFA >= 2, all patients (1142 septic) | 41.9% (39.1 to 44.8) | 24.1% (21.6 to 26.6) | +17.9 (14.6 to 21.2) | 15.4 vs 19.6 (diff CI -5.0 to -3.5) |
| vs qSOFA >= 2, certain-onset only (906 septic) | 51.8% (48.5 to 54.7) | 29.9% (27.0 to 32.8) | +21.9 (18.0 to 25.9) | 15.2 vs 19.5 (diff CI -5.1 to -3.6) |

*Chronology:* this locked-threshold comparison was added during review, after the initial hospital-B results had been inspected. It is an external-hospital evaluation under a revised protocol, not a pre-registered confirmatory test.

**Table 1: locked thresholds (from hospital-A validation), hospital B**

| | Septic caught in 48 h window | ... with >= 6 h warning | Alerts / 100 patient-days | of which false |
|---|---|---|---|---|
| SepsisWatch, matched to NEWS2 >= 5 rate on A | **78.4%** | 62.8% | 44.0 | 39.8 |
| NEWS2 >= 5 | 68.0% | 52.3% | 49.0 | 45.8 |
| SepsisWatch, matched to NEWS2 >= 7 rate on A | **46.7%** | 37.6% | 11.9 | 9.4 |
| NEWS2 >= 7 | 37.1% | 27.5% | 17.4 | 15.8 |
| SepsisWatch, matched to qSOFA >= 2 rate on A | **52.5%** | 41.9% | 15.4 | 12.5 |
| qSOFA >= 2 | 31.3% | 24.1% | 19.6 | 18.3 |

The false-alert column uses the 0–48 h window; alerts with under 6 h warning do not count as false in that column. Workload includes all scored firings through inferred onset, regardless of the warning endpoint.

95% bootstrap intervals are in `results/results.json` and the site's Evaluation tab. **Table 2** (thresholds matched on hospital-B scores, label-free, retrospective): NEWS2>=5 workload 80.6% vs 68.0%; NEWS2>=7 workload 54.9% vs 37.1%; qSOFA>=2 workload 58.5% vs 31.3%. Matching uses whole-stay exposure, while displayed workload is censored at inferred onset: for the NEWS2>=5 comparison both full-stay rates are 49.1121 alerts/100 patient-days, but censored model/baseline rates are 48.9671/49.0208. Do not interpret displayed rates as exactly equal.

- AUROC over all recorded patient-hours on hospital B (includes post-onset hours): 0.782 +/- 0.004 over 5 seeds (internal validation 0.836), a real external drop.
- Experiment: hospital-B-matched thresholds (Table 2 protocol), alert in the final 12 h up to onset (not 12 h of warning): 51% vs 41% (NEWS2 >= 5) vs 17% (qSOFA >= 2).
- **Policy sensitivity (secondary, `scripts/policy_sensitivity.py`, `results/policy_sensitivity.json`):** locked NEWS2>=5-matched cutoff vs NEWS2>=5, hospital B, paired bootstrap, warning 6 to W h before inferred onset (W = 12, 24, 48) x alert cooldown (6, 12, 24, 48 h), cutoff NOT re-selected per policy. The sensitivity advantage is positive in all 12 cells and its 95% CI excludes zero in 11 (not for W=12 with a 48 h cooldown: +2.1 points, CI -0.5 to +4.7). At the primary 24 h cooldown: +4.6 (W=12), +12.3 (W=24), +10.5 (W=48) points. "Fewer alerts" is policy-dependent: 44.0 vs 49.0 per 100 patient-days at a 24 h cooldown, 61.5 vs 67.0 at 12 h, but 95.9 vs 95.1 (about equal) at 6 h. The headline is unchanged.
- Dataset shift: a threshold giving 10 alerts/100 patient-days on A fired 6.0 on B and caught 32% (48% on A). Local recalibration would be required.
- Onset uncertainty: 223 of 1,142 septic B patients are labelled septic from their first recorded row (true onset may be earlier); 13 inferred onsets fall after the recorded stay.
- Ablation without time-in-stay, recorded lab-value counts and "hours since measured" features: AUROC 0.759, 78.6% at the table-2 NEWS2 >= 5 setting. The count is a charting/measurement-intensity proxy based on non-missing lab-value cells, not observed test orders.
- CinC-2019 normalised utility (our re-implementation, not the official scorer; a separate hospital-A-validation-optimised threshold with per-hour binary predictions, not the headline cutoff's 24 h-cooldown alerts): 0.286 vs 0.049 (NEWS2 >= 5). Tests include the [official scorer's documented example and default equations](https://github.com/physionetchallenges/evaluation-2019/blob/master/evaluate_sepsis_score.py), explicit timing fixtures, and a separate loop-based reference; downloaded scorer code was not executed.
- qSOFA/NEWS2 are computed without consciousness and oxygen items (not in the data); NEWS2 vitals are rounded to charting resolution before scoring. They are weaker than bedside versions.
- "Firings per patient caught" in `results.json` (`alerts_per_early_catch`) is all firings divided by patients caught; it is not a false-alarm ratio. Use `false_alerts_per_100_patient_days`.

## Reproduce

For an existing checkout with cached data, verify the shipped artifacts **without downloading data or retraining**:

```sh
.venv/bin/python scripts/verify.py
.venv/bin/python -m pytest -q tests
node web/test_parity.js
node --test web/test_app.js
```

The verifier reports missing local prerequisites and exits nonzero instead of silently skipping checks. It is read-only and uses the existing processed A/B records, cached B scores and saved model. These patient caches are git-ignored, so a fresh clone requires the preparation steps below before model verification. Application and metric tests use bundled or synthetic fixtures.

Full pipeline reproduction (includes download and training; not needed for the verification path above):

```
uv venv --python 3.12 .venv && uv pip install -r requirements.lock.txt   # or: pip install -r requirements.txt
sh scripts/download_data.sh            # ~40k small files from PhysioNet (open access); skip if data/raw already has 20336 + 20000 files
.venv/bin/python scripts/prepare_data.py   # creates data/processed/
.venv/bin/python scripts/train_eval.py     # ~45 s; writes results/results.json, models/
.venv/bin/python scripts/extra_analysis.py # paired bootstrap, >= 6 h endpoint, onset sensitivity (no retraining)
.venv/bin/python scripts/policy_sensitivity.py  # secondary: warning window x alert cooldown stress test
.venv/bin/python scripts/export_demo.py    # writes web/data/
.venv/bin/python scripts/verify.py         # read-only: shipped model reproduces the stored headline numbers (see results/verify_output.txt)
.venv/bin/python -m pytest -q tests && node web/test_parity.js && node --test web/test_app.js
cd web && python3 -m http.server 8000  # open http://localhost:8000
```

Seeds (0-4) and every hyper-parameter are in `configs/default.json`; the primary seed (0) was fixed before looking at hospital B. `node web/test_parity.js` checks that the web replay's alert accounting equals the Python evaluator for every exported patient and setting.

```
raw .psv (hospital A, B) -> prepare_data -> causal features (98) -> LightGBM, trained on A only (5 seeds)
   -> thresholds picked on A-validation -> applied unchanged to B  -> alerts vs qSOFA / NEWS2
   -> train_eval (results.json) -> extra_analysis (paired bootstrap, >= 6 h) -> export_demo (web/data) -> verify
```

Verification evidence and exact test counts from this closeout are in [CODEX_CHANGES.md](CODEX_CHANGES.md); saved-model check output is in [results/verify_output.txt](results/verify_output.txt). Tests cover utility timing, feature causality, fresh initialization, warning boundaries and onset exclusions, paired resampling, artifact tampering, JS/Python replay parity (120 pairs), application initialization/controls (80 patient/preset combinations), and table-header and page-metadata checks (`web/test_app.js`). The application test uses a simulated DOM and does not certify rendered layout, production assets, or real-device accessibility.

## Layout

`src/sepsiswatch/` data loading, causal features, qSOFA/NEWS2, metrics (numba kernel) · `scripts/` pipeline · `tests/` unit tests (feature causality, NEWS2 boundaries, alert accounting, label-free matching) · `web/` static demo (vanilla JS, SVG, precomputed JSON) · `results/` evaluation output · `models/` trained model.

## Limitations

Retrospective, two US hospital systems, ICU only; label is rule-derived (Sepsis-3 style), not clinician adjudicated; no fairness audit; web demo replays precomputed scores (no live inference, no user data entered); no prospective or workflow study. The hourly percentage is an uncalibrated score, not a probability. The locked hospital-A-selected thresholds (Table 1) were added during an independent review, after earlier hospital-B results had been seen; they use hospital-A data only but were not pre-registered. See also the Method tab on the live site.

## Licence

Code: MIT (see `LICENSE`). Raw data is not included. The 20-stay demo file `web/data/patients.json` is a derived database under ODbL v1.0 (see `web/data/NOTICE.md`).

## Data and credits

[PhysioNet/Computing in Cardiology Challenge 2019](https://physionet.org/content/challenge-2019/1.0.0/) (Reyna et al., *Crit Care Med* 2020). The project page links [CC BY 4.0](https://physionet.org/content/challenge-2019/view-license/1.0.0/); the distributed LICENSE.txt contains [ODbL v1.0](https://opendatacommons.org/licenses/odbl/1-0/). Both source notices are preserved. Original raw files are excluded; [patients.json](web/data/patients.json) redistributes a transformed, de-identified subset of 20 stays. The derived database is offered under ODbL v1.0; source-content notices remain applicable. See the [data notice](web/data/NOTICE.md) and [bundled license](web/data/ODbL-LICENSE.txt) for scope and transformations. No source endorsement is implied.

Model: LightGBM. Baselines re-implemented from published rules: [qSOFA (Singer et al., *JAMA* 2016, Sepsis-3)](https://doi.org/10.1001/jama.2016.0287) and [NEWS2 (Royal College of Physicians, 2017)](https://www.rcp.ac.uk/resources/national-early-warning-score-news-2/). See also the [RCP scoring chart](https://www.rcp.ac.uk/media/alxev00t/news2-chart-1_the-news-scoring-system_0_0.pdf). The project's implementation rounds vitals before applying the chart bands and omits unavailable items; this is not a complete bedside implementation.
