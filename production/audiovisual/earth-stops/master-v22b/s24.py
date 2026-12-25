#!/usr/bin/env python3
"""V22 second pass, shot 24 (H4, L14, P19): the v14 build (composite/photo.py, not edited) with the caption's line pitch
opened from 44 to 48 px (1.6 x cap) and the inset's schematic globe shaded as a lit sphere (tile.py).  The NASA
photograph is cropped and resampled exactly as before; the caption is word for word; the inset's words are unchanged
(es06 requires `schematic: a stopped Earth`, so its header is not cut).  No corner tag, as before.

    s24.py --check | --still DIR --frame F.. | --out DIR      (python -B)
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "docs/media-studio/render/composite"))
import tile          # noqa: E402
import photo as M    # noqa: E402

BASE = HERE.parent / "master-v14/composite/specs/shot-24.json"
SPEC = HERE / "specs/shot-24.json"
CAPTION_BASE = [712, 760]


def load():
    tile.install()
    spec = json.loads(BASE.read_text(encoding="utf-8"))
    spec["caption"]["baselines"] = CAPTION_BASE
    spec["notes"] = spec["notes"] + ["V22 second pass (H4, L14, P19): caption baselines 712 and 760; the inset globe is "
                                     "shaded as a lit sphere. Photograph and words unchanged."]
    SPEC.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(spec, indent=1, ensure_ascii=False) + "\n"
    if not SPEC.exists() or SPEC.read_text(encoding="utf-8") != text:
        SPEC.write_text(text, encoding="utf-8")
    M.SPEC_PATH = SPEC
    return M.load()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, nargs="+", default=[0])
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    s = load()
    if a.check:
        errs = M.check(s)
        print("shot 24:", errs[:8] if errs else "ok")
        return 1 if errs else 0
    if a.still:
        a.still.mkdir(parents=True, exist_ok=True)
        for i in a.frame:
            Image.fromarray(M.render_frame(s, i)).save(a.still / f"shot-24-f{i:04d}.png")
        return 0
    M.build(s, a.out.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
