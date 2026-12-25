#!/usr/bin/env python3
"""V22 second pass, shot 58 (P23, L9): the card shortened to three words over a dim Earth, held where shot 59's globe opens, so the card is
not a flat black screen and the cut into shot 59 reads as that Earth coming up.  L9: `None of this is a forecast` (6 words in
1.8 s) reads `Not a forecast`, from the word `None` (frame 5); the Earth fills the first frames (LR-060).

    s58.py --stills DIR FRAME... | --out DIR | --check       (python -B)
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lib as L          # noqa: E402
import look as LK        # noqa: E402
import run2              # noqa: E402

FRAMES = 44


@lru_cache(maxsize=1)
def earth():
    return LK.globe(490.0, math.radians(30), math.radians(12), sun=(-0.42, 0.22, 0.88), night=0.05)


def draw(c, f, boxes):
    big = c / 255.0
    LK.put(big, earth(), 966.0, 540.0, alpha=0.36)
    c[...] = big * 255.0
    y = -18.0 * f / (FRAMES - 1)
    L.case_tag(c, "Today")
    L.text(c, 960, 590 + y, [L.one("Not a forecast", "Bold", 150, L.INK, True)], L.fade(f, 5, 4), "c", boxes=boxes,
           name="card")


if __name__ == "__main__":
    sys.exit(run2.main(58, FRAMES, draw, sys.argv[1:], maps=LK.inputs(), extra_code=(HERE / "look.py",)))
