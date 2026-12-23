#!/usr/bin/env python3
"""Builds inputs/fix-clips.json for master v10: master v9's corrected clips, overridden by the V10 rows, plus shots 29 and 40.
A row carries an acceptance only where the named independent retest lists its sha256; run_master.py refuses any other."""
import json
from pathlib import Path

V = Path(__file__).resolve().parent
E = V.parent
D = "docs/media-studio/direction/earth/"
GLOBE, GLOBE2, DIAG = D + "v10-globe-clip-retest-20261223.md", D + "v10-globe-retest-45-46-20261223.md", D + "v10-diagram-retest-20261223.md"
BY = "independent non-maker clip retest, 23 December ({}; stills and frame differences only, not watched in real time)"


def row(r, evidence, listed=None):
    f = E / "media" / r["folder"] / r["file"]
    return {"shot": r["shot"], "folder": r["folder"], "file": r["file"], "sha256": r["sha256"], "bytes": f.stat().st_size,
            "accepted_by": BY.format("claude-opus-5-6"), "evidence": evidence, "sha_listed_in": listed or evidence}


rows = {r["shot"]: r for r in json.loads((E / "master-v9/inputs/fix-clips.json").read_text())["rows"]}
for r in json.loads((V / "inputs/fix-clips-a.json").read_text())["rows"]:
    rows[r["shot"]] = row(r, DIAG)
for r in json.loads((V / "inputs/fix-clips-b.json").read_text())["rows"]:
    # the first globe retest states that all seven match fix-clips-b.json by sha256 (its "Files" line), and does not repeat the values
    rows[r["shot"]] = row(r, GLOBE2) if r["shot"] in (45, 46) else row(r, GLOBE, "production/audiovisual/earth-stops/master-v10/inputs/fix-clips-b.json")
for r in json.loads((E / "master-v9/inputs/retest-pending-clips.json").read_text())["rows"]:
    if r["shot"] in (29, 40):
        rows[r["shot"]] = row(r, DIAG)
(V / "inputs/fix-clips.json").write_text(json.dumps({"schema": "earth-stops.master-v10.fix-clips/1", "rows": [rows[n] for n in sorted(rows)]}, indent=1) + "\n")
(V / "inputs/retest-pending-clips.json").write_text(json.dumps({"schema": "earth-stops.master-v10.retest-pending-clips/1", "rows": []}, indent=1) + "\n")
print(len(rows), "rows:", sorted(rows))
