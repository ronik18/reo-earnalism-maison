#!/usr/bin/env python3
"""master-v23/measure_rd4.py with the coded discs of shots 42 and 43 set to where version 9 draws them (s_pole.py of
this folder: the framing of shots 36 and 57; shot 42 pulls out to it).  Nothing else differs: the same thresholds, and a
coded disc still counts only on frames whose pixels match the planet there (disc_match).  Same arguments.  Run -B."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "master-v23"))
import measure_rd4 as M          # noqa: E402

_code_disc = M.code_disc


def code_disc(shot, i, frames):
    if shot == 42:
        return 1286.0, 548.0, 492.0 * (1.025 - 0.025 * i / (frames - 1))
    if shot == 43:
        return 1286.0, 548.0, 492.0
    return _code_disc(shot, i, frames)


M.code_disc = code_disc

if __name__ == "__main__":
    sys.exit(M.main())
