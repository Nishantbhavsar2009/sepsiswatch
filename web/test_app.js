// Application logic regression checks with the real exported JSON and a minimal DOM.
// This does not certify rendered layout or real-device accessibility.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const L = require('./logic.js');
const data = require('./data/patients.json');
const results = require('./data/results.json');

async function loadApp(hash = '') {
  const nodes = new Map(), timers = new Map();
  let nextTimer = 0;
  function element(id = '') {
    return { id, value: '', hidden: false, textContent: '', innerHTML: '', children: [], dataset: {},
      appendChild(child) { this.children.push(child); },
      setAttribute(key, value) { this[key] = String(value); },
      focus() { document.activeElement = this; } };
  }
  const html = fs.readFileSync(`${__dirname}/index.html`, 'utf8');
  for (const [, id] of html.matchAll(/id="([^"]+)"/g)) nodes.set(id, element(id));
  // These elements are inserted by app.js templates.
  for (const id of ['toEval', 'curve']) nodes.set(id, element(id));
  const tabs = ['replay', 'eval', 'method'].map((id) => {
    const tab = nodes.get(`tab-${id}`); tab.dataset.tab = id; return tab;
  });
  const document = { activeElement: null, getElementById: (id) => nodes.get(id),
    createElement: () => element(), querySelectorAll: () => tabs,
    querySelector: () => nodes.get('main') };
  const location = { hash, pathname: '/' };
  const context = vm.createContext({ document, window: { SWLogic: L, scrollTo() {} }, location,
    history: { replaceState(_, __, url) { location.hash = url.includes('#') ? url.slice(url.indexOf('#')) : ''; } },
    setInterval(fn, delay) { const id = ++nextTimer; timers.set(id, { fn, delay }); return id; },
    clearInterval(id) { timers.delete(id); },
    fetch: async (url) => ({ ok: true, json: async () => url.includes('patients') ? data : results }) });
  vm.runInContext(fs.readFileSync(`${__dirname}/app.js`, 'utf8'), context);
  await new Promise(setImmediate);
  return { nodes, tabs, timers, document, location, get: (id) => nodes.get(id) };
}

test('initialization shows the six-hour headline, workload, and revised-protocol caveat', async () => {
  const a = await loadApp();
  assert.equal(a.get('patientSel').children.length, 20);
  assert.equal(a.get('presetSel').children.length, 4);
  assert.equal(Number(a.get('patientSel').value), 4);
  assert.match(a.get('headline').innerHTML, /62\.8%/);
  assert.match(a.get('headline').innerHTML, /52\.3%/);
  assert.match(a.get('headline').innerHTML, /at least 6 h/);
  assert.match(a.get('headline').innerHTML, /44\.0 vs 49\.0/);
  assert.match(a.get('evalBody').innerHTML, /after the initial hospital-B results/);
});

test('all 80 patient/preset combinations render scored verdicts and costs', async () => {
  const a = await loadApp();
  for (const [i, p] of data.patients.entries()) {
    a.get('patientSel').value = i; a.get('patientSel').onchange();
    for (const pr of data.presets) {
      a.get('presetSel').value = pr.key; a.get('presetSel').onchange();
      a.get('endBtn').onclick();
      assert.match(a.get('riskChart').innerHTML, /<svg/);
      assert.doesNotMatch(a.get('costBox').innerHTML, /NaN|undefined/);
      const expected = p.py[pr.key];
      assert.match(a.get('verdict').innerHTML, new RegExp(`SepsisWatch: ${expected.firings ? expected.firings + ' alert' : 'no alert yet'}`));
      if (p.onset !== null && p.onset < p.n_hours) {
        assert.ok(a.get('verdict').innerHTML.includes(expected.first_win < 0 ? 'SepsisWatch: <b>missed' : `SepsisWatch: <b>caught ${p.onset - expected.first_win} h`));
      } else if (p.onset === null) assert.match(a.get('verdict').innerHTML, /Every alert above was a false alarm/);
    }
  }
});

