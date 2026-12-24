"""Score accents (references/score.md): code-made accents and the bed automation of a film's music, driven by a per-film spec.
(eav/scorearc.py is the planning side, the motif and the generated cues; this module is the mixing side.)

Title independent and deterministic: numpy only, seeded noise keyed by each event's id, no model call, no clock, no sample.
Narration is never an input here except as word times and as its measured loudness per frame.

Spec (JSON):
  {"schema": "eav.score-arc/1", "seed": 1,
   "silences": [[from, to], ...],           accents are exactly zero inside
   "accents":  [{"id", "type": impact|riser|shimmer|motif|pulse, "at"|"end"|"from"+"to", "level": LUFS momentary max, ...}],
   "margin":   [[time, LU], ...],           how far under the narration's 3 s loudness the bed sits (linear between points)
   "gap_lift": {"level": LUFS momentary, "min_gap_s": 0.8, "ramp_s": 0.45},
   "fade":     [[time, dB], ...]}           an extra bed offset (closing thinning); absent = 0 dB
A time is seconds, or {"word": n, "edge": "start"|"end", "offset": s} with n counted from 1 in the film's word list.
"""
import hashlib

import numpy as np

SR = 48000
FRAME = 2400                                   # 50 ms
WIN = 60                                       # 3 s of frames
SCHEMA = "eav.score-accents/1"
TYPES = ("impact", "riser", "shimmer", "motif", "pulse")
_NAMES = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}
# BS.1770-4 K-weighting at 48 kHz: (b, a) of the shelf and of the high-pass
_K = (((1.53512485958697, -2.69169618940638, 1.19839281085285), (1.0, -1.69065929318241, 0.73248077421585)),
      ((1.0, -2.0, 1.0), (1.0, -1.99004745483398, 0.99007225036621)))


def samples(t):
    return int(np.floor(t * SR + 0.5))


def note_hz(name):
    """'D4', 'F#3', 'Bb5' in equal temperament, A4 = 440 Hz."""
    step, octave = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((_NAMES[step] - 9) / 12 + (octave - 4))


def resolve_time(t, starts, ends):
    """Seconds, or a word reference into the film's measured word times."""
    if isinstance(t, (int, float)):
        return float(t)
    i = int(t["word"]) - 1
    if not 0 <= i < len(starts):
        raise ValueError(f"word {t['word']} is outside the {len(starts)} words")
    return float((ends if t.get("edge") == "end" else starts)[i]) + float(t.get("offset", 0.0))


def resolve(spec, starts, ends):
    """A copy of the spec with every time in seconds; refuses an unknown schema, type or a repeated id."""
    if spec.get("schema") != SCHEMA:
        raise ValueError(f"not a {SCHEMA} spec")
    r = lambda t: resolve_time(t, starts, ends)
    out = dict(spec, silences=[[r(a), r(b)] for a, b in spec.get("silences", [])],
               margin=[[r(t), v] for t, v in spec["margin"]], fade=[[r(t), v] for t, v in spec.get("fade", [])], accents=[])
    seen = set()
    for e in spec.get("accents", []):
        if e["type"] not in TYPES or e["id"] in seen:
            raise ValueError(f"accent {e.get('id')}: unknown type or repeated id")
        seen.add(e["id"])
        out["accents"].append(dict(e, **{k: r(e[k]) for k in ("at", "end", "from", "to") if k in e}))
    return out


# ------------------------------------------------------------------ loudness model
def _impulse(n=9600):
    x = np.zeros(n)
    x[0] = 1.0
    for b, a in _K:
        y = np.zeros(n)
        x1 = x2 = y1 = y2 = 0.0
        for i in range(n):
            v = b[0] * x[i] + b[1] * x1 + b[2] * x2 - a[1] * y1 - a[2] * y2
            x2, x1, y2, y1 = x1, x[i], y1, v
            y[i] = v
        x = y
    return x


_IR = None


