"""Signal-level quality score of a title's narration (eav score): 0-100, gate QUALITY_MIN.

Every line (voice unit) is measured as the mix plays it. For an expressive title (a cast.json with
`tone`) that is after film.narration_track's tidy (padding cut, long inner quiet shortened) and its
levelling (each line, or each voice segment of a joined unit, moved toward the story's median);
every other title is measured raw, as its mix plays it. Per line, at 16 kHz mono in 20 ms frames
(speech = frames above SPEECH_DB):

  rate        characters per second of speech against that voice's median in this story
  level       speech level against that voice's median, and the jump from the previous line
  clipping    samples at or above CLIP_LEVEL full scale
  dropout     the longest silence inside the line
  abrupt_end  the level of the take's last frame (cut mid-sound)
  edges       silence at the start and end of the take

Each category has a weight (WEIGHTS, 100 in all) and loses it linearly as the share of its flagged
lines goes from 0 to FULL_LOSS_SHARE. The score hears no words: it cannot tell a mispronounced or
wrong word from a right one, so the owner's listen stays the final approval.
"""
import statistics
import subprocess

SCHEMA = "eav.quality/1"
# The go-live gate (owner, 28 Nov 2026): every title scores at least this before it is published.
QUALITY_MIN = 80.0
# Category weights (sum 100): a cut-off line loses words, so truncation weighs most.
WEIGHTS = {"truncation": 30, "pacing": 15, "level": 15, "clipping": 10, "dropout": 15,
           "abrupt_end": 10, "edges": 5}
# A category loses all its weight when this share of the lines (4%) is flagged in it; 1% costs a quarter.
FULL_LOSS_SHARE = 0.04
# Categories a new take fixes (the line is voiced again); the rest the mix or the owner's ear handle.
REDO_CATEGORIES = ("truncation", "pacing", "dropout", "abrupt_end")
# A unit is voiced again at most this many times; after that its flags go to the owner's listen.
MAX_REDO_ROUNDS = 3

SR = 16000          # measured at 16 kHz mono (speech band; the prototype's rate)
FRAME = 320         # 20 ms frames
SPEECH_DB = -40.0   # a frame louder than this is speech
MEDIAN_MIN_CHARS = 40   # a voice's medians use single-voice lines of at least this many characters
RATE_MIN_CHARS = 25     # the rate tests judge lines of at least this many characters
TRUNCATED_RATIO = 1.6   # speech faster than this x the voice's median: words likely missing
RUSHED_RATIO = 1.3      # faster than this: rushed
DRAGGING_RATIO = 0.6    # slower than this: dragging, stalled or an extra sound
TRUNCATION_CAP_S = 29.0  # a take this long met Parler's ~30 s cut-off (eav.qc.TRUNCATION_CAP_S)
LEVEL_VOICE_DB = 6.0    # a line this far from its voice's typical level
LEVEL_JUMP_DB = 8.0     # or this far from the line before it
DEFAULT_LEVEL_DB = -22.0  # the typical level of a voice with no measured median
CLIP_LEVEL = 0.99       # a sample at or above this is clipped
CLIP_SAMPLES = 3        # more clipped samples than this flags the line
DROPOUT_S = 1.6         # a silence this long inside a line (a pause no table asked for)
ABRUPT_END_DB = -28.0   # a take whose last frame is louder than this was cut mid-sound
LEAD_S = 0.8            # more leading silence than this
TRAIL_S = 1.5           # or more trailing silence than this
# The limits that differ by engine (design 2026-11-30-elevenlabs-narration §9). An ElevenLabs take has no ~30 s
# cut-off, and its tagged pauses ([pause], [long pause], a heading's pause) are silences the script asked for:
# an inner silence over dropout_s is a fault, over dropout_tagged_s at a tagged pause or heading; its edges are
# sliced at silence midpoints, so they run longer. Everything else (weights, QUALITY_MIN, the rate, level, clipping
# and abrupt-end tests) is shared. Parler's numbers are the constants above, unchanged.
ENGINE_LIMITS = {
    "parler": {"truncation_cap_s": TRUNCATION_CAP_S, "dropout_s": DROPOUT_S, "dropout_tagged_s": DROPOUT_S,
               "lead_s": LEAD_S, "trail_s": TRAIL_S},
    "elevenlabs": {"truncation_cap_s": None, "dropout_s": 2.5, "dropout_tagged_s": 4.0,
                   "lead_s": 1.2, "trail_s": 2.0},
}


