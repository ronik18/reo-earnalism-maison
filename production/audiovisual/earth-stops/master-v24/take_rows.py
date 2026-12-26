#!/usr/bin/env python3
"""Brings the picture rows of lanes v24a, v24b, v24c and v24d into master-v24/inputs/picture-fixes.json.  It accepts nothing.

    take_rows.py --check     verify the lanes' rows and print what would change; writes nothing
    take_rows.py             verify and write; safe to run again after a lane hands off more (run with python -B)
    take_rows.py --require [--edl FILE]
                             writes nothing; refuses unless every shot a lane hands off is the clip in use (and, with
                             --edl, the clip the edit list reads), or inputs/lane-dispositions.json says why not; and unless
                             every shot no lane hands off is still the clip version 8 used
    --lane a=FILE  --into FILE    other input and output files (for tests)

All or nothing: any problem refuses the whole step.  Refused: a shot listed twice (in one lane or across lanes); a clip
that is missing, or whose size or sha256 differs from its row; a folder outside the lane's own two; a folder whose
.media.json does not list that sha256; frames that differ from timing v7 or from what every-frame decoding reads.
A lane's `pending` row becomes a pending row here (no verdict); its `rows` entry stays accepted only with its verdict
fields.  A row already accepted here with the same sha256 stays accepted.  Pending rows taken earlier from a lane and no
longer listed by it are dropped.  Needs ffprobe."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
V = Path(__file__).resolve().parent
E = V.parent
sys.path.insert(0, str(V))
import joins  # noqa: E402

KEYS = ("shot", "folder", "file", "sha256", "bytes", "frames")
VERDICT = ("accepted_by", "evidence", "sha_listed_in")


def folders(lane):
    extra = ("composite-master-v24b/featureless",) if lane == "b" else ()   # the accepted shot 35 build
    return (f"composite-master-v24{lane}", f"diagram-master-v24{lane}") + extra


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def clip_problem(r, lane, timing):
    """Why this row's clip may not be taken, else None."""
    if r.get("folder") not in folders(lane):
        return f"folder {r.get('folder')!r} is not lane {lane}'s"
    names = (f"shot-{r['shot']:02d}.mov", f"shot-{r['shot']:02d}-finished.mp4")
    if r.get("file") not in names:
        return f"file {r.get('file')!r} is not {names[0]} or {names[1]}"
    clip = E / "media" / r["folder"] / r["file"]
    if not clip.is_file():
        return "the clip is not on this machine"
    if clip.stat().st_size != r["bytes"] or sha(clip) != r["sha256"]:
        return "the clip's size or sha256 differs from the row"
    man = clip.parent / ".media.json"
    listed = json.loads(man.read_text())["files"].get(r["file"]) if man.is_file() else None
    if not listed or listed["sha256"] != r["sha256"]:
        return f"{r['folder']}/.media.json does not list this sha256"
    if r["frames"] != timing.get(r["shot"]):
        return f"{r['frames']} frames in the row, {timing.get(r['shot'])} in timing v7"
    # every frame is decoded: a packet count once passed a clip that most frames of would not decode (24 December 2026)
    got = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_frames", "-show_entries",
                          "stream=nb_read_frames", "-of", "csv=p=0", str(clip)], capture_output=True, text=True)
    read = got.stdout.strip().strip(",")
    if got.returncode or got.stderr.strip() or read != str(r["frames"]):
        return f"does not decode to {r['frames']} frames (read {read or 'none'}) {got.stderr.strip()[:160]}"
    return None


def merge(target, lanes, timing):
    """(new document, problems, notices). `target` is the v24 document, `lanes` {lane: document}."""
    bad, notes, seen, take = [], [], {}, []
    for lane, doc in sorted(lanes.items()):
        for extra in ("mark_off_frames", "checked_no_text"):
            if doc.get(extra):
                bad.append(f"lane {lane}: has {extra}; read them and add them to the v24 file by hand")
        for part in ("rows", "pending"):
            for r in doc.get(part, []):
                missing = [k for k in KEYS + (VERDICT if part == "rows" else ()) if r.get(k) in (None, "")]
                if missing or not isinstance(r.get("shot"), int):
                    bad.append(f"lane {lane} {part}: shot {r.get('shot')}: not filled ({', '.join(missing) or 'shot'})")
                    continue
                n = r["shot"]
                if n in seen:
                    bad.append(f"shot {n:02d}: listed twice (lane {seen[n]} and lane {lane})")
                    continue
                seen[n] = lane
                why = clip_problem(r, lane, timing)
                if why:
                    bad.append(f"shot {n:02d} (lane {lane}): {why}")
                take.append((part, r))
        named = {(r.get("folder"), r.get("file")) for part in ("rows", "pending") for r in doc.get(part, [])}
        for folder in folders(lane):
            for clip in sorted((E / "media" / folder).glob("shot-*")):
                if clip.suffix in (".mov", ".mp4") and (folder, clip.name) not in named:
                    notes.append(f"{folder}/{clip.name} is in the folder and in no row: not taken")
    lane_folders = {f for lane in lanes for f in folders(lane)}
    rows = {r["shot"]: r for r in target["rows"]}
    pending = {r["shot"]: r for r in target["pending"] if r["folder"] not in lane_folders}
    for part, r in take:
        n = r["shot"]
        if part == "rows":
            rows[n] = r
            pending.pop(n, None)
        elif rows.get(n, {}).get("sha256") != r["sha256"]:
            pending[n] = {k: r[k] for k in KEYS}
        else:
            pending.pop(n, None)                       # already accepted here with this sha256
    new = dict(target, rows=[rows[n] for n in sorted(rows)], pending=[pending[n] for n in sorted(pending)])
    return new, bad, notes


