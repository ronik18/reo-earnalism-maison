#!/usr/bin/env python3
"""Version 9, lane A (master folder v24): shot 01.  The build of the clip in use (master-v22a/shot01.py and shot01_p2.py, read
only, from the same master v18 source in one encode) with one change.  Maker's code.

01 (first view)  the title was fading in from dim over frames 0 to 5.  Its box now holds the clip's own full-strength title
                 (frame 6) from frame 0.  The box is plain black sky round the lettering, so nothing else moves.

    shot01.py --stills DIR F ...      (python -B)
    shot01.py                          into media/composite-master-v24a/
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(E / "master-v22a"))
import shot01_p2 as P2                  # noqa: E402  (read only)

S1, R19 = P2.S1, P2.R19
OUT = E / "media/composite-master-v24a"
TITLE = (96, 180, 592, 400)             # title ink only; its edge rows and columns are black in every frame used
REF, UNTIL = 6, 6                       # frames 0 to 5 take frame 6's title box


def boxes(planes):
    x0, y0, x1, y1 = TITLE
    for c, p in enumerate(planes):
        sx, sy = (1, 1) if c == 0 else R19.R.steps(planes)
        yield p[y0 // sy:y1 // sy, x0 // sx:x1 // sx]


def run(stills=None):
    src, sha, clip, apply, o, g = S1.applier(True)
    for planes in clip.frames([REF]):
        ref = [b.copy() for b in boxes(planes)]
    x0, y0, x1, y1 = TITLE
    y = ref[0]
    edge = max(int(a.max()) for a in (y[0], y[-1], y[:, 0], y[:, -1]))
    if edge > 70 or y.max() < 800:
        raise SystemExit(f"REFUSED: the title box is not title-on-black (edge {edge}, peak {int(y.max())})")

    def titled(planes, i):
        apply(planes, i)
        S1.check_credit(planes, i)
        P2.fade(planes, i)
        if i < UNTIL:
            for b, r in zip(boxes(planes), ref):
                b[...] = r
    R19.encode(1, clip, src, sha, titled, stills, OUT,
               {"findings": "as the clip in use (N12, V7 lane A, L4); version 9 first view: the title is whole from frame 0",
                "notes": [{**op, "gain": round(k, 3)} for op, k in zip(o, g)],
                "title": {"box": TITLE, "frames": [0, UNTIL - 1], "from_frame": REF}})
    if stills:
        return
    m = OUT / "shot-01.manifest.json"
    man = json.loads(m.read_text(encoding="utf-8"))
    man["wrapper"] = {"path": str(Path(__file__).resolve().relative_to(R19.ROOT)), "sha256": R19.R.sha(__file__),
                      "also": {n: R19.R.sha(E / "master-v22a" / n) for n in ("shot01.py", "shot01_p2.py")}}
    man["state"] = "maker's build; not accepted"
    m.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(OUT / "shot-01.mov", man["clip_sha256"], man["frames"], man["bytes"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--stills"]:
        run((Path(a[1]).resolve(), [int(f) for f in a[2:]]))
    else:
        run()
