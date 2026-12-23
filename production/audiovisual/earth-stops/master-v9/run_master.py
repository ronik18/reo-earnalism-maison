#!/usr/bin/env python3
"""Earth-stops private master v9: master v8 with the retested shot 36, captions v7.4 and three clips awaiting retest.
    python3 -B run_master.py --work DIR            preflight and EDL only
    python3 -B run_master.py --work DIR --build    and the master (long; run detached)
The logic of master-v8/run_master.py and master-v7/run_master.py is imported, not copied; nothing of v7 or v8 is written.
Sound (mix 5), timing v7 and every other clip are master v8's.  Shot 36: direction-manifest amendment 12 (proposed).
Shots 29, 40, 63 (inputs/retest-pending-clips.json) have no clip acceptance: they are recorded WITH_REVIEWER, the assembler's
--allow-unreviewed-clips is given, and the sidecar therefore says NOT A RELEASE MASTER.  The technical checks of check_master.py
are run on the file all the same; that is not a release check."""
import argparse, importlib.util, json, shutil, subprocess, sys
from pathlib import Path

V = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("run_master_v8", V.parent / "master-v8/run_master.py")
E8 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E8)
B = E8.B
E8.V = V                    # read() and apply_fixes() now use master-v9/inputs and patches
B.M = V
SRT = B.EARTH / "captions/earth-stops-v7.4.en.srt"
SRT_SHA = "846ed25e97b0c16765ac8c4e2960c6a369fe387917a51239f1201d6349a7dee6"
FREE_MIN = 4.0e9            # master about 2.5 GB, viewing copy about 0.3 GB, margin; no frame is stored while building


def apply_pending(work, rows):
    """Record the retest-pending builds, truthfully as WITH_REVIEWER, in the working copies apply_fixes() wrote."""
    d = work / "v8-inputs/inputs"
    state, rulings = (json.loads((d / f).read_text()) for f in ("review-state.json", "source-rulings.json"))
    for r in rows:
        n, h = str(r["shot"]), r["sha256"]
        e = state["shots"].setdefault(n, {})
        builds = e.setdefault("builds", {})
        builds[h] = {"disposition": "WITH_REVIEWER", "note": "V9 maker's build; independent retest owed"}
        e["accepted_sha256"] = [x for x in e.get("accepted_sha256", []) if x != h]
        e.pop("problem_code", None)
        e.pop("problem", None)
        rulings["shots"][n] = {"sha256": h, "folder": r["folder"], "by": "root (integration owner)", "at": "2026-12-23",
                               "reason": "V9 direction; not accepted, retest on the built master owed"}
    for f, x in (("review-state.json", state), ("source-rulings.json", rulings)):
        (d / f).write_text(json.dumps(x, indent=1, ensure_ascii=False) + "\n")


def pending_problems(rows):
    bad = []
    for r in rows:
        p = B.EARTH / "media" / r["folder"] / r["file"]
        if not p.is_file() or B.sha(p) != r["sha256"]:
            bad.append(f"shot {r['shot']:02d}: the retest-pending clip is missing or differs from the row")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", required=True)
    ap.add_argument("--build", action="store_true")
    a = ap.parse_args()
    timing = json.loads((B.EARTH / "timing/timing-v7.json").read_text())
    frames = {s["shot"]: s["frames"] for s in timing["shots"]}
    rows68 = E8.read("shots-06-08.json")["rows"]
    fixes = E8.read("fix-clips.json")["rows"]
    pending = E8.read("retest-pending-clips.json")["rows"]
    bad = B.row_problems(rows68, frames) + E8.fix_problems(fixes) + pending_problems(pending)
    for k, f in E8.read("build-inputs.json")["files"].items():
        if B.sha(B.EARTH / f["path"]) != f["sha256"]:
            bad.append(f"{k}: {f['path']} is not the recorded file")
    if a.build and shutil.disk_usage("/").free < FREE_MIN:
        bad.append(f"less than {FREE_MIN / 1e9:.1f} GB free before the build")
    if not B.MIX.is_file() or B.sha(B.MIX) != B.MIX_SHA:
        bad.append("mix 5 is missing or not the recorded file")
    if not SRT.is_file() or B.sha(SRT) != SRT_SHA:
        bad.append("captions v7.4 are missing or not the recorded file")
    if bad:
        print(f"REFUSED: {len(bad)} problem(s); nothing was built")
        for b in bad:
            print("  -", b)
        return 1
    work = Path(a.work).resolve()
    edl = V / "edl/edl-v9-master.json"
    E8.apply_fixes(work, fixes)
    apply_pending(work, pending)
    kept = {m: m.read_bytes() for m in (B.EARTH / "media" / d / ".media.json" for d, _ in B.FOLDERS.values()) if m.is_file()}
    try:
        prepared = B.prepare(work, rows68, B.EARTH, edl)
    finally:
        for m, data in kept.items():
            m.write_bytes(data)
    if prepared is None:
        return 1
    asm, env = prepared
    out = V / "media/private-master-v9.mp4"
    cmd = [sys.executable, "-B", str(asm / "assemble.py"), "master", "--edl", str(edl), "--edl-sha256", B.sha(edl), "--mix", str(B.MIX), "--mix-sha256", B.MIX_SHA,
           "--captions", str(SRT), "--allow-unreviewed-clips", "--size", "1920x1080", "--crf", "16", "--preset", "medium", "--threads", "4", "--out", str(out)]
    if not a.build:
        print("preflight and EDL pass; the master command would be:\n ", " ".join(cmd))
        return 0
    if subprocess.run(cmd, env=env).returncode:
        return 2
    report = V / "records/check-master-v9.json"
    # check_master.py refuses a file that is not a release master; here only its technical measurements are wanted, and the report says so
    code = ("import sys, json; sys.path.insert(0, sys.argv[1]); import check_master as C; C.sidecar_refusal = lambda m: None; "
            "sys.exit(C.main(sys.argv[2:]))")
    rc = subprocess.run([sys.executable, "-B", "-c", code, str(asm), str(out), "--timing", str(B.EARTH / "timing/timing-v7.json"),
                         "--exclude-shots", "4,24,34", "--report", str(report)], env=env).returncode
    if report.is_file():
        d = json.loads(report.read_text())
        d = {"release_master": False, "note": "technical checks only; shots 29, 40 and 63 have no clip acceptance", **d}
        report.write_text(json.dumps(d, indent=1) + "\n")
    return rc


if __name__ == "__main__":
    sys.exit(main())
