// The self-test: the same checks in a local headless Chromium with phone-sized windows. EMULATED. It has no on-screen
// keyboard, notch, home indicator or browser toolbar, and says nothing about a physical device.
import { chromiumPage } from "./page.mjs";

const PHONES = [[360, 740], [390, 844], [430, 932]];
const pause = (ms) => new Promise((done) => setTimeout(done, ms));

export async function emulatedDriver({ base, cleanups, sizes }) {
  const { chromium } = await import("@playwright/test");
  // Signals are the runner's to handle: Playwright's own handler would leave before everything is put back.
  const browser = await chromium.launch({ handleSIGINT: false, handleSIGTERM: false, handleSIGHUP: false });
  cleanups.push(() => browser.close());
  const phones = PHONES.filter(([width]) => !sizes || sizes.includes(width));
  const context = await browser.newContext({ viewport: { width: phones[0][0], height: phones[0][1] }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  const page = await context.newPage();
  const common = await chromiumPage(page, base);
  const target = async (selector, scroll = true) => {
    if (!(await common.probe("mark", { selector, scroll }))) throw new Error(`nothing to tap at ${selector}`);
    return page.locator("[data-device-target]");
  };
  let shape;
  const resize = (height) => page.setViewportSize({ width: shape[0], height });
  return {
    ...common,
    kind: "emulated",
    identity: { model: `headless Chromium with ${phones.map((size) => size.join("x")).join(", ")} windows`, os: `${process.platform} (the machine running the runner)`,
      browser: `Chromium ${browser.version()}`, physical: false },
    keyboard: { real: false },
    pairs: phones.map(([width, height]) => [`${width}x${height}`, `${height}x${width}`]),
    keyboardShown: async () => null,
    around: (body) => body(),
    async shape(name) {
      shape = name.split("x").map(Number);
      await resize(shape[1]);
      await pause(300);
      return true;
    },
    /** Stands in for a keyboard: the window loses the height a keyboard would take. */
    async shortWindow(on) {
      await resize(on ? shape[1] - (shape[1] > shape[0] ? 320 : 180) : shape[1]);
      await pause(300);
    },
    async tap(selector) {
      const element = await target(selector);
      await element.tap({ timeout: 5000 }).catch((error) => {
        const why = /(<[^\n]*intercepts pointer events|element is (not|outside)[^\n]*)/.exec(error.message)?.[1];
        throw new Error(`cannot tap ${selector}: ${why ?? "it did not become tappable"}`);
      });
      await pause(300);
    },
    type: (text) => page.keyboard.type(text),
    enter: () => page.keyboard.press("Enter"),
    closeKeyboard: null,
    back: () => page.goBack(),
    screenshot: () => page.screenshot(),
  };
}
