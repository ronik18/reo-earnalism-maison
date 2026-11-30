import test from "node:test";
import assert from "node:assert/strict";
import { settingsPatchBody } from "./settings-state";

const form = (entries: Record<string, string>) => ({ get: (k: string) => (k in entries ? entries[k] : null) });

test("settings patch body carries the low data switch", () => {
  assert.deepEqual(settingsPatchBody(form({ theme: "dark", reduced_motion: "on", low_data_mode: "on" })), { theme: "dark", reduced_motion: true, low_data_mode: true });
  assert.deepEqual(settingsPatchBody(form({ theme: "light" })), { theme: "light", reduced_motion: false, low_data_mode: false });
  assert.deepEqual(settingsPatchBody(form({ theme: "true_black", low_data_mode: "on" })), { theme: "true_black", reduced_motion: false, low_data_mode: true });
});
