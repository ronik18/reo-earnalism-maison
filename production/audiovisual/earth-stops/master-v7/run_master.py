#!/usr/bin/env python3
"""Earth-stops private master on timing v7.  python3 -B run_master.py --work DIR            preflight and EDL only
                                             python3 -B run_master.py --work DIR --build    and the master (long; run detached)
Refuses until inputs/shots-06-08.json is complete and each row verifies.  Uses a patched COPY of assembly/ under --work
(patches/plan-narration-v7-record-and-shot-names.patch) with the v7 review state and rulings of inputs/; assembly/ is not written.
The unreviewed-clip override is not offered."""
import argparse, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

M = Path(__file__).resolve().parent
EARTH = M.parent
REPO = EARTH.parents[2]
MIX = M / "media/mix5-master-24bit.wav"
MIX_SHA = "22d1c07cd49c929233c801d7f8ba08ae587034ed3bbfbbb0fccae849545f441e"
SRT = EARTH / "captions/earth-stops-v7.1.en.srt"
SRT_SHA = "4430d9b6de5839d4166cf3224f1cf17316da54a2027bd8dd80011e3fb74744d5"
FOLDERS = {6: ("diagram-master-v7-row06", "shot-06-finished.mp4"), 7: ("composite-master-v7-row07", "shot-07.mov"),
           8: ("composite-master-v7-row08", "shot-08.mov")}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def row_problems(rows, timing_frames):
    """Every reason the three rows may not be used; [] means they may."""
    bad = []
    if sorted(r.get("shot") for r in rows) != [6, 7, 8]:
        return ["the rows must be exactly shots 6, 7 and 8"]
    for r in rows:
        n = r["shot"]
        empty = [k for k in ("file", "sha256", "bytes", "frames", "accepted_by", "evidence") if r.get(k) in (None, "")]
        if empty:
            bad.append(f"shot {n:02d}: not filled ({', '.join(empty)})")
            continue
        p = Path(r["file"])
        if not p.is_file():
            bad.append(f"shot {n:02d}: the clip is not on this machine")
            continue
        if p.stat().st_size != r["bytes"] or sha(p) != r["sha256"]:
            bad.append(f"shot {n:02d}: size or sha256 differs from the row")
            continue
        if not (REPO / r["evidence"]).is_file() or r["sha256"][:8] not in (REPO / r["evidence"]).read_text(errors="replace"):
            bad.append(f"shot {n:02d}: the evidence file is missing or does not name this sha256")
        if p.suffix.lower() != Path(FOLDERS[n][1]).suffix:
            bad.append(f"shot {n:02d}: expected a {Path(FOLDERS[n][1]).suffix} clip, got {p.suffix} (change FOLDERS if that is the delivery)")
        if r["frames"] != timing_frames[n]:
            bad.append(f"shot {n:02d}: {r['frames']} frames, timing v7 needs exactly {timing_frames[n]}; nothing is trimmed, held or stretched")
    return bad


