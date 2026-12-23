#!/usr/bin/env python3
"""V11 composite label moves, second pass: the shots still under the 40 % watermark. Maker's state: nothing here is accepted.

  rev_v11_wm.py N --check | --still DIR --frame F ... [--base] | --out DIR      (run with python -B)

Positions only: no word, figure or fact changes. rev_v11.py and every accepted spec and module are not edited; the changed spec is
written to shots-v11/ and the builder's spec path is pointed at it for the run."""
import argparse
import contextlib
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rev_v11 as R11       # noqa: E402

OPENEND = (1, 2, 4)
LAPSE_X, LAPSE_Y = 112, 330      # shot 01's time-lapse label, under the title bar
COLUMN_X, COLUMN_Y = 1824, 360      # right edge (title-safe) and first baseline of the right column of shots 01 and 02


def moves(n: int, s: dict) -> list:
    """Edit spec `s` of shot n in place; return the notes."""
    el = R11.el
    if n == 1:
        s["unit"]["xy"] = [COLUMN_X, COLUMN_Y]
        el(s, "lapse").update(xy=[LAPSE_X, LAPSE_Y], align="left", lines=["time-lapse: about", "1,400 times real speed"])
        return ["the credit unit down under the watermark's lockup (first baseline 360) and to the title-safe edge; the time-lapse label, "
                "re-broken, to the left column under the title bar, flush left"]
    if n == 2:
        s["unit"]["xy"] = [COLUMN_X, COLUMN_Y]
        return ["the credit column down under the watermark's lockup, on the same baseline as shot 01; the labels carried from shot 01 "
                "are read from its V11 spec"]
    if n == 4:
        el(s, "three")["xy"] = [850, 120]
        return ["'Three cases' 110 px left, clear of the watermark's lockup"]
    if n == 31:
        lab = next(e for e in s["elements"] if e.get("key") == "label")
        lab.update(at={"frame": [0.95, 0.695]}, lines=["Earth:", "atmosphere", "today"])
        ldr = el(s, "leader")
        ldr["from"] = {"limb": 100, "band": 0.5}
        ldr["to"] = {"frame": [0.855, 0.692]}
        return ["'Earth: atmosphere today' to the lower right, clear of the lockup, in three lines; its leader moved to the limb beside it"]
    if n == 49:
        el(s, "alt")["xy"] = [1080, 122]
        return ["'altitude 35,786 km' to the top of the frame above the orbit ring, clear of the lockup"]
    if n == 50:
        el(s, "per").update(xy=[960, 890], align="centre")
        el(s, "clk").update(xy=[960, 896], align="centre")
        return ["'period depends on size' and, after it has retired, the '23 h 56 min' clock with its gauge, to the bottom centre below the "
                "orbit ring"]
    if n == 54:
        el(s, "card")["box"] = [1230, 292, 1810, 745]
        el(s, "lbl")["xy"] = [1520, 340]
        el(s, "gbar")["y"] = 490
        el(s, "gl")["bottom"] = 480
        el(s, "rd")["xy"] = [1520, 600]
        el(s, "ret")["y"] = 554
        el(s, "back")["xy"] = [1492, 540]
        for arrow, y in zip(el(s, "layers")["arrows"], (644, 678, 712)):
            arrow["y"] = y
        return ["the ground-stopped card and everything on it moved below the lockup, its rows closed up to stay above the credit"]
    if n == 64:
        s["unit"]["xy"] = [98, 229]
        el(s, "brake").update(xy=[96, 741], align="left")
        el(s, "match").update(xy=[96, 791.6], align="left", lines=["when a day", "matches a", "lengthened month"])
        el(s, "stand")["xy"] = [1808, 791.6]
        return ["the credit to the upper left column; 'braking ends when a day matches a lengthened month', re-broken, to the lower left, flush "
                "left; 'not at a standstill' to the lower right, on the same baseline as the sentence's second line"]
    return []


@contextlib.contextmanager
def adapter(n: int, base: bool):
    """yield (check() -> problems, frame(i) -> uint8 array, build(out) -> manifest)."""
    if n in OPENEND:
        import openend as O
        import openend2 as O2
        keep = (O.rev_path, O2.rev_path)
        specs = {}
        for k in (1, n):
            orig = keep[1](k)
            specs[k] = R11.write_spec(k, orig, base)

        def path(k, _keep=keep[1]):
            return specs.get(int(k), _keep(k))
        O.rev_path = O2.rev_path = path
        try:
            if n == 1:
                spec = O.load(1)
                yield (lambda: O.check(spec), lambda i: O.final_frame(spec, i, "review")[0], lambda out: O.build(spec, {"review": out}))
            else:
                spec = O2.load(n)

                def frame(i):
                    with O2.second():
                        return O.final_frame(spec, i, "review")[0]
                yield (lambda: O2.check(spec), frame, lambda out: O2.build(spec, out))
        finally:
            O.rev_path, O2.rev_path = keep
    elif n == 54:                       # rev8.py's build of the FV-1 revision, with the V11 spec
        import pkgc as L
        import rev8 as R8
        p = R11.write_spec(n, R8.SPECS / "shot-54.json", base)
        keep = (L.spec_path, L.draw_layers)
        L.spec_path = lambda k: p
        R8.label_arrows(L)
        try:
            spec = L.load(n)
            yield (lambda: L.check(spec), lambda i: L.render_frame(spec, i), lambda out: L.build(spec, out))
        finally:
            L.spec_path, L.draw_layers = keep
    else:
        with R11.adapter(n, base) as got:
            yield got


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--base", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, nargs="+", default=[0])
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    R11.moves = moves
    with adapter(a.shot, a.base) as (check, frame, build):
        if a.check:
            errs = check()
            print(f"shot {a.shot}:", errs[:6] if errs else "ok")
            return 1 if errs else 0
        if a.still:
            a.still.mkdir(parents=True, exist_ok=True)
            if frame is None:           # shot 31: composite.py writes its own stills
                import composite as C
                C.run(a.shot, a.still, stills=a.frame)
                return 0
            for i in a.frame:
                fr = frame(i)
                Image.fromarray(fr[0] if isinstance(fr, tuple) else fr).save(a.still / f"{'base-' if a.base else ''}{a.shot:02d}-f{i:04d}.png")
            return 0
        build(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
