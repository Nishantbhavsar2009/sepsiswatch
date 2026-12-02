// Run from a working dir: writes ./caps/cNN.png from ./cues.json. NODE_PATH must reach playwright.
const { chromium } = require('playwright');
const cues = require(process.cwd() + "/cues.json");
require("fs").mkdirSync(process.cwd() + "/caps", { recursive: true });
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const [i, c] of cues.entries()) {
    await p.setContent(`<html><body style="margin:0;background:transparent"><div style="position:absolute;left:50%;bottom:56px;transform:translateX(-50%);max-width:1500px;
      background:rgba(15,23,42,.86);color:#fff;font:600 34px/1.35 system-ui,-apple-system,'Segoe UI',sans-serif;padding:14px 26px;border-radius:12px;text-align:center">${c.text.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</div>
      <div style="position:absolute;right:24px;top:20px;background:rgba(220,38,38,.9);color:#fff;font:700 20px system-ui;padding:6px 12px;border-radius:8px">DRAFT · silent · captions = planned narration</div></body></html>`);
    await p.screenshot({ path: `${process.cwd()}/caps/c${String(i).padStart(2, '0')}.png`, omitBackground: true });
  }
  await b.close();
})();