def k_weight(x):
    """K-weighted copy of a mono signal (overlap-add FFT of the filters' impulse response)."""
    global _IR
    if _IR is None:
        _IR = _impulse()
    block, size = 1 << 17, 1 << 18
    H = np.fft.rfft(_IR, size)
    out = np.zeros(len(x) + size)
    for i in range(0, len(x), block):
        out[i:i + size] += np.fft.irfft(np.fft.rfft(np.asarray(x[i:i + block], np.float64), size) * H, size)
    return out[:len(x)]


def frame_power(x):
    """K-weighted power per 50 ms frame of a stereo array, summed over the two channels."""
    n = -(-len(x) // FRAME)
    p = np.zeros(n)
    for c in range(x.shape[1]):
        v = np.zeros(n * FRAME)
        v[:len(x)] = k_weight(x[:, c]) ** 2
        p += v.reshape(n, FRAME).mean(axis=1)
    return p


def loudness(power):
    return -0.691 + 10 * np.log10(np.maximum(power, 1e-20))


def st_series(P, win=WIN):
    """3 s loudness ending at each frame; NaN before a full window."""
    c = np.concatenate([[0.0], np.cumsum(P, dtype=np.float64)])
    out = np.full(len(P), np.nan)
    out[win - 1:] = loudness((c[win:] - c[:-win]) / win)
    return out


def momentary_max(x):
    """Largest 400 ms K-weighted loudness of a short stereo sound (padded so a short one is read over 400 ms)."""
    y = np.concatenate([x, np.zeros((samples(0.4), 2), np.float32)])
    P = frame_power(y)
    c = np.concatenate([[0.0], np.cumsum(P)])
    return float(loudness((c[8:] - c[:-8]).max() / 8))


# ------------------------------------------------------------------ synthesis
def _rng(seed, key):
    return np.random.default_rng(int.from_bytes(hashlib.sha256(f"{seed}:{key}".encode()).digest()[:8], "big"))


def _t(seconds):
    return np.arange(samples(seconds)) / SR


def _ramp(y, attack, release):
    """Raised-cosine edges, so no sound starts or stops with a click."""
    for n, head in ((samples(attack), True), (samples(release), False)):
        n = min(n, len(y))
        if n:
            w = 0.5 - 0.5 * np.cos(np.pi * (np.arange(n) + 0.5) / n)
            if head:
                y[:n] *= w[:, None]
            else:
                y[-n:] *= w[::-1, None]
    return y


def _band_noise(rng, n, lo, hi):
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= np.clip((f - lo * 0.7) / (lo * 0.3), 0, 1) * np.clip((hi * 1.4 - f) / (hi * 0.4), 0, 1)
    y = np.fft.irfft(X, n)
    return y / (np.abs(y).max() + 1e-12)


def impact(rng, root="D2", tail=1.8):
    """A soft low arrival: the root and two harmonics with a small downward settle, and a short dull breath of noise."""
    t = _t(tail)
    f0 = note_hz(root)
    phase = 2 * np.pi * f0 * (t + 0.03 * 0.12 * (1 - np.exp(-t / 0.12)))
    y = sum(a * np.sin(k * phase) * np.exp(-t / d) for k, a, d in ((1, 1.0, 0.50), (2, 0.55, 0.38), (4, 0.22, 0.22)))
    y = np.stack([y, y], 1)
    n = samples(0.35)
    for c in range(2):
        y[:n, c] += 0.35 * _band_noise(rng, n, 90, 500) * np.exp(-t[:n] / 0.07)
    return _ramp(y, 0.012, 0.25)


def riser(rng, length=2.5, root="D3", top=2400.0):
    """A swell that opens upward and ends on its end time: noise whose band widens, and a fifth gliding up an octave."""
    t = _t(length)
    u = t / length
    y = np.zeros((len(t), 2))
    bands = [(200, 500), (400, 1000), (800, top)]
    for c in range(2):
        for i, (lo, hi) in enumerate(bands):
            y[:, c] += 0.5 * _band_noise(rng, len(t), lo, hi) * np.clip(u * 3 - i, 0, 1)
    f = note_hz(root) * 2 ** (u ** 2)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y += (0.35 * np.sin(ph) + 0.25 * np.sin(1.5 * ph))[:, None]
    return _ramp(y * (u ** 2.2)[:, None], 0.02, 0.09)


def shimmer(rng, length=3.0, notes=("D6", "A6", "E7")):
    """High, slowly beating partials, a little different in each ear."""
    t = _t(length)
    y = np.zeros((len(t), 2))
    for i, name in enumerate(notes):
        for c in range(2):
            f = note_hz(name) * (1 + (0.0012 if c else -0.0012))
            beat = 0.65 + 0.35 * np.sin(2 * np.pi * rng.uniform(0.4, 1.3) * t + rng.uniform(0, 6.283))
            y[:, c] += 0.6 ** i * beat * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.283))
    return _ramp(y, min(0.9, length / 3), min(1.6, length / 2))


