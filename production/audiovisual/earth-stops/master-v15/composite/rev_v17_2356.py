#!/usr/bin/env python3
"""V17, shots 23 and 56 (review D13): the viewpoint caption reads 5° N, not "5 N".  Everything else is the V16b build
(rev_v16_2356.py).  Maker's state: nothing here accepts a clip.

    rev_v17_2356.py {23|56} {--check | --still DIR --frame F | --out DIR}      (python -B)
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rev_v16_2356 as R16      # noqa: E402

OLD = "view from a point 400 km above 5 N, held still"
NEW = "view from a point 400 km above 5° N, held still"
# labels_v15 loads this file a second time, when R16.spec_file is already the wrapper below: always wrap the V16 original
base_spec_file = getattr(R16.spec_file, "v16_original", R16.spec_file)


def spec_file(n: int) -> Path:
    s = json.loads(base_spec_file(n).read_text(encoding="utf-8"))
    assert s["viewcap"]["text"] == OLD, s["viewcap"]["text"]
    s["viewcap"]["text"] = NEW
    p = HERE / "specs/v17" / f"shot-{n:02d}.json"
    text = json.dumps(s, indent=1, ensure_ascii=False) + "\n"
    if not p.exists() or p.read_text(encoding="utf-8") != text:
        p.write_text(text, encoding="utf-8")
    return p


spec_file.v16_original = base_spec_file


def main(argv) -> int:
    R16.SPECS = HERE / "specs/v16"          # the V16 spec is rewritten unchanged; the V17 one goes beside the other V17 specs
    R16.spec_file = spec_file
    R16.LS.VIEW_CAPTION = NEW
    if argv[0] == "drive":                  # called back by labels_v15 with the dropped credit lines filtered out
        return R16.drive(argv[1:])
    n = int(argv[0])
    if "--out" in argv:
        R16.L15.DRIVER[n] = (Path(__file__).resolve(), ["drive", str(n), "--out"])
        sys.argv = [str(HERE / "labels_v15.py"), str(n), argv[argv.index("--out") + 1]]
        R16.L15.SPECS = HERE / "specs/v17"
        R16.L15.main()
        return 0
    return R16.drive(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
