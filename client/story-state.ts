/** Pure Play story rules (spec 2026-11-30 §4.2-4.4): which mode starts, what is remembered, screen-off, the mini player. */
export type Mode = "film" | "audio";
export interface ModeState { ready: boolean; entitled: boolean; reason: string | null }
export interface StoryStart { unit_id: string; position_ms: number; autoplay: boolean }

const playable = (m: { ready: boolean; entitled: boolean } | undefined) => !!m && m.ready && m.entitled;

/**
 * The mode the island opens in. The server has already applied rules 1-5 with the Settings low-data switch and the
 * Save-Data request header; this adds the browser's `navigator.connection.saveData` half of rule 3 before any grant is
 * requested. `explicit` exempts a start from Save-Data (the staff draft-film check, spec §3.2).
 */
export function startMode(
  b: { modes: Record<Mode, { ready: boolean; entitled: boolean }>; initial_mode: Mode },
  saveData: boolean | undefined,
  explicit: boolean,
): Mode {
  const audio = playable(b.modes.audio), film = playable(b.modes.film);
  if (audio !== film) return audio ? "audio" : "film";
  if (saveData === true && !explicit && audio) return "audio";
  return b.initial_mode === "audio" ? "audio" : "film";
}

/** Only the reader's own press on the switch, while both modes could play, becomes the remembered choice (§4.4). */
export function shouldRemember(trigger: "manual" | "explicit" | "low_data" | "screen_off", bothReady: boolean): boolean {
  return trigger === "manual" && bothReady;
}

/** The page became hidden (§4.3): a playing film hands over to audio, except in Picture-in-Picture. */
export function onHidden(s: { mode: Mode; playing: boolean; pip: boolean; audioReady: boolean }): "switch_to_audio" | "none" {
  return s.mode === "film" && s.playing && !s.pip && s.audioReady ? "switch_to_audio" : "none";
}

/**
 * What the island does with the persistent mini player. `current` is the dataset of another host already holding
 * the persistent player, or null. Audio only keeps playing across pages; Film is an ordinary page.
 */
export function persistAction(
  current: { editionId?: string; revisionId?: string; preview?: string } | null,
  boot: { edition_id: string; edition_revision_id: string },
  mode: Mode,
): "take" | "close_and_take" | "continue_existing" | "release" {
  if (mode === "film") return "release";
  if (!current) return "take";
  return current.editionId === boot.edition_id && current.revisionId === boot.edition_revision_id && current.preview !== "true"
    ? "continue_existing"
    : "close_and_take";
}

const LABELS: Record<string, string> = { mode_film: "Film", mode_audio: "Audio only" };

/** The `Film | Audio only` switch: a missing mode or one outside the member's access is shown disabled with its reason. */
export function switchModel(
  modes: Record<Mode, ModeState>,
  mode: Mode,
  translate: (key: string) => string = (key) => LABELS[key] ?? key,
): { mode: Mode; label: string; pressed: boolean; disabled: boolean; reasonKey: string | null }[] {
  return (["film", "audio"] as const).map((m) => {
    const state = modes[m];
    const reasonKey = !state?.ready ? (m === "film" ? "no_film_yet" : "no_audio_yet") : !state.entitled ? "part_of_pass" : null;
    return { mode: m, label: translate(m === "film" ? "mode_film" : "mode_audio"), pressed: m === mode, disabled: reasonKey !== null, reasonKey };
  });
}

/** Save the remembered choice once. Never throws and never retries: a 412 or offline failure keeps the mode for this page. */
export async function savePlayMode(
  deps: { patch: (body: { play_mode: Mode }, version: number) => Promise<{ version: number }> },
  mode: Mode,
  version: number | null,
): Promise<"saved" | "failed"> {
  if (version === null || version === undefined) return "failed";
  try {
    await deps.patch({ play_mode: mode }, version);
    return "saved";
  } catch {
    return "failed";
  }
}

/**
 * Where the other mode opens after `/content/switch-position` (§4.3): the mapped place, or else the start of the same part
 * (`exact` false: "Exact place unavailable"). A missing result is a failed call.
 */
