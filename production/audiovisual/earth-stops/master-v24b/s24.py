#!/usr/bin/env python3
"""Version 9, lane B, shot 24 (W8-12). The chain of master-v23b/s24.py (not edited): the same NASA photograph, window,
drift and words; the required photograph caption is as it was (cap 40 px). Changed: the three lines inside the schematic
inset are set at cap 38 px (were 32), and the inset is a little wider and taller to hold them.

    s24.py --check | --still DIR --frame F.. | --out DIR --frames-dir SCRATCH      (python -B)
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C                                                  # noqa: E402
import importlib.util                                               # noqa: E402
_spec = importlib.util.spec_from_file_location("s24_v23b", HERE.parent / "master-v23b/s24.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

CAP = 38
INSET = {"box": [110, 118, 838, 444], "heading_baseline": 180, "sets_xy": [330, 286], "year_xy": [430, 390]}
CLOCK_XY, GLOBE_XY = [330, 326], [134, 222]


def main(argv):
    base = json.loads(S.BASE.read_text(encoding="utf-8"))
    base["inset"].update(INSET)
    base["inset"]["clock"]["xy"] = CLOCK_XY
    base["inset"]["globe"]["xy"] = GLOBE_XY
    base["notes"] = base["notes"] + [f"Version 9 (W8-12): the inset's lettering at cap {CAP} px; photograph and caption unchanged."]
    (HERE / "specs").mkdir(exist_ok=True)
    S.BASE = HERE / "specs/base-24.json"
    S.BASE.write_text(json.dumps(base, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    S.SPEC = HERE / "specs/shot-24.json"
    S.M.P.CAP["credit"] = CAP
    S.M.P.font.cache_clear()
    rc = S.main(argv)
    if not rc and "--out" in argv:
        C.stamp(Path(argv[argv.index("--out") + 1]).resolve() / "shot-24.manifest.json", __file__,
                f"W8-12: the inset's lettering at cap {CAP} px; photograph and caption unchanged")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
