import { readFileSync } from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
import test from "node:test";

const source = readFileSync("static/maison/tt/film.js", "utf8");

/** Runs the real file with a stub page. press(target) is a click; a keyboard press of a button is a click too. */
function page() {
  const handlers = {}, made = [];
  const document = {
    addEventListener(name, handler) { handlers[name] = handler; },
    createElement(tag) {
      const element = { tag, order: [], focused: false, focus() { this.focused = true; } };
      const recorded = new Proxy(element, {
        set(target, name, value) { target.order.push(name); target[name] = value; return true; },
      });
      made.push(recorded);
      return recorded;
    },
  };
  vm.runInNewContext(source, { document, encodeURIComponent });
  return { made, press: (target) => handlers.click({ target }) };
}

function screen() {
  const box = {
    children: ["poster", "button"],
    getAttribute: (name) => ({ "data-film-id": "abcDEF12_-3", "data-film-title": "The film" })[name],
    replaceChildren(...nodes) { this.children = nodes; },
  };
  const button = { closest: (selector) => (selector === "[data-film-play]" ? button : selector === "[data-film-id]" ? box : null) };
  return { box, button };
}

test("film: nothing is loaded until Play is pressed", () => {
  const { made, press } = page();
  press({ closest: () => null });
  assert.equal(made.length, 0);
});

test("film: Play puts the no-cookie player in the poster's place and moves focus to it", () => {
  const { made, press } = page(), { box, button } = screen();
  press(button);
  const [frame] = made;
  assert.equal(frame.tag, "iframe");
  assert.equal(frame.src, "https://www.youtube-nocookie.com/embed/abcDEF12_-3?autoplay=1&playsinline=1&rel=0");
  assert.equal(frame.title, "The film");
  assert.deepEqual(box.children, [frame]);
  assert.equal(frame.focused, true);
});

test("film: the player is told the site's origin before it is given an address (YouTube error 153)", () => {
  const { made, press } = page(), { button } = screen();
  press(button);
  const [frame] = made;
  assert.equal(frame.referrerPolicy, "strict-origin-when-cross-origin");
  assert.ok(frame.order.indexOf("referrerPolicy") < frame.order.indexOf("src"));
});
