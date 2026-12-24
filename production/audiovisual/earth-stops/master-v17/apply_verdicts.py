#!/usr/bin/env python3
"""Records in inputs/picture-fixes.json what has been built and what an independent review accepted. It decides nothing.

    apply_verdicts.py pending                 the re-built clips in media become pending rows (no verdict)
    apply_verdicts.py accept REVIEW.md ...    a clip whose full sha256 stands on a line of the review with 'ACCEPT AS CLIP'
                                              moves to the rows, citing that review; everything else stays as it is
(run with python -B)
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

V = Path(__file__).resolve().parent
E = V.parent
REPO = E.parents[2]
INPUT = V / "inputs/picture-fixes.json"
NEW = ("composite-master-v17", "diagram-master-v17")
KEYS = ("shot", "folder", "file", "sha256", "bytes", "frames")


def built():
    """Every clip of the V17 folders; shot-NN.mov or shot-NN-finished.mp4."""
    out = []
    for folder in NEW:
        for clip in sorted((E / "media" / folder).glob("shot-*")):
            if clip.suffix not in (".mov", ".mp4"):
                continue
            n = int(clip.name[5:7])
            frames = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                                     "stream=nb_read_packets", "-of", "csv=p=0", str(clip)], capture_output=True, text=True, check=True)
            out.append({"shot": n, "folder": folder, "file": clip.name, "sha256": hashlib.sha256(clip.read_bytes()).hexdigest(),
                        "bytes": clip.stat().st_size, "frames": int(frames.stdout.strip().strip(","))})
    return out


def main():
    d = json.loads(INPUT.read_text())
    if sys.argv[1] == "pending":
        new = {r["shot"]: r for r in built()}
        d["pending"] = sorted([r for r in d["pending"] if r["shot"] not in new] + list(new.values()), key=lambda r: r["shot"])
    else:
        rows = {r["shot"]: r for r in d["rows"]}
        fix = V / "inputs/fix-clips.json"
        known = {r["shot"]: r for r in json.loads(fix.read_text())["rows"]}
        known.update(rows)
        for path in sys.argv[2:]:
            review = Path(path).resolve()
            rel = str(review.relative_to(REPO))
            ok = [ln for ln in review.read_text().splitlines() if "ACCEPT AS CLIP" in ln]
            said = lambda r: any(r["sha256"] in ln and ln.lstrip("| ").split("|")[0].strip() in (str(r["shot"]), f"{r['shot']:02d}") for ln in ok)
            by = "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)"
            waiting = {r["shot"] for r in d["pending"]}
            took = {r["shot"]: r for r in d["pending"] if said(r)}
            old = {n: r for n, r in known.items() if n not in waiting and said(r)}
            for n, r in {**old, **took}.items():
                rows[n] = dict({k: r[k] for k in KEYS if k in r}, accepted_by=by, evidence=rel, sha_listed_in=rel)
            d["pending"] = [r for r in d["pending"] if r["shot"] not in took]
            print(f"{rel}: {len(took)} pending clips accepted {sorted(took)}; {len(old)} rows now cite it {sorted(old)}")
        d["rows"] = [rows[n] for n in sorted(rows)]
    INPUT.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    print("rows", len(d["rows"]), "pending", [r["shot"] for r in d["pending"]])


if __name__ == "__main__":
    main()
