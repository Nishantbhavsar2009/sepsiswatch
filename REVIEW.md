# SepsisWatch — independent hackathon review

Reviewed 1 December 2026 against `../../AGENTS.md`, `../../CLAUDE.md`, `BRIEF.md`, `SPEC.md`, and the local, git-ignored `SUBMISSION_PACKAGE.md` and `NOTES.md`.

**Verdict: credible Research & Reproducibility contender, but not ready for submission.** The pipeline is real and its stored results reproduce exactly. The main weaknesses are a broken fresh-checkout preparation step, an inaccurate claim about test-set independence, and disagreement between replay verdicts and evaluation rules. Fix those before adding features.

## Judging scores

| Official criterion | Score / 10 | Reason |
|---|---:|---|
| Technical Depth | 8 | Genuine 98-feature causal pipeline, LightGBM, external-hospital evaluation, five seeds, patient bootstrap, ablation, and model-derived TreeSHAP explanations. Limited architectural novelty, but substantial working engineering. |
| Rigor & Reproducibility | 6 | Every stored evaluation value reproduced, but fresh-checkout preparation fails and the headline threshold matching uses test-label-derived observation windows despite being described as label-free. |
| Clinical Relevance & Honesty | 7 | Alert burden, external degradation, missing baseline inputs, and harms are unusually explicit; onset assumptions, selected default case, and imprecise independence claims still need correction. |
| Demo Quality | 7, provisional | Local JavaScript initializes and all 80 patient/preset combinations execute; the default case gives an understandable seven-hour warning. Incorrect verdicts undermine trust. Rendered live interaction and mobile layout could not be verified here. |

