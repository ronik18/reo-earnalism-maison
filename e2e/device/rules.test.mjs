// The pass/fail rules and the device-handling helpers of the runner, without a browser or a device. In `npm test`.
import test from "node:test";
import assert from "node:assert/strict";
import { createServer } from "node:http";
import * as rules from "./rules.mjs";
import { chromeBehind, inputText, readScreen, toScreen, withRotationRestored } from "./android.mjs";
import { webdriver } from "./ios.mjs";
import { diagnose } from "./preflight.mjs";
import { measureInPage } from "./measure.mjs";

const outcome = (result) => result.outcome;
const viewport = { width: 390, height: 844, visual: { width: 390, height: 844, offsetTop: 0, offsetLeft: 0, scale: 1 } };
const bar = (name, y, height, controls = []) => ({ name, rect: { x: 0, y, width: 390, height }, controls });
const layout = (more = {}) => ({ viewport, overflowPx: 0, cut: [], safeArea: { top: 0, right: 0, bottom: 0, left: 0 }, viewportFit: "auto",
  bars: [bar("tt-strip", 0, 60), bar("tt-tabs", 787, 57)], ...more });

test("sideways scroll and cut-off content fail", () => {
  assert.equal(outcome(rules.noSidewaysScroll(layout())), "pass");
  assert.equal(outcome(rules.noSidewaysScroll(layout({ overflowPx: 12 }))), "fail");
  assert.match(rules.noSidewaysScroll(layout({ cut: ["BUTTON.x"] })).detail, /BUTTON\.x/);
});

test("safe areas pass only when there are insets to measure and the bars keep clear of them", () => {
  // Without viewport-fit=cover, and on a screen with no notch, the page reads 0 everywhere: nothing has been measured.
  assert.equal(outcome(rules.safeArea(layout())), "skip");
  assert.equal(outcome(rules.safeArea(layout({ viewportFit: "cover" }))), "skip");
  const inset = { top: 47, right: 0, bottom: 34, left: 0 };
  const low = [bar("tt-tabs", 787, 57, [{ label: "Library", x: 0, y: 790, width: 60, height: 54 }])];
  assert.equal(outcome(rules.safeArea(layout({ viewportFit: "cover", safeArea: inset, bars: low }))), "fail");
  const clear = [bar("tt-tabs", 753, 91, [{ label: "Library", x: 0, y: 754, width: 60, height: 54 }])];
  assert.equal(outcome(rules.safeArea(layout({ viewportFit: "cover", safeArea: inset, bars: clear }))), "pass");
});

test("bars stay in the window, the mini player sits on the tab bar, and half the window stays free", () => {
  assert.equal(outcome(rules.barsFit(layout())), "pass");
  const mini = bar("persistent-media", 600, 187);
  assert.equal(outcome(rules.barsFit(layout({ bars: [mini, bar("tt-tabs", 787, 57)] }))), "pass");
  assert.equal(outcome(rules.barsFit(layout({ bars: [bar("persistent-media", 640, 187), bar("tt-tabs", 787, 57)] }))), "fail");
  assert.equal(outcome(rules.barsFit(layout({ bars: [{ name: "tt-strip", rect: { x: 0, y: 0, width: 420, height: 60 }, controls: [] }] }))), "fail");
  assert.equal(outcome(rules.roomBetweenBars(layout())), "pass");
  assert.equal(outcome(rules.roomBetweenBars(layout({ viewport: { ...viewport, height: 390 },
    bars: [bar("tt-strip", 0, 60), bar("persistent-media", 157, 176), bar("tt-tabs", 333, 57)] }))), "fail");
});

test("a control under a bar, or an end of page under the tab bar, fails", () => {
  assert.equal(outcome(rules.nothingUnderBars([])), "pass");
  assert.equal(outcome(rules.nothingUnderBars([{ target: "A.x", by: "tt-tabs" }])), "fail");
  assert.equal(outcome(rules.endClear({ hidden: [] })), "pass");
  assert.equal(outcome(rules.endClear({ hidden: [{ text: "All rights reserved", by: "tt-tabs" }] })), "fail");
});

