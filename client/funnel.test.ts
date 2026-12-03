import test from "node:test";
import assert from "node:assert/strict";
import {
  FUNNEL_OPT_OUT_KEY,
  FUNNEL_URL,
  FunnelQueue,
  bindOptOut,
  countingAllowed,
  finishEvent,
  installFunnel,
  modeChangeEvent,
  optedOut,
  type FunnelEvent,
} from "./funnel.ts";

const T1 = "0b0f8a52-3c2a-4d1e-9a6b-1f2e3d4c5b6a";
const T2 = "7c1d2e3f-4a5b-4c6d-8e7f-9a0b1c2d3e4f";

type Listener = (event: unknown) => void;
function fakeTarget() {
  const listeners = new Map<string, Listener[]>();
  return {
    addEventListener(type: string, fn: Listener) {
      listeners.set(type, [...(listeners.get(type) || []), fn]);
    },
    fire(type: string, event: unknown = {}) {
      for (const fn of listeners.get(type) || []) fn(event);
    },
  };
}
function fakeEnv(opts: {
  gpc?: boolean;
  dnt?: string | null;
  meta?: string | null;
  page?: string | null;
  storage?: "off" | "throws" | "empty";
  beacon?: boolean;
  fetchStatus?: number;
} = {}) {
  const sent: { url: string; body: string; via: string }[] = [];
  const doc = Object.assign(fakeTarget(), {
    visibilityState: "visible",
    querySelector(selector: string) {
      if (selector.includes("maison-funnel") && opts.meta !== null)
        return { getAttribute: () => opts.meta ?? "on" };
      return null;
    },
    getElementById(id: string) {
      return id === "funnel-page" && opts.page ? { textContent: opts.page } : null;
    },
  });
  const win: Record<string, unknown> = Object.assign(fakeTarget(), {
    navigator: {
      globalPrivacyControl: opts.gpc,
      doNotTrack: opts.dnt ?? null,
      sendBeacon:
        opts.beacon === false
          ? undefined
          : (url: string, body: string) => {
              sent.push({ url, body, via: "beacon" });
              return true;
            },
    },
    fetch: async (url: string, init: { body: string }) => {
      sent.push({ url, body: init.body, via: "fetch" });
      return { status: opts.fetchStatus ?? 204 };
    },
  });
  Object.defineProperty(win, "localStorage", {
    get() {
      if (opts.storage === "throws") throw new Error("blocked");
      return {
        getItem: (key: string) => (opts.storage === "off" && key === FUNNEL_OPT_OUT_KEY ? "1" : null),
      };
    },
  });
  return { win, doc, sent };
}
const events = (body: string) => (JSON.parse(body) as { events: FunnelEvent[] }).events;

test("funnel: GPC true blocks counting", () => {
  assert.equal(countingAllowed({ globalPrivacyControl: true }, false, true), false);
  assert.equal(countingAllowed({}, false, true), true);
});
test('funnel: DNT "1" blocks counting', () => {
  assert.equal(countingAllowed({ doNotTrack: "1" }, false, true), false);
  assert.equal(countingAllowed({ doNotTrack: "0" }, false, true), true);
});
test("funnel: opt-out flag blocks counting", () => {
  assert.equal(countingAllowed({}, true, true), false);
  assert.equal(optedOut({ getItem: () => "1" }), true);
});
test("funnel: page meta off blocks counting", () => {
  assert.equal(countingAllowed({}, false, false), false);
  const { win, doc, sent } = fakeEnv({ meta: "off", page: JSON.stringify({ events: [{ event: "title_viewed", title: T1 }] }) });
  installFunnel(win as never, doc as never);
  doc.fire("visibilitychange");
  (doc as { visibilityState: string }).visibilityState = "hidden";
  doc.fire("visibilitychange");
  win.fire("pagehide");
  assert.equal(sent.length, 0);
});
test("funnel: storage that throws is treated as not opted out", () => {
  assert.equal(optedOut({ getItem: () => { throw new Error("blocked"); } }), false);
  assert.equal(optedOut(null), false);
  const { win, doc, sent } = fakeEnv({ storage: "throws", page: JSON.stringify({ events: [{ event: "title_viewed", title: T1 }] }) });
  installFunnel(win as never, doc as never);
  win.fire("pagehide");
  assert.equal(sent.length, 1);
});

