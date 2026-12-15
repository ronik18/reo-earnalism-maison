"""Film quality score of an assembled film (eav film score): 0-100, gate FILM_QUALITY_MIN.

Scores what `film` wrote (film-NN.mp4, timing.json, film-NN.srt, mix.wav, narration.wav) against
the plan's scenes and the stills the film used, so a film is improved before the owner sees it:

  sync         scene cuts inside a narration pause; subtitle cues on the measured unit spans
  mix          speech over music, level jumps, true peak, integrated loudness (the delivered film)
  picture      black frames, frozen video, soft, upscaled or over-cropped stills
  pacing       a still on screen too long or too short; a scene with no still change too long
  consistency  adjacent stills of a scene far apart in colour (possible look/character drift)
  delivery     codec, pixel format, fps, size, audio rate, duration, moov before mdat

Each category has a weight (WEIGHTS, 100 in all) split evenly over its checks (CHECKS). A check
loses its points linearly with the share (or size) of its failures, from none to its zero point.
A check that cannot be measured (an input is missing) earns nothing and is listed in `unmeasured`
with a `listen` finding: an unmeasured check is never full points. Every finding names its fix:
`regenerate_still:<key>`, `retime`, `remix`, `rerender` or `listen` (the owner looks or listens).
The score sees no meaning: it cannot tell a still that contradicts the text, a wrong face or a bad
word, so the owner's review stays the final approval.
"""
import json
import math
import os
import re
import statistics
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import film as _film
from . import shotplan as _shotplan
from .mix import measure

SCHEMA = "eav.film_quality/1"
# The go-live gate (owner, 28 Nov 2026): a film scores at least this before the owner reviews it.
FILM_QUALITY_MIN = 80.0
# Category weights (sum 100): picture defects are the most visible, consistency is advisory.
WEIGHTS = {"sync": 20, "mix": 20, "picture": 25, "pacing": 15, "consistency": 10, "delivery": 10}
# The checks of each category; a category's weight is split evenly over them.
CHECKS = {"sync": ("cuts", "cues"),
          "mix": ("intelligibility", "jumps", "true_peak", "loudness"),
          "picture": ("black", "freeze", "sharpness", "resolution", "crop"),
          "pacing": ("still_span", "scene_change"),
          "consistency": ("drift",),
          "delivery": ("format", "duration", "faststart")}
# Integrated loudness target per delivery: the toolkit masters every film at -16 LUFS (cli FILM_LUFS,
# the film for Maison review and YouTube alike); reels are -14 (REEL_LUFS) and are not scored here.
DELIVERY_LUFS = {"youtube": -16.0, "site": -16.0}

SR = 16000              # audio is analysed at 16 kHz mono (speech band)
FRAME = 160             # in 10 ms frames
SILENCE_DB = -45.0      # a narration frame quieter than this is a pause (room tone is -62 dBFS)
PAUSE_MIN_S = 0.12      # a pause a cut may sit in lasts at least this long
CUT_WINDOW_S = 0.08     # and touches the cut within this margin
CUE_TOL_S = 0.10        # a subtitle cue's start and end within this of its timing.json unit
SYNC_ZERO_SHARE = 0.10  # sync checks lose all their points at 10% of cuts (or cues) off
VOICED_DB = -40.0       # a narration frame louder than this is speech (eav.quality.SPEECH_DB)
SPEECH_OVER_MUSIC_DB = 10.0  # speech at least this far above the music in its voiced frames
INTEL_WINDOW_S = 1.0    # measured per window of this length
INTEL_MIN_VOICED_S = 0.2  # holding at least this much speech
INTEL_ZERO_SHARE = 0.10   # intelligibility loses all its points at 10% of speech windows masked
JUMP_WINDOW_S = 3.0     # mix level compared between adjacent windows of this length
JUMP_MIN_FRAMES = 50    # a window's speech (or pause) level counts when it has at least this many 10 ms frames
JUMP_DB = 8.0           # a level change larger than this between them, away from a scene cut
JUMP_ZERO_SHARE = 0.05  # jumps lose all their points at 5% of window pairs
TP_MAX = -1.0           # true peak ceiling of the delivered film (cli TP_MAX)
TP_ZERO_DB = 0.0        # true peak loses all its points at 0 dBTP (linear from TP_MAX)
LUFS_TOL = 1.0          # integrated loudness within this of the delivery target (cli LUFS_TOL)
LUFS_ZERO_DEV = 3.0     # loudness loses all its points this far off the target
ANALYSIS_WIDTH = 480    # frames are downscaled to this width for black/freeze detection

JOIN_STEP_DB = 6.0      # the bed (score + ambience) changing more than this across a scene join is audible
JOIN_WINDOW_S = 0.4


def join_steps(power, join_times_s) -> list:
    """[(time_s, dB step)] where the film's level 0.4 s after a scene join differs from 0.4 s before it by more than
    JOIN_STEP_DB. `power` is 10 ms frame power from the film's start; a warning only: not scored."""
    import numpy as np
    w, out = int(JOIN_WINDOW_S * 100), []
    for t in join_times_s:
        i = int(round(t * 100))
        if i - w < 0 or i + w > len(power):
            continue
        before, after = float(np.mean(power[i - w:i])), float(np.mean(power[i:i + w]))
        step = float(10 * np.log10(max(after, 1e-12) / max(before, 1e-12)))
        if abs(step) > JOIN_STEP_DB:
            out.append((round(t, 2), round(step, 1)))
    return out


