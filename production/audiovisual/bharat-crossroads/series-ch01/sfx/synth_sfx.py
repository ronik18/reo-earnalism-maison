#!/usr/bin/env python3
"""Bharat at the Crossroads, chapter 1: ambience and foley library.

Original numpy synthesis, dedicated to the public domain under CC0 1.0.
No samples, no recordings, no downloads, no models.  Deterministic: every
sound has a fixed integer seed, so a rerun rewrites byte-identical files.
numpy only (no scipy).  Output: 48 kHz stereo 16-bit WAV next to this
script, plus licences.json and README.md.  The basics (filters, Mix, room,
formant voices, birds, footsteps) are adapted from the Thakurda library
(production/audiovisual/thakurda/sfx/synth_sfx.py).

    python3 synth_sfx.py            # all 67
    python3 synth_sfx.py <word>     # only keys containing <word> (no README/licences rewrite)

Beds are seamless loops (the last 2 s of a longer render are crossfaded into
the head), 30 s long, or 1.5 x the longest contiguous use in the shot plans
rounded up to 5 s when that is longer.  One-shots are short, with 10 ms fades.
"""
import json
import os
import sys
import time
import wave

import numpy as np

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
TAU = 2 * np.pi
XF = 2 * SR          # loop crossfade for beds


# ----------------------------------------------------------------- basics
def rng(seed):
    return np.random.default_rng(seed)


def tarr(n):
    return np.arange(n) / SR


def filt(x, resp):
    n = len(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    return np.fft.irfft(np.fft.rfft(x) * resp(f), n)


def lp(x, fc, order=2):
    return filt(x, lambda f: 1.0 / np.sqrt(1.0 + (f / fc) ** (2 * order)))


def hp(x, fc, order=2):
    return filt(x, lambda f: 1.0 / np.sqrt(1.0 + (fc / np.maximum(f, 1e-3)) ** (2 * order)))


def bp(x, lo, hi, order=2):
    return hp(lp(x, hi, order), lo, order)


def reson(x, fc, bw):
    """fixed resonant peak (Lorentzian) in the spectrum"""
    return filt(x, lambda f: 1.0 / (1.0 + ((f - fc) / bw) ** 2))


def pinkish(x):
    return filt(x, lambda f: 1.0 / np.sqrt(np.maximum(f, 30.0) / 30.0))


def sd(x, g=1.0):
    s = x.std()
    return x * (g / s) if s > 0 else x


def pk(x, g=1.0):
    m = np.max(np.abs(x))
    return x * (g / m) if m > 0 else x


def slow(r, n, rate):
    """Smooth random control signal, unit std, about `rate` changes/s."""
    m = int(n / SR * rate) + 4
    p = r.standard_normal(m)
    x = np.linspace(0, m - 3, n)
    i = x.astype(int)
    fr = (1 - np.cos(np.pi * (x - i))) / 2
    v = p[i] * (1 - fr) + p[i + 1] * fr
    v = v - v.mean()
    return v / (v.std() + 1e-12)


def gust(r, n, rate, depth):
    g = np.exp(depth * slow(r, n, rate))
    return g / g.mean()


def ex(n, tau):
    return np.exp(-np.arange(n) / SR / tau)


def poisson(r, n, rate, sig=0.6):
    """Sparse random impulse train; rate in events/s (scalar or array)."""
    hit = r.random(n) < (np.asarray(rate) / SR)
    amp = np.exp(sig * r.standard_normal(n)) * np.sign(r.standard_normal(n))
    return np.where(hit, amp, 0.0)


def nb(r, dur, lo, hi, tau, atk=0.002, order=2):
    """Noise burst: band-passed noise with an attack/decay envelope."""
    n = max(int(dur * SR), 32)
    x = r.standard_normal(n)
    if hi:
        x = lp(x, hi, order)
    if lo:
        x = hp(x, lo, order)
    t = tarr(n)
    env = (1 - np.exp(-t / atk)) * np.exp(-t / tau)
    return sd(x) * env


def modes(freqs, taus, amps, dur, ph=None):
    n = int(dur * SR)
    t = tarr(n)
    y = np.zeros(n)
    for i, (f, ta, a) in enumerate(zip(freqs, taus, amps)):
        p = 0 if ph is None else ph[i]
        y += a * np.sin(TAU * f * t + p) * np.exp(-t / ta)
    return y


def tone_f(f, harm=(1.0,)):
    ph = TAU * np.cumsum(f) / SR
    y = np.zeros(len(f))
    for k, h in enumerate(harm, 1):
        y += h * np.sin(k * ph)
    return y


def hann(n, p=1.0):
    return np.sin(np.pi * (np.arange(n) + 0.5) / n) ** p


def whistle(dur, f0, f1, mid=None, harm=(1.0, 0.15), vib=0.0, vibf=0.0, p=1.0):
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    if mid is None:
        f = f0 + (f1 - f0) * u
    else:
        f = (1 - u) ** 2 * f0 + 2 * u * (1 - u) * mid + u ** 2 * f1
    f = f * (1 + vib * np.sin(TAU * vibf * u * dur))
    return tone_f(f, harm) * hann(n, p)


def narrow(r, n, fc, bw):
    """narrow-band noise centred on fc (scalar or per-sample array), about bw Hz wide"""
    a = lp(r.standard_normal(n), bw / 2, 2)
    b = lp(r.standard_normal(n), bw / 2, 2)
    ph = TAU * np.cumsum(np.broadcast_to(fc, (n,))) / SR
    return sd(a * np.cos(ph) - b * np.sin(ph))


def fftconv(a, b):
    n = len(a) + len(b) - 1
    m = 1 << int(np.ceil(np.log2(n)))
    return np.fft.irfft(np.fft.rfft(a, m) * np.fft.rfft(b, m), m)[:n]


def make_ir(r, rt, lpfc=5000.0, pre=0.0):
    m = int(rt * 1.25 * SR)
    t = tarr(m)
    ir = r.standard_normal(m) * np.exp(-6.9 * t / rt)
    ir = lp(ir, lpfc, 1)
    k = int(pre * SR)
    if k:
        ir = np.concatenate([np.zeros(k), ir])
    return ir / np.sqrt(np.sum(ir ** 2) + 1e-12)


def verb_mono(x, r, rt, wet, lpfc=5000.0):
    """dry + wet reverb, longer by the reverb tail."""
    ir = make_ir(r, rt, lpfc)
    w = fftconv(x, ir)
    out = np.zeros(len(w))
    out[: len(x)] += x
    return out + wet * w


def addl(*xs):
    n = max(len(x) for x in xs)
    out = np.zeros(n)
    for x in xs:
        out[:len(x)] += x
    return out


def fit(x, n):
    if len(x) >= n:
        return x[:n]
    return np.concatenate([x, np.zeros(n - len(x))])


def delay(x, sec):
    k = int(sec * SR)
    return np.concatenate([np.zeros(k), x])[: len(x)]


class Mix:
    def __init__(self, n, wrap=False):
        self.n = n
        self.wrap = wrap
        self.L = np.zeros(n)
        self.R = np.zeros(n)

    def _put(self, buf, sig, i0):
        n, m = self.n, len(sig)
        if i0 < 0:
            sig = sig[-i0:]
            m = len(sig)
            i0 = 0
        if m == 0 or i0 >= n:
            return
        if i0 + m <= n:
            buf[i0:i0 + m] += sig
        elif self.wrap:
            k = n - i0
            buf[i0:] += sig[:k]
            rest = sig[k:][:n]
            buf[: len(rest)] += rest
        else:
            buf[i0:] += sig[: n - i0]

    def add(self, sig, t, pan=0.0, gain=1.0):
        ang = (pan + 1.0) * np.pi / 4.0
        gl, gr = np.cos(ang) * gain, np.sin(ang) * gain
        d = int(abs(pan) * 0.0005 * SR)
        i0 = int(round(t * SR))
        self._put(self.L, sig * gl, i0 + (d if pan > 0 else 0))
        self._put(self.R, sig * gr, i0 + (d if pan < 0 else 0))

    def addst(self, L, R, t=0.0, gain=1.0):
        i0 = int(round(t * SR))
        self._put(self.L, L * gain, i0)
        self._put(self.R, R * gain, i0)

    def both(self, fn):
        """add an independent noise layer per channel: fn(channel_index) -> array of length n"""
        self.L += fit(fn(0), self.n)
        self.R += fit(fn(1), self.n)

    def room(self, r, rt, wet, lpfc=5000.0):
        for buf in (self.L, self.R):
            ir = make_ir(r, rt, lpfc)
            w = fftconv(buf, ir)[: self.n]
            buf += wet * w * (np.std(buf) / (np.std(w) + 1e-12))

    def lowpass(self, fc, order=2):
        self.L = lp(self.L, fc, order)
        self.R = lp(self.R, fc, order)

    def out(self):
        return self.L, self.R


def echo(mx, r, taps, fc=1500.0):
    """discrete far reflections: taps = [(delay_s, gain, pan_shift)]"""
    L0, R0 = mx.L.copy(), mx.R.copy()
    for d, g, sh in taps:
        e = lp(delay(L0 * (1 - sh) + R0 * sh, d), fc, 2)
        f = lp(delay(R0 * (1 - sh) + L0 * sh, d), fc, 2)
        mx.L += g * e
        mx.R += g * f


def stereo_from(x, r, pan=0.0, rt=0.25, wet=0.2, lpfc=5000.0):
    n = len(x)
    mx = Mix(n + int(rt * 1.3 * SR))
    mx.add(x, 0, pan, 1.0)
    mx.room(r, rt, wet, lpfc)
    return mx.L, mx.R


# ------------------------------------------------------------------ voices
VOW = [(730, 1090, 2440), (530, 1840, 2480), (270, 2290, 3010),
       (570, 840, 2410), (300, 870, 2240), (660, 1700, 2400)]


def formant_resp(f, forms):
    h = np.zeros_like(f)
    for F, bw, a in forms:
        h += a / (1.0 + ((f - F) / bw) ** 2)
    return h


def syllable(r, dur, f0a, f0b, forms, breath=0.15, env_p=0.8, am=None, jit=0.015, tilt=3500.0):
    n = max(int(dur * SR), 96)
    f0 = np.linspace(f0a, f0b, n) * (1 + jit * slow(r, n, 9))
    ph = np.cumsum(f0) / SR
    x = 2 * (ph % 1.0) - 1.0
    x = (1 - breath) * x + breath * 0.7 * r.standard_normal(n)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    H = formant_resp(f, forms) / (1.0 + (f / tilt) ** 2) + 0.01 / (1.0 + (f / 1500.0) ** 2)
    y = np.fft.irfft(np.fft.rfft(x) * H, n)
    y = y * hann(n, env_p)
    if am:
        y = y * (1 - am[1] * 0.5 * (1 + np.sin(TAU * am[0] * tarr(n))))
    return y / (np.max(np.abs(y)) + 1e-12)


def vforms(v, sc=1.0):
    return [(v[0] * sc, 90 * sc, 1.0), (v[1] * sc, 120 * sc, 0.6), (v[2] * sc, 160 * sc, 0.25)]


def voice_phrase(r, male=True, nsyl=4, rate=1.0):
    """wordless murmur: formant syllables with random vowels, never words"""
    f0 = r.uniform(95, 135) if male else r.uniform(190, 250)
    sc = 1.0 if male else 1.17
    parts, total, pos = [], 0, []
    for i in range(nsyl):
        d = r.uniform(0.11, 0.26) / rate
        a = f0 * (1 + 0.1 * r.standard_normal()) * (1 - 0.03 * i)
        b = a * r.uniform(0.9, 1.05)
        v = VOW[r.integers(0, len(VOW))]
        s = syllable(r, d, a, b, vforms(v, sc), breath=0.2) * r.uniform(0.55, 1.0)
        parts.append(s)
        pos.append(total)
        total += int((d + r.uniform(0.02, 0.09) / rate) * SR)
    out = np.zeros(total + SR)
    for p, s in zip(pos, parts):
        out[p:p + len(s)] += s
    return pk(out[: total + int(0.1 * SR)])


def cheer_voice(r):
    """one sustained open-vowel shout of a cheering crowd (wordless)"""
    male = r.random() < 0.65
    f0 = r.uniform(150, 230) if male else r.uniform(280, 380)
    sc = 1.0 if male else 1.15
    d = r.uniform(0.5, 1.5)
    v = VOW[int(r.choice([0, 0, 5, 1, 3]))]
    s = syllable(r, d, f0 * r.uniform(0.9, 1.0), f0 * r.uniform(1.05, 1.25), vforms(v, sc),
                 breath=0.35, env_p=0.5, jit=0.03, tilt=4000)
    return s


def cough(r):
    out = np.zeros(int(0.9 * SR))
    pos = 0
    for i in range(int(r.integers(1, 4))):
        b = nb(r, 0.22, 250, 3200, r.uniform(0.04, 0.07), atk=0.004)
        v = syllable(r, 0.12, r.uniform(110, 160), r.uniform(90, 120), vforms(VOW[0]), breath=0.8, env_p=0.4)
        seg = addl(b, 0.4 * v)
        out[pos:pos + len(seg)] += seg * (1 - 0.25 * i)
        pos += int(r.uniform(0.18, 0.3) * SR)
    return out[:pos + int(0.2 * SR)]


# ------------------------------------------------------------------- birds
def bird_call(r, kind):
    if kind == 1:  # paired whistles
        k = int(r.integers(2, 4))
        out = np.zeros(3 * SR)
        pos = 0
        for i in range(k):
            f = r.uniform(2200, 3400)
            w = whistle(r.uniform(0.15, 0.3), f, f * r.uniform(0.75, 1.3), mid=f * r.uniform(1.0, 1.2), p=0.9)
            out[pos:pos + len(w)] += w
            pos += int(r.uniform(0.25, 0.45) * SR)
        return out[:pos]
    k = int(r.integers(5, 11))   # twitter
    out = np.zeros(3 * SR)
    pos = 0
    base = r.uniform(3200, 5200)
    for i in range(k):
        w = whistle(r.uniform(0.04, 0.09), base * r.uniform(0.8, 1.25), base * r.uniform(0.8, 1.25), p=1.0)
        out[pos:pos + len(w)] += w
        pos += int(r.uniform(0.06, 0.14) * SR)
    return out[:pos]


# ----------------------------------------------------------------- foley bits
def stick_slip(r, dur, rate0, rate1, resonances):
    """friction creak: stick-slip impulses into resonant modes."""
    n = int(dur * SR)
    rate = np.linspace(rate0, rate1, n)
    ph = np.cumsum(rate) / SR
    imp = np.zeros(n)
    idx = np.where(np.diff(np.floor(ph)) > 0)[0]
    imp[idx] = 1.0 + 0.6 * r.standard_normal(len(idx))
    imp += poisson(r, n, rate * 0.2, 0.5) * 0.3
    k = int(0.08 * SR)
    t = tarr(k)
    ker = np.zeros(k)
    for f, a, ta in resonances:
        ker += a * np.sin(TAU * f * t) * np.exp(-t / ta)
    return fftconv(imp, ker)[:n]


def wood_creak(r, dur=None):
    d = dur or r.uniform(0.3, 0.8)
    res = [(r.uniform(220, 320), 1.0, 0.03), (r.uniform(520, 700), 0.6, 0.02), (r.uniform(1000, 1400), 0.3, 0.012)]
    y = stick_slip(r, d, r.uniform(30, 60), r.uniform(20, 70), res)
    return sd(bp(y, 150, 2500)) * hann(len(y), 0.7)


def step_bare(r, size=1.0):
    d = 0.3
    n = int(d * SR)
    t = tarr(n)
    slap = nb(r, d, 280, 1900, 0.02, atk=0.003) * 0.9
    thud = np.sin(TAU * np.cumsum(95 * (1 + 0.4 * np.exp(-t / 0.02))) / SR) * np.exp(-t / 0.04) * 0.8
    toe = nb(r, d, 1500, 5000, 0.01) * 0.12
    return (slap + thud + toe) * size


def step_sandal(r, size=1.0):
    d = 0.4
    n = int(d * SR)
    t = tarr(n)
    heel = nb(r, d, 200, 1400, 0.025, atk=0.003)
    flap = delay(nb(r, d, 600, 3500, 0.012, atk=0.001) * 0.45, r.uniform(0.07, 0.11))
    scuff = nb(r, d, 900, 5000, 0.06, atk=0.03) * 0.18
    thud = np.sin(TAU * np.cumsum(90 * (1 + 0.4 * np.exp(-t / 0.02))) / SR) * np.exp(-t / 0.035) * 0.5
    return (heel + flap + scuff + thud) * size


def step_snow(r, size=1.0):
    """compacting snow crunch: a dense granular burst plus a faint squeak"""
    d = 0.42
    n = int(d * SR)
    t = tarr(n)
    dur = r.uniform(0.16, 0.26)
    env = np.clip(t / 0.015, 0, 1) * np.exp(-np.clip(t - dur * 0.5, 0, None) / (dur * 0.35))
    rate = 2600 * env + 50
    g = poisson(r, n, rate, 0.7)
    crunch = sd(bp(g, 500, 6500, 2)) * env
    body = nb(r, d, 120, 900, 0.05, atk=0.01) * 0.35
    thud = np.sin(TAU * 75 * t) * np.exp(-t / 0.03) * 0.25
    out = crunch + body + thud
    if r.random() < 0.5:
        f = r.uniform(1100, 1900)
        sq = narrow(r, n, f * (1 + 0.2 * t / d), 60) * np.exp(-((t - dur * 0.6) / 0.04) ** 2) * 0.15
        out += sq
    return out * size


def scuff(r, size=1.0):
    d = r.uniform(0.15, 0.35)
    return nb(r, d, 250, 3500, d * 0.4, atk=d * 0.3) * size


def bell_clank(r, f, size=1.0, dur=0.9):
    """a clanking animal bell (beaten metal): strongly inharmonic, short"""
    ratios = [1.0, 1.47, 2.09, 2.56, 3.12, 4.3]
    taus = [r.uniform(0.25, 0.45), 0.2, 0.15, 0.1, 0.07, 0.04]
    amps = [1.0, 0.7, 0.5, 0.35, 0.25, 0.12]
    y = modes([f * q * r.uniform(0.98, 1.02) for q in ratios], taus, amps, dur, ph=[r.random() * 6 for _ in ratios])
    y[: int(0.003 * SR)] += r.standard_normal(int(0.003 * SR)) * 0.5
    return y * size


def jingle_bell(r, f=None, size=1.0):
    f = f or r.uniform(1900, 3800)
    return modes([f, f * 2.41, f * 5.3], [r.uniform(0.08, 0.22), 0.06, 0.03], [1.0, 0.4, 0.15], 0.5,
                 ph=[r.random() * 6, r.random() * 6, r.random() * 6]) * size


def bubble(r, f0, rise, d, tau):
    n = int(d * SR)
    t = tarr(n)
    f = f0 * (1 + rise * t / d)
    return np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / tau) * (1 - np.exp(-t / 0.002))


