#!/usr/bin/env python3
"""Write inputs/picture-fixes.json: one pending row per clip of this lane that exists (no row is accepted by its maker)."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import lib as L  # noqa: E402

rows = []
for m in sorted(L.MEDIA.glob("shot-*.manifest.json")):
    d = json.loads(m.read_text(encoding="utf-8"))
    clip = L.MEDIA / Path(d["clip"]).name
    if L.sha(clip) != d["clip_sha256"]:
        raise SystemExit(f"REFUSED: {clip.name} is not the file of its manifest")
    rows.append({"shot": d["shot"], "folder": L.MEDIA.name, "file": clip.name, "sha256": d["clip_sha256"],
                 "bytes": clip.stat().st_size, "frames": d["frames"]})
out = L.HERE / "inputs" / "picture-fixes.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps({"schema": "earth-stops.master-v21b.picture-fixes/1",
                           "status": "maker's builds only (lane b); no row is accepted until an independent review says so",
                           "rows": [], "pending": rows}, indent=1) + "\n", encoding="utf-8")
print([r["shot"] for r in rows])
