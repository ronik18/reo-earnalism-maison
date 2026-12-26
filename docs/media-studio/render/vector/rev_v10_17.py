#!/usr/bin/env python3
"""V10 retest condition C1, shot 17: `today's continents` stands at the globe's lower left, away from the date.  Maker's state.

  rev_v10_17.py --check | --out DIR | --stills DIR --frame F...   (run with the render venv's python, -B)

Two lines, because one line does not fit between the globe and the frame edge, the caption zone or the corner tag.  Only the
label differs from rev_v10.py shot 17 (which is left as it was)."""
import contextlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pictures as P        # noqa: E402
import rev_v10 as V         # noqa: E402

LINES = (("today17", "today's", (128.0, 834.0)), ("cont17", "continents", (128.0, 912.0)))
_recipe = V.recipe


@contextlib.contextmanager
def recipe(n: int):
    with _recipe(n) as spec:          # restores RO.SCENES on leaving
        import rollout as RO
        base = RO.SCENES[17]
        for key, text, _ in LINES:
            spec["strings"][key] = text

        def scene(s, t):
            pr, st = base(s, t)
            pr = [p for p in pr if p.get("key") != "continents"]
            return pr + [P.T(s, key, "note", xy, RO.INK2, 1.0) for key, _, xy in LINES], st
        RO.SCENES[17] = scene
        yield spec


V.recipe = recipe

if __name__ == "__main__":
    sys.exit(V.main(["17", *sys.argv[1:]]))
