#!/usr/bin/env python3
"""Re-builds the V15 diagram shots whose small globe shows night lights, with the lights taken from NASA's own 2012 file
(a 3840 px reduction made here) instead of the Wikimedia Commons reduction.  Shot 10 also gets one source line naming what
the 100 m/s is (no agency is named: contract row R-E5).  Everything else is the shot's own accepted builder.  Maker's state.

    globes_v15.py SHOT OUTDIR | SHOT --check | SHOT --stills DIR FRAME...      (run with the render venv's python, -B)
"""
import contextlib
import hashlib
import json
import sys
from pathlib import Path

V15 = Path(__file__).resolve().parents[1]
EARTH = V15.parent
ROOT = EARTH.parents[2]
VEC = ROOT / "docs/media-studio/render/vector"
NIGHT = EARTH / "media/nasa-night-lights-2012/night_3840-v15.png"
SHOTS = (10, 11, 12, 17, 21, 22, 25, 28, 32, 33, 44, 47, 48, 51, 60, 62)       # found by drawing each diagram shot with a spy
SOURCE = "Earth Fact Sheet: top of its listed wind range"
SPLIT = ("Earth Fact Sheet: top of", "its listed wind range")     # beside the wind label: no room under it inside title-safe


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    n = int(sys.argv[1])
    assert n in SHOTS, n
    sys.path.insert(0, str(VEC))
    if n == 17:
        import rev_v10_17          # noqa: F401
    elif n == 28:
        import rev_v11_28          # noqa: F401
    elif n in (60, 62):
        import rev_v11_vec         # noqa: F401
    import pictures as P
    import rev_v10 as V
    base_params, base_recipe = V.params_v10, V.recipe

    def params_v10():
        params = base_params()
        ins = dict(params["insets"]["earth_v2"], night=str(NIGHT), night_sha256=sha(NIGHT))
        params["insets"] = dict(params["insets"], earth_v2=ins)
        return params
    V.params_v10 = params_v10

    if n == 10:
        @contextlib.contextmanager
        def recipe(m):
            with base_recipe(m) as spec:
                import rollout as RO
                base = RO.SCENES[10]
                spec["strings"]["source"] = SOURCE
                spec["plan_text"] = list(spec.get("plan_text", [])) + [SOURCE]

                def scene(s, t):
                    pr, st = base(s, t)
                    a = RO.fade(t, RO.cue_t(s, "bar", 1) - RO.LEAD, 0.35)       # with the wind bar's own label
                    return pr + [P.T(s, "source", "credit", (1296.0, RO.Y10W + 110 + 56 * j), RO.INK2, a, shown=ln) for j, ln in enumerate(SPLIT)], st
                RO.SCENES[10] = scene
                yield spec
        V.recipe = recipe

    if sys.argv[2] == "--check":
        return V.main([str(n), "--check"])
    if sys.argv[2] == "--stills":
        return V.main([str(n), "--stills", sys.argv[3], "--frame", *sys.argv[4:]])
    out = Path(sys.argv[2]).resolve()
    rc = V.main([str(n), "--out", str(out)])
    if rc == 0:
        note = {"shot": n, "change": "night lights of the small globe from NASA's own 2012 file (reduced here), not the Commons copy"
                                     + ("; source line added under the wind label" if n == 10 else ""),
                "night": {"file": str(NIGHT.relative_to(ROOT)), "sha256": sha(NIGHT)},
                "driver": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": sha(__file__)}}
        (out / f"shot-{n:02d}.labels.json").write_text(json.dumps(note, indent=1) + "\n", encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main())
