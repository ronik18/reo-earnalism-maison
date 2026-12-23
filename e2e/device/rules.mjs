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
  if (viewportFit !== "cover") return pass("no viewport-fit=cover, so the browser itself keeps the page clear of the notch and the home indicator");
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

export const nothingUnderBars = (covered) => verdict(listed(covered.map(({ target, by }) => `${target} stays under ${by}`)));
export const endClear = ({ hidden }) => verdict(listed(hidden.map(({ text, by }) => `"${text}" at the end of the page is under ${by}`)));

const smallerThan = (controls, size) => [...new Set(controls.filter((c) => !c.inline && (c.width < size - 0.5 || c.height < size - 0.5))
  .map((c) => `${c.label} ${Math.round(c.width)}x${Math.round(c.height)}`))];
/** WCAG 2.2 AA, success criterion 2.5.8. */
export const targetMinimum = (controls) => verdict(listed(smallerThan(controls, 24)));
/** The size this design aims at. */
export const targetComfort = (controls) => verdict(listed(smallerThan(controls, 44)));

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
export function fontsUsed({ loaded, samples }) {
  if (!samples.length) return skip("no text to look at");
  const problems = [], seen = [];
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
    ...(urlBefore === urlAfter ? [] : [`closing it left the page for ${urlAfter}`]),
  ]);
}

export function audioAdvances(samples) {
  const [first, last] = [samples[0], samples.at(-1)];
  if (!first || !last) return fail("there is no audio on the page");
  if (first.paused || last.paused) return fail("the audio is paused");
  return last.time - first.time >= 0.3 ? pass(`currentTime ${first.time.toFixed(1)}s to ${last.time.toFixed(1)}s`) : fail(`currentTime stayed at ${last.time.toFixed(1)}s`);
}

/** `complete`: the driver sees everything from the start of the load. One that does not can fail a page but never pass it. */
export function noFaults(faults, complete) {
  if (faults.length) return fail(listed([...new Set(faults)]).join("; "));
  return complete ? pass() : skip("this driver cannot read the console; only errors after the page had loaded would be seen");
}

// ---- which device, and what may be written about it
const EMULATOR_HARDWARE = /^(goldfish|ranchu|vbox86|cutf)|cuttlefish/i;
const EMULATOR_NAME = /sdk_|google_sdk|emulator|android sdk built for|generic|vbox|cuttlefish/i;
/** `props` are getprop values. Physical only when the phone names its hardware and nothing says it is emulated. */
export function androidIdentity(props, serial) {
  const hardware = props["ro.hardware"] ?? "";
  const physical = Boolean(hardware) && !EMULATOR_HARDWARE.test(hardware) && props["ro.kernel.qemu"] !== "1" && props["ro.boot.qemu"] !== "1"
    && !serial.startsWith("emulator-") && !EMULATOR_NAME.test(`${props["ro.product.model"]} ${props["ro.build.fingerprint"]}`);
  return { model: `${props["ro.product.manufacturer"] ?? ""} ${props["ro.product.model"] ?? "Android device"}`.trim(), os: `Android ${props["ro.build.version.release"] ?? "?"}`, physical };
}
/** Only these fields of safaridriver's answer are kept: it also sends the device's name and UDID. */
export function iosIdentity({ simulator }, capabilities) {
  const physical = !simulator && /^ios$/i.test(capabilities.platformName ?? "") && capabilities["safari:useSimulator"] !== true
    && !/simulator/i.test(capabilities["safari:deviceName"] ?? "");
  return { model: capabilities["safari:deviceType"] ?? "iOS device", os: `iOS ${capabilities["safari:platformVersion"] ?? capabilities["safari:platformBuildVersion"] ?? "?"}`,
    browser: `Safari ${capabilities.browserVersion ?? "?"}`, physical };
}
export const evidenceTitle = ({ physical, model }) =>
  physical ? `Physical device run: ${model}` : `EMULATED (not evidence from a physical device): ${model}`;

/** Takes serial numbers and UDIDs out of anything that is about to be written or printed. */
export function redact(value, secrets) {
  if (typeof value === "string") return secrets.filter(Boolean).reduce((text, secret) => text.replaceAll(secret, "[device]"), value);
  if (Array.isArray(value)) return value.map((item) => redact(item, secrets));
  if (value && typeof value === "object") return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, redact(item, secrets)]));
  return value;
}

export function summarize(results) {
  const counts = { pass: 0, fail: 0, skip: 0, manual: 0 };
  for (const { outcome } of results) counts[outcome] += 1;
  return counts;
}
