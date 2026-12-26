#!/usr/bin/env python3
"""Version 8, shot 41: master-v22b/s41.py with the column lettering moved up a little and the note down 4 px, so the note
no longer crowds "no field of its own" and "a field, weaker than ours".  The globes are 3 px higher, at the same size.  Words, type sizes and cue frames are
unchanged.
Maker's code: nothing here accepts a clip.

    shot41_v23d.py --stills DIR FRAME... | --out DIR | --check       (python -B)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "master-v22b"
sys.path.insert(0, str(BASE))
import lib as L          # noqa: E402
import run2              # noqa: E402
import s41 as B          # noqa: E402

BASELINE = {"venus": 703, "mercury": 703, "turnsl": 759, "turnsr": 759, "d243": 861, "d59": 861, "nofield": 932,
            "afield": 932, "note": 1012}
_text = L.text


def text(canvas, x, baseline, parts, alpha=1.0, anchor="l", spacing=0.0, boxes=None, name=None):
    return _text(canvas, x, BASELINE.get(name, baseline), parts, alpha, anchor, spacing, boxes, name)


L.text = text
B.S.CY = 397.0          # both globes 3 px higher, so the names keep their clearance under them

if __name__ == "__main__":
    sys.exit(run2.main(41, B.S.FRAMES, B.draw, sys.argv[1:], extra_code=(BASE / "s41.py", BASE / "shot41.py")))
