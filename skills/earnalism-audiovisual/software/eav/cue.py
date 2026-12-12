"""Per-scene music cue and film mix: ACE-Step stems under the narration (numpy + ffmpeg, no extra dependencies).

`pick_stems` chooses the drone / solo / phrase stem of a music job by measurement. `scene_mix` places the
three stems from the scene's cuts, opens 0.4 s of music silence on the dramatic peak, ducks the music under the
re-timed voice with a smooth sidechain, adds the ambience and foley bus, and masters to -16 LUFS / <= -1.5 dBTP.

Generalised cue map (all times are scene seconds of the re-timed narration; `cuts` = shot starts, `peak_at` =
the plan's dramatic peak, `total` = scene length). The spike's scene 14 map c0..c6 becomes:
  drone   fades up from silence at 0 over 4 s, holds to `peak_at` and is cut dead (30 ms) there; after the
          silence it returns 3 dB lower (stem seconds 10.. so it does not restart), fading in 1.6 s and out over 2.5 s.
  solo    the opening phrase over the first two shots: from cuts[0] - 0.5 s to cuts[2] (the third cut; at most
          `peak_at`), 1.5 s in, 2.5 s out, so it settles by the third cut. After the peak the solo resolves from stem
          second 30 at -2 dB under the end fade (1.2 s in, 2.4 s out).
  phrase  the hushed phrase over the stretch before the peak: from the last cut at least 0.5 s before `peak_at` to
          `peak_at`, at -2 dB, 2 s in, cut dead (50 ms) at the peak.
  silence music is exactly zero over [peak_at, peak_at + 0.4]; the window is clipped to `total` (a peak at the
          very end gets a shorter or no window and no return).
Levels: the stems are high-passed at 90 Hz (two cascaded 2-pole ffmpeg stages) and RMS-normalised to
-22 / -19 / -20 dBFS (drone / solo / phrase) for their relative balance; after ducking the whole music bus is scaled
so the in-speech margin is 17 dB whatever the voice level, and scene_mix raises unless it is 16-18 dB, the written
master is one linear gain (so the margin holds) and the true peak is <= -1.5 dBTP. The voice must match `total`
within 50 ms. No fade is applied to voice or ambience (the film's last scene fades, in assembly). Ducking: look-ahead, 0.25 s raised-cosine fall to the word, held across pauses under 1 s, 1.4 s release. The ambience bus ducks half-depth.

Score feedback (`validate_feedback`, `steer_from`): the owner's notes, bound to the reviewed mix's sha256, steer
the next mix (`Steer`: stem offsets, margin target, music silences, excluded stem keys) and KEEP spans copy the
reviewed pre-master bed (`audio/<scene>.bed.<sha12>.wav`) sample for sample (`splice_keep`). The voice is never
written, and a KEEP is refused once the voice changed.
"""
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import mix

SR = 48000
STEM_EXTS = (".wav", ".flac", ".mp3")
STEM_DB = {"drone": -22.0, "solo": -19.0, "phrase": -20.0}
SILENCE_S = 0.4
DUCK_DB = 8.0
MARGIN_DB = 17.0
MARGIN_RANGE = (16.0, 18.0)
TRUE_PEAK_MAX = -1.5
MAX_VOICE_DRIFT_S = 0.05
HIGHPASS = "highpass=f=90:poles=2,highpass=f=90:poles=2"
_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NO_MUSIC_FADE_S = 0.3
KEEP_XFADE = 2400            # 50 ms raised-cosine joins, placed just outside each KEEP span


