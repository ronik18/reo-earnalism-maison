// What the runner changes on the host and the device is put back, kept private and reported: the rotation settings, an
// interrupted run, the evidence folder, the choice of phone and safaridriver. In `npm test`.
import test from "node:test";
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { EventEmitter } from "node:events";
import { mkdir, mkdtemp, readdir, rm, stat, symlink, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import path from "node:path";
import { promisify } from "node:util";
import { choosePhone, chooseSerial, reachChrome, withRotationRestored } from "./android.mjs";
import { iosDriver, startDriverServer } from "./ios.mjs";
import { detached, onSignals, prepareEvidence, runCleanups } from "./lifecycle.mjs";
import { cliOptions, diagnose } from "./preflight.mjs";

/** A phone's settings, with a write that can be slow or fail. */
function phone(values, { fails } = {}) {
  const commands = [];
  return { values, commands, shell: async (command) => {
    commands.push(command);
    const [, verb, , name, value] = command.split(" ");
    if (verb !== "get" && name === fails) throw new Error("write refused");
    await new Promise((done) => setTimeout(done, 2));
    if (verb === "get") return `${values[name] ?? "null"}\n`;
    if (verb === "put") values[name] = value;
    if (verb === "delete") delete values[name];
    return "";
  } };
}

test("after the rotation has been put back, the phone is not turned again", async () => {
  const before = { accelerometer_rotation: "1", user_rotation: "0" };
  for (const interrupt of ["after a turn", "during a turn"]) {
    const device = phone({ ...before }), cleanups = [];
    await withRotationRestored(device.shell, cleanups, async (turn) => {
      const turning = turn(1).catch(() => {});
      if (interrupt === "after a turn") await turning;
      await runCleanups(cleanups);
      await turning;
      await assert.rejects(turn(1), /stopped/, interrupt);
      assert.deepEqual(device.values, before, interrupt);
    });
    assert.deepEqual(device.values, before, interrupt);
  }
  // Interrupted before there was anything to put back: still no turn.
  const device = phone({ ...before }), cleanups = [];
  await runCleanups(cleanups);
  await assert.rejects(withRotationRestored(device.shell, cleanups, (turn) => turn(1)), /stopped/);
  assert.deepEqual(device.values, before);
});

test("a rotation value that cannot be written back still leaves auto-rotate restored", async () => {
  const stubborn = phone({ accelerometer_rotation: "1", user_rotation: "0" }, { fails: "user_rotation" });
  await assert.rejects(withRotationRestored(stubborn.shell, [], async (turn) => turn(1)), /write refused/);
  assert.equal(stubborn.values.accelerometer_rotation, "1");
});

test("a second Ctrl-C does not cut the putting back short", async () => {
  const process = new EventEmitter(), done = [], exits = [], said = [];
  let release;
  const cleanups = [() => done.push("last"), () => new Promise((resolve) => (release = resolve)).then(() => done.push("first"))];
  onSignals(process, () => runCleanups(cleanups), (code) => exits.push(code), (line) => said.push(line));
  process.emit("SIGINT");
  process.emit("SIGINT");
  process.emit("SIGTERM");
  assert.equal(process.listenerCount("SIGINT"), 1, "a signal with no listener would kill the process");
  assert.deepEqual(exits, []);
  assert.ok(said.some((line) => /putting/i.test(line)));
  await new Promise((resolve) => setImmediate(resolve));
  release();
  await new Promise((resolve) => setImmediate(resolve));
  assert.deepEqual([done, exits], [["first", "last"], [130]]);
});

test("what puts things back runs out of reach of a Ctrl-C", { skip: process.platform !== "linux" }, async () => {
  // A terminal signals its whole process group; this one leads a group of its own.
  const own = "const stat = require('node:fs').readFileSync('/proc/self/stat', 'utf8'); process.exit(Number(stat.split(') ')[1].split(' ')[2]) === process.pid ? 0 : 3)";
  await detached(process.execPath, ["-e", own]);
  await assert.rejects(detached(process.execPath, ["-e", "process.exit(2)"]), /exit 2/);
});

test("the cleanups are run last first, once each, and one that fails does not stop the others", async () => {
  const done = [], said = [];
  const cleanups = [() => done.push("a"), () => { throw new Error("b broke"); }, async () => { done.push("c"); cleanups.push(() => done.push("added while cleaning")); }];
  await runCleanups(cleanups, (message) => said.push(message));
  assert.deepEqual(done, ["c", "added while cleaning", "a"]);
  assert.deepEqual(said, ["b broke"]);
  assert.equal(cleanups.stopping, true);
});

test("the evidence folder is private, new or empty, and outside the repository", async () => {
  const root = await mkdtemp(path.join(tmpdir(), "device-test-"));
  try {
    const repo = path.join(root, "repo"), out = path.join(root, "evidence", "run");
    await assert.rejects(prepareEvidence(path.join(repo, "evidence"), repo), /outside the repository/);
    await prepareEvidence(out, repo);
    assert.equal((await stat(out)).mode & 0o777, 0o700);
    await writeFile(path.join(out, "old.png"), "x");
    await assert.rejects(prepareEvidence(out, repo), /not empty/);
    assert.deepEqual(await readdir(out), ["old.png"]);
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});

test("a link into the repository gets nothing written there, not even a folder", async () => {
  const root = await mkdtemp(path.join(tmpdir(), "device-test-"));
  try {
    const repo = path.join(root, "repo");
    await mkdir(path.join(repo, "e2e"), { recursive: true });
    await symlink(path.join(repo, "e2e"), path.join(root, "link"));
    await symlink(path.join(repo, "not-yet"), path.join(root, "dangling"));
    await symlink(repo, path.join(root, "repo-alias"));
    for (const [out, repository] of [[path.join(root, "link"), repo], [path.join(root, "link", "new", "deeper"), repo],
      [path.join(root, "dangling"), repo], [path.join(root, "dangling", "run"), repo],
      [path.join(repo, "e2e", "run"), path.join(root, "repo-alias")], [path.join(root, "repo-alias", "run"), repo]])
      await assert.rejects(prepareEvidence(out, repository), /outside the repository/, out);
    assert.deepEqual([await readdir(repo), await readdir(path.join(repo, "e2e"))], [["e2e"], []]);
    // A folder of the repository may be named with two dots; that does not put it outside.
    await assert.rejects(prepareEvidence(path.join(repo, "..evidence"), repo), /outside the repository/);
    await prepareEvidence(path.join(root, "out", "run"), path.join(root, "repo-alias"));
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});

test("--device picks one of several phones, in the order adb lists them", async () => {
  assert.equal(chooseSerial(["AAA"], undefined), "AAA");
  assert.equal(chooseSerial(["AAA", "BBB"], 1), "BBB");
  for (const [serials, index] of [[[], undefined], [["AAA", "BBB"], undefined], [["AAA"], 1], [["AAA"], NaN]])
    assert.throws(() => chooseSerial(serials, index), /device/);
  const facts = { node: "v24.1.0", playwright: true, python: { path: "p", ok: true }, ffmpeg: true, postgres: true, docker: "running", freeGb: 3, adb: "adb" };
  const good = { state: "device", screen: "ready", chrome: true, chromeOpen: true }, locked = { ...good, screen: "locked" };
  const missing = (android, options) => diagnose({ ...facts, android }, "android", options).filter((item) => !item.ok).map((item) => `${item.what} :: ${item.fix}`);
  assert.match(missing([good, good]).join(), /--device/);
  assert.deepEqual(missing([locked, good], { device: "1" }), []);
  assert.match(missing([locked, good], { device: "0" }).join(), /locked/);
  assert.match(missing([good], { device: "3" }).join(), /no device number 3/i);
  assert.deepEqual(cliOptions(["android", "--device", "1"]), { platform: "android", options: { device: "1" } });
  const { stdout, stderr } = await promisify(execFile)(process.execPath, [path.join(import.meta.dirname, "preflight.mjs"), "self-test", "--device", "0"])
    .catch((error) => error);
  assert.match(stdout, /Node 22 or later/, stderr);
});

test("the browser is reached only through a forward this run opened to the one named phone", async () => {
  const calls = [], undone = [], connected = [], cleanups = [];
  const browser = { close: async () => undone.push("close the browser") };
  const reached = await reachChrome({ serial: "R5CT1234ABC", port: 8796, cleanups,
    adb: async (...args) => { calls.push(args.join(" ")); return args[2] === "forward" ? "40123\n" : ""; },
    undo: async (...args) => undone.push(args.join(" ")),
    connect: async (endpoint) => { connected.push(endpoint); return browser; } });
  assert.deepEqual(calls, ["-s R5CT1234ABC reverse tcp:8796 tcp:8796", "-s R5CT1234ABC forward tcp:0 localabstract:chrome_devtools_remote"]);
  assert.deepEqual(connected, ["http://127.0.0.1:40123"]);
  assert.deepEqual(reached, { browser, endpoint: "http://127.0.0.1:40123" });
  await runCleanups(cleanups);
  assert.deepEqual(undone, ["close the browser", "-s R5CT1234ABC forward --remove tcp:40123", "-s R5CT1234ABC reverse --remove tcp:8796"]);
});

test("without a forwarded port nothing is connected to", async () => {
  for (const said of ["", "0", "error: closed"]) {
    const connected = [];
    await assert.rejects(reachChrome({ serial: "A", port: 8796, cleanups: [], adb: async () => said, undo: async () => {},
      connect: async (endpoint) => connected.push(endpoint) }), /port/, said);
    assert.deepEqual(connected, [], said);
  }
});

test("a phone that has not allowed this computer is not driven", () => {
  const ready = { serial: "A", state: "device" }, refused = { serial: "B", state: "unauthorized" };
  assert.equal(choosePhone([ready], undefined), "A");
  assert.equal(choosePhone([refused, ready], 1), "A");
  for (const [devices, index] of [[[refused], undefined], [[ready, refused], 1], [[{ serial: "C", state: "offline" }], undefined]])
    assert.throws(() => choosePhone(devices, index), /USB debugging/);
  assert.throws(() => choosePhone([], undefined), /adb lists none/);
  assert.throws(() => choosePhone([ready, refused], undefined), /--device/);
});

test("a revision that is no commit hash stops the run before it starts", async () => {
  const run = (...args) => promisify(execFile)(process.execPath, [path.join(import.meta.dirname, "run.mjs"), "ios", ...args])
    .catch((error) => error);
  const refused = await run("--revision", "main; see https://site.example/?token=abc");
  assert.equal(refused.code, 2);
  assert.match(refused.stderr, /--revision/);
  assert.doesNotMatch(refused.stderr + refused.stdout, /token=abc/);
  assert.doesNotMatch(refused.stdout, /MISSING|ok /, "nothing else was looked at");
});

test("safaridriver: a taken port, a program that cannot start and one that stops are each said", async () => {
  const listening = createServer().listen(0, "127.0.0.1");
  await new Promise((done) => listening.once("listening", done));
  const { port } = listening.address();
  await assert.rejects(startDriverServer({ command: process.execPath, args: ["-e", ""], port }), /port .* in use/);
  await new Promise((done) => listening.close(done));
  await assert.rejects(startDriverServer({ command: "/nowhere/safaridriver", args: [], port }), /could not be started/);
  await assert.rejects(startDriverServer({ command: process.execPath, args: ["-e", "process.exit(1)"], port }), /stopped/);
  const script = `require("node:net").createServer().listen(${port}, "127.0.0.1"); setTimeout(() => {}, 30000)`;
  const child = await startDriverServer({ command: process.execPath, args: ["-e", script], port });
  child.kill();
});

test("a session that safaridriver refuses is reported without the device's name or UDID", async () => {
  const server = createServer((request, response) => {
    response.writeHead(500, { "content-type": "application/json" });
    response.end(JSON.stringify({ value: { error: "session not created",
      message: "Could not create a session: Asha's iPhone (00008110-001A2B3C4D5E001E): Remote Automation is turned off" } }));
  });
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  const cleanups = [];
  try {
    await assert.rejects(iosDriver({ simulator: false, driverPort: server.address().port, cleanups, secrets: [], start: async () => ({ kill() {} }) }), (error) => {
      assert.doesNotMatch(error.message, /Asha|00008110|iPhone \(/);
      assert.match(error.message, /could not open a session[^]*Remote Automation/);
      return true;
    });
  } finally {
    server.close();
  }
});