def required(target, lanes, dispositions, edl=None, base=None):
    """Problems: a lane's replacement that is not the accepted clip in use. A disposition is
    {"shot", "lane_sha256", "keep_sha256", "reason", "by"} and names exactly what is kept instead."""
    rows = {r["shot"]: r["sha256"] for r in target["rows"]}
    waiting = {r["shot"] for r in target["pending"]}
    kept = {(d.get("shot"), d.get("lane_sha256")): d for d in dispositions}
    used = {int(s["shot"]): (s.get("source") or {}).get("sha256") for s in edl["shots"]} if edl else None
    bad = []
    for lane, doc in sorted(lanes.items()):
        for r in doc.get("rows", []) + doc.get("pending", []):
            n, got = r["shot"], r["sha256"]
            d = kept.get((n, got))
            if d and not all(d.get(k) for k in ("keep_sha256", "reason", "by")):
                bad.append(f"shot {n:02d}: its disposition names no kept sha256, reason or author")
                continue
            want = d["keep_sha256"] if d else got
            if n in waiting:
                bad.append(f"shot {n:02d} (lane {lane}): still pending a verdict")
            elif rows.get(n) != want:
                bad.append(f"shot {n:02d} (lane {lane}): the row in use is not the lane's clip and no disposition says so")
            elif used is not None and used.get(n) != want:
                bad.append(f"shot {n:02d} (lane {lane}): the edit list reads another file")
    handed = {r["shot"] for doc in lanes.values() for r in doc.get("rows", []) + doc.get("pending", [])}
    for n, want in sorted((base or {}).items()):
        if n in handed:
            continue
        if rows.get(n, want) != want:
            bad.append(f"shot {n:02d}: no lane redrew it and the row is not the clip version 8 used")
        elif used is not None and used.get(n) != want:
            bad.append(f"shot {n:02d}: no lane redrew it and the edit list does not read the clip version 8 used")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--require", action="store_true")
    ap.add_argument("--edl")
    ap.add_argument("--lane", action="append", default=[], metavar="a=FILE")
    ap.add_argument("--into", default=str(V / "inputs/picture-fixes.json"))
    a = ap.parse_args()
    paths = {lane: E / f"master-v24{lane}/inputs/picture-fixes.json" for lane in "abcd"}
    for item in a.lane:
        lane, _, path = item.partition("=")
        if lane not in paths or not path:
            ap.error("--lane takes a=, b=, c= or d=FILE")
        paths[lane] = Path(path)
    missing = [str(p) for p in paths.values() if not p.is_file()]
    if missing:
        print("REFUSED: no lane file:", ", ".join(missing))
        return 1
    timing = {s["shot"]: s["frames"] for s in json.loads((E / "timing/timing-v7.json").read_text())["shots"]}
    into = Path(a.into)
    if a.require:
        kept = V / "inputs/lane-dispositions.json"
        bad = required(json.loads(into.read_text()), {k: json.loads(p.read_bytes()) for k, p in paths.items()},
                       json.loads(kept.read_text())["dispositions"] if kept.is_file() else [],
                       json.loads(Path(a.edl).read_text()) if a.edl else None,
                       {n: c[1] for n, c in joins.base_clips().items()})
        for line in bad:
            print("  -", line)
        print(f"REFUSED: {len(bad)} shot(s) of the lanes are not the clips in use" if bad else
              "every shot the lanes hand off is the clip in use" + (" and in the edit list" if a.edl else ""))
        return 1 if bad else 0
    raw = {lane: p.read_bytes() for lane, p in paths.items()}
    new, bad, notes = merge(json.loads(into.read_text()), {k: json.loads(v) for k, v in raw.items()}, timing)
    for lane, p in paths.items():
        if p.read_bytes() != raw[lane]:
            bad.append(f"lane {lane}: its file changed while it was being read; run again")
    for line in notes:
        print("NOTICE:", line)
    if bad:
        print(f"REFUSED: {len(bad)} problem(s); nothing was written")
        for line in bad:
            print("  -", line)
        return 1
    for lane in sorted(raw):
        print(f"lane {lane}: input sha256 {hashlib.sha256(raw[lane]).hexdigest()}")
    print("rows", len(new["rows"]), "| pending", len(new["pending"]), [r["shot"] for r in new["pending"]])
    if a.check:
        print("check only; nothing written")
        return 0
    into.write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n")
    if into.resolve() == (V / "inputs/picture-fixes.json").resolve():
        import merge_inputs
        merge_inputs.merge()
    return 0


if __name__ == "__main__":
    sys.exit(main())
