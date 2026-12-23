// Every measurement the runner takes inside a page, for all drivers. It only measures; rules.mjs decides.
// One function with nothing outside it, because Playwright and WebDriver both send its source into the page.
// `ask` is [name of a measurement, its argument].
export async function measureInPage(ask) {
  const [name, argument] = ask;
  const CONTROLS = "a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=tab],[role=slider]";
  const BENGALI = /[\u0980-\u09ff]/;
  const all = (selector, root) => [...(root || document).querySelectorAll(selector)];
  const box = (rect) => ({ x: Math.round(rect.x), y: Math.round(rect.y), width: Math.round(rect.width), height: Math.round(rect.height) });
  const shown = (element) => {
    if (element.closest("[hidden],template")) return false;
    const rect = element.getBoundingClientRect();
    if (rect.width <= 1 || rect.height <= 1 || rect.right <= 0 || rect.bottom + scrollY <= 0) return false;
    if (element.checkVisibility && !element.checkVisibility()) return false;
    return getComputedStyle(element).visibility !== "hidden";
  };
  const describe = (element) => {
    const mark = element.id ? `#${element.id}` : element.classList.length ? `.${element.classList[0]}` : "";
    const words = (element.getAttribute("aria-label") || element.textContent || "").replace(/\s+/g, " ").trim().slice(0, 40);
    return `${element.tagName}${mark}${words ? ` "${words}"` : ""}`;
  };
  const viewport = () => {
    const visual = window.visualViewport;
    return { width: document.documentElement.clientWidth, height: innerHeight, dpr: devicePixelRatio, screen: { width: screen.width, height: screen.height },
      visual: visual ? { width: visual.width, height: visual.height, offsetTop: visual.offsetTop, offsetLeft: visual.offsetLeft, scale: visual.scale }
        : { width: innerWidth, height: innerHeight, offsetTop: 0, offsetLeft: 0, scale: 1 },
      standalone: matchMedia("(display-mode: standalone)").matches };
  };
  /** Elements that stay in the window while the page moves under them. */
  const staying = () => all("body *").filter((element) => /^(fixed|sticky)$/.test(getComputedStyle(element).position) && shown(element));
  const barName = (element) => element.id || element.classList[0] || element.tagName;
  const inBar = (bars, node) => bars.find((bar) => bar.contains(node));
  const instantly = (x, y) => window.scrollTo({ left: x, top: y, behavior: "instant" });
  /** A link may answer for a whole card: its ::after is stretched over the nearest positioned box. */
  const stretched = (control) => {
    const after = getComputedStyle(control, "::after");
    return after.content !== "none" && after.position === "absolute" && [after.top, after.right, after.bottom, after.left].every((side) => side === "0px");
  };
  /** The part of the screen that answers for a control: a box or radio button is used through its label too. */
  const target = (control) => {
    let { left, top, right, bottom } = ((stretched(control) && control.offsetParent) || control).getBoundingClientRect();
    const label = /^(checkbox|radio)$/.test(control.type) && (control.closest("label") || (control.id && document.querySelector(`label[for="${CSS.escape(control.id)}"]`)));
    if (label && shown(label)) {
      const other = label.getBoundingClientRect();
      if (!shown(control)) ({ left, top, right, bottom } = other);
      else [left, top, right, bottom] = [Math.min(left, other.left), Math.min(top, other.top), Math.max(right, other.right), Math.max(bottom, other.bottom)];
    }
    return { width: right - left, height: bottom - top, usable: shown(control) || Boolean(label && shown(label)) };
  };
  const insideSentence = (element) => element.tagName === "A" && getComputedStyle(element).display === "inline"
    && [...element.parentElement.childNodes].some((node) => node !== element && node.textContent.trim().length > 1);

  if (name === "location") return { url: location.href, path: location.pathname, search: location.search, ready: document.readyState };
  // What was actually shown: where, how the server answered, which design and whether a member is signed in.
  if (name === "landed") {
    let status = performance.getEntriesByType("navigation")[0]?.responseStatus || null;
    // Safari does not say what a navigation was answered, so the address is asked once more.
    if (status === null) status = await fetch(location.href, { cache: "no-store" }).then((response) => response.status, () => null);
    return { url: location.href, path: location.pathname, status, design: document.body.classList.contains("tt"), member: document.body.dataset.member === "true" };
  }
  if (name === "viewport") return viewport();
  if (name === "layout") {
    const at = scrollY, view = viewport();
    // Halfway down, so that sticky parts are stuck.
    instantly(0, Math.min(600, (document.documentElement.scrollHeight - innerHeight) / 2));
    const probe = document.body.appendChild(document.createElement("div"));
    const safeArea = {};
    for (const side of ["top", "right", "bottom", "left"]) {
      probe.style.paddingTop = `env(safe-area-inset-${side}, 0px)`;
      safeArea[side] = parseFloat(getComputedStyle(probe).paddingTop) || 0;
    }
    probe.remove();
    const stuck = staying().filter((element) => {
      const style = getComputedStyle(element), rect = element.getBoundingClientRect();
      return style.position === "fixed" || Math.abs(rect.top - parseFloat(style.top)) < 2 || Math.abs(innerHeight - rect.bottom - parseFloat(style.bottom)) < 2;
    });
    const bars = stuck.filter((element) => !stuck.some((other) => other !== element && other.contains(element))).map((element) => ({
      name: barName(element), rect: box(element.getBoundingClientRect()),
      controls: all(CONTROLS, element).filter(shown).map((control) => ({ label: describe(control), ...box(control.getBoundingClientRect()) })) }));
    const clipped = (element) => {
      for (let holder = element.parentElement; holder && holder !== document.body; holder = holder.parentElement)
        if (getComputedStyle(holder).overflowX !== "visible") return true;
      return false;
    };
    const cut = all("body *").filter((element) => !element.closest("svg,script,style") && shown(element)
      && (element.matches(CONTROLS) || [...element.childNodes].some((node) => node.nodeType === 3 && node.data.trim()))
      && (element.getBoundingClientRect().right > view.width + 1 || element.getBoundingClientRect().left < -1) && !clipped(element));
    instantly(0, at);
    return { path: location.pathname, viewport: view, overflowPx: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      cut: cut.slice(0, 8).map(describe), safeArea, bars,
      viewportFit: /viewport-fit\s*=\s*cover/.test(document.querySelector("meta[name=viewport]")?.content || "") ? "cover" : "auto" };
  }
  if (name === "controls") return all(CONTROLS).map((control) => ({ control, area: target(control) })).filter(({ area }) => area.usable)
    .map(({ control, area }) => ({ label: describe(control), width: Math.round(area.width * 10) / 10, height: Math.round(area.height * 10) / 10, inline: insideSentence(control) }));
  if (name === "covered") {
    const at = scrollY, bars = staying(), found = [];
    for (const control of all(CONTROLS).filter((element) => shown(element) && !inBar(bars, element))) {
      control.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" });
      // Then to the middle of what the bars leave free: the question is whether a reader can bring it clear of them.
      const across = bars.map((bar) => bar.getBoundingClientRect()).filter((bar) => bar.width >= innerWidth * 0.9);
      const top = Math.max(0, ...across.filter((bar) => bar.top + bar.height / 2 < innerHeight / 2).map((bar) => bar.bottom));
      const bottom = Math.min(innerHeight, ...across.filter((bar) => bar.top + bar.height / 2 >= innerHeight / 2).map((bar) => bar.top));
      const first = control.getBoundingClientRect();
      window.scrollBy({ top: first.y + first.height / 2 - (top + bottom) / 2, behavior: "instant" });
      const rect = control.getBoundingClientRect(), hit = document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2);
      const bar = hit && !control.contains(hit) && inBar(bars, hit);
      if (bar) found.push({ target: describe(control), by: barName(bar) });
    }
    instantly(0, at);
    return found.slice(0, 10);
  }
  if (name === "end") {
    const at = scrollY;
    instantly(0, document.documentElement.scrollHeight);
    const bars = staying(), below = bars.map((bar) => ({ bar, rect: bar.getBoundingClientRect() })).filter(({ rect }) => rect.top > innerHeight / 2);
    const hidden = [], walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), range = document.createRange();
    while (walker.nextNode() && hidden.length < 8) {
      const node = walker.currentNode, parent = node.parentElement;
      if (!node.data.trim() || parent.closest("script,style,svg") || inBar(bars, parent) || !shown(parent)) continue;
      range.selectNodeContents(node);
      const rect = range.getBoundingClientRect();
      const under = rect.width > 1 && below.find((bar) => rect.bottom > bar.rect.top + 1 && rect.top < bar.rect.bottom && rect.right > bar.rect.left && rect.left < bar.rect.right);
      if (under) hidden.push({ text: node.data.trim().slice(0, 40), by: barName(under.bar) });
    }
    instantly(0, at);
    return { hidden };
  }
  if (name === "a11y") {
    const named = (control) => (control.getAttribute("aria-label") || control.getAttribute("title") || (control.getAttribute("aria-labelledby") || "").split(" ")
      .map((id) => document.getElementById(id)?.textContent || "").join("") || [...(control.labels || [])].map((label) => label.textContent).join("")
      || (/^(submit|button|reset)$/.test(control.type) && control.value) || (control.matches("input,select,textarea") ? "" : control.textContent)
      || all("img[alt],svg title", control).map((part) => part.getAttribute("alt") || part.textContent).join("")).trim();
    const unmarked = [], walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const { data, parentElement } = walker.currentNode;
      if (BENGALI.test(data) && !parentElement.closest("script,style") && parentElement.closest("[lang]")?.getAttribute("lang") !== "bn")
        unmarked.push(`${describe(parentElement)}`);
    }
    const meta = document.querySelector("meta[name=viewport]")?.content || "";
    return { unnamed: all(CONTROLS).filter((control) => shown(control) && !named(control)).slice(0, 8).map(describe),
      withoutAlt: all("img:not([alt])").slice(0, 8).map(describe), headings: all("h1").length, lang: document.documentElement.lang,
      zoomBlocked: /user-scalable\s*=\s*(no|0)/.test(meta) || parseFloat(/maximum-scale\s*=\s*([\d.]+)/.exec(meta)?.[1] || "9") < 2,
      unmarkedBengali: unmarked.slice(0, 8) };
  }
  if (name === "fonts") {
    await document.fonts.ready;
    const texts = all("body *").filter((element) => !element.closest("svg,script,style,select") && shown(element));
    const own = (element, pattern) => [...element.childNodes].some((node) => node.nodeType === 3 && pattern.test(node.data));
    const latin = (element) => own(element, /[A-Za-z]{3}/) && !own(element, BENGALI);
    // Bengali in the page's content first: the header's language switch is not the page's Bengali.
    const bengali = texts.filter((element) => own(element, BENGALI));
    const chosen = { bn: bengali.find((element) => element.closest("main")) || bengali[0], display: texts.find((element) => element.matches("h1,h2,h3") && latin(element)),
      ui: texts.find((element) => element.matches("p,a,label,button,span,li") && latin(element)) };
    for (const element of all("[data-device-font]")) element.removeAttribute("data-device-font");
    const samples = [];
    for (const [key, element] of Object.entries(chosen)) {
      if (!element) continue;
      element.setAttribute("data-device-font", key);
      samples.push({ key, stack: getComputedStyle(element).fontFamily, text: element.textContent.trim().slice(0, 40), platform: null, main: Boolean(element.closest("main")) });
    }
    return { loaded: [...new Set([...document.fonts].filter((face) => face.status === "loaded").map((face) => face.family.replace(/["']/g, "")))], samples };
  }
  if (name === "mark") {
    for (const element of all("[data-device-target]")) element.removeAttribute("data-device-target");
    const element = all(argument.selector).find(shown);
    if (!element) return null;
    element.setAttribute("data-device-target", "");
    if (argument.scroll) element.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" });
    return box(element.getBoundingClientRect());
  }
  if (name === "count") return all(argument).filter(shown).length;
  if (name === "has-focus") return Boolean(document.activeElement?.matches(argument));
  if (name === "value") return document.querySelector(argument)?.value ?? null;
  // Empties a field before a new value is typed into it.
  if (name === "empty") {
    const field = document.querySelector(argument);
    if (!field) return false;
    Object.getOwnPropertyDescriptor(field.constructor.prototype, "value").set.call(field, "");
    field.dispatchEvent(new Event("input", { bubbles: true }));
    return true;
  }
  if (name === "focused") {
    const element = document.activeElement;
    if (!element || element === document.body) return null;
    const rect = element.getBoundingClientRect(), hit = document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2);
    const bar = hit && !element.contains(hit) && ![...(element.labels || [])].some((label) => label.contains(hit)) && (inBar(staying(), hit) || hit);
    return { target: describe(element), rect: box(rect), visual: viewport().visual, coveredBy: bar ? barName(bar) : null };
  }
  if (name === "blur") return void document.activeElement?.blur();
  if (name === "audio") {
    const players = all("audio"), player = players.find((audio) => !audio.paused) || players[0];
    return player ? { time: player.currentTime, paused: player.paused, duration: Number.isFinite(player.duration) ? player.duration : 0,
      part: player.getAttribute("aria-label") || "", src: player.currentSrc } : null;
  }
  if (name === "menu") {
    const button = document.querySelector(".tt-menu-btn");
    return { button: Boolean(button && shown(button)), expanded: button?.getAttribute("aria-expanded") === "true", links: all(".tt-nav a").filter(shown).length };
  }
  if (name === "remember") return void (window.deviceSameDocument = true);
  if (name === "same-document") return window.deviceSameDocument === true;
  // Where on the screen a tap arrives in the page: a clear sheet takes it, so that nothing under it is pressed.
  if (name === "catch-tap") {
    document.getElementById("device-sheet")?.remove();
    const sheet = document.body.appendChild(document.createElement("div"));
    sheet.id = "device-sheet";
    Object.assign(sheet.style, { position: "fixed", left: "0", top: "0", right: "0", bottom: "0", zIndex: "2147483647", touchAction: "none" });
    window.deviceTap = null;
    for (const type of ["pointerdown", "click"]) sheet.addEventListener(type, (event) => {
      event.preventDefault();
      event.stopPropagation();
      if (type === "pointerdown") window.deviceTap = { x: event.clientX, y: event.clientY };
    });
    return true;
  }
  if (name === "caught-tap") {
    document.getElementById("device-sheet")?.remove();
    return window.deviceTap;
  }
  // For a driver that cannot read the browser's console: what goes wrong from now on in this document.
  if (name === "watch" && !window.deviceFaults) {
    window.deviceFaults = [];
    addEventListener("error", (event) => window.deviceFaults.push(`script: ${event.message}`));
    addEventListener("unhandledrejection", (event) => window.deviceFaults.push(`promise: ${event.reason}`));
    addEventListener("securitypolicyviolation", (event) => window.deviceFaults.push(`policy: ${event.violatedDirective} ${event.blockedURI}`));
    const error = console.error.bind(console);
    console.error = (...parts) => { window.deviceFaults.push(`console: ${parts.join(" ")}`); error(...parts); };
  }
  if (name === "faults") return (window.deviceFaults || []).splice(0);
  return null;
}
