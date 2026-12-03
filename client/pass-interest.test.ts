import test from "node:test";
import assert from "node:assert/strict";
import { bindPassInterest, PASS_SAVED_TEXT } from "./pass-interest.ts";

function setup(choice: string | null = "both", notify = true) {
  const form: any = { listeners: {} as Record<string, (e: any) => void>, addEventListener(t: string, fn: any) { this.listeners[t] = fn; },
    querySelector(sel: string) {
      if (sel.includes("choice")) return choice === null ? null : { value: choice };
      if (sel.includes("notify")) return { checked: notify };
      if (sel.includes("status")) return status;
      if (sel.includes("submit")) return button;
      return null;
    } };
  const status = { textContent: "", hidden: true };
  const button = { disabled: false };
  const doc = { getElementById: (id: string) => (id === "pass-interest" ? form : null) };
  const counted: unknown[] = [];
  const sent: unknown[] = [];
  let release: () => void = () => {};
  const send = (body: unknown) => { sent.push(body); return new Promise<void>((resolve) => { release = resolve; }); };
  bindPassInterest(doc as any, send as any, (e: unknown) => counted.push(e));
  const submit = () => form.listeners.submit({ preventDefault() {} });
  return { form, status, button, counted, sent, submit, release: () => release() };
}

test("pass-interest: the prompt is counted as shown once, with format listen and no title", () => {
  const s = setup();
  assert.deepEqual(s.counted, [{ event: "pass_prompt_shown", format: "listen" }]);
});

test("pass-interest: submit sends the choice and the notify box, then confirms and counts the answer", async () => {
  const s = setup("parts", false);
  const done = s.submit();
  assert.deepEqual(s.sent, [{ choice: "parts", notify: false }]);
  s.release();
  await done;
  assert.equal(s.status.textContent, PASS_SAVED_TEXT);
  assert.deepEqual(s.counted.at(-1), { event: "pass_prompt_answered", format: "listen" });
});

test("pass-interest: second submit while pending is ignored", async () => {
  const s = setup();
  const first = s.submit();
  s.submit();
  assert.equal(s.sent.length, 1);
  assert.equal(s.button.disabled, true);
  s.release();
  await first;
  assert.equal(s.button.disabled, false);
});

test("pass-interest: nothing is sent when no option is chosen", async () => {
  const s = setup(null);
  await s.submit();
  assert.equal(s.sent.length, 0);
});

test("pass-interest: a failed save shows an error and does not count the answer", async () => {
  const s = setup();
  const counted = s.counted.length;
  const form = s.form; // reject path
  const doc = { getElementById: () => form };
  let rejected = false;
  const sent: unknown[] = [];
  bindPassInterest(doc as any, (() => { rejected = true; return Promise.reject(new Error("x")); }) as any, (e: unknown) => sent.push(e));
  await form.listeners.submit({ preventDefault() {} });
  assert.ok(rejected);
  assert.notEqual(s.status.textContent, PASS_SAVED_TEXT);
  assert.equal(sent.filter((e: any) => e.event === "pass_prompt_answered").length, 0);
  assert.equal(counted, 1);
});
