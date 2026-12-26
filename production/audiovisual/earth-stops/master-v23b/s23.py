#!/usr/bin/env python3
"""V23 (maker b), shot 23 (V22-05): the inset that said only `schematic` is left out.  Nothing else of the picture changes.

The clip in use is rebuilt by its own chain (master-v22b base2356.py then the fade-up of s2356.py; neither edited) with
one change in memory: the inset's entrance never comes (its cue reads 0), so no panel, glyph or `schematic` is drawn.
The inset's labelled latitude globe stands in shots 26 and 56.  s2356.py's shading of the inset glyph is not run, since
there is no glyph.  Plate, move, grade, caption, unit line, `west`, arrow, tag and cue times are unchanged.

    s23.py --stills DIR F.. | --out       (python -B)
"""
import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
sys.path[:0] = [str(EARTH / "master-v15/composite"), str(EARTH / "master-v19/composite"), str(EARTH / "master-v21b"),
                str(EARTH / "master-v22b")]
import rev_v16_2356 as R16      # noqa: E402
import rev_v19 as V19           # noqa: E402
import s2356 as S22             # noqa: E402  (its fade-up only)

OLD = "view from a point 400 km above 5 N, held still"
NEW = "view from 400 km above 5\u00b0 N, held still"
OUT = EARTH / "media/composite-master-v23b"
WORK = EARTH / "media/composite-master-v23b-work"
R16.SPECS = HERE / "specs/v16"
_v16 = R16.spec_file


def spec_file(n: int) -> Path:
    s = json.loads(_v16(n).read_text(encoding="utf-8"))
    assert s["viewcap"]["text"] == OLD, s["viewcap"]["text"]
    s["viewcap"]["text"] = NEW
    p = HERE / "specs" / f"shot-{n:02d}.json"
    text = json.dumps(s, indent=1, ensure_ascii=False) + "\n"
    if not p.exists() or p.read_text(encoding="utf-8") != text:
        p.write_text(text, encoding="utf-8")
    return p


def base() -> Path:
    """base2356.py for shot 23, with the inset's entrance held at nothing; the result goes to a work folder."""
    (HERE / "specs/v16").mkdir(parents=True, exist_ok=True)
    R16.spec_file = spec_file
    R16.LS.VIEW_CAPTION = NEW
    import shot23               # noqa: F401  (its import puts the limb grade on the plate)
    LS, L15 = R16.LS, R16.L15
    alpha = LS.alpha_at
    LS.alpha_at = lambda spec, cue, t: 0.0 if cue == spec["inset"]["cue"] else alpha(spec, cue, t)
    every, drop = LS.text_prims, set(L15.DROP[23])
    LS.text_prims = lambda spec, t, i=None: [p for p in every(spec, t, i) if not (p.get("unit") and p.get("shown") in drop)]
    R16.use_new_plate()
    raw = WORK / "raw23"
    LS.build(LS.load(23), raw)
    src = raw / "shot-23.mov"
    clip = V19.Clip(src)
    ops = V19.OPS[23]
    g = V19.gains(clip, ops)

    def apply(planes, i):
        for o, k in zip(ops, g):
            if o.get("from", 0) <= i <= o.get("to", i):
                V19.grow(planes, o, k)
    V19.encode(23, clip, src, V19.R.sha(src), apply, None, WORK,
               {"rebuild": "as master-v22b/base2356.py, without the inset",
                "driver": {"path": str(Path(__file__).resolve().relative_to(V19.ROOT)), "sha256": V19.R.sha(__file__)}})
    shutil.rmtree(raw)
    return WORK / "shot-23.mov"


def main(argv) -> int:
    stills = (Path(argv[1]), [int(x) for x in argv[2:]]) if argv[0] == "--stills" else None
    src = WORK / "shot-23.mov"
    if not src.exists():
        src = base()
    clip = V19.Clip(src)

    def apply(planes, i):
        S22.fade_in(list(planes), i)
    V19.encode(23, clip, src, V19.R.sha(src), apply, stills, OUT,
               {"V22-05": "the inset is left out", "P26": "first 8 frames fade up from 0.28",
                "source_note": "the source file is the rebuild made by s23.py; it is not kept",
                "driver": {"path": str(Path(__file__).resolve().relative_to(V19.ROOT)), "sha256": V19.R.sha(__file__)}})
    if not stills:
        shutil.rmtree(WORK)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
