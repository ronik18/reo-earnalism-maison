#!/usr/bin/env python3
"""check_captions.py --version 7 for a re-broken caption set, with the expected cue count taken from that set's own build.

    python3 -B captions/check_captions_v75.py

check_captions.py expects len(make_captions.build(timing)) cues (135), the count of the generator's own layout.  Frozen
contract v6 (R-F1: within 200 ms, text equals the narration, human-reviewed) fixes no cue count.  Every other check is that
of check_captions.py, unchanged and imported; in addition the SRT and VTT must be byte-equal to make_captions_v75.py's output.
The R-F1 clause 'human-reviewed' is NOT checked and stays open."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "assembly"))
import check_captions as C        # noqa: E402
import make_captions_v75 as V     # noqa: E402


def main():
    cues, out = V.files()
    exact = C.count_problems
    C.count_problems = lambda found, _expected: exact(found, len(cues))
    stale = [f for f, t in out.items() if (HERE / f).read_text(encoding="utf-8") != t]
    for f in stale:
        print("PROBLEM:", f, "differs from its build")
    rc = C.main(["--version", "7", "--srt", str(HERE / "earth-stops-v7.5.en.srt"), "--vtt", str(HERE / "earth-stops-v7.5.en.vtt")])
    return 1 if stale or rc else 0


if __name__ == "__main__":
    sys.exit(main())
