#!/usr/bin/env python3
"""Version 8, shot 51 (M11): the same build as the clip in use (master-v22c code, with the recorded variant of s_sat.py),
with "of world total energy supply" and "at 2024 rate" set at 62 px (was 56), the size of the "million years" line.
Words and cue frames are unchanged: each phrase still comes in no earlier than its spoken word (LR-064).
Maker's code: nothing here accepts a clip.

    shot51_v23d.py --stills DIR FRAME... | --out DIR | --check       (python -B)
"""
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "master-v22c"
SAT = BASE / "code-as-rendered/98036ba48a0e-s_sat.py"
sys.path.insert(0, str(BASE / "scripts"))
import look_v22c as L          # noqa: E402

spec = importlib.util.spec_from_file_location("s_sat", SAT)
S = importlib.util.module_from_spec(spec)
sys.modules["s_sat"] = S
spec.loader.exec_module(S)
import rev2_v22c as R          # noqa: E402

LINES = {808: (812, 62), 884: (894, 62)}          # old baseline: (new baseline, new size)
_build = S.build


def build(img, i, segs, x, y, px, *args, **kw):
    y, px = LINES.get(y, (y, px))
    _build(img, i, segs, x, y, px, *args, **kw)


S.build = build


def main(argv):
    if argv[0] == "--stills":
        from PIL import Image
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        for i in map(int, argv[2:]):
            Image.fromarray(R.frame(51, i)).save(out / f"shot-51-f{i:04d}.png")
        return 0
    if argv[0] == "--check":
        return R.check([51], step=1)
    out = Path(argv[1]).resolve()
    R.render(51, out)
    record = out / "shot-51.manifest.json"
    man = json.loads(record.read_text(encoding="utf-8"))
    for p in (SAT, Path(__file__).resolve()):
        man["code"][str(p.relative_to(L.ROOT))] = L.sha(p)
    record.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
