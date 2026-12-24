"""Narration redo gate: flags robotic, monotone or flawed TTS takes so only the failures are regenerated.

`profile(takes)` takes the book's running medians (pitch, rate, brightness, spectral-jump rate, click
rate); `check(take, expected_s, prof, prev_tail)` measures one take and returns
{"pass", "failures", "metrics"}. A profile-relative check is skipped when `prof` lacks its key (the
first take of a book). numpy only; the pitch tracker is the YIN tracker of the 26 Nov voice review.

Approximations, stated: pitch spread is the 10th-90th percentile range of voiced frames in semitones
about the take's median; monotone windows are non-overlapping 2 s windows with >= 60 voiced frames;
`join` compares RMS-based loudness of the speech frames (a LU approximation, not BS.1770 gating) and
median pitch of the last ~2 s of `prev_tail` against the first ~2 s of the take; true peak is the
maximum of a 4x FFT-oversampled signal; the jump-rate profile has a floor of JUMP_FLOOR per speech
second so a jump-free profile does not fail every later take.

Word check (`words`): the character error rate of a Whisper transcript of the take against the book's
untagged source text, both normalised (see `normalise`). The transcript comes from the Colab cell
templates/words_cell.py.txt; this module only compares text. Threshold: the median CER of the book's
accepted takes (profile key words_cer_median, from at least WORDS_MIN_TAKES takes) plus WORDS_MARGIN.
"Accepted" means a take that passed every check with its words checked (see `accepted_cers`). Before that
median exists the absolute WORDS_CEILING is uncalibrated, so exceeding it is only a WARNING (result
"warnings": ["words"], metrics.words.provisional true), never a redo. With no transcript or no source the
check is NOT RUN: recorded as such (metrics.words.run false, "not_run": ["words"]) and the result's
`pass` is None, never True.

Uncalibrated absolute limits (owner ruling, final review I4): pitch_spread, monotone, no_breath, tail and clicks
are fixed numbers from the 26 Nov review that no accepted v4 take has calibrated yet (the owner-endorsed scene 14
v4 take runs 9.012 s without a pause in a clause the book prints without one). Until the profile carries a
calibrated limit for a code (profile key "calibrated_limits": {code: limit}, written only after listening to
accepted v4 takes), exceeding it is a WARNING with the measured value and the limit ("warnings" and
"warning_values"), never a redo, exactly like the words check's provisional ceiling. digital_zero and true_peak
(signal facts) and the profile-relative checks stay redos.

Engines. Every limit above is Parler's and `check(..., engine="parler")` (the default) applies them exactly. ElevenLabs
v3 emotion tags move pitch and brightness by design (the 74 real takes of the calibration title: median pitch deviation 1.0 st, max 4.45;
brightness up to 7 dB; provenance in references/calibration/voicecheck-limits.json), so `engine="elevenlabs"` splits the checks (owner ruling 2 Dec 2026, evidence in ELEVEN_LIMITS):
- BLOCKS (failures, the redo gate) only what no listener forgives: a wrong voice (pitch_median beyond
  ELEVEN_LIMITS["pitch_gross_st"]), clipping, a dropout (digital_zero), truncation or a runaway (duration far from the
  characters' expected seconds), silent audio (silent) and unreadable audio (corrupt).
- FLAGS (never a redo): pitch_median and brightness beyond Parler's numbers, jumps, join loudness/pitch. `result["flags"]`
  is a list of {code, t_s, value}: t_s is seconds into the take (the 1 s window that deviates most; the first jump; 0.0
  for a join), value the deviation (st, dB, jumps per s, LU or st). The owner's full listen is the gate and the mix
  normalises loudness. A take with no voiced frame that has speech-level audio (a whisper) is a pitch_median flag with
  value None. pitch_spread, monotone, no_breath, tail and clicks stay uncalibrated warnings as above.
"""
import functools
import hashlib
import json
import subprocess
import unicodedata
from pathlib import Path

