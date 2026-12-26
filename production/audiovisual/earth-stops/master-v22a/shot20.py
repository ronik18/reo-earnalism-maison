#!/usr/bin/env python3
"""Shot 20, version 7 (lane A, finding G06): under `Case 3: no spin left` nothing turns.  The layer arrows are gone and the
layers' own flow and the cloud drift are zero; the leader lines and labels alone name the layers.  Words, cues, the cut-away and the card are the v20a ones.

    shot20.py --stills DIR F ...      (python -B, EAV_SCRATCH set)
    shot20.py --out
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
    V, P = R.build(20)
    safe.guard_vector(P)
    import rollout as RO
    under = RO.SCENES[20]

    def still(spec, t):
        pr, st = under(spec, t)
        pr = [p for p in pr if not str(p.get("name", "")).startswith("arrow-")]
        flow = {k: 0.0 for k in st["flow"]}
        return pr, dict(st, flow=flow)

    RO.SCENES[20] = still
    return V, P


def main(argv):
    V, P = build()
    if argv[:1] == ["--stills"]:
        from PIL import Image
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        params = V.params_v10()
        with V.recipe(20) as spec:
            vig = V.F.vignette_mask(float(params["vignette"]["strength"]))
            for f in map(int, argv[2:]):
                Image.fromarray(V.frame(spec, params, f, vig)).save(out / f"shot-20-f{f:04d}-new.png")
        return
    R.render(20, V, P, E / "media/diagram-master-v22a")


if __name__ == "__main__":
    main(sys.argv[1:])
