#!/usr/bin/env python3
"""Shot 37, V16 (finding V15F-01, contract row R-D4). Maker's state: nothing here accepts a clip.

V14 reduced the globe to 0.70 of the source, so it filled just under a third of the frame and the shot's 191 frames stopped counting.
This driver is V14's (master-v14/composite/rev_v14.py, not edited) with the globe at 0.7245 of the source (radius about 481 px; the
MV-3 pixels are still reduced, never enlarged, and the window zoom stays under the lane's 1.15 limit) and the cut-away a little
smaller and further right so that text, planet and inset keep their clearances. Type is not scaled; no word changes.

    rev_v16_37.py --check | --still DIR --frame F.. | --out DIR     (python -B)
"""
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
_s = importlib.util.spec_from_file_location("rev_v14", ROOT / "production/audiovisual/earth-stops/master-v14/composite/rev_v14.py")
V14 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(V14)

V14.SPECS = V14.R11.OUTSPECS = HERE / "specs/v16"
V14.SCALE37, V14.CENTRE37 = 0.7245, (1046.0, 546.0)
_moves37 = V14.moves37


def moves37(s):
    _moves37(s)
    el = V14.el
    el(s, "core").update(box=[1554, 417, 1820, 683], c=[1687, 550], r=125)
    el(s, "cap")["xy"] = [1528, 726]
    el(s, "curleader").update({"to": [1687, 568]})


V14.moves37 = moves37


def main(argv):
    return V14.main(["37", *argv])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
