#!/usr/bin/env python3
"""Interface sounds of the Earth-stops cue sheet, made by synthesis (numpy only, seeded, no input recording).

  python3 -I make_sfx.py [--out DIR]

Writes DIR/interface-tick.wav (E1), DIR/soft-whoosh.wav (E2), DIR/low-drone.wav (E3) and DIR/licences.json, and (always)
the same licences.json beside this script. The wav files are private media and stay out of git; they are rebuilt from this
script (same numpy, same bytes) and their sha256 is in licences.json. Files are 48 kHz, 24-bit, mono.
What each is (cue-sheet-v3.md section 4): E1 one short, soft, dry tick; E2 a soft pitchless graphic whoosh of 0.6 s; E3 a very
low steady tone, no movement, only for a score with no drone. Every file starts and ends on a raised-cosine fade from and to
exact zero, has no DC offset and peaks below -6 dBFS (measured by this script; it exits 1 if any check fails).
They are made by the Earnalism pipeline and used under the owner's authorisation of 18 December 2026 (section G item 3). No
licence and no public-domain dedication (CC0 or other) is made: that would be the owner's decision. The record therefore does
not claim the CC0 form that skills/.../eav/cue.licence_ok accepts.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from wavio import write_wav24  # noqa: E402

SR = 48000
SEED = 20261217
PEAK_LIMIT_DBFS = -6.0
LICENCE = "No third-party licence: Earnalism pipeline synthesis, no licence or public-domain dedication made"
CHECK = {"edge_abs_max": 1e-4, "dc_abs_max": 1e-3, "peak_dbfs_max": PEAK_LIMIT_DBFS}


def db(x):
    return 20 * np.log10(max(float(x), 1e-12))


def to_peak(x, peak_dbfs):
    return x * (10 ** (peak_dbfs / 20) / np.max(np.abs(x)))


def fade_edges(x, n_in, n_out):
    x = x.copy()
    if n_in:
        x[:n_in] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(n_in) / n_in)       # 0 at the first sample
    if n_out:
        x[-n_out:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(1, n_out + 1) / n_out)   # 0 at the last sample
    x[0] = 0.0
    x[-1] = 0.0
    return x


def tick():
    """E1: a soft dry tick, 60 ms: a 1.9 kHz body with a 3.8 kHz overtone, a faint noise transient, 8 ms decay."""
    rng = np.random.default_rng(SEED + 1)
    n = int(0.060 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * 1900 * t) * np.exp(-t / 0.008) + 0.25 * np.sin(2 * np.pi * 3800 * t) * np.exp(-t / 0.004)
    nz = np.diff(rng.standard_normal(n + 1)) * np.exp(-t / 0.0015) * 0.05
    x = fade_edges(body + nz, int(0.0008 * SR), int(0.012 * SR))
    return to_peak(x - x.mean() * np.hanning(n), -10.0)


def whoosh():
    """E2: 0.6 s of noise through a low-pass whose cut-off sweeps 600 -> 3200 -> 900 Hz, a swell of 0.38 s up and 0.22 s down."""
    rng = np.random.default_rng(SEED + 2)
    n = int(0.600 * SR)
    t = np.arange(n) / SR
    fc = np.interp(t, [0.0, 0.38, 0.60], [600.0, 3200.0, 900.0])
    a = 1.0 - np.exp(-2 * np.pi * fc / SR)
    w = rng.standard_normal(n)
    y = np.empty(n)
    s = 0.0
    for i in range(n):
        s += a[i] * (w[i] - s)
        y[i] = s
    slow = np.empty(n)                                    # remove everything under about 150 Hz (no thump, no DC)
    s, a0 = 0.0, 1.0 - np.exp(-2 * np.pi * 150.0 / SR)
    for i in range(n):
        s += a0 * (y[i] - s)
        slow[i] = s
    y = y - slow
    up = np.clip(t / 0.38, 0, 1)
    down = np.clip((0.60 - t) / 0.22, 0, 1)
    env = np.where(t < 0.38, np.sin(0.5 * np.pi * up) ** 2, np.sin(0.5 * np.pi * down) ** 2)
    x = fade_edges(y * env, int(0.010 * SR), int(0.010 * SR))
    return to_peak(x - x.mean() * np.hanning(n), -12.0)


def drone(seconds=36.0):
    """E3: 36 s of a steady low tone (A1 55 Hz with a quiet octave and a quiet fifth above the octave), no movement, 0.5 s fades."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 55.0 * t) + 0.30 * np.sin(2 * np.pi * 110.0 * t) + 0.10 * np.sin(2 * np.pi * 165.0 * t)
    x = fade_edges(x, int(0.5 * SR), int(0.5 * SR))
    return to_peak(x - x.mean() * np.hanning(n), -14.0)


FILES = {"interface-tick.wav": (tick, "E1 interface tick (original synthesis)"),
         "soft-whoosh.wav": (whoosh, "E2 soft graphic whoosh (original synthesis)"),
         "low-drone.wav": (drone, "E3 steady low tone (original synthesis)")}


def measure(x):
    pk = float(np.max(np.abs(x)))
    n = int(0.002 * SR)
    return {"seconds": round(len(x) / SR, 4), "peak_dbfs": round(db(pk), 2), "rms_dbfs": round(db(np.sqrt(np.mean(x ** 2))), 2),
            "first_sample": float(x[0]), "last_sample": float(x[-1]), "max_abs_in_first_and_last_2ms": float(max(np.abs(x[:n]).max(), np.abs(x[-n:]).max())),
            "dc_offset_over_peak": round(float(abs(np.mean(x)) / pk), 8)}


def main(argv):
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else HERE
    out.mkdir(parents=True, exist_ok=True)
    me = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    rec, ok = {}, True
    for name, (fn, title) in FILES.items():
        x = fn()
        m = measure(x)
        bad = [k for k, bad_ in (("first/last sample not zero", abs(m["first_sample"]) > CHECK["edge_abs_max"] or abs(m["last_sample"]) > CHECK["edge_abs_max"]),
                                 ("DC offset", m["dc_offset_over_peak"] > CHECK["dc_abs_max"]),
                                 ("peak at or above -6 dBFS", m["peak_dbfs"] >= PEAK_LIMIT_DBFS)) if bad_]
        ok &= not bad
        p = out / name
        write_wav24(p, x, SR)
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        rec[name] = {"title": title, "licence": LICENCE, "author": "Earnalism production pipeline (synthesis by this script)",
                     "origin": "script_synthesised", "ownership_claim": "owner_authorised_use", "exclusive_claim": False,
                     "basis": {"rule": "script-synthesised", "source": "none: generated from nothing but a seed",
                               "declared_in": "production/audiovisual/earth-stops/sound/sfx/README.md; generated by "
                                              "production/audiovisual/earth-stops/sound/sfx/make_sfx.py (numpy, seed 20261217 plus a per-file offset, no input recording)",
                               "sha256": sha, "generator_sha256": me},
                     "measured": m, "checks_failed": bad}
        print(f"{name}: {m['seconds']} s peak {m['peak_dbfs']} dBFS rms {m['rms_dbfs']} dBFS first-and-last-2ms max {m["max_abs_in_first_and_last_2ms"]:.2e} dc/peak {m['dc_offset_over_peak']:.1e} sha {sha[:16]} {'FAIL ' + ', '.join(bad) if bad else 'ok'}")
    text = json.dumps(rec, indent=1, ensure_ascii=False) + "\n"
    (HERE / "licences.json").write_text(text, encoding="utf-8")
    if out.resolve() != HERE:
        (out / "licences.json").write_text(text, encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
