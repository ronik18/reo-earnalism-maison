#!/usr/bin/env python3
"""Captions v7.6 from v7.5: five cue times only.  No word, cue boundary between words or line break changes.

    python3 -B captions/make_captions_v76.py [--check]

After the speech-recognition and caption check of master 0db88f85 (docs/media-studio/direction/earth/
asr-caption-check-0db88f85-20261224.md).  Times are master seconds; onsets were re-read from the narration-alone audio by
signal energy (spectrum and band levels, 20 ms window, 5 ms step).  v7.5 is not written.
- cue 111 starts 431.380 -> 431.300: "at" begins about 431.36 by energy, 431.18 by the recogniser; inside 200 ms of both.
- cue 130 starts 490.959 -> 490.820: "than" begins about 490.93 by energy, 490.64 by the recogniser; inside 200 ms of both.
- cue 17 ends 75.220 -> 75.083: before the cut from shot 9 to shot 10; the voice has stopped by about 74.93.
- cues 110 and 129 end 40 ms before the cue after them (431.260, 490.780)."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_captions_v75 as V75     # noqa: E402

# keys are v7.5 cue numbers: (start, end), None keeps v7.5's
TIMES = {17: (None, 75.083), 110: (None, 431.260), 111: (431.300, None), 129: (None, 490.780), 130: (490.820, None)}


def build():
    cues = [dict(c) for c in V75.build()]
    for n, (s, e) in TIMES.items():
        c = cues[n - 1]
        c["start"], c["end"] = c["start"] if s is None else s, c["end"] if e is None else e
    return cues


def files():
    cues, m = build(), V75.V74.V.M
    return cues, {"earth-stops-v7.6.en.srt": m.srt(cues), "earth-stops-v7.6.en.vtt": m.vtt(cues)}


def main():
    cues, out = files()
    if "--check" in sys.argv[1:]:
        ok = all((HERE / f).read_text(encoding="utf-8") == t for f, t in out.items())
        print("captions match" if ok else "captions DIFFER")
        return 0 if ok else 1
    for f, t in out.items():
        (HERE / f).write_text(t, encoding="utf-8")
    print(len(cues), "cues written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
