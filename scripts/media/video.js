// Silent DRAFT demo: drives the LIVE site through VIDEO_SCRIPT.md's shot list with paced mouse moves.
// Usage: node video.js <outDir>   (writes a .webm and offset.json; NODE_PATH must reach playwright)
const { chromium } = require('playwright');
const fs = require('fs');
const OUT = process.argv[2] || 'vid';
const BASE = 'https://sepsiswatch.vercel.app/';
const REPO = 'https://github.com/Nishantbhavsar2009/sepsiswatch';
const W = 1600, H = 900;
const CURSOR = `(() => { const add = () => { if (document.getElementById('__cur')) return;
  const c = document.createElement('div'); c.id = '__cur';
  c.style.cssText = 'position:fixed;left:0;top:0;width:22px;height:22px;z-index:2147483647;pointer-events:none;transform:translate(-3px,-2px)';
  c.innerHTML = '<svg width="22" height="22" viewBox="0 0 22 22"><path d="M3 2 L3 18 L7.5 14 L10.5 20.5 L13 19.4 L10 13 L16 13 Z" fill="#111" stroke="#fff" stroke-width="1.4"/></svg>';
  document.documentElement.appendChild(c);
  document.addEventListener('mousemove', (e) => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
  document.addEventListener('mousedown', () => { c.style.transform = 'translate(-3px,-2px) scale(0.85)'; }, true);
  document.addEventListener('mouseup', () => { c.style.transform = 'translate(-3px,-2px)'; }, true); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', add); else add(); })();`;

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, recordVideo: { dir: OUT, size: { width: W, height: H } } });
  await ctx.addInitScript(CURSOR);
  const tCreate = Date.now();
  const page = await ctx.newPage();
  let mx = W / 2, my = H / 2;
  const move = async (x, y, ms = 700) => { const steps = Math.max(8, Math.round(ms / 16)); await page.mouse.move(x, y, { steps }); mx = x; my = y; };
  const box = async (sel) => { const b = await page.locator(sel).first().boundingBox(); if (!b) throw new Error('no box ' + sel); return b; };
  const moveTo = async (sel, ms = 700, fx = 0.5, fy = 0.5) => { const b = await box(sel); await move(b.x + b.width * fx, b.y + b.height * fy, ms); };
  const click = async (sel, ms = 600) => { await moveTo(sel, ms); await page.waitForTimeout(150); await page.mouse.down(); await page.mouse.up(); await page.locator(sel).first().click({ trial: true }).catch(() => {}); };
  const smoothScrollTo = async (yTarget, ms = 900) => {
    await page.evaluate(async ([yT, ms]) => { const y0 = window.scrollY, t0 = performance.now();
      await new Promise((res) => { const f = (t) => { const k = Math.min(1, (t - t0) / ms), e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
        window.scrollTo(0, y0 + (yT - y0) * e); k < 1 ? requestAnimationFrame(f) : res(); }; requestAnimationFrame(f); }); }, [yTarget, ms]);
    await page.mouse.move(mx, my); };
  const scrollToEl = async (sel, offset = 80, ms = 900) => { const y = await page.locator(sel).first().evaluate((e, o) => e.getBoundingClientRect().top + window.scrollY - o, offset); await smoothScrollTo(Math.max(0, y), ms); };
  const pause = async () => { if ((await page.textContent('#playBtn')).trim() === 'Pause') await page.click('#playBtn'); };

  // Setup (trimmed from the final video): load, pause, Patient 5, Balanced, hour 0.
  await page.goto(BASE);
  await page.waitForFunction(() => document.getElementById('headline').textContent.length > 10 && document.querySelector('#riskChart svg'));
  await page.selectOption('#patientSel', '4'); await page.selectOption('#presetSel', 'balanced'); await pause();
  await page.locator('#hourSlider').evaluate((e) => { e.value = 0; e.dispatchEvent(new Event('input', { bubbles: true })); });
  await page.mouse.move(mx, my);
  await page.waitForTimeout(800);
  const T0 = Date.now();
  const at = async (s) => { const d = T0 + s * 1000 - Date.now(); if (d > 0) await page.waitForTimeout(d); else if (d < -1500) console.warn('late by', -d, 'ms at', s); };
  const log = [];
  const mark = (s, what) => log.push({ t: ((Date.now() - T0) / 1000).toFixed(1), planned: s, what });

  // Shot 1 (0:00-0:15): paused Replay, hour 0, banner and central result.
  await at(0.5); await moveTo('.banner strong', 1200); mark(0, 'banner');
  await at(5); await moveTo('#headline b:nth-of-type(3)', 1200); mark(5, 'headline numbers');
  await at(10.5); await moveTo('#riskChart', 1200);
  // Shot 2 (0:15-0:35): scrub to hour 68 with the keyboard, alert + drivers, Skip to end.
  await at(15); await click('#hourSlider'); await page.keyboard.press('Home'); mark(15, 'slider Home');
  for (let h = 0; h < 68; h++) { await page.keyboard.press('ArrowRight'); await page.waitForTimeout(75); }
  mark(21, 'hour 68');
  await at(22); await moveTo('#alertState', 900);
  await at(25.5); await moveTo('#drivers', 900);
  await at(30); await click('#endBtn'); mark(30, 'skip to end');
  await at(31.5); await scrollToEl('#verdictCard', 260, 1200); await moveTo('#verdict', 800);
  // Shot 3 (0:35-0:55): NEWS2-workload setting, then the cost table columns.
  await at(35); await smoothScrollTo(0, 800); await moveTo('#presetSel', 700);
  await page.selectOption('#presetSel', 'news5'); await pause(); mark(36, 'preset news5');
  await at(38.5); await click('#endBtn');
  await at(40); await scrollToEl('#costBox', 220, 1200);
  await at(42); await moveTo('#costBox tbody tr:first-child td:nth-child(3)', 900); mark(42, '>=6 h column');
  await at(46); await moveTo('#costBox tbody tr:first-child td:nth-child(4)', 900);
  await at(49.5); await moveTo('#costBox tbody tr:nth-child(2) td:nth-child(4)', 900);
  await at(52); await moveTo('#costBox p.fine', 900);
  // Shot 4 (0:55-1:15): Evaluation, central result, paired CIs, chronology note.
  await at(55); await smoothScrollTo(0, 700); await click('#tab-eval'); mark(55, 'evaluation tab');
  await at(57); await scrollToEl('#eval h2:has-text("Central endpoint")', 70, 1200);
  await at(59); await moveTo('#eval table >> nth=0 >> tbody tr:first-child td:nth-child(4)', 900); mark(59, 'difference CI');
  await at(63); await moveTo('#eval table >> nth=0 >> tbody tr:nth-child(2) td:nth-child(1)', 900);
  await at(68); await scrollToEl('#eval li:has-text("after the initial hospital-B results"), #eval p:has-text("after the initial hospital-B results")', 300, 1200);
  await moveTo('#eval :is(li,p):has-text("after the initial hospital-B results") >> nth=0', 900, 0.3, 0.5); mark(68, 'chronology');
  // Shot 5 (1:15-1:35): control patient 13, false alarms, cohort false-alert cost.
  await at(75); await smoothScrollTo(0, 600); await click('#tab-replay'); mark(75, 'replay tab');
  await at(77); await moveTo('#patientSel', 700); await page.selectOption('#patientSel', '12'); await pause(); mark(77, 'patient 13');
  await at(79.5); await click('#endBtn');
  await at(81.5); await moveTo('#riskChart', 900, 0.15, 0.3);
  await at(84); await scrollToEl('#verdictCard', 200, 1100); await moveTo('#verdict', 800, 0.5, 0.85); mark(84, 'false alarm verdict');
  await at(89); await scrollToEl('#costBox', 220, 1000); await moveTo('#costBox tbody tr:first-child td:nth-child(5)', 900); mark(89, 'false column');
  // Shot 6 (1:35-1:55): dataset shift (AUROC), then Method & limits.
  await at(95); await smoothScrollTo(0, 600); await click('#tab-eval'); mark(95, 'evaluation tab');
  await at(97); await scrollToEl('#eval .kpi:has-text("AUROC")', 260, 900); await moveTo('#eval .kpi:has-text("AUROC")', 900); mark(97, 'AUROC kpi');
  await at(104); await smoothScrollTo(0, 600); await click('#tab-method'); mark(104, 'method tab');
  await at(106.5); await scrollToEl('#method h2:has-text("Limitations")', 70, 1200);
  await at(108.5); await moveTo('#method li:has-text("Retrospective data")', 900, 0.3);
  await at(112); await moveTo('#method li:has-text("No fairness audit")', 900, 0.3);
  // Shot 7 (1:55-2:10): public README, verification command and limitations.
  await at(115); await page.goto(REPO + '#reproduce', { waitUntil: 'domcontentloaded' }); mark(115, 'github');
  await page.waitForTimeout(1500); await page.mouse.move(mx, my);
  try { await scrollToEl('article.markdown-body h2:has-text("Reproduce")', 90, 900); await moveTo('article.markdown-body pre:has-text("verify.py") >> nth=0', 900, 0.4); } catch (e) { console.warn('github reproduce', e.message); }
  await at(122.5); try { await scrollToEl('article.markdown-body h2:has-text("Limitations")', 90, 1500); await moveTo('article.markdown-body h2:has-text("Limitations")', 900, 0.2); mark(122.5, 'limitations'); } catch (e) { console.warn('github limitations', e.message); }
  await at(130.5);
  const T1 = Date.now();
  const video = page.video();
  await ctx.close(); await browser.close();
  const path = await video.path();
  fs.writeFileSync(`${OUT}/offset.json`, JSON.stringify({ video: path, start_s: (T0 - tCreate) / 1000, duration_s: (T1 - T0) / 1000, log }, null, 1));
  console.log(path, (T0 - tCreate) / 1000, (T1 - T0) / 1000);
})();
