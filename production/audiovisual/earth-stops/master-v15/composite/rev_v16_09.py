#!/usr/bin/env python3
"""Shot 9, V16 (findings V15F-05 and V14-02). Maker's state: nothing here accepts a clip.

The 'east' direction marker stood where the camera push carried the top of its 't' under the top-right emblem, so the mark was left
off for the shot's last 85 frames. Here the marker (arrow and word together) stands 50 px lower and the mark can stay on. The builder
is docs/media-studio/render/vector/rev_v10.py, not edited; no other primitive, cue or word changes.

    rev_v16_09.py --check | --stills DIR --frame F.. | --out DIR     (python -B)
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "docs/media-studio/render/vector"))
import rev_v10 as V      # noqa: E402
import rollout as RO     # noqa: E402

EAST09 = (1500.0, 1640.0, 240.0)          # (x0, x1, y); V10 had y 190


def main(argv):
    RO.EAST09 = EAST09
    rc = V.main(["9", *argv])
    if "--out" in argv and not rc:
        p = Path(argv[argv.index("--out") + 1]).resolve() / "shot-09.manifest.json"
        m = json.loads(p.read_text(encoding="utf-8"))
        m["findings"] = m["findings"] + ["V14-02", "V15F-05"]
        m["v16_driver"] = {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": V.sha(__file__), "east_marker": list(EAST09)}
        p.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
