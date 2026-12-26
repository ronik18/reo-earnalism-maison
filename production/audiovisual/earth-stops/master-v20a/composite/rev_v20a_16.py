#!/usr/bin/env python3
"""V20 lane a, shot 16 (review finding V08): the oblateness inset is enlarged.  Maker's state: nothing here accepts a clip.

The clip in use was built by composite/pkgc.py from shots-v11/shot-16.json with the voluntary credit dropped (labels_v15.py).
Here the same builder runs from specs/shot-16.json (inset 1.34x, labels with it, the orphan hairline removed); the plate, its
move, the cues and every word are unchanged.

    rev_v20a_16.py --check | --stills DIR FRAME... | --out DIR     (python -B)
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
COMP = ROOT / "docs/media-studio/render/composite"
sys.path[:0] = [str(COMP), str(COMP.parent / "vector")]
import pictures as P        # noqa: E402
import pkgc as K            # noqa: E402

DROP = {"rendered from", "satellite data,", "not a live view", "or a photograph"}      # as labels_v15.py, shot 16
P.CAP["credit"] = 48 * 0.727          # the common note size of both V20 lanes: 48 px on the 1920 frame
K.spec_path = lambda n: HERE / "specs" / f"shot-{n:02d}.json"
_draw = P.Layer.draw


def draw(self, p):
    if p.get("k") == "text" and p.get("unit") and p.get("shown") in DROP:
        return None
    return _draw(self, p)


P.Layer.draw = draw
_check = K.check
K.check = lambda spec: [e for e in _check(spec) if not e.split(": ", 1)[-1].startswith("unit ")]     # the unit is never drawn

if __name__ == "__main__":
    from PIL import Image
    if sys.argv[1] == "--stills":
        spec = K.load(16)
        d = Path(sys.argv[2])
        d.mkdir(parents=True, exist_ok=True)
        for f in sys.argv[3:]:
            Image.fromarray(K.render_frame(spec, int(f))).save(d / f"shot-16-f{int(f):04d}.png")
    elif sys.argv[1] == "--check":
        sys.exit(K.main(["16", "--check"]))
    else:
        sys.exit(K.main(["16", "--out", str(Path(sys.argv[2]).resolve())]))
