#!/usr/bin/env python3
"""V11 shot 28 (review finding V10-M5): the Moon marker is named.  Maker's state.

  rev_v11_28.py --check | --out DIR | --stills DIR --frame F...   (run with the render venv's python, -B)

Only the label `the Moon`, which rides beside the marker, differs from rev_v10.py shot 28."""
import contextlib
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pictures as P        # noqa: E402
import rev_v10 as V         # noqa: E402

_recipe = V.recipe


@contextlib.contextmanager
def recipe(n: int):
    with _recipe(n) as spec:          # restores RO.SCENES on leaving
        import rollout as RO
        base = RO.SCENES[28]
        spec["strings"]["moonname"] = "the Moon"

        def scene(s, t):
            pr, st = base(s, t)
            moon = next(p for p in pr if p.get("name") == "moon")
            x, y = moon["c"]
            dx, dy = x - 960.0, y - 540.0          # from the ring's centre (rollout2.E28)
            d = math.hypot(dx, dy) or 1.0
            # always outside the ring, along the radius, far enough that the words never sit on the marker
            cx, cy = x + 182.0 * dx / d, min(y + 66.0 * dy / d + 11.0, 918.0)         # title-safe at the foot
            xy = (cx, cy)
            # it comes in once the marker has left the top, so the words are never beside the corner tag or over the Sun
            alpha = moon["alpha"] * max(0.0, min(1.0, (t - 1.62) / 0.3))
            # and it steps out while its words would pass under the watermark's lockup (owner BG), fading over 5 frames each side
            gap = max(1104.0 - (cx + 125.0), (cy - 40.0) - 290.0)         # positive: clear of the lockup, in pixels
            alpha *= max(0.0, min(1.0, gap / 40.0))
            return pr + [P.T(s, "moonname", "note", xy, RO.INK, alpha, align="centre")], st
        RO.SCENES[28] = scene
        yield spec


V.recipe = recipe

if __name__ == "__main__":
    sys.exit(V.main(["28", *sys.argv[1:]]))
