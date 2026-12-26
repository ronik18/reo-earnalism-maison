#!/usr/bin/env python3
"""Version 9, shot 41 (M1): master-v23d/shot41_v23d.py with the note "drawings, not photographs · sizes not to scale"
at 40 px capital height (55 px type, was 52).  To keep the clearance above it, both columns of lettering sit 4 px higher
and both globes 3 px higher, at the same size.  Words and cue frames are unchanged.
Maker's code: nothing here accepts a clip.

    shot41_v24c.py --stills DIR FRAME... | --out DIR | --check       (python -B)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "master-v22b"
sys.path.insert(0, str(BASE))
import lib as L          # noqa: E402
import run2              # noqa: E402
import s41 as B          # noqa: E402

BASELINE = {"venus": 699, "mercury": 699, "turnsl": 755, "turnsr": 755, "d243": 857, "d59": 857, "nofield": 928,
            "afield": 928, "note": 1012}
NOTE_PX = 55
_text = L.text


def text(canvas, x, baseline, parts, alpha=1.0, anchor="l", spacing=0.0, boxes=None, name=None):
    if name == "note":
        parts = [(s, weight, NOTE_PX, display, colour) for s, weight, _px, display, colour in parts]
    return _text(canvas, x, BASELINE.get(name, baseline), parts, alpha, anchor, spacing, boxes, name)


L.text = text
B.S.CY = 394.0

_context = run2.get_context


class _OneWorker:                                # one core: the machine is shared
    def __init__(self, method):
        self.ctx = _context(method)

    def Pool(self, _n):
        return self.ctx.Pool(1)


run2.get_context = _OneWorker
L.ENC[:0] = ["-threads", "1"]

if __name__ == "__main__":
    sys.exit(run2.main(41, B.S.FRAMES, B.draw, sys.argv[1:], extra_code=(BASE / "s41.py", BASE / "shot41.py")))
