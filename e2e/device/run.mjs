#!/usr/bin/env node
// Drives the Thread and Tongues design on a real iPhone (safaridriver) or Android phone (adb and Chrome's debugging
// port) and writes private evidence outside the repository. `--platform emulation` only tests this script. See README.md.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createInterface } from 'node:readline/promises';
import { parseArgs } from 'node:util';
import { ANDROID_PROPS, classify, keyboardOutcome, evidenceDirAllowed, forwardToPhone, sanitiseUrl, servedRevision } from './lib.mjs';

const REPO = path.resolve(import.meta.dirname, '../..');
const { values: options } = parseArgs({ options: {
  platform: { type: 'string' }, base: { type: 'string' }, out: { type: 'string' }, revision: { type: 'string' }, seed: { type: 'string' },
  webdriver: { type: 'string', default: 'http://127.0.0.1:4444' }, serial: { type: 'string' },
} });
if (!['ios', 'android', 'emulation'].includes(options.platform) || !options.base) {
  console.error('usage: node e2e/device/run.mjs --platform ios|android|emulation --base URL [--seed seed.json] [--out dir] [--revision sha] [--serial id]');
  process.exit(2);
}
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const hostAdb = (...args) => execFileSync('adb', args, { encoding: 'utf8', maxBuffer: 1 << 26 }).trim();

// ---- The three drivers ---------------------------------------------------------------------------------------------
async function playwright(android) {
  const { chromium } = await import('@playwright/test');
  // The forward is opened here, to one named phone: an address given from outside would prove nothing about it.
  const phone = android ? forwardToPhone(hostAdb, options.serial) : null;
  const adb = (...args) => hostAdb('-s', phone.serial, ...args);
  const cdp = phone && `http://127.0.0.1:${phone.port}`;
  const browser = android ? await chromium.connectOverCDP(cdp) : await chromium.launch();
  const context = android ? browser.contexts()[0] : await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
  const page = android ? context.pages()[0] ?? await context.newPage() : await context.newPage();
  const driver = {
    goto: (url) => page.goto(url), run: (fn, arg) => page.evaluate(fn, arg),
    tap: (selector) => page.locator(selector).tap(), type: (selector, text) => page.locator(selector).pressSequentially(text),
    close: () => browser.close(),
    async facts() { return { platform: 'emulation', browser: `Chromium ${browser.version()}`, os: `${os.type()} (emulating a phone)` }; },
    shot: (file) => page.screenshot({ path: file }),
    async dismissKeyboard() { await page.evaluate(() => document.activeElement?.blur()); },
    async rotate(landscape) { await page.setViewportSize(landscape ? { width: 844, height: 390 } : { width: 390, height: 844 }); return true; },
  };
  if (!android) return driver;
  const before = ['accelerometer_rotation', 'user_rotation'].map((name) => [name, adb('shell', 'settings', 'get', 'system', name)]);
  const prop = (name) => adb('shell', 'getprop', name);
  return Object.assign(driver, {
    async facts() {
      const version = await (await fetch(`${cdp}/json/version`)).json();
      const props = Object.fromEntries(ANDROID_PROPS.map((name) => [name, prop(name)]));
      return { platform: 'android', browser: `Chrome ${browser.version()}`, os: `Android ${prop('ro.build.version.release')}`, device: props['ro.product.model'],
        serial: phone.serial, props, androidPackage: version['Android-Package'], userAgent: await page.evaluate(() => navigator.userAgent) };
    },
    // The whole screen, so that the keyboard and the system bars are in the picture.
    async shot(file) { fs.writeFileSync(file, execFileSync('adb', ['-s', phone.serial, 'exec-out', 'screencap', '-p'], { maxBuffer: 1 << 26 })); },
    async dismissKeyboard() {
      // Back closes an open keyboard; without one it would leave the page.
      if (/mInputShown=true/.test(adb('shell', 'dumpsys', 'input_method'))) adb('shell', 'input', 'keyevent', '4');
    },
    async rotate(landscape) {
      adb('shell', 'settings', 'put', 'system', 'accelerometer_rotation', '0');
      adb('shell', 'settings', 'put', 'system', 'user_rotation', landscape ? '1' : '0');
      await sleep(1500);
      return true;
    },
    async close() {
      for (const [name, value] of before) if (/^\d$/.test(value)) adb('shell', 'settings', 'put', 'system', name, value);
      await browser.close(); // disconnects; Chrome stays open
      adb('forward', '--remove', `tcp:${phone.port}`);
    },
  });
}

