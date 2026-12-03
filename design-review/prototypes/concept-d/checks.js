// Extra measured checks for Concept D (reader chrome behaviour, rooms contrast, resume ritual).
// Run from this folder: NODE_PATH=$(npm root -g) node checks.js   -> writes ../../evidence/concept-d-checks.json
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const axeSrc = fs.readFileSync(path.join(__dirname, '../../tools/node_modules/axe-core/axe.min.js'), 'utf8');
const root = path.join(__dirname, '..');
const mime = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end() } r.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r) });
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const base = `http://127.0.0.1:${srv.address().port}/concept-d/`;
  const b = await chromium.launch();
  const res = { date: new Date().toISOString(), reader: {}, rooms: {}, resume: null };

  // ── reader chrome ──
  for (const page of ['reader.html', 'reader-bn.html']) for (const [w, h] of [[1440, 900], [390, 844]]) {
    const ctx = await b.newContext({ viewport: { width: w, height: h } }); const p = await ctx.newPage();
    await p.addInitScript(() => { window.__cls = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value }).observe({ type: 'layout-shift', buffered: true }) });
    await p.goto(base + page, { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
    const topY0 = await p.evaluate(() => document.querySelector('.page h1').getBoundingClientRect().top + scrollY);
    const op = () => p.evaluate(() => +getComputedStyle(document.getElementById('r-top')).opacity);
    const r = { startOpacity: await op() };
    for (let i = 0; i < 4; i++) { await p.mouse.wheel(0, 120); await p.waitForTimeout(60) }
    await p.waitForTimeout(700); r.afterScrollDownOpacity = await op();
    r.contentOffsetUnchanged = (await p.evaluate(() => document.querySelector('.page h1').getBoundingClientRect().top + scrollY)) === topY0;
    // keyboard: Tab must reveal controls and land on a control inside the hidden bar
    await p.keyboard.press('Tab'); await p.keyboard.press('Tab');
    r.focusAfterTab = await p.evaluate(() => { const e = document.activeElement; return e ? (e.className || e.tagName) : null });
    await p.waitForTimeout(500); r.opacityWhileFocused = await op();
    r.focusedControlInViewport = await p.evaluate(() => { const e = document.activeElement.getBoundingClientRect(); return e.top >= 0 && e.bottom <= innerHeight && e.width > 0 });
    // Aa opens panel by keyboard, Esc closes and returns focus
    await p.focus('#aa'); await p.keyboard.press('Enter'); r.panelOpensByKeyboard = await p.evaluate(() => !document.getElementById('panel').hidden);
    await p.keyboard.press('Escape'); r.escClosesPanelAndReturnsFocus = await p.evaluate(() => document.getElementById('panel').hidden && document.activeElement.id === 'aa');
    // scroll up reveals
    await p.mouse.wheel(0, -300); await p.waitForTimeout(600); r.scrollUpReveals = (await op()) === 1;
    r.layoutShiftScore = +(await p.evaluate(() => window.__cls)).toFixed(4);
    // body text size / measure
    r.body = await p.evaluate(() => { const t = document.querySelector('.text p'); const cs = getComputedStyle(t); const wpx = t.getBoundingClientRect().width; return { fontSizePx: parseFloat(cs.fontSize), lineHeightPx: Math.round(parseFloat(cs.lineHeight)), measurePx: Math.round(wpx), family: cs.fontFamily.split(',')[0] } });
    res.reader[`${page}@${w}`] = r; await ctx.close();
  }
  // reduced motion: chrome hides without transition
  { const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' }); const p = await ctx.newPage(); await p.goto(base + 'reader.html', { waitUntil: 'networkidle' });
    res.reader.reducedMotionTransitionOnChrome = await p.evaluate(() => getComputedStyle(document.getElementById('r-top')).transitionDuration);
    res.reader.reducedMotionBodyTransition = await p.evaluate(() => getComputedStyle(document.body).transitionDuration);
    await ctx.close() }

  // ── rooms: axe (wcag2a/aa/21/22) on every page in each room ──
  const pages = fs.readdirSync(__dirname).filter(f => f.endsWith('.html'));
  for (const room of ['morning', 'evening', 'night']) {
    res.rooms[room] = {};
    for (const [w, h] of [[1440, 900], [390, 844]]) {
      const ctx = await b.newContext({ viewport: { width: w, height: h } }); const p = await ctx.newPage();
      await p.goto(base + 'index.html'); await p.evaluate(r => localStorage.setItem('cd-room', r), room);
      for (const pg of pages) {
        await p.goto(base + pg, { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(450);
        await p.addScriptTag({ content: axeSrc });
        const v = await p.evaluate(async () => (await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] } })).violations.map(x => x.id + 'x' + x.nodes.length));
        if (v.length) (res.rooms[room][`${pg}@${w}`] = v);
      }
      await ctx.close();
    }
    if (!Object.keys(res.rooms[room]).length) res.rooms[room] = 'no axe violations on any page at 1440 and 390';
  }

  // ── resume ritual: reader writes progress, home shows it ──
  { const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } }); const p = await ctx.newPage();
    await p.goto(base + 'reader-bn.html', { waitUntil: 'networkidle' });
    for (let i = 0; i < 12; i++) { await p.mouse.wheel(0, 300); await p.waitForTimeout(40) }
    await p.waitForTimeout(300);
    await p.goto(base + 'index.html', { waitUntil: 'networkidle' });
    res.resume = await p.evaluate(() => ({ eyebrow: document.getElementById('quiet-h').textContent, title: document.getElementById('quiet-title').textContent, button: document.getElementById('quiet-btn').textContent, href: document.getElementById('quiet-btn').getAttribute('href'), resumeVisible: !document.getElementById('resume').hidden, text: document.getElementById('resume-txt').textContent }));
    await p.screenshot({ path: path.join(__dirname, '../../screenshots/concept-d/index-resume-1440.png') });
    await ctx.close() }
  await b.close(); srv.close();
  fs.writeFileSync(path.join(__dirname, '../../evidence/concept-d-checks.json'), JSON.stringify(res, null, 1));
  console.log(JSON.stringify(res, null, 1));
})();
