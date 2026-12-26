#!/usr/bin/env python3
"""Shot 19, revision fv2 (retest of 22 December 2026, N-1 to N-3). Builds on rev8.py without changing it or its outputs:
a bordered dark panel behind the section and its arrows (contract v5 es04: the sea moves only inside the labelled inset),
the arrows drawn closer to the section, and shot 18's left-over caption pixels erased from the held picture.

    rev9_19.py --check | --stills DIR --frame F.. | --out DIR
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import rev8 as R
import pkgc as L

PANEL_BOX = (150, 192, 900, 852)          # canvas px; holds the sea at its widest and the arrows (radius 340 plus heads)
ARROW_R = 340
NIGHT_GAP = 14                            # the last credit statement stands apart, as in shot 18
ERASE_Y = 862                             # shot 18's caption pixels inside the held disc start below this line


def install():
    draw_hold, hold_image = L.draw_hold, L.hold_image

    def erased(*args):
        im, (x0, y0) = hold_image(*args)
        al = np.array(im.getchannel("A"))
        al[max(0, L.S2 * (ERASE_Y - y0)):, :] = 0
        im = im.copy()
        im.putalpha(Image.fromarray(al, "L"))
        return im, (x0, y0)

    def with_panel(cv, spec, e, t):
        a = 1.0 - L.alpha_of(spec, e, t)              # the panel comes in as the held picture dissolves out: none on frame 0
        if a > 0.003:
            lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).rounded_rectangle([v * L.S2 for v in PANEL_BOX], radius=18 * L.S2, fill=(15, 20, 30, int(250 * a)),
                                                  outline=(111, 123, 141, int(255 * a)), width=2 * L.S2)
            cv.alpha_composite(lay)
        draw_hold(cv, spec, e, t)

    text_prims = L.text_prims

    def spaced(spec, t):
        u = spec["unit"]
        if len(u["lines"]) != 5:
            return text_prims(spec, t)
        out = text_prims(dict(spec, unit=dict(u, lines=u["lines"][:4], gap3=0, gap4=0)), t)
        lead = L.P.CAP[u["role"]] / 0.727 * u.get("lead_k", 1.15)
        last = dict(L.X._prim("unit", u["lines"][4], u["role"], (u["xy"][0], u["xy"][1] + 4 * lead + NIGHT_GAP), L.K.INK2, 1.0, unit=True), part="unit")
        k = max(i for i, p in enumerate(out) if p.get("part") == "unit") + 1
        return out[:k] + [last] + out[k:]

    L.hold_image, L.draw_hold, L.text_prims = erased, with_panel, spaced
    R.SPECS = R.HERE / "shots-v7" / "fv2"
    R.WAIVED.append("driver-drawn panel %s lies over the lit planet: it is not a spec element and the engine does not check its clearance; "
                    "the sea and the four arrows are wholly inside it" % (PANEL_BOX,))
    base_note = R.note

    def note(out, n, clip):
        base_note(out, n, clip)
        p = out / f"shot-{n:02d}.record.json"
        p.write_text(p.read_text().replace('"driver_sha256"', '"revision_driver_sha256": "%s",\n "driver_sha256"' % R.sha(__file__)))
    R.note = note


if __name__ == "__main__":
    install()
    R.ARROW_OVERRIDE = ARROW_R
    src = Path(R.__file__).read_text()
    assert src.count("L.ARROW_R = 397") == 1
    ns = R.__dict__
    exec(compile(src[src.index("def main("):src.index('if __name__ == "__main__":')].replace("L.ARROW_R = 397", f"L.ARROW_R = {ARROW_R}"),
                 R.__file__, "exec"), ns)
    sys.exit(ns["main"](["19"] + sys.argv[1:]))
