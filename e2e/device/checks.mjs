// What is done on the device, the same for every driver: the pages, the forms and the keyboard, the reader, and the
// audiobook playing while its reader moves about. `record` takes each outcome, its geometry and its screenshots.
import * as rules from "./rules.mjs";

const EN = "20000000-0000-4000-8000-000000000001", BN = "20000000-0000-4000-8000-000000000002";
const pause = (ms) => new Promise((done) => setTimeout(done, ms));

/** What no driver here can decide. It is written into every evidence file. */
export const MANUAL = [
  "Installed app: add to the home screen from Chrome (Install app) and Safari (Share > Add to Home Screen); look at the icon, the name, the status bar, the splash screen and the bars with no browser toolbar, in both orientations.",
  "Notch, rounded corners and home indicator: look at the landscape screenshots and the device itself; nothing covers them in an automated measurement of a page without viewport-fit=cover.",
  "The keyboard's own keys: Next, Done and Go move and submit as expected; autofill and password suggestions do not cover the field.",
  "Audio with the screen locked, after a phone call, through headphones and from the lock-screen controls.",
  "Bengali text: conjuncts and vowel signs read correctly to someone who reads Bengali.",
  "Screen reader (VoiceOver, TalkBack): menu, forms, reader and player.",
];

/** The waits, which the tests of this file take away. */
const REAL = { pause, timeout: 12000 };

async function until(what, { pause, timeout: ms }) {
  const end = Date.now() + ms;
  for (;;) {
    try {
      const value = await what();
      if (value) return value;
    } catch (error) {
      if (Date.now() > end) throw error; // while a page is being replaced, asking it anything fails
    }
    if (Date.now() > end) return null;
    await pause(250);
  }
}

