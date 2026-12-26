#!/usr/bin/env python3
"""Version 9, lane A (master folder v24): diagram shots 10, 11 and 12.  A copy of master-v23a/diag.py, the build of the clips
in use (the chain under it runs unchanged, read only), with the changes below.  Words, figures, narration, direction of
motion and frame counts stay.  Maker's code.

  10  (W8-12) the two source lines at 62 px font, about 45 px cap (were 56 px, about 40 px).  The second bar and its label
      come in with `more than 4x` (2.9 s; was 3.7 s), so the ratio never stands without the thing it compares.
  11  (W8-04) the unit square's name and its mark are there from the start (from frame 0; were 4.34 s).
  12  (W8-14, V22-04) over the last 28 frames the globe grows and dims to the size, place and level at which shot 13 opens
      (centre 640, 39; radius 653; 40 per cent).  Every text of the zoom stays to the last frame.  The person's dot and the
      ground label's leader leave as the globe passes them.

    diag.py N --stills DIR F ...      (python -B, EAV_SCRATCH set)
    diag.py N --out                   the clip, into media/diagram-master-v24a/
"""
import contextlib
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
import safe                        # noqa: E402

SUN_POLE = (0.48, 0.30, 0.82)      # as in the clips in use
SPIN_POLE = 0.0                    # one angle for shots 10 to 12: the ground never turns under `ground stops`
NOTE_BIG = 56.0                    # font px: 40.8 px cap, the size shots 14 and 20 use for their note
Y10E, Y10W = 440.0, 615.0          # shot 10's two bars, as in the clip in use
CARD_UP = 70.0                     # the recipe's card place is (1210, 330); the clip in use drew it at y 300, this one at y 260
SOURCE_Y, SOURCE_LEAD = 236.0, 64.0        # first source baseline under the wind bar, and the line step
NAME12 = 0.25                      # s: shot 12's bar name begins
SOURCE_BIG = 62.0                  # font px of shot 10's two source lines
WIND_AT = 2.905                    # s: shot 10's second bar, with the bracket
NAME11 = -0.35                     # s: shot 11's unit label, whole from the first frame
GROW0, GROW1 = 138, 165            # shot 12: the globe's growth toward shot 13's opening
END13 = (640.0, 39.0, 653.0)       # centre and radius of the globe on shot 13's first frame (fitted on the clip in use)
DIM13 = 0.40                       # its level there
SUN_END = (0.20, -0.25, 0.95)      # by then lit from the front, so the lower limb shows as it does on shot 13


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def build(n):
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
    if n == 11:
        P.CAP["eyebrow"] = P.CAP["big"]                 # only the heading uses this role in shot 11 (this process only)
    P.FACE["src"] = P.FACE["credit"]
    P.CAP["src"] = SOURCE_BIG * R._cap_ratio(P)
    draw = P.Layer.draw

    def bigger(self, p):
        if n == 10 and p.get("k") == "text" and p.get("key") == "source":
            p = dict(p, role="src")
        return draw(self, p)
    P.Layer.draw = bigger
    safe.guard_vector(P)                                # every run of lettering inside title-safe and clear of the emblem

    def polar(i, C, Rg, params, nf):
        img = view("G-space", params, i, nf)
        look.globe(img, C[0], C[1], Rg, 90.0, -90.0, spin=SPIN_POLE, sun=SUN_POLE)
        return img

    wrap = None
    if n == 10:
        RO.C10, RO.R10 = (422.0, 560.0), 272.0
        RO.X0_10, RO.PX10, RO.Y10E, RO.Y10W = 985.0, 1.76, Y10E, Y10W

        def picture(spec, st, i, nf, params, prev=None):
            k = 1.0 + 0.45 * (1.0 - ease(i / 24.0 / 0.45))
            return polar(i, RO.C10, RO.R10 * k, params, nf)
        RO.PICTURES[10] = picture

        def marks(t, pr):
            out = []
            for p in pr:
                if p.get("name") == "ring-unit":
                    p = dict(p, alpha=p["alpha"] * ease((t - 0.55) / 0.25))
                if p.get("name") == "zero-rule" or p.get("key") in ("zero", "unit"):
                    p = dict(p, alpha=p["alpha"] * ease((t - 0.45) / 0.2))
                if p.get("key") == "equator":
                    p = dict(p, xy=(p["xy"][0], p["xy"][1] - 20.0))
                if p.get("key") == "card":
                    p = dict(p, xy=(p["xy"][0] + 80.0, p["xy"][1] - CARD_UP))
                if p.get("name") == "forecast-rule":
                    p = dict(p, pts=[(x + 80.0, y - CARD_UP) for x, y in p["pts"]])
                if p.get("key") == "source":
                    j = round((p["xy"][1] - (RO.Y10W + 108)) / 60.0)
                    p = dict(p, xy=(RO.X0_10 + 12.0, RO.Y10W + SOURCE_Y + SOURCE_LEAD * j))
                out.append(p)
            return out
        wrap = marks
    elif n == 11:
        P.E11, P.R11 = (432.0, 560.0), 280.0       # was y 568: the last line now ends inside title-safe
        P.X11 = P.E11[0]
        P.Y11 = P.E11[1] + P.R11 + 4.0
        P.YB11 = P.Y11 + 22.0

        def picture11(spec, st, i, nf, params):
            return polar(i, P.E11, P.R11, params, nf)
        P.picture_11 = picture11
        scene11 = P.scene_11

        def named(spec, t):
            pr, st = scene11(spec, t)
            a = ease((t - NAME11) / 0.35)
            out = [dict(p, alpha=a) if p.get("name") in ("unit-leader", "unit-tick") or p.get("key") == "ground" else p
                   for p in pr]
            return out, st
        P.scene_11 = named
    elif n == 12:
        def marks(t, pr):               # the figure's two lines only from `about`, as in the clip in use
            gone = 1.0 - ease((t * 24.0 - GROW0) / 10.0)
            out = []
            for p in pr:
                if p.get("key") == "third":
                    p = dict(p, alpha=p["alpha"] * ease((t - 5.09) / 0.25))
                if p.get("name") in ("person", "leader-halo-ground", "leader-ground"):
                    p = dict(p, alpha=p["alpha"] * gone)
                out.append(p)
            return out
        wrap = marks
        RO.C12, RO.R12 = (430.0, 560.0), 280.0
        RO.X12, RO.Y12 = 750.0, 560.0

        def picture(spec, st, i, nf, params, prev=None):
            if i <= GROW0:
                return polar(i, RO.C12, RO.R12, params, nf)
            u = ease((i - GROW0) / (GROW1 - GROW0))
            r = RO.R12 * (END13[2] / RO.R12) ** u
            w = (r - RO.R12) / (END13[2] - RO.R12)          # a zoom about one fixed point
            c = (RO.C12[0] + (END13[0] - RO.C12[0]) * w, RO.C12[1] + (END13[1] - RO.C12[1]) * w)
            sky = view("G-space", params, i, nf).astype(np.float32)
            img = sky.copy()
            sun = tuple(a + (b - a) * u for a, b in zip(SUN_POLE, SUN_END))
            look.globe(img, c[0], c[1], r, 90.0, -90.0, spin=SPIN_POLE, sun=sun)
            return sky + (img - sky) * (1.0 - (1.0 - DIM13) * u)
        RO.PICTURES[12] = picture
    else:
        raise SystemExit("this file builds shots 10, 11 and 12")

    under = V.recipe

    @contextlib.contextmanager
    def recipe(m):
        with under(m) as spec:
            if m == 10:
                for c in spec["cues"]:
                    if c["action"] == "bar" and abs(c["t"] - 3.945) < 0.02:
                        c["t"] = WIND_AT
            if m == 12:
                for c in spec["cues"]:
                    if c["action"] == "zoom":
                        c["t"] = 2.85 + RO.LEAD
                    elif c["action"] == "rise_label":
                        c["t"] = 4.13 + RO.LEAD
                    elif c["action"] == "weight_label":
                        c["t"] = NAME12 + RO.LEAD       # the fade begins at NAME12, with the bar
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
            errs = P.check(spec, params)
            print("LAYOUT CHECK:", len(errs), sorted({e.split(" ", 1)[1].split(" (")[0] for e in errs})[:20])
            vig = V.F.vignette_mask(float(params["vignette"]["strength"]))
            for f in map(int, argv[3:]):
                Image.fromarray(V.frame(spec, params, f, vig)).save(out / f"shot-{n:02d}-f{f:04d}.png")
        return
    R.render(n, V, P, E / "media/diagram-master-v24a")


if __name__ == "__main__":
    main(sys.argv[1:])
