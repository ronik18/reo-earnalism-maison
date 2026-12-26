#!/usr/bin/env python3
"""Shot 01, version 7 (lane A): only the right credit moves, 24 px left, so that it ends inside title-safe and stays matched
with shot 02 at the cut.  The accepted clip is rebuilt by its own driver (master-v19/composite/rev_v19.py, imported read only)
from the same master v18 source, with one number changed: the sideways shift of the credit.

    shot01.py --prove SCRATCH     rebuild with the old number (must give the accepted file, byte for byte) and compare the
                                  frames before encoding: nothing may differ outside the credit's own rectangle
    shot01.py                     build into media/composite-master-v22a/   (python -B)
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(HERE))
import safe                                      # noqa: E402
sys.path.insert(0, str(E / "master-v19/composite"))
import rev_v19 as R19                            # noqa: E402  (read only)

ACCEPTED = "529e73c8b91edfdccd7b1adc80b0b3c89bd9b04df835c523f8a7924a80b57363"
DX = 5                                           # rev_v19 has 30; the placed block moves from x 1478 to x 1454
CREDIT = (1454, 290, 1858, 536)                  # everything the old or the new placing can touch
LOOK = (1459, 290, 1900, 540)                    # where the lettering is measured on the finished frames


def ops(moved):
    old = R19.OPS[1]
    return [{**old[0], "d": (DX, 0)}] if moved else old


def applier(moved):
    src, sha = R19.current(1)
    clip = R19.Clip(src)
    o = ops(moved)
    g = R19.gains(clip, o)

    def apply(planes, i):
        for op, k in zip(o, g):
            R19.grow(planes, op, k)
    return src, sha, clip, apply, o, g


def check_credit(planes, i):
    """The finished frame's credit, by its bright pixels, must lie inside title-safe."""
    x0, y0, x1, y1 = LOOK
    ys, xs = np.where(planes[0][y0:y1, x0:x1] > 480)
    if len(xs):
        safe.check((x0 + int(xs.min()), y0 + int(ys.min()), x0 + int(xs.max()) + 1, y0 + int(ys.max()) + 1),
                   f"shot 01 credit, frame {i}")
        return (x0 + int(xs.min()), x0 + int(xs.max()))
    return None


def build(moved, out):
    src, sha, clip, apply, o, g = applier(moved)

    def checked(planes, i):
        apply(planes, i)
        if moved:
            check_credit(planes, i)
    R19.encode(1, clip, src, sha, checked, None, out,
               {"findings": "N12/layout" + ("; V7 lane A: right credit inside title-safe" if moved else ""),
                "notes": [{**op, "gain": round(k, 3)} for op, k in zip(o, g)]})
    if moved:
        m = out / "shot-01.manifest.json"
        man = json.loads(m.read_text())
        man["wrapper"] = {"path": str(Path(__file__).resolve().relative_to(R19.ROOT)), "sha256": R19.R.sha(__file__),
                          "only_change": f"credit shift d.x 30 -> {DX}"}
        m.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return out / "shot-01.mov"


def prove(scratch):
    again = build(False, scratch)
    print("rebuild with the old number:", "the accepted file, byte for byte" if R19.R.sha(again) == ACCEPTED else "DIFFERS")
    _, _, a_clip, a_apply, *_ = applier(False)
    _, _, b_clip, b_apply, *_ = applier(True)
    x0, y0, x1, y1 = CREDIT
    outside, inside, frames = 0, 0, 0
    for i, (pa, pb) in enumerate(zip(a_clip.frames(), b_clip.frames())):
        a_apply(pa, i)
        b_apply(pb, i)
        for c, (p, q) in enumerate(zip(pa, pb)):
            sx, sy = (1, 1) if c == 0 else R19.R.steps(pa)
            d = p.astype(np.int32) != q.astype(np.int32)
            box = d[y0 // sy:y1 // sy, x0 // sx:x1 // sx]
            inside += int(box.sum())
            outside += int(d.sum()) - int(box.sum())
        frames += 1
    print(f"before encoding, {frames} frames: samples differing outside {CREDIT}: {outside}; inside: {inside}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--prove"]:
        prove(Path(a[1]).resolve())
    else:
        out = E / "media/composite-master-v22a"
        print(build(True, out))
