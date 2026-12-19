#!/usr/bin/env python3
"""PLACEHOLDER music stems, plain synthesized pads, to prove the arrangement-and-mix chain before any music exists.

  python3 -I make_placeholder_stems.py [--out DIR]     writes DIR/placeholder-<mood>-<role>-<seed>.wav for the 21 items of music-spec-v1.json

These are NOT music and never a candidate score: sums of sines on D with slow level and stereo drift, one per spec item, each as long
as its item's duration_s. Every file name carries "placeholder". They exist so that arrange_mix.py can be measured against R-C2 and R-C3
with stems of the real lengths. Deterministic (seeded), 48 kHz, 24-bit, stereo, outside git.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wavio import write_wav24  # noqa: E402

SR = 48000
D = 73.416      # D2
# semitone offsets of the notes a pad uses: root, fifth, and a colour note by mood (dorian 9th, mixolydian 7th, aeolian b6, ionian 3rd)
COLOUR = {"still": 14, "dry": 7, "round": 10, "cold": 8, "deep": 8, "tide": 5, "warm": 16}
OCT = {"still": 1, "dry": 1, "round": 1, "cold": 2, "deep": 0, "tide": 1, "warm": 1}
ROLE_SPAN = {"drone": [0], "solo": [12, 14, 19], "phrase": [0, 7, 12, 15]}


def pad(mood, role, seed, seconds):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    notes = [0, 7, COLOUR[mood]] if role != "solo" else ROLE_SPAN["solo"]
    for k, semi in enumerate(notes + ([12] if role == "phrase" else [])):
        f = D * (2.0 ** (OCT[mood] + semi / 12.0))
        for ch, det in ((0, 1.0 - 0.0007), (1, 1.0 + 0.0007)):
            period = rng.uniform(7.0, 19.0)
            lfo = 0.6 + 0.4 * np.sin(2 * np.pi * (t / period + rng.uniform()))
            amp = 1.0 / (1 + k) * (0.5 if role == "drone" and k else 1.0)
            out[:, ch] += amp * lfo * (np.sin(2 * np.pi * f * det * t + rng.uniform(0, 6.28)) + 0.3 * np.sin(2 * np.pi * 2 * f * det * t + rng.uniform(0, 6.28)))
    edge = int(0.5 * SR)
    out[:edge] *= (0.5 - 0.5 * np.cos(np.pi * np.arange(edge) / edge))[:, None]
    out[-edge:] *= (0.5 + 0.5 * np.cos(np.pi * np.arange(1, edge + 1) / edge))[:, None]
    return out * (10 ** (-4.0 / 20) / np.abs(out).max())


def main(argv):
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else Path("/tmp/claude-0/s/225564268549/scratchpad/sound/placeholder-stems")
    out.mkdir(parents=True, exist_ok=True)
    spec = json.loads((HERE / "music-spec-v1.json").read_text(encoding="utf-8"))
    for it in spec["items"]:
        mood, role, _ = it["key"].split("-")
        write_wav24(out / f"placeholder-{it['key']}.wav", pad(mood, role, it["seed"], it["duration_s"]), SR)
    print(f"wrote {len(spec['items'])} placeholder stems to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
