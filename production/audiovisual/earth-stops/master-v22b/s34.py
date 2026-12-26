#!/usr/bin/env python3
"""V22 second pass, shot 34 (H7, L14): the composite shot rebuilt from its source image by the v21b chain (shot34.py over
rev_v16_34.py and composite/photo.py, none edited).  The picture (crop and resample only) and every word are unchanged.
Changed: the last
statement is shortened to `year-long day: not that picture`; the caption stands lower left, apart from the inset, with a line pitch of 48 px (1.6 x cap); the inset's lines
are tightened and its box ends 42 px above the caption (proof review b; the limb glow stops the caption going lower); the last statement arrives on the word `not` (frame 92; was 102), where its phrase begins (proof review b).
The spec used is written to master-v22b/specs/shot-34.json.

    s34.py --check | --still DIR --frame F.. | --out DIR --frames-dir SCRATCH      (python -B)
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "master-v21b"))
import shot34 as B          # noqa: E402

V, M = B.V, B.M
SPEC = HERE / "specs/shot-34.json"
CAPTION_X, CAPTION_BASE = 96, [480, 528, 576, 624]   # any lower and the limb glow reaches it; the inset is tightened instead
V.TAIL34_DAY = 6.5 - 3.8333                    # seconds before the end; the retime rounds cue times to 4 places
V.STATEMENTS = (V.STATEMENTS[0], "year-long day: not that picture")   # contract v17, note on label text: same meaning, fewer words


def spec_file() -> Path:
    s = json.loads(V.SPEC.read_text(encoding="utf-8"))
    s["caption"]["x"], s["caption"]["baselines"] = CAPTION_X, CAPTION_BASE
    ins = s["inset"]
    ins["statements"][0]["baselines"] = [246, 292]
    ins["statements"][1]["baselines"] = [338, 382]
    ins["statements"][1]["text"] = "year-long day: not that picture"
    ins["statements"][1]["lines"] = ["year-long day:", "not that picture"]
    ins["box"] = [96, 190, 648, 406]
    ins["heading_xy"] = [114, 230]
    ins["glyph"]["xy"], ins["glyph"]["size"] = [572, 194], 56
    s["notes"] = s["notes"] + ["V22 second pass (H7, L14): caption lower left at 48 px pitch, inset tightened to end 42 px above it, "
                               "day cue at frame 92; last statement shortened (contract v17 note on label text). Picture and caption "
                               "unchanged."]
    SPEC.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(s, indent=1, ensure_ascii=False) + "\n"
    if not SPEC.exists() or SPEC.read_text(encoding="utf-8") != text:
        SPEC.write_text(text, encoding="utf-8")
    return SPEC


def main(argv):
    spec_file()
    V.SPEC = SPEC
    B.SHORT = 316.0                               # the box ends under the first statement until the last one arrives
    return B.main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
