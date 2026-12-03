/* SepsisWatch demo: static replay of precomputed model scores. No network calls beyond two JSON files. */
(function () {
  "use strict";
  const WINDOW = 48;
  const $ = (id) => document.getElementById(id);
  const fmt = (v, d = 1) => (v === null || v === undefined || Number.isNaN(v) ? "n/a" : Number(v).toFixed(d));
  const pct = (v, d = 0) => (v * 100).toFixed(d) + "%";
  // Opens on the headline setting (threshold locked on hospital A to match NEWS2>=5's alert workload).
  // Respect prefers-reduced-motion: start paused instead of auto-playing.
  const reduceMotion = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  let DATA = null, RES = null, S = { pi: 0, hour: 0, preset: "news5", timer: null, playing: !reduceMotion, speed: 200 };
  // Timing and charting features: they describe how the patient is being monitored, not physiology.
  const isProcess = (name) => /^Hours in ICU$|^Hours hospital->ICU$|^Lab values recorded so far$|^Hours since /.test(name);

  // ---- alert logic (identical rules to src/sepsiswatch/metrics.py) ----
  const L = window.SWLogic;
  const firings = (series, thr, upto) => L.scored(series, thr, patient().onset, upto);
  const preset = () => DATA.presets.find((p) => p.key === S.preset);
  const patient = () => DATA.patients[S.pi];
  function presetStats(key) {
    if (key === "low") return RES.budget_points[0].B;
    if (key === "balanced") return RES.budget_points[1].B;
    if (key === "sensitive") return RES.budget_points[2].B;
    return RES.locked_matched_B["NEWS2>=5"].model_B;
  }

  // ---- charts ----
  function riskChart() {
    const p = patient(), thr = preset().threshold, h = S.hour;
    const W = 760, H = 270, L = 44, R = 14, T = 14, B = 34;
    const n = p.n_hours, xmax = Math.max(n - 1, 1);
    // Square-root y-scale so low thresholds (the headline setting is ~1.7%) and the crossing stay visible.
    const ymax = Math.max(0.1, Math.min(1, Math.max(Math.max.apply(null, p.risk), thr) * 1.15));
    const x = (t) => L + (t / xmax) * (W - L - R), y = (v) => T + (1 - Math.sqrt(Math.max(0, v) / ymax)) * (H - T - B);
    let s = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" font-size="11" font-family="inherit">`;
    for (let i = 0; i <= 4; i++) { const v = ymax * (i / 4) ** 2; s += `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" stroke="#e2e8f0"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end" fill="#475569">${pct(v, v > 0 && v < 0.1 ? 1 : 0)}</text>`; }
    s += `<text x="${L - 32}" y="${T + 2}" fill="#475569" font-size="10" transform="rotate(-90 ${L - 32} ${T + 2})" text-anchor="end">score (square-root scale)</text>`;
    const step = n > 80 ? 20 : 10;
    for (let t = 0; t < n; t += step) s += `<text x="${x(t)}" y="${H - 16}" text-anchor="middle" fill="#475569">${t}</text>`;
    s += `<text x="${(L + W - R) / 2}" y="${H - 2}" text-anchor="middle" fill="#475569">hours since ICU admission</text>`;
    const onsetShown = p.onset !== null && h >= p.onset;
    if (onsetShown) {
      const x0 = x(Math.max(0, p.onset - WINDOW)), x1 = x(Math.min(p.onset, xmax));
      s += `<rect x="${x0}" y="${T}" width="${Math.max(0, x1 - x0)}" height="${H - T - B}" fill="#fee2e2" opacity="0.55"/>`;
      s += `<line x1="${x1}" x2="${x1}" y1="${T}" y2="${H - B}" stroke="#dc2626" stroke-width="2"/><text x="${x1 - 4}" y="${H - B - 6}" text-anchor="end" fill="#b91c1c" font-weight="600">inferred onset (h${p.onset})</text>`;
    }
    // future region greyed
    if (h < xmax) s += `<rect x="${x(h)}" y="${T}" width="${W - R - x(h)}" height="${H - T - B}" fill="#f1f5f9" opacity="0.8"/>`;
    // threshold
    s += `<line x1="${L}" x2="${W - R}" y1="${y(thr)}" y2="${y(thr)}" stroke="#0d9488" stroke-dasharray="5 4"/><text x="${L + 4}" y="${y(thr) - 4}" fill="#0f766e">alert threshold ${pct(thr, 1)}</text>`;
    // risk polyline up to h
    let d = "";
    for (let k = 0; k <= h; k++) d += (k ? "L" : "M") + x(k).toFixed(1) + "," + y(Math.min(p.risk[k], ymax)).toFixed(1);
    s += `<path d="${d}" fill="none" stroke="#0f172a" stroke-width="2"/>`;
    s += `<circle cx="${x(h)}" cy="${y(Math.min(p.risk[h], ymax))}" r="4" fill="#0f172a"/>`;
    // markers
    const ours = firings(p.risk, thr, h), qs = firings(p.qsofa, 2, h), nw = firings(p.news2, 5, h);
    qs.forEach((k) => (s += `<path d="M${x(k)},${H - B - 14} l6,6 l-6,6 l-6,-6z" fill="#d97706"><title>qSOFA fires at hour ${k}</title></path>`));
    nw.forEach((k) => (s += `<circle cx="${x(k)}" cy="${H - B - 30}" r="5" fill="#6d28d9"><title>NEWS2 fires at hour ${k}</title></circle>`));
    ours.forEach((k) => (s += `<g><line x1="${x(k)}" x2="${x(k)}" y1="${T}" y2="${H - B}" stroke="#0d9488" stroke-width="2"/><path d="M${x(k)},${T} h14 l-4,6 l4,6 h-14z" fill="#0d9488"/><title>SepsisWatch alert at hour ${k}</title></g>`));
    return s + "</svg>";
  }

  function spark(vals, h, color) {
    const seen = vals.slice(0, h + 1).map((v) => (v === null ? NaN : v));
    const f = seen.filter((v) => !Number.isNaN(v));
    if (f.length < 2) return '<svg viewBox="0 0 100 30"></svg>';
    const mn = Math.min.apply(null, f), mx = Math.max.apply(null, f), r = mx - mn || 1, n = vals.length - 1 || 1;
    let d = "";
    seen.forEach((v, i) => { if (!Number.isNaN(v)) d += (d ? "L" : "M") + ((i / n) * 100).toFixed(1) + "," + (28 - ((v - mn) / r) * 26).toFixed(1); });
    return `<svg viewBox="0 0 100 30" preserveAspectRatio="none"><path d="${d}" fill="none" stroke="${color}" stroke-width="1.6" vector-effect="non-scaling-stroke"/></svg>`;
  }

  const VITALS = [["hr", "Heart rate", "/min", 0], ["rr", "Resp. rate", "/min", 0], ["sbp", "Systolic BP", "mmHg", 0], ["map", "Mean art. pressure", "mmHg", 0],
    ["temp", "Temperature", "C", 1], ["spo2", "O2 saturation", "%", 0], ["lactate", "Lactate", "mmol/L", 1], ["wbc", "White cells", "x1000/uL", 1]];

  // ---- render ----
  function render() {
    const p = patient(), h = S.hour, pr = preset();
    $("hourLabel").textContent = "ICU hour " + h + " of " + (p.n_hours - 1);
    $("hourSlider").max = p.n_hours - 1; $("hourSlider").value = h;
    $("riskChart").innerHTML = riskChart();
    const fired = (series, thr) => { const f = firings(series, thr, h); return f.length ? "at hour " + f.join(", ") : "not yet"; };
    $("riskChart").setAttribute("aria-label", `Patient ${S.pi + 1}, ICU hour ${h} of ${p.n_hours - 1}: model score ${pct(p.risk[h], 1)} against an alert threshold of ${pct(pr.threshold, 1)}. SepsisWatch alerts ${fired(p.risk, pr.threshold)}; NEWS2 ${fired(p.news2, 5)}; qSOFA ${fired(p.qsofa, 2)}.` + (p.onset !== null && h >= p.onset ? ` Inferred sepsis onset at hour ${p.onset}.` : ""));
    $("riskNow").textContent = pct(p.risk[h], p.risk[h] < 0.1 ? 1 : 0);
    const ours = firings(p.risk, pr.threshold, h), active = p.risk[h] >= pr.threshold;
    const st = $("alertState");
    const past = p.onset !== null && h > p.onset;
    st.textContent = past ? "Past onset: alerts are no longer scored" : active ? "ALERT: risk above threshold" : ours.length ? "Alert fired earlier (risk now below threshold)" : "No alert";
    st.className = "alertstate" + (active || ours.length ? " on" : "");
    $("qsNow").textContent = p.qsofa[h]; $("nwNow").textContent = p.news2[h];
    $("vitals").innerHTML = VITALS.map(([k, label, unit, d]) => `<div class="vit"><small>${label}</small><b>${fmt(p[k][h], d)}</b> <small style="display:inline">${unit}</small>${spark(p[k], h, "#334155")}</div>`).join("");
    const dr = p.drivers[h];
    const mx = Math.max.apply(null, dr.map((r) => r[1]).concat([0.01]));
    $("drivers").innerHTML = dr.length ? dr.map((r) => { const pr2 = isProcess(r[0]); return `<div class="row${pr2 ? " proc" : ""}"><span>${r[0]}${r[2] !== null ? " = " + r[2] : ""}${pr2 ? ' <span class="tag">care-process</span>' : ""}</span><div class="bar" style="width:${Math.max(4, (r[1] / mx) * 100)}%" title="+${r[1]} log-odds"></div></div>`; }).join("") : '<p class="fine">Nothing pushing risk above baseline this hour.</p>';
    const above = p.risk[h] >= pr.threshold, top = dr.slice(0, 3).map((r) => r[0] + (isProcess(r[0]) ? " (care-process)" : ""));
    $("whyNow").innerHTML = `Hour ${h}: score <b>${pct(p.risk[h], 1)}</b> is <b>${above ? "at or above" : "below"}</b> the ${pct(pr.threshold, 1)} alert threshold.` +
      (top.length ? ` Biggest pushes up: ${top.join("; ")}.` : "");
    verdict(); cost();
  }

  function verdict() {
    const p = patient(), h = S.hour, pr = preset(), on = p.onset;
    const sm = (series, thr) => L.summary(firings(series, thr, h), on);
    const o = sm(p.risk, pr.threshold), q = sm(p.qsofa, 2), n = sm(p.news2, 5);
    const line = (name, m) => `${name}: ${m.all.length ? m.all.length + " alert" + (m.all.length > 1 ? "s" : "") + " so far, first at hour " + m.all[0] : "no alert yet"}`;
    const rows = [`<p><b class="good">${line("SepsisWatch", o)}</b></p><p>${line("NEWS2 &ge; 5", n)}</p><p>${line("qSOFA &ge; 2", q)}</p>`];
    if (on !== null && h >= on) {
      const verd = (name, m) => m.firstWin < 0 ? `${name}: <b>missed</b> (no alert in the ${L.WINDOW} h before onset)${m.falseCount ? "; " + m.falseCount + " earlier false alert" + (m.falseCount > 1 ? "s" : "") : ""}` : `${name}: <b>caught ${on - m.firstWin} h before onset</b> ${on - m.firstWin >= 6 ? '<span class="ok">meets the &ge; 6 h endpoint</span>' : '<span class="no">under 6 h: misses the central endpoint</span>'} (first in-window alert at hour ${m.firstWin})${m.falseCount ? "; " + m.falseCount + " other alert" + (m.falseCount > 1 ? "s" : "") + " outside the window counted as false" : ""}`;
      rows.push(`<hr><p class="bad"><b>Sepsis onset at hour ${on}.</b> Scoring stops here, exactly as in the evaluation; the curve keeps playing but later alerts are not counted.</p><p>${verd("SepsisWatch", o)}</p><p>${verd("NEWS2 &ge; 5", n)}</p><p>${verd("qSOFA &ge; 2", q)}</p>`);
    } else if (on === null && h >= p.n_hours - 1) {
      rows.push(`<hr><p class="neutral"><b>This patient never met the sepsis label.</b> Every alert above was a false alarm: SepsisWatch ${o.all.length}, NEWS2 ${n.all.length}, qSOFA ${q.all.length}.</p>`);
    } else rows.push('<p class="fine">Outcome is hidden until the replay reaches it.</p>');
    $("verdict").innerHTML = rows.join("");
  }

  function cost() {
    const pr = preset(), m = presetStats(pr.key), nw = RES.baselines.B["NEWS2>=5"], qs = RES.baselines.B["qSOFA>=2"];
    const row = (name, s, cls) => `<tr class="${cls || ""}"><td>${name}</td><td>${pct(s.sensitivity_early)}</td><td>${pct(s.sensitivity_min6h)}</td><td>${fmt(s.alerts_per_100_patient_days)}</td><td>${fmt(s.false_alerts_per_100_patient_days)}</td></tr>`;
    const fair = pr.key === "news5" ? "" : row("SepsisWatch <small>(NEWS2 &ge; 5 workload matched on A)</small>", presetStats("news5"), "us");
    const fairNote = pr.key === "news5" ? "" : ` <b>Compare rows with similar alert workload:</b> this setting fires ${fmt(m.alerts_per_100_patient_days)} alerts per 100 patient-days, far fewer than NEWS2 &ge; 5 (${fmt(nw.alerts_per_100_patient_days)}), so it catches fewer. The second row is the like-for-like comparison.`;
    $("costBox").innerHTML = `<div class="cost tw"><table><thead><tr><th scope="col"><span class="sr-only">Alert rule</span></th><th>Septic caught in 48 h window</th><th>...with &ge; 6 h warning</th><th>Alerts / 100 pt-days</th><th>of which false</th></tr></thead><tbody>${row("SepsisWatch <small>(this setting)</small>", m, "us")}${fair}${row("NEWS2 &ge; 5", nw)}${row("qSOFA &ge; 2", qs)}</tbody></table></div><p class="fine">Hospital B, ${RES.data.B_patients.toLocaleString()} patients (${RES.data.B_sepsis.toLocaleString()} septic, ${pct(RES.data.B_prevalence, 1)} prevalence). Every SepsisWatch threshold was fixed on hospital-A validation data and applied unchanged. ${pr.target ? "This one targeted ~" + pr.target + " alerts/100 patient-days on validation and realised " + fmt(m.alerts_per_100_patient_days) + " on B." : "This one matches NEWS2 &ge; 5's alert rate on hospital-A validation; on B it fires " + fmt(m.alerts_per_100_patient_days) + " vs " + fmt(nw.alerts_per_100_patient_days) + "."}${fairNote}</p>`;
  }

  // ---- playback ----
  function tick() {
    const p = patient();
    if (S.hour >= p.n_hours - 1) { S.playing = false; setPlay(); return; }
    S.hour++; render();
  }
  function setPlay() {
    clearInterval(S.timer);
    $("playBtn").textContent = S.playing ? "Pause" : "Play";
    if (S.playing) S.timer = setInterval(tick, S.speed);
  }
  function selectPatient(i) { S.pi = i; S.hour = 0; S.playing = true; setPlay(); render(); }

  // ---- evaluation tab ----
  function evalTab() {
    const r = RES, B = r.baselines.B, LK = r.locked_matched_B, M = r.matched_primary_B;
    const ci = (s, k) => `${pct(s.ci95[k][0])} to ${pct(s.ci95[k][1])}`;
    const names = ["NEWS2>=5", "NEWS2>=7", "qSOFA>=2"], nm = (k) => k.replace(">=", " &ge; ");
    const tr = (label, s, us) => `<tr class="${us ? "us" : ""}"><td>${label}</td><td>${pct(s.sensitivity_early, 1)} <small>(${s.ci95 ? ci(s, "sensitivity_early") : ""})</small></td><td>${pct(s.sensitivity_min6h, 1)}</td><td>${fmt(s.alerts_per_100_patient_days)}</td><td>${fmt(s.false_alerts_per_100_patient_days)}</td><td>${fmt(s.alerts_per_early_catch)}</td></tr>`;
    const head = '<thead><tr><th scope="col"><span class="sr-only">Alert rule</span></th><th>Septic caught in 48 h window (95% CI)</th><th>...with &ge; 6 h warning</th><th>Alerts / 100 pt-days</th><th>of which false</th><th>Firings per patient caught*</th></tr></thead>';
    const locked = names.map((k) => tr(`SepsisWatch, threshold matched to ${nm(k)} on hospital A`, LK[k].model_B, true) + tr(`${nm(k)} (baseline)`, B[k])).join("");
    const matched = names.map((k) => tr(`SepsisWatch matched to ${nm(k)} on hospital B`, M[k].model, true)).join("");
    const bud = r.budget_points.map((b) => `<tr><td>${b.target_A_val_rate}</td><td>${fmt(b.threshold, 3)}</td><td>${pct(b.A_val.sensitivity_early)} / ${fmt(b.A_val.alerts_per_100_patient_days)}</td><td>${pct(b.B.sensitivity_early)} / ${fmt(b.B.alerts_per_100_patient_days)}</td></tr>`).join("");
    const ws = Object.entries(r.window_sensitivity_B).map(([w, v]) => `<tr><td>last ${w} h before onset</td><td>${pct(v["model_at_NEWS2>=5_rate"].sensitivity_early)}</td><td>${pct(v["NEWS2>=5"].sensitivity_early)}</td><td>${pct(v["qSOFA>=2"].sensitivity_early)}</td></tr>`).join("");
    const ss = r.seed_summary, ab = r.ablation_no_care_process_features, u = r.utility, d = r.data;
    const S6 = r.six_hour["NEWS2>=5"].warning_ge_6h.all_patients, S6c = r.six_hour["NEWS2>=5"].warning_ge_6h.certain_onset_only;
    const ci2 = (a) => `${(a[0] * 100).toFixed(1)} to ${(a[1] * 100).toFixed(1)}`;
    const PS = r.policy_sensitivity;
    const psRow = (blk, R, W) => { const x = PS[blk]["R" + R + "_W" + W]; return `<td>${pct(x.model_sensitivity)} vs ${pct(x.baseline_sensitivity)}<br><small>+${(x.sensitivity_difference * 100).toFixed(1)} (${ci2(x.sensitivity_difference_ci95)}); ${fmt(x.model_alerts_per_100_patient_days)} vs ${fmt(x.baseline_alerts_per_100_patient_days)} alerts</small></td>`; };
    const psTable = (blk) => PS.cooldowns_h.map((R) => `<tr class="${R === 24 ? "us" : ""}"><td>${R} h cooldown${R === 24 ? " (primary)" : ""}</td>${PS.windows_h.map((W) => psRow(blk, R, W)).join("")}</tr>`).join("");
    const six = names.map((k) => ["all_patients", "certain_onset_only"].map((sn) => { const x = r.six_hour[k].warning_ge_6h[sn]; return `<tr class="${sn === "all_patients" ? "us" : ""}"><td>vs ${nm(k)}, ${sn === "all_patients" ? "all patients" : "certain-onset only"} (${x.n_sepsis} septic)</td><td>${pct(x.model_sensitivity, 1)} <small>(${ci2(x.model_sensitivity_ci95)})</small></td><td>${pct(x.baseline_sensitivity, 1)} <small>(${ci2(x.baseline_sensitivity_ci95)})</small></td><td>+${(x.sensitivity_difference * 100).toFixed(1)} <small>(${ci2(x.sensitivity_difference_ci95)})</small></td><td>${fmt(x.model_alerts_per_100_patient_days)} vs ${fmt(x.baseline_alerts_per_100_patient_days)} <small>(diff CI ${fmt(x.alert_rate_difference_ci95[0])} to ${fmt(x.alert_rate_difference_ci95[1])})</small></td></tr>`; }).join("")).join("");
    $("evalBody").innerHTML = `
    <div class="kpis">
      <div class="kpi"><b>${pct(S6.model_sensitivity)} vs ${pct(S6.baseline_sensitivity)}</b><small><b>Central result:</b> septic patients alerted <b>at least 6 h before</b> inferred onset (within 48 h), SepsisWatch vs NEWS2 &ge; 5, hospital B. Difference +${(S6.sensitivity_difference * 100).toFixed(1)} points (95% CI ${(S6.sensitivity_difference_ci95[0] * 100).toFixed(1)} to ${(S6.sensitivity_difference_ci95[1] * 100).toFixed(1)}), with <b>fewer</b> alerts: ${fmt(S6.model_alerts_per_100_patient_days)} vs ${fmt(S6.baseline_alerts_per_100_patient_days)} per 100 patient-days (difference CI ${fmt(S6.alert_rate_difference_ci95[0])} to ${fmt(S6.alert_rate_difference_ci95[1])}). Threshold selected on hospital-A validation only.</small></div>
      <div class="kpi"><b>${pct(S6c.model_sensitivity)} vs ${pct(S6c.baseline_sensitivity)}</b><small>Same endpoint after excluding ${r.six_hour.uncertain_onset_septic_excluded} septic patients with unreliable inferred onset (${S6c.n_sepsis} septic remain); difference +${(S6c.sensitivity_difference * 100).toFixed(1)} points (CI ${(S6c.sensitivity_difference_ci95[0] * 100).toFixed(1)} to ${(S6c.sensitivity_difference_ci95[1] * 100).toFixed(1)}). Robustness check, not a replacement headline.</small></div>
      <div class="kpi"><b>${fmt(ss.auroc_hour_B_external.mean, 3)} &plusmn; ${fmt(ss.auroc_hour_B_external.sd, 3)}</b><small>AUROC over all recorded patient-hours on hospital B (includes post-onset hours), mean &plusmn; sd over ${r.config.seeds.length} seeds; internal validation ${fmt(r.per_seed[0].auroc_hour_A_val, 3)}</small></div>
    </div>
    <div class="intro"><p><b>How to read this benchmark, in plain words.</b> qSOFA and NEWS2 are simple bedside scores that hospitals already use to flag deteriorating patients. Any warning system can catch more sepsis simply by alerting more often, so a fair test compares systems <i>at the same alert workload</i>. We set SepsisWatch's alert threshold so it fires about as often as each bedside score, using hospital A data only, then counted on hospital B (never used for training) how many septic patients each system flagged in the 48 hours before onset and how many alerts it cost per 100 patient-days.</p></div>
    <div class="card prose"><h2>Protocol: what touched hospital B</h2>
      <ul>
        <li><b>Model weights and early stopping:</b> hospital A only (${d.A_patients.toLocaleString()} patients; 80/20 patient-level split; seeds ${r.config.seeds.join(", ")}; primary seed ${r.config.primary_seed} fixed beforehand).</li>
        <li><b>Locked external test (primary):</b> each threshold is chosen on hospital-A validation data only (to match a baseline's alert rate there, full stays) and applied unchanged to hospital B (${d.B_patients.toLocaleString()} patients, ${d.B_sepsis.toLocaleString()} septic, ${fmt(d.B_patient_days, 0)} observed patient-days). Intervals: 95% patient-level bootstrap. <i>Chronology note:</i> this locked-threshold comparison was added during review, after the initial hospital-B results had been inspected, so it is an external-hospital evaluation under a revised protocol, not a pre-registered confirmatory test.</li>
        <li><b>Retrospective operating-point comparison (Table 2):</b> thresholds are adjusted <i>on hospital B scores</i> so the model fires as often as each baseline over whole stays. This uses no outcome labels but is threshold adaptation on the test hospital, so treat it as an oracle-style comparison, not an external test.</li>
      </ul>
      <p>Rules (identical for model and baselines): onset = first septic label + 6 h; septic patients observed up to onset; alerts re-fire after 24 h; &ldquo;caught&rdquo; = at least one alert within 48 h before onset (up to and including onset; the &ge; 6 h column requires the alert to precede onset by 6 h or more); earlier alerts count as false.</p>
      <h2>Central endpoint: alert at least 6 h before inferred onset (locked thresholds, paired bootstrap)</h2>
      <div class="tw"><table><thead><tr><th>Comparison</th><th>SepsisWatch (95% CI)</th><th>Baseline (95% CI)</th><th>Difference, points (95% CI)</th><th>Alerts / 100 patient-days (model vs baseline)</th></tr></thead><tbody>${six}</tbody></table></div>
      <p class="fine">Alert must fall within 48 h and at least 6 h before inferred onset. Model and baseline are resampled on the same patients (${r.six_hour.n_boot} paired bootstrap resamples). &ldquo;Certain-onset only&rdquo; drops septic patients labelled from their first recorded row or with onset beyond the recorded stay; non-septic patients stay in.</p>
      <h2>Secondary: does the central result survive other warning windows and alert cooldowns?</h2>
      <p class="fine"><b>Experiment:</b> SepsisWatch's locked NEWS2 &ge; 5-matched cutoff (selected on hospital-A validation) vs NEWS2 &ge; 5, hospital B, paired bootstrap. Each cell: sensitivity for an alert 6 h to W h before inferred onset, with the cooldown shown. The cutoff is <b>not</b> re-selected for the new cooldown, so workload changes. The bold-row, 48 h column is the primary endpoint above.</p>
      <div class="tw"><table><thead><tr><th>Alert cooldown</th>${PS.windows_h.map((W) => `<th>6&ndash;${W} h before onset</th>`).join("")}</tr></thead><tbody>${psTable("fixed_cutoff")}</tbody></table></div>
      <p class="fine"><b>Reading it honestly:</b> the sensitivity advantage is positive in all 12 cells and its interval excludes zero in 11; it does not exclude zero for the 6&ndash;12 h window with a 48 h cooldown. &ldquo;Fewer alerts&rdquo; is <b>policy-dependent</b>: it holds at 12 h and longer cooldowns, but with a 6 h cooldown the two fire about equally often (${fmt(PS.fixed_cutoff.R6_W48.model_alerts_per_100_patient_days)} vs ${fmt(PS.fixed_cutoff.R6_W48.baseline_alerts_per_100_patient_days)}). Re-matching the cutoff on hospital-B scores (label-free, retrospective, not an external test) gives the same pattern at equal workload; see <code>results/policy_sensitivity.json</code>. The primary 24 h-cooldown headline is unchanged.</p>
      <h2>Table 1: locked thresholds, hospital B (48 h window, onset included)</h2>
      <div class="tw"><table>${head}<tbody>${locked}</tbody></table></div>
      <p class="fine">*All alert firings divided by patients caught. It includes repeat and false firings; it is not a false-alarm ratio. Use the &ldquo;of which false&rdquo; column for false-alert workload.</p>
      <h2>Table 2: thresholds matched on hospital B (label-free, retrospective)</h2>
      <p class="fine">Matching is exact over whole stays; the workloads shown are censored at inferred onset, so model and baseline differ slightly (for example 17.3 vs 17.4 alerts/100 patient-days at the NEWS2 &ge; 7 match).</p>
      <div class="tw"><table>${head}<tbody>${matched}</tbody></table></div>
      <h2>Thresholds chosen on validation for a target alert budget, applied unchanged to hospital B</h2>
      <p>Shows dataset shift: the same threshold fires less often (and catches fewer) on the new hospital. Cells: sensitivity / alerts per 100 patient-days.</p>
      <div class="tw"><table><thead><tr><th>Target alerts/100 pt-days (A-val)</th><th>Threshold</th><th>Hospital A validation</th><th>Hospital B</th></tr></thead><tbody>${bud}</tbody></table></div>
      <h2>Sensitivity to the window (hospital B, table-2 threshold)</h2>
      <div class="tw"><table><thead><tr><th>Alert must fall in</th><th>SepsisWatch</th><th>NEWS2 &ge; 5</th><th>qSOFA &ge; 2</th></tr></thead><tbody>${ws}</tbody></table></div>
      <p class="fine">Experiment: thresholds matched on hospital-B scores (Table 2 protocol), 48 h/24 h/12 h window including onset. &ldquo;Last 12 h&rdquo; means an alert in the final 12 hours up to onset, not 12 h of advance warning; see the &ge; 6 h column for that.</p>
      <h2>Onset uncertainty, ablation, utility</h2>
      <ul>
        <li>${d.B_septic_labelled_from_first_row} of ${d.B_sepsis.toLocaleString()} septic hospital-B patients are labelled septic from their first recorded row, so their true onset may be earlier than our inferred one; ${d.B_onset_beyond_recorded_stay} inferred onsets fall after the recorded stay. All results use the inferred onset.</li>
        <li>Across seeds, sensitivity at the table-2 NEWS2 &ge; 5 setting: ${pct(ss["sens_early_at_NEWS2>=5_rate"].mean, 1)} &plusmn; ${pct(ss["sens_early_at_NEWS2>=5_rate"].sd, 1)}.</li>
        <li>Ablation without time-in-stay, recorded lab-value counts and &ldquo;hours since measured&rdquo; features (${ab.n_features} features): AUROC ${fmt(ab.auroc_hour_B_external, 3)}, ${pct(ab["matched_NEWS2>=5"].sensitivity_early, 1)} at the table-2 NEWS2 &ge; 5 setting. The count is a charting/measurement-intensity proxy based on non-missing lab-value cells, not observed test orders.</li>
        <li>CinC-2019 normalised utility (our re-implementation, 0 = never alert, 1 = ideal; a separate hospital-A-validation-optimised threshold with per-hour binary predictions, not the headline cutoff's 24 h-cooldown alerts): SepsisWatch ${fmt(u.model_B.utility_normalised, 3)} vs NEWS2 &ge; 5 ${fmt(u.baselines_B["NEWS2>=5"].utility_normalised, 3)}, NEWS2 &ge; 7 ${fmt(u.baselines_B["NEWS2>=7"].utility_normalised, 3)}, qSOFA &ge; 2 ${fmt(u.baselines_B["qSOFA>=2"].utility_normalised, 3)}. Modest in absolute terms.</li>
        <li>NEWS2 here lacks consciousness and oxygen items; vitals are rounded to the charting resolution before scoring.</li>
      </ul>
      <h2>Secondary: 48 h-window sensitivity vs alert burden (hospital B, threshold sweep; onset included, not the &ge; 6 h endpoint)</h2><div id="curve" style="max-width:700px"></div>
      <p class="fine">Reproduce: see README. Config in <code>configs/default.json</code>; raw numbers in <code>results/results.json</code>.</p>
    </div>`;
    $("curve").innerHTML = curveChart();
  }

  function curveChart() {
    const W = 700, H = 300, L = 50, R = 20, T = 14, B = 40, c = RES.curve_B.filter((d) => d.alerts_per_100_patient_days <= 60);
    const xm = 60, x = (v) => L + (v / xm) * (W - L - R), y = (v) => T + (1 - v) * (H - T - B);
    let s = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" font-size="11" role="img" aria-label="Sensitivity versus alert burden curve for SepsisWatch with qSOFA and NEWS2 points">`;
    for (let i = 0; i <= 5; i++) { s += `<line x1="${L}" x2="${W - R}" y1="${y(i / 5)}" y2="${y(i / 5)}" stroke="#e2e8f0"/><text x="${L - 6}" y="${y(i / 5) + 4}" text-anchor="end" fill="#475569">${i * 20}%</text>`; }
    for (let v = 0; v <= xm; v += 10) s += `<text x="${x(v)}" y="${H - 22}" text-anchor="middle" fill="#475569">${v}</text>`;
    s += `<text x="${(L + W - R) / 2}" y="${H - 6}" text-anchor="middle" fill="#475569">alerts per 100 patient-days (lower = less alarm fatigue)</text><text x="${L + 8}" y="${T + 14}" fill="#475569">y: septic patients caught early</text>`;
    const pts = c.slice().sort((a, b) => a.alerts_per_100_patient_days - b.alerts_per_100_patient_days);
    s += `<path d="${pts.map((d, i) => (i ? "L" : "M") + x(d.alerts_per_100_patient_days).toFixed(1) + "," + y(d.sensitivity_early).toFixed(1)).join("")}" fill="none" stroke="#0d9488" stroke-width="2.5"/>`;
    const b = RES.baselines.B;
    [["NEWS2>=5", "#6d28d9", "NEWS2 ≥5"], ["NEWS2>=7", "#6d28d9", "NEWS2 ≥7"], ["qSOFA>=2", "#d97706", "qSOFA ≥2"]].forEach(([k, col, lab]) => {
      const d = b[k]; s += `<rect x="${x(d.alerts_per_100_patient_days) - 5}" y="${y(d.sensitivity_early) - 5}" width="10" height="10" fill="${col}"/><text x="${x(d.alerts_per_100_patient_days) + 9}" y="${y(d.sensitivity_early) + 4}" fill="${col}">${lab}</text>`;
    });
    s += `<text x="${x(30)}" y="${y(0.15)}" fill="#0f766e" font-weight="600">SepsisWatch (threshold sweep)</text>`;
    return s + "</svg>";
  }

  // ---- init ----
  function init() {
    const sel = $("patientSel");
    DATA.patients.forEach((p, i) => { const o = document.createElement("option"); o.value = i; o.textContent = `Patient ${i + 1} (id ${p.id}, ${p.n_hours} h, ${p.age.toFixed(0)}${p.sex})`; sel.appendChild(o); });
    DATA.presets.forEach((p) => { const o = document.createElement("option"); o.value = p.key; o.textContent = p.key === "news5" ? "Headline: NEWS2 \u2265 5 workload, threshold locked on hospital A" : p.label + (p.target ? ` (~${p.target} alerts/100 pt-days on validation)` : ""); $("presetSel").appendChild(o); });
    $("presetSel").value = S.preset;
    // default case: first patient (in the seeded list) where the model alerts inside the window at the balanced setting
    const thr = preset().threshold;
    const idx = DATA.patients.findIndex((p) => { const f = L.scored(p.risk, thr, p.onset, p.n_hours - 1)[0]; return p.onset !== null && f !== undefined && p.onset - f >= 4 && p.onset - f <= WINDOW && !L.scored(p.qsofa, 2, p.onset, p.n_hours - 1).length; });
    S.pi = Math.max(0, idx); sel.value = S.pi;
    sel.onchange = () => selectPatient(+sel.value);
    $("presetSel").onchange = () => { S.preset = $("presetSel").value; render(); };
    $("speedSel").onchange = () => { S.speed = +$("speedSel").value; setPlay(); };
    $("playBtn").onclick = () => { if (!S.playing && S.hour >= patient().n_hours - 1) S.hour = 0; S.playing = !S.playing; setPlay(); render(); };
    $("restartBtn").onclick = () => { S.hour = 0; S.playing = true; setPlay(); render(); };
    $("endBtn").onclick = () => { S.hour = patient().n_hours - 1; S.playing = false; setPlay(); render(); };
    $("hourSlider").oninput = (e) => { S.hour = +e.target.value; S.playing = false; setPlay(); render(); };
    const showTab = (tab) => {
      document.querySelectorAll("nav button").forEach((x) => {
        const selected = x.dataset.tab === tab;
        x.setAttribute("aria-selected", selected); x.tabIndex = selected ? 0 : -1;
      });
      ["replay", "eval", "method"].forEach((id) => ($(id).hidden = id !== tab));
    };
    const tabs = Array.from(document.querySelectorAll("nav button"));
    tabs.forEach((b, i) => {
      b.onclick = () => { showTab(b.dataset.tab); history.replaceState(null, "", b.dataset.tab === "replay" ? location.pathname : "#" + b.dataset.tab); };
      b.onkeydown = (e) => {
        const index = { ArrowRight: (i + 1) % tabs.length, ArrowLeft: (i + tabs.length - 1) % tabs.length, Home: 0, End: tabs.length - 1 }[e.key];
        if (index === undefined) return;
        e.preventDefault(); tabs[index].onclick(); tabs[index].focus();
      };
    });
    const S6 = RES.six_hour["NEWS2>=5"].warning_ge_6h.all_patients;
    $("headline").innerHTML = `<b>Central result</b> (all ${RES.data.B_patients.toLocaleString()} hospital-B stays; threshold selected on hospital-A validation only): SepsisWatch warned <b>at least 6 h</b> before inferred onset (within 48 h) for <b>${pct(S6.model_sensitivity, 1)}</b> of septic patients vs <b>${pct(S6.baseline_sensitivity, 1)}</b> for the incomplete NEWS2 &ge; 5 baseline. Difference +${(S6.sensitivity_difference * 100).toFixed(1)} percentage points (paired-bootstrap 95% CI ${(S6.sensitivity_difference_ci95[0] * 100).toFixed(1)} to ${(S6.sensitivity_difference_ci95[1] * 100).toFixed(1)}), with fewer alerts (${fmt(S6.model_alerts_per_100_patient_days)} vs ${fmt(S6.baseline_alerts_per_100_patient_days)} per 100 patient-days). <a href="#eval" id="toEval">See the protocol, uncertainty and full evaluation &rarr;</a>`;
    const LB = RES.locked_matched_B["NEWS2>=5"].model_B, NB = RES.baselines.B["NEWS2>=5"], day = (v) => fmt((v * 20) / 100);
    [["gSensM", Math.round(S6.model_sensitivity * 100)], ["gSensB", Math.round(S6.baseline_sensitivity * 100)], ["gMiss", Math.round((1 - S6.model_sensitivity) * 100)],
      ["gAlM", fmt(S6.model_alerts_per_100_patient_days)], ["gAlB", fmt(S6.baseline_alerts_per_100_patient_days)],
      ["gFaM", fmt(LB.false_alerts_per_100_patient_days)], ["gFaB", fmt(NB.false_alerts_per_100_patient_days)],
      ["gDayM", day(S6.model_alerts_per_100_patient_days)], ["gDayB", day(S6.baseline_alerts_per_100_patient_days)],
      ["gFDayM", day(LB.false_alerts_per_100_patient_days)], ["gFDayB", day(NB.false_alerts_per_100_patient_days)]].forEach(([id, v]) => ($(id).textContent = String(v)));
    $("toEval").onclick = (e) => { e.preventDefault(); showTab("eval"); $("tab-eval").focus(); history.replaceState(null, "", "#eval"); window.scrollTo(0, 0); };
    showTab(["eval", "method"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "replay");
    evalTab(); render(); setPlay();
  }

  Promise.all([fetch("data/patients.json").then((r) => r.json()), fetch("data/results.json").then((r) => r.json())])
    .then(([d, r]) => { DATA = d; RES = r; init(); })
    .catch((e) => { document.querySelector("main").innerHTML = "<p>Could not load demo data: " + String(e) + "</p>"; });
})();