import numpy as np

from .retime import SR, detect_pauses, read

HOP = 0.010
WIN = 0.025
NFFT = 2048
MIN_VOICED_WIN = 60          # voiced 10 ms frames needed in a 2 s window to judge it
CALIBRATION = Path(__file__).resolve().parents[2] / "references" / "calibration" / "voicecheck-limits.json"
_LIMITS_SCHEMA = "eav.voicecheck-limits/1"
_LIMIT_KEYS = ("duration_pct", "pitch_median_st", "pitch_spread_st", "monotone_st", "monotone_frac", "max_run_s",
               "pause_s", "tail_db", "brightness_db", "jump_ratio", "clicks_per_s", "zero_run_s", "join_lu", "join_st",
               "true_peak_db")
_ELEVEN_KEYS = ("pitch_gross_st", "duration_long_ratio", "duration_long_s", "duration_short_ratio", "duration_short_s",
                "zero_run_s", "clip_level", "clip_samples", "silent_level_db", "silent_speech_s")


def load_limits(path=CALIBRATION) -> dict:
    """The calibrated limits of the voice gate, read from the calibration file (eav.voicecheck-limits/1) and checked:
    every key present and numeric, the schema named; a bad file is an error naming it."""
    def bad(why):
        raise ValueError(f"{path} is not a valid {_LIMITS_SCHEMA} calibration file: {why}")
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"cannot read the voicecheck calibration {path} ({e})") from e
    if not isinstance(doc, dict) or doc.get("schema") != _LIMITS_SCHEMA:
        bad(f"schema must be {_LIMITS_SCHEMA!r}")

    def num(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    for group, keys in (("limits", _LIMIT_KEYS), ("eleven_limits", _ELEVEN_KEYS)):
        g = doc.get(group)
        if not isinstance(g, dict) or set(g) != set(keys) or not all(num(g[k]) for k in keys):
            bad(f"{group!r} must hold exactly the numbers {', '.join(keys)}")
    for k in ("words_margin", "words_ceiling", "words_min_takes", "jump_floor"):
        if not num(doc.get(k)):
            bad(f"{k!r} must be a number")
    return doc


_CAL = load_limits()
LIMITS = _CAL["limits"].copy()
# a jump-free profile (rate 0) would make "1.5x the profile" fail every later take: JUMP_FLOOR is the floor
JUMP_FLOOR = _CAL["jump_floor"]
CODES = ("duration", "pitch_median", "pitch_spread", "monotone", "no_breath", "tail", "brightness", "jumps",
         "clicks", "digital_zero", "join", "true_peak", "words", "clipping", "silent", "corrupt")
ENGINES = ("parler", "elevenlabs")
# ElevenLabs hard blocks (pitch_gross_st, duration_*, zero_run_s, clip_*, silent_*): the calibration file's
# eleven_limits, with the distribution and margins they were chosen from in its provenance.
ELEVEN_LIMITS = _CAL["eleven_limits"].copy()
FLAG_WIN, FLAG_MIN_VOICED = 100, 20   # a flag is timed at the 1 s window (half overlap) that deviates most
# Word check: CER is the Whisper-vs-source edit distance over normalised characters / source length (the limits and
# their provenance are in the calibration file).
WORDS_MARGIN = _CAL["words_margin"]
WORDS_CEILING = _CAL["words_ceiling"]
WORDS_MIN_TAKES = _CAL["words_min_takes"]
TRANSCRIPT_SCHEMA = "earnalism.audiovisual-transcripts.v1"
# code -> (LIMITS key, metrics key, "max" when a measured value above the limit fails, "min" when below)
PROVISIONAL = {"pitch_spread": ("pitch_spread_st", "pitch_spread_st", "min"),
               "monotone": ("monotone_frac", "monotone_frac", "max"),
               "no_breath": ("max_run_s", "max_run_s", "max"),
               "tail": ("tail_db", "tail_dbfs", "max"),
               "clicks": ("clicks_per_s", "click_rate", "max")}


class _DigitMap:
    """str.translate table: every Unicode decimal digit (category Nd) to its ASCII digit; ASCII and every other
    character stay as they are (Bengali digits map exactly as before)."""

    @staticmethod
    @functools.lru_cache(maxsize=None)
    def _one(cp):
        c = chr(cp)
        if cp < 0x80 or unicodedata.category(c) != "Nd":
            return None
        return ord(str(unicodedata.decimal(c)))

    def __getitem__(self, cp):
        v = self._one(cp)
        if v is None:
            raise LookupError(cp)
        return v


_DIGITS = _DigitMap()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def normalise(text: str) -> str:
    """NFC, lower case, every Unicode decimal digit (Bengali, Devanagari, ...) to ASCII, ZWNJ/ZWJ and every punctuation mark (। ॥ quotes, dashes)
    removed, whitespace collapsed to single spaces. Whisper and the book disagree on these, not on words."""
    t = unicodedata.normalize("NFC", str(text)).lower().translate(_DIGITS)
    t = "".join(" " if c.isspace() else c for c in t if c not in "\u200c\u200d" and not unicodedata.category(c).startswith("P"))
    return " ".join(t.split())


def cer(reference: str, hypothesis: str) -> float:
    """Character error rate of the normalised texts: Levenshtein distance / reference length (an empty
    reference is 0.0 against an empty hypothesis, else 1.0)."""
    a, b = normalise(reference), normalise(hypothesis)
    if not a:
        return 0.0 if not b else 1.0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1] / len(a)


