#!/usr/bin/env python3
"""Stand-in run of run_master.py's whole path on a short cut.  python3 -B standin.py --work DIR
NEVER a master: shot 07 is a synthetic test card in the delivery format, and only the first 20 s, shot 07 and the last 20 s are built,
in assemble.py's rehearsal mode (stamped; release_master false).  Everything is written under --work."""
import argparse, json, os, shutil, subprocess, sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.dont_write_bytecode = True
M = Path(__file__).resolve().parent
sys.path.insert(0, str(M))
import run_master as R  # noqa: E402

W, H, FPS = 1920, 1080, 24


def card():
    """One 10-bit 4:4:4 limited-range frame: a full luma ramp, a dark (space-like) ramp and flat patches."""
    y = np.full((H, W), 64, np.uint16)
    cb = np.full((H, W), 512, np.uint16)
    cr = cb.copy()
    y[120:400] = np.round(np.linspace(64, 940, W)).astype(np.uint16)
    y[400:680] = np.round(np.linspace(64, 180, W)).astype(np.uint16)
    for i, (a, b, c) in enumerate([(64, 512, 512), (940, 512, 512), (502, 512, 512), (250, 640, 400), (600, 400, 640), (173, 530, 505)]):
        x = slice(i * 320 + 40, i * 320 + 280)
        y[760:1000, x], cb[760:1000, x], cr[760:1000, x] = a, b, c
    return y, cb, cr


