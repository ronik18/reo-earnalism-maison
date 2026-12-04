import assert from "node:assert/strict";
import test from "node:test";
import { captionTrack, setCaptions, captionsShowing, applyFilmSpeed, filmKey } from "./film-controls";

const track = (mode: string) => ({ kind: "subtitles", mode }) as unknown as TextTrack;
const video = (tracks: TextTrack[]) => ({ textTracks: Object.assign([...tracks], { length: tracks.length }), playbackRate: 1 }) as unknown as HTMLVideoElement;

test("captions are found only when the film carries a subtitles track", () => {
  assert.equal(captionTrack(video([])), undefined);
  assert.equal(captionTrack(video([{ kind: "metadata", mode: "disabled" } as unknown as TextTrack])), undefined);
  const t = track("disabled");
  assert.equal(captionTrack(video([t])), t);
});

test("toggling captions shows and hides the track and reports the state", () => {
  const t = track("disabled"), v = video([t]);
  assert.equal(captionsShowing(v), false);
  assert.equal(setCaptions(v, true), true);
  assert.equal(t.mode, "showing");
  assert.equal(captionsShowing(v), true);
  assert.equal(setCaptions(v, false), false);
  assert.equal(t.mode, "hidden");
  assert.equal(setCaptions(video([]), true), false, "no track, nothing to show");
});

test("speed is clamped to the offered rates and applied to the element", () => {
  const v = video([]);
  assert.equal(applyFilmSpeed(v, 1.5), 1.5);
  assert.equal(v.playbackRate, 1.5);
  assert.equal(applyFilmSpeed(v, 9), 2);
  assert.equal(applyFilmSpeed(v, NaN), 1);
});

test("keyboard shortcuts map to transport actions", () => {
  assert.equal(filmKey(" "), "toggle");
  assert.equal(filmKey("k"), "toggle");
  assert.equal(filmKey("c"), "captions");
  assert.equal(filmKey("f"), "fullscreen");
  assert.equal(filmKey("x"), undefined);
});
