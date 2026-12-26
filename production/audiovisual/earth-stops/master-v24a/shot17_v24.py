#!/usr/bin/env python3
"""Shot 17, version 9 (lane A, finding W8-05).  The clip in use was built by master-v22a/diag_p2.py 17; that chain runs
unchanged here (read only), with:

    * one label, `centrifugal force` (the narration's own words), over the right arrow, with a short leader down to it; it comes
      in with the arrows;
    * `600 million years ago` and its dot come in with the timeline (were 1 s later, under an unnamed line).

    shot17_v24.py --stills DIR F ...      (python -B, EAV_SCRATCH set)
    shot17_v24.py --out                   the clip, into media/diagram-master-v24a/
"""
import contextlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(E / "master-v22a"))
import diag_p2                     # noqa: E402  (read only)

# above the right arrow: clear of the case tag, the spin arrow and the timeline
NAME = (("cf17a", "centrifugal", (924.0, 262.0)), ("cf17b", "force", (924.0, 340.0)))
LEADER = ((924.0, 366.0), (924.0, 556.0))


def build():
    V, P = diag_p2.build(17)
    import rollout as RO
    under = V.recipe

    @contextlib.contextmanager
    def recipe(m):
        with under(m) as spec:
            base = RO.SCENES[17]
            for key, text, _ in NAME:
                spec["strings"][key] = text
            spec["plan_text"] = list(spec.get("plan_text", [])) + ["centrifugal force"]

            def scene(s, t):
                pr, st = base(s, t)
                c = P.cues(s)
                with_line = RO.fade(t, c["timeline"], 0.4)
                pr = [dict(p, alpha=with_line) if p.get("key") == "ago" or p.get("name") == "marker" else p for p in pr]
                a = RO.fade(t, c["arrow_centrifugal"] - 0.1, 0.3)
                pr.append(RO.L([LEADER[0], LEADER[1]], RO.INK2, 2.5, 0.8 * a, caps=False, name="centrifugal-leader"))
                return pr + [P.T(s, key, "note", xy, RO.INK, a, align="centre") for key, _, xy in NAME], st
            RO.SCENES[17] = scene
            try:
                yield spec
            finally:
                RO.SCENES[17] = base
    V.recipe = recipe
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
    diag_p2.R.render(17, V, P, E / "media/diagram-master-v24a")


if __name__ == "__main__":
    main(sys.argv[1:])
