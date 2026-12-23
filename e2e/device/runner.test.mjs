// What the runner does on a device, against a pretend one: no check may pass when the thing it checks did not happen or
// is not there. In `npm test`, with rules.test.mjs and host.test.mjs.
import test from "node:test";
import assert from "node:assert/strict";
import { runChecks } from "./checks.mjs";

const EN = "20000000-0000-4000-8000-000000000001", BN = "20000000-0000-4000-8000-000000000002";
const NAME = "main input[name=display_name]";
const FIELDS = ["#auth-email", "#auth-password", "#display-name", "#lib-q", NAME, "main form input[name=name]", "main input[name=new_password]"];

/** A device and a site that work, except for what `broken` names. */
function world(broken = {}) {
  const base = "http://site.test", real = !broken.emulated;
  const state = { url: "about:blank", history: [], same: false, member: false, focus: null, fields: {}, saved: broken.saved ?? "Replica Reader",
    keyboard: false, menu: false, mini: false, audio: null, width: 390, height: 844 };
  const at = () => new URL(state.url);
  const load = (url) => {
    Object.assign(state, { url, same: false, focus: null, keyboard: false, menu: false, mini: false });
    const { pathname } = at();
    if (pathname === `/en/read/${EN}/` && state.member) state.url += "unit-1/";
    if (pathname === `/en/read/${BN}/` && state.member) state.url += "unit-1/";
    if (pathname === `/en/play/${EN}/`) state.audio = { time: 2, paused: true, duration: 110, part: "Opening", src: "/a" };
    else state.audio = null;
    state.fields = pathname === "/en/settings/" ? { [NAME]: state.saved } : {};
  };
  const bars = () => {
    const bar = (name, y, height) => ({ name, rect: { x: 0, y, width: state.width, height }, controls: [] });
    const pathname = at().pathname;
    const sideways = state.width > state.height && state.height <= 500;
    const found = pathname.startsWith("/en/read/") ? [bar("room-top", 0, 56)] : [...(sideways ? [] : [bar("tt-strip", 0, 60)]),
      ...(state.width < 900 && !pathname.endsWith("/preview/") ? [bar("tt-tabs", state.height - 57, 57)] : []),
      ...(state.mini ? [bar("persistent-media", state.height - 117, 60)] : [])];
    return found.filter((each) => each.name !== broken.missingBar);
  };
  const viewport = () => {
    const height = state.keyboard ? state.height - 300 : state.height;
    return { width: state.width, height: state.height, visual: { width: state.width, height, offsetTop: 0, offsetLeft: 0, scale: 1 } };
  };
  const answers = {
    location: () => ({ url: state.url, path: at().pathname, search: at().search, ready: "complete" }),
    landed: () => ({ url: state.url, path: at().pathname, status: broken.status ?? 200, design: !broken.otherDesign, member: state.member }),
    viewport,
    layout: () => ({ path: at().pathname, viewport: viewport(), overflowPx: 0, cut: [], safeArea: { top: 0, right: 0, bottom: 0, left: 0 }, viewportFit: "auto", bars: bars() }),
    covered: () => [],
    end: () => ({ hidden: [] }),
    controls: () => [{ label: "BUTTON", width: 48, height: 48 }],
    a11y: () => ({ unnamed: [], withoutAlt: [], headings: 1, lang: "en", zoomBlocked: false, unmarkedBengali: [] }),
    mark: () => ({ x: 0, y: 100, width: 100, height: 48 }),
    count: (selector) => (selector.includes("player-mini") ? Number(state.mini) : selector.includes("/titles/") ? Number(at().search.includes("q=river")) : 1),
    "has-focus": (selector) => state.focus === selector,
    value: (selector) => state.fields[selector] ?? "",
    empty: (selector) => void (state.fields[selector] = ""),
    focused: () => state.focus && { target: "INPUT", rect: { x: 0, y: 20, width: 100, height: 40 }, visual: viewport().visual, coveredBy: null },
    blur: () => void Object.assign(state, { focus: null, keyboard: false }),
    audio: () => {
      if (!state.audio) return null;
      if (!state.audio.paused) state.audio.time += 0.5;
      return { ...state.audio };
    },
    menu: () => ({ button: state.width < 900, expanded: state.menu, links: state.width < 900 && !state.menu ? 0 : 7 }),
    remember: () => void (state.same = true),
    "same-document": () => state.same,
  };
  const press = {
    "form[data-auth-form] button[type=submit]": () => { if (!broken.noSignIn) { state.member = true; load(`${base}/en/`); } },
    [`#reader a[href*="/en/read/${EN}/"]`]: () => { if (broken.deadChapterLink) return; state.history.push(state.url); state.url = `${base}/en/read/${EN}/unit-2/`; },
    ".pl-play": () => { state.audio.paused = false; },
    ".pl-wave": () => { if (!broken.deadScrubber) state.audio.time = state.audio.duration / 2; },
    ".pl-deck > .pl-play + .pl-rnd": () => { if (!broken.deadForward) state.audio.time += 30; },
    ".pl-deck > .pl-rnd:has(+ .pl-play)": () => { if (!broken.deadBack) state.audio.time -= 15; },
    ".parts-list > li > button:not([aria-current])": () => { if (!broken.deadPart) Object.assign(state.audio, { time: 0, part: "Morning", src: "/b" }); },
    ".tt-menu-btn": () => { state.menu = true; },
    '.tt-nav a[href="/en/explore/"]': () => { if (broken.deadMenuLink) return; Object.assign(state, { url: `${base}/en/explore/`, mini: true, menu: false }); },
    ".tt-head__home": () => { state.url = `${base}/en/`; if (broken.stopsOnHome) state.audio.paused = true; },
    "#persistent-media .pl-play": () => { if (!broken.stopsOnHome) state.audio.paused = true; },
    "main form:has(input[name=display_name]) button": () => { if (!broken.deadSave) state.saved = state.fields[NAME]; },
  };
  const driver = {
    pairs: [["390x844", "844x390"]],
    keyboard: { real },
    completeFaults: true,
    probe: async (name, argument) => (answers[name] ? answers[name](argument?.selector ?? argument) : null),
    navigate: async (url) => { if (!broken.noNavigation) load(url); },
    faults: async () => [],
    fonts: async () => ({ loaded: ["DM Sans", "Noto Serif Bengali"], samples: [{ key: "ui", stack: '"DM Sans"', platform: null, main: true },
      ...(!broken.noBengali && at().pathname.includes(BN) ? [{ key: "bn", stack: '"Noto Serif Bengali"', platform: null, main: true }] : [])] }),
    shape: async (name) => {
      if (broken.noRotation && name === "844x390") return false;
      [state.width, state.height] = name.split("x").map(Number);
      return true;
    },
    shortWindow: async () => {},
    tap: async (selector) => {
      if (FIELDS.includes(selector)) {
        state.focus = selector;
        state.keyboard = real && !broken.noKeyboard;
      } else press[selector]?.();
    },
    type: async (text) => { state.fields[state.focus] = `${state.fields[state.focus] ?? ""}${text}`; },
    enter: async () => load(`${base}/en/search/?q=river`),
    closeKeyboard: real ? async () => { state.keyboard = false; } : null,
    keyboardShown: async () => (real ? state.keyboard : null),
    back: async () => { state.url = state.history.pop() ?? state.url; },
    screenshot: async () => Buffer.from(""),
  };
  return { driver, state, site: { base, people: { member: "member@replica.test" }, password: "Replica-Only" } };
}

