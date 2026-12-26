#!/usr/bin/env python3
"""Captions v7.3 from v7.1 by way of v7.2's edits: timing and breaks only, no word changed (retest v9-retest-20261222.md).

    python3 -B captions/make_captions_v73.py [--check]

N9-1: the v7.2 merge of cues 85 and 86 is undone (136 cues).  Cue 63 starts 0.08 s earlier (it was 0.24 s after its onset
by recogniser, 0.16 s by voice energy); cue 62 ends 0.08 s earlier to keep the 40 ms gap.  v7.1, v7.2 and their scripts are not written."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_captions_v72 as V      # noqa: E402

del V.NEW[(85, 86)]
V.LATER[63] = 249.770              # a new start time, here earlier than v7.1's 249.850


def main():
    cues = V.build()
    cues[61]["end"] = 249.730          # cue 62: 40 ms before cue 63
    files = {"earth-stops-v7.3.en.srt": V.M.srt(cues), "earth-stops-v7.3.en.vtt": V.M.vtt(cues)}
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
