#!/usr/bin/env python3
"""Shot 17, version 7 (lane A, finding F03): the top spin arrow fades in at full length instead of drawing on from a detached
dash; the centrifugal arrows stay whole (version 6).  The amber day line stands 3 px left, inside title-safe to the last frame.

    shot17.py --stills DIR F ...      (python -B, EAV_SCRATCH set)
    shot17.py --out
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(E / "master-v20a/composite"))
import rev_v20a_diagrams as R      # noqa: E402  (read only)
sys.path.insert(0, str(HERE))
import safe                        # noqa: E402


def build():
    V, P = R.build(17)
    safe.guard_vector(P)
    draw = P.Layer.draw

    def inside(self, p):                 # the push-in carried the amber line 1 px past title-safe by its end
        if p.get("k") == "text" and p.get("key") == "day":
            p = dict(p, xy=(p["xy"][0] - 3.0, p["xy"][1]))
        return draw(self, p)
    P.Layer.draw = inside
    import rollout as RO
    arrow, ell = RO.arrow_h, RO.ellipse_arrow

    def whole(x0, x1, y, colour, width, alpha, name, head=30.0, glow=0.8, grow=1.0):
        return arrow(x0, x1, y, colour, width, alpha, name, head, glow, 1.0 if name == "centrifugal" else grow)

    def whole_ellipse(C, rx, ry, a0, a1, colour, width, alpha, name, g=1.0, head=26.0):
        return ell(C, rx, ry, a0, a1, colour, width, alpha, name, 1.0 if name == "spin-arrow" else g, head)

    RO.arrow_h, RO.ellipse_arrow = whole, whole_ellipse
    return V, P


def main(argv):
    V, P = build()
    if argv[:1] == ["--stills"]:
        from PIL import Image
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        params = V.params_v10()
        with V.recipe(17) as spec:
            vig = V.F.vignette_mask(float(params["vignette"]["strength"]))
            for f in map(int, argv[2:]):
                Image.fromarray(V.frame(spec, params, f, vig)).save(out / f"shot-17-f{f:04d}-new.png")
        return
    R.render(17, V, P, E / "media/diagram-master-v22a")


if __name__ == "__main__":
    main(sys.argv[1:])
