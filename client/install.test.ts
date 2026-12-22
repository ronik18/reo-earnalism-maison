import test from "node:test";
import assert from "node:assert/strict";
import { INSTALL_IOS_TEXT, INSTALL_TEXT, installApp, iosHintVisible } from "./install.ts";

type Listener = (event: unknown) => void;
const SAFARI_IPHONE =
  "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1";
const CHROME_IOS =
  "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/126.0.0.0 Mobile/15E148 Safari/604.1";
const CHROME_ANDROID =
  "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36";
const SAFARI_MAC =
  "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15";

function target() {
  const listeners = new Map<string, Listener[]>();
  return {
    addEventListener(type: string, fn: Listener) {
      listeners.set(type, [...(listeners.get(type) || []), fn]);
    },
    fire(type: string, event: unknown = {}) {
      for (const fn of listeners.get(type) || []) fn(event);
    },
  };
}
function env(opts: { ua?: string; standalone?: boolean; platform?: string; touch?: number } = {}) {
  const button = { hidden: true, textContent: INSTALL_TEXT };
  const hint = { hidden: true, textContent: INSTALL_IOS_TEXT };
  const buttons = [button];
  const hints = [hint];
  const doc = Object.assign(target(), {
    querySelectorAll(selector: string) {
      return selector === "[data-install-app]" ? buttons : selector === "[data-install-ios]" ? hints : [];
    },
  });
  const win = Object.assign(target(), {
    navigator: { userAgent: opts.ua ?? CHROME_ANDROID, platform: opts.platform ?? "", maxTouchPoints: opts.touch ?? 0, standalone: opts.standalone },
    matchMedia: (query: string) => ({ matches: !!opts.standalone && query.includes("standalone") }),
  });
  return { win, doc, button, hint, buttons, hints };
}
function promptEvent() {
  let resolve: (value: { outcome: string }) => void = () => {};
  const userChoice = new Promise<{ outcome: string }>((r) => (resolve = r));
  const calls = { prompt: 0, prevented: 0 };
  return {
    calls,
    finish: (outcome = "accepted") => resolve({ outcome }),
    event: {
      preventDefault: () => void calls.prevented++,
      prompt: async () => void calls.prompt++,
      userChoice,
    },
  };
}
const click = (button: unknown) => ({ target: { closest: (s: string) => (s === "[data-install-app]" ? button : null) } });

test("install: button hidden until beforeinstallprompt", () => {
  const { win, doc, button } = env();
  installApp(win as never, doc as never);
  assert.equal(button.hidden, true);
  const p = promptEvent();
  win.fire("beforeinstallprompt", p.event);
  assert.equal(p.calls.prevented, 1);
  assert.equal(button.hidden, false);
  assert.equal(button.textContent, "Install the app");
});

test("install: tap opens the prompt once and hides the button afterwards", async () => {
  const { win, doc, button } = env();
  installApp(win as never, doc as never);
  const p = promptEvent();
  win.fire("beforeinstallprompt", p.event);
  doc.fire("click", click(button));
  p.finish("dismissed");
  await new Promise((r) => setTimeout(r, 0));
  assert.equal(p.calls.prompt, 1);
  assert.equal(button.hidden, true, "a used prompt cannot be reused, so the button goes away");
});

test("install: second tap while prompt open is ignored", async () => {
  const { win, doc, button } = env();
  installApp(win as never, doc as never);
  const p = promptEvent();
  win.fire("beforeinstallprompt", p.event);
  doc.fire("click", click(button));
  doc.fire("click", click(button));
  doc.fire("click", click(button));
  assert.equal(p.calls.prompt, 1);
  p.finish();
  await new Promise((r) => setTimeout(r, 0));
  doc.fire("click", click(button));
  assert.equal(p.calls.prompt, 1);
});

test("install: appinstalled hides the button", () => {
  const { win, doc, button } = env();
  installApp(win as never, doc as never);
  win.fire("beforeinstallprompt", promptEvent().event);
  assert.equal(button.hidden, false);
  win.fire("appinstalled");
  assert.equal(button.hidden, true);
  win.fire("beforeinstallprompt", promptEvent().event);
  assert.equal(button.hidden, true, "an installed app is not offered again");
});

test("install: a tap with no captured prompt does nothing and never throws", () => {
  const { win, doc, button } = env();
  installApp(win as never, doc as never);
  assert.doesNotThrow(() => doc.fire("click", click(button)));
  assert.doesNotThrow(() => doc.fire("click", { target: null }));
});

