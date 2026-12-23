// What counts as a pass, for every driver. Pure functions of what measure.mjs and the drivers report; rules.test.mjs tests them.
// Outcomes: "pass", "fail", "skip" (could not be checked here) and "manual" (a person has to look).

const pass = (detail = "") => ({ outcome: "pass", detail });
const fail = (detail) => ({ outcome: "fail", detail });
const skip = (detail) => ({ outcome: "skip", detail });
const manual = (detail) => ({ outcome: "manual", detail });
const verdict = (problems, ok = "") => (problems.length ? fail(problems.join("; ")) : pass(ok));
const listed = (items) => (items.length > 8 ? [...items.slice(0, 8), `and ${items.length - 8} more`] : items);

export const noSidewaysScroll = ({ overflowPx, cut }) =>
  verdict([...(overflowPx > 0 ? [`the page is ${overflowPx}px too wide`] : []), ...(cut.length ? [`outside the window: ${cut.join(", ")}`] : [])]);

export function safeArea({ viewportFit, safeArea: inset, viewport, bars }) {
  if (viewportFit !== "cover") return skip("no viewport-fit=cover, so the insets read 0 in the page: nothing to measure; look at the notch and home indicator");
  if (!Object.values(inset).some(Boolean)) return skip("every inset reads 0 on this screen: nothing to measure");
  const problems = bars.flatMap((bar) => bar.controls
    .filter((c) => c.x < inset.left - 1 || c.y < inset.top - 1 || c.x + c.width > viewport.width - inset.right + 1 || c.y + c.height > viewport.height - inset.bottom + 1)
    .map((c) => `${c.label} in ${bar.name} reaches into the unsafe area`));
  return verdict(listed(problems));
}

export function barsFit({ viewport, bars }) {
  const problems = bars.filter(({ rect }) => rect.x < -1 || rect.x + rect.width > viewport.width + 1 || rect.y < -1 || rect.y + rect.height > viewport.height + 1)
    .map((bar) => `${bar.name} does not fit in the window`);
  const [mini, tabs] = ["persistent-media", "tt-tabs"].map((name) => bars.find((bar) => bar.name === name));
  if (mini && tabs && mini.rect.y + mini.rect.height > tabs.rect.y + 1) problems.push("the mini player lies over the tab bar");
  return verdict(problems, bars.map((bar) => `${bar.name} ${bar.rect.height}px`).join(", "));
}

/** Bars across the whole window may not take more than half of its height. */
export function roomBetweenBars({ viewport, bars }) {
  const across = bars.filter((bar) => bar.rect.width >= viewport.width * 0.9);
  const taken = across.reduce((sum, bar) => sum + bar.rect.height, 0);
  const detail = `${across.map((bar) => `${bar.name} ${bar.rect.height}px`).join(" + ") || "no bars"} of a ${viewport.height}px window`;
  return taken > viewport.height / 2 ? fail(`${detail}: ${viewport.height - taken}px left for the page`) : pass(detail);
}

/** A phone on its side, where the design leaves the follow strip out (owner, 23 December 2026). */
const sideways = ({ width, height }) => width > height && height <= 500;

/** The bars each page of the design has. The tab bar is for windows narrower than 900px; a reading page has its own bar. */
export function requiredBars(page, viewport) {
  if (page.startsWith("reader")) return ["room-top"];
  return [...(sideways(viewport) ? [] : ["tt-strip"]), ...(viewport.width < 900 && page !== "sample" ? ["tt-tabs"] : []),
    ...(page === "explore-with-mini-player" ? ["persistent-media"] : [])];
}

export function barsPresent({ viewport, bars }, page) {
  const there = bars.map((bar) => bar.name);
  return verdict([
    ...requiredBars(page, viewport).filter((name) => !there.includes(name)).map((name) => `${name} is not there`),
    ...(sideways(viewport) && there.includes("tt-strip") ? ["tt-strip is there on a phone held sideways"] : []),
  ], there.join(", "));
}

export const nothingUnderBars = (covered) => verdict(listed(covered.map(({ target, by }) => `${target} stays under ${by}`)));
export const endClear = ({ hidden }) => verdict(listed(hidden.map(({ text, by }) => `"${text}" at the end of the page is under ${by}`)));

const smallerThan = (controls, size) => [...new Set(controls.filter((c) => !c.inline && (c.width < size - 0.5 || c.height < size - 0.5))
  .map((c) => `${c.label} ${Math.round(c.width)}x${Math.round(c.height)}`))];
