#!/usr/bin/env python3
"""V22 second pass, shots 23 and 56: the clip in use rebuilt by its own chain with one change, the viewpoint caption
shortened to `view from 400 km above 5° N, held still` (proof review b; contract v17 note on label text).

The chain is the one behind the clips in use, none of it edited: rev_v16_2356.py (PL-7 spec and plate move), the V17
degree sign, labels_v15's dropped credit lines, shot23.py's limb grade (shot 23 only) and rev_v19.py's note size (shot 56
also its two dials).  Every spec written goes to master-v22b/specs.  s2356.py then runs its finishing pass on the result.

    base2356.py {23|56} OUTDIR      (python -B; OUTDIR under production/audiovisual/earth-stops/media)
"""
import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
sys.path[:0] = [str(EARTH / "master-v15/composite"), str(EARTH / "master-v19/composite"), str(EARTH / "master-v21b")]
import rev_v16_2356 as R16      # noqa: E402
import rev_v19 as V19           # noqa: E402

OLD = "view from a point 400 km above 5 N, held still"
NEW = "view from 400 km above 5° N, held still"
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


def main(argv) -> int:
    n, out = int(argv[0]), Path(argv[1]).resolve()
    (HERE / "specs/v16").mkdir(parents=True, exist_ok=True)
    R16.spec_file = spec_file
    R16.LS.VIEW_CAPTION = NEW
    if n == 23:
        import shot23           # noqa: F401  (its import puts the limb grade on the plate)
    LS, L15 = R16.LS, R16.L15
    every, drop = LS.text_prims, set(L15.DROP[n])          # before use_new_plate, whose placement check restores what it found
    LS.text_prims = lambda spec, t, i=None: [p for p in every(spec, t, i) if not (p.get("unit") and p.get("shown") in drop)]
    R16.use_new_plate()
    raw = out / f"raw{n}"
    LS.build(LS.load(n), raw)
    src = raw / f"shot-{n:02d}.mov"
    clip = V19.Clip(src)
    ops = V19.OPS[n]
    g = V19.gains(clip, ops)
    extra = V19.dials_op(clip) if n == 56 else None

    def apply(planes, i):
        for o, k in zip(ops, g):
            if o.get("from", 0) <= i <= o.get("to", i):
                V19.grow(planes, o, k)
        if extra:
            extra(planes, i)
    V19.encode(n, clip, src, V19.R.sha(src), apply, None, out,
               {"rebuild": "viewpoint caption shortened; note size as in rev_v19" + ("; V03 dials" if n == 56 else "; W07 limb grade"),
                "driver": {"path": str(Path(__file__).resolve().relative_to(V19.ROOT)), "sha256": V19.R.sha(__file__)}})
    shutil.rmtree(raw)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
