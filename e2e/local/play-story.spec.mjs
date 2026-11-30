// Play story browser acceptance on the local replica (plan Task 11; brief .superpowers/sdd/2026-11-30-play-story/task-11-brief.md).
//
// Thirteen checks at desktop 1440x900 and phone 390x844 (isMobile, hasTouch), Playwright Chromium, loopback only.
// Prerequisites (see e2e/local/seed_play_story.py and e2e/local/br_settings.py):
//   npm run build && manage.py collectstatic; a fresh migrated local database seeded by seed_play_story.py;
//   server A: manage.py runserver 127.0.0.1:8791 (MAISON_ENV=local MAISON_AUDIO=true MAISON_VIDEO=true
//             MAISON_VIDEO_PROVIDER=r2 MAISON_FREE_ACCESS=false PUBLIC_BASE_URL=http://127.0.0.1:8791);
//   server B: the same with DJANGO_SETTINGS_MODULE=e2e.local.br_settings on 127.0.0.1:8792 (trusted territory BR).
// Run: PLAY_STORY_SEED=<seed ids json> node e2e/local/play-story.spec.mjs
// Writes docs/evidence/publication-browser-20261130-play-story.json and screenshots under docs/evidence/play-story-20261130/.
// The evidence is written only by this script; it records failures as failures and exits non-zero on any.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const BASE = process.env.PLAY_STORY_BASE || 'http://127.0.0.1:8791';
const BR_BASE = process.env.PLAY_STORY_BR_BASE || 'http://127.0.0.1:8792';
for (const url of [BASE, BR_BASE]) if (new URL(url).hostname !== '127.0.0.1') throw new Error('loopback servers only: ' + url);
const SEED = JSON.parse(fs.readFileSync(process.env.PLAY_STORY_SEED, 'utf8'));
const EVIDENCE = process.env.PLAY_STORY_EVIDENCE || path.join(ROOT, 'docs/evidence/publication-browser-20261130-play-story.json');
const SHOTS = process.env.PLAY_STORY_SHOTS || path.join(ROOT, 'docs/evidence/play-story-20261130');
const AXE = fs.readFileSync(path.join(ROOT, 'node_modules/axe-core/axe.min.js'), 'utf8');
const AXE_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const ONLY = (process.env.PLAY_STORY_ONLY || '').split(',').filter(Boolean);

const B = SEED.bicharak, F = SEED.film, P = SEED.pass;
const VIEWPORTS = {
  desktop: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 },
  phone: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
};
const TITLES = {
  1: 'Title page: Read (.button) then ▶ Play story (.button.secondary), no overflow',
  2: 'Signed out (Q4): sample, sign-in return_to, Audio only after sign-in; no-sample title goes to sign-in',
  3: 'Audio-only title: Audio only, Film disabled with reason, 3 s playback, seek, Media Session, Read at the timing paragraph',
  4: 'Both: Film with default captions showing cues, Audio only keeps the place and plays, remembered, Film at the mapped place',
  5: 'Explicit mode and low data: ?mode=film, Settings switch at 48 kbps, Save-Data, reader switch with Save-Data',
  6: 'Screen off (desktop Chromium): film -> audio at the mapped place, announced, stays Audio only, choice unchanged',
  7: 'Mini player persists in Audio mode across an in-app link; docked bar; Close player; Film does a full navigation',
  8: 'Redirects: /listen/ and /watch/ keep query and hash; signed-out /watch/ -> sign-in -> /play/?mode=film',
  9: 'No Pass: Pass panel inside #story-island, See the Pass with return_to, paid Pass page line',
  10: 'Deferred region BR (trusted territory on the local server): title and /play/ show the unavailable page',
  11: 'Keyboard only (desktop), switch contrast and styling in both places, axe on six pages',
  12: 'Phone: switch and controls fit at 390 px, tap targets >= 44 px, Bengali title not clipped',
  13: 'No console errors, media 200/206 with the right type, no /play/ in the service worker cache or sitemap',
};

const checks = {};
const shots = [];
const blocked = [];
const logs = { desktop: freshLog(), phone: freshLog() };
function freshLog() { return { errors: [], expectedErrors: [], media: [], grants: [], switches: [], navigations: 0 }; }

class CheckFailure extends Error { constructor(message, data) { super(message); this.data = data; } }
function assert(condition, message, data) { if (!condition) throw new CheckFailure(message, data); }

async function check(id, vp, fn) {
  if (ONLY.length && !ONLY.includes(String(id))) return;
  checks[id] ||= { title: TITLES[id], viewports: {} };
  const started = Date.now();
  process.stdout.write(`check ${id} ${vp} ... `);
  try {
    const details = await fn();
    checks[id].viewports[vp] = { status: 'pass', seconds: Math.round((Date.now() - started) / 1000), details };
    console.log('pass');
  } catch (error) {
    checks[id].viewports[vp] = { status: 'fail', seconds: Math.round((Date.now() - started) / 1000), failure: error.message,
      data: error.data ?? null, stack: error instanceof CheckFailure ? undefined : String(error.stack || '').split('\n').slice(0, 4).join(' | ') };
    console.log('FAIL: ' + error.message + (error.data ? ' ' + JSON.stringify(error.data).slice(0, 600) : ''));
  }
}

// ------------------------------------------------------------------------------------------------ browser plumbing
let browser;
async function launch() {
  try { return await chromium.launch(); } catch { return chromium.launch({ executablePath: '/opt/pw-browsers/chromium' }); }
}

async function context(vp, { state, init, label = 'main' } = {}) {
  const ctx = await browser.newContext({ ...VIEWPORTS[vp], ...(state ? { storageState: state } : {}) });
  await ctx.route('**/*', (route) => {
    const host = new URL(route.request().url()).hostname;
    if (host === '127.0.0.1') return route.continue();
    blocked.push(route.request().url());
    return route.abort();
  });
  if (init) await ctx.addInitScript(init);
  const log = logs[vp];
  ctx.on('page', (page) => watch(page, log, label));
  return ctx;
}

function watch(page, log, label) {
  const where = () => { try { return new URL(page.url()).pathname; } catch { return page.url(); } };
  const expected = label === 'br';
  page.on('console', (m) => { if (m.type() === 'error') (expected ? log.expectedErrors : log.errors).push({ page: where(), text: m.text() }); });
  page.on('pageerror', (e) => log.errors.push({ page: where(), text: String(e) }));
  page.on('request', (req) => {
    const url = new URL(req.url());
    if (req.method() === 'POST' && url.pathname === '/api/v1/media/grants') {
      let body = {};
      try { body = JSON.parse(req.postData() || '{}'); } catch {}
      log.grants.push({ page: where(), asset_id: body.asset_id, at: Date.now() });
    }
  });
  page.on('response', async (res) => {
    const url = new URL(res.url());
    if (/^\/api\/v1\/content\/(local-assets|audio-previews|video-captions)\//.test(url.pathname)) {
      log.media.push({ page: where(), path: url.pathname.replace(/[0-9a-f-]{36}/g, '<id>'), status: res.status(),
                       content_type: res.headers()['content-type'] || '', range: res.request().headers().range || null });
    }
    if (url.pathname === '/api/v1/media/grants' && res.request().method() === 'POST') {
      try { const json = await res.json(); const g = log.grants.findLast((x) => x.asset_id === json.asset_id); if (g) Object.assign(g, { status: res.status(), quality_kbps: json.quality_kbps, content_type: json.content_type }); } catch {}
    }
    if (url.pathname === '/api/v1/content/switch-position') {
      try { log.switches.push({ page: where(), status: res.status(), ...(await res.json()) }); } catch {}
    }
  });
}

async function until(page, fn, arg, { timeout = 15000, label = 'condition', interval = 100 } = {}) {
  const deadline = Date.now() + timeout;
  let value;
  while (Date.now() < deadline) {
    value = await page.evaluate(fn, arg).catch((e) => ({ __error: String(e) }));
    if (value && !value.__error) return value;
    await page.waitForTimeout(interval);
  }
  throw new CheckFailure(`timed out waiting for ${label}`, value);
}

async function apiSignIn(ctx, email) {
  const page = await ctx.newPage();
  await page.goto(BASE + '/en/');
  const status = await page.evaluate(async ([email, password]) => {
    const s = await (await fetch('/api/v1/session', { cache: 'no-store' })).json();
    const r = await fetch('/api/v1/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRFToken': s.csrf_token },
      body: JSON.stringify({ email, password, password_purpose_consent: true, password_purpose_version: 'password-account-v1' }) });
    return r.status; }, [email, SEED.password]);
  await page.close();
  assert(status === 200, `API sign-in for ${email} returned ${status}`);
  return ctx.storageState();
}

