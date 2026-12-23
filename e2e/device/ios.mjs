// Safari on an iPhone or iPad (or, with --simulator, the Simulator), with plain WebDriver over HTTP to macOS
// safaridriver. UNVALIDATED: this driver has never run against safaridriver or a device. Only its HTTP client is tested.
import { spawn } from "node:child_process";
import { connect } from "node:net";
import path from "node:path";
import { measureInPage } from "./measure.mjs";
import { iosIdentity } from "./rules.mjs";
import { portFree } from "./site.mjs";

const ELEMENT = "element-6066-11e4-a52e-4f735466cecf";
const pause = (ms) => new Promise((done) => setTimeout(done, ms));

/** The few WebDriver commands the runner uses. */
export function webdriver(endpoint) {
  let session;
  async function send(method, path, body) {
    const response = await fetch(`${endpoint}${path}`, { method, headers: { "content-type": "application/json" }, body: body && JSON.stringify(body) });
    const { value } = await response.json();
    if (!response.ok) throw new Error(`WebDriver ${method} ${path.replace(/session\/[^/]+/, "session/…")}: ${value?.message ?? value?.error ?? response.status}`);
    return value;
  }
  const on = (method, path, body) => send(method, `/session/${session}${path}`, body);
  const find = async (selector) => (await on("POST", "/element", { using: "css selector", value: selector }))[ELEMENT];
  return {
    async open(capabilities) {
      const value = await send("POST", "/session", { capabilities: { alwaysMatch: capabilities } });
      session = value.sessionId;
      return value.capabilities;
    },
    navigate: (url) => on("POST", "/url", { url }),
    back: () => on("POST", "/back", {}),
    execute: (script, argument) => on("POST", "/execute/sync", { script: `return (${script}).apply(null, arguments)`, args: [argument] }),
    click: async (selector) => on("POST", `/element/${await find(selector)}/click`, {}),
    keys: async (selector, text) => on("POST", `/element/${await find(selector)}/value`, { text }),
    screenshot: async () => Buffer.from(await on("GET", "/screenshot"), "base64"),
    close: () => on("DELETE", ""),
  };
}

const listening = (port) => new Promise((done) => {
  const socket = connect(port, "localhost", () => { socket.destroy(); done(true); });
  socket.once("error", () => done(false));
});

/** Starts a driver program and waits for it to listen on `port`, or says why it does not. */
export async function startDriverServer({ command, args, port, timeoutMs = 10000 }) {
  if (!(await portFree(port)) || (await listening(port))) throw new Error(`port ${port} is in use; pass --driver-port`);
  const child = spawn(command, args, { stdio: "ignore" });
  let failed;
  child.once("error", (error) => (failed = `could not be started (${error.code})`));
  child.once("exit", (code, signal) => (failed ??= `stopped (${signal ?? `exit ${code}`})`));
  for (const deadline = Date.now() + timeoutMs; !failed && Date.now() < deadline;) {
    await pause(200);
    if (!failed && (await listening(port))) return child;
  }
  child.kill();
  throw new Error(`${path.basename(command)} ${failed ?? "did not listen in time"}`);
}

/** safaridriver's own words name the devices it saw, so only the reasons known to be harmless are repeated. */
function sessionFailure(message) {
  const reasons = ["Remote Automation", "Web Inspector", "not trusted", "not paired", "locked", "No matching capabilities"]
    .filter((reason) => message.toLowerCase().includes(reason.toLowerCase()));
  return `safaridriver could not open a session${reasons.length ? ` (it mentions: ${reasons.join(", ")})` : ""}. Check the one-time steps in e2e/device/README.md.`;
}

export async function iosDriver({ simulator, driverPort, cleanups, secrets, start = startDriverServer }) {
  // safaridriver listens on this machine only. `sudo safaridriver --enable` must have been run once, by a person.
  const child = await start({ command: "/usr/bin/safaridriver", args: ["-p", String(driverPort)], port: driverPort });
  cleanups.push(() => child.kill());
  const driver = webdriver(`http://localhost:${driverPort}`);
  const capabilities = await driver.open({ browserName: "safari", platformName: "iOS", "safari:useSimulator": simulator })
    .catch((error) => { throw new Error(sessionFailure(error.message)); });
  cleanups.push(() => driver.close());
  secrets.push(capabilities["safari:deviceUDID"], capabilities["safari:deviceName"]);
  const probe = (name, argument) => driver.execute(measureInPage, [name, argument ?? null]);
  const userAgent = await driver.execute(() => navigator.userAgent, null).catch(() => undefined);
  const landscape = async () => {
    const { width, height } = await probe("viewport");
    return width > height;
  };
  const marked = async (selector, scroll) => {
    if (!(await probe("mark", { selector, scroll }))) throw new Error(`nothing to tap at ${selector}`);
    return "[data-device-target]";
  };
  return {
    kind: "ios",
    identity: iosIdentity({ simulator }, capabilities, userAgent),
    keyboard: { real: true, unsure: true }, // whether a WebDriver click opens the keyboard is not known yet
    pairs: [["portrait", "landscape"]],
    completeFaults: false,
    probe,
    async navigate(url) {
      await driver.navigate(url);
      await probe("watch");
    },
    faults: () => probe("faults"),
    fonts: () => probe("fonts"), // Safari does not say which font drew a text
    keyboardShown: async () => null,
    around: (body) => body(),
    /** safaridriver cannot turn the device, so the person is asked to. */
    async shape(name) {
      const wanted = name === "landscape";
      if ((await landscape()) === wanted) return true;
      console.log(`>> Turn the device ${wanted ? "sideways" : "upright"} now (45 seconds).`);
      for (let second = 0; second < 45; second++) {
        await pause(1000);
        if ((await landscape()) === wanted) return true;
      }
      return false;
    },
    async tap(selector) {
      await driver.click(await marked(selector, true));
      await pause(800);
    },
    async type(text) {
      await probe("mark", { selector: ":focus", scroll: false });
      await driver.keys("[data-device-target]", text);
      await pause(800);
    },
    async enter() {
      await probe("mark", { selector: ":focus", scroll: false });
      await driver.keys("[data-device-target]", "\uE007");
    },
    closeKeyboard: null, // only the person can press Done
    back: () => driver.back(),
    screenshot: () => driver.screenshot(), // the page only: no status bar, toolbar or keyboard
  };
}
