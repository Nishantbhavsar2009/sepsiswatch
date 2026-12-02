# SepsisWatch — ROUND-3 judge review

Reviewed **2 December 2026**, local commit `a3a33ba`, following `../../AGENTS.md` and `../../CLAUDE.md`. Read `BRIEF.md`, `SPEC.md`, `REVIEW.md`, `REVIEW2.md`, `CODEX_CHANGES.md`, source/tests/artifacts, and the local submission package and video script.

**Verdict: stronger Research & Reproducibility contender; the round-2 scientific and attribution corrections are implemented and the central result reproduces. The remaining MUST FIX items are delivery gates: a verified current production experience and the required completed video. No new blocking numerical defect was demonstrated.** Stop expanding the model. Finish delivery, tighten the remaining shorthand claims, and, if time permits, test how much the alert-policy assumptions drive the result.

## Updated scores versus round 2

The four [official criteria](https://ai-for-medicine.devpost.com/) have equal weight. These scores assess the inspected work, not its probability of beating unknown competitors.

| Criterion | Round 2 /10 | Round 3 /10 | Change | Reason |
|---|---:|---:|---:|---|
| Technical Depth | 8 | **8** | — | Real causal 98-feature LightGBM pipeline, external-hospital evaluation, saved model, TreeSHAP replay, ablation and multi-seed artifacts. Strong engineering; no new algorithmic novelty warrants another point. |
| Rigor & Reproducibility | 8 | **9** | +1 | Saved-model inference, A-only cutoffs, primary summaries, paired endpoint intervals and full-precision replay behavior reproduce. Behavioral initialization, numerical utility fixtures and adversarial verifier tests close meaningful gaps. Fresh-machine installation and other-seed/ablation training were not repeated here. |
| Clinical Relevance & Honesty | 8 | **9** | +1 | The central claim now requires 6–48 h warning, includes paired uncertainty and onset sensitivity, and discloses revised-protocol chronology, incomplete baselines, source-derived replay data and uncalibrated scores. Clinical/workflow validation and robustness to alert-policy choices remain limited. |
| Demo Quality | 8, provisional | **8, provisional** | — | Application logic, controls and keyboard-tab behavior pass; the headline and script are clearer. Live rendering, current asset delivery, narrow-screen usability and an uploaded video remain unverified, so no increase is justified. |

**Total: 34/40 = 85/100, versus 32/40 = 80/100 in round 2.** The total inherits the provisional demo score; this is not certification of the live submission.

## What I verified in this round

- **36 Python tests passed**, with 36 warnings from all-missing feature windows; no failures.
- **120/120 JavaScript/Python replay-parity cases passed.**
- **Five application tests passed**, exercising the real application source and bundled JSON in a simulated DOM: all 80 patient/preset combinations, Patient 12's corrected verdict, playback controls, tabs, deep links and keyboard focus.
- **`scripts/verify.py`: 1,135 checks passed, zero failed**, exit 0. Saved-model hospital-B scores match cached scores with maximum absolute difference **0.0**. The audit reconstructs all three A-validation-selected cutoffs, primary locked-model/baseline summaries and intervals, all 12 comparator/endpoint/subset point summaries and stored paired intervals, plus rounded-versus-full-precision replay decisions. It checks consistency of the two results copies and the separate analysis artifact.
- JavaScript syntax, downloader shell syntax and `git diff --check` passed. The initialization test actually runs preparation against temporary miniature raw inputs with no processed directory; it no longer merely searches for `mkdir` in source.
- Read the [official utility scorer](https://raw.githubusercontent.com/physionetchallenges/evaluation-2019/master/evaluate_sepsis_score.py). The project's new fixed timing/example tests agree with its published equations; no formula discrepancy was found. Downloaded official scorer code was not executed.
- The [public GitHub repository](https://github.com/Nishantbhavsar2009/sepsiswatch) is accessible and its README now presents the six-hour result and chronology correction. This does not establish Vercel deployment parity.
- Inspected existing gallery images, including the central-endpoint table and Method screenshot. They are historical artifacts, not a newly observed browser walkthrough.

Commands used for substantive local verification:

```sh
PYTHONDONTWRITEBYTECODE=1 NUMBA_CACHE_DIR=/tmp/sepsiswatch-review3-numba \
  .venv/bin/python -B -m pytest -q -p no:cacheprovider tests
node web/test_parity.js
node --test web/test_app.js
PYTHONDONTWRITEBYTECODE=1 NUMBA_CACHE_DIR=/tmp/sepsiswatch-review3-numba \
  .venv/bin/python -B scripts/verify.py
```

Used the existing environment and cached data. No dependency installation, dataset download, retraining, result regeneration, deployment, commit or push. The verifier shares production metric code; its passing count is consistency evidence, supplemented by the regression fixtures, not 1,135 independent scientific validations. Other-seed aggregates, ablation training and every secondary artifact were not independently reproduced in this round.

### Live-demo limitation

**I could not reach or interact with `https://sepsiswatch.vercel.app` in this environment.** The web reader reported the URL inaccessible; terminal `curl` failed DNS resolution. Chrome access required approval unavailable under the session policy, and computer use reported its browser host unavailable. I therefore reviewed code and local behavior. These failures do **not** prove the deployment is broken. Current production HTML/assets, desktop/mobile rendering, network/console cleanliness and real-browser accessibility remain unverified. Simulated-DOM tests and existing screenshots cannot certify them.

## Which round-2 items are truly fixed?

| Round-2 item | Disposition | Evidence / qualification |
|---|---|---|
| MUST FIX: claiming the revised threshold preceded seeing B | **Fixed in inspected documentation** | `README.md:37,106`, `web/index.html:94`, `web/app.js:151`, `SPEC.md:5` and `SUBMISSION_PACKAGE.md:71` explicitly distinguish A-only selection from protocol revision after initial B inspection. `VIDEO_SCRIPT.md` includes that caveat. No preregistration claim remains in those surfaces. |
| MUST FIX: saying the replay data is not redistributed; unclear licensing scope | **Fixed as a disclosure/notice finding** | `web/data/NOTICE.md:3–30` identifies the transformed 20-record derivative, retained IDs/demographics, sampling, carry-forward/rounding, added outputs, source notices and ODbL offer. README, `web/index.html:104` and the draft acknowledge redistribution. License copies exist. The demo links point to bundled notice/data/license files. Actual production delivery is unverified; this review does not certify legal interpretation of the source's differing notices. |
| MUST FIX: required video and current live walkthrough | **Still open** | The draft video field remains a recording placeholder (`SUBMISSION_PACKAGE.md:46–47`), its owner checklist is unchecked, and this round could not observe production. A good script is not a completed video. |
| Top change 1: central ≥6 h endpoint, paired intervals and onset sensitivity | **Implemented and verified** | `extra_analysis.py` pairs patient resampling and retains controls when excluding uncertain septic onsets. Results reproduce: **62.8% vs 52.3%, +10.5 points (95% CI 7.6–13.3)**; excluding 236 uncertain-onset cases gives **75.4% vs 64.7%, +10.7 (7.2–14.1)**. Replay now leads with the all-patient endpoint. |
| Top change 2: judge-visible reproducibility and stronger checks | **Implemented and verified within stated scope** | Read-only verifier, missing-artifact failures, tampering tests, behavioral preparation test, numerical utility fixtures, independent loop reference and full-precision replay checks all execute successfully. README provides cached-data and full-pipeline paths, limitations and a pipeline diagram. |
| Top change 3: honest two-minute demo | **Script fixed; delivery incomplete** | Paused slider cues avoid autoplay timing; script states the selected case and NEWS2 tie, switches settings explicitly, shows a control and names the protocol limits. Recording/upload/viewing proof is absent. |
| Other SHOULD FIX: exposure definitions, score/onset wording, public docs | **Fixed in inspected source/docs** | Full-stay matching versus onset-censored workload is explicit; scores are uncalibrated; chart legend says inferred onset; README no longer relies on ignored submission notes for limitations; direct baseline references and updated SPEC exist. Horizontal table wrappers and keyboard tabs are implemented, but rendered usability remains unverified. |

The **five original round-1 implementation findings remain fixed**: processed-directory creation, exhaustive NEWS2 rounding/bands, label-independent full-stay matching with separate A-selected primary cutoffs, replay/evaluator accounting, and opening-case/cohort selection disclosure. Current tests and saved-model verification support that conclusion; Patient 12 still reports its 32-hour catch and earlier false firing correctly.

## Remaining / NEW MUST FIX

### 1. Submission gate — Record, upload and verify the required video

The [official rules](https://ai-for-medicine.devpost.com/rules) require an end-to-end video of **at least 60 seconds**. No actual viewing URL or verified duration was available; `VIDEO_SCRIPT.md` explicitly says recording is outstanding.

**Acceptance:** a publicly viewable or unlisted link works in a signed-out/private window; duration is ≥60 seconds; the actual project works on screen; narration matches the recorded build. Include the successful selected case, the NEWS2 tie, a false-alarm case and the all-cohort evidence. Owner handles upload/form/submission.

### 2. Submission gate — Verify the current production build and its evidence path

This remains unverified, rather than a reproduced live-site defect. `CODEX_CHANGES.md` and the local package explicitly leave publication/production checks outstanding. The public README's newer content does not establish which build Vercel serves.

**Acceptance:** observe the live URL in a private desktop window and on a narrow screen. Verify `logic.js`, both JSON requests, `data/NOTICE.md` and the bundled license; confirm Replay shows **62.8% vs 52.3%**, Evaluation includes paired intervals and chronology, Patient 12/Balanced gives the 32-hour catch, and a control shows false alarms. Exercise all presets, slider, playback and tab keys; check tables and console/network failures. Use the same build for the video and gallery. Publication, if needed, requires a separately authorized owner action; none was performed here.

**No new blocking source-code or central-result bug was demonstrated.** The smaller claim clarifications below are SHOULD FIX; they do not overturn the verified primary result.

## Top 3 changes most likely to win

### 1. Close the live/video gates with one clear, observed two-minute demonstration

**Highest priority; roughly 1–2 hours plus any publication work.** The science has improved enough that more local polishing has lower return than proving a stranger can actually view it. Follow the existing paused script, keep text readable, show the seven-hour example within 35 seconds, then move to the six-hour population result and its alarm cost. Show a control before finishing with limits and reproducibility. Have one unfamiliar viewer explain back what the comparison means; fix the specific confusion they encounter.

This directly addresses Demo Quality and the required submission artifact. Do not spend this time building another feature.

### 2. Stress-test the locked result against the warning window and alert cooldown

**Highest remaining scientific return; roughly 1–2 hours using saved scores, without retraining.** The published 12/24/48-hour table uses the retrospective B-matched threshold and includes onset; it does not test robustness of the central locked **6–48-hour** endpoint. The 24-hour cooldown is also an unvalidated workflow choice.

I ran a read-only diagnostic on cached B scores, retaining the existing A-selected NEWS2≥5-matched cutoff and baseline threshold:

| Qualifying warning interval, 24 h cooldown | SepsisWatch sensitivity | Incomplete NEWS2≥5 sensitivity |
|---|---:|---:|
| 6–12 h before inferred onset | 21.1% | 16.5% |
| 6–24 h | 48.9% | 36.6% |
| 6–48 h, published primary endpoint | 62.8% | 52.3% |

Workload is unchanged across those window definitions: **44.0 vs 49.0 alerts/100 patient-days**. With a **6 h cooldown**, unchanged cutoffs instead give **63.1% vs 53.3%** at 6–48 h, but workloads become **95.9 vs 95.1**. The advantage in sensitivity persists in these diagnostics; the “fewer alerts” statement depends on the specified policy.

Publish a compact sensitivity grid with paired uncertainty, keeping the original primary endpoint and cutoffs fixed. Label altered-cooldown analyses as fixed-cutoff stress tests: their cutoffs are not re-matched on A for the new policy. Do not choose a new headline from whichever B cell looks best. These review diagnostics are not new clinical evidence or replacement estimates; no stored artifact was changed.

### 3. Make every short claim and secondary metric identify its actual experiment

**Roughly 30–60 minutes, then owner rehearsal.** The long methods are much better than the remaining shorthand:

- `SUBMISSION_PACKAGE.md:34` says “NEWS2” and “onset” without the qualifiers used in the README. Suggested replacement: **“Retrospective ICU benchmark: 63% warned 6–48 h before inferred onset versus 52% for incomplete NEWS2, with 44 vs 49 alerts/100 patient-days. Research only.”**
- `README.md:55`: explicitly say its 12 h-window result uses the **retrospective hospital-B-matched cutoff**; `train_eval.py:135–140` establishes this. The site already labels that table correctly.
- `README.md:59` and the site's utility note: say utility uses a **separate A-optimized threshold and per-hour binary predictions**, not the headline cutoff's 24 h cooldown firing stream (`train_eval.py:162–169`). Also label the sensitivity/burden curve as the secondary **0–48 h endpoint**, rather than letting it inherit the new six-hour headline by implication.
- Refresh only screenshots that disagree with the final build. The central-table screenshot already contains the paired six-hour results; the existing Method screenshot predates the added central-endpoint bullet. Historical screenshots do not prove current production operation.

Have the owner explain, without reading: why the model score is not a calibrated probability; which data selected each threshold; why revised-protocol chronology matters; why incomplete NEWS2 is weaker than its bedside version; and why the selected replay case cannot establish the cohort result. The rules explicitly allow questions about the method. Clear answers are worth more now than another model.

## Rule compliance and final judgment

The public repository, Evaluation section, reproduction instructions, attribution notices and explicit AI roles are present. The local description includes beneficiaries/harms, limits and another-month work. No required sponsor integration is specified. Owner eligibility, registration and the actual Devpost entry were not authenticated. The video remains outstanding. The [official deadline](https://ai-for-medicine.devpost.com/rules) is **5 December 2026, 10:15 IST** (4 December, 23:45 EST).

**I would shortlist this for Excellence in Research & Reproducibility, conditional on closing the delivery gates.** It now has a defensible primary comparison, uncertainty, honest protocol history and executable evidence. Grand Prize remains possible but unproven: algorithmic novelty is modest, clinical/workflow validation is absent, and the final viewing experience is still unobserved. The strongest final sprint is delivery first, alert-policy robustness second, and precise presentation third. Only `REVIEW3.md` was added in this review.