**Equal-weight total: 28/40, or 70/100.** These are reviewer judgments, not a prediction of the competition field. Criteria and equal weighting were checked against the [official overview](https://ai-for-medicine.devpost.com/) and [rules](https://ai-for-medicine.devpost.com/rules).

## What I verified

- Existing raw data contains **20,336 hospital-A files and 20,000 hospital-B files**. Used the existing virtual environment and cached data; did not install packages or download the dataset.
- Ran the six existing tests: **6 passed**, with 36 warnings from all-missing feature windows. Disabled Python bytecode and pytest cache writes; redirected numba's cache outside the project.

  ```sh
  PYTHONDONTWRITEBYTECODE=1 NUMBA_CACHE_DIR=/tmp/sepsiswatch-review-numba \
    .venv/bin/python -B -m pytest -q -p no:cacheprovider tests
  ```

- Reran all five training seeds, the ablation, bootstrap intervals, threshold selection, and utility calculation from cached data. Intercepted result/model/score writes in memory. **44 seconds; zero differences from `results/results.json`**, including nested confidence intervals and feature importance.
- Reran the demo exporter with output writes intercepted in memory. Both generated JSON objects equal the checked-in demo JSON; its model-score consistency assertion passes. The evaluation JSON in `web/data/` also equals `results/results.json`.
- Executed the actual `web/app.js` with a minimal simulated DOM and local JSON: initialization, default case, all **20 patients × 4 presets**, skip-to-end, slider, and Evaluation-tab switching complete without exceptions. This checks application logic, not browser rendering or accessibility.
- The [GitHub repository](https://github.com/Nishantbhavsar2009/sepsiswatch) is publicly readable. A targeted scan of project source found no obvious credential patterns; this was not a full historical secret audit.
- Read-only Vercel inspection reports production **READY**, with `sepsiswatch.vercel.app` assigned. All five deployed source-file identifiers match the SHA-1 hashes of local `app.js`, `index.html`, `style.css`, and both JSON files. This establishes artifact consistency, not successful public browser rendering.
- **Live-test limitation:** the web reader could not fetch the live site, terminal DNS resolution failed, the Chrome browser tool required unavailable approval, and the computer-use browser host was unavailable. Local HTTP serving was also blocked by the sandbox. I cannot honestly certify a three-minute interactive live walkthrough, screenshots, mobile behavior, public HTTP responses, or console/network cleanliness. These failures do not establish that the deployment is broken.

## MUST FIX

### 1. P1 — Fresh-checkout reproduction fails before training

**Evidence:** `scripts/prepare_data.py:9–11` writes `data/processed/setA.pkl` without creating `data/processed/`. The directory is git-ignored and absent from the tracked tree. `scripts/download_data.sh` creates only raw-data directories. Consequently, the documented README sequence fails for a new judge even after a successful download.

Reproduced the preparation script against a nonexistent scratch root with a stub loader, without writing any files:

```text
OSError: Cannot save file into a non-existent directory: '.../data/processed'
```

**Fix:** create the processed-data directory before saving. Verify the documented sequence in a fresh checkout, reusing the existing raw dataset through an explicitly configured path or symlink rather than downloading it again. The successful cached-data rerun above does not test this initialization path.

**Acceptance:** preparation, training, export, and tests work when `data/processed/` does not initially exist.

### 2. P1 — The headline comparison is not label-free or entirely untuned on hospital B

**Evidence:** `scripts/train_eval.py:84–90` selects model cutoffs on B using `cohB`. `metrics.py:45–50` derives onset from B's labels; `:38` censors patient-days at that onset; `:62` censors alert counting there too. Both the matching target and the fitted cutoff therefore depend on test outcomes.

This contradicts “never used for training or tuning” in `README.md:16`, `SUBMISSION_PACKAGE.md:26`, and `web/app.js:145`, and “label-free” in the submission and `web/app.js:147`. The model weights and early stopping are A-only; the headline operating thresholds are not.

I confirmed the dependence by matching on full observed stays without label-derived censoring:

| Match | Current cutoff | Full-stay cutoff |
|---|---:|---:|
| NEWS2 ≥5 | 0.01557757 | 0.01560948 |
| NEWS2 ≥7 | 0.03975852 | 0.03990868 |
| qSOFA ≥2 | 0.03615640 | 0.03636122 |

The changes are small: NEWS2≥5-matched sensitivity remains 80.6%; NEWS2≥7-matched sensitivity changes from 55.3% to 55.1%. **This is a protocol and honesty problem, not evidence that the entire performance advantage disappears.**

**Fix:** distinguish two experiments everywhere. Present A-validation-selected cutoffs, applied unchanged to B, as the locked external test. Label the B-matched table as a retrospective operating-point comparison using B-derived thresholds. If retaining a label-free matching claim, use a genuinely label-independent exposure definition and regenerate the comparison, while still disclosing B-based threshold adaptation. A cohort containing only non-septic patients, as in the current threshold test, cannot catch this dependency.

**Acceptance:** code, README, site, submission, and narration consistently distinguish weight training, early stopping, threshold adaptation, and final evaluation.

### 3. P2 — Replay verdicts contradict the metric, and replay alerts continue after the evaluation stops

**Evidence:** `web/app.js:99–100` uses the first alert of the entire stay. Python evaluates the first alert **inside the qualifying window** (`metrics.py:69–72`). JavaScript also counts through the selected replay hour, whereas Python stops at onset.

Concrete reproduction using the actual JavaScript: select **Patient 12, id p105659**, Balanced, then Skip to end. Onset is hour 91. The model fires at hours **5, 59, 83**. The UI reports “86 h early, but outside the 48 h window”; the evaluation correctly counts a catch **32 hours before onset** from hour 59. NEWS2 and qSOFA are also reported using their out-of-window first alerts, despite later qualifying firings.

For Patient 9, p104318, NEWS2 fires at **3, 36, 60**, with onset 59. The Python metric counts two firings and a catch at hour 36; the full replay counts the post-onset firing as well. Across the exported patients and four presets, there are nine model firings after onset.

**Fix:** calculate the verdict from the first qualifying firing, separately displaying earlier false alerts. Match evaluation censoring for alert totals, or explicitly separate post-onset replay events from scored events. Keep continued raw-risk playback if useful, but label it clearly.

**Acceptance:** patient/preset replay catches, lead times, false alerts, and scored firing counts agree with Python for all exported patients. Include the examples above as regression cases.

### 4. P2 — NEWS2 silently scores some abnormal fractional observations as zero

**Evidence:** `src/sepsiswatch/baselines.py:34–43` leaves gaps at the upper tails: respiration `(24,25)`, SpO₂ `(95,96)`, systolic BP `(219,220)`, pulse `(130,131)`, and temperature `(39.0,39.1)`. `_score()` defaults unmatched values to zero. The dataset contains fractional measurements, so these are real inputs, not theoretical edge cases.

After the same patient-wise forward fill used by the evaluator, **7,138 B patient-hours across 4,477 patients** have at least one such uncovered value. For example, `HR=130.5, Resp=24.5, SBP=120, Temp=39.05, SpO₂=95.5` receives a total NEWS2 score of **0**. This weakens the comparator beyond the already disclosed missing consciousness/oxygen items.

**Fix:** document a measurement-resolution/rounding policy consistent with the [RCP scoring chart](https://rcp.ac.uk/media/alxev00t/news2-chart-1_the-news-scoring-system_0_0.pdf), and make the scoring partitions exhaustive for valid numeric inputs. Add fractional/boundary cases, then regenerate affected baseline, matched-model, window, utility, and demo outputs. Do not assume the current headline numbers remain unchanged.

**Acceptance:** no valid observed vital is silently scored normal because it falls between predicates; refreshed claims match refreshed artifacts.

### 5. P2 — Disclose the selected default case and the replay sampling filters

**Evidence:** the replay footnote (`web/index.html:65`) says patients are a seeded random draw. The exporter actually selects **12 septic and 8 controls**, restricts stays to **30–120 hours**, and requires septic onset ≥24 hours (`scripts/export_demo.py:20,30–32`). The default is then explicitly selected for a model warning 4–48 hours before onset and no qSOFA firing (`web/app.js:190–193`).

Selecting an illustrative case is reasonable. Describing only the seeded draw hides the selection of the opening success case. `NOTES.md` says the default selection is disclosed in the footnote, but that disclosure is absent.

**Fix:** state the stratification, duration/onset filters, and default-case selection beside the replay. Keep the full-cohort table as the evidence. Do not suggest that the 60% septic replay cohort represents hospital-B prevalence, which is 5.71%.

**Acceptance:** a judge can distinguish random selection within a filtered cohort, the selected opening example, and the unbiased full-cohort evaluation.

## SHOULD FIX — ordered by likely score gain per hour

| Priority | Change | Why / rough effort |
|---|---|---|
| 1 | Report a minimum-warning-time endpoint and address onset uncertainty. | Highest scientific return, roughly 1–2 h. The current interval includes onset itself, so an alert with zero advance warning is an “early catch.” At the existing NEWS2≥5-matched cutoff, requiring ≥6 h warning within the 48 h lookback gives **64.9% model vs 52.7% NEWS2**, rather than 80.6% vs 68.3%. These are diagnostics on current artifacts, pending the baseline correction. |
| 2 | Add focused regression checks for the five findings and utility-reference agreement. | Roughly 1–2 h. Six passing tests did not protect fresh initialization, fractional NEWS2 inputs, label-dependent matching, or replay/evaluator parity. More training runs will not catch these bugs. |
| 3 | Tighten reproducibility instructions. | Roughly 30–45 min. Use `requirements.lock.txt` for the reproducibility path; distinguish reruns from first-time setup; document skipping downloads when data already exists; make the downloader fail on HTTP errors and validate expected file counts before parsing. Remove the public README's dependence on git-ignored `SUBMISSION_PACKAGE.md` for limitations. |
| 4 | Simplify the first-minute presentation and coordinate playback. | Roughly 30–45 min. The default 79-hour case finishes in about **15.6 seconds** at 2×. The current script expects to reveal onset at 35–55 seconds. Pause deliberately, scrub to hour 68, and reveal onset on cue. Explicitly switch from Balanced to the NEWS2-burden-matched setting before discussing the 81% headline. |
| 5 | Show the false-alert rate separately from total alert workload. | Roughly 20–30 min. Current headline artifacts give **49.1 total and 44.7 false alerts /100 patient-days**. The 16.9 figure is all firings per uniquely caught patient, including repeat true firings; it is not 16.9 false alarms per true alarm. The metrics already contain the extra column. |
| 6 | Complete a real desktop/mobile walkthrough and add a public repo link. | Roughly 20–30 min. Check all tabs, a miss, a control, repeated alerts, and every setting in a private window; check narrow-screen tables and keyboard navigation. `web/index.html` currently has no GitHub link. Keep this as a submission gate because rendered behavior remains unverified in this review. |

For priority 1: **223/1,142 septic B patients have positive labels starting at the first recorded row**. Adding six hours cannot recover their exact onset if the label window was clipped at admission. Another 13 inferred onsets fall beyond the recorded stay. Report those counts and give a clearly defined analysis excluding uncertain/prevalent cases. The existing “12 h window” means an alert in the final 12 hours before onset; it does **not** establish at least 12 hours of advance warning. Also label hourly AUROC as an all-recorded-hours metric, since it includes post-onset hours.

For priority 2: the utility implementation's piecewise formulas agree by inspection with the [official challenge scorer](https://raw.githubusercontent.com/physionetchallenges/evaluation-2019/master/evaluate_sepsis_score.py). I found no demonstrated utility-formula bug. Still add numerical reference tests rather than only testing self-consistent bounds. An all-non-septic cohort currently returns NaN from a zero normalization denominator (`metrics.py:153`); define that case explicitly if the utility becomes a reusable API.

## Rule and submission compliance

Checked against the [official rules](https://ai-for-medicine.devpost.com/rules), not only the local brief:

| Requirement / concern | Status |
|---|---|
| Health/data project with evaluation | Present; no missing-Evaluation penalty. |
| Required sponsor technology | None specified; no token integration needed. |
| Public repo and run instructions | Repo verified public; fix fresh-checkout failure. |
| Description sections | Required sections exist in the local submission package, including beneficiaries/harms and another-month plan. Actual Devpost entry not verified. |
| Video ≥60 seconds | **Outstanding:** script exists, but no uploaded video URL was supplied. Record and check it before submitting. |
| AI disclosure | Present in README, site, and draft. Make roles explicit: Claude Code for generation/build; Codex for independent review, if accurate. Owner must be able to explain the method. |
| Attribution and public data | Dataset/model/baseline credits present; add direct baseline references and clarify the dataset's licensing terms for the exported data derivative. No raw patient files are tracked. |
| Eligibility / registration | Profile appears compatible with published student/age criteria. Registration and team details require owner verification. |
| Deadline | **5 December 2026, 10:15 IST**; conversion in the package is correct. |

No registration, acceptance of terms, draft creation, submission, deployment, commit, or push was performed.

## Write-up and video script edits

**Suggested title:** “SepsisWatch: the alert cost of early sepsis warnings.” This puts the distinctive evaluation question ahead of a generic prediction claim.

**Suggested opening:** “An early sepsis warning is useful only if clinicians can tolerate the alarms. SepsisWatch tests that trade-off on 20,000 ICU stays from a second hospital.”

**Replace the independence claim:** “Model fitting and early stopping use hospital A only. We report both thresholds locked on A-validation and a separate retrospective comparison whose thresholds are adjusted on hospital B to match baseline alert burden.” If the matching implementation changes, describe the final protocol precisely rather than retaining this sentence automatically.

**Replace the demonstration setup:** “This is an illustrative held-out patient, selected to show a successful warning. The replay cohort is stratified and filtered for presentation; the evidence comes from all 20,000 external-hospital stays.”

**Keep the specific seven-hour example:** I verified the current default, **Patient 5 / p113934**, has inferred onset at hour 75, with both SepsisWatch and NEWS2 alerting at hour 68 and qSOFA never firing. The script correctly admits NEWS2 ties on this patient. Recheck after regenerating any artifacts.

**Tighten the headline narration:** “At the same retrospectively matched workload, the current model catches 80.6% of labelled septic patients by inferred onset, compared with 68.3% for our incomplete NEWS2 baseline. The window extends 48 hours back. This is not a guaranteed six-hour-ahead forecast.” Replace the numbers after fixes; do not record stale results.

**Source the medical opening:** cite the [WHO fact sheet](https://www.who.int/news-room/fact-sheets/detail/sepsis) rather than leaving the mortality statement unsupported. Avoid implying this retrospective model has demonstrated fewer deaths, less treatment delay, or improved clinician workflow.

**Suggested 2:15 shot plan:**

| Time | Show and explain |
|---|---|
| 0:00–0:15 | State the alarm-burden question; identify precomputed replay and selected example. |
| 0:15–0:40 | Pause/scrub to hour 68; reveal onset 75; show NEWS2 ties and qSOFA misses. |
| 0:40–1:10 | Switch explicitly to the matched setting; show sensitivity, total workload, and false workload together. |
| 1:10–1:40 | Show the locked-threshold A→B transfer table, then clearly label the separate B-matched comparison. |
| 1:40–2:00 | Explain external degradation, missing baseline inputs, uncertain onset, and potential harms. |
| 2:00–2:15 | Show public reproduction instructions and finish with the silent prospective evaluation needed before clinical use. |

Keep the prototype boundary and harms section. Cut infrastructure detail from narration unless it helps a judge understand the experiment. Do not spend the remaining sprint adding a larger model, live inference, or a chatbot.

## Final verdict

This could plausibly place in **Excellence in Research & Reproducibility** after correction: the full cached-data rerun and export match exactly, and the external-hospital degradation and workload analysis provide substantial evidence. I would not recommend it for that award as submitted today because the strongest claim overstates independence, the public reproduction path fails on a missing directory, and the replay contradicts its own scoring rules. Grand Prize is harder to justify without stronger clinical validation or a more distinctive technical contribution; Best UI is also unproven here. The best use of the remaining time is to fix initialization and baseline/replay accounting, make the evaluation protocol precise, regenerate the artifacts, then record a short, honest demonstration. A more complex model would do less for its odds than those repairs.
