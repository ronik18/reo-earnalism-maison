#!/usr/bin/env python3
"""Version 9, lane A (master folder v24): composite shot 05.  The chain that built the clip in use runs unchanged
(master-v22a/comp.py with rd4_fix.py's push, read only); only the last step's label differs.  Maker's code.

05 (W8-03)  "only the ground": 60 px (was 46), on an opaque pill with an edge (was 80 per cent), in from frame 60 over
            6 frames (was 68 over 8), so it is whole by 0:36.  Words and centre stay.

    shot05.py --label BASE OUT        the label step alone, on an already built base
    shot05.py                         base and label, into media/composite-master-v24a/   (python -B, EAV_SCRATCH set)
    shot05.py --stills DIR F ...      the finished frames as PNG, from the built clip
"""
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(E / "master-v22a"))
import comp                        # noqa: E402  (read only)
import rd4_fix                     # noqa: E402  (read only)

FIRST, RAMP, FS, BASELINE = 60, 6, 60, 740
OUT = E / "media/composite-master-v24a"


def label_module(load):
    def loaded(name, path):
        R = load(name, path)
        if name != "rev_v18_labels_ro":
            return R
        under = R.layer_text

        def layer_text(lines, fs, colour, weight="Regular", halo=0, plate=False):
            if [ln[0] for ln in lines] != ["only the ground"]:
                return under(lines, fs, colour, weight, halo, plate)
            im = R.Image.new("RGBA", (R.W, R.H), (0, 0, 0, 0))
            d = R.ImageDraw.Draw(im)
            f = R.font(fs, weight)
            (s, x, y, _), = lines
            b = d.textbbox((x, y), s, font=f, anchor="ms")
            d.rounded_rectangle((b[0] - 28, b[1] - 18, b[2] + 28, b[3] + 16), radius=14, fill=(16, 24, 34, 255),
                                outline=(106, 115, 131, 255), width=2)
            d.text((x, y), s, font=f, fill="#FFFFFF", anchor="ms")
            return im
        R.layer_text = layer_text
        R.SHOTS = {5: [R.timed([("only the ground", 960, BASELINE, "centre")], FIRST, RAMP, FS, colour="#FFFFFF", plate=True)]}
        return R
    return loaded


def main(argv):
    comp.OUT = OUT
    comp.SPECS = HERE / "specs/comp"
    comp.load_by_path = label_module(comp.load_by_path)
    comp.SPECS.mkdir(parents=True, exist_ok=True)
    rd4_fix.main(5)
    p = OUT / "shot-05.manifest.json"
    man = json.loads(p.read_text(encoding="utf-8"))
    man["v24a_wrapper"] = {"path": str(Path(__file__).resolve().relative_to(comp.ROOT)), "sha256": comp.sha(__file__),
                           "label": {"first": FIRST, "ramp": RAMP, "font_px": FS, "baseline": BASELINE},
                           "state": "maker's build; not accepted"}
    p.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
