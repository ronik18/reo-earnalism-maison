// Says what a run would be missing, and the command or tap that fixes it. It changes nothing and runs none of those:
// it only asks (asking adb for its devices starts adb's own local server).
//   node e2e/device/preflight.mjs android|ios|self-test [--device N] [--simulator --url URL --seed FILE]
import { execFile } from "node:child_process";
import { existsSync, realpathSync } from "node:fs";
import { statfs } from "node:fs/promises";
import { connect } from "node:net";
import { fileURLToPath } from "node:url";
import { promisify, parseArgs } from "node:util";
import { adbDevices, findAdb, readScreen } from "./android.mjs";
import { DEFAULT_PG, ROOT, defaultPython } from "./site.mjs";

const run = promisify(execFile);
const DOCKER_POSTGRES = "docker run -d --rm --name maison-device-pg -p 127.0.0.1:55433:5432 -e POSTGRES_USER=maison -e POSTGRES_DB=maison "
  + "-e POSTGRES_HOST_AUTH_METHOD=trust postgres:18-alpine";
const IPHONE = "connect it by USB, unlock it and tap Trust; on it: Settings > Apps > Safari > Advanced, turn on Web Inspector and Remote Automation; "
  + "on the Mac, once: sudo safaridriver --enable";
const ANDROID = "on the phone: Settings > About phone, tap Build number seven times; Settings > System > Developer options, turn on USB debugging; "
  + "then plug it in by USB";

export function diagnose(facts, platform, options = {}) {
  const items = [];
  const need = (ok, what, fix) => items.push({ what, ok: Boolean(ok), fix: ok ? "" : fix });
  const local = platform !== "ios" || options.simulator; // does this run serve the site itself?
  need(Number(/^v(\d+)/.exec(facts.node)?.[1]) >= 22, "Node 22 or later", "brew install node@24");
  if (local) {
    need(facts.playwright, "Playwright and the build tools (node_modules)", "in the repository: npm ci");
    if (platform === "self-test") need(facts.chromium !== false, "Playwright's Chromium", "npx playwright install chromium");
    need(facts.python.ok, `Python environment with Django at ${facts.python.path}`, "in the repository: python3.12 -m venv .venv && .venv/bin/pip install -r requirements.lock");
    need(facts.ffmpeg, "ffmpeg (the seed makes its synthetic audio with it)", "brew install ffmpeg");
    need(facts.postgres, "PostgreSQL on 127.0.0.1", facts.docker === "running" ? DOCKER_POSTGRES
      : facts.docker === "stopped" ? `open -a Docker, and when it is up: ${DOCKER_POSTGRES}` : `install Docker Desktop, then: ${DOCKER_POSTGRES}`);
    need(facts.freeGb >= 1, "1 GB of free disk", "free some disk space");
  }
  if (platform === "android") {
    need(facts.adb, "adb (Android platform tools)", "brew install --cask android-platform-tools");
    const listed = facts.android ?? [];
    let phones = listed;
    if (!listed.length) need(false, facts.adb ? "No Android device is connected" : "An Android device (it cannot be looked for without adb)", ANDROID);
    else if (options.device !== undefined) {
      phones = listed.filter((_, number) => String(number) === options.device);
      if (!phones.length) need(false, `There is no device number ${options.device}`, `adb lists ${listed.length}: pass --device 0 to ${listed.length - 1}`);
    } else if (listed.length > 1) {
      need(false, "More than one Android device or emulator", "unplug all but the one to test, or pass --device N (0 is the first)");
      phones = [];
    }
    for (const phone of phones) {
      if (phone.state !== "device") {
        need(false, phone.state === "unauthorized" ? "USB debugging is not authorised for this computer" : `The device is ${phone.state}`,
          "unlock the phone and tap Allow on \"Allow USB debugging?\"; if nothing is asked, unplug it and plug it in again");
        continue;
      }
      need(phone.screen === "ready", `The phone's screen is ${phone.screen === "ready" ? "unlocked" : "locked or off"}`, "Unlock the phone and keep the screen on during the run");
      need(phone.chrome, "Chrome on the phone", "install Chrome from the Play Store");
      if (phone.chrome) need(phone.chromeOpen, phone.chromeOpen ? "Chrome is open" : "Chrome is not open on the phone", "open Chrome on the phone and leave it in front");
    }
  }
  if (platform === "ios") {
    need(facts.mac, "macOS (safaridriver)", "run the iOS checks on a Mac");
    if (facts.mac) need(facts.safaridriver, "/usr/bin/safaridriver", "it comes with macOS; update macOS or Safari");
    if (!options.simulator) {
      need(facts.iphones > 0, facts.iphones > 0 ? "An iPhone or iPad" : "No iPhone or iPad found", IPHONE);
      need(options.url, "The address of the site under test", "pass --url (an address the device can reach; nothing here binds beyond 127.0.0.1)");
      need(options.seed, "The seed of that site (accounts and addresses)", "pass --seed with the file the seed wrote (TT_PAGES_SEED_OUT)");
      if (options.url) need(!/^https?:\/\/(127\.|localhost|\[::1\])/.test(options.url), "An address an iPhone can reach",
        "an iPhone cannot reach the Mac's loopback address; serving it another way needs the owner's approval");
    }
  }
  return items;
}

