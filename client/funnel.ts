/**
 * First-party funnel counting (docs/superpowers/specs/2026-11-29-first-party-funnel-analytics-design.md, as
 * adapted by docs/superpowers/plans/2026-12-03-pipeline-scale-and-behaviour.md Task 2).
 *
 * Anonymous event counts only: no cookie, no storage write, no identifier. Each (event, title, format) is queued at
 * most once per page view, in memory, and sent to our own endpoint with navigator.sendBeacon. Everything here is
 * best effort and must never throw into the page.
 */

export const FUNNEL_URL = "/api/v1/funnel/events";
export const FUNNEL_OPT_OUT_KEY = "maison.funnel.off";
export const MAX_BATCH_EVENTS = 20;
export const MAX_BATCH_BYTES = 4096;

export type ClientEvent =
  | "title_viewed"
  | "preview_started"
  | "chapter_started"
  | "preview_finished"
  | "chapter_finished"
  | "format_switched"
  | "play_mode_changed"
  | "pass_prompt_shown"
  | "pass_prompt_answered";
export type FunnelFormat = "read" | "listen" | "watch";
/** `listen` means Play story in Audio only and `watch` means Play story in Film (spec amendment, 30 Nov 2026). */
export type FunnelEvent = { event: ClientEvent; title?: string; format?: FunnelFormat };
/** The two Pass-question events carry no title and need format listen (core/funnel.py PASS_EVENTS). */
const UNTITLED = new Set<string>(["pass_prompt_shown", "pass_prompt_answered"]);

/** Mirrors core/funnel.py _FORMATS: the formats each client event may carry ("" means none). */
const FORMATS: Record<ClientEvent, readonly string[]> = {
  title_viewed: [""],
  preview_started: ["read", "listen"],
  chapter_started: ["read"],
  preview_finished: ["read"],
  chapter_finished: ["read"],
  format_switched: ["listen", "watch"],
  play_mode_changed: ["listen", "watch"],
  pass_prompt_shown: ["listen"],
  pass_prompt_answered: ["listen"],
};
const UUID4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

/** True only for exactly the shape the server accepts: a known event, a UUID4 title, an allowed format, no other field. */
export function validEvent(value: unknown): value is FunnelEvent {
  if (!value || typeof value !== "object") return false;
  const e = value as Record<string, unknown>;
  if (Object.keys(e).some((key) => key !== "event" && key !== "title" && key !== "format")) return false;
  if (typeof e.event !== "string" || !Object.prototype.hasOwnProperty.call(FORMATS, e.event)) return false;
  if (UNTITLED.has(e.event)) {
    if (e.title !== undefined || e.format !== "listen") return false;
  } else if (typeof e.title !== "string" || !UUID4.test(e.title)) return false;
  const format = e.format === undefined ? "" : e.format;
  return typeof format === "string" && FORMATS[e.event as ClientEvent].includes(format);
}

export function countingAllowed(
  nav: { globalPrivacyControl?: boolean; doNotTrack?: string | null } | null | undefined,
  optedOutFlag: boolean,
  pageOn: boolean,
): boolean {
  if (!pageOn || optedOutFlag) return false;
  if (nav?.globalPrivacyControl === true) return false;
  if (nav?.doNotTrack === "1") return false;
  return true;
}

export function optedOut(storage: Pick<Storage, "getItem"> | null | undefined): boolean {
  try {
    return !!storage && storage.getItem(FUNNEL_OPT_OUT_KEY) === "1";
  } catch {
    return false;
  }
}

/** The event the reader sends when the end of its text is reached (spec 2). */
export function finishEvent(boot: { preview?: boolean; edition_id: string }): FunnelEvent {
  return { event: boot.preview ? "preview_finished" : "chapter_finished", title: boot.edition_id, format: "read" };
}

/** The event the Play story player sends on a manual Film | Audio only switch (never on an automatic one). */
export function modeChangeEvent(boot: { edition_id: string }, mode: "film" | "audio"): FunnelEvent {
  return { event: "play_mode_changed", title: boot.edition_id, format: mode === "film" ? "watch" : "listen" };
}

const keyOf = (e: FunnelEvent) => `${e.event}|${e.title ?? ""}|${e.format ?? ""}`;

export class FunnelQueue {
  private seen = new Set<string>();
  private pending: FunnelEvent[] = [];

  get size() {
    return this.pending.length;
  }
  /** False for an invalid event or one already seen on this page. */
  add(e: FunnelEvent): boolean {
    if (!validEvent(e)) return false;
    const key = keyOf(e);
    if (this.seen.has(key)) return false;
    this.seen.add(key);
    this.pending.push(format(e));
    return true;
  }
  /** Up to 20 events whose JSON body stays within 4096 bytes. */
  drain(): FunnelEvent[] {
    const out: FunnelEvent[] = [];
    while (this.pending.length && out.length < MAX_BATCH_EVENTS) {
      const next = this.pending[0];
      if (JSON.stringify({ events: [...out, next] }).length > MAX_BATCH_BYTES) break;
      out.push(next);
      this.pending.shift();
    }
    return out;
  }
  /** A new page view (soft navigation): the same event may be counted again. Unsent events are kept. */
  newPage() {
    this.seen.clear();
  }
}

function format(e: FunnelEvent): FunnelEvent {
  const out: FunnelEvent = { event: e.event };
  if (e.title !== undefined) out.title = e.title;
  if (e.format !== undefined) out.format = e.format;
  return out;
}