def _load(path):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-ac", "1", "-ar",
                          str(SR), "-f", "f32le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def _frames_db(x):
    import numpy as np
    n = len(x) // FRAME
    if n == 0:
        return np.zeros(0)
    fr = x[: n * FRAME].reshape(n, FRAME).astype("float64")
    return 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)


def _segment_levels(x, spans):
    """[(speech level or None, peak)] of each segment span of a joined unit."""
    import numpy as np
    out = []
    for a, b in spans:
        db = _frames_db(x[a:b])
        sp = db > SPEECH_DB
        out.append((float(np.median(db[sp])) if sp.any() else None,
                    float(np.abs(x[a:b]).max()) if b > a else 0.0))
    return out


def measure(x) -> dict:
    """One take's measurements (see the module note); speech 0 when no frame is speech."""
    import numpy as np
    db = _frames_db(x)
    sp = db > SPEECH_DB
    idx = np.nonzero(sp)[0]
    if idx.size == 0:
        return {"dur": len(x) / SR, "speech": 0.0}
    first, last = int(idx[0]), int(idx[-1])
    longest = run = 0
    for v in sp[first:last + 1]:
        run = 0 if v else run + 1
        longest = max(longest, run)
    return {"dur": len(x) / SR, "speech": (last - first + 1) * FRAME / SR,
            "level": float(np.median(db[sp])), "peak": float(np.abs(x).max()),
            "clip": int((np.abs(x) >= CLIP_LEVEL).sum()), "gap": longest * FRAME / SR,
            "lead": first * FRAME / SR, "trail": (len(db) - 1 - last) * FRAME / SR,
            "last_frame_db": float(db[-1])}


def _voice_of(row, info):
    """(the line's voice, every voice heard in it): the unit's (narrator's) voice; a
    character-only line (one segment) is its segment's voice."""
    voice = info.get("voice") or row.get("voice")
    segs = info.get("segments") or row.get("segments") or []
    if len(segs) == 1:
        voice = segs[0].get("voice") or voice
    heard = sorted({s.get("voice") for s in segs if s.get("voice")}) or [voice]
    return voice, heard