test('patient 12 preserves its 32-hour catch and earlier false firing', async () => {
  const a = await loadApp();
  a.get('patientSel').value = 11; a.get('patientSel').onchange(); a.get('endBtn').onclick();
  assert.match(a.get('verdict').innerHTML, /caught 32 h before/);
  assert.match(a.get('verdict').innerHTML, /1 other alert outside the window counted as false/);
});

test('slider, pause, restart, speed and playback completion work without real timers', async () => {
  const a = await loadApp();
  a.get('hourSlider').oninput({ target: { value: '68' } });
  assert.match(a.get('hourLabel').textContent, /hour 68/);
  assert.equal(a.timers.size, 0);
  a.get('playBtn').onclick(); assert.equal(a.timers.size, 1);
  a.get('speedSel').value = '80'; a.get('speedSel').onchange();
  assert.equal([...a.timers.values()][0].delay, 80);
  [...a.timers.values()][0].fn(); assert.match(a.get('hourLabel').textContent, /hour 69/);
  a.get('restartBtn').onclick(); assert.match(a.get('hourLabel').textContent, /hour 0/);
  for (let i = 0; i < 80; i++) for (const timer of [...a.timers.values()]) timer.fn();
  assert.equal(a.timers.size, 0);
  a.get('playBtn').onclick(); assert.match(a.get('hourLabel').textContent, /hour 0/);
});

test('tabs support click, deep links and arrow/Home/End keyboard selection', async () => {
  const a = await loadApp('#method');
  assert.equal(a.get('method').hidden, false); assert.equal(a.get('replay').hidden, true);
  a.get('tab-eval').onclick(); assert.equal(a.location.hash, '#eval');
  assert.equal(a.get('tab-eval').tabIndex, 0);
  assert.equal(a.get('tab-method').tabIndex, -1);
  const key = (tab, value) => { let prevented = false;
    a.get(tab).onkeydown({ key: value, preventDefault() { prevented = true; } });
    assert.equal(prevented, true);
  };
  key('tab-eval', 'ArrowRight'); assert.equal(a.document.activeElement.id, 'tab-method');
  key('tab-method', 'ArrowRight'); assert.equal(a.document.activeElement.id, 'tab-replay');
  key('tab-replay', 'ArrowLeft'); assert.equal(a.get('method').hidden, false);
  key('tab-method', 'Home'); assert.equal(a.get('replay').hidden, false);
  key('tab-replay', 'End'); assert.equal(a.get('method').hidden, false);
  a.get('toEval').onclick({ preventDefault() {} }); assert.equal(a.get('eval').hidden, false);
  assert.equal(a.document.activeElement.id, 'tab-eval');
});

test('generated tables give every column a header with accessible text (no empty <th>)', async () => {
  const a = await loadApp();
  a.get('endBtn').onclick();
  for (const id of ['costBox', 'evalBody']) {
    const html = a.get(id).innerHTML;
    assert.match(html, /<table/);
    assert.doesNotMatch(html, /<th[^>]*>\s*<\/th>/, `${id} has an empty header cell`);
  }
});

test('page head carries description, canonical and social preview tags', () => {
  const html = fs.readFileSync(`${__dirname}/index.html`, 'utf8');
  for (const re of [/<meta name="description" content="[^"]{50,}"/, /<link rel="canonical" href="https:\/\/sepsiswatch\.vercel\.app\/"/,
    /<meta property="og:title"/, /<meta property="og:description"/, /<meta property="og:url"/,
    /<meta property="og:image" content="https:\/\/sepsiswatch\.vercel\.app\/og\.png"/, /<meta property="og:image:alt"/,
    /<meta name="twitter:card" content="summary_large_image"/, /<meta name="twitter:image"/, /<html lang="en">/]) {
    assert.match(html, re);
  }
  assert.doesNotMatch(html, /<img(?![^>]*\balt=)[^>]*>/, 'every <img> needs an alt attribute');
});