def level_steps(power, voiced=None) -> list:
    """[(k, dB step or None)] for each pair of adjacent JUMP_WINDOW_S windows k and k+1 of the 10 ms frame `power`.
    With a `voiced` mask (narration speech frames on the same timeline) only the SPEECH frames are compared, and only
    when both windows hold at least JUMP_MIN_FRAMES of them. Two readings of the whole window failed on a Bengali pilot
    film-01 (8 Dec 2026): speech next to a pause moved a window 8-12 dB (7 false jumps), and the pause frames alone
    swing 10-18 dB by design (the score swells when the duck releases; foley and ambience come and go) while the speech
    frames stay within 1-2 dB of -14 dB. A step in the bed under a pause is the pumping advice's business, not this
    gate's. Without a mask the whole-window level is compared. None where nothing was comparable."""
    import numpy as np
    win = int(JUMP_WINDOW_S * 100)
    mask = None
    if voiced is not None:
        mask = np.zeros(len(power), bool)
        mask[:min(len(power), len(voiced))] = np.asarray(voiced)[:len(power)]

    def level(a):
        seg = power[a:a + win]
        if mask is None:
            return float(_db(seg.mean()))
        m = mask[a:a + win]
        return float(_db(seg[m].mean())) if m.sum() >= JUMP_MIN_FRAMES else None

    wins = [level(a) for a in range(0, len(power) - win + 1, win)]
    return [(k, (wins[k + 1] - wins[k]) if wins[k] is not None and wins[k + 1] is not None else None)
            for k in range(len(wins) - 1)]


ALIGN_MAX_S = 0.05      # the mix chain may delay the voice against narration.wav by up to this (limiter look-ahead, filters)
ALIGN_CHUNK_S = 20.0    # the lag is read from chunks of this length at 25, 50 and 75% of the film
ALIGN_MIN_CORR = 0.5    # a chunk whose best normalised correlation is lower says nothing about the lag


def mix_lag(narr, mix) -> tuple:
    """(lag in samples, normalised correlation) of `mix` against `narr`: how many samples later the narration
    sits in the mix, the median over three chunks (FFT cross-correlation, +-ALIGN_MAX_S). The residual method fits
    the narration inside the mix with ONE gain, so a constant delay of a few ms (the mix chain's latency) leaves the
    voice itself in the residual and reads as music (a Bengali pilot's film-01, 8 Dec 2026: 5.0 ms read as speech -16.6 dB over
    music, 0.0 of 5 points; aligned it is +15.9 dB). Returns (0, 0.0) when no chunk correlates."""
    import numpy as np
    n = min(len(narr), len(mix))
    size, reach = min(int(ALIGN_CHUNK_S * SR), n), int(ALIGN_MAX_S * SR)
    lags, corrs = [], []
    for frac in (0.25, 0.5, 0.75):
        a0 = int(n * frac) - size // 2
        if a0 < 0 or a0 + size > n or size < 2 * reach:
            continue
        a, b = narr[a0:a0 + size].astype(np.float64), mix[a0:a0 + size].astype(np.float64)
        na, nb = float(np.sqrt((a * a).sum())), float(np.sqrt((b * b).sum()))
        if na < 1e-9 or nb < 1e-9:
            continue
        m = 1 << (2 * size - 1).bit_length()
        c = np.fft.irfft(np.fft.rfft(b, m) * np.conj(np.fft.rfft(a, m)), m)
        c = np.concatenate([c[-reach:], c[:reach + 1]])   # lags -reach .. +reach
        k = int(np.argmax(c))
        if c[k] / (na * nb) >= ALIGN_MIN_CORR:
            lags.append(k - reach)
            corrs.append(float(c[k] / (na * nb)))
    if not lags:
        return 0, 0.0
    return int(np.median(lags)), float(np.median(corrs))


PUMP_RISE_DB = 3.0      # the music rising this much in a gap under PUMP_GAP_S, then falling again, is a pump
PUMP_GAP_S = 1.6      # the duck bridges every pause up to this (cue.DUCK_BRIDGE_S)


def pumping_events(music_p, narr_p) -> list:
    """Times (s) where the music bus swells in a short pause between words and drops again when speech resumes: the
    breathing a smooth mix does not have. Inputs are 10 ms frame powers. A warning only: not scored."""
    import numpy as np
    n = min(len(music_p), len(narr_p))
    voiced = _db(narr_p[:n]) > VOICED_DB
    lvl = _db(np.convolve(music_p[:n], np.ones(10) / 10, mode="same"))   # 100 ms smoothing
    events, i, gap_max = [], 0, int(PUMP_GAP_S * 100)
    while i < n:
        if voiced[i]:
            i += 1
            continue
        j = i
        while j < n and not voiced[j]:
            j += 1
        if 0 < i and j < n and (j - i) <= gap_max:   # a short gap with speech on both sides
            before = float(np.median(lvl[max(0, i - 30):i]))
            after = float(np.median(lvl[j:j + 30]))
            peak = float(lvl[i:j].max())
            # a swell that falls back when speech resumes; a score that merely enters in a pause, or returns after
            # the peak silence (the level before is the floor), is not a pump
            if before > -100.0 and peak - before >= PUMP_RISE_DB and peak - after >= PUMP_RISE_DB / 2:
                events.append(round(i / 100, 2))
        i = j
    return events

BLACK_MIN_S = 0.25      # black frames lasting this long (ffmpeg blackdetect d)
BLACK_PIX_TH = 0.10     # blackdetect pixel threshold (ffmpeg default)
FREEZE_NOISE = 0.001    # freezedetect noise (n): zoompan stills always move, so a freeze is a defect
FREEZE_MIN_S = 2.5      # frozen this long (freezedetect d)
FRAME_ZERO_EVENTS = 3   # black (or freeze) loses all its points at this many events
MERGE_GAP_S = 0.2       # events this close across analysis chunks are one event
SOFT_RATIO = 0.35       # a still whose Laplacian variance is below this x the film's median is soft
DARK_LUMA = 0.18        # a still darker than this (mean luminance 0-1) is a night shot: smooth, not soft;
                        # it is left out of the soft check (and its median) and a low one is a `listen`
                        # # calibration: references/calibration/provenance.json "film_quality.DARK_LUMA"
