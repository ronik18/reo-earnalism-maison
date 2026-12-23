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

async function until(what, ms = 12000) {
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

export async function runChecks(driver, site, record) {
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
  const settle = async () => {
    await until(async () => (await driver.probe("location")).ready === "complete");
    await driver.probe("fonts");
    await pause(500);
  };
  const open = async (address) => {
    await driver.navigate(site.base + address);
    await settle();
  };
  const turnTo = async (name) => {
    shape = name;
    const turned = await driver.shape(name);
    if (!turned) add("orientation", "all", { outcome: "manual", detail: `the device was not turned to ${name}; check it by hand` });
    return turned;
  };
  const faults = async (page) => add("no-console-errors-or-policy-violations", page, rules.noFaults(await driver.faults(), driver.completeFaults));

  async function geometry(page) {
    const layout = await driver.probe("layout");
    record.geometry(shape, page, layout);
    add("no-sideways-scroll", page, rules.noSidewaysScroll(layout));
    add("safe-areas", page, rules.safeArea(layout));
    add("fixed-bars-fit", page, rules.barsFit(layout));
    add("room-between-bars", page, rules.roomBetweenBars(layout));
    add("nothing-stays-under-a-bar", page, rules.nothingUnderBars(await driver.probe("covered")));
    add("end-of-page-clear", page, rules.endClear(await driver.probe("end")));
  }

  const inspect = (page, address) => step("page", page, async () => {
    await driver.faults();
    await open(address);
    await record.screenshot(`${shape}-${page}`, driver);
    await geometry(page);
    const controls = await driver.probe("controls");
    add("touch-targets-24", page, rules.targetMinimum(controls));
    add("touch-targets-44", page, rules.targetComfort(controls));
    add("basic-accessibility", page, rules.basicAccessibility(await driver.probe("a11y")));
    add("fonts-loaded-and-used", page, rules.fontsUsed(await driver.fonts()));
    await faults(page);
  });

  /** A tap on a field: the keyboard comes up, the field stays in sight, and closing the keyboard stays on the page. */
  const keyboard = (page, address, selector) => step("keyboard", page, async () => {
    await open(address);
    if (!driver.keyboard.real) {
      add("keyboard-opens", page, { outcome: "skip", detail: "a desktop browser has no on-screen keyboard" });
      await driver.shortWindow(true);
      await driver.tap(selector);
      add("field-visible-in-short-window", page, rules.focusedVisible(await driver.probe("focused")));
      await record.screenshot(`${shape}-${page}-short-window`, driver);
      await driver.shortWindow(false);
      return;
    }
    const before = (await driver.probe("viewport")).visual.height, urlBefore = (await driver.probe("location")).url;
    await driver.tap(selector);
    await pause(800);
    const after = (await driver.probe("viewport")).visual.height;
    const opened = rules.keyboardOpened({ before, after, inputShown: await driver.keyboardShown(), unsure: driver.keyboard.unsure });
    add("keyboard-opens", page, opened);
    add("focused-field-visible", page, rules.focusedVisible(await driver.probe("focused")));
    await record.screenshot(`${shape}-${page}-keyboard`, driver);
    if (!driver.closeKeyboard) {
      add("keyboard-closes", page, { outcome: "manual", detail: "close the keyboard with Done: the page must stay and fill the screen again" });
      return void (await driver.probe("blur"));
    }
    if (opened.outcome !== "pass") return;
    await driver.closeKeyboard();
    const closed = (await driver.probe("viewport")).visual.height;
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
    const signedIn = await until(async () => !(await path()).includes("sign-in"));
    add("sign-in-with-the-seeded-account", "sign-in", result(signedIn, signedIn ? "" : "still on the sign-in page"));
    return signedIn;
  });

  const search = () => step("search", "search", async () => {
    await open("/en/search/");
    await write("#lib-q", "river");
    add("field-visible-while-typing", "search", rules.focusedVisible(await driver.probe("focused")));
    await driver.enter();
    const found = await until(async () => (await driver.probe("location")).search.includes("q=river") && (await driver.probe("count", 'main a[href*="/titles/"]')));
    add("search-finds-the-seeded-title", "search", result(found, found ? "" : "no result for \"river\""));
  });

  const account = () => step("account-form", "settings", async () => {
    const field = "main input[name=display_name]";
    await open("/en/settings/");
    await until(() => driver.probe("count", field));
    if (!(await driver.probe("value", field))) await write(field, "Replica Reader");
    await put();
    await driver.tap("main form:has(input[name=display_name]) button");
    await pause(1500);
    await open("/en/settings/");
    const saved = await until(async () => (await driver.probe("value", field)) === "Replica Reader");
    add("account-form-saves", "settings", result(saved, saved ? "" : "the display name was not kept"));
    await faults("settings");
  });

  const reader = () => step("reader", "reader", async () => {
    await driver.faults();
    await open(`/en/read/${EN}/`);
    const first = await path();
    await driver.tap(`#reader a[href*="/en/read/${EN}/"]`);
    const next = await until(async () => (await path()) !== first);
    add("reader-next-chapter", "reader", result(next, next ? "" : "the next chapter did not open"));
    await settle();
    await driver.back();
    const back = await until(async () => (await path()) === first);
    add("reader-back", "reader", result(back, back ? "the back key or gesture returned to the first chapter" : "back did not return"));
    await faults("reader");
  });

  const moving = async () => {
    const first = await driver.probe("audio");
    await pause(1500);
    return rules.audioAdvances([first, await driver.probe("audio")]);
  };

  const listening = (portrait, landscape) => step("audiobook", "play", async () => {
    await turnTo(portrait);
    await driver.faults();
    await open(`/en/play/${EN}/`);
    await until(() => driver.probe("count", ".pl-play"));
    await driver.tap(".pl-play");
    await until(async () => (await driver.probe("audio"))?.time > 0);
    add("audio-plays", "play", await moving());
    await driver.probe("remember");
    const library = '.tt-nav a[href="/en/explore/"]';
    if ((await driver.probe("menu")).button) {
      await driver.tap(".tt-menu-btn");
      const menu = await driver.probe("menu");
      add("header-menu-opens", "play", result(menu.expanded && menu.links > 0, `${menu.links} links shown`));
      await record.screenshot(`${shape}-play-menu`, driver);
      add("audio-advances-with-menu-open", "play", await moving());
    } else add("header-menu-opens", "play", { outcome: "skip", detail: "a window this wide shows the links themselves" });
    await driver.tap(library);
    await until(async () => (await path()) === "/en/explore/");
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
    await until(async () => (await path()) === "/en/");
    await settle();
    add("audio-advances-after-page-change", "home", await moving());
    await driver.tap("#persistent-media .pl-play");
    await pause(500);
    add("mini-player-pauses", "home", result((await driver.probe("audio"))?.paused, ""));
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
      await inspect(page, address);
    await keyboard("new-list-name", "/en/vault/?tab=lists", "main form input[name=name]");
    await keyboard("account-name", "/en/settings/", "main input[name=display_name]");
    await keyboard("account-new-password", "/en/settings/", "main input[name=new_password]");
    await reader();
  }
  for (const [portrait, landscape] of driver.pairs) await listening(portrait, landscape);
  for (const detail of MANUAL) record.test({ id: "by-hand", page: "all", shape: "all", outcome: "manual", detail });
}
