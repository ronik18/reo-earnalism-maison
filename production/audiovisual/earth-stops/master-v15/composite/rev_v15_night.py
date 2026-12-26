#!/usr/bin/env python3
"""V15: the four shots that show today's city lights (26, 27, 29, 40), rebuilt on PL-9 and PL-10 re-rendered with night lights
derived from the NASA-host file instead of the Wikimedia Commons reduction (OWNER_AMENDMENTS_20261223.md section BR;
docs/media-studio/direction/earth/legal-position-20261224.md). Maker's state; nothing here accepts a clip.

    rev_v15_night.py SHOT --check | --out DIR          (run with python -B)

Each spec is the V14 clip's spec with the plate files and their sha256 changed; it is written to specs/ and read from there.
Shots 26, 27 and 40 also lose the line "rendered, not a photograph" (owner, 24 December 2026, section BW: no voluntary
not-a-photograph note; no contract row names it, and the contract's own label "composite built from satellite data, not a live
view" stays).
No engine, spec or credit rule under docs/ is edited. The new renders have no entry of their own in credits.RENDER_RECORD, so
credits.py falls back to the plate id's record, which states the same facts for PL-9 and PL-10 (night side lightened; lights caption)."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
COMP = REPO / "docs/media-studio/render/composite"
PLATES = HERE.parents[1] / "media/plates-v15-nasa-night"
SPECS = HERE / "specs"
ORIGINAL = {26: COMP / "shots/shot-26.json", 27: COMP / "shots/shot-27.json", 29: COMP / "shots/shot-29.json",
            40: COMP / "shots-v7/v9/shot-40.json"}
sys.path.insert(0, str(COMP))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


VOLUNTARY = "rendered, not a photograph"


def drop_voluntary(spec):
    if VOLUNTARY in spec.get("unit", {}).get("lines", []):   # package B (26, 27): a list of lines with gaps after given indexes
        unit = spec["unit"]
        at = unit["lines"].index(VOLUNTARY)
        del unit["lines"][at]
        unit["gap_after"] = [g - 1 if g >= at else g for g in unit["gap_after"]]
    else:                                           # shot 40: lines with a slot each
        unit = [e for e in spec["elements"] if e.get("type") == "unitx"][0]
        gone = [ln for ln in unit["lines"] if ln["text"] == VOLUNTARY]
        assert len(gone) == 1, "rev_v15_night: the voluntary line is not where this driver expects it"
        unit["lines"].remove(gone[0])
        for ln in unit["lines"]:
            if ln["slot"] > gone[0]["slot"]:
                ln["slot"] -= 1.0


def write_spec(n):
    spec = json.loads(ORIGINAL[n].read_text(encoding="utf-8"))
    for plate in spec.get("plates") if n == 29 else [spec["plate"]]:
        base = {"PL-9": "pl-09", "PL-10": "pl-10"}[plate["id"]]
        one, four = PLATES / f"{base}_0001.png", PLATES / f"{base}.png"
        if n == 29:
            plate["sha256"] = sha(one)
        else:
            plate.update(path=str(four.relative_to(REPO)), sha256=sha(four), sha1080_file=str(one.relative_to(REPO)), sha1080_sha256=sha(one))
    if n != 29:
        drop_voluntary(spec)
    SPECS.mkdir(exist_ok=True)
    (SPECS / f"shot-{n:02d}.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    n, mode = int(sys.argv[1]), sys.argv[2:]
    write_spec(n)
    if n == 29:                                     # rev_v9_29's cross-dissolve, reading the V15 plates and the V15 spec
        import composite as C
        C.SHOTS = SPECS
        script = COMP / "rev_v9_29.py"
        old = 'PLATES = C.ROOT / "production/audiovisual/earth-stops/media/plates-1080-round8g"'
        code = script.read_text(encoding="utf-8")
        if code.count(old) != 1:
            sys.exit("rev_v15_night: rev_v9_29.py no longer has the plate line this driver replaces")
        sys.argv = [str(script), *mode]
        exec(compile(code.replace(old, f"PLATES = Path({str(PLATES)!r})"), str(script), "exec"),
             {"__name__": "__main__", "__file__": str(script)})
        return 0
    import credits as CR
    every = CR.required_lines
    CR.required_lines = lambda spec: [r for r in every(spec) if r != VOLUNTARY]
    if n == 40:                                     # as rev_v9_40: pkge with shot 26's literal disclosure lines
        import pkge as E
        CR.LITERAL_LABEL_SHOTS = CR.LITERAL_LABEL_SHOTS | {40}
        E.B.spec_path = lambda k, variant=None: SPECS / f"shot-{k:02d}.json"
        spec = E.load(40)
        E.band_for(spec)
        if mode == ["--check"]:
            errors = E.check(spec)
            print(errors or "ok")
            return 1 if errors else 0
        m = E.build(spec, Path(mode[1]))
        print(m["clip"], m["clip_sha256"])
        return 0
    import pkgb as B
    B.spec_path = lambda k, variant=None: SPECS / f"shot-{k:02d}.json"
    return B.main([str(n), *mode])


if __name__ == "__main__":
    sys.exit(main())
