#!/usr/bin/env python3
"""V11 diagram shots: labels moved out from under the 40 % logo watermark.  Maker's state: nothing here is accepted.

  rev_v11_wm.py N --check | --out DIR | --stills DIR --frame F...   (run with python -B; numpy and Pillow with raqm)

Positions and line breaks only: no word, figure, cue or length changes. Only the named prims move; everything else is rev_v10.py's
shot. rev_v10.py and the specs are not edited."""
import contextlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pictures as P        # noqa: E402
import rev_v10 as V         # noqa: E402

_recipe = V.recipe
SHOTS = (9, 10, 11, 30, 38, 44, 51, 55)


def dy(p, d):
    q = dict(p)
    if "xy" in q:
        q["xy"] = (q["xy"][0], q["xy"][1] + d)
    if "pts" in q:
        q["pts"] = [(x, y + d) for x, y in q["pts"]]
    return q


def two_lines(p, lines, xy, lead):
    assert " ".join(lines) == p["shown"], (p["shown"], lines)
    return [dict(p, shown=ln, xy=(float(xy[0]), float(xy[1] + lead * j))) for j, ln in enumerate(lines)]


def moved(n: int, p: dict) -> list:
    k, name, text = p.get("key"), p.get("name"), p["k"] == "text"
    if n == 9 and (name == "east-arrow" or k == "east"):           # 'east' and its arrow, under the lockup
        return [dy(p, 140.0)]
    if n == 10 and (k == "card" or name == "forecast-rule"):
        return [dy(p, 46.0)]
    if n == 11 and text and k == "title":                          # right of the globe, in two lines
        return two_lines(p, ("NOTHING WOULD BE FLUNG", "INTO SPACE"), (790, 420), 56)
    if n == 30 and text and k == "title":
        return two_lines(p, ("A REAL EXAMPLE OF", "A LONG DAY"), (110, 232), 54)
    if n == 38 and k == "columns":
        return [dy(p, 46.0)]
    if n == 38 and name in ("leader-columns", "leader-halo-columns"):
        (x, y), end = p["pts"][0], p["pts"][-1]
        return [dict(p, pts=[(x, y + 46.0), end])]
    if n == 44 and text and k in ("high", "every"):
        return [dy(p, 134.0)]
    if n == 51 and text and k != "case_tag":                       # the whole column, one move
        return [dy(p, 90.0)]
    if n == 55 and text and k == "poles" and p["xy"][1] < 400:     # the upper 'poles' mirrored to the left of the pole
        return [dict(p, xy=(1920.0 - p["xy"][0], p["xy"][1] + 14.0), align="right")]
    return [p]


@contextlib.contextmanager
def recipe(n: int):
    assert n in SHOTS, n
    with _recipe(n) as spec:          # restores RO.SCENES and RO.PICTURES on leaving
        base = P.scene
        import rollout as RO
        if n == 11:                   # shot 11's scene is pictures.scene_11, not a RO scene
            keep11 = P.scene_11

            def scene11(s, t):
                pr, st = keep11(s, t)
                return [q for p in pr for q in moved(n, p)], st
            P.scene_11 = scene11
        else:
            keep = RO.SCENES[n]

            def scene(s, t):
                pr, st = keep(s, t)
                return [q for p in pr for q in moved(n, p)], st
            RO.SCENES[n] = scene
        try:
            yield spec
        finally:
            if n == 11:
                P.scene_11 = keep11
            assert base is P.scene


V.recipe = recipe

if __name__ == "__main__":
    sys.exit(V.main(sys.argv[1:]))