test("touch targets: 24px is the floor, 44px the design's aim, a link inside a sentence is exempt", () => {
  const controls = [{ label: "ok", width: 44, height: 48 }, { label: "small", width: 100, height: 30 }, { label: "tiny", width: 20, height: 20 },
    { label: "in a sentence", width: 40, height: 18, inline: true }];
  assert.deepEqual([outcome(rules.targetMinimum(controls)), outcome(rules.targetComfort(controls))], ["fail", "fail"]);
  assert.doesNotMatch(rules.targetMinimum(controls).detail, /small|sentence/);
  assert.match(rules.targetComfort(controls).detail, /small 100x30/);
  assert.equal(outcome(rules.targetComfort([controls[0], controls[3]])), "pass");
});

test("basic accessibility", () => {
  const page = { unnamed: [], withoutAlt: [], headings: 1, lang: "en", zoomBlocked: false, unmarkedBengali: [] };
  assert.equal(outcome(rules.basicAccessibility(page)), "pass");
  for (const broken of [{ unnamed: ["BUTTON.x"] }, { withoutAlt: ["IMG"] }, { headings: 2 }, { lang: "" }, { zoomBlocked: true }, { unmarkedBengali: ["P: x"] }])
    assert.equal(outcome(rules.basicAccessibility({ ...page, ...broken })), "fail", JSON.stringify(broken));
});

test("fonts must be loaded, and drawn with where the browser can say", () => {
  const bn = { key: "bn", stack: '"Cormorant Garamond", "Noto Serif Bengali", serif', platform: null };
  const fonts = (loaded, sample) => ({ loaded, samples: [sample] });
  assert.equal(outcome(rules.fontsUsed(fonts(["Noto Serif Bengali"], bn))), "pass");
  assert.equal(outcome(rules.fontsUsed(fonts(["Cormorant Garamond"], bn))), "fail");
  const drawn = (isCustomFont) => ({ ...bn, platform: [{ familyName: "Noto Serif Bengali", isCustomFont, glyphCount: 9 }] });
  assert.equal(outcome(rules.fontsUsed(fonts(["Noto Serif Bengali"], drawn(true)))), "pass");
  // The same name from the phone's own fonts is not the site's font.
  assert.equal(outcome(rules.fontsUsed(fonts(["Noto Serif Bengali"], drawn(false)))), "fail");
  const ui = { key: "ui", stack: '"DM Sans", "Noto Sans Bengali", sans-serif', platform: null };
  assert.equal(outcome(rules.fontsUsed(fonts(["DM Sans"], ui))), "pass");
  assert.equal(outcome(rules.fontsUsed(fonts([], ui))), "fail");
  assert.equal(outcome(rules.fontsUsed({ loaded: [], samples: [] })), "fail");
  // A Bengali page needs Bengali text in its content; a language name in the header is not that.
  const latin = { key: "ui", stack: '"DM Sans"', platform: null, main: true };
  assert.equal(outcome(rules.fontsUsed(fonts(["DM Sans"], latin), { bengali: true })), "fail");
  assert.equal(outcome(rules.fontsUsed(fonts(["Noto Serif Bengali"], { ...bn, main: false }), { bengali: true })), "fail");
  assert.equal(outcome(rules.fontsUsed(fonts(["Noto Serif Bengali"], { ...bn, main: true }), { bengali: true })), "pass");
});

test("the keyboard opened, the field stays in sight, and back closes the keyboard without leaving the page", () => {
  assert.equal(outcome(rules.keyboardOpened({ before: 800, after: 460, inputShown: null })), "pass");
  assert.equal(outcome(rules.keyboardOpened({ before: 800, after: 800, inputShown: true })), "pass");
  assert.equal(outcome(rules.keyboardOpened({ before: 800, after: 760, inputShown: false })), "fail");
  assert.equal(outcome(rules.keyboardOpened({ before: 800, after: 800, inputShown: null, unsure: true })), "manual");
  const focused = { target: "INPUT#q", rect: { x: 10, y: 100, width: 300, height: 50 }, visual: { width: 390, height: 400, offsetTop: 0, offsetLeft: 0 }, coveredBy: null };
  assert.equal(outcome(rules.focusedVisible(focused)), "pass");
  assert.equal(outcome(rules.focusedVisible({ ...focused, rect: { ...focused.rect, y: 380 } })), "fail");
  assert.equal(outcome(rules.focusedVisible({ ...focused, visual: { ...focused.visual, offsetTop: 120 } })), "fail");
  assert.equal(outcome(rules.focusedVisible({ ...focused, coveredBy: "tt-strip" })), "fail");
  assert.equal(outcome(rules.focusedVisible(null)), "fail");
  const closed = { before: 800, after: 800, inputShown: false, urlBefore: "/a", urlAfter: "/a" };
  assert.equal(outcome(rules.keyboardClosed(closed)), "pass");
  for (const broken of [{ after: 460 }, { inputShown: true }, { urlAfter: "/b" }])
    assert.equal(outcome(rules.keyboardClosed({ ...closed, ...broken })), "fail", JSON.stringify(broken));
});

