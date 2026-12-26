#!/usr/bin/env python3
"""Records in inputs/picture-fixes.json what has been built and what an independent review accepted. It decides nothing.

    apply_verdicts.py pending [FOLDER ...]    the re-built clips in media become pending rows (no verdict); the folders are
                                              NEW unless named (another maker's clips: name their media folders)
    apply_verdicts.py accept REVIEW.md ...    a clip moves to the rows only when a table row of the review names its shot in
                                              the first cell, holds its full sha256 and has a cell that says exactly
                                              'ACCEPT AS CLIP'; the review must name its reviewer on a 'Reviewer:' line. A 'SEND BACK' of the
                                              same shot and sha256 in any of the reviews given wins over every accept. A
                                              'SEND BACK' with no sha256 holds the whole shot, an already accepted row included
(run with python -B)
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

V = Path(__file__).resolve().parent
E = V.parent
REPO = E.parents[2]
INPUT = V / "inputs/picture-fixes.json"
NEW = tuple(f"{kind}-master-v23{lane}" for kind in ("composite", "diagram") for lane in "abcd")
KEYS = ("shot", "folder", "file", "sha256", "bytes", "frames")


def built(folders=NEW):
    """Every clip of the named folders; shot-NN.mov or shot-NN-finished.mp4."""
    out = []
    for folder in folders:
        for clip in sorted((E / "media" / folder).glob("shot-*")):
            if clip.suffix not in (".mov", ".mp4"):
                continue
            n = int(clip.name[5:7])
            # every frame is decoded: a packet count once passed a clip that most frames of would not decode (24 December 2026)
            frames = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_frames", "-show_entries",
                                     "stream=nb_read_frames", "-of", "csv=p=0", str(clip)], capture_output=True, text=True, check=True)
            if frames.stderr.strip():
                sys.exit(f"REFUSED: {folder}/{clip.name} does not decode cleanly: {frames.stderr.strip()[:200]}")
            out.append({"shot": n, "folder": folder, "file": clip.name, "sha256": hashlib.sha256(clip.read_bytes()).hexdigest(),
                        "bytes": clip.stat().st_size, "frames": int(frames.stdout.strip().strip(","))})
    return out


def verdicts(text):
    """(accepted, sent back) pairs of one review's table rows: the shot in the first cell, a full sha256 and a cell that
    says exactly the verdict; a sentence never counts. A SEND BACK row with no sha256 sends back (shot, None)."""
    out, sent = set(), set()
    for ln in text.splitlines():
        if not ln.strip().startswith("|"):
            continue
        cells = [c.strip().strip("*`").strip() for c in ln.strip().strip("|").split("|")]
        if not re.fullmatch(r"\d{1,2}", cells[0]):
            continue
        pairs = {(int(cells[0]), h) for h in re.findall(r"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])", " ".join(cells))}
        if "SEND BACK" in cells:
            sent |= pairs or {(int(cells[0]), None)}
        elif "ACCEPT AS CLIP" in cells:
            out |= pairs
    return out - sent, sent


def accepted(text):
    return verdicts(text)[0]


def decide(texts):
    """(ok per review, every pair any review sends back): a SEND BACK in one report outlasts an ACCEPT in another."""
    both = [verdicts(t) for t in texts]
    sent = set().union(*(s for _, s in both)) if both else set()
    unhashed = {n for n, h in sent if h is None}
    return [{(n, h) for n, h in ok - sent if n not in unhashed} for ok, _ in both], sent


def held(rows, sent):
    """Accepted rows these reviews put in doubt: the clip itself sent back, or its shot sent back with no sha256 to say which."""
    return sorted(n for n, r in rows.items() if (n, r["sha256"]) in sent or (n, None) in sent)


def reviewer(text):
    m = re.search(r"^\W*Reviewer\W*:\s*(.+)$", text, re.M)
    return m.group(1).strip().strip("*").strip() if m else None


def main():
    d = json.loads(INPUT.read_text())
    if sys.argv[1] == "pending":
        new = {r["shot"]: r for r in built(sys.argv[2:] or NEW)}
        d["pending"] = sorted([r for r in d["pending"] if r["shot"] not in new] + list(new.values()), key=lambda r: r["shot"])
    else:
        rows = {r["shot"]: r for r in d["rows"]}
        fix = V / "inputs/fix-clips.json"
        known = {r["shot"]: r for r in json.loads(fix.read_text())["rows"]}
        known.update(rows)
        reviews = [Path(path).resolve() for path in sys.argv[2:]]
        texts = [r.read_text() for r in reviews]
        allowed, sent = decide(texts)
        bad = held(rows, sent)
        if bad:
            sys.exit(f"REFUSED: rows already accepted are sent back by these reviews, nothing written: shots {bad}")
        for review, text, ok in zip(reviews, texts, allowed):
            rel = str(review.relative_to(REPO))
            by = reviewer(text)
            if not by:
                sys.exit(f"REFUSED: {rel} names no reviewer on a 'Reviewer:' line")
            said = lambda r: (r["shot"], r["sha256"]) in ok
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
