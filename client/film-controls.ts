import { SPEEDS } from "./player-ui-state";

/** The film's own transport: pure helpers so the DOM calls stay testable without a browser. */
export function captionTrack(video: HTMLVideoElement): TextTrack | undefined {
  const tracks = video.textTracks;
  for (let i = 0; i < tracks.length; i++) if (tracks[i].kind === "subtitles" || tracks[i].kind === "captions") return tracks[i];
  return undefined;
}
export function captionsShowing(video: HTMLVideoElement): boolean {
  return captionTrack(video)?.mode === "showing";
}
/** Show or hide the captions; returns whether they are showing (false when the film has no track). */
export function setCaptions(video: HTMLVideoElement, on: boolean): boolean {
  const track = captionTrack(video);
  if (!track) return false;
  track.mode = on ? "showing" : "hidden";
  return on;
}
/** Apply a playback rate, clamped to the offered range; returns the rate in force. */
export function applyFilmSpeed(video: HTMLVideoElement, rate: number): number {
  const lo = SPEEDS[0], hi = SPEEDS[SPEEDS.length - 1];
  const next = Number.isFinite(rate) ? Math.max(lo, Math.min(hi, rate)) : 1;
  video.playbackRate = next;
  return next;
}
export type FilmKeyAction = "toggle" | "captions" | "fullscreen";
export function filmKey(key: string): FilmKeyAction | undefined {
  if (key === " " || key === "k") return "toggle";
  if (key === "c") return "captions";
  if (key === "f") return "fullscreen";
  return undefined;
}
