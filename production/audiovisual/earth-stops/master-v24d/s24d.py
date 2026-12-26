#!/usr/bin/env python3
"""V24 (maker, lane D), shots 52 and 64 on master-v22c's drawing (not edited); what changes is here.

  52  W8-11: the sentence's schematic builds under it, with its words: the planet with today's spin (`planet`), a dashed
      place `outside Earth` (`outside`), the spin leaves the planet for that place (`take that spin away`), and a `?`
      stands there at `claim`.  It is tagged `schematic`; nothing in it is a named way of stopping the Earth.  The second
      sentence stands lower to make room.  The held globe, the tag and every word are unchanged.
  64  W8-11: `not at a standstill` gets a picture of its own: a small schematic, not to scale, of a planet that keeps one
      face to its Moon while the two still go round (day = month, still turning).  It comes with `when a day` and is gone
      before the shot ends, so the last picture is today's turning Earth with the words.

    s24d.py --stills DIR SHOT:F,F ... | --check | SHOT --out DIR          (python -B)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "master-v22c/scripts"))
import cues_v22c as Q          # noqa: E402
import look_v22c as L          # noqa: E402
import rev2_v22c as R          # noqa: E402
import s_end as E              # noqa: E402
import s_sat as S              # noqa: E402

# ------------------------------------------------------------------ shot 52
EARTH52, OUT52, SCH_Y = (262.0, 735.0), (680.0, 735.0), 632.0
ROWS52 = ((0, 5, 300, 58), (5, 8, 384, 58), (8, 12, 468, 58), (12, 15, 552, 58), (15, 20, 946, 56), (20, 26, 1008, 56))
ONE = "To|stop|the|whole|planet|something|outside|Earth|would|have|to|take|that|spin|away".split("|")
TWO = "This film does not claim any way to make it happen".split()


def schematic52(img, i, w, base):
    a = L.fr(i, w[4], 10)                                              # `planet`
    out = L.fr(i, w[6], 10)                                            # `outside`
    move = L.fr(i, w[11], w[14] + 18 - w[11])                          # `take that spin away`
    ask = L.fr(i, w[19], 8)                                            # `claim`
    if a > 0.003:
        L.globe(img, EARTH52[0], EARTH52[1], 50.0, S.BIG_LAT, S.LON0, base, sun=S.LBIG, alpha=a)
        L.text(img, "schematic", 136, SCH_Y, 44, L.NOTE, a, "m")
    if out > 0.003:
        L.stroke(img, L.dashes(L.arc(OUT52, 92, 0, 360, 240), 15, 11), 3.5, L.NOTE, 0.85 * out)
        L.text(img, "outside Earth", OUT52[0], SCH_Y, 48, L.NOTE, out, "m", align="centre")
    if a > 0.003:
        cx = L.lerp(EARTH52[0], OUT52[0], move)
        r = L.lerp(74.0, 62.0, move)
        L.arrow(img, L.arc((cx, EARTH52[1]), r, 200.0, 475.0, 160), 7.0, L.SKY, a, glow=0.5)
        L.text(img, "spin", cx, 870, 48, L.SKY, a, "m", align="centre")
    if ask > 0.003:
        L.text(img, "?", OUT52[0], 759, 72, L.INK, ask, "s", align="centre")


def shot52(i):
    t = i / L.FPS
    img = L.sky(drift=S.DRIFT)
    base = S.spin51((Q.frames(51) - 1) / L.FPS) + S.SPIN_RATE / L.FPS
    k = 1.0 + 0.06 * i / (Q.frames(52) - 1)
    L.globe(img, S.BIG_C[0], S.BIG_C[1], S.BIG_R * k, S.BIG_LAT, S.LON0, base, sun=S.LBIG)
    S.scrim(img, 0.3)
    L.tag(img, "Case 3: no spin left")
    w = Q.onsets(52)
    schematic52(img, i, w, base)
    words = ONE + TWO
    for k0, k1, y, px in ROWS52:
        x = 136
        for j in range(k0, k1):
            colour = L.INK
            if words[j] == "claim":
                colour = tuple(L.lerp(np.array(L.INK), np.array(L.AMBER), L.fr(i, w[j] + 6, 8)))
            L.text(img, words[j], x, y, px, colour, L.fr(i, w[j], 6), "m")
            x += L.width_of(words[j] + " ", "m", px)
    return img


# ------------------------------------------------------------------ shot 64
INSET_C, ORBIT64, TURN64 = (1660.0, 790.0), 112.0, 8.0                # TURN64: seconds a revolution (a drawing choice)
OFF64 = (172, 12)                                                     # the inset leaves over these frames


def inset64(img, i):
    on = Q.on(64, "when")
    a = L.fr(i, on, 10) * (1.0 - L.fr(i, *OFF64))
    if a <= 0.003:
        return
    th = math.radians(20.0 + 360.0 * (i - on) / (TURN64 * L.FPS))
    u = np.array((math.cos(th), -math.sin(th)))
    c = np.array(INSET_C)
    moon = c + ORBIT64 * u
    L.stroke(img, L.dashes(L.arc(INSET_C, ORBIT64, 0, 360, 260), 12, 10), 2.5, L.NOTE, 0.6 * a)
    L.stroke(img, L.dashes([tuple(c + 44.0 * u), tuple(moon - 31.0 * u)], 7, 7), 2.5, L.INK, 0.75 * a)
    L.lit_ball(img, INSET_C, 40.0, (0.24, 0.47, 0.80), alpha=a)
    L.disc(img, tuple(c + 28.0 * u), 10.0, L.INK, a)                    # the same face, always to the Moon
    L.moon(img, float(moon[0]), float(moon[1]), 26, alpha=a)
    for k, s in enumerate(("schematic,", "not to scale")):
        L.text(img, s, INSET_C[0], 958 + 48 * k, 44, L.NOTE, a, "m", align="centre")


_shot64 = E.shot64


def shot64(i):
    img = _shot64(i)
    inset64(img, i)
    return img


S.SHOTS[52] = shot52
E.shot64 = E.SHOTS[64] = shot64


def main(argv):
    if argv[0] in ("--stills", "--check"):
        return R.main(argv)
    n, out = int(argv[0]), Path(argv[2]).resolve()
    R.render(n, out)
    p = out / f"shot-{n:02d}.manifest.json"
    man = json.loads(p.read_text(encoding="utf-8"))
    man["code"][str(Path(__file__).resolve().relative_to(L.ROOT))] = L.sha(__file__)
    p.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
