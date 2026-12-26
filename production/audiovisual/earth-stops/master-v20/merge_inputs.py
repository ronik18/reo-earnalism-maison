#!/usr/bin/env python3
"""Builds inputs/fix-clips.json and inputs/retest-pending-clips.json for master v20: master v10's accepted rows, shots 07 and 08
as ordinary rows, then inputs/picture-fixes.json over them.  run_master.py calls merge() every time, so the two files are never
stale.  There is no shots-06-08 list in v11 or v15: in v10 that list beat fix-clips.json and put the old shot 06 in the master."""
import json
from pathlib import Path

V = Path(__file__).resolve().parent
E = V.parent
SHOT06 = "c717c9f4ad8be7a8094ddc8bae80be270f0be14ce135694f1ec46363699d8831"
STORED = {7: ("composite-master-v7-row07", "shot-07.mov"), 8: ("composite-master-v7-row08", "shot-08.mov")}   # read only


def merge():
    rows = {r["shot"]: r for r in json.loads((E / "master-v10/inputs/fix-clips.json").read_text())["rows"]}
    if rows[6]["sha256"] != SHOT06:
        raise SystemExit("REFUSED: master v10's fix row of shot 06 is not the accepted clip c717c9f4")
    rows[6] = dict(rows[6], replaces={"sha256": "fffd1c9ea7d1e42dbf806ba2d828f4d09228e303e8fb8625aa7b4bda4498b51a"})
    for r in json.loads((E / "master-v10/inputs/shots-06-08.json").read_text())["rows"]:
        if r["shot"] in STORED:
            folder, name = STORED[r["shot"]]
            rows[r["shot"]] = {"shot": r["shot"], "folder": folder, "file": name, "sha256": r["sha256"], "bytes": r["bytes"],
                               "frames": r["frames"], "accepted_by": r["accepted_by"], "evidence": r["evidence"],
                               "sha_listed_in": r["evidence"]}
    p = json.loads((V / "inputs/picture-fixes.json").read_text())
    for r in p["rows"]:
        old = rows.get(r["shot"])
        rows[r["shot"]] = dict(r, **({"replaces": {"sha256": old["sha256"]}} if old and old["sha256"] != r["sha256"] else {}))
    waiting = {r["shot"] for r in p["pending"]}                        # a re-built shot's older accepted row no longer applies
    kept = [rows[n] for n in sorted(rows) if n not in waiting]
    for name, got in (("fix-clips", kept), ("retest-pending-clips", p["pending"])):
        (V / f"inputs/{name}.json").write_text(json.dumps({"schema": f"earth-stops.master-v20.{name}/1", "rows": got}, indent=1) + "\n")
    return kept, p


if __name__ == "__main__":
    print(len(merge()[0]), "rows")
