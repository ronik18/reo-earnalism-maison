// Concept B+F reader: the 3D paperback view (design-review/prototypes/concept-bf/book.js, made real).
// The scroll text (#reading-text) stays the one source of truth: anchors, progress, annotations, follow-along and
// parallel reading all live there. The book is a visual, aria-hidden copy of that text, laid out in CSS columns
// and shown one page per face. Only leaves within two of the open spread hold text (virtualised); a page turn is a
// transform on one leaf (will-change only while it turns); its shade is opacity only.

import { scriptLanguage } from "./state";

export type ReaderView = "book" | "scroll";
export const VIEW_KEY = "maison.reader.view";

const COVER_RATIO = 1.5; // the covers are 2:3, so a page of this ratio shows the whole cover with no crop

/** Which view opens: this device's own choice wins; else an account that chose pages; else the device default. */
export function initialView(stored: string | null | undefined, layout: string | null | undefined, wide: boolean, reduce: boolean): ReaderView {
  if (stored === "book" || stored === "scroll") return stored;
  if (layout === "paginated") return "book";
  return wide && !reduce ? "book" : "scroll";
}

/** The turned-leaf index that shows page `page` (0-based): spread t shows pages 2t-3 (left) and 2t-2 (right). */
/** How far forward leaf j stands, in tenths of a pixel, when t leaves have been turned. Safari sorts a 3D scene by depth
 * alone and ignores z-index. Only the leaves near the top of a pile are told apart, so a long book stays as flat as a short one. */
export function leafDepth(j: number, t: number, turning: boolean): number {
  return turning ? 10 : Math.max(0, 9 - (j < t ? t - 1 - j : j - t));
}

export function leafTransform(depth: number, angle: number): string {
  return `translateZ(${depth / 10}px) rotateY(${angle}deg)`;
}

export function leafForPage(page: number, single: boolean): number {
  if (page < 0) return 0;
  return single ? page + 1 : Math.floor((page + 1) / 2) + 1;
}

/** The first page visible at leaf position t (the page whose top paragraph is the reading position). */
export function pageAtLeaf(t: number, single: boolean, pages: number): number {
  if (t <= 0) return 0;
  const p = single ? t - 1 : Math.max(0, 2 * t - 3);
  return Math.min(Math.max(0, pages - 1), p);
}

/** The anchor at the top of a page: the last paragraph that starts on or before it. */
export function anchorForPage(starts: Array<[string, number]>, page: number): string | null {
  let found: string | null = starts[0]?.[0] ?? null;
  for (const [anchor, start] of starts) {
    if (start <= page) found = anchor;
    else break;
  }
  return found;
}

export interface BookWords {
  cover: string;
  page: string;
  pages?: string; // the plural for a spread ("Pages 4–5 of 5"); the singular when absent
  of?: string; // "of"; a slash when absent
  end: string;
}

/** The location label for leaf position t ("Front cover", "Page 3 of 6", "Pages 4–5 of 5", "End of chapter"). */
export function bookLabel(t: number, leaves: number, pages: number, single: boolean, words: BookWords): string {
  if (t <= 0) return words.cover;
  if (t >= leaves) return words.end;
  const of = words.of ? ` ${words.of} ` : " / ";
  if (single) return `${words.page} ${t}${of}${pages}`;
  const right = 2 * (t - 1), left = right - 1;
  if (left < 0) return `${words.page} 1${of}${pages}`;
  if (right >= pages) return `${words.page} ${left + 1}${of}${pages}`;
  return `${words.pages || words.page} ${left + 1}–${right + 1}${of}${pages}`;
}

export interface BookStyle {
  size: number; // the reader's text size in px (the scroll view's), scaled to the page
  leading: number;
  sans: boolean;
  justify: boolean;
  margins: string; // narrow | comfortable | wide
}

export interface BookOptions {
  desk: HTMLElement;
  source: HTMLElement;
  locale: string;
  title: string; // the unit (chapter) title, at the head of the first page
  bookTitle: string; // the edition title, on the cover and the inside plate
  byline: string;
  cover: { src: string; srcset: string } | null;
  brand: string;
  endText: string;
  words: BookWords;
  /** After a turn by the reader: the anchor now at the top of the open page, and the fraction read. */
  onTurn: (anchor: string | null, fraction: number) => void;
  /** Every settle, including the first layout: the fraction read and the location label. */
  onSettle: (fraction: number, label: string) => void;
  /** A tap in the middle of the page. */
  onMiddle: () => void;
}

