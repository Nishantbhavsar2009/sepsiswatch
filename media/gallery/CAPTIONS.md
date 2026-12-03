# Devpost gallery: SepsisWatch

Captured from the live site (https://sepsiswatch.vercel.app, build 2ed5d67) on 2 Dec 2026 with Playwright. Shot 1 (and the README `media/hero.gif`) were recaptured on 3 Dec 2026 from live build 79e9f00 so the driver panel reads "Lab values recorded so far"; nothing else in them changed:
1600x900 viewport at device scale 1.2, so each 16:9 PNG is 1920x1080. Upload in this order.
The thumbnail is a 1:1 crop-and-arrange of screenshot 1 (header, chart card and status card from the same frame).

| File | Caption |
|---|---|
| `0-thumbnail-1x1.png` (640x640) | Thumbnail: SepsisWatch replay at hour 68 of a selected held-out ICU stay, alert above threshold. |
| `1-replay-alert-before-onset.png` | Selected illustrative held-out ICU stay: the model and NEWS2 alert at hour 68, 7 h before inferred onset; qSOFA does not fire. |
| `2-verdict-and-alert-cost.png` | Same stay at the threshold matched to NEWS2's workload on hospital A, with the alert cost across all 20,000 hospital-B patients (63% vs 52% warned at least 6 h ahead; 44.0 vs 49.0 alerts per 100 patient-days). |
| `3-evaluation-locked-external-test.png` | Central endpoint: alert at least 6 h before inferred onset. Thresholds selected on hospital A only, applied unchanged to hospital B; paired-bootstrap 95% CIs and the cooldown/window sensitivity check. |
| `4-sensitivity-vs-alert-burden.png` | Secondary: 48 h-window sensitivity vs alert burden on hospital B (threshold sweep), with qSOFA and NEWS2 operating points. |
| `5-method-and-limitations.png` | How alerts are scored, and the limitations we found. |
| `6-control-patient-false-alarms.png` | A control who never met the sepsis label: at the NEWS2-workload setting both SepsisWatch and NEWS2 fire one false alarm here. |

Shot 1 is a selected success, not a representative sample (disclosed on the page). Numbers match `web/data/results.json` at build 2ed5d67.
