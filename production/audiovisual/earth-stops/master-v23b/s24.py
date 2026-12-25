#!/usr/bin/env python3
"""V23 (maker b), shot 24 (V22-09): the photograph's caption larger (cap 40 px; was 32), in the empty black under the
limb.  Built as master-v22b/s24.py (composite/photo.py, not edited): same photograph, window, drift, inset and words;
caption word for word, baselines moved to the new size.  The role `photocap` (Inter Regular, cap 40) is added in memory
for the caption only, so the inset's lettering keeps its size.

    s24.py --check | --still DIR --frame F.. | --out DIR --frames-dir SCRATCH      (python -B)
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE.parent / "master-v22b"))
sys.path.insert(0, str(ROOT / "docs/media-studio/render/composite"))
import tile          # noqa: E402
import photo as M    # noqa: E402

BASE = HERE.parent / "master-v14/composite/specs/shot-24.json"
SPEC = HERE / "specs/shot-24.json"
CAPTION_BASE = [716, 784]
CAP_PX = 40


def load():
    tile.install()
    M.P.CAP["photocap"], M.P.FACE["photocap"] = CAP_PX, M.P.FACE["credit"]
    static = M.static_prims
    M.static_prims = lambda s: [dict(p, role="photocap") if p.get("part") == "caption" else p for p in static(s)]
    spec = json.loads(BASE.read_text(encoding="utf-8"))
    spec["caption"]["baselines"] = CAPTION_BASE
    spec["notes"] = spec["notes"] + [f"V23 (V22-09): caption at cap {CAP_PX} px, baselines {CAPTION_BASE[0]} and {CAPTION_BASE[1]}. "
                                     "Photograph, inset and words unchanged; the inset globe shaded as in v22."]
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
    ap.add_argument("--frames-dir", type=Path)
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
    out, work = a.out.resolve(), a.frames_dir.resolve()          # the lossless frames stay in scratch
    M.build(s, work)
    out.mkdir(parents=True, exist_ok=True)
    for name in ("shot-24.mov", "shot-24.manifest.json", "shot-24.frame-records.json", "shot-24.frames.sha256"):
        shutil.copyfile(work / name, out / name)
    p = out / "shot-24.manifest.json"
    text = p.read_text(encoding="utf-8").replace(str(work / "frames"), "<scratch frames, not kept>")
    text = text.replace(str(work), str(out.relative_to(ROOT))).replace(str(ROOT) + "/", "")
    m = json.loads(text)
    m["v23b_driver"] = {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": M.C.sha256(__file__), "state": "maker's build; not accepted"}
    p.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    shutil.rmtree(work)
    print(out / "shot-24.mov", M.C.sha256(out / "shot-24.mov"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
