#!/usr/bin/env python3
"""Captions v7.2 from v7.1: retiming and re-breaking only; no word is added, dropped or changed (review 9b73a0cfa843).

    python3 -B captions/make_captions_v72.py [--check]

V8-02: cues 47, 67 and 100 of v7.1 started about 0.3 s before the voice (narration energy onset); each now starts 0.18 s
after timing v7's word start.  V8-06 and S-03: cues re-broken at phrase ends.  One pair (v7.1 cues 85 and 86) is merged so
that the one added cue keeps the count at 135.  v7.1 is read and not written."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "assembly"))
import make_captions as M      # noqa: E402
import check_captions as C     # noqa: E402

LATER = {47: 183.990, 67: 261.690}                  # v7.1 cue number: new start
# v7.1 cue number(s) replaced: [(start, end, line, ...)], on the same words in the same order
NEW = {
    (11, 12): [(48.441, 52.870, "Over the stopped ground they start out", "moving east at the ground's old speed:"),
               (52.910, 57.830, "up to 1,674 kilometres", "an hour at the equator.")],
    (27, 28): [(108.830, 112.430, "the air, the sea and the core", "would still carry theirs,"),
               (112.470, 114.940, "and would hand some of it", "back to the ground.")],
    (85, 86): [(None, None, "Then the sea and the Moon. The Moon", "would still raise two bulges of water,")],
    (94, 95): [(373.390, 375.910, "Today the Moon also brakes our spin"),
               (375.950, 379.740, "and drifts away", "by about 3.8 centimetres a year.")],
    (96, 97): [(379.870, 382.710, "On a stopped Earth", "that would run backwards:"),
               (382.750, 385.910, "the Moon would circle faster", "than the ground turns,"),
               (385.950, 388.750, "so the tides it raises", "would trail behind it,")],
    (100, 101): [(394.290, 400.110, "Today a satellite 35,786 kilometres", "above the equator"),
                 (400.150, 402.220, "hovers over one spot.")],
    (117, 118): [(465.318, 467.450, "it would round out along with the sea,"),
                 (467.490, 470.800, "and a faster collapse would send", "water toward the poles.")],
    (119, 120): [(470.840, 474.520, "If nothing at all were left spinning,", "the Sun would rise in the west"),
                 (474.560, 477.600, "almost everywhere,", "a day would last a year,")],
}


def build():
    old = C.parse((HERE / "earth-stops-v7.1.en.srt").read_text(encoding="utf-8"))
    out, k = [], 0
    while k < len(old):
        n = k + 1
        key = next((x for x in NEW if x[0] == n), None)
        if key is None:
            c = dict(old[k])
            c["start"] = LATER.get(n, c["start"])
            out.append(c)
            k += 1
            continue
        part = old[k:k + len(key)]
        rows = [{"start": part[0]["start"] if s is None else s, "end": part[-1]["end"] if e is None else e, "lines": list(lines)}
                for s, e, *lines in NEW[key]]
        a = " ".join(ln for c in part for ln in c["lines"]).split()
        b = " ".join(ln for c in rows for ln in c["lines"]).split()
        if a != b:
            raise SystemExit(f"cues {key}: the words differ")
        out += rows
        k += len(key)
    for i, c in enumerate(out, 1):
        c["n"] = i
    return out


def main():
    cues = build()
    files = {"earth-stops-v7.2.en.srt": M.srt(cues), "earth-stops-v7.2.en.vtt": M.vtt(cues)}
    if "--check" in sys.argv[1:]:
        ok = all((HERE / f).read_text(encoding="utf-8") == t for f, t in files.items())
        print("captions match" if ok else "captions DIFFER")
        return 0 if ok else 1
    for f, t in files.items():
        (HERE / f).write_text(t, encoding="utf-8")
    print(len(cues), "cues written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
