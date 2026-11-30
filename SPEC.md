# SPEC: SepsisWatch

Goal: judge-friendly early sepsis warning with rigorous external evaluation vs qSOFA/NEWS2.
Data: PhysioNet/CinC 2019 (hospital A train, hospital B external test). Model: LightGBM on causal hourly features (98), 5 seeds.
Metrics (clinical units): early-catch sensitivity within 48 h before onset, median lead (h), alerts/100 patient-days, alerts per early catch, matched-burden comparison with bootstrap CIs, hour AUROC, CinC utility (re-implemented).
Demo: static site, 20 seeded-random held-out hospital-B patients replayed hour by hour; scores precomputed, TreeSHAP drivers; presets from validation-chosen thresholds; Evaluation and Method tabs.
Out of scope: live inference, user-entered data, any claim of clinical validity.
Decisions: qSOFA/NEWS2 lack GCS/O2 (disclosed); one fixed primary seed; matching baselines' burden label-free on hospital B.
