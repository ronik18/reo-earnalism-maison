#!/usr/bin/env python3
"""Shot 01, version 7 second pass (lane A, L4): the right credit 'rendered from satellite data, not a live view or a
photograph' waits until 0:08 (frame 192, 8-frame fade) so the hook carries fewer words.  It stands on plain black sky right
of the globe; only that box changes.  Built in one encode from the same master v18 source, by shot01.py's own steps (so no
second generation), with the fade laid on the planes before encoding.  Maker's code.

    shot01_p2.py --stills DIR F ...      (python -B)
    shot01_p2.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(HERE))
import shot01 as S1                                  # noqa: E402  (the first pass's build of this shot)

R19 = S1.R19
OUT = E / "media/composite-master-v22a"
BOX = (1460, 290, 1840, 540)            # text ink spans x 1464-1824, y 298-530; the limb of the globe ends at x 1457 here
IN, FADE = 192, 8


def alpha(i):
    u = min(max((i - IN) / FADE, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def fade(planes, i):
    k = alpha(i)
    if k >= 1:
        return
    x0, y0, x1, y1 = BOX
    for c, p in enumerate(planes):
        sx, sy = (1, 1) if c == 0 else R19.R.steps(planes)
        black = 64 if c == 0 else 512
        reg = p[y0 // sy:y1 // sy, x0 // sx:x1 // sx]
        reg[...] = np.rint(black + (reg.astype(np.float32) - black) * k).astype(reg.dtype)


def run(stills=None):
    src, sha, clip, apply, o, g = S1.applier(True)

    def faded(planes, i):
        apply(planes, i)
        S1.check_credit(planes, i)
        fade(planes, i)
    R19.encode(1, clip, src, sha, faded, stills, OUT,
               {"findings": "N12/layout; V7 lane A: right credit inside title-safe; second pass L4: it fades in at frame 192",
                "notes": [{**op, "gain": round(k, 3)} for op, k in zip(o, g)]})
    if stills:
        return
    m = OUT / "shot-01.manifest.json"
    man = json.loads(m.read_text(encoding="utf-8"))
    man["wrapper"] = {"path": str(Path(__file__).resolve().relative_to(R19.ROOT)), "sha256": R19.R.sha(__file__),
                      "also": {"shot01.py": R19.R.sha(HERE / "shot01.py")}}
    man["state"] = "maker's build; not accepted"
    m.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(OUT / "shot-01.mov", man["clip_sha256"], man["frames"], man["bytes"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--stills"]:
        run((Path(a[1]).resolve(), [int(f) for f in a[2:]]))
    else:
        run()
