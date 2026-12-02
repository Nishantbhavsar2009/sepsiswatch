# Review closeout — 2 December 2026

Completed the remaining local code/docs work from REVIEW2.md and REVIEW.md. Most fixes recorded in NOTES.md were already implemented; this pass verified and extended them rather than repeating training. No new clinical performance estimates, model weights, thresholds or evaluation artifacts were generated.

## Changes, ordered by expected review value per effort

1. **Finish the research/reproducibility evidence.**
   - `scripts/verify.py`: import-safe, read-only CLI with `--root`; required artifacts cannot silently disappear. Checks saved-model B scores with absolute tolerance 1e-9 and zero relative tolerance, rejects empty arrays, reproduces complete locked-model/baseline metrics and bootstrap intervals, independently recomputes all 12 comparator/endpoint/subset point summaries, and reproduces every paired-bootstrap interval. Confirms both result copies and reconstructs the A-validation split and all three locked cutoffs from the saved model. Checks every exported patient's rounded scores, complete firing schedules at all four presets, baseline values, metadata and Python fixtures against full-precision source inference. No dependence on rounded fixtures alone.
   - `scripts/extra_analysis.py`: reusable, import-safe `build_analysis`; imports no longer read or rewrite results. Existing RNG order and output preserved. The new verifier reproduces the stored analysis, including its intervals.
   - `tests/test_verify.py`, `tests/test_extra_analysis.py`: adversarial missing-artifact, metric/CI/count/cutoff/baseline tampering and rounding regressions; inclusive 6/48-hour lead boundaries; uncertain-onset exclusions while retaining controls; paired sampling, determinism and input preservation.
   - `tests/test_core.py`: fixed numerical utility fixtures for very early, optimal, onset, late, missed, ideal and always-positive predictions; the official scorer's documented example; non-septic undefined normalization. Retains the independent loop-based reference on 60 random patients. These are comparisons with published equations/example values, not a claim to have executed downloaded official scorer code.
   - `results/verify_output.txt`: condensed successful checker output with category counts and exact command.

2. **Close attribution and claim gaps.**
   - `web/data/NOTICE.md`: acknowledges redistributed source-derived records, complete sampling/transformations, original identifiers/demographics, the derived database's ODbL offer and retained source-content notices. Separately links the source page's CC BY terms and distributed ODbL text; removes the unsupported assertion that offering ODbL automatically satisfies both.
   - `README.md`, `SPEC.md`, `web/index.html`, `SUBMISSION_PACKAGE.md`: consistent A-only cutoff selection versus revised-protocol chronology; central six-hour endpoint; retained all-patient and onset-sensitivity analyses; whole-stay matching versus onset-censored displayed workload; public limits and direct baseline/source-license references. The false-alert column explicitly uses the broader 0–48-hour window, so under-six-hour warnings are not mislabeled false.
   - `SPEC.md`: replaces the older B-matching-first protocol and records the scoped closeout PRD/implementation plan authorized by the owner's request.
   - AI disclosure now reflects Codex implementation as well as independent review. Submission eligibility/team and production-readiness gates are not claimed verified.

3. **Make the demonstration match the evidence.**
   - `web/app.js`, `web/index.html`: Replay headline and social-description text lead with 62.8% versus 52.3% at 6–48 h warning, not the secondary onset-inclusive endpoint. The displayed model percentage is labeled uncalibrated; the chart uses inferred-onset wording. The comparison row specifies workload matching on A rather than asserting equal displayed B workload.
   - Tabs have associated panels, roving focus and ArrowLeft/ArrowRight/Home/End controls. Following the evaluation link moves focus to the newly selected tab.
   - `web/test_app.js`: real application source and bundled JSON in a minimal DOM; initialization, all 80 patient/preset combinations, the Patient 12 32-hour catch and earlier false alert, controls/playback, tabs, deep links and keyboard focus. No additional dependencies.
   - `VIDEO_SCRIPT.md`: paused slider cues avoid missing the alert during autoplay; explicitly shows the NEWS2 tie, switches to the locked preset, shows a control's false alarms and paired intervals, and includes protocol chronology and limitations. Recording/upload remain owner tasks.
   - `SUBMISSION_PACKAGE.md`: updated narration/evidence/captions and a concrete private-window/production walkthrough checklist. Marks gallery refresh/verification and publication as outstanding.
   - `NOTES.md`: current checkpoint ahead of historical deployment instructions.