def motif(rng, notes, ring=1.1):
    """A struck-glass figure: notes is [[offset s, name], ...]."""
    total = max(o for o, _ in notes) + ring * 2
    y = np.zeros((samples(total), 2))
    for i, (off, name) in enumerate(notes):
        t = _t(ring * 2)
        f = note_hz(name)
        v = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (ring * d))
                for k, a, d in ((1.0, 1.0, 0.55), (2.0, 0.28, 0.30), (3.01, 0.10, 0.18), (0.5, 0.30, 0.65)))
        pan = 0.12 * (-1) ** i
        v = _ramp(np.stack([v * (1 - pan), v * (1 + pan)], 1), 0.008, 0.3)
        a = samples(off)
        y[a:a + len(v)] += v[:len(y) - a]
    return y


def pulse(rng, length, bpm=96, root="D2", fade=1.2):
    """A soft heartbeat: a rounded low note on each beat, the first of every four a little firmer; harmonics for small speakers."""
    y = np.zeros(samples(length))
    t = _t(0.42)
    f = note_hz(root)
    hit = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) + 0.25 * np.sin(8 * np.pi * f * t)) * np.exp(-t / 0.10)
    hit *= np.clip(t / 0.01, 0, 1) * np.clip((0.42 - t) / 0.06, 0, 1)
    for i in range(int(length * bpm / 60) + 1):
        a = samples(i * 60 / bpm)
        if a >= len(y):
            break
        seg = hit[:len(y) - a]
        y[a:a + len(seg)] += seg * (1.0 if i % 4 == 0 else 0.72)
    return _ramp(np.stack([y, y], 1), min(fade, length / 3), min(fade, length / 3))


def make_accent(e, seed):
    """(start seconds, float32 stereo at its spec level) for one resolved accent."""
    rng = _rng(seed, e["id"])
    kind = e["type"]
    if kind == "impact":
        at, y = e["at"], impact(rng, e.get("root", "D2"), e.get("tail", 1.8))
    elif kind == "riser":
        length = e.get("length", 2.5)
        at, y = e["end"] - length, riser(rng, length, e.get("root", "D3"), e.get("top", 2400.0))
    elif kind == "shimmer":
        at, y = e["at"], shimmer(rng, e.get("length", 3.0), e.get("notes", ("D6", "A6", "E7")))
    elif kind == "motif":
        at, y = e["at"], motif(rng, e["notes"], e.get("ring", 1.1))
    else:
        at, y = e["from"], pulse(rng, e["to"] - e["from"], e.get("bpm", 96), e.get("root", "D2"))
    y = y.astype(np.float32)
    y *= np.float32(10 ** ((e["level"] - momentary_max(y)) / 20))
    return at, y


