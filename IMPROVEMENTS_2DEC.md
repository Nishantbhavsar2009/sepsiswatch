# SepsisWatch: judge-polish pass (preview branch only)

Date: 3 Dec 2026 (owner request: "Yes, preview branch"). Branch `judge-polish`, cut from `master` at 2ee1ad7.
Production (https://sepsiswatch.vercel.app) was **not** touched: no `--prod`, no promote, no alias.

- **Preview URL:** https://sepsiswatch-11gpddscp-nishant-bhavsars-projects-d801cb7c.vercel.app
  - `vercel inspect` reports `target: preview`, status Ready.
  - An anonymous `curl` gets **HTTP 302**. That's expected: Vercel Deployment Protection redirects to Vercel login. Open it while logged in to Vercel.
- **Production check:** `curl -s https://sepsiswatch.vercel.app/ | shasum` gave `4dd1d8138001f99337b5d7917e14af8486ced208` before and after this pass, so production is unchanged.

## Mock 3-judge panel (official criteria, 25% each)

Panel: (1) a clinician-researcher, (2) an ML reproducibility reviewer, (3) a product and demo judge. The baseline is the REVIEW4 consensus.

| Criterion | Before | After | Why it moved (or didn't) |
|---|---:|---:|---|
| Technical Depth | 8 | 8 | No model change. Nothing new to credit. |
| Rigor & Reproducibility | 9 | 9 | No numbers changed. New UI numbers are read from `results.json`, and tests pin them. |
| Clinical Relevance & Honesty | 9 | 9 (stronger 9) | The residual false-alarm load is now on the first screen, care-process drivers are tagged, and "what the model cannot see" is stated. This answers the "is it a clock?" objection more directly but doesn't settle it. |
| Demo Quality | 8 (provisional) | 9 (provisional) | The first 30 s now show the headline experiment (17 h vs 7 h on the same stay), the alarm trade-off at a glance, a readable threshold crossing and a plain-language "why now". Still provisional: the final video link is missing. |
| **Total** | **34/40 (85)** | **35/40 (87.5)** | |

### Top 5 judge-visible changes considered (ranked)
1. **Open on the headline setting** (REVIEW4 #2). The demo used to open on Balanced, where model and NEWS2 tie at hour 68. *Done.*
2. **Alarm-fatigue story up top** (REVIEW4 #4): per-100 framing, residual false alarms, and 20-bed arithmetic labelled as illustration. *Done.*
3. **Explain what the AI sees and why it alerted**: a "why now" sentence, care-process tags, and a can/cannot-see disclosure (REVIEW4 #3, honesty part only). *Done.*
4. **Accessibility and mobile**: skip link, a live chart text alternative, reduced-motion support, and a better mobile order. *Done.*
5. **README top section**: a 30-second walkthrough and the headline table. *Done.*
- Not done (out of scope today): the stratified length-of-stay and measurement diagnostics (these would add new numbers) and extending `verify.py` for the policy grid. Both are REVIEW4 #3 and #5.

## What changed (commit 2338dee, web/ + README only)
- `web/app.js`
  - The default preset is now `news5`. The unchanged default-case rule still selects Patient 5, and the disclosure is updated to say so.
  - The `news5` option is relabelled "Headline: NEWS2 ≥ 5 workload, threshold locked on hospital A".
  - The replay chart uses a square-root y-scale, labelled on the axis. On a linear scale the 1.7% threshold sat on the floor.
  - Added a "why now" line, care-process tags with grey bars, and ≥ 6 h endpoint badges in the verdict.
  - The chart `aria-label` now updates every hour.
  - `prefers-reduced-motion` now starts the replay paused.
- `web/index.html`: skip link, alarm-fatigue strip, "What the model can and cannot see" details, updated selection disclosure.
- `web/style.css`: styles for the above. Below 600 px the strip moves under the replay so the chart comes sooner.
- `web/test_app.js`: the Patient 12 test now selects Balanced explicitly. Four new tests cover:
  - the headline opening (17 h vs 7 h)
  - the strip values (63/52/37, 44.0/49.0, 39.8/45.8, 8.8/9.8, 8.0/9.2)
  - the why-now line and care-process tags
  - the under-6 h endpoint flag
- `README.md`: "Try it in 30 seconds", the headline table with false-alert rates, and short notes on what the model sees and why it alerts. The hero caption now notes that the GIF predates the default change.

**Numbers:** every displayed figure comes from `web/data/results.json` or `patients.json`. The 20-bed values are rate × 20 / 100 and are labelled "arithmetic illustration, not a forecast". No retraining, data download or artifact change.

## Verification
- Web tests: `node --test web/test_app.js` passed 11/11. `node web/test_parity.js` matched 120/120.
- Python tests: `pytest tests` passed 38 tests (36 existing warnings).
- Playwright smoke test against local `python -m http.server` serving `web/`, at 1366 px, 390 px and with reduced motion:
  - opens on `news5` / Patient 5; the end verdict says "caught 17 h" vs NEWS2 "7 h", both meeting the ≥ 6 h endpoint
  - no horizontal overflow, no console errors, no 4xx
  - the skip link is the first Tab stop
  - reduced motion starts paused at hour 0

## Owner steps to ship
1. Log in to Vercel and open the preview URL above. Check it on a laptop and a phone:
   - opens on the Headline setting with Patient 5
   - Skip to end shows 17 h vs 7 h
   - Patient 13 shows one false alarm each from the model and NEWS2
   - Patient 12 on Balanced shows the 32 h catch
   - Evaluation tab is unchanged
2. If happy, merge and push:
   ```sh
   git checkout master && git merge judge-polish && PATH=$PWD/.venv/bin:$PATH git push
   ```
   The `PATH` prefix is needed because the pre-push hook runs pytest.
3. Production deploy, run only after you approve it (by you, or by Claude on your explicit say-so). This is the NOTES.md method:
   ```sh
   D=$(mktemp -d) && git archive master web | tar -x -C $D --strip-components=1 && cd $D && vercel link --yes --project sepsiswatch && vercel deploy --prod --yes
   ```
4. Confirm the live `index.html`/`app.js` match `master`, then open the live site in a private window.

## Follow-ups after merging
- **VIDEO_SCRIPT.md** (lines 12–13, 21–22) tells you to select Balanced and says "NEWS2 ties here".
  - Easiest option: leave the default (Headline) and scrub to hour 58 (SepsisWatch alert), then 68 (NEWS2), then onset 75.
  - Narration change: "the model alerts at hour 58, seventeen hours before inferred onset; NEWS2 at 68, seven hours; qSOFA never fires. Selected example, not the evidence."
  - Also mention the alarm-fatigue strip: most alerts from both are still false.
  - The current script still works if you choose Balanced manually.
- **SUBMISSION_PACKAGE.md**
  - Gallery shot 1 and `media/hero.gif` show the Balanced view. They are still accurate as captioned, but a fresh capture of the Headline view (`scripts/media/`) would match the new opening.
  - Checklist line 135 still says production serves 2ed5d67. Update it after the deploy.
- `og.png` is unchanged. It still shows the replay, so it's fine as is.
