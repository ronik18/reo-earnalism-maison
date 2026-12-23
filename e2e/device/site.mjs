// The throwaway copy of the site the checks run against: the settings and seed of e2e/local/run-tt-pages.sh, one
// database, served on 127.0.0.1 only. Written in Node so that it needs no psql and no GNU tools on a Mac.
import { execFile, spawn } from "node:child_process";
import { mkdirSync, openSync, readFileSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import path from "node:path";
import { promisify } from "node:util";
import { detached } from "./lifecycle.mjs";

const run = promisify(execFile);
export const ROOT = path.resolve(import.meta.dirname, "../..");
export const DEFAULT_PG = "postgres://maison@127.0.0.1:55433";
export const defaultPython = () => process.env.PY ?? path.join(ROOT, ".venv/bin/python");
const DATABASE = "maison_tt_device";

export const portFree = (port) => new Promise((done) => {
  const server = createServer().once("error", () => done(false));
  server.listen(port, "127.0.0.1", () => server.close(() => done(true)));
});

export async function startSite({ port, work, cleanups, python = defaultPython(), pg = process.env.TT_PAGES_PG ?? DEFAULT_PG }) {
  if (!/^postgres:\/\/[^@/]+@127\.0\.0\.1:\d+$/.test(pg)) throw new Error("TT_PAGES_PG must be a database server on 127.0.0.1");
  if (!(await portFree(port))) throw new Error(`port ${port} is in use; pass --port`);
  const base = `http://127.0.0.1:${port}`, seedFile = path.join(work, "seed.json");
  mkdirSync(work, { recursive: true });
  // Nothing else of this shell's environment reaches the site, so no other database or credential can.
  const env = {
    PATH: process.env.PATH, HOME: process.env.HOME, TMPDIR: process.env.TMPDIR ?? "/tmp", LANG: process.env.LANG ?? "en_US.UTF-8",
    MAISON_ENV: "local", MAISON_DESIGN: "tt", MAISON_FREE_ACCESS: "true", DJANGO_SETTINGS_MODULE: "e2e.device.settings",
    DATABASE_URL: `${pg}/${DATABASE}?sslmode=disable`, PUBLIC_BASE_URL: base, CSRF_TRUSTED_ORIGINS: base,
    TT_PAGES_WORK: work, TT_PAGES_SEED_OUT: seedFile, TT_PAGES_LONG: "0",
  };
  const options = { cwd: ROOT, env, maxBuffer: 32 * 1024 * 1024 };
  const step = async (name, command, args) => {
    try {
      const { stdout, stderr } = await run(command, args, options);
      writeFileSync(path.join(work, `${name}.log`), stdout + stderr);
    } catch (error) {
      writeFileSync(path.join(work, `${name}.log`), `${error.stdout ?? ""}${error.stderr ?? error.message}`);
      throw new Error(`the site could not be prepared (${name}); see ${path.join(work, `${name}.log`)}`);
    }
  };
  const sql = (statement) => ["-c", "import sys, psycopg; psycopg.connect(sys.argv[1], autocommit=True).execute(sys.argv[2])", `${pg}/maison?sslmode=disable`, statement];
  const database = (statement) => step("database", python, sql(statement));
  await database(`drop database if exists ${DATABASE}`);
  await database(`create database ${DATABASE}`);
  cleanups.push(() => detached(python, sql(`drop database if exists ${DATABASE} with (force)`), { cwd: ROOT, env }));
  await step("build", "npm", ["run", "build"]);
  await step("migrate", python, ["manage.py", "migrate", "--noinput"]);
  await step("seed", python, ["manage.py", "shell", "-c", "exec(open('e2e/local/seed_tt_pages.py').read())"]);
  // The seed publishes without indexing, and a search of an unindexed catalogue finds nothing.
  await step("search-index", python, ["manage.py", "rebuild_search_index"]);
  const log = openSync(path.join(work, "server.log"), "w");
  const server = spawn(python, ["manage.py", "runserver", `127.0.0.1:${port}`, "--noreload", "--insecure"], { ...options, stdio: ["ignore", log, log] });
  cleanups.push(() => server.kill());
  for (let attempt = 0; attempt < 60 && server.exitCode === null; attempt++) {
    if (await fetch(`${base}/api/v1/health/live`).then((response) => response.ok, () => false)) return { base, ...JSON.parse(readFileSync(seedFile, "utf8")) };
    await new Promise((done) => setTimeout(done, 500));
  }
  throw new Error(`the server did not start; see ${path.join(work, "server.log")}`);
}