def flap_kernel(r, size=1.0, clap=True):
    """one bird-wing beat: tip clap plus a short air whoosh"""
    d = 0.12
    n = int(d * SR)
    out = nb(r, d, 250, 2200, 0.035, atk=0.012) * 0.8
    if clap:
        imp = np.zeros(n)
        for _ in range(int(r.integers(3, 7))):
            imp[int(r.uniform(0, 0.006) * SR)] += r.uniform(0.4, 1.0)
        out += sd(bp(imp, 900, 5500, 2)) * ex(n, 0.01) * 0.9
    return out * size


# ======================================================= parametric families
def wind_layers(r, n, p):
    """A mountain/open-air wind in stereo.  p: dict of parameters."""
    g = gust(r, n, p.get("rate", 0.12), p.get("depth", 0.7))
    g = 0.3 + 0.7 * 2.2 * np.tanh(g / 2.2)      # keep lulls audible and cap the peaks (bed stays usable under narration)
    g /= g.mean()
    mx = Mix(n)
    lo, hi = p.get("band", (120, 1400))
    for ch in range(2):
        gc = np.roll(g, int(ch * 0.15 * SR))
        body = sd(bp(pinkish(r.standard_normal(n)), lo, hi, 2), p.get("body", 1.0)) * gc ** p.get("bpow", 1.0)
        rum = sd(lp(r.standard_normal(n), p.get("rumf", 90), 2), p.get("rum", 0.4)) * gc ** 1.3
        hiss = sd(bp(r.standard_normal(n), *p.get("hband", (2500, 8000))), p.get("hiss", 0.15)) * gc ** 1.6
        buf = body + rum + hiss
        if ch == 0:
            mx.L += buf
        else:
            mx.R += buf
    for k in range(p.get("nwh", 0)):
        f0 = r.uniform(*p.get("whf", (500, 1100)))
        gk = g * (1 + 0.3 * slow(r, n, 0.3))
        fc = f0 * (1 + p.get("whsweep", 0.18) * (gk - 1))
        w = narrow(r, n, fc, p.get("whbw", 25))
        thr = p.get("whthr", 1.1)
        gate = np.clip((gk - thr) / 0.5, 0, None) ** 1.5
        mx.add(w * gate, 0.0, r.uniform(-0.6, 0.6), p.get("wh", 0.12))
    if p.get("leaves", 0):
        grain = 0.55 + 0.45 * np.abs(sd(lp(r.standard_normal(n), 25, 2)))
        mx.both(lambda c: sd(bp(poisson(r, n, 2500 * g, 0.6) + 0.3 * r.standard_normal(n), 1500, 7500), p["leaves"])
                * g ** 1.4 * grain)
    if p.get("grit", 0):
        mx.both(lambda c: sd(bp(poisson(r, n, 220 * g ** 2, 0.8), 2500, 9000), p["grit"]))
    return mx, g


def wind_bed(params):
    def gen(seed, n):
        r = rng(seed)
        mx, g = wind_layers(r, n, params)
        if params.get("verb"):
            mx.room(r, params["verb"][0], params["verb"][1], params["verb"][2])
        if params.get("lpf"):
            mx.lowpass(params["lpf"])
        return mx.out()
    return gen


def radial(r, n, f_fire, ncyl=14, cylvar=0.25, jit=0.15, klo=60, khi=1800, ktau=0.004, kres=None):
    """piston engine firing: an impulse per firing with per-cylinder variation into an exhaust kernel"""
    ph = np.cumsum(f_fire) / SR
    idx = np.nonzero(np.diff(np.floor(ph)))[0] + 1
    k = np.arange(len(idx))
    cg = 1 + cylvar * r.standard_normal(ncyl)
    amp = cg[k % ncyl] * (1 + jit * r.standard_normal(len(idx)))
    imp = np.zeros(n)
    imp[idx] = amp
    kn = int(0.04 * SR)
    ker = nb(r, 0.04, klo, khi, ktau, atk=0.0005)
    if kres:
        tk = tarr(kn)
        ker = ker + 0.8 * np.sin(TAU * kres * tk) * np.exp(-tk / (ktau * 2))
    return sd(fftconv(imp, ker)[:n])


def prop_engine(r, n, rpm, ncyl=14, blades=3, gear=0.5625, prop=0.6, rough=0.15, klo=60, khi=1800):
    """an aero piston engine plus its propeller (blade-pass chop and swish)"""
    f_fire = ncyl * rpm / 120.0
    eng = radial(r, n, f_fire, ncyl, 0.2, rough, klo, khi, 0.0035)
    bpf = blades * rpm * gear / 60.0
    phb = TAU * np.cumsum(bpf) / SR
    chop = 0.5 + 0.5 * np.maximum(0, np.sin(phb)) ** 2
    swish = sd(bp(r.standard_normal(n), 120, 1400)) * chop
    thrum = np.sin(phb) * 0.6 + 0.3 * np.sin(2 * phb)
    return eng * (0.75 + 0.25 * chop) + prop * swish + 0.35 * prop * thrum


def petrol6(r, n, rpm, klo=50, khi=1200, ktau=0.006):
    return radial(r, n, 3 * rpm / 60.0, 6, 0.18, 0.12, klo, khi, ktau)


def babble(r, mx, dur, count, male=0.65, lpf=2000.0, gain=(0.04, 0.10), rate=(0.85, 1.15), t0=-0.5):
    for _ in range(count):
        ph = voice_phrase(r, r.random() < male, int(r.integers(2, 7)), rate=r.uniform(*rate))
        ph = lp(ph, lpf, 2)
        mx.add(ph, r.uniform(t0, dur), r.uniform(-0.95, 0.95), r.uniform(*gain))


def room_bed(r, n, low=0.35, lowf=300, air=0.04, airband=(900, 3500), hum=0.0, humf=50.0, breathe=0.4):
    mx = Mix(n)
    g = gust(r, n, 0.06, breathe)
    mx.both(lambda c: sd(lp(pinkish(r.standard_normal(n)), lowf, 2), low) * (0.85 + 0.15 * g)
            + sd(bp(r.standard_normal(n), *airband), air) * g)
    if hum:
        t = tarr(n)
        h = (np.sin(TAU * 2 * humf * t) + 0.3 * np.sin(TAU * 4 * humf * t + 1.0)) * hum
        mx.add(h, 0.0, 0.0, 1.0)
    return mx


# ======================================================================== BEDS
# ---- winds
W_WIND = dict(rate=0.12, depth=0.7, band=(110, 1300), rum=0.4, hiss=0.12, nwh=2, whf=(450, 900), wh=0.10)
W_RIDGE = dict(rate=0.10, depth=0.85, band=(90, 1600), rum=0.55, hiss=0.22, hband=(2500, 9000), nwh=4,
               whf=(550, 1300), wh=0.16, whthr=1.0, grit=0.05, bpow=1.2)
