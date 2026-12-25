#!/usr/bin/env python3
"""Shot 02, lane a of version 6 (review W05, W06): the chain that built the clip in use, re-run from MV-1, with
  - the inset's stick figure replaced by a thin-line outline figure;
  - every label, arrow and the inset fading out over the last twelve frames, so the cut into shot 03 is between clean pictures;
  - the two small notes at the size master v19 gave them, drawn at that size instead of moved on the finished clip.
Maker's state: nothing here accepts a clip.

    shot02.py --out DIR               (python -B)
    shot02.py --still DIR F F ...
"""
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
ROOT = E.parents[2]
V15 = E / "master-v15/composite"
COMP = ROOT / "docs/media-studio/render/composite"
sys.path[:0] = [str(COMP), str(COMP.parent / "vector"), str(V15)]

FIRST_FADE, FRAMES = 94, 107
NOTE_COL = "#D6DEE8"
# the outline figure, feet at (0, 0), 186 units tall
BODY = [(-16, -132), (16, -132), (30, -124), (36, -70), (24, -68), (18, -106), (17, -66), (23, -3), (8, -3), (0, -58), (-8, -3),
        (-23, -3), (-17, -66), (-18, -106), (-24, -68), (-36, -70), (-30, -124), (-16, -132), (16, -132)]


def patch():
    import numpy as np
    import openend as O
    import rev_v17_fix as F17
    F17.apply(2)                                           # the v17 change: a faint parallel under the eastward arrows
    V, P = O.V, O.P
    P.FACE["credit2"], P.CAP["credit2"] = P.FACE["credit"], 35

    # at draw time only, so the lane's own size and overlap checks still read the recorded spec
    under_draw = P.Layer.draw

    def draw(self, p):
        if p.get("k") == "text" and p.get("unit") and p.get("align") == "right":
            y0 = 224.0                                       # the unit's first baseline in shots/shot-02-oe2.json; drawn
            p = dict(p, colour=NOTE_COL, role="credit2",     # where shot 01 (master v19) leaves it, so the cut holds still
                     xy=(p["xy"][0] + 36, 344 + (p["xy"][1] - y0) * 1.176))
        elif p.get("k") == "text" and str(p.get("key", "")).startswith("seaschem"):
            p = dict(p, colour=NOTE_COL)
        return under_draw(self, p)
    P.Layer.draw = draw

    def stake(cv, spec, e, t):
        B, K, D = O.B, O.K, O.D
        a = V.alpha_of(spec, e, t)
        if a <= 0.003:
            return
        S2 = O.S2
        k = float(e.get("scale", 1.0))
        x0, y0, x1, y1 = e["box"]
        B.tile(cv, (x0, y0, x1, y1), lambda d, q: d.rounded_rectangle([q((x0, y0)), q((x1, y1))], radius=14 * S2,
                                                                     fill=B.col(K.PANEL, 0.94 * a), outline=B.col(K.LINE, a),
                                                                     width=2 * S2), pad=4)
        bx0, by0, bx1, by1 = e["bar"]
        B.tile(cv, (bx0, by0, bx1, by1), lambda d, q: d.rounded_rectangle([q((bx0, by0)), q((bx1, by1))], radius=5 * S2,
                                                                         fill=B.col(e["colour_bar"], a)), pad=4)
        off, fx = D.stake_state(spec, e, t)
        span = bx1 - bx0 - 16
        n = max(1, int(span // float(e["tick_px"])))
        for j in range(n):
            x = bx0 + 8 + ((j * span / n + off) % span)
            B.poly(cv, [(x, by0 + 6), (x, by1 - 6)], e["colour_tick"], a, 4)
        fig = e["figure"]
        fy, hgt = float(fig["feet_y"]), float(fig["height"])
        s = hgt / 186.0
        B.disc(cv, (fx, fy - 164 * s), 21 * s, None, a, K.INK, 5)
        B.poly(cv, [(fx + u * s, fy + v * s) for u, v in BODY], K.INK, a, 5)
        aa = V.fade_in(spec, e["stop"], t) * a
        if aa > 0.003:
            ay = fy - hgt * 0.55
            ax = fx + 40 * s
            B.arrow(cv, (ax, ay), (ax + float(e["arrow_px"]), ay), K.SKY, aa, 6 * max(1.0, k * 0.6), 18 * max(1.0, k * 0.6))

    def extent(spec, e, t):
        s = float(e["figure"]["height"]) / 186.0
        _, fx = O.D.stake_state(spec, e, t)
        return fx - 36 * s, fx + 40 * s + float(e["arrow_px"])

    O.draw_stake_scaled, O.stake_extent_scaled = stake, extent

    core = O.core_frame

    def faded(spec, i):
        fr, a, ph, recs = core(spec, i)
        if int(spec["shot"]) == 2 and i > FIRST_FADE:
            u = min((i - FIRST_FADE) / float(FRAMES - 1 - FIRST_FADE), 1.0)
            w = 1.0 - u * u * (3 - 2 * u)
            base = ph.astype(np.float32)
            fr = np.clip(np.rint(base + (fr.astype(np.float32) - base) * w), 0, 255).astype(np.uint8)
            a = a * w
        return fr, a, ph, recs
    O.core_frame = faded


def core_run(args):
    patch()
    script = COMP / "openend2.py"
    sys.argv = [str(script), "2", *args]
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as e:
        return e.code or 0
    return 0


def main(argv):
    if argv[0] == "core":                               # called back by labels_v15 with the voluntary credit lines filtered out
        return core_run(argv[1:])
    if argv[0] == "--still":
        return core_run(["--still", str(Path(argv[1]).resolve()), "--frames", *argv[2:]])
    import labels_v15 as LV
    LV.SPECS = HERE / "specs"
    LV.DRIVER[2] = (Path(__file__).resolve(), ["core", "--out-review"])
    sys.argv = [str(V15 / "labels_v15.py"), "2", str(Path(argv[1]).resolve())]
    LV.main()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
