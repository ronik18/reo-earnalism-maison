"""Quality checks: contact sheet, loop-closure SSIM, speech onset and truncated narration (ffmpeg),
and the cinematic-film gates."""
import json
import math
import re
import statistics
import subprocess
import tempfile
from pathlib import Path

from . import languages


def _duration(video) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(video)], check=True, capture_output=True, text=True)
    return float(r.stdout.strip())


# Parler-TTS stops at a hard ~30.2 s per generate(): a unit this long was probably cut off.
TRUNCATION_CAP_S = 29.0
# A unit whose characters/second exceed this multiple of the job's median lost words.
CPS_RATIO = 1.6
# Below this many characters a unit's chars/s is dominated by its leading/trailing breath, so the
# ratio test never flags it (the job median, over every unit, is robust to a few of them); the
# duration test still applies, and a unit with no audio at all is always suspect.
MIN_RATIO_CHARS = 40
# A voice needs this many measured rows (units or segments) for its own rate median.
MIN_VOICE_ROWS = 5


def truncation_suspects(rows) -> list:
    """rows: [{"unit_key", "chars", "seconds"}] of one narration job (a multi-voice unit gives one
    row per segment, with "segment" (1-based) and "voice"). Returns the suspect_truncated ones,
    each with its measurements and reasons (duration at the cap, no audio, or speech too fast for a
    row of at least MIN_RATIO_CHARS characters). The rate median is taken per voice (rows with no
    voice share one median: a single-voice job is measured exactly as before)."""
    by_voice = {}
    for r in rows:
        if r["seconds"] > 0:
            by_voice.setdefault(r.get("voice"), []).append(r["chars"] / r["seconds"])
    every = [x for xs in by_voice.values() for x in xs]
    overall = statistics.median(every) if every else 0.0
    # a voice heard in only a few rows (a minor character) is measured against the job median: its
    # own median would be the suspect row itself
    medians = {v: statistics.median(x) if v is None or len(x) >= MIN_VOICE_ROWS else overall
               for v, x in by_voice.items()}
    out = []
    for r in rows:
        median = medians.get(r.get("voice"), 0.0)
        cps = r["chars"] / r["seconds"] if r["seconds"] > 0 else float("inf")
        reasons = []
        if r["seconds"] >= TRUNCATION_CAP_S:
            reasons.append(f"duration {r['seconds']:.2f} s >= {TRUNCATION_CAP_S} s")
        if r["seconds"] <= 0:
            reasons.append("no audio (0 s)")
        elif median and r["chars"] >= MIN_RATIO_CHARS and cps > CPS_RATIO * median:
            own = r.get("voice") is not None and len(by_voice[r["voice"]]) >= MIN_VOICE_ROWS
            what = f"{r['voice']} median" if own else "job median"
            reasons.append(f"{cps:.1f} chars/s > {CPS_RATIO} x {what} {median:.1f}")
        if reasons:
            row = {"unit_key": r["unit_key"], "chars": r["chars"],
                   "seconds": round(r["seconds"], 3), "chars_per_s": round(cps, 2),
                   "reasons": reasons}
            for k in ("segment", "voice"):
                if r.get(k) is not None:
                    row[k] = r[k]
            out.append(row)
    return out


# A joined unit whose length differs from its reported segments (+ gaps) by more than this is
# measured whole instead (the report does not describe the file).
SEGMENT_SLACK_S = 0.25


def narration_rows(units, wav_dir, voices=None) -> list:
    """The rows truncation_suspects measures. voices (from the job's own job.json rows): unit_key ->
    {"voice": the unit's (narrator's) voice, "segments": [{"text", "voice"}], "segment_seconds":
    [seconds] or None}. A multi-voice unit with reported segment seconds that match its WAV gives
    one row per segment, so a segment cut off inside a joined unit is still caught; otherwise a
    unit is one row (with its voice, if known). Without voices: one row per unit, as always."""
    from .film import unit_wav
    from .narration_join import joined_seconds
    rows = []
    for u in units:
        k = u["unit_key"]
        seconds = _duration(unit_wav(wav_dir, k))
        info = (voices or {}).get(k) or {}
        segs, seg_s = info.get("segments"), info.get("segment_seconds")
        if segs and seg_s and len(seg_s) == len(segs) \
                and abs(joined_seconds(seg_s, gaps_ms=info.get("segment_gaps_ms")) - seconds) \
                <= SEGMENT_SLACK_S:
            rows += [{"unit_key": k, "segment": i, "voice": s.get("voice"), "chars": len(s["text"]),
                      "seconds": float(x)} for i, (s, x) in enumerate(zip(segs, seg_s), 1)]
            continue
        rows.append({"unit_key": k, "voice": info.get("voice"), "chars": len(u["text"]),
                     "seconds": seconds})
    return rows


def narration_suspects(units, wav_dir, voices=None) -> list:
    """truncation_suspects over a job's units and WAVs (one folder or a chunk group's folders);
    voices: see narration_rows (multi-voice jobs)."""
    return truncation_suspects(narration_rows(units, wav_dir, voices))


