#!/usr/bin/env python3
"""Captions v7.5 from v7.4: line breaks only.  No word, cue boundary or time changes.

    python3 -B captions/make_captions_v75.py [--check]

Phrase breaks (FV-1 review of master V9, Part 4).  Not curable in two lines of at most 42 characters without moving words
between cues (which would move text in time), and left as in v7.4: cues 9, 18, 51, 58, 63, 78, 109.  v7.4 is not written."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_captions_v74 as V74     # noqa: E402

# keys are v7.4 cue numbers
LINES = {12: ["up to 1,674 kilometres an hour", "at the equator."],
         13: ["That speed shrinks", "with the cosine of latitude,"],
         35: ["That bulge is due to", "the centrifugal force of Earth's rotation."],
         52: ["a little less than one degree", "eastward a day against the fixed stars."],
         56: ["and you get the 24-hour day", "almost to the second."],
         60: ["Nothing we could open tells us", "how hot and how cold that world would get."],
         75: ["You may have heard that", "without spin the magnetic field vanishes."],
         76: ["Liquid iron flowing in Earth's outer core", "drives electric currents,"],
         77: ["and those currents", "make most of our magnetic field."],
         91: ["so high tide arrives", "about every 12 hours and 25 minutes."],
         93: ["and a coast would meet one", "only as the Moon moves round the sky:"],
         103: ["Today a satellite", "35,786 kilometres above the equator"],
         113: ["something outside Earth", "would have to take that spin away."],
         131: ["but in several years since then it", "has averaged slightly shorter than that."],
         132: ["And although Earth's spin is slowing", "on average,"],
         135: ["and the Moon is", "the biggest influence on those tides."]}


def build():
    old = V74.build()
    cues = [dict(c) for c in old]
    for n, lines in LINES.items():
        if " ".join(lines) != " ".join(old[n - 1]["lines"]):
            raise SystemExit(f"cue {n}: the words differ from v7.4")
        if len(lines) > 2 or max(map(len, lines)) > 42:
            raise SystemExit(f"cue {n}: layout")
        cues[n - 1]["lines"] = lines
    return cues


def files():
    cues = build()
    return cues, {"earth-stops-v7.5.en.srt": V74.V.M.srt(cues), "earth-stops-v7.5.en.vtt": V74.V.M.vtt(cues)}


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
