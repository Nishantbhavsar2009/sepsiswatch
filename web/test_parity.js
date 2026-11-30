// node web/test_parity.js : JS replay accounting must equal the Python evaluator for every exported patient/preset.
const L = require("./logic.js"), D = require("./data/patients.json");
let bad = 0, n = 0;
for (const p of D.patients) {
  const sets = {};
  D.presets.forEach((pr) => (sets[pr.key] = [p.risk, pr.threshold]));
  sets.base_qsofa2 = [p.qsofa, 2]; sets.base_news2_5 = [p.news2, 5];
  for (const [k, [s, t]] of Object.entries(sets)) {
    const sm = L.summary(L.scored(s, t, p.onset, p.n_hours - 1), p.onset), py = p.py[k]; n++;
    if (sm.all.length !== py.firings || sm.firstWin !== py.first_win || sm.inWin.length !== py.true_firings) { bad++; console.log("MISMATCH", p.id, k, sm.all.length, py); }
  }
}
console.log(`parity: ${n - bad}/${n} patient-setting pairs match Python`);
process.exit(bad ? 1 : 0);