const targets = (controls, size) => (controls.length ? verdict(listed(smallerThan(controls, size))) : fail("no controls were found on the page"));
/** WCAG 2.2 AA, success criterion 2.5.8. */
export const targetMinimum = (controls) => targets(controls, 24);
/** The size this design aims at. */
export const targetComfort = (controls) => targets(controls, 44);

export function basicAccessibility({ unnamed, withoutAlt, headings, lang, zoomBlocked, unmarkedBengali }) {
  return verdict([
    ...(unnamed.length ? [`controls without a name: ${unnamed.join(", ")}`] : []),
    ...(withoutAlt.length ? [`images without alt: ${withoutAlt.join(", ")}`] : []),
    ...(headings === 1 ? [] : [`${headings} h1 headings`]),
    ...(lang ? [] : ["the page names no language"]),
    ...(zoomBlocked ? ["pinch zoom is blocked"] : []),
    ...(unmarkedBengali.length ? [`Bengali not marked lang="bn": ${unmarkedBengali.join(", ")}`] : []),
  ]);
}

/** Every sampled text has its font loaded and, where the browser can say which font drew it, drew with the site's own. */
export function fontsUsed({ loaded, samples }, { bengali = false } = {}) {
  if (!samples.length) return fail("no text to look at");
  const problems = [], seen = [];
  if (bengali && !samples.some((sample) => sample.key === "bn" && sample.main)) problems.push("no Bengali text is shown in the page's content");
  for (const { key, stack, platform } of samples) {
    const families = stack.split(",").map((family) => family.trim().replace(/["']/g, ""));
    const wanted = key === "bn" ? families.find((family) => /Bengali/.test(family)) : families[0];
    if (!wanted || !loaded.includes(wanted)) {
      problems.push(`${key}: ${wanted ?? "no Bengali font"} is not loaded (${stack})`);
      continue;
    }
    const drawn = platform && [...platform].sort((a, b) => b.glyphCount - a.glyphCount)[0];
    if (drawn && !drawn.isCustomFont) problems.push(`${key}: drawn with the device's own ${drawn.familyName}, not the site's ${wanted}`);
    else seen.push(`${key}: ${wanted} loaded${drawn ? ` and drawn with ${drawn.familyName}` : " (the browser does not say which font drew it)"}`);
  }
  return verdict(problems, seen.join("; "));
}

// ---- the on-screen keyboard. Heights are the visual viewport's, the part of the page the keyboard leaves in view.
const OPENED = 120;
export function keyboardOpened({ before, after, inputShown, unsure }) {
  if (inputShown === true || before - after >= OPENED) return pass(`the visible height went from ${Math.round(before)}px to ${Math.round(after)}px`);
  const detail = `the visible height stayed at ${Math.round(after)}px of ${Math.round(before)}px`;
  return unsure ? manual(`${detail}; this driver's tap may not open the keyboard: tap the field by hand`) : fail(`no keyboard: ${detail}`);
}
export function focusedVisible(focused) {
  if (!focused) return fail("no field has the focus");
  const { target, rect, visual, coveredBy } = focused;
  if (rect.y < visual.offsetTop - 1 || rect.y + rect.height > visual.offsetTop + visual.height + 1)
    return fail(`${target} at ${rect.y}-${rect.y + rect.height}px is outside the visible ${Math.round(visual.offsetTop)}-${Math.round(visual.offsetTop + visual.height)}px`);
  return coveredBy ? fail(`${target} is under ${coveredBy}`) : pass(`${target} at ${rect.y}px of ${Math.round(visual.height)}px visible`);
}
export function keyboardClosed({ before, after, inputShown, urlBefore, urlAfter }) {
  return verdict([
    ...(inputShown === true || before - after >= OPENED ? ["the keyboard is still up"] : []),
    ...(urlBefore === urlAfter ? [] : [`closing it left the page for ${urlAfter.split(/[?#]/)[0]}`]),
  ]);
}

export function audioAdvances(samples) {
  const [first, last] = [samples[0], samples.at(-1)];
  if (!first || !last) return fail("there is no audio on the page");
  if (first.paused || last.paused) return fail("the audio is paused");
  return last.time - first.time >= 0.3 ? pass(`currentTime ${first.time.toFixed(1)}s to ${last.time.toFixed(1)}s`) : fail(`currentTime stayed at ${last.time.toFixed(1)}s`);
}

// ---- the audiobook's controls. `before` and `after` are what the page's player says; some time passes between them.
const played = (seconds) => `${seconds.toFixed(1)}s`;
/** Back 15 and forward 30: the position has moved by that much, give or take what played while asking. */
export function audioSkipped(before, after, by) {
  if (!before || !after) return fail("there is no audio on the page");
  const moved = after.time - before.time;
  return moved >= by - 2 && moved <= by + 8 ? pass(`${played(before.time)} to ${played(after.time)}`)
    : fail(`asked for ${by > 0 ? "+" : ""}${by}s, went from ${played(before.time)} to ${played(after.time)}`);
}
/** A tap on the scrubber at `fraction` of its width goes to that fraction of the part. */
export function audioScrubbed(before, after, fraction) {
  if (!before || !after || !after.duration) return fail("there is no audio on the page");
  const wanted = after.duration * fraction;
  if (Math.abs(before.time - wanted) <= 10) return fail(`the position was already at ${played(before.time)}, so the tap proves nothing`);
  return after.time >= wanted - 4 && after.time <= wanted + 10 ? pass(`${played(before.time)} to ${played(after.time)}`)
    : fail(`a tap for ${played(wanted)} left the position at ${played(after.time)}`);
}
export function audioPartChanged(before, after) {
  if (!before || !after) return fail("there is no audio on the page");
  return after.part !== before.part && after.src !== before.src && after.time < 15 ? pass(`"${before.part}" to "${after.part}"`)
    : fail(`still ${after.part === before.part ? "the same part" : after.src === before.src ? "the same recording" : "at the old position"} ("${after.part}", ${played(after.time)})`);
}

/** Whether the page shown is the one asked for: "" or what is wrong. `within`: a page under that address will do. */
export function landingProblem({ url, status, design }, asked, { within = false } = {}) {
  const [landed, wanted] = [new URL(url), new URL(asked)];
  // Never the whole address: what is beside the path is no part of the finding, and may hold a secret.
  const at = landed.origin === wanted.origin ? landed.pathname
    : landed.origin === "null" ? `a ${landed.protocol} page` : `${landed.origin}${landed.pathname}`;
  if (landed.origin !== wanted.origin || !(within ? at.startsWith(wanted.pathname) : at === wanted.pathname))
    return `landed on ${at}, not ${wanted.pathname}`;
  for (const [name, value] of wanted.searchParams) if (landed.searchParams.get(name) !== value) return `landed on ${at} without ${name}=${value}`;
  if (status === null || status === undefined) return `the status of ${at} could not be read`;
  if (status >= 400) return `${at} was answered ${status}`;
  return design ? "" : `${at} is not served in the new design`;
}

/** `complete`: the driver sees everything from the start of the load. One that does not can fail a page but never pass it. */
export function noFaults(faults, complete) {
  if (faults.length) return fail(listed([...new Set(faults)]).join("; "));
  return complete ? pass() : skip("this driver cannot read the console; only errors after the page had loaded would be seen");
}

// ---- which device, and what may be written about it
// "physical" needs every part proven. What is not proven is "unconfirmed" where nothing says it is emulated; neither is
// evidence from a physical device.
const EMULATOR_HARDWARE = /goldfish|ranchu|vbox|cutf|cuttlefish|^(redroid|android_x86)/i;
const EMULATOR_NAME = /sdk_|google_sdk|emulator|android sdk built for|generic|genymotion|vbox|cuttlefish|redroid|waydroid|subsystem for android/i;
/** What a phone always says about itself. */
const DESCRIBED = ["ro.hardware", "ro.product.model", "ro.product.manufacturer", "ro.build.fingerprint", "ro.build.characteristics"];
/** Something was said: not nothing, "unknown", or adb's question marks. */
const known = (value) => typeof value === "string" && !/^\s*(unknown|\?*)\s*$/i.test(value);
/** A serial number of a cabled device: a device reached over the network is listed by its address or mDNS name. */
const cabled = (serial) => known(serial) && !serial.includes(":") && !serial.includes("._");
const headless = (userAgent) => /headless/i.test(userAgent ?? "");
/** Chrome on Android names its package to the debugger; a desktop or headless browser behind the forward does not. */
const phonesChrome = ({ package: name, userAgent }) => name === "com.android.chrome" && /Android/.test(userAgent ?? "");
const identityOf = (facts, emulated, proven) => ({ ...facts, physical: !emulated && proven, ...(!emulated && !proven && { unconfirmed: true }) });

/** `props` are getprop values, `chrome` what the browser behind the forward says it is: its `package` and `userAgent`. */
export function androidIdentity(props, serial, chrome = {}) {
  const emulated = EMULATOR_HARDWARE.test(props["ro.hardware"] ?? "") || props["ro.kernel.qemu"] === "1" || props["ro.boot.qemu"] === "1"
    || String(serial).startsWith("emulator-") || /emulator/i.test(props["ro.build.characteristics"] ?? "") || headless(chrome.userAgent)
    || EMULATOR_NAME.test(`${props["ro.product.manufacturer"]} ${props["ro.product.model"]} ${props["ro.build.fingerprint"]}`);
  const proven = DESCRIBED.every((name) => known(props[name])) && ["ro.kernel.qemu", "ro.boot.qemu"].every((name) => ["", "0"].includes(props[name]))
    && cabled(serial) && phonesChrome(chrome);
  return identityOf({ model: `${props["ro.product.manufacturer"] ?? ""} ${props["ro.product.model"] ?? "Android device"}`.trim(),
    os: `Android ${props["ro.build.version.release"] ?? "?"}` }, emulated, proven);
}
/** Only these fields of safaridriver's answer are kept: it also sends the device's name and UDID. An iPhone is proven only
 * by the driver saying it is no simulator and the browser saying it is an iPhone. */
export function iosIdentity({ simulator }, capabilities, userAgent) {
  const emulated = simulator || capabilities["safari:useSimulator"] === true || /simulator/i.test(capabilities["safari:deviceName"] ?? "") || headless(userAgent);
  const proven = /^ios$/i.test(capabilities.platformName ?? "") && capabilities["safari:useSimulator"] === false && /\(iPhone;/.test(userAgent ?? "");
  return identityOf({ model: capabilities["safari:deviceType"] ?? "iOS device", os: `iOS ${capabilities["safari:platformVersion"] ?? capabilities["safari:platformBuildVersion"] ?? "?"}`,
    browser: `Safari ${capabilities.browserVersion ?? "?"}` }, emulated, proven);
}
export const evidenceTitle = ({ physical, unconfirmed, model }) =>
  physical ? `Physical device run: ${model}` : `${unconfirmed ? "UNCONFIRMED" : "EMULATED"} (not evidence from a physical device): ${model}`;

/** The revision the site under test runs: this checkout's when the run serves the site itself. Of a site someone else
 * serves it is unknown unless given. */
export const servedRevision = ({ external, given, checkout }) => (external ? given || "unknown" : checkout);
/** What --revision may be: a commit's hash, or "unknown". It is written into the evidence as it is given. */
export const revisionAllowed = (given) => given === undefined || given === "unknown" || /^[0-9a-f]{7,40}$/i.test(given);
/** The address of the site, without credentials, query or fragment. */
export function siteAddress(address) {
  const { origin, pathname } = new URL(address);
  return `${origin}${pathname}`;
}

// The shapes of an Apple device's UDID. A Simulator's is a UUID with capital letters; the site's own identifiers have none.
const UDIDS = [/\b[0-9A-Fa-f]{8}-[0-9A-Fa-f]{16}\b/g, /\b[0-9a-f]{40}\b(?!\.)/g, /\b(?=[0-9-]*[A-F])[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}\b/g];
/** Takes serial numbers, UDIDs, the names in `secrets`, home folders, and the credentials and queries of addresses, out of anything about to
 * be written or printed. */
export function redact(value, secrets, home) {
  if (typeof value === "string") {
    let text = secrets.filter(Boolean).reduce((done, secret) => done.replaceAll(secret, "[device]"), value);
    for (const shape of UDIDS) text = text.replace(shape, "[device]");
    if (home && home.length > 1) text = text.replaceAll(home, "~");
    // Addresses lose their user name, query and fragment, any of which may hold a secret.
    return text.replace(/\/(Users|home)\/[^/\\\s"':]+/g, "~").replace(/\b(https?:\/\/)[^/\s"'<>]*@/gi, "$1")
      .replace(/\b(https?:\/\/[^\s"'<>?#]*)[?#][^\s"'<>]*/gi, "$1");
  }
  if (Array.isArray(value)) return value.map((item) => redact(item, secrets, home));
  if (value && typeof value === "object") return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, redact(item, secrets, home)]));
  return value;
}

/** What is written as evidence.json. The revision is git's own, and has the shape of an old iPhone's UDID. */
export const sanitizeEvidence = (evidence, secrets, home) => ({ ...redact(evidence, secrets, home), revision: evidence.revision });

export function summarize(results) {
  const counts = { pass: 0, fail: 0, skip: 0, manual: 0 };
  for (const { outcome } of results) counts[outcome] += 1;
  return counts;
}
