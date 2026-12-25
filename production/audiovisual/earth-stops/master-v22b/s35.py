#!/usr/bin/env python3
"""V22 second pass, shot 35: the same nine bands and words on the film's own Earth (es08 of contract v17).

The globe is the lane globe (day map and cleared cloud layer), the clouds turning with the ground with no drift of their
own; `schematic, band positions are not real` stands on every frame the bands do.  Fallback if a reviewer reads the bands
as a wind map (LR-053): `--plain` keeps the featureless globe of shot35.py with the same new timing.
M9: the amber lines come on `rotation` (frame 143; was 155)
and the second, shortened to `pattern changes`, on `changes` (172), so no word leads the voice.  P10: the first 8 frames come up from dim.

    s35.py [--plain] --stills DIR FRAME... | --out DIR | --check       (python -B)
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
import shot35 as S       # noqa: E402

PLAIN = "--plain" in sys.argv
SUN = (-0.52, 0.32, 0.79)
AMBER_AT, AMBER2_AT = 126, 162                # from `change` and from `pattern` (proof review b)


@lru_cache(maxsize=1)
def disc():
    box, cov, nx, ny, nz = L.disc(S.C[0], S.C[1], S.R)
    lat, lon = L.geo(nx, ny, nz, 0.0, S.LAT0)
    s = LK.unit(SUN)
    ndl = nx * s[0] + ny * s[1] + nz * s[2]
    light = 0.30 + 0.70 * np.clip(ndl * 0.9 + 0.1, 0, 1)
    return box, cov, lat, lon, light.astype(np.float32)


def globe(c, f):
    if PLAIN:
        S.globe(c, f)
        return
    turn = math.radians(-8 - 30.0 * f / (S.FRAMES - 1))                    # the surface moves eastward
    img = LK.globe(S.R, math.radians(28) + turn, S.LAT0, sun=SUN, night=0.06)
    big = c / 255.0
    LK.put(big, img, S.C[0], S.C[1])
    c[...] = big * 255.0
    box, cov, lat, lon, light = disc()
    tint, edge, dash = S.marks(lat, lon + turn)                            # the bands are carried by the globe only
    show = 1.0 - 0.45 * L.ease((f - 126) / 20.0)
    out = c[box].copy()
    for alpha in (tint * 0.16, edge * 0.62, dash * 0.90):
        a = (alpha * cov * light * show)[..., None]
        out = out * (1 - a) + S.MARK * a
    c[box] = out


def draw(c, f, boxes):
    globe(c, f)
    k = 0.28 + 0.72 * L.ease(f / 8.0)                                      # P10: up from dim, never empty
    L.case_tag(c, "Today")
    L.text(c, 113, 232, [L.one("TODAY'S WIND BELTS", "SemiBold", 46, L.INK2)], 1.0, spacing=6.5, boxes=boxes, name="heading")
    if PLAIN:
        L.text(c, 1030, 500, [L.one("schematic", "Regular", 48, L.NOTE)], L.fade(f, 33, 12), boxes=boxes, name="schematic")
    else:
        L.text(c, 1030, 500, [L.one("schematic,", "Regular", 52, L.NOTE)], 1.0, boxes=boxes, name="schematic")
        L.text(c, 1030, 568, [L.one("band positions are not real", "Regular", 52, L.NOTE)], 1.0, boxes=boxes, name="not-real")

    a = L.fade(f, 94, 6)
    if a > 0:
        pole = S.C[1] - S.R * math.cos(S.LAT0)
        L.stroke(c, [(S.C[0], pole), (S.C[0], pole - 62)], L.INK2, 4, a)
        cy, rx, ry = pole - 40, 150.0, 32.0
        sweep = L.ease((f - 94) / 26.0)
        th = [math.radians(178 - 156 * sweep * i / 40) for i in range(41)]
        pts = [(S.C[0] + rx * math.cos(t), cy + ry * math.sin(t)) for t in th]
        if sweep > 0:
            L.stroke(c, pts, L.CYAN, 9, a, head=30 * float(L.ss(0.35, 0.75, sweep)))
        b = L.fade(f, 100, 10)
        L.stroke(c, [(S.C[0] + rx + 24, cy + 6), (1000, 338)], L.INK2, 3, b)
        L.text(c, 1030, 360, [L.one("the planet's turning", "Medium", 68)], b, boxes=boxes, name="turning")

    a = L.fade(f, AMBER_AT, 10)
    L.text(c, 1030, 718, [L.one("change the rotation,", "Medium", 64, L.AMBER)], a, boxes=boxes, name="line1")
    L.text(c, 1030, 808, [L.one("pattern changes", "Medium", 64, L.AMBER)], L.fade(f, AMBER2_AT, 8), boxes=boxes,
           name="line2")
    if k < 1.0:
        c *= k


if __name__ == "__main__":
    sys.exit(run2.main(35, S.FRAMES, draw, [a for a in sys.argv[1:] if a != "--plain"], maps={} if PLAIN else LK.inputs(),
                       extra_code=(HERE / "shot35.py", HERE / "look.py")))