async function safari() {
  const call = async (method, url, body) => {
    const response = await fetch(options.webdriver + url, { method, headers: { 'content-type': 'application/json' }, body: body && JSON.stringify(body) });
    const { value } = await response.json();
    if (!response.ok) throw new Error(`WebDriver ${value?.error}: ${value?.message}`);
    return value;
  };
  const { sessionId, capabilities } = await call('POST', '/session', { capabilities: { alwaysMatch: { browserName: 'safari', platformName: 'iOS', 'safari:useSimulator': false } } });
  const at = `/session/${sessionId}`;
  const run = (fn, arg) => call('POST', `${at}/execute/sync`, { script: `return (${fn}).apply(null, arguments)`, args: [arg ?? null] });
  const element = async (selector) => `${at}/element/${Object.values(await call('POST', `${at}/element`, { using: 'css selector', value: selector }))[0]}`;
  return {
    run, goto: (url) => call('POST', `${at}/url`, { url }),
    tap: async (selector) => call('POST', `${await element(selector)}/click`, {}),
    type: async (selector, text) => call('POST', `${await element(selector)}/value`, { text }),
    shot: async (file) => fs.writeFileSync(file, await call('GET', `${at}/screenshot`), 'base64'), // the web view only
    dismissKeyboard: () => run(() => document.activeElement?.blur()),
    async rotate(landscape) {
      // Safari's driver cannot turn the phone: a person does, and the page says whether it happened.
      if (!process.stdin.isTTY) return false;
      const ask = createInterface({ input: process.stdin, output: process.stdout });
      await ask.question(`Turn the iPhone to ${landscape ? 'landscape' : 'portrait'}, then press Enter. `);
      ask.close();
      return await run(() => innerWidth > innerHeight) === landscape;
    },
    facts: async () => ({ platform: 'ios', userAgent: await run(() => navigator.userAgent), browser: `Safari ${capabilities.browserVersion}`, os: `iOS ${capabilities['safari:platformVersion'] ?? '?'}`,
      device: capabilities['safari:deviceType'], simulator: capabilities['safari:useSimulator'] }),
    close: () => call('DELETE', at),
  };
}

// ---- What is checked -----------------------------------------------------------------------------------------------
const seed = options.seed ? JSON.parse(fs.readFileSync(options.seed, 'utf8')) : null;
const account = { email: process.env.DEVICE_EMAIL ?? seed?.people.member, password: process.env.DEVICE_PASSWORD ?? seed?.password };
const address = (route) => seed?.addresses[route]?.[1];
const BENGALI = '/en/titles/20000000-0000-4000-8000-000000000002/';
const revision = servedRevision(options.revision);
const out = path.resolve(options.out ?? path.join(os.homedir(), 'earnalism-device-evidence', new Date().toISOString().replace(/\W/g, '-')));
if (!evidenceDirAllowed(out, REPO)) { console.error('the evidence folder has to be outside the repository'); process.exit(2); }
fs.mkdirSync(out, { recursive: true, mode: 0o700 });

const driver = options.platform === 'ios' ? await safari() : await playwright(options.platform === 'android');
const facts = await driver.facts();
const report = { kind: classify(facts), device: facts.device ?? null, os: facts.os, browser: facts.browser, revision,
  base: sanitiseUrl(options.base), started: new Date().toISOString(), checks: [] };
const note = (name, outcome, detail, geometry) => { report.checks.push({ name, outcome, detail, geometry }); console.log(`${outcome.padEnd(10)} ${name}${detail ? `: ${detail}` : ''}`); };
const shot = (name) => driver.shot(path.join(out, `${name.replaceAll(' ', '-')}.png`));
const open = async (route) => { await driver.goto(new URL(route, options.base).href); await sleep(1500); };
/** Marks the first visible match, so that both drivers tap the same element. False where there is none. */
const mark = (selector) => driver.run((s) => {
  document.querySelector('[data-device-target]')?.removeAttribute('data-device-target');
  const found = [...document.querySelectorAll(s)].find((element) => element.getClientRects().length);
  found?.setAttribute('data-device-target', '');
  found?.scrollIntoView({ block: 'nearest' });
  return Boolean(found);
}, selector);
const tap = () => driver.tap('[data-device-target]');

const geometry = () => driver.run(() => {
  const probe = document.body.appendChild(document.createElement('div'));
  probe.style.cssText = 'position:fixed;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)';
  const { paddingTop, paddingRight, paddingBottom, paddingLeft } = getComputedStyle(probe);
  probe.remove();
  const box = (selector) => { const element = document.querySelector(selector); if (!element?.getClientRects().length) return null;
    const r = element.getBoundingClientRect(); return { top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right) }; };
  const view = window.visualViewport;
  return { width: innerWidth, height: innerHeight, visual: { width: view.width, height: view.height, offsetTop: view.offsetTop },
    safeArea: { top: paddingTop, right: paddingRight, bottom: paddingBottom, left: paddingLeft },
    viewportMeta: document.querySelector('meta[name=viewport]')?.content, standalone: matchMedia('(display-mode: standalone)').matches,
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    header: box('.tt-strip'), tabs: box('.tt-tabs'), mini: box('#persistent-media .player-mini') };
});