STILL_MAX_UPSCALE = 1.5  # a still enlarged more than this to cover the film frame is flagged (calibrated: the stills spec is 1344x768, 1.41x for 1080p)
CROP_MAX_LOSS = 0.30    # a still losing more than this share of its area to the aspect crop
STILL_ZERO_SHARE = 0.10  # still checks lose all their points at 10% of the stills flagged
SPAN_MAX_S = 20.0       # a still on screen longer than this needs another keyframe
                        # # calibration: references/calibration/provenance.json "film_quality.SPAN_MAX_S"
SPAN_MIN_S = 2.5        # a still on screen shorter than this flickers past
SCENE_STATIC_MAX_S = 26.0  # a scene with no still change for longer than this
PACING_ZERO_SHARE = 0.20   # pacing checks lose all their points at 20% of stills (or scenes)
DRIFT_RATIO = 3.0       # adjacent stills of a scene this many x the film's median Lab distance apart
DRIFT_MIN_DE = 6.0      # and at least this far (mean Lab, delta E 1976): below it no viewer sees drift
DRIFT_ZERO_SHARE = 0.30  # drift loses all its points at 30% of pairs (advisory-heavy)
DURATION_TOL_S = 0.5    # film length within this of narration end + END card
DURATION_ZERO_S = 2.0   # duration loses all its points this far off
FORMAT_ZERO_FAILS = 2   # format loses all its points at this many wrong properties
STATIC_EXEMPT_TOL_S = 0.1  # shots mode: a freeze wholly inside a static shot's span (D6) is exempt, within this
WORKERS = max(1, min(4, os.cpu_count() or 1))  # parallel ffmpeg decodes of the film


def passed(score) -> bool:
    return score is not None and score >= FILM_QUALITY_MIN


def _loss(value, zero):
    """Linear loss in [0, 1]: 0 at value 0, 1 at value >= zero."""
    return max(0.0, min(1.0, value / zero)) if zero > 0 else float(value > 0)


def _pcm(path, sr=SR):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vn", "-ac", "1",
                          "-ar", str(sr), "-f", "f32le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32)


def _frame_power(x):
    """Mean power per 10 ms frame (float64)."""
    import numpy as np
    n = len(x) // FRAME
    fr = x[: n * FRAME].reshape(n, FRAME).astype(np.float64)
    return (fr * fr).mean(axis=1)


def _db(p):
    import numpy as np
    return 10 * np.log10(np.maximum(p, 1e-12))


def _timing_units(timing_json) -> list:
    if isinstance(timing_json, (str, Path)):
        timing_json = json.loads(Path(timing_json).read_text(encoding="utf-8"))
    return timing_json["units"] if isinstance(timing_json, dict) else list(timing_json)


def _scene_list(plan_scenes) -> list:
    if isinstance(plan_scenes, dict):
        return _film._scenes(plan_scenes)
    return list(plan_scenes)


def _still_items(stills_dir, scene_id) -> list:
    """[(key, path)] of a scene's stills in the order film.assemble shows them."""
    if isinstance(stills_dir, dict):
        mine = [(k, Path(p)) for k, p in sorted(stills_dir.items())
                if k == scene_id or k.startswith(scene_id + "-") or k.startswith(scene_id + "_")]
        if not mine:
            raise ValueError(f"no still for scene {scene_id!r} in the stills map")
        return mine
    return [(p.stem, p) for p in _film._stills(stills_dir, scene_id)]


def stills_map(root, stills_by_key: dict) -> dict:
    """key -> still path from a film artifact's `stills_by_key` (job id, or {job_id, retouch}) under
    a title root: the exact stills the film used, for score_film's stills_dir."""
    root, out = Path(root), {}
    for key, v in stills_by_key.items():
        if isinstance(v, dict) and v.get("retouch"):
            out[key] = root / v["retouch"]["path"]
            continue
        folder = root / "stills" / (v["job_id"] if isinstance(v, dict) else v)
        found = [folder / f"{key}{e}" for e in _film.STILL_EXTS if (folder / f"{key}{e}").is_file()]
        if not found:
            raise ValueError(f"still {key!r} not found in {folder}")
        out[key] = found[0]
    return out


def _probe(path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json",
                        str(path)], check=True, capture_output=True, text=True)
    return json.loads(r.stdout)


def _moov_before_mdat(path):
    """True when the top-level moov atom precedes mdat (faststart), False when after, None unknown."""
    size_all = os.path.getsize(path)
    with open(path, "rb") as f:
        pos = 0
        while pos + 8 <= size_all:
            f.seek(pos)
            hdr = f.read(8)
            size, kind = int.from_bytes(hdr[:4], "big"), hdr[4:8]
            if size == 1:
                size = int.from_bytes(f.read(8), "big")
            elif size == 0:
                size = size_all - pos
            if kind == b"moov":
                return True
            if kind == b"mdat":
                return False
            if size < 8:
                return None
            pos += size
    return None


def _merge(events):
    out = []
    for a, b in sorted(events):
        if out and a - out[-1][1] <= MERGE_GAP_S:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _video_events(mp4, duration):
    """(black, freeze) intervals [[start, end]] over the whole film, analysed downscaled in
    WORKERS parallel chunks with short detector minimums, then merged across chunk edges."""
    seg = duration / WORKERS

    def run(i):
        ss = i * seg
        t = duration - ss + 1.0 if i == WORKERS - 1 else seg
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-nostdin", "-ss", f"{ss:.3f}",
                            "-t", f"{t:.3f}", "-i", str(mp4), "-an", "-sn",
                            "-vf", f"scale={ANALYSIS_WIDTH}:-2,"
                                   f"blackdetect=d=0.04:pix_th={BLACK_PIX_TH},"
                                   f"freezedetect=n={FREEZE_NOISE}:d=0.5",
                            "-f", "null", "-"], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"ffmpeg failed analysing {mp4}: {r.stderr[-400:]}")
        end = ss + t
        black = [[ss + float(a), ss + float(b)] for a, b in
                 re.findall(r"black_start:(-?[\d.]+) black_end:(-?[\d.]+)", r.stderr)]
        freeze, start = [], None
        for kind, v in re.findall(r"lavfi\.freezedetect\.freeze_(start|end): (-?[\d.]+)", r.stderr):
            if kind == "start":
                start = ss + float(v)
            elif start is not None:
                freeze.append([start, ss + float(v)])
                start = None
        if start is not None:  # still frozen at the chunk's end
            freeze.append([start, min(end, duration)])
        return black, freeze

    with ThreadPoolExecutor(WORKERS) as pool:
        parts = list(pool.map(run, range(WORKERS)))
    return (_merge([e for b, _ in parts for e in b]), _merge([e for _, f in parts for e in f]))


