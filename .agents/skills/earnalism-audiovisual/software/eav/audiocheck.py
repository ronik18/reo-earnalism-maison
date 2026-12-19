"""Deterministic audio acceptance checks of the film contract (R-C1, R-C2, R-C3): measured, never judged by a model.

  python3 -m eav.cli audio-check [--master M] [--narration N] [--music MU] [--script S] [--transcript T]
                      [--contract C | --max-wer .. --integrated-target .. --integrated-tolerance .. --max-true-peak ..
                       --min-short-term .. --min-margin ..] [--words-timing] [--allow-missing] [--out report.json]

  R-C1  word_error_rate         script vs a transcript the CALLER supplies (this module never transcribes)
  R-C2  master_loudness         integrated loudness and true peak of the master, from mix.measure (not re-implemented)
        narration_short_term    EBU R128 short-term (3 s) loudness of the narration stem over speech windows
  R-C3  music_under_speech      narration short-term minus music short-term over the same speech windows

Speech windows. ffmpeg's ebur128 reports short-term loudness every 0.1 s over the 3 s that END at that time; only reports
with a full 3 s of audio behind them (t >= 3.0 s) are used. A report is a speech window when speech covers at least
`min_speech_fraction` (default 0.5) of its 3 s. Speech spans come from the caller's word timings when given, otherwise
from the narration stem itself: 20 ms frames whose RMS is above `silence_db` (default -45 dBFS) are speech, gaps shorter
than `bridge_s` (default 0.3 s) are bridged. Silence-only windows are never counted, so a pause cannot lower the minimum
or hide a failure.

Every check returns {"status": "pass"|"fail"|"not_run", ...}; a missing or undecodable input is "not_run" with the reason,
never a pass. The report says "judged_by": "measurement". Not covered: transcription, pronunciation, voice quality, any
listening judgement.
"""
import argparse
import hashlib
import json
import re
import subprocess
import unicodedata
from pathlib import Path

import numpy as np

from . import mix

JUDGED_BY = "measurement"
WINDOW_S = 3.0
STEP_S = 0.1
SPEECH_SR = 16000
SPEECH_FRAME_S = 0.02
FLOOR_LUFS = -70.0   # ebur128's absolute floor: an emptier reading (it prints -120.7) is clamped to this
CHECKS = ("word_error_rate", "master_loudness", "narration_short_term", "music_under_speech")
THRESHOLD_KEYS = ("max_wer", "integrated_target", "integrated_tolerance", "max_true_peak", "min_short_term", "min_margin")


# ------------------------------------------------------------------ R-C1: word error rate
_SIGN_MINUS, _SIGN_PLUS = "\ue000", "\ue001"   # private-use placeholders while punctuation is stripped
_KEEP_SYMBOLS = {"%", "\u00b0"}   # kept as their own tokens: a unit symbol is not punctuation to drop silently


def normalise(text: str) -> list:
    """Words of `text` after the one normalisation both sides get (R-C1: "numbers, units and punctuation the same way").

    Conservative reading, nothing equated that the contract does not name: NFKC then case-fold; apostrophes removed
    (don't -> dont); a comma between digits removed (1,000 -> 1000) and a decimal point between digits kept (3.8);
    a leading decimal point gains its zero (.5 -> 0.5);
    a minus or plus sign that starts a number (not preceded by a letter or digit: "-178", "+178", U+2212) is a sign
    and stays on the number, so -178, +178 and 178 are three different words; any other hyphen, dash or slash
    becomes a space (well-known -> well known, 3-4 -> 3 4); a digit/letter boundary is split (5km -> 5 km); % degree
    and currency signs stay as separate tokens; combining marks (accents, Indic vowel signs and viramas, categories
    Mn/Mc/Me) are part of their word and are kept; every other punctuation or symbol is dropped; whitespace
    collapses. Number words and digits are NOT equated ("five" differs from "5"), nor are symbols and their spoken
    names ("%" vs "percent", "-5" vs "minus 5")."""
    t = unicodedata.normalize("NFKC", str(text)).casefold()
    t = re.sub(r"[\u2018\u2019\u02bc'`]", "", t)
    t = re.sub(r"(?<=\d),(?=\d)", "", t)
    t = re.sub(r"(?<![^\W_])\.(?=\d)", "0.", t)                      # a leading decimal point: .5 -> 0.5, on both sides
    t = re.sub(r"(?<![^\W_])[-\u2212](?=\d)", _SIGN_MINUS, t)        # a sign, not a hyphen: nothing alphanumeric before it
    t = re.sub(r"(?<![^\W_])\+(?=\d)", _SIGN_PLUS, t)
    t = re.sub(r"[-\u2010-\u2015\u2212/\\]", " ", t)
    out = []
    for ch in t:
        cat = unicodedata.category(ch)
        if ch.isspace():
            out.append(" ")
        elif ch.isalnum() or cat[0] == "M" or ch in (_SIGN_MINUS, _SIGN_PLUS):
            out.append(ch)
        elif ch == "." :
            out.append(ch)    # resolved below: kept only between digits
        elif ch in _KEEP_SYMBOLS or cat == "Sc":
            out.append(f" {ch} ")
        else:
            out.append(" ")   # punctuation and other symbols
    t = "".join(out)
    t = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", t)
    t = re.sub(r"(?<=\d)(?=[^\W\d_])|(?<=[^\W\d_])(?=\d)", " ", t)
    return [w.replace(_SIGN_MINUS, "-").replace(_SIGN_PLUS, "+") for w in t.split()]


