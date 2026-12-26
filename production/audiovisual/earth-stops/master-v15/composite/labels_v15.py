#!/usr/bin/env python3
"""V15: take the voluntary on-screen labels off the composite shots (owner, 24 December 2026, section BW; release-pack rule 8).
Layout, pictures, cues and every other word are unchanged: each shot is built by the driver that built the clip in use, and one
filter at the single drawing call drops the listed lines of the standing credit unit, so the lines that stay do not move.
Maker's state: nothing here accepts a clip. No engine, spec or credit rule under docs/ is edited, and specs a driver writes are
redirected into this folder.

    labels_v15.py SHOT OUTDIR      (run with python -B)

KEPT ON PURPOSE (not in the tables below):
  1, 2, 37, 53, 61, 64  'rendered from satellite data, not a live view or a photograph': photo-real globes tagged 'Today' (shot 2 is
                        tagged 'Today' until the ground stops); without it a render would read as a photograph of today's Earth
  31, 59                'rendered from satellite data, not a photograph': contract v7 scenes es06 and es13 require the words
  18, 27                'night side lightened': contract v7 scenes es04 and es05 require the plate credit
  26, 27, 40            'composite built from satellite data, not a live view' and 'today's lights, for place only': contract es05/es06
  29                    takes the same contract label in place of the merged 'rendered and composited ... or a photograph' line
  7                     not rebuilt here: the clip in use (07 E+) was received as a finished file and its render inputs are not held
"""
import hashlib
import importlib.util
import json
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
COMP = ROOT / "docs/media-studio/render/composite"
sys.path[:0] = [str(COMP), str(COMP.parent / "vector"), str(HERE)]
SPECS = HERE / "specs/labels"

B4 = ["rendered from", "satellite data,", "not a live view", "or a photograph"]
B2 = ["rendered from satellite data,", "not a live view or a photograph"]
B3 = ["rendered from satellite", "data, not a live view", "or a photograph"]
HELD = ["cloud map held", "fixed: weather", "not animated"]
ICEA = ["sea ice added from a", "separate composite"]
ICEB = ["sea ice added from", "a separate composite"]
NIGHT = ["night side lightened"]
DROP = {
    1: HELD, 2: ["cloud drift:", "time-lapse", "illustration,", "not a model"], 3: B4,
    4: ["rendered from satellite data, not a live view or a photograph", "cloud drift and slow fade: time-lapse illustration, not a model"],
    5: ["rendered", "from satellite", "data, not a live", "view or a photograph"],
    8: B3, 13: B2 + ["cloud drift: time-lapse", "illustration, not a model"], 15: B4, 16: B4, 18: B2, 19: B4 + NIGHT, 23: B2,
    26: NIGHT, 29: NIGHT, 36: ICEA + B2, 40: NIGHT, 42: ICEA + B2, 43: ICEB + B2, 45: ICEB + B2, 46: ICEB + B2, 49: B3, 50: B3, 54: B3,
    56: B2, 57: ICEB + B4, 59: HELD,
}
REPLACE = {29: {"rendered and composited from satellite data,": "composite built from satellite data,",
                "not a live view or a photograph": "not a live view"}}
