// Whole-site browser pass of the Thread and Tongues design. Run it with e2e/local/run-tt-pages.sh, which makes and serves
// two throwaway local copies of the site: one with ordinary titles, one where every title is 120 characters without a break.
// Playwright Chromium, loopback only, no trace. Screenshots go to the run's own folder, outside the repository.
import fs from 'node:fs';
import path from 'node:path';
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const WORK = process.env.TT_PAGES_WORK;
const site = (name, port) => ({ base: `http://127.0.0.1:${port}`, ...JSON.parse(fs.readFileSync(path.join(WORK, `${name}.json`), 'utf8')) });
const SITE = site('maison_tt_pages', 8793), LONG = site('maison_tt_pages_long', 8794);
const SHOTS = path.join(WORK, 'screenshots');
const AXE_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const STATUS = { clips: 410, practice: 410, gifts: 410, 'guardian-guidance': 404, 'system-state': 404 };
// These pages also show a member something a guest does not get.
const BOTH = ['home', 'title', 'reader', 'pass', 'learn', 'track', 'lesson', 'question', 'series-detail', 'contact'];
const EN = '20000000-0000-4000-8000-000000000001', BN = '20000000-0000-4000-8000-000000000002';

const pages = Object.entries(SITE.addresses).flatMap(([route, [role]]) => (BOTH.includes(route) ? [role, 'member'] : [role]).map((who) => ({ route, role: who })));
const BENGALI = { 'title-bengali': `/en/titles/${BN}/`, 'reader-bengali': `/en/read/${BN}/`, 'play-bengali': `/en/play/${BN}/`, 'lesson-bengali': '/en/lessons/81000000-0000-4000-8000-000000000002/' };
for (const route of Object.keys(BENGALI)) for (const role of ['title-bengali', 'reader-bengali'].includes(route) ? ['guest', 'member'] : ['member']) pages.push({ route, role });
const address = (on, route) => BENGALI[route] ?? on.addresses[route][1];
// Where an address sends its reader on.
const LANDS = { 'reader-start': /^\/en\/read\/[-0-9a-f]+\/(?:[-0-9a-f]+\/)?$/, 'reader-bengali': /^\/en\/read\/[-0-9a-f]+\/(?:[-0-9a-f]+\/)?$/ };
// A guest is asked to sign in first, and comes back to the page afterwards.
const MEMBERS_ONLY = ['track', 'lesson', 'question'];
/** Opens a page of the list: it answers as it should, and at its own address. */
async function visit(page, on, route, role) {
  const asked = new URL(on.base + address(on, route)), response = await page.goto(asked.href), landed = new URL(page.url());
  expect(response.status()).toBe(STATUS[route] ?? 200);
  if (LANDS[route]) expect(landed.pathname).toMatch(LANDS[route]);
  else if (role === 'guest' && MEMBERS_ONLY.includes(route)) {
    expect(landed.pathname, `${route} as ${role}`).toBe('/en/sign-in/');
    expect(landed.searchParams.get('return_to')).toBe(asked.pathname);
  } else expect(landed.pathname, `${route} as ${role}`).toBe(asked.pathname);
}

/** A signed-in session per site and role, made once through the real form. Kept on disk: a failed test starts a new worker,
 *  and signing in again for each would meet the site's own limit on sign-ins. */
async function session(browser, on, role) {
  if (role === 'guest') return undefined;
  const kept = path.join(WORK, `session-${new URL(on.base).port}-${role}.json`);
  if (!fs.existsSync(kept)) {
    const context = await browser.newContext(), page = await context.newPage();
    await page.goto(`${on.base}/en/sign-in/`);
    await page.fill('form[data-auth-form] input[name=email]', on.people[role]);
    await page.fill('form[data-auth-form] input[name=password]', on.password);
    await page.check('form[data-auth-form] input[name=password_purpose_consent]');
    await Promise.all([page.waitForURL((url) => !url.pathname.includes('sign-in')), page.click('form[data-auth-form] button[type=submit]')]);
    await context.storageState({ path: kept });
    await context.close();
  }
  return kept;
}