export function handoverStart(
  result: { outcome: string; to_location?: { format: string; unit_id: string; position_ms?: number } } | undefined,
  from: { unit_id: string; position_ms: number },
  target: Mode,
  autoplay: boolean,
): { start: StoryStart; exact: boolean } {
  const to = result?.outcome === "mapped" ? result.to_location : undefined;
  const format = target === "film" ? "video" : "audio";
  if (to && to.format === format && to.unit_id && Number.isFinite(to.position_ms))
    return { start: { unit_id: to.unit_id, position_ms: Math.max(0, Math.round(to.position_ms!)), autoplay }, exact: true };
  return { start: { unit_id: from.unit_id, position_ms: 0, autoplay }, exact: false };
}

/** What a player tells the island about itself, so a mode change can save, pause and map the current place. */
export interface PlaceHandle {
  format: "audio" | "video";
  /** The current place, or undefined before the player has loaded its saved place. `playedAt` is performance.now() of the last playing tick. */
  place(): { unit_id: string; position_ms: number; playing: boolean; playedAt: number } | undefined;
  save(): Promise<unknown>;
  pause(): void;
}

/**
 * Where the island host goes for a persistence action. Moving a node that holds focus blurs it, so the host is moved
 * only when it is not already in place (spec §7: focus stays on the pressed switch button).
 */
export function hostMove(
  action: "take" | "close_and_take" | "continue_existing" | "release",
  where: { inPersistent: boolean; atAnchor: boolean },
): "to_persistent" | "to_anchor" | "none" {
  if (action === "take" || action === "close_and_take") return where.inPersistent ? "none" : "to_persistent";
  if (action === "release") return where.atAnchor ? "none" : "to_anchor";
  return "none";
}

/**
 * Where a Film release puts the island (final review I1). Its place on the play page is a comment anchor in `<main>`; a
 * soft navigation removes that anchor with the old page. Without a connected anchor the island still leaves the mini
 * player for `<main>`: Film is an ordinary page and never plays inside the fixed `#persistent-media` bar.
 */
export function releaseMove(where: { anchorConnected: boolean; atAnchor: boolean }): "to_anchor" | "to_main" | "none" {
  if (!where.anchorConnected) return "to_main";
  return hostMove("release", { inPersistent: false, atAnchor: where.atAnchor }) === "to_anchor" ? "to_anchor" : "none";
}

/** What a play page that found its story already playing ("continue_existing") hands the running island: its new place. */
export interface StoryAnchorOffer { editionId: string; revisionId: string }

/** The running island adopts a new play-page place only for its own story and revision. */
export function adoptsAnchor(boot: { edition_id: string; edition_revision_id: string }, offer: StoryAnchorOffer | undefined): boolean {
  return !!offer && offer.editionId === boot.edition_id && offer.revisionId === boot.edition_revision_id;
}

/**
 * Whether a handover changes mode (§4.3). A screen-off switch happens only on an exact mapped place; if any step fails
 * the film stays paused at its saved place. A manual switch always proceeds (part start, "Exact place unavailable").
 */
export function handoverProceeds(trigger: "manual" | "screen_off", exact: boolean): boolean {
  return trigger === "manual" || exact;
}

/**
 * What the island shows. `compact` is the docked mini-player bar; the other flags say which parts are on the page.
 * `heading` is the island's big `<h1>`; `barTitle` is the story title as compact text in the player's own header;
 * `partLine` is the current part title in that header.
 */
export interface IslandView { compact: boolean; heading: boolean; barTitle: boolean; partLine: boolean; modeSwitch: boolean; close: boolean }

/**
 * What the island shows (§3.3 "mini player", §4.3). On the play page: the whole island, heading, part line and switch,
 * with no Close player (there the island is the page: closing it would leave no heading and no way back to Film).
 * Docked in #persistent-media on any other page in Audio only: while the player is minimized, the compact mini-player
 * bar, as before Play story: the story title and the current part title as compact text beside Open full player, then
 * Close player, the audio element, skip and status. The big heading and the mode switch are not in the bar.
 * Expanded, the heading and part line come back. The mode switch stays on the play page.
 * Hidden parts leave the page and the accessibility tree; they are not just drawn small.
 */
export function islandView(s: { mode: Mode; onPlayPage: boolean; playerMini: boolean }): IslandView {
  if (s.onPlayPage || s.mode === "film")
    return { compact: false, heading: true, barTitle: false, partLine: true, modeSwitch: s.onPlayPage, close: false };
  return { compact: s.playerMini, heading: !s.playerMini, barTitle: s.playerMini, partLine: true, modeSwitch: false, close: true };
}
