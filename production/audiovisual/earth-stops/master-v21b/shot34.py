#!/usr/bin/env python3
"""Shot 34 (finding V07): the inset box is sized to its words.  Everything else is rev_v16_34 as it stands.

Until the last line arrives the box ends under the first statement; it then grows to the size the accepted clip has from
the cut.  Picture, caption, tag, words, cue times and drift are unchanged, and the clip is rebuilt from the source image.

    shot34.py --check | --still DIR --frame F.. | --out DIR --frames-dir SCRATCH      (python -B)
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "master-v15" / "composite"))
import rev_v16_34 as V      # noqa: E402

M = V.M
SHORT = 400.0               # bottom edge of the box while it holds the first statement only


def overlay_canvas34(spec, i):
    p = M.progress34(spec, i / M.FPS + 0.3, "day")
    x0, y0, x1, y1 = spec["inset"]["box"]
    sized = dict(spec, inset=dict(spec["inset"], box=[x0, y0, x1, SHORT + (y1 - SHORT) * p]))
    cv = M._canvas34(sized, M.static34_prims(spec), True)
    lay = M.P.Layer()
    for q in M.dynamic34_prims(spec, i / M.FPS):
        lay.draw(q)
    cv.alpha_composite(lay.marks)
    cv.alpha_composite(lay.hud)
    return cv


M.overlay_canvas34 = overlay_canvas34


def main(argv):
    rc = V.main(argv)
    if not rc and "--out" in argv:
        p = Path(argv[argv.index("--out") + 1]).resolve() / "shot-34.manifest.json"
        m = json.loads(p.read_text(encoding="utf-8"))
        m["v21b_driver"] = {"path": str(Path(__file__).resolve().relative_to(V.ROOT)), "sha256": M.C.sha256(__file__),
                            "change": "V07: inset box sized to its words", "state": "maker's state, not accepted"}
        p.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
