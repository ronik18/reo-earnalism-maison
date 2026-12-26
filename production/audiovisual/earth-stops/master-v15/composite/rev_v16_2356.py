#!/usr/bin/env python3
"""V16: shots 23 and 56 on the round 13 sunrise plate PL-7 (20 degree lens; review of master 0db88f85: R-ref-R02 BELOW).
Maker's state: nothing here accepts a clip or a plate. No engine, spec or credit rule under docs/ is edited.

    rev_v16_2356.py {23|56} {--check | --still DIR --frame F | --out DIR}      (run with python -B)
    rev_v16_2356.py {23|56} ... --old-plate       the same build on the round 12 plate, to show that nothing else moved

Built by the driver behind the V15b clips (limbshots.py, with labels_v15.py's dropped credit lines) from the V15b specs
(shots/shot-23.json; shots-v11/shot-56.json, dial and clock already 180 px down). What differs:
  - the plate, so the Sun is measured where it now stands (frame centre; the old search began right of it) and the 'west' label and
    arrow follow it, as they always have;
  - one line moves: the Sun's glare column now stands at the frame centre and crosses the old place of the viewpoint caption, so the
    caption sits lower (baseline 845, not 722), over the gap left by the two dropped credit lines; its words are unchanged, and no other
    line moves. The placement check is run without those two lines, which are never drawn;
  - shot 56 only: at the end of the push the Sun's halo, now under the inset's statements, reaches row 313, so the two statements sit a
    little higher (the first by 13 px, the second by 19 px) with their leader ends; the inset panel and globe do not move. The plate
    move (window and timing) is the V15b one in both shots;
  - the round 13 render is entered in the credit table for this process only: PL-7 has no generated stars, so no 'stars invented' line.
    Whoever accepts the plate enters its sha256 in credits.py and limbshots.py.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
COMP = ROOT / "docs/media-studio/render/composite"
sys.path[:0] = [str(COMP), str(COMP.parent / "vector"), str(HERE)]
SPECS = HERE / "specs/v16"
PLATE = "production/audiovisual/earth-stops/media/limb-round13-4k/pl07-4k-r13.png"
VIEWCAP_BASELINE = 845
RISE_A, RISE_B = 13, 19      # px, shot 56's two inset statements
BASE = {23: COMP / "shots/shot-23.json", 56: COMP / "shots-v11/shot-56.json"}

import credits as CR        # noqa: E402
import labels_v15 as L15    # noqa: E402
import limbshots as LS      # noqa: E402


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def spec_file(n: int) -> Path:
    """The V15b spec with the plate's path and sha256, the viewpoint caption's baseline and (shot 56) the statements' height changed."""
    s = json.loads(BASE[n].read_text(encoding="utf-8"))
    s["plate"].update(path=PLATE, sha256=sha(ROOT / PLATE))
    s["viewcap"]["xy"] = [s["viewcap"]["xy"][0], VIEWCAP_BASELINE]
    if n == 56:
        rise = {"A": RISE_A, "B": RISE_B}
        for lb in s["inset"]["labels"]:
            lb["xy"] = [lb["xy"][0], lb["xy"][1] - rise[lb["s"]]]
        for ld in s["inset"]["leaders"]:
            ld["to"] = [ld["to"][0], ld["to"][1] - rise[ld["s"]]]
    p = SPECS / f"shot-{n:02d}.json"
    text = json.dumps(s, indent=1) + "\n"
    if not p.exists() or p.read_text(encoding="utf-8") != text:
        p.write_text(text, encoding="utf-8")
    return p


def sun_plate(spec) -> tuple:
    """(x, y) of the Sun's disc centre in plate pixels. limbshots looks right of x 2000 only; the round 13 Sun stands at the centre."""
    key = spec["plate"]["sha256"]
    if key not in LS._SUN:
        lum = LS.X.luminance(np.asarray(LS.plate_array(spec)))
        ys, xs = np.where(lum[:, 1000:2900] >= LS.SUN_LUM)
        LS._SUN[key] = (float(xs.mean() + 1000), float(ys.mean()))
    return LS._SUN[key]


def check_drawn_words_only() -> None:
    """Placement is checked on the words that are drawn: the labels labels_v15.py drops are left out of the check, not out of the spec."""
    every, placement = LS.text_prims, LS.placement_problems

    def drawn(spec, t, i=None):
        return [p for p in every(spec, t, i) if not (p.get("unit") and p.get("shown") in L15.DROP[int(spec["shot"])])]

    def checked(spec, frames=None):
        LS.text_prims = drawn
        try:
            return placement(spec, frames)
        finally:
            LS.text_prims = every

    LS.placement_problems = checked


def use_new_plate() -> None:
    new = sha(ROOT / PLATE)
    CR.RENDER_RECORD[new] = ("PL-7", {})
    LS.PLATE_SHA = new
    LS.sun_plate = sun_plate
    LS.spec_path = spec_file
    check_drawn_words_only()


def drive(argv) -> int:
    """Run limbshots with the V15b spec (and, unless --old-plate, the new plate)."""
    n, rest = int(argv[0]), [a for a in argv[1:] if a != "--old-plate"]
    if "--old-plate" in argv:
        LS.spec_path = lambda k: BASE[int(k)]
    else:
        use_new_plate()
    return LS.main([str(n), *rest])


if __name__ == "__main__":
    argv = sys.argv[1:]
    if argv and argv[0] == "drive":                     # called back by labels_v15 with the dropped credit lines filtered out
        sys.exit(drive(argv[1:]))
    n = int(argv[0])
    if "--out" in argv:                                 # the clip: through labels_v15, which drops the voluntary labels as in V15b
        L15.DRIVER[n] = (Path(__file__).resolve(), ["drive", str(n), *(["--old-plate"] if "--old-plate" in argv else []), "--out"])
        sys.argv = [str(HERE / "labels_v15.py"), str(n), argv[argv.index("--out") + 1]]
        L15.SPECS = SPECS
        L15.main()
        sys.exit(0)
    sys.exit(drive(argv))