W_WINTER = dict(rate=0.09, depth=0.8, band=(150, 1800), rum=0.35, hiss=0.3, hband=(3000, 9500), nwh=3,
                whf=(380, 760), wh=0.18, whbw=18, whthr=1.0, grit=0.06)
W_HIGHMTN = dict(rate=0.14, depth=0.9, band=(80, 1500), rum=0.7, hiss=0.25, nwh=3, whf=(700, 1500), wh=0.14,
                 whthr=1.05, grit=0.07, bpow=1.3)
W_HIGH = dict(rate=0.2, depth=1.0, band=(70, 1200), rum=0.9, rumf=110, hiss=0.22, nwh=2, whf=(400, 800),
              wh=0.12, bpow=1.4, grit=0.05)
W_PLATEAU = dict(rate=0.07, depth=0.45, band=(140, 2000), rum=0.3, hiss=0.22, nwh=2, whf=(300, 520),
                 wh=0.09, whbw=15, whthr=0.95, grit=0.08)
W_MTN = dict(rate=0.11, depth=0.75, band=(100, 1400), rum=0.5, hiss=0.17, nwh=3, whf=(500, 1100), wh=0.12)
W_VALLEY = dict(rate=0.08, depth=0.55, band=(80, 900), rum=0.3, hiss=0.06, nwh=1, whf=(300, 450), wh=0.05,
                leaves=0.10, verb=(1.6, 0.25, 2500))
W_EVENING = dict(rate=0.09, depth=0.6, band=(120, 1200), rum=0.2, hiss=0.07, nwh=0, leaves=0.22)
W_MORNING = dict(rate=0.08, depth=0.5, band=(150, 1500), rum=0.2, hiss=0.08, nwh=1, whf=(600, 800), wh=0.04,
                 leaves=0.06)
W_STONE = dict(rate=0.1, depth=0.55, band=(250, 2500), rum=0.12, hiss=0.12, hband=(2500, 7000), nwh=1,
               whf=(900, 1300), wh=0.05, whthr=1.0, grit=0.12, verb=(0.5, 0.25, 4500))
W_APRON = dict(rate=0.09, depth=0.5, band=(150, 1800), rum=0.25, rumf=70, hiss=0.1, nwh=1, whf=(250, 360),
               wh=0.06, whbw=12, whthr=0.9, verb=(1.2, 0.12, 2500))


def gen_morning(seed, n):
    r = rng(seed)
    mx, g = wind_layers(r, n, W_MORNING)
    dur = n / SR
    for _ in range(int(dur / 4)):
        c = bird_call(r, int(r.choice([1, 3])))
        c = verb_mono(lp(c, 3000, 2), r, 1.5, 0.7, 3000)
        mx.add(c, r.uniform(0, dur - 2), r.uniform(-0.9, 0.9), r.uniform(0.012, 0.03))
    return mx.out()


def gen_hut(seed, n):
    """inside a snowbound plank hut: wind muffled by the walls, buffets, creaks, window rattle, a howl at the gaps"""
    r = rng(seed)
    dur = n / SR
    out, g = wind_layers(r, n, dict(rate=0.13, depth=1.0, band=(60, 900), rum=0.9, hiss=0.05, nwh=0, bpow=1.4))
    out.lowpass(650, 2)
    mx = Mix(n)
    mx.L += out.L
    mx.R += out.R
    howl = narrow(r, n, 520 * (1 + 0.15 * (g - 1)), 14) * np.clip(g - 1.0, 0, None) ** 1.5
    mx.add(howl, 0, 0.3, 0.25)
    peaks = np.where((g[1:] > 1.5) & (g[:-1] <= 1.5))[0]
    for i in peaks:
        t0 = i / SR
        m = int(0.6 * SR)
        thump = sd(lp(r.standard_normal(m), 110, 2)) * np.clip(tarr(m) / 0.05, 0, 1) * ex(m, 0.15)
        mx.add(thump, t0, r.uniform(-0.4, 0.4), 0.8)
        m2 = int(r.uniform(0.4, 1.0) * SR)
        rate = 18 + 6 * r.random()
        rat = poisson(r, m2, rate, 0.3) * 0 + np.zeros(m2)
        k = (np.arange(m2) % int(SR / rate)) == 0
        rat[k] = 1.0 + 0.4 * r.standard_normal(k.sum())
        rk = modes([r.uniform(1400, 2200), r.uniform(2800, 3600)], [0.006, 0.004], [1.0, 0.5], 0.02)
        rattle = fftconv(rat, rk)[:m2] * hann(m2, 0.8)
        mx.add(rattle, t0 + 0.05, r.uniform(-0.6, 0.6), 0.25)
    for _ in range(int(dur / 3.5)):
        mx.add(wood_creak(r), r.uniform(0, dur - 1), r.uniform(-0.7, 0.7), r.uniform(0.10, 0.20))
    mx.room(r, 0.35, 0.15, 3000)
    return mx.out()


def gen_snow_plume(seed, n):
    r = rng(seed)
    mx, g = wind_layers(r, n, dict(rate=0.15, depth=0.9, band=(100, 1200), rum=0.5, hiss=0.1, nwh=1,
                                   whf=(600, 900), wh=0.08))
    g2 = np.clip(g, 0, None) ** 1.5
    g2 /= g2.mean()
    mx.both(lambda c: (sd(bp(r.standard_normal(n), 3000, 11000, 3), 0.55)
                       + sd(bp(poisson(r, n, 6000 * g2, 0.5), 2500, 10000), 0.35)) * g2)
    return mx.out()


def gen_flag(heavy):
    def gen(seed, n):
        r = rng(seed)
        dur = n / SR
        mx, g = wind_layers(r, n, dict(rate=0.12, depth=0.6, band=(120, 1200), rum=0.2, hiss=0.05, nwh=0))
        t = tarr(n)
        rate = (2.5 if heavy else 5.0) * (0.7 + 0.3 * g)
        ph = TAU * np.cumsum(rate) / SR
        flut = (0.5 + 0.5 * np.sin(ph)) ** (3 if heavy else 4)
        lo, hi = (120, 1600) if heavy else (200, 3200)
        mx.both(lambda c: sd(bp(r.standard_normal(n), lo, hi, 2), 0.9) * (0.25 + flut) * g ** 1.3
                + sd(bp(poisson(r, n, (900 if heavy else 1800) * flut * g, 0.6), 800, 5000), 0.25) * g)
        # snaps at the peak of each luff
        idx = np.nonzero(np.diff(np.floor(ph / TAU)))[0]
        for i in idx:
            if r.random() < (0.35 if heavy else 0.6):
                s = nb(r, 0.12, 150 if heavy else 400, 2500 if heavy else 5000, 0.02 if heavy else 0.012, atk=0.002)
                mx.add(s, i / SR + r.uniform(0, 0.05), r.uniform(-0.3, 0.3), (0.35 if heavy else 0.4) * g[i])
        if not heavy:   # halyard clink against the pole
            tt = r.uniform(0.5, 3)
            while tt < dur:
                mx.add(modes([r.uniform(1800, 2400), 4900, 7300], [0.15, 0.06, 0.03], [1, .4, .2], 0.4), tt, 0.2, 0.08)
                tt += r.uniform(1.5, 6)
        return mx.out()
    return gen


def gen_paper_flap(seed, n):
    """a map corner lifting and slapping down in the wind on a pass"""
    r = rng(seed)
    dur = n / SR
    mx, g = wind_layers(r, n, dict(W_HIGHMTN, nwh=1))
    mx.L *= 0.5
    mx.R *= 0.5
    t = 0.4
    while t < dur:
        k = int(r.integers(2, 7))
        for j in range(k):
            d = r.uniform(0.06, 0.16)
            rate = 150 + 1600 * r.random()
            m = int(d * SR)
            c = sd(bp(poisson(r, m, rate, 0.8) + 0.25 * r.standard_normal(m), 1200, 8500)) * hann(m, 0.6)
            slap = nb(r, 0.06, 300, 3000, 0.008, atk=0.001) * 0.6
            mx.add(addl(c * 0.6, slap), t, r.uniform(-0.15, 0.15), r.uniform(0.25, 0.5))
            t += d + r.uniform(0.03, 0.25)
        t += r.uniform(0.6, 3.0)
    return mx.out()


# ---- water
def gen_surf(calm):
    def gen(seed, n):
        r = rng(seed)
        dur = n / SR
        mx = Mix(n)
        mx.both(lambda c: sd(bp(pinkish(r.standard_normal(n)), 80, 2500 if calm else 4000), 0.25 if calm else 0.35)
                * (0.8 + 0.2 * gust(r, n, 0.1, 0.5)))
        t = r.uniform(0, 2)
        while t < dur + 4:
            a = r.uniform(0.6, 1.0) * (0.5 if calm else 1.0)
            m = int(8 * SR)
            tt = tarr(m)
            rise = r.uniform(0.3, 0.7)
            env = np.where(tt < rise, (tt / rise) ** 2, np.exp(-(tt - rise) / r.uniform(0.9, 1.6)))
            crash = sd(bp(pinkish(r.standard_normal(m)), 60, 2200 if calm else 3500)) * env
            wenv = np.clip((tt - rise * 0.8) / 0.6, 0, 1) * np.exp(-np.clip(tt - rise, 0, None) / r.uniform(2.0, 3.2))
            wash = (sd(bp(r.standard_normal(m), 1500, 9000)) * 0.5 +
                    sd(bp(poisson(r, m, 1500 * wenv + 10, 0.7), 2000, 9000)) * 0.35) * wenv
            if calm:   # a slap on the fort wall
                sl = nb(r, 0.4, 100, 1500, 0.08, atk=0.01)
                mx.add(sl, t + rise, r.uniform(-0.5, 0.5), 0.6 * a)
            mx.add(crash * (0.9 if not calm else 0.5) + wash * (0.6 if not calm else 0.35), t, r.uniform(-0.6, 0.6), a)
            t += r.uniform(7, 11) if not calm else r.uniform(4.5, 7.5)
        if calm:
            mx.lowpass(3000)
        mx.room(r, 1.2, 0.12, 3000)
        return mx.out()
    return gen


def gen_lapping(seed, n, slaps=False, creaks=False, flow=0.0):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    g = gust(r, n, 0.12, 0.5)
    mx.both(lambda c: sd(bp(r.standard_normal(n), 250, 2800), 0.10) * g + sd(lp(pinkish(r.standard_normal(n)), 300, 2), 0.04))
    if flow:
        mx.both(lambda c: sd(bp(pinkish(r.standard_normal(n)), 150, 1800), flow) * (0.85 + 0.15 * gust(r, n, 0.3, 0.6)))
    t = 0.5
    while t < dur:
        rise = r.uniform(0.25, 0.5)
        fall = r.uniform(0.6, 1.3)
        n2 = int((rise + fall) * SR)
        tt = tarr(n2)
        env = np.where(tt < rise, (tt / rise) ** 1.6, np.exp(-(tt - rise) / (fall / 3.2)))
        w = sd(bp(r.standard_normal(n2), 140, r.uniform(700, 1500), 2)) * env
        mx.add(w, t, r.uniform(-0.7, 0.7), r.uniform(0.18, 0.4))
        for _ in range(int(r.integers(0, 3))):
            mx.add(bubble(r, r.uniform(350, 1200), 1.2, 0.1, 0.025), t + rise + r.uniform(0, 0.6),
                   r.uniform(-0.8, 0.8), r.uniform(0.04, 0.12))
        if slaps and r.random() < 0.5:
            hull = addl(nb(r, 0.25, 90, 900, 0.05, atk=0.004), modes([r.uniform(140, 220)], [0.06], [0.6], 0.25))
            mx.add(hull, t + rise * 0.9, r.uniform(-0.6, 0.6), r.uniform(0.25, 0.45))
        t += r.uniform(1.2, 2.8)
    if creaks:
        for _ in range(int(dur / 4)):
            mx.add(wood_creak(r, r.uniform(0.6, 1.4)), r.uniform(0, dur - 1.5), r.uniform(-0.8, 0.8), r.uniform(0.04, 0.09))
        for _ in range(int(dur / 6)):   # a rope or block knocking on a mast
            mx.add(modes([r.uniform(500, 800), 1900], [0.03, 0.01], [1, .3], 0.1), r.uniform(0, dur), r.uniform(-0.9, 0.9), 0.06)
    return mx.out()


