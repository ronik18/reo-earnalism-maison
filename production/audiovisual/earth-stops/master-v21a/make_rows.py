#!/usr/bin/env python3
"""Pending rows for lane a's clips (row format of master-v20/inputs/picture-fixes.json).  No verdict is recorded here."""
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLIPS = HERE.parent / "media/diagram-master-v21a"
FRAMES = {2: 107, 6: 258, 7: 226, 9: 185, 17: 278, 54: 358, 55: 216}

rows = []
for shot, want in FRAMES.items():
    name = "shot-02.mov" if shot == 2 else f"shot-{shot:02d}-finished.mp4"
    p = CLIPS / name
    n = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries", "stream=nb_read_frames",
                            "-of", "csv=p=0", str(p)], capture_output=True, text=True, check=True).stdout.strip().strip(","))
    if n != want:
        raise SystemExit(f"shot {shot}: {n} frames, the edit list wants {want}")
    rows.append({"shot": shot, "folder": CLIPS.name, "file": name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                 "bytes": p.stat().st_size, "frames": n})
out = HERE / "inputs/picture-fixes.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps({"schema": "earth-stops.master-v21a.picture-fixes/1", "status": "PENDING_REVIEW",
                           "how_to_fill": ["Maker's clips, none reviewed. A row moves to rows only on an independent clip review."],
                           "rows": [], "pending": rows}, indent=1) + "\n", encoding="utf-8")
for r in rows:
    print(r["shot"], r["frames"], r["bytes"], r["sha256"])
