"""Room tone for the narration master that does not repeat (22 December 2026).

The skill's `retime.room_tone` loops one 0.25 s piece of a take and raises it to -68 dBFS. In the Earth takes that piece lies
near -85 dBFS, so it was raised by about 17 dB, and any small bump in it came back every 0.22 s: a pulse of about 4.6 a second
in every filled gap, plain to hear in the ten seconds after the last word. Here the fill is random noise shaped to the
take's own quiet parts, at the level those parts really have, so nothing repeats.

Corrected 22 December 2026 (finding E6R-13): the first version read the level with the takes' constant offset of about 5e-5
still in, so it matched the offset (about -86 dBFS) and not the noise under it. The level and the spectrum are now both read
after the same cut at about 40 Hz, and only from windows a little way into a silence, past the decay of the last word. Master v6 was
built with the first version (git e02ecb8e); narration-master-v6.json keeps its figures.

  Tone(seed).fill(x, n)    n samples of fill for take x (48 kHz float); every call draws new noise, the same seed gives the same master
  repetition(gap)          (highest correlation of the gap with itself at lags 0.1 to 1.0 s, that lag)
  fade_out(master, start)  room tone to silence over 1.5 s from `start`, exact zeros after it
"""
import numpy as np

SR = 48000
WIN = 480                  # 10 ms level windows, as timing uses
QUIET_DB = -70.0           # a window under this is the take's silence, not a breath or a decaying word
SEG = 1024                 # spectrum segments, about 21 ms
FALLBACK_DB = -85.0        # a take with no measurable silence
RANGE_DB = (-110.0, -68.0)  # never louder than the old fill, never lost under 24-bit rounding (about -146)
SETTLE = (8, 3)            # windows left out at the start and the end of each silence: a word's decay, the next breath
MIN_RUN = 15               # a silence shorter than this has no settled part
LOW_CUT_HZ = 40.0
FADE_S = 1.5
LAGS_S = (0.1, 1.0)
MIN_OVERLAP_S = 0.25       # shorter overlaps make a correlation of noise meaningless


def rms_db(x):
    return float(20 * np.log10(np.sqrt(np.mean(np.asarray(x, np.float64) ** 2)) + 1e-12))


def high_passed(x):
    """x less its own 50 ms weighted mean: a constant offset and anything well under LOW_CUT_HZ go.

    The filter reaches 25 ms each way and no further, so speech cannot ring into the settled part of a silence."""
    x = np.asarray(x, np.float64)
    h = np.hanning(2403)[1:-1]
    n = 1 << int(np.ceil(np.log2(len(x) + len(h))))
    pad = np.pad(x, len(h) // 2, mode="edge")
    mean = np.fft.irfft(np.fft.rfft(pad, 2 * n) * np.fft.rfft(h / h.sum(), 2 * n), 2 * n)[len(h) - 1:len(h) - 1 + len(x)]
    return x - mean


def settled(lev):
    """True for the 10 ms windows that lie inside a silence and past its edges."""
    out = np.zeros(len(lev), bool)
    q = np.diff(np.concatenate([[0], (lev < QUIET_DB).astype(np.int8), [0]]))
    for a, b in zip(np.nonzero(q == 1)[0], np.nonzero(q == -1)[0]):
        if b - a >= MIN_RUN:
            out[a + SETTLE[0]:b - SETTLE[1]] = True
    return out


def profile(x):
    """(level in dBFS, magnitude per rfft bin of SEG) of the take's own silence, both without the offset."""
    x = high_passed(x)
    w = x[:len(x) // WIN * WIN].reshape(-1, WIN)
    lev = 20 * np.log10(np.sqrt((w ** 2).mean(1)) + 1e-12)
    quiet = settled(lev) & (lev > -140)            # exact digital silence says nothing about the noise
    need = -(-SEG // WIN)
    spectra = []
    for i in range(len(quiet) - need):
        if quiet[i:i + need].all():
            spectra.append(np.abs(np.fft.rfft(x[i * WIN:i * WIN + SEG] * np.hanning(SEG))) ** 2)
    if len(spectra) < 4:
        return FALLBACK_DB, np.ones(SEG // 2 + 1)
    # medians: one click or one breath in the silence does not colour or raise the fill
    mag = np.sqrt(np.median(spectra, 0))
    mag = np.convolve(np.pad(mag, 2, mode="edge"), np.ones(5) / 5, "valid")
    return float(np.clip(np.median(lev[quiet]), *RANGE_DB)), mag


class Tone:
    def __init__(self, seed=20261222):
        self.seed, self.calls, self._profiles = seed, 0, {}

    def fill(self, x, n):
        key = (len(x), float(np.sum(np.abs(x[:SR]))))
        if key not in self._profiles:
            self._profiles[key] = profile(x)
        level, mag = self._profiles[key]
        rng = np.random.default_rng([self.seed, self.calls])
        self.calls += 1
        m = max(int(n), SR)                        # shape at least a second, then cut
        f = np.fft.rfftfreq(m, 1 / SR)
        shape = np.interp(f, np.fft.rfftfreq(SEG, 1 / SR), mag)
        shape[f < LOW_CUT_HZ] = 0.0
        y = np.fft.irfft(np.fft.rfft(rng.standard_normal(m)) * shape, m)
        y *= 10 ** ((level - rms_db(y)) / 20)
        return y[:int(n)].astype(np.float32)


def repetition(gap):
    g = np.asarray(gap, np.float64)
    lo, hi = int(LAGS_S[0] * SR), min(int(LAGS_S[1] * SR), len(g) - int(MIN_OVERLAP_S * SR))
    if hi <= lo:
        raise ValueError("gap too short to measure")
    n = len(g)
    f = np.fft.rfft(g, 2 * n)
    r = np.fft.irfft(np.abs(f) ** 2, 2 * n)[:n]
    c = np.concatenate([[0.0], np.cumsum(g ** 2)])
    k = np.arange(lo, hi + 1)
    norm = np.sqrt(c[n - k] * (c[n] - c[k])) + 1e-30          # energy of the two overlapping parts
    q = r[k] / norm
    i = int(q.argmax())
    return float(q[i]), float(k[i] / SR)


def fade_out(master, start):
    y = master.copy()
    n = min(int(FADE_S * SR), len(y) - start)
    y[start:start + n] *= np.cos(np.linspace(0, np.pi / 2, n, dtype=np.float32)) ** 2
    y[start + n:] = 0.0
    return y