def read(path, start=0.0, dur=None, ch=2, af=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", str(path)]
    if dur:
        cmd += ["-t", f"{dur:.3f}"]
    if af:
        cmd += ["-af", af]
    raw = subprocess.run(cmd + ["-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()


def read_bytes(data: bytes, ch=2):
    """`read` for audio already in memory (ffmpeg reads it from stdin), so the bytes decoded are the bytes the caller
    hashed and the file is never opened a second time."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"],
                         input=data, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()


def stem_path(stems_dir, key) -> Path:
    for ext in STEM_EXTS:
        p = Path(stems_dir) / (key + ext)
        if p.is_file():
            return p
    raise ValueError(f"stem {key} not found in {stems_dir} (looked for {key}{'|'.join(STEM_EXTS)})")


def db(x):
    return 10 ** (x / 20)


def rms_norm(x, target_db):
    return x * db(target_db) / (np.sqrt(np.mean(x ** 2)) + 1e-9)


def place(bus, clip, at, gain=1.0, fin=1.0, fout=1.0):
    """Add clip at `at` seconds with sin^2 fades; the part before 0 or past the bus end is dropped."""
    a = int(round(at * SR))
    if a < 0:
        clip, a = clip[-a:], 0
    if a >= len(bus) or not len(clip):
        return
    clip = clip[: len(bus) - a].copy()
    for f, side in ((int(fin * SR), 0), (int(fout * SR), 1)):
        f = min(f, len(clip) // 2)
        if f:
            ramp = np.sin(np.linspace(0, np.pi / 2, f)) ** 2
            if side == 0:
                clip[:f] *= ramp[:, None]
            else:
                clip[-f:] *= ramp[::-1][:, None]
    bus[a:a + len(clip)] += gain * clip


def _seg(x, start_s, length_s):
    """length_s of x from start_s. When the stem is shorter than asked it loops: each wrap is an equal-power
    crossfade of min(1.5 s, a quarter of the stem) from its tail into its head, never a hard join, and the position
    is the stem time asked for (so "from 10 s" or "from 30 s" means that second of the stem)."""
    n = max(0, int(round(length_s * SR)))
    start = int(start_s * SR) % len(x)
    if n <= len(x) - start or len(x) < SR // 5:
        return x[(start + np.arange(n)) % len(x)]
    xf = min(int(1.5 * SR), len(x) // 4)
    th = np.linspace(0, np.pi / 2, xf)
    up, down = np.sin(th), np.cos(th)
    if x.ndim == 2:
        up, down = up[:, None], down[:, None]
    # loop[k] is stem time k + xf; its last xf samples blend the tail into the head
    loop = np.concatenate([x[xf:len(x) - xf], x[len(x) - xf:] * down + x[:xf] * up])
    first = x[start:xf] if start < xf else x[:0]               # a start inside the head plays it raw once
    pos = max(0, start - xf)
    body = loop[(pos + np.arange(n)) % len(loop)] if len(first) == 0 else \
        loop[np.arange(max(0, n - len(first))) % len(loop)]
    return np.concatenate([first, body])[:n]


def _active(voice, hop):
    frames = len(voice) // hop
    lvl = np.sqrt(np.mean(voice[:frames * hop].reshape(frames, hop) ** 2, axis=1)) if frames else np.zeros(0)
    return lvl, (lvl > np.percentile(lvl, 95) * db(-30)) if frames else lvl.astype(bool)


DUCK_BRIDGE_S = 1.7       # a pause shorter than attack + release keeps the score down: it could not recover and re-dip
DUCK_ATTACK_S = 0.25      # the score falls over this long, ending exactly at the voice onset (it looks ahead)
DUCK_RELEASE_S = 1.4      # and rises over this long after the last word of a run; both are raised-cosine curves


def _cos_ramp(held: np.ndarray, n: int, ahead: bool) -> np.ndarray:
    """1 on held frames, falling on a raised cosine to 0 over the n frames before the next held frame (ahead) or
    after the last one (behind)."""
    i = np.arange(len(held))
    if ahead:   # distance forward to the next held frame
        nxt = np.minimum.accumulate(np.where(held, i, 10 ** 9)[::-1])[::-1]
        d = nxt - i
    else:       # distance back to the previous held frame
        d = i - np.maximum.accumulate(np.where(held, i, -10 ** 9))
    d = np.clip(d, 0, n)
    return 0.5 + 0.5 * np.cos(np.pi * d / n)


def held_frames(voice_mono) -> np.ndarray:
    """The 10 ms frames the duck holds down: the voice's active frames with every pause shorter than DUCK_BRIDGE_S
    between them bridged (bool, one per frame)."""
    hop = SR // 100
    _, active = _active(voice_mono, hop)
    held = active.copy()
    idx = np.flatnonzero(active)
    if len(idx):   # bridge short gaps between speech frames
        for k in np.flatnonzero(np.diff(idx) > 1):
            if (idx[k + 1] - idx[k] - 1) * hop / SR < DUCK_BRIDGE_S:
                held[idx[k]:idx[k + 1]] = True
    return held


def duck_env(voice_mono, depth_db=DUCK_DB):
    """Smooth sidechain gain (linear, per sample), computed offline so it can look ahead. The score reaches full
    depth exactly as a word starts, stays down across pauses shorter than DUCK_BRIDGE_S (no swell and re-dip between
    words), and recovers over DUCK_RELEASE_S on raised-cosine curves: no corners, so no pumping. Wherever the voice
    is active the gain is the full depth."""
    hop = SR // 100
    held = held_frames(voice_mono)
    if not len(held):
        return np.ones(0)
    fall = _cos_ramp(held, int(DUCK_ATTACK_S * 100), True)
    rise = _cos_ramp(held, int(DUCK_RELEASE_S * 100), False)
    depth = np.where(held, 1.0, np.maximum(fall, rise))
    centres = np.arange(len(depth)) * hop + hop / 2   # interpolated to samples: no 10 ms staircase
    pos = np.arange(len(depth) * hop)
    return 10 ** (-depth_db * np.interp(pos, centres, depth) / 20)


LEVEL_SHORT_S = 0.1    # level_bed: the score's level heard over this long (a note's swell)
LEVEL_LONG_S = 1.6     # is held to its level over this long (the phrase) while the duck holds under speech
LEVEL_CUT_DB = 9.0     # at most this much off a swell
LEVEL_LIFT_DB = 6.0    # and at most this much onto a dip
LEVEL_FLOOR_DB = 20.0  # a moment this far under the phrase level (a fade from or into silence) is never lifted
LEVEL_EDGE_S = 0.1     # the levelling fades in and out over this long at the edges of the held speech


def level_bed(music: np.ndarray, held: np.ndarray) -> np.ndarray:
    """The score (n, 2) levelled while it sits under speech: on the frames `held` (10 ms, held_frames of the voice)
    its 100 ms level is brought to its 1.6 s level, measured on the mono sum (what a phone and film-score hear), at
    most LEVEL_CUT_DB down and LEVEL_LIFT_DB up, on a smooth per-sample gain. The ACE-Step solos and phrases swell and
    fall by 5-10 dB within 100 ms (Bharat Ch1, 12 Dec 2026): unlevelled, those note shapes rose in the short pauses
    between words, which film-score heard as the score swelling and dropping in 283 pauses. Outside the held speech the
    score keeps its own shape exactly; fades from and into silence are not lifted and exact zeros stay zeros."""
    hop = SR // 100
    n = len(music)
    fr = n // hop
    if fr == 0:
        return music
    mono = music.mean(axis=1) if music.ndim == 2 else music
    p = (mono[:fr * hop].astype(np.float64).reshape(fr, hop) ** 2).mean(axis=1)
    box = lambda x, k: np.convolve(x, np.ones(k) / k, mode="same")
    short = 10 * np.log10(box(p, int(LEVEL_SHORT_S * 100)) + 1e-12)
    long_ = 10 * np.log10(box(p, int(LEVEL_LONG_S * 100)) + 1e-12)
    gdb = np.clip(long_ - short, -LEVEL_CUT_DB, LEVEL_LIFT_DB)
    gdb[short < long_ - LEVEL_FLOOR_DB] = 0.0
    edge = int(LEVEL_SHORT_S * 100)
    silent = np.abs(mono[:fr * hop]).reshape(fr, hop).max(axis=1) == 0     # never lift next to an exact silence
    near_silence = box(silent.astype(np.float64), 2 * edge + 1) > 0
    gdb[near_silence] = np.minimum(gdb[near_silence], 0.0)
    w = np.zeros(fr)
    m = min(fr, len(held))
    w[:m] = np.asarray(held[:m], np.float64)
    k = int(LEVEL_EDGE_S * 100)
    w = np.minimum(w, box(w, 2 * k + 1))                       # inside the speech only, faded in and out at its edges
    ker = np.hanning(9)[1:-1]
    gdb = np.convolve(gdb * w, ker / ker.sum(), mode="same")
    if not np.any(gdb):
        return music
    centres = np.arange(fr) * hop + hop / 2
    g = 10 ** (np.interp(np.arange(n), centres, gdb, left=0.0, right=0.0) / 20)
    return music * (g[:, None] if music.ndim == 2 else g)


PEAK_OVERSAMPLE = 4
PEAK_ROUNDS = 4
PEAK_TP_MARGIN_DB = 0.3   # the voice's peak control aims this far under mix.TRUE_PEAK_LIMIT at the scene master


def _resample(x: np.ndarray, src: int, dst: int) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(src), "-ac", "1", "-i", "-",
                          "-af", f"aresample={dst}", "-f", "f32le", "-"],
                         input=np.ascontiguousarray(x, np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def _clip_over(v: np.ndarray, ceiling: float) -> np.ndarray:
    """v with only its over-ceiling part removed, on the 4x oversampled waveform (so the inter-sample peaks count and the
    clip's harmonics are filtered on the way down). The error, not the voice, is resampled: the voice is unchanged,
    sample for sample, wherever it stays under the ceiling."""
    up = _resample(v, SR, SR * PEAK_OVERSAMPLE)
    err = np.clip(up, -ceiling, ceiling) - up
    if not np.any(err):
        return v
    down = _resample(err, SR * PEAK_OVERSAMPLE, SR)
    down = np.pad(down[:len(v)], (0, max(0, len(v) - len(down))))
    return v + down


def voice_peaks(v: np.ndarray, bed: np.ndarray, target_lufs: float, tp_ceiling: float = None) -> tuple:
    """(voice, dB) so that voice + bed masters to target_lufs by one linear gain with a true peak at most tp_ceiling
    (mix.TRUE_PEAK_LIMIT - PEAK_TP_MARGIN_DB). Only the voice's over-ceiling moments are cut (`_clip_over`), so the
    score and the ambience are never pulled down by a loud syllable (the whole-mix limiter dipped the bed 6-7 dB under
    each one and let it back up in the pause after: pumping), and the rest of the voice stays the voice, which the
    voice-fitted measures (qc margin, film-score) need. dB is how much the loudest voice peak came down (0.0 when the
    mix already fits)."""
    tp_ceiling = mix.TRUE_PEAK_LIMIT - PEAK_TP_MARGIN_DB if tp_ceiling is None else tp_ceiling
    v = np.asarray(v, np.float64)
    out, ceiling_db = v, None
    with tempfile.TemporaryDirectory() as td:
        pre = Path(td) / "pre.wav"
        for _ in range(PEAK_ROUNDS + 1):
            x = out[:, None] + bed[:len(out)] if bed.ndim == 2 else (out + bed[:len(out)])[:, None]
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[1]),
                            "-i", "-", "-c:a", "pcm_f32le", str(pre)], input=x.astype(np.float32).tobytes(), check=True)
            m = mix.measure(pre)
            if m["lufs"] == float("-inf") or m["true_peak"] == float("-inf"):
                break
            over = m["true_peak"] + (target_lufs - m["lufs"]) - tp_ceiling
            if over <= 0.05 or ceiling_db is not None and ceiling_db < -60:
                break
            if ceiling_db is None:
                ceiling_db = tp_ceiling - (target_lufs - m["lufs"])
            else:
                ceiling_db -= over
            out = _clip_over(v, 10 ** (ceiling_db / 20))
    if out is v:
        return v, 0.0
    return out, round(float(20 * np.log10(np.abs(v).max() / max(np.abs(out).max(), 1e-12))), 2)


CARRY_S = 2.5     # the score runs this long past the scene's end into the next scene (see scene_mix `carry_s`)


def music_bus(stems: dict, cuts: list, peak_at: float, total: float, gain_db: dict = None,
              silences=(), carry_s: float = 0.0) -> np.ndarray:
    """The music-only bus, (n, 2) float32, from decoded and normalised stems {"drone", "solo", "phrase"}.
    `gain_db` ({role: dB}) offsets a stem's level (score feedback); `silences` [(start_s, end_s)] are exact zeros
    with NO_MUSIC_FADE_S sin^2 fades just outside them."""
    scene_total = total
    total = total + carry_s     # the bus runs carry_s past the scene; its fade-out is that tail, not the scene's end
    n = int(round(total * SR))
    bus = np.zeros((n, 2), np.float32)
    stems = {r: x * db(gain_db[r]) if (gain_db or {}).get(r) else x for r, x in stems.items()}
    drone, solo, phrase = stems["drone"], stems["solo"], stems["phrase"]
    cuts = sorted(float(c) for c in cuts) or [0.0]
    peak_at = float(peak_at)
    pre = min(peak_at, total)
    resume = peak_at + SILENCE_S
    place(bus, _seg(drone, 0.0, pre), 0.0, 1.0, fin=4.0, fout=0.03)
    c0 = cuts[0]
    open_end = min(cuts[min(2, len(cuts) - 1)], pre)
    if open_end - c0 < 1.0:
        open_end = min(pre, c0 + 6.0)
    if open_end > c0 + 0.5:
        place(bus, _seg(solo, 2.0, open_end - c0 - 0.5), max(0.0, c0 - 0.5), 1.0, fin=1.5, fout=2.5)
    start = max([c for c in cuts if c < peak_at - 0.5], default=0.0)
    if pre - start > 0.1:
        place(bus, _seg(phrase, 1.0, pre - start), start, db(-2), fin=2.0, fout=0.05)
    if resume < scene_total:
        place(bus, _seg(drone, 10.0, total - resume), resume, db(-3), fin=1.6, fout=2.5)
        place(bus, _seg(solo, 30.0, total - resume), resume, db(-2), fin=1.2, fout=2.4)
    bus[int(round(peak_at * SR)):int(round(resume * SR))] = 0.0   # slices clip at the scene end
    f = int(round(NO_MUSIC_FADE_S * SR))
    ramp = (np.sin(np.linspace(0, np.pi / 2, f)) ** 2)[:, None]
    for a, b in silences:
        a, b = max(0, int(round(a * SR))), min(n, int(round(b * SR)))
        lo = max(0, a - f)
        bus[lo:a] *= ramp[::-1][f - (a - lo):]
        hi = min(n, b + f)
        bus[b:hi] *= ramp[:hi - b]
        bus[a:b] = 0.0
    return bus


def _fx_bus(items: list, n: int) -> np.ndarray:
    """Ambience/foley entries {"path", "at", "gain_db", "fin", "fout", "start"?, "dur"?}; gain_db is the clip's RMS level."""
    bus = np.zeros((n, 2), np.float32)
    for it in items:
        clip = read(it["path"], it.get("start", 0.0), it.get("dur"))
        place(bus, rms_norm(clip, it["gain_db"]), it["at"], 1.0, it.get("fin", 0.0), it.get("fout", 0.0))
    return bus


AMBIENCE_MIN_SHARE = 0.8   # house target (reference benchmark SoRVrgoNmwM never goes silent): a warning, not a gate


def ambience_share(ambience: list, seconds: float) -> dict:
    """How much of the scene has an ambience bed under it: the union of the ambience entries' [at, at + length)
    spans over `seconds`. `ok` when it reaches AMBIENCE_MIN_SHARE. Foley is not ambience and is not counted."""
    spans = []
    for it in ambience:
        n = len(read(it["path"], it.get("start", 0.0), it.get("dur")))
        spans.append((max(0.0, it["at"]), min(seconds, it["at"] + n / SR)))
    spans.sort()
    covered, end = 0.0, 0.0
    for a, b in spans:
        a = max(a, end)
        if b > a:
            covered += b - a
            end = b
    share = round(covered / seconds, 3) if seconds > 0 else 0.0
    return {"share": share, "ok": share >= AMBIENCE_MIN_SHARE}


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_bed(x: np.ndarray, path: Path) -> str:
    """Write a (n, 2) bed as a float32 stereo 48 kHz WAV (bit-exact header); returns its sha256."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_f32le", "-bitexact", str(path)],
                   input=np.ascontiguousarray(x, np.float32).tobytes(), check=True)
    return sha256_file(path)


def scene_name(out: Path) -> str:
    name = Path(out).name
    return name[:-len(".mix.wav")] if name.endswith(".mix.wav") else Path(out).stem


def bed_path(out: Path, sha: str) -> Path:
    """Where a scene's pre-master bed with this sha256 lives: audio/<scene>.bed.<sha12>.wav beside the mix."""
    return Path(out).parent / f"{scene_name(out)}.bed.{sha[:12]}.wav"


def splice_keep(new_bed: np.ndarray, kept: list, xfade: int = KEEP_XFADE) -> np.ndarray:
    """Copy each KEEP span [a, b) of a kept bed into `new_bed` sample for sample, in order. `kept` is
    [(a, b, kept_bed)] in samples, each kept_bed the whole earlier bed. The joins are `xfade`-sample raised-cosine
    crossfades placed just outside the span (new -> kept before a, kept -> new after b), so the span is exact."""
    y = np.array(new_bed, copy=True)
    n = len(y)
    w = (0.5 - 0.5 * np.cos(np.pi * (np.arange(xfade) + 0.5) / xfade))[:, None]   # 0 -> 1, raised cosine
    for a, b, k in kept:
        if not 0 <= a < b <= n or len(k) < b:
            raise ValueError(f"KEEP span {a}-{b} samples is outside the scene ({n} samples)")
        lo, hi = max(0, a - xfade), min(n, b + xfade)
        y[lo:a] = y[lo:a] * (1 - w[xfade - (a - lo):]) + k[lo:a] * w[xfade - (a - lo):]
        y[b:hi] = k[b:hi] * w[::-1][:hi - b] + y[b:hi] * (1 - w[::-1][:hi - b])
        y[a:b] = k[a:b]
    return y


NARRATION_CHANGED = "narration changed: earlier KEEP spans are void; review the new mix"



def _limit_peaks_for_one_gain(pre: Path, target_lufs: float, margin_db: float = 1.0) -> float:
    """A scene whose narration peaks sit near full scale at a loudness under the target (true peak -0.5 dBTP at -18 LUFS)
    cannot be raised to the target by one linear gain without passing the true-peak ceiling, so ffmpeg's loudnorm falls back
    to dynamic mode and the cue refused the scene ("not a single linear gain"). Here a brief peak limiter takes only the
    overshoot off `pre`, in place, so the master that follows is one linear gain. Returns the dB the loudest peak was
    reduced by (0.0 when nothing was needed). Speech RMS and the music margin are measured before this and move by well
    under 0.1 dB, because only the few samples over the ceiling are touched."""
    m = mix.measure(pre)
    gain = target_lufs - m["lufs"]
    ceiling = mix.TRUE_PEAK_LIMIT - margin_db - gain          # dBFS the peaks may reach before the master's gain
    over = m["true_peak"] - ceiling
    if over <= 0:
        return 0.0
    lim = max(0.0625, min(1.0, 10 ** (ceiling / 20)))
    tmp = pre.with_name("pre-limited.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(pre), "-af",
                    f"alimiter=limit={lim:.5f}:attack=5:release=60:level=disabled", "-c:a", "pcm_f32le", str(tmp)],
                   check=True)
    tmp.replace(pre)
    return over

def scene_mix(voice: Path, cuts: list, peak_at: float, stems: dict, ambience: list, foley: list,
              out: Path, total: float, steer: "Steer | None" = None, carry_s: float = 0.0) -> dict:
    """Mix one scene. `stems` maps drone/solo/phrase to audio files; `steer` (score feedback, default none) offsets
    stem levels, moves the margin target, silences spans and splices KEEP spans of earlier beds. Writes `out` and
    its pre-master bed (audio/<scene>.bed.<sha12>.wav) only when every gate passes. Returns the measured
    {"voice_over_music_db", "lufs", "true_peak", "music_bus_peak_rms_db"} (loudness measured on the written `out`)
    plus "bed", "bed_sha256" and "voice_sha256". The voice file is only read."""
    steer = steer or Steer()
    n = int(round(total * SR))
    voice_sha = sha256_file(voice)
    kept = []
    for k in steer.keep:   # refuse before anything is mixed or written
        if k.get("voice_sha256") != voice_sha:
            raise ValueError(NARRATION_CHANGED)
        bp = bed_path(out, k["bed_sha256"])
        if not bp.is_file() or sha256_file(bp) != k["bed_sha256"]:
            raise ValueError(f"the kept bed {bp.name} is missing or not the recorded sha256 {k['bed_sha256'][:12]}")
        kb = read(bp).astype(np.float64)
        if len(kb) != n:
            raise ValueError(NARRATION_CHANGED + f" (the kept bed is {len(kb)} samples, this scene {n})")
        kept.append((int(k["start_ms"]) * SR // 1000, int(k["end_ms"]) * SR // 1000, kb))
    v = read(voice, ch=1)[:, 0]
    if abs(len(v) - n) > MAX_VOICE_DRIFT_S * SR:
        raise ValueError(f"voice {voice} is {len(v) / SR:.3f} s but the plan says {total:.3f} s "
                         f"(more than {MAX_VOICE_DRIFT_S * 1000:.0f} ms apart); use the re-timed narration of this plan")
    v = np.pad(v[:n], (0, max(0, n - len(v))))
    dec = {r: rms_norm(read(stems[r], af=HIGHPASS), STEM_DB[r]) for r in ("drone", "solo", "phrase")}
    music = music_bus(dec, cuts, peak_at, total, steer.stem_gain_db, steer.silences, carry_s)
    tail = music[n:]                  # the score's continuation into the next scene (empty without carry_s)
    music = level_bed(music[:n], held_frames(v))   # the score's own swells stay out of the pauses between words
    g = duck_env(v)
    g = np.pad(g, (0, max(0, n - len(g))), mode="edge")[:n, None]
    _, act = _active(v, SR // 100)
    sp = np.repeat(act, SR // 100)
    sp = np.pad(sp, (0, n - len(sp)))[:n]
    if not sp.any():
        raise ValueError(f"voice {voice} has no speech to measure the music margin against")
    vrms = np.sqrt(np.mean(v[sp] ** 2) + 1e-18)
    # keep the stems' relative levels; scale the whole bus so the ducked music sits margin_db under the speech
    scale = db(20 * np.log10(vrms / (np.sqrt(np.mean((music * g)[sp] ** 2)) + 1e-9)) - steer.margin_db)
    music, tail = music * scale, tail * scale
    ducked = music * g
    amb = _fx_bus(list(ambience) + list(foley), n)
    room = amb * (0.5 + 0.5 * g)
    bed = ducked + room                                   # the pre-master bed: what a KEEP preserves
    if kept:
        spliced = splice_keep(bed, kept, KEEP_XFADE)
        changed = np.any(spliced != bed, axis=1)
        ducked = np.array(ducked, copy=True)
        ducked[changed] = (spliced - room)[changed]       # the gates measure the music actually in the result
        bed = spliced
    # no whole-mix fade: the film's last scene fades (Task 8). A peaky narration cannot reach -16 LUFS by gain alone:
    # its loud syllables are cut on the voice only, so the bed under them never dips and swells back (voice_peaks)
    v_mix, voice_cut_db = voice_peaks(v, bed, -16.0)
    mixed = v_mix[:, None] + bed
    pk = slice(min(int(round(peak_at * SR)), n), min(int(round((peak_at + SILENCE_S) * SR)), n))
    # spec 7 "silence at peaks": RMS of the music-only bus over the peak window (-200 when empty or silent)
    peak_rms_db = 20 * np.log10(float(np.sqrt(np.mean(ducked[pk] ** 2))) + 1e-10) if pk.stop > pk.start else -200.0
    vm = 20 * np.log10(vrms / (np.sqrt(np.mean(ducked[sp] ** 2)) + 1e-9))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        pre, tmp_out, tmp_bed = Path(td) / "pre.wav", Path(td) / ("out" + out.suffix), Path(td) / "bed.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", str(pre)],
                       input=mixed.astype(np.float32).tobytes(), check=True)
        limited_db = _limit_peaks_for_one_gain(pre, -16.0, margin_db=0.1)   # safety only: voice_peaks already fits
        res = mix.linear_gain_gated(pre, tmp_out, -16.0)     # loudnorm leaves linear mode when the LRA is over 11 LU
        res["peak_limited_db"] = round(voice_cut_db + limited_db, 2)
        # the master must be one gain on the bus (linear loudnorm), which keeps the margin; verify on the written file
        a, w = read(pre).ravel(), read(tmp_out).ravel()
        m = min(len(a), len(w))
        a, w = a[:m], w[:m]
        gain = float(np.dot(a, w) / (np.dot(a, a) + 1e-18))
        resid = float(np.linalg.norm(w - gain * a) / (np.linalg.norm(w) + 1e-18))
        if resid > 0.02:
            raise ValueError(f"scene master is not a single linear gain (residual {resid:.3f}); the music margin is unverified")
        if res["true_peak"] > TRUE_PEAK_MAX:
            raise ValueError(f"scene true peak {res['true_peak']:.1f} dBTP is above {TRUE_PEAK_MAX} dBTP")
        if not MARGIN_RANGE[0] <= vm <= MARGIN_RANGE[1]:
            raise ValueError(f"voice over music is {vm:.1f} dB, outside {MARGIN_RANGE[0]}-{MARGIN_RANGE[1]} dB")
        tail_out = None
        if len(tail) and float(np.abs(tail).max()) > 1e-6:   # the carried tail, at the scene master's own gain
            tail_out = out.with_name(scene_name(out) + ".tail.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                            "-c:a", "pcm_f32le", str(tail_out)],
                           input=(tail * gain).astype(np.float32).tobytes(), check=True)
        if tail_out is None:   # no stale tail from an earlier mix of this scene
            out.with_name(scene_name(out) + ".tail.wav").unlink(missing_ok=True)
        bed_sha = write_bed(bed, tmp_bed)
        bed_out = bed_path(out, bed_sha)
        shutil.move(str(tmp_bed), str(bed_out))
        shutil.move(str(tmp_out), str(out))
    return {"voice_over_music_db": round(float(vm), 1), "lufs": res["lufs"], "true_peak": res["true_peak"],
            "peak_limited_db": res.get("peak_limited_db", 0.0),
            "music_bus_peak_rms_db": round(float(peak_rms_db), 1), "bed": str(bed_out), "bed_sha256": bed_sha,
            "voice_sha256": voice_sha, **({"tail": tail_out.name} if tail_out else {})}


# ------------------------------------------------------------------ score feedback (bound to the reviewed mix)
FEEDBACK_SCHEMA = "earnalism.audiovisual-cue-feedback.v1"
TARGETS = ("drone", "solo", "phrase", "music", "ambience", "foley")
ASKS = ("quieter", "louder", "replace_stem", "no_music", "other")
STEM_STEP_DB, STEM_LIMIT_DB, MARGIN_STEP_DB = 2.0, 6.0, 1.0
NARRATION_REFUSED = "score feedback never changes narration; narration goes through import-take"


@dataclass
class Steer:
    """What the recorded feedback of a mix's lineage asks of the next mix (defaults: today's mix exactly)."""
    stem_gain_db: dict = field(default_factory=dict)      # {role: dB offset on STEM_DB}, within +-STEM_LIMIT_DB
    margin_db: float = MARGIN_DB                          # within MARGIN_RANGE
    silences: list = field(default_factory=list)          # [(start_s, end_s)] music zeroed
    keep: list = field(default_factory=list)              # [{start_ms, end_ms, bed_sha256, voice_sha256}]
    exclude: list = field(default_factory=list)           # stem keys cue --pick never picks again

    def as_json(self) -> dict:
        return {"stem_gain_db": dict(self.stem_gain_db), "margin_db": self.margin_db,
                "exclude": list(self.exclude), "silences": [list(s) for s in self.silences]}


def _span(item, what, total_ms):
    a, b = item.get("start_ms"), item.get("end_ms")
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in (a, b)):
        raise ValueError(f"{what} start_ms/end_ms must be whole ms (got {a!r}, {b!r})")
    if a < 0 or b > total_ms:
        raise ValueError(f"{what} {a}-{b} ms is outside the scene (0-{total_ms} ms)")
    if not a < b:
        raise ValueError(f"{what} start_ms {a} is not before end_ms {b}")
    return a, b


def load_feedback(path) -> dict:
    """One recorded feedback file (audio/feedback/<scene>-<sha12>[-N].json); raises ValueError unless it is one."""
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError(f"{Path(path).name} is not a readable feedback record") from None
    if not isinstance(doc, dict) or doc.get("schema") != FEEDBACK_SCHEMA:
        raise ValueError(f"{Path(path).name} is not a feedback record (schema must be {FEEDBACK_SCHEMA!r})")
    return doc


def validate_feedback(doc: dict, mix_json: dict, mix_sha: str, plan_sha: str, total_s: float,
                      pending=()) -> dict:
    """Check one owner feedback document against the mix it reviews; returns the record to write (the document
    plus the reviewed mix's stems job, stems, bed and voice sha256, which the next cue needs). `pending` is
    [(name, record)] of the records already made on this same mix: their KEEPs and notes are as fixed as this
    document's own. A note must stay KEEP_XFADE (50 ms) clear of every KEEP, whose joins lie just outside it.
    Raises ValueError."""
    if not isinstance(doc, dict):
        raise ValueError("feedback must be a JSON object")
    if doc.get("schema") != FEEDBACK_SCHEMA:
        raise ValueError(f"feedback schema must be {FEEDBACK_SCHEMA!r} (got {doc.get('schema')!r})")
    for k, typ in (("candidate_sha256", str), ("base_plan_sha256", str), ("feedback", str), ("keep", list),
                   ("notes", list)):
        if not isinstance(doc.get(k), typ) or (typ is str and not doc[k].strip()):
            raise ValueError(f"feedback document needs {k!r} ({typ.__name__}" + (", not empty)" if typ is str else ")"))
    if doc.get("scene") is not None and doc["scene"] != mix_json.get("scene"):
        raise ValueError(f"feedback is for scene {doc['scene']}, the mix is scene {mix_json.get('scene')}")
    media = doc.get("reviewed_media_sha256")
    if media is not None and not (isinstance(media, str) and re.fullmatch(r"[0-9a-f]{64}", media)):
        raise ValueError("reviewed_media_sha256 (optional: the scene film the owner watched) must be a sha256")
    if doc["candidate_sha256"] != mix_sha:
        raise ValueError(f"candidate_sha256 {doc['candidate_sha256'][:12]} is not the current mix ({mix_sha[:12]}); "
                         "review the current mix and record its sha256")
    if doc["base_plan_sha256"] != plan_sha:
        raise ValueError(f"base_plan_sha256 {doc['base_plan_sha256'][:12]} is not the current mix.json ({plan_sha[:12]})")
    total_ms = int(round(total_s * 1000))
    spans = []
    for i, k in enumerate(doc["keep"]):
        if not isinstance(k, dict):
            raise ValueError(f"keep[{i}] must be an object")
        spans.append(("keep", i, *_span(k, f"keep[{i}]", total_ms)))
    for i, nt in enumerate(doc["notes"]):
        if not isinstance(nt, dict):
            raise ValueError(f"notes[{i}] must be an object")
        target, ask = nt.get("target"), nt.get("ask")
        if str(target).lower() in ("voice", "narration"):
            raise ValueError(NARRATION_REFUSED)
        if target not in TARGETS:
            raise ValueError(f"notes[{i}] target {target!r} is not one of {', '.join(TARGETS)}")
        if ask not in ASKS:
            raise ValueError(f"notes[{i}] ask {ask!r} is not one of {', '.join(ASKS)}")
        if ask == "replace_stem" and target not in ROLES:
            raise ValueError(f"notes[{i}] replace_stem needs a stem role ({', '.join(ROLES)}), not {target!r}")
        if ask == "no_music" and target != "music":
            raise ValueError(f"notes[{i}] no_music applies to the target 'music', not {target!r}")
        if not isinstance(nt.get("text"), str):
            raise ValueError(f"notes[{i}] needs its 'text'")
        spans.append(("note", i, *_span(nt, f"notes[{i}]", total_ms)))
    mine = [(f"this record's {kind}[{i}]", kind, a, b) for kind, i, a, b in spans]
    fixed = [(f"the mix's KEEP {k['start_ms']}-{k['end_ms']}", "keep", k["start_ms"], k["end_ms"])
             for k in mix_json.get("keep") or []]   # a KEEP the mix already carries takes no notes either
    for name, rec in pending:                        # nor one another record on this mix made
        fixed += [(f"keep[{i}] of {name}", "keep", k["start_ms"], k["end_ms"]) for i, k in enumerate(rec.get("keep") or [])]
        fixed += [(f"notes[{i}] of {name}", "note", n["start_ms"], n["end_ms"]) for i, n in enumerate(rec.get("notes") or [])]
    pad = KEEP_XFADE * 1000 // SR                    # the 50 ms joins outside each KEEP
    pairs = [(mine[x], mine[y]) for x in range(len(mine)) for y in range(x + 1, len(mine))]
    pairs += [(m, f) for m in mine for f in fixed]
    for p, q in pairs:
        kinds = {p[1], q[1]}
        if kinds == {"note"}:
            continue
        if kinds == {"keep"} and q in fixed:
            continue                                 # a new KEEP over an earlier one: both stay exact
        grow = pad if kinds == {"keep", "note"} else 0
        if p[2] < q[3] + grow and q[2] < p[3] + grow:
            raise ValueError(f"{p[0]} ({p[2]}-{p[3]} ms) and {q[0]} ({q[2]}-{q[3]} ms) overlap"
                             + (f" or lie within {pad} ms (a KEEP's joins)" if grow else "")
                             + "; a KEEP span takes no notes")
    if doc["keep"] and not (mix_json.get("bed_sha256") and mix_json.get("voice_sha256")):
        raise ValueError("the reviewed mix has no recorded bed (it predates KEEP); re-run cue, then review that mix")
    return {**doc, "reviewed_stems_job": mix_json.get("stems_job"), "reviewed_stems": dict(mix_json.get("stems") or {}),
            "reviewed_bed_sha256": mix_json.get("bed_sha256"), "reviewed_voice_sha256": mix_json.get("voice_sha256")}


def steer_from(feedbacks: list, lineage_keeps: list, stems_job: str = None, voided=()) -> Steer:
    """Accumulate validated feedback records (oldest first) into the next mix's Steer, deterministically:
    replace_stem excludes the reviewed stem key; quieter/louder move a stem's level by -/+2 dB (within +-6) or the
    music margin target by +/-1 dB (within 16-18); no_music silences the span; other and ambience/foley notes are
    not applied (see unapplied_notes). KEEP spans: `lineage_keeps` first, then each record's, duplicates once;
    a KEEP in `voided` (the owner's cue --void-keeps) is never applied again. With `stems_job`, a replace_stem
    excludes its key only on the stems job that was reviewed (a -rN fix job may reuse the key names). A stem
    offset belongs to its role, so a replacement stem keeps the role's offset."""
    gone = {(k["start_ms"], k["end_ms"], k["bed_sha256"]) for k in voided}
    s = Steer(keep=[dict(k) for k in lineage_keeps if (k["start_ms"], k["end_ms"], k["bed_sha256"]) not in gone])
    seen = {(k["start_ms"], k["end_ms"], k["bed_sha256"]) for k in s.keep} | gone
    for fb in feedbacks:
        for nt in fb.get("notes") or []:
            target, ask = nt["target"], nt["ask"]
            if target in ("ambience", "foley") or ask == "other":
                continue
            if ask == "replace_stem":
                key = (fb.get("reviewed_stems") or {}).get(target)
                if not key:
                    raise ValueError(f"feedback on {fb.get('candidate_sha256', '')[:12]} has no reviewed {target} stem")
                job = fb.get("reviewed_stems_job")
                if key not in s.exclude and (stems_job is None or job is None or job == stems_job):
                    s.exclude.append(key)
            elif ask == "no_music":
                s.silences.append((nt["start_ms"] / 1000, nt["end_ms"] / 1000))
            elif target in ROLES:
                step = -STEM_STEP_DB if ask == "quieter" else STEM_STEP_DB
                s.stem_gain_db[target] = max(-STEM_LIMIT_DB, min(STEM_LIMIT_DB, s.stem_gain_db.get(target, 0.0) + step))
            else:   # music: quieter music is a larger voice-over-music margin
                step = MARGIN_STEP_DB if ask == "quieter" else -MARGIN_STEP_DB
                s.margin_db = max(MARGIN_RANGE[0], min(MARGIN_RANGE[1], s.margin_db + step))
        for k in fb.get("keep") or []:
            entry = {"start_ms": k["start_ms"], "end_ms": k["end_ms"], "bed_sha256": fb["reviewed_bed_sha256"],
                     "voice_sha256": fb["reviewed_voice_sha256"]}
            if (entry["start_ms"], entry["end_ms"], entry["bed_sha256"]) not in seen:
                seen.add((entry["start_ms"], entry["end_ms"], entry["bed_sha256"]))
                s.keep.append(entry)
    return s


def unapplied_notes(feedbacks: list) -> list:
    """The notes no code applies (ask other, or any ask on ambience/foley), as operator lines."""
    return [f"{nt['target']} {nt['ask']} {nt['start_ms'] / 1000:.1f}-{nt['end_ms'] / 1000:.1f} s: {nt['text']}"
            for fb in feedbacks for nt in fb.get("notes") or []
            if nt["target"] in ("ambience", "foley") or nt["ask"] == "other"]


# ------------------------------------------------------------------ stem picking
def _tonic_pc(tonic: str) -> int:
    m = re.fullmatch(r"([A-Ga-g])([#b]?)", tonic.strip())
    if not m:
        raise ValueError(f"tonic {tonic!r} is not a note name such as D, F# or Bb")
    return (_PC[m.group(1).upper()] + {"#": 1, "b": -1, "": 0}[m.group(2)]) % 12


def stem_features(path, tonic_pc: int) -> dict:
    """Measured at 22.05 kHz mono: tonic_in_top2 (chroma), onset_rate (onsets/s), pulse (0..1), low_energy (0..1)."""
    sr = 22050
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    nfft, hop = 4096, 512
    if len(x) < nfft:
        x = np.pad(x, (0, nfft - len(x)))
    win = np.hanning(nfft)
    frames = np.stack([x[i:i + nfft] * win for i in range(0, len(x) - nfft + 1, hop)])
    mag = np.abs(np.fft.rfft(frames, axis=1))
    freqs = np.fft.rfftfreq(nfft, 1 / sr)
    band = (freqs >= 55) & (freqs <= 2000)
    pcs = np.round(12 * np.log2(freqs[band] / 440.0) + 69).astype(int) % 12
    chroma = np.bincount(pcs, weights=(mag[:, band] ** 2).sum(axis=0), minlength=12)
    top2 = np.argsort(chroma)[-2:]
    power = (mag ** 2).sum(axis=0)
    low = float(power[freqs < 120].sum() / (power.sum() + 1e-12))
    flux = np.maximum(np.diff(mag, axis=0), 0).sum(axis=1)
    thr = max(flux.mean() + 1.5 * flux.std(), 0.15 * (mag.sum(axis=1).mean() + 1e-12))
    peaks = (flux[1:-1] > thr) & (flux[1:-1] >= flux[:-2]) & (flux[1:-1] > flux[2:])
    onset_rate = float(peaks.sum() / (len(x) / sr))
    k = int(1.0 * sr / hop)                                   # remove slow swell before looking for a pulse
    f = flux - np.convolve(np.pad(flux, k // 2, mode="edge"), np.ones(k) / k, mode="valid")[:len(flux)]
    ac = np.correlate(f, f, "full")[len(f) - 1:]
    lo, hi = int(0.25 * sr / hop), int(1.0 * sr / hop)
    pulse = float(max(0.0, ac[lo:hi + 1].max() / (ac[0] + 1e-12))) if peaks.any() and len(ac) > hi and ac[0] > 0 else 0.0
    return {"tonic_in_top2": bool(tonic_pc in top2), "onset_rate": onset_rate, "pulse": pulse, "low_energy": low}


def _unit(vals: dict) -> dict:
    lo, hi = min(vals.values()), max(vals.values())
    return {k: (v - lo) / (hi - lo) if hi > lo else 0.0 for k, v in vals.items()}


ROLES = ("drone", "solo", "phrase")
_CC0 = re.compile(r"cc[ -]?0(?:[ -]1\.0(?: universal)?)?", re.I)
_PD = re.compile(r"public domain|pd", re.I)


def stem_role(key: str, declared: str = None):
    """A stem's family: the role its music spec item declared, else a whole hyphen-separated token of its key
    (p3-drone-2 is a drone); None when neither says (an unlabelled stem is never picked for a role)."""
    if declared in ROLES:
        return declared
    tokens = str(key).lower().split("-")
    found = [r for r in ROLES if r in tokens]
    return found[0] if len(found) == 1 else None


def licence_ok(record, *, local_music=False) -> str | None:
    """The basis a sound's licence record gives for using it (the sfx licence format: {title, page, licence,
    author, basis}), or None. Only CC0 (a recording, or original synthesis dedicated to CC0) and public domain by
    the author's own worldwide release (basis.rule "author-release") pass; anything else fails closed. The
    "owned-composition" rule passes only with local_music=True, which only the locally composed music job's own
    checks (importer._check_composition, stem_licence_problems of a composed job) pass: an sfx, foley, ambience
    or any other record that claims it is refused."""
    if not isinstance(record, dict):
        return None
    lic = str(record.get("licence") or "").strip()
    rule = (record.get("basis") or {}).get("rule") if isinstance(record.get("basis"), dict) else None
    if (_CC0.fullmatch(lic) or lic.upper() == "CC0-1.0") and rule in (None, "cc0", "cc0-synthesis"):
        return "cc0-synthesis" if rule == "cc0-synthesis" else "cc0"
    if _PD.fullmatch(lic) and rule == "author-release":
        return "author-release"
    if local_music and rule == OWNED_RULE and not owned_composition_missing(record):
        return OWNED_RULE
    return None


OWNED_LICENCE = "Earnalism original composition"
OWNED_RULE = "owned-composition"
_SHA64 = re.compile(r"[0-9a-f]{64}")


def owned_composition_missing(record) -> list:
    """What a locally composed cue's licence record lacks (R6), [] when it is complete. An Earnalism composition
    rendered from CC0 samples is accepted only when the record carries the sample set, the CC0 source of those
    samples and every sample's sha256 and CC0-1.0 licence: {"licence": OWNED_LICENCE, "basis": {"rule":
    "owned-composition", "samples": [{file, sha256, licence}], "source": {collection, licence}}}."""
    if not isinstance(record, dict):
        return ["a licence record"]
    basis = record.get("basis") if isinstance(record.get("basis"), dict) else {}
    miss = []
    if str(record.get("licence") or "").strip() != OWNED_LICENCE:
        miss.append(f'licence "{OWNED_LICENCE}" (it says {record.get("licence")!r})')
    if basis.get("rule") != OWNED_RULE:
        miss.append(f'basis.rule "{OWNED_RULE}"')
    samples = basis.get("samples")
    if not isinstance(samples, list) or not samples:
        miss.append("the sample set (basis.samples)")
    else:
        for i, s in enumerate(samples, 1):
            s = s if isinstance(s, dict) else {}
            name = s.get("file") if isinstance(s.get("file"), str) and s.get("file") else None
            label = name or f"sample {i}"
            if name is None:
                miss.append(f"the file name of sample {i}")
            if not isinstance(s.get("sha256"), str) or not _SHA64.fullmatch(s["sha256"]):
                miss.append(f"the sha256 of {label}")
            if s.get("licence") != "CC0-1.0":
                miss.append(f"the CC0-1.0 licence of {label} (it says {s.get('licence')!r})")
    src = basis.get("source")
    if not isinstance(src, dict) or not str(src.get("collection") or "").strip():
        miss.append("its CC0 source (basis.source.collection)")
    elif src.get("licence") != "CC0-1.0":
        miss.append(f"the CC0-1.0 licence of its source (basis.source.licence says {src.get('licence')!r})")
    return miss


def _owned_claim(rec) -> bool:
    return isinstance(rec, dict) and (rec.get("licence") == OWNED_LICENCE or (
        isinstance(rec.get("basis"), dict) and rec["basis"].get("rule") == OWNED_RULE))


def stem_licence_problems(stems_dir, composed=False) -> list:
    """One problem per stem of an imported music folder whose licence record is missing or not accepted, naming what
    is missing. `composed` is True for a job built with route "local" and composed by compose.COMPOSER: its stems
    must each carry an owned-composition record in licences.json (a missing licences.json is a refusal, not a pass),
    and every record's samples are re-verified against compose.check_kit() and the kit manifest's sha256s here, where
    the composition is used. For any other job the owned-composition licence is refused outright; a folder of such a
    job without licences.json (an ACE-Step job) is [], unchanged."""
    lic = Path(stems_dir) / "licences.json"
    if not lic.is_file():
        return ["licences.json is missing: a locally composed job carries one owned-composition record per stem "
                "(rule \"owned-composition\")"] if composed else []
    try:
        records = json.loads(lic.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"licences.json is unreadable ({e})"]
    records = records if isinstance(records, dict) else {}
    kit, kit_err = _kit_hashes() if composed else (None, None)
    out = []
    for p in sorted(Path(stems_dir).iterdir()):
        if not p.is_file() or p.suffix.lower() not in STEM_EXTS or p.stem.endswith(".raw"):
            continue
        rec = records.get(p.name)
        if not composed:
            if _owned_claim(rec):
                out.append(f"{p.name}: the owned-composition licence is accepted only for a music job composed "
                           "locally (job music --local, composed by eav-compose-vcsl); this job is not")
            elif licence_ok(rec) is None:
                out.append(f"{p.name}: no licence record" if not isinstance(rec, dict)
                           else f"{p.name}: licence {rec.get('licence')!r} is not accepted")
            continue
        if not isinstance(rec, dict):
            out.append(f"{p.name}: no licence record")
        elif licence_ok(rec, local_music=True) != OWNED_RULE:
            out.append(f"{p.name}: the record lacks " + ", ".join(owned_composition_missing(rec)))
        else:
            why = _composition_sample_problems(rec, kit_err, kit)
            if why:
                out.append(f"{p.name}: {why}")
    return out


_SFX_STOP = {"the", "and", "for", "with", "of", "a", "an", "in", "on", "at", "to", "sound", "audio", "filetype"}


def sfx_matches_query(record, query) -> bool:
    """Whether a sound's licence record names the sound that was asked for: at least one search word (plural
    stemmed, whole words only: "crow" is not "crowd") appears in the record's title or description. A mismatch is
    not a licence problem but an obvious wrong-content risk (a tooth-brushing clip filed as a broom), so the
    importer flags it for review. Same word rule as the Colab sound cell (templates/sfx_cell.py.txt)."""
    if not isinstance(record, dict):
        return False
    words = [w for w in re.findall(r"[a-z0-9]+", str(query).lower()) if len(w) >= 3 and w not in _SFX_STOP]
    keys = [w[:-1] if w.endswith("s") and len(w) > 3 else w for w in words]
    text = set(re.findall(r"[a-z0-9]+", f"{record.get('title') or ''} {record.get('description') or ''}".lower()))
    return any(k in text or k + "s" in text or k + "es" in text for k in keys)


def _composition_sample_problems(rec, kit_err, kit) -> str | None:
    """Why a composed record's samples do not match the verified kit (None when they do)."""
    if kit_err:
        return kit_err
    bad = [s["file"] for s in rec["basis"]["samples"] if kit.get(s["file"]) != s["sha256"]]
    return (f"sample {', '.join(bad)} is not the verified kit's (sha256 differs or it is not in the kit)"
            if bad else None)


def _kit_hashes():
    """({file: sha256} of the verified kit, None) or (None, why the kit does not verify)."""
    from . import compose   # compose imports this module
    errs = compose.check_kit()
    if errs:
        return None, "the VCSL sample kit does not verify: " + "; ".join(errs)
    doc, _ = compose._kit_manifest(compose.KIT)
    return {s["file"]: s["sha256"] for s in doc["samples"]}, None


def sound_licence(path, composed_dirs=()) -> dict:
    """The licence record of one ambience or foley file: the licences.json beside it (imported film_clips
    sfx/licences.json keys files as sfx-<name>-<n>.<ext>; a synthesis folder keys them by file name). Raises
    ValueError when there is none or it is not CC0 / author-released public domain. The owned-composition licence
    is accepted only for a file inside one of `composed_dirs` (the imported folder of a locally composed music job:
    a composed edge sting), and then only with its samples re-verified against the kit; never otherwise."""
    path = Path(path)
    lic = path.parent / "licences.json"
    try:
        records = json.loads(lic.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError(f"{path.name} has no readable licence record ({lic} is missing or not JSON)") from None
    rec = (records.get(path.name) or records.get("sfx-" + path.name)) if isinstance(records, dict) else None
    local = _owned_claim(rec) and path.parent.resolve() in {Path(d).resolve() for d in composed_dirs}
    if _owned_claim(rec) and not local:
        raise ValueError(f"{path.name}: the owned-composition licence is accepted only for a locally composed music "
                         "job's own folder, never for an ambience or foley sound")
    if local:
        kit, kit_err = _kit_hashes()
        why = None if licence_ok(rec, local_music=True) == OWNED_RULE else \
            "the record lacks " + ", ".join(owned_composition_missing(rec))
        why = why or _composition_sample_problems(rec, kit_err, kit)
        if why:
            raise ValueError(f"{path.name}: {why}")
    basis = licence_ok(rec, local_music=local)
    if basis is None:
        raise ValueError(f"{path.name} has no CC0 or author-released public-domain licence record in {lic}"
                         + (f" (it says {rec.get('licence')!r})" if isinstance(rec, dict) else ""))
    return {"basis": basis, "licence": rec.get("licence"), "record": str(lic.resolve()),
            **{k: rec[k] for k in ("title", "page", "author") if rec.get(k)}}


def pick_stems(stems_dir: Path, tonic: str, roles: dict = None, exclude=()) -> dict:
    """Choose {"drone", "solo", "phrase"} keys from <stems_dir>/<key>.wav|.flac|.mp3, never reusing a key.
    With `roles` ({key: drone|solo|phrase}) each role picks only among its own family (F7: an esraj is never the
    drone, and a tanpura's cycle is only weighed against other drones); a role with no stem of its family raises.

    Per stem: t = 1 when the tonic is in the chroma top-2, else 0; o, p, l = onset rate, pulse autocorrelation
    and energy below 120 Hz, each min-max normalised across the stems (0 best). Scores, highest wins, assigned
    in this order from the stems still free (ties break on the key name):
      drone  = 2t - o - p       a sustained, unpulsed bed on the tonic
      solo   = 1.5t - 0.5o - p - l   a melodic line on the tonic that stays out of the low end
      phrase = t - p - l        a phrase that carries the tonic without pulse or mud
    `exclude` lists stem keys score feedback replaced (replace_stem): they are measured but never picked.
    """
    pc = _tonic_pc(tonic)
    keys = sorted({p.stem for p in Path(stems_dir).iterdir()
                   if p.is_file() and p.suffix.lower() in STEM_EXTS and not p.stem.endswith(".raw")})
    if len(keys) < 3:
        raise ValueError(f"{stems_dir} has {len(keys)} stem(s); picking needs at least 3")
    feats = {k: stem_features(stem_path(stems_dir, k), pc) for k in keys}
    o, p, l = (_unit({k: feats[k][m] for k in keys}) for m in ("onset_rate", "pulse", "low_energy"))
    t = {k: 1.0 if feats[k]["tonic_in_top2"] else 0.0 for k in keys}
    score = {"drone": lambda k: 2 * t[k] - o[k] - p[k],
             "solo": lambda k: 1.5 * t[k] - 0.5 * o[k] - p[k] - l[k],
             "phrase": lambda k: t[k] - p[k] - l[k]}
    free, pick = list(keys), {}
    for role, fn in score.items():
        pool = [k for k in free if (roles is None or roles.get(k) == role) and k not in exclude]
        if not pool and any(roles is None or roles.get(k) == role for k in free):
            raise ValueError(f"every {role} stem in {stems_dir} was replaced by score feedback "
                             f"({', '.join(sorted(exclude))}): build a fix music job (owner approves the -rN id)")
        if not pool:
            raise ValueError(f"no {role} stem in {stems_dir}: label each stem drone, solo or phrase (the music spec "
                             "item's \"role\", or the word in its key)")
        if roles is not None:   # within one family the measures compare like with like
            o, p, l = (_unit({k: feats[k][m] for k in pool}) for m in ("onset_rate", "pulse", "low_energy"))
        pick[role] = max(pool, key=lambda k: (round(score[role](k), 9), [-ord(c) for c in k]))
        free.remove(pick[role])
    return pick


def write_pick(stems_dir: Path, tonic: str, pick: dict) -> Path:
    p = Path(stems_dir) / "cue-pick.json"
    p.write_text(json.dumps({"tonic": tonic, **pick}, indent=1) + "\n", encoding="utf-8")
    return p
