"""Join the separately synthesized segments of one voice unit into the unit's single WAV.

The narration notebook embeds this file's source verbatim (colab_jobs._notebook), so the code the
GPU runs is the code the tests exercise. It needs only numpy. A unit without segments is never
passed through here: its WAV is written exactly as before (dry, nothing added).

Between two segments (a narrator line and a character line, or two speakers) it inserts
SEGMENT_GAP_MS of silence, a short natural breath between voices, and fades the touching edges in
and out over EDGE_FADE_MS so the cut to silence never clicks. The unit's outer start and end are
left untouched, so measured unit ends stay speech ends (film.narration_track adds every pause
between units, once).

Expressive titles (eav.expressive, a cast.json with `tone`) pass each gap's length (gaps_ms, from
the unit's job row) and room-tone settings (room): the gap is then a soft, deterministic room-tone
bed (room_tone) instead of digital silence. film.narration_track uses the same room_tone between
units of such a title.
"""
SEGMENT_GAP_MS = 150
EDGE_FADE_MS = 5


def room_tone(n, rate, dbfs=-62.0, seed=0, fade_ms=10, smooth_ms=0.5):
    """n samples of soft room tone at `dbfs` RMS: splitmix64 noise of the sample index (the same
    on every machine and numpy version), smoothed by a Hann kernel of smooth_ms, with fade_ms
    raised-cosine fades in and out. Deterministic for (n, rate, dbfs, seed, fade_ms, smooth_ms)."""
    import numpy as np
    n = int(n)
    if n <= 0:
        return np.zeros(0, dtype="float32")
    with np.errstate(over="ignore"):
        x = np.arange(n, dtype=np.uint64) * np.uint64(0x9E3779B97F4A7C15) \
            + np.uint64(int(seed) & 0xFFFFFFFFFFFFFFFF)
        x = (x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        x = x ^ (x >> np.uint64(31))
    noise = (x >> np.uint64(11)).astype(np.float64) / float(1 << 53) * 2.0 - 1.0
    k = max(1, int(round(rate * smooth_ms / 1000)))
    if k > 1:
        kernel = np.hanning(k + 2)[1:-1]
        noise = np.convolve(noise, kernel / kernel.sum(), mode="same")
    rms = float(np.sqrt(np.mean(noise ** 2)))
    if rms > 0:
        noise = noise * (10 ** (dbfs / 20.0) / rms)
    f = min(int(round(rate * fade_ms / 1000)), n // 2)
    if f:
        ramp = 0.5 - 0.5 * np.cos(np.pi * (np.arange(f) + 0.5) / f)
        noise[:f] *= ramp
        noise[-f:] *= ramp[::-1]
    return noise.astype("float32")


def join_segments(wavs, rate, gap_ms=SEGMENT_GAP_MS, fade_ms=EDGE_FADE_MS, gaps_ms=None, room=None):
    """wavs: the segments' mono samples in order (each already trimmed to its generated length).
    gaps_ms: one gap per pair of segments (else gap_ms for every gap); room: room-tone settings
    {"dbfs", "seed", "fade_ms", "smooth_ms"} (gap k seeded seed + k), else the gaps are silence.
    Returns (joined float32 samples, [seconds of each segment as generated])."""
    import numpy as np
    parts = [np.asarray(w, dtype="float32").reshape(-1).copy() for w in wavs]
    if not parts:
        raise ValueError("a joined unit needs at least one segment")
    seconds = [round(len(p) / float(rate), 3) for p in parts]
    if len(parts) == 1:
        return parts[0], seconds
    gaps = list(gaps_ms) if gaps_ms is not None else [gap_ms] * (len(parts) - 1)
    if len(gaps) != len(parts) - 1:
        raise ValueError(f"{len(parts)} segments need {len(parts) - 1} gaps, not {len(gaps)}")
    fade = int(rate * fade_ms / 1000)
    out = []
    for i, p in enumerate(parts):
        k = min(fade, len(p) // 2)
        if k:
            ramp = (np.arange(k, dtype="float32") + 0.5) / k  # 0 -> 1, never exactly 1 at the edge
            if i > 0:
                p[:k] *= ramp
            if i < len(parts) - 1:
                p[-k:] *= ramp[::-1]
        out.append(p)
        if i < len(parts) - 1:
            n = int(round(rate * gaps[i] / 1000))
            if room:
                out.append(room_tone(n, rate, room.get("dbfs", -62.0), int(room.get("seed", 0)) + i,
                                     room.get("fade_ms", 10), room.get("smooth_ms", 0.5)))
            else:
                out.append(np.zeros(n, dtype="float32"))
    return np.concatenate(out).astype("float32"), seconds


# tidy(): Parler pads every generation with up to ~1.6 s of near-digital silence at each end, and a
# joined unit carries a segment's padding into its gap. Left in, an expressive title's composed pause
# (eav.expressive, 450-1400 ms of room tone) becomes 2-4 s of dead air with holes below the room
# tone. tidy() cuts each end to TIDY_KEEP_MS of the take's own quiet and shortens any quiet run
# inside the take to TIDY_MAX_INNER_MS, so the pause the table chose is the pause heard.
TIDY_FLOOR_DB = -50.0
TIDY_FRAME_MS = 10
TIDY_KEEP_MS = 60
TIDY_MAX_INNER_MS = 600


def _quiet_frames(x, rate, floor_db, frame_ms):
    import numpy as np
    f = max(1, int(round(rate * frame_ms / 1000)))
    n = len(x) // f
    if n == 0:
        return f, np.zeros(0, dtype=bool)
    fr = x[: n * f].reshape(n, f)
    db = 20 * np.log10(np.sqrt((fr.astype("float64") ** 2).mean(1)) + 1e-12)
    return f, db < floor_db


def tidy(samples, rate, floor_db=TIDY_FLOOR_DB, keep_ms=TIDY_KEEP_MS, max_inner_ms=TIDY_MAX_INNER_MS,
         frame_ms=TIDY_FRAME_MS):
    """One unit's take with its silent padding cut (see the note above). A frame is quiet when its
    RMS is below floor_db. Returns (samples, report): report = {"lead_ms", "trail_ms" (cut from each
    end), "inner": [[at_ms, quiet_ms, kept_ms], ...] (inner quiet runs shortened, at_ms in the
    original take)}. Speech frames are never touched; a take with no frame above floor_db is
    returned unchanged (the truncation check reports it)."""
    import numpy as np
    x = np.asarray(samples, dtype="float32").reshape(-1)
    f, quiet = _quiet_frames(x, rate, floor_db, frame_ms)
    loud = np.nonzero(~quiet)[0]
    report = {"lead_ms": 0, "trail_ms": 0, "inner": []}
    if loud.size == 0:
        return x.copy(), report
    keep = int(round(rate * keep_ms / 1000))
    start = max(0, loud[0] * f - keep)
    end = min(len(x), (loud[-1] + 1) * f + keep)
    report["lead_ms"] = round(start * 1000 / rate)
    report["trail_ms"] = round((len(x) - end) * 1000 / rate)
    cap = int(round(rate * max_inner_ms / 1000))
    pieces, pos = [], start
    i, n = int(loud[0]), int(loud[-1])
    while i <= n:
        if quiet[i]:
            j = i
            while j <= n and quiet[j]:
                j += 1
            a, b = i * f, j * f  # quiet run [a, b) inside the take
            if b - a > cap:
                half = cap // 2
                pieces.append(x[pos:a + half])
                pos = b - (cap - half)
                report["inner"].append([round(a * 1000 / rate), round((b - a) * 1000 / rate), max_inner_ms])
            i = j
        else:
            i += 1
    pieces.append(x[pos:end])
    return np.concatenate(pieces).astype("float32"), report


def joined_seconds(segment_seconds, gap_ms=SEGMENT_GAP_MS, gaps_ms=None):
    """The length a joined unit has: its segments plus one gap between each pair (gaps_ms: the
    unit's own gaps, as its job row carries them)."""
    if gaps_ms is not None:
        return sum(segment_seconds) + sum(gaps_ms[:max(0, len(segment_seconds) - 1)]) / 1000
    return sum(segment_seconds) + max(0, len(segment_seconds) - 1) * gap_ms / 1000


# Line levelling (expressive titles): Parler's takes of one voice wander by up to ~10 dB from line
# to line, so a quiet line after a loud one sounds like a different room. The mix moves each line's
# speech level toward the story's median, leaving LEVEL_KEEP_DB of its own difference (a hushed line
# stays a little hushed), lifting by at most LEVEL_MAX_DB (more would lift the take's noise with it)
# and cutting by at most LEVEL_MAX_CUT_DB (one character voice came out ~20 dB hotter than its
# narrator), and never past PEAK_CEILING_DB.
LEVEL_FLOOR_DB = -40.0
LEVEL_KEEP_DB = 2.0
LEVEL_MAX_DB = 12.0
LEVEL_MAX_CUT_DB = 24.0
PEAK_CEILING_DB = -1.0


def speech_level_db(samples, rate, floor_db=LEVEL_FLOOR_DB, frame_ms=20):
    """Median RMS (dBFS) of the 20 ms frames louder than floor_db; None for a take with none."""
    import numpy as np
    x = np.asarray(samples, dtype="float32").reshape(-1)
    f = max(1, int(round(rate * frame_ms / 1000)))
    n = len(x) // f
    if n == 0:
        return None
    db = 20 * np.log10(np.sqrt((x[: n * f].reshape(n, f).astype("float64") ** 2).mean(1)) + 1e-12)
    loud = db[db > floor_db]
    return float(np.median(loud)) if loud.size else None


def level_gain_db(level_db, target_db, peak, keep_db=LEVEL_KEEP_DB, max_db=LEVEL_MAX_DB,
                  ceiling_db=PEAK_CEILING_DB, max_cut_db=LEVEL_MAX_CUT_DB):
    """The gain (dB) that brings a line of speech level level_db to within keep_db of target_db,
    lifting by at most max_db, cutting by at most max_cut_db, never lifting the take's peak above
    ceiling_db. 0 for no level."""
    import math
    if level_db is None or target_db is None:
        return 0.0
    diff = target_db - level_db
    if abs(diff) <= keep_db:
        return 0.0
    gain = diff - math.copysign(keep_db, diff)
    gain = max(-max_cut_db, min(max_db, gain))
    if gain > 0 and peak > 0:
        gain = min(gain, ceiling_db - 20 * math.log10(peak))
    if gain < 0:
        return round(gain, 2)
    return math.floor(max(0.0, gain) * 100) / 100  # rounded down: the ceiling holds


SPAN_SLACK_S = 0.25


def segment_spans(segment_seconds, gaps_ms, n, rate, slack_s=SPAN_SLACK_S):
    """[(start, end)] sample spans of each segment inside a joined unit of n samples, from the
    seconds each segment had as generated and the gaps join_segments put between them; None when
    there are fewer than two segments or the spans do not add up to the take (within slack_s)."""
    if not segment_seconds or len(segment_seconds) < 2:
        return None
    gaps = list(gaps_ms) if gaps_ms is not None else [SEGMENT_GAP_MS] * (len(segment_seconds) - 1)
    if len(gaps) < len(segment_seconds) - 1:
        return None
    if abs(joined_seconds(segment_seconds, gaps_ms=gaps) - n / rate) > slack_s:
        return None
    spans, t = [], 0.0
    for i, sec in enumerate(segment_seconds):
        a, b = int(round(t * rate)), int(round((t + sec) * rate))
        spans.append((min(a, n), min(b, n)))
        t += sec + (gaps[i] / 1000 if i < len(segment_seconds) - 1 else 0)
    return spans
