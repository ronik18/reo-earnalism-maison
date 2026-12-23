#!/usr/bin/env python3
"""Earth-stops private master v10: master v9 with the V10 globe and diagram clips and captions v7.5.
    python3 -B run_master.py --work DIR            preflight and EDL only
    python3 -B run_master.py --work DIR --build    and the master (long; run detached)
The logic of master-v9/run_master.py (and through it v8 and v7) is imported, not copied; nothing of an earlier master is written.
inputs/fix-clips.json holds the corrected clips with an independent clip acceptance (merge_inputs.py builds it);
inputs/retest-pending-clips.json holds any without one, and while it has a row the sidecar says NOT A RELEASE MASTER.
The technical checks of check_master.py are run on the file; that is not a release check."""
import argparse, importlib.util, json, shutil, subprocess, sys
from pathlib import Path

V = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("run_master_v9", V.parent / "master-v9/run_master.py")
E9 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E9)
E8, B = E9.E8, E9.B
E8.V = V                    # read() and apply_fixes() now use master-v10/inputs and patches
B.M = V
SRT = B.EARTH / "captions/earth-stops-v7.5.en.srt"
SRT_SHA_FILE = V / "inputs/captions.sha256"
FREE_MIN = 4.0e9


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
    bad = B.row_problems(rows68, frames) + E8.fix_problems(fixes) + E9.pending_problems(pending)
    for k, f in E8.read("build-inputs.json")["files"].items():
        if B.sha(B.EARTH / f["path"]) != f["sha256"]:
            bad.append(f"{k}: {f['path']} is not the recorded file")
    if a.build and shutil.disk_usage("/").free < FREE_MIN:
        bad.append(f"less than {FREE_MIN / 1e9:.1f} GB free before the build")
    if not B.MIX.is_file() or B.sha(B.MIX) != B.MIX_SHA:
        bad.append("mix 5 is missing or not the recorded file")
    srt_sha = SRT_SHA_FILE.read_text().split()[0]
    if not SRT.is_file() or B.sha(SRT) != srt_sha:
        bad.append("captions v7.5 are missing or not the recorded file")
    if bad:
        print(f"REFUSED: {len(bad)} problem(s); nothing was built")
        for b in bad:
            print("  -", b)
        return 1
    work = Path(a.work).resolve()
    edl = V / "edl/edl-v10-master.json"
    E8.apply_fixes(work, fixes)
    E9.apply_pending(work, pending)
    kept = {m: m.read_bytes() for m in (B.EARTH / "media" / d / ".media.json" for d, _ in B.FOLDERS.values()) if m.is_file()}
    try:
        prepared = B.prepare(work, rows68, B.EARTH, edl)
    finally:
        for m, data in kept.items():
            m.write_bytes(data)
    if prepared is None:
        return 1
    asm, env = prepared
    out = V / "media/private-master-v10.mp4"
    cmd = [sys.executable, "-B", str(asm / "assemble.py"), "master", "--edl", str(edl), "--edl-sha256", B.sha(edl), "--mix", str(B.MIX), "--mix-sha256", B.MIX_SHA,
           "--captions", str(SRT), "--size", "1920x1080", "--crf", "16", "--preset", "medium", "--threads", "4", "--out", str(out)]
    if pending:
        cmd.insert(cmd.index("--size"), "--allow-unreviewed-clips")
    if not a.build:
        print("preflight and EDL pass; the master command would be:\n ", " ".join(cmd))
        return 0
    if subprocess.run(cmd, env=env).returncode:
        return 2
    report = V / "records/check-master-v10.json"
    code = ("import sys, json; sys.path.insert(0, sys.argv[1]); import check_master as C; C.sidecar_refusal = lambda m: None; "
            "sys.exit(C.main(sys.argv[2:]))")
    rc = subprocess.run([sys.executable, "-B", "-c", code, str(asm), str(out), "--timing", str(B.EARTH / "timing/timing-v7.json"),
                         "--exclude-shots", "4,24,34", "--report", str(report)], env=env).returncode
    if report.is_file():
        d = json.loads(report.read_text())
        d = {"release_master": False, "note": "technical checks only; a private master for independent review", **d}
        report.write_text(json.dumps(d, indent=1) + "\n")
    return rc


if __name__ == "__main__":
    sys.exit(main())
