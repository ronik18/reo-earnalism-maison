#!/usr/bin/env python3
"""Shot 02, version 7 second pass (lane A): master-v22a/shot02.py with two changes.
P28: the inset's walking figure is a shaded, lit solid with no face (it was a flat white shape), with the same trail and lean.
M2: 'air and sea: still moving east' and '(arrows: schematic)' arrive with 'ground: stopped', at 'stops', as contract row es01
words it, so the eight words are up for longer.  Same strings, places, frame count.

    shot02_p2.py --still DIR F F ...      (python -B, EAV_SCRATCH set)
    shot02_p2.py --out FILE
"""
import importlib.util
import sys
from pathlib import Path

from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import glyphs as G                                                    # noqa: E402

_spec = importlib.util.spec_from_file_location("shot02_v22a", HERE / "shot02.py")
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)                                           # it imports v21a's shot02 as A.OLD and wraps its patch
_base_patch = A.patch
AT_STOPS = ("air", "airleader", "seaschem")


def figure(cv, fx, fy, s, lean, colour, alpha, k2):
    """The walking figure of shot02.py (feet at 0,0; 186 units tall) as rounded solids on a layer, then on the S2 canvas."""
    if alpha <= 0.003:
        return
    k = s * k2

    def paint(lay, P):
        def at(u, v):
            return (fx * k2 + (u - lean * v) * k, fy * k2 + v * k)
        dark = tuple(int(c * 0.76) for c in colour)
        for n, (pts, w) in enumerate(A.LIMBS):
            G.solid(lay, None, G._cap(P, [at(*p) for p in pts], w * k), dark if n in (0, 2) else colour, bevel=w * k * 0.45)
        G.solid(lay, None, G._poly(P, [at(*p) for p in A.TORSO]), colour, bevel=18 * k, gloss=0.3)
        cx, cy = at(1, -167)
        G.solid(lay, None, G._ell(P, cx, cy, 19 * k), colour, bevel=19 * k, gloss=0.35)
    w, h = 2 * cv.size[0] // 2, cv.size[1]
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    G.place(layer, ((fx - 75 * s) * k2, (fy - 195 * s) * k2, (fx + 95 * s) * k2, fy * k2 + 4), paint, alpha)
    cv.alpha_composite(layer)


def patch():
    _base_patch()
    import openend as O

    if not hasattr(O, "p2_load"):
        O.p2_load, O.p2_stake = O.load, O.draw_stake_scaled
    load, old_stake = O.p2_load, O.p2_stake

    def load2(n):
        spec = load(n)
        if int(n) == 2:
            for e in spec["elements"]:
                if e["id"] in AT_STOPS:
                    e["cue"] = "stops"
                    e["delay_s"] = 0.42          # the build refuses two arrivals closer than 0.4 s
        return spec
    O.load = load2

    def stake(cv, spec, e, t):
        B, K, D, V = O.B, O.K, O.D, O.V
        a = V.alpha_of(spec, e, t)
        if a <= 0.003:
            return
        S2 = O.S2
        fig = e["figure"]
        fy, s = float(fig["feet_y"]), float(fig["height"]) / 186.0
        _, fx = D.stake_state(spec, e, t)
        go = O.V.fade_in(spec, e["stop"], t)
        tile, arrow = B.tile, B.arrow
        calls = []

        def only_ground(cvs, box, fn, pad=16):       # box, wash and ground as before; the flat body tiles are left out
            if fn.__name__ == "draw":
                return None
            calls.append(1)
            return tile(cvs, box, fn, pad)
        B.tile, B.arrow = only_ground, lambda *q, **k: None
        try:
            old_stake(cv, spec, e, t)
        finally:
            B.tile, B.arrow = tile, arrow
        lean = 0.20 * go
        for dx, al in ((-78, 0.11), (-52, 0.2), (-26, 0.32)):
            if go > 0.01:
                figure(cv, fx + dx * s, fy, s, lean, (134, 190, 232), al * go * a, S2)
        figure(cv, fx, fy, s, lean, G.BODY, a, S2)
        aa = go * a
        if aa > 0.003:
            ay, ax = fy - 186 * s * 0.55, fx + 52 * s
            k = float(e.get("scale", 1.0))
            B.arrow(cv, (ax, ay), (ax + float(e["arrow_px"]), ay), K.SKY, aa, 7 * max(1.0, k * 0.6), 20 * max(1.0, k * 0.6))
    O.draw_stake_scaled = stake


A.OLD.patch = patch

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--out":
        import labels_v15 as LV
        LV.SPECS = HERE / "specs"
        LV.DRIVER[2] = (Path(__file__).resolve(), ["core", "--out-review"])
        sys.argv = [str(A.OLD.V15 / "labels_v15.py"), "2", str(Path(a[1]).resolve())]
        LV.main()
    elif a[0] == "core":
        sys.exit(A.OLD.core_run(a[1:]))
    else:
        sys.exit(A.OLD.core_run(["--still", str(Path(a[1]).resolve()), "--frames", *a[2:]]))