async function uiSignIn(page, email) {
  await page.waitForSelector('form[data-auth-form]');
  await page.fill('form[data-auth-form] input[name=email]', email);
  await page.fill('form[data-auth-form] input[name=password]', SEED.password);
  await page.check('form[data-auth-form] input[name=password_purpose_consent]');
  await Promise.all([page.waitForNavigation(), page.click('form[data-auth-form] button[type=submit]')]);
}

async function api(page, method, path, body) {
  return page.evaluate(async ([method, path, body]) => {
    const s = await (await fetch('/api/v1/session', { cache: 'no-store' })).json();
    const headers = { 'X-CSRFToken': s.csrf_token, 'Idempotency-Key': crypto.randomUUID() };
    if (body) headers['Content-Type'] = 'application/json';
    const r = await fetch('/api/v1' + path, { method, headers, body: body ? JSON.stringify(body) : undefined, cache: 'no-store' });
    return { status: r.status, json: await r.json().catch(() => null) }; }, [method, path, body]);
}

async function shot(page, name) {
  fs.mkdirSync(SHOTS, { recursive: true });
  const file = path.join(SHOTS, name + '.png');
  await page.screenshot({ path: file });
  // Keep owner screenshots small: the same pixels as a 256-colour palette PNG (Pillow, isolated mode, local file only).
  const q = spawnSync(path.join(ROOT, '.venv/bin/python'), ['-I', '-c',
    'import sys;from PIL import Image;im=Image.open(sys.argv[1]).convert("RGB");im.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.FLOYDSTEINBERG).save(sys.argv[1],optimize=True)', file]);
  if (q.status !== 0) throw new Error('screenshot quantize failed: ' + q.stderr);
  shots.push(path.relative(ROOT, file));
}

async function axe(page) {
  if (!(await page.evaluate(() => !!window.axe))) await page.evaluate(AXE + '\n;void 0');
  return page.evaluate(async (tags) => {
    const r = await axe.run(document, { runOnly: { type: 'tag', values: tags } });
    return r.violations.map((v) => ({ id: v.id, impact: v.impact, count: v.nodes.length, target: v.nodes[0] && v.nodes[0].target.join(' ') }));
  }, AXE_TAGS);
}
const blocking = (violations) => violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');

// ------------------------------------------------------------------------------------------------ page probes
const boot = (page) => page.evaluate(() => { const s = document.getElementById('story-bootstrap'); return s && JSON.parse(s.textContent); });
const switchState = (page) => page.evaluate(() => Object.fromEntries([...document.querySelectorAll('.play-mode button')].map((b) =>
  [b.textContent.trim(), { pressed: b.getAttribute('aria-pressed'), disabled: b.getAttribute('aria-disabled'),
    reason: b.getAttribute('aria-describedby') ? document.getElementById(b.getAttribute('aria-describedby'))?.textContent.trim() : null }])));
const MEDIA = `() => { const pick = (sel) => { const el = document.querySelector(sel); return el ? {time: el.currentTime, paused: el.paused, ended: el.ended,
  ready: el.readyState, duration: el.duration, src: !!el.currentSrc} : null; };
  return {audio: pick('#persistent-media audio') || pick('#story-island audio') || pick('audio'), video: pick('video')}; }`;
const media = (page) => page.evaluate(`(${MEDIA})()`);
const overflow = (page) => page.evaluate(() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth }));
const status = (page) => page.evaluate(() => document.querySelector('.play-mode-status')?.textContent.trim() || '');
const pressed = async (page) => Object.entries(await switchState(page)).filter(([, v]) => v.pressed === 'true').map(([k]) => k);
function clockMs(text) {
  const m = /(\d+):(\d{2})(?::(\d{2}))?\s*\.?$/.exec(text.trim());
  if (!m) return null;
  return m[3] ? ((+m[1]) * 3600 + (+m[2]) * 60 + (+m[3])) * 1000 : ((+m[1]) * 60 + (+m[2])) * 1000;
}

/** A trusted user gesture inside the page (sticky activation), then play() on the element: the native controls'
 * play button is not addressable from the accessibility tree, so the run clicks the page and calls play(). */
async function gesture(page) {
  const target = page.locator('#play-story-title:visible, main h1:visible').first();
  if (await target.count()) await target.click(); else await page.mouse.click(5, 5);
}
async function playAudio(page) {
  await gesture(page);
  await until(page, () => { const a = document.querySelector('#persistent-media audio, #story-island audio'); return a && a.currentSrc ? true : (a ? (a.play().catch(() => {}), false) : false); },
    null, { label: 'audio element with a source' }).catch(() => {});
  await page.evaluate(() => document.querySelector('#persistent-media audio, #story-island audio')?.play());
  return until(page, () => { const a = document.querySelector('#persistent-media audio, #story-island audio'); return a && !a.paused && a.currentTime > 0.2 ? a.currentTime : false; },
    null, { label: 'audio playing' });
}
async function startFilm(page) {
  const watch = page.locator('#story-island .video-room button', { hasText: /^(Watch|Retry)$/ });
  await watch.click();
  await until(page, () => { const v = document.querySelector('video'); return v && v.readyState >= 1; }, null, { label: 'film metadata', timeout: 20000 });
  await page.evaluate(() => document.querySelector('video').play());
  return until(page, () => { const v = document.querySelector('video'); return v && !v.paused && v.currentTime > 0.3 ? v.currentTime : false; }, null, { label: 'film playing' });
}
async function advancing(page, kind, ms = 1500) {
  const a = (await media(page))[kind];
  await page.waitForTimeout(ms);
  const b = (await media(page))[kind];
  return { from: a?.time, to: b?.time, paused: b?.paused, advanced: !!a && !!b && !b.paused && b.time - a.time > ms / 1000 * 0.5 };
}
async function waitPrefsSaved(page, mode) {
  await until(page, async (mode) => { const r = await fetch('/api/v1/me/preferences', { cache: 'no-store' }); const j = await r.json(); return j.play_mode === mode; },
    mode, { label: `play_mode saved as ${mode}`, interval: 700 });
}

/** Computed switch styles and contrast against the nearest painted surface behind the island. */
const SWITCH_STYLE = `() => {
  const rgb = (v) => { const m = v.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const p = m[1].split(/[ ,\\/]+/).filter(Boolean).map(Number); return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; };
  const lum = (c) => { const f = (x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const [h, l] = [lum(a), lum(b)].sort((x, y) => y - x); return Math.round((h + 0.05) / (l + 0.05) * 100) / 100; };
  const surface = (el) => { for (let n = el.parentElement; n; n = n.parentElement) { const c = rgb(getComputedStyle(n).backgroundColor); if (c && c.a > 0.5) return {color: c, by: n.id || n.className || n.tagName}; } return {color: rgb(getComputedStyle(document.body).backgroundColor), by: 'body'}; };
  const group = document.querySelector('.play-mode'); if (!group) return null;
  const buttons = [...group.querySelectorAll('button')];
  const pressed = buttons.find((b) => b.getAttribute('aria-pressed') === 'true');
  const s = surface(group);
  const out = {surface: s.by, surface_rgb: s.color, in_persistent: !!group.closest('#persistent-media'), in_main: !!group.closest('main'), buttons: {}};
  for (const b of buttons) { const cs = getComputedStyle(b); const r = b.getBoundingClientRect();
    out.buttons[b.textContent.trim()] = {pressed: b.getAttribute('aria-pressed'), min_height: cs.minHeight, height: Math.round(r.height), width: Math.round(r.width), radius: cs.borderTopLeftRadius,
      border: cs.borderTopColor, color: cs.color, background: cs.backgroundColor, opacity: cs.opacity,
      border_contrast: rgb(cs.borderTopColor) ? ratio(rgb(cs.borderTopColor), s.color) : null, text_contrast: ratio(rgb(cs.color), s.color)}; }
  const focused = document.activeElement && group.contains(document.activeElement) ? document.activeElement : null;
  if (focused) { const cs = getComputedStyle(focused); out.focus = {button: focused.textContent.trim(), outline: cs.outlineColor, outline_style: cs.outlineStyle, outline_width: cs.outlineWidth,
    outline_contrast: rgb(cs.outlineColor) ? ratio(rgb(cs.outlineColor), s.color) : null}; }
  if (pressed) out.pressed = pressed.textContent.trim();
  return out; }`;
