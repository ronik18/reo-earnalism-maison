/**
 * Pure episode rules for the Play story film (episodic films design §7.3, plan Task 15). The cue list is the contract
 * `earnalism.audiovisual-film-episodes.v1` (contracts/film-episodes.schema.json) as the story boot passes it: episodes
 * contiguous over [0, duration_ms], times in film-timeline milliseconds. The episode is always derived from
 * `position_ms`; nothing here writes progress.
 */
export interface Recap { start_ms: number; end_ms: number }
export type Episode = { n: number; act: number | null; title: string; start_ms: number; end_ms: number; recap: Recap | null };
export type Act = { n: number; title: string; start_ms: number };

/** The countdown window before a marker (design §7.3: "Next episode in 5 s"). */
export const COUNTDOWN_MS = 5000;
/** How long "Episode n · <title>" shows at a marker. */
export const MARKER_TITLE_MS = 4000;
/** A recap plays only when the saved place is more than this old (design §7.3). */
export const RECAP_GAP_MS = 12 * 3600_000;
/**
 * The largest forward step between two position reports that still counts as continuous playback. `timeupdate` fires
 * every 15-250 ms; a longer jump is a seek or scrub, never playback into a marker.
 */
export const CONTINUOUS_STEP_MS = 1500;

/** The episode holding `position_ms`. A marker belongs to the episode it starts; the film's end to the last episode. */
export function episodeAt(eps: Episode[], position_ms: number): Episode {
  let found = eps[0];
  for (const ep of eps) if (ep.start_ms <= position_ms) found = ep;
  return found;
}

const continuous = (prev_ms: number, now_ms: number, seeking: boolean) =>
  !seeking && now_ms - prev_ms >= 0 && now_ms - prev_ms <= CONTINUOUS_STEP_MS;

/**
 * The "Next episode in N s" countdown. It shows only on continuous playback into `[marker - 5 s, marker)`; a seek
 * (the element's `seeking`, or a jump larger than a playback step) clears it. Under low data there is none: the player
 * stops at the marker instead (`markerAction`).
 */
export function countdown(eps: Episode[], prev_ms: number, now_ms: number, seeking: boolean, lowData = false): { show: boolean; seconds: number; next: Episode | null } {
  const none = { show: false, seconds: 0, next: null };
  if (lowData || !continuous(prev_ms, now_ms, seeking)) return none;
  const next = eps.find((ep) => ep.n > 1 && ep.start_ms > now_ms);
  if (!next || now_ms < next.start_ms - COUNTDOWN_MS) return none;
  return { show: true, seconds: Math.ceil((next.start_ms - now_ms) / 1000), next };
}

/** The episode whose marker continuous playback crossed between two reports (`prev < start_ms <= now`), or null. */
export function crossedMarker(eps: Episode[], prev_ms: number, now_ms: number, seeking: boolean): Episode | null {
  if (!continuous(prev_ms, now_ms, seeking)) return null;
  return eps.find((ep) => ep.n > 1 && prev_ms < ep.start_ms && ep.start_ms <= now_ms) ?? null;
}

/** A Cancel names the one marker its countdown announced (`target` episode n); it never applies to another. */
export function cancelApplies(target: number | null, crossed: Episode | null): boolean {
  return target !== null && !!crossed && crossed.n === target;
}

/**
 * What the player does at a crossed marker. Low data (the Settings switch or Save-Data) never plays on into the next
 * episode: it pauses at the marker and offers "Episode n · <title> · Play". Cancel pauses at exactly the marker.
 * Otherwise playback simply continues: no pause and no new `play()`.
 */
export function markerAction(s: { lowData: boolean; cancelled: boolean; crossed: Episode | null }): "continue" | "pause_and_offer" | "pause_at_marker" {
  if (!s.crossed) return "continue";
  if (s.lowData) return "pause_and_offer";
  if (s.cancelled) return "pause_at_marker";
  return "continue";
}

/**
 * The recap on resume after a gap (design §7.3): only when the saved `video` progress is more than 12 hours old, the
 * saved place is in episode 2 or later, that episode has a recap, the player was not opened by a Film | Audio only
 * handover, and low data is off. Plays `[from_ms, to_ms)` of the same film, then seeks to `resume_ms`.
 */
export function recapPlan(s: { eps: Episode[]; saved_ms: number; updated_at: string | null; now: number; handover: boolean; lowData: boolean }): { from_ms: number; to_ms: number; resume_ms: number } | null {
  if (s.handover || s.lowData || !s.updated_at || !s.eps.length) return null;
  const at = Date.parse(s.updated_at);
  if (!Number.isFinite(at) || !(s.now - at > RECAP_GAP_MS)) return null;
  const ep = episodeAt(s.eps, s.saved_ms);
  if (ep.n < 2 || !ep.recap) return null;
  return { from_ms: ep.recap.start_ms, to_ms: ep.recap.end_ms, resume_ms: s.saved_ms };
}

/**
 * The end card after the last episode: "Read the story" always; "Hear the full narration" only when Audio only is
 * ready and checkout is on. It hands over to Audio only when the member is entitled to audio, else it opens the Pass.
 */
export function endCardActions(s: { audioReady: boolean; checkoutOn: boolean; entitledAudio: boolean }): Array<"read" | "hear_handover" | "hear_pass"> {
  if (!s.audioReady || !s.checkoutOn) return ["read"];
  return ["read", s.entitledAudio ? "hear_handover" : "hear_pass"];
}

/** Episodes before the one holding `position_ms` ("Watched" on the rail). */
export function watched(eps: Episode[], position_ms: number): Set<number> {
  const current = eps.length ? episodeAt(eps, position_ms).n : 0;
  return new Set(eps.filter((ep) => ep.n < current).map((ep) => ep.n));
}

/** "m:ss" of an episode's length (2:30 to 6:00). */
export function lengthLabel(ms: number): string {
  const total = Math.max(0, Math.floor(ms / 1000));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

/**
 * "Episode n · <title>": the name shown at a marker and in the low-data offer. The title is the contract's phrase, whole
 * (at most 60 code points by E-TITLE): it is never truncated. `word` is the UI string for "Episode".
 */
export function episodeName(ep: Episode, word = "Episode", locale = "en"): string {
  return `${word} ${ep.n.toLocaleString(locale, { useGrouping: false })} · ${ep.title}`;
}

/** The rail button's accessible name: "Episode n · <title> · m:ss", the number in the UI locale, the title whole. */
export function railLabel(ep: Episode, locale: string, word = "Episode"): string {
  return `${episodeName(ep, word, locale)} · ${lengthLabel(ep.end_ms - ep.start_ms)}`;
}

/**
 * One player tick of the countdown with its entry rule (Review Focus 1): it appears only when continuous playback
 * enters `[marker - 5 s, marker)` from before it, and stays while playback continues. `showing` is the episode n the
 * countdown currently announces, or null. A scrub into the window, then playing on, never shows it for that marker.
 */
export function countdownStep(eps: Episode[], prev_ms: number, now_ms: number, seeking: boolean, lowData: boolean, showing: number | null): { show: boolean; seconds: number; next: Episode | null } {
  const c = countdown(eps, prev_ms, now_ms, seeking, lowData);
  if (!c.show || !c.next) return c;
  if (showing === c.next.n || prev_ms < c.next.start_ms - COUNTDOWN_MS) return c;
  return { show: false, seconds: 0, next: null };
}