test("funnel: same event+title+format added once per page", () => {
  const q = new FunnelQueue();
  assert.equal(q.add({ event: "title_viewed", title: T1 }), true);
  assert.equal(q.add({ event: "title_viewed", title: T1 }), false);
  assert.equal(q.add({ event: "title_viewed", title: T2 }), true);
  assert.equal(q.add({ event: "preview_started", title: T1, format: "read" }), true);
  assert.equal(q.add({ event: "preview_started", title: T1, format: "listen" }), true);
  assert.equal(q.drain().length, 4);
});
test("funnel: an hour of repeated page events counts once", () => {
  const q = new FunnelQueue();
  let accepted = 0;
  for (let i = 0; i < 514; i++) if (q.add({ event: "chapter_started", title: T1, format: "read" })) accepted++;
  assert.equal(accepted, 1);
  assert.equal(q.drain().length, 1);
});
test("funnel: invalid events are refused and never queued", () => {
  const q = new FunnelQueue();
  assert.equal(q.add({ event: "carousel_card_viewed", title: T1 } as never), false);
  assert.equal(q.add({ event: "auth_completed", title: T1 } as never), false);
  assert.equal(q.add({ event: "title_viewed", title: "not-a-uuid" }), false);
  assert.equal(q.add({ event: "title_viewed", title: T1, format: "read" }), false);
  assert.equal(q.add({ event: "format_switched", title: T1, format: "read" }), false);
  assert.equal(q.add({ event: "chapter_started", title: T1 }), false);
  assert.equal(q.add({ event: "title_viewed", title: T1, card: "c1" } as never), false);
  assert.equal(q.add({ event: "play_mode_changed", title: T1, format: "watch" }), true);
  assert.equal(q.drain().length, 1);
});
test("funnel: drain returns at most 20 and stays under 4096 bytes", () => {
  const q = new FunnelQueue();
  for (let i = 0; i < 45; i++)
    q.add({ event: "title_viewed", title: `0b0f8a52-3c2a-4d1e-9a6b-${String(i).padStart(12, "0")}` });
  const first = q.drain();
  assert.equal(first.length, 20);
  assert.ok(JSON.stringify({ events: first }).length <= 4096);
  assert.equal(q.drain().length, 20);
  assert.equal(q.drain().length, 5);
  assert.equal(q.drain().length, 0);
});

test("funnel: finishEvent is preview_finished for a preview", () => {
  assert.deepEqual(finishEvent({ preview: true, edition_id: T1 }), { event: "preview_finished", title: T1, format: "read" });
});
test("funnel: finishEvent is chapter_finished for a full unit", () => {
  assert.deepEqual(finishEvent({ edition_id: T1 }), { event: "chapter_finished", title: T1, format: "read" });
  assert.deepEqual(finishEvent({ preview: false, edition_id: T1 }), { event: "chapter_finished", title: T1, format: "read" });
});

test("funnel: modeChangeEvent names the new Play story mode, Film as watch and Audio only as listen", () => {
  assert.deepEqual(modeChangeEvent({ edition_id: T1 }, "film"), { event: "play_mode_changed", title: T1, format: "watch" });
  assert.deepEqual(modeChangeEvent({ edition_id: T1 }, "audio"), { event: "play_mode_changed", title: T1, format: "listen" });
  assert.equal(new FunnelQueue().add(modeChangeEvent({ edition_id: T1 }, "film")), true);
});