def _words_of(hyp) -> list:
    """Hypothesis words from text, a list of strings, or a list of {"text": ...} word objects (whitespace-only
    objects such as a provider's spacing entries are skipped)."""
    if isinstance(hyp, str):
        return normalise(hyp)
    parts = []
    for w in hyp:
        s = w.get("text") if isinstance(w, dict) else w
        if not isinstance(s, str):
            raise ValueError(f"transcript word without text: {w!r}")
        if s.strip():
            parts.append(s)
    return normalise(" ".join(parts))


def word_error_rate(reference_text, hypothesis) -> dict:
    """Word error rate = (substitutions + deletions + insertions) / reference words, by edit distance over the
    normalised words of both texts. Returns the rate, the counts and the aligned differences; a tie between equal-cost
    alignments prefers match/substitute, then deletion, then insertion (deterministic)."""
    ref, hyp = normalise(reference_text), _words_of(hypothesis)
    if not ref:
        raise ValueError("the reference script has no words after normalisation")
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]), d[i - 1][j] + 1, d[i][j - 1] + 1)
    i, j, ops = n, m, []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            if ref[i - 1] != hyp[j - 1]:
                ops.append({"op": "substitution", "ref": ref[i - 1], "hyp": hyp[j - 1], "ref_index": i - 1, "hyp_index": j - 1})
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            ops.append({"op": "deletion", "ref": ref[i - 1], "hyp": None, "ref_index": i - 1, "hyp_index": None})
            i -= 1
        else:
            ops.append({"op": "insertion", "ref": None, "hyp": hyp[j - 1], "ref_index": None, "hyp_index": j - 1})
            j -= 1
    ops.reverse()
    counts = {k: sum(o["op"] == k for o in ops) for k in ("substitution", "deletion", "insertion")}
    errors = sum(counts.values())
    return {"rate": errors / n, "errors": errors, "reference_words": n, "hypothesis_words": m,
            "substitutions": counts["substitution"], "deletions": counts["deletion"],
            "insertions": counts["insertion"], "differences": ops}


# ------------------------------------------------------------------ thresholds and parameters: refused before measuring
_THRESHOLD_RANGES = {"max_wer": (0.0, 1.0), "integrated_target": (-70.0, 0.0), "integrated_tolerance": (0.0, 20.0),
                     "max_true_peak": (-70.0, 0.0), "min_short_term": (-70.0, 0.0), "min_margin": (0.0, 70.0)}


