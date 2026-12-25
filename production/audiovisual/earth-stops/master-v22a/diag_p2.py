#!/usr/bin/env python3
"""Diagram shots 10, 11, 12, 14, 17, 20, version 7 second pass (lane A).  The accepted chains run unchanged (read only); in
this process only, the changes below are laid over them.  Words, cues (but shot 12's panel), narration and frame counts stay.

  all   black star field for the navy ground (one background, P26).
  10-12 (P09, P11) one globe at half the frame height or more, drawn in the film's one look (look.py), one sun, lit side
        readable; bars and labels moved to make room.  Shot 10 opens with a short push from the outgoing close-up.
  12    (H3) the zoom panel comes on `weight` (2.85 s), `weight rises` on `rise` (4.13 s), the figure on `about` (5.09 s);
        all held to the cut.  Nothing earlier: LR-064.
  17    (P17) the film's one globe, carried on from shot 16's place, size, light, turn and today's clouds (es04), then
        settling to its own place; the marks come once it has settled.
  14, 20 (M1) 'schematic, not to scale' at 56 px.
  20    (P26) an 8-frame lift from 35 per cent.

    diag_p2.py N --stills DIR F ...      (python -B, EAV_SCRATCH set)
    diag_p2.py N --out                   the clip, into media/diagram-master-v22a/
"""
import contextlib
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(E / "master-v20a/composite"))
import rev_v20a_diagrams as R      # noqa: E402  (read only)
sys.path.insert(0, str(HERE))
import look                        # noqa: E402

SUN_POLE = (0.48, 0.30, 0.82)      # pole-on views (the same as lane c's shots 36 to 57)
NOTE_BIG = 56.0
NOTE_LINE = "schematic, not to scale"
# shot 17 carries on from shot 16 (lane c, `master-v22c/scripts/s_case2.py`, read only): its globe's place, size, sun, turn and
# today's clouds are taken from that code at build time, so the two stay one planet (es04: clouds turn with the ground).


SPIN_POLE = 0.0      # one angle for shots 10 to 12: the ground never turns under `ground stops` (LR-055); the ring arrows still move

