#!/usr/bin/env python3
"""Shots 06 and 09, version 7 second pass (lane A): shots_close.py's picture with the glyphs drawn as shaded, lit solids with
no faces (P07) and the 'east' mark 20 px further left on a soft dark ground (L3).  The passenger stays a dot, shaded as a
sphere, in the box and in the bus.  Maker's code.

    close_p2.py N --stills DIR F ...      (python -B, EAV_SCRATCH set; run mv2 fit into $EAV_SCRATCH/p2a first)
    close_p2.py N                          full clip
"""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lib as L                      # noqa: E402
import glyphs                        # noqa: E402
import mv2_synth as G2               # noqa: E402
import shots_close as C              # noqa: E402

G2.CACHE = G2.SCRATCH / "p2a"
glyphs.patch(L)


def east(im, alpha):
    L.scrim(im, (1550, 190, 1822, 256), 0.6 * alpha, 36)
    L.arrow(im, (1570, 222), (1680, 222), L.SKY, 8, 28, alpha)
    L.text(im, (1698, 240), "east", 52, "Medium", alpha=alpha)


C.east = east
_dot = L._dot


def dot(d, c, r, fill, *a, **k):
    """The bus passenger (r 17) is the contract's passenger dot, shaded as a sphere; every other dot is left as it was."""
    if r != 17:
        return _dot(d, c, r, fill, *a, **k)
    x, y = c
    S = L.S
    al = fill[3] if len(fill) > 3 else 255
    n = 14
    for i in range(n):
        u = i / (n - 1.0)
        rr = r * (1.0 - 0.86 * u)
        ox, oy = x - 0.42 * r * u, y - 0.48 * r * u
        col = np.array(fill[:3], float) * (0.42 + 0.58 * min(1.0, u * 1.7))          # dark rim to the dot's own colour
        col += (255.0 - col) * max(0.0, u - 0.55) * 1.6                               # to a small highlight
        d.ellipse([(ox - rr) * S, (oy - rr) * S, (ox + rr) * S, (oy + rr) * S], fill=tuple(int(v) for v in col.clip(0, 255)) + (al,))


L._dot = dot


def main(argv):
    n = int(argv[0])
    if argv[1:2] == ["--stills"]:
        return C.main(argv)
    L.encode(n, C.FRAMES[n], (C.SHOTS[n](f) for f in range(C.FRAMES[n])),
             [HERE / "close_p2.py", HERE / "shots_close.py", HERE / "lib.py", HERE / "glyphs.py", HERE / "mv2_synth.py"],
             {"source": "MV-2 view fitted over MV-2 frames 1-226 (NASA-derived day map and NASA cloud_combined_2048), cloud phase "
                        + {6: "104-361", 9: "120-304"}[n]})


if __name__ == "__main__":
    main(sys.argv[1:])
