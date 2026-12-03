/** Pure helpers for the B+F player faces (waveform scrubber, clocks, labels, stylesheet). No DOM state, so they are unit tested. */

/** "9:00", "10:12", "1:02:03": minutes need no leading zero, as in the approved mock. Not finite or negative reads 0:00. */
export function mmss(seconds: number): string {
  const total = Number.isFinite(seconds) ? Math.max(0, Math.round(seconds)) : 0;
  const hours = Math.floor(total / 3600), minutes = Math.floor((total % 3600) / 60), rest = total % 60;
  const pad = (n: number) => String(n).padStart(2, "0");
  return hours ? `${hours}:${pad(minutes)}:${pad(rest)}` : `${minutes}:${pad(rest)}`;
}
/** "−28:08": time left, with the typographic minus of the mock. */
export function timeLeft(position: number, duration: number): string {
  const left = Number.isFinite(duration) && duration > 0 ? Math.max(0, duration - Math.max(0, position)) : 0;
  return `−${mmss(left)}`;
}
/** Played share in [0, 1]; 0 while the length is unknown. */
export function playedFraction(position: number, duration: number): number {
  if (!Number.isFinite(duration) || duration <= 0 || !Number.isFinite(position)) return 0;
  return Math.max(0, Math.min(1, position / duration));
}
/** How many of `count` bars are lit for the played share (rounded, as the mock paints them). */
export function litBars(position: number, duration: number, count: number): number {
  return Math.round(playedFraction(position, duration) * count);
}
/** Bar heights in percent: the mock's seeded shape, so the same audio always draws the same scrubber. The bars are decoration, not audio data. */
export function waveHeights(count = 96): number[] {
  let seed = 7;
  const random = () => { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; };
  return Array.from({ length: count }, (_, i) => 18 + Math.round(Math.abs(Math.sin(i / 6.2)) * 46 + random() * 30));
}
/** Seek target in seconds for a pointer at `clientX` over a track; undefined while the length is unknown. */
export function pointerSeek(clientX: number, track: { left: number; width: number }, duration: number): number | undefined {
  if (!Number.isFinite(duration) || duration <= 0 || !(track.width > 0)) return undefined;
  return Math.max(0, Math.min(1, (clientX - track.left) / track.width)) * duration;
}
/** Keyboard steps of a slider (arrows 5 s, Page keys 30 s, Home and End); undefined for any other key or an unknown length. */
export function sliderKeySeek(key: string, position: number, duration: number): number | undefined {
  if (!Number.isFinite(duration) || duration <= 0) return undefined;
  const clamp = (value: number) => Math.max(0, Math.min(duration, value));
  switch (key) {
    case "ArrowRight": case "ArrowUp": return clamp(position + 5);
    case "ArrowLeft": case "ArrowDown": return clamp(position - 5);
    case "PageUp": return clamp(position + 30);
    case "PageDown": return clamp(position - 30);
    case "Home": return 0;
    case "End": return duration;
    default: return undefined;
  }
}
export const SPEEDS = [0.75, 1, 1.25, 1.5, 1.75, 2] as const;
/** The sleep timer choices, in the order the select lists them. */
export const SLEEP_MINUTES = [5, 15, 30, 60] as const;
/** A translated label, or the English fallback while the catalogue has no such key (t() returns the key itself, spaced). */
export function labelOr(translated: string, key: string, fallback: string): string {
  return translated === key.replaceAll("_", " ") ? fallback : translated;
}
/** Add `<link rel="stylesheet">` to the head for the player styles once (a link in the page body leaves with the page). The docked mini player outlives the page that loaded them, so a client-side visit must be able to bring them in. */
export function ensureStylesheet(doc: Document, href: string | null | undefined): void {
  if (!href) return;
  let target: URL;
  try { target = new URL(href, doc.baseURI); } catch { return; }
  if (!/^https?:$/.test(target.protocol) || !target.pathname.endsWith(".css")) return;
  const present = Array.from(doc.head.querySelectorAll<HTMLLinkElement>('link[rel="stylesheet"]')).some((link) => new URL(link.href, doc.baseURI).pathname === target.pathname);
  if (present) return;
  const link = doc.createElement("link");
  link.rel = "stylesheet";
  link.href = target.href;
  doc.head.append(link);
}
