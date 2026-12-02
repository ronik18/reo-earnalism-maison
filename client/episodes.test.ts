import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  episodeAt,
  countdown,
  crossedMarker,
  cancelApplies,
  markerAction,
  recapPlan,
  endCardActions,
  watched,
  railLabel,
  episodeName,
  countdownStep,
  type Episode,
} from "./episodes.ts";

/** The contract's golden example (contracts/film-episodes.example.json): 3 episodes, no acts. */
const golden = JSON.parse(readFileSync("contracts/film-episodes.example.json", "utf8")) as { duration_ms: number; episodes: Episode[] };
const eps = golden.episodes;
const [e1, e2, e3] = eps;
const HOUR = 3600_000;
const NOW = Date.parse("2026-12-02T12:00:00Z");
const ago = (ms: number) => new Date(NOW - ms).toISOString();

test("episode_at_exact_marker_is_next_episode", () => {
  assert.equal(episodeAt(eps, 0).n, 1);
  assert.equal(episodeAt(eps, e2.start_ms - 1).n, 1);
  assert.equal(episodeAt(eps, e2.start_ms).n, 2);
  assert.equal(episodeAt(eps, e3.start_ms).n, 3);
  assert.equal(episodeAt(eps, golden.duration_ms).n, 3, "the film's end is inside the last episode");
  assert.equal(episodeAt(eps, golden.duration_ms + 5000).n, 3);
  assert.equal(episodeAt(eps, -10).n, 1);
});

test("episodeAt reads every valid contract case without a gap", () => {
  const cases = JSON.parse(readFileSync("contracts/film-episodes.cases.json", "utf8")) as { case: string; rule: string | null; doc: { duration_ms: number; episodes: Episode[] } }[];
  for (const c of cases.filter((x) => x.rule === null)) {
    for (const ep of c.doc.episodes) {
      assert.equal(episodeAt(c.doc.episodes, ep.start_ms).n, ep.n, c.case);
      assert.equal(episodeAt(c.doc.episodes, ep.end_ms - 1).n, ep.n, c.case);
    }
  }
});

test("countdown_shows_in_last_5s", () => {
  const m = e2.start_ms;
  assert.deepEqual(countdown(eps, m - 5250, m - 5000, false), { show: true, seconds: 5, next: e2 });
  assert.deepEqual(countdown(eps, m - 4250, m - 4000, false), { show: true, seconds: 4, next: e2 });
  assert.deepEqual(countdown(eps, m - 1250, m - 1, false), { show: true, seconds: 1, next: e2 });
  assert.equal(countdown(eps, m - 5500, m - 5001, false).show, false, "before the window");
  assert.equal(countdown(eps, m - 250, m, false).show, false, "at the marker the countdown is over");
  // No countdown before the film's end: the last episode has no next episode.
  assert.equal(countdown(eps, golden.duration_ms - 2250, golden.duration_ms - 2000, false).show, false);
  assert.equal(countdown(eps, m - 4250, m - 4000, false).next?.n, 2);
});

test("countdown_clears_on_seek", () => {
  const m = e2.start_ms;
  // Seeking flag set (scrub back into the window, or a seek while it shows): cleared.
  assert.deepEqual(countdown(eps, m - 4250, m - 4000, true), { show: false, seconds: 0, next: null });
  // A jump into the window (scrub forward from far before, or back from past the marker) is not continuous playback.
  assert.equal(countdown(eps, m - 60_000, m - 3000, false).show, false);
  assert.equal(countdown(eps, m + 20_000, m - 3000, false).show, false);
  // Paused (no movement) keeps showing only when it already was continuous: no movement counts as continuous.
  assert.equal(countdown(eps, m - 3000, m - 3000, false).show, true);
});

test("crossedMarker: only continuous playback across a marker crosses it", () => {
  const m = e2.start_ms;
  assert.equal(crossedMarker(eps, m - 200, m + 50, false)?.n, 2);
  assert.equal(crossedMarker(eps, m - 200, m, false)?.n, 2, "landing exactly on the marker crosses it");
  assert.equal(crossedMarker(eps, m - 400, m - 100, false), null);
  assert.equal(crossedMarker(eps, m - 200, m + 50, true), null, "a seek never crosses");
  assert.equal(crossedMarker(eps, m - 60_000, m + 50, false), null, "a scrub forward past the marker never crosses");
  assert.equal(crossedMarker(eps, 0, 250, false), null, "episode 1 has no marker");
});

test("cancel_targets_only_the_next_marker", () => {
  // Cancel pressed during episode 2's countdown names episode 2.
  assert.equal(cancelApplies(2, e2), true);
  assert.equal(markerAction({ lowData: false, cancelled: cancelApplies(2, e2), crossed: e2 }), "pause_at_marker");
  // The viewer skipped past (seek clears the target in the player); a stale target never pauses another marker.
  assert.equal(cancelApplies(2, e3), false);
  assert.equal(markerAction({ lowData: false, cancelled: cancelApplies(2, e3), crossed: e3 }), "continue");
  assert.equal(cancelApplies(null, e3), false);
  assert.equal(markerAction({ lowData: false, cancelled: false, crossed: e2 }), "continue");
  assert.equal(markerAction({ lowData: false, cancelled: true, crossed: null }), "continue");
});

test("low_data_pauses_and_offers_at_every_marker", () => {
  for (const ep of [e2, e3]) {
    assert.equal(markerAction({ lowData: true, cancelled: false, crossed: ep }), "pause_and_offer");
    assert.equal(markerAction({ lowData: true, cancelled: true, crossed: ep }), "pause_and_offer");
  }
  assert.equal(markerAction({ lowData: true, cancelled: false, crossed: null }), "continue");
  // Under low data there is no countdown at all: the player passes lowData and shows none.
  assert.equal(countdown(eps, e2.start_ms - 4250, e2.start_ms - 4000, false, true).show, false);
});

