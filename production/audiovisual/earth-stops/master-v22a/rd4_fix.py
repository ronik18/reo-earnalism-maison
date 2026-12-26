#!/usr/bin/env python3
"""Contract row R-D4: shots 5 and 13 open on a larger globe, so the planet fills a third of the frame from frame 0.

    rd4_fix.py 5|13        (EAV_SCRATCH set, python -B)

Only the opening push's first scale changes (shot 5 0.62 -> 0.74, shot 13 0.64 -> 0.76).  comp.py is not edited, so the
clips already accepted keep the code they were rendered from.  Maker's build: not accepted."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import comp  # noqa: E402

PUSH = {5: (0.74, 30), 13: (0.76, 20)}


def main(n):
    was = comp.PUSH[n]
    comp.PUSH = PUSH
    comp.main([str(n)])
    p = comp.OUT / f"shot-{n:02d}.manifest.json"
    man = json.loads(p.read_text(encoding="utf-8"))
    man["rd4_override"] = {"path": str(Path(__file__).resolve().relative_to(comp.ROOT)), "sha256": comp.sha(__file__),
                           "push_scale_frames": {"was": list(was), "now": list(PUSH[n])}}
    p.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(int(sys.argv[1]))
