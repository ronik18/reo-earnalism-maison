#!/usr/bin/env python3
"""End sequence v13 (version 9, lane D): end sequence v12 exactly (master-v23/end_v12.py on master-v22b/end_v11.py,
imported, not edited), with its closing hold taken from the version 9 card of shot 65 (master-v24d).  Same steps, frame
count (456), card and sound.  Maker's state: nothing here accepts a clip.

    end_v13.py OUTDIR        (python -B; refuses to overwrite; needs node with playwright)
"""
import json
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
sys.path.insert(0, str(EARTH / "master-v22b"))
import end_v11 as B      # noqa: E402

B.CARD65 = EARTH / "media/composite-master-v24d/shot-65-finished.mp4"
NAME = "earth-end-sequence-v13"


def build(outdir: Path) -> int:
    out = outdir.resolve() / f"{NAME}.mp4"
    if out.exists():
        sys.exit(f"{out} exists: not overwritten")
    outdir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="end-v13-", dir=outdir) as td:
        B.build(Path(td))
        built = Path(td) / "earth-end-sequence-v11.mp4"
        rec = json.loads(built.with_suffix(".json").read_text(encoding="utf-8"))
        rec["output"]["file"] = out.name
        rec["findings"] = ["hold retaken from the version 9 card of shot 65 (W8-13)"]
        rec["sources"].append({"role": "driver_v13", "path": str(Path(__file__).resolve().relative_to(B.ROOT)),
                               "sha256": B.ES.sha256(Path(__file__).resolve())})
        built.rename(out)
    out.with_suffix(".json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out, rec["output"]["sha256"], rec["output"]["frames"])
    return 0


if __name__ == "__main__":
    sys.exit(build(Path(sys.argv[1])))
