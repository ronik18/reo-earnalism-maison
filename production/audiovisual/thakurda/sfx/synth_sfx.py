#!/usr/bin/env python3
"""Thakurda ambience and foley library: original numpy synthesis, CC0 1.0.

Deterministic: every sound has a fixed integer seed, so a rerun rewrites
byte-identical files.  numpy only (no scipy).  Output: 48 kHz stereo 16-bit
WAV next to this script, plus licences.json and README.md.

    python3 synth_sfx.py            # all 39
    python3 synth_sfx.py <word>     # only names containing <word>
"""
import json
import os
import re
import sys
import time
import wave

import numpy as np

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
BED = 95 * SR
TAU = 2 * np.pi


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


def band(x, lo=None, hi=None, order=2):
    if hi:
        x = lp(x, hi, order)
    if lo:
        x = hp(x, lo, order)
    return x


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
    n = int(dur * SR)
    x = band(r.standard_normal(n), lo, hi, order)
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
            rest = sig[k:]
            rest = rest[: n]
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

    def room(self, r, rt, wet, lpfc=5000.0):
        for buf in (self.L, self.R):
            ir = make_ir(r, rt, lpfc)
            w = fftconv(buf, ir)[: self.n]
            buf += wet * w * (np.std(buf) / (np.std(w) + 1e-12))


def widen_mono(x, r, wet_rt=0.25, wet=0.25):
    """mono -> decorrelated stereo with a tiny room."""
    outs = []
    for _ in range(2):
        ir = make_ir(r, wet_rt, 4000.0)
        w = fftconv(x, ir)
        y = np.concatenate([x, np.zeros(len(w) - len(x))]) + wet * w * (x.std() / (w.std() + 1e-12))
        outs.append(y)
    return outs[0], outs[1]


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
    f0 = r.uniform(95, 135) if male else r.uniform(190, 250)
    sc = 1.0 if male else 1.17
    parts, total = [], 0
    pos = []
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
    out = out[: total + int(0.1 * SR)]
    return pk(out)


def ev_cluck(r):
    k = int(r.integers(2, 5))
    out = np.zeros(2 * SR)
    pos = 0
    for i in range(k):
        d = r.uniform(0.07, 0.13)
        s = syllable(r, d, r.uniform(330, 420), r.uniform(220, 300),
                     [(650, 150, 1.0), (1500, 250, 0.5), (2600, 300, 0.15)], breath=0.35, env_p=0.6)
        out[pos:pos + len(s)] += s * (1 - 0.12 * i)
        pos += int((d + r.uniform(0.08, 0.2)) * SR)
    return out[:pos + int(0.05 * SR)]


def ev_caw(r, dur=None):
    d = dur or r.uniform(0.38, 0.55)
    s = syllable(r, d, r.uniform(520, 600), r.uniform(380, 440),
                 [(900, 300, 1.0), (1700, 350, 0.7), (3000, 400, 0.2)],
                 breath=0.15, env_p=0.45, am=(85, 0.45), jit=0.03, tilt=5000)
    return s