test("a page with no controls at all has not had its touch targets checked", () => {
  assert.equal(outcome(rules.targetMinimum([])), "fail");
  assert.equal(outcome(rules.targetComfort([])), "fail");
});

test("each page has its bars, by the size of the window", () => {
  const upright = { width: 390, height: 844 }, sideways = { width: 844, height: 390 }, wide = { width: 932, height: 430 };
  assert.deepEqual(rules.requiredBars("home", upright), ["tt-strip", "tt-tabs"]);
  assert.deepEqual(rules.requiredBars("home", sideways), ["tt-tabs"]);
  assert.deepEqual(rules.requiredBars("home", wide), []);
  assert.deepEqual(rules.requiredBars("home", { width: 1180, height: 820 }), ["tt-strip"]);
  assert.deepEqual(rules.requiredBars("sample", upright), ["tt-strip"]);
  assert.deepEqual(rules.requiredBars("reader-bengali", upright), ["room-top"]);
  assert.deepEqual(rules.requiredBars("explore-with-mini-player", upright), ["tt-strip", "tt-tabs", "persistent-media"]);
  assert.equal(outcome(rules.barsPresent(layout(), "home")), "pass");
  assert.equal(outcome(rules.barsPresent(layout({ bars: [bar("tt-strip", 0, 60)] }), "home")), "fail");
  // A phone on its side must be without the strip (owner, 23 December 2026).
  const turned = (bars) => outcome(rules.barsPresent(layout({ viewport: sideways, bars }), "home"));
  assert.equal(turned([bar("tt-tabs", 333, 57)]), "pass");
  assert.equal(turned([bar("tt-strip", 0, 60), bar("tt-tabs", 333, 57)]), "fail");
});

test("seeking has to move the audio by what was asked, and a change of part to another recording", () => {
  const at = (time, more = {}) => ({ time, paused: false, duration: 110, part: "Opening", src: "/a", ...more });
  assert.equal(outcome(rules.audioSkipped(at(40), at(72), 30)), "pass");
  assert.equal(outcome(rules.audioSkipped(at(40), at(28), -15)), "pass");
  for (const [before, after, by] of [[at(40), at(42), 30], [at(40), at(41), -15], [at(40), at(90), 30], [null, at(1), 30], [at(40), null, -15]])
    assert.equal(outcome(rules.audioSkipped(before, after, by)), "fail", JSON.stringify([before, after, by]));
  assert.equal(outcome(rules.audioScrubbed(at(3), at(56), 0.5)), "pass");
  assert.equal(outcome(rules.audioScrubbed(at(3), at(5), 0.5)), "fail");
  assert.equal(outcome(rules.audioScrubbed(at(54), at(55), 0.5)), "fail", "a position that was there already proves nothing");
  assert.equal(outcome(rules.audioPartChanged(at(70), at(1, { part: "Morning", src: "/b" }))), "pass");
  for (const after of [at(71), at(1), at(1, { src: "/b" }), at(60, { part: "Morning", src: "/b" }), null])
    assert.equal(outcome(rules.audioPartChanged(at(70), after)), "fail", JSON.stringify(after));
});

