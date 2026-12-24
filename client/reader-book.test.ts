import test from "node:test";
import assert from "node:assert/strict";
import { anchorForPage, bookLabel, initialView, leafDepth, leafForPage, leafTransform, pageAtLeaf } from "./reader-book";

test("the view: this device's choice, then an account that chose pages, then the device default", () => {
  assert.equal(initialView("scroll", "paginated", true, false), "scroll");
  assert.equal(initialView("book", "scroll", false, true), "book");
  assert.equal(initialView(null, "paginated", false, false), "book");
  assert.equal(initialView(null, "scroll", true, false), "book", "3D is the default on a wide screen with motion");
  assert.equal(initialView(null, "scroll", false, false), "scroll", "narrow screens open the scroll view");
  assert.equal(initialView(null, undefined, true, true), "scroll", "reduced motion opens the scroll view");
  assert.equal(initialView("garbage", "scroll", true, false), "book");
});

test("spread and single page arithmetic round-trips", () => {
  for (const single of [true, false])
    for (let page = 0; page < 9; page++) {
      const t = leafForPage(page, single);
      const first = pageAtLeaf(t, single, 9);
      assert.ok(single ? first === page : first === page || first === page - 1, `${single} ${page} -> ${t} -> ${first}`);
    }
  assert.equal(leafForPage(0, false), 1, "page 1 opens opposite the inside cover");
  assert.equal(leafForPage(1, false), 2);
  assert.equal(leafForPage(2, false), 2);
  assert.equal(pageAtLeaf(0, false, 5), 0);
});

test("the anchor at the top of a page is the last paragraph started on or before it", () => {
  const starts: Array<[string, number]> = [["a", 0], ["b", 0], ["c", 2], ["d", 3]];
  assert.equal(anchorForPage(starts, 0), "b");
  assert.equal(anchorForPage(starts, 1), "b", "a page that continues a paragraph keeps that paragraph");
  assert.equal(anchorForPage(starts, 2), "c");
  assert.equal(anchorForPage(starts, 9), "d");
  assert.equal(anchorForPage([], 0), null);
});

test("location labels", () => {
  const words = { cover: "Front cover", page: "Page", end: "End of chapter" };
  assert.equal(bookLabel(0, 4, 5, false, words), "Front cover");
  assert.equal(bookLabel(1, 4, 5, false, words), "Page 1 / 5");
  assert.equal(bookLabel(2, 4, 5, false, words), "Page 2–3 / 5");
  assert.equal(bookLabel(3, 4, 5, false, words), "Page 4–5 / 5");
  assert.equal(bookLabel(4, 4, 5, false, words), "End of chapter");
  assert.equal(bookLabel(3, 7, 5, true, words), "Page 3 / 5");
  const en = { ...words, pages: "Pages", of: "of" };
  assert.equal(bookLabel(3, 4, 5, false, en), "Pages 4–5 of 5", "a spread names both pages, as in the mock");
  assert.equal(bookLabel(3, 7, 6, true, en), "Page 3 of 6");
  assert.equal(bookLabel(4, 5, 6, false, en), "Page 6 of 6", "a last page alone on the left is singular");
});

// Safari sorts a 3D scene by depth alone and ignores z-index, so the leaf a reader should see has to stand nearest.
test("the leaf on top of each pile stands nearest the reader", () => {
  const nearer = (a: number, b: number, t: number) => assert.ok(leafDepth(a, t, false) > leafDepth(b, t, false), `leaf ${a} over ${b} after ${t} turns`);
  for (const [a, b] of [[0, 1], [1, 2], [2, 3]]) nearer(a, b, 0); // the closed book shows its front cover
  for (const [a, b] of [[2, 1], [1, 0], [3, 4]]) nearer(a, b, 3); // the last leaf turned lies on top of the turned pile
  assert.ok(leafDepth(2, 0, true) > leafDepth(0, 0, false), "a leaf being turned is above the rest");
  assert.ok([0, 1, 500, 999].every((j) => leafDepth(j, 500, false) <= 9 && leafDepth(j, 500, false) >= 0), "a long book stays flat");
  assert.equal(leafTransform(3, -180), "translateZ(0.3px) rotateY(-180deg)");
});
