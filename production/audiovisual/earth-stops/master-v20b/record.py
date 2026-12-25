#!/usr/bin/env python3
"""Maker b's built clips as `pending` rows of inputs/picture-fixes.json (the V19 row format).  No verdict is recorded or implied.

Only a clip whose manifest is written and names the file's own sha256 is listed; each is decoded frame by frame
and its frame count is checked against the EDL master v19 plays.    (run with python -B)
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
FOLDERS = ("diagram-master-v20b", "composite-master-v20b")


def frames(clip):
    """Every frame is decoded (apply_verdicts.py's rule)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_frames", "-show_entries", "stream=nb_read_frames",
                        "-of", "csv=p=0", str(clip)], capture_output=True, text=True, check=True)
    if r.stderr.strip():
        sys.exit(f"REFUSED: {clip.name} does not decode cleanly: {r.stderr.strip()[:200]}")
    return int(r.stdout.strip().strip(","))


def main():
    edl = {s["shot"]: s for s in json.loads((EARTH / "master-v19/edl/edl-v19-master.json").read_text())["shots"]}
    pending = []
    for man in sorted(p for f in FOLDERS for p in (EARTH / "media" / f).glob("shot-*.manifest.json")):
        m = json.loads(man.read_text())
        clip = man.parent / m["clip"]
        sha = hashlib.sha256(clip.read_bytes()).hexdigest()
        if sha != m["clip_sha256"]:
            continue
        old = EARTH / "media" / Path(*Path(edl[m["shot"]]["source"]["path"]).parts[-2:])
        n, was = frames(clip), frames(old)
        if not n == m["frames"] == was:
            sys.exit(f"REFUSED: shot {m['shot']}: {n} frames, manifest {m['frames']}, replaced clip {was}")
        pending.append({"shot": m["shot"], "folder": man.parent.name, "file": clip.name, "sha256": sha,
                        "bytes": clip.stat().st_size, "frames": n})
    out = HERE / "inputs/picture-fixes.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({
        "schema": "earth-stops.master-v19.picture-fixes/1", "status": "PENDING",
        "how_to_fill": ["Maker b's builds only. A row moves to `rows` when an independent review accepts its sha256 "
                        "(master-v19/apply_verdicts.py's rule); the maker records no verdict."],
        "rows": [], "pending": sorted(pending, key=lambda r: r["shot"])}, indent=1) + "\n")
    print([r["shot"] for r in pending])


if __name__ == "__main__":
    main()