test("install: a prompt that throws is swallowed", async () => {
  const { win, doc, button } = env();
  installApp(win as never, doc as never);
  win.fire("beforeinstallprompt", {
    preventDefault() {},
    prompt: async () => {
      throw new Error("not allowed");
    },
    userChoice: new Promise(() => {}),
  });
  doc.fire("click", click(button));
  await new Promise((r) => setTimeout(r, 0));
  assert.equal(button.hidden, true);
});

test("install: ios hint shown only on iOS Safari not standalone", () => {
  assert.equal(iosHintVisible({ userAgent: SAFARI_IPHONE }), true);
  assert.equal(iosHintVisible({ userAgent: SAFARI_IPHONE, standalone: true }), false);
  assert.equal(iosHintVisible({ userAgent: CHROME_IOS }), false);
  assert.equal(iosHintVisible({ userAgent: CHROME_ANDROID }), false);
  assert.equal(iosHintVisible({ userAgent: SAFARI_MAC, platform: "MacIntel", maxTouchPoints: 0 }), false);
  // iPadOS Safari reports a Mac user agent with touch points.
  assert.equal(iosHintVisible({ userAgent: SAFARI_MAC, platform: "MacIntel", maxTouchPoints: 5 }), true);
  const phone = env({ ua: SAFARI_IPHONE });
  installApp(phone.win as never, phone.doc as never);
  assert.equal(phone.hint.hidden, false);
  assert.equal(phone.hint.textContent, "On iPhone, tap Share, then Add to Home Screen.");
  const installed = env({ ua: SAFARI_IPHONE, standalone: true });
  installApp(installed.win as never, installed.doc as never);
  assert.equal(installed.hint.hidden, true);
  const android = env();
  installApp(android.win as never, android.doc as never);
  assert.equal(android.hint.hidden, true);
});

test("install: already running as an installed app offers nothing", () => {
  const { win, doc, button } = env({ standalone: true });
  installApp(win as never, doc as never);
  win.fire("beforeinstallprompt", promptEvent().event);
  assert.equal(button.hidden, true);
});

test("install: a soft navigation re-syncs the new footer", () => {
  const { win, doc, button } = env();
  installApp(win as never, doc as never);
  win.fire("beforeinstallprompt", promptEvent().event);
  button.hidden = true; // the footer was replaced by a page that starts hidden
  win.fire("maison:navigated");
  assert.equal(button.hidden, false);
});

test("install: ios hint reads a real navigator whose fields are prototype getters", () => {
  // In a browser userAgent, platform and maxTouchPoints live on Navigator.prototype, so {...navigator} copies none of them.
  class RealNavigator {
    get userAgent() { return SAFARI_IPHONE; }
    get platform() { return "iPhone"; }
    get maxTouchPoints() { return 5; }
  }
  const { win, doc, hint } = env();
  (win as { navigator: unknown }).navigator = new RealNavigator();
  installApp(win as never, doc as never);
  assert.equal(hint.hidden, false);
});

test("install: every button on the page is revealed, either one opens the prompt, and all hide after install", async () => {
  for (const tapped of [0, 1]) {
    const { win, doc, buttons } = env();
    buttons.push({ hidden: true, textContent: "" });
    installApp(win as never, doc as never);
    const p = promptEvent();
    win.fire("beforeinstallprompt", p.event);
    assert.deepEqual(buttons, Array(2).fill({ hidden: false, textContent: INSTALL_TEXT }));
    doc.fire("click", click(buttons[tapped]));
    doc.fire("click", click(buttons[1 - tapped]));
    assert.equal(p.calls.prompt, 1, "the other button does not open a second prompt");
    win.fire("appinstalled");
    assert.deepEqual(buttons.map((b) => b.hidden), [true, true]);
    p.finish();
    await new Promise((r) => setTimeout(r, 0));
    assert.deepEqual(buttons.map((b) => b.hidden), [true, true]);
  }
});

test("install: every ios hint on the page is revealed", () => {
  const { win, doc, hints } = env({ ua: SAFARI_IPHONE });
  hints.push({ hidden: true, textContent: "" });
  installApp(win as never, doc as never);
  assert.deepEqual(hints, Array(2).fill({ hidden: false, textContent: INSTALL_IOS_TEXT }));
});