def silence_gate(n, silences, edge_s=0.03):
    """1 outside the silences, exactly 0 inside them, with a short fall into each and a short rise out."""
    g = np.ones(n, np.float32)
    k = samples(edge_s)
    w = np.linspace(1, 0, k, dtype=np.float32)
    for a, b in silences:
        i, j = max(0, samples(a)), min(n, samples(b))
        if j <= i:
            continue
        g[i:j] = 0
        lo = max(0, i - k)
        g[lo:i] = np.minimum(g[lo:i], w[k - (i - lo):])
        hi = min(n, j + k)
        g[j:hi] = np.minimum(g[j:hi], w[::-1][:hi - j])
    return g


def render_accents(spec, n, gains_db=None):
    """(n, 2) float32 of every accent of a resolved spec, gated by its silences. gains_db {id: dB} trims single accents."""
    out = np.zeros((n, 2), np.float32)
    rows = []
    for e in spec["accents"]:
        at, y = make_accent(e, spec["seed"])
        g = (gains_db or {}).get(e["id"], 0.0)
        i = samples(at)
        lo, hi = max(i, 0), min(n, i + len(y))
        if hi > lo:
            out[lo:hi] += y[lo - i:hi - i] * np.float32(10 ** (g / 20))
        rows.append({"id": e["id"], "type": e["type"], "from_s": round(at, 3), "to_s": round(at + len(y) / SR, 3),
                     "level_lufs_momentary": round(e["level"] + g, 2)})
    out *= silence_gate(n, spec["silences"])[:, None]
    return out, rows


# ------------------------------------------------------------------ automation of the music bed
def slew(x, step):
    y = np.array(x, float)
    for i in range(1, len(y)):
        y[i] = min(max(y[i], y[i - 1] - step), y[i - 1] + step)
    for i in range(len(y) - 2, -1, -1):
        y[i] = min(max(y[i], y[i + 1] - step), y[i + 1] + step)
    return y