def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def build(n):
    if n == 17:
        import shot17
        V, P = shot17.build()
    elif n == 20:
        import shot20
        V, P = shot20.build()
    else:
        V, P = R.build(n)
    import grounds as G
    import rollout as RO

    ground = G.view

    def view(name, params, i, nf, *a, **k):
        if name == "G-space":
            return look.sky().astype(np.float32)
        return ground(name, params, i, nf, *a, **k)
    G.view = view

    P.FACE["big"] = P.FACE["credit"]
    P.CAP["big"] = NOTE_BIG * R._cap_ratio(P)
    draw = P.Layer.draw

    def bigger(self, p):
        if n in (14, 20) and p.get("k") == "text" and p.get("shown") == NOTE_LINE:
            p = dict(p, role="big")
            if n == 20:                                 # below the globe's limb, not across it
                p["xy"] = (p["xy"][0], 997.0)
        return draw(self, p)
    P.Layer.draw = bigger

    def polar(i, C, Rg, params, nf):
        img = view("G-space", params, i, nf)
        look.globe(img, C[0], C[1], Rg, 90.0, -90.0, spin=SPIN_POLE, sun=SUN_POLE)
        return img

    wrap = None                                         # what to do to shot n's marks inside the recipe
    if n == 10:
        RO.C10, RO.R10 = (422.0, 560.0), 272.0
        RO.X0_10, RO.PX10, RO.Y10E, RO.Y10W = 985.0, 1.76, 545.0, 720.0

        def picture(spec, st, i, nf, params, prev=None):
            k = 1.0 + 0.45 * (1.0 - ease(i / 24.0 / 0.45))
            return polar(i, RO.C10, RO.R10 * k, params, nf)
        RO.PICTURES[10] = picture

        def marks(t, pr):
            out = []
            for p in pr:
                if p.get("name") == "ring-unit":
                    p = dict(p, alpha=p["alpha"] * ease((t - 0.55) / 0.25))
                if p.get("name") == "zero-rule" or p.get("key") in ("zero", "unit"):     # not while the push is still moving
                    p = dict(p, alpha=p["alpha"] * ease((t - 0.45) / 0.2))
                if p.get("key") == "equator":           # 34 px clear of the `m/s 0` mark, which the longer lead-in now meets
                    p = dict(p, xy=(p["xy"][0], p["xy"][1] - 20.0))
                if p.get("key") == "card":
                    p = dict(p, xy=(p["xy"][0] + 80.0, p["xy"][1] - 30.0))
                if p.get("name") == "forecast-rule":
                    p = dict(p, pts=[(x + 80.0, y - 30.0) for x, y in p["pts"]])
                if p.get("key") == "source":            # two lines under the wind bar's own two
                    j = round((p["xy"][1] - (RO.Y10W + 108)) / 60.0)
                    p = dict(p, xy=(RO.X0_10 + 12.0, RO.Y10W + 228.0 + 58.0 * j))
                out.append(p)
            return out
        wrap = marks
    elif n == 11:
        P.E11, P.R11 = (432.0, 568.0), 280.0
        P.X11 = P.E11[0]
        P.Y11 = P.E11[1] + P.R11 + 4.0
        P.YB11 = P.Y11 + 22.0

        def picture11(spec, st, i, nf, params):
            return polar(i, P.E11, P.R11, params, nf)
        P.picture_11 = picture11
    elif n == 12:
        def marks(t, pr):               # the figure's two lines only from `about` (LR-064), when the bar reaches it
            return [dict(p, alpha=p["alpha"] * ease((t - 5.09) / 0.25)) if p.get("key") == "third" else p for p in pr]
        wrap = marks
        RO.C12, RO.R12 = (430.0, 560.0), 280.0
        RO.X12, RO.Y12 = 750.0, 560.0

        def picture(spec, st, i, nf, params, prev=None):
            return polar(i, RO.C12, RO.R12, params, nf)
        RO.PICTURES[12] = picture
    elif n == 17:
        C17, R17 = RO.C17, RO.R17
        sys.path.append(str(E / "master-v22c/scripts"))
        import s_case2 as S
        # shot 16's end view, lane c's final values (frame 361): the picture starts exactly there
        C16, R16, LAT16, LON16, SPIN16 = (722.0, 602.0), 478.0, 8.0, 62.0, 106.2
        SUN16, FLAT16 = S.unit((0.46, 0.30, 0.84)), 6356.752 / 6378.137
        assert abs(S.slow_spin(S.total()) - SPIN16) < 0.05 and (S.C2, S.R2, S.LAT0, S.LON0) == (C16, R16, LAT16, LON16)

        def picture(spec, st, i, nf, params, prev=None):
            t = i / 24.0
            u = ease(t / 0.75)
            C = (C16[0] + (C17[0] - C16[0]) * u, C16[1] + (C17[1] - C16[1]) * u)
            img = view("G-space", params, i, nf)
            ry = float(spec["params"]["oblateness_schematic"])
            S.globe(img, C[0], C[1], R16 + (R17 - R16) * u, LAT16, LON16, SPIN16 + S.W1 * t, sun=SUN16,       # lane c's own globe
                    flat=FLAT16 + (ry - FLAT16) * ease((t - 0.3) / 0.8))
            return img
        RO.PICTURES[17] = picture

        def marks(t, pr):               # nothing but the case tag until the globe has drawn back into its place
            return [p if p.get("key") == "case_tag" else dict(p, alpha=p.get("alpha", 1.0) * ease((t - 0.5) / 0.25))
                    for p in pr]
        wrap = marks

    under = V.recipe

    @contextlib.contextmanager
    def recipe(m):
        with under(m) as spec:
            if m == 10:
                for c in spec["cues"]:
                    if c["action"] == "bar" and abs(c["t"] - 3.945) < 0.02:
                        c["t"] = 3.70        # the wind bar with `the fastest wind speed` (on 3.55)
            if m == 12:
                for c in spec["cues"]:
                    if c["action"] == "zoom":
                        c["t"] = 2.85 + RO.LEAD      # the panel and its ruler on `weight`
                    elif c["action"] == "rise_label":
                        c["t"] = 4.13 + RO.LEAD      # `weight rises` and the bar on `rise`
                RO.PZ12 = (930.0, 680.0, 1800.0, 990.0)
            if wrap is None:
                yield spec
                return
            base = RO.SCENES[m]

            def scene(s, t):
                pr, st = base(s, t)
                return wrap(t, pr), st
            RO.SCENES[m] = scene
            try:
                yield spec
            finally:
                RO.SCENES[m] = base
    V.recipe = recipe

    if n == 20:
        frame = V.frame

        def lifted(spec, params, i, vig):
            f = frame(spec, params, i, vig)
            k = 0.35 + 0.65 * ease(i / 8.0)
            return f if k >= 1 else np.rint(f.astype(np.float32) * k).astype(np.uint8)
        V.frame = lifted
    return V, P


def main(argv):
    n = int(argv[0])
    V, P = build(n)
    if argv[1] == "--stills":
        from PIL import Image
        out = Path(argv[2])
        out.mkdir(parents=True, exist_ok=True)
        params = V.params_v10()
        with V.recipe(n) as spec:
            errs = P.check(spec, params) if n in (10, 11, 12) else []
            if errs:
                print("LAYOUT CHECK:", errs[:8])
            vig = V.F.vignette_mask(float(params["vignette"]["strength"]))
            for f in map(int, argv[3:]):
                Image.fromarray(V.frame(spec, params, f, vig)).save(out / f"shot-{n:02d}-f{f:04d}-new.png")
        return
    R.render(n, V, P, E / "media/diagram-master-v22a")


if __name__ == "__main__":
    main(sys.argv[1:])