def _finite_in(name, value, lo, hi, lo_open=False) -> float:
    """`value` as a float, refused (ValueError) unless it is a real finite number inside [lo, hi] (or (lo, hi])."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number, got {value!r}")
    v = float(value)
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError(f"{name} must be finite, got {value!r}")
    if v > hi or v < lo or (lo_open and v == lo):
        raise ValueError(f"{name} must be {'above' if lo_open else 'at least'} {lo} and at most {hi}, got {value!r}")
    return v


def check_threshold(key, value) -> float:
    """A threshold is a comparison's fixed side: NaN, an infinity or a value outside the quantity's range would make
    every comparison pass (or fail) whatever was measured, so it is refused before anything is measured."""
    if key not in _THRESHOLD_RANGES:
        raise ValueError(f"unknown threshold name: {key!r}")
    lo, hi = _THRESHOLD_RANGES[key]
    return _finite_in(key, value, lo, hi)


def check_window_params(silence_db=-45.0, bridge_s=0.3, min_speech_fraction=0.5) -> None:
    _finite_in("silence_db", silence_db, -120.0, 0.0)
    _finite_in("bridge_s", bridge_s, 0.0, 10.0)
    _finite_in("min_speech_fraction", min_speech_fraction, 0.0, 1.0)   # 0 = every window counts, 1 = fully speech only


# ------------------------------------------------------------------ R-C2 / R-C3: stem measurements
def short_term_series(path) -> list:
    """[(t_seconds, short_term_lufs)] from ffmpeg ebur128 for every report with a full 3 s window behind it."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                       check=True, capture_output=True, text=True)
    out = []
    for m in re.finditer(r"t:\s*([\d.]+)\s+TARGET:\S+\s+LUFS\s+M:\s*\S+\s+S:\s*(\S+)", r.stderr):   # M and S may read nan or -inf
        t = float(m.group(1))
        if t >= WINDOW_S - 0.02:
            try:
                s = float(m.group(2))
            except ValueError:
                s = float("-inf")
            out.append((t, FLOOR_LUFS if not s > FLOOR_LUFS else s))
    return out


def speech_spans(path, silence_db=-45.0, bridge_s=0.3) -> list:
    """[(start, end)] seconds of speech in a stem: 20 ms RMS frames above `silence_db` dBFS, gaps < bridge_s bridged."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SPEECH_SR), "-"],
                         stdout=subprocess.PIPE)
    frame, levels = int(SPEECH_SR * SPEECH_FRAME_S), []
    try:
        carry = b""
        while True:
            buf = p.stdout.read(frame * 4 * 500)
            if not buf:
                break
            buf = carry + buf
            usable = len(buf) - len(buf) % (frame * 4)
            carry = buf[usable:]
            if usable:
                x = np.frombuffer(buf[:usable], dtype=np.float32).reshape(-1, frame)
                levels.append(np.sqrt((x.astype(np.float64) ** 2).mean(axis=1)))
    finally:
        p.stdout.close()
        if p.wait() != 0:
            raise RuntimeError(f"ffmpeg failed decoding {path}")
    if not levels:
        return []
    active = np.concatenate(levels) > 10 ** (silence_db / 20)
    spans, start = [], None
    for k, a in enumerate(active):
        if a and start is None:
            start = k
        elif not a and start is not None:
            spans.append([start * SPEECH_FRAME_S, k * SPEECH_FRAME_S])
            start = None
    if start is not None:
        spans.append([start * SPEECH_FRAME_S, len(active) * SPEECH_FRAME_S])
    merged = []
    for s in spans:
        if merged and s[0] - merged[-1][1] < bridge_s:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    return [(a, b) for a, b in merged]


def spans_from_words(words, bridge_s=0.3) -> list:
    """Speech spans from word timings [{"start":..,"end":..}] (seconds); gaps < bridge_s are bridged."""
    iv = sorted((float(w["start"]), float(w["end"])) for w in words
                if isinstance(w, dict) and "start" in w and "end" in w and str(w.get("text", "x")).strip())
    merged = []
    for a, b in iv:
        if merged and a - merged[-1][1] < bridge_s:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return [(a, b) for a, b in merged]


def _speech_fraction(spans, t0, t1) -> float:
    return sum(max(0.0, min(b, t1) - max(a, t0)) for a, b in spans) / (t1 - t0)


def speech_windows(series, spans, min_speech_fraction=0.5) -> list:
    """The (t, lufs) reports of `series` whose 3 s window holds at least `min_speech_fraction` of speech."""
    return [(t, s) for t, s in series if _speech_fraction(spans, t - WINDOW_S, t) >= min_speech_fraction]


def _spans(narration_path, words, silence_db, bridge_s):
    return spans_from_words(words, bridge_s) if words else speech_spans(narration_path, silence_db, bridge_s)


def narration_short_term(narration_path, min_lufs, words=None, silence_db=-45.0, bridge_s=0.3,
                         min_speech_fraction=0.5) -> dict:
    """Short-term loudness of the narration stem over its speech windows: minimum, timestamps (window end, s) below
    `min_lufs`, pass when there is at least one speech window and none is below. No speech window -> not_run."""
    min_lufs = check_threshold("min_short_term", min_lufs)
    check_window_params(silence_db, bridge_s, min_speech_fraction)
    series = short_term_series(narration_path)
    spans = _spans(narration_path, words, silence_db, bridge_s)
    win = speech_windows(series, spans, min_speech_fraction)
    base = {"threshold_min_lufs": min_lufs, "speech_source": "word_timings" if words else f"silence_threshold_{silence_db}dBFS",
            "windows_total": len(series), "speech_windows": len(win), "min_speech_fraction": min_speech_fraction}
    if not win:
        return {**base, "status": "not_run", "reason": "no 3 s window with speech (stem shorter than 3 s, or silent)"}
    below = [round(t, 1) for t, s in win if s < min_lufs]
    return {**base, "status": "fail" if below else "pass", "min_lufs": min(s for _, s in win),
            "below_floor_at_s": below}


def music_under_speech(narration_path, music_path, min_margin_lu, words=None, silence_db=-45.0, bridge_s=0.3,
                       min_speech_fraction=0.5) -> dict:
    """Over the narration's speech windows, margin = narration short-term minus music short-term (LU). Returns the
    minimum margin, the timestamps (window end, s) where it is below `min_margin_lu`, pass/fail. A music reading below
    ebur128's -70 floor is clamped to -70, which can only understate the margin."""
    min_margin_lu = check_threshold("min_margin", min_margin_lu)
    check_window_params(silence_db, bridge_s, min_speech_fraction)
    nar = {round(t / STEP_S): (t, s) for t, s in short_term_series(narration_path)}
    mus = {round(t / STEP_S): s for t, s in short_term_series(music_path)}
    spans = _spans(narration_path, words, silence_db, bridge_s)
    win = [(t, s, mus[k]) for k, (t, s) in sorted(nar.items()) if k in mus
           and _speech_fraction(spans, t - WINDOW_S, t) >= min_speech_fraction]
    base = {"threshold_min_margin_lu": min_margin_lu, "speech_windows": len(win), "min_speech_fraction": min_speech_fraction,
            "speech_source": "word_timings" if words else f"silence_threshold_{silence_db}dBFS"}
    if not win:
        return {**base, "status": "not_run", "reason": "no 3 s window with speech in both stems"}
    margins = [(t, n - m) for t, n, m in win]
    below = [round(t, 1) for t, g in margins if g < min_margin_lu]
    return {**base, "status": "fail" if below else "pass", "min_margin_lu": min(g for _, g in margins),
            "below_margin_at_s": below}


