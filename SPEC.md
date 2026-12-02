# SPEC: SepsisWatch

Goal: judge-friendly early sepsis warning with rigorous external evaluation vs qSOFA/NEWS2.
Data: PhysioNet/CinC 2019 (hospital A train, hospital B external test). Model: LightGBM on causal hourly features (98), 5 seeds.
Primary endpoint: at least one firing 6–48 h before inferred onset, using thresholds selected on hospital-A validation only and applied unchanged to hospital B. Report paired patient-bootstrap differences and onset sensitivity excluding first-row-positive/beyond-stay cases while retaining controls. This protocol was added after initial B results were inspected; it is not pre-registered.
Secondary metrics: catches in the inclusive 0–48 h window, median lead (h), total/false alerts per 100 onset-censored patient-days, firings per patient caught, all-recorded-hours AUROC, CinC utility (re-implemented).
Demo: static site, 20 seeded-random held-out hospital-B patients replayed hour by hour; scores precomputed, TreeSHAP drivers; presets from validation-chosen thresholds; Evaluation and Method tabs.
Out of scope: live inference, user-entered data, any claim of clinical validity.
Decisions: qSOFA/NEWS2 lack GCS/O2 (disclosed); one fixed primary seed. Separate retrospective B-matched analysis uses whole-stay exposure without labels for threshold matching; its displayed workload is onset-censored and need not match exactly.

# PRD: Review closeout (2 December 2026)

## 1. Problem
Remaining review gaps weaken scientific verification and make the first-minute presentation inconsistent with the six-hour endpoint.

## 2. Goal
Close feasible code/docs items using existing saved models, scores and artifacts.

## 3. Success Criteria
Full Python/JavaScript suites pass; read-only verification reproduces central endpoints and all exported replay decisions from full-precision scores; README, demo and submission draft agree.

## 4. Users
Judges, researchers reproducing the experiment, and the owner preparing the demo.

## 5. Scope
In scope: tests and verification, central-endpoint presentation, keyboard controls, protocol and attribution corrections, deterministic video cues, handoff report.
Out of scope: training, dataset downloads, deployment, git publication, registration/submission, human validation and recording.

## 6. Existing System Check
The original five implementation findings are fixed. Paired bootstrap and onset sensitivity already exist in extra_analysis.py; verify.py currently checks only part of the headline. Replay parity fixtures exist but lack persistent application-control and full-precision checks. Extend these paths without new dependencies.

## 7. Constraints
Local changes only; keep saved estimates and model unchanged; preserve attribution and disclose revised-protocol chronology. No clinical-outcome claims.

## 8. Proposed Approach
Test and extend existing verification/analysis entry points, make the six-hour endpoint visible on Replay, and align public documentation and owner instructions.

## 9. Implementation Plan
1. Add regression tests before behavior changes.
2. Extend read-only verification; make the paired analysis import-safe and test its definitions.
3. Align the headline and tab controls, attribution, README, and video draft.
4. Run full suites and saved-artifact verification; record evidence and skipped human gates in CODEX_CHANGES.md.

## 10. Risks
Accidental changes to stored bootstrap results, rounded scores shifting alerts, misleading license conclusions, and claiming local checks certify production rendering. Verify each explicitly.

## 11. Open Questions
Owner must supply the video and production/private-window/real-device walkthrough. No pending question blocks local code/docs work.

## 12. Approval
Implementation authorized by the owner's explicit request to implement remaining code/docs review items. Publication and owner-only gates remain outside that authorization.