def gen_river(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    mx.both(lambda c: sd(bp(pinkish(r.standard_normal(n)), 90, 1400), 0.5) * gust(r, n, 0.15, 0.35)
            + sd(bp(r.standard_normal(n), 1500, 5000), 0.05))
    for _ in range(int(dur * 9)):
        mx.add(bubble(r, r.uniform(180, 700), r.uniform(0.4, 1.2), r.uniform(0.05, 0.14), r.uniform(0.02, 0.05)),
               r.uniform(0, dur), r.uniform(-0.9, 0.9), r.uniform(0.03, 0.12))
    mx.room(r, 0.9, 0.15, 2500)
    return mx.out()


def gen_trickle(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    mx.both(lambda c: sd(bp(r.standard_normal(n), 1200, 6000), 0.05) * gust(r, n, 0.4, 0.4))
    for _ in range(int(dur * 45)):
        mx.add(bubble(r, r.uniform(600, 2200), r.uniform(0.5, 1.6), r.uniform(0.02, 0.06), r.uniform(0.006, 0.02)),
               r.uniform(0, dur), r.uniform(-0.5, 0.5), float(np.exp(0.6 * r.standard_normal())) * 0.08)
    mx.room(r, 0.4, 0.15, 5000)
    return mx.out()


def gen_rushing(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    mx.both(lambda c: sd(bp(pinkish(r.standard_normal(n)), 50, 6000), 1.0) * (0.85 + 0.15 * gust(r, n, 2.5, 0.5))
            + sd(lp(r.standard_normal(n), 120, 2), 0.6) * gust(r, n, 0.4, 0.4)
            + sd(bp(r.standard_normal(n), 2500, 10000), 0.35) * gust(r, n, 1.5, 0.4))
    for _ in range(int(dur * 60)):
        mx.add(bubble(r, r.uniform(150, 900), r.uniform(0.5, 1.5), r.uniform(0.03, 0.1), r.uniform(0.01, 0.03)),
               r.uniform(0, dur), r.uniform(-0.9, 0.9), r.uniform(0.05, 0.2))
    mx.room(r, 1.0, 0.15, 3000)
    return mx.out()


def gen_rain(window):
    def gen(seed, n):
        r = rng(seed)
        dur = n / SR
        mx = Mix(n)
        g = gust(r, n, 0.08, 0.5)
        if not window:
            mx.both(lambda c: 0.55 * sd(bp(r.standard_normal(n), 800, 9000)) * (0.85 + 0.15 * g)
                    + 0.4 * sd(bp(poisson(r, n, 3500, 0.5), 1200, 8000)) * (0.85 + 0.15 * g)
                    + 0.25 * sd(lp(r.standard_normal(n), 350, 2)))
            for _ in range(int(dur * 14)):   # heavy drops off leaves
                d = addl(nb(r, 0.06, 300, 1800, 0.012, atk=0.001), modes([r.uniform(500, 1400)], [0.01], [0.4], 0.05))
                mx.add(d, r.uniform(0, dur), r.uniform(-1, 1), float(np.exp(0.6 * r.standard_normal())) * 0.12)
            mx.room(r, 0.8, 0.1, 4000)
        else:
            mx.both(lambda c: 0.35 * sd(lp(bp(r.standard_normal(n), 150, 4000), 1300, 2)) * (0.8 + 0.2 * g)
                    + 0.1 * sd(lp(r.standard_normal(n), 200, 2)))
            rate = 30 * g ** 1.5
            ticks = []
            for i in range(24):
                f = r.uniform(2400, 6000)
                y = modes([f, f * 1.6], [r.uniform(0.0015, 0.004), 0.0015], [1.0, 0.4], 0.03, ph=[r.random() * 6, r.random() * 6])
                y[: int(0.0008 * SR)] += r.standard_normal(int(0.0008 * SR)) * 0.5
                y += nb(r, 0.03, 300, 1500, 0.004) * 0.25
                ticks.append(y)
            hits = np.nonzero(r.random(n) < rate / SR)[0]
            for i in hits:
                mx.add(ticks[int(r.integers(0, 24))], i / SR, r.uniform(-0.8, 0.8), float(np.exp(0.6 * r.standard_normal())) * 0.18)
            for _ in range(int(dur / 3)):   # a rivulet running down the pane
                m = int(r.uniform(0.6, 1.5) * SR)
                tr = sd(bp(r.standard_normal(m), 1500, 5000)) * hann(m, 1.5) * 0.05
                mx.add(tr, r.uniform(0, dur - 1.5), r.uniform(-0.6, 0.6), 1.0)
            mx.room(r, 0.35, 0.12, 5000)
        return mx.out()
    return gen


# ---- flames
def gen_flame(kind):
    """kind: lamp (one small steady oil lamp), many (a row of lamps in a breeze), lantern (kerosene hurricane lantern)"""
    def gen(seed, n):
        r = rng(seed)
        dur = n / SR
        mx = Mix(n)
        fast, depth, slowd, bodyg, hissg, pops = {
            "lamp": (4.0, 0.3, 0.3, 0.30, 0.05, 0.15),
            "many": (7.0, 0.55, 0.7, 0.30, 0.09, 0.8),
            "lantern": (3.0, 0.15, 0.2, 0.30, 0.14, 0.25)}[kind]
        for ch in range(2):
            fl = np.exp(depth * slow(r, n, fast)) * np.exp(slowd * slow(r, n, 1.2))
            lo, hi = (90, 700) if kind != "lantern" else (120, 1500)
            body = sd(bp(pinkish(r.standard_normal(n)), lo, hi), bodyg) * fl
            hiss = sd(bp(r.standard_normal(n), 2500, 7500), hissg) * fl
            air = sd(lp(r.standard_normal(n), 60, 2), 0.08)
            crk = lp(hp(poisson(r, n, 5 * pops * 6, 0.8), 1200), 6000) * 0.08
            buf = body + hiss + air + crk
            if ch == 0:
                mx.L += buf
            else:
                mx.R += buf
        for _ in range(int(dur * pops)):
            pop = nb(r, 0.08, 200, 1100, r.uniform(0.008, 0.02), atk=0.001)
            mx.add(pop, r.uniform(0, dur), r.uniform(-0.6, 0.6) if kind == "many" else r.uniform(-0.2, 0.2),
                   r.uniform(0.05, 0.16))
        if kind == "many":
            w, _ = wind_layers(r, n, dict(rate=0.1, depth=0.6, band=(150, 1200), rum=0.1, hiss=0.05, nwh=0))
            mx.L += 0.25 * w.L
            mx.R += 0.25 * w.R
        if kind == "lantern":   # glass chimney tick as it warms
            for _ in range(int(dur / 5)):
                mx.add(modes([r.uniform(3000, 4500)], [0.01], [1.0], 0.04), r.uniform(0, dur), 0.0, 0.03)
        mx.room(r, 0.3, 0.08, 4000)
        return mx.out()
    return gen


# ---- rooms, halls, crowds
def gen_quiet_room(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = room_bed(r, n, low=0.35, lowf=350, air=0.04)
    for _ in range(int(dur / 6)):
        mx.add(nb(r, 0.06, 300, 1500, 0.01), r.uniform(0, dur), r.uniform(-0.7, 0.7), r.uniform(0.01, 0.025))
    mx.room(r, 0.4, 0.1, 3000)
    return mx.out()


def gen_chamber_hush(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = room_bed(r, n, low=0.45, lowf=220, air=0.025, airband=(600, 2500), breathe=0.25)
    ev = Mix(n)
    for _ in range(int(dur / 7)):
        ev.add(lp(cough(r), 2500, 2), r.uniform(0, dur - 1), r.uniform(-0.9, 0.9), r.uniform(0.02, 0.04))
    for _ in range(int(dur / 5)):
        ev.add(wood_creak(r), r.uniform(0, dur - 1), r.uniform(-0.9, 0.9), r.uniform(0.01, 0.03))
    ev.room(r, 2.4, 0.6, 2500)
    mx.L += ev.L
    mx.R += ev.R
    return mx.out()


def paper_handling(r, d=0.6):
    m = int(d * SR)
    t = tarr(m)
    rate = 100 + 700 * np.exp(-((t - d / 2) / (d / 4)) ** 2)
    return sd(bp(poisson(r, m, rate, 0.9), 1800, 8000)) * hann(m, 1) * 0.5


def gen_hall(seed, n, murmur=0, rt=1.8, coughs=1.0, lpf=1800, low=0.15):
    r = rng(seed)
    dur = n / SR
    mx = room_bed(r, n, low=low, lowf=260, air=0.03, breathe=0.3)
    ev = Mix(n)
    for _ in range(int(dur / 4 * coughs)):
        ev.add(lp(cough(r), 3000, 2), r.uniform(0, dur - 1), r.uniform(-0.9, 0.9), r.uniform(0.04, 0.09))
    for _ in range(int(dur / 2.5)):
        ev.add(wood_creak(r), r.uniform(0, dur - 1), r.uniform(-0.9, 0.9), r.uniform(0.02, 0.05))
    for _ in range(int(dur / 3)):
        ev.add(paper_handling(r, r.uniform(0.3, 0.9)), r.uniform(0, dur - 1), r.uniform(-0.9, 0.9), r.uniform(0.02, 0.05))
    for _ in range(int(dur / 8)):   # a few far footsteps on a wooden floor
        t0 = r.uniform(0, dur - 3)
        for j in range(int(r.integers(3, 6))):
            ev.add(step_sandal(r, 0.6), t0 + j * r.uniform(0.5, 0.6), r.uniform(-0.8, 0.8), 0.03)
    if murmur:
        babble(r, ev, dur, int(dur * murmur), lpf=lpf, gain=(0.02, 0.06), rate=(0.8, 1.05))
    ev.room(r, rt, 0.7, 2800)
    mx.L += ev.L
    mx.R += ev.R
    return mx.out()


def gen_crowd(seed, n, density, lpf, rt, wet, gain=(0.04, 0.10), shuffle=0.0, low=0.06, calls=0):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    g = gust(r, n, 0.15, 0.3)
    mx.both(lambda c: 0.08 * sd(bp(r.standard_normal(n), 250, min(lpf, 2400), 2)) * np.exp(0.35 * slow(r, n, 4.0)) * g
            + sd(lp(pinkish(r.standard_normal(n)), 250, 2), low))
    babble(r, mx, dur, int(dur * density), lpf=lpf, gain=gain)
    for _ in range(int(dur * shuffle)):
        mx.add(lp(scuff(r), 2500, 2), r.uniform(0, dur), r.uniform(-1, 1), r.uniform(0.02, 0.05))
    for _ in range(calls):
        c = lp(cheer_voice(r), lpf, 2)
        mx.add(c, r.uniform(0, dur - 2), r.uniform(-0.9, 0.9), r.uniform(0.05, 0.1))
    mx.room(r, rt, wet, 2500)
    return mx.out()


def gen_hushed(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    w, _ = wind_layers(r, n, dict(rate=0.08, depth=0.4, band=(150, 1200), rum=0.2, hiss=0.04, nwh=0))
    mx.L += 0.25 * w.L
    mx.R += 0.25 * w.R
    babble(r, mx, dur, int(dur * 2.2), lpf=1100, gain=(0.02, 0.05), rate=(0.7, 0.9))
    for _ in range(int(dur * 6)):
        mx.add(lp(scuff(r), 2200, 2), r.uniform(0, dur), r.uniform(-1, 1), r.uniform(0.02, 0.06))
    for _ in range(int(dur / 3)):
        mx.add(lp(cough(r), 2200, 2), r.uniform(0, dur - 1), r.uniform(-1, 1), r.uniform(0.03, 0.06))
    for _ in range(int(dur / 4)):   # sniffles
        mx.add(nb(r, 0.12, 900, 4000, 0.04, atk=0.02), r.uniform(0, dur), r.uniform(-1, 1), 0.02)
    mx.room(r, 1.6, 0.35, 2500)
    return mx.out()


def gen_cheering(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    t = tarr(n)
    sw = np.zeros(n) + 0.25
    centres = [1.6] + list(np.arange(8.0, dur + 8, 7.5) + r.uniform(-1.5, 1.5, len(np.arange(8.0, dur + 8, 7.5))))
    for c in centres:
        sw += r.uniform(0.6, 1.0) * np.exp(-0.5 * ((t - c) / r.uniform(1.4, 2.2)) ** 2)
    # applause: dense clustered claps
    clap = poisson(r, n, 900 * sw, 0.5)
    mx.both(lambda ch: sd(bp(poisson(r, n, 900 * sw, 0.5) + 0.0 * clap, 900, 4500), 0.18) * sw
            + sd(bp(r.standard_normal(n), 300, 2500), 0.06) * sw
            + sd(lp(pinkish(r.standard_normal(n)), 250, 2), 0.04))
    for _ in range(int(dur * 45)):
        tt = r.uniform(-1, dur)
        i = int(np.clip(tt, 0, dur - 1e-3) * SR)
        if r.random() > sw[i] / sw.max():
            continue
        c = lp(cheer_voice(r), 2400, 2)
        mx.add(c, tt, r.uniform(-1, 1), r.uniform(0.03, 0.08))
    mx.lowpass(2600)
    mx.room(r, 1.5, 0.45, 2500)
    return mx.out()


# ---- engines and machines
def gen_aircraft(mode):
    """mode: approach (Dakota landing, twin radials), idle (Dakota idling), propidle (one nearer transport idling)"""
    def gen(seed, n):
        r = rng(seed)
        mx = Mix(n)
        for k, pan in enumerate((-0.45, 0.45)):
            if mode == "approach":
                rpm = 1750 * (1 + 0.03 * slow(r, n, 0.15) + 0.004 * k)
                e = prop_engine(r, n, rpm, prop=0.6)
                e = lp(e, 2200, 2)
                g = 1.0
            elif mode == "idle":
                rpm = 650 * (1 + 0.04 * slow(r, n, 0.6) + 0.02 * k)
                e = prop_engine(r, n, rpm, prop=0.9, rough=0.35, khi=1400)
                g = 1.0
            else:
                rpm = 900 * (1 + 0.03 * slow(r, n, 0.5))
                e = prop_engine(r, n, rpm, ncyl=9, prop=1.1, rough=0.3, khi=2000)
                g = 1.0 if k == 0 else 0.35
            mx.add(e, 0.0, pan, g)
        if mode == "approach":
            w = sd(bp(r.standard_normal(n), 300, 3000), 0.25) * (0.8 + 0.2 * gust(r, n, 0.2, 0.5))
            mx.add(w, 0.0, 0.0, 1.0)
            mx.room(r, 1.5, 0.25, 2000)
        else:
            mx.room(r, 0.9, 0.15, 3000)
        return mx.out()
    return gen


def gen_trucks(distant, dirt=False):
    def gen(seed, n):
        r = rng(seed)
        dur = n / SR
        mx = Mix(n)
        k_veh = 4 if distant else 5
        t = tarr(n)
        for k in range(k_veh):
            rpm = (1900 + 300 * r.random()) * (1 + 0.06 * slow(r, n, 0.12))
            # gear change dips
            for gc in r.uniform(0, dur, int(dur / 12)):
                rpm *= 1 - 0.18 * np.exp(-0.5 * ((t - gc) / 0.6) ** 2)
            e = petrol6(r, n, rpm)
            whine = np.sin(TAU * np.cumsum(rpm * 14 / 60.0) / SR) * 0.06
            tyre = sd(bp(r.standard_normal(n), 120, 900)) * 0.5
            per = r.uniform(9, 16)
            ph0 = r.uniform(0, per)
            near = 0.45 + 0.55 * (0.5 + 0.5 * np.cos(TAU * (t + ph0) / per)) ** 2
            v = (e + whine + tyre) * near
            if dirt:
                grit = sd(bp(poisson(r, n, 1500 * near, 0.7), 700, 5000)) * 0.35 * near
                rat = sd(bp(poisson(r, n, 25 * near, 0.6), 1500, 5000)) * 0.15
                v = v + grit + rat
            mx.add(v, 0.0, r.uniform(-0.7, 0.7), r.uniform(0.6, 1.0))
        if distant:
            mx.lowpass(650, 2)
            mx.room(r, 2.2, 0.45, 1200)
        else:
            mx.lowpass(3500 if dirt else 2800, 2)
            mx.room(r, 0.9, 0.15, 2500)
        return mx.out()
    return gen


def gen_tank(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    t = tarr(n)
    rpm = 1100 * (1 + 0.12 * slow(r, n, 0.1))
    e = radial(r, n, 12 * rpm / 120.0, 12, 0.2, 0.2, 70, 2500, 0.003)
    knock = sd(bp(poisson(r, n, 6 * rpm / 60.0, 0.4), 1500, 4500)) * 0.15
    links = np.zeros(n)
    rate = 9.0 * (1 + 0.1 * slow(r, n, 0.1))
    ph = np.cumsum(rate) / SR
    idx = np.nonzero(np.diff(np.floor(ph)))[0]
    links[idx] = 1 + 0.4 * r.standard_normal(len(idx))
    ker = modes([360, 830, 1520, 2650], [0.04, 0.03, 0.02, 0.012], [1, .7, .5, .3], 0.08)
    clank = sd(fftconv(links, ker)[:n]) * 0.5
    squeal = narrow(r, n, 2100 * (1 + 0.05 * slow(r, n, 0.5)), 40) * np.clip(slow(r, n, 0.15) - 0.8, 0, None) * 0.15
    v = e + knock + clank + squeal
    mx.add(v, 0.0, 0.1, 1.0)
    mx.lowpass(1300, 2)
    echo(mx, r, [(0.13, 0.35, 0.3), (0.29, 0.25, 0.6), (0.52, 0.15, 0.4)], 1000)
    mx.room(r, 1.8, 0.3, 1500)
    return mx.out()


def gen_steam_train(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    rate = 4.6 * (1 + 0.02 * slow(r, n, 0.1))
    ph = np.cumsum(rate) / SR
    idx = np.nonzero(np.diff(np.floor(ph)))[0]
    acc = [1.0, 0.65, 0.85, 0.55]
    for j, i in enumerate(idx):
        c = nb(r, 0.35, 120, 3200, r.uniform(0.07, 0.1), atk=0.006) + 0.4 * nb(r, 0.35, 60, 400, 0.08, atk=0.01)
        mx.add(c, i / SR + r.uniform(-0.01, 0.01), 0.1, acc[j % 4] * r.uniform(0.85, 1.0))
    mx.both(lambda c: sd(bp(r.standard_normal(n), 40, 600), 0.4) + sd(bp(r.standard_normal(n), 2500, 7000), 0.08))
    # rail joints: da-dum pairs for each bogie
    t = 0.3
    while t < dur:
        for off in (0.0, 0.11, 1.1, 1.21):
            k = addl(modes([r.uniform(700, 1100), 1900], [0.02, 0.01], [1, .4], 0.06), nb(r, 0.06, 300, 3000, 0.008) * 0.6)
            mx.add(k, t + off, -0.1, 0.45)
        t += r.uniform(1.75, 1.95)
    # one distant whistle near the start
    wd = 1.7
    m = int(wd * SR)
    tw = tarr(m)
    f = 720 * (1 + 0.03 * np.clip(tw / 0.15, 0, 1) - 0.03)
    env = np.clip(tw / 0.12, 0, 1) * np.clip((wd - tw) / 0.25, 0, 1)
    wh = (tone_f(f, (1.0, 0.25, 0.1)) + 0.4 * narrow(r, m, f, 60)) * env
    wh += sd(bp(r.standard_normal(m), 1000, 5000)) * env * 0.15
    mx.add(wh, 0.8, -0.2, 0.9)
    mx.lowpass(2600, 2)
    mx.room(r, 1.6, 0.35, 2500)
    return mx.out()


def gen_press(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    rate = 4.2
    ph = np.cumsum(np.full(n, rate)) / SR
    idx = np.nonzero(np.diff(np.floor(ph)))[0]
    for i in idx:
        t0 = i / SR
        th = modes([r.uniform(85, 95), 210], [0.06, 0.03], [1, .4], 0.2) + nb(r, 0.2, 60, 600, 0.03) * 0.5
        mx.add(th, t0, -0.2, 0.7)
        cl = addl(modes([1150, 2380, 3700], [0.02, 0.012, 0.008], [1, .6, .3], 0.06), nb(r, 0.06, 1500, 6000, 0.006) * 0.6)
        mx.add(cl, t0 + 0.5 / rate + r.uniform(-0.005, 0.005), 0.25, 0.35)
    t = tarr(n)
    gear = (np.sin(TAU * rate * 48 * t) + 0.4 * np.sin(TAU * rate * 96 * t)) * (0.7 + 0.3 * np.sin(TAU * rate * t))
    mx.add(gear * 0.06, 0, 0.0, 1.0)
    mx.both(lambda c: sd(bp(r.standard_normal(n), 1200, 7000), 0.35) * (0.85 + 0.15 * np.sin(TAU * rate * t + c))
            + sd(bp(r.standard_normal(n), 100, 800), 0.3)
            + sd(bp(poisson(r, n, 60, 0.5), 2000, 6000), 0.08))
    mx.room(r, 1.2, 0.3, 3500)
    return mx.out()


def gen_fan(seed, n):
    r = rng(seed)
    mx = room_bed(r, n, low=0.25, lowf=300, air=0.03, hum=0.0)
    t = tarr(n)
    rot = 4.8
    hum = (np.sin(TAU * 100 * t) + 0.35 * np.sin(TAU * 200 * t + 0.7) + 0.15 * np.sin(TAU * 300 * t)) * \
        (1 + 0.08 * np.sin(TAU * rot * t))
    mx.add(hum * 0.09, 0, 0.0, 1.0)
    sw = 0.45 + 0.55 * (0.5 + 0.5 * np.sin(TAU * 3 * rot * t)) ** 2
    mx.both(lambda c: sd(bp(r.standard_normal(n), 200, 1600), 0.22) * sw)
    tick = np.zeros(n)
    ph = np.floor(rot * t)
    tick[np.nonzero(np.diff(ph))[0]] = 1.0
    mx.add(fftconv(tick, modes([2600], [0.004], [1.0], 0.02))[:n] * 0.04, 0, 0.0, 1.0)
    mx.room(r, 0.9, 0.2, 3000)
    return mx.out()


def gen_radio_hiss(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    t = tarr(n)
    fade = np.exp(0.35 * slow(r, n, 0.25))
    hiss = sd(reson(bp(r.standard_normal(n), 150, 4500, 2), 1800, 2500), 1.0) * fade
    hum = (np.sin(TAU * 50 * t) + 0.5 * np.sin(TAU * 100 * t) + 0.25 * np.sin(TAU * 150 * t)) * 0.12
    het = np.sin(TAU * np.cumsum(1400 + 700 * slow(r, n, 0.05)) / SR) * 0.03 * np.clip(slow(r, n, 0.1), 0, None)
    crk = sd(bp(poisson(r, n, 1.5, 0.6), 500, 4000)) * 0.08
    v = hiss + hum + het + crk
    mx.add(v, 0, 0.0, 1.0)
    mx.room(r, 0.4, 0.12, 3500)
    return mx.out()


def gen_radio_static(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    t = tarr(n)
    env = np.full(n, 0.25)
    tt = 0.15
    while tt < dur:
        d = r.uniform(0.15, 0.9)
        a = r.uniform(0.6, 1.4)
        env += a * np.exp(-0.5 * ((t - tt - d / 2) / (d / 3)) ** 2)
        tt += d + r.uniform(0.2, 1.6)
    crk = poisson(r, n, 600 * env, 0.9)
    v = sd(bp(crk, 300, 3200)) * 0.8 + sd(bp(r.standard_normal(n), 300, 3200)) * env * 0.6
    v = np.tanh(1.8 * sd(v)) * 0.6
    v += sd(bp(r.standard_normal(n), 300, 3000)) * 0.12
    mx.add(v, 0, 0.0, 1.0)
    mx.room(r, 0.3, 0.06, 4000)
    return mx.out()


def gen_dial_tone(seed, n):
    r = rng(seed)
    t = tarr(n)
    tone = np.sin(TAU * 400 * t) * (0.55 + 0.45 * np.sin(TAU * 33 * t))
    tone = np.tanh(1.5 * tone)
    tone = reson(bp(tone, 300, 3400, 2), 1100, 900)
    mx = room_bed(r, n, low=0.2, lowf=300, air=0.02)
    mx.add(sd(tone, 0.5), 0, 0.15, 1.0)
    mx.room(r, 0.4, 0.15, 3500)
    return mx.out()


# ---- people, animals, paper
def gen_cart_column(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    t = tarr(n)
    mx.both(lambda c: sd(lp(pinkish(r.standard_normal(n)), 800, 2), 0.12))
    for _ in range(int(dur * 9)):
        mx.add(lp(scuff(r, r.uniform(0.5, 1.0)), 2600, 2), r.uniform(0, dur), r.uniform(-1, 1), r.uniform(0.05, 0.13))
    for k, pan in enumerate((-0.5, 0.4)):
        wob = 1 + 0.4 * np.sin(TAU * r.uniform(0.6, 0.9) * t + 0.5 * slow(r, n, 0.5))
        rum = sd(bp(r.standard_normal(n), 40, 400), 0.25) * wob
        grit = sd(bp(poisson(r, n, 500, 0.7), 700, 3500), 0.08) * wob
        mx.add(rum + grit, 0, pan, 1.0)
        tt = r.uniform(0, 3)
        while tt < dur:
            d = r.uniform(0.6, 1.4)
            cr = sd(bp(stick_slip(r, d, r.uniform(25, 40), r.uniform(18, 35),
                                  [(r.uniform(250, 350), 1.0, 0.04), (r.uniform(600, 800), 0.6, 0.03)]), 150, 1500)) * hann(int(d * SR), 0.7)
            mx.add(cr, tt, pan, r.uniform(0.08, 0.16))
            tt += d + r.uniform(1.0, 3.5)
        tt = r.uniform(0, 1)
        while tt < dur:   # small bullock neck bell, plodding
            mx.add(jingle_bell(r, r.uniform(1400, 1900), 0.3), tt, pan, 0.25)
            tt += r.uniform(0.6, 0.9)
    mx.lowpass(3000, 2)
    mx.room(r, 0.9, 0.2, 3000)
    return mx.out()


def gen_yak_bells(seed, n):
    r = rng(seed)
    dur = n / SR
    mx, g = wind_layers(r, n, dict(W_HIGHMTN, nwh=1, hiss=0.15))
    mx.L *= 0.12
    mx.R *= 0.12
    for k in range(6):
        f = r.uniform(480, 950)
        pan = r.uniform(-0.8, 0.8)
        dist = r.uniform(0.4, 1.0)
        stride = r.uniform(1.0, 1.3)
        tt = r.uniform(0, stride)
        while tt < dur:
            for j in range(int(r.choice([1, 1, 2, 3]))):
                mx.add(bell_clank(r, f, r.uniform(0.5, 1.0)), tt + j * r.uniform(0.07, 0.15), pan, 0.25 * dist)
            mx.add(lp(step_snow(r, 0.5), 1500, 2), tt + stride / 4, pan, 0.08 * dist)
            tt += stride / 2 * r.uniform(0.9, 1.1)
    for _ in range(int(dur / 2)):   # prayer flags snapping above the pass
        mx.add(nb(r, 0.1, 400, 4000, 0.015, atk=0.002), r.uniform(0, dur), r.uniform(-0.6, 0.6), 0.05)
    mx.room(r, 1.2, 0.2, 3500)
    return mx.out()


def pencil_stroke(r, d, lo=1200, hi=7000):
    m = int(d * SR)
    tt = tarr(m)
    grain = 0.35 + 0.65 * np.abs(sd(lp(r.standard_normal(m), 220, 2)))
    s = sd(bp(r.standard_normal(m) + 0.6 * poisson(r, m, 1800, 0.8), lo, hi)) * grain
    env = np.clip(tt / 0.02, 0, 1) * np.clip((d - tt) / 0.03, 0, 1)
    body = sd(bp(r.standard_normal(m), 250, 900)) * 0.18
    return (s + body) * env


def gen_pencil(seed, n):
    r = rng(seed)
    dur = n / SR
    mx = Mix(n)
    mx.both(lambda c: sd(lp(pinkish(r.standard_normal(n)), 400, 2), 0.02))
    t = 0.1
    while t < dur:
        k = int(r.integers(3, 11))
        base = r.uniform(0.08, 0.22)
        for j in range(k):
            d = base * r.uniform(0.8, 1.2)
            mx.add(pencil_stroke(r, d), t, r.uniform(-0.08, 0.08), r.uniform(0.6, 1.0))
            t += d + r.uniform(0.02, 0.07)
        if r.random() < 0.35:   # a longer contour line
            d = r.uniform(0.5, 1.3)
            mx.add(pencil_stroke(r, d) * (0.7 + 0.3 * np.sin(TAU * r.uniform(1, 3) * tarr(int(d * SR)))), t + 0.1, 0.0, 0.8)
            t += d + 0.1
        t += r.uniform(0.15, 1.1)
    mx.room(r, 0.25, 0.06, 5000)
    return mx.out()


# ---- one-shots
def gen_flyover(seed):
    r = rng(seed)
    dur = 9.0
    n = int(dur * SR)
    t = tarr(n)
    mx = Mix(n)
    c = 343.0
    for a in range(3):
        t0 = 3.4 + r.uniform(-0.4, 0.4)
        h = r.uniform(120, 170)
        v = r.uniform(70, 85)
        lat = r.uniform(-60, 60)
        x = v * (t - t0)
        rr = np.sqrt(x ** 2 + h ** 2 + lat ** 2)
        dop = c / (c + x * v / rr)
        near = (h / rr)
        for k in range(2):
            rpm = 2050 * (1 + 0.003 * k + 0.005 * a) * dop
            e = prop_engine(r, n, rpm, prop=0.7)
            bright = lp(e, 3500, 2) * near ** 0.5 + lp(e, 900, 2) * (1 - near ** 0.5)
            pan = np.clip(x / 120.0, -0.9, 0.9)
            ang = (pan + 1) * np.pi / 4
            mx.L += bright * near * np.cos(ang) * 0.6
            mx.R += bright * near * np.sin(ang) * 0.6
    mx.room(r, 1.6, 0.3, 2500)
    return mx.out()


def gen_wind_fading(seed):
    r = rng(seed)
    dur = 6.0
    n = int(dur * SR)
    mx, g = wind_layers(r, n, dict(W_MTN, depth=0.4))
    t = tarr(n)
    env = np.exp(-t / 1.5) * (1 - np.exp(-t / 0.05))
    mx.L *= env
    mx.R *= env
    return mx.out()


def gen_church_bell(seed):
    r = rng(seed)
    f = 330.0
    ratios = [0.5, 1.0, 1.183, 1.506, 2.0, 2.514, 2.662, 3.011, 4.166]
    amps = [0.6, 0.8, 0.7, 0.35, 1.0, 0.4, 0.3, 0.25, 0.15]
    taus = [3.5, 2.4, 2.0, 1.4, 1.6, 0.9, 0.8, 0.6, 0.4]
    mx = Mix(int(11 * SR))
    for k, t0 in enumerate((0.0, 2.6, 5.2)):
        fr, ta, am, ph = [], [], [], []
        for q, a, tau in zip(ratios, amps, taus):
            for det in (-0.4, 0.5):
                fr.append(f * q + det)
                ta.append(tau)
                am.append(a * 0.5)
                ph.append(r.random() * 6)
        y = modes(fr, ta, am, 6.0, ph)
        y[: int(0.004 * SR)] += r.standard_normal(int(0.004 * SR)) * 0.6
        y += fit(nb(r, 0.08, 800, 5000, 0.01, atk=0.0005) * 0.4, len(y))
        mx.add(y, t0, 0.15, 1.0 - 0.05 * k)
    mx.lowpass(4000, 2)
    mx.room(r, 2.2, 0.3, 3500)
    return mx.out()


def gen_crane(seed):
    r = rng(seed)
    dur = 6.0
    mx = Mix(int(dur * SR))
    tt = 0.1                       # winch pawl ratchet
    while tt < 1.7:
        mx.add(addl(modes([r.uniform(2200, 2600), 5100], [0.006, 0.003], [1, .4], 0.03), nb(r, 0.03, 1500, 6000, 0.003) * 0.4),
               tt, -0.2, 0.25)
        tt += 0.075 * r.uniform(0.95, 1.05)
    m = int(1.6 * SR)               # chain running
    rate = 45 * np.exp(-tarr(m) / 1.2)
    ch = np.zeros(m)
    for i in np.nonzero(r.random(m) < rate / SR)[0]:
        f = r.uniform(1400, 3800)
        y = modes([f, f * 2.3], [0.02, 0.01], [1, .4], 0.05, ph=[r.random() * 6, r.random() * 6])
        ch[i:i + len(y)] += y[: m - i] * r.uniform(0.3, 1.0)
    mx.add(ch, 1.8, 0.1, 0.35)
    for t0, a in ((1.75, 1.0), (3.4, 0.7)):   # heavy steel clanks
        y = modes([r.uniform(110, 130), 310, 640, 1120, 1900, 2950], [0.6, 0.45, 0.3, 0.2, 0.12, 0.06],
                  [0.8, 1.0, 0.7, 0.5, 0.3, 0.15], 2.0, ph=[r.random() * 6 for _ in range(6)])
        y[: int(0.004 * SR)] += r.standard_normal(int(0.004 * SR)) * 1.0
        mx.add(y, t0, r.uniform(-0.3, 0.3), a)
    echo(mx, r, [(0.38, 0.3, 0.5), (0.85, 0.15, 0.3)], 1500)
    mx.room(r, 1.0, 0.15, 4000)
    return mx.out()


def gen_ship_horn(seed):
    r = rng(seed)
    mx = Mix(int(9.5 * SR))
    for t0, d in ((0.0, 3.0), (3.8, 1.6)):
        m = int(d * SR)
        tt = tarr(m)
        f = 112 * (1 + 0.012 * np.clip(tt / 0.3, 0, 1)) * (1 + 0.003 * slow(r, m, 3))
        env = np.clip(tt / 0.18, 0, 1) ** 1.5 * np.clip((d - tt) / 0.3, 0, 1)
        y = np.zeros(m)
        ph = TAU * np.cumsum(f) / SR
        for h in range(1, 30):
            y += (1.0 / h ** 0.8) * np.sin(h * ph) * (0.4 + 1.0 / (1 + ((h * 112 - 600) / 400) ** 2))
        y = sd(y) + 0.15 * sd(bp(r.standard_normal(m), 300, 3000)) * env
        mx.add(y * env, t0, 0.2, 1.0)
    mx.lowpass(1200, 2)
    echo(mx, r, [(0.6, 0.25, 0.4), (1.4, 0.12, 0.6)], 800)
    mx.room(r, 2.5, 0.35, 1500)
    return mx.out()


def gen_siren(seed):
    """mechanical air-raid siren: rotor spin-up, wail, run-down; two chopper tones a minor third apart"""
    r = rng(seed)
    dur = 12.0
    n = int(dur * SR)
    t = tarr(n)
    sp = np.interp(t, [0, 0.3, 3.2, 7.5, 12.0], [0.15, 0.25, 1.0, 0.96, 0.2])
    sp = sp * (1 + 0.006 * slow(r, n, 0.6))
    y = np.zeros(n)
    for fbase, a in ((470, 1.0), (470 * 1.19, 0.7)):
        ph = TAU * np.cumsum(fbase * sp) / SR
        sq = np.tanh(3 * np.sin(ph))
        y += a * sq
    y = bp(y, 150, 3500)
    y = y * sp ** 1.5 + 0.1 * sd(bp(r.standard_normal(n), 400, 3000)) * sp
    mx = Mix(int((dur + 2) * SR))
    mx.add(y, 0, -0.1, 1.0)
    mx.lowpass(2200, 2)
    echo(mx, r, [(0.45, 0.35, 0.5), (1.1, 0.2, 0.4)], 1500)
    mx.room(r, 2.6, 0.45, 2000)
    return mx.out()


def gen_jeep_ticks(seed):
    r = rng(seed)
    dur = 6.0
    n = int(dur * SR)
    mx = room_bed(r, n, low=0.04, lowf=400, air=0.01)
    w, _ = wind_layers(r, n, dict(rate=0.1, depth=0.5, band=(150, 1000), rum=0.1, hiss=0.05, nwh=0))
    mx.L += 0.05 * w.L
    mx.R += 0.05 * w.R
    tt = 0.08
    gap = 0.2
    while tt < dur - 0.2:
        if r.random() < 0.7:
            f = r.uniform(2600, 4600)
        else:
            f = r.uniform(1100, 1600)
        y = modes([f, f * 2.6, f * 4.1], [r.uniform(0.006, 0.02), 0.005, 0.003], [1, .35, .15], 0.08,
                  ph=[r.random() * 6 for _ in range(3)])
        y[: int(0.0008 * SR)] += r.standard_normal(int(0.0008 * SR)) * 0.6
        mx.add(y, tt, r.uniform(-0.3, 0.3), r.uniform(0.4, 1.0))
        tt += gap * r.uniform(0.4, 1.8)
        gap = min(gap * 1.08, 0.9)
    mx.room(r, 0.6, 0.1, 6000)
    return mx.out()


def gen_steps_snow(seed):
    r = rng(seed)
    dur = 8.0
    mx = Mix(int(dur * SR))
    for k in range(4):                  # several walkers, slow, at a distance
        tt = r.uniform(0, 0.8)
        step = r.uniform(0.7, 0.85)
        pan = r.uniform(-0.5, 0.5)
        a = r.uniform(0.5, 1.0)
        i = 0
        while tt < dur - 0.4:
            mx.add(step_snow(r, r.uniform(0.75, 1.0)), tt, pan + 0.05 * (-1) ** i, a)
            tt += step * r.uniform(0.95, 1.05)
            i += 1
    mx.lowpass(5000, 2)
    mx.room(r, 0.7, 0.15, 4000)
    return mx.out()


def gen_quiet_steps(seed):
    r = rng(seed)
    dur = 8.0
    n = int(dur * SR)
    mx = room_bed(r, n, low=0.03, lowf=350, air=0.005)
    for k in range(3):
        tt = r.uniform(0, 2.5)
        step = r.uniform(0.6, 0.75)
        pan = r.uniform(-0.6, 0.6)
        a = r.uniform(0.5, 1.0)
        i = 0
        while tt < dur - 0.5:
            fn = step_bare if k == 1 else step_sandal
            mx.add(fn(r, r.uniform(0.6, 0.9)), tt, pan + 0.05 * (-1) ** i, a * 0.6)
            tt += step * r.uniform(0.92, 1.1)
            i += 1
    mx.room(r, 0.6, 0.25, 4000)
    return mx.out()


def gen_pigeon_wings(seed):
    r = rng(seed)
    dur = 5.0
    mx = Mix(int(dur * SR))
    for k, t0 in enumerate((0.05, 0.22, 0.41)):
        tt = t0
        rate = r.uniform(9, 10.5)
        a = 1.0
        pan = r.uniform(-0.5, 0.5)
        i = 0
        while tt < dur - 0.3 and a > 0.03:
            mx.add(flap_kernel(r, a, clap=i < 5 or r.random() < 0.3), tt, pan, 0.7)
            tt += 1.0 / rate
            rate = max(rate * 0.97, 6.0)
            a *= 0.93
            pan = float(np.clip(pan + r.uniform(-0.05, 0.05), -0.9, 0.9))
            i += 1
    mx.room(r, 0.9, 0.2, 4000)
    return mx.out()


def gen_pen_nib(seed):
    """a fountain-pen signature: thin, smooth nib strokes with cursive pressure swings"""
    r = rng(seed)
    dur = 5.0
    mx = Mix(int(dur * SR))
    t = 0.15
    while t < dur - 0.8:
        d = r.uniform(0.35, 1.1)
        m = int(d * SR)
        tt = tarr(m)
        press = 0.4 + 0.6 * (0.5 + 0.5 * np.sin(TAU * r.uniform(4, 7) * tt + r.random() * 6)) ** 1.5
        grain = 0.6 + 0.4 * np.abs(sd(lp(r.standard_normal(m), 300, 2)))
        s = sd(bp(r.standard_normal(m), 2200, 8000)) * press * grain
        env = np.clip(tt / 0.02, 0, 1) * np.clip((d - tt) / 0.03, 0, 1)
        res = sd(bp(r.standard_normal(m), 900, 1500)) * 0.12 * press
        mx.add((s + res) * env, t, 0.0, r.uniform(0.6, 1.0))
        if r.random() < 0.4:
            mx.add(nb(r, 0.02, 1500, 6000, 0.004), t, 0.0, 0.2)
        t += d + r.uniform(0.08, 0.4)
    mx.room(r, 0.25, 0.06, 6000)
    return mx.out()


def gen_brush(seed):
    """a soft sable brush laying a wash: smooth wet swishes with a faint bristle crackle"""
    r = rng(seed)
    dur = 6.0
    mx = Mix(int(dur * SR))
    t = 0.2
    while t < dur - 1.0:
        d = r.uniform(0.9, 1.6)
        m = int(d * SR)
        tt = tarr(m)
        env = np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 0.8
        sw = sd(bp(pinkish(r.standard_normal(m)), 400, 3800)) * env
        cr = sd(bp(poisson(r, m, 220, 0.6), 2500, 8000)) * env * 0.25
        wet = sd(bp(r.standard_normal(m), 150, 600)) * env * 0.2
        mx.add(sw + cr + wet, t, r.uniform(-0.1, 0.1), r.uniform(0.7, 1.0))
        if r.random() < 0.6:    # a dip and tap on the jar rim
            mx.add(modes([r.uniform(1800, 2600), 4400], [0.05, 0.02], [1, .3], 0.15), t + d + 0.1, 0.3, 0.08)
        t += d + r.uniform(0.3, 0.8)
    mx.room(r, 0.25, 0.07, 5000)
    return mx.out()


def gen_thunder(seed):
    r = rng(seed)
    n = int(7.6 * SR)
    t = tarr(n)
    mx = Mix(n)
    env = np.zeros(n)
    for c, w, a in [(0.9, 0.5, 1.0), (1.7, 0.7, 0.8), (2.6, 0.8, 0.9), (3.6, 1.0, 0.6), (4.8, 1.2, 0.4)]:
        env += a * np.exp(-0.5 * ((t - c) / w) ** 2)
    env *= np.exp(-np.clip(t - 2.0, 0, None) / 2.4)
    env *= (1 - np.exp(-t / 0.5))
    rum = sd(bp(r.standard_normal(n), 30, 140, 3)) * env
    mid = sd(bp(r.standard_normal(n), 160, 600, 2)) * (env ** 1.8) * 0.5
    sub = np.sin(TAU * (38 + 6 * slow(r, n, 0.8)).cumsum() / SR) * env * 0.5
    mx.add(rum + mid + sub, 0.0, -0.1, 1.0)
    mx.add(0.7 * sd(bp(r.standard_normal(n), 30, 160, 3)) * env, 0.012, 0.15, 0.6)
    return mx.out()


# ==================================================================== registry
def bedlen(longest):
    return max(30, int(np.ceil(1.5 * longest / 5.0)) * 5)


# key, plan name, kind, level (bed rms dBFS | one-shot peak dBFS), tail fade s, seed, fn, length s (beds), strength, method
SOUNDS = [
    # winds
    ("wind", "wind", "bed", -27, 0, 301, wind_bed(W_WIND), bedlen(10.58), "strong",
     "gusting pink-noise body 110-1300 Hz, low buffet rumble, high hiss and two gust-gated narrow-band whistles"),
    ("wind-on-the-ridge", "wind on the ridge", "bed", -25, 0, 302, wind_bed(W_RIDGE), bedlen(28.83), "strong",
     "strong cold ridge wind: deep gusts, four rock whistles that rise with each gust, snow-grit hiss"),
    ("winter-wind", "winter wind", "bed", -27, 0, 303, wind_bed(W_WINTER), bedlen(15.76), "strong",
     "thin bright winter wind with a strong 3-9.5 kHz hiss, three low moaning whistles, ice grit"),
    ("high-mountain-wind", "high mountain wind", "bed", -25, 0, 304, wind_bed(W_HIGHMTN), bedlen(11.99), "strong",
     "roaring high-altitude wind: heavy low buffets, fast gusts, three high whistles, blown grit"),
    ("high-wind", "high wind", "bed", -24, 0, 305, wind_bed(W_HIGH), bedlen(5.33), "strong",
     "hard fast-gusting gale: dominant 70-1200 Hz roar and buffeting, two whistles"),
    ("high-plateau-wind", "high plateau wind", "bed", -28, 0, 306, wind_bed(W_PLATEAU), bedlen(4.58), "strong",
     "steady open plateau wind with shallow gusts, dry grit hiss and two low hollow whistles"),
    ("mountain-wind", "mountain wind", "bed", -26, 0, 307, wind_bed(W_MTN), bedlen(5.96), "strong",
     "medium mountain wind: gusting body and rumble, three gust-gated whistles"),
    ("valley-wind", "valley wind", "bed", -31, 0, 308, wind_bed(W_VALLEY), bedlen(3.58), "strong",
     "soft low valley wind with faint leaf rustle and a long valley reverb"),
    ("evening-wind", "evening wind", "bed", -30, 0, 309, wind_bed(W_EVENING), bedlen(7.52), "strong",
     "gentle warm breeze with gust-driven leaf and cloth rustle, no whistle"),
    ("morning-wind", "morning wind", "bed", -31, 0, 310, gen_morning, bedlen(3.29), "strong",
     "light cool breeze, faint rustle and a few far reverberant bird calls"),
    ("light-wind-on-stone", "light wind on stone", "bed", -31, 0, 311, wind_bed(W_STONE), bedlen(3.39), "strong",
     "light airy breeze with a stone-terrace early-reflection room and sparse skittering grit"),
    ("light-wind-across-the-apron", "light wind across the apron", "bed", -31, 0, 312, wind_bed(W_APRON), bedlen(2.05), "strong",
     "light breeze over open concrete, a low hollow whistle off the hangar edge, wide open reverb"),
    ("wind-against-a-hut", "wind against a hut", "bed", -27, 0, 313, gen_hut, bedlen(7.19), "strong",
     "wind heard through plank walls (low-passed), gust thumps, window rattles, plank creaks, a howl at the gaps"),
    ("snow-plume-hiss", "snow plume hiss", "bed", -27, 0, 314, gen_snow_plume, bedlen(4.04), "strong",
     "dense 2.5-11 kHz granular hiss of blown snow swelling with the gusts over a wind body"),
    ("mountain-wind-fading", "mountain wind, fading", "one", -8, 1.5, 315, gen_wind_fading, 0, "strong",
     "the mountain wind recipe under a 1.5 s exponential fade-out to silence over 6 s"),
    ("flag-flapping", "flag flapping", "bed", -28, 0, 316, gen_flag(False), bedlen(2.74), "strong",
     "fast luffing band-noise flutter with snaps at each luff peak, halyard clinks on the pole, breeze"),
    ("flag-cloth-in-wind", "flag cloth in wind", "bed", -29, 0, 317, gen_flag(True), bedlen(3.49), "strong",
     "slow heavy billows of a large cloth flag, low soft snaps, night breeze"),
    ("paper-flapping", "paper flapping", "bed", -28, 0, 318, gen_paper_flap, bedlen(4.65), "strong",
     "bursts of crisp paper rattle and slaps of a pinned sheet corner, over a mountain-pass wind"),
    # water
    ("surf", "surf", "bed", -25, 0, 321, gen_surf(False), bedlen(5.34), "strong",
     "waves breaking every 7-11 s (pink-noise crash) then a fizzing 1.5-9 kHz wash over a constant sea roar"),
    ("sea-surf", "sea surf", "bed", -29, 0, 322, gen_surf(True), bedlen(3.57), "strong",
     "calm distant sea: soft small breaks every 4.5-7.5 s, low slaps on a wall, low-passed wash"),
    ("harbour-water", "harbour water", "bed", -29, 0, 323, lambda s, n: gen_lapping(s, n, slaps=True, creaks=True), bedlen(2.59), "strong",
     "low-passed lapping, hull slaps against moored boats, wooden creaks and knocking blocks"),
    ("water-lapping", "water lapping", "bed", -29, 0, 324, lambda s, n: gen_lapping(s, n, flow=0.06), bedlen(4.08), "strong",
     "irregular swell-and-fall noise laps, soft flow, rising-sine plops"),
    ("river-flowing", "river flowing", "bed", -29, 0, 325, gen_river, bedlen(3.26), "strong",
     "broad slow 90-1400 Hz flow with surges, many low gurgling bubbles, open reverb"),
    ("running-water-faint", "running water, faint", "bed", -36, 0, 326, gen_trickle, bedlen(2.16), "strong",
     "a faint trickle: dense small high rising-sine bubbles over a thin hiss"),
    ("rushing-water", "rushing water", "bed", -23, 0, 327, gen_rushing, bedlen(4.36), "strong",
     "full-band turbulent roar with low rumble, spray hiss and a dense churn of bubbles"),
    ("rain", "rain", "bed", -26, 0, 328, gen_rain(False), bedlen(5.6), "strong",
     "dense band-noise rain wash plus impulse patter and heavy drips off leaves"),
    ("rain-on-the-window", "rain on the window", "bed", -29, 0, 329, gen_rain(True), bedlen(5.65), "strong",
     "sharp glassy drop ticks (2.4-6 kHz modes) in gusting density, muffled outside rain, rivulets, small room"),
    # flames
    ("oil-lamp-flame", "oil lamp flame", "bed", -38, 0, 331, gen_flame("lamp"), bedlen(6.0), "weak",
     "very quiet steady flame: softly flickering 90-700 Hz band noise, faint hiss, rare tiny sputters"),
    ("oil-lamp-flames-flickering", "oil lamp flames flickering", "bed", -33, 0, 332, gen_flame("many"), bedlen(2.77), "weak",
     "many small flames in a breeze: fast deep flicker modulation, frequent soft pops, light wind"),
    ("lantern-flame", "lantern flame", "bed", -35, 0, 333, gen_flame("lantern"), bedlen(4.25), "weak",
     "steady kerosene-lantern burn: brighter 120-1500 Hz flame noise and hiss, crackles, glass ticks"),
    # rooms and crowds
    ("quiet-room-tone", "quiet room tone", "bed", -40, 0, 341, gen_quiet_room, bedlen(5.48), "strong",
     "very low pink-noise room hush with slow breathing and rare faint house ticks, small room"),
    ("hush-of-a-chamber", "hush of a chamber", "bed", -40, 0, 342, gen_chamber_hush, bedlen(4.04), "strong",
     "deep large-chamber hush, rare far coughs and seat creaks drowned in a 2.4 s reverb"),
    ("hall-ambience", "hall ambience", "bed", -34, 0, 343, lambda s, n: gen_hall(s, n, murmur=2.5, rt=1.8, low=0.08), bedlen(5.51), "strong",
     "large hall: low room tone, coughs, seat creaks, paper handling, far steps, faint wordless murmur, 1.8 s reverb"),
    ("room-murmur", "room murmur", "bed", -31, 0, 344, lambda s, n: gen_hall(s, n, murmur=7.0, rt=1.3, coughs=0.6, low=0.05), bedlen(4.68), "strong",
     "a chamber of delegates: low wordless formant-syllable murmur, paper, seat creaks, 1.3 s reverb"),
    ("murmur-of-a-large-hall", "murmur of a large hall", "bed", -30, 0, 345,
     lambda s, n: gen_hall(s, n, murmur=14.0, rt=2.6, coughs=0.8, lpf=1600, low=0.04), bedlen(3.44), "strong",
     "dense diffuse wordless murmur of many people in a vast hall with a 2.6 s reverb, coughs and creaks"),
    ("distant-crowd-murmur", "distant crowd murmur", "bed", -29, 0, 346,
     lambda s, n: gen_crowd(s, n, 12, 1200, 1.6, 0.45, shuffle=2), bedlen(4.6), "strong",
     "a dense far crowd: overlapping wordless formant-syllable phrases low-passed at 1.2 kHz, open-air reverb"),
    ("distant-crowd", "distant crowd", "bed", -28, 0, 347,
     lambda s, n: gen_crowd(s, n, 10, 1800, 1.0, 0.35, shuffle=6, calls=6), bedlen(1.94), "strong",
     "a street throng at a distance: wordless babble at 1.8 kHz, shuffling feet, a few wordless calls"),
    ("hushed-crowd", "hushed crowd", "bed", -35, 0, 348, gen_hushed, bedlen(6.0), "strong",
     "a vast silent crowd: sparse low murmurs, shuffling feet, coughs and sniffles in open air"),
    ("distant-crowd-cheering", "distant crowd cheering", "bed", -27, 0, 349, gen_cheering, bedlen(4.19), "strong",
     "far night crowd: swells of wordless sustained open-vowel shouts and dense applause, the first swell at 1.6 s"),
    # engines and machines
    ("aircraft-engines", "aircraft engines", "bed", -26, 0, 351, gen_aircraft("approach"), bedlen(2.82), "strong",
     "twin 14-cylinder radial engines at approach power (firing pulses ~200 Hz, beating), propeller chop, airflow"),
    ("aircraft-engines-idling", "aircraft engines idling", "bed", -27, 0, 352, gen_aircraft("idle"), bedlen(2.35), "strong",
     "twin radials idling: lumpy 75 Hz firing pulses with uneven cylinders, slow propeller swish"),
    ("propeller-aircraft-idling", "propeller aircraft idling", "bed", -27, 0, 353, gen_aircraft("propidle"), bedlen(5.78), "strong",
     "one nearer 9-cylinder radial at fast idle with strong propeller whoosh, a second engine far"),
    ("distant-truck-engines", "distant truck engines", "bed", -31, 0, 354, gen_trucks(True), bedlen(5.12), "strong",
     "a far column of petrol trucks: 6-cylinder firing pulses with gear-change dips, tyre roar, low-passed, valley reverb"),
    ("truck-engines", "truck engines", "bed", -27, 0, 355, gen_trucks(False), bedlen(4.41), "strong",
     "a convoy of 6-cylinder petrol trucks swelling past: engine pulses, gearbox whine, tyre roar"),
    ("engines-and-tyres-on-a-dirt-road", "engines and tyres on a dirt road", "bed", -27, 0, 356, gen_trucks(False, True), bedlen(5.55), "strong",
     "the truck convoy recipe plus dense gravel crunch under the tyres and body rattles"),
    ("distant-tank-engine", "distant tank engine", "bed", -31, 0, 357, gen_tank, bedlen(4.44), "strong",
     "a far V12 diesel (110 Hz firing, knock), track-link clanks and idler squeal, street echoes, low-passed"),
    ("steam-train", "steam train", "bed", -27, 0, 358, gen_steam_train, bedlen(4.11), "strong",
     "accented exhaust chuffs at 4.6/s, rail-joint da-dum pairs, rolling rumble, a far steam whistle at 0.8 s"),
    ("printing-press", "printing press", "bed", -27, 0, 359, gen_press, bedlen(3.86), "strong",
     "rotary press cycle at 4.2 Hz: cylinder thump and metal clack, gear whine, rushing paper hiss"),
    ("ceiling-fan-hum", "ceiling fan hum", "bed", -36, 0, 360, gen_fan, bedlen(3.94), "strong",
     "100 Hz motor hum with harmonics and rotation wobble, blade swish at 14 Hz, faint bearing tick, room"),
    ("radio-hiss", "radio hiss", "bed", -31, 0, 361, gen_radio_hiss, bedlen(5.84), "strong",
     "valve-radio hiss through a small-speaker resonance with slow fading, mains hum, faint drifting heterodyne"),
    ("radio-static", "radio static", "bed", -29, 0, 362, gen_radio_static, bedlen(2.75), "strong",
     "bursts of saturated 300-3200 Hz crackle and noise over a low hiss, like a field set coughing"),
    ("telephone-dial-tone", "telephone dial tone", "bed", -36, 0, 363, gen_dial_tone, bedlen(4.41), "strong",
     "400 Hz tone modulated at 33 Hz (purring exchange tone) through an earpiece band, receiver lying in a room"),
    # people, animals, paper
    ("footsteps-and-cart-wheels-on-dust", "footsteps and cart wheels on dust", "bed", -28, 0, 371, gen_cart_column, bedlen(3.85), "strong",
     "many soft shuffling steps on dust, two bullock-cart wheel rumbles with wooden axle creaks and neck bells"),
    ("yak-bells", "yak bells", "bed", -28, 0, 372, gen_yak_bells, bedlen(6.0), "strong",
     "six clanking inharmonic animal bells swinging at a walking stride, soft snow steps, flag snaps, mountain wind"),
    ("pencil-on-paper", "pencil on paper", "bed", -31, 0, 373, gen_pencil, bedlen(6.0), "strong",
     "graphite hatching: rapid groups of grainy 1.2-7 kHz strokes and longer contour lines with pauses"),
    # one-shots
    ("aircraft-engines-overhead", "aircraft engines overhead", "one", -5, 0.8, 381, gen_flyover, 0, "strong",
     "three twin-radial aircraft passing low: Doppler-shifted firing pulses and propeller chop, distance filtering"),
    ("church-bell", "church bell", "one", -6, 1.5, 382, gen_church_bell, 0, "strong",
     "three tolls of a minor-third bell (hum, prime, tierce, quint, nominal partials in beating pairs), open street"),
    ("crane-clank", "crane clank", "one", -6, 0.6, 383, gen_crane, 0, "strong",
     "winch pawl ratchet, running chain ticks and two heavy inharmonic steel clanks with valley echoes"),
    ("distant-ship-horn", "distant ship horn", "one", -6, 1.0, 384, gen_ship_horn, 0, "strong",
     "one long and one short 112 Hz harmonic horn blast, low-passed, far echoes and long open reverb"),
    ("siren", "siren", "one", -6, 1.0, 385, gen_siren, 0, "strong",
     "mechanical air-raid siren: rotor spin-up to a 470/560 Hz minor-third wail and run-down, rooftop echoes"),
    ("jeep-engine-ticking", "jeep engine ticking", "one", -8, 0, 386, gen_jeep_ticks, 0, "weak",
     "a cooling engine: slowing irregular small metallic ticks (decaying modes 1.1-4.6 kHz) in cold quiet air"),
    ("footsteps-on-snow", "footsteps on snow", "one", -6, 0.3, 387, gen_steps_snow, 0, "strong",
     "four slow walkers: each step a dense granular crunch burst with a faint squeak, at a distance"),
    ("quiet-footsteps", "quiet footsteps", "one", -8, 0.3, 388, gen_quiet_steps, 0, "strong",
     "three people's soft sandal and bare steps on a hard floor in a small whitewashed room"),
    ("pigeons-wings", "pigeons' wings", "one", -6, 0.3, 389, gen_pigeon_wings, 0, "strong",
     "three pigeons taking off: wing-tip claps and air whooshes at 9-10 beats/s slowing and fading as they rise"),
    ("pen-nib-on-paper", "pen nib on paper", "one", -7, 0.2, 390, gen_pen_nib, 0, "strong",
     "a fountain-pen signature: thin 2.2-8 kHz nib strokes with cursive pressure swings and pauses"),
    ("brush-on-paper", "brush on paper", "one", -8, 0.3, 391, gen_brush, 0, "weak",
     "soft wet brush swishes (smooth 400-3800 Hz noise strokes, faint bristle crackle), taps on a jar rim"),
    ("distant-thunder", "distant thunder", "one", -5, 0.8, 392, gen_thunder, 0, "strong",
     "30-140 Hz band noise under a rolling swell envelope, mid rumble, wandering sub sine"),
]


def finalize(L, R, kind, level, tail_fade, seed, nbed):
    r = rng(seed + 7000)
    x = np.stack([L, R]).astype(np.float64)
    if kind == "bed":
        x = np.stack([fit(c, nbed + XF) for c in x])
        th = np.linspace(0, np.pi / 2, XF)
        up, down = np.sin(th), np.cos(th)
        head = x[:, :XF] * up + x[:, nbed:nbed + XF] * down
        x = x[:, :nbed].copy()
        x[:, :XF] = head
        n = nbed
    else:
        n = x.shape[1]
        env = np.max(np.abs(x), axis=0)
        thr = env.max() * 10 ** (-60 / 20)
        idx = np.where(env > thr)[0]
        end = min(int(idx[-1] + 0.06 * SR), n) if len(idx) else n
        end = int(np.clip(end, 0.4 * SR, 14.0 * SR))
        x = x[:, :end]
        n = x.shape[1]
    x = x - x.mean(axis=1, keepdims=True)
    peak_lim = 10 ** (-3.6 / 20)
    if kind == "bed":
        rms = np.sqrt(np.mean(x ** 2))
        g = 10 ** (level / 20) / rms
        g = min(g, 0.99 * peak_lim / np.max(np.abs(x)))
    else:
        g = 10 ** (level / 20) / np.max(np.abs(x))
    x *= g
    if tail_fade:
        k = int(tail_fade * SR)
        x[:, -k:] *= np.linspace(1, 0, k) ** 2
    fl = 10 ** (-70 / 20)
    for c in range(2):
        x[c] += sd(lp(pinkish(r.standard_normal(n)), 3000, 1), fl)   # circular FFT noise: loops cleanly
    if kind != "bed":
        k = int(0.010 * SR)
        ramp = np.linspace(0, 1, k)
        x[:, :k] *= ramp
        x[:, -k:] *= ramp[::-1]
        x[:, 0] = 0.0
        x[:, -1] = 0.0
    assert np.isfinite(x).all()
    assert np.max(np.abs(x)) <= peak_lim * 1.001, np.max(np.abs(x))
    return x


def write_wav(path, x):
    pcm = np.round(np.clip(x.T, -1, 1) * 32767.0).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    only = sys.argv[1].lower() if len(sys.argv) > 1 else None
    lic, lines = {}, []
    for key, name, kind, level, tail, seed, fn, length, strength, method in SOUNDS:
        f = key + ".wav"
        lic[f] = {"author": "Earnalism (synthesised)", "basis": {"rule": "cc0-synthesis"},
                  "licence": "CC0-1.0", "title": name}
        what = ("loop bed, %d s" % length) if kind == "bed" else "one-shot"
        lines.append("- `%s` (%s; %s): %s" % (f, name, what, method))
        if only and only not in key:
            continue
        t0 = time.time()
        if kind == "bed":
            nbed = int(length * SR)
            L, R = fn(seed, nbed + XF)
        else:
            nbed = 0
            L, R = fn(seed)
        x = finalize(L, R, kind, level, tail, seed, nbed)
        write_wav(os.path.join(HERE, f), x)
        print("%-44s %6.1fs  %5.1fs" % (f, x.shape[1] / SR, time.time() - t0), flush=True)
    if not only:
        with open(os.path.join(HERE, "licences.json"), "w") as fh:
            json.dump(lic, fh, indent=2, sort_keys=True)
            fh.write("\n")
        nb_ = sum(1 for s in SOUNDS if s[2] == "bed")
        intro = (
            "# Bharat at the Crossroads, chapter 1: ambience and foley library\n\n"
            "These %d files are original numpy synthesis written for this film (generator: `synth_sfx.py`, "
            "deterministic, fixed seed per file; no samples, no recordings, no downloads, no models) and are "
            "dedicated to the public domain under CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/). "
            "Format: WAV, 48 kHz, stereo, 16-bit PCM, peak at most -3 dBFS, a -70 dBFS noise floor, 10 ms fades on "
            "one-shots. The %d beds are unfaded seamless loops (the last 2 s of a longer render are equal-power "
            "crossfaded into the head), 30 s long, or 1.5 x the longest contiguous use in the shot plans rounded up "
            "to 5 s when that is longer (45 s for wind on the ridge). The %d one-shots are short and fade out. Levels "
            "are authored relative to each other for quiet use under narration (beds by RMS, one-shots by peak), not "
            "loudness-matched. Period: India and Britain, mid-twentieth century: piston aircraft, petrol trucks, a "
            "diesel tank, a steam train, a mechanical air-raid siren; crowds are wordless formant-syllable murmur, never "
            "words in any language. Rerun `python3 synth_sfx.py` to regenerate byte-identical files.\n\n"
            "## Files and methods\n\n" % (len(SOUNDS), nb_, len(SOUNDS) - nb_))
        with open(os.path.join(HERE, "README.md"), "w") as fh:
            fh.write(intro + "\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