/** A page of the site that keeps a record of everything that went wrong on it. */
async function open(browser, { on = SITE, role = 'guest', width, workers = 'block', refused = false }) {
  const context = await browser.newContext({ viewport: { width, height: width < 900 ? 844 : 900 }, reducedMotion: 'reduce', serviceWorkers: workers, hasTouch: width < 900, isMobile: width < 900,
    storageState: await session(browser, on, role) });
  const page = await context.newPage(), faults = [];
  await context.exposeBinding('policyFault', (_, text) => faults.push(`policy: ${text}`));
  await context.addInitScript(() => addEventListener('securitypolicyviolation', (event) => window.policyFault(`${event.violatedDirective} ${event.blockedURI}`)));
  page.on('console', (message) => {
    // The browser reports the status of a page that is meant to answer with one as an error. Nothing else is let by.
    if (message.type() === 'error' && !(refused && message.location().url === page.url() && message.text().startsWith('Failed to load resource'))) faults.push(`console: ${message.text()} ${message.location().url}`);
  });
  page.on('pageerror', (error) => faults.push(`script: ${error}`));
  page.on('request', (request) => { if (!/^(data|blob):/.test(request.url()) && new URL(request.url()).hostname !== '127.0.0.1') faults.push(`outside: ${request.url()}`); });
  return { context, page, faults };
}

const settle = async (page) => {
  await page.waitForLoadState('networkidle');
  await page.evaluate(() => document.fonts.ready);
};
const overflow = (page) => page.evaluate(() => {
  const root = document.documentElement, wide = root.scrollWidth - root.clientWidth;
  if (wide <= 0) return [];
  return [`${wide}px too wide`, ...[...document.querySelectorAll('main *,header *,footer *')].filter((element) => element.getBoundingClientRect().right > root.clientWidth + 1)
    .slice(0, 6).map((element) => `${element.tagName}.${element.getAttribute('class')} ${Math.round(element.getBoundingClientRect().right)}`)];
});
const unmarkedBengali = (page) => page.evaluate(() => {
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), found = [];
  while (walker.nextNode()) {
    const { data, parentElement } = walker.currentNode;
    if (/[\u0980-\u09ff]/.test(data) && !parentElement.closest('script,style') && parentElement.closest('[lang]')?.getAttribute('lang') !== 'bn') found.push(`${parentElement.tagName}.${parentElement.getAttribute('class')}: ${data.trim().slice(0, 60)}`);
  }
  return found;
});
/** Elements that show a whole 120-character title but do not let it break anywhere. */
const unbroken = (page) => page.evaluate(() => [...document.querySelectorAll('main *')].filter((element) => !element.closest('script,svg,select')
  && [...element.childNodes].some((node) => node.nodeType === 3 && /\S{100}/.test(node.data)) && getComputedStyle(element).overflowWrap !== 'anywhere')
  .map((element) => `${element.tagName}.${element.className}`));
/** Cards and columns (flex and grid items) around such a title that may not become narrower than what they hold. */
const stiff = (page) => page.evaluate(() => {
  const found = new Set();
  for (const holder of document.querySelectorAll('main *')) {
    if (holder.closest('script,svg,select') || ![...holder.childNodes].some((node) => node.nodeType === 3 && /\S{100}/.test(node.data))) continue;
    for (let element = holder; element.tagName !== 'MAIN'; element = element.parentElement)
      if (/flex|grid/.test(getComputedStyle(element.parentElement).display) && getComputedStyle(element).minWidth === 'auto') found.add(`${element.tagName}.${element.className} in ${element.parentElement.className}`);
  }
  return [...found];
});
const violations = async (page) => (await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze()).violations
  .flatMap((rule) => rule.nodes.map((node) => `${rule.id} (${rule.impact}): ${node.target.join(' ')} — ${(node.any[0] ?? node.all[0] ?? node.none[0])?.message ?? ''}`));

fs.mkdirSync(SHOTS, { recursive: true });

for (const { route, role } of pages)
  for (const width of [1440, 390])
    test(`${route} as ${role} at ${width}`, async ({ browser }) => {
      const { context, page, faults } = await open(browser, { role, width, refused: route in STATUS });
      await visit(page, SITE, route, role);
      await settle(page);
      await page.screenshot({ path: path.join(SHOTS, `${route}-${role}-${width}.png`), fullPage: true });
      expect.soft(await overflow(page), 'sideways scroll').toEqual([]);
      expect.soft(await page.locator('h1').count(), 'one h1').toBe(1);
      expect.soft(await unmarkedBengali(page), 'Bengali outside lang="bn"').toEqual([]);
      expect.soft(await violations(page), 'accessibility').toEqual([]);
      expect.soft(faults).toEqual([]);
      await context.close();
    });

