/** The Pass question card (member-only): one answer, saved with the account; counted as shown and answered without any title. */
import type { FunnelEvent } from "./funnel";

export const PASS_SAVED_TEXT = "Saved. You can change this any time.";
export const PASS_ERROR_TEXT = "We could not save your answer. Please try again.";

type Doc = { getElementById(id: string): any };
type Send = (body: { choice: string; notify: boolean }) => Promise<unknown>;

export function bindPassInterest(doc: Doc, send: Send, count: (e: FunnelEvent) => void): void {
  const form = doc.getElementById("pass-interest");
  if (!form || form.dataset?.bound === "1") return;
  if (form.dataset) form.dataset.bound = "1";
  // Saving goes through the API, so the card is rendered hidden and only shown once this script is running.
  const card = doc.getElementById("pass-interest-card");
  if (card) card.hidden = false;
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

/** Binds the card now and again after every soft navigation (the player persists, so /pass/ may arrive without a reload). */
export function watchPassInterest(win: { addEventListener(type: string, fn: () => void): void; maisonCount?: (e: FunnelEvent) => void }, doc: Doc, send: Send): void {
  const bind = () => bindPassInterest(doc, send, (e) => win.maisonCount?.(e));
  bind();
  win.addEventListener("maison:navigated", bind);
}

export function installPassInterest(win: { addEventListener(type: string, fn: () => void): void; maisonCount?: (e: FunnelEvent) => void }, doc: Doc): void {
  try {
    void import("./api").then(({ api }) => watchPassInterest(win, doc, (body) => api("/me/pass-interest", { method: "PUT", body })));
  } catch { /* the Pass page works without the card */ }
}