test("a page has landed only on the address asked for, answered well, in the new design", () => {
  const landed = { url: "http://x.test/en/vault/?tab=lists", path: "/en/vault/", status: 200, design: true };
  const asked = "http://x.test/en/vault/?tab=lists";
  assert.equal(rules.landingProblem(landed, asked), "");
  assert.match(rules.landingProblem({ ...landed, url: "http://x.test/en/sign-in/" }, asked), /landed on \/en\/sign-in\//);
  assert.match(rules.landingProblem({ ...landed, url: "http://x.test/en/vault/" }, asked), /tab=lists/);
  assert.match(rules.landingProblem({ ...landed, url: "http://other.test/en/vault/?tab=lists" }, asked), /other\.test/);
  assert.match(rules.landingProblem({ ...landed, status: 503 }, asked), /503/);
  assert.match(rules.landingProblem({ ...landed, status: null }, asked), /status/);
  assert.match(rules.landingProblem({ ...landed, design: false }, asked), /design/);
  // The reader sends a member on to the chapter they were at.
  const chapter = { ...landed, url: "http://x.test/en/read/1/2/", path: "/en/read/1/2/" };
  assert.match(rules.landingProblem(chapter, "http://x.test/en/read/1/"), /landed on/);
  assert.equal(rules.landingProblem(chapter, "http://x.test/en/read/1/", { within: true }), "");
});

test("an address the page strayed to is recorded without credentials, query or fragment", () => {
  const strayed = "https://user:secret@other.example/sign-in/?token=abc#step";
  const landed = rules.landingProblem({ url: strayed, status: 200, design: true }, "http://x.test/en/vault/");
  assert.equal(landed, "landed on https://other.example/sign-in/, not /en/vault/");
  // A page of the browser's own has no origin to name.
  assert.equal(rules.landingProblem({ url: "data:text/html,token=abc", status: 200, design: true }, "http://x.test/en/vault/"),
    "landed on a data: page, not /en/vault/");
  const closed = rules.keyboardClosed({ before: 800, after: 800, inputShown: false, urlBefore: "http://x.test/en/", urlAfter: "http://x.test/en/search/?q=abc#x" });
  assert.equal(closed.detail, "closing it left the page for http://x.test/en/search/");
});

test("audio counts as playing only when its clock moves", () => {
  assert.equal(outcome(rules.audioAdvances([{ time: 1, paused: false }, { time: 2.1, paused: false }])), "pass");
  assert.equal(outcome(rules.audioAdvances([{ time: 1, paused: false }, { time: 1, paused: false }])), "fail");
  assert.equal(outcome(rules.audioAdvances([{ time: 1, paused: false }, { time: 2, paused: true }])), "fail");
  assert.equal(outcome(rules.audioAdvances([null, null])), "fail");
});

test("faults fail; a driver that cannot see all of them never passes", () => {
  assert.equal(outcome(rules.noFaults([], true)), "pass");
  assert.equal(outcome(rules.noFaults(["console: x"], true)), "fail");
  assert.equal(outcome(rules.noFaults([], false)), "skip");
  assert.equal(outcome(rules.noFaults(["policy: x"], false)), "fail");
});

const phone = { "ro.product.manufacturer": "Google", "ro.product.model": "Pixel 8", "ro.build.version.release": "15", "ro.hardware": "shiba",
  "ro.build.fingerprint": "google/shiba/shiba:15/AP4A/1:user/release-keys", "ro.build.characteristics": "nosdcard", "ro.kernel.qemu": "", "ro.boot.qemu": "" };
// What the browser behind the forward says it is, when it is the phone's own Chrome.
const chrome = { package: "com.android.chrome",
  userAgent: "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36" };
const HEADLESS = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/140.0.0.0 Safari/537.36";
const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1";

test("only a real Android phone is marked physical", () => {
  assert.deepEqual(rules.androidIdentity(phone, "39041FDJH00ABC", chrome), { model: "Google Pixel 8", os: "Android 15", physical: true });
  assert.equal(rules.androidIdentity(phone, "emulator-5554", chrome).physical, false);
  for (const emulated of [{ "ro.hardware": "ranchu" }, { "ro.hardware": "" }, { "ro.kernel.qemu": "1" }, { "ro.boot.qemu": "1" },
    { "ro.product.model": "sdk_gphone64_arm64" }, { "ro.build.fingerprint": "generic/vbox86p/x:12" }, { "ro.build.characteristics": "nosdcard,emulator" },
    { "ro.product.manufacturer": "Genymotion" }, { "ro.product.manufacturer": "Waydroid" }, { "ro.hardware": "redroid" }, { "ro.product.model": "redroid13_arm64" },
    { "ro.hardware": "android_x86_64" }, { "ro.product.model": "Subsystem for Android(TM)" }, { "ro.product.manufacturer": "unknown" }, { "ro.product.manufacturer": "" },
    { "ro.hardware": "vbox_x86" }, { "ro.hardware": "qemu_goldfish" }, { "ro.product.manufacturer": "Genymotion Ltd" }])
    assert.equal(rules.androidIdentity({ ...phone, ...emulated }, "39041FDJH00ABC", chrome).physical, false, JSON.stringify(emulated));
  // Said to be emulated, not merely unproven.
  for (const emulated of [{ "ro.hardware": "cutf_cvm" }, { "ro.product.model": "Android SDK built for x86" }]) {
    const identity = rules.androidIdentity({ ...phone, ...emulated }, "39041FDJH00ABC", chrome);
    assert.deepEqual([identity.physical, identity.unconfirmed], [false, undefined], JSON.stringify(emulated));
  }
});

test("anything a phone does not say, or says as unknown, is never a phone", () => {
  const unconfirmed = (props, serial, browser, why) => {
    const identity = rules.androidIdentity(props, serial, browser);
    assert.deepEqual([identity.physical, identity.unconfirmed], [false, true], why);
  };
  for (const name of ["ro.hardware", "ro.product.model", "ro.product.manufacturer", "ro.build.fingerprint", "ro.build.characteristics"])
    for (const value of ["", " ", "unknown", "Unknown", undefined]) unconfirmed({ ...phone, [name]: value }, "39041FDJH00ABC", chrome, `${name}=${value}`);
  for (const name of ["ro.kernel.qemu", "ro.boot.qemu"]) {
    for (const value of ["yes", "unknown", undefined]) unconfirmed({ ...phone, [name]: value }, "39041FDJH00ABC", chrome, `${name}=${value}`);
    assert.equal(rules.androidIdentity({ ...phone, [name]: "0" }, "39041FDJH00ABC", chrome).physical, true);
  }
  // A device reached over the network, by address or by its mDNS name, or one adb cannot name.
  for (const serial of ["192.168.1.20:5555", "localhost:5555", "adb-39041FDJH00ABC-vWgJpq._adb-tls-connect._tcp", "", "unknown", "????????????", undefined])
    unconfirmed(phone, serial, chrome, `serial ${serial}`);
});

test("the browser driven has to be that phone's own Chrome", () => {
  for (const browser of [undefined, {}, { userAgent: chrome.userAgent }, { package: "com.android.chrome" }, { ...chrome, package: "org.chromium.webview_shell" },
    { ...chrome, userAgent: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Chrome/140.0" }]) {
    const identity = rules.androidIdentity(phone, "39041FDJH00ABC", browser);
    assert.deepEqual([identity.physical, identity.unconfirmed], [false, true], JSON.stringify(browser));
  }
  const headless = rules.androidIdentity(phone, "39041FDJH00ABC", { package: undefined, userAgent: HEADLESS });
  assert.deepEqual([headless.physical, headless.unconfirmed], [false, undefined]);
});

test("what the browser says of itself is read from this run's forward and from the page", async () => {
  const server = createServer((request, response) => {
    response.end(JSON.stringify(request.url === "/json/version" ? { "Android-Package": "com.android.chrome", "User-Agent": "not this one" } : {}));
  });
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  const { port } = server.address();
  try {
    assert.deepEqual(await chromeBehind(`http://127.0.0.1:${port}`, { evaluate: async () => chrome.userAgent }), chrome);
  } finally {
    await new Promise((done) => server.close(done));
  }
  // What cannot be read proves nothing.
  assert.deepEqual(await chromeBehind(`http://127.0.0.1:${port}`, { evaluate: async () => { throw new Error("gone"); } }),
    { package: undefined, userAgent: undefined });
});

test("only a real iPhone is marked physical, and neither its name nor its UDID is kept", () => {
  const capabilities = { platformName: "iOS", browserVersion: "18.2", "safari:platformVersion": "18.2", "safari:deviceType": "iPhone",
    "safari:useSimulator": false, "safari:deviceName": "A person's iPhone", "safari:deviceUDID": "00008110-000A1111222233" };
  const real = rules.iosIdentity({ simulator: false }, capabilities, IPHONE);
  assert.deepEqual(real, { model: "iPhone", os: "iOS 18.2", browser: "Safari 18.2", physical: true });
  const not = (run, more, userAgent) => rules.iosIdentity(run, { ...capabilities, ...more }, userAgent);
  assert.equal(not({ simulator: true }, {}, IPHONE).physical, false);
  assert.equal(not({ simulator: false }, { "safari:useSimulator": true }, IPHONE).physical, false);
  assert.equal(not({ simulator: false }, { "safari:deviceName": "iPhone 16 Simulator" }, IPHONE).physical, false);
  assert.equal(not({ simulator: false }, { platformName: "macOS" }, IPHONE).physical, false);
  assert.equal(not({ simulator: false }, {}, HEADLESS).physical, false);
});

test("an iPhone has to be said to be no simulator, and its browser to say iPhone", () => {
  const capabilities = { platformName: "iOS", "safari:useSimulator": false };
  for (const [more, userAgent] of [[{ "safari:useSimulator": undefined }, IPHONE], [{}, undefined], [{}, ""],
    [{}, "Mozilla/5.0 (iPad; CPU OS 18_2 like Mac OS X) Safari/604.1"], [{}, "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Safari/605"]]) {
    const identity = rules.iosIdentity({ simulator: false }, { ...capabilities, ...more }, userAgent);
    assert.deepEqual([identity.physical, identity.unconfirmed], [false, true], `${JSON.stringify(more)} ${userAgent}`);
  }
});

test("evidence is titled as emulated unless the device is physical, and carries no serial number", () => {
  assert.match(rules.evidenceTitle({ physical: false, model: "Chromium" }), /^EMULATED/);
  assert.match(rules.evidenceTitle({ physical: true, model: "Google Pixel 8" }), /^Physical device run: Google Pixel 8$/);
  // A device that could not be proven either way is not called emulated.
  assert.match(rules.evidenceTitle({ physical: false, unconfirmed: true, model: "Google Pixel 8" }), /^UNCONFIRMED \(not evidence from a physical device\)/);
  assert.deepEqual(rules.redact({ a: ["device 39041FDJH00ABC offline"], b: 2, c: null }, ["39041FDJH00ABC", ""]),
    { a: ["device [device] offline"], b: 2, c: null });
});

test("names of devices and of people's folders do not reach the evidence", () => {
  const written = rules.redact(["no 00008110-001A2B3C4D5E001E", "old 0123456789abcdef0123456789abcdef01234567",
    "sim 1B4E28BA-2FA1-11D2-883F-0016D3CCA427", "at /Users/asha/Documents/repo/x.mjs and /home/ravi/.cache", "in /srv/asha-home/y",
    "/en/titles/20000000-0000-4000-8000-000000000001/"], [], "/srv/asha-home").join(" | ");
  assert.doesNotMatch(written, /00008110|0123456789abcdef|1B4E28BA|asha|ravi/);
  assert.match(written, /~\/Documents\/repo/);
  // The addresses of the site, which are not a device's, are kept.
  assert.match(written, /20000000-0000-4000-8000-000000000001/);
});

test("the git revision in the evidence is not taken for a UDID", () => {
  const revision = "1be02ad16295de0711e455dc5d217943ef9cbff9";
  const written = rules.sanitizeEvidence({ title: "x", revision, stoppedBy: "no 0123456789abcdef0123456789abcdef01234567" }, [], "");
  assert.deepEqual(written, { title: "x", revision, stoppedBy: "no [device]" });
  assert.deepEqual(Object.keys(written), ["title", "revision", "stoppedBy"]);
});

test("the served revision of a site the run does not serve is unknown unless it is given", () => {
  const checkout = "1be02ad16295de0711e455dc5d217943ef9cbff9";
  assert.equal(rules.servedRevision({ external: true, given: undefined, checkout }), "unknown");
  assert.equal(rules.servedRevision({ external: true, given: "9b623a5", checkout }), "9b623a5");
  assert.equal(rules.servedRevision({ external: false, given: "9b623a5", checkout }), checkout);
  for (const good of [undefined, "unknown", "9b623a5", "9B623A5", checkout]) assert.equal(rules.revisionAllowed(good), true, String(good));
  for (const bad of ["", "9b623a", "main", "v1.2", `${checkout}0`, "9b623a5 ", "9b623a5\n", "https://site.example/?token=abc", "Unknown "])
    assert.equal(rules.revisionAllowed(bad), false, JSON.stringify(bad));
});

test("the site's address is kept without credentials, query or fragment, and no address carries credentials", () => {
  assert.equal(rules.siteAddress("https://user:secret@site.example/maison?token=abc#x"), "https://site.example/maison");
  assert.equal(rules.redact("landed on https://user:secret@site.example/en/ and http://a@b.example", [], ""),
    "landed on https://site.example/en/ and http://b.example");
  // An @ later in an address is not a credential.
  assert.equal(rules.redact("https://www.youtube.com/@theearnalism", [], ""), "https://www.youtube.com/@theearnalism");
});

test("a run passes only without failures, and says what was not checked", () => {
  const results = [{ outcome: "pass" }, { outcome: "skip" }, { outcome: "manual" }];
  assert.deepEqual(rules.summarize(results), { pass: 1, fail: 0, skip: 1, manual: 1 });
  assert.deepEqual(rules.summarize([...results, { outcome: "fail" }]).fail, 1);
});

test("a tap is placed on the screen from where an earlier tap landed in the page", () => {
  const calibration = { screen: { x: 540, y: 1200 }, client: { x: 196, y: 300 }, scale: 2.75 };
  assert.deepEqual(toScreen(calibration, { x: 196, y: 300 }), { x: 540, y: 1200 });
  assert.deepEqual(toScreen(calibration, { x: 206, y: 280 }), { x: 568, y: 1145 });
});

test("text for adb's keyboard is quoted for the phone's shell", () => {
  assert.equal(inputText("tt-member@replica.test"), "'tt-member@replica.test'");
  assert.equal(inputText("a b"), "'a%sb'");
  assert.equal(inputText("it's;rm"), "'it'\\''s;rm'");
  assert.throws(() => inputText("বই"), /ASCII/);
});

/** A phone's settings, as `adb shell settings` reads and writes them. */
function settings(values) {
  const commands = [];
  return { commands, values, shell: async (command) => {
    commands.push(command);
    const [, verb, , name, value] = command.split(" ");
    if (verb === "get") return `${values[name] ?? "null"}\n`;
    if (verb === "put") values[name] = value;
    if (verb === "delete") delete values[name];
    return "";
  } };
}

test("the phone's rotation settings are read first and put back, also after a failure", async () => {
  const before = { accelerometer_rotation: "1", user_rotation: "0" }, phone = settings({ ...before });
  const cleanups = [];
  await assert.rejects(withRotationRestored(phone.shell, cleanups, async (turn) => {
    await turn(1);
    assert.deepEqual(phone.values, { accelerometer_rotation: "0", user_rotation: "1" });
    throw new Error("a check broke");
  }), /a check broke/);
  assert.deepEqual(phone.values, before);
  assert.equal(phone.commands.findIndex((c) => c.startsWith("settings put")) > 1, true);
  assert.equal(cleanups.length, 0);
});

test("a rotation setting that was never set is removed again, and an unreadable one stops before any change", async () => {
  const phone = settings({ accelerometer_rotation: "1" });
  await withRotationRestored(phone.shell, [], (turn) => turn(1));
  assert.deepEqual(phone.values, { accelerometer_rotation: "1" });
  const odd = settings({ accelerometer_rotation: "yes; reboot" });
  await assert.rejects(withRotationRestored(odd.shell, [], (turn) => turn(1)), /rotation/);
  assert.equal(odd.commands.some((c) => /put|delete/.test(c)), false);
});

test("an interrupted run can put the rotation back from its list of cleanups", async () => {
  const phone = settings({ accelerometer_rotation: "1", user_rotation: "0" }), cleanups = [];
  await withRotationRestored(phone.shell, cleanups, async (turn) => {
    await turn(1);
    await cleanups[0]();
    assert.deepEqual(phone.values, { accelerometer_rotation: "1", user_rotation: "0" });
  });
});

test("the screen is read as unlocked only when the phone says so", () => {
  assert.equal(readScreen("mWakefulness=Awake", "mDreamingLockscreen=false"), "ready");
  assert.equal(readScreen("mWakefulness=Asleep", "mDreamingLockscreen=false"), "asleep");
  assert.equal(readScreen("mWakefulness=Awake", "mDreamingLockscreen=true"), "locked");
});

test("the WebDriver client speaks to safaridriver over plain HTTP", async () => {
  const seen = [];
  const server = createServer((request, response) => {
    let body = "";
    request.on("data", (part) => (body += part));
    request.on("end", () => {
      seen.push([request.method, request.url, body && JSON.parse(body)]);
      const value = request.url === "/session" ? { sessionId: "s1", capabilities: { platformName: "iOS" } }
        : request.url.endsWith("/element") ? { "element-6066-11e4-a52e-4f735466cecf": "e1" }
        : request.url.endsWith("/execute/sync") ? 7
        : /\/(url|click)$/.test(request.url) && request.method === "POST" ? null : { error: "no such thing", message: "nothing here" };
      response.writeHead(value?.error ? 404 : 200, { "content-type": "application/json" });
      response.end(JSON.stringify({ value }));
    });
  });
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  try {
    const driver = webdriver(`http://127.0.0.1:${server.address().port}`);
    assert.deepEqual(await driver.open({ browserName: "safari" }), { platformName: "iOS" });
    await driver.navigate("http://127.0.0.1:1/en/");
    assert.equal(await driver.execute(measureInPage, ["location", null]), 7);
    await driver.click("[data-device-target]");
    await assert.rejects(driver.screenshot(), /nothing here/);
    assert.deepEqual(seen[0], ["POST", "/session", { capabilities: { alwaysMatch: { browserName: "safari" } } }]);
    assert.deepEqual(seen.map((s) => s[1]), ["/session", "/session/s1/url", "/session/s1/execute/sync", "/session/s1/element",
      "/session/s1/element/e1/click", "/session/s1/screenshot"]);
    // What is sent has to run on its own in the page.
    assert.equal(await new Function(seen[2][2].script).apply(null, [["probe-that-needs-no-page", null]]), null);
  } finally {
    server.close();
  }
});

const ready = { node: "v24.1.0", playwright: true, python: { path: ".venv/bin/python", ok: true }, ffmpeg: true, postgres: true, docker: "running",
  freeGb: 3, adb: "adb", android: [{ state: "device", screen: "ready", chrome: true, chromeOpen: true }], mac: true, safaridriver: true, iphones: 1 };

test("preflight names what is missing and the command or tap that fixes it", () => {
  assert.deepEqual(diagnose(ready, "android").filter((item) => !item.ok), []);
  assert.deepEqual(diagnose(ready, "ios", { url: "https://replica.example", seed: "s.json" }).filter((item) => !item.ok), []);
  const missing = (facts, platform, options) => diagnose({ ...ready, ...facts }, platform, options).filter((item) => !item.ok).map((item) => `${item.what} :: ${item.fix}`).join("\n");
  assert.match(missing({ adb: null, android: [] }, "android"), /adb[^]*brew install --cask android-platform-tools/);
  assert.match(missing({ android: [] }, "android"), /No Android device[^]*Build number[^]*USB debugging/);
  // Without adb the phone cannot be looked for; what the phone needs is still said, so it is all done in one go.
  assert.match(missing({ adb: null, android: [] }, "android"), /cannot be looked for[^]*Build number[^]*USB debugging/);
  assert.match(missing({ android: [{ state: "unauthorized" }] }, "android"), /not authorised[^]*Allow/);
  assert.match(missing({ android: [ready.android[0], ready.android[0]] }, "android"), /More than one/);
  assert.match(missing({ android: [{ ...ready.android[0], screen: "locked" }] }, "android"), /locked[^]*Unlock/);
  assert.match(missing({ android: [{ ...ready.android[0], chromeOpen: false }] }, "android"), /Chrome is not open/);
  assert.match(missing({ postgres: false }, "android"), /PostgreSQL[^]*docker run[^]*-p 127\.0\.0\.1:55433:5432/);
  assert.match(missing({ postgres: false, docker: "stopped" }, "android"), /open -a Docker/);
  assert.match(missing({ python: { path: ".venv/bin/python", ok: false } }, "self-test"), /Python[^]*-m venv \.venv[^]*requirements\.lock/);
  assert.match(missing({ playwright: false }, "self-test"), /Playwright[^]*npm ci/);
  assert.match(missing({ ffmpeg: false }, "self-test"), /ffmpeg[^]*brew install ffmpeg/);
  assert.match(missing({ iphones: 0 }, "ios", { url: "https://x.example", seed: "s.json" }), /No iPhone[^]*Web Inspector[^]*Remote Automation/);
  assert.match(missing({}, "ios"), /--url/);
  assert.match(missing({}, "ios", { url: "http://127.0.0.1:8796", seed: "s.json" }), /cannot reach/);
  // Whatever serves the site itself builds it first, the Simulator run too.
  assert.match(missing({ playwright: null }, "ios", { simulator: true }), /node_modules[^]*npm ci/);
  // The self-test needs no device.
  assert.deepEqual(diagnose({ ...ready, adb: null, android: [], iphones: 0 }, "self-test").filter((item) => !item.ok), []);
});

test("an address in the evidence loses its query and fragment", () => {
  assert.equal(rules.redact("failed: https://site.example/en/reset?token=abc123#step net::ERR_FAILED", [], ""),
    "failed: https://site.example/en/reset net::ERR_FAILED");
  assert.deepEqual(rules.redact(["outside: http://127.0.0.1:8795/a#key=1", "answered 500: https://site.example?sid=2"], [], ""),
    ["outside: http://127.0.0.1:8795/a", "answered 500: https://site.example"]);
});