def ev_sob(r, size=1.0):
    inh = nb(r, 0.18, 700, 3800, 0.07, atk=0.045) * 0.38
    d = r.uniform(0.3, 0.5) * size
    v = syllable(r, d, r.uniform(300, 360), r.uniform(215, 265),
                 [(780, 120, 1.0), (1300, 160, 0.5), (2900, 250, 0.12)],
                 breath=0.45, env_p=0.6, jit=0.03)
    out = np.zeros(len(inh) + len(v) + SR // 4)
    out[:len(inh)] += inh
    o = int(0.13 * SR)
    out[o:o + len(v)] += v * 0.8
    out = out[: o + len(v) + int(0.05 * SR)]
    return out


def ev_chuckle(r):
    k = int(r.integers(3, 6))
    f0 = r.uniform(105, 140)
    out = np.zeros(3 * SR)
    pos = 0
    for i in range(k):
        d = 0.07 + 0.035 * r.random()
        s = syllable(r, d, f0 * 1.06, f0 * 0.9,
                     [(700, 130, 1.0), (1150, 150, 0.6), (2500, 300, 0.2)], breath=0.4, env_p=0.9)
        out[pos:pos + len(s)] += s * 0.82 ** i
        pos += int((0.13 + 0.05 * r.random()) * SR)
    return out[:pos + int(0.15 * SR)]


# ------------------------------------------------------------------- birds
def chip(r, f=4000.0, dur=0.06):
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    fc = f * (1 + 0.18 * np.sin(np.pi * u) * r.choice([-1, 1]) + 0.1 * (u - 0.5))
    y = tone_f(fc, (1.0, 0.35, 0.1)) * hann(n, 1.4)
    nz = bp(r.standard_normal(n), 2500, 8000) * hann(n, 2) * 0.15 * y.std() * 6
    return y + nz


def sparrow_cluster(r, f=None):
    f = f or r.uniform(3000, 4800)
    k = int(r.integers(3, 9))
    out = np.zeros(3 * SR)
    pos = 0
    for i in range(k):
        c = chip(r, f * r.uniform(0.9, 1.1), r.uniform(0.04, 0.09))
        out[pos:pos + len(c)] += c * r.uniform(0.6, 1.0)
        pos += int(r.uniform(0.07, 0.22) * SR)
    return out[:pos + int(0.1 * SR)]


def ev_coo(r, f=430.0, scale=1.0):
    spec = [(0.12 * scale, 0.88, 1.0, False), (0.40 * scale, 1.28, 1.08, True), (0.24 * scale, 0.98, 0.84, False)]
    out = np.zeros(int(1.6 * SR))
    pos = 0
    for d, a, b, roll in spec:
        n = int(d * SR)
        u = np.linspace(0, 1, n)
        fc = f * (a + (b - a) * u) * (1 + 0.02 * np.sin(TAU * 7 * u * d))
        y = tone_f(fc, (1.0, 0.55, 0.22, 0.08))
        y = lp(y, 1700, 2)
        if roll:
            y *= 1 - 0.35 * 0.5 * (1 + np.sin(TAU * 22 * u * d))
        y *= hann(n, 0.9)
        out[pos:pos + n] += pk(y)
        pos += n + int(0.03 * SR)
    return out[:pos]


def bird_call(r, kind):
    if kind == 0:  # koel-like rising whistle series
        k = int(r.integers(4, 8))
        out = np.zeros(6 * SR)
        pos = 0
        f = r.uniform(750, 950)
        for i in range(k):
            w = whistle(0.33, f, f * 1.45, harm=(1.0, 0.12), vib=0.01, vibf=5, p=0.8)
            out[pos:pos + len(w)] += w
            pos += int(0.46 * SR)
            f *= 1.05
        return out[:pos]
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
    if kind == 2:  # trill
        f = r.uniform(2800, 3800)
        w = whistle(r.uniform(0.5, 0.9), f, f * 1.05, harm=(1.0, 0.1), vib=0.12, vibf=r.uniform(22, 32), p=0.7)
        return w
    # twitter
    k = int(r.integers(5, 11))
    out = np.zeros(3 * SR)
    pos = 0
    base = r.uniform(3200, 5200)
    for i in range(k):
        w = whistle(r.uniform(0.04, 0.09), base * r.uniform(0.8, 1.25), base * r.uniform(0.8, 1.25), p=1.0)
        out[pos:pos + len(w)] += w
        pos += int(r.uniform(0.06, 0.14) * SR)
    return out[:pos]


# ----------------------------------------------------------------- foley bits
def hoof(r, size=1.0, f=85.0):
    d = 0.3
    n = int(d * SR)
    t = tarr(n)
    fr = f * (1 + 0.6 * np.exp(-t / 0.02))
    thud = np.sin(TAU * np.cumsum(fr) / SR) * np.exp(-t / 0.05)
    body = nb(r, d, 150, 700, 0.03) * 0.7
    grit = nb(r, d, 1500, 4500, 0.012) * 0.18
    return (thud + body + grit) * size


def step_brick(r, size=1.0):
    d = 0.35
    n = int(d * SR)
    t = tarr(n)
    thud = np.sin(TAU * np.cumsum(115 * (1 + 0.5 * np.exp(-t / 0.02))) / SR) * np.exp(-t / 0.035)
    click = nb(r, d, 1200, 4200, 0.007) * 0.55
    scuff = nb(r, d, 2200, 7000, 0.07, atk=0.02) * 0.2
    ping = modes([r.uniform(850, 1100)], [0.02], [0.12], d)
    return (thud + click + scuff + ping) * size


def step_bare(r, size=1.0):
    d = 0.3
    n = int(d * SR)
    t = tarr(n)
    slap = nb(r, d, 280, 1900, 0.02, atk=0.003) * 0.9
    thud = np.sin(TAU * np.cumsum(95 * (1 + 0.4 * np.exp(-t / 0.02))) / SR) * np.exp(-t / 0.04) * 0.8
    toe = nb(r, d, 1500, 5000, 0.01) * 0.12
    return (slap + thud + toe) * size


def jingle_bell(r, f=None, size=1.0):
    f = f or r.uniform(1900, 3800)
    return modes([f, f * 2.41, f * 5.3], [r.uniform(0.08, 0.22), 0.06, 0.03], [1.0, 0.4, 0.15], 0.5,
                 ph=[r.random() * 6, r.random() * 6, r.random() * 6]) * size


def coin(r, f=None, size=1.0):
    f = f or r.uniform(2300, 4300)
    y = modes([f, f * 2.73, f * 5.18, f * 8.1], [0.22, 0.12, 0.07, 0.04], [1.0, 0.5, 0.3, 0.15], 0.9,
              ph=[r.random() * 6 for _ in range(4)])
    y[:int(0.002 * SR)] += r.standard_normal(int(0.002 * SR)) * 0.3
    return y * size


def stick_slip(r, dur, rate0, rate1, resonances, jit=0.4, tau=0.03):
    """metal-on-metal creak: friction impulses into resonant modes."""
    n = int(dur * SR)
    rate = np.linspace(rate0, rate1, n)
    ph = np.cumsum(rate) / SR
    imp = np.zeros(n)
    idx = np.where(np.diff(np.floor(ph + 0.0)) > 0)[0]
    for i in idx:
        imp[i] = 1.0 + 0.6 * r.standard_normal()
    # jitter: smear with tiny noise burst
    imp += poisson(r, n, rate * 0.2, 0.5) * 0.3
    k = int(0.06 * SR)
    t = tarr(k)
    ker = np.zeros(k)
    for f, a, ta in resonances:
        ker += a * np.sin(TAU * f * t) * np.exp(-t / ta)
    y = fftconv(imp, ker)[:n]
    return y


# =========================================================== BEDS (95 s)
def gen_lane(seed, nvoices=16, nhens=8, cart=True, leaves=1.0, air=1.0, vgain=1.0):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    g = gust(r, n, 0.13, 0.9)
    for buf in (mx.L, mx.R):
        a = sd(lp(pinkish(r.standard_normal(n)), 2200, 2), 0.28 * air)
        grain = 0.55 + 0.45 * np.abs(sd(lp(r.standard_normal(n), 30, 2)))
        lv = sd(bp(r.standard_normal(n), 1500, 7500), 0.22 * leaves) * g * grain
        low = sd(lp(r.standard_normal(n), 140, 2), 0.12 * air) * (0.7 + 0.3 * g)
        buf += a + lv + low
    for _ in range(nvoices):
        male = r.random() < 0.6
        ph = voice_phrase(r, male, int(r.integers(2, 6)))
        ph = lp(ph, r.uniform(1100, 1700), 2)
        ph = verb_mono(ph, r, 0.7, 0.35, 2500)
        mx.add(ph, r.uniform(0, 95), r.uniform(-0.9, 0.9), r.uniform(0.07, 0.17) * vgain)
    for _ in range(nhens):
        t0 = r.uniform(0, 93)
        for j in range(int(r.integers(1, 4))):
            c = lp(ev_cluck(r), 3300, 2)
            c = verb_mono(c, r, 0.5, 0.25, 3000)
            mx.add(c, t0 + j * r.uniform(0.6, 1.6), r.uniform(-0.8, 0.8), r.uniform(0.12, 0.22))
    if cart:
        d = 34
        m = d * SR
        t = tarr(m)
        wob = 1 + 0.45 * np.sin(TAU * 2.3 * t + 0.4 * slow(r, m, 1.0))
        rum = sd(bp(r.standard_normal(m), 45, 380), 1.0) * wob
        crk = sd(hp(poisson(r, m, 220, 0.8), 600), 0.6)
        crk = lp(crk, 2200)
        creak = sd(bp(stick_slip(r, d, 58, 70, [(520, 1.0, 0.04), (870, 0.6, 0.03)]), 300, 1300), 0.15)
        c = lp(rum + crk + creak, 850, 2)
        env = np.exp(-0.5 * ((t - d / 2) / (d / 5.0)) ** 2)
        c = c * env
        pan = np.linspace(-0.85, 0.85, m)
        ang = (pan + 1) * np.pi / 4
        s0 = int(26 * SR)
        mx._put(mx.L, c * np.cos(ang) * 0.20, s0)
        mx._put(mx.R, c * np.sin(ang) * 0.20, s0)
    return mx.L, mx.R


def gen_lamp_flame(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    for buf in (mx.L, mx.R):
        flick = np.exp(0.45 * slow(r, n, 5.0))
        flick2 = np.exp(0.6 * slow(r, n, 1.3))
        body = sd(bp(pinkish(r.standard_normal(n)), 90, 700), 0.30) * flick * flick2
        hiss = sd(bp(r.standard_normal(n), 2500, 7500), 0.07) * flick
        air = sd(lp(r.standard_normal(n), 60, 2), 0.10)
        crk = lp(hp(poisson(r, n, 7, 0.8), 1200), 6000) * 6.0
        buf += body + hiss + air + sd(crk, 0.10) * 0 + crk * 0.09
    for _ in range(int(0.35 * 95)):
        pop = nb(r, 0.08, 200, 1100, r.uniform(0.008, 0.02), atk=0.001)
        mx.add(pop, r.uniform(0, 95), r.uniform(-0.5, 0.5), r.uniform(0.15, 0.55) * 0.3)
    return mx.L, mx.R


def gen_room_tone(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    g = gust(r, n, 0.07, 0.4)
    for buf in (mx.L, mx.R):
        low = sd(lp(pinkish(r.standard_normal(n)), 380, 2), 0.35) * (0.85 + 0.15 * g)
        hiss = sd(bp(r.standard_normal(n), 900, 3200), 0.05) * g
        out = sd(bp(r.standard_normal(n), 2500, 6500), 0.025) * g
        buf += low + hiss + out
    for _ in range(14):
        c = sparrow_cluster(r) if r.random() < 0.7 else bird_call(r, 1)
        c = lp(c, 3500, 2)
        c = verb_mono(c, r, 0.5, 0.4, 3000)
        mx.add(c, r.uniform(0, 93), r.uniform(-0.8, 0.8), r.uniform(0.012, 0.03))
    for _ in range(9):  # faint settle ticks of the house
        tk = nb(r, 0.06, 300, 1500, 0.01)
        mx.add(tk, r.uniform(0, 95), r.uniform(-0.7, 0.7), r.uniform(0.01, 0.03))
    return mx.L, mx.R


def cicada_layer(r, n, base_lo, base_hi, rate0, gain):
    t = tarr(n)
    w = sd(bp(r.standard_normal(n), base_lo, base_hi, 3))
    rate = rate0 * (1 + 0.04 * slow(r, n, 0.2))
    phase = TAU * np.cumsum(rate) / SR
    am = 0.55 + 0.45 * np.sin(phase)
    sw = np.exp(0.8 * slow(r, n, 0.18))
    sw /= sw.mean()
    return w * am * sw * gain


def gen_noon(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    g = gust(r, n, 0.05, 0.3)
    for buf in (mx.L, mx.R):
        base = sd(lp(pinkish(r.standard_normal(n)), 600, 2), 0.14)
        heat = sd(bp(r.standard_normal(n), 3000, 9000), 0.03) * g
        cic = (cicada_layer(r, n, 4300, 6200, 96, 0.30) + cicada_layer(r, n, 5200, 8000, 121, 0.22)
               + cicada_layer(r, n, 3800, 5400, 78, 0.18))
        buf += base + heat + cic
    for t0 in (24.0, 71.0):
        k = int(r.integers(2, 4))
        for j in range(k):
            c = lp(ev_caw(r), 2300, 2)
            c = verb_mono(c, r, 1.4, 0.6, 2000)
            mx.add(c, t0 + j * r.uniform(1.0, 1.5), -0.5 if t0 < 50 else 0.45, 0.16)
    return mx.L, mx.R


def gen_rain_wind(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    g = gust(r, n, 0.11, 0.85)
    wg = (g ** 2.0)
    wg /= wg.mean()
    for buf in (mx.L, mx.R):
        body = sd(bp(r.standard_normal(n), 900, 9000), 1.0)
        grit = sd(bp(poisson(r, n, 3500, 0.5), 1500, 7500), 1.0)
        low = sd(lp(r.standard_normal(n), 400, 2), 1.0)
        wind = sd(lp(r.standard_normal(n), 260, 3) + 0.7 * bp(r.standard_normal(n), 300, 1100), 1.0) * wg
        buf += 0.55 * body * (0.88 + 0.12 * g) + 0.35 * grit * (0.88 + 0.12 * g) + 0.30 * low + 0.55 * wind
    tiles = []
    for i in range(24):
        f = r.uniform(900, 3200)
        d = 0.12
        y = modes([f, f * 1.7], [r.uniform(0.006, 0.018), 0.01], [1.0, 0.4], d, ph=[r.random() * 6, r.random() * 6])
        y += nb(r, d, 2000, 8000, 0.004) * 0.3
        tiles.append(y)
    cnt = int(95 * 26)
    ts = r.uniform(0, 95, cnt)
    for t0 in ts:
        mx.add(tiles[int(r.integers(0, 24))], t0, r.uniform(-1, 1), float(np.exp(0.7 * r.standard_normal())) * 0.12)
    for t0 in r.uniform(0, 95, int(95 * 0.8)):
        f = r.uniform(800, 1500)
        n2 = int(0.18 * SR)
        t = tarr(n2)
        d = np.sin(TAU * np.cumsum(f * (1 - 0.3 * t / 0.18)) / SR) * np.exp(-t / 0.04)
        mx.add(d, t0, r.uniform(-0.9, 0.9), r.uniform(0.15, 0.4))
    return mx.L, mx.R


def gen_sobbing(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    for buf in (mx.L, mx.R):
        buf += sd(lp(pinkish(r.standard_normal(n)), 500, 2), 0.05)
    t = r.uniform(3, 8)
    while t < 92:
        k = int(r.integers(2, 5))
        tt = t
        for i in range(k):
            s = ev_sob(r, size=1.0 - 0.1 * i)
            s = verb_mono(s, r, 0.5, 0.15, 3500)
            mx.add(s, tt, r.uniform(-0.2, 0.2), (0.9 - 0.12 * i) * r.uniform(0.8, 1.0))
            tt += r.uniform(0.55, 0.85)
        # shaky exhale and sniff
        ex_ = nb(r, 0.9, 500, 3200, 0.35, atk=0.12) * 0.2
        mx.add(ex_, tt, 0.1, 0.35)
        sn = nb(r, 0.1, 1000, 4200, 0.03, atk=0.015)
        mx.add(sn, tt + 1.2, 0.05, 0.3)
        if r.random() < 0.6:
            mx.add(nb(r, 0.1, 1000, 4200, 0.03, atk=0.015), tt + 1.9, 0.05, 0.25)
        t = tt + r.uniform(5, 11)
    return mx.L, mx.R


def gen_crowd(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    g = gust(r, n, 0.2, 0.3)
    for buf in (mx.L, mx.R):
        w = sd(bp(r.standard_normal(n), 300, 2800, 2), 1.0)
        am = np.exp(0.4 * slow(r, n, 4.5))
        am /= am.mean()
        buf += 0.12 * w * am * g
        buf += sd(lp(pinkish(r.standard_normal(n)), 250, 2), 0.05)
    nph = int(95 * 9.5 / 0.9)
    for _ in range(nph):
        male = r.random() < 0.7
        ph = voice_phrase(r, male, int(r.integers(2, 7)), rate=r.uniform(0.8, 1.2))
        ph = lp(ph, 2800, 2)
        mx.add(ph, r.uniform(-0.5, 95), r.uniform(-0.95, 0.95), r.uniform(0.04, 0.10))
    mx.room(r, 0.7, 0.35, 3500)
    return mx.L, mx.R


def gen_morning_birds(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    g = gust(r, n, 0.07, 0.4)
    for buf in (mx.L, mx.R):
        buf += sd(lp(pinkish(r.standard_normal(n)), 900, 2), 0.14) * (0.8 + 0.2 * g)
        buf += sd(bp(r.standard_normal(n), 2000, 6000), 0.02) * g
    for _ in range(46):
        kind = int(r.choice([0, 1, 1, 2, 3, 3]))
        c = bird_call(r, kind)
        c = lp(c, r.uniform(3500, 5500), 2)
        c = verb_mono(c, r, r.uniform(0.9, 1.6), 0.6, 3500)
        mx.add(c, r.uniform(0, 93), r.uniform(-0.9, 0.9), r.uniform(0.04, 0.12))
    return mx.L, mx.R


def gen_night_crickets(seed):
    r = rng(seed)
    n = BED
    t = tarr(n)
    L = np.zeros(n)
    R = np.zeros(n)
    for i in range(16):
        f = r.uniform(4100, 5300)
        per = r.uniform(0.28, 0.58)
        npulse = int(r.integers(3, 6))
        pr = r.uniform(26, 38)
        ph0 = r.random() * per
        tt = (t + ph0) % per
        act = (tt < npulse / pr).astype(float)
        pp = (tt * pr) % 1.0
        env = np.sin(np.pi * pp) ** 2 * act
        on = 1.0 / (1.0 + np.exp(-2.5 * slow(r, n, 0.07) - 0.4))
        car = np.sin(TAU * f * t + 0.6 * np.sin(TAU * r.uniform(0.2, 0.6) * t))
        y = car * env * on * r.uniform(0.3, 1.0)
        pan = r.uniform(-1, 1)
        ang = (pan + 1) * np.pi / 4
        L += y * np.cos(ang)
        R += y * np.sin(ang)
    sc = 0.5 / max(L.std(), R.std())
    L *= sc
    R *= sc
    for buf in (L, R):
        buf += sd(lp(pinkish(r.standard_normal(n)), 700, 2), 0.05)
        buf += sd(bp(r.standard_normal(n), 1500, 5000), 0.01)
    return L, R


def gen_drip(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    g = gust(r, n, 0.1, 0.5)
    for buf in (mx.L, mx.R):
        buf += sd(bp(r.standard_normal(n), 3000, 9000), 0.04) * g
        buf += sd(lp(pinkish(r.standard_normal(n)), 500, 2), 0.04)
    t = 0.3
    while t < 95:
        f = r.uniform(700, 2200)
        d = r.uniform(0.05, 0.12)
        n2 = int(d * SR)
        tt = tarr(n2)
        y = np.sin(TAU * np.cumsum(f * (1 + 0.35 * tt / d)) / SR) * np.exp(-tt / r.uniform(0.02, 0.05))
        y[:int(0.0015 * SR)] += r.standard_normal(int(0.0015 * SR)) * 0.4
        mx.add(y, t, r.uniform(-0.8, 0.8), r.uniform(0.25, 1.0) * 0.5)
        if r.random() < 0.5:
            mx.add(nb(r, 0.03, 1500, 7000, 0.006), t, 0.0, 0.03)
        t += r.uniform(0.2, 2.4)
    mx.room(r, 0.6, 0.18, 4000)
    return mx.L, mx.R


def gen_lapping(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    g = gust(r, n, 0.12, 0.5)
    for buf in (mx.L, mx.R):
        buf += sd(bp(r.standard_normal(n), 250, 2800), 0.10) * g
        buf += sd(lp(pinkish(r.standard_normal(n)), 300, 2), 0.04)
    t = 0.5
    while t < 95:
        rise = r.uniform(0.25, 0.5)
        fall = r.uniform(0.6, 1.3)
        d = rise + fall
        n2 = int(d * SR)
        tt = tarr(n2)
        env = np.where(tt < rise, (tt / rise) ** 1.6, np.exp(-(tt - rise) / (fall / 3.2)))
        w = sd(bp(r.standard_normal(n2), 140, r.uniform(700, 1500), 2)) * env
        mx.add(w, t, r.uniform(-0.7, 0.7), r.uniform(0.18, 0.4))
        # plops
        for _ in range(int(r.integers(0, 3))):
            f = r.uniform(350, 1200)
            d2 = 0.1
            n3 = int(d2 * SR)
            t3 = tarr(n3)
            y = np.sin(TAU * np.cumsum(f * (1 + 1.2 * t3 / d2)) / SR) * np.exp(-t3 / 0.025)
            mx.add(y, t + rise + r.uniform(0, 0.6), r.uniform(-0.8, 0.8), r.uniform(0.04, 0.12))
        t += r.uniform(1.2, 2.8)
    return mx.L, mx.R


def bubble(r, f0, rise, d, tau):
    n = int(d * SR)
    t = tarr(n)
    f = f0 * (1 + rise * t / d)
    y = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / tau) * (1 - np.exp(-t / 0.002))
    return y


def gen_hookah(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    t = 1.0
    draws = []
    while t < 92:
        draws.append(t)
        t += r.uniform(12, 19)
    # idle
    for _ in range(int(95 * 1.6)):
        b = bubble(r, r.uniform(280, 800), r.uniform(0.6, 1.6), r.uniform(0.04, 0.09), 0.02)
        mx.add(b, r.uniform(0, 95), r.uniform(-0.3, 0.3), r.uniform(0.08, 0.25))
    for buf in (mx.L, mx.R):
        buf += sd(lp(pinkish(r.standard_normal(n)), 350, 2), 0.04)
    for t0 in draws:
        d = r.uniform(1.1, 1.8)
        m = int((d + 0.4) * SR)
        tt = tarr(m)
        env = np.clip(tt / 0.2, 0, 1) * np.where(tt < d, 1.0, np.exp(-(tt - d) / 0.12))
        gur = sd(bp(r.standard_normal(m), 90, 600)) * (0.6 + 0.4 * np.sin(TAU * r.uniform(11, 16) * tt)) * env
        mx.add(gur, t0, 0.0, 0.17)
        hiss = sd(bp(r.standard_normal(m), 400, 2600)) * env * (0.5 + 0.5 * np.sin(np.pi * np.clip(tt / d, 0, 1)))
        mx.add(hiss, t0, 0.1, 0.05)
        for _ in range(int(d * 22)):
            b = bubble(r, r.uniform(160, 520), r.uniform(0.6, 1.4), r.uniform(0.05, 0.14), 0.04)
            mx.add(b, t0 + r.uniform(0.05, d), r.uniform(-0.3, 0.3), r.uniform(0.2, 0.55))
        for _ in range(int(r.integers(2, 5))):
            b = bubble(r, r.uniform(150, 300), 1.0, 0.16, 0.06)
            mx.add(b, t0 + d + r.uniform(0, 0.6), 0.0, r.uniform(0.25, 0.5))
    mx.room(r, 0.35, 0.1, 3000)
    return mx.L, mx.R


def gen_chuckles(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    for buf in (mx.L, mx.R):
        buf += sd(lp(pinkish(r.standard_normal(n)), 400, 2), 0.04)
    ts = np.sort(r.uniform(3, 90, 9))
    for t0 in ts:
        c = ev_chuckle(r)
        c = lp(c, 2600, 2)
        c = verb_mono(c, r, 0.5, 0.2, 3000)
        p = r.uniform(-0.6, 0.6)
        mx.add(c, t0, p, 1.0)
        if r.random() < 0.4:
            c2 = verb_mono(lp(ev_chuckle(r), 2600, 2), r, 0.5, 0.2, 3000)
            mx.add(c2, t0 + r.uniform(0.12, 0.4), -p, 0.7)
    return mx.L, mx.R


def gen_pigeons(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    for buf in (mx.L, mx.R):
        buf += sd(lp(pinkish(r.standard_normal(n)), 800, 2), 0.05)
    birds = [(r.uniform(380, 480), r.uniform(-0.8, 0.8)) for _ in range(3)]
    for f, p in birds:
        t = r.uniform(0, 6)
        while t < 93:
            for _ in range(int(r.integers(2, 4))):
                c = ev_coo(r, f * r.uniform(0.97, 1.03), r.uniform(0.9, 1.15))
                c = verb_mono(c, r, 0.6, 0.3, 3000)
                mx.add(c, t, p, r.uniform(0.6, 1.0))
                t += len(c) / SR * 0.85 + r.uniform(0.2, 0.5)
            t += r.uniform(2.5, 9)
    for _ in range(5):
        wb = nb(r, 0.5, 120, 900, 0.1, atk=0.04) * 0.5
        wb *= 1 - 0.5 * 0.5 * (1 + np.sin(TAU * 14 * tarr(len(wb))))
        mx.add(wb, r.uniform(2, 92), r.uniform(-0.8, 0.8), 0.25)
    return mx.L, mx.R


def gen_sparrows(seed):
    r = rng(seed)
    n = BED
    mx = Mix(n, True)
    for buf in (mx.L, mx.R):
        buf += sd(lp(pinkish(r.standard_normal(n)), 900, 2), 0.03)
    for bi in range(5):
        f = r.uniform(3000, 4600)
        p = r.uniform(-0.9, 0.9)
        t = r.uniform(0, 5)
        while t < 93:
            c = sparrow_cluster(r, f)
            c = verb_mono(c, r, 0.4, 0.2, 5000)
            mx.add(c, t, p + r.uniform(-0.05, 0.05), r.uniform(0.2, 0.7))
            t += len(c) / SR + r.uniform(0.6, 7.0)
    return mx.L, mx.R


# ===================================================== ONE-SHOTS AND FOLEY
def stereo_from(x, r, pan=0.0, rt=0.25, wet=0.2):
    n = len(x)
    mx = Mix(n + int(rt * 1.3 * SR), False)
    mx.add(x, 0, pan, 1.0)
    mx.room(r, rt, wet, 5000)
    return mx.L, mx.R


def gen_coins(seed):
    r = rng(seed)
    mx = Mix(int(2.6 * SR))
    for t0 in (0.0, 0.07, 0.15, 0.32, 0.34, 0.66, 1.05):
        mx.add(coin(r, size=r.uniform(0.5, 1.0)), t0, r.uniform(-0.4, 0.4))
    mx.room(r, 0.25, 0.12, 6000)
    return mx.L, mx.R


def gen_steps_brick(seed):
    r = rng(seed)
    mx = Mix(int(4.4 * SR))
    t = 0.3
    for i in range(7):
        mx.add(step_brick(r, r.uniform(0.75, 1.0)), t, 0.3 * (-1) ** i)
        t += r.uniform(0.52, 0.62)
    mx.room(r, 0.35, 0.12, 4500)
    return mx.L, mx.R


def gen_balance_creak(seed):
    r = rng(seed)
    n = int(4.0 * SR)
    mx = Mix(n)
    res = [(1180, 1.0, 0.12), (1930, 0.7, 0.09), (2760, 0.45, 0.06), (3600, 0.3, 0.04)]
    for t0, d, r0, r1, a in [(0.1, 1.3, 38, 70, 0.9), (1.9, 1.5, 55, 28, 0.7)]:
        y = stick_slip(r, d, r0, r1, res)
        env = hann(len(y), 0.8) * (0.7 + 0.3 * slow(r, len(y), 3))
        mx.add(sd(y) * env, t0, r.uniform(-0.2, 0.2), a)
    # soft pings as the pan settles
    for t0, a in [(3.3, 0.25), (3.55, 0.12)]:
        mx.add(modes([1250, 2210, 3100], [0.25, 0.15, 0.08], [1, .5, .3], 0.8), t0, 0.0, a)
    mx.room(r, 0.25, 0.1, 5000)
    return mx.L, mx.R


def gen_horse_stamp(seed):
    r = rng(seed)
    mx = Mix(int(3.6 * SR))
    mx.add(hoof(r, 1.0, 80), 0.2, -0.1)
    mx.add(hoof(r, 0.85, 90), 1.45, -0.1)
    for t0, g in [(0.3, 0.5), (1.55, 0.45)]:
        for j in range(int(r.integers(6, 10))):
            mx.add(jingle_bell(r, size=r.uniform(0.15, 0.4) * g), t0 + j * r.uniform(0.04, 0.1), r.uniform(-0.3, 0.3))
        mx.add(nb(r, 0.25, 200, 700, 0.1, atk=0.03), t0 + 0.1, 0.0, 0.2)
    for t0 in (0.4, 1.7):
        for _ in range(2):
            mx.add(nb(r, 0.03, 1500, 5000, 0.006), t0 + r.uniform(0.0, 0.4), r.uniform(-0.4, 0.4), 0.2)
    mx.room(r, 0.4, 0.12, 4000)
    return mx.L, mx.R


def gen_temple_bell(seed):
    r = rng(seed)
    f0 = 520.0
    ratios = [0.5, 1.0, 1.19, 1.56, 2.0, 2.51, 2.74, 3.0, 4.1, 5.4]
    amps = [0.5, 1.0, 0.6, 0.5, 0.4, 0.3, 0.25, 0.2, 0.12, 0.08]
    taus = [1.3, 1.2, 1.0, 0.9, 0.75, 0.6, 0.55, 0.5, 0.35, 0.22]
    fr, ta, am, ph = [], [], [], []
    for rt, a, tau in zip(ratios, amps, taus):
        for det, sg in [(-0.6, 1), (0.7, 1)]:
            fr.append(f0 * rt + det)
            ta.append(tau)
            am.append(a * 0.5)
            ph.append(r.random() * 6)
    y = modes(fr, ta, am, 8.0, ph)
    click = np.zeros(len(y))
    c = nb(r, 0.06, 1800, 6500, 0.012, atk=0.0006) * 0.4
    click[:len(c)] = c
    y = y + click
    mx = Mix(len(y))
    mx.add(y, 0, 0.0)
    mx.room(r, 1.8, 0.25, 4500)
    return mx.L, mx.R


def gen_cloth_tear(seed):
    r = rng(seed)
    n = int(1.6 * SR)
    t = tarr(n)
    u = t / 1.6
    rate = 90 + 260 * np.exp(-((u - 0.25) / 0.2) ** 2) + 140 * np.exp(-((u - 0.7) / 0.2) ** 2)
    imp = poisson(r, n, rate, 0.7)
    y = bp(imp, 1400, 6800, 2)
    y = sd(y)
    env = np.clip(t / 0.015, 0, 1) * np.where(t < 1.2, 1.0, np.exp(-(t - 1.2) / 0.06))
    env = env * (0.6 + 0.4 * np.exp(0.7 * slow(r, n, 9)) / 1.3)
    fibre = sd(bp(r.standard_normal(n), 300, 1700)) * env * 0.25
    out = y * env + fibre
    return stereo_from(out, r, 0.0, 0.2, 0.1)


def gen_lamps_catching(seed):
    r = rng(seed)
    n = int(6.0 * SR)
    mx = Mix(n)
    for i, t0 in enumerate((0.3, 1.5, 2.8, 4.1)):
        d = 0.5
        m = int(d * SR)
        tt = tarr(m)
        fl = sd(lp(r.standard_normal(m), 1100, 2)) * (1 - np.exp(-tt / 0.03)) * np.exp(-tt / 0.14)
        sc = nb(r, 0.1, 1500, 6000, 0.03, atk=0.01) * 0.2
        low = np.sin(TAU * 70 * tt) * np.exp(-tt / 0.08) * 0.3
        mx.add(fl + low, t0, -0.7 + 0.45 * i, 0.9)
        mx.add(sc, t0 + 0.02, -0.7 + 0.45 * i, 0.5)
        m2 = int(2.0 * SR)
        t2 = tarr(m2)
        fire = sd(bp(r.standard_normal(m2), 200, 1200)) * np.exp(0.4 * slow(r, m2, 6)) * (1 - np.exp(-t2 / 0.1)) * np.exp(-t2 / 0.9)
        hs = sd(bp(r.standard_normal(m2), 2500, 7000)) * (1 - np.exp(-t2 / 0.1)) * np.exp(-t2 / 0.5)
        mx.add(fire * 0.18 + hs * 0.05, t0 + 0.05, -0.7 + 0.45 * i, 1.0)
    mx.room(r, 0.4, 0.1, 4000)
    return mx.L, mx.R


def gen_threads(seed):
    r = rng(seed)
    n = int(3.8 * SR)
    mx = Mix(n)
    cnt = 110
    ts = 0.05 + 3.0 * (r.random(cnt) ** 1.7)
    for t0 in np.sort(ts):
        f = r.uniform(3000, 9500)
        tau = r.uniform(0.1, 0.45)
        y = modes([f, f * 2.7], [tau, tau * 0.5], [1.0, 0.3], 0.9, ph=[r.random() * 6, r.random() * 6])
        mx.add(y, t0, r.uniform(-0.9, 0.9), float(np.exp(0.5 * r.standard_normal())) * 0.12 * (1.3 - t0 / 4))
    mx.room(r, 0.6, 0.3, 9000)
    return mx.L, mx.R


def gen_lamp_snuffed(seed):
    r = rng(seed)
    n = int(1.8 * SR)
    t = tarr(n)
    puff = nb(r, 0.3, 250, 1800, 0.07, atk=0.02)
    hiss = sd(hp(r.standard_normal(n), 2500)) * (1 - np.exp(-t / 0.02)) * np.exp(-t / 0.3)
    hiss = np.concatenate([np.zeros(int(0.06 * SR)), hiss])[:n] * 0.45
    crk = hp(poisson(r, n, 40 * np.exp(-t / 0.4), 0.8), 1500)
    crk = lp(crk, 6000) * 2
    out = np.zeros(n)
    out[:len(puff)] += puff * 1.0
    out += hiss + crk * 0.12 * np.exp(-t / 0.5)
    return stereo_from(out, r, 0.0, 0.25, 0.1)


def gen_cloth_flap(seed):
    r = rng(seed)
    n = int(1.2 * SR)
    mx = Mix(n)
    mx.add(nb(r, 0.3, 400, 2400, 0.1, atk=0.1), 0.0, 0.0, 0.25)
    for t0, g in [(0.18, 1.0), (0.42, 0.55), (0.62, 0.3)]:
        f = nb(r, 0.3, 150, 1500, 0.07, atk=0.004)
        snap = nb(r, 0.1, 1200, 5000, 0.012, atk=0.001) * 0.5
        mx.add(f, t0, 0.0, g)
        mx.add(snap, t0, 0.0, g)
        mx.add(np.sin(TAU * 110 * tarr(int(0.15 * SR))) * ex(int(0.15 * SR), 0.04), t0, 0.0, 0.3 * g)
    mx.room(r, 0.25, 0.08, 4000)
    return mx.L, mx.R


def gen_paper(seed):
    r = rng(seed)
    n = int(2.2 * SR)
    t = tarr(n)
    rate = 90 + 900 * (np.exp(-((t - 0.4) / 0.25) ** 2) + 0.8 * np.exp(-((t - 1.1) / 0.3) ** 2) + 0.5 * np.exp(-((t - 1.7) / 0.2) ** 2))
    imp = poisson(r, n, rate, 0.9)
    y = sd(bp(imp, 1800, 8500, 2))
    low = sd(bp(r.standard_normal(n), 250, 1000)) * (rate / rate.max()) * 0.15
    env = np.clip(t / 0.02, 0, 1) * np.where(t < 1.9, 1.0, np.exp(-(t - 1.9) / 0.08))
    out = (y * (0.2 + 0.8 * rate / rate.max()) * 0.5 + low) * env
    return stereo_from(out, r, 0.0, 0.2, 0.08)


def gen_pen(seed):
    r = rng(seed)
    n = int(4.2 * SR)
    mx = Mix(n)
    t = 0.15
    while t < 3.8:
        d = r.uniform(0.12, 0.5)
        m = int(d * SR)
        tt = tarr(m)
        grain = 0.4 + 0.6 * np.abs(sd(lp(r.standard_normal(m), 140, 2)))
        s = sd(bp(r.standard_normal(m), 2500, 8500)) * grain
        env = np.clip(tt / 0.03, 0, 1) * np.clip((d - tt) / 0.04, 0, 1)
        res = sd(bp(r.standard_normal(m), 1100, 1700)) * 0.15
        mx.add((s + res) * env * r.uniform(0.5, 1.0), t, 0.0, 0.5)
        if r.random() < 0.5:
            mx.add(nb(r, 0.03, 600, 2200, 0.006), t - 0.01, 0.0, 0.15)
        t += d + r.uniform(0.07, 0.3) + (0.5 if r.random() < 0.12 else 0.0)
    mx.room(r, 0.2, 0.06, 5000)
    return mx.L, mx.R


def gen_finger_tap(seed):
    r = rng(seed)
    n = int(2.6 * SR)
    mx = Mix(n)
    times = [0.1, 0.27, 0.43, 0.6, 1.4, 1.56, 1.73, 1.9]
    gains = [1.0, 0.8, 0.9, 0.7, 0.85, 0.7, 0.75, 0.5]
    for t0, g in zip(times, gains):
        f = np.array([220, 480, 810]) * r.uniform(0.92, 1.08)
        y = addl(modes(f, [0.04, 0.025, 0.015], [1.0, 0.5, 0.25], 0.25), nb(r, 0.04, 1000, 3500, 0.004) * 0.35)
        mx.add(y, t0, r.uniform(-0.15, 0.15), g * r.uniform(0.85, 1.0))
    mx.room(r, 0.25, 0.1, 4500)
    return mx.L, mx.R


def gen_claps(seed):
    r = rng(seed)
    n = int(3.2 * SR)
    mx = Mix(n)
    for t0, g in [(0.1, 0.8), (0.75, 1.0), (1.5, 0.9), (2.2, 0.7)]:
        m = int(0.15 * SR)
        imp = np.zeros(m)
        for k in range(int(r.integers(6, 11))):
            imp[int(r.uniform(0, 0.012) * SR)] += r.uniform(0.4, 1.0)
        y = bp(imp, 800, 3800, 2)
        y = y + sd(bp(r.standard_normal(m), 900, 3500)) * ex(m, 0.02) * 0.18
        y *= np.exp(-tarr(m) / 0.03)
        y += modes([r.uniform(1100, 1500)], [0.015], [0.5], 0.15)[:m] * 0.4
        mx.add(pk(y), t0, r.uniform(-0.2, 0.2), g * 0.8)
    mx.room(r, 0.55, 0.45, 4500)
    return mx.L, mx.R


def gen_chain(seed):
    r = rng(seed)
    n = int(2.4 * SR)
    mx = Mix(n)
    t = 0.05
    gap = 0.11
    a = 1.0
    while t < 1.8 and a > 0.04:
        f = r.uniform(2500, 5200)
        y = modes([f, f * 2.2, f * 3.7], [0.03, 0.02, 0.01], [1.0, 0.5, 0.3], 0.2, ph=[r.random() * 6 for _ in range(3)])
        y[:int(0.0015 * SR)] += r.standard_normal(int(0.0015 * SR)) * 0.4
        mx.add(y, t, r.uniform(-0.3, 0.3), a * r.uniform(0.6, 1.0))
        if r.random() < 0.4:
            mx.add(nb(r, 0.08, 300, 1600, 0.02), t, 0.0, 0.12 * a)
        t += gap * r.uniform(0.6, 1.3)
        gap *= 0.9
        a *= 0.9
    mx.room(r, 0.3, 0.1, 6000)
    return mx.L, mx.R


def gen_harness_jingle(seed):
    r = rng(seed)
    n = int(4.2 * SR)
    mx = Mix(n)
    t = 0.1
    k = 0
    while t < 3.6:
        for j in range(int(r.integers(3, 7))):
            mx.add(jingle_bell(r, size=r.uniform(0.3, 1.0)), t + j * r.uniform(0.01, 0.05), r.uniform(-0.4, 0.4), 0.6 if k % 2 == 0 else 0.4)
        creak = sd(bp(stick_slip(r, 0.25, 90, 60, [(380, 1.0, 0.03), (700, 0.5, 0.02)]), 200, 1000)) * hann(int(0.25 * SR), 0.8)
        mx.add(creak, t + 0.1, 0.0, 0.07)
        t += 0.4 + r.uniform(-0.05, 0.05)
        k += 1
    mx.room(r, 0.3, 0.1, 5000)
    return mx.L, mx.R


def gen_steps_hurried(seed):
    r = rng(seed)
    n = int(3.6 * SR)
    mx = Mix(n)
    t = 0.2
    i = 0
    while t < 3.0:
        mx.add(step_bare(r, r.uniform(0.7, 1.0)), t, 0.25 * (-1) ** i)
        t += 0.33 + r.uniform(-0.04, 0.04)
        i += 1
    mx.room(r, 0.7, 0.3, 4500)
    return mx.L, mx.R


def gen_bird_chirp(seed):
    r = rng(seed)
    n = int(1.8 * SR)
    mx = Mix(n)
    t = 0.1
    notes = [(3600, 4700, 0.07), (4600, 3900, 0.06), (3900, 5200, 0.05), (4900, 4200, 0.12)]
    for a, b, d in notes:
        w = whistle(d, a, b, mid=(a + b) / 2 * 1.08, harm=(1.0, 0.25, 0.06), p=1.0)
        mx.add(w, t, 0.1, 0.8)
        t += d + r.uniform(0.07, 0.15)
    t += 0.35
    for a, b, d in notes[:3]:
        w = whistle(d, a * 0.96, b * 0.96, mid=(a + b) / 2 * 1.08, harm=(1.0, 0.25, 0.06))
        mx.add(w, t, 0.1, 0.6)
        t += d + r.uniform(0.07, 0.12)
    mx.room(r, 0.4, 0.2, 7000)
    return mx.L, mx.R


def gen_rockfall(seed):
    r = rng(seed)
    n = int(6.4 * SR)
    t = tarr(n)
    mx = Mix(n)
    env = (1 - np.exp(-t / 0.15)) * np.exp(-t / 1.6)
    env *= 0.6 + 0.4 * np.exp(0.6 * slow(r, n, 3)) / 1.5
    rum = (sd(lp(r.standard_normal(n), 220, 2)) + 0.5 * sd(bp(r.standard_normal(n), 250, 1100))) * env
    mx.add(rum, 0.0, 0.0, 0.35)
    for _ in range(9):
        tt = float(0.05 + r.exponential(0.9))
        m = int(0.6 * SR)
        th = np.sin(TAU * np.cumsum(r.uniform(60, 110) * (1 + 0.5 * np.exp(-tarr(m) / 0.04))) / SR) * ex(m, 0.09)
        th += nb(r, 0.6, 100, 900, 0.06) * 0.5
        mx.add(th, tt, r.uniform(-0.5, 0.5), float(r.uniform(0.35, 0.8)) * np.exp(-tt / 3))
    for _ in range(150):
        tt = 0.1 + float(r.exponential(1.5))
        if tt > 5.8:
            continue
        f = r.uniform(500, 3500)
        y = modes([f, f * 1.9], [r.uniform(0.006, 0.02), 0.01], [1.0, 0.4], 0.1)
        y = addl(y, nb(r, 0.1, 800, 4500, 0.006) * 0.4)
        mx.add(y, tt, r.uniform(-0.9, 0.9), float(np.exp(0.7 * r.standard_normal())) * 0.12 * np.exp(-tt / 3.5))
    mx.room(r, 0.9, 0.2, 3500)
    return mx.L, mx.R


def gen_thunder(seed):
    r = rng(seed)
    n = int(7.6 * SR)
    t = tarr(n)
    mx = Mix(n)
    env = np.zeros(n)
    sw = [(0.9, 0.5, 1.0), (1.7, 0.7, 0.8), (2.6, 0.8, 0.9), (3.6, 1.0, 0.6), (4.8, 1.2, 0.4)]
    for c, w, a in sw:
        env += a * np.exp(-0.5 * ((t - c) / w) ** 2)
    env *= np.exp(-np.clip(t - 2.0, 0, None) / 2.4)
    env *= (1 - np.exp(-t / 0.5))
    rum = sd(bp(r.standard_normal(n), 30, 140, 3)) * env
    mid = sd(bp(r.standard_normal(n), 160, 600, 2)) * (env ** 1.8) * 0.5
    sub = np.sin(TAU * (38 + 6 * slow(r, n, 0.8)).cumsum() / SR) * env * 0.5
    mx.add(rum + mid + sub, 0.0, -0.1, 1.0)
    mx.add(0.7 * sd(bp(r.standard_normal(n), 30, 160, 3)) * env, 0.012, 0.15, 0.6)
    return mx.L, mx.R


def gen_cannon(seed):
    r = rng(seed)
    n = int(7.4 * SR)
    t = tarr(n)
    mx = Mix(n)
    boom = sd(lp(r.standard_normal(n), 520, 2)) * (1 - np.exp(-t / 0.012)) * np.exp(-t / 0.2)
    thump = np.sin(TAU * np.cumsum(32 + 30 * np.exp(-t / 0.15)) / SR) * (1 - np.exp(-t / 0.01)) * np.exp(-t / 0.55)
    thump2 = np.sin(TAU * np.cumsum(55 + 25 * np.exp(-t / 0.2)) / SR) * (1 - np.exp(-t / 0.01)) * np.exp(-t / 0.4)
    rr = np.exp(0.5 * slow(r, n, 1.5))
    rum = sd(lp(r.standard_normal(n), 190, 3)) * (1 - np.exp(-t / 0.15)) * np.exp(-t / 1.5) * rr
    dry = boom * 0.9 + thump * 0.9 + thump2 * 0.4 + rum * 0.55
    mx.add(dry, 0.03, 0.0, 1.0)
    for dt, g, fc in [(0.9, 0.3, 420), (1.9, 0.22, 330), (3.2, 0.14, 260)]:
        e = lp(dry[: int(3.5 * SR)], fc, 2)
        mx.add(e, 0.03 + dt, r.uniform(-0.4, 0.4), g)
    return mx.L, mx.R


def gen_carriage(seed, hooves, hoof_gain=0.8):
    r = rng(seed)
    dur = 8.0
    n = int(dur * SR)
    t = tarr(n)
    wob = 1 + 0.35 * np.sin(TAU * 3.1 * t + 0.5 * slow(r, n, 1.0))
    mx = Mix(n)
    for buf in (mx.L, mx.R):
        rum = sd(bp(r.standard_normal(n), 40, 500, 2)) * wob
        crunch = sd(bp(poisson(r, n, 1400, 0.7), 700, 4200)) * (0.7 + 0.3 * wob)
        rim = sd(bp(r.standard_normal(n), 1500, 5000)) * 0.3 * np.exp(0.5 * slow(r, n, 6))
        buf += 0.55 * rum + 0.28 * crunch + 0.05 * rim
    for _ in range(int(dur * 7)):
        f = r.uniform(900, 2600)
        y = nb(r, 0.05, 1500, 5500, 0.006) * 0.6 + modes([f], [0.015], [0.4], 0.05)
        mx.add(y, r.uniform(0, dur - 0.1), r.uniform(-0.6, 0.6), r.uniform(0.15, 0.45))
    for t0 in (0.6, 3.2, 5.6):
        d = 1.0
        cr = sd(bp(stick_slip(r, d, 70, 55, [(260, 1.0, 0.04), (540, 0.6, 0.03)]), 150, 900)) * hann(int(d * SR), 0.7)
        mx.add(cr, t0, r.uniform(-0.3, 0.3), 0.07)
    if hooves:
        step = 0.33
        tt = 0.1
        j = 0
        while tt < dur - 0.3:
            mx.add(hoof(r, 1.0, r.uniform(78, 100)), tt + r.uniform(-0.01, 0.01), 0.25 * (-1) ** j, hoof_gain * r.uniform(0.7, 1.0))
            tt += step * r.uniform(0.94, 1.06)
            j += 1
        for _ in range(int(dur * 5)):
            mx.add(jingle_bell(r, size=0.1), r.uniform(0, dur - 0.5), r.uniform(-0.5, 0.5), 0.5)
    return mx.L, mx.R


def gen_shehnai(seed):
    r = rng(seed)
    dur = 4.0
    n = int(dur * SR)
    t = tarr(n)
    kt = [0.0, 0.5, 0.72, 1.1, 1.32, 1.8, 2.02, 2.5, 2.72, 3.05, 3.4, 3.7, 4.0]
    kc = [0, 0, 100, 100, 400, 400, 500, 700, 700, 400, 100, 0, 0]
    cents = np.interp(t, kt, kc)
    k = int(0.07 * SR)
    cents = np.convolve(np.pad(cents, (k, k), mode='edge'), np.ones(k) / k, mode='same')[k:-k]
    vdep = np.clip((t - 0.4) / 0.5, 0, 1) * 16
    cents = cents + vdep * np.sin(TAU * 5.6 * t) + 4 * slow(r, n, 1.2)
    f0 = 293.66 * 2 ** (cents / 1200.0)
    env = np.clip(t / 0.09, 0, 1) ** 1.2 * np.clip((dur - t) / 0.35, 0, 1) ** 1.3
    env = env * (1 + 0.08 * slow(r, n, 2.5)) * (1 + 0.1 * np.sin(TAU * 5.6 * t + 1.0) * np.clip((t - 0.4) / 0.5, 0, 1))
    y = np.zeros(n)
    for det in (-5.0, 5.0):
        fd = f0 * 2 ** (det / 1200.0)
        ph = TAU * np.cumsum(fd) / SR
        for h in range(1, 41):
            fh = fd * h
            if fh.max() > 11000:
                break
            a = (1.0 / h ** 0.9) * (0.22 + 1.0 / (1 + ((fh - 1350) / 650) ** 2) + 0.55 / (1 + ((fh - 2600) / 900) ** 2))
            y += a * np.sin(h * ph + h * 0.3 * det)
    y *= env
    y += sd(bp(r.standard_normal(n), 1500, 5500)) * env * 0.02 * y.std()
    y = y / (np.max(np.abs(y)) + 1e-12)
    mx = Mix(int(4.8 * SR))
    mx.add(y, 0.0, 0.0, 1.0)
    mx.room(r, 1.2, 0.22, 5000)
    return mx.L, mx.R


SOUNDS = [
    # name, kind, level (bed rms dBFS | one-shot peak dBFS), tail_fade_s, seed, fn, method
    ("lane ambience", "bed", -27, 0, 101, lambda s: gen_lane(s),
     "air and gusted leaf-rustle noise, wordless formant-syllable voices far off, hen clucks, one slow cart pass (rumble, grit, axle creak)"),
    ("lamp flame", "bed", -34, 0, 102, gen_lamp_flame,
     "low flickering band noise with slow flicker modulation, faint air hiss, sparse soft pops and crackles"),
    ("day room tone", "bed", -33, 0, 103, gen_room_tone,
     "very low pink-noise hush with slow breathing, faint outside sparrow chips through a small room, rare house ticks"),
    ("noon hush (distant crow, cicada)", "bed", -30, 0, 104, gen_noon,
     "amplitude-pulsed 4-8 kHz noise cicada layers with slow swell, heat hiss, two bouts of far reverberant crow caws"),
    ("rain and wind", "bed", -24, 0, 105, gen_rain_wind,
     "dense band-noise rain wash plus impulse grit, roof drone, tile pings, gutter plinks, slow gusting low-passed wind"),
    ("soft sobbing", "bed", -30, 0, 106, gen_sobbing,
     "breathy formant-vowel sobs with inhale catches, falling pitch and shaky exhales in irregular groups, quiet room"),
    ("crowd murmur", "bed", -26, 0, 107, gen_crowd,
     "about 900 overlapping wordless formant-syllable phrases of mixed voices plus 300-2800 Hz babble noise, courtyard room"),
    ("distant morning birds, quiet lane", "bed", -32, 0, 108, gen_morning_birds,
     "far whistles, koel-like rising calls, trills and twitters low-passed and reverberated over a hushed air bed"),
    ("night crickets", "bed", -30, 0, 110, gen_night_crickets,
     "16 gated 4.1-5.3 kHz pulse-chirp crickets with differing rates, slow on/off swells, quiet night air"),
    ("low men's chuckles", "bed", -36, 0, 111, gen_chuckles,
     "sparse low breathy voiced ha-ha bursts (formant-filtered sawtooth, 105-140 Hz) in a small room"),
    ("pigeons cooing", "bed", -32, 0, 112, gen_pigeons,
     "three pigeons with rolling three-note harmonic coos in a small room, occasional wing flutters"),
    ("sparrow chirping", "bed", -32, 0, 113, gen_sparrows,
     "five sparrows' irregular clusters of short harmonic chips with noise, panned apart"),
    ("light rain drip", "bed", -32, 0, 114, gen_drip,
     "sparse irregular pitched plinks with a quick upward sweep over a thin high rain hiss"),
    ("water lapping", "bed", -30, 0, 115, gen_lapping,
     "irregular swell-and-fall low-passed noise laps, soft wash, occasional rising-sine plops"),
    ("hookah bubbling", "bed", -32, 0, 116, gen_hookah,
     "rising-sine bubbles, burbling gurgle noise and a soft inhale hiss during draws every 12-19 s"),
    ("coins clinking", "one", -6, 0, 201, gen_coins,
     "seven coin hits, each four inharmonic decaying partials plus a click"),
    ("footsteps on brick", "one", -6, 0, 202, gen_steps_brick,
     "seven sandal steps: sine thud, heel click, scuff noise and a faint brick ping"),
    ("brass balance creak", "one", -6, 0, 203, gen_balance_creak,
     "stick-slip friction impulses into four brass resonances, two swings, soft pings as the pan settles"),
    ("horse stamp and harness", "one", -6, 0, 204, gen_horse_stamp,
     "two hoof thuds (sine drop plus filtered noise) each followed by small inharmonic harness bells"),
    ("temple bell", "one", -5, 1.0, 205, gen_temple_bell,
     "ten inharmonic bronze partials with detuned beating pairs and different decays, strike click, hall tail"),
    ("cloth tearing", "one", -6, 0, 206, gen_cloth_tear,
     "rate-modulated impulse train band-passed at 1.4-6.8 kHz (jagged ripping) plus fibre noise"),
    ("shehnai", "one", -6, 0.3, 207, gen_shehnai,
     "additive reed tone (two detuned voices, 40 harmonics, 1.4/2.6 kHz nasal formants), vibrato and meend phrase D4-A4, hall"),
    ("lamps catching", "one", -6, 0, 208, gen_lamps_catching,
     "four soft low-passed noise flares with a sub thump, each settling to a faint flame hiss"),
    ("silver threads falling", "one", -6, 0.3, 209, gen_threads,
     "110 high two-partial pings 3-9.5 kHz, dense early and thinning, in a bright room"),
    ("lamp snuffed", "one", -6, 0, 210, gen_lamp_snuffed,
     "breath puff (band noise) then a decaying high hiss and fizzle crackle"),
    ("cloth flap", "one", -6, 0, 211, gen_cloth_flap,
     "whoosh swell then three decaying band-noise flaps with snap and thump"),
    ("paper rustle", "one", -6, 0, 212, gen_paper,
     "impulse crackle with clumped rate bursts band-passed 1.8-8.5 kHz plus low crumple noise"),
    ("light rain drip", "skip", 0, 0, 0, None, ""),
    ("fingers tapping wood", "one", -6, 0, 213, gen_finger_tap,
     "eight soft wood knocks, three decaying modes plus a click, in two small rolls"),
    ("cannon fire", "one", -4, 0.6, 214, gen_cannon,
     "muffled low-passed noise boom, two falling sub-bass sines, long low rumble and hill echoes"),
    ("bird chirp", "one", -6, 0, 215, gen_bird_chirp,
     "two short phrases of four harmonic whistle notes with glides, small room"),
    ("rockfall", "one", -5, 0.6, 216, gen_rockfall,
     "rumble noise, early boulder thuds and about 150 decaying stone clacks, canyon room"),
    ("distant thunder", "one", -4, 0.8, 217, gen_thunder,
     "30-140 Hz band noise under rolling swell envelope, mid rumble, wandering sub sine"),
    ("pen scratching", "one", -6, 0, 218, gen_pen,
     "strokes of grainy 2.5-8.5 kHz noise with nib taps and pauses"),
    ("carriage wheels and hooves", "one", -6, 0, 219, lambda s: gen_carriage(s, True),
     "dirt-road rumble and grit with wheel wobble, iron-rim ticks, axle creaks, plus hoof thuds at a trot and faint harness bells"),
    ("hurried footsteps on bare floor", "one", -6, 0, 220, gen_steps_hurried,
     "nine quick bare-foot slaps (band noise plus thud) in a stone room"),
    ("horse harness jingle", "one", -6, 0, 221, gen_harness_jingle,
     "trot-paced inharmonic bell sets with soft leather creaks"),
    ("carriage wheels", "one", -6, 0, 222, lambda s: gen_carriage(s, False),
     "the carriage wheel bed without hooves or bells: rumble, grit, rim ticks, creaks, no tonal engine content"),
    ("soft hand claps", "one", -6, 0, 223, gen_claps,
     "four claps from clustered micro-impulses band-passed 0.8-3.8 kHz, room reverb"),
    ("brass chain settling", "one", -6, 0, 224, gen_chain,
     "a decelerating cascade of small bright metal ticks with decaying amplitude"),
]
SOUNDS = [s for s in SOUNDS if s[1] != "skip"]


def fname(name):
    s = name.lower()
    for ch in "(),'":
        s = s.replace(ch, "")
    s = re.sub(r"[^a-z]+", "-", s).strip("-")
    return s + ".wav"


def finalize(L, R, kind, level, tail_fade, seed):
    r = rng(seed + 7000)
    x = np.stack([L, R]).astype(np.float64)
    if kind == "bed":
        n = BED
        x = np.stack([fit(c, n) for c in x])
    else:
        # trim trailing near-silence beyond what is needed, bound 0.4..8 s
        n = x.shape[1]
        env = np.max(np.abs(x), axis=0)
        thr = env.max() * 10 ** (-60 / 20)
        idx = np.where(env > thr)[0]
        end = min(int(idx[-1] + 0.06 * SR), n) if len(idx) else n
        end = int(np.clip(end, 0.4 * SR, 8.0 * SR))
        x = x[:, :end]
        n = x.shape[1]
    x = x - x.mean(axis=1, keepdims=True)
    peak_lim = 10 ** (-3.6 / 20)
    if kind == "bed":
        rms = np.sqrt(np.mean(x ** 2))
        g = 10 ** (level / 20) / rms
        g = min(g, peak_lim / np.max(np.abs(x)))
    else:
        g = 10 ** (level / 20) / np.max(np.abs(x))
    x *= g
    if tail_fade:
        k = int(tail_fade * SR)
        x[:, -k:] *= np.linspace(1, 0, k) ** 2
    fl = 10 ** (-70 / 20)
    for c in range(2):
        x[c] += sd(lp(pinkish(r.standard_normal(n)), 3000, 1), fl)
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
    lic = {}
    lines = []
    for name, kind, level, tail, seed, fn, method in SOUNDS:
        f = fname(name)
        lic[f] = {"title": name, "licence": "CC0-1.0", "author": "Earnalism (synthesised)",
                  "basis": {"rule": "cc0-synthesis"}}
        lines.append("- `%s` (%s): %s" % (f, name, method))
        if only and only not in name.lower():
            continue
        t0 = time.time()
        L, R = fn(seed)
        x = finalize(L, R, kind, level, tail, seed)
        write_wav(os.path.join(HERE, f), x)
        print("%-44s %6.1fs  %5.1fs" % (f, x.shape[1] / SR, time.time() - t0), flush=True)
    if not only:
        with open(os.path.join(HERE, "licences.json"), "w") as fh:
            json.dump(lic, fh, indent=2, sort_keys=True)
            fh.write("\n")
        intro = (
            "# Thakurda ambience and foley library\n\n"
            "These %d files are original numpy synthesis written for this film (generator: `synth_sfx.py`, "
            "deterministic, fixed seed per file, no samples, no recordings, no downloads) and are dedicated to the "
            "public domain under CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/). Format: WAV, 48 kHz, "
            "stereo, 16-bit PCM, peak at most -3 dBFS, a -70 dBFS noise floor, 10 ms fades on one-shots; beds are "
            "exactly 95.0 s and unfaded. Levels are authored relative to each other for quiet use under narration, "
            "not loudness-matched. Rerun `python3 synth_sfx.py` to regenerate byte-identical files.\n\n"
            "## Files and methods\n\n" % len(SOUNDS))
        with open(os.path.join(HERE, "README.md"), "w") as fh:
            fh.write(intro + "\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