def score_narration(units, wav_dir, voices, expressive: bool, engine: str = "parler", pause_units=()) -> dict:
    """units: the job's unit rows in order (unit_key, text, voice, segments, segment_gaps_ms);
    wav_dir: a folder, a chunk group's folders or film.Takes (redone takes included); voices:
    cli._voices (unit_key -> voice, segments, segment_seconds, segment_gaps_ms), {} for a
    single-voice job; expressive: measure as the expressive mix plays it (tidy + levelling);
    engine: whose limits apply (ENGINE_LIMITS; an ElevenLabs job is measured raw); pause_units: the unit keys
    whose script asks for a pause or that open a heading, which may hold the engine's longer tagged silence."""
    import numpy as np
    if engine not in ENGINE_LIMITS:
        raise ValueError(f"no quality limits for engine {engine!r} (known: {', '.join(ENGINE_LIMITS)})")
    lim, pause_units = ENGINE_LIMITS[engine], set(pause_units or ())
    from .film import unit_wav
    from .narration_join import level_gain_db, segment_spans, tidy
    voices = voices or {}
    rows = []
    for u in units:
        k = u["unit_key"]
        info = voices.get(k) or {}
        voice, heard = _voice_of(u, info)
        try:
            x = _load(unit_wav(wav_dir, k))
        except ValueError:  # no take on disk: nothing is heard
            x = None
        m, seg = {"dur": 0.0, "speech": 0.0}, None
        if x is not None:
            if expressive:
                gaps = info.get("segment_gaps_ms") or u.get("segment_gaps_ms")
                spans = segment_spans(info.get("segment_seconds"), gaps, len(x), SR)
                seg = _segment_levels(x, spans) if spans else None
            m = measure(tidy(x, SR)[0] if expressive else x)
        rows.append({"unit_key": k, "voice": voice, "heard": heard, "chars": len(u["text"]),
                     "seg": seg, **m})
    if expressive:  # the mix's levelling (film._room_track), toward the story's median
        pool = []
        for r in rows:
            if r["seg"]:
                pool += [lv for lv, _ in r["seg"] if lv is not None]
            elif r.get("level") is not None:
                pool.append(r["level"])
        target = float(np.median(pool)) if pool else None
        for r in rows:
            if r["seg"]:  # per-segment gain; the line keeps its worst segment's level
                after = [lv + level_gain_db(lv, target, pk) for lv, pk in r["seg"] if lv is not None]
                if after:
                    r["level"] = max(after, key=lambda v: abs(v - target))
            elif r.get("level") is not None:
                g = level_gain_db(r["level"], target, r["peak"])
                r["level"] += g
                r["peak"] *= 10 ** (g / 20)
                if g > 0 and r["peak"] >= CLIP_LEVEL:
                    r["clip"] = max(r["clip"], CLIP_SAMPLES + 1)
    by_voice = {}
    for r in rows:
        if r["speech"] > 0 and r["chars"] >= MEDIAN_MIN_CHARS and len(r["heard"]) == 1:
            by_voice.setdefault(r["voice"], {"rate": [], "level": []})
            by_voice[r["voice"]]["rate"].append(r["chars"] / r["speech"])
            by_voice[r["voice"]]["level"].append(r["level"])
    med = {v: {"rate": statistics.median(a["rate"]), "level": statistics.median(a["level"])}
           for v, a in by_voice.items()}
    rates = [r["chars"] / r["speech"] for r in rows if r["speech"] > 0 and r["chars"] >= MEDIAN_MIN_CHARS]
    all_rate = statistics.median(rates) if rates else None
    issues, prev, flagged = {c: set() for c in WEIGHTS}, None, []
    for r in rows:
        mv = med.get(r["voice"], {"rate": all_rate, "level": DEFAULT_LEVEL_DB})
        flags, rate = [], None
        if r["speech"] == 0:
            flags.append(("truncation", "no speech"))
        else:
            rate = r["chars"] / r["speech"]
            if lim["truncation_cap_s"] is not None and r["dur"] >= lim["truncation_cap_s"]:
                flags.append(("truncation", f"{r['dur']:.1f} s: at Parler's ~30 s cut-off"))
            ratio = rate / mv["rate"] if mv["rate"] else 1.0
            if r["chars"] >= RATE_MIN_CHARS and ratio > TRUNCATED_RATIO:
                flags.append(("truncation", f"{rate:.1f} chars/s vs {mv['rate']:.1f} typical: "
                                            "words likely missing"))
            elif r["chars"] >= RATE_MIN_CHARS and ratio > RUSHED_RATIO:
                flags.append(("pacing", f"rushed: {rate:.1f} chars/s vs {mv['rate']:.1f}"))
            elif r["chars"] >= RATE_MIN_CHARS and ratio < DRAGGING_RATIO:
                flags.append(("pacing", f"dragging or extra sound: {rate:.1f} chars/s vs "
                                        f"{mv['rate']:.1f}"))
            if abs(r["level"] - mv["level"]) > LEVEL_VOICE_DB:
                flags.append(("level", f"{r['level'] - mv['level']:+.1f} dB vs this voice's typical level"))
            if prev is not None and abs(r["level"] - prev["level"]) > LEVEL_JUMP_DB:
                flags.append(("level", f"{r['level'] - prev['level']:+.1f} dB jump from the previous line"))
            if r["clip"] > CLIP_SAMPLES:
                flags.append(("clipping", f"{r['clip']} clipped samples"))
            cap = lim["dropout_tagged_s"] if r["unit_key"] in pause_units else lim["dropout_s"]
            if r["gap"] > cap:
                flags.append(("dropout", f"{r['gap']:.1f} s silence inside the line"
                              + ("" if engine == "parler" else f" (over {cap:.1f} s"
                                 + (", a tagged pause or heading)" if r["unit_key"] in pause_units else ")"))))
            if r["last_frame_db"] > ABRUPT_END_DB:
                flags.append(("abrupt_end", f"take ends at {r['last_frame_db']:.0f} dB (cut mid-sound)"))
            if r["lead"] > lim["lead_s"] or r["trail"] > lim["trail_s"]:
                flags.append(("edges", f"lead {r['lead']:.1f} s / trail {r['trail']:.1f} s"))
            prev = r
        for c, _ in flags:
            issues[c].add(r["unit_key"])
        if flags:
            flagged.append({"unit_key": r["unit_key"], "voice": r["voice"], "chars": r["chars"],
                            "rate": round(rate, 1) if rate is not None else None,
                            "flags": [{"category": c, "detail": d} for c, d in flags],
                            "action": "redo" if any(c in REDO_CATEGORIES for c, _ in flags) else "listen"})
    n = len(rows)
    cats = {c: round(w * max(0.0, 1 - (len(issues[c]) / n if n else 0) / FULL_LOSS_SHARE), 1)
            for c, w in WEIGHTS.items()}
    return {"schema": SCHEMA, "score": round(sum(cats.values()), 1), "categories": cats,
            "flagged_per_category": {c: len(v) for c, v in issues.items()},
            "lines": n, "minutes": round(sum(r["dur"] for r in rows) / 60, 2),
            "expressive": bool(expressive), "quality_min": QUALITY_MIN,
            "voice_medians": {str(v) if v else "default": {"rate": round(m_["rate"], 2),
                                                           "level": round(m_["level"], 2)}
                              for v, m_ in med.items()},
            "flagged": flagged}