const FAST = { pause: async () => {}, timeout: 0 };
async function walk(broken) {
  const { driver, site, state } = world(broken);
  const tests = [], shots = [];
  await runChecks(driver, site, { test: (entry) => tests.push(entry), geometry() {}, screenshot: async (name, _, whole) => shots.push({ name, whole: Boolean(whole) }) }, FAST);
  const of = (id, page) => tests.filter((entry) => entry.id === id && (page === undefined || entry.page === page));
  return { tests, shots, state, of, outcomes: (id, page) => [...new Set(of(id, page).map((entry) => entry.outcome))] };
}

test("on a working site every check the driver can make passes", async () => {
  const run = await walk();
  assert.deepEqual(run.tests.filter((entry) => entry.outcome === "fail"), []);
  for (const id of ["bars-present", "reader-next-chapter", "reader-back", "audio-scrubber", "audio-forward-30", "audio-back-15", "audio-part-change",
    "page-change-keeps-the-document", "mini-player-pauses", "account-form-saves", "focused-field-visible", "keyboard-closes", "search-finds-the-seeded-title"])
    assert.deepEqual(run.outcomes(id), ["pass"], id);
});

test("a navigation that does not happen passes nothing", async () => {
  const run = await walk({ noNavigation: true });
  assert.deepEqual(run.tests.filter((entry) => entry.outcome === "pass"), []);
  assert.ok(run.tests.some((entry) => entry.outcome === "fail" && /landed on|did not load/.test(entry.detail)));
});

