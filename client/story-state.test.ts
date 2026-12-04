import test from "node:test";
import assert from "node:assert/strict";
import {
  startMode,
  shouldRemember,
  onHidden,
  persistAction,
  switchModel,
  savePlayMode,
  handoverStart,
  hostMove,
  releaseMove,
  adoptsAnchor,
  handoverProceeds,
  islandView,
  type Mode,
} from "./story-state.ts";

const ready = { ready: true, entitled: true, reason: null };
const absent = { ready: false, entitled: false, reason: null };
const unentitled = { ready: true, entitled: false, reason: "entitlement_required" };
const both = { film: ready, audio: ready };

test("startMode: one ready mode wins, Save-Data starts Audio only unless the start is exempt", () => {
  assert.equal(startMode({ modes: { film: absent, audio: ready }, initial_mode: "audio" }, undefined, false), "audio");
  assert.equal(startMode({ modes: { film: absent, audio: ready }, initial_mode: "film" }, false, true), "audio");
  assert.equal(startMode({ modes: both, initial_mode: "film" }, true, false), "audio");
  assert.equal(startMode({ modes: both, initial_mode: "film" }, true, true), "film");
  assert.equal(startMode({ modes: both, initial_mode: "film" }, undefined, false), "film");
  assert.equal(startMode({ modes: both, initial_mode: "film" }, false, false), "film");
  assert.equal(startMode({ modes: both, initial_mode: "audio" }, undefined, false), "audio");
  assert.equal(startMode({ modes: { film: unentitled, audio: ready }, initial_mode: "film" }, undefined, false), "audio");
  // Film only: Save-Data cannot switch to a mode that does not exist.
  assert.equal(startMode({ modes: { film: ready, audio: absent }, initial_mode: "film" }, true, false), "film");
});

test("shouldRemember: only a manual press while both modes are ready", () => {
  assert.equal(shouldRemember("manual", true), true);
  for (const trigger of ["explicit", "low_data", "screen_off"] as const) assert.equal(shouldRemember(trigger, true), false, trigger);
  assert.equal(shouldRemember("manual", false), false);
});

test("onHidden: a playing film switches to audio unless in Picture-in-Picture, paused, already audio or without audio", () => {
  const base = { mode: "film" as Mode, playing: true, pip: false, audioReady: true };
  assert.equal(onHidden(base), "switch_to_audio");
  assert.equal(onHidden({ ...base, pip: true }), "none");
  assert.equal(onHidden({ ...base, playing: false }), "none");
  assert.equal(onHidden({ ...base, mode: "audio" }), "none");
  assert.equal(onHidden({ ...base, audioReady: false }), "none");
});

test("persistAction: the story owns the mini player in Audio only and releases it in Film", () => {
  const boot = { edition_id: "e1", edition_revision_id: "r1" };
  assert.equal(persistAction(null, boot, "audio"), "take");
  assert.equal(persistAction({ editionId: "e1", revisionId: "r1", preview: "false" }, boot, "audio"), "continue_existing");
  assert.equal(persistAction({ editionId: "e2", revisionId: "r9", preview: "false" }, boot, "audio"), "close_and_take");
  assert.equal(persistAction({ editionId: "e1", revisionId: "r0", preview: "false" }, boot, "audio"), "close_and_take");
  assert.equal(persistAction({ editionId: "e1", revisionId: "r1", preview: "true" }, boot, "audio"), "close_and_take");
  assert.equal(persistAction(null, boot, "film"), "release");
  assert.equal(persistAction({ editionId: "e1", revisionId: "r1", preview: "false" }, boot, "film"), "release");
});

test("switchModel: Film and Audio only from the catalogue, the missing or locked mode disabled with its reason", () => {
  const audioOnly = switchModel({ film: absent, audio: ready }, "audio");
  assert.deepEqual(audioOnly.map((o) => o.mode), ["film", "audio"]);
  assert.deepEqual(audioOnly.map((o) => o.label), ["Film", "Audio only"]);
  assert.deepEqual(audioOnly[0], { mode: "film", label: "Film", pressed: false, disabled: true, reasonKey: "no_film_yet" });
  assert.deepEqual(audioOnly[1], { mode: "audio", label: "Audio only", pressed: true, disabled: false, reasonKey: null });
  const filmOnly = switchModel({ film: ready, audio: absent }, "film");
  assert.equal(filmOnly[0].pressed, true);
  assert.equal(filmOnly[1].disabled, true);
  assert.equal(filmOnly[1].reasonKey, "no_audio_yet");
  const locked = switchModel({ film: unentitled, audio: ready }, "audio");
  assert.equal(locked[0].disabled, true);
  assert.equal(locked[0].reasonKey, "part_of_pass");
  const open = switchModel(both, "film");
  assert.deepEqual(open.map((o) => [o.pressed, o.disabled, o.reasonKey]), [[true, false, null], [false, false, null]]);
  // The labels are read through the UI catalogue keys.
  const asked: string[] = [];
  const translated = switchModel(both, "film", (key) => { asked.push(key); return key.toUpperCase(); });
  assert.deepEqual(translated.map((o) => o.label), ["MODE_FILM", "MODE_AUDIO"]);
  assert.deepEqual(asked, ["mode_film", "mode_audio"]);
});