def master_loudness(master_path, target, tolerance, max_true_peak) -> dict:
    """R-C2 master figures from mix.measure: integrated loudness within target +/- tolerance, true peak <= max."""
    target = check_threshold("integrated_target", target)
    tolerance = check_threshold("integrated_tolerance", tolerance)
    max_true_peak = check_threshold("max_true_peak", max_true_peak)
    got = mix.measure(master_path)
    ok = abs(got["lufs"] - target) <= tolerance and got["true_peak"] <= max_true_peak
    return {"status": "pass" if ok else "fail", "integrated_lufs": got["lufs"], "true_peak_dbtp": got["true_peak"],
            "lra_lu": got["lra"], "threshold_integrated_target": target, "threshold_integrated_tolerance": tolerance,
            "threshold_max_true_peak": max_true_peak}


# ------------------------------------------------------------------ all checks, report
def sha256_of(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_transcript(path):
    """A transcript file: JSON list of {"text": ...} word objects (timings kept) or plain text. -> (hypothesis, words|None)."""
    raw = Path(path).read_text(encoding="utf-8")
    if Path(path).suffix.lower() == ".json" or raw.lstrip()[:1] in "[{":
        data = json.loads(raw)
        if isinstance(data, dict):
            data = data.get("words", data.get("transcript"))
        if not isinstance(data, list):
            raise ValueError("a JSON transcript must be a list of {\"text\": ...} word objects")
        return data, [w for w in data if isinstance(w, dict)]
    return raw, None


def run_audio_checks(master=None, narration=None, music=None, script=None, transcript=None, thresholds=None,
                     use_word_timings=False, silence_db=-45.0, bridge_s=0.3, min_speech_fraction=0.5) -> dict:
    """All contract audio checks for a title. Missing input -> that check is "not_run" with the reason. A threshold
    needed by a check that can run but absent from `thresholds` raises ValueError naming it."""
    th = {k: (None if v is None else check_threshold(k, v)) for k, v in dict(thresholds or {}).items()
          if k in _THRESHOLD_RANGES}
    unknown = sorted(set(thresholds or {}) - set(_THRESHOLD_RANGES))
    if unknown:
        raise ValueError(f"unknown threshold name(s): {', '.join(unknown)}")
    check_window_params(silence_db, bridge_s, min_speech_fraction)
    inputs = {k: v for k, v in (("master", master), ("narration", narration), ("music", music), ("script", script),
                                 ("transcript", transcript)) if v}
    missing = {k: str(v) for k, v in inputs.items() if not Path(v).is_file()}
    need = {"word_error_rate": (("script", "transcript"), ("max_wer",)),
            "master_loudness": (("master",), ("integrated_target", "integrated_tolerance", "max_true_peak")),
            "narration_short_term": (("narration",), ("min_short_term",)),
            "music_under_speech": (("narration", "music"), ("min_margin",))}
    words = None
    if use_word_timings and "transcript" in inputs and "transcript" not in missing:
        try:
            words = load_transcript(transcript)[1]
        except (ValueError, OSError):
            words = None
    checks = {}
    for name, (ins, keys) in need.items():
        absent = [i for i in ins if i not in inputs]
        gone = [i for i in ins if i in missing]
        if absent or gone:
            why = ([f"no input given for {', '.join(absent)}"] if absent else []) + \
                  ([f"file not found: {', '.join(missing[i] for i in gone)}"] if gone else [])
            checks[name] = {"status": "not_run", "reason": "; ".join(why)}
            continue
        lacking = [k for k in keys if th.get(k) is None]
        if lacking:
            raise ValueError(f"the {name} check needs threshold(s) {', '.join(lacking)}: give them as options or --contract")
        try:
            if name == "word_error_rate":
                hyp = load_transcript(transcript)[0]
                r = word_error_rate(Path(script).read_text(encoding="utf-8"), hyp)
                r["threshold_max_wer"] = th["max_wer"]
                r["status"] = "pass" if r["rate"] <= th["max_wer"] else "fail"   # rate is a ratio of integers: never NaN
                checks[name] = r
            elif name == "master_loudness":
                checks[name] = master_loudness(master, th["integrated_target"], th["integrated_tolerance"], th["max_true_peak"])
            elif name == "narration_short_term":
                checks[name] = narration_short_term(narration, th["min_short_term"], words, silence_db, bridge_s, min_speech_fraction)
            else:
                checks[name] = music_under_speech(narration, music, th["min_margin"], words, silence_db, bridge_s, min_speech_fraction)
        except (subprocess.CalledProcessError, RuntimeError, ValueError, OSError) as e:
            checks[name] = {"status": "not_run", "reason": f"could not be measured: {type(e).__name__}: {str(e)[-200:]}"}
    statuses = [c["status"] for c in checks.values()]
    overall = "fail" if "fail" in statuses else ("incomplete" if "not_run" in statuses else "pass")
    return {"judged_by": JUDGED_BY, "contract_requirements": {"word_error_rate": "R-C1", "master_loudness": "R-C2",
                                                              "narration_short_term": "R-C2", "music_under_speech": "R-C3"},
            "inputs": {k: {"path": str(v), "sha256": None if k in missing else sha256_of(v)} for k, v in inputs.items()},
            "thresholds": {k: th.get(k) for k in THRESHOLD_KEYS},
            "window_parameters": {"silence_db": silence_db, "bridge_s": bridge_s, "min_speech_fraction": min_speech_fraction,
                                  "speech_from": "word timings" if words else "detected in the narration stem"},
            "checks": checks, "overall": overall,
            "ran": sum(s != "not_run" for s in statuses), "failed": statuses.count("fail"),
            "not_run": statuses.count("not_run")}


def exit_code(report, allow_missing=False) -> int:
    """0 only when at least one check ran, every check that ran passed and (unless allowed) none was not_run."""
    if report["failed"] or not report["ran"]:
        return 1
    return 0 if (allow_missing or not report["not_run"]) else 1


# ------------------------------------------------------------------ contract thresholds
def thresholds_from_contract(path) -> dict:
    """Figures parsed from R-C1..R-C3 'threshold' strings of a contract JSON. Only a figure that matches exactly once is
    taken; the others are left out (the caller then needs them as explicit options)."""
    reqs = {r.get("id"): str(r.get("threshold", "")) for r in json.loads(Path(path).read_text(encoding="utf-8")).get("requirements", [])}

    def one(rid, pattern, cast):
        found = re.findall(pattern, reqs.get(rid, ""), flags=re.I)
        return cast(found[0]) if len(found) == 1 else None

    t = {"max_wer": one("R-C1", r"no more than (\d+(?:\.\d+)?) per cent", lambda s: float(s) / 100),
         "integrated_target": one("R-C2", r"integrated (-?\d+(?:\.\d+)?) LUFS", float),
         "integrated_tolerance": one("R-C2", r"integrated -?\d+(?:\.\d+)? LUFS \+/- (\d+(?:\.\d+)?)", float),
         "max_true_peak": one("R-C2", r"true peak no higher than (-?\d+(?:\.\d+)?) dBTP", float),
         "min_short_term": one("R-C2", r"short-term no lower than (-?\d+(?:\.\d+)?) LUFS", float),
         "min_margin": one("R-C3", r"at least (\d+(?:\.\d+)?) LU below", float)}
    return {k: v for k, v in t.items() if v is not None}


# ------------------------------------------------------------------ CLI
def add_parsers(sub) -> None:
    s = sub.add_parser("audio-check", help="contract audio checks R-C1..R-C3 by measurement: word error rate against a "
                                           "supplied transcript, master loudness, narration short-term floor, music margin "
                                           "under speech (never transcribes; writes only --out)")
    for f, h in (("master", "the final mix"), ("narration", "the narration stem"), ("music", "the music (and effects) stem"),
                 ("script", "the reference script text"),
                 ("transcript", "a transcript text file, or JSON list of {\"text\": ...} word objects; supplied, never made here"),
                 ("contract", "contract JSON: thresholds are read from its R-C1..R-C3 'threshold' text when unambiguous"),
                 ("out", "write the JSON report here")):
        s.add_argument(f"--{f}", help=h)
    for f, h in (("max-wer", "R-C1 word error rate ceiling as a fraction (0.03 = 3 per cent)"),
                 ("integrated-target", "R-C2 integrated LUFS target"), ("integrated-tolerance", "R-C2 +/- LU around it"),
                 ("max-true-peak", "R-C2 true peak ceiling, dBTP"), ("min-short-term", "R-C2 narration short-term floor, LUFS"),
                 ("min-margin", "R-C3 least LU the music sits under the narration")):
        s.add_argument(f"--{f}", type=float, help=h + " (overrides --contract)")
    s.add_argument("--min-speech-fraction", type=float, default=0.5,
                   help="share of a 3 s window that must be speech for it to count (default 0.5; 1.0 = fully speech only)")
    s.add_argument("--silence-db", type=float, default=-45.0,
                   help="level under which the narration stem counts as silence when speech is detected (default -45)")
    s.add_argument("--bridge-s", type=float, default=0.3,
                   help="gaps between speech spans up to this many seconds are bridged (default 0.3)")
    s.add_argument("--words-timing", action="store_true", help="take speech windows from the transcript's word start/end "
                                                              "times instead of detecting them in the narration stem")
    s.add_argument("--allow-missing", action="store_true", help="exit 0 although a check is not_run (the report still says so)")


def cmd(args) -> int:
    th = {}
    if args.contract:
        th = thresholds_from_contract(args.contract)
    for k in THRESHOLD_KEYS:
        v = getattr(args, k)
        if v is not None:
            th[k] = v
    try:
        report = run_audio_checks(args.master, args.narration, args.music, args.script, args.transcript, th,
                                  use_word_timings=args.words_timing, silence_db=args.silence_db,
                                  bridge_s=args.bridge_s, min_speech_fraction=args.min_speech_fraction)
    except ValueError as e:
        print(f"STOP: {e}")
        print("Next: pass the named option(s) as finite numbers inside their range (e.g. --min-margin 12), or --contract "
              "<contract.json> whose R-C1..R-C3 threshold text states them exactly once, then rerun")
        return 2
    text = json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
    for name, c in report["checks"].items():
        figure = {k: c[k] for k in ("rate", "integrated_lufs", "true_peak_dbtp", "min_lufs", "min_margin_lu", "reason") if k in c}
        print(f"{name}: {c['status']} {json.dumps(figure, ensure_ascii=False)}")
    rc = exit_code(report, args.allow_missing)
    print(f"overall: {report['overall']} (judged_by {JUDGED_BY}; {report['ran']} ran, {report['failed']} failed, "
          f"{report['not_run']} not run)" + (f"; report {args.out}" if args.out else ""))
    if rc:
        print("Next: " + ("fix the failing measurement at the times listed in the report, then rerun"
                          if report["failed"] else "supply the missing input(s) named under not_run, or rerun with --allow-missing "
                          "to accept a partial report (the report still says not_run)"))
    else:
        print("Next: record the report beside the measurement record; the owner's listen and the contract's other tests still apply")
    return rc