def with_words(prof: dict, cers: dict) -> dict:
    """The profile with the accepted takes' CERs merged in ({take stem: cer}) and the median/count rebuilt
    from all of them (a redo's newly accepted take replaces its stem's earlier entry)."""
    merged = {**prof.get("words_cers", {}), **cers}
    out = dict(prof)
    if merged:
        out.update(words_cers=merged, words_cer_median=float(np.median(list(merged.values()))),
                   words_cer_n=len(merged))
    return out


def accepted_cers(results: dict) -> dict:
    """{stem: cer} of the results that pass every check with the words actually checked and within the
    limit: no failure, no `words` warning, word check run. Only these may feed the profile median."""
    return {k: r["metrics"]["words"]["cer"] for k, r in results.items()
            if not r["failures"] and "words" not in r.get("warnings", []) and r["metrics"]["words"]["run"]}


def words_threshold(prof: dict) -> tuple[float, bool]:
    """(CER limit, provisional): accepted-take median + WORDS_MARGIN, or the ceiling before enough takes."""
    if "words_cer_median" in prof and prof.get("words_cer_n", 0) >= WORDS_MIN_TAKES:
        return float(prof["words_cer_median"]) + WORDS_MARGIN, False
    return WORDS_CEILING, True


def _frames(x: np.ndarray, win: int, hop: int) -> np.ndarray:
    n = 1 + max(0, (len(x) - win) // hop)
    return x[np.arange(win)[None, :] + hop * np.arange(n)[:, None]]


def yin(x: np.ndarray, sr: int = SR, fmin=65, fmax=400, hop=HOP, win=0.040, thr=0.15):
    """Per-10 ms (f0 Hz or nan, confidence). Works at 16 kHz for speed."""
    k = sr // 16000
    x16 = x[:len(x) // k * k].reshape(-1, k).mean(1)
    s = sr // k
    W, H = int(win * s), int(hop * s)
    tmax, tmin = int(s / fmin), int(s / fmax)
    F = _frames(x16, W + tmax + 2, H) if len(x16) >= W + tmax + 2 else np.zeros((0, W + tmax + 2))
    f0 = np.full(len(F), np.nan)
    conf = np.zeros(len(F))
    N = 1 << int(np.ceil(np.log2(2 * F.shape[1])))
    for i, fr in enumerate(F):
        a = fr[:W]
        if np.sqrt(np.mean(a ** 2)) < 1e-3:
            continue
        cs = np.cumsum(np.concatenate([[0], fr ** 2]))
        cc = np.fft.irfft(np.conj(np.fft.rfft(a, N)) * np.fft.rfft(fr, N), N)[:tmax + 1]
        d = np.sum(a ** 2) + cs[np.arange(tmax + 1) + W] - cs[np.arange(tmax + 1)] - 2 * cc
        d[0] = 0
        cm = np.ones_like(d)
        cm[1:] = d[1:] * np.arange(1, tmax + 1) / np.maximum(np.cumsum(d[1:]), 1e-12)
        cand = np.where(cm[tmin:] < thr)[0]
        if len(cand) == 0:
            continue
        t = cand[0] + tmin
        while t + 1 <= tmax and cm[t + 1] < cm[t]:
            t += 1
        off = 0.0
        if 1 <= t < tmax:
            den = cm[t - 1] - 2 * cm[t] + cm[t + 1]
            off = 0.5 * (cm[t - 1] - cm[t + 1]) / den if den != 0 else 0.0
        f0[i] = s / (t + off)
        conf[i] = 1 - cm[t]
    return f0, conf


def _runs(m: np.ndarray) -> list[tuple[int, int]]:
    d = np.diff(np.concatenate([[0], m.astype(np.int8), [0]]))
    return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))