def _srt_cues(path) -> list:
    def sec(s):
        h, mi, rest = s.strip().split(":")
        sc, ms = rest.split(",")
        return int(h) * 3600 + int(mi) * 60 + int(sc) + int(ms) / 1000
    cues = []
    for m in re.finditer(r"(\d+:\d\d:\d\d,\d{3})\s*-->\s*(\d+:\d\d:\d\d,\d{3})",
                         Path(path).read_text(encoding="utf-8")):
        cues.append((sec(m.group(1)), sec(m.group(2))))
    return cues


def _lab_mean(img):
    """Mean CIE Lab (D65) of an RGB PIL image (downscaled first)."""
    import numpy as np
    small = img.convert("RGB")
    small.thumbnail((96, 96))
    c = np.asarray(small, np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c.reshape(-1, 3) @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    lab = np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)
    return lab.mean(axis=0)


def _still_stats(path, size):
    """Size, upscale, crop loss, Laplacian variance and mean luminance (0-1) at film resolution and
    mean Lab of one still, framed exactly as film.assemble frames it (cover the film frame, centre crop)."""
    import numpy as np
    from PIL import Image
    W, H = size
    with Image.open(path) as im:
        im.load()
        w, h = im.size
        s = max(W / w, H / h)
        sw, sh = max(W, round(w * s)), max(H, round(h * s))
        g = im.convert("L").resize((sw, sh), Image.BICUBIC)
        x0, y0 = (sw - W) // 2, (sh - H) // 2
        a = np.asarray(g.crop((x0, y0, x0 + W, y0 + H)), np.float32)
        lap = (a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:] - 4 * a[1:-1, 1:-1])
        lab = _lab_mean(im)
    return {"width": w, "height": h, "upscale": s, "crop_loss": 1 - (W * H) / (w * s * h * s),
            "sharpness": float(lap.var()), "luma": float(a.mean()) / 255.0, "lab": lab}


def _shot_limit(motion) -> float:
    """Longest a shot may run (shotplan R1/R2): a Wan shot up to SHOT_HARD_S, any other (glide, static) only
    GAP_S (R1: never more than 6 s with no new shot or Wan beat; R2's 8 s needs a Wan beat, so it never
    loosens that)."""
    # a hosted or sketch shot is held to the ordinary limit like a glide: R1 refuses one over GAP_S (one clip covers it alone)
    return _shotplan.SHOT_HARD_S if motion == "wan" else min(_shotplan.GAP_S, _shotplan.SHOT_MAX_S)


def _covered(cues, a, b, tol) -> bool:
    """Whether a subtitle cue is on screen at both the start and the end of the span a..b (within tol)."""
    return (any(c0 <= a + tol and c1 >= a for c0, c1 in cues)
            and any(c1 >= b - tol and c0 <= b for c0, c1 in cues))