test("funnel: page events are sent once as text/plain beacon on pagehide", () => {
  const { win, doc, sent } = fakeEnv({
    page: JSON.stringify({ events: [{ event: "preview_started", title: T1, format: "read" }] }),
  });
  installFunnel(win as never, doc as never);
  assert.equal(sent.length, 0);
  win.fire("pagehide");
  win.fire("pagehide");
  assert.equal(sent.length, 1);
  assert.equal(sent[0].url, FUNNEL_URL);
  assert.equal(sent[0].via, "beacon");
  assert.deepEqual(events(sent[0].body), [{ event: "preview_started", title: T1, format: "read" }]);
});
test("funnel: tab hidden flushes", () => {
  const { win, doc, sent } = fakeEnv({ page: JSON.stringify([{ event: "title_viewed", title: T1 }]) });
  installFunnel(win as never, doc as never);
  (doc as { visibilityState: string }).visibilityState = "hidden";
  doc.fire("visibilitychange");
  assert.equal(sent.length, 1);
});
test("funnel: maisonCount queues the reader's finish event and 20 queued flush at once", () => {
  const { win, doc, sent } = fakeEnv();
  installFunnel(win as never, doc as never);
  const count = win.maisonCount as (e: FunnelEvent) => void;
  count({ event: "chapter_finished", title: T1, format: "read" });
  count({ event: "chapter_finished", title: T1, format: "read" });
  assert.equal(sent.length, 0);
  for (let i = 0; i < 25; i++)
    count({ event: "title_viewed", title: `0b0f8a52-3c2a-4d1e-9a6b-${String(i).padStart(12, "0")}` });
  assert.equal(sent.length, 1);
  assert.equal(events(sent[0].body).length, 20);
});
test("funnel: a click on a data-funnel-event element counts the Play story switch once", () => {
  const { win, doc, sent } = fakeEnv();
  installFunnel(win as never, doc as never);
  const link = { dataset: { funnelEvent: "format_switched", funnelTitle: T1, funnelFormat: "watch" } };
  const click = { target: { closest: (s: string) => (s === "[data-funnel-event]" ? link : null) }, defaultPrevented: true };
  doc.fire("click", click);
  doc.fire("click", click);
  win.fire("pagehide");
  assert.deepEqual(events(sent[0].body), [{ event: "format_switched", title: T1, format: "watch" }]);
  doc.fire("click", { target: { closest: () => null } });
  doc.fire("click", { target: null });
});
test("funnel: GPC blocks every send even when events are queued", () => {
  const { win, doc, sent } = fakeEnv({ gpc: true, page: JSON.stringify([{ event: "title_viewed", title: T1 }]) });
  installFunnel(win as never, doc as never);
  (win.maisonCount as (e: FunnelEvent) => void)({ event: "chapter_finished", title: T1, format: "read" });
  win.fire("pagehide");
  assert.equal(sent.length, 0);
});
test("funnel: opt-out in storage blocks every send", () => {
  const { win, doc, sent } = fakeEnv({ storage: "off", page: JSON.stringify([{ event: "title_viewed", title: T1 }]) });
  installFunnel(win as never, doc as never);
  win.fire("pagehide");
  assert.equal(sent.length, 0);
});
test("funnel: malformed page JSON never throws", () => {
  const { win, doc, sent } = fakeEnv({ page: "{not json" });
  assert.doesNotThrow(() => installFunnel(win as never, doc as never));
  win.fire("pagehide");
  assert.equal(sent.length, 0);
});
test("funnel: no sendBeacon falls back to keepalive fetch", async () => {
  const { win, doc, sent } = fakeEnv({ beacon: false, page: JSON.stringify([{ event: "title_viewed", title: T1 }]) });
  installFunnel(win as never, doc as never);
  win.fire("pagehide");
  await Promise.resolve();
  assert.equal(sent.length, 1);
  assert.equal(sent[0].via, "fetch");
});
test("funnel: 429 drops batch without re-queue", async () => {
  const { win, doc, sent } = fakeEnv({ beacon: false, fetchStatus: 429, page: JSON.stringify([{ event: "title_viewed", title: T1 }]) });
  const errors: unknown[] = [];
  const original = console.error;
  console.error = (...args: unknown[]) => void errors.push(args);
  try {
    installFunnel(win as never, doc as never);
    win.fire("pagehide");
    await new Promise((resolve) => setTimeout(resolve, 5));
    win.fire("pagehide");
    await new Promise((resolve) => setTimeout(resolve, 5));
  } finally {
    console.error = original;
  }
  assert.equal(sent.length, 1);
  assert.equal(errors.length, 0);
});
test("funnel: a throwing sender never throws out of the page", () => {
  const { win, doc } = fakeEnv({ page: JSON.stringify([{ event: "title_viewed", title: T1 }]) });
  (win.navigator as { sendBeacon: () => boolean }).sendBeacon = () => {
    throw new Error("boom");
  };
  win.fetch = () => {
    throw new Error("boom");
  };
  installFunnel(win as never, doc as never);
  assert.doesNotThrow(() => win.fire("pagehide"));
});
test("funnel: soft navigation flushes, then counts the next page's events afresh", () => {
  const env = fakeEnv({ page: JSON.stringify([{ event: "title_viewed", title: T1 }]) });
  installFunnel(env.win as never, env.doc as never);
  env.win.fire("maison:before-navigate");
  assert.equal(env.sent.length, 1);
  env.win.fire("maison:navigated");
  env.win.fire("pagehide");
  assert.equal(env.sent.length, 2, "the same page re-read counts again as a new page view");
});

