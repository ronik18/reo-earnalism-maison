// The runner. See README.md.
//   node e2e/device/run.mjs android|ios|self-test [--out DIR] [--port N] [--device N] [--sizes 360,390]
//   node e2e/device/run.mjs ios --url URL --seed FILE [--revision SHA] | ios --simulator
import { execFile } from "node:child_process";
import { mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { homedir, tmpdir } from "node:os";
import path from "node:path";
import { parseArgs, promisify } from "node:util";
import { androidDriver } from "./android.mjs";
import { MANUAL, runChecks } from "./checks.mjs";
import { emulatedDriver } from "./emulated.mjs";
import { iosDriver } from "./ios.mjs";
import { onSignals, prepareEvidence, runCleanups } from "./lifecycle.mjs";
import { preflight } from "./preflight.mjs";
import { evidenceTitle, redact, revisionAllowed, sanitizeEvidence, servedRevision, siteAddress, summarize } from "./rules.mjs";
import { ROOT, startSite } from "./site.mjs";

const { values, positionals: [platform] } = parseArgs({ allowPositionals: true, options: {
  out: { type: "string" }, port: { type: "string", default: "8796" }, device: { type: "string" }, sizes: { type: "string" },
  url: { type: "string" }, seed: { type: "string" }, simulator: { type: "boolean" }, "driver-port": { type: "string", default: "4444" },
  revision: { type: "string" } } });
const drivers = { android: androidDriver, ios: iosDriver, "self-test": emulatedDriver };
if (!drivers[platform]) {
  console.error("usage: node e2e/device/run.mjs android|ios|self-test [--out DIR] (see e2e/device/README.md)");
  process.exit(2);
}
if (!revisionAllowed(values.revision)) {
  console.error("--revision takes a commit hash (7 to 40 hex digits) or unknown");
  process.exit(2);
}
const cleanups = [], secrets = [], home = homedir();
const clean = (value) => redact(value, secrets, home);
const say = (text) => console.error(clean(text));
/** Puts back everything the run changed, last change first. */
const cleanUp = () => runCleanups(cleanups, (message) => say(`could not clean up: ${message}`));
for (const stream of [process.stdout, process.stderr]) stream.on("error", () => {}); // a closed terminal must not stop the putting back
onSignals(process, cleanUp, (code) => process.exit(code), say);
for (const event of ["uncaughtException", "unhandledRejection"]) process.on(event, (error) => {
  say(`the run stopped: ${error?.message ?? error}`);
  cleanUp().then(() => process.exit(1));
});

if (!(await preflight(platform, values))) process.exit(1);

const stamp = new Date().toISOString().replace(/[:.]/g, "-");
const out = path.resolve(values.out ?? path.join(homedir(), "maison-device-evidence", `${stamp}-${platform}`));
await prepareEvidence(out, ROOT);

const git = async (...args) => (await promisify(execFile)("git", args, { cwd: ROOT })).stdout.trim();
const tests = [], geometry = {}, screenshots = [];
const record = {
  test(entry) {
    tests.push(entry);
    if (entry.outcome === "fail") console.log(clean(`FAIL ${entry.shape} ${entry.page} ${entry.id}: ${entry.detail}`));
  },
  geometry: (shape, page, layout) => { geometry[`${shape} ${page}`] = layout; },
  /** `whole`: the whole screen of the device, where it has one to give; otherwise the page only. */
  async screenshot(name, driver, whole) {
    const file = `${String(screenshots.length + 1).padStart(3, "0")}-${name}.png`;
    await writeFile(path.join(out, file), await (whole && driver.screen ? driver.screen() : driver.screenshot()), { mode: 0o600 });
    screenshots.push(file);
  },
};
const external = platform === "ios" && !values.simulator; // someone else serves the site
let identity, broken, address;
const startedAt = new Date().toISOString();
const work = await mkdtemp(path.join(tmpdir(), "maison-device-"));
try {
  const port = Number(values.port);
  const site = external ? { base: values.url.replace(/\/+$/, ""), ...JSON.parse(await readFile(values.seed, "utf8")) }
    : await startSite({ port, work, cleanups });
  address = siteAddress(site.base);
  const driver = await drivers[platform]({ port, base: site.base, cleanups, secrets, simulator: Boolean(values.simulator), driverPort: Number(values["driver-port"]),
    index: values.device === undefined ? undefined : Number(values.device), sizes: values.sizes?.split(",").map(Number) });
  identity = driver.identity;
  console.log(evidenceTitle(identity));
  await driver.around(() => runChecks(driver, site, record));
} catch (error) {
  broken = error.message;
} finally {
  await cleanUp();
}

const summary = summarize(tests);
identity ??= { model: "no device was reached", os: "", browser: "", physical: false, unconfirmed: true };
await writeFile(path.join(out, "evidence.json"), `${JSON.stringify(sanitizeEvidence({
  title: evidenceTitle(identity), physical: identity.physical, platform,
  ...(platform === "ios" && { driverValidated: false }),
  device: identity, site: address, revision: servedRevision({ external, given: values.revision, checkout: await git("rev-parse", "HEAD") }),
  ...(!external && { uncommittedChanges: (await git("status", "--porcelain")) !== "" }),
  startedAt, finishedAt: new Date().toISOString(), completed: !broken, ...(broken && { stoppedBy: broken }),
  summary, manual: MANUAL, tests, geometry, screenshots,
}, secrets, home), null, 2)}\n`, { mode: 0o600 });
if (broken) console.error(`${clean(`the run stopped: ${broken}`)} (the site's logs are in ${work})`);
else await rm(work, { recursive: true, force: true });
console.log(`${evidenceTitle(identity)}\n${summary.pass} passed, ${summary.fail} failed, ${summary.skip} skipped, ${summary.manual} to do by hand\nevidence: ${out}`);
process.exitCode = broken || summary.fail ? 1 : 0;
