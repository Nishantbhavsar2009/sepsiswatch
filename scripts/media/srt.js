// Build SRT from VIDEO_SCRIPT.md's shot table: exact narration, split at sentence ends, timed within each shot.
const fs = require('fs');
const [,, script, out, jsonOut] = process.argv;
const rows = fs.readFileSync(script, 'utf8').split('\n').filter((l) => /^\| \d:\d\d/.test(l));
const ts = (s) => { const [m, x] = s.split(':').map(Number); return m * 60 + x; };
const fmt = (t) => { const ms = Math.round(t * 1000), h = Math.floor(ms / 3600000), m = Math.floor(ms / 60000) % 60, s = Math.floor(ms / 1000) % 60;
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')},${String(ms % 1000).padStart(3, '0')}`; };
const cues = [];
for (const r of rows) {
  const cells = r.split('|').map((c) => c.trim());
  const [a, b] = cells[1].split(/[–-]/).map(ts);
  const text = cells[3].replace(/^“|”$/g, '');
  // sentence split, then merge very short pieces; keep text byte-exact when re-joined with spaces
  let parts = text.match(/[^.!?]+[.!?]+(\s+|$)/g).map((s) => s.trim());
  const merged = [];
  for (const p of parts) { if (merged.length && (merged[merged.length - 1].length + p.length < 90)) merged[merged.length - 1] += ' ' + p; else merged.push(p); }
  if (merged.join(' ') !== text) throw new Error('text mismatch in row ' + cells[1]);
  const total = merged.reduce((s, p) => s + p.length, 0); let t = a + 0.2;
  for (const p of merged) { const d = (b - a - 0.4) * p.length / total; cues.push({ start: t, end: t + d - 0.05, text: p }); t += d; }
}
fs.writeFileSync(out, cues.map((c, i) => `${i + 1}\n${fmt(c.start)} --> ${fmt(c.end)}\n${c.text}\n`).join('\n'));
fs.writeFileSync(jsonOut, JSON.stringify(cues, null, 1));
console.log(cues.length, 'cues; max len', Math.max(...cues.map((c) => c.text.length)));
