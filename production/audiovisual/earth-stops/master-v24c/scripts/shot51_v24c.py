#!/usr/bin/env python3
"""Version 9, shot 51 (M11): the clip in use (master-v23d/shot51_v23d.py over the master-v22c code and the recorded
variant of s_sat.py) with
  - "of world total energy supply" coming in whole at frame 249 (was two parts from frame 285) and "at 2024 rate" whole
    at frame 297 (was from frame 333): each line 1.5 s earlier than before, so ahead of its spoken words;
  - "roughly ... million years" at 58 px and "360" at 142 px (were 62 and 150), so the line no longer crosses the
    globe's left limb.
No words or figures changed.  Maker's code: nothing here accepts a clip.

    shot51_v24c.py --stills DIR FRAME... | --out DIR | --check       (python -B)
"""
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "master-v22c"
SAT = BASE / "code-as-rendered/98036ba48a0e-s_sat.py"
sys.path.insert(0, str(BASE / "scripts"))
import look_v22c as L          # noqa: E402

spec = importlib.util.spec_from_file_location("s_sat", SAT)
S = importlib.util.module_from_spec(spec)
sys.modules["s_sat"] = S
spec.loader.exec_module(S)
import rev2_v22c as R          # noqa: E402

R.ENC[2:2] = ["-threads", "1"]
# old baseline: (new baseline, new size, frame the whole line starts)
LINES = {808: (812, 62, 249), 884: (894, 62, 297)}
AMBER_PX = {62: 58, 150: 142}
_build, _text, _width = S.build, S.text, S.width_of


def build(img, i, segs, x, y, px, *args, **kw):
    if y in LINES:
        y, px, onset = LINES[y]
        segs = [(" ".join(s for s, _ in segs), onset)]
    _build(img, i, segs, x, y, px, *args, **kw)


def text(img, s, x, y, px, *args, **kw):
    if y == 708:                                  # "roughly 360 million years"
        px = AMBER_PX[px]
    _text(img, s, x, y, px, *args, **kw)


def width_of(s, face, px):
    if s in ("roughly ", "360", "million years"):
        px = AMBER_PX.get(px, px)
    return _width(s, face, px)


S.build, S.text, S.width_of = build, text, width_of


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
    edl = json.loads((L.EARTH / "master-v23/edl/edl-v23-master.json").read_text(encoding="utf-8"))
    src = next(s for s in edl["shots"] if s["shot"] == 51)["source"]          # the clip this one replaces
    man["replaces"] = dict(src, path=str(Path(src["path"]).relative_to(L.ROOT)))
    record.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