def prepare(work, rows, earth, edl):
    """The patched copy of assembly/, the row clips under earth/media, the review records and the EDL; None when not every shot is READY.
    earth is the film's folder for a master, and a mirror of it under the work folder for the stand-in run."""
    asm = work / "assembly"
    asm.mkdir(parents=True, exist_ok=True)
    tree = work / "production/audiovisual/earth-stops/assembly"
    tree.mkdir(parents=True, exist_ok=True)
    for f in (EARTH / "assembly").glob("*.py"):
        shutil.copy(f, tree / f.name)
    subprocess.run(["patch", "-s", "-f", "-p1", "-d", str(work), "-i", str(M / "patches/plan-narration-v7-record-and-shot-names.patch")], check=True)
    for f in tree.glob("*.py"):
        text = f.read_text()
        if f.name == "plan.py":
            text = text.replace("\nEARTH = HERE.parent\n", f"\nEARTH = Path({str(earth)!r})\n").replace("\nROOT = HERE.parents[3]\n", f"\nROOT = Path({str(REPO)!r})\n")
        (asm / f.name).write_text(text)
    state = json.loads((M / "inputs/review-state.json").read_text())
    rulings = json.loads((M / "inputs/source-rulings.json").read_text())
    for r in rows:
        n, h = r["shot"], r["sha256"]
        folder, name = FOLDERS[n]
        dest = earth / "media" / folder
        dest.mkdir(exist_ok=True)
        if not (dest / name).is_file() or sha(dest / name) != h:
            shutil.copy(r["file"], dest / name)
        (dest / ".media.json").write_text(json.dumps({"files": {name: {"bytes": r["bytes"], "key": f"media/sha256/{h[:2]}/{h}{Path(name).suffix}", "sha256": h}},
                                                      "schema": "eav.media-manifest/1"}, indent=1) + "\n")
        e = state["shots"].setdefault(str(n), {})
        builds = e.setdefault("builds", {})
        for old in e.get("accepted_sha256", []):
            if old != h:
                builds[old] = {**builds.get(old, {}), "disposition": "SUPERSEDED", "note": "not the timeline owner's selected version"}
        builds[h] = {"disposition": "ACCEPTED_AS_CLIP", "evidence": r["evidence"], "note": f"accepted by {r['accepted_by']}; a clip acceptance only"}
        e.update(status="ACCEPTED_AS_CLIP", accepted_sha256=[h], evidence=r["evidence"])
        e.pop("problem_code", None)
        e.pop("problem", None)
        rulings["shots"][str(n)] = {"sha256": h, "folder": folder, "by": "root (integration owner)", "at": "2026-12-22",
                                    "reason": f"the timeline owner's selected build; clip review {r['evidence']}"}
    state["never_reviewed_shots"] = [x for x in state.get("never_reviewed_shots", []) if x != 7]
    (asm / "review-state.json").write_text(json.dumps(state, indent=1, ensure_ascii=False) + "\n")
    (asm / "source-rulings.json").write_text(json.dumps(rulings, indent=1, ensure_ascii=False) + "\n")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable, "-B", str(asm / "plan.py"), "--edl", str(edl), "--timing-version", "7", "--cache", str(work / "cache.json")], check=True, env=env)
    states = json.loads(edl.read_text())["shots_by_state"]
    other = {k: v for k, v in states.items() if k != "READY" and v}
    if other:
        print("REFUSED: not every shot is READY:", other)
        return None
    return asm, env


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", required=True)
    ap.add_argument("--build", action="store_true")
    a = ap.parse_args()
    timing = json.loads((EARTH / "timing/timing-v7.json").read_text())
    frames = {s["shot"]: s["frames"] for s in timing["shots"]}
    rows = json.loads((M / "inputs/shots-06-08.json").read_text())["rows"]
    bad = row_problems(rows, frames)
    if shutil.disk_usage("/").free < 10e9:
        bad.append("less than 10 GB free before the build")
    if not MIX.is_file() or sha(MIX) != MIX_SHA:
        bad.append("mix 5 is missing or not the recorded file")
    if not SRT.is_file() or sha(SRT) != SRT_SHA:
        bad.append("captions v7.1 are missing or not the recorded file")
    if bad:
        print(f"REFUSED: {len(bad)} problem(s); nothing was built")
        for b in bad:
            print("  -", b)
        return 1
    work = Path(a.work).resolve()
    edl = M / "edl/edl-v7-master.json"
    prepared = prepare(work, rows, EARTH, edl)
    if prepared is None:
        return 1
    asm, env = prepared
    cmd = [sys.executable, "-B", str(asm / "assemble.py"), "master", "--edl", str(edl), "--edl-sha256", sha(edl), "--mix", str(MIX), "--mix-sha256", MIX_SHA,
           "--captions", str(SRT), "--size", "1920x1080", "--crf", "16", "--preset", "medium", "--threads", "4", "--out", str(M / "media/private-master-v7.mp4")]
    if not a.build:
        print("preflight and EDL pass; the master command is:\n ", " ".join(cmd))
        return 0
    if subprocess.run(cmd, env=env).returncode:
        return 2
    return subprocess.run([sys.executable, "-B", str(asm / "check_master.py"), str(M / "media/private-master-v7.mp4"),
                           "--timing", str(EARTH / "timing/timing-v7.json"), "--report", str(M / "records/check-master-v7.json")], env=env).returncode


if __name__ == "__main__":
    sys.exit(main())