for (const width of [1440, 390])
  test(`the page for closed regions at ${width}`, async ({ browser }) => {
    const { context, page, faults } = await open(browser, { width, refused: true });
    const policy = (await page.request.get(`${SITE.base}/en/privacy/`)).headers()['content-security-policy'];
    await context.route('**/en/closed-region/', (route) => route.fulfill({ status: 403, contentType: 'text/html', headers: { 'content-security-policy': policy }, body: SITE.region }));
    expect((await page.goto(`${SITE.base}/en/closed-region/`)).status()).toBe(403);
    await settle(page);
    await page.screenshot({ path: path.join(SHOTS, `closed-region-guest-${width}.png`), fullPage: true });
    expect.soft(await overflow(page)).toEqual([]);
    expect.soft(await violations(page)).toEqual([]);
    expect.soft(faults).toEqual([]);
    await context.close();
  });

for (const [name, on] of [['ordinary', SITE], ['120-character', LONG]])
  for (const { route, role } of pages)
    test(`${route} as ${role} with ${name} titles fits 320`, async ({ browser }) => {
      const { context, page } = await open(browser, { on, role, width: 320 });
      await visit(page, on, route, role);
      await settle(page);
      if (on === LONG) {
        await page.screenshot({ path: path.join(SHOTS, `long-${route}-${role}-320.png`), fullPage: true });
        expect.soft(await unbroken(page), 'titles that may not break anywhere').toEqual([]);
        expect.soft(await stiff(page), 'cards that may not narrow').toEqual([]);
      }
      expect(await overflow(page)).toEqual([]);
      await context.close();
    });

// ---- Audio that goes on from page to page ------------------------------------------------------------------------
const PROPERTIES = ['display', 'position', 'color', 'backgroundColor', 'backgroundImage', 'fontFamily', 'fontSize', 'fontWeight', 'lineHeight', 'letterSpacing', 'textAlign',
  'borderTopWidth', 'borderTopColor', 'borderRadius', 'paddingTop', 'paddingLeft', 'marginTop', 'marginBottom', 'gap', 'boxShadow', 'gridTemplateColumns'];
/** The look of everything on the page but the player (and `except`), and the style sheets in the head in their order. */
const look = (page, except = '') => page.evaluate(([properties, except]) => ({
  elements: [...document.querySelectorAll('body>header,body>header *,main,main *,footer *')].filter((element) => !element.closest(`svg,script,#persistent-media${except}`))
    .map((element) => { const style = getComputedStyle(element); return `${element.tagName}.${element.className} ${properties.map((name) => `${name}=${style[name]}`).join(' ')}`; }),
  sheets: [...document.head.querySelectorAll('link[rel=stylesheet]')].filter((link) => !link.classList.contains('pl-css')).map((link) => `${new URL(link.href).pathname}${link.sheet && link.media !== 'not all' ? '' : ' not applied'}`),
}), [PROPERTIES, except]);
const playing = async (page) => {
  const at = () => page.evaluate(() => [...document.querySelectorAll('audio')].filter((audio) => !audio.paused).map((audio) => audio.currentTime));
  const [before] = await at();
  await page.waitForTimeout(400);
  const [after] = await at();
  return before !== undefined && after > before;
};
/** The Listening page of a member with its narration playing, and a mark that only a whole page load removes. */
async function listen(browser, width) {
  const opened = await open(browser, { role: 'member', width });
  await opened.page.goto(SITE.base + SITE.addresses.play[1]);
  await opened.page.click('.pl-play');
  await expect.poll(() => playing(opened.page)).toBe(true);
  await opened.page.evaluate(() => { window.sameDocument = true; });
  return opened;
}
const sameDocument = (page) => page.evaluate(() => window.sameDocument === true);
async function follow(page, selector, pathname) {
  await page.locator(selector).filter({ visible: true }).first().click();
  await page.waitForURL((url) => url.pathname === pathname);
  await page.locator('main').waitFor();
  await page.mouse.move(0, 0);
  await settle(page);
}

for (const width of [1440, 390])
  test(`narration plays on from the player to the library, a book and home at ${width}`, async ({ browser }) => {
    const { context, page, faults } = await listen(browser, width);
    for (const [selector, pathname, sheet] of [
      ['a[href="/en/explore/"]', '/en/explore/', 'library.css'], [`main a[href="/en/titles/${EN}/"]`, `/en/titles/${EN}/`, 'book.css'], ['a[href="/en/"]', '/en/', 'home.css']]) {
      await follow(page, selector, pathname);
      expect(await sameDocument(page), pathname).toBe(true);
      expect(await playing(page), `${pathname} still playing`).toBe(true);
      const arrived = await look(page);
      const fresh = await open(browser, { role: 'member', width });
      await fresh.page.goto(SITE.base + pathname);
      await settle(fresh.page);
      const whole = await look(fresh.page);
      await fresh.context.close();
      expect(arrived.sheets.filter((name) => name.endsWith(`/tt/${sheet}`))).toHaveLength(1);
      expect(arrived.sheets).toEqual(whole.sheets);
      expect(arrived.elements).toEqual(whole.elements);
    }
    expect(faults).toEqual([]);
    await context.close();
  });

