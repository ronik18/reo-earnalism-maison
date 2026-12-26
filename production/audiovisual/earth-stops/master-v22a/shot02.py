#!/usr/bin/env python3
"""Shot 02, version 7 (lane A, finding W06): the v21a chain unchanged except the inset's figure and ground.  The stick-line
figure becomes a solid, sun-lit silhouette over a textured ground bar; after the stop it leans with its own momentum and leaves
a short trail, so "keeps moving east" reads without words.  Same box, strings, cues and frame count.

    shot02.py --still DIR F F ...      (python -B, EAV_SCRATCH set)
    shot02.py --out DIR
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(E / "master-v21a"))
import shot02 as OLD                 # noqa: E402  (read only)
sys.path.insert(0, str(HERE))
import safe                          # noqa: E402

CREDIT_DX = -18.0                    # the right credit, moved so that its ink ends inside title-safe (was x 1841)

if not hasattr(OLD, "v21a_patch"):     # the full build runs this file a second time in the same process: wrap v21a's own
    OLD.v21a_patch = OLD.patch         # patch, never the one the first run installed (the credit would move twice)
_old_patch = OLD.v21a_patch
# one smooth outline, feet at (0, 0), 186 units tall, walking posture facing east
TORSO = [(-20, -138), (-6, -143), (10, -143), (23, -137), (29, -120), (27, -96), (21, -78), (-19, -78), (-27, -96), (-28, -120)]
LIMBS = (([(-19, -130), (-31, -104), (-34, -72)], 13), ([(20, -130), (32, -106), (38, -76)], 13),
         ([(-9, -82), (-15, -44), (-24, -6)], 19), ([(9, -82), (17, -44), (19, -6)], 19))


def patch():
    import pictures as P
    safe.guard_vector(P)             # before the older patches, so it sees each primitive as it is finally painted
    _old_patch()
    import openend as O
    placed = P.Layer.draw

    def shifted(self, p):
        if p.get("k") == "text" and p.get("unit") and p.get("align") == "right":
            p = dict(p, xy=(p["xy"][0] + CREDIT_DX, p["xy"][1]))
        return placed(self, p)
    P.Layer.draw = shifted

    def stake(cv, spec, e, t):
        B, K, D, V = O.B, O.K, O.D, O.V
        a = V.alpha_of(spec, e, t)
        if a <= 0.003:
            return
        S2 = O.S2
        x0, y0, x1, y1 = e["box"]
        bx0, by0, bx1, by1 = e["bar"]
        fig = e["figure"]
        fy, s = float(fig["feet_y"]), float(fig["height"]) / 186.0
        off, fx = D.stake_state(spec, e, t)
        ts = V.cue(spec, e["stop"])
        go = O.V.fade_in(spec, e["stop"], t)
        lean = 0.20 * go

        C = lambda c: "#%02X%02X%02X" % c

        def panel(d, q):
            n = 40
            for i in range(n):                                   # a soft vertical wash, lighter at the top
                u = i / (n - 1.0)
                c = tuple(int(p + (r - p) * u) for p, r in zip((27, 39, 62), (11, 16, 28)))
                d.rectangle([q((x0 + 3, y0 + 3 + (y1 - y0 - 6) * i / n)), q((x1 - 3, y0 + 3 + (y1 - y0 - 6) * (i + 1) / n))],
                            fill=B.col(C(c), 0.96 * a))
            d.rounded_rectangle([q((x0, y0)), q((x1, y1))], radius=18 * S2, outline=B.col("#6E8AAE", a), width=2 * S2)
        B.tile(cv, (x0, y0, x1, y1), panel, pad=4)

        gx0, gx1, gy1 = x0 + 12, x1 - 12, min(y1 - 12, by1 + 22)

        def ground(d, q):
            d.rectangle([q((gx0, by0)), q((gx1, gy1))], fill=B.col("#344238", a))
            d.rectangle([q((gx0, by0)), q((gx1, by0 + 5))], fill=B.col("#A8BC96", a))
            step = 58.0
            for j in range(-1, int((gx1 - gx0) / step) + 1):     # ticks ride with the ground until it stops
                x = gx0 + j * step + off % step
                p0, p1 = (min(max(x, gx0), gx1), by0 + 9), (min(max(x - 14, gx0), gx1), gy1 - 3)
                if gx0 < x < gx1 + 14:
                    d.line([q(p0), q(p1)], fill=B.col("#7A8C72", a), width=3 * S2)
        B.tile(cv, (gx0, by0, gx1, gy1), ground, pad=4)

        def body(dx, alpha, colour, rim):
            def draw(d, q):
                def P(u, v):
                    return q((fx + dx + (u - lean * v) * s, fy + v * s))
                col = B.col(colour, alpha)
                for pts, w in LIMBS:
                    xy = [P(*p) for p in pts]
                    d.line(xy, fill=col, width=int(w * s * S2), joint="curve")
                    r = w * s * S2 / 2
                    for px, py in (xy[0], xy[-1]):
                        d.ellipse([px - r, py - r, px + r, py + r], fill=col)
                d.polygon([P(*p) for p in TORSO], fill=col)
                cx, cy = P(1, -167)
                r = 19 * s * S2
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
                if rim:                                          # sun from the east, as on the globe beside it
                    hi = B.col("#FFFAE8", alpha)
                    d.arc([cx - r, cy - r, cx + r, cy + r], -75, 60, fill=hi, width=int(4 * s * S2))
                    d.line([P(10, -143), P(23, -137), P(29, -120), P(27, -96), P(21, -78)], fill=hi, width=int(4 * s * S2),
                           joint="curve")
            B.tile(cv, (fx + dx - 70 * s, fy - 195 * s, fx + dx + 90 * s, fy + 8), draw, pad=6)

        for dx, al in ((-78, 0.11), (-52, 0.2), (-26, 0.32)):    # where it was a moment before: it has not stopped
            if go > 0.01:
                body(dx * s, al * go * a, "#86BEE8", False)
        body(0.0, a, "#CED4DE", True)
        aa = go * a
        if aa > 0.003:
            ay, ax = fy - 186 * s * 0.55, fx + 52 * s
            k = float(e.get("scale", 1.0))
            B.arrow(cv, (ax, ay), (ax + float(e["arrow_px"]), ay), K.SKY, aa, 7 * max(1.0, k * 0.6), 20 * max(1.0, k * 0.6))

    O.draw_stake_scaled = stake
    if "--still" in sys.argv:                # the full build drops these voluntary lines in labels_v15; a still does the same
        import pictures as P
        draw_all = P.Layer.draw

        def draw(self, p):
            if p.get("k") == "text" and p.get("unit") and p.get("shown") in ("cloud drift:", "time-lapse", "illustration,", "not a model"):
                return None
            return draw_all(self, p)
        P.Layer.draw = draw


OLD.patch = patch

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--out":                      # the full build calls back through this file, so the new figure is the one drawn
        import labels_v15 as LV
        LV.SPECS = HERE / "specs"
        LV.DRIVER[2] = (Path(__file__).resolve(), ["core", "--out-review"])
        sys.argv = [str(OLD.V15 / "labels_v15.py"), "2", str(Path(a[1]).resolve())]
        LV.main()
    elif a[0] == "core":
        sys.exit(OLD.core_run(a[1:]))
    else:
        sys.exit(OLD.core_run(["--still", str(Path(a[1]).resolve()), "--frames", *a[2:]]))
