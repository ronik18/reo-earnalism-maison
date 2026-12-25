#!/usr/bin/env python3
"""Contract row R-D4: shot 57 with its globe 1.5 per cent larger, so the measure reads a third of the frame on every frame.

    rd4_fix_v22c.py OUT_DIR        (python -B)

s_pole.py is not edited, so shots 36, 42, 43, 45 and 46 keep the code they were rendered from.  Maker's build: not accepted."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import look_v22c as L      # noqa: E402
import rev2_v22c as R      # noqa: E402
import s_pole              # noqa: E402

SCALE = 1.015


def main(out):
    was = s_pole.BIG_R
    s_pole.BIG_R = was * SCALE                      # the render workers are forked, so they see it
    R.render(57, out)
    p = out / "shot-57.manifest.json"
    man = json.loads(p.read_text(encoding="utf-8"))
    man["rd4_override"] = {"path": str(Path(__file__).resolve().relative_to(L.ROOT)), "sha256": L.sha(Path(__file__)),
                           "globe_radius_px": {"was": was, "now": s_pole.BIG_R}}
    p.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