test("savePlayMode: saves once with the version, never retries and never throws", async () => {
  const calls: Array<{ body: unknown; version: number }> = [];
  assert.equal(await savePlayMode({ patch: async (body, version) => { calls.push({ body, version }); return { version: version + 1 }; } }, "audio", 7), "saved");
  assert.deepEqual(calls, [{ body: { play_mode: "audio" }, version: 7 }]);

  let conflicts = 0;
  const conflict = Object.assign(new Error("version_conflict"), { status: 412 });
  assert.equal(await savePlayMode({ patch: async () => { conflicts++; throw conflict; } }, "film", 7), "failed");
  assert.equal(conflicts, 1);

  let offline = 0;
  assert.equal(await savePlayMode({ patch: async () => { offline++; throw new TypeError("Failed to fetch"); } }, "film", 7), "failed");
  assert.equal(offline, 1);

  let unversioned = 0;
  assert.equal(await savePlayMode({ patch: async () => { unversioned++; return { version: 1 }; } }, "film", null), "failed");
  assert.equal(unversioned, 0);
});

test("handoverStart: a mapped place opens there; anything else opens the same part from its start", () => {
  const from = { unit_id: "u1", position_ms: 61000 };
  assert.deepEqual(handoverStart({ outcome: "mapped", to_location: { format: "audio", unit_id: "u1", position_ms: 59500 } }, from, "audio", true),
    { start: { unit_id: "u1", position_ms: 59500, autoplay: true }, exact: true });
  assert.deepEqual(handoverStart({ outcome: "mapped", to_location: { format: "video", unit_id: "u2", position_ms: 1200 } }, from, "film", false),
    { start: { unit_id: "u2", position_ms: 1200, autoplay: false }, exact: true });
  for (const result of [{ outcome: "unmapped" }, { outcome: "unreleased" }, undefined,
    { outcome: "mapped", to_location: { format: "video", unit_id: "u1", position_ms: 5 } },
    { outcome: "mapped", to_location: { format: "audio", unit_id: "u1" } }])
    assert.deepEqual(handoverStart(result, from, "audio", true), { start: { unit_id: "u1", position_ms: 0, autoplay: true }, exact: false }, JSON.stringify(result));
});

test("hostMove: the island moves only when it is not already where the mode puts it (a move would drop focus)", () => {
  assert.equal(hostMove("take", { inPersistent: false, atAnchor: true }), "to_persistent");
  assert.equal(hostMove("take", { inPersistent: true, atAnchor: false }), "none");
  assert.equal(hostMove("close_and_take", { inPersistent: true, atAnchor: false }), "none");
  assert.equal(hostMove("release", { inPersistent: true, atAnchor: false }), "to_anchor");
  assert.equal(hostMove("release", { inPersistent: false, atAnchor: true }), "none");
  assert.equal(hostMove("continue_existing", { inPersistent: false, atAnchor: true }), "none");
});

test("releaseMove: Film goes back to the play page's place in <main>, never stays in the mini player (final review I1)", () => {
  assert.equal(releaseMove({ anchorConnected: true, atAnchor: false }), "to_anchor");
  assert.equal(releaseMove({ anchorConnected: true, atAnchor: true }), "none");
  // The place was removed by a soft navigation and no new one was handed over: fall back to <main>, not "none".
  assert.equal(releaseMove({ anchorConnected: false, atAnchor: false }), "to_main");
});

test("adoptsAnchor: back on the play page, the running story takes only its own story's new place", () => {
  const boot = { edition_id: "e1", edition_revision_id: "r1" };
  assert.equal(adoptsAnchor(boot, { editionId: "e1", revisionId: "r1" }), true);
  assert.equal(adoptsAnchor(boot, { editionId: "e2", revisionId: "r1" }), false);
  assert.equal(adoptsAnchor(boot, { editionId: "e1", revisionId: "r0" }), false);
  assert.equal(adoptsAnchor(boot, undefined), false);
});

test("handoverProceeds: a screen-off switch needs an exact place; a manual switch always proceeds", () => {
  assert.equal(handoverProceeds("screen_off", true), true);
  assert.equal(handoverProceeds("screen_off", false), false); // unmapped, unreleased, failed or no place: the film stays paused
  assert.equal(handoverProceeds("manual", true), true);
  assert.equal(handoverProceeds("manual", false), true); // the reader asked: open the part start and say so
});

test("islandView: the whole island on the play page; the compact mini-player bar, with story and part titles, when docked elsewhere and minimized", () => {
  // On the play page, in either mode and whatever the player's own minimized state: heading, part line and switch, and
  // no Close player (the island is the page there: Task 6 M1).
  for (const mode of ["audio", "film"] as const)
    for (const playerMini of [false, true])
      assert.deepEqual(islandView({ mode, onPlayPage: true, playerMini }),
        { compact: false, heading: true, barTitle: false, partLine: true, modeSwitch: true, close: false }, `${mode} ${playerMini}`);
  // Docked on another page in Audio only, minimized: the compact bar, which keeps the story title and the part title
  // as compact text (the mini player before Play story showed both), without the big heading or the switch.
  const compact = islandView({ mode: "audio", onPlayPage: false, playerMini: true });
  assert.deepEqual(compact, { compact: true, heading: false, barTitle: true, partLine: true, modeSwitch: false, close: true });
  assert.ok(compact.barTitle && compact.partLine, "the compact bar names the story and the part");
  // Docked and expanded ("Open full player"): the heading names the story again, so the bar title goes; the part line
  // stays; the switch stays on the play page.
  assert.deepEqual(islandView({ mode: "audio", onPlayPage: false, playerMini: false }),
    { compact: false, heading: true, barTitle: false, partLine: true, modeSwitch: false, close: true });
  // Film is an ordinary page, never docked.
  assert.equal(islandView({ mode: "film", onPlayPage: false, playerMini: true }).compact, false);
  assert.equal(islandView({ mode: "film", onPlayPage: false, playerMini: true }).modeSwitch, false);
  assert.equal(islandView({ mode: "film", onPlayPage: false, playerMini: true }).barTitle, false);
});
