#!/usr/bin/env python3
"""V11 shots 60 and 62: labels moved out from under the logo watermark.  Maker's state.

  rev_v11_vec.py N --check | --out DIR | --stills DIR --frame F...   (run with the render venv's python, -B)

Only the named prims move; everything else is rev_v10.py's shot."""
import contextlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rev_v10 as V         # noqa: E402

_recipe = V.recipe
TITLE_LINES = ("excess over", "86,400 s,", "milliseconds")     # shot 60: the chart title in three lines, ending left of the mark


def moved62(spec, p):
    """'biggest influence' in two lines that end just left of the Moon, under the mark's lockup and clear of the Earth's arrows."""
    import pictures as P
    if p["k"] == "text" and p.get("key") == "moon":
        s = spec["strings"]["moon"]
        head, tail = s.split(" ", 1)
        return [P.T(spec, "moon", "note", (1575.0, 312.0 + 80.0 * j), p["colour"], p["alpha"], shown=ln, align="right") for j, ln in enumerate((head, tail))]
    if p.get("name") in ("leader-moon", "leader-halo-moon"):
        return [dict(p, pts=[(1588.0, 340.0), p["pts"][1]])]
    return [p]


def moved60(spec, p):
    import pictures as P
    if p["k"] != "text":
        return [p]
    k, (x, y) = p.get("key"), p["xy"]
    if k == "axis_title":
        s = spec["strings"]["axis_title"]
        assert " ".join(TITLE_LINES) == s, s
        return [P.T(spec, k, "note", (x, y + 78.0 * j), p["colour"], p["alpha"], shown=ln) for j, ln in enumerate(TITLE_LINES)]
    if k == "zoom_note":                       # both blocks down, the first from below the lockup
        return [dict(p, xy=(x, y + (124.0 if y < 400 else 50.0)))]
    return [p]


@contextlib.contextmanager
def recipe(n: int):
    with _recipe(n) as spec:          # restores RO.SCENES on leaving
        import rollout as RO
        base = RO.SCENES[n]

        def scene(s, t):
            pr, st = base(s, t)
            if n == 60:
                return [q for p in pr for q in moved60(s, p)], st
            return [q for p in pr for q in moved62(s, p)], st
        RO.SCENES[n] = scene
        yield spec


V.recipe = recipe

if __name__ == "__main__":
    sys.exit(V.main(sys.argv[1:]))