def _spectral(x: np.ndarray):
    """Per 10 ms frame: rms dB, 4-8 kHz/0.1-4 kHz energy ratio (dB), 0.3-2.5 kHz envelope (dB), spectral
    flux (log spectrum). Chunked so a chapter-length take stays small."""
    win, hop = int(WIN * SR), int(HOP * SR)
    n = 1 + max(0, (len(x) - win) // hop)
    hann = np.hanning(win)
    fr = np.fft.rfftfreq(NFFT, 1 / SR)
    lo_m, hf_m, bd_m = (fr > 100) & (fr < 4000), (fr > 4000) & (fr < 8000), (fr > 300) & (fr < 2500)
    rms, ratio, band, flux = (np.zeros(n) for _ in range(4))
    prev = None
    for a in range(0, n, 1500):
        b = min(n, a + 1500)
        F = _frames(x[a * hop:(b - 1) * hop + win], win, hop) * hann
        sp = np.abs(np.fft.rfft(F, NFFT)) + 1e-10
        rms[a:b] = 10 * np.log10(np.mean(F ** 2, 1) + 1e-12)
        ratio[a:b] = 10 * np.log10((np.sum(sp[:, hf_m] ** 2, 1) + 1e-12) / (np.sum(sp[:, lo_m] ** 2, 1) + 1e-12))
        band[a:b] = 10 * np.log10(np.sum(sp[:, bd_m] ** 2, 1))
        ls = np.log(sp).astype(np.float32)
        ext = ls if prev is None else np.vstack([prev, ls])
        d = np.sqrt(np.mean(np.diff(ext, axis=0) ** 2, 1))
        flux[a + (1 if prev is None else 0):b] = d
        prev = ls[-1:]
    return rms, ratio, band, flux


def _speech_mask(rms: np.ndarray) -> np.ndarray:
    m = rms > np.percentile(rms, 95) - 35
    for a, b in _runs(~m):
        if b - a < 8 and a > 0:
            m[a:b] = True
    for a, b in _runs(m):
        if b - a < 5:
            m[a:b] = False
    return m


def _true_peak_db(x: np.ndarray) -> float:
    if len(x) == 0:
        return -120.0
    blk, pad = SR, int(0.01 * SR)   # 1 s blocks with 10 ms context each side: bounded memory, no wrap at joins
    peak = 0.0
    for a in range(0, len(x), blk):
        seg = x[max(0, a - pad):a + blk + pad].astype(np.float64)
        up = np.fft.irfft(np.fft.rfft(seg), 4 * len(seg)) * 4
        lo = 4 * (a - max(0, a - pad))
        peak = max(peak, float(np.max(np.abs(up[lo:lo + 4 * min(blk, len(x) - a)]))))
    return float(20 * np.log10(max(peak, 1e-12)))


def _zero_run_s(x: np.ndarray) -> float:
    z = np.concatenate([[0], (np.abs(x) < 1e-9).astype(np.int8), [0]])
    d = np.diff(z)
    s, e = np.where(d == 1)[0], np.where(d == -1)[0]
    return float(np.max(e - s)) / SR if len(s) else 0.0


def _clicks(x: np.ndarray) -> int:
    if len(x) < 400:
        return 0
    blk, pad = 10 * SR, 400   # 10 s blocks with context, so the local-RMS window never sees a block edge
    parts = []
    for a in range(0, len(x) - 2, blk):
        lo = max(0, a - pad)
        hpd = np.diff(x[lo:a + blk + pad].astype(np.float64), 2)
        lr = np.sqrt(np.convolve(hpd ** 2, np.ones(320) / 320, "same")) + 1e-6
        hit = np.where(np.abs(hpd) / lr > 9)[0] + lo
        parts.append(hit[(hit >= a) & (hit < a + blk)])
    idx = np.concatenate(parts) if parts else np.zeros(0, int)
    n, last = 0, -10 ** 9
    for c in idx:
        if c - last > 0.02 * SR:
            n += 1
        last = c
    return n


def _pitch(x: np.ndarray):
    """(st vs median, voiced mask, median Hz); octave errors beyond 10 st dropped."""
    f0, _ = yin(x)
    ok = ~np.isnan(f0)
    if not ok.any():
        return np.full(len(f0), np.nan), ok, None
    med = float(np.median(f0[ok]))
    st = 12 * np.log2(f0 / med)
    st[np.abs(st) > 10] = np.nan
    return st, ~np.isnan(st), med


def measure(path: Path, detail: bool = False) -> dict:
    """All per-take measurements the gate and profile use. With `detail` (the ElevenLabs engine) the result also holds
    clipped_samples, level_dbfs (95th percentile frame level) and `_series`, the per-frame arrays the flags are timed
    from (pop it before the result is written); the Parler measurements are the same with or without it."""
    x = read(path)
    dur = len(x) / SR
    clipped = int(np.sum(np.abs(x) >= ELEVEN_LIMITS["clip_level"])) if detail else 0
    if len(x) < int(0.2 * SR):
        out = {"duration_s": dur, "empty": True, "true_peak_dbfs": _true_peak_db(x),
               "zero_run_s": _zero_run_s(x), "tail_dbfs": -120.0}
        if detail:
            out.update(clipped_samples=clipped, level_dbfs=-120.0, speech_s=0.0, _series={})
        return out
    rms, ratio, band, flux = _spectral(x)
    m = _speech_mask(rms)
    n = len(rms)
    st, voiced, med = _pitch(x)
    k = min(n, len(st))
    vm = voiced[:k] & m[:k]
    sv = st[:k][vm]
    spread = float(np.percentile(sv, 90) - np.percentile(sv, 10)) if len(sv) >= 5 else 0.0
    wins = []
    for a in range(0, k - 199, 200):
        seg = st[a:a + 200]
        seg = seg[~np.isnan(seg)]
        if len(seg) >= MIN_VOICED_WIN:
            wins.append(float(np.percentile(seg, 90) - np.percentile(seg, 10)))
    mono_frac = float(np.mean([w < LIMITS["monotone_st"] for w in wins])) if wins else 0.0
    sruns = _runs(m)
    t0, t1 = (sruns[0][0] * HOP, sruns[-1][1] * HOP) if sruns else (0.0, dur)
    speech_s = max(float(m.sum()) * HOP, 1e-3)
    # run without a pause: speech start/end and every pause of >= 0.15 s (ffmpeg silencedetect)
    pauses = [(a, b) for a, b in detect_pauses(path, -38, LIMITS["pause_s"]) if t0 < a and b < t1]
    edges = [t0] + [v for p in pauses for v in p] + [t1]
    max_run = max(edges[i + 1] - edges[i] for i in range(0, len(edges), 2))
    # syllable nuclei: peaks of the smoothed 0.3-2.5 kHz envelope inside speech
    kern = np.hanning(7) / np.hanning(7).sum()
    bes = np.convolve(band, kern, "same")
    ref = np.percentile(rms, 95)
    nuclei, last = 0, -100
    for i in range(2, n - 2):
        if m[i] and bes[i] >= bes[i - 1] and bes[i] > bes[i + 1] and bes[i] > ref - 25:
            if bes[i] - bes[max(0, i - 12):i].min() >= 2 and bes[i] - bes[i + 1:i + 13].min() >= 2 and i - last >= 9:
                nuclei, last = nuclei + 1, i
    # spectral jumps: flux outliers inside speech with no level change (not an onset)
    fm = flux[m]
    med_f = np.median(fm) if len(fm) else 0.0
    mad = max(1.4826 * (np.median(np.abs(fm - med_f)) if len(fm) else 0.0), 0.1)
    z = (flux - med_f) / mad
    jump_at = [i for i in range(2, n - 2) if m[i - 2] and m[i + 2] and z[i] > 6 and abs(rms[i] - rms[i - 1]) < 4]
    jumps = len(jump_at)
    res = {
        "duration_s": dur, "speech_s": speech_s, "empty": False,
        "pitch_median_hz": med, "pitch_spread_st": spread, "monotone_frac": mono_frac, "monotone_windows": len(wins),
        "max_run_s": max_run, "rate": nuclei / speech_s,
        "tail_dbfs": float(20 * np.log10(max(float(np.sqrt(np.mean(x[-int(0.05 * SR):] ** 2))), 1e-12))),
        "brightness_db": float(np.median(ratio[m])) if m.any() else None,
        "jump_rate": jumps / speech_s, "click_rate": _clicks(x) / speech_s,
        "zero_run_s": _zero_run_s(x), "true_peak_dbfs": _true_peak_db(x),
    }
    if detail:
        res.update(clipped_samples=clipped, level_dbfs=float(np.percentile(rms, 95)),
                   _series={"st": st[:k], "voiced": vm, "ratio": ratio, "speech": m,
                            "jumps_s": [round(float(i) * HOP, 3) for i in jump_at]})
    return res


def profile(takes: list[Path]) -> dict:
    """The book's running medians over the takes (keys with no measurable value are left out). The word-check median is
    not measured here: it comes from takes AFTER they are checked (`with_words`)."""
    ms = [measure(Path(t)) for t in takes]
    prof = {}
    for key in ("pitch_median_hz", "rate", "brightness_db", "jump_rate", "click_rate"):
        v = [m[key] for m in ms if m.get(key) is not None]
        if v:
            prof[key] = float(np.median(v))
    return prof


def _edge(path: Path, tail: bool):
    """(loudness dB of speech frames, median Hz or None) of the last/first ~2 s of speech of a take."""
    x = read(path)
    rms, *_ = _spectral(x) if len(x) >= int(WIN * SR) else (np.zeros(0),)
    m = _speech_mask(rms) if len(rms) else np.zeros(0, bool)
    runs = _runs(m)
    if not runs:
        return None, None
    a, b = runs[0][0] * int(HOP * SR), runs[-1][1] * int(HOP * SR)
    seg = x[max(a, b - 2 * SR):b] if tail else x[a:a + 2 * SR]
    r, *_ = _spectral(seg) if len(seg) >= int(WIN * SR) else (np.zeros(0),)
    sm = r > np.percentile(r, 95) - 35 if len(r) else np.zeros(0, bool)
    loud = float(10 * np.log10(np.mean(10 ** (r[sm] / 10)))) if sm.any() else None
    _, _, med = _pitch(seg)
    return loud, med


def _worst_window(dev: np.ndarray, ok: np.ndarray) -> float:
    """Start (s) of the 1 s window (half overlap, >= FLAG_MIN_VOICED usable frames) whose median |deviation| is the
    largest: where the owner should listen for a flag; 0.0 when no window has enough frames."""
    best, at = -1.0, 0.0
    for a in range(0, max(1, len(dev) - FLAG_WIN + 1), FLAG_WIN // 2):
        sel = ok[a:a + FLAG_WIN]
        if sel.sum() >= FLAG_MIN_VOICED:
            v = abs(float(np.median(dev[a:a + FLAG_WIN][sel])))
            if v > best:
                best, at = v, a * HOP
    return round(at, 3)


def _far(seconds: float, expected_s: float) -> bool:
    """ElevenLabs duration block: a runaway (over 2 x expected + 4 s) or a truncation (under 0.55 x expected and at
    least 1 s short). The additive 4 s is a short line's lead-in and tag pauses (8 characters took 2.4 s)."""
    E = ELEVEN_LIMITS
    return (seconds > E["duration_long_ratio"] * expected_s + E["duration_long_s"]
            or (seconds < E["duration_short_ratio"] * expected_s and expected_s - seconds >= E["duration_short_s"]))


def check(take: Path, expected_s: float, prof: dict, prev_tail: Path | None = None,
          transcript: str | None = None, source: str | None = None, engine: str = "parler") -> dict:
    """Measure one take and list failure codes; pass is True when none fail. With a Whisper `transcript` of
    the take and the book's untagged `source` text, the CER is checked (`words`); without both the word check
    is not run: metrics.words.run is false, "not_run" lists it and `pass` is None (not True) when the
    measured checks found nothing. A CER above the provisional ceiling is a warning, not a failure.
    engine="elevenlabs": the engine-aware split of the module docstring (blocks only for a wrong voice, clipping, a
    dropout, truncation, silent or corrupt audio; the rest in the result's "flags" [{code, t_s, value}])."""
    if engine not in ENGINES:
        raise ValueError(f"engine {engine!r} is not one of {ENGINES}")
    eleven = engine == "elevenlabs"
    take = Path(take)
    if eleven:
        try:
            m = measure(take, detail=True)
        except (subprocess.CalledProcessError, ValueError, OSError):
            return {"pass": False, "failures": ["corrupt"], "flags": [], "engine": engine, "not_run": ["words"],
                    "metrics": {"words": {"run": False, "reason": "the take could not be decoded"}}}
    else:
        m = measure(take)
    series = m.pop("_series", {})
    flags: list[dict] = []
    fails: list[str] = []
    warns: list[str] = []
    values: dict = {}
    L = LIMITS
    E = ELEVEN_LIMITS
    calibrated = prof.get("calibrated_limits") if isinstance(prof.get("calibrated_limits"), dict) else {}

    def absolute(code: str) -> None:
        """An uncalibrated absolute limit warns with its measured value; a calibrated one is a redo."""
        lim_key, met_key, sense = PROVISIONAL[code]
        limit = calibrated.get(code, L[lim_key])
        v = m[met_key]
        if (v < limit) if sense == "min" else (v > limit):
            if code in calibrated:
                fails.append(code)
            else:
                warns.append(code)
                values[code] = {"measured": round(float(v), 4), "limit": limit, "calibrated": False}
    silent = eleven and (m.get("empty") or m["level_dbfs"] < E["silent_level_db"] or m["speech_s"] < E["silent_speech_s"])
    if silent:
        fails.append("silent")
    if (_far(m["duration_s"], expected_s) if eleven else abs(m["duration_s"] - expected_s) > L["duration_pct"] * expected_s):
        fails.append("duration")
    if not m.get("empty"):
        if m["pitch_median_hz"] is None:  # no voiced frame at all (noise, whisper, broken take)
            if eleven:   # a whisper has no pitch to track: the review judges it (silent audio is blocked above)
                if not silent:
                    flags.append({"code": "pitch_median", "t_s": 0.0, "value": None})
            else:
                fails.append("pitch_median")
        elif "pitch_median_hz" in prof:
            dev = float(12 * np.log2(m["pitch_median_hz"] / prof["pitch_median_hz"]))
            if eleven and abs(dev) > E["pitch_gross_st"]:
                fails.append("pitch_median")
            elif abs(dev) > L["pitch_median_st"]:
                if not eleven:
                    fails.append("pitch_median")
                elif not silent:
                    shift = float(12 * np.log2(m["pitch_median_hz"] / prof["pitch_median_hz"]))
                    flags.append({"code": "pitch_median", "t_s": _worst_window(series["st"] + shift, series["voiced"]),
                                  "value": round(dev, 2)})
        absolute("pitch_spread")
        absolute("monotone")
        absolute("no_breath")
    absolute("tail")
    if not m.get("empty"):
        if "brightness_db" in prof and m["brightness_db"] is not None and abs(m["brightness_db"] - prof["brightness_db"]) > L["brightness_db"]:
            if not eleven:
                fails.append("brightness")
            elif not silent:
                ratio, sp = series["ratio"], series["speech"]
                flags.append({"code": "brightness", "t_s": _worst_window(ratio - prof["brightness_db"], sp),
                              "value": round(float(m["brightness_db"] - prof["brightness_db"]), 2)})
        if "jump_rate" in prof and m["jump_rate"] > L["jump_ratio"] * max(prof["jump_rate"], JUMP_FLOOR):
            if not eleven:
                fails.append("jumps")
            elif not silent:
                at = series["jumps_s"]
                flags.append({"code": "jumps", "t_s": float(at[0]) if at else 0.0,
                              "value": round(float(m["jump_rate"]), 3)})
        absolute("clicks")
    if m["zero_run_s"] > (E if eleven else L)["zero_run_s"]:
        fails.append("digital_zero")
    if prev_tail is not None and not m.get("empty"):
        pl, pp = _edge(Path(prev_tail), tail=True)
        tl, tp = _edge(take, tail=False)
        join = {}
        if pl is not None and tl is not None:
            join["lu_diff"] = tl - pl
        if pp and tp:
            join["st_diff"] = float(12 * np.log2(tp / pp))
        m["join"] = join
        if abs(join.get("lu_diff", 0)) > L["join_lu"] or abs(join.get("st_diff", 0)) > L["join_st"]:
            if not eleven:
                fails.append("join")
            elif not silent:
                v = join["lu_diff"] if abs(join.get("lu_diff", 0)) > L["join_lu"] else join["st_diff"]
                flags.append({"code": "join", "t_s": 0.0, "value": round(float(v), 2)})
    if eleven:
        if m["clipped_samples"] > E["clip_samples"]:
            fails.append("clipping")
    elif m["true_peak_dbfs"] >= L["true_peak_db"]:
        fails.append("true_peak")
    not_run = []
    if transcript is not None and transcript.strip() and source is not None and source.strip():
        limit, provisional = words_threshold(prof)
        c = cer(source, transcript)
        m["words"] = {"run": True, "cer": c, "threshold": limit, "provisional": provisional,
                      "source_chars": len(normalise(source))}
        if c > limit:
            (warns if provisional else fails).append("words")
    else:
        m["words"] = {"run": False, "reason": "no Whisper transcript or no source text given"}
        not_run.append("words")
    fails.sort(key=CODES.index)
    res = {"pass": False if fails else (None if not_run else True), "failures": fails,
           "metrics": json.loads(json.dumps(m, default=float))}
    if not_run:
        res["not_run"] = not_run
    if warns:
        res["warnings"] = sorted(warns, key=CODES.index)
    if values:
        res["warning_values"] = values
    if eleven:
        res["engine"] = engine
        res["flags"] = sorted(flags, key=lambda f: (f["t_s"], CODES.index(f["code"])))
    return res