def boxcar(x, n):
    return np.convolve(np.pad(x, (n // 2, n - 1 - n // 2), mode="edge"), np.ones(n) / n, mode="valid")


def find_gaps(starts, ends, total_s, min_s=0.8):
    pts = [(0.0, starts[0])] + [(ends[i], starts[i + 1]) for i in range(len(starts) - 1)] + [(ends[-1], total_s)]
    return [(float(a), float(b)) for a, b in pts if b - a >= min_s]


def gap_bump(n_frames, a, b, ramp_s):
    """0..1 over frames: rises from just after the last word and is back to 0, 0.05 s before the next word."""
    t = (np.arange(n_frames) + 0.5) * FRAME / SR
    ramp = min(ramp_s, (b - a - 0.08) / 2)
    return np.clip(np.minimum((t - (a + 0.03)) / ramp, ((b - 0.05) - t) / ramp), 0, 1)


def speech_windows(spans, n_frames):
    """Frames whose preceding 3 s are at least half speech (the window the margin row is measured on)."""
    sp = np.zeros(n_frames)
    for a, b in spans:
        sp[int(a * SR / FRAME):int(np.ceil(b * SR / FRAME))] = 1
    c = np.concatenate([[0], np.cumsum(sp)])
    out = np.zeros(n_frames, bool)
    out[WIN - 1:] = (c[WIN:] - c[:-WIN]) / WIN >= 0.5
    return out


def bed_gain(spec, P_music, P_fixed, P_nar, speech, starts, ends, total_s, min_margin=13.0, passes=30):
    """Gain in dB per frame for the music: the spec's margin under the narration, lifted in its gaps, then lowered wherever a
    speech window would leave music plus fixed effects closer to the voice than min_margin. P_* are frame powers at unit gain.
    Returns (gain_db, info)."""
    nf = len(P_music)
    t = (np.arange(nf) + 0.5) * FRAME / SR
    present = P_music > 1e-14
    S_n = st_series(P_nar)
    centred = np.r_[S_n[WIN // 2:], np.full(WIN // 2, np.nan)]
    centred = np.maximum(np.where(np.isnan(centred), np.nanmedian(S_n), centred), -40.0)
    off = np.interp(t, [p[0] for p in spec["margin"]], [p[1] for p in spec["margin"]])
    base = slew(boxcar(centred - off, 20), 0.2)
    lift = spec.get("gap_lift", {})
    E = base.copy()
    gaps = []
    for a, b in find_gaps(starts, ends, total_s, lift.get("min_gap_s", 0.8)) if lift else []:
        i, j = int(a * SR / FRAME), int(b * SR / FRAME)
        if present[i:j].sum() < 6 or b >= total_s - 0.01:
            continue
        E = np.maximum(E, base + gap_bump(nf, a, b, lift.get("ramp_s", 0.45)) * np.maximum(lift["level"] - base, 0))
        gaps.append({"from_s": round(a, 3), "to_s": round(b, 3)})
    if spec.get("fade"):
        E = E + np.interp(t, [p[0] for p in spec["fade"]], [p[1] for p in spec["fade"]])
    # the music's own 3 s loudness at unit gain, so the stems' phrasing does not move the level
    held = np.where(present, P_music, 0.0)
    L3 = loudness(boxcar(held, WIN) / np.maximum(boxcar(present.astype(float), WIN), 1e-6))
    idx = np.where(present)[0]
    fill = lambda g: np.interp(np.arange(nf), idx, g[idx]) if len(idx) else np.zeros(nf)
    guard = np.zeros(nf)
    A = 10 ** ((np.nan_to_num(S_n, nan=0.0) - min_margin + 0.691) / 10)

    def window_mean(x):
        c = np.concatenate([[0.0], np.cumsum(x)])
        return np.r_[np.full(WIN - 1, np.nan), (c[WIN:] - c[:-WIN]) / WIN]

    F = window_mean(P_fixed)
    shape = np.clip(np.hanning(WIN + 2)[1:-1] * 3.0, 0, 1)
    for it in range(passes + 1):
        g = fill(E - guard - L3)
        g = slew(g, 0.97)
        B = window_mean(P_music * 10 ** (g / 10))
        with np.errstate(invalid="ignore", divide="ignore"):
            need = 10 * np.log10(B / np.maximum(A - F, 1e-30))
        bad = speech & ~np.isnan(S_n) & (B + F > A) & (F * 1.02 < A)
        if not bad.any() or it == passes:
            break
        spread = np.zeros(nf)
        for f in np.where(bad)[0]:
            lo = max(0, f - WIN + 1)
            seg = shape[WIN - (f - lo + 1):]
            spread[lo:f + 1] = np.maximum(spread[lo:f + 1], max(need[f], 0.05) * seg / seg.max())
        guard = boxcar(guard + spread, 15)
    margin = S_n - loudness(window_mean(P_music * 10 ** (g / 10) + P_fixed))
    ok = speech & ~np.isnan(S_n)
    return g, {"gaps_lifted": gaps, "guard_passes": it, "guard_db_max": round(float(guard.max()), 2),
               "model_margin_min_lu": round(float(np.nanmin(margin[ok])), 2) if ok.any() else None,
               "model_margin_median_lu": round(float(np.nanmedian(margin[ok])), 2) if ok.any() else None,
               "max_step_db_per_50ms": round(float(np.abs(np.diff(g)).max()), 3)}


def fit_accents(spec, n, P_other, P_nar, speech, min_margin=13.5, rounds=12):
    """render_accents, turning down (1 dB a round) the accents that would bring other effects plus accents within min_margin of
    the voice in a speech window. Returns (audio, rows, {id: dB})."""
    S_n = st_series(P_nar)
    gains = {}
    for _ in range(rounds + 1):
        audio, rows = render_accents(spec, n, gains)
        total = st_series(frame_power(audio) + P_other)
        with np.errstate(invalid="ignore"):
            bad = np.where(speech & (S_n - total < min_margin))[0] * FRAME / SR
        hit = [r["id"] for r in rows if ((bad > r["from_s"] - 0.1) & (bad - 3.0 < r["to_s"])).any()]
        if not hit or _ == rounds:
            return audio, rows, gains
        for i in hit:
            gains[i] = gains.get(i, 0.0) - 1.0
    return audio, rows, gains
