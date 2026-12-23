#!/usr/bin/env python3
"""V9 direction, section 7 (E22): shot 63's chart is populated from frame 0.  Maker's state.

  rev_v9_63.py --check | --out DIR | --stills DIR F...      (run with the render venv's python, -B)

From frame 0: the axis with both ticks ("0", "2"), the dashed line at 2, and the two row labels without their figures in the
secondary grey at 60 per cent.  Each row's figure, bar and "a little under 2" arrive on their present cues and the row label
goes to full white with them.  No word, number, bar length or camera key changes.  rollout2.py and the spec are not edited."""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pictures as P        # noqa: E402
import tokens as K          # noqa: E402
import rollout as RO        # noqa: E402  (imports rollout2)
import rollout2 as R2       # noqa: E402


def mix(a, b, u):
    x, y = (bytes.fromhex(c.lstrip("#")) for c in (a, b))
    return "#" + "".join(f"{round(p + (q - p) * u):02X}" for p, q in zip(x, y))


def bar_label(spec, key, alpha, y0):
    head, mid, tail = _old_label(spec, key, 1.0, y0)
    u = min(1.0, max(0.0, alpha))
    head["alpha"] = u
    for p in (mid, tail):
        p["colour"], p["alpha"] = mix(K.INK2, K.INK, u), 0.6 + 0.4 * u
    return [head, mid, tail]


def scene_63(spec, t):
    c = P.cues(spec)
    pr, st = _old_scene(spec, t)
    # the dashed line at 2 and its tick numeral stand from frame 0; every other primitive is the accepted drawing
    pr = [p for p in pr if p.get("name") != "marker-2" and p.get("key") != "two"]
    xk = R2.x63(R2.MARK63)
    pr.append(R2.L([(xk, 232.0), (xk, R2.Y63 + 12.0)], R2.INK, 3.0, 0.9, dash=(10, 10), caps=False, name="marker-2"))
    pr.append(R2.T(spec, "two", "note", (xk, 854.0), R2.INK, 1.0, align="centre"))
    return pr, st


_old_label, _old_scene = R2._bar_label, R2.scene_63
R2._bar_label = bar_label
RO.SCENES[63] = scene_63


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--stills", nargs="+")
    a = ap.parse_args()
    import grounds as G
    import spec as S
    if a.check:
        errs = P.check(S.load_valid(63), G.load_params())
        print(errs or "ok")
        return 1 if errs else 0
    if a.stills:
        print(P.run(63, Path(a.stills[0]), [int(x) for x in a.stills[1:]]))
        return 0
    t0 = time.time()
    path = P.run(63, a.out, None)
    print(path, "%.0f s" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