test("an error page, or a site that is not the new design, passes nothing", async () => {
  for (const [broken, said] of [[{ status: 500 }, /500/], [{ otherDesign: true }, /design/]]) {
    const run = await walk(broken);
    assert.deepEqual(run.tests.filter((entry) => entry.outcome === "pass"), [], JSON.stringify(broken));
    assert.ok(run.tests.some((entry) => said.test(entry.detail)), JSON.stringify(broken));
  }
});

test("a bar that should be there and is not fails", async () => {
  // Upright the strip must be there; on its side the design leaves it out.
  const strip = (await walk({ missingBar: "tt-strip" })).of("bars-present", "home");
  assert.deepEqual(strip.map((entry) => [entry.shape, entry.outcome]), [["390x844", "fail"], ["844x390", "pass"]]);
  assert.deepEqual((await walk({ missingBar: "tt-tabs" })).of("bars-present", "home").filter((entry) => entry.shape === "390x844").map((entry) => entry.outcome), ["fail"]);
  assert.deepEqual((await walk({ missingBar: "persistent-media" })).outcomes("bars-present", "explore-with-mini-player"), ["fail"]);
});

test("a Bengali page with no Bengali text to look at fails the font check", async () => {
  const run = await walk({ noBengali: true });
  for (const page of ["title-bengali", "reader-bengali"]) assert.deepEqual(run.outcomes("fonts-loaded-and-used", page), ["fail"], page);
});

test("a field is not reported visible above a keyboard that did not open", async () => {
  const run = await walk({ noKeyboard: true });
  assert.deepEqual(run.outcomes("keyboard-opens"), ["fail"]);
  for (const id of ["focused-field-visible", "keyboard-closes", "field-visible-while-typing"]) {
    assert.ok(run.of(id).length, `${id} is still reported`);
    assert.equal(run.outcomes(id).includes("pass"), false, id);
  }
  const desktop = await walk({ emulated: true });
  assert.deepEqual(desktop.outcomes("field-visible-while-typing"), ["skip"]);
});

test("the account form is saved with a value of this run's own", async () => {
  assert.deepEqual((await walk({ deadSave: true })).outcomes("account-form-saves"), ["fail"]);
  const first = (await walk()).state.saved;
  await new Promise((done) => setTimeout(done, 5));
  assert.notEqual((await walk({ saved: first })).state.saved, first);
});

test("a reader link that goes nowhere passes neither next nor back", async () => {
  const run = await walk({ deadChapterLink: true });
  assert.deepEqual(run.outcomes("reader-next-chapter"), ["fail"]);
  assert.equal(run.outcomes("reader-back").includes("pass"), false);
  assert.ok(run.of("reader-back").length);
});

test("a menu link that goes nowhere passes nothing about the page change", async () => {
  const run = await walk({ deadMenuLink: true });
  for (const id of ["page-change-keeps-the-document", "audio-advances-after-page-change"])
    assert.equal(run.of(id, "explore").some((entry) => entry.outcome === "pass"), false, id);
  assert.ok(run.tests.some((entry) => entry.outcome === "fail" && /\/en\/explore\//.test(entry.detail)));
});

test("back 15, forward 30, the scrubber and a change of part each have to move the audio", async () => {
  for (const [broken, id] of [["deadBack", "audio-back-15"], ["deadForward", "audio-forward-30"], ["deadScrubber", "audio-scrubber"], ["deadPart", "audio-part-change"]])
    assert.deepEqual((await walk({ [broken]: true })).outcomes(id), ["fail"], id);
});

test("pausing from the mini player only counts when the audio was playing", async () => {
  assert.deepEqual((await walk({ stopsOnHome: true })).outcomes("mini-player-pauses"), ["fail"]);
});

test("a turn that fails fails the run, and nothing is labelled with the orientation the device never took", async () => {
  const run = await walk({ noRotation: true });
  assert.deepEqual(run.of("orientation").map((entry) => [entry.shape, entry.outcome])[0], ["844x390", "fail"]);
  assert.deepEqual(run.tests.filter((entry) => entry.shape === "844x390" && entry.id !== "orientation"), []);
  assert.equal(run.shots.some((shot) => shot.name.startsWith("844x390")), false);
});

test("whole-screen screenshots are taken only where the keyboard has to be seen", async () => {
  const run = await walk();
  assert.ok(run.shots.some((shot) => shot.whole));
  assert.deepEqual(run.shots.filter((shot) => shot.whole && !shot.name.endsWith("-keyboard")), []);
});

