#!/usr/bin/env python3
"""Mix 7 of the Earth-stops film (finding D06 of full-master-review-b8f9d20deafd-20261224.md): mix 6, unchanged up to the end of
the last narrated word, plus the end sequence's own score carried across the closing hold.  No model call, no new sample.

    PY -B build_mix7.py --out DIR [--record mix7-record.json]        (PY needs numpy; ffmpeg only for the meters)

Mix 6 is silent from the last word (526.63 s) to the end card (528.625 s), where the join starts the end sequence's score with a
1.5 s linear fade-in.  Mix 7 adds, to mix 6's samples from 526.68 s only, the passage of that same score stem that comes just
before the join's, at the join's own gain:
    526.68 - 527.08 s    fades up to 8 dB under that gain (a hush under the closing hold, no narration)
    527.60 - 528.625 s   rises to that gain
    528.625 - 530.125 s  fades out linearly while the join's copy of the same samples fades in, so their sum holds level
The join's plan (bridge) is unchanged.  Every sample before 526.68 s, so every narration sample, is mix 6's own.

Contract es15 calls this stretch the "silent closing hold".  Mix 7 reads that as a hold without words; whether it does is root's
decision, and mix 6 stays in place if it does not."""
import argparse
import hashlib
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parents[1]
MIX6 = EARTH / "media/sound-mix6/mix6-master-24bit.wav"
MIX6_SHA = "a44fa7e439d5c068706e453a08b1a2936d3ac66778a408bf9c891b61752c75d3"
STEM = EARTH / "media/sound-mix3-stems/mix3-music-at-master-level.wav"
STEM_SHA = "8a95d11d73017b01809d8f20e83e9f70e78b12d424a699db81849a13ca7f61a6"
SR, FPS = 48000, 24
JOIN_FRAME = 12687              # the join starts the end score here (run_master: the last shot's start)
JOIN_STEM_S = 500.0 - (12867 + 48 - 12687) / FPS      # the stem time the join plays at JOIN_FRAME
GAIN_DB = 7.4                   # the end sequence record's score gain, as the join applies it
FADE_IN_S = 1.5                 # the join's fade-in
HOLD_DB = -8.0


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read24(path):
    with wave.open(str(path), "rb") as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if (ch, sw, sr) != (2, 3, SR):
        raise SystemExit(f"{path.name}: expected 48 kHz 24-bit stereo")
    b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
    v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
    v = np.where(v >= 1 << 23, v - (1 << 24), v)
    return v.reshape(-1, 2).astype(np.int32)


def write24(path, x):
    u = x.reshape(-1).astype("<i4").view(np.uint8).reshape(-1, 4)[:, :3]
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(u.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--record", default=str(HERE / "mix7-record.json"))
    a = ap.parse_args()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for p, want in ((MIX6, MIX6_SHA), (STEM, STEM_SHA)):
        if sha(p) != want:
            raise SystemExit(f"REFUSED: {p.name} is not the recorded file")
    timing = json.loads((EARTH / "timing/timing-v7.json").read_text())
    last_word = float(timing["words"]["end_s"][-1])
    start = int(round((last_word + 0.05) * SR))
    join = JOIN_FRAME * SR // FPS
    end = join + int(FADE_IN_S * SR)
    mix = read24(MIX6)
    stem = read24(STEM)
    off = int(round(JOIN_STEM_S * SR)) - join
    piece = stem[start + off:end + off].astype(np.float64)
    if len(piece) != end - start:
        raise SystemExit("REFUSED: the score stem is too short for the passage")
    t = np.arange(start, end) / SR
    t0, tj = start / SR, join / SR
    env = np.interp(t, [t0, t0 + 0.4, tj - 1.025, tj], [0.0, 10 ** (HOLD_DB / 20), 10 ** (HOLD_DB / 20), 1.0])
    env = np.where(t >= tj, 1.0 - (t - tj) / FADE_IN_S, env)
    piece *= (env * 10 ** (GAIN_DB / 20))[:, None]
    new = mix.copy()
    new[start:end] = np.clip(mix[start:end] + np.rint(piece).astype(np.int64), -(1 << 23), (1 << 23) - 1)
    target = out / "mix7-master-24bit.wav"
    write24(target, new)
    back = read24(target)
    changed = np.flatnonzero((back != mix).any(axis=1))
    if not len(back) == len(mix) or changed.min() < start or changed.max() >= end:
        raise SystemExit("REFUSED: a sample outside the passage differs from mix 6")
    rec = {"schema": "earth-stops.mix7-record/1", "finding": "D06", "nobody_has_listened": True,
           "script_sha256": sha(__file__), "mix6_sha256": MIX6_SHA, "score_stem_sha256": STEM_SHA,
           "output": {"file": target.name, "sha256": sha(target), "bytes": target.stat().st_size, "samples": len(back),
                      "seconds": len(back) / SR},
           "passage": {"from_s": start / SR, "join_s": tj, "to_s": end / SR, "gain_db": GAIN_DB, "hold_db": HOLD_DB,
                       "stem_from_s": (start + off) / SR},
           "narration": {"last_word_end_s": last_word, "first_changed_sample_s": int(changed.min()) / SR,
                         "samples_before_passage_identical": True, "samples_after_passage_identical": True}}
    Path(a.record).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