/** Layout, sticky header and bottom tabs after a scroll, and the size of what is touched. */
async function layout(name) {
  await driver.run(() => scrollTo(0, 600));
  await sleep(500);
  const g = await geometry(), scrolled = await driver.run(() => scrollY);
  await shot(name);
  note(`${name}: no sideways scroll`, g.overflow <= 0 ? 'pass' : 'fail', `${g.width}x${g.height}`, g);
  if (g.header && scrolled > 100) note(`${name}: header stays at the top`, Math.abs(g.header.top) <= 1 ? 'pass' : 'fail');
  if (g.tabs) note(`${name}: tabs stay at the bottom`, Math.abs(g.tabs.bottom - g.height) <= 1 ? 'pass' : 'fail');
  const small = await driver.run(() => [...document.querySelectorAll('.tt-strip a,.tt-head a,.tt-head button,.tt-tabs a,.tt-foot li a,#tt-follow a,.pl-audio button')]
    .filter((element) => element.getClientRects().length).map((element) => [element, element.getBoundingClientRect()]).filter(([, r]) => Math.min(r.width, r.height) < 44)
    .map(([element, r]) => `${element.tagName}.${element.className} ${Math.round(r.width)}x${Math.round(r.height)}`));
  note(`${name}: touch targets of the shell and player are 44px`, small.length ? 'fail' : 'pass', small.slice(0, 6).join(', '));
  await driver.run(() => scrollTo(0, 0));
}

async function keyboard(name, selector, text) {
  if (!await mark(selector)) return note(`${name}: keyboard`, 'unverified', 'no such field on the page');
  const before = (await geometry()).visual;
  await tap();
  await sleep(1500);
  await driver.type('[data-device-target]', text);
  const after = (await geometry()).visual;
  const field = await driver.run(() => { const element = document.querySelector('[data-device-target]'), r = element.getBoundingClientRect();
    return { top: r.top, bottom: r.bottom, uncovered: document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) === element, focused: document.activeElement === element }; });
  await shot(`${name}-keyboard`);
  const result = keyboardOutcome(before, after, field, field.uncovered);
  note(`${name}: focused field stays visible above the keyboard`, field.focused ? result.outcome : 'fail', result.note, { before, after, field });
  await driver.dismissKeyboard();
  await sleep(1000);
  const restored = (await geometry()).visual.height;
  if (result.outcome !== 'unverified') note(`${name}: page returns when the keyboard closes`, Math.abs(restored - before.height) < 100 ? 'pass' : 'fail', `${before.height} then ${restored}`);
}

const advancing = async () => {
  const at = () => driver.run(() => [...document.querySelectorAll('audio')].find((audio) => !audio.paused)?.currentTime ?? null);
  const before = await at();
  await sleep(1500);
  const after = await at();
  return before !== null && after > before;
};

async function media() {
  if (!address('reader') || !address('play')) return note('reader and audiobook', 'unverified', 'no --seed file, so no reader or player address');
  await open(address('reader'));
  // Phones are offered the scrolling reader only; the pager is there where the book view is.
  if (await mark('#rd-next')) {
    const page = () => driver.run(() => document.querySelector('#rd-status')?.textContent);
    const before = await page();
    await tap();
    await sleep(1200);
    note('reader: next page', await page() === before ? 'fail' : 'pass', `${before} then ${await page()}`);
  } else note('reader: swiping through the text', 'manual', 'no page buttons at this width');
  if (await mark('.reader-settings-trigger')) {
    await tap();
    await sleep(800);
    await shot('reader-comfort');
    note('reader: reading comfort opens', 'manual', 'see reader-comfort.png');
  }
  await shot('reader');
  await open(address('play'));
  if (!await mark('.pl-play')) return note('audiobook', 'unverified', 'no player: is the account signed in?');
  await tap();
  note('audiobook: plays on a tap', await advancing() ? 'pass' : 'fail');
  const time = () => driver.run(() => document.querySelector('audio')?.currentTime ?? 0);
  // A saved place near the end would leave nothing to skip, so this starts from the beginning.
  await driver.run(() => { document.querySelector('audio').currentTime = 0; });
  await sleep(500);
  const before = await time();
  if (await mark('.pl-audio .pl-rnd:last-of-type')) { await tap(); await sleep(500); note('audiobook: forward 30 seconds', await time() - before > 20 ? 'pass' : 'fail'); }
  await layout('player');
  if (await mark('a[href="/en/explore/"]')) {
    await tap();
    await sleep(2500);
    const g = await geometry();
    await shot('mini-player');
    note('mini player: audio goes on to the next page', await advancing() ? 'pass' : 'fail');
    note('mini player: sits above the bottom tabs', !g.mini ? 'fail' : !g.tabs || g.mini.bottom <= g.tabs.top + 1 ? 'pass' : 'fail', undefined, { mini: g.mini, tabs: g.tabs });
  }
  if (await mark('.tt-menu-btn')) {
    await tap();
    await sleep(800);
    await shot('menu-while-playing');
    const shown = await driver.run(() => document.querySelector('.tt-menu-btn').getAttribute('aria-expanded') === 'true');
    note('menu: opens while audio plays, which goes on', shown && await advancing() ? 'pass' : 'fail');
  } else note('menu: opens while audio plays', 'unverified', 'no menu button at this width');
  await driver.run(() => document.querySelectorAll('audio').forEach((audio) => audio.pause()));
}

