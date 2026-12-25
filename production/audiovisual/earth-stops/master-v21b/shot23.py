#!/usr/bin/env python3
"""Shot 23 (finding W07): the limb band's exposure is lowered so it no longer reads as white.

The v17 build is run as it stands on the same PL-7 render, with one change in memory: bright pixels away from the Sun are
multiplied down (all three channels alike, at most 14 per cent; below code 80 nothing changes; the Sun is untouched).
The v19 note size is then applied as in rev_v19.  Geometry, words, cues and move are unchanged.

    shot23.py --stills DIR FRAME.. | --out      (python -B)
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
sys.path[:0] = [str(EARTH / "master-v15" / "composite"), str(EARTH / "master-v19" / "composite")]
import rev_v17_2356 as V17      # noqa: E402
import rev_v19 as V19           # noqa: E402

LS = V17.R16.LS
CUT, LO, SPAN, R1, R2 = 0.14, 80.0, 100.0, 90.0, 260.0
_orig = LS.plate_array
_cache = {}


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def graded(spec):
    path = spec["plate"]["path"]
    if path not in _cache:
        a = np.asarray(_orig(spec), dtype=np.float32)
        lum = LS.X.luminance(a.astype(np.uint8))
        ys, xs = np.where(lum[:, 1000:2900] >= LS.SUN_LUM)
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
        away = smooth((np.hypot(xx - (xs.mean() + 1000), yy - ys.mean()) - R1) / (R2 - R1))
        f = 1.0 - CUT * smooth((a.max(-1) - LO) / SPAN) * away
        _cache[path] = Image.fromarray(np.clip(np.rint(a * f[..., None]), 0, 255).astype(np.uint8), "RGB")
    return _cache[path]


LS.plate_array = graded


def rescale(src, out_dir, stills):
    """rev_v19's N12 note size for shot 23, on the graded build."""
    clip = V19.Clip(src)
    ops = V19.OPS[23]
    g = V19.gains(clip, ops)

    def apply(planes, i):
        for o, k in zip(ops, g):
            if o.get("from", 0) <= i <= o.get("to", i):
                V19.grow(planes, o, k)
    V19.encode(23, clip, src, V19.R.sha(src), apply, stills, out_dir,
               {"W07": f"limb band exposure down by at most {round(CUT * 100)} per cent away from the Sun (graded PL-7 rebuild)",
                "N12": "note size as in rev_v19",
                "source_note": "the source file is the graded rebuild made by shot23.py from PL-7; it is not kept",
                "v21b_driver": {"path": str(Path(__file__).resolve().relative_to(V19.ROOT)), "sha256": V19.R.sha(__file__)}})


def main(argv):
    if argv[0] == "--stills":
        d = Path(argv[1])
        d.mkdir(parents=True, exist_ok=True)
        for i in argv[2:]:
            V17.main(["23", "--still", str(d), "--frame", i])
        return 0
    out = EARTH / "media" / "diagram-master-v21b"
    work = out / "work23"
    sys.argv = [str(HERE / "shot23.py")]
    try:
        V17.main(["23", "--out", str(work)])
    except SystemExit as e:
        if e.code:
            raise
    rescale(work / "shot-23.mov", out, None)
    shutil.rmtree(work)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
