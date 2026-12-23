// How a run ends: what it changed is put back, last change first, also when it is interrupted, and the evidence goes to a
// folder only its owner can read.
import { spawn } from "node:child_process";
import { chmod, mkdir, readdir, realpath } from "node:fs/promises";
import path from "node:path";

/** Runs the list of cleanups. `cleanups.stopping` tells the run to change nothing more; what is added meanwhile is run too. */
export function runCleanups(cleanups, log = () => {}) {
  cleanups.stopping = true;
  return (cleanups.running ??= (async () => {
    while (cleanups.length) {
      try {
        await cleanups.pop()();
      } catch (error) {
        log(error.message);
      }
    }
  })().finally(() => { cleanups.running = undefined; }));
}

/** Ctrl-C, a kill or a closed terminal: put things back, then leave. A second one does not cut that short. */
export function onSignals(target, stop, exit, say = console.error) {
  let stopping;
  for (const signal of ["SIGINT", "SIGTERM", "SIGHUP"]) target.on(signal, () => {
    if (stopping) return void say("still putting the device and this machine back; please wait");
    say("stopping: putting the device and this machine back");
    stopping = stop().finally(() => exit(130));
  });
}

/** A program run in a process group of its own, so a Ctrl-C at the terminal does not reach it. */
export function detached(command, args, options) {
  return new Promise((done, failed) => {
    const child = spawn(command, args, { ...options, detached: true, stdio: "ignore", timeout: 30000 });
    child.once("error", (error) => failed(new Error(`${path.basename(command)} could not be run (${error.code})`)));
    child.once("exit", (code, signal) => (code === 0 ? done() : failed(new Error(`${path.basename(command)} ended with ${signal ?? `exit ${code}`}`))));
  });
}

const within = (folder, root) => !path.relative(root, folder).startsWith("..");

/** Makes `out` a folder for this run's evidence: outside `repository`, new or empty, and readable by its owner only. */
export async function prepareEvidence(out, repository) {
  const outside = "evidence has to be written outside the repository";
  if (within(out, repository)) throw new Error(outside);
  await mkdir(out, { recursive: true, mode: 0o700 });
  if (within(await realpath(out), await realpath(repository).catch(() => repository))) throw new Error(outside);
  if ((await readdir(out)).length) throw new Error("the evidence folder is not empty; name a new one with --out");
  await chmod(out, 0o700);
}