def speech_onset(audio, threshold_db=-40.0, rate=16000):
    """Seconds before the first sample louder than threshold_db (None if it never is)."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio), "-ac", "1", "-ar", str(rate),
                          "-f", "f32le", "-"], check=True, capture_output=True).stdout
    samples = np.abs(np.frombuffer(raw, np.float32))
    loud = np.nonzero(samples >= 10 ** (threshold_db / 20))[0]
    return round(float(loud[0]) / rate, 4) if loud.size else None


MAX_SHEET_FRAMES = 100  # 20 rows of 5 at 320 px: 6,400 px tall (JPEG caps a side at 65,500 px)


def contact_sheet(video, out, every_s=1.0, cols=5, thumb_h=320, max_tiles=None):
    """Tile one thumbnail per `every_s` seconds into a single image. A long film is sampled
    more sparsely so the sheet stays at most `max_tiles` (default MAX_SHEET_FRAMES) thumbnails
    (JPEG caps a side at 65,500 px; a 21-minute film at 1 s per thumbnail would need 80,640 px)."""
    duration = _duration(video)
    every_s = max(every_s, duration / (max_tiles or MAX_SHEET_FRAMES))
    n = max(1, int(math.ceil(duration / every_s)))
    rows = math.ceil(n / cols)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vf",
                    f"fps=1/{every_s},scale=-2:{thumb_h},tile={min(cols, n)}x{rows}",
                    "-frames:v", "1", "-update", "1", str(out)], check=True)
    return Path(out)


def loop_score(video) -> float:
    """SSIM between the last and the first frame, clamped to [0, 1]."""
    with tempfile.TemporaryDirectory() as td:
        first, last = Path(td) / "first.png", Path(td) / "last.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-frames:v", "1",
                        str(first)], check=True)
        # -update keeps overwriting one file, so it ends on the final frame
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-sseof", "-0.5", "-i", str(video),
                        "-update", "1", str(last)], check=True)
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(last), "-i", str(first),
                            "-lavfi", "ssim", "-f", "null", "-"], check=True,
                           capture_output=True, text=True)
    m = re.search(r"All:(-?[\d.]+|nan|inf)", r.stderr)
    if not m:
        raise RuntimeError("could not parse ssim output")
    return min(1.0, max(0.0, float(m.group(1))))


# ====================================================================== cinematic-film gates
# Edit gates (R1, R10, holds, black bars, hitches), audio gates, sound-on-picture (R4) and the written
# captions (R5), run by `eav qc` on a finished shot-based film (`film --shots`).
NEW_INFO_SIM = 0.9       # R1: a frame this similar to the span's anchor (after alignment) adds no new information
NEW_INFO_FPS = 4.0       # R1 samples this many frames a second
NEW_INFO_MAX_S = 6.0     # R1: no more than this long without new information (a Wan beat)
FLASH_JUMP = 0.25        # R10: a luminance jump over 25% of full scale is a flash edge
FLASH_MAX_PER_S = 3      # R10
HITCH_RATIO = 2.0        # a luma step more than 2x both neighbours inside a dissolve
HITCH_MIN_STEP = 0.3     # luma levels (0-255) a step must move to belong to a dissolve
HITCH_CADENCE = 0.7      # a step whose steps two frames either side are this fraction as big is a frame cadence, not a hitch
BAR_FRAC = 0.02          # a black band of at least 2% of the frame height/width from an edge
BAR_BLACK, BAR_INTERIOR = 24, 40
BAR_FLAT = 4             # a bar is flat: max - min of its pixels at most this (painted night walls vary, F11)
BAR_STEP, BAR_STEP_FRAC = 20.0, 0.6   # ... and the picture inside it is >= 20 levels brighter along >= 60% of the edge
BAR_PERSIST = 2          # ... on at least this many consecutive samples
MARGIN_RANGE = (16.0, 18.0)    # voice over music, dB in speech (cue.MARGIN_RANGE)
RESIDUAL_MARGIN_MIN = 15.0     # voice over everything that is not voice (music + ambience + foley), per scene
PEAK_SILENCE_DB = -80.0        # spec 7: the music-only bus over the dramatic peak is below this (dBFS)
ZERO_RUN_S = 0.05        # digital zero: any run of exact-zero samples longer than this
LUFS_TARGET, LUFS_TOL = -16.0, 1.0
TP_MAX_LEGACY = -1.0     # old films; a shot-based film uses film.SHOT_TP_MAX (-1.5)


def _fps(video) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=avg_frame_rate", "-of", "csv=p=0", str(video)],
                       check=True, capture_output=True, text=True).stdout.strip()
    num, _, den = r.partition("/")
    return float(num) / float(den or 1)


def _gray_frames(video, w, h, fps=None):
    """Yield (index, uint8 (h, w) frame) decoded by ffmpeg, at `fps` (or the native rate); streamed. The scaler
    rounds accurately (accurate_rnd): its fast path quantises a dark frame's luma to ~4-level steps, which turned
    the cards' smooth per-frame fade (1-2 levels a frame on the Maison canvas) into a false stepped "hitch"."""
    import numpy as np
    vf = (f"fps={fps}," if fps else "") + f"scale={w}:{h}:flags=area+accurate_rnd,format=gray"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video), "-vf", vf, "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    try:
        i = 0
        while True:
            buf = p.stdout.read(w * h)
            if len(buf) < w * h:
                break
            yield i, np.frombuffer(buf, np.uint8).reshape(h, w)
            i += 1
    finally:
        p.stdout.close()
        p.wait()