`SUBMISSION_PACKAGE.md`, `VIDEO_SCRIPT.md` and `NOTES.md` are already git-ignored owner documents; their local edits are intentional. Historical reviews were preserved.

## Tests run and observed results

```sh
PYTHONDONTWRITEBYTECODE=1 NUMBA_CACHE_DIR=/tmp/sepsiswatch-codex-numba \
  .venv/bin/python -B -m pytest -q -p no:cacheprovider tests
node web/test_parity.js
node --test web/test_app.js
PYTHONDONTWRITEBYTECODE=1 NUMBA_CACHE_DIR=/tmp/sepsiswatch-codex-numba \
  .venv/bin/python -B scripts/verify.py
git diff --check
node --check web/app.js
node --check web/logic.js
sh -n scripts/download_data.sh
```

- **Python: 36 passed** in 7.35 s. The existing feature-causality fixture emitted 36 all-missing-window warnings; no failures.
- **Replay parity: 120/120** patient/setting pairs agree with Python.
- **Application: 5 tests passed**, including all 80 patient/preset combinations and playback/navigation controls.
- **Saved-artifact audit: 1,135 passed, 0 failed**, exit 0. Maximum absolute B score difference **0.0**; all three A-selected cutoffs and existing paired intervals reproduced. See `results/verify_output.txt` for the condensed evidence. The other four seed models and ablation training were not rerun.
- Diff whitespace, both JavaScript syntax checks and downloader shell syntax: **passed**.
- New headline/keyboard tests initially failed before implementation; import-safety tests also failed before their refactors. Final full suites and audit are green.
- Separate read-only code review found no blocking regression; the two minor findings (empty-score acceptance and focus after the evaluation link) were fixed and covered by tests.

## Review-item disposition

| Review item | Disposition |
|---|---|
| Original five MUST FIX findings | Already fixed at entry; preparation, exhaustive NEWS2 bands, label-independent full-stay matching and replay accounting remain covered. |
| REVIEW2 chronology MUST FIX | Existing correction retained and made consistent across specification, public documentation and video draft. |
| REVIEW2 redistribution MUST FIX | Explicit derivative, transformations, source terms and reachable local demo notice/license links completed. No legal conclusion that one source notice supersedes another. |
| Top change 1: six-hour endpoint, paired uncertainty, onset sensitivity | Existing results retained, now prominent on Replay and independently checked alongside full interval reproduction. |
| Top change 2: judge-visible reproducibility | Expanded read-only command, initialization/utility/full-precision regression evidence and public reproduction instructions completed. |
| Top change 3: honest short demonstration | Script/cues/checklist completed; recording and final viewing-path validation outstanding. |
| Other SHOULD FIX code/docs | Exposure definitions, uncalibrated/inferred-onset labels, baseline citations, public limits, SPEC and sampling disclosure addressed. Existing horizontal table wrappers retained; rendered usability unverified. |

## Skipped / external and human gates

- **Video recording, upload and private-window viewing check:** requires the owner. No video URL or duration is certified. Rules require at least 60 seconds ([official rules](https://ai-for-medicine.devpost.com/rules), rechecked 2 December 2026).
- **Production build, rendered desktop/narrow-screen and real-device walkthrough:** not certified. Chrome DevTools access failed because its browser profile was already locked by a running browser; no user browser was stopped or reconfigured. Simulated-DOM tests do not establish layout, console cleanliness, actual network delivery, mobile usability or assistive-technology behavior. The package lists exact smoke-test cases. Publication/deployment requires a separate owner action; this pass did neither.
- **Clinician review, clinical/workflow validation, user studies, language review and real-device usability:** human work, not fabricated. No claim of clinical benefit, calibration, fairness, user adoption or improved outcomes was added.
- **Source-license interpretation beyond preserving the notices:** the source page and bundled text differ. This pass documents both and the derivative offer; it does not certify a legal resolution between them.
- **Executing a downloaded official scorer:** terminal DNS could not resolve its GitHub host. The official source was read through the web tool; numerical equation/example fixtures and the existing independent reference were tested locally. No official-code execution equivalence is claimed.
- **Registration, acceptance of terms, Devpost draft and submission:** never attempted; owner only. Eligibility/team details remain for the owner to verify.
- **Commits, push, deployment, dataset downloads and retraining:** not performed, as requested. All changes remain local. The preserved deadline is **5 December 2026, 10:15 IST**; the owner must handle final delivery.

## Next action

Owner reviews the local changes, arranges publication separately, performs the listed production/real-device checks, then records and verifies the video. No local code/docs review item remains blocked on those human gates.