test('a page in the other design is loaded whole', async ({ browser }) => {
  const { context, page } = await listen(browser, 1440);
  await context.route('**/en/explore/', async (route) => {
    const response = await route.fetch(), body = await response.text();
    expect(body).toContain(' data-tt="shell"');
    await route.fulfill({ response, body: body.replace(' data-tt="shell"', '') });
  });
  await follow(page, 'a[href="/en/explore/"]', '/en/explore/');
  expect(await sameDocument(page)).toBe(false);
  await context.close();
});

test('a style sheet that failed is asked for again on the next visit', async ({ browser }) => {
  const { context, page } = await listen(browser, 1440);
  const applied = () => page.evaluate(() => [...document.head.querySelectorAll('link[href*="/tt/library.css"]')].map((link) => !!link.sheet));
  await context.route('**/tt/library.css*', (route) => route.abort());
  await follow(page, 'a[href="/en/explore/"]', '/en/explore/');
  expect(await applied()).toEqual([]);
  await context.unroute('**/tt/library.css*');
  await follow(page, 'a[href="/en/"]', '/en/');
  await follow(page, 'a[href="/en/explore/"]', '/en/explore/');
  expect(await applied()).toEqual([true]);
  expect(await sameDocument(page)).toBe(true);
  await context.close();
});

// ---- What a member's own pages draw in the browser: names and titles in their own language ------------------------
const marked = async (page, where) => expect.soft(await unmarkedBengali(page), `Bengali outside lang="bn": ${where}`).toEqual([]);

test('a downloaded Bengali title is marked wherever it is listed', async ({ browser }) => {
  const { context, page, faults } = await open(browser, { role: 'member', width: 1440, workers: 'allow' });
  await page.goto(SITE.base + BENGALI['title-bengali']);
  await expect(page.locator('#downloads-island fieldset label')).toHaveCount(2);
  await marked(page, 'chapters to download');
  // The fixture's second chapter has no text package.
  await page.locator('#downloads-island fieldset input').nth(1).uncheck();
  for (const format of ['Read', 'Listen']) {
    await page.locator('#downloads-island').getByRole('button', { name: `Download · ${format}`, exact: true }).click();
    await expect(page.locator('#downloads-island')).toContainText('Available offline');
    await expect(page.locator('#downloads-island').getByRole('button', { name: `Download · ${format}`, exact: true })).toBeEnabled();
  }
  await page.goto(`${SITE.base}/en/vault/downloads/`);
  await expect(page.locator('#downloads-island article')).toHaveCount(2);
  await marked(page, 'downloads');
  await page.locator('#downloads-island article').getByRole('button', { name: 'Listen', exact: true }).click();
  await expect(page.locator('#downloads-island .player-panel h2')).toHaveText('নদীর খাতা');
  await marked(page, 'the listening panel');
  await page.locator('#downloads-island article').getByRole('button', { name: /^(Read|Open)/ }).first().click();
  await expect(page.locator('#downloads-island .reading-text')).toBeVisible();
  await marked(page, 'the reading panel');
  await page.goto(`${SITE.base}/en/`);
  await expect(page.locator('.downloaded-first li')).toHaveCount(2);
  await marked(page, 'ready on this device');
  expect(faults).toEqual([]);
  await context.close();
});

test('a note, the book view and a quiz result keep Bengali marked', async ({ browser }) => {
  const { context, page, faults } = await open(browser, { role: 'member', width: 1440 });
  await page.goto(SITE.base + BENGALI['reader-bengali']);
  await page.click('#annotate-selection');
  await page.fill('#note-text', 'আবার পড়ব');
  await page.click('#annotation-form button[type=submit]');
  await expect(page.locator('#annotations blockquote')).toHaveCount(1);
  await marked(page, 'notes');
  // An English edition by an author whose name is Bengali.
  await page.goto(SITE.base + SITE.addresses.reader[1]);
  await page.getByRole('button', { name: 'Book view' }).click();
  await expect(page.locator('.rd-flow .rd-by').first()).toHaveText('রবীন্দ্রনাথ ঠাকুর');
  await marked(page, 'the book view');
  await page.goto(SITE.base + BENGALI['lesson-bengali']);
  await page.locator('#quiz-form input').first().check();
  await page.click('#quiz-form button[type=submit]');
  await expect(page.locator('#quiz-result')).toContainText('ফিফো মানে');
  await marked(page, 'the quiz result');
  expect(faults).toEqual([]);
  await context.close();
});