const base = { eps, saved_ms: e2.start_ms + 60_000, updated_at: ago(13 * HOUR), now: NOW, handover: false, lowData: false };

test("recap_plan_needs_12h_gap", () => {
  assert.deepEqual(recapPlan(base), { from_ms: e2.recap!.start_ms, to_ms: e2.recap!.end_ms, resume_ms: base.saved_ms });
  assert.equal(recapPlan({ ...base, updated_at: ago(12 * HOUR - 60_000) }), null, "11:59 h");
  assert.equal(recapPlan({ ...base, updated_at: ago(12 * HOUR) }), null, "exactly 12 h is not more than 12 h");
  assert.notEqual(recapPlan({ ...base, updated_at: ago(12 * HOUR + 1) }), null);
  assert.equal(recapPlan({ ...base, updated_at: "not a date" }), null);
  assert.equal(recapPlan({ ...base, lowData: true }), null, "never under low data");
  // Exactly on a marker, and inside the first 15 s of an episode, the place is in that episode.
  assert.equal(recapPlan({ ...base, saved_ms: e3.start_ms })?.from_ms, e3.recap!.start_ms);
  assert.equal(recapPlan({ ...base, saved_ms: e3.start_ms + 10_000 })?.resume_ms, e3.start_ms + 10_000);
});

test("recap_plan_never_on_episode_1", () => {
  assert.equal(recapPlan({ ...base, saved_ms: 0 }), null);
  assert.equal(recapPlan({ ...base, saved_ms: e2.start_ms - 1 }), null);
});

test("recap_plan_never_after_handover", () => {
  assert.equal(recapPlan({ ...base, handover: true }), null);
});

test("recap_plan_null_recap_skips", () => {
  const noRecap = eps.map((e) => (e.n === 2 ? { ...e, recap: null } : e));
  assert.equal(recapPlan({ ...base, eps: noRecap }), null);
});

test("recap_plan_updated_at_null_skips", () => {
  assert.equal(recapPlan({ ...base, updated_at: null }), null);
});

test("end_card_read_only_until_checkout_on", () => {
  assert.deepEqual(endCardActions({ audioReady: true, checkoutOn: false, entitledAudio: true }), ["read"]);
  assert.deepEqual(endCardActions({ audioReady: true, checkoutOn: false, entitledAudio: false }), ["read"]);
  assert.deepEqual(endCardActions({ audioReady: false, checkoutOn: true, entitledAudio: true }), ["read"]);
  assert.deepEqual(endCardActions({ audioReady: true, checkoutOn: true, entitledAudio: false }), ["read", "hear_pass"]);
});

test("end_card_handover_when_entitled", () => {
  assert.deepEqual(endCardActions({ audioReady: true, checkoutOn: true, entitledAudio: true }), ["read", "hear_handover"]);
});

test("watched: episodes before the current place", () => {
  assert.deepEqual([...watched(eps, 0)], []);
  assert.deepEqual([...watched(eps, e2.start_ms)], [1]);
  assert.deepEqual([...watched(eps, e3.start_ms + 1)], [1, 2]);
});

test("rail_label_has_number_title_length", () => {
  assert.equal(railLabel(e1, "en"), "Episode 1 · as they were coming from school · 4:22");
  assert.equal(railLabel(e2, "en"), "Episode 2 · it was still winter · 4:37");
  assert.equal(railLabel({ ...e3, start_ms: 0, end_ms: 150_000 }, "en"), "Episode 3 · Years went over · 2:30");
  assert.equal(railLabel({ ...e3, start_ms: 0, end_ms: 360_000 }, "en", "Episode"), "Episode 3 · Years went over · 6:00");
  assert.equal(episodeName(e2), "Episode 2 · it was still winter");
});

test("rail_label_keeps_full_bengali_title", () => {
  const cases = JSON.parse(readFileSync("contracts/film-episodes.cases.json", "utf8")) as { case: string; doc: { episodes: Episode[] } }[];
  const doc = cases.find((c) => c.case === "title_60_bengali_code_points_valid")!.doc;
  const long = doc.episodes.find((e) => [...e.title].length === 60)!;
  const label = railLabel(long, "en");
  assert.ok(label.includes(` · ${long.title} · `), "the whole name, never truncated");
  assert.equal(label, `Episode ${long.n} · ${long.title} · ${railLabel(long, "en").split(" · ").pop()}`);
  assert.equal([...episodeName(long)].length, [...`Episode ${long.n} · `].length + 60);
});

test("countdown_step_shows_only_when_playback_enters_the_window", () => {
  const m = e2.start_ms;
  // Continuous playback from before the window into it: shown, then kept while it plays on.
  assert.equal(countdownStep(eps, m - 5200, m - 4900, false, false, null).show, true);
  assert.equal(countdownStep(eps, m - 4900, m - 4600, false, false, 2).seconds, 5);
  assert.equal(countdownStep(eps, m - 1100, m - 800, false, false, 2).seconds, 1);
  // A scrub back into the last 5 s, then playing on: never shown for that marker.
  assert.equal(countdownStep(eps, m - 60_000, m - 3000, false, false, null).show, false);
  assert.equal(countdownStep(eps, m - 3000, m - 2700, false, false, null).show, false);
  // A seek while it shows clears it.
  assert.equal(countdownStep(eps, m - 3000, m - 2700, true, false, 2).show, false);
  // Low data: none.
  assert.equal(countdownStep(eps, m - 5200, m - 4900, false, true, null).show, false);
});
