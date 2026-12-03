import { useRef, useState, type KeyboardEvent as ReactKeyboardEvent, type PointerEvent as ReactPointerEvent } from "react";
import { t } from "./api";
import { labelOr, litBars, mmss, playedFraction, pointerSeek, sliderKeySeek, waveHeights } from "./player-ui-state";

/** A translated label with an English fallback for a key the catalogue does not carry yet. */
export const lbl = (key: string, fallback: string) => labelOr(t(key), key, fallback);

const BARS = 96;
const HEIGHTS = waveHeights(BARS);

/**
 * The listener's waveform scrubber (the mock's #wave): a slider over the audio's length. Pointer press or drag and the
 * keyboard (arrows, Page keys, Home, End) call `onSeek` in seconds; the bars light up to the played share. The bar
 * heights are decoration only: they carry no audio data. Disabled until a source and a length exist.
 */
export function WaveScrubber({ position, duration, label, disabled, onSeek }: { position: number; duration: number; label: string; disabled: boolean; onSeek: (seconds: number) => void }) {
  const track = useRef<HTMLDivElement>(null);
  const [drag, setDrag] = useState<number | undefined>(undefined);
  const known = Number.isFinite(duration) && duration > 0;
  const shown = drag ?? position;
  const lit = litBars(shown, duration, BARS);
  const at = (event: ReactPointerEvent<HTMLDivElement>) => {
    const rect = track.current?.getBoundingClientRect();
    return rect ? pointerSeek(event.clientX, rect, duration) : undefined;
  };
  return (
    <div
      ref={track}
      className="wave pl-wave"
      role="slider"
      tabIndex={disabled ? -1 : 0}
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={known ? Math.round(duration) : 0}
      aria-valuenow={Math.round(Math.min(shown, known ? duration : 0))}
      aria-valuetext={known ? `${mmss(shown)} / ${mmss(duration)}` : mmss(shown)}
      aria-disabled={disabled || !known ? "true" : undefined}
      data-progress={Math.round(playedFraction(shown, duration) * 100)}
      onPointerDown={(event) => {
        if (disabled || !known) return;
        event.currentTarget.setPointerCapture?.(event.pointerId);
        setDrag(at(event));
      }}
      onPointerMove={(event) => { if (drag !== undefined) setDrag(at(event)); }}
      onPointerUp={(event) => {
        if (drag === undefined) return;
        const target = at(event) ?? drag;
        setDrag(undefined);
        onSeek(target);
      }}
      onPointerCancel={() => setDrag(undefined)}
      onKeyDown={(event: ReactKeyboardEvent<HTMLDivElement>) => {
        if (disabled) return;
        const next = sliderKeySeek(event.key, position, duration);
        if (next === undefined) return;
        event.preventDefault();
        onSeek(next);
      }}
    >
      {HEIGHTS.map((h, i) => <i key={i} className={i < lit ? "on" : undefined} style={{ height: `${h}%` }} />)}
    </div>
  );
}

/** The mock's play and pause glyphs. */
export function PlayGlyph({ paused, size }: { paused: boolean; size: number }) {
  return paused
    ? <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false"><path d="M8 5.2v13.6a1 1 0 0 0 1.5.86l11-6.8a1 1 0 0 0 0-1.72l-11-6.8A1 1 0 0 0 8 5.2z" /></svg>
    : <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false"><rect x="6" y="5" width="4.2" height="14" rx="1" /><rect x="13.8" y="5" width="4.2" height="14" rx="1" /></svg>;
}