// ---- Without a network -------------------------------------------------------------------------------------------
for (const width of [1440, 390])
  test(`the offline page keeps its look without a network at ${width}`, async ({ browser }) => {
    const { context, page } = await open(browser, { width, workers: 'allow' });
    await page.goto(`${SITE.base}/en/offline/`);
    await settle(page);
    // The downloads panel says more without a network, so its elements are not compared; its style sheet is.
    const online = await look(page, ',#downloads-island');
    await page.evaluate(async () => { await navigator.serviceWorker.ready; });
    await page.waitForFunction(() => navigator.serviceWorker.controller);
    await context.setOffline(true);
    const missing = [];
    page.on('requestfailed', (request) => missing.push(request.url()));
    page.on('response', (response) => { if (!response.fromServiceWorker() && !/^(data|blob):/.test(response.url())) missing.push(`from the network: ${response.url()}`); });
    await page.goto(`${SITE.base}/en/explore/`);
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(500);
    await page.screenshot({ path: path.join(SHOTS, `offline-no-network-${width}.png`), fullPage: true });
    expect(await page.locator('h1').textContent()).toBe('Your offline library');
    const kept = await look(page, ',#downloads-island');
    expect(kept.sheets).toEqual(online.sheets);
    expect(kept.elements).toEqual(online.elements);
    expect(await overflow(page)).toEqual([]);
    expect(missing.filter((url) => !/\/api\/v1\//.test(url))).toEqual([]);
    await context.close();
  });

// ---- Earnalism's own accounts -------------------------------------------------------------------------------------
const ACCOUNTS = ['https://www.youtube.com/@theearnalism', 'https://www.instagram.com/theearnalism/', 'https://www.facebook.com/theearnalism/',
  'https://x.com/theearnalism', 'https://www.linkedin.com/company/theearnalism/', 'https://www.threads.com/@theearnalism'];
const NAMES = ['YouTube', 'Instagram', 'Facebook', 'X', 'LinkedIn', 'Threads'];
const PLACES = { strip: 'nav.tt-follow a', home: '#tt-follow a', footer: 'footer li a[href^="https://"]' };

for (const width of [1440, 390, 320])
  test(`the follow links are named, safe, large enough and reached by keyboard at ${width}`, async ({ browser }) => {
    const { context, page, faults } = await open(browser, { width });
    await page.goto(`${SITE.base}/en/`);
    await settle(page);
    for (const [place, selector] of Object.entries(PLACES)) {
      const links = page.locator(selector);
      await expect(links, place).toHaveCount(ACCOUNTS.length);
      for (const [index, address] of ACCOUNTS.entries()) {
        const link = links.nth(index), where = `${place} ${NAMES[index]} at ${width}`;
        await expect(link, where).toBeVisible();
        await expect(link, where).toHaveAttribute('href', address);
        await expect(link, where).toHaveAttribute('target', '_blank');
        await expect(link, where).toHaveAttribute('rel', 'noopener');
        await expect(link, where).toHaveAccessibleName(new RegExp(`\\b${NAMES[index]}\\b`));
        const box = await link.boundingBox();
        expect.soft(Math.min(box.width, box.height), `${where} touch target`).toBeGreaterThanOrEqual(44);
        expect.soft(box.x >= 0 && box.x + box.width <= width, `${where} inside the screen`).toBe(true);
      }
    }
    // Tab through the whole page: every one of the links is stopped at, with a focus ring drawn.
    const reached = new Set();
    for (let step = 0; step < 300 && reached.size < 18; step += 1) {
      await page.keyboard.press('Tab');
      const found = await page.evaluate((places) => {
        const at = document.activeElement, place = Object.keys(places).find((name) => at.matches(places[name]));
        return place && { key: `${place} ${at.href}`, ring: getComputedStyle(at).outlineStyle !== 'none' && parseFloat(getComputedStyle(at).outlineWidth) >= 2 };
      }, PLACES);
      if (found) { expect.soft(found.ring, `focus ring on ${found.key}`).toBe(true); reached.add(found.key); }
    }
    expect([...reached].length, 'links reached by Tab').toBe(18);
    expect(await overflow(page)).toEqual([]);
    await page.screenshot({ path: path.join(SHOTS, `follow-${width}.png`), fullPage: true });
    expect(faults).toEqual([]);
    await context.close();
  });
