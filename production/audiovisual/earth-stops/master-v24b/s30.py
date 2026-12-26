#!/usr/bin/env python3
"""Version 9, lane B, shot 30. The draw of master-v22b/shot30.py (copied; that file is not edited), with the black
ground of master-v23b/s30.py. Changed here only:

v8b  the data credit no longer sits close beside `almost no air`: the same words in three short lines at 48 px (were two
     at 44), and the temperature block stands 40 px higher to give them room. Words, figures, cue frames unchanged.

    s30.py --stills DIR FRAME... | --out | --check            (python -B)
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C                                                  # noqa: E402
sys.path.insert(0, str(HERE.parent / "master-v22b"))
import lib as L          # noqa: E402
import shot30 as S       # noqa: E402
from shot30 import FRAMES, C as CENTRE, R, X0, X1, NOTE_X, centre, moon          # noqa: E402

_G, PARAMS = L._grounds()                        # cached: every later frame reads these same params
PARAMS["grounds"]["G-space"].update(top="#000000", bottom="#000000")
L.MEDIA = C.DIAGRAM


def draw(c, f, boxes):
    moon(c, f, 1.0)
    L.case_tag(c, "Case 3: no spin left")
    L.text(c, 113, 232, [L.one("A REAL EXAMPLE OF A LONG DAY", "SemiBold", 46, L.INK2)], 1.0,
           spacing=6.5, boxes=boxes, name="title")

    # G05: bottom right, clear of the Moon in both its places and of `almost no air`
    for y, words, name in ((908, "rendered from", "note1"), (960, "NASA lunar data,", "note2"), (1012, "not a photograph", "note3")):
        L.text(c, NOTE_X, y, [L.one(words, "Regular", 48, L.NOTE)], 1.0, "r", boxes=boxes, name=name)

    a = L.fade(f, 94, 12)
    cx = centre(f)
    L.stroke(c, [(cx, CENTRE[1] + R + 6), (cx, CENTRE[1] + R + 24)], L.INK2, 3, a)
    L.text(c, cx, 1012, [L.one("almost no air", "Medium", 58)], a, "c", boxes=boxes, name="air")

    # the day: one cell for each Earth day, filling in turn
    a = L.fade(f, 136, 10)
    if a > 0:
        n_days, gap, y = 29.5, 5.0, 494
        cw = (X1 - X0 - gap * 29) / n_days
        lit = L.ease((f - 136) / 80.0) * n_days
        x = X0
        for i in range(30):
            w = cw * (0.5 if i == 29 else 1.0)
            L.stroke(c, [(x, y), (x + w, y)], (44, 62, 84), 34, a)
            k = min(max(lit - i, 0.0), 1.0 if i < 29 else 0.5) * cw
            if k > 0.5:
                L.stroke(c, [(x, y), (x + k, y)], L.CYAN, 34, a)
            x += cw + gap
    L.text(c, X0, 446, [L.one("about ", "Medium", 62), L.one("29.5", "Bold", 156, L.INK, True),
                        L.one(" Earth days", "Medium", 62)], L.fade(f, 163, 10), boxes=boxes, name="day")

    # the temperatures at the Moon's equator
    a = L.fade(f, 241, 12)
    L.text(c, X0, 620, [L.one("at the Moon's equator", "Medium", 58)], a, boxes=boxes, name="equator")
    if a > 0:
        y = 678
        L.stroke(c, [(X0, y), (X0 + (X1 - X0) * L.ease((f - 241) / 22.0), y)], (214, 220, 230), 12, a)
        for x, at in ((X0, 264), (X1, 312)):
            L.stroke(c, [(x, y - 30), (x, y + 30)], L.INK if x == X0 else L.AMBER, 10, L.fade(f, at, 8))
    L.text(c, X0 - 4, 822, [L.one("−178 °C", "Bold", 112, L.INK, True)], L.fade(f, 264, 10),
           boxes=boxes, name="min")
    L.text(c, X1 + 4, 822, [L.one("+117 °C", "Bold", 112, L.AMBER, True)], L.fade(f, 312, 10),
           "r", boxes=boxes, name="max")


if __name__ == "__main__":
    rc = L.run(30, FRAMES, draw, ["input-moon-colour-4k.tif", "input-moon-height-4ppd.tif"], sys.argv[1:])
    if sys.argv[1] == "--out" and not rc:
        C.stamp(C.DIAGRAM / "shot-30.manifest.json", __file__,
                "v8b: data credit in three lines at 48 px, clear of `almost no air`; temperature block 40 px higher")
    sys.exit(rc)
