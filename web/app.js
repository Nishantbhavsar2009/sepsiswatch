/* SepsisWatch demo: static replay of precomputed model scores. No network calls beyond two JSON files. */
(function () {
  "use strict";
  const REFRACTORY = 24, WINDOW = 48;
  const $ = (id) => document.getElementById(id);
  const fmt = (v, d = 1) => (v === null || v === undefined || Number.isNaN(v) ? "n/a" : Number(v).toFixed(d));
  const pct = (v, d = 0) => (v * 100).toFixed(d) + "%";
  let DATA = null, RES = null, S = { pi: 0, hour: 0, preset: "balanced", timer: null, playing: true, speed: 200 };

  // ---- alert logic (identical rules to src/sepsiswatch/metrics.py) ----
  function firings(series, thr, upto) {
    const out = []; let last = -1e9;
    for (let k = 0; k <= upto; k++) { const v = series[k]; if (v !== null && v >= thr && k - last >= REFRACTORY) { out.push(k); last = k; } }
    return out;
  }
  const preset = () => DATA.presets.find((p) => p.key === S.preset);
  const patient = () => DATA.patients[S.pi];
  function presetStats(key) {
    if (key === "low") return RES.budget_points[0].B;
    if (key === "balanced") return RES.budget_points[1].B;
    if (key === "sensitive") return RES.budget_points[2].B;
    return RES.matched_primary_B["NEWS2>=5"].model;
  }

  // ---- charts ----
  function riskChart() {
    const p = patient(), thr = preset().threshold, h = S.hour;
    const W = 760, H = 270, L = 44, R = 14, T = 14, B = 34;
    const n = p.n_hours, xmax = Math.max(n - 1, 1);
    const ymax = Math.max(0.3, Math.min(1, Math.max.apply(null, p.risk) * 1.15));
    const x = (t) => L + (t / xmax) * (W - L - R), y = (v) => T + (1 - v / ymax) * (H - T - B);
    let s = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" font-size="11" font-family="inherit">`;
    for (let i = 0; i <= 4; i++) { const v = (ymax * i) / 4; s += `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" stroke="#e2e8f0"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end" fill="#475569">${pct(v)}</text>`; }
    const step = n > 80 ? 20 : 10;
    for (let t = 0; t < n; t += step) s += `<text x="${x(t)}" y="${H - 16}" text-anchor="middle" fill="#475569">${t}</text>`;
    s += `<text x="${(L + W - R) / 2}" y="${H - 2}" text-anchor="middle" fill="#475569">hours since ICU admission</text>`;
    const onsetShown = p.onset !== null && h >= p.onset;
    if (onsetShown) {
      const x0 = x(Math.max(0, p.onset - WINDOW)), x1 = x(Math.min(p.onset, xmax));
      s += `<rect x="${x0}" y="${T}" width="${Math.max(0, x1 - x0)}" height="${H - T - B}" fill="#fee2e2" opacity="0.55"/>`;
      s += `<line x1="${x1}" x2="${x1}" y1="${T}" y2="${H - B}" stroke="#dc2626" stroke-width="2"/><text x="${x1 - 4}" y="${H - B - 6}" text-anchor="end" fill="#b91c1c" font-weight="600">sepsis onset (h${p.onset})</text>`;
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
    $("riskNow").textContent = pct(p.risk[h], p.risk[h] < 0.1 ? 1 : 0);
    const ours = firings(p.risk, pr.threshold, h), active = p.risk[h] >= pr.threshold;
    const st = $("alertState");
    st.textContent = active ? "ALERT: risk above threshold" : ours.length ? "Alert fired earlier (risk now below threshold)" : "No alert";
    st.className = "alertstate" + (active || ours.length ? " on" : "");
    $("qsNow").textContent = p.qsofa[h]; $("nwNow").textContent = p.news2[h];
    $("vitals").innerHTML = VITALS.map(([k, label, unit, d]) => `<div class="vit"><small>${label}</small><b>${fmt(p[k][h], d)}</b> <small style="display:inline">${unit}</small>${spark(p[k], h, "#334155")}</div>`).join("");
    const dr = p.drivers[h];
    const mx = Math.max.apply(null, dr.map((r) => r[1]).concat([0.01]));
    $("drivers").innerHTML = dr.length ? dr.map((r) => `<div class="row"><span>${r[0]}${r[2] !== null ? " = " + r[2] : ""}</span><div class="bar" style="width:${Math.max(4, (r[1] / mx) * 100)}%" title="+${r[1]} log-odds"></div></div>`).join("") : '<p class="fine">Nothing pushing risk above baseline this hour.</p>';
    verdict(); cost();
  }

  function verdict() {
    const p = patient(), h = S.hour, pr = preset();
    const o = firings(p.risk, pr.threshold, h), q = firings(p.qsofa, 2, h), n = firings(p.news2, 5, h);
    const rows = [];
    const line = (name, f) => (f.length ? `${name}: first alert at hour ${f[0]}, ${f.length} alert${f.length > 1 ? "s" : ""} so far` : `${name}: no alert yet`);
    rows.push(`<p><b class="good">${line("SepsisWatch", o)}</b></p><p>${line("NEWS2 &ge; 5", n)}</p><p>${line("qSOFA &ge; 2", q)}</p>`);
    if (p.onset !== null && h >= p.onset) {
      const lead = (f) => (f.length ? p.onset - f[0] : null);
      const verd = (name, f) => { const l = lead(f); return l === null ? `${name}: missed` : l < 0 ? `${name}: late` : l > WINDOW ? `${name}: ${l} h early, but outside the ${WINDOW} h window (counted as a false alert)` : `${name}: caught ${l} h before onset`; };
      rows.push(`<hr><p class="bad"><b>Sepsis onset at hour ${p.onset}.</b></p><p>${verd("SepsisWatch", o)}</p><p>${verd("NEWS2 &ge; 5", n)}</p><p>${verd("qSOFA &ge; 2", q)}</p>`);
    } else if (p.onset === null && h >= p.n_hours - 1) {
      rows.push(`<hr><p class="neutral"><b>This patient never met the sepsis label.</b> Every alert above was a false alarm: SepsisWatch ${o.length}, NEWS2 ${n.length}, qSOFA ${q.length}.</p>`);
    } else rows.push('<p class="fine">Outcome is hidden until the replay reaches it.</p>');
    $("verdict").innerHTML = rows.join("");
  }

  function cost() {
    const pr = preset(), m = presetStats(pr.key), nw = RES.baselines.B["NEWS2>=5"], qs = RES.baselines.B["qSOFA>=2"];
    const row = (name, s, cls) => `<tr class="${cls || ""}"><td>${name}</td><td>${pct(s.sensitivity_early)}</td><td>${fmt(s.alerts_per_100_patient_days)}</td><td>${fmt(s.alerts_per_early_catch)}</td></tr>`;
    $("costBox").innerHTML = `<div class="cost"><table><thead><tr><th></th><th>Septic caught early</th><th>Alerts / 100 patient-days</th><th>Alerts per early catch</th></tr></thead><tbody>${row("SepsisWatch (this setting)", m, "us")}${pr.key !== "news5" ? row("SepsisWatch at NEWS2 &ge; 5 burden", RES.matched_primary_B["NEWS2>=5"].model, "us") : ""}${row("NEWS2 &ge; 5", nw)}${row("qSOFA &ge; 2", qs)}</tbody></table></div><p class="fine">Hospital B, ${RES.data.B_patients.toLocaleString()} patients (${RES.data.B_sepsis.toLocaleString()} septic). &ldquo;Early&rdquo; = alert in the 48 h before onset. ${pr.target ? "Threshold was set on hospital-A validation data for ~" + pr.target + " alerts/100 patient-days; on hospital B it realised " + fmt(m.alerts_per_100_patient_days) + "." : "Threshold set so the model fires as often as NEWS2 &ge; 5 on hospital B."}</p>`;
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
    const r = RES, B = r.baselines.B, M = r.matched_primary_B, ci = (s, k) => `${pct(s.ci95[k][0])} to ${pct(s.ci95[k][1])}`;
    const rows = ["NEWS2>=5", "NEWS2>=7", "qSOFA>=2"].map((k) => {
      const m = M[k].model, b = B[k];
      return `<tr class="us"><td>SepsisWatch @ ${k.replace(">=", " &ge; ")} burden</td><td>${pct(m.sensitivity_early, 1)} <small>(${ci(m, "sensitivity_early")})</small></td><td>${fmt(m.median_lead_h, 0)} h</td><td>${fmt(m.alerts_per_100_patient_days)}</td><td>${fmt(m.alerts_per_early_catch)}</td></tr>
      <tr><td>${k.replace(">=", " &ge; ")} (baseline)</td><td>${pct(b.sensitivity_early, 1)} <small>(${ci(b, "sensitivity_early")})</small></td><td>${fmt(b.median_lead_h, 0)} h</td><td>${fmt(b.alerts_per_100_patient_days)}</td><td>${fmt(b.alerts_per_early_catch)}</td></tr>`;
    }).join("");
    const bud = r.budget_points.map((b) => `<tr><td>${b.target_A_val_rate}</td><td>${fmt(b.threshold, 3)}</td><td>${pct(b.A_val.sensitivity_early)} / ${fmt(b.A_val.alerts_per_100_patient_days)}</td><td>${pct(b.B.sensitivity_early)} / ${fmt(b.B.alerts_per_100_patient_days)}</td></tr>`).join("");
    const ws = Object.entries(r.window_sensitivity_B).map(([w, v]) => `<tr><td>${w} h</td><td>${pct(v["model_at_NEWS2>=5_rate"].sensitivity_early)}</td><td>${pct(v["NEWS2>=5"].sensitivity_early)}</td><td>${pct(v["qSOFA>=2"].sensitivity_early)}</td></tr>`).join("");
    const ss = r.seed_summary, ab = r.ablation_no_care_process_features, u = r.utility;
    $("evalBody").innerHTML = `
    <div class="kpis">
      <div class="kpi"><b>${pct(M["NEWS2>=5"].model.sensitivity_early)} vs ${pct(B["NEWS2>=5"].sensitivity_early)}</b><small>septic patients caught within 48 h before onset, SepsisWatch vs NEWS2 &ge; 5, <i>same alert burden</i> (${fmt(B["NEWS2>=5"].alerts_per_100_patient_days)} per 100 patient-days), external hospital B</small></div>
      <div class="kpi"><b>${pct(M["qSOFA>=2"].model.sensitivity_early)} vs ${pct(B["qSOFA>=2"].sensitivity_early)}</b><small>vs qSOFA &ge; 2 at its alert burden (${fmt(B["qSOFA>=2"].alerts_per_100_patient_days)} per 100 patient-days)</small></div>
      <div class="kpi"><b>${fmt(ss.auroc_hour_B_external.mean, 3)} &plusmn; ${fmt(ss.auroc_hour_B_external.sd, 3)}</b><small>hour-level AUROC on hospital B, mean &plusmn; sd over ${r.config.seeds.length} seeds (internal validation: ${fmt(r.per_seed[0].auroc_hour_A_val, 3)})</small></div>
    </div>
    <div class="card prose"><h2>Setup</h2>
      <p>Train on hospital A (${r.data.A_patients.toLocaleString()} patients; 80/20 patient-level train/validation split). External test: hospital B (${r.data.B_patients.toLocaleString()} patients, ${r.data.B_sepsis.toLocaleString()} septic, ${fmt(r.data.B_patient_days, 0)} observed patient-days), never used for training or tuning. Early stopping and threshold selection use only the hospital-A validation split. Seeds ${r.config.seeds.join(", ")}; the primary seed (${r.config.primary_seed}) was fixed in advance. Intervals are 95% patient-level bootstrap (${r.config.bootstrap_iters} resamples).</p>
      <h2>Headline: matched alert burden on hospital B</h2>
      <p>Natural thresholds of different tools alert at very different rates, so we compare at the same burden: the model's threshold is set (label-free bisection) so it fires as often as each baseline.</p>
      <table><thead><tr><th></th><th>Septic caught early (95% CI)</th><th>Median lead</th><th>Alerts / 100 pt-days</th><th>Alerts per early catch</th></tr></thead><tbody>${rows}</tbody></table>
      <h2>Thresholds chosen on validation, applied unchanged to hospital B</h2>
      <p>Shows dataset shift: the same threshold fires less often (and catches fewer) on the new hospital. Cells: sensitivity / alerts per 100 patient-days.</p>
      <table><thead><tr><th>Target alerts/100 pt-days (A-val)</th><th>Threshold</th><th>Hospital A validation</th><th>Hospital B</th></tr></thead><tbody>${bud}</tbody></table>
      <h2>Sensitivity to the &ldquo;early&rdquo; window (hospital B)</h2>
      <table><thead><tr><th>Window before onset</th><th>SepsisWatch (NEWS2&ge;5 burden)</th><th>NEWS2 &ge; 5</th><th>qSOFA &ge; 2</th></tr></thead><tbody>${ws}</tbody></table>
      <p>Median lead times above are long because the window is wide and persistent-risk patients fire at its start; the 12 h row is the stricter test.</p>
      <h2>Stability, ablation, utility</h2>
      <ul>
        <li>Across seeds, sensitivity at NEWS2 &ge; 5 burden: ${pct(ss["sens_early_at_NEWS2>=5_rate"].mean, 1)} &plusmn; ${pct(ss["sens_early_at_NEWS2>=5_rate"].sd, 1)}.</li>
        <li>Ablation without time-in-stay, lab-ordering and &ldquo;hours since measured&rdquo; features (${ab.n_features} features): hour AUROC ${fmt(ab.auroc_hour_B_external, 3)}, early sensitivity ${pct(ab["matched_NEWS2>=5"].sensitivity_early, 1)} at NEWS2 &ge; 5 burden. Part of the signal is how clinicians chart and order tests.</li>
        <li>CinC-2019 normalised utility (our re-implementation, 0 = never alert, 1 = ideal; threshold from hospital-A validation only): SepsisWatch ${fmt(u.model_B.utility_normalised, 3)} vs NEWS2 &ge; 5 ${fmt(u.baselines_B["NEWS2>=5"].utility_normalised, 3)}, NEWS2 &ge; 7 ${fmt(u.baselines_B["NEWS2>=7"].utility_normalised, 3)}, qSOFA &ge; 2 ${fmt(u.baselines_B["qSOFA>=2"].utility_normalised, 3)}. Modest in absolute terms.</li>
      </ul>
      <h2>Sensitivity vs alert burden (hospital B)</h2><div id="curve" style="max-width:700px"></div>
      <p class="fine">Reproduce: <code>python scripts/prepare_data.py &amp;&amp; python scripts/train_eval.py</code>. Config in <code>configs/default.json</code>; raw numbers in <code>results/results.json</code>.</p>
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
    DATA.presets.forEach((p) => { const o = document.createElement("option"); o.value = p.key; o.textContent = p.label + (p.target ? ` (~${p.target} alerts/100 pt-days on validation)` : ""); $("presetSel").appendChild(o); });
    $("presetSel").value = S.preset;
    // default case: first patient (in the seeded list) where the model alerts inside the window at the balanced setting
    const thr = preset().threshold;
    const idx = DATA.patients.findIndex((p) => { const f = firings(p.risk, thr, p.n_hours - 1)[0]; return p.onset !== null && f !== undefined && p.onset - f >= 4 && p.onset - f <= WINDOW && !firings(p.qsofa, 2, p.n_hours - 1).length; });
    S.pi = Math.max(0, idx); sel.value = S.pi;
    sel.onchange = () => selectPatient(+sel.value);
    $("presetSel").onchange = () => { S.preset = $("presetSel").value; render(); };
    $("speedSel").onchange = () => { S.speed = +$("speedSel").value; setPlay(); };
    $("playBtn").onclick = () => { if (!S.playing && S.hour >= patient().n_hours - 1) S.hour = 0; S.playing = !S.playing; setPlay(); render(); };
    $("restartBtn").onclick = () => { S.hour = 0; S.playing = true; setPlay(); render(); };
    $("endBtn").onclick = () => { S.hour = patient().n_hours - 1; S.playing = false; setPlay(); render(); };
    $("hourSlider").oninput = (e) => { S.hour = +e.target.value; S.playing = false; setPlay(); render(); };
    document.querySelectorAll("nav button").forEach((b) => (b.onclick = () => {
      document.querySelectorAll("nav button").forEach((x) => x.setAttribute("aria-selected", x === b));
      ["replay", "eval", "method"].forEach((id) => ($(id).hidden = id !== b.dataset.tab));
    }));
    evalTab(); render(); setPlay();
  }

  Promise.all([fetch("data/patients.json").then((r) => r.json()), fetch("data/results.json").then((r) => r.json())])
    .then(([d, r]) => { DATA = d; RES = r; init(); })
    .catch((e) => { document.querySelector("main").innerHTML = "<p>Could not load demo data: " + String(e) + "</p>"; });
})();