function fakeOptOutDoc(opts: { storage: "ok" | "blocked"; initial?: string }) {
  const store = new Map<string, string>();
  if (opts.initial) store.set(FUNNEL_OPT_OUT_KEY, opts.initial);
  const attrs: Record<string, string> = {};
  const button = Object.assign(fakeTarget(), {
    textContent: "",
    setAttribute: (k: string, v: string) => void (attrs[k] = v),
    getAttribute: (k: string) => attrs[k] ?? null,
  });
  const status = { textContent: "" };
  const doc = {
    getElementById: (id: string) => (id === "funnel-opt-out" ? button : id === "funnel-opt-out-status" ? status : null),
  };
  const storage =
    opts.storage === "blocked"
      ? {
          getItem: () => { throw new Error("blocked"); },
          setItem: () => { throw new Error("blocked"); },
          removeItem: () => { throw new Error("blocked"); },
        }
      : {
          getItem: (k: string) => store.get(k) ?? null,
          setItem: (k: string, v: string) => void store.set(k, v),
          removeItem: (k: string) => void store.delete(k),
        };
  return { doc, storage, button, status, store, attrs };
}
test("funnel: opt-out button toggles storage, aria-pressed and both labels", () => {
  const { doc, storage, button, status, store, attrs } = fakeOptOutDoc({ storage: "ok" });
  bindOptOut(doc as never, storage);
  assert.equal(button.textContent, "Don't count my visits");
  assert.equal(attrs["aria-pressed"], "false");
  button.fire("click");
  assert.equal(store.get(FUNNEL_OPT_OUT_KEY), "1");
  assert.equal(attrs["aria-pressed"], "true");
  assert.equal(button.textContent, "Count my visits again");
  assert.equal(status.textContent, "Visits from this browser are not counted.");
  button.fire("click");
  assert.equal(store.has(FUNNEL_OPT_OUT_KEY), false);
  assert.equal(attrs["aria-pressed"], "false");
  assert.equal(button.textContent, "Don't count my visits");
  assert.equal(status.textContent, "Visits from this browser are counted again.");
});
test("funnel: opt-out button starts pressed when the flag is already set", () => {
  const { doc, storage, button, attrs } = fakeOptOutDoc({ storage: "ok", initial: "1" });
  bindOptOut(doc as never, storage);
  assert.equal(attrs["aria-pressed"], "true");
  assert.equal(button.textContent, "Count my visits again");
});
test("funnel: opt-out with blocked storage shows the GPC fallback message", () => {
  const { doc, storage, button, status, attrs } = fakeOptOutDoc({ storage: "blocked" });
  bindOptOut(doc as never, storage);
  button.fire("click");
  assert.match(status.textContent, /cannot be turned off here/);
  assert.match(status.textContent, /Global Privacy Control/);
  assert.equal(attrs["aria-pressed"], "false");
});
test("funnel: bindOptOut without the control is a no-op", () => {
  assert.doesNotThrow(() => bindOptOut({ getElementById: () => null } as never, null));
});
