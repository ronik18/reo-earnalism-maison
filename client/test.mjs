import { build } from "esbuild";
import { mkdir } from "node:fs/promises";
import { spawnSync } from "node:child_process";
await mkdir(".local", { recursive: true });
const bundles = {
  "client/state.test.ts": ".local/client-tests.cjs",
  "client/reader-book.test.ts": ".local/reader-book-tests.cjs",
  "client/funnel.test.ts": ".local/funnel-tests.cjs",
  "client/install.test.ts": ".local/install-tests.cjs",
  "client/pass-interest.test.ts": ".local/pass-interest-tests.cjs",
  "client/film-controls.test.ts": ".local/film-controls-tests.cjs",
  "client/commerce-xendit.test.ts": ".local/commerce-xendit-tests.cjs",
};
for (const [entry, outfile] of Object.entries(bundles))
  await build({
    entryPoints: [entry],
    outfile,
    bundle: true,
    platform: "node",
    format: "cjs",
    target: "node24",
  });
const result = spawnSync(
  process.execPath,
  [
    "--test",
    ...Object.values(bundles),
    "client/contracts.test.mjs",
    "client/worker.test.mjs",
    "client/tt.test.mjs",
    "client/learn-film.test.mjs",
    "client/app.test.mjs",
    "e2e/device/rules.test.mjs",
    "e2e/device/runner.test.mjs",
    "e2e/device/host.test.mjs",
  ],
  { stdio: "inherit" },
);
process.exitCode = result.status ?? 1;
