#!/usr/bin/env python3
"""V24 (maker, lane D), shot 52 after its review (v9d-clips-review-20261226.md, sent back): the schematic of s24d.py with
one change.  The spin arrow, on the small globe and on the copy that travels to `outside Earth`, is a flattened arc round
the globe's axis whose near side moves left to right (west to east, seen from just north of the equator, as the equator
arrow of shot 51); it was a circle in the screen plane.  Words, timing and the rest of the drawing are s24d.py's.
s24d.py is not edited (the clips of shots 64 and 65 were built with it).

    s52_v24d.py --stills DIR 52:F,F ... | --check 52 | 52 --out DIR          (python -B)
"""
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s24d as N              # noqa: E402

L, S = N.L, N.S
FLAT = 0.32                              # vertical over horizontal axis of the ring (the small globe is seen from 16 deg north)
RING = ((76.0, N.EARTH52[1] + 6.0), (68.0, N.OUT52[1] + 17.0))   # (half width, centre height) on the Earth, outside it
Q0, Q1 = 205.0, 18.0                     # screen angles, clockwise from right: left, under (the near side), up to the right


def ring_arc(c, a):
    return [(c[0] + a * math.cos(math.radians(q)), c[1] + FLAT * a * math.sin(math.radians(q)))
            for q in (Q0 + (Q1 - Q0) * k / 159.0 for k in range(160))]


def schematic52(img, i, w, base):
    a = L.fr(i, w[4], 10)                                              # `planet`
    out = L.fr(i, w[6], 10)                                            # `outside`
    move = L.fr(i, w[11], w[14] + 18 - w[11])                          # `take that spin away`
    ask = L.fr(i, w[19], 8)                                            # `claim`
    if a > 0.003:
        L.globe(img, N.EARTH52[0], N.EARTH52[1], 50.0, S.BIG_LAT, S.LON0, base, sun=S.LBIG, alpha=a)
        L.text(img, "schematic", 136, N.SCH_Y, 44, L.NOTE, a, "m")
    if out > 0.003:
        L.stroke(img, L.dashes(L.arc(N.OUT52, 92, 0, 360, 240), 15, 11), 3.5, L.NOTE, 0.85 * out)
        L.text(img, "outside Earth", N.OUT52[0], N.SCH_Y, 48, L.NOTE, out, "m", align="centre")
    if a > 0.003:
        cx = L.lerp(N.EARTH52[0], N.OUT52[0], move)
        half, cy = (L.lerp(RING[0][k], RING[1][k], move) for k in (0, 1))
        L.arrow(img, ring_arc((cx, cy), half), 7.0, L.SKY, a, glow=0.5)
        L.text(img, "spin", cx, 870, 48, L.SKY, a, "m", align="centre")
    if ask > 0.003:
        L.text(img, "?", N.OUT52[0], 759, 72, L.INK, ask, "s", align="centre")


N.schematic52 = schematic52


def main(argv):
    code = N.main(argv)
    if argv[0] not in ("--stills", "--check"):
        p = Path(argv[2]).resolve() / "shot-52.manifest.json"
        man = json.loads(p.read_text(encoding="utf-8"))
        man["code"][str(Path(__file__).resolve().relative_to(L.ROOT))] = L.sha(__file__)
        p.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return code


if __name__ == "__main__":
    if sys.argv[1] not in ("--check",) and sys.argv[1:2] != ["52"] and sys.argv[1] != "--stills":
        sys.exit("shot 52 only")
    sys.exit(main(sys.argv[1:]))