def synthetic(path, n):
    y, cb, cr = card()
    frame = y.tobytes() + cb.tobytes() + cr.tobytes()
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv444p10le", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-vf", "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709", "-c:v", "libx264", "-profile:v", "high444",
           "-pix_fmt", "yuv444p10le", "-preset", "veryfast", "-crf", "6", "-color_range", "tv", "-colorspace", "bt709",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+write_colr", str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for _ in range(n):
        p.stdin.write(frame)
    p.stdin.close()
    if p.wait():
        raise SystemExit("synthetic clip failed")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", required=True)
    ap.add_argument("--tag", default="standin")
    a = ap.parse_args()
    work = Path(a.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    E = R.EARTH
    mirror = work / "earth"
    (mirror / "media").mkdir(parents=True, exist_ok=True)
    for x in E.iterdir():
        if x.name != "media" and not (mirror / x.name).exists():
            (mirror / x.name).symlink_to(x)
    # real folders with linked files: plan.py's rglob does not follow a linked folder
    for folder, _dirs, files in os.walk(E / "media"):
        rel = Path(folder).relative_to(E / "media")
        if rel.parts and rel.parts[0].startswith(("composite-master-v7-row", "diagram-master-v7-row")):
            continue
        (mirror / "media" / rel).mkdir(exist_ok=True)
        for f in files:
            d = mirror / "media" / rel / f
            if not d.exists():
                d.symlink_to(Path(folder) / f)
    rehearsal = {r["shot"]: r for r in json.loads((M / "edl/edl-v7.json").read_text())["shots"]}
    timing = json.loads((E / "timing/timing-v7.json").read_text())
    frames = {s["shot"]: s["frames"] for s in timing["shots"]}
    clip7 = work / "synthetic-shot-07.mov"
    if not clip7.is_file():
        synthetic(clip7, frames[7])
    note = work / "standin-evidence.txt"
    files = {6: Path(rehearsal[6]["source"]["path"]), 7: clip7, 8: Path(rehearsal[8]["source"]["path"])}
    note.write_text("STAND-IN RUN ONLY, not a review.\n" + "".join(R.sha(p) + "\n" for p in files.values()))
    rows = [{"shot": n, "file": str(p), "sha256": R.sha(p), "bytes": p.stat().st_size, "frames": frames[n],
             "accepted_by": "nobody (stand-in)", "evidence": str(note)} for n, p in files.items()]
    print("row checks:", R.row_problems(rows, frames) or "pass")
    edl_full = work / "edl-standin-full.json"
    asm, env = R.prepare(work, rows, mirror, edl_full)
    sys.path.insert(0, str(asm))
    import assemble as A
    import check_master as C
    edl = A.load_edl(edl_full)
    # every master gate on the full stand-in EDL; nothing is built from it
    print("master_refusals on the full 65-shot EDL with mix 5 and captions v7.1:",
          A.master_refusals(edl, edl_full, R.sha(edl_full), R.MIX, R.MIX_SHA, R.SRT, (W, H), 16, "medium", False))
    print("verify_sources:", A.verify_sources(edl) or "pass")
    print("audio_problem(mix):", A.audio_problem(A.probe(R.MIX), edl["timing"]["master_frames"] / FPS))
    total = edl["timing"]["master_frames"]
    pick = [r for r in edl["shots"] if r["start_frame"] < 480 or r["shot"] == 7 or r["start_frame"] + r["frames"] > total - 480]
    cues = A.parse_srt(R.SRT.read_text())
    spans, pos, shots, srt = [], 0, [], []
    for r in pick:
        o0, o1 = r["start_frame"], r["start_frame"] + r["frames"]
        if spans and spans[-1][1] == o0:
            spans[-1][1] = o1
        else:
            spans.append([o0, o1])
        shots.append({**r, "start_frame": pos})
        pos += r["frames"]
    off = 0.0
    for s0, s1 in spans:
        t0, t1 = s0 / FPS, s1 / FPS
        for c in cues:
            if c["end"] > t0 and c["start"] < t1:
                srt.append((max(c["start"], t0) - t0 + off, min(c["end"], t1) - t0 + off, c["text"]))
        off += t1 - t0

    def tc(t):
        ms = round(t * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    srt_file = work / "standin.srt"
    srt_file.write_text("".join(f"{i}\n{tc(x)} --> {tc(y)}\n{t}\n\n" for i, (x, y, t) in enumerate(srt, 1)))
    mix = work / "standin-mix.wav"
    graph = "".join(f"[0:a]atrim=start_sample={s0 * 2000}:end_sample={s1 * 2000},asetpts=PTS-STARTPTS[a{i}];" for i, (s0, s1) in enumerate(spans))
    graph += "".join(f"[a{i}]" for i in range(len(spans))) + f"concat=n={len(spans)}:v=0:a=1[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(R.MIX), "-filter_complex", graph, "-map", "[a]", "-c:a", "pcm_s24le", str(mix)], check=True)
    edl["shots"] = shots
    edl["timing"] = {**edl["timing"], "master_frames": pos}
    edl["narration"] = {**edl["narration"], "file": str(mix), "sha256": R.sha(mix)}
    edl_cut = work / "edl-standin-cut.json"
    edl_cut.write_text(json.dumps(edl, indent=1) + "\n")
    out = work / f"{a.tag}-REHEARSAL.mp4"
    print(f"building {len(shots)} shots {[r['shot'] for r in shots]}, {pos} frames, spans {spans}")
    res = A.run_build(edl, "rehearsal", str(mix), out, (W, H), "medium", 16, 4, str(srt_file), log=lambda *x: None)
    info = A.verify_output(out, pos, pos / FPS, True)
    ns = SimpleNamespace(crf=16, preset="medium", captions=str(srt_file), mix=str(mix), allow_unreviewed_clips=False)
    side = A._sidecar("rehearsal", out, info, (W, H), ns, edl, edl_cut, res, [])
    out.with_suffix(".sidecar.json").write_text(json.dumps(side, indent=1) + "\n")
    print("built", out, "sha256", R.sha(out), "wall", res["wall_seconds"], "slates", res["slates"])
    print("colour:", {k: info.get(k) for k in ("color_range", "color_space", "color_primaries", "color_transfer")}, "release_master", side["release_master"])
    print("stamp:", side["stamp"])
    print("out of range:", side["out_of_range_report"])
    # check_master: as it stands (must refuse a rehearsal), then measurement only, to run every later stage once
    st, start = [], 0
    by = {s["shot"]: s for s in timing["shots"]}
    for r in shots:
        st.append({**by[r["shot"]], "start_frame": start, "end_frame": start + r["frames"]})
        start += r["frames"]
    tfile = work / "timing-standin.json"
    tfile.write_text(json.dumps({**timing, "shots": st, "totals": {**timing["totals"], "master_frames": pos, "master_s": pos / FPS}}))
    args = [str(out), "--timing", str(tfile), "--report", str(work / f"{a.tag}-check-master.json")]
    sys.stdout.flush()
    print("check_master exit (as is):", C.main(args))
    C.sidecar_refusal = lambda *x, **k: None
    C.plate_share_report = lambda *x, **k: {"pass": True, "counted_seconds": 0, "master_seconds": 0, "share": 0, "shots_counted": [], "note": "NOT APPLICABLE to a cut: R-D4 is a whole-film plan figure"}
    print("check_master exit (measurement only, refusal bypassed):", C.main(args))
    # shot 07 levels: source (10 bit, to 8 bit) against the decoded output frame
    pos7 = next(r["start_frame"] for r in shots if r["shot"] == 7) + 100
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-vf", f"select=eq(n\\,{pos7})", "-frames:v", "1", "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], capture_output=True, check=True).stdout
    b = np.frombuffer(raw, np.uint8)
    oy, ou, ov = b[:W * H].reshape(H, W), b[W * H:W * H * 5 // 4].reshape(H // 2, W // 2), b[W * H * 5 // 4:].reshape(H // 2, W // 2)
    y, cb, cr = card()
    d = oy[130:1000].astype(float) - y[130:1000] / 4.0
    print(f"shot 07 luma against source/4: mean {d.mean():+.3f}, abs mean {np.abs(d).mean():.3f}, p99.9 {np.percentile(np.abs(d), 99.9):.2f}")
    for name, rows_ in (("full ramp", (150, 370)), ("dark ramp", (430, 650))):
        prof = oy[rows_[0]:rows_[1]].mean(axis=0)
        src = y[rows_[0]] / 4.0
        col = oy[rows_[0]:rows_[1], :]
        flat = np.diff(np.flatnonzero(np.diff(np.round(prof)) != 0))
        print(f"  {name}: column-mean error max {np.abs(prof - src).max():.2f} codes, largest step between columns {np.abs(np.diff(prof)).max():.2f}, "
              f"levels {len(np.unique(col))} (source 8-bit span {int(src.max() - src.min()) + 1}), longest flat run {int(flat.max())} px")
    for i in range(6):
        x = slice(i * 320 + 80, i * 320 + 240)
        want = [int(q[880, i * 320 + 160]) / 4 for q in (y, cb, cr)]
        got = [float(oy[800:960, x].mean()), float(ou[400:480, x.start // 2:x.stop // 2].mean()), float(ov[400:480, x.start // 2:x.stop // 2].mean())]
        print(f"  patch {i}: source/4 Y {want[0]:.1f} Cb {want[1]:.1f} Cr {want[2]:.1f} -> output {got[0]:.2f} {got[1]:.2f} {got[2]:.2f}")


if __name__ == "__main__":
    main()
