// An Android phone with USB debugging, through Playwright's _android API and adb. NOT YET RUN AGAINST A PHONE.
//
// Chrome is driven over its DevTools socket (adb forward), not with device.launchBrowser(): that one needs a flag set in
// chrome://flags and force-stops Chrome. omitDriverInstall keeps Playwright from installing its helper apps. Taps,
// typing and the back key are adb's, so the real keyboard opens. The only settings changed are the two rotation settings,
// read first and put back.
import { execFile } from "node:child_process";
import { existsSync } from "node:fs";
import { homedir } from "node:os";
import { promisify } from "node:util";
import { detached } from "./lifecycle.mjs";
import { chromiumPage } from "./page.mjs";
import { androidIdentity } from "./rules.mjs";

const run = promisify(execFile);
const pause = (ms) => new Promise((done) => setTimeout(done, ms));
const PROPS = ["ro.product.manufacturer", "ro.product.model", "ro.build.version.release", "ro.hardware", "ro.build.fingerprint", "ro.build.characteristics",
  "ro.kernel.qemu", "ro.boot.qemu"];

/** adb on the PATH, or where Android Studio puts it; null if there is none. */
export async function findAdb() {
  for (const adb of ["adb", `${homedir()}/Library/Android/sdk/platform-tools/adb`]) {
    if (adb !== "adb" && !existsSync(adb)) continue;
    try {
      await run(adb, ["version"]);
      return adb;
    } catch { /* not there */ }
  }
  return null;
}

/** What `adb devices` lists, in its order: that order is what --device counts. */
export async function adbDevices(adb) {
  const { stdout } = await run(adb, ["devices"], { timeout: 20000 });
  return stdout.split("\n").slice(1).map((line) => line.trim().split(/\s+/)).filter((parts) => parts.length >= 2).map(([serial, state]) => ({ serial, state }));
}

/** What the browser behind the forward says it is: the package it names to the debugger, and what its page reads as the
 * user agent. What cannot be read is left out, and proves nothing. */
export async function chromeBehind(endpoint, page) {
  const version = await fetch(`${endpoint}/json/version`).then((response) => response.json()).catch(() => ({}));
  return { package: version["Android-Package"], userAgent: await page.evaluate(() => navigator.userAgent).catch(() => undefined) };
}

export function chooseSerial(serials, index) {
  if (!serials.length) throw new Error("connect an Android device: adb lists none");
  if (index === undefined) {
    if (serials.length > 1) throw new Error("more than one device is connected: pass --device N (0 is the first)");
    return serials[0];
  }
  if (!Number.isInteger(index) || index < 0 || index >= serials.length) throw new Error(`there is no device number ${index}: adb lists ${serials.length}`);
  return serials[index];
}

/** Text for `adb shell input text`, which types with key events: spaces are written %s, and the phone's shell must not read it. */
export function inputText(text) {
  if (!/^[\x20-\x7e]*$/.test(text)) throw new Error("adb can only type ASCII text");
  return `'${text.replaceAll(" ", "%s").replaceAll("'", "'\\''")}'`;
}

/** From one tap whose place in the page is known, where any other place in the page is on the screen. */
export const toScreen = ({ screen, client, scale }, point) => ({
  x: Math.round(screen.x + (point.x - client.x) * scale),
  y: Math.round(screen.y + (point.y - client.y) * scale),
});

/** Which listed phone the run drives. --device counts everything adb lists; only one that has allowed this computer will do. */
export function choosePhone(devices, index) {
  const serial = chooseSerial(devices.map((each) => each.serial), index);
  if (devices.find((each) => each.serial === serial).state !== "device")
    throw new Error("the phone has not allowed USB debugging for this computer: unlock it and tap Allow");
  return serial;
}

/** Opens this run's own tunnels to the one named phone and connects to its Chrome through them and nothing else: the
 * phone's 127.0.0.1:port is this machine's, and a new local port leads to that phone's Chrome. `adb` answers what adb
 * prints; `undo` removes a tunnel, out of reach of a Ctrl-C. */
export async function reachChrome({ adb, undo, connect, serial, port, cleanups }) {
  await adb("-s", serial, "reverse", `tcp:${port}`, `tcp:${port}`);
  cleanups.push(() => undo("-s", serial, "reverse", "--remove", `tcp:${port}`));
  const local = (await adb("-s", serial, "forward", "tcp:0", "localabstract:chrome_devtools_remote")).trim();
  if (!Number(local)) throw new Error("adb did not say which port it forwarded");
  cleanups.push(() => undo("-s", serial, "forward", "--remove", `tcp:${local}`));
  const endpoint = `http://127.0.0.1:${local}`;
  const browser = await connect(endpoint);
  cleanups.push(() => browser.close());
  return { browser, endpoint };
}

export function readScreen(power, window) {
  if (!/mWakefulness=Awake/.test(power)) return "asleep";
  return /m(Dreaming|Showing)Lockscreen=true/.test(window) ? "locked" : "ready";
}

