#!/usr/bin/env python3
"""Earth-stops private master v8: master v7's sound, captions and timing with the corrected clips.
    python3 -B run_master.py --work DIR                  preflight and EDL only
    python3 -B run_master.py --work DIR --without-19     dry run while shot 19 is pending (old 18 and 19; never builds)
    python3 -B run_master.py --work DIR --build          and the master (long; run detached)
The logic of master-v7/run_master.py is imported, not copied; v7's inputs, EDL, records and media are not written."""
import argparse, importlib.util, json, shutil, subprocess, sys
from pathlib import Path

V = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("run_master_v7", V.parent / "master-v7/run_master.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)          # MIX and SRT stay the v7 files
B.M = V                             # prepare() now reads inputs/ and patches/ of v8


def read(name):
    return json.loads((V / "inputs" / name).read_text())


def fix_problems(rows):
    bad = []
    for r in rows:
        n = r["shot"]
        empty = [k for k in ("sha256", "bytes", "accepted_by", "evidence", "sha_listed_in") if not r.get(k)]
        if empty:
            bad.append(f"shot {n:02d}: PENDING ({', '.join(empty)} not filled); shots 18 and 19 go in together")
            continue
        p = B.EARTH / "media" / r["folder"] / r["file"]
        if not p.is_file() or p.stat().st_size != r["bytes"] or B.sha(p) != r["sha256"]:
            bad.append(f"shot {n:02d}: the clip is missing or differs from the row")
            continue
        for k, want in (("evidence", None), ("sha_listed_in", r["sha256"][:8])):
            f = B.REPO / r[k]
            if not f.is_file() or (want and want not in f.read_text(errors="replace")):
                bad.append(f"shot {n:02d}: {k} is missing or does not name this sha256")
        man = p.parent / ".media.json"
        e = json.loads(man.read_text())["files"].get(r["file"]) if man.is_file() else None
        if not e or e["sha256"] != r["sha256"]:
            bad.append(f"shot {n:02d}: {r['folder']}/.media.json does not list this sha256 (run eav media-push on the folder)")
    return bad


def apply_fixes(work, rows):
    """Copies of v8's review state and rulings with the corrected builds, as the inputs prepare() reads."""
    state, rulings = read("review-state.json"), read("source-rulings.json")
    if not any(r["shot"] == 18 for r in rows):          # dry run: hold 18 at the build master v7 used (the new one is stored too)
        old = state["shots"]["18"]["accepted_sha256"][0]
        rulings["shots"]["18"] = {"sha256": old, "folder": "composite-packageC-r5", "by": "dry run only", "at": "2026-12-22", "reason": "18 waits for 19"}
    for r in rows:
        n, h = str(r["shot"]), r["sha256"]
        e = state["shots"].setdefault(n, {})
        builds = e.setdefault("builds", {})
        for old in e.get("accepted_sha256", []):
            builds[old] = {**builds.get(old, {}), "disposition": "SUPERSEDED", "note": "replaced by the corrected clip"}
        builds[h] = {"disposition": "ACCEPTED_AS_CLIP", "evidence": r["evidence"], "note": f"accepted by {r['accepted_by']}; a clip acceptance only"}
        e.update(status="ACCEPTED_AS_CLIP", accepted_sha256=[h], evidence=r["evidence"])
        e.pop("problem_code", None)
        e.pop("problem", None)
        rulings["shots"][n] = {"sha256": h, "folder": r["folder"], "by": "root (integration owner)", "at": "2026-12-22",
                               "reason": f"corrected clip; independent retest {r['evidence']}"}
    d = work / "v8-inputs"
    (d / "inputs").mkdir(parents=True, exist_ok=True)
    (d / "patches").mkdir(exist_ok=True)
    for f in (V / "patches").iterdir():
        shutil.copy(f, d / "patches" / f.name)
    (d / "inputs/review-state.json").write_text(json.dumps(state, indent=1, ensure_ascii=False) + "\n")
    (d / "inputs/source-rulings.json").write_text(json.dumps(rulings, indent=1, ensure_ascii=False) + "\n")
    B.M = d


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", required=True)
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--without-19", action="store_true")
    a = ap.parse_args()
    if a.build and a.without_19:
        ap.error("--without-19 is a dry run only")
    timing = json.loads((B.EARTH / "timing/timing-v7.json").read_text())
    frames = {s["shot"]: s["frames"] for s in timing["shots"]}
    rows68 = read("shots-06-08.json")["rows"]
    fixes = read("fix-clips.json")["rows"]
    if a.without_19:
        fixes = [r for r in fixes if r["shot"] not in (18, 19)]
    bad = B.row_problems(rows68, frames) + fix_problems(fixes)
    for k, f in read("build-inputs.json")["files"].items():
        if B.sha(B.EARTH / f["path"]) != f["sha256"]:
            bad.append(f"{k}: {f['path']} is not the recorded file")
    if shutil.disk_usage("/").free < 10e9:
        bad.append("less than 10 GB free before the build")
    if not B.MIX.is_file() or B.sha(B.MIX) != B.MIX_SHA:
        bad.append("mix 5 is missing or not the recorded file")
    if not B.SRT.is_file() or B.sha(B.SRT) != B.SRT_SHA:
        bad.append("captions v7.1 are missing or not the recorded file")
    if bad:
        print(f"REFUSED: {len(bad)} problem(s); nothing was built")
        for b in bad:
            print("  -", b)
        return 1
    work = Path(a.work).resolve()
    edl = work / "edl-v8-dryrun.json" if a.without_19 else V / "edl/edl-v8-master.json"
    apply_fixes(work, fixes)
    # v7's prepare() rewrites the row folders' media manifests with one file each; put the recorded ones back
    kept = {m: m.read_bytes() for m in (B.EARTH / "media" / d / ".media.json" for d, _ in B.FOLDERS.values()) if m.is_file()}
    try:
        prepared = B.prepare(work, rows68, B.EARTH, edl)
    finally:
        for m, data in kept.items():
            m.write_bytes(data)
    if prepared is None:
        return 1
    asm, env = prepared
    out = V / "media/private-master-v8.mp4"
    cmd = [sys.executable, "-B", str(asm / "assemble.py"), "master", "--edl", str(edl), "--edl-sha256", B.sha(edl), "--mix", str(B.MIX), "--mix-sha256", B.MIX_SHA,
           "--captions", str(B.SRT), "--size", "1920x1080", "--crf", "16", "--preset", "medium", "--threads", "4", "--out", str(out)]
    if not a.build:
        print("preflight and EDL pass" + (" (DRY RUN without the new 18 and 19)" if a.without_19 else "") + "; the master command would be:\n ", " ".join(cmd))
        return 0
    if subprocess.run(cmd, env=env).returncode:
        return 2
    # shot 04 (a third of the frame only from frame 137), 24 (photograph) and 34 (satellite composite) leave the R-D4 count
    return subprocess.run([sys.executable, "-B", str(asm / "check_master.py"), str(out), "--timing", str(B.EARTH / "timing/timing-v7.json"),
                           "--exclude-shots", "4,24,34", "--report", str(V / "records/check-master-v8.json")], env=env).returncode


if __name__ == "__main__":
    sys.exit(main())
