#!/usr/bin/env python3
"""Shot 17, lane a of version 6 (review F03): the two centrifugal arrows fade in at full length instead of growing from dashes.
Everything else is the accepted v20a chain, re-rendered from source.  Maker's state: nothing here accepts a clip.

    shot17.py [--stills DIR F ...]     (python -B, EAV_SCRATCH set)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(E / "master-v20a/composite"))
import rev_v20a_diagrams as R      # noqa: E402  (read only)

OUT = E / "media/diagram-master-v21a"


def build():
    V, P = R.build(17)
    import rollout as RO
    under = RO.arrow_h

    def whole(x0, x1, y, colour, width, alpha, name, head=30.0, glow=0.8, grow=1.0):
        return under(x0, x1, y, colour, width, alpha, name, head, glow, 1.0 if name == "centrifugal" else grow)

    RO.arrow_h = whole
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
                Image.fromarray(V.frame(spec, params, f, vig)).save(out / f"s17-{f:04d}.png")
        return
    R.render(17, V, P, OUT)


main(sys.argv[1:])
