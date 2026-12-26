#!/usr/bin/env python3
"""Version 9, lane B, shot 23 (W8-12). The chain of master-v23b/s23.py (not edited): the same plate, move, grade, fade-up,
tag, `west`, arrow and cue times, with the inset left out. Changed: the viewpoint caption and `today's clouds, for place
only` are drawn at cap 40 px (were about 30). At that size they no longer fit between the limb glow and the caption zone, so
they stand in the black sky under the case tag.

The version 8 chain's later note-enlarging pass (rev_v19.OPS[23]) is not run: the note is set at its size from the start.

    s23.py --stills DIR F.. | --out | --check            (python -B)
"""
import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C                                                  # noqa: E402
EARTH = HERE.parent
sys.path[1:1] = [str(EARTH / "master-v15/composite"), str(EARTH / "master-v19/composite"), str(EARTH / "master-v21b"),
                 str(EARTH / "master-v22b")]
import rev_v16_2356 as R16      # noqa: E402
import rev_v19 as V19           # noqa: E402
import s2356 as S22             # noqa: E402  (its fade-up only)

OLD = "view from a point 400 km above 5 N, held still"
NEW = "view from 400 km above 5\u00b0 N, held still"
CAP = 40
VIEWCAP_Y, WEST_Y, UNIT_Y = 222, 780, 150
WORK = C.MEDIA / "work23"
R16.SPECS = HERE / "specs/v16"
_v16 = R16.spec_file


def spec_file(n: int) -> Path:
    s = json.loads(_v16(n).read_text(encoding="utf-8"))
    assert s["viewcap"]["text"] == OLD, s["viewcap"]["text"]
    s["viewcap"]["text"] = NEW
    s["viewcap"]["xy"] = [s["viewcap"]["xy"][0], VIEWCAP_Y]
    s["west"]["baseline"] = WEST_Y
    s["unit"]["xy"] = [s["unit"]["xy"][0], UNIT_Y]
    p = HERE / "specs" / f"shot-{n:02d}.json"
    text = json.dumps(s, indent=1, ensure_ascii=False) + "\n"
    if not p.exists() or p.read_text(encoding="utf-8") != text:
        p.write_text(text, encoding="utf-8")
    return p


def chain():
    """master-v23b/s23.py's patches, in this process; returns limbshots."""
    R16.spec_file = spec_file
    R16.LS.VIEW_CAPTION = NEW
    import shot23               # noqa: F401  (its import puts the limb grade on the plate)
    LS, L15 = R16.LS, R16.L15
    LS.P.CAP["credit"] = CAP
    LS.P.font.cache_clear()
    alpha = LS.alpha_at
    LS.alpha_at = lambda spec, cue, t: 0.0 if cue == spec["inset"]["cue"] else alpha(spec, cue, t)
    every, drop = LS.text_prims, set(L15.DROP[23])
    LS.text_prims = lambda spec, t, i=None: [p for p in every(spec, t, i) if not (p.get("unit") and p.get("shown") in drop)]
    R16.use_new_plate()
    return LS


def lettering_box(LS, spec) -> tuple:
    """The box round the two notes, for the fade-up that leaves lettering at its own strength."""
    bs = [LS.P.text_box(p) for p in LS.text_prims(spec, 3.0) if p["k"] == "text" and p["shown"] in (NEW, spec["unit"]["lines"][2])]
    assert len(bs) == 2, bs
    b = (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))
    return (int(b[0]) // 2 * 2 - 14, int(b[1]) // 2 * 2 - 6, int(b[2]) // 2 * 2 + 16, int(b[3]) // 2 * 2 + 8)


def main(argv) -> int:
    LS = chain()
    spec = LS.load(23)
    S22.CAPTION = lettering_box(LS, spec)
    if argv[0] == "--check":
        print(23, LS.check(spec) or "ok")
        for p in LS.text_prims(spec, 3.4):
            if p["k"] == "text" and p["alpha"] > 0.5:
                print(p["shown"], [round(v) for v in LS.P.text_box(p)])
        return 0
    stills = (Path(argv[1]).resolve(), [int(x) for x in argv[2:]]) if argv[0] == "--stills" else None
    src = WORK / "shot-23.mov"
    if not src.exists():
        LS.build(spec, WORK)
    clip = V19.Clip(src)

    def apply(planes, i):
        S22.fade_in(list(planes), i)
    V19.encode(23, clip, src, V19.R.sha(src), apply, stills, C.MEDIA,
               {"W8-12": "the two notes at cap 40 px, moved under the case tag", "V22-05": "the inset is left out",
                "P26": "first 8 frames fade up from 0.28",
                "source_note": "the source file is the rebuild made by s23.py; it is not kept",
                "driver": {"path": str(Path(__file__).resolve().relative_to(V19.ROOT)), "sha256": V19.R.sha(__file__)}})
    if not stills:
        C.stamp(C.MEDIA / "shot-23.manifest.json", __file__, "W8-12: the two notes at cap 40 px, moved under the case tag")
        shutil.rmtree(WORK)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
