// Usage: node shots.js <baseUrl> <outDir> [ogOnly]
const { chromium } = require('playwright');
const [,, BASE, OUT, OG] = process.argv;
async function ready(p) { await p.waitForFunction(() => document.getElementById('headline').textContent.length > 10 && document.querySelector('#riskChart svg')); }
async function pause(p) { if ((await p.textContent('#playBtn')).trim() === 'Pause') await p.click('#playBtn'); }
async function setHour(p, h) { await p.$eval('#hourSlider', (e, h) => { e.value = h; e.dispatchEvent(new Event('input', { bubbles: true })); }, h); }
async function choose(p, patient, preset) {
  await p.selectOption('#patientSel', String(patient)); await p.selectOption('#presetSel', preset); await pause(p);
}
(async () => {
  const b = await chromium.launch();
  if (OG) {
    const p = await b.newPage({ viewport: { width: 1200, height: 630 } });
    await p.goto(BASE); await ready(p); await choose(p, 4, 'balanced'); await p.click('#endBtn'); await p.waitForTimeout(400);
    await p.screenshot({ path: `${OUT}/og.png` }); await b.close(); return;
  }
  const ctx = await b.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1.2 });
  const p = await ctx.newPage();
  await p.goto(BASE); await ready(p);
  // 1. Selected illustrative case at the alert hour
  await choose(p, 4, 'balanced'); await setHour(p, 68); await p.waitForTimeout(400);
  await p.evaluate(() => window.scrollTo(0, 0));
  await p.screenshot({ path: `${OUT}/1-replay-alert-before-onset.png` });
  // 2. NEWS2-workload setting, verdict and cost
  await choose(p, 4, 'news5'); await p.click('#endBtn'); await p.waitForTimeout(400);
  await p.$eval('#verdictCard', (e) => window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 16));
  await p.screenshot({ path: `${OUT}/2-verdict-and-alert-cost.png` });
  // 6 (taken now, numbered last). Control patient, false alarms
  await choose(p, 12, 'news5'); await p.click('#endBtn'); await p.waitForTimeout(400);
  await p.$eval('.controls', (e) => window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 12));
  await p.screenshot({ path: `${OUT}/6-control-patient-false-alarms.png` });
  // 3. Evaluation central endpoint
  await p.click('#tab-eval'); await p.waitForTimeout(400);
  const scrollToH2 = (txt) => p.evaluate((t) => { const h = [...document.querySelectorAll('#eval h2')].find((x) => x.textContent.startsWith(t)); window.scrollTo(0, h.getBoundingClientRect().top + window.scrollY - 70); }, txt);
  await scrollToH2('Central endpoint');
  await p.screenshot({ path: `${OUT}/3-evaluation-locked-external-test.png` });
  // 4. Curve
  await scrollToH2('Secondary: 48 h-window');
  await p.screenshot({ path: `${OUT}/4-sensitivity-vs-alert-burden.png` });
  // 5. Method
  await p.click('#tab-method'); await p.evaluate(() => window.scrollTo(0, 0)); await p.waitForTimeout(300);
  await p.screenshot({ path: `${OUT}/5-method-and-limitations.png` });
  await b.close();
})();