def apply_redo_history(result: dict, rounds: dict, pending: dict, max_rounds: int = MAX_REDO_ROUNDS,
                       reason: str = None) -> dict:
    """The score's flagged lines with the record's redo history: rounds = unit_key -> redo rounds
    already made (imported redos plus pending redo jobs); pending = unit_key -> the pending redo
    job naming it. A redo line in a pending job keeps `redo` with `pending_redo` (never built
    twice); a redo line at max_rounds (default MAX_REDO_ROUNDS; an ElevenLabs job passes its take cap, eleven.REDO_ROUNDS)
    moves to `listen` with `reason` (default "redone N times"). Idempotent: the
    action is derived from the line's flags again each time."""
    for f in result["flagged"]:
        f.pop("pending_redo", None)
        f.pop("reason", None)
        f["redo_rounds"] = rounds.get(f["unit_key"], 0)
        f["action"] = "redo" if any(x["category"] in REDO_CATEGORIES for x in f["flags"]) else "listen"
        if f["action"] != "redo":
            continue
        if f["unit_key"] in pending:
            f["pending_redo"] = pending[f["unit_key"]]
        elif f["redo_rounds"] >= max_rounds:
            f["action"] = "listen"
            f["reason"] = reason or f"redone {max_rounds} times"
    return result


def redo_keys(result: dict) -> list:
    """The unit keys a new redo job should voice: redo lines with no pending redo job."""
    return [f["unit_key"] for f in result["flagged"] if f["action"] == "redo" and not f.get("pending_redo")]


def passed(score) -> bool:
    return score is not None and float(score) >= QUALITY_MIN
