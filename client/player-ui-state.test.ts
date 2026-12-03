import assert from "node:assert/strict";
import test from "node:test";
import { ensureStylesheet, labelOr, litBars, mmss, playedFraction, pointerSeek, sliderKeySeek, timeLeft, waveHeights } from "./player-ui-state";

test("clock reads as the mock does and never shows garbage", () => {
  assert.equal(mmss(0), "0:00");
  assert.equal(mmss(612), "10:12");
  assert.equal(mmss(3723), "1:02:03");
  for (const bad of [NaN, Infinity, -5]) assert.equal(mmss(bad), "0:00");
  assert.equal(timeLeft(10, 100), "−1:30");
  assert.equal(timeLeft(500, 100), "−0:00");
  assert.equal(timeLeft(5, NaN), "−0:00");
});

test("played share and lit bars clamp and need a known length", () => {
  assert.equal(playedFraction(50, 100), 0.5);
  assert.equal(playedFraction(500, 100), 1);
  assert.equal(playedFraction(-1, 100), 0);
  assert.equal(playedFraction(5, 0), 0);
  assert.equal(litBars(50, 100, 96), 48);
  assert.equal(litBars(5, NaN, 96), 0);
});

test("waveform shape is deterministic and bounded", () => {
  const a = waveHeights(96), b = waveHeights(96);
  assert.deepEqual(a, b);
  assert.equal(a.length, 96);
  assert.ok(a.every((h) => h >= 18 && h <= 94));
});

test("slider seeking by pointer and keys", () => {
  assert.equal(pointerSeek(150, { left: 100, width: 200 }, 400), 100);
  assert.equal(pointerSeek(0, { left: 100, width: 200 }, 400), 0);
  assert.equal(pointerSeek(900, { left: 100, width: 200 }, 400), 400);
  assert.equal(pointerSeek(150, { left: 100, width: 200 }, 0), undefined);
  assert.equal(pointerSeek(150, { left: 100, width: 0 }, 400), undefined);
  assert.equal(sliderKeySeek("ArrowRight", 10, 100), 15);
  assert.equal(sliderKeySeek("ArrowLeft", 2, 100), 0);
  assert.equal(sliderKeySeek("PageUp", 90, 100), 100);
  assert.equal(sliderKeySeek("PageDown", 40, 100), 10);
  assert.equal(sliderKeySeek("Home", 40, 100), 0);
  assert.equal(sliderKeySeek("End", 40, 100), 100);
  assert.equal(sliderKeySeek("a", 40, 100), undefined);
  assert.equal(sliderKeySeek("End", 40, 0), undefined);
});

test("label falls back to English only for a missing catalogue key", () => {
  assert.equal(labelOr("same story three ways", "same_story_three_ways", "Same story, three ways"), "Same story, three ways");
  assert.equal(labelOr("একই গল্প", "same_story_three_ways", "Same story, three ways"), "একই গল্প");
});

test("player stylesheet is added to the head once and only as a css URL", () => {
  const made: { rel?: string; href?: string }[] = [];
  const present: { href: string }[] = [];
  const doc = {
    baseURI: "http://127.0.0.1:8106/en/play/x/",
    head: { querySelectorAll: () => present, append: (l: { rel?: string; href?: string }) => { made.push(l); present.push({ href: l.href ?? "" }); } },
    createElement: () => ({}),
  } as unknown as Document;
  ensureStylesheet(doc, "/static/maison/bf/player.css?v=1");
  ensureStylesheet(doc, "/static/maison/bf/player.css?v=1");
  assert.equal(made.length, 1);
  assert.equal(made[0].rel, "stylesheet");
  ensureStylesheet(doc, "javascript:alert(1)");
  ensureStylesheet(doc, "/static/app.js");
  ensureStylesheet(doc, null);
  assert.equal(made.length, 1);
});
