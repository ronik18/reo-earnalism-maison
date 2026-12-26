#!/usr/bin/env python3
"""Version 9, lane B, shot 34 (W8-12). The chain of master-v22b/s34.py (shot34 over rev_v16_34 and composite/photo.py;
none edited). The picture is the same crop and resample of NASA's composite on every frame; no word and no cue changes.
Changed: the composite note and the inset are set at cap 36 px (were 32; the most that fits on the black). To fit on the black beyond the limb glow the
note stands to the right of the corner tag, and the inset stands under it with `assumes today's heating` on two lines
(both turn amber on the old cue).

    s34.py --check | --still DIR --frame F.. | --out DIR --frames-dir SCRATCH      (python -B)
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C                                                  # noqa: E402
import importlib.util                                               # noqa: E402
_spec = importlib.util.spec_from_file_location("s34_v22b", HERE.parent / "master-v22b/s34.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
B, V, M = S.B, S.V, S.M

CAP = 36
SPEC = HERE / "specs/shot-34.json"
CAPTION_X, CAPTION_BASE = 374, [92, 144, 196, 248]
LINES = (["textbook picture:", "assumes today's", "heating"], ["year-long day:", "not that picture"])
BASELINES = ([358, 410, 462], [530, 582])
BOX, SHORT, GLYPH = [96, 300, 576, 604], 488.0, (504, 426)


def dynamic34_prims(spec, t):
    """photo.dynamic34_prims with the highlighted words on two lines."""
    hl = spec["inset"]["highlight"]
    k = M.progress34(spec, t, hl["cue"])
    amber = M.P.mix_hex(M.K.INK, M.K.TAKEAWAY, k)
    first = M.statement_prims34(spec, 0, 1.0, colours=[M.K.INK, amber, amber])
    return first[1:] + M.statement_prims34(spec, 1, M.progress34(spec, t, spec["inset"]["statements"][1]["cue"]))


def spec_file() -> Path:
    S.SPEC = SPEC                                   # master-v22b/s34.py writes its spec here, not into its own folder
    S.spec_file()
    s = json.loads(SPEC.read_text(encoding="utf-8"))
    s["caption"]["x"], s["caption"]["baselines"] = CAPTION_X, CAPTION_BASE
    ins = s["inset"]
    for st, lines, base in zip(ins["statements"], LINES, BASELINES):
        st["lines"], st["baselines"] = list(lines), list(base)
    ins["highlight"]["words"] = LINES[0][1]
    ins["box"], ins["glyph"]["xy"] = BOX, list(GLYPH)
    s["notes"] = s["notes"] + [f"Version 9 (W8-12): note and inset at cap {CAP} px; note right of the corner tag, inset under "
                               "it with the highlighted words on two lines. Picture and words unchanged."]
    SPEC.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return SPEC


def main(argv):
    M.P.CAP["credit"] = CAP
    M.P.font.cache_clear()
    M.dynamic34_prims = dynamic34_prims
    V.SPEC = spec_file()
    B.SHORT = SHORT
    rc = B.main(argv)
    if not rc and "--out" in argv:
        C.stamp(Path(argv[argv.index("--out") + 1]).resolve() / "shot-34.manifest.json", __file__,
                f"W8-12: composite note and inset at cap {CAP} px, moved to fit the black beyond the limb; picture unchanged")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
