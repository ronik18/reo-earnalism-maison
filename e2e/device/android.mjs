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
import { androidIdentity } from "./rules.mjs";
import { chromiumPage } from "./page.mjs";

const run = promisify(execFile);
const pause = (ms) => new Promise((done) => setTimeout(done, ms));
const PROPS = ["ro.product.manufacturer", "ro.product.model", "ro.build.version.release", "ro.hardware", "ro.build.fingerprint", "ro.kernel.qemu", "ro.boot.qemu"];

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
  const restore = async () => {
    for (const name of ["user_rotation", "accelerometer_rotation"])
      await shell(before[name] === "null" ? `settings delete system ${name}` : `settings put system ${name} ${before[name]}`);
  };
  cleanups.push(restore);
  try {
    return await body(async (turn) => {
      await shell("settings put system accelerometer_rotation 0");
      await shell(`settings put system user_rotation ${turn}`);
    });
  } finally {
    await restore();
    cleanups.splice(cleanups.indexOf(restore), 1);
  }
}

export async function androidDriver({ port, base, index, cleanups, secrets }) {
  const { _android, chromium } = await import("@playwright/test");
  const adbAt = await findAdb();
  const devices = await _android.devices({ omitDriverInstall: true });
  if (!devices.length || (devices.length > 1 && index === undefined)) throw new Error("connect exactly one Android device, or pass --device N");
  const device = devices[index ?? 0];
  cleanups.push(() => Promise.all(devices.map((each) => each.close())));
  const serial = device.serial();
  secrets.push(serial);
  const adb = async (...args) => (await run(adbAt, ["-s", serial, ...args])).stdout.trim();
  const shell = async (command) => (await device.shell(command)).toString();
  const props = Object.fromEntries(await Promise.all(PROPS.map(async (name) => [name, (await shell(`getprop ${name}`)).trim()])));

  // The phone's 127.0.0.1:port is this machine's 127.0.0.1:port for as long as the run lasts.
  await adb("reverse", `tcp:${port}`, `tcp:${port}`);
  cleanups.push(() => adb("reverse", "--remove", `tcp:${port}`));
  const local = await adb("forward", "tcp:0", "localabstract:chrome_devtools_remote");
  cleanups.push(() => adb("forward", "--remove", `tcp:${local}`));
  const browser = await chromium.connectOverCDP(`http://127.0.0.1:${local}`, { noDefaults: true });
  cleanups.push(() => browser.close());
  const page = await browser.contexts()[0].newPage();
  const common = await chromiumPage(page, base);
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
    identity: { ...androidIdentity(props, serial), browser: `Chrome ${browser.version()}` },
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
    screenshot: () => device.screenshot(), // the whole screen: status bar, address bar and keyboard included
  };
}