try {
  await open('/en/');
  if (!await driver.run(() => document.body.dataset.tt === 'shell')) throw new Error('the site at --base does not serve the Thread and Tongues design');
  await open('/en/sign-in/');
  await keyboard('sign-in email', 'form[data-auth-form] input[name=email]', account.email ?? 'device-test@example.test');
  await keyboard('sign-in password', 'form[data-auth-form] input[name=password]', account.password ?? 'not-a-real-password');
  let signedIn = false;
  if (account.email && account.password && await mark('form[data-auth-form] input[name=password_purpose_consent]')) {
    await tap();
    await mark('form[data-auth-form] button[type=submit]');
    await tap();
    await sleep(3000);
    signedIn = await driver.run(() => document.body.dataset.member === 'true');
  }
  note('sign-in with the test account', signedIn ? 'pass' : account.email ? 'fail' : 'unverified', account.email ? '' : 'no test account given');
  for (const landscape of [false, true]) {
    const way = landscape ? 'landscape' : 'portrait';
    await open('/en/');
    const turned = await driver.rotate(landscape);
    if (!turned || await driver.run(() => innerWidth > innerHeight) !== landscape) { note(`${way}: layout`, 'manual', 'the phone could not be turned by the script'); continue; }
    for (const [name, route] of [['home', '/en/'], ['library', '/en/explore/'], ['bengali-title', address('title') ? BENGALI : null]]) {
      if (!route) { note(`${way} ${name}`, 'unverified', 'no --seed file'); continue; }
      await open(route);
      await layout(`${way}-${name}`);
    }
  }
  await driver.rotate(false);
  await open('/en/explore/');
  await keyboard('search', '#lib-q', 'গল্প story');
  if (signedIn) { await open('/en/settings/'); await keyboard('account', '#account-island input:not([type=checkbox]):not([type=radio]),#support-island textarea', 'Test'); }
  else note('account: keyboard', 'unverified', 'needs a signed-in test account');
  await open(seed ? BENGALI : '/en/');
  const type = await driver.run(async () => { await document.fonts.ready; const element = document.querySelector('[lang=bn]');
    return { bengali: element && getComputedStyle(element).fontFamily, loaded: [...document.fonts].filter((face) => face.status === 'loaded').map((face) => face.family) }; });
  note('type: Bengali and English web fonts load', type.loaded.some((family) => /Bengali/.test(family)) && type.loaded.some((family) => /Cormorant|DM Sans|Source Serif/.test(family)) ? 'pass' : 'fail', undefined, type);
  await media();
} catch (error) {
  note('run', 'fail', `stopped: ${error.message.split('\n')[0].replace(/https?:\/\/\S+/g, '(address)')}`);
} finally {
  note('Bengali conjuncts and line breaking look right in the screenshots', 'manual');
  note('safe areas: nothing sits under a notch or home bar in the screenshots', 'manual', 'env() insets read 0 without viewport-fit=cover');
  note('installed app: add to home screen, open it, check the icon, bars and safe areas', 'manual');
  note('audio goes on with the screen locked and after an interruption', 'manual');
  fs.writeFileSync(path.join(out, 'report.json'), JSON.stringify(report, null, 2), { mode: 0o600 });
  await driver.close();
}
console.log(`\n${report.kind === 'physical-device' ? 'Physical device run' : `NOT DEVICE EVIDENCE (${report.kind})`}: ${out}`);
process.exitCode = report.checks.some((check) => check.outcome === 'fail') ? 1 : 0;