export async function runChecks(driver, site, record, waits = REAL) {
  const { pause } = waits;
  const wait = (what) => until(what, waits);
  let shape = "";
  const add = (id, page, result) => record.test({ id, page, shape, ...result });
  /** One step of the run: if it breaks, that is its outcome, and the run goes on. */
  const step = async (id, page, body) => {
    try {
      return await body();
    } catch (error) {
      add(id, page, { outcome: "fail", detail: error.message.split("\n")[0] });
      await record.screenshot(`${shape}-${page}-broken`, driver).catch(() => {});
    }
  };
  const path = async () => (await driver.probe("location")).path;
  const skip = (detail) => ({ outcome: "skip", detail });
  const fail = (detail) => ({ outcome: "fail", detail });
  const settle = async () => {
    await wait(async () => (await driver.probe("location")).ready === "complete");
    await driver.probe("fonts");
    await pause(500);
  };
  /** Loads a page and makes sure it is that page: a new document, on the address asked for, answered, in the new design. */
  const open = async (address, { within } = {}) => {
    const asked = site.base + address;
    await driver.probe("remember"); // marks the document being left
    await driver.navigate(asked);
    const loaded = await wait(async () => !(await driver.probe("same-document")) && (await driver.probe("location")).ready === "complete");
    if (!loaded) throw new Error(`${address} did not load`);
    await settle();
    const problem = rules.landingProblem(await driver.probe("landed"), asked, { within });
    if (problem) throw new Error(problem);
  };
  /** A turn that does not happen is a failure of the run, and the shape stays the one the device is really in. */
  const turnTo = async (name) => {
    if (await driver.shape(name)) {
      shape = name;
      return true;
    }
    record.test({ id: "orientation", page: "all", shape: name, ...fail(`the device was not turned to ${name}; nothing was checked in it`) });
    return false;
  };
  const faults = async (page) => add("no-console-errors-or-policy-violations", page, rules.noFaults(await driver.faults(), driver.completeFaults));

  async function geometry(page) {
    const layout = await driver.probe("layout");
    record.geometry(shape, page, layout);
    add("bars-present", page, rules.barsPresent(layout, page));
    add("no-sideways-scroll", page, rules.noSidewaysScroll(layout));
    add("safe-areas", page, rules.safeArea(layout));
    add("fixed-bars-fit", page, rules.barsFit(layout));
    add("room-between-bars", page, rules.roomBetweenBars(layout));
    add("nothing-stays-under-a-bar", page, rules.nothingUnderBars(await driver.probe("covered")));
    add("end-of-page-clear", page, rules.endClear(await driver.probe("end")));
  }

  const inspect = (page, address, options) => step("page", page, async () => {
    await driver.faults();
    await open(address, options);
    await record.screenshot(`${shape}-${page}`, driver);
    await geometry(page);
    const controls = await driver.probe("controls");
    add("touch-targets-24", page, rules.targetMinimum(controls));
    add("touch-targets-44", page, rules.targetComfort(controls));
    add("basic-accessibility", page, rules.basicAccessibility(await driver.probe("a11y")));
    add("fonts-loaded-and-used", page, rules.fontsUsed(await driver.fonts(), { bengali: page.endsWith("-bengali") }));
    await faults(page);
  });

  /** Whether the field that was tapped has the cursor and is in sight. */
  const focusedField = async (selector) => ((await driver.probe("has-focus", selector)) ? rules.focusedVisible(await driver.probe("focused"))
    : fail(`the tap did not put the cursor in ${selector}`));
  const visibleHeight = async () => (await driver.probe("viewport")).visual.height;
  const opening = async (before) => rules.keyboardOpened({ before, after: await visibleHeight(), inputShown: await driver.keyboardShown(), unsure: driver.keyboard.unsure });
  const NOT_OPENED = "the keyboard did not open, so this was not checked";

  /** A tap on a field: the keyboard comes up, the field stays in sight, and closing the keyboard stays on the page. */
  const keyboard = (page, address, selector) => step("keyboard", page, async () => {
    await open(address);
    if (!driver.keyboard.real) {
      add("keyboard-opens", page, skip("a desktop browser has no on-screen keyboard"));
      await driver.shortWindow(true);
      await driver.tap(selector);
      add("field-visible-in-short-window", page, await focusedField(selector));
      await record.screenshot(`${shape}-${page}-short-window`, driver);
      await driver.shortWindow(false);
      return;
    }
    if (await driver.keyboardShown()) await driver.closeKeyboard?.();
    const before = await visibleHeight(), urlBefore = (await driver.probe("location")).url;
    await driver.tap(selector);
    await pause(800);
    const opened = await opening(before);
    add("keyboard-opens", page, opened);
    if (opened.outcome !== "pass") {
      const unchecked = { outcome: opened.outcome === "manual" ? "manual" : "skip", detail: NOT_OPENED };
      add("focused-field-visible", page, unchecked);
      add("keyboard-closes", page, unchecked);
      await record.screenshot(`${shape}-${page}-keyboard`, driver, true);
      return void (await driver.probe("blur"));
    }
    add("focused-field-visible", page, await focusedField(selector));
    await record.screenshot(`${shape}-${page}-keyboard`, driver, true); // the whole screen: the keyboard has to be seen
    if (!driver.closeKeyboard) {
      add("keyboard-closes", page, { outcome: "manual", detail: "close the keyboard with Done: the page must stay and fill the screen again" });
      return void (await driver.probe("blur"));
    }
    await driver.closeKeyboard();
    const closed = await visibleHeight();
    add("keyboard-closes", page, rules.keyboardClosed({ before, after: closed, inputShown: await driver.keyboardShown(), urlBefore, urlAfter: (await driver.probe("location")).url }));
    await driver.probe("blur");
  });

  async function write(selector, text) {
    await driver.tap(selector);
    if (!(await driver.probe("has-focus", selector))) throw new Error(`a tap on ${selector} did not put the cursor there`);
    await driver.type(text);
  }
  const put = async () => driver.closeKeyboard?.();
  const result = (ok, detail) => ({ outcome: ok ? "pass" : "fail", detail });

  const signIn = () => step("sign-in", "sign-in", async () => {
    await open("/en/sign-in/");
    await write("#auth-email", site.people.member);
    await write("#auth-password", site.password);
    await put();
    await driver.tap("form[data-auth-form] input[name=password_purpose_consent]");
    await driver.tap("form[data-auth-form] button[type=submit]");
    const signedIn = await wait(async () => {
      const at = await driver.probe("landed");
      return at.member && !at.path.includes("sign-in");
    });
    add("sign-in-with-the-seeded-account", "sign-in", result(signedIn, signedIn ? "" : "no member is signed in"));
    return signedIn;
  });

  const search = () => step("search", "search", async () => {
    await open("/en/search/");
    const before = await visibleHeight();
    await write("#lib-q", "river");
    add("field-visible-while-typing", "search", !driver.keyboard.real ? skip("a desktop browser has no on-screen keyboard")
      : (await opening(before)).outcome === "pass" ? await focusedField("#lib-q") : skip(NOT_OPENED));
    await driver.enter();
    const found = await wait(async () => {
      const at = await driver.probe("landed");
      return new URL(at.url).searchParams.get("q") === "river" && at.design && at.status < 400 && (await driver.probe("count", `main a[href*="/titles/${EN}/"]`));
    });
    add("search-finds-the-seeded-title", "search", result(found, found ? "" : "no result for \"river\""));
  });

  /** Saves a display name no earlier run can have left there. */
  const account = () => step("account-form", "settings", async () => {
    const field = "main input[name=display_name]", value = `Replica ${Date.now().toString(36)}`;
    await open("/en/settings/");
    if (!(await wait(() => driver.probe("count", field)))) throw new Error("the account form did not appear");
    await driver.probe("empty", field);
    await write(field, value);
    await put();
    const typed = await driver.probe("value", field);
    await driver.tap("main form:has(input[name=display_name]) button");
    await pause(1500);
    await open("/en/settings/");
    const saved = typed === value && (await wait(async () => (await driver.probe("value", field)) === value));
    add("account-form-saves", "settings", result(saved, saved ? "" : typed === value ? "the new name was not kept" : `typing left "${typed}" in the field`));
    await faults("settings");
  });

  const reader = () => step("reader", "reader", async () => {
    await driver.faults();
    await open(`/en/read/${EN}/`, { within: true });
    const first = await path();
    await driver.tap(`#reader a[href*="/en/read/${EN}/"]`);
    const next = await wait(async () => (await path()) !== first);
    add("reader-next-chapter", "reader", result(next, next ? "" : "the other chapter did not open"));
    if (!next) return void add("reader-back", "reader", skip("not checked: the other chapter did not open"));
    await settle();
    await driver.back();
    const back = await wait(async () => (await path()) === first);
    add("reader-back", "reader", result(back, back ? "the back key or gesture returned to the first chapter" : "back did not return"));
    await faults("reader");
  });

  const playing = () => driver.probe("audio");
  const moving = async () => {
    const first = await playing();
    await pause(1500);
    return rules.audioAdvances([first, await playing()]);
  };

  /** The full player's own controls, each of which has to move the position or change the part. */
  async function controls() {
    const back = ".pl-deck > .pl-rnd:has(+ .pl-play)", forward = ".pl-deck > .pl-play + .pl-rnd";
    const press = (id, selector, judge, arrived = async () => {}) => step(id, "play", async () => {
      const before = await playing();
      await driver.tap(selector);
      await arrived(before);
      await pause(500);
      add(id, "play", judge(before, await playing()));
    });
    const start = await playing();
    // A tap in the middle of the scrubber proves nothing from the middle.
    if (start && Math.abs(start.time - start.duration / 2) <= 12) for (let again = 0; again < 2; again++) await driver.tap(back);
    await press("audio-scrubber", ".pl-wave", (before, after) => rules.audioScrubbed(before, after, 0.5));
    await press("audio-forward-30", forward, (before, after) => rules.audioSkipped(before, after, 30));
    await press("audio-back-15", back, (before, after) => rules.audioSkipped(before, after, -15));
    await press("audio-part-change", ".parts-list > li > button:not([aria-current])", rules.audioPartChanged,
      (before) => wait(async () => (await playing())?.src !== before?.src));
    add("audio-advances-after-the-controls", "play", await moving());
  }

  const listening = (portrait, landscape) => step("audiobook", "play", async () => {
    if (!(await turnTo(portrait))) return;
    await driver.faults();
    await open(`/en/play/${EN}/`);
    if (!(await wait(() => driver.probe("count", ".pl-play")))) throw new Error("the player did not appear");
    await driver.tap(".pl-play");
    await wait(async () => (await playing())?.time > 0);
    add("audio-plays", "play", await moving());
    await controls();
    await driver.probe("remember");
    const library = '.tt-nav a[href="/en/explore/"]';
    const closed = await driver.probe("menu");
    if (closed.button) {
      await driver.tap(".tt-menu-btn");
      const menu = await driver.probe("menu"), opened = menu.expanded && menu.links > 0;
      add("header-menu-opens", "play", result(opened, `${menu.links} links shown`));
      await record.screenshot(`${shape}-play-menu`, driver);
      add("audio-advances-with-menu-open", "play", opened ? await moving() : fail("the menu did not open"));
    } else add("header-menu-opens", "play", closed.links ? skip("a window this wide shows the links themselves") : fail("there is no menu button and no link is shown"));
    await driver.tap(library);
    if (!(await wait(async () => (await path()) === "/en/explore/"))) throw new Error("the menu link did not open /en/explore/");
    await settle();
    add("page-change-keeps-the-document", "explore", result(await driver.probe("same-document"), ""));
    add("audio-advances-after-page-change", "explore", await moving());
    const mini = "#persistent-media .player-mini";
    add("mini-player-shown", "explore", result(await driver.probe("count", mini), ""));
    await record.screenshot(`${shape}-mini-player`, driver);
    await geometry("explore-with-mini-player");
    if (await turnTo(landscape)) {
      add("audio-advances-after-rotation", "explore", await moving());
      await record.screenshot(`${shape}-mini-player`, driver);
      await geometry("explore-with-mini-player");
      await turnTo(portrait);
    }
    await driver.tap(".tt-head__home");
    if (!(await wait(async () => (await path()) === "/en/"))) throw new Error("the header's home link did not open /en/");
    await settle();
    add("audio-advances-after-page-change", "home", await moving());
    const was = await playing();
    await driver.tap("#persistent-media .pl-play");
    await pause(500);
    add("mini-player-pauses", "home", was && !was.paused ? result((await playing())?.paused, "") : fail("the audio was not playing, so pausing proves nothing"));
    await faults("audiobook");
  });

  const shapes = driver.pairs.flat();
  for (const name of shapes) {
    if (!(await turnTo(name))) continue;
    for (const [page, address] of [["home", "/en/"], ["explore", "/en/explore/"], ["search-results", "/en/search/?q=river"], ["title", `/en/titles/${EN}/`],
      ["title-bengali", `/en/titles/${BN}/`], ["sample", `/en/play/${EN}/preview/`], ["learn", "/en/learn/"], ["contact", "/en/contact/"], ["sign-in", "/en/sign-in/"], ["sign-up", "/en/sign-up/"]])
      await inspect(page, address);
    await keyboard("sign-in-email", "/en/sign-in/", "#auth-email");
    await keyboard("sign-in-password", "/en/sign-in/", "#auth-password");
    await keyboard("sign-up-name", "/en/sign-up/", "#display-name");
    await keyboard("search-box", "/en/search/", "#lib-q");
  }
  await turnTo(shapes[0]);
  await search();
  if (!(await signIn())) return void add("member-pages", "all", { outcome: "fail", detail: "not checked: the sign-in failed" });
  await account();
  for (const name of shapes) {
    if (!(await turnTo(name))) continue;
    for (const [page, address] of [["vault", "/en/vault/"], ["vault-lists", "/en/vault/?tab=lists"], ["settings", "/en/settings/"], ["reader", `/en/read/${EN}/`],
      ["reader-bengali", `/en/read/${BN}/`], ["play", `/en/play/${EN}/`]])
      await inspect(page, address, { within: address.startsWith("/en/read/") }); // the reader sends a member on to their chapter
    await keyboard("new-list-name", "/en/vault/?tab=lists", "main form input[name=name]");
    await keyboard("account-name", "/en/settings/", "main input[name=display_name]");
    await keyboard("account-new-password", "/en/settings/", "main input[name=new_password]");
    await reader();
  }
  for (const [portrait, landscape] of driver.pairs) await listening(portrait, landscape);
  for (const detail of MANUAL) record.test({ id: "by-hand", page: "all", shape: "all", outcome: "manual", detail });
}
