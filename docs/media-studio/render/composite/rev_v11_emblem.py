#!/usr/bin/env python3
"""V11: the two labels still under the small-emblem watermark (owner, 23 December 2026). Maker's state: nothing here is accepted.

  rev_v11_emblem.py N --check | --still DIR --frame F ... [--base] | --out DIR      (N = 43 or 64; run with python -B)

Positions only. rev_v11.py's builders are used; the spec starts from the same original each time (43: the V10 revision with the V11
sea-ice plate, as the V11 clip was built; 64: the accepted spec) and is written to shots-v11/emblem/, never over an earlier spec.
--base renders without the move."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rev_v11 as R11       # noqa: E402

R11.OUTSPECS = HERE / "shots-v11" / "emblem"
LEFT_43, DOWN_64 = 86, 100          # px at 1920 x 1080
_orig_moves = R11.moves


def moves(n: int, s: dict) -> list:
    if n == 43:
        R11.el(s, "far")["xy"][0] -= LEFT_43
        R11.el(s, "farl")["from"][0] -= LEFT_43
        return [f"'far side' and the start of its leader {LEFT_43} px left, clear of the watermark's emblem"]
    if n == 64:
        brake, match = R11.el(s, "brake"), R11.el(s, "match")
        brake["lines"], match["lines"] = ["braking ends when"], ["a day matches a", "lengthened month"]
        for e in (brake, match):
            e["xy"], e["align"] = [96, e["xy"][1] + DOWN_64], "left"
        return ["'braking ends when a day matches a lengthened month' to the upper left column under the case tag, "
                f"{DOWN_64} px lower, clear of the watermark's emblem; re-wrapped so 'when' arrives with 'braking ends' (words unchanged); "
                "credit, 'not at a standstill' and the last frames are as they were, so shot 65's dissolve still matches"]
    raise SystemExit("rev_v11_emblem: shots 43 and 64 only")


if __name__ == "__main__":
    R11.moves = moves
    sys.exit(R11.main())