const switchStyle = (page) => page.evaluate(`(${SWITCH_STYLE})()`);

/** In-app links from the play page: its Back link (the focused play page has no site nav), then Explore in the nav. */
async function toExplore(page) {
  await page.locator('main > a[href^="/en/titles/"]').first().click();
  await page.waitForURL((u) => u.pathname.startsWith('/en/titles/'));
  await page.locator('nav a[href="/en/explore/"]:visible').first().click();
  await page.waitForURL((u) => u.pathname === '/en/explore/');
}

// ------------------------------------------------------------------------------------------------ the checks
async function run(vp) {
  const member = SEED.members[vp];
  const journey = SEED.members[vp + '-journey'];
  const memberCtx = await context(vp);
  const state = await apiSignIn(memberCtx, member);
  await memberCtx.close();
  const ctx = await context(vp, { state });
  const page = await ctx.newPage();
  const play = (id, query = '') => `${BASE}/en/play/${id}/${query}`;
  const title = (id) => `${BASE}/en/titles/${id}/`;

  // 1 ------------------------------------------------------------------ title page
  await check(1, vp, async () => {
    const out = {};
    for (const [name, ed] of [['bicharak', B], ['film', F]]) {
      await page.goto(title(ed.edition_id));
      const actions = await page.evaluate(() => {
        const row = document.querySelector('.title-layout .actions');
        const story = [...row.querySelectorAll('a.button')].map((a) => ({ text: a.textContent.trim(), name: a.textContent.replace('▶', '').trim(),
          className: a.className, href: a.getAttribute('href'), glyph_hidden: a.querySelector('[aria-hidden=true]')?.textContent || null,
          background: getComputedStyle(a).backgroundImage !== 'none' ? 'gradient' : getComputedStyle(a).backgroundColor, border: getComputedStyle(a).borderTopColor }));
        return { story, other: [...row.children].filter((c) => !c.matches('a.button') && !c.hidden).map((c) => c.textContent.trim()) };
      });
      const o = await overflow(page);
      out[name] = { actions, overflow: o };
      assert(actions.story.length === 2, `${name}: exactly two story actions`, actions);
      // Read is the existing reader action, unchanged (spec 3.1): read_edition "Open this edition", or preview "Read the free preview".
      assert(actions.story[0].className === 'button' && ['Open this edition', 'Read the free preview'].includes(actions.story[0].text) && actions.story[0].href.startsWith(`/en/read/${ed.edition_id}/`), `${name}: first is Read (.button)`, actions);
      assert(actions.story[1].className === 'button secondary' && actions.story[1].name === 'Play story' && actions.story[1].glyph_hidden === '▶', `${name}: second is ▶ Play story (.button.secondary)`, actions);
      assert(o.scrollWidth <= o.innerWidth, `${name}: no horizontal overflow`, o);
      if (name === 'bicharak') await shot(page, `title-${vp}`);
    }
    return out;
  });

  // 2 ------------------------------------------------------------------ signed out (Q4)
  await check(2, vp, async () => {
    const anon = await context(vp);
    const p = await anon.newPage();
    const out = {};
    await p.goto(title(B.edition_id));
    await p.click('.title-layout .actions a.button.secondary');
    await p.waitForURL((u) => u.pathname === `/en/play/${B.edition_id}/preview/`);
    out.sample_url = new URL(p.url()).pathname;
    const t0 = await playAudio(p);
    await p.waitForTimeout(3300);
    const t1 = (await media(p)).audio;
    out.sample_played = { from: t0, to: t1.time, paused: t1.paused };
    assert(!t1.paused && t1.time - t0 >= 3, 'the sample plays 3 s', out.sample_played);
    await p.evaluate(() => { const a = document.querySelector('#persistent-media audio'); a.currentTime = Math.max(0, a.duration - 1.2); });
    await until(p, () => !!document.querySelector('dialog[open] a.button'), null, { label: 'preview end sheet with sign-in', timeout: 10000 });
    const signIn = await p.evaluate(() => { const a = [...document.querySelectorAll('dialog[open] a.button')].find((x) => x.textContent.trim() === 'Sign in'); return a && a.getAttribute('href'); });
    const returnTo = signIn && new URL(signIn, BASE).searchParams.get('return_to');
    out.sign_in_href = signIn;
    out.return_to = returnTo;
    assert(returnTo === `/en/play/${B.edition_id}/?unit_id=${B.unit_id}&mode=audio`, 'the end offers sign-in returning to /play/?unit_id=…&mode=audio', out);
    await p.click('dialog[open] a.button:text-is("Sign in")');
    await uiSignIn(p, journey);
    const landed = new URL(p.url());
    out.after_sign_in = landed.pathname + landed.search;
    assert(landed.pathname === `/en/play/${B.edition_id}/` && landed.searchParams.get('mode') === 'audio' && landed.searchParams.get('unit_id') === B.unit_id, 'lands on the full player URL', out);
    await until(p, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch rendered' });
    out.after_sign_in_mode = { initial_mode: (await boot(p)).initial_mode, pressed: await pressed(p) };
    assert(out.after_sign_in_mode.initial_mode === 'audio' && out.after_sign_in_mode.pressed.join() === 'Audio only', 'after sign-in it is Audio only', out);
    await anon.close();
    // A title without a sample: Play story goes straight to sign-in with return_to=/en/play/<e>/.
    const anon2 = await context(vp);
    const q = await anon2.newPage();
    await q.goto(title(F.edition_id));
    const href = await q.getAttribute('.title-layout .actions a.button.secondary', 'href');
    out.no_sample_href = href;
    const u = new URL(href, BASE);
    assert(u.pathname === '/en/sign-in/' && u.searchParams.get('return_to') === `/en/play/${F.edition_id}/`, 'no sample: Play story goes to sign-in with return_to=/en/play/<e>/', out);
    await q.goto(play(F.edition_id));
    const direct = new URL(q.url());
    out.direct_play_signed_out = direct.pathname + direct.search;
    assert(direct.pathname === '/en/sign-in/' && direct.searchParams.get('return_to') === `/en/play/${F.edition_id}/`, '/play/ signed out redirects to sign-in', out);
    await anon2.close();
    return out;
  });

  // 3 ------------------------------------------------------------------ audio-only title
  await check(3, vp, async () => {
    const out = {};
    await page.goto(title(B.edition_id));
    await page.click('.title-layout .actions a.button.secondary');
    await page.waitForURL((u) => u.pathname === `/en/play/${B.edition_id}/`);
    await until(page, () => document.querySelector('.play-mode button'), null, { label: 'switch' });
    out.initial_mode = (await boot(page)).initial_mode;
    const group = page.getByRole('group', { name: 'Playback mode' });
    const film = group.getByRole('button', { name: 'Film' });
    out.film = { aria_disabled: await film.getAttribute('aria-disabled'), description: await film.evaluate((b) => document.getElementById(b.getAttribute('aria-describedby'))?.textContent.trim()),
                 pressed: await film.getAttribute('aria-pressed') };
    out.audio_pressed = await group.getByRole('button', { name: 'Audio only' }).getAttribute('aria-pressed');
    assert(out.initial_mode === 'audio' && out.audio_pressed === 'true', 'opens Audio only', out);
    assert(out.film.aria_disabled === 'true' && out.film.description === 'No film for this story yet', 'Film disabled with a readable reason', out);
    await shot(page, `player-audio-${vp}`);
    const t0 = await playAudio(page);
    await page.waitForTimeout(3300);
    const t1 = (await media(page)).audio;
    out.playback = { from: t0, to: t1.time };
    assert(!t1.paused && t1.time - t0 >= 3, 'playback advances 3 s', out.playback);
    await page.evaluate((s) => { document.querySelector('#persistent-media audio').currentTime = s; }, B.seek_ms / 1000);
    const sought = await until(page, (s) => { const a = document.querySelector('#persistent-media audio'); return a.currentTime > s + 0.5 && !a.paused ? a.currentTime : false; }, B.seek_ms / 1000, { label: 'playing after seek to 07:31' });
    out.seek = { target_s: B.seek_ms / 1000, playing_at: sought };
    out.media_session = await page.evaluate(() => { const m = navigator.mediaSession && navigator.mediaSession.metadata; return m ? { title: m.title, artist: m.artist, album: m.album, artwork: (m.artwork || []).length } : null; });
    assert(out.media_session && out.media_session.title, 'Media Session metadata is set', out.media_session);
    await page.click('#persistent-media .player-options button:text-is("Switch to Read")');
    await page.click('dialog[open] button:text-is("Switch to Read")');
    await page.waitForURL((u) => u.pathname.startsWith(`/en/read/${B.edition_id}/`));
    const landed = new URL(page.url());
    out.read = { path: landed.pathname, anchor: landed.searchParams.get('anchor'), expected_anchor: B.seek_anchor_id, expected_paragraph_ordinal: B.seek_paragraph_ordinal };
    out.read.anchor_in_view = await until(page, (anchor) => { const el = document.querySelector(`[data-anchor="${anchor}"]`); if (!el) return false; const r = el.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight ? Math.round(r.top) : false; },
      B.seek_anchor_id, { label: 'timing paragraph in view' }).catch(() => false);
    assert(out.read.anchor === B.seek_anchor_id && out.read.anchor_in_view !== false, 'Read lands on the timing paragraph', out.read);
    return out;
  });

  // 4 ------------------------------------------------------------------ both: film <-> audio
  await check(4, vp, async () => {
    const out = {};
    await page.goto(play(F.edition_id));
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    out.initial = { initial_mode: (await boot(page)).initial_mode, pressed: await pressed(page) };
    assert(out.initial.initial_mode === 'film' && out.initial.pressed.join() === 'Film', 'opens in Film', out);
    await startFilm(page);
    const track = await until(page, () => { const v = document.querySelector('video'); const tr = v.querySelector('track'); const tt = v.textTracks[0];
      return tr && tt && tt.mode === 'showing' && tt.activeCues && tt.activeCues.length ? { default: tr.default, kind: tr.kind, mode: tt.mode, cue: tt.activeCues[0].text } : false; }, null, { label: 'captions showing a cue' });
    out.captions = track;
    assert(track.default === true && track.kind === 'subtitles', 'captions track is default and shows cues', track);
    await until(page, () => document.querySelector('video').currentTime >= 6.5, null, { label: 'film at 6.5 s' });
    await shot(page, `player-film-${vp}`);
    const filmAt = (await media(page)).video.time;
    await page.getByRole('button', { name: 'Audio only' }).click();
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]')?.textContent.trim() === 'Audio only', null, { label: 'Audio only pressed' });
    const said = await until(page, () => { const s = document.querySelector('.play-mode-status')?.textContent.trim(); return s || false; }, null, { label: 'switch announced' });
    const audioNow = await until(page, () => { const a = document.querySelector('#persistent-media audio'); return a && !a.paused && a.currentTime > 0 ? a.currentTime : false; }, null, { label: 'audio continues playing' });
    const keep = await advancing(page, 'audio');
    out.to_audio = { film_at_s: filmAt, announced: said, announced_ms: clockMs(said.replace(/\.$/, '')), audio_at_s: audioNow, continues: keep,
                     focus: await page.evaluate(() => ({ text: document.activeElement?.textContent.trim(), pressed: document.activeElement?.getAttribute('aria-pressed') })),
                     switch_position: logs[vp].switches.at(-1) };
    assert(Math.abs(out.to_audio.announced_ms / 1000 - filmAt) <= 2, 'Audio only keeps the place within ±2 s', out.to_audio);
    assert(keep.advanced, 'audio continues playing after the switch', out.to_audio);
    assert(out.to_audio.focus.text === 'Audio only' && out.to_audio.focus.pressed === 'true', 'focus stays on the pressed switch button', out.to_audio.focus);
    await waitPrefsSaved(page, 'audio');
    await page.reload();
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch after reload' });
    out.reload_1 = { initial_mode: (await boot(page)).initial_mode, remembered: (await boot(page)).remembered_mode, pressed: await pressed(page) };
    assert(out.reload_1.initial_mode === 'audio' && out.reload_1.pressed.join() === 'Audio only', 'reload -> Audio only (remembered)', out.reload_1);
    await playAudio(page);
    await page.evaluate(() => { document.querySelector('#persistent-media audio').currentTime = 15; });
    await until(page, () => { const a = document.querySelector('#persistent-media audio'); return a.currentTime > 15.8 && !a.paused; }, null, { label: 'audio at 16 s' });
    const audioAt = (await media(page)).audio.time;
    await page.getByRole('button', { name: 'Film' }).click();
    const filmNow = await until(page, () => { const v = document.querySelector('video'); return v && !v.paused && v.currentTime > 0.5 ? v.currentTime : false; }, null, { label: 'film autoplays after Audio -> Film', timeout: 20000 });
    const filmKeep = await advancing(page, 'video');
    const said2 = await status(page);
    out.to_film = { audio_at_s: audioAt, announced: said2, announced_ms: clockMs(said2.replace(/\.$/, '')), film_at_s: filmNow, autoplay: filmKeep,
                    focus: await page.evaluate(() => ({ text: document.activeElement?.textContent.trim(), pressed: document.activeElement?.getAttribute('aria-pressed') })) };
    assert(out.to_film.announced_ms !== null && Math.abs(out.to_film.announced_ms / 1000 - audioAt) <= 2 && Math.abs(filmNow - audioAt) <= 3, 'Film opens at the mapped place', out.to_film);
    assert(filmKeep.advanced, 'film autoplays after Audio -> Film', out.to_film);
    assert(out.to_film.focus.text === 'Film' && out.to_film.focus.pressed === 'true', 'focus stays on Film', out.to_film.focus);
    await waitPrefsSaved(page, 'film');
    await page.reload();
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch after reload' });
    out.reload_2 = { initial_mode: (await boot(page)).initial_mode, pressed: await pressed(page) };
    assert(out.reload_2.initial_mode === 'film' && out.reload_2.pressed.join() === 'Film', 'reload -> Film', out.reload_2);
    return out;
  });

  // 5 ------------------------------------------------------------------ explicit and low data
  await check(5, vp, async () => {
    const out = {};
    // a. ?mode=film beats a remembered audio choice and is not remembered.
    await page.goto(play(F.edition_id));
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    await page.getByRole('button', { name: 'Audio only' }).click();
    await waitPrefsSaved(page, 'audio');
    await page.goto(play(F.edition_id, '?mode=film'));
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    out.a_explicit = { initial_mode: (await boot(page)).initial_mode, explicit: (await boot(page)).explicit_mode, remembered: (await boot(page)).remembered_mode, pressed: await pressed(page) };
    await page.goto(play(F.edition_id));
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    out.a_reload = { initial_mode: (await boot(page)).initial_mode, pressed: await pressed(page) };
    assert(out.a_explicit.pressed.join() === 'Film' && out.a_explicit.remembered === 'audio', '?mode=film opens Film with play_mode=audio', out);
    assert(out.a_reload.pressed.join() === 'Audio only', 'without mode it returns to the remembered choice', out);
    await page.getByRole('button', { name: 'Film' }).click();
    await waitPrefsSaved(page, 'film');
    // b. Settings: Low data on -> Audio only at 48 kbps; off -> Film.
    const setLowData = async (on) => {
      await page.goto(`${BASE}/en/settings/`);
      const box = page.getByLabel('Low data: start stories in Audio only');
      await box.waitFor();
      if (on) await box.check(); else await box.uncheck();
      await page.click('#account-settings-form button.button');
      await until(page, async (on) => (await (await fetch('/api/v1/me/preferences', { cache: 'no-store' })).json()).low_data_mode === on, on, { label: 'low_data_mode saved', interval: 700 });
    };
    await setLowData(true);
    if (vp === 'desktop' || vp === 'phone') { await page.getByLabel('Low data: start stories in Audio only').scrollIntoViewIfNeeded(); await shot(page, `settings-low-data-${vp}`); }
    const grantsBefore = logs[vp].grants.length;
    await page.goto(play(F.edition_id));
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    const lb = await boot(page);
    out.b_low_data = { initial_mode: lb.initial_mode, low_data: lb.low_data, pressed: await pressed(page), bootstrap_kbps: lb.audio?.chapters?.[0]?.quality_kbps,
                       bootstrap_asset: lb.audio?.chapters?.[0]?.asset_id };
    await playAudio(page);
    const grants = logs[vp].grants.slice(grantsBefore);
    out.b_low_data.grants = grants.map((g) => ({ asset_id: g.asset_id, quality_kbps: g.quality_kbps, video: g.asset_id === F.video_asset_id }));
    assert(out.b_low_data.pressed.join() === 'Audio only' && lb.initial_mode === 'audio', 'low data opens Audio only', out.b_low_data);
    assert(out.b_low_data.bootstrap_kbps === 48 && out.b_low_data.bootstrap_asset === F.audio_asset_ids['48'], 'bootstrap rendition is 48 kbps', out.b_low_data);
    assert(grants.length && grants.every((g) => g.asset_id === F.audio_asset_ids['48'] && g.quality_kbps === 48), 'the grant request is the 48 kbps rendition', out.b_low_data);
    await setLowData(false);
    await page.goto(play(F.edition_id));
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    out.b_off = { initial_mode: (await boot(page)).initial_mode, pressed: await pressed(page) };
    assert(out.b_off.pressed.join() === 'Film', 'unticked -> Film again', out.b_off);
    // c. Save-Data (navigator.connection.saveData) -> Audio only, no video grant.
    const saver = await context(vp, { state, init: () => { Object.defineProperty(Navigator.prototype, 'connection', { configurable: true, get: () => Object.assign(new EventTarget(), { saveData: true, effectiveType: '4g' }) }); } });
    const s = await saver.newPage();
    const from = logs[vp].grants.length;
    await s.goto(play(F.edition_id));
    await until(s, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    out.c_save_data = { save_data: await s.evaluate(() => navigator.connection.saveData), server_initial: (await boot(s)).initial_mode, pressed: await pressed(s) };
    await playAudio(s);
    await s.waitForTimeout(1500);
    out.c_save_data.grants = logs[vp].grants.slice(from).map((g) => g.asset_id === F.video_asset_id ? 'video' : 'audio');
    out.c_save_data.film_bytes = logs[vp].media.filter((m) => m.page === `/en/play/${F.edition_id}/` && /video/.test(m.content_type)).length;
    assert(out.c_save_data.pressed.join() === 'Audio only', 'Save-Data gives Audio only', out.c_save_data);
    assert(!out.c_save_data.grants.includes('video'), 'no /media/grants request for the video asset', out.c_save_data);
    // d. Reader switch with Save-Data lands on /play/…&mode=audio at the mapped place, no video grant.
    const reader = await s.goto(`${BASE}/en/read/${F.edition_id}/${F.unit_id}/`);
    assert(reader.status() === 200, 'reader opens', { status: reader.status() });
    // The reader holds an exact place opened by ?anchor= (jump) until a hand scroll; the fixture text fits one screen.
    const target = await s.evaluate(() => { const ps = [...document.querySelectorAll('#reading-text [data-anchor]')]; return { anchor: ps[3].dataset.anchor, index: 3, count: ps.length }; });
    await s.goto(`${BASE}/en/read/${F.edition_id}/${F.unit_id}/?anchor=${target.anchor}&offset=0`);
    await s.waitForTimeout(1200);
    const from2 = logs[vp].grants.length;
    const link = s.locator('[data-format-switch="play"]');
    out.d_reader = { link_visible: await link.isVisible(), target };
    if (!out.d_reader.link_visible) await s.evaluate(() => document.querySelector('[data-format-switch="play"]').scrollIntoView());
    await link.click();
    await s.waitForURL((u) => u.pathname === `/en/play/${F.edition_id}/`, { timeout: 15000 });
    const landed = new URL(s.url());
    await until(s, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    out.d_reader.landed = landed.pathname + landed.search;
    out.d_reader.mode = landed.searchParams.get('mode');
    out.d_reader.position_ms = Number(landed.searchParams.get('position_ms'));
    out.d_reader.pressed = await pressed(s);
    out.d_reader.switch_position = logs[vp].switches.at(-1);
    await s.waitForTimeout(1500);
    out.d_reader.grants = logs[vp].grants.slice(from2).map((g) => g.asset_id === F.video_asset_id ? 'video' : 'audio');
    // Paragraph 4 (index 3) starts after 1 + 3 + 3 sentences of 2 s: 14 s on the shared sentence map.
    out.d_reader.expected_position_ms = 14000;
    assert(out.d_reader.mode === 'audio' && out.d_reader.pressed.join() === 'Audio only', 'reader switch lands on /play/…&mode=audio', out.d_reader);
    assert(out.d_reader.switch_position?.outcome === 'mapped' && Math.abs(out.d_reader.position_ms - out.d_reader.switch_position.to_location.position_ms) === 0
      && Math.abs(out.d_reader.position_ms - 14000) <= 2000, 'at the mapped place', out.d_reader);
    assert(!out.d_reader.grants.includes('video'), 'no video grant from the reader switch', out.d_reader);
    await saver.close();
    return out;
  });

  // 6 ------------------------------------------------------------------ screen off (desktop Chromium)
  if (vp === 'desktop') await check(6, vp, async () => {
    const out = {};
    const cdp = await ctx.newCDPSession(page);
    await cdp.send('Emulation.setFocusEmulationEnabled', { enabled: true });
    await page.goto(play(F.edition_id));
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    out.before = { pressed: await pressed(page), play_mode: (await api(page, 'GET', '/me/preferences')).json.play_mode };
    assert(out.before.pressed.join() === 'Film', 'starts in Film', out.before);
    await startFilm(page);
    await until(page, () => document.querySelector('video').currentTime >= 9, null, { label: 'film at 9 s' });
    const filmAt = (await media(page)).video.time;
    await page.evaluate(() => {
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
      Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });
      document.dispatchEvent(new Event('visibilitychange'));
    });
    const audioAt = await until(page, () => { const a = document.querySelector('audio'); return a && !a.paused && a.currentTime > 0 ? a.currentTime : false; }, null, { label: 'audio plays while hidden' });
    const hiddenPlay = await advancing(page, 'audio');
    out.hidden = { film_at_s: filmAt, audio_started_at_s: audioAt, plays: hiddenPlay, pressed: await pressed(page), switch_position: logs[vp].switches.at(-1),
                   video_paused: (await media(page)).video?.paused ?? 'unmounted' };
    assert(hiddenPlay.advanced && audioAt <= filmAt + 1.5 && filmAt - audioAt <= 2.5, 'the audio element plays from the mapped place', out.hidden);
    await page.evaluate(() => {
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
      Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' });
      document.dispatchEvent(new Event('visibilitychange'));
    });
    const said = await until(page, () => document.querySelector('.play-mode-status')?.textContent.trim() || false, null, { label: 'switch announced' });
    out.visible = { announced: said, pressed: await pressed(page), play_mode: (await api(page, 'GET', '/me/preferences')).json.play_mode };
    assert(/^(Now playing audio only from|Switched to Audio only while the screen was off)/.test(said), 'the status announces the switch', out.visible);
    assert(out.visible.pressed.join() === 'Audio only', 'back to visible: still Audio only', out.visible);
    assert(out.visible.play_mode === out.before.play_mode, 'the remembered choice is unchanged', out);
    out.not_certified = 'Real iOS Safari and Android Chrome lock-screen behaviour (hidden-page play() of the primed <audio>, suspension, Media Session lock-screen controls) is not certified by this run: desktop Chromium keeps sticky user activation and never suspends the page.';
    await cdp.detach();
    return out;
  });

  // 7 ------------------------------------------------------------------ mini player persists (Audio) / full navigation (Film)
  await check(7, vp, async () => {
    const out = {};
    await page.goto(play(B.edition_id));
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    await playAudio(page);
    out.play_page = { close_player: await page.locator('#persistent-media button:text-is("Close player")').count(), in_persistent: await page.evaluate(() => !!document.querySelector('#persistent-media #story-island')) };
    assert(out.play_page.close_player === 0, 'Close player is absent on the play page', out.play_page);
    await page.evaluate(() => { window.__playStoryMarker = 'kept'; });
    await toExplore(page);
    await page.waitForTimeout(500);
    const kept = await advancing(page, 'audio', 2000);
    out.after_link = { marker: await page.evaluate(() => window.__playStoryMarker || null), connected: await page.evaluate(() => !!document.querySelector('#persistent-media [data-persistent-player]')?.isConnected), audio: kept };
    assert(out.after_link.marker === 'kept' && out.after_link.connected && kept.advanced, 'player persists across the in-app link and keeps advancing', out.after_link);
    out.docked = await page.evaluate(() => {
      const vis = (el) => !!el && !el.closest('[hidden]') && el.getClientRects().length > 0;
      const island = document.querySelector('#persistent-media #story-island');
      return { switch_visible: vis(island.querySelector('.play-mode')), heading_visible: vis(island.querySelector('h1')),
               close: vis([...island.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Close player')), height: Math.round(island.getBoundingClientRect().height) };
    });
    out.docked.buttons = await page.evaluate(() => [...document.querySelectorAll('#persistent-media button')].map((b) => b.textContent.trim() + (b.closest('[hidden]') ? ' (hidden)' : '')));
    assert(!out.docked.switch_visible && out.docked.close, 'off the play page the switch is hidden and Close player is offered', out.docked);
    // Off the play page the player docks as the compact bar; open it in full, then minimize it again: the parts that
    // leave the page must not take keyboard focus with them (carried Task 10 M2).
    const toggle = (name) => page.locator('#persistent-media .player-panel > header > button', { hasText: name });
    if (await toggle('Open full player').count()) {
      out.docked.arrived_as = 'compact bar';
      await toggle('Open full player').click();
      out.expanded = await until(page, () => { const vis = (el) => !!el && !el.closest('[hidden]') && el.getClientRects().length > 0;
        const island = document.querySelector('#persistent-media #story-island');
        return vis(island.querySelector('.player-options')) ? { switch_visible: vis(island.querySelector('.play-mode')), heading_visible: vis(island.querySelector('h1')),
          close: vis([...island.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Close player')) } : false; }, null, { label: 'full player off the play page' });
      assert(!out.expanded.switch_visible && out.expanded.close, 'full player off the play page: no switch, Close player offered', out.expanded);
    }
    await toggle('Minimize player').click();
    out.bar = await until(page, () => {
      const vis = (el) => !!el && !el.closest('[hidden]') && el.getClientRects().length > 0;
      const island = document.querySelector('#persistent-media #story-island');
      const title = island.querySelector('.player-bar-title'), part = island.querySelector('.player-bar-part');
      if (!vis(title)) return false;
      const box = (el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return { text: el.textContent, left: Math.round(r.left), right: Math.round(r.right),
        width: Math.round(r.width), scroll: el.scrollWidth, client: el.clientWidth, overflow: cs.overflow, white_space: cs.whiteSpace, text_overflow: cs.textOverflow, lang: el.lang }; };
      const hidden = [...island.querySelectorAll('h1, .play-mode, .player-options, .parts-list, .eyebrow')].map((el) => ({ el: el.className || el.tagName, visible: vis(el) }));
      return { title: box(title), part: vis(part) ? box(part) : null, hidden, docked: island.querySelector('.play-story-docked') ? true : island.classList.contains('play-story-docked') || !!island.querySelector('section.play-story-docked'),
               height: Math.round(island.getBoundingClientRect().height), focus: { text: document.activeElement?.textContent.trim(), in_island: island.contains(document.activeElement) },
               page_overflow: document.documentElement.scrollWidth - innerWidth };
    }, null, { label: 'compact docked bar' });
    assert(out.bar.part && out.bar.title.text === B.title, 'the bar shows the story and part titles', out.bar);
    assert(out.bar.hidden.every((h) => !h.visible), 'docked: heading, switch and full controls are hidden', out.bar);
    assert(out.bar.focus.in_island && out.bar.focus.text === 'Open full player', 'focus stays on the bar toggle', out.bar.focus);
    assert(out.bar.page_overflow <= 0 && out.bar.title.right <= VIEWPORTS[vp].viewport.width && out.bar.part.right <= VIEWPORTS[vp].viewport.width, 'the bar does not overflow', out.bar);
    assert(out.bar.title.text_overflow === 'ellipsis' && out.bar.title.white_space === 'nowrap' && out.bar.part.text_overflow === 'ellipsis', 'bar titles truncate with an ellipsis', out.bar);
    if (vp === 'phone') await shot(page, 'docked-bar-phone');
    // Opening Film for another story closes this story's mini player (ruling).
    await page.locator('#persistent-media button:text-is("Close player")').click();
    await until(page, () => !document.querySelector('#persistent-media [data-persistent-player]') && ![...document.querySelectorAll('audio')].some((a) => !a.paused), null, { label: 'Close player closes it' });
    out.closed = true;
    await page.goto(play(B.edition_id));
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    await playAudio(page);
    await toExplore(page);
    await page.goto(play(F.edition_id));
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    out.film_closes_other = await page.evaluate(() => ({ other_players: [...document.querySelectorAll('[data-persistent-player]')].map((e) => e.dataset.editionId), playing_audio: [...document.querySelectorAll('audio')].some((a) => !a.paused) }));
    assert(!out.film_closes_other.playing_audio && !out.film_closes_other.other_players.length, "opening Film closes another story's mini player", out.film_closes_other);
    // Film: the same link is a full navigation and nothing keeps playing.
    await startFilm(page);
    await page.evaluate(() => { window.__playStoryMarker = 'film'; });
    await Promise.all([page.waitForEvent('load'), page.locator('main > a[href^="/en/titles/"]').first().click()]);
    await page.waitForURL((u) => u.pathname.startsWith('/en/titles/'));
    out.film_link = await page.evaluate(() => ({ marker: window.__playStoryMarker || null, playing: [...document.querySelectorAll('audio,video')].filter((m) => !m.paused).length,
                                               player: !!document.querySelector('[data-persistent-player]') }));
    assert(out.film_link.marker === null && out.film_link.playing === 0 && !out.film_link.player, 'Film: full navigation, nothing keeps playing', out.film_link);
    return out;
  });

  // 8 ------------------------------------------------------------------ redirects
  await check(8, vp, async () => {
    const out = {};
    await page.goto(`${BASE}/en/listen/${B.edition_id}/?unit_id=${B.unit_id}&return_to=%2Fen%2Fvault%2F#part-2`);
    await page.waitForLoadState('load');
    let u = new URL(page.url());
    out.listen = { path: u.pathname, query: Object.fromEntries(u.searchParams), hash: await page.evaluate(() => location.hash) };
    assert(u.pathname === `/en/play/${B.edition_id}/` && u.searchParams.get('unit_id') === B.unit_id && u.searchParams.get('return_to') === '/en/vault/' && u.searchParams.get('mode') === 'audio' && out.listen.hash === '#part-2',
      '/listen/ lands on /play/ with the query and the hash', out.listen);
    await page.goto(`${BASE}/en/watch/${F.edition_id}/#x`);
    await page.waitForLoadState('load');
    u = new URL(page.url());
    out.watch = { path: u.pathname, query: Object.fromEntries(u.searchParams), hash: await page.evaluate(() => location.hash) };
    assert(u.pathname === `/en/play/${F.edition_id}/` && u.searchParams.get('mode') === 'film' && out.watch.hash === '#x', '/watch/ lands on /play/?mode=film with the hash', out.watch);
    const anon = await context(vp);
    const p = await anon.newPage();
    await p.goto(`${BASE}/en/watch/${F.edition_id}/`);
    u = new URL(p.url());
    out.signed_out = { landed: u.pathname, return_to: u.searchParams.get('return_to') };
    assert(u.pathname === '/en/sign-in/' && out.signed_out.return_to === `/en/play/${F.edition_id}/?mode=film`, 'signed out: /watch/ -> sign-in with return_to', out.signed_out);
    await uiSignIn(p, journey);
    u = new URL(p.url());
    out.signed_out.after = u.pathname + u.search;
    assert(u.pathname === `/en/play/${F.edition_id}/` && u.searchParams.get('mode') === 'film', 'after sign-in -> /play/?mode=film', out.signed_out);
    await anon.close();
    return out;
  });

  // 9 ------------------------------------------------------------------ no Pass
  await check(9, vp, async () => {
    const out = {};
    await page.goto(title(P.edition_id));
    out.title_play = await page.getAttribute('.title-layout .actions a.button.secondary', 'href');
    await page.goto(play(P.edition_id));
    out.panel = await page.evaluate(() => { const panel = document.querySelector('#story-island .pass-panel');
      return panel && { inside_island: !!panel.closest('#story-island'), text: panel.querySelector('p').textContent.trim(),
        see: [...panel.querySelectorAll('a.button')].map((a) => ({ text: a.textContent.trim(), className: a.className, href: a.getAttribute('href') })),
        player: !!document.querySelector('#story-island .play-story') }; });
    const see = out.panel?.see.find((a) => a.text === 'See the Pass');
    assert(out.panel && out.panel.inside_island && !out.panel.player, 'the Pass panel sits inside #story-island with no player', out.panel);
    assert(out.panel.text === 'Play story (audio) is part of the Pass.', 'panel message', out.panel);
    assert(see && see.className === 'button' && new URL(see.href, BASE).pathname === '/en/pass/' && new URL(see.href, BASE).searchParams.get('return_to') === `/en/play/${P.edition_id}/`, 'See the Pass with return_to', out.panel);
    if (vp === 'desktop') await shot(page, 'pass-panel-desktop');
    out.axe_panel = blocking(await axe(page));
    await page.goto(new URL(see.href, BASE).href);
    // A member with no billing residence is first asked to declare it (paid market IN on the local server); the
    // paid Pass page follows once it is declared through the page's own form.
    if (await page.locator('#residence-form').count()) {
      out.pass_first_visit = 'residence form (market_state declare)';
      await page.check('#residence-form input[name=country][value=IN]');
      await page.click('#residence-form button[type=submit]');
      await until(page, async () => ((await (await fetch('/api/v1/me/billing-residence', { cache: 'no-store' })).json()) || {}).country === 'IN', null, { label: 'residence declared', interval: 700 });
      await page.goto(new URL(see.href, BASE).href);
    }
    out.pass_page = await page.evaluate(() => document.querySelector('main').innerText.includes('Reading stays free. The Pass adds Play story (audio).'));
    out.pass_page_lead = await page.evaluate(() => document.querySelector('main .lead')?.textContent.trim() || null);
    assert(out.pass_page, 'the paid Pass page shows the pass_includes line', out);
    assert(!out.axe_panel.length, 'axe: no serious or critical issues on the Pass panel', out.axe_panel);
    return out;
  });

  // 10 ----------------------------------------------------------------- deferred region BR
  await check(10, vp, async () => {
    const out = {};
    const br = await context(vp, { state, label: 'br' });
    const p = await br.newPage();
    for (const [name, url] of [['title', `${BR_BASE}/en/titles/${B.edition_id}/`], ['play', `${BR_BASE}/en/play/${B.edition_id}/`], ['play_both', `${BR_BASE}/en/play/${F.edition_id}/?mode=film`]]) {
      const res = await p.goto(url);
      out[name] = { status: res.status(), heading: await p.evaluate(() => document.querySelector('main h1')?.textContent.trim()), player: await p.evaluate(() => !!document.querySelector('#story-island, .play-mode, audio, video')),
                    signed_in: await p.evaluate(() => document.body.dataset.member || null) };
    }
    const control = await page.goto(title(B.edition_id));
    out.control_in = control.status();
    await br.close();
    assert(out.control_in === 200, 'control: the same title is available in IN');
    for (const name of ['title', 'play', 'play_both']) assert(out[name].status === 404 && !out[name].player && /unavailable/i.test(out[name].heading || ''), `${name}: unavailable page in BR`, out[name]);
    return out;
  });

  // 11 ----------------------------------------------------------------- keyboard, contrast, axe
  await check(11, vp, async () => {
    const out = { axe: {} };
    // Its own member and context: this tour reads many member endpoints in a few seconds (member_read is 180 a minute).
    const signer = await context(vp);
    const a11yState = await apiSignIn(signer, SEED.members[vp + '-a11y']);
    await signer.close();
    const a11yCtx = await context(vp, { state: a11yState });
    const page = await a11yCtx.newPage();
    if (vp === 'desktop') {
      await page.goto(title(F.edition_id));
      let tabs = 0;
      for (; tabs < 80; tabs++) {
        await page.keyboard.press('Tab');
        if (await page.evaluate(() => document.activeElement?.matches('.title-layout .actions a.button.secondary'))) break;
      }
      out.tabs_to_play_story = tabs + 1;
      assert(tabs < 80, 'Tab reaches Play story');
      await Promise.all([page.waitForURL((u) => u.pathname === `/en/play/${F.edition_id}/`), page.keyboard.press('Enter')]);
      await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
      let more = 0;
      for (; more < 40; more++) {
        await page.keyboard.press('Tab');
        if (await page.evaluate(() => !!document.activeElement?.closest('.play-mode'))) break;
      }
      out.tabs_to_switch = more + 1;
      assert(more < 40, 'Tab reaches the switch');
      const first = await page.evaluate(() => document.activeElement.textContent.trim());
      await page.keyboard.press('Tab');
      const second = await page.evaluate(() => document.activeElement.textContent.trim());
      out.switch_order = [first, second];
      assert(first === 'Film' && second === 'Audio only', 'Tab reaches both switch buttons', out.switch_order);
      out.film_mode_style = await switchStyle(page);
      out.axe.play_film = blocking(await axe(page));
      await page.keyboard.press('Enter');
      await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]')?.textContent.trim() === 'Audio only', null, { label: 'Enter toggles to Audio only' });
      await page.waitForTimeout(300);
      out.after_enter = await page.evaluate(() => ({ focus: document.activeElement?.textContent.trim(), pressed: document.activeElement?.getAttribute('aria-pressed'), focus_visible: document.activeElement?.matches(':focus-visible') }));
      assert(out.after_enter.focus === 'Audio only' && out.after_enter.pressed === 'true', 'Enter toggles and focus stays on the pressed button', out.after_enter);
      out.audio_mode_style = await switchStyle(page);
      out.axe.play_audio = blocking(await axe(page));
      for (const [label, style] of [['film (inside main)', out.film_mode_style], ['audio (docked in #persistent-media)', out.audio_mode_style]]) {
        assert(style.focus && style.focus.outline_contrast >= 3, `${label}: focus indicator meets 3:1 on its surface`, style);
        const p = style.buttons[style.pressed];
        assert(p.border_contrast >= 3 && p.text_contrast >= 3, `${label}: pressed switch meets 3:1`, style);
        assert(Object.values(style.buttons).every((b) => parseFloat(b.min_height) === 48 && b.height >= 48 && parseFloat(b.radius) >= 24), `${label}: 48 px pill`, style);
      }
      assert(out.film_mode_style.in_main && !out.film_mode_style.in_persistent && out.audio_mode_style.in_persistent, 'switch checked in both places', { film: out.film_mode_style.in_main, audio: out.audio_mode_style.in_persistent });
      const keys = (s) => Object.values(s.buttons).map((b) => [b.min_height, b.radius].join());
      assert(JSON.stringify(keys(out.film_mode_style).sort()) === JSON.stringify(keys(out.audio_mode_style).sort()), 'same switch styling in both places', { film: out.film_mode_style.buttons, audio: out.audio_mode_style.buttons });
      // restore the remembered choice for later runs
      await page.keyboard.press('Shift+Tab');
      await page.keyboard.press('Enter');
      await waitPrefsSaved(page, 'film');
    } else {
      await page.goto(play(F.edition_id));
      await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
      out.axe.play_film = blocking(await axe(page));
      await page.getByRole('button', { name: 'Audio only' }).click();
      await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]')?.textContent.trim() === 'Audio only', null, { label: 'Audio only' });
      out.axe.play_audio = blocking(await axe(page));
      await page.getByRole('button', { name: 'Film' }).click();
      await waitPrefsSaved(page, 'film');
    }
    await page.goto(title(F.edition_id));
    out.axe.title_film = blocking(await axe(page));
    await page.goto(title(B.edition_id));
    out.axe.title_bicharak = blocking(await axe(page));
    await page.goto(`${BASE}/en/settings/`);
    await page.getByLabel('Low data: start stories in Audio only').waitFor();
    out.axe.settings = blocking(await axe(page));
    await page.goto(play(P.edition_id));
    out.axe.pass_panel = blocking(await axe(page));
    const anon = await context(vp);
    const a = await anon.newPage();
    await a.goto(`${BASE}/en/play/${B.edition_id}/preview/`);
    await until(a, () => !!document.querySelector('#persistent-media audio'), null, { label: 'sample player' });
    out.axe.sample = blocking(await axe(a));
    await anon.close();
    await a11yCtx.close();
    for (const [name, v] of Object.entries(out.axe)) assert(!v.length, `axe: serious or critical issues on ${name}`, v);
    return out;
  });

  // 12 ----------------------------------------------------------------- phone fit (both viewports measured; 390 px is the requirement)
  await check(12, vp, async () => {
    const out = {};
    const width = VIEWPORTS[vp].viewport.width;
    const FIT = `(width) => { const vis = (el) => !el.closest('[hidden]') && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
      const root = document.querySelector('#story-island');
      const controls = [...root.querySelectorAll('button, a[href], select, input, audio, video')].filter(vis).map((el) => { const r = el.getBoundingClientRect();
        return { el: el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.split(' ')[0] : ''), text: (el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 30),
          left: Math.round(r.left), right: Math.round(r.right), width: Math.round(r.width), height: Math.round(r.height), media: el.matches('audio,video') }; });
      return { scrollWidth: document.documentElement.scrollWidth, controls, outside: controls.filter((c) => c.left < 0 || c.right > width),
               small: controls.filter((c) => !c.media && (c.height < 44 || c.width < 44)) }; }`;
    await page.goto(play(F.edition_id));
    await until(page, () => document.querySelector('.play-mode button[aria-pressed=true]'), null, { label: 'switch' });
    await page.locator('#story-island .video-room button', { hasText: /^Watch$/ }).click();
    await until(page, () => document.querySelector('video')?.readyState >= 1, null, { label: 'film loaded' });
    out.film = await page.evaluate(`(${FIT})(${width})`);
    await page.getByRole('button', { name: 'Audio only' }).click();
    await until(page, () => document.querySelector('#persistent-media audio'), null, { label: 'audio mode' });
    await page.waitForTimeout(400);
    out.audio = await page.evaluate(`(${FIT})(${width})`);
    await page.getByRole('button', { name: 'Film' }).click();
    await waitPrefsSaved(page, 'film');
    const bn = async (url) => { await page.goto(url); return page.evaluate(() => { const h = document.querySelector('h1[lang=bn]'); const r = h.getBoundingClientRect(); const cs = getComputedStyle(h);
      return { text: h.textContent, scroll: h.scrollWidth, client: h.clientWidth, right: Math.round(r.right), height: Math.round(r.height), lines: Math.round(r.height / parseFloat(cs.lineHeight || '1')) || null,
               overflow_wrap: cs.overflowWrap, page_overflow: document.documentElement.scrollWidth - innerWidth }; }); };
    out.bengali_title = { title_page: await bn(title(B.edition_id)), play_page: await bn(play(B.edition_id)) };
    for (const [mode, fit] of [['film', out.film], ['audio', out.audio]]) {
      assert(fit.scrollWidth <= width && !fit.outside.length, `${mode}: switch and controls fit at ${width} px`, fit.outside);
      if (vp === 'phone') assert(!fit.small.length, `${mode}: tap targets are at least 44 px`, fit.small);
    }
    for (const [where, h] of Object.entries(out.bengali_title)) assert(h.scroll <= h.client + 1 && h.right <= width && h.page_overflow <= 0, `Bengali title not clipped on the ${where}`, h);
    return out;
  });

  await ctx.close();
}

// 13 ------------------------------------------------------------------- console, media, service worker, sitemap
async function finalChecks(vp) {
  await check(13, vp, async () => {
    const log = logs[vp];
    const out = { console_errors: log.errors, expected_br_document_404: log.expectedErrors.length };
    const types = { 'local-assets': /^(audio\/mpeg|video\/mp4)/, 'audio-previews': /^audio\/mpeg/, 'video-captions': /^text\/vtt/ };
    out.media = log.media.reduce((acc, m) => { const kind = m.path.split('/')[4]; const key = `${kind} ${m.status} ${m.content_type.split(';')[0]}`; acc[key] = (acc[key] || 0) + 1; return acc; }, {});
    const bad = log.media.filter((m) => ![200, 206].includes(m.status) || !types[m.path.split('/')[4]].test(m.content_type));
    // Fetched as resources (not opened as documents: Chromium's XML viewer styles inline and the CSP rightly refuses it).
    const ctx = await context(vp);
    const sw = await (await ctx.request.get(`${BASE}/maison-sw.js`)).text();
    const sitemap = await (await ctx.request.get(`${BASE}/sitemap.xml`)).text();
    await ctx.close();
    out.service_worker = { bytes: sw.length, has_play: sw.includes('/play/') };
    out.sitemap = { bytes: sitemap.length, has_play: sitemap.includes('/play/') };
    out.bad_media = bad;
    out.expected_br = log.expectedErrors;
    assert(!log.errors.length, 'no console or page errors', log.errors.slice(0, 10));
    assert(log.media.length && !bad.length, 'media responses are 200/206 with the right content type', bad.slice(0, 10));
    assert(log.media.some((m) => m.path.includes('audio-previews')) && log.media.some((m) => m.path.includes('video-captions')) && log.media.some((m) => /video\/mp4/.test(m.content_type)) && log.media.some((m) => /audio\/mpeg/.test(m.content_type) && m.path.includes('local-assets')),
      'audio, sample, film and captions responses were all observed', out.media);
    assert(!out.service_worker.has_play && !out.sitemap.has_play, 'no /play/ in the service worker cache or the sitemap', out);
    assert(log.expectedErrors.every((e) => /status of 404/.test(e.text)), 'the only BR console messages are the asserted document 404s', log.expectedErrors);
    return out;
  });
}

browser = await launch();
const started = new Date();
for (const vp of Object.keys(VIEWPORTS)) {
  await run(vp);
  await finalChecks(vp);
}
await browser.close();

const failures = Object.entries(checks).flatMap(([id, c]) => Object.entries(c.viewports).filter(([, r]) => r.status !== 'pass').map(([vp, r]) => ({ id: Number(id), viewport: vp, failure: r.failure })));
const evidence = {
  schema: 'earnalism.publication-browser-acceptance.v1',
  recorded_on: started.toISOString().slice(0, 10),
  scope: 'Play story (Film | Audio only) browser acceptance, plan Task 11, on a local replica database seeded by e2e/local/seed_play_story.py',
  status: failures.length || blocked.length || ONLY.length ? 'fail' : 'pass',
  partial_run: ONLY.length ? ONLY : undefined,
  code: process.env.PLAY_STORY_CODE || null,
  method: {
    runner: 'node e2e/local/play-story.spec.mjs (Playwright Chromium, headless, deviceScaleFactor 2; screenshots saved as 256-colour palette PNGs)',
    servers: { main: BASE + ' (MAISON_ENV=local, MAISON_AUDIO, MAISON_VIDEO=true, MAISON_VIDEO_PROVIDER=r2, MAISON_FREE_ACCESS=false; local private storage)',
               deferred_region: BR_BASE + ' (same database; e2e/local/br_settings.py sets the trusted request.territory to BR)' },
    fixtures: { bicharak: { edition_id: B.edition_id, title: B.title, modes: 'Audio only, public sample', audio: 'owner-cleared narration bundle and sample from production/audiovisual/bicharak/maison (sha256 af296d06…, 979938aa…)' },
                film: { edition_id: F.edition_id, title: F.title, modes: 'Both', film: 'synthetic ffmpeg testsrc film with WebVTT captions on the live fixture revision', audio: '48 and 96 kbps synthetic renditions' },
                pass: { edition_id: P.edition_id, title: P.title, modes: 'Audio only, audio: paid' } },
    media_playback: 'Playback starts after a trusted click in the page (sticky activation) with HTMLMediaElement.play(); the native controls are not addressable.',
    network: 'every request outside 127.0.0.1 is aborted and recorded',
  },
  viewports: Object.fromEntries(Object.entries(VIEWPORTS).map(([k, v]) => [k, `${v.viewport.width}x${v.viewport.height}${v.isMobile ? ' isMobile hasTouch' : ''}`])),
  checks,
  failures,
  blocked_requests: blocked,
  screenshots: shots,
  not_certified: [
    'Real iOS Safari and Android Chrome: screen lock/backgrounding, the primed <audio> play() while hidden, page suspension and lock-screen Media Session controls (check 6 ran in desktop Chromium only).',
    'Real devices, R2/CDN delivery, Cloudflare edge country, merchant/Pass payment and production release: local fixtures only (AGENTS.md).',
    'Check 10 uses a local stand-in for the edge country (e2e/local/br_settings.py), not the Cloudflare request transform.',
  ],
};
fs.mkdirSync(path.dirname(EVIDENCE), { recursive: true });
fs.writeFileSync(EVIDENCE, JSON.stringify(evidence, null, 1) + '\n');
console.log(`\n${evidence.status.toUpperCase()}: ${failures.length} failing check-viewports; blocked ${blocked.length}; evidence ${path.relative(ROOT, EVIDENCE)}`);
process.exit(evidence.status === 'pass' ? 0 : 1);