const output = async (command, args, options) => (await run(command, args, { timeout: 20000, ...options })).stdout;
const works = (command, args) => output(command, args).then(() => true, () => false);
const reachable = (port) => new Promise((done) => {
  const socket = connect(port, "127.0.0.1", () => { socket.destroy(); done(true); });
  socket.once("error", () => done(false));
  socket.setTimeout(3000, () => { socket.destroy(); done(false); });
});

async function androidDevices(adb) {
  if (!adb) return [];
  return Promise.all((await adbDevices(adb)).map(async ({ serial, state }) => {
    if (state !== "device") return { state };
    const shell = (command) => output(adb, ["-s", serial, "shell", command]).catch(() => "");
    return { state, screen: readScreen(await shell("dumpsys power | grep mWakefulness="), await shell("dumpsys window | grep Lockscreen=")),
      chrome: (await shell("pm path com.android.chrome")).includes("package:"), chromeOpen: (await shell("cat /proc/net/unix")).includes("chrome_devtools_remote") };
  }));
}

/** Connected iPhones and iPads. Only counted: their names and UDIDs are not kept. */
async function iphones() {
  const xcode = "/Applications/Xcode.app/Contents/Developer";
  try {
    // DEVELOPER_DIR is set for this one command; xcode-select is left as it is.
    const list = await output("xcrun", ["xctrace", "list", "devices"], { env: { ...process.env, ...(existsSync(xcode) && { DEVELOPER_DIR: xcode }) } });
    const connected = list.split("== Devices ==")[1]?.split("\n==")[0] ?? "";
    return connected.split("\n").filter((line) => /\(\d+(\.\d+)*\) \([0-9A-Fa-f-]{20,}\)\s*$/.test(line)).length;
  } catch {
    return 0;
  }
}

export async function gather(platform) {
  const python = defaultPython(), pg = new URL(process.env.TT_PAGES_PG ?? DEFAULT_PG);
  let playwright = null;
  try {
    playwright = await import("@playwright/test");
  } catch { /* not installed */ }
  const disk = await statfs(ROOT);
  const adb = platform === "android" ? await findAdb() : null;
  return {
    node: process.version,
    playwright: Boolean(playwright),
    chromium: Boolean(playwright && existsSync(playwright.chromium.executablePath())),
    python: { path: python, ok: await works(python, ["-c", "import django, psycopg"]) },
    ffmpeg: await works("ffmpeg", ["-version"]),
    postgres: await reachable(Number(pg.port)),
    docker: await output("docker", ["info"]).then(() => "running", (error) => (error.code === "ENOENT" ? "missing" : "stopped")),
    freeGb: (disk.bavail * disk.bsize) / 1e9,
    adb,
    android: await androidDevices(adb),
    mac: process.platform === "darwin",
    safaridriver: existsSync("/usr/bin/safaridriver"),
    iphones: platform === "ios" && process.platform === "darwin" ? await iphones() : 0,
  };
}

/** Prints the list and answers whether the run can go ahead. */
export async function preflight(platform, options) {
  const items = diagnose(await gather(platform), platform, options);
  for (const item of items) console.log(`${item.ok ? "ok     " : "MISSING"} ${item.what}${item.ok ? "" : `\n        -> ${item.fix}`}`);
  return items.every((item) => item.ok);
}

export function cliOptions(argv) {
  const { values, positionals } = parseArgs({ args: argv, allowPositionals: true,
    options: { simulator: { type: "boolean" }, url: { type: "string" }, seed: { type: "string" }, device: { type: "string" } } });
  return { platform: positionals[0], options: { ...values } };
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { platform, options } = cliOptions(process.argv.slice(2));
  if (!["android", "ios", "self-test"].includes(platform)) {
    console.error("usage: node e2e/device/preflight.mjs android|ios|self-test");
    process.exit(2);
  }
  process.exitCode = (await preflight(platform, options)) ? 0 : 1;
}
