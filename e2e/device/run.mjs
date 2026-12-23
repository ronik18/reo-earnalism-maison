// The runner. See README.md.
//   node e2e/device/run.mjs android|ios|self-test [--out DIR] [--port N] [--device N] [--sizes 360,390]
//   node e2e/device/run.mjs ios --url URL --seed FILE | ios --simulator
import { execFile } from "node:child_process";
import { mkdir, mkdtemp, readFile, realpath, rm, writeFile } from "node:fs/promises";
import { homedir, tmpdir } from "node:os";
import path from "node:path";
import { parseArgs, promisify } from "node:util";
import { androidDriver } from "./android.mjs";
import { MANUAL, runChecks } from "./checks.mjs";
import { emulatedDriver } from "./emulated.mjs";
import { iosDriver } from "./ios.mjs";
import { preflight } from "./preflight.mjs";
import { evidenceTitle, redact, summarize } from "./rules.mjs";
import { ROOT, startSite } from "./site.mjs";

const { values, positionals: [platform] } = parseArgs({ allowPositionals: true, options: {
  out: { type: "string" }, port: { type: "string", default: "8796" }, device: { type: "string" }, sizes: { type: "string" },
  url: { type: "string" }, seed: { type: "string" }, simulator: { type: "boolean" }, "driver-port": { type: "string", default: "4444" } } });
const drivers = { android: androidDriver, ios: iosDriver, "self-test": emulatedDriver };
if (!drivers[platform]) {
  console.error("usage: node e2e/device/run.mjs android|ios|self-test [--out DIR] (see e2e/device/README.md)");
  process.exit(2);
}
if (!(await preflight(platform, values))) process.exit(1);

const stamp = new Date().toISOString().replace(/[:.]/g, "-");
const out = path.resolve(values.out ?? path.join(homedir(), "maison-device-evidence", `${stamp}-${platform}`));
const inRepository = (folder) => !path.relative(ROOT, folder).startsWith("..");
if (inRepository(out)) throw new Error("evidence has to be written outside the repository");
await mkdir(out, { recursive: true });
if (inRepository(await realpath(out))) throw new Error("evidence has to be written outside the repository");

const cleanups = [], secrets = [];
let cleaned;
/** Puts back everything the run changed, last change first. Also on Ctrl-C. */
const cleanUp = () => (cleaned ??= (async () => {
  for (const undo of [...cleanups].reverse())
    await Promise.resolve().then(undo).catch((error) => console.error(`could not clean up: ${redact(error.message, secrets)}`));
})());
for (const signal of ["SIGINT", "SIGTERM", "SIGHUP"]) process.once(signal, () => cleanUp().then(() => process.exit(130)));

const git = async (...args) => (await promisify(execFile)("git", args, { cwd: ROOT })).stdout.trim();
const tests = [], geometry = {}, screenshots = [];
const record = {
  test(entry) {
    tests.push(entry);
    if (entry.outcome === "fail") console.log(redact(`FAIL ${entry.shape} ${entry.page} ${entry.id}: ${entry.detail}`, secrets));
  },
  geometry: (shape, page, layout) => { geometry[`${shape} ${page}`] = layout; },
  async screenshot(name, driver) {
    const file = `${String(screenshots.length + 1).padStart(3, "0")}-${name}.png`;
    await writeFile(path.join(out, file), await driver.screenshot());
    screenshots.push(file);
  },
};
let identity, broken;
const startedAt = new Date().toISOString();
const work = await mkdtemp(path.join(tmpdir(), "maison-device-"));
try {
  const port = Number(values.port);
  const external = platform === "ios" && !values.simulator;
  const site = external ? { base: values.url.replace(/\/+$/, ""), ...JSON.parse(await readFile(values.seed, "utf8")) }
    : await startSite({ port, work, cleanups });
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
identity ??= { model: "no device was reached", os: "", browser: "", physical: false };
await writeFile(path.join(out, "evidence.json"), `${JSON.stringify(redact({
  title: evidenceTitle(identity), physical: identity.physical, platform,
  ...(platform === "ios" && { driverValidated: false }),
  device: identity, revision: await git("rev-parse", "HEAD"), uncommittedChanges: (await git("status", "--porcelain")) !== "",
  startedAt, finishedAt: new Date().toISOString(), completed: !broken, ...(broken && { stoppedBy: broken }),
  summary, manual: MANUAL, tests, geometry, screenshots,
}, secrets), null, 2)}\n`);
if (broken) console.error(`the run stopped: ${redact(broken, secrets)} (the site's logs are in ${work})`);
else await rm(work, { recursive: true, force: true });
console.log(`${evidenceTitle(identity)}\n${summary.pass} passed, ${summary.fail} failed, ${summary.skip} skipped, ${summary.manual} to do by hand\nevidence: ${out}`);
process.exitCode = broken || summary.fail ? 1 : 0;