def score_film(film_mp4, timing_json, plan_scenes, stills_dir, mix_wav=None, narration_wav=None,
               srt=None, delivery="youtube", size=(1920, 1080), mode="stills", shots=None) -> dict:
    """Score an assembled film 0-100 with fixable findings (see the module docstring).

    film_mp4, timing_json (path or its dict/list) and plan_scenes (the film's scene list, or a
    one-film plan dict) are required; stills_dir is what film.assemble took (a folder, a chunk
    group's folders, or key -> path: see stills_map). mix_wav, narration_wav and srt are optional:
    the checks that need a missing one are unmeasured (no points, listed, a `listen` finding).
    size is the requested film size (film.assemble's default).

    mode "shots" scores a `film --shots` cut: timing_json is the film-timeline clause timing (offset
    film.TITLE_S, after the title card), mix_wav and narration_wav start at the first scene (the scores
    place them after the title card), stills_dir maps the key of each glide/static shot to the still in
    the cut, and `shots` is [{scene_id, n, start, end, motion, key}] on the film timeline. Delivery is
    film.SHOT_FPS; pacing holds each shot to shotplan's R1/R2 limit (_shot_limit) and each scene to its
    minimum shot count; a freeze wholly inside a static shot is exempt (D6), a glide's still counts;
    the film lasts the picture end + the credits card + the END card."""
    import numpy as np
    t0 = time.monotonic()
    if delivery not in DELIVERY_LUFS:
        raise ValueError(f"unknown delivery {delivery!r}: one of {sorted(DELIVERY_LUFS)}")
    if mode not in ("stills", "shots"):
        raise ValueError(f"unknown mode {mode!r}: stills or shots")
    shots_mode = mode == "shots"
    if shots_mode and not shots:
        raise ValueError("mode shots needs the cut's shots")
    fps = _film.SHOT_FPS if shots_mode else _film.FPS
    lead = _film.TITLE_S if shots_mode else 0.0      # the title card before the first scene
    tail = _film.CREDITS_S + _film.END_CARD_S if shots_mode else _film.END_CARD_S
    film_mp4 = Path(film_mp4)
    W, H = size
    units = _timing_units(timing_json)
    scenes = _scene_list(plan_scenes)
    if not units or not scenes:
        raise ValueError("timing and plan scenes must be non-empty")
    narr_end = float(units[-1]["end"])
    probe = _probe(film_mp4)
    film_dur = float(probe["format"]["duration"])
    mix_dur = _film._duration(mix_wav) if mix_wav else None
    if shots_mode:   # the picture ends where the credits card begins
        total = film_dur - tail
    else:
        total = max(narr_end, mix_dur) if mix_dur else max(narr_end, film_dur - _film.END_CARD_S)

    starts = []
    for sc in scenes:
        mine = [u for u in units if u["unit_key"].startswith(sc["scene_id"] + "-")]
        if not mine:
            raise ValueError(f"no narration timing for scene {sc['scene_id']!r}")
        starts.append(float(mine[0]["start"]))
    cuts = [(sc["scene_id"], s) for sc, s in zip(scenes[1:], starts[1:])]
    starts[0] = lead
    ends = starts[1:] + [total]

    results, findings, unmeasured = {}, [], []

    def put(cat, check, loss, value=None):
        results.setdefault(cat, {})[check] = {"loss": None if loss is None else round(loss, 4),
                                              "value": value}

    def skip(cat, check, reason):
        put(cat, check, None)
        unmeasured.append({"category": cat, "check": check, "reason": reason})
        findings.append({"category": cat, "at_s": None, "fix": "listen",
                         "detail": f"{check} not measured ({reason}): check it by eye and ear"})

    def find(cat, at, detail, fix):
        findings.append({"category": cat, "at_s": None if at is None else round(at, 2),
                         "detail": detail, "fix": fix})

    # video analysis (the slow part) runs while the rest is measured
    pool = ThreadPoolExecutor(2)
    video_job = pool.submit(_video_events, film_mp4, film_dur)
    loud_job = pool.submit(measure, film_mp4)

    # --- sync -----------------------------------------------------------------------------
    def at_film_start(x):   # the scene-timeline audio of a shots cut sits after the title card
        return np.concatenate([np.zeros(int(round(lead * SR)), np.float32), x]) if lead else x

    narr = at_film_start(_pcm(narration_wav)) if narration_wav else None
    narr_p = _frame_power(narr) if narr is not None else None
    if narr_p is None:
        skip("sync", "cuts", "no narration.wav")
    elif not cuts:
        put("sync", "cuts", 0.0, {"cuts": 0})
    else:
        silent = _db(narr_p) < SILENCE_DB
        # length (frames) of the silent run each frame belongs to
        run_len = np.zeros(len(silent), np.int64)
        i = 0
        while i < len(silent):
            if silent[i]:
                j = i
                while j < len(silent) and silent[j]:
                    j += 1
                run_len[i:j] = j - i
                i = j
            else:
                i += 1
        need = int(round(PAUSE_MIN_S * 100))
        off = 0
        for sid, c in cuts:
            a = max(0, int((c - CUT_WINDOW_S) * 100))
            b = min(len(silent), int((c + CUT_WINDOW_S) * 100) + 1)
            if not (b > a and (run_len[a:b] >= need).any()):
                off += 1
                find("sync", c, f"scene {sid} cuts in at {c:.2f} s inside speech (no pause of "
                                f"{PAUSE_MIN_S * 1000:.0f} ms within {CUT_WINDOW_S * 1000:.0f} ms)",
                     "retime")
        put("sync", "cuts", _loss(off / len(cuts), SYNC_ZERO_SHARE), {"cuts": len(cuts), "off": off})
    if not srt or not Path(srt).is_file():
        skip("sync", "cues", "no subtitles file")
    else:
        cues = _srt_cues(srt)
        if shots_mode:   # captions() splits, holds and merges clauses: each clause must be on screen while spoken
            off = 0
            for u in units:
                if not _covered(cues, float(u["start"]), float(u["end"]), CUE_TOL_S):
                    off += 1
                    find("sync", u["start"], f"no subtitle cue is on screen for unit {u['unit_key']} "
                                             f"({u['start']:.2f}-{u['end']:.2f} s)", "retime")
        else:
            off = abs(len(cues) - len(units))
            for k, (u, (a, b)) in enumerate(zip(units, cues), 1):
                if abs(a - u["start"]) > CUE_TOL_S or abs(b - u["end"]) > CUE_TOL_S:
                    off += 1
                    find("sync", a, f"subtitle cue {k} ({a:.2f}-{b:.2f} s) is off unit {u['unit_key']} "
                                    f"({u['start']:.2f}-{u['end']:.2f} s)", "retime")
            if len(cues) != len(units):
                find("sync", None, f"{len(cues)} subtitle cues for {len(units)} timed units", "retime")
        put("sync", "cues", _loss(off / max(1, len(units)), SYNC_ZERO_SHARE),
            {"cues": len(cues), "units": len(units), "off": off})

    # --- mix ------------------------------------------------------------------------------
    mix_raw = _pcm(mix_wav) if mix_wav else None
    mix = at_film_start(mix_raw) if mix_raw is not None else None
    stem = Path(mix_wav).with_name(Path(mix_wav).stem + ".score-ducked.wav") if mix_wav else None
    if narr_p is None or mix is None:
        skip("mix", "intelligibility", "needs narration.wav and mix.wav")
    else:
        lag = 0
        if stem is not None and stem.is_file():  # the ducked score as mixed (same gain as narration)
            music_p, method = _frame_power(at_film_start(_pcm(stem))), "score stem"
            speech_p = narr_p
        else:  # mix = gain x (narration + score): the residual after the fitted narration is music
            n = min(len(narr), len(mix))
            # one lag and one gain per scene: a scene the peak limiter never touched has no look-ahead delay, the
            # others are 5 ms late, and every scene is mastered to its own loudness (a Bengali pilot's film-01, 8 Dec 2026)
            bounds = [0] + [int(round(c * SR)) for _, c in cuts if 0 < int(round(c * SR)) < n] + [n]
            music_parts, speech_parts, lags = [], [], []
            for lo, hi in zip(bounds, bounds[1:]):
                nn, mm = narr[lo:hi], mix[lo:hi]
                lag, _ = mix_lag(nn, mm)
                lags.append(lag)
                if lag >= 0:
                    x, y, pad = nn[:len(nn) - lag], mm[lag:], lag
                else:
                    x, y, pad = nn[-lag:], mm[:len(mm) + lag], -lag
                m_ = min(len(x), len(y))
                x, y = x[:m_], y[:m_]
                g = float(np.dot(y, x) / max(1e-12, float(np.dot(x, x))))
                music_parts.append(np.concatenate([y - g * x, np.zeros(hi - lo - m_, np.float32)]))
                speech_parts.append(np.concatenate([g * x, np.zeros(hi - lo - m_, np.float32)]))
            lag = int(np.median(lags)) if lags else 0
            music_p, method = _frame_power(np.concatenate(music_parts)), "mix residual"
            speech_p = _frame_power(np.concatenate(speech_parts))
            narr_p = _frame_power(narr[:n])   # voiced/pause frames on the same (narration) timeline
        n = min(len(speech_p), len(music_p))
        voiced = _db(narr_p[:n]) > VOICED_DB
        win, need = int(INTEL_WINDOW_S * 100), int(INTEL_MIN_VOICED_S * 100)
        counted, masked, worst, run = 0, 0, None, None
        for a in range(0, n - win + 1, win):
            v = voiced[a:a + win]
            if v.sum() < need:
                continue
            counted += 1
            d = float(10 * np.log10(max(1e-12, speech_p[a:a + win][v].sum())
                                    / max(1e-12, music_p[a:a + win][v].sum())))
            worst = d if worst is None else min(worst, d)
            if d < SPEECH_OVER_MUSIC_DB:
                masked += 1
                if run is None:
                    run = [a / 100, a / 100 + INTEL_WINDOW_S, d]
                else:
                    run[1], run[2] = a / 100 + INTEL_WINDOW_S, min(run[2], d)
            elif run is not None:
                find("mix", run[0], f"music within {run[2]:.1f} dB of speech "
                                    f"({run[0]:.1f}-{run[1]:.1f} s; needs {SPEECH_OVER_MUSIC_DB:.0f})",
                     "remix")
                run = None
        if run is not None:
            find("mix", run[0], f"music within {run[2]:.1f} dB of speech "
                                f"({run[0]:.1f}-{run[1]:.1f} s; needs {SPEECH_OVER_MUSIC_DB:.0f})",
                 "remix")
        if counted:
            put("mix", "intelligibility", _loss(masked / counted, INTEL_ZERO_SHARE),
                {"method": method, "lag_ms": round(lag * 1000 / SR, 2) if method == "mix residual" else 0.0,
                 "windows": counted, "masked": masked,
                 "min_speech_over_music_db": round(worst, 1)})
        else:
            skip("mix", "intelligibility", "no voiced narration found")
        for t, st in join_steps(music_p, [c for _, c in cuts])[:3]:   # the bed alone, not the voice: advice only
            find("mix", t, f"the score/ambience steps {st:+.1f} dB across the scene join at {t:.1f} s: "
                           "carry the score or ambience through the join", "listen")
        pumps = pumping_events(music_p, narr_p)
        if pumps:   # a warning, not scored: the owner's ear decides
            find("mix", pumps[0], f"the score swells and drops in {len(pumps)} short pauses between words "
                                  f"(first at {pumps[0]:.1f} s): smooth the duck", "listen")
    # level jumps are measured on the picture (after the title card, before the credits)
    jump_src = mix_raw if mix_raw is not None else _pcm(film_mp4)[int(lead * SR): int(total * SR)]
    p = _frame_power(jump_src)
    win = int(JUMP_WINDOW_S * 100)
    voiced_all = (_db(narr_p[int(lead * 100):]) > VOICED_DB) if narr_p is not None else None
    pairs, jumps = 0, 0
    for k, step in level_steps(p, voiced_all):
        a_s, b_s = lead + k * JUMP_WINDOW_S, lead + (k + 2) * JUMP_WINDOW_S
        if any(a_s <= c <= b_s for _, c in cuts):
            continue
        if step is None:
            continue
        pairs += 1
        if abs(step) > JUMP_DB:
            jumps += 1
            at_s = lead + (k + 1) * JUMP_WINDOW_S
            find("mix", at_s, f"mix level jumps {step:+.1f} dB at {at_s:.1f} s (no scene change)", "remix")
    put("mix", "jumps", _loss(jumps / pairs, JUMP_ZERO_SHARE) if pairs else 0.0,
        {"pairs": pairs, "jumps": jumps, "source": "mix.wav" if mix is not None else "film audio"})
    loud = loud_job.result()
    target = DELIVERY_LUFS[delivery]
    tp_over = loud["true_peak"] - TP_MAX
    put("mix", "true_peak", _loss(max(0.0, tp_over), TP_ZERO_DB - TP_MAX), loud["true_peak"])
    if tp_over > 0:
        find("mix", None, f"true peak {loud['true_peak']:.2f} dBTP over {TP_MAX} dBTP", "remix")
    dev = abs(loud["lufs"] - target)
    put("mix", "loudness", _loss(max(0.0, dev - LUFS_TOL), LUFS_ZERO_DEV - LUFS_TOL),
        {"lufs": loud["lufs"], "target": target})
    if dev > LUFS_TOL:
        find("mix", None, f"integrated loudness {loud['lufs']:.1f} LUFS, target {target} "
                          f"+-{LUFS_TOL} for {delivery}", "remix")

    # --- stills: pacing, picture (stills), consistency ------------------------------------------
    clips = []  # (scene_id, key, path, start_s, span_s)
    if shots_mode:   # the stills of the glide/static shots, as the cut recorded them
        keyed = {k: Path(p) for k, p in (stills_dir or {}).items()}
        for sh in shots:
            if sh.get("key") is None:
                continue
            if sh["key"] not in keyed:
                raise ValueError(f"no still for shot {sh['key']!r} in the stills map")
            clips.append((sh["scene_id"], sh["key"], keyed[sh["key"]], float(sh["start"]),
                          float(sh["end"]) - float(sh["start"])))
        have_stills = True
    else:
        have_stills = stills_dir is not None
        if have_stills:
            for sc, a, b in zip(scenes, starts, ends):
                items = _still_items(stills_dir, sc["scene_id"])
                span = (b - a) / len(items)
                clips += [(sc["scene_id"], k, p, a + i * span, span) for i, (k, p) in enumerate(items)]
    if shots_mode:   # pacing by the shot plan's own limits: R1/R2 per shot, R2's shot count per scene
        bad = 0
        for sh in shots:
            span = float(sh["end"]) - float(sh["start"])
            limit = _shot_limit(sh.get("motion"))
            if span > limit + 1e-9:
                bad += 1
                find("pacing", sh["start"], f"scene {sh['scene_id']} shot {sh['n']} ({sh.get('motion')}) holds "
                                            f"{span:.1f} s (> {limit:g} s): split it in the shot plan "
                                            "(plan-shots), then re-assemble", "retime")
        put("pacing", "still_span", _loss(bad / len(shots), PACING_ZERO_SHARE),
            {"shots": len(shots), "flagged": bad,
             "span_s": {"min": round(min(float(s_["end"]) - float(s_["start"]) for s_ in shots), 1),
                        "median": round(statistics.median(float(s_["end"]) - float(s_["start"]) for s_ in shots), 1),
                        "max": round(max(float(s_["end"]) - float(s_["start"]) for s_ in shots), 1)}})
        few = 0
        for sc in scenes:
            mine = [s_ for s_ in shots if s_["scene_id"] == sc["scene_id"]]
            secs = sum(float(s_["end"]) - float(s_["start"]) for s_ in mine)
            need = math.ceil(round(secs, 6) / _shotplan.GAP_S)
            if len(mine) < need:
                few += 1
                find("pacing", min((float(s_["start"]) for s_ in mine), default=None),
                     f"scene {sc['scene_id']} has {len(mine)} shot(s) for {secs:.1f} s; at least {need} "
                     f"(one per {_shotplan.GAP_S:g} s)", "retime")
        put("pacing", "scene_change", _loss(few / len(scenes), PACING_ZERO_SHARE),
            {"scenes": len(scenes), "flagged": few})
    if not have_stills:
        for c in ("still_span", "scene_change"):
            skip("pacing", c, "no stills given")
        for c in ("sharpness", "resolution", "crop"):
            skip("picture", c, "no stills given")
        skip("consistency", "drift", "no stills given")
    elif shots_mode and not clips:   # every shot is a Wan clip: no still to measure
        for c in ("sharpness", "resolution", "crop"):
            put("picture", c, 0.0, {"stills": 0})
        put("consistency", "drift", 0.0, {"pairs": 0})
    else:
        if not shots_mode:
            bad = 0
            for sid, key, _, st, span in clips:
                if span > SPAN_MAX_S:
                    bad += 1
                    n_sc = sum(1 for c in clips if c[0] == sid)
                    find("pacing", st, f"still {key} stays {span:.1f} s (> {SPAN_MAX_S:.0f} s): scene {sid} "
                                       f"needs keyframe {n_sc + 1}", f"regenerate_still:{sid}-{n_sc + 1}")
                elif span < SPAN_MIN_S:
                    bad += 1
                    find("pacing", st, f"still {key} lasts only {span:.1f} s (< {SPAN_MIN_S} s)", "retime")
            put("pacing", "still_span", _loss(bad / len(clips), PACING_ZERO_SHARE),
                {"stills": len(clips), "flagged": bad,
                 "span_s": {"min": round(min(c[4] for c in clips), 1),
                            "median": round(statistics.median(c[4] for c in clips), 1),
                            "max": round(max(c[4] for c in clips), 1)}})
            static = 0
            for sc, a in zip(scenes, starts):
                mine = [c for c in clips if c[0] == sc["scene_id"]]
                if mine[0][4] > SCENE_STATIC_MAX_S:
                    static += 1
                    find("pacing", a, f"scene {sc['scene_id']} holds each still {mine[0][4]:.1f} s "
                                      f"(> {SCENE_STATIC_MAX_S:.0f} s without a change)",
                         f"regenerate_still:{sc['scene_id']}-{len(mine) + 1}")
            put("pacing", "scene_change", _loss(static / len(scenes), PACING_ZERO_SHARE),
                {"scenes": len(scenes), "flagged": static})

        stats = {c[1]: _still_stats(c[2], size) for c in clips}
        lit = [s["sharpness"] for s in stats.values() if s["luma"] >= DARK_LUMA]
        med = statistics.median(lit) if lit else 0.0  # dark night shots are smooth, not soft
        soft = up = crop = dark = 0
        for sid, key, _, st, _ in clips:
            s = stats[key]
            if med > 0 and s["sharpness"] < SOFT_RATIO * med:
                if s["luma"] < DARK_LUMA:  # not counted: the owner looks at it
                    dark += 1
                    find("picture", st, f"dark still {key} (mean luminance {s['luma']:.2f} < "
                                        f"{DARK_LUMA}) is smooth ({s['sharpness'] / med:.2f} x the film "
                                        "median): look whether it is soft or a night shot", "listen")
                else:
                    soft += 1
                    find("picture", st, f"still {key} is soft (Laplacian variance {s['sharpness']:.0f}, "
                                        f"{s['sharpness'] / med:.2f} x the film median)",
                         f"regenerate_still:{key}")
            if s["upscale"] > STILL_MAX_UPSCALE:
                up += 1
                find("picture", st, f"still {key} ({s['width']}x{s['height']}) is enlarged "
                                    f"{s['upscale']:.2f}x to {W}x{H}", f"regenerate_still:{key}")
            if s["crop_loss"] > CROP_MAX_LOSS:
                crop += 1
                find("picture", st, f"still {key} loses {s['crop_loss']:.0%} of its area to the "
                                    f"{W}:{H} crop", f"regenerate_still:{key}")
        n = len(clips)
        put("picture", "sharpness", _loss(soft / n, STILL_ZERO_SHARE),
            {"soft": soft, "dark_smooth": dark, "median": round(med, 1)})
        put("picture", "resolution", _loss(up / n, STILL_ZERO_SHARE),
            {"upscaled": up, "max_upscale": round(max(s["upscale"] for s in stats.values()), 3)})
        put("picture", "crop", _loss(crop / n, STILL_ZERO_SHARE),
            {"over_cropped": crop, "max_crop_loss": round(max(s["crop_loss"] for s in stats.values()), 3)})

        dists = []  # (scene_id, key_a, key_b, start_b, distance)
        for i in range(len(clips) - 1):
            a, b = clips[i], clips[i + 1]
            if a[0] == b[0]:
                dists.append((a[0], a[1], b[1], b[3],
                              float(np.linalg.norm(stats[a[1]]["lab"] - stats[b[1]]["lab"]))))
        if not dists:
            put("consistency", "drift", 0.0, {"pairs": 0})
        else:
            med_d = statistics.median(d[4] for d in dists)
            limit = max(DRIFT_RATIO * med_d, DRIFT_MIN_DE)
            drift = 0
            for sid, ka, kb, st, d in dists:
                if d > limit:
                    drift += 1
                    find("consistency", st, f"stills {ka} -> {kb} differ by {d:.1f} mean Lab "
                                            f"(film median {med_d:.1f}): possible look or character drift",
                         "listen")
            put("consistency", "drift", _loss(drift / len(dists), DRIFT_ZERO_SHARE),
                {"pairs": len(dists), "flagged": drift, "median_delta_e": round(med_d, 2)})

    # --- picture (frames) -----------------------------------------------------------------
    black, freeze = video_job.result()
    pool.shutdown()
    nb = nf = 0
    static_spans = [(float(sh["start"]), float(sh["end"])) for sh in shots or []
                    if sh.get("motion") == "static"]
    pic_end = total - (_film.FADE_OUT_S if shots_mode else 0.0)   # the cut's picture fades to black at its end
    for a, b in black:
        a, b = max(a, lead), min(b, pic_end)  # the title card, the credits and the END card are excluded
        if b - a >= BLACK_MIN_S:
            nb += 1
            find("picture", a, f"black frames {a:.2f}-{b:.2f} s ({b - a:.2f} s)", "rerender")
    exempt = 0
    for a, b in freeze:
        a, b = max(a, lead), min(b, pic_end)
        if b - a >= FREEZE_MIN_S:
            if any(s0 - STATIC_EXEMPT_TOL_S <= a and b <= s1 + STATIC_EXEMPT_TOL_S for s0, s1 in static_spans):
                exempt += 1   # D6: a static shot is meant to hold still
                continue
            nf += 1
            find("picture", a, f"frozen video {a:.2f}-{b:.2f} s ({b - a:.2f} s; stills always move)",
                 "rerender")
    put("picture", "black", _loss(nb, FRAME_ZERO_EVENTS), {"events": nb})
    put("picture", "freeze", _loss(nf, FRAME_ZERO_EVENTS),
        {"events": nf, **({"exempt_static": exempt} if shots_mode else {})})

    # --- delivery -------------------------------------------------------------------------
    v = next((s for s in probe["streams"] if s.get("codec_type") == "video"), {})
    a = next((s for s in probe["streams"] if s.get("codec_type") == "audio"), {})
    want = {"video codec": (v.get("codec_name"), "h264"), "pixel format": (v.get("pix_fmt"), "yuv420p"),
            "fps": (v.get("r_frame_rate"), f"{fps}/1"),
            "size": ((v.get("width"), v.get("height")), (W, H)),
            "audio codec": (a.get("codec_name"), "aac"), "audio rate": (a.get("sample_rate"), "48000")}
    fails = [k for k, (have, need) in want.items() if have != need]
    for k in fails:
        find("delivery", None, f"{k} is {want[k][0]}, delivery needs {want[k][1]}", "rerender")
    put("delivery", "format", _loss(len(fails), FORMAT_ZERO_FAILS), {"wrong": fails})
    if shots_mode:   # narration end (film timeline: title card + scenes, and their tail) + credits + END
        expect = max(narr_end, max(float(sh["end"]) for sh in shots)) + tail
    else:
        expect = narr_end + _film.END_CARD_S
    off = abs(film_dur - expect)
    put("delivery", "duration", _loss(max(0.0, off - DURATION_TOL_S), DURATION_ZERO_S - DURATION_TOL_S),
        {"film_s": round(film_dur, 3), "expected_s": round(expect, 3)})
    if off > DURATION_TOL_S:
        find("delivery", None, f"film is {film_dur:.2f} s, "
                               + ("narration end + title, credits and END cards" if shots_mode
                                  else "narration end + END card") + f" is {expect:.2f} s", "rerender")
    fast = _moov_before_mdat(film_mp4)
    put("delivery", "faststart", 0.0 if fast else 1.0, fast)
    if not fast:
        find("delivery", None, "moov atom is not before mdat (needs -movflags +faststart)", "rerender")

    # --- total ----------------------------------------------------------------------------
    categories = {}
    for cat, checks in CHECKS.items():
        each = WEIGHTS[cat] / len(checks)
        pts = 0.0
        for c in checks:
            r = results.get(cat, {}).get(c)
            if r is not None and r["loss"] is not None:
                r["points"] = round(each * (1 - r["loss"]), 2)
                pts += each * (1 - r["loss"])
            elif r is not None:
                r["points"] = 0.0
        categories[cat] = round(pts, 2)
    score = round(sum(categories.values()), 1)
    findings.sort(key=lambda f: (f["at_s"] is None, f["at_s"] or 0.0))
    return {"schema": SCHEMA, "score": score, "gate": FILM_QUALITY_MIN, "passed": passed(score),
            "categories": categories, "checks": results, "duration_s": round(film_dur, 3),
            "delivery": delivery, "findings": findings, "unmeasured": unmeasured,
            "elapsed_s": round(time.monotonic() - t0, 1)}
