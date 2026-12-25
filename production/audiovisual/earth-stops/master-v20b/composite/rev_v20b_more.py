#!/usr/bin/env python3
"""V20 (maker b), second set of diagram shots, on rev_v20b.py's recipe.  Maker's state.

  33 51 52 58 63  note size and colour only (rev_v20b's one note size)
  35              the lit, turning sphere of rev_v20b with the belts plain: straight edges at sin(latitude) = +-1/9, 1/3, 5/9,
                  7/9, no streaks or cloud texture (the contract asks for a plain disc of unlabelled latitude bands)

    rev_v20b_more.py SHOT --out DIR | --stills DIR FRAME... | --check        (python -B)
"""
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rev_v20b as M            # noqa: E402

SHOTS = (33, 35, 51, 52, 58, 63)
M.SHOTS = tuple(sorted(set(M.SHOTS) | set(SHOTS)))


def plain_belts():
    import rev_v18_style_bodies as B

    @lru_cache(maxsize=1)
    def belt_texture():
        W, H = 2048, 1024
        s = 1.0 - (np.arange(H, dtype=np.float32) + 0.5) / H * 2
        S = np.repeat(s[:, None], W, axis=1)
        tone = np.zeros_like(S)
        for k, e in enumerate(B.EDGES):
            step = B._smooth(e - 0.022, e + 0.022, S)
            tone = tone + (step if k % 2 == 0 else -step)
        zero = np.zeros_like(S)
        return np.clip(1.0 - tone, 0, 1).astype(np.float32), zero, zero
    B.belt_texture = belt_texture
    disc = B.belts_disc

    def muted(*a, **kw):                    # lower saturation: reads as air on a planet (review 9609f033, shot 35)
        im = disc(*a, **kw).copy()
        lum = (im[..., :3] * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
        im[..., :3] = lum + (im[..., :3] - lum) * 0.62
        return im
    B.belts_disc = muted


def main(argv) -> int:
    n = int(argv[0])
    if n not in SHOTS:
        sys.exit(f"rev_v20b_more: no change for shot {n}")
    if n == 35:
        import pictures as P
        P.CAP["credit"] = M.NOTE_PX * 0.727
        import rev_v10                    # noqa: F401  (sets the render paths before the bodies module loads)
        plain_belts()
    rc = M.main(argv)
    if not rc and argv[1] == "--out":
        p = Path(argv[2]).resolve() / f"shot-{n:02d}.manifest.json"
        man = json.loads(p.read_text(encoding="utf-8"))
        import rev_v10 as V
        man["code"][str(Path(__file__).resolve().relative_to(M.ROOT))] = V.sha(__file__)
        p.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