interface Leaf extends HTMLElement {
  _on?: boolean;
}

const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
const TURN_MS = 950;

function esc(s: string) {
  return s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);
}

export function createBook(o: BookOptions) {
  const $ = <T extends HTMLElement>(s: string) => o.desk.querySelector<T>(s)!;
  const stage = $("#rd-stage"), tilt = $(".rd-tilt"), book = $("#rd-book");
  const range = $<HTMLInputElement>("#rd-range"), prev = $<HTMLButtonElement>("#rd-prev"), next = $<HTMLButtonElement>("#rd-next");
  const status = $("#rd-status");
  const live = o.desk.querySelector<HTMLElement>("#rd-live");
  const reduceQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  const reduce = () => reduceQuery.matches || document.body.classList.contains("reduced-motion");
  const S = { t: 0, L: 0, n: 0, single: false, pw: 0, ph: 0, pad: 0, fs: 0, pt: 0, leaves: [] as Leaf[], starts: [] as Array<[string, number]> };
  let style: BookStyle = { size: 20, leading: 1.65, sans: false, justify: false, margins: "comfortable" };
  let flow = "";
  let busy = false;
  let active = false;
  let coverFailed = false;
  let settleTimer = 0;
  let pending: number | null = null; // a target asked for while a page was turning (the slider, held keys)

  // The author's name may be in another language than the edition.
  const named = scriptLanguage(o.byline), bylineLang = named ? ` lang="${named}"` : "";

  /** The page text: a copy of the reading text without ids, so the page holds no duplicate ids or live anchors. */
  function flowHTML(): string {
    let h = `<h2 class="rd-t">${esc(o.title)}</h2>${o.byline ? `<p class="rd-by"${bylineLang}>${esc(o.byline)}</p>` : ""}`;
    let first = o.locale !== "bn"; // a drop cap splits Bengali conjuncts: none for Bengali
    o.source.querySelectorAll<HTMLElement>("[data-anchor]").forEach((node) => {
      const copy = node.cloneNode(true) as HTMLElement;
      copy.removeAttribute("id");
      copy.removeAttribute("data-anchor");
      copy.setAttribute("data-pa", node.dataset.anchor!);
      copy.querySelectorAll("[id]").forEach((el) => el.removeAttribute("id"));
      if (first && copy.tagName === "P" && !copy.classList.length && (copy.textContent || "").trim().length > 40) {
        copy.classList.add("rd-first");
        first = false;
      }
      h += copy.outerHTML;
    });
    return h;
  }

  function dims() {
    const vw = o.desk.clientWidth || window.innerWidth;
    const bar = document.querySelector<HTMLElement>(".reader-toolbar");
    // The site header (.bf-head) sits above the bar on the book view: the book fits under both.
    const head = document.querySelector<HTMLElement>(".bf-head");
    const headH = head && head.offsetParent !== null ? head.offsetHeight : 0;
    o.desk.style.setProperty("--rd-head-h", headH + "px");
    const top = (bar ? bar.offsetHeight : 64) + headH;
    const single = vw <= 900;
    // Room under the top bar for the desk padding, the stage margin, the hint and the pager.
    const availH = Math.max(300, window.innerHeight - top - (single ? 196 : 206));
    let pw: number, ph: number;
    if (single) {
      pw = Math.min(vw - 28, 440);
      ph = Math.min(availH, pw * 1.55);
      pw = Math.min(pw, ph / COVER_RATIO);
      ph = pw * COVER_RATIO;
    } else {
      pw = Math.min((vw - 140) / 2, availH / COVER_RATIO, 520);
      ph = pw * COVER_RATIO;
    }
    S.single = single;
    S.pw = Math.round(pw);
    S.ph = Math.round(ph);
    const margin = style.margins === "narrow" ? 1.25 : style.margins === "wide" ? 0.8 : 1;
    S.pad = Math.round(clamp(S.pw * 0.095 * margin, 22, 56));
    const base = single ? 16.5 : clamp(S.pw / 26, 14, 19);
    S.fs = Math.round(base * ((style.size || 20) / 20) * 10) / 10;
    const lead = Math.max(style.leading || 1.65, o.locale === "bn" ? 1.8 : 1.5);
    book.classList.toggle("is-single", single);
    for (const el of [book, tilt, stage]) {
      el.style.setProperty("--pw", S.pw + "px");
      el.style.setProperty("--ph", S.ph + "px");
    }
    book.style.setProperty("--pad", S.pad + "px");
    book.style.setProperty("--fs", S.fs + "px");
    book.style.setProperty("--lh", String(lead));
    book.classList.toggle("is-sans", style.sans);
    book.classList.toggle("is-justify", style.justify);
    stage.style.setProperty("--sh", S.ph + (single ? 56 : 70) + "px");
  }

  /** Lays the text out once off screen: the page count and the page each paragraph starts on. */
  function measure(): number {
    const m = document.createElement("div");
    m.className = "rd-measure" + (style.sans ? " is-sans" : "") + (style.justify ? " is-justify" : "");
    m.setAttribute("aria-hidden", "true");
    m.lang = o.locale;
    for (const k of ["--pw", "--ph", "--pad", "--fs", "--lh"]) m.style.setProperty(k, book.style.getPropertyValue(k));
    m.innerHTML = `<div class="rd-flow">${flow}</div>`;
    o.desk.appendChild(m);
    const f = m.firstElementChild as HTMLElement;
    const left = f.getBoundingClientRect().left;
    const n = Math.max(1, Math.round((f.scrollWidth + S.pad * 2) / S.pw));
    S.starts = [];
    f.querySelectorAll<HTMLElement>("[data-pa]").forEach((el) => {
      const r = el.getClientRects()[0];
      if (r) S.starts.push([el.dataset.pa!, clamp(Math.floor((r.left - left + 2) / S.pw), 0, n - 1)]);
    });
    o.desk.removeChild(m);
    return n;
  }

  const pageHTML = (i: number) => `<div class="rd-pg" data-pg="${i}"><span class="rd-pn">${i + 1}</span></div>`;
  const face = (cls: string, inner: string) => `<div class="rd-face ${cls}">${inner}<i class="rd-shade"></i></div>`;

  function fill(pg: HTMLElement, on: boolean) {
    const old = pg.querySelector(".rd-flow");
    if (on && !old) {
      const d = document.createElement("div");
      d.className = "rd-flow";
      d.lang = o.locale;
      d.style.transform = `translateX(${-Number(pg.dataset.pg) * S.pw}px)`;
      d.innerHTML = flow;
      pg.insertBefore(d, pg.firstChild);
    } else if (!on && old) pg.removeChild(old);
  }

  /** Only leaves within two of where the reader is (and where a turn is going) hold text. */
  function hydrate(a: number, b: number) {
    S.leaves.forEach((lf, j) => {
      const on = (j >= a - 2 && j <= a + 2) || (j >= b - 2 && j <= b + 2);
      if (lf._on === on) return;
      lf._on = on;
      lf.querySelectorAll<HTMLElement>(".rd-pg").forEach((p) => fill(p, on));
    });
  }

  function build(page: number | null) {
    dims();
    flow = flowHTML();
    S.n = measure();
    const n = S.n;
    const plainCover = `<div class="rd-cover-t" lang="${esc(o.locale)}"><b>${esc(o.bookTitle)}</b>${o.byline ? `<span${bylineLang}>${esc(o.byline)}</span>` : ""}</div>`;
    const cover = o.cover && !coverFailed
      ? face("front rd-cover", `<img src="${esc(o.cover.src)}"${o.cover.srcset ? ` srcset="${esc(o.cover.srcset)}" sizes="${S.pw}px"` : ""} width="${S.pw}" height="${S.ph}" alt="" decoding="async">`)
      : face("front rd-cover rd-cover-plain", plainCover);
    const inside = face("back rd-inside", `<div class="rd-plate"><b lang="${esc(o.locale)}">${esc(o.bookTitle)}</b><span>${esc(o.brand)}</span><i></i></div>`);
    const pf = (i: number) => face("front", pageHTML(i));
    const pb = (i: number) => face("back", pageHTML(i));
    const end = (cls: string) => face(cls, `<div class="rd-endpg"><p>${esc(o.endText)}</p></div>`);
    const leaves: string[][] = [[cover, inside]];
    if (S.single) {
      for (let j = 0; j < n; j++) leaves.push([pf(j), face("back", "")]);
      leaves.push([end("front"), face("back", "")]);
    } else {
      for (let k = 0; k < Math.ceil(n / 2); k++) leaves.push([pf(2 * k), 2 * k + 1 < n ? pb(2 * k + 1) : end("back")]);
      if (n % 2 === 0) leaves.push([end("front"), face("back rd-inside", `<div class="rd-plate"><span>${esc(o.brand)}</span></div>`)]);
    }
    S.L = leaves.length;
    let html = `<div class="rd-blk l"></div><div class="rd-blk r"></div><div class="rd-backboard">${esc(o.brand)}</div>`;
    leaves.forEach((l, i) => (html += `<div class="rd-leaf" data-i="${i}">${l[0]}${l[1]}</div>`));
    book.innerHTML = html;
    S.leaves = Array.from(book.querySelectorAll<Leaf>(".rd-leaf"));
    // A cover that cannot load (offline, blocked) becomes the plain bookcloth cover with the title.
    book.querySelector(".rd-cover img")?.addEventListener("error", (event) => {
      coverFailed = true;
      const front = (event.target as HTMLElement).closest(".rd-face");
      if (!front) return;
      front.classList.add("rd-cover-plain");
      front.innerHTML = plainCover + '<i class="rd-shade"></i>';
    }, { once: true });
    S.t = page === null ? 0 : clamp(leafForPage(page, S.single), 0, S.L);
    range.max = String(S.L);
    apply(null);
  }

  function edges() {
    const rb = book.querySelector<HTMLElement>(".rd-blk.r")!, lb = book.querySelector<HTMLElement>(".rd-blk.l")!;
    const rr = Math.min(14, (S.L - S.t) * 2), ll = Math.min(14, S.t * 2), a: string[] = [], b: string[] = [];
    for (let i = 1; i <= rr; i++) a.push(`${i}px ${i * 0.6}px 0 ${i % 2 ? "#e9dfc8" : "#d6c8aa"}`);
    for (let i = 1; i <= ll; i++) b.push(`${-i}px ${i * 0.6}px 0 ${i % 2 ? "#e9dfc8" : "#d6c8aa"}`);
    rb.style.boxShadow = a.join(",") || "none";
    lb.style.boxShadow = b.join(",") || "none";
    rb.style.visibility = S.t >= S.L ? "hidden" : "visible";
    lb.style.visibility = S.t <= 0 || S.single ? "hidden" : "visible";
  }

  const label = () => bookLabel(S.t, S.L, S.n, S.single, o.words);
  const fraction = () => (S.L > 0 ? S.t / S.L : 0);
  const anchorNow = () => (S.t <= 0 ? anchorForPage(S.starts, 0) : anchorForPage(S.starts, pageAtLeaf(S.t, S.single, S.n)));

  function apply(moving: number[] | null) {
    const t = S.t, L = S.L;
    hydrate(t, moving ? S.pt : t);
    S.pt = t;
    S.leaves.forEach((lf, j) => {
      const turned = j < t, turning = !!moving && moving.includes(j);
      lf.style.transform = leafTransform(leafDepth(j, t, turning), turned ? -180 : 0);
      lf.style.zIndex = String(turning ? L + 3 : turned ? j + 1 : L - j + 1);
      lf.style.visibility = S.single && j < t - 1 && !turning ? "hidden" : "visible";
      lf.classList.toggle("is-turning", turning);
    });
    const x = S.single ? 0 : t === 0 ? -S.pw / 2 : t === L ? S.pw / 2 : 0;
    book.style.transform = `translateX(${x}px)`;
    const text = label();
    status.textContent = text;
    range.value = String(t);
    range.setAttribute("aria-valuetext", text);
    // A focused button that becomes disabled would drop focus to the page: hand it to the other way, else the slider.
    const focused = document.activeElement;
    prev.disabled = t <= 0;
    next.disabled = t >= L;
    if (focused === prev && prev.disabled) (next.disabled ? range : next).focus({ preventScroll: true });
    else if (focused === next && next.disabled) (prev.disabled ? range : prev).focus({ preventScroll: true });
    edges();
    o.onSettle(fraction(), text);
  }

  function settle(after: () => void) {
    window.clearTimeout(settleTimer);
    settleTimer = window.setTimeout(() => {
      busy = false;
      apply(null);
      if (live) live.textContent = label();
      after();
      if (pending !== null) {
        const to = pending;
        pending = null;
        go(to);
      }
    }, reduce() ? 20 : TURN_MS + 30);
  }

  function go(to: number) {
    to = clamp(to, 0, S.L);
    if (busy) {
      pending = to;
      return;
    }
    if (to === S.t) return;
    const dir = to > S.t ? 1 : -1;
    if (Math.abs(to - S.t) > 1) {
      // A jump (the slider, Home, End): the leaves in between change sides at once, unanimated, and only the
      // last leaf turns, so one leaf at a time carries will-change and no blank sheets fly past.
      book.classList.add("is-jump");
      S.t = to - dir;
      apply(null);
      void book.offsetWidth;
      book.classList.remove("is-jump");
    }
    busy = true;
    S.t = to;
    apply([dir === 1 ? to - 1 : to]);
    settle(() => o.onTurn(anchorNow(), fraction()));
  }

  // gestures: drag a leaf, swipe, tap the outer edges, tap the middle
  let D: { x: number; y: number; t: number; dir: number; leaf: Leaf | null; i: number; p: number } | null = null;
  let tiltFrame = 0;
  const onDown = (e: PointerEvent) => {
    if (busy || e.button > 0) return;
    D = { x: e.clientX, y: e.clientY, t: Date.now(), dir: 0, leaf: null, i: -1, p: 0 };
    try {
      stage.setPointerCapture(e.pointerId);
    } catch {}
  };
  const onMove = (e: PointerEvent) => {
    if (!D) {
      if (!reduce() && e.pointerType === "mouse" && !tiltFrame) {
        const x = e.clientX;
        tiltFrame = requestAnimationFrame(() => {
          tiltFrame = 0;
          const r = stage.getBoundingClientRect();
          tilt.style.setProperty("--ry", ((x - r.left) / r.width - 0.5) * 10 + "deg");
        });
      }
      return;
    }
    const dx = e.clientX - D.x, dy = e.clientY - D.y;
    if (!D.dir && Math.abs(dx) > 8 && Math.abs(dx) > Math.abs(dy)) {
      const sel = window.getSelection();
      if (sel && !sel.isCollapsed && sel.anchorNode && o.desk.contains(sel.anchorNode)) {
        D = null; // a drag that is selecting text does not turn the page
        return;
      }
      const dir = dx < 0 ? 1 : -1, i = dir === 1 ? S.t : S.t - 1;
      if (i < 0 || i >= S.L) {
        D = null;
        return;
      }
      D.dir = dir;
      D.i = i;
      D.leaf = S.leaves[i];
      hydrate(S.t, S.t + dir);
      D.leaf.classList.add("is-drag", "is-turning");
      D.leaf.style.zIndex = String(S.L + 3);
      D.leaf.style.visibility = "visible";
      stage.classList.add("is-grabbing");
    }
    if (D.leaf) {
      let p = clamp(Math.abs(dx) / (S.pw * (S.single ? 0.9 : 1)), 0, 1);
      if ((D.dir === 1 && dx > 0) || (D.dir === -1 && dx < 0)) p = 0;
      D.p = p;
      const ang = D.dir === 1 ? -180 * p : -180 * (1 - p);
      D.leaf.style.transform = leafTransform(leafDepth(D.i, S.t, true), ang);
      D.leaf.style.setProperty("--shade", (Math.sin((Math.abs(ang) * Math.PI) / 180) * 0.8).toFixed(2));
    }
  };
  const onUp = (e: PointerEvent) => {
    if (!D) return;
    const d = D;
    D = null;
    stage.classList.remove("is-grabbing");
    if (d.leaf) {
      const v = Math.abs(e.clientX - d.x) / Math.max(1, Date.now() - d.t);
      const done = d.p > 0.36 || (v > 0.45 && d.p > 0.08);
      d.leaf.classList.remove("is-drag");
      busy = true;
      const before = S.t;
      S.t = done ? S.t + d.dir : S.t;
      apply([d.i]);
      settle(() => {
        if (S.t !== before) o.onTurn(anchorNow(), fraction());
      });
    } else if (Math.abs(e.clientX - d.x) < 8 && Math.abs(e.clientY - d.y) < 8) {
      const r = stage.getBoundingClientRect(), fx = (e.clientX - r.left) / r.width;
      if (fx > 0.7) go(S.t + 1);
      else if (fx < 0.3) go(S.t - 1);
      else o.onMiddle();
    }
  };
  const onLeave = () => {
    if (!D && !reduce()) tilt.style.setProperty("--ry", "0deg");
  };
  const onKey = (e: KeyboardEvent) => {
    if (!active || e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey) return;
    const target = e.target as HTMLElement;
    if (target.closest("input, textarea, select, [contenteditable], dialog[open]") && target !== range) return;
    if (o.desk.classList.contains("is-immersive") && (e.key === "Escape" || e.key === "Tab")) {
      o.onMiddle(); // leave immersive mode: the controls come back; Tab then moves focus as usual
      if (e.key === "Escape") e.preventDefault();
      return;
    }
    // Keys on the top bar's links and buttons (and other controls outside the desk) keep their own meaning.
    if (target.closest(".reader-toolbar, a, button, [role=radio], [role=tab], [role=menuitem]") && !o.desk.contains(target)) return;
    if (target === range && e.key.startsWith("Arrow")) return; // the slider moves itself
    const plain = target === document.body || target.id === "main" || !!target.closest("#rd-desk");
    if (e.key === "ArrowRight" || e.key === "PageDown" || (e.key === " " && plain && target.tagName !== "BUTTON")) go(S.t + 1);
    else if (e.key === "ArrowLeft" || e.key === "PageUp") go(S.t - 1);
    else if (e.key === "Home" && plain) go(0);
    else if (e.key === "End" && plain) go(S.L);
    else return;
    e.preventDefault();
  };
  let resizeTimer = 0;
  let lastWidth = window.innerWidth, lastHeight = window.innerHeight;
  const onResize = () => {
    if (!active) return;
    // A phone's address bar shows and hides on scroll: only a real size change lays the pages out again.
    if (Math.abs(window.innerWidth - lastWidth) < 2 && Math.abs(window.innerHeight - lastHeight) < 80) return;
    lastWidth = window.innerWidth;
    lastHeight = window.innerHeight;
    window.clearTimeout(resizeTimer);
    resizeTimer = window.setTimeout(() => rebuild(), 180);
  };
  stage.addEventListener("pointerdown", onDown);
  stage.addEventListener("pointermove", onMove);
  stage.addEventListener("pointerup", onUp);
  stage.addEventListener("pointercancel", onUp);
  stage.addEventListener("pointerleave", onLeave);
  document.addEventListener("keydown", onKey);
  window.addEventListener("resize", onResize);
  next.addEventListener("click", () => go(S.t + 1));
  prev.addEventListener("click", () => go(S.t - 1));
  range.addEventListener("input", () => go(Number(range.value)));

  const pageOf = (anchor: string | null | undefined) => {
    const hit = anchor ? S.starts.find(([a]) => a === anchor) : undefined;
    return hit ? hit[1] : null;
  };
  /** Lays the pages out again (size, settings, highlights) and keeps the reader on the same paragraph. */
  function rebuild() {
    if (!active) return;
    const anchor = S.t > 0 ? anchorNow() : null;
    build(S.t > 0 ? pageOf(anchor) ?? 0 : null);
  }
  return {
    get active() {
      return active;
    },
    /** Opens the book at a paragraph (the cover when there is no place yet). */
    open(anchor: string | null, at: { cover: boolean }) {
      active = true;
      lastWidth = window.innerWidth;
      lastHeight = window.innerHeight;
      build(null);
      const page = pageOf(anchor);
      if (!at.cover && page !== null) {
        S.t = clamp(leafForPage(page, S.single), 0, S.L);
        apply(null);
      }
    },
    close() {
      active = false;
      window.clearTimeout(settleTimer);
      busy = false;
      pending = null;
      book.innerHTML = "";
      S.leaves = [];
    },
    setStyle(next: BookStyle) {
      const same = JSON.stringify(next) === JSON.stringify(style);
      style = next;
      if (!same) rebuild();
    },
    refresh: rebuild,
    goToAnchor(anchor: string) {
      const page = pageOf(anchor);
      if (page === null || !active) return;
      const t = clamp(leafForPage(page, S.single), 0, S.L);
      if (t === S.t) return;
      window.clearTimeout(settleTimer);
      busy = false;
      pending = null;
      book.classList.add("is-jump");
      S.t = t;
      apply(null);
      void book.offsetWidth;
      book.classList.remove("is-jump");
    },
    anchor: anchorNow,
    fraction,
    go,
    destroy() {
      stage.removeEventListener("pointerdown", onDown);
      stage.removeEventListener("pointermove", onMove);
      stage.removeEventListener("pointerup", onUp);
      stage.removeEventListener("pointercancel", onUp);
      stage.removeEventListener("pointerleave", onLeave);
      document.removeEventListener("keydown", onKey);
      window.removeEventListener("resize", onResize);
    },
  };
}
export type Book = ReturnType<typeof createBook>;
