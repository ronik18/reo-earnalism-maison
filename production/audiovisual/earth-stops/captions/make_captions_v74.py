#!/usr/bin/env python3
"""Captions v7.4 from v7.3: breaks and timing only, no word added, dropped, changed or reordered.

    python3 -B captions/make_captions_v74.py [--check]

Phrase breaks (retest N9-2): line or cue breaks moved at 1:00, 2:44, 2:49, 3:17, 3:40, 4:13, 5:00-5:16, 7:00, 7:36, 7:51.
Reading speed: end times moved into the following cue's start (never a start earlier than its v7.3 time, never more than
0.2 s from the speech) at 0:48, 3:40, 8:18; cues 120-121 re-divided into three.  v7.3 and earlier are not written."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_captions_v73 as _V73     # noqa: E402,F401  (applies v7.3's edits to v7.2's tables)
import make_captions_v72 as V        # noqa: E402

# keys are v7.3 cue numbers
LINES = {41: ["A spin-down faster than rock can flow", "would leave the sea heaped"],
         43: ["and then it would tend to move", "toward the poles, relative to the land."],
         50: ["Stop the turning, and the Sun would", "still move, because we still circle it:"],
         57: ["the Sun would be up for about", "half the year and down for the other half."],
         64: ["And its day would be", "about twelve times as long as the Moon's."],
         77: ["Rotation also helps organise the", "liquid iron into columns along the axis."],
         107: ["The energy in Earth's spin, about", "2.14 times ten to the twenty-ninth joules,"]}
TIMES = {11: (None, 53.010), 12: (53.050, None), 57: (None, 224.360), 58: (224.400, None),
         128: (None, 501.220), 129: (501.260, None)}
SPANS = {(13, 14): [(None, 60.710, "That speed shrinks with the cosine", "of latitude,"),
                    (60.750, 65.540, "to about 1,184 kilometres an hour", "at forty-five degrees"),
                    (65.630, None, "and nothing at the poles.")],
         (78, 79): [(None, 308.360, "A calculation in scientific lecture notes", "suggests that,"),
                    (308.400, 312.640, "if all motion in Earth's core ceased,", "its magnetic field would fade"),
                    (312.680, None, "through diffusion over about 30,000 years.")],
         (116, 116): [(None, 459.840, "and the spin still held", "by the air, sea and core"),
                      (459.880, None, "would pass some back to the rock.")],
         (120, 121): [(None, 472.960, "If nothing at all were left spinning,"),
                      (473.000, 475.960, "the Sun would rise in the west", "almost everywhere,"),
                      (476.000, None, "a day would last a year,")]}


def base():
    cues = V.build()
    cues[61]["end"] = 249.730
    return cues


def words(cues):
    return " ".join(ln for c in cues for ln in c["lines"]).split()


def build():
    old = base()
    cues = [dict(c) for c in old]
    for n, lines in LINES.items():
        cues[n - 1]["lines"] = lines
    for n, (s, e) in TIMES.items():
        c = cues[n - 1]
        c["start"], c["end"] = c["start"] if s is None else s, c["end"] if e is None else e
    for (a, b), rows in sorted(SPANS.items(), reverse=True):
        part = cues[a - 1:b]
        new = [{"start": part[0]["start"] if s is None else s, "end": part[-1]["end"] if e is None else e, "lines": list(lines)}
               for s, e, *lines in rows]
        if words(new) != words(part):
            raise SystemExit(f"cues {a}-{b}: the words differ")
        cues[a - 1:b] = new
    if words(cues) != words(old):
        raise SystemExit("the words differ from v7.3")
    for i, c in enumerate(cues, 1):
        c["n"] = i
    return cues


def files():
    cues = build()
    return cues, {"earth-stops-v7.4.en.srt": V.M.srt(cues), "earth-stops-v7.4.en.vtt": V.M.vtt(cues)}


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