# shot -> (driver file, arguments before the output folder)
DRIVER = {1: ("rev_v11_wm.py", ["1", "--out"]), 2: ("openend2.py", ["2", "--out-review"]), 3: ("rev_v11.py", ["3", "--out"]),
          4: ("openend2.py", ["4", "--out-review"]), 5: ("moving.py", ["5", "--out"]), 8: (HERE / "rev_v15_08.py", ["--out"]),
          13: ("../v14", ["13", "--out"]), 15: ("pkgc.py", ["15", "--out"]), 16: ("rev_v11.py", ["16", "--out"]),
          18: ("rev8.py", ["18", "--out"]), 19: ("rev9_19.py", ["--out"]), 23: ("limbshots.py", ["23", "--out"]),
          26: (HERE / "rev_v15_night.py", ["26", "--out"]), 29: (HERE / "rev_v15_night.py", ["29", "--out"]),
          36: ("rev_v11.py", ["36", "--out"]), 40: (HERE / "rev_v15_night.py", ["40", "--out"]), 42: ("rev_v11.py", ["42", "--out"]),
          43: ("../v14", ["43", "--out"]), 45: ("rev_v11.py", ["45", "--out"]), 46: ("rev_v11.py", ["46", "--out"]),
          49: ("rev_v11_wm.py", ["49", "--out"]), 50: ("../v14", ["50", "--out"]), 54: ("rev8.py", ["54", "--out"]),
          56: ("rev_v11.py", ["56", "--out"]), 57: ("rev_v11.py", ["57", "--out"]), 59: ("rev_v11.py", ["59", "--out"])}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    n, out = int(sys.argv[1]), Path(sys.argv[2]).resolve()
    drop, swap, hits = set(DROP[n]), REPLACE.get(n, {}), {}
    import pictures as P
    draw = P.Layer.draw

    def filtered(self, p):
        if p.get("k") == "text" and p.get("unit"):
            s = p.get("shown")
            if s in drop:
                if p["alpha"] > 0.003:
                    hits[s] = hits.get(s, 0) + 1
                return None
            if s in swap:
                hits[s] = hits.get(s, 0) + 1
                p = dict(p, shown=swap[s])
        return draw(self, p)

    P.Layer.draw = filtered
    import composite as C
    plate_path = C.plate_path

    def held_plate(q):
        """A spec may name a render by a path in a scratch folder that no longer holds it: the same file, matched by its recorded
        sha256, is read from the title's stored plates."""
        f = plate_path(q)
        if not f.exists() and q.get("sha256"):
            for g in sorted((ROOT / "production/audiovisual/earth-stops/media").glob("plates*/" + f.name)):
                if sha(g) == q["sha256"]:
                    return g
        return f

    C.plate_path = held_plate
    import moving as V
    panels = V.panels

    def no_empty_panel(spec, t):
        rows = panels(spec, t)
        lines = (spec.get("unit") or {}).get("lines") or []
        if lines and all(x in drop for x in lines):
            rows = [r for r in rows if r[0] != "unit"]
        return rows

    V.panels = no_empty_panel
    SPECS.mkdir(parents=True, exist_ok=True)
    import rev_v11 as R11
    R11.OUTSPECS = SPECS
    driver, args = DRIVER[n]
    if driver == "../v14":
        s = importlib.util.spec_from_file_location("rev_v14", ROOT / "production/audiovisual/earth-stops/master-v14/composite/rev_v14.py")
        M = importlib.util.module_from_spec(s)
        s.loader.exec_module(M)
        M.SPECS = R11.OUTSPECS = SPECS
        path = Path(M.__file__)
    else:
        path = driver if isinstance(driver, Path) else COMP / driver
    if n == 19:                                   # the held picture is shot 18's last frame: it must be the new shot 18
        import rev8
        rev8.CLIPS = str(out.relative_to(ROOT))
        if not (out / "shot-18.mov").exists():
            sys.exit("labels_v15: build shot 18 first")
    sys.argv = [str(path), *args, str(out)]
    out.mkdir(parents=True, exist_ok=True)
    if driver == "../v14":
        rc = M.main(sys.argv[1:])
    else:
        try:
            runpy.run_path(str(path), run_name="__main__")
            rc = 0
        except SystemExit as e:
            rc = e.code
    if rc:
        sys.exit(rc)
    missed = [x for x in (drop | set(swap)) if x not in hits]
    if missed:
        sys.exit(f"labels_v15: shot {n}: these lines were never drawn, so nothing was removed for them: {sorted(missed)}")
    note = {"shot": n, "removed": sorted(hits.keys() - swap.keys()), "replaced": {k: swap[k] for k in hits if k in swap},
            "driver": str(path.relative_to(ROOT)), "wrapper_sha256": sha(__file__), "state": "maker's state, not accepted"}
    (out / f"shot-{n:02d}.labels.json").write_text(json.dumps(note, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
