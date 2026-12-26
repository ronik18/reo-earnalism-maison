#!/usr/bin/env python3
"""Version 9, lane B, diagram shots 25 and 32 on the chain of master-v23b/diag.py (which imports master-v22b/diag2.py;
neither is edited). What changes is here.

  25  W8-06  the long bar `today's spin` is drawn with the Sun's drift from the cut (its label with it), so the small
             enlarged drift piece never stands alone; `not to scale` at cap 40 px, 10 px lower.
  32  P21    Earth and Moon larger: Earth radius 270 to 312 px, the Moon at the same true ratio (85 px, 0.272); the
             two bars stay in true proportion (MOONLEN32 = LEN32 x 29.53 / 365.25).

    diag.py SHOT --stills DIR FRAME... | --out | --check          (python -B)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C                                                  # noqa: E402
sys.path.insert(1, str(HERE.parent / "master-v23b"))
import importlib.util                                               # noqa: E402
_spec = importlib.util.spec_from_file_location("diag_v23b", HERE.parent / "master-v23b/diag.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)
D = B.D

E32_C, E32_R = (432.0, 700.0), 312.0
M32_C, M32_R = (432.0, 277.0), 85.0
X32, LEN32 = 776.0, 986.0

_change = D.change


def change(m, spec, P, RO, R2, set_):
    _change(m, spec, P, RO, R2, set_)
    if m == 25:
        base = RO.SCENES[25]

        def scene(s, t):
            early = dict(s, cues=[dict(c, t=RO.LEAD) if c["action"] == "bar_spin" else c for c in s["cues"]])
            pr, state = base(early, t)
            # the taller lettering stands a little lower, clear of the bar's glow
            pr = [dict(q, xy=(q["xy"][0], q["xy"][1] + 10.0)) if q.get("key") == "notscale" else q for q in pr]
            return pr, state
        RO.SCENES[25] = scene
        P.CAP["small"] = 40                       # `not to scale` (role `small` in this chain), 35 to 40 px
        P.font.cache_clear()
    if m == 32:
        set_(RO, C32E=E32_C, R32E=E32_R, C32M=M32_C, R32M=M32_R, YM32=M32_C[1], YE32=E32_C[1] - 40.0,
             X32=X32, LEN32=LEN32, MOONLEN32=LEN32 * 29.53 / 365.25)


D.change = change
B.NOTE_AT[32] = ((1824.0, 278.0), (1824.0, 334.0))                # the note's two lines, 56 px apart (they touched at 46)


def main(argv):
    n, mode = int(argv[0]), argv[1]
    if mode == "--check":
        B.check(n)
        return D.main([argv[0], "--check"])
    if mode == "--out":
        rc = D.main([argv[0], "--out", str(C.MEDIA)])
        C.stamp(C.MEDIA / f"shot-{n:02d}.manifest.json", __file__,
                {25: "W8-06: the long bar and its label stand with the drift from the cut",
                 32: "P21: Earth and Moon larger at the same true ratio; bars still in true proportion"}[n])
        return rc
    return D.main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
