/** The Pass question card (member-only): one answer, saved with the account; counted as shown and answered without any title. */
import type { FunnelEvent } from "./funnel";

export const PASS_SAVED_TEXT = "Saved. You can change this any time.";
export const PASS_ERROR_TEXT = "We could not save your answer. Please try again.";

type Doc = { getElementById(id: string): any };
type Send = (body: { choice: string; notify: boolean }) => Promise<unknown>;

export function bindPassInterest(doc: Doc, send: Send, count: (e: FunnelEvent) => void): void {
  const form = doc.getElementById("pass-interest");
  if (!form) return;
  count({ event: "pass_prompt_shown", format: "listen" });
  let pending = false;
  form.addEventListener("submit", async (event: { preventDefault(): void }) => {
    event.preventDefault();
    if (pending) return;
    const chosen = form.querySelector("input[name=choice]:checked");
    if (!chosen) return;
    const status = form.querySelector("[data-pass-status]");
    const button = form.querySelector("[type=submit]");
    pending = true;
    if (button) button.disabled = true;
    try {
      await send({ choice: chosen.value, notify: !!form.querySelector("input[name=notify]")?.checked });
      if (status) { status.textContent = PASS_SAVED_TEXT; status.hidden = false; }
      count({ event: "pass_prompt_answered", format: "listen" });
    } catch {
      if (status) { status.textContent = PASS_ERROR_TEXT; status.hidden = false; }
    } finally {
      pending = false;
      if (button) button.disabled = false;
    }
  });
}

export function installPassInterest(win: { maisonCount?: (e: FunnelEvent) => void }, doc: Doc): void {
  try {
    void import("./api").then(({ api }) =>
      bindPassInterest(doc, (body) => api("/me/pass-interest", { method: "PUT", body }), (e) => win.maisonCount?.(e)),
    );
  } catch { /* the Pass page works without the card */ }
}
