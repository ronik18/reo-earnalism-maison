import { readFileSync } from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
import test from "node:test";

const source = readFileSync("static/maison/tt/tt.js", "utf8");

/** Runs the real file with a stub page: focus(field) is the browser's focusin, frame() its next frame. */
function shell({ wide }) {
  const handlers = {}, frames = [];
  const document = {
    activeElement: null,
    addEventListener(name, handler) { handlers[name] = handler; },
    querySelector: () => null,
    getElementById: () => null,
  };
  vm.runInNewContext(source, {
    document,
    window: {
      matchMedia(query) {
        assert.equal(query, "(min-width:900px)");
        return { matches: wide, addEventListener() {} };
      },
    },
    requestAnimationFrame(callback) { frames.push(callback); },
  });
  return {
    document,
    focus(field) { document.activeElement = field; handlers.focusin({ target: field }); },
    frame() { frames.splice(0).forEach((callback) => callback()); },
  };
}

/** An element that knows its tag and whether it is inside .tt-ac, enough for selectors of the form ".tt-ac tag". */
function element(tag, inside = true) {
  const calls = [];
  return {
    calls,
    matches: (selector) => selector.split(",").some((part) => {
      const [scope, name] = part.trim().split(" ");
      assert.equal(scope, ".tt-ac");
      return inside && name === tag;
    }),
    scrollIntoView(options) { calls.push({ ...options }); },
  };
}

test("tt: below 900px a focused text field of the member's pages is brought into view on the next frame", () => {
  for (const tag of ["input", "textarea"]) {
    const page = shell({ wide: false }), field = element(tag);
    page.focus(field);
    assert.deepEqual(field.calls, []);
    page.frame();
    assert.deepEqual(field.calls, [{ block: "nearest" }]);
  }
});

test("tt: at 900px and up a focused field is left to the browser", () => {
  const page = shell({ wide: true }), field = element("input");
  page.focus(field);
  page.frame();
  assert.deepEqual(field.calls, []);
});

test("tt: a field outside the member's pages, and a button inside them, are left to the browser", () => {
  const page = shell({ wide: false });
  for (const other of [element("input", false), element("textarea", false), element("button")]) {
    page.focus(other);
    page.frame();
    assert.deepEqual(other.calls, []);
  }
});

test("tt: a field that lost focus before the next frame is not scrolled to", () => {
  const page = shell({ wide: false }), field = element("input");
  page.focus(field);
  page.document.activeElement = element("input", false);
  page.frame();
  assert.deepEqual(field.calls, []);
});