def _align_similarity(anchor, frame) -> float:
    """Zero-mean correlation of `frame` with `anchor` after a zoom/shift-compensating alignment: ORB matches
    with a RANSAC similarity transform (scale, rotation, translation), ECC affine when too few matches, the
    identity otherwise. A glide's zoom and pan are undone, so only content that really changed lowers it."""
    import cv2
    import numpy as np
    h, w = anchor.shape
    warp = np.eye(2, 3, dtype=np.float32)
    orb = cv2.ORB_create(400)
    ka, da = orb.detectAndCompute(anchor, None)
    kf, df = orb.detectAndCompute(frame, None)
    found = False
    if da is not None and df is not None and len(ka) >= 8 and len(kf) >= 8:
        m = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(da, df)
        if len(m) >= 8:
            src = np.float32([ka[x.queryIdx].pt for x in m])
            dst = np.float32([kf[x.trainIdx].pt for x in m])
            M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=2.0)
            if M is not None and inl is not None and int(inl.sum()) >= 8 and 0.5 < np.hypot(M[0, 0], M[0, 1]) < 2.0:
                warp, found = M.astype(np.float32), True
    if not found:
        try:
            ecc = np.eye(2, 3, dtype=np.float32)
            crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-4)
            _, ecc = cv2.findTransformECC(frame.astype(np.float32), anchor.astype(np.float32), ecc,
                                          cv2.MOTION_AFFINE, crit, None, 5)
            warp = cv2.invertAffineTransform(ecc)
        except cv2.error:
            pass
    a = cv2.warpAffine(anchor, warp, (w, h), flags=cv2.INTER_LINEAR, borderValue=0)
    mask = cv2.warpAffine(np.full((h, w), 255, np.uint8), warp, (w, h), flags=cv2.INTER_NEAREST) > 0
    mask = cv2.erode(mask.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    if mask.sum() < 0.25 * h * w:
        return 0.0
    a = cv2.GaussianBlur(a, (5, 5), 0).astype(np.float32)[mask]
    b = cv2.GaussianBlur(frame, (5, 5), 0).astype(np.float32)[mask]
    a, b = a - a.mean(), b - b.mean()
    den = float(np.sqrt((a * a).sum() * (b * b).sum()))
    if den < 1e-6:                       # two flat frames: the same unless their level moved
        return 1.0 if abs(float(np.mean(anchor)) - float(np.mean(frame))) < 8 else 0.0
    return float((a * b).sum() / den)


def new_info_gaps(video: Path, threshold: float, fps: float = NEW_INFO_FPS, max_s: float = NEW_INFO_MAX_S) -> list:
    """R1: spans (start, end seconds) longer than `max_s` whose content stays similar (zero-mean correlation of
    the zoom/pan-aligned frame with the span's first frame, above `threshold`): a glide over one still with no
    Wan beat adds no new information however it zooms. Sampled at `fps` frames a second (160x90 grey)."""
    gaps, anchor, t0, last = [], None, 0.0, 0.0
    for i, frame in _gray_frames(video, 160, 90, fps):
        t = i / fps
        if anchor is None or _align_similarity(anchor, frame) < threshold:
            if anchor is not None and last + 1 / fps - t0 > max_s:
                gaps.append((round(t0, 3), round(last + 1 / fps, 3)))
            anchor, t0 = frame, t
        last = t
    if anchor is not None and last + 1 / fps - t0 > max_s:
        gaps.append((round(t0, 3), round(last + 1 / fps, 3)))
    return gaps


def hold_hashes(shot_plan_dir: Path, stills_dir: Path = None, scenes: list = None) -> list:
    """Scenes whose shots reuse one still file (same sha256) with no Wan shot between the two: a hold, not a new
    picture. Reads the approved plans `<scene>.json` in `shot_plan_dir` (not `*.input.json`/`*.av.md`) and the
    stills `<scene>-<n>.<ext>` of `stills_dir` (default: the sibling `stills` folder). A shot without a still
    file (a Wan shot) is skipped. `scenes` limits the check to those scene ids."""
    import hashlib
    from . import film
    shot_plan_dir = Path(shot_plan_dir)
    stills = Path(stills_dir) if stills_dir else shot_plan_dir.parent / "stills"
    held = []
    for plan in sorted(shot_plan_dir.glob("*.json")):
        if plan.name.endswith(".input.json"):
            continue
        sp = json.loads(plan.read_text(encoding="utf-8"))
        if scenes is not None and (sp.get("scene_id") or plan.stem) not in scenes:
            continue
        sid, seen = sp.get("scene_id") or plan.stem, {}
        for shot in sorted(sp.get("shots") or [], key=lambda s: s["n"]):
            if shot.get("motion") in ("wan", "hosted", "sketch"):   # shotplan.CLIP_MOTIONS
                seen.clear()                   # a Wan, hosted or sketch clip beat: new information, reuse before it no longer counts
                continue
            f = next((p for p in sorted(stills.glob(f"{sid}-{shot['n']}.*"))
                      if p.suffix.lower() in film.STILL_EXTS), None)
            if f is None:
                continue
            h = hashlib.sha256(f.read_bytes()).hexdigest()
            if h in seen:
                held.append(sid)
                break
            seen[h] = shot["n"]
    return held


def _bar(rows, k) -> bool:
    """`rows` is the frame turned so the edge under test is row 0. A real bar: at least `k` rows (BAR_FRAC) from the
    edge are black and flat together (every pixel at most BAR_BLACK, max - min at most BAR_FLAT), and the picture
    steps up at the band's inner boundary: the k rows just inside it are at least BAR_STEP brighter, column by
    column, along at least BAR_STEP_FRAC of the edge. A dark painted wall (luma 12-16, F11) is textured, or
    continues into the picture with no step."""
    import numpy as np
    lo = hi = None
    depth = 0
    limit = rows.shape[0] // 4
    while depth < limit:
        r = rows[depth]
        nlo, nhi = (int(r.min()), int(r.max())) if lo is None else (min(lo, int(r.min())), max(hi, int(r.max())))
        if nhi > BAR_BLACK or nhi - nlo > BAR_FLAT:
            break
        lo, hi, depth = nlo, nhi, depth + 1
    if depth < k:
        return False
    band = rows[:depth].astype(np.float32).mean(axis=0)
    inner = rows[depth:depth + k].astype(np.float32).mean(axis=0)
    return float(np.mean(inner - band >= BAR_STEP)) >= BAR_STEP_FRAC


def black_bars(video: Path, fps: float = 2.0) -> list:
    """Seconds (sampled at `fps`) of frames with a black band: an outer BAR_FRAC of the height or width that is
    black and flat with a step up into the picture at its inner edge (`_bar`), while the picture inside is visible
    (mean luma above 40, so a fade is no bar), on at least BAR_PERSIST consecutive samples (a bar holds)."""
    hits = []
    for i, f in _gray_frames(video, 320, 180, fps):
        kh, kw = max(2, math.ceil(BAR_FRAC * f.shape[0])), max(2, math.ceil(BAR_FRAC * f.shape[1]))
        edges = ((f, kh), (f[::-1], kh), (f.T, kw), (f.T[::-1], kw))
        if any(_bar(rows, k) for rows, k in edges) and float(f[kh:-kh, kw:-kw].mean()) > BAR_INTERIOR:
            hits.append(i)
    out, run = [], []
    for i in hits + [None]:
        if run and (i is None or i != run[-1] + 1):
            if len(run) >= BAR_PERSIST:
                out += [round(k / fps, 3) for k in run]
            run = []
        if i is not None:
            run.append(i)
    return out


def _luma_series(video):
    """(mean luma 0-255 per frame as a float array, fps) at the native rate, from 64x36 grey frames."""
    import numpy as np
    return np.array([float(f.mean()) for _, f in _gray_frames(video, 64, 36)]), _fps(video)


def frame_hitches(video: Path) -> list:
    """Seconds of a single-frame luma step more than 2x both neighbouring steps, inside a dissolve (a run of
    steps all moving the same way, each at least 0.3 luma levels): the picture jumps once within a smooth fade."""
    import numpy as np
    luma, fps = _luma_series(video)
    return hitches_in_luma(luma, fps)


def hitches_in_luma(luma, fps: float) -> list:
    """The hitch test of frame_hitches on an already measured per-frame mean-luma series (so film.clip_hitches can run
    it on a clip as the film will show it)."""
    import numpy as np
    d = np.diff(luma)
    out = []
    for i in range(1, len(d) - 1):
        a, b, c = d[i - 1], d[i], d[i + 1]
        if min(abs(a), abs(b), abs(c)) >= HITCH_MIN_STEP and np.sign(a) == np.sign(b) == np.sign(c) \
                and abs(b) > HITCH_RATIO * max(abs(a), abs(c)):
            # A generated clip's 16 -> 24 fps conversion alternates big and small steps (0.9, 0.45, 0.9, 0.45 ...):
            # the step two frames before and after is as big, so this is a cadence the eye does not see as a jump.
            # A real hitch is alone: its steps two frames either side are small.
            if 2 <= i < len(d) - 2 and abs(d[i - 2]) >= HITCH_CADENCE * abs(b) and abs(d[i + 2]) >= HITCH_CADENCE * abs(b) \
                    and np.sign(d[i - 2]) == np.sign(b) == np.sign(d[i + 2]):
                continue
            out.append(round((i + 1) / fps, 3))
    return out


def flashes(video: Path, cuts: list = None) -> dict:
    """R10. A flash edge is a mean-luma jump over 25% of full scale between two frames; a flash is a rise and a
    fall, so the rate in any 1 s window is max(rises, falls). Returns {"max_per_s", "at" (window start of the
    worst), "jumps": [times], "unplanned": [times of jumps further than one frame from a planned cut] or None
    when no `cuts` are given (no plan to judge against)}."""
    import numpy as np
    luma, fps = _luma_series(video)
    d = np.diff(luma) / 255.0
    idx = np.nonzero(np.abs(d) > FLASH_JUMP)[0]
    times = [round((i + 1) / fps, 3) for i in idx]
    worst, at = 0, 0.0
    for j, t in enumerate(times):
        win = [k for k, u in zip(idx, times) if t <= u < t + 1.0]
        n = max(sum(d[k] > 0 for k in win), sum(d[k] < 0 for k in win))
        if n > worst:
            worst, at = n, t
    unplanned = None
    if cuts is not None:
        tol = 1 / fps + 1e-6
        unplanned = [t for t in times if not any(abs(t - c) <= tol for c in cuts)]
    return {"max_per_s": int(worst), "at": at, "jumps": times, "unplanned": unplanned}


def planned_cuts(plans: list) -> list:
    """Seconds, on the finished film, of every planned hard edit: the end of the title card, each shot boundary
    of the scenes (in order, frame-aligned like film.edit_lengths) and the start of the credits and of the END
    card. `plans` are the approved shot plans in film order."""
    from . import film
    fps = film.SHOT_FPS
    lead, cum, cuts = film.TITLE_S, 0.0, [film.TITLE_S]
    for sp in plans:
        for s in sorted(sp["shots"], key=lambda s: s["start"]):
            cuts.append(round(lead + film._frames(cum + s["end"], fps) / fps, 6))
        cum += sp["seconds"]
    cuts.append(round(lead + film._frames(cum, fps) / fps + film.CREDITS_S, 6))
    return cuts


def digital_zero_runs(audio: Path, exempt_tail_s: float = 0.0) -> list:
    """(start, end) seconds of every run of exact-zero samples (all channels) longer than 50 ms in the decoded
    `audio` (any file ffmpeg reads, so the delivered film itself). Runs that start within the last
    `exempt_tail_s` seconds (the film's final fade) are not reported."""
    import numpy as np
    from . import cue
    m = cue.read(audio, ch=2)
    zero = np.all(m == 0.0, axis=1)
    edges = np.flatnonzero(np.diff(np.concatenate(([0], zero.astype(np.int8), [0]))))
    total = len(m) / cue.SR
    return [(round(a / cue.SR, 3), round(b / cue.SR, 3)) for a, b in zip(edges[::2], edges[1::2])
            if (b - a) / cue.SR > ZERO_RUN_S and a / cue.SR < total - exempt_tail_s]


def voice_lag(mix_mono, voice, sr, reach_s: float = 0.05) -> int:
    """How many samples later the voice sits in `mix_mono` (-reach_s..+reach_s, FFT cross-correlation on a 3:1
    decimation), 0 when nothing correlates (normalised peak under 0.3). A constant few-ms delay left the voice itself
    in the residual of `residual_margin`: 25 of 28 scenes of a Bengali pilot read -10 to -19 dB against +16 to +17 once aligned
    (8 Dec 2026)."""
    import numpy as np
    n = min(len(mix_mono), len(voice))
    k = 3
    a = np.asarray(voice[:n - n % k], np.float64).reshape(-1, k).mean(axis=1)
    b = np.asarray(mix_mono[:n - n % k], np.float64).reshape(-1, k).mean(axis=1)
    na, nb = float(np.sqrt((a * a).sum())), float(np.sqrt((b * b).sum()))
    if na < 1e-9 or nb < 1e-9:
        return 0
    reach = int(reach_s * sr / k)
    size = 1 << (2 * len(a) - 1).bit_length()
    c = np.fft.irfft(np.fft.rfft(b, size) * np.conj(np.fft.rfft(a, size)), size)
    c = np.concatenate([c[-reach:], c[:reach + 1]])
    j = int(np.argmax(c))
    if c[j] / (na * nb) < 0.3:
        return 0
    lag = (j - reach) * k
    # the 3:1 decimation is only good to +-1 sample at the full rate, which already costs ~13 dB of residual on the
    # voice's own 6 kHz band: settle the last samples on the full-rate signals
    x, y = np.asarray(voice[:n], np.float64), np.asarray(mix_mono[:n], np.float64)
    best, best_v = lag, -1e300
    for cand in range(lag - k, lag + k + 1):
        u, w = (x[:n - cand], y[cand:]) if cand >= 0 else (x[-cand:], y[:n + cand])
        m = min(len(u), len(w))
        v = float(np.dot(u[:m], w[:m]))
        if v > best_v:
            best, best_v = cand, v
    return best


def residual_margin(mix: Path, voice: Path):
    """Voice over everything else in `mix`, dB, or None when the voice never speaks: the voice is fitted into the
    stereo mix with one least-squares gain and the margin is rms(fitted voice) / rms(residual) over the speech
    frames (10 ms frames above 30 dB under the 95th-percentile level, cue._active). The residual is the music plus
    ambience and foley (the music alone is not available), so it reads below the cue's music-only margin. `mix` and
    `voice` must start together and are judged for one scene (one master gain)."""
    import numpy as np
    from . import cue
    m = cue.read(mix, ch=2)
    v = cue.read(voice, ch=1)[:, 0]
    lag = voice_lag(m.mean(axis=1), v, cue.SR)   # the mix chain delays the voice by a few ms (limiter look-ahead)
    if lag > 0:
        m = m[lag:]
    elif lag < 0:
        v = v[-lag:]
    n = min(len(m), len(v))
    m, v = m[:n], v[:n]
    hop = cue.SR // 100
    _, act = cue._active(v, hop)
    sp = np.repeat(act, hop)
    sp = np.pad(sp, (0, n - len(sp)))[:n]
    if not sp.any():
        return None
    vs, ms = v[sp], m[sp]
    g = float((ms * vs[:, None]).sum() / (2 * (vs * vs).sum() + 1e-18))
    resid = ms - g * vs[:, None]
    return round(float(20 * np.log10(abs(g) * np.sqrt(np.mean(vs ** 2)) / (np.sqrt(np.mean(resid ** 2)) + 1e-12))), 1)


def audio_gates(mix: Path, voice: Path, shots: bool = False, margin_range: tuple = MARGIN_RANGE) -> dict:
    """Audio gates on one mix (a scene or a short film). `shots` selects the cinematic film's limits (true peak at
    most film.SHOT_TP_MAX = -1.5 dBTP; -1.0 for an older film); loudness is -16 +-1 LUFS either way. The margin is
    `residual_margin` (voice over music+ambience+foley) within `margin_range` (16-18 dB, cue.MARGIN_DB = 17; the film
    gate judges it per scene with RESIDUAL_MARGIN_MIN and the cue's own music-only record). Digital zero: a run of
    exact-zero samples longer than 50 ms anywhere in `mix` fails."""
    from . import film, mix as mixmod
    margin = residual_margin(mix, voice)
    runs = digital_zero_runs(mix)
    meas = mixmod.measure(mix)
    tp_max = film.SHOT_TP_MAX if shots else TP_MAX_LEGACY
    return {"margin_db": margin, "margin_ok": margin is not None and margin_range[0] <= margin <= margin_range[1],
            "digital_zero": runs, "digital_zero_ok": not runs, "lufs": meas["lufs"], "true_peak": meas["true_peak"],
            "true_peak_max": tp_max, "true_peak_ok": meas["true_peak"] <= tp_max,
            "loudness_ok": abs(meas["lufs"] - LUFS_TARGET) <= LUFS_TOL}


def sound_on_picture(shot_plan: dict, fx: list) -> list:
    """R4: every sfx a shot's plan lists under sound.sfx needs a placed ambience/foley entry over that shot.
    `fx` is the cue's entries [{path, at, dur?, ...}] (scene seconds); an entry matches a name when its `sfx`/`name`
    field equals it or the name is a whole word of its file stem (split at - _ . and spaces), and it overlaps the shot when it plays at any point of
    [start, end) (`dur` from the entry, else the file's length when it exists, else an instant at `at`).
    Returns ["shot N: name", ...] for what is missing."""
    spans = []
    for e in fx:
        dur = e.get("dur")
        if dur is None and Path(e["path"]).is_file():
            dur = _duration(e["path"]) - float(e.get("start", 0.0))
        spans.append((e, float(e["at"]), float(e["at"]) + float(dur or 0.0)))
    missing = []
    for shot in sorted(shot_plan.get("shots") or [], key=lambda s: s["n"]):
        for name in (shot.get("sound") or {}).get("sfx") or []:
            def hit(e, a, b):
                named = name in (e.get("sfx"), e.get("name")) or name.lower() in re.split(r"[-_. ]+", Path(e["path"]).stem.lower())
                return named and a < shot["end"] and (b > shot["start"] or shot["start"] <= a)
            if not any(hit(*s) for s in spans):
                missing.append(f"shot {shot['n']}: {name}")
    return missing


_CUE_TIME = re.compile(r"(\d+):(\d\d):(\d\d)[.,](\d{3})\s*-->\s*(\d+):(\d\d):(\d\d)[.,](\d{3})")


def check_captions(text: str, lang: str) -> list:
    """R5: re-check written captions (WebVTT or SRT) against film.captions' limits (film.CAP_*): at most 2 lines
    of 42 visible characters, 1-7 s per cue, at most languages.caption_cps(lang) characters/s, cues in order.
    Returns the problems found, empty when none."""
    from . import film
    cps = languages.caption_cps(lang)
    problems, prev_end = [], 0.0
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()):
        lines = block.split("\n")
        k = next((i for i, ln in enumerate(lines) if _CUE_TIME.search(ln)), None)
        if k is None:
            continue
        g = [int(x) for x in _CUE_TIME.search(lines[k]).groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        body = [ln for ln in lines[k + 1:] if ln.strip()]
        where = f"cue at {start:.3f} s"
        dur = end - start
        if not film.CAP_MIN_S - 1e-9 <= dur <= film.CAP_MAX_S + 1e-9:
            problems.append(f"{where}: duration {dur:.2f} s is outside {film.CAP_MIN_S:g}-{film.CAP_MAX_S:g} s")
        if len(body) > film.CAP_LINES:
            problems.append(f"{where}: {len(body)} lines, at most {film.CAP_LINES}")
        for ln in body:
            if film._visible_len(ln) > film.CAP_LINE_CHARS:
                problems.append(f"{where}: a line of {film._visible_len(ln)} characters, at most {film.CAP_LINE_CHARS}")
        chars = sum(film._visible_len(ln) for ln in body)
        if dur > 0 and chars / dur > cps + 1e-6:
            problems.append(f"{where}: {chars / dur:.1f} characters/s, at most {cps:g}")
        if start < prev_end - 1e-9:
            problems.append(f"{where}: starts before the previous cue ends")
        prev_end = end
    return problems


def film_gates(video: Path, film_dir: Path, scene_ids: list, lang: str, vtt: Path = None) -> tuple:
    """Run every cinematic-film gate on the finished `video` of the shot-based film in `film_dir`
    (film/film-NN: shots/<scene>.json plans, stills/, voice/<scene>.wav, audio/<scene>.mix.wav with
    audio/<scene>.mix.json as cue writes it, and <film-NN>.vtt, or `vtt` for one scene's cut). Returns (checks {name: bool}, detail {name: ...},
    not_run {gate: reason}): a gate whose inputs are missing is in not_run (the caller fails the QC), never passed.
    margin (per scene): the cue's recorded music-only voice_over_music_db within 16-18 dB and the residual margin of
    the scene mix (voice over music+ambience+foley) at least 15 dB. peak_silence: the cue's recorded
    music_bus_peak_rms_db below -80 dBFS. digital_zero: on the delivered film's own audio, only the last 1.6 s (the
    fade tail) exempt; film assembly lays room tone under every silent stretch."""
    from . import film
    film_dir = Path(film_dir)
    checks, detail, not_run = {}, {}, {}
    plans = {}
    for s in scene_ids:
        f = film_dir / "shots" / f"{s}.json"
        if f.is_file():
            plans[s] = json.loads(f.read_text(encoding="utf-8"))
    if len(plans) != len(scene_ids):
        gone = [s for s in scene_ids if s not in plans]
        reason = f"no shot plan for scene(s) {', '.join(gone)}"
        for g in ("new_info", "holds", "black_bars", "hitches", "flashes", "sound_on_picture"):
            not_run[g] = reason
    else:
        gaps = new_info_gaps(video, NEW_INFO_SIM)
        held = hold_hashes(film_dir / "shots", scenes=scene_ids)
        bars, hitches = black_bars(video), frame_hitches(video)
        fl = flashes(video, planned_cuts([plans[s] for s in scene_ids]))
        detail.update(new_info_gaps=gaps, holds=held, black_bars=bars, hitches=hitches, flashes=fl)
        checks.update(new_info=not gaps, holds=not held, black_bars=not bars, hitches=not hitches,
                      flashes=fl["max_per_s"] <= FLASH_MAX_PER_S and not fl["unplanned"])
    infos = {s: json.loads((film_dir / "audio" / f"{s}.mix.json").read_text(encoding="utf-8"))
             for s in scene_ids if (film_dir / "audio" / f"{s}.mix.json").is_file()}
    if plans and len(plans) == len(scene_ids):      # R4: misses of the scenes that have fx are kept either way
        missing, no_fx = [], []
        for sid in scene_ids:
            fx_doc = infos.get(sid, {}).get("fx")
            if fx_doc is None:
                if any((s.get("sound") or {}).get("sfx") for s in plans[sid]["shots"]):
                    no_fx.append(sid)
                continue
            fx = [e for k in ("ambience", "foley") for e in fx_doc.get(k, [])]
            missing += [f"{sid} {m}" for m in sound_on_picture(plans[sid], fx)]
        detail["sound_on_picture"] = missing
        if missing or not no_fx:
            checks["sound_on_picture"] = not missing
        if no_fx:
            not_run["sound_on_picture"] = f"no cue fx recorded for scene(s) {', '.join(no_fx)} (rerun cue)"
    vtt = Path(vtt) if vtt else film_dir / f"{film_dir.name}.vtt"   # a scene's own cut has its own captions
    if vtt.is_file():
        problems = check_captions(vtt.read_text(encoding="utf-8"), lang)
        checks["captions"], detail["captions"] = not problems, problems
    else:
        not_run["captions"] = f"{vtt.name} is not on disk"
    per, absent = {}, []
    for sid in scene_ids:
        mx = film_dir / "audio" / f"{sid}.mix.wav"
        vo = Path(infos[sid]["voice"]) if infos.get(sid, {}).get("voice") else film_dir / "voice" / f"{sid}.wav"
        rec_db = infos.get(sid, {}).get("voice_over_music_db")
        if not (mx.is_file() and vo.is_file() and rec_db is not None):
            absent.append(sid)
            continue
        res = residual_margin(mx, vo)
        per[sid] = {"music_db": rec_db, "residual_db": res,
                    "music_ok": MARGIN_RANGE[0] <= rec_db <= MARGIN_RANGE[1],
                    "residual_ok": res is not None and res >= RESIDUAL_MARGIN_MIN}
    if absent:
        not_run["margin"] = f"scene mix, voice or cue record missing for scene(s) {', '.join(absent)}"
    else:
        detail["margin"] = per
        checks["margin"] = all(v["music_ok"] and v["residual_ok"] for v in per.values())
    peaks = {s: infos[s].get("music_bus_peak_rms_db") for s in scene_ids if s in infos}
    if len(peaks) == len(scene_ids) and all(v is not None for v in peaks.values()):
        detail["peak_silence"] = peaks
        checks["peak_silence"] = all(v < PEAK_SILENCE_DB for v in peaks.values())
    else:
        not_run["peak_silence"] = "the cue did not record music_bus_peak_rms_db for every scene (rerun cue)"
    runs = digital_zero_runs(video, film.FADE_OUT_S)
    detail["digital_zero"] = runs
    checks["digital_zero"] = not runs
    return checks, detail, not_run


# Overlong takes: Parler sometimes repeats a phrase, babbles, or stalls in long silences inside a
# line. truncation_suspects (too fast) cannot see it, and the file's padding hides it from a
# whole-file rate, so this measures speech only (eav.narration_join.tidy, the cut the mix makes).
OVERLONG_RATIO = 0.55   # speech chars/s below this multiple of the voice's median
OVERLONG_GAP_MS = 1600  # or a quiet run this long inside a line (a pause no table asked for)
MIN_OVERLONG_CHARS = 25


def overlong_rows(units, wav_dir, voices=None) -> list:
    """[{"unit_key", "voice", "chars", "speech_s", "longest_inner_ms", "segmented"}] per unit, from
    the take as the mix plays it (padding cut, inner quiet runs measured before shortening)."""
    from .film import RATE, _decode_mono, unit_wav
    from .narration_join import tidy
    rows = []
    for u in units:
        k = u["unit_key"]
        p = unit_wav(wav_dir, k)
        take, rep = tidy(_decode_mono(p, int(round(_duration(p) * RATE))), RATE)
        info = (voices or {}).get(k) or {}
        cut = sum(q - kept for _, q, kept in rep["inner"])
        rows.append({"unit_key": k, "voice": info.get("voice"), "chars": len(u["text"]),
                     "speech_s": round(len(take) / RATE - 0.12, 3),
                     "longest_inner_ms": max([q for _, q, _ in rep["inner"]], default=0),
                     "segmented": bool(info.get("segments")), "inner_cut_ms": cut})
    return rows


def overlong_suspects(rows) -> list:
    """rows from overlong_rows; the suspect_overlong ones with reasons. A segmented unit's inner
    quiet run may be its segment gap, so only an unsegmented line is judged by its gaps."""
    by_voice = {}
    for r in rows:
        if r["speech_s"] > 0 and r["chars"] >= MIN_RATIO_CHARS:
            by_voice.setdefault(r.get("voice"), []).append(r["chars"] / r["speech_s"])
    every = [x for xs in by_voice.values() for x in xs]
    overall = statistics.median(every) if every else 0.0
    medians = {v: statistics.median(x) if len(x) >= MIN_VOICE_ROWS else overall for v, x in by_voice.items()}
    out = []
    for r in rows:
        if r["chars"] < MIN_OVERLONG_CHARS or r["speech_s"] <= 0:
            continue
        median = medians.get(r.get("voice"), overall)
        cps = r["chars"] / r["speech_s"]
        reasons = []
        if median and cps < OVERLONG_RATIO * median:
            reasons.append(f"{cps:.1f} chars/s of speech < {OVERLONG_RATIO} x median {median:.1f}")
        if not r["segmented"] and r["longest_inner_ms"] >= OVERLONG_GAP_MS:
            reasons.append(f"{r['longest_inner_ms']} ms silence inside the line")
        if reasons:
            out.append({"unit_key": r["unit_key"], "voice": r.get("voice"), "chars": r["chars"],
                        "speech_s": r["speech_s"], "chars_per_s": round(cps, 2), "reasons": reasons})
    return out
