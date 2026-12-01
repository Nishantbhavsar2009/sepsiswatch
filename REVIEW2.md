# SepsisWatch — independent re-review after fixes

Reviewed **1 December 2026**, local commit `630d106`, against `../../AGENTS.md`, `../../CLAUDE.md`, `BRIEF.md`, `SPEC.md`, `REVIEW.md`, the updated source/artifacts, and the local submission package.

**Verdict: the five original implementation findings are fixed. This is now a credible Research & Reproducibility contender, with remaining submission-claim corrections and unverified delivery gates.** The repaired headline genuinely uses A-only threshold selection and reproduces from the saved model. Do not spend the remaining sprint on a larger model. Finish the evidence, attribution, and presentation.

## Updated judging scores

The [official criteria](https://ai-for-medicine.devpost.com/) retain equal 25% weights. Scores reflect the inspected project, not a prediction of the other entries.

| Criterion | Previous /10 | Now /10 | Change | Reason |
|---|---:|---:|---:|---|
| Technical Depth | 8 | **8** | — | The real 98-feature causal pipeline, saved LightGBM model, external-hospital evaluation, five-seed artifacts, ablation and TreeSHAP remain substantial; these fixes improve correctness rather than architectural novelty. |
| Rigor & Reproducibility | 6 | **8** | +2 | A-only locked cutoffs, label-independent retrospective matching, repaired initialization, corrected baselines and cross-language checks now work. Stronger endpoint uncertainty and independent utility tests remain worthwhile. |
| Clinical Relevance & Honesty | 7 | **8** | +1 | Six-hour-warning and false-alert columns, onset-uncertainty counts, case-selection disclosure and explicit threshold adaptation materially improve honesty. Fix the remaining chronology and redistribution claims below. |
| Demo Quality | 7, provisional | **8, provisional** | +1 | The actual application logic initializes, all 80 patient/preset combinations render under a simulated DOM, and the misleading verdicts are repaired. Live rendering, mobile usability and the final video remain unverified. |

**Total: 32/40 = 80/100, up from 28/40 = 70/100.** The demo score is still conditional; this review does not certify the deployed experience.

## Which original findings are truly fixed?

| Original MUST FIX | Status | Re-review evidence |
|---|---|---|
| Missing `data/processed/` breaks first preparation | **Fixed** | `scripts/prepare_data.py:9` creates the directory before writing. Executed the actual preparation source against a temporary root with no processed directory, existing raw-directory symlinks and a stub parser: both output pickles were created. File-count checks also exist. This isolates initialization; it is not a full fresh-machine installation test. |
| B-matched thresholds described as label-free/untuned external testing | **Fixed in code and primary reporting; one chronology overclaim remains** | `metrics.py:108–125` ignores onset when `full_stay=True`; `train_eval.py:90–91` uses that path for both B matching target and cutoff. `:123–128` separately selects headline thresholds on A-validation. I independently reconstructed the A split and reproduced all three locked cutoffs exactly. README/site distinguish these two analyses. |
| Replay verdicts and alert totals disagree with Python | **Fixed** | `web/logic.js` censors at onset and selects the first qualifying firing. All **120/120** exported model/baseline pairs match Python; all **80** application patient/preset renders execute. Patient 12 / `p105659`, Balanced, now correctly reports **32 h warning from hour 59**, with the hour-5 firing counted separately as false. |
| Fractional NEWS2 observations fall between predicates and score zero | **Fixed** | `baselines.py:34–37` specifies and applies rounding to whole-number vitals and 0.1°C temperature before the chart bands. New boundary tests pass. Independently rebuilt B baselines reproduce the refreshed artifacts, including the changed NEWS2 sensitivity. |
| Replay filters and selected opening success are hidden | **Fixed** | `web/index.html:65` states 12 septic/8 controls, 30–120 h stays, onset ≥24 h, seed 7, 60% replay prevalence versus 5.7% real prevalence, and selection of the opening success case. README and draft also disclose selection. The default remains Patient 5 / `p113934`. |

Other prior suggestions now implemented: a ≥6 h warning endpoint, false-alert workload, clearer “firings per patient caught” wording, onset-uncertainty counts, all-hours AUROC disclosure, a public GitHub link, pinned reproduction dependencies, download count checks, and explicit undefined utility normalization for a non-septic-only cohort. Exclusion analyses and numerical utility-reference tests are still absent from the project.

## What I actually verified

- **9 Python tests pass**, with the same 36 all-missing-window warnings; **120/120 JavaScript parity checks pass**. Used the existing virtual environment, disabled bytecode/pytest cache writes, and redirected numba cache to `/tmp`:

  ```sh
  PYTHONDONTWRITEBYTECODE=1 NUMBA_CACHE_DIR=/tmp/sepsiswatch-review2-numba \
    .venv/bin/python -B -m pytest -q -p no:cacheprovider tests
  node web/test_parity.js
  ```

- Rebuilt all **761,995 B patient-hours and 98 features** from cached data and ran inference with `models/model_seed0.txt`. Maximum difference from cached B model scores: **0.0**. Primary-seed hourly AUROC reproduces exactly: **0.7848742100**. The advertised **0.782 ± 0.004** is the stored five-seed aggregate, not this primary-seed number.
- Recomputed all core B baseline and locked-model summaries and the three locked-model bootstrap intervals: **all 45 checked values/objects agree** with `results/results.json`. The web results JSON equals that file exactly.
- Reconstructed seed-0 A-validation patients and rescored them with the saved model. A-only cutoffs reproduce exactly: **0.017224237186130018**, **0.05443337681370433**, **0.0441475039738071**, for NEWS2≥5, NEWS2≥7 and qSOFA≥2 matching respectively.
- Compared unrounded saved-model scores with all exported replay cases: no firing/first-window/true-firing differences at any of the four presets. Maximum risk rounding error is below **0.00005**. This checks more than parity against the rounded export's own stored answers.
- Executed `web/app.js` with its real JSON and a minimal simulated DOM: initialization, all 20×4 combinations, skip-to-end, slider and all three tabs pass without exceptions. JavaScript and downloader shell syntax checks pass. This is application-logic evidence, not rendered-browser evidence.
- Rechecked the [public repository](https://github.com/Nishantbhavsar2009/sepsiswatch); updated public README and `web/logic.js` are accessible. This does not establish which files Vercel currently serves.
- **No training, dataset download, package installation, deployment, commit or push was performed.** This pass does not repeat the previous review's five-seed/ablation training verification. Only `REVIEW2.md` is added to the project.

### Live-demo limitation

The web reader cannot fetch `https://sepsiswatch.vercel.app`; terminal DNS cannot resolve it; computer use reports the browser access host unavailable and native Yab access unapproved. The read-only Vercel fetch connector also requires approval unavailable under this session's policy. Consequently, **I cannot certify live HTTP/assets, current deployment parity, desktop/mobile rendering, keyboard operation, or browser-console cleanliness**. These access failures do not demonstrate a broken deployment. The previous review's deployment-hash check predates the fixes and cannot certify the new `logic.js` asset.

## Remaining / NEW MUST FIX

### 1. P2 — Remove the new claim that the revised threshold preceded looking at B

`SUBMISSION_PACKAGE.md:79` scripts: **“Our threshold, fixed on hospital A before we saw hospital B…”**

The current cutoff is mathematically selected using A only; that is verified. But the new baseline-matched locked-threshold experiment was introduced in commit `630d106` after the previous review had inspected and reported B results. The parent pipeline already had A-selected budget points, but not this new `locked_matched_B` headline analysis. A-only computation does not establish prospective protocol locking before anyone saw B.

**Replace with:** “Our threshold is selected using hospital-A validation data only and applied unchanged to B.” Add a short methods note that this comparison was added during review after initial B results were inspected. Describe it as an external-hospital evaluation under the revised protocol; do not imply preregistration or an entirely untouched confirmatory test.

**Acceptance:** narration and public methods distinguish *which data selected the cutoff* from *when the evaluation protocol was revised*. The numerical advantage survives this correction; it does not require retraining.

### 2. P2 — Correct the redistribution claim and make replay-data licensing explicit

`SUBMISSION_PACKAGE.md:59` says the dataset is **“not redistributed in our repo.”** Yet `scripts/export_demo.py:53–59` copies patient identifiers, age, sex, carried-forward vitals and labs into tracked `web/data/patients.json`. These are de-identified source-derived records, even though the original `.psv` files are absent. The README's narrower statement that raw data is not committed is accurate.

**Replace with:** “Original raw patient files are excluded. The demo redistributes a transformed, de-identified subset of 20 records, alongside model outputs; values are rounded and missing observations carried forward.” Keep source attribution and document the applicable terms beside that artifact and in the site's credits, with direct license links and a description of the transformations.

The [PhysioNet page](https://physionet.org/content/challenge-2019/1.0.0/) names CC BY 4.0; the already downloaded `data/raw/LICENSE.txt` names ODbL and contains notice requirements in §§4.2–4.3. A slash-separated “ODbL / CC BY 4.0” without explaining scope leaves this unresolved. Identify the applicable source terms accurately; do not describe the derivative as data-free. This is an attribution/compliance gap to close, **not a finding that public use is forbidden or that disqualification is established**. The hackathon's [rules require attribution and compliance with dataset terms](https://ai-for-medicine.devpost.com/rules).

**Acceptance:** the description acknowledges the redistributed derivative; source, transformations and applicable license notices are reachable from the public repo and demo.

### 3. Submission gate — Supply the required working video and confirm the deployed build

The [official rules](https://ai-for-medicine.devpost.com/rules) require an end-to-end video of **at least 60 seconds**. The package still contains a script and an unchecked recording task, with no video URL. If already recorded elsewhere, verify that link; no such evidence was available here.

Before submitting, check the actual production site in a private desktop window and on a narrow screen. Confirm that `logic.js` and both JSON requests succeed, Evaluation shows **78% versus 68%** with the locked protocol, Patient 12 gives the corrected 32-hour catch, and a control shows false alarms. Confirm all settings, tabs, slider and keyboard controls work. Verify the recording shows this current deployment.

**Acceptance:** accessible ≥60 s video and an observed live walkthrough of the revised build. This is an outstanding delivery gate, not a reproduced live-site bug. Owner must handle registration/submission. The verified deadline remains **5 December 2026, 10:15 IST**. [Official dates](https://ai-for-medicine.devpost.com/rules)

## Top 3 changes most likely to move it into the winners

### 1. Make the ≥6-hour result the central scientific claim, with uncertainty and onset sensitivity

**Highest research payoff; roughly 1–2 hours using saved scores, without retraining.** The strongest defensible headline is now:

> “On 20,000 external-hospital ICU stays, an A-selected threshold catches 62.8% of labelled septic patients at least six hours before inferred onset, versus 52.3% for the incomplete NEWS2 baseline, at 44.0 versus 49.0 alerts per 100 observed patient-days.”

Add paired patient-bootstrap intervals for the **10.5 percentage-point difference** and workload difference, and a clearly labelled sensitivity analysis excluding the 223 first-row-positive and 13 beyond-stay onset cases. Retain the all-patient analysis; do not replace it with the better subgroup result.

An independent cached-score diagnostic excluding those 236 uncertain-onset cases leaves **906 septic patients**; the existing 48-hour locked NEWS2≥5 comparison becomes **84.44% versus 73.62%**. That is a robustness diagnostic, not a replacement headline or a proven six-hour result. Publish the minimum-warning endpoint and its interval for that subset as well. This directly strengthens Clinical Relevance and Rigor without adding product scope.

### 2. Turn reproducibility into a judge-visible result

**Roughly 1–2 hours.** Add a read-only verification command for the shipped model/artifacts and behavior-based initialization checks. The current preparation regression test only searches source text for `mkdir`; the temporary behavioral check in this review is stronger. Retain the full-precision-versus-rounded replay check so the Python fixtures cannot merely agree with their own rounded inputs.

Add numerical utility fixtures against the [official challenge scorer](https://raw.githubusercontent.com/physionetchallenges/evaluation-2019/master/evaluate_sepsis_score.py), including very early alerts, optimal timing, late/missed alerts and non-septic controls. I found no new demonstrated utility-formula defect; the current bounds-only test still does not establish numerical equivalence. Make the output comparison visible in README, include a pipeline diagram, and resolve the derivative-data notice above. This is a stronger route to the Research & Reproducibility award than more model complexity.

### 3. Record one clear, honest two-minute demonstration and validate its viewing path

**Roughly 45–90 minutes plus recording.** Pause within the first few seconds: the 79-hour opening case finishes in about 16 seconds at 2×, so waiting until the script's 0:15 cue is fragile. Scrub to hour 68, reveal onset 75, and explicitly say NEWS2 ties on that patient. Then switch to the A-locked NEWS2 setting, show the six-hour-warning and false-alert columns, and finish with external degradation and harms. Use the corrected A-only wording above.

Test narrow-screen tables, which currently have no dedicated horizontal-scroll wrapper. Dense six-column tables may be hard to use on mobile; that is a source-inspection concern awaiting rendered confirmation. A working private-window walkthrough plus a concise video can raise Demo Quality more than another feature.

## Other SHOULD FIX items, ordered by value

1. **Clarify Table 2's two exposure definitions.** Matching is exact over full stays, while displayed workload is censored at inferred onset. The displayed model/baseline rates therefore differ slightly:

   | B comparison | Matched full-stay rate, both | Displayed censored model | Displayed censored baseline |
   |---|---:|---:|---:|
   | NEWS2≥5 | 49.1121 | 48.9671 | 49.0208 |
   | NEWS2≥7 | 17.5403 | 17.3277 | 17.4447 |
   | qSOFA≥2 | 19.7041 | 19.4869 | 19.6102 |

   All units are alerts/100 patient-days under the respective exposure. Add a caption or full-stay column. The differences are small and do not invalidate the comparison; avoid claiming exact equality of the displayed censored workloads.

2. **Label percentage outputs as uncalibrated model scores.** The target is the challenge's shifted hourly label, not a demonstrated probability of future sepsis within a stated horizon. The draft admits no calibration study; make that understandable beside “model risk now.” Likewise, use “inferred onset” in the chart legend rather than implying clinician-adjudicated clinical onset.
3. **Finish public documentation.** README still points to git-ignored `SUBMISSION_PACKAGE.md` for limitations. Put the necessary public limits in README/Method and add direct NEWS2/qSOFA source references. Update `SPEC.md` to reflect the primary locked comparison. Exporter wording “no cherry-picking” should distinguish seeded cohort sampling from selected opening-case presentation.

## Rule check and final judgment

The project has a real evaluation, a public repository, run instructions, AI disclosure and the required draft description sections. No sponsor technology is required. The new README explicitly identifies Claude Code's build role and Codex's review role. Full attribution for the exported derivative needs the correction above; the ≥60 s video and owner submission remain unverified. Eligibility/registration were not authenticated in this pass. Requirements and equal weighting were rechecked against the [official overview](https://ai-for-medicine.devpost.com/) and [rules](https://ai-for-medicine.devpost.com/rules).

**I would now shortlist this for serious consideration in Research & Reproducibility after the claim corrections and delivery gates.** The model and repaired headline are supported by reproducible computation, and the comparison openly reports external degradation and alarm cost. Grand Prize remains less certain: there is limited algorithmic novelty, no clinical/workflow validation, and no verified rendered demo in this review. The best final sprint is a precise six-hour-warning result with uncertainty, transparent reproducibility and attribution, and a short demonstration that a stranger can follow. Shipping those would improve its odds more than increasing model complexity.
