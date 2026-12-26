#!/usr/bin/env python3
"""Shot 19, V16 (full-master review 0db88f85ca8a, finding V15F-01, contract row R-D4). Maker's state: nothing here accepts a clip.

rev9_19.py draws the section, its arrows and a dark panel over the planet; at that size the inset covered more than half of the
disc. This driver runs the same code with a smaller section (spec specs/v16/shot-19.json), panel and arrow radius about the same
centre. rev9_19.py, rev8.py and their specs are not edited.

    rev_v16_19.py --check | --stills DIR --frame F.. | --out DIR     (python -B)
    rev_v16_19.py --release DIR --clip18 FILE    the clip for the film: as --out, through labels_v15.py so the voluntary labels stay
                                                 off as in the clip it replaces
"""
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "docs/media-studio/render/composite"))

import rev8 as R       # noqa: E402
import rev9_19 as V    # noqa: E402

PANEL_BOX = (240, 268, 810, 770)
ARROW_R = 258
SPECS = HERE / "specs/v16"


def main(argv):
    V.PANEL_BOX, V.ARROW_R = PANEL_BOX, ARROW_R
    V.install()
    R.SPECS = SPECS
    R.ARROW_OVERRIDE = ARROW_R
    base_note = R.note

    def note(out, n, clip):
        base_note(out, n, clip)
        p = out / f"shot-{n:02d}.record.json"
        p.write_text(p.read_text().replace('"driver_sha256"', '"v16_driver_sha256": "%s",\n "driver_sha256"' % R.sha(__file__))
                     .replace("docs/media-studio/direction/earth/fv1-full-master-review-b74621fb40b5.md",
                              "docs/media-studio/direction/earth/full-master-review-0db88f85ca8a-20261224.md"))
    R.note = note
    src = Path(R.__file__).read_text()
    assert src.count("L.ARROW_R = 397") == 1
    code = src[src.index("def main("):src.index('if __name__ == "__main__":')].replace("L.ARROW_R = 397", f"L.ARROW_R = {ARROW_R}")
    exec(compile(code, R.__file__, "exec"), R.__dict__)
    return R.__dict__["main"](["19"] + argv)


def release(out, clip18):
    """labels_v15.py's wrapper with this driver for shot 19.  It takes the held picture from OUT/shot-18.mov, so the accepted shot 18
    is put there for the run and removed again."""
    sys.path.insert(0, str(HERE))
    import labels_v15 as L
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    held = out / "shot-18.mov"
    if held.exists():
        sys.exit(f"{held} exists: not overwritten")
    shutil.copyfile(clip18, held)
    try:
        L.DRIVER[19] = (Path(__file__).resolve(), ["--out"])
        sys.argv = [L.__file__, "19", str(out)]
        L.main()
    finally:
        held.unlink()
    # the record names files by repository path, never by a machine path
    for p in out.glob("shot-19*.json"):
        p.write_text(p.read_text(encoding="utf-8").replace(str(ROOT) + "/", ""), encoding="utf-8")
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--release"]:
        assert sys.argv[3] == "--clip18"
        sys.exit(release(sys.argv[2], sys.argv[4]))
    sys.exit(main(sys.argv[1:]))