/** Runs `body(turn)` and puts the two rotation settings back as they were, whatever happens. `cleanups` is for an interrupt. */
export async function withRotationRestored(shell, cleanups, body) {
  const before = {};
  for (const name of ["accelerometer_rotation", "user_rotation"]) {
    const value = (await shell(`settings get system ${name}`)).trim();
    if (!/^(null|[0-3])$/.test(value)) throw new Error(`the phone's rotation setting ${name} could not be read; nothing was changed`);
    before[name] = value;
  }
  let restoring, turning = Promise.resolve();
  const refuse = () => {
    if (restoring || cleanups.stopping) throw new Error("the run is being stopped; the phone is not turned");
  };
  const restore = () => (restoring ??= (async () => {
    await turning.catch(() => {}); // a turn under way is let finish, and is then undone
    const errors = [];
    // Each is tried even if the other fails: auto-rotate above all must not be left off.
    for (const name of ["user_rotation", "accelerometer_rotation"])
      await shell(before[name] === "null" ? `settings delete system ${name}` : `settings put system ${name} ${before[name]}`).catch((error) => errors.push(error));
    if (errors.length) throw errors[0];
  })());
  cleanups.push(restore);
  try {
    return await body(async (turn) => {
      refuse();
      await (turning = (async () => {
        await shell("settings put system accelerometer_rotation 0");
        refuse();
        await shell(`settings put system user_rotation ${turn}`);
      })());
    });
  } finally {
    await restore();
    if (cleanups.includes(restore)) cleanups.splice(cleanups.indexOf(restore), 1);
  }
}

export async function androidDriver({ port, base, index, cleanups, secrets }) {
  const { _android, chromium } = await import("@playwright/test");
  const adbAt = await findAdb();
  if (!adbAt) throw new Error("adb is not installed");
  // Serial numbers are known before anything that could put one in an error message.
  const listed = await adbDevices(adbAt);
  secrets.push(...listed.map((entry) => entry.serial));
  const serial = choosePhone(listed, index);
  const devices = await _android.devices({ omitDriverInstall: true });
  cleanups.push(() => Promise.all(devices.map((each) => each.close())));
  const device = devices.find((each) => each.serial() === serial);
  if (!device) throw new Error("Playwright does not see the device adb lists; unlock it and allow USB debugging");
  const shell = async (command) => (await device.shell(command)).toString();
  const props = Object.fromEntries(await Promise.all(PROPS.map(async (name) => [name, (await shell(`getprop ${name}`)).trim()])));

  // The tunnels last as long as the run does.
  const { browser, endpoint } = await reachChrome({ serial, port, cleanups,
    adb: async (...args) => (await run(adbAt, args)).stdout,
    undo: (...args) => detached(adbAt, args),
    connect: (address) => chromium.connectOverCDP(address, { noDefaults: true }) });
  const page = await browser.contexts()[0].newPage();
  const common = await chromiumPage(page, base);
  const chrome = await chromeBehind(endpoint, page);
  /** Removes what the run put in the phone's Chrome for this loopback address, and nothing else. */
  const forget = async () => {
    const { cookies } = await common.session.send("Network.getCookies", { urls: [`${base}/`] });
    for (const { name } of cookies.filter((cookie) => cookie.name.startsWith("maison_local_")))
      await common.session.send("Network.deleteCookies", { name, url: `${base}/` });
    await common.session.send("Storage.clearDataForOrigin", { origin: base, storageTypes: "all" });
  };
  await forget();
  cleanups.push(async () => { await forget(); await page.close(); });

  const keyboardShown = async () => {
    const found = /mInputShown=(true|false)/.exec(await shell("dumpsys input_method | grep mInputShown"));
    return found ? found[1] === "true" : null;
  };
  const centre = (box) => ({ x: box.x + box.width / 2, y: box.y + box.height / 2 });
  /** The back key, only with the keyboard up: otherwise it would leave the page. */
  const closeKeyboard = async () => {
    if (await keyboardShown()) await shell("input keyevent 4");
    await pause(1000);
  };
  /** A tap on a known place of the screen, to learn where the page lies on it: Chrome's address bar moves. */
  async function calibrate() {
    const view = await common.probe("viewport");
    const screen = { x: Math.round((view.screen.width * view.dpr) / 2), y: Math.round(view.screen.height * view.dpr * 0.3) };
    // A second try: the first tap may only have closed something of Chrome's, such as its offer to save a password.
    for (let attempt = 0; attempt < 2; attempt++) {
      await common.probe("catch-tap");
      await shell(`input tap ${screen.x} ${screen.y}`);
      await pause(500);
      const client = await common.probe("caught-tap");
      if (client) return { screen, client, scale: view.dpr * view.visual.scale };
    }
    throw new Error("a tap did not reach the page: something of Chrome's or Android's is over it, or the screen is locked");
  }

  let turn;
  return {
    ...common,
    kind: "android",
    identity: { ...androidIdentity(props, serial, chrome), browser: `Chrome ${browser.version()}` },
    keyboard: { real: true },
    pairs: [["portrait", "landscape"]],
    keyboardShown,
    /** Everything is run inside this, so that the rotation settings are put back. */
    around: (body) => withRotationRestored(shell, cleanups, (turning) => { turn = turning; return body(); }),
    async shape(name) {
      // 0 is a phone's upright position but a tablet's sideways one, so look at what the page got.
      for (const rotation of name === "portrait" ? [0, 1] : [1, 0]) {
        await turn(rotation);
        await pause(1500);
        const { width, height } = await common.probe("viewport");
        if ((width > height) === (name === "landscape")) return true;
      }
      return false;
    },
    async tap(selector) {
      await closeKeyboard(); // with it up, the thing to tap may lie under it
      if (!(await common.probe("mark", { selector, scroll: true }))) throw new Error(`nothing to tap at ${selector}`);
      await pause(400);
      const calibration = await calibrate();
      const point = toScreen(calibration, centre(await common.probe("mark", { selector, scroll: false })));
      await shell(`input tap ${point.x} ${point.y}`);
      await pause(600);
    },
    async type(text) {
      await shell(`input text ${inputText(text)}`);
      await pause(800);
    },
    async enter() {
      await shell("input keyevent 66");
    },
    closeKeyboard,
    async back() {
      await shell("input keyevent 4");
      await pause(600);
    },
    screenshot: () => page.screenshot(), // the page only
    screen: () => device.screenshot(), // the whole screen, keyboard and bars included: only where the keyboard must be seen
  };
}