type FunnelNavigator = {
  globalPrivacyControl?: boolean;
  doNotTrack?: string | null;
  sendBeacon?: (url: string, data?: string) => boolean;
};
type FunnelWindow = {
  navigator?: FunnelNavigator;
  doNotTrack?: string | null;
  localStorage?: Pick<Storage, "getItem">;
  fetch?: (url: string, init: Record<string, unknown>) => Promise<{ status: number }>;
  addEventListener: (type: string, listener: (event: any) => void) => void;
  maisonCount?: (e: FunnelEvent) => void;
};
type FunnelDocument = Pick<Document, "addEventListener" | "getElementById" | "querySelector"> & { visibilityState?: string };

declare global {
  interface Window {
    maisonCount?: (e: FunnelEvent) => void;
  }
}

function safeStorage(win: FunnelWindow) {
  try {
    return win.localStorage ?? null;
  } catch {
    return null;
  }
}

function readPage(doc: FunnelDocument): unknown[] {
  try {
    const node = doc.getElementById("funnel-page");
    if (!node?.textContent) return [];
    const data: unknown = JSON.parse(node.textContent);
    const rows = Array.isArray(data) ? data : (data as { events?: unknown })?.events;
    return Array.isArray(rows) ? rows : [];
  } catch {
    return [];
  }
}

export function installFunnel(win: FunnelWindow, doc: FunnelDocument): void {
  try {
    const queue = new FunnelQueue();
    const allowed = () => {
      try {
        const meta = doc.querySelector('meta[name="maison-funnel"]')?.getAttribute("content");
        const nav = { globalPrivacyControl: win.navigator?.globalPrivacyControl, doNotTrack: win.navigator?.doNotTrack ?? win.doNotTrack };
        return countingAllowed(nav, optedOut(safeStorage(win)), meta !== "off");
      } catch {
        return false;
      }
    };
    const send = (events: FunnelEvent[]) => {
      try {
        const body = JSON.stringify({ events });
        // A string body goes out as text/plain, which the endpoint accepts and which needs no CORS preflight.
        if (win.navigator?.sendBeacon?.(FUNNEL_URL, body)) return;
        // A 429 or any failure drops the batch: no retry, no re-queue, no console output.
        void win
          .fetch?.(FUNNEL_URL, { method: "POST", body, keepalive: true, credentials: "omit", headers: { "Content-Type": "application/json" } })
          .catch(() => {});
      } catch {
        /* Counting is best effort. */
      }
    };
    const flush = () => {
      try {
        if (!allowed()) return void queue.drain();
        for (let batch = queue.drain(); batch.length; batch = queue.drain()) send(batch);
      } catch {
        /* Counting is best effort. */
      }
    };
    const count = (e: FunnelEvent) => {
      try {
        if (!allowed()) return;
        queue.add(e);
        if (queue.size >= MAX_BATCH_EVENTS) flush();
      } catch {
        /* Counting is best effort. */
      }
    };
    const loadPage = () => {
      for (const row of readPage(doc)) count(row as FunnelEvent);
    };
    win.maisonCount = count;
    loadPage();
    win.addEventListener("pagehide", flush);
    doc.addEventListener("visibilitychange", () => {
      if (doc.visibilityState === "hidden") flush();
    });
    // The player and the page body persist across soft navigation; the page's own events are re-read per page view.
    win.addEventListener("maison:before-navigate", flush);
    win.addEventListener("maison:navigated", () => {
      queue.newPage();
      loadPage();
      bindOptOut(doc, safeStorage(win) as Storage | null); // the privacy page can arrive by soft navigation
    });
    // A click needs no preventDefault check: a link another script handles is still a Play story press.
    doc.addEventListener("click", (event) => {
      try {
        const target = (event as MouseEvent).target as { closest?: (selector: string) => HTMLElement | null } | null;
        const el = target?.closest?.("[data-funnel-event]");
        if (!el) return;
        const fmt = el.dataset.funnelFormat;
        count({ event: el.dataset.funnelEvent as ClientEvent, title: el.dataset.funnelTitle as string, ...(fmt ? { format: fmt as FunnelFormat } : {}) });
      } catch {
        /* Counting is best effort. */
      }
    });
    bindOptOut(doc, safeStorage(win) as Storage | null);
  } catch {
    /* A counting fault must never reach the page. */
  }
}

const OPT_OUT_LABELS = { off: "Don't count my visits", on: "Count my visits again" };

/** The privacy page's control: stores only the visitor's own request not to be counted (spec 8). */
export function bindOptOut(doc: Pick<Document, "getElementById">, storage: Storage | null): void {
  try {
    const button = doc.getElementById("funnel-opt-out");
    if (!button) return;
    const status = doc.getElementById("funnel-opt-out-status");
    const paint = (off: boolean) => {
      button.setAttribute("aria-pressed", off ? "true" : "false");
      button.textContent = off ? OPT_OUT_LABELS.on : OPT_OUT_LABELS.off;
    };
    const say = (text: string) => {
      if (status) status.textContent = text;
    };
    paint(optedOut(storage));
    button.addEventListener("click", () => {
      try {
        if (!storage) throw new Error("no storage");
        const off = storage.getItem(FUNNEL_OPT_OUT_KEY) !== "1";
        if (off) storage.setItem(FUNNEL_OPT_OUT_KEY, "1");
        else storage.removeItem(FUNNEL_OPT_OUT_KEY);
        paint(off);
        say(off ? "Visits from this browser are not counted." : "Visits from this browser are counted again.");
      } catch {
        say("Counting cannot be turned off here. Turn on Global Privacy Control in your browser instead, and nothing is counted.");
      }
    });
  } catch {
    /* The page still reads without the control. */
  }
}
