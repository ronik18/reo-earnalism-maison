#!/usr/bin/env python3
"""Check an assembled Earth-stops master against R-F4, R-D3, R-D1 (aid) and R-D4 (plan arithmetic), on timing v4.

    python3 check_master.py MASTER.mp4 [--report out.json] [--step-tau 0.10] [--win-tau 0.50] [--win 12]
                            [--exclude-shots 34] [--size-min 1920x1080]

Refused first, with its reason, when the sidecar beside the file (MASTER.sidecar.json) says it is not a release master
(a rehearsal, an unreviewed-clip override, a slate) or when there is no sidecar; nothing is checked then.

Checks (all read only; nothing is sent anywhere):
  R-F4  ffprobe: width >= 1920 and height >= 1080, 16:9 exactly, H.264 (profile High), yuv420p, 24 fps, AAC at 48 kHz,
        faststart (the moov atom comes before the mdat atom in the file's top-level atoms).
  R-D3  container duration between 480 and 600 s (8:00 to 10:00), end card included (it is part of the file).
  frames  the video has exactly timing v4's master frame count; the audio is within 0.1 s of the video.
  boundaries  for each of the 64 shot starts, the mean absolute difference between its first frame and the frame before
        it; a boundary with no visible change (below the step threshold) is listed: a missing or wrong clip looks so.
  R-D1  the aid the contract allows ('a frame-difference script may be used as an aid; it is not the judge').  Every frame
        is reduced to 160x90 grey.  Frame i counts as CHANGING when its mean absolute difference (0-255 scale) from frame
        i-1 exceeds --step-tau (a cut, a graphic appearing, a fast move) OR from frame i-win exceeds --win-tau (a slow push
        or drift that moves little per frame; win = 12 frames = 0.5 s).  A STATIC interval is a maximal run of frames none
        of which counts as changing.  Intervals longer than 6.0 s are listed with timecodes and the shots they overlap.
        A new small label or a thin line changes few pixels and may fall below the thresholds: this finds large static
        stretches, it does not prove there are none, and the independent reviewer on the master is the judge.
  R-D4  the share of picture seconds carried by rendered Earth plates, FROM THE PLAN: the shots whose row in the direction
        manifest v4 table 1 has mode P (a rendered Earth plate, still or moving) and 'Counts' = yes (the plan's own
        frame-fill and overlay-cover condition), summed over timing v4's frame counts.  Shots are named in the report.
        The per-shot fill and cover conditions on the finished master are the independent reviewer's.
"""
import argparse
import json
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import plan as P  # noqa: E402

FPS = P.FPS
SMALL = (160, 90)
D3_MIN, D3_MAX = 480.0, 600.0
STATIC_MAX_S = 6.0
R_D4_MIN = 0.35


# ---------------------------------------------------------------- pure arithmetic

def top_level_atoms(data):
    """[(type, offset, size)] of the top-level boxes of an MP4 byte string (enough to find moov and mdat)."""
    out, pos, n = [], 0, len(data)
    while pos + 8 <= n:
        size, typ = struct.unpack(">I4s", data[pos:pos + 8])
        hdr = 8
        if size == 1:
            if pos + 16 > n:
                break
            size = struct.unpack(">Q", data[pos + 8:pos + 16])[0]
            hdr = 16
        elif size == 0:
            size = n - pos
        if size < hdr:
            break
        out.append((typ.decode("latin1"), pos, size))
        pos += size
    return out


def read_atoms(path, limit=64 << 20):
    """Top-level atoms of a file, reading only the box headers (seeks over the big ones)."""
    out = []
    with open(path, "rb") as f:
        f.seek(0, 2)
        total = f.tell()
        pos = 0
        while pos + 8 <= total and len(out) < 64:
            f.seek(pos)
            h = f.read(16)
            size, typ = struct.unpack(">I4s", h[:8])
            if size == 1:
                size = struct.unpack(">Q", h[8:16])[0]
            elif size == 0:
                size = total - pos
            if size < 8:
                break
            out.append((typ.decode("latin1"), pos, size))
            pos += size
    return out


def is_faststart(atoms):
    names = [a[0] for a in atoms]
    return "moov" in names and "mdat" in names and names.index("moov") < names.index("mdat")


def change_flags(step, win, step_tau, win_tau):
    """Per frame: True when it counts as changing.  step[i], win[i]: mean absolute differences (frame 0: nothing before,
    so changing)."""
    n = len(step)
    return [bool(i == 0 or step[i] > step_tau or win[i] > win_tau) for i in range(n)]


def static_runs(flags, min_frames=1):
    """[(first_frame, length)] of maximal runs of non-changing frames of at least min_frames frames."""
    runs, start = [], None
    for i, ch in enumerate(list(flags) + [True]):
        if not ch and start is None:
            start = i
        elif ch and start is not None:
            if i - start >= min_frames:
                runs.append((start, i - start))
            start = None
    return runs


def overlapping_shots(timing, first, length):
    last = first + length
    return [s["shot"] for s in timing["shots"] if s["start_frame"] < last and s["end_frame"] > first]


def tc(frame, fps=FPS):
    s = frame / fps
    return f"{int(s // 60)}:{s % 60:05.2f}"


def boundary_report(timing, step, tau):
    """[(shot, frame, mean abs diff, visible)] for every shot start but the first."""
    out = []
    for s in timing["shots"][1:]:
        f = s["start_frame"]
        d = float(step[f]) if f < len(step) else float("nan")
        out.append((s["shot"], f, d, d > tau))
    return out


def plate_share_report(timing, plan, exclude=()):
    cf, mf, share, shots = P.plate_share(timing, plan, exclude)
    return {"counted_frames": cf, "master_frames": mf, "counted_seconds": round(cf / FPS, 3),
            "master_seconds": round(mf / FPS, 3), "share": round(share, 4), "minimum": R_D4_MIN,
            "pass": share >= R_D4_MIN, "shots_counted": shots, "excluded": sorted(exclude)}


def r_f4_rows(info, atoms, size_min=(1920, 1080)):
    """[(name, ok, detail)] for R-F4 from ffprobe's video/audio stream dicts and the atom list."""
    v, a = info["video"], info["audio"]
    rows = []
    rows.append(("size >= %dx%d" % size_min, v["width"] >= size_min[0] and v["height"] >= size_min[1], f"{v['width']}x{v['height']}"))
    rows.append(("16:9", v["width"] * 9 == v["height"] * 16, f"{v['width']}:{v['height']}"))
    rows.append(("video H.264", v["codec_name"] == "h264", f"{v['codec_name']} {v.get('profile', '')}"))
    rows.append(("pixel format yuv420p", v.get("pix_fmt") == "yuv420p", str(v.get("pix_fmt"))))
    num, den = (int(x) for x in v["r_frame_rate"].split("/"))
    rows.append(("24 fps", den and num / den == FPS, v["r_frame_rate"]))
    rows.append(("audio AAC", bool(a) and a["codec_name"] == "aac", a["codec_name"] if a else "none"))
    rows.append(("audio 48 kHz", bool(a) and int(a["sample_rate"]) == 48000, a["sample_rate"] if a else "none"))
    rows.append(("faststart (moov before mdat)", is_faststart(atoms), " ".join(x[0] for x in atoms[:5])))
    return rows


# ---------------------------------------------------------------- media

def ffprobe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-show_format", "-of", "json", str(path)],
                       capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    return {"video": v, "audio": a, "duration": float(d["format"]["duration"]),
            "frames": int(v.get("nb_read_packets") or 0)}


class DecodeError(RuntimeError):
    """The decoder did not deliver a complete, clean stream of whole frames."""


def decode_small(path, n_hint=0):
    """uint8 array [frames, 90, 160]: every frame, grey, area-scaled.  Raises DecodeError when ffmpeg exits non-zero, delivers
    nothing, or its output ends inside a frame: a decode that did not finish is never read as a shorter film."""
    w, h = SMALL
    cmd = ["nice", "-n", "10", "ffmpeg", "-v", "error", "-threads", "2", "-i", str(path), "-map", "0:v:0",
           "-vf", f"scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    size = w * h
    chunks = []
    while True:
        b = p.stdout.read(size * 600)
        if not b:
            break
        chunks.append(np.frombuffer(b, dtype=np.uint8))
    rc = p.wait()
    rc = p.returncode if rc is None else rc
    arr = np.concatenate(chunks) if chunks else np.zeros(0, np.uint8)
    if rc != 0:
        raise DecodeError(f"ffmpeg exit status {rc} ({len(arr) // size} whole frames before it stopped)")
    if len(arr) == 0:
        raise DecodeError("ffmpeg delivered no frames")
    if len(arr) % size:
        raise DecodeError(f"ffmpeg output ends in a partial frame ({len(arr) % size} of {size} bytes after {len(arr) // size} whole frames)")
    return arr.reshape(-1, h, w)


def diffs(frames, win):
    """(step, win) arrays of mean absolute differences; index i compares frame i with i-1 and i-win (0 where none)."""
    f = frames.astype(np.int16)
    n = len(f)
    step = np.zeros(n, np.float32)
    wn = np.zeros(n, np.float32)
    if n > 1:
        step[1:] = np.abs(f[1:] - f[:-1]).mean(axis=(1, 2))
    if n > win:
        wn[win:] = np.abs(f[win:] - f[:-win]).mean(axis=(1, 2))
    return step, wn


def sidecar_refusal(master):
    """Why this file must not be checked as a release master, or None.  The sidecar written beside it by assemble.py
    (MASTER.sidecar.json) says plainly whether it is a release master; a rehearsal, a file built with the unreviewed-clip override
    or one that plays a slate says it is not.  No sidecar: it cannot be shown to be a release master, so it is refused (no bypass)."""
    side = Path(master).with_suffix(".sidecar.json")
    if not side.is_file():
        return f"no sidecar beside the file ({side.name}): it cannot be shown to be a release master"
    try:
        d = json.loads(side.read_text(encoding="utf-8"))
    except ValueError as e:
        return f"{side.name} is not readable JSON ({e}); the file's status cannot be established"
    if not isinstance(d, dict) or d.get("release_master") is not True:
        stamp = d.get("stamp") if isinstance(d, dict) else None
        return f"{side.name} says this file is not a release master" + (f": {stamp}" if stamp else " (it carries no release_master statement)")
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("master")
    ap.add_argument("--report")
    ap.add_argument("--timing", default=str(P.TIMING))
    ap.add_argument("--step-tau", type=float, default=0.10)
    ap.add_argument("--win-tau", type=float, default=0.50)
    ap.add_argument("--win", type=int, default=12)
    ap.add_argument("--exclude-shots", default="")
    ap.add_argument("--size-min", default="1920x1080")
    a = ap.parse_args(argv)
    why = sidecar_refusal(a.master)
    if why:
        print("REFUSED:", why)
        if a.report:
            Path(a.report).write_text(json.dumps({"master": str(a.master), "refused": why, "all_pass": False}, indent=1) + "\n", encoding="utf-8")
        return 1
    timing = P.load_timing(a.timing)
    plan = P.load_plan()
    size_min = tuple(int(x) for x in a.size_min.split("x"))
    info = ffprobe(a.master)
    atoms = read_atoms(a.master)
    result, ok_all = {"master": str(a.master), "sha256": P.sha256(a.master)}, True
    lines = []

    def line(s):
        lines.append(s)
        print(s)

    f4 = r_f4_rows(info, atoms, size_min)
    result["R-F4"] = [{"check": n, "pass": bool(ok), "detail": d} for n, ok, d in f4]
    for n, ok, d in f4:
        line(f"R-F4 {'PASS' if ok else 'FAIL'}  {n}: {d}")
        ok_all &= bool(ok)
    dur = info["duration"]
    d3 = D3_MIN <= dur <= D3_MAX
    line(f"R-D3 {'PASS' if d3 else 'FAIL'}  duration {dur:.3f} s ({int(dur // 60)}:{dur % 60:05.2f}); required 8:00 to 10:00")
    result["R-D3"] = {"duration_s": dur, "pass": d3}
    ok_all &= d3
    mf = timing["totals"]["master_frames"]
    fr = info["frames"] == mf
    line(f"frames {'PASS' if fr else 'FAIL'}  {info['frames']} video frames; timing v4 says {mf}")
    result["frames"] = {"found": info["frames"], "expected": mf, "pass": fr}
    ok_all &= fr
    if info["audio"]:
        ad = float(info["audio"].get("duration") or dur)
        av = abs(ad - dur) <= 0.1
        line(f"audio  {'PASS' if av else 'FAIL'}  audio stream {ad:.3f} s against container {dur:.3f} s")
        ok_all &= av
    t0 = __import__("time").time()
    try:
        frames = decode_small(a.master)
        derr = None
    except DecodeError as e:
        frames, derr = np.zeros((0, SMALL[1], SMALL[0]), np.uint8), str(e)
    dok = derr is None and len(frames) == mf
    line(f"decode {'PASS' if dok else 'FAIL'}  {len(frames)} frames decoded at {SMALL[0]}x{SMALL[1]} grey in "
         f"{__import__('time').time() - t0:.1f} s; timing v4 says {mf}" + (f"; {derr}" if derr else ""))
    result["decode"] = {"found": int(len(frames)), "expected": mf, "pass": bool(dok), "error": derr}
    ok_all &= dok
    if not dok:
        # nothing below can be trusted on a decode that failed or is the wrong length: stop, never report all_pass
        result["all_pass"] = False
        if a.report:
            Path(a.report).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
        line("RESULT NOT PASSED (the decode did not deliver exactly the timing's frames)")
        return 1
    step, win = diffs(frames, a.win)
    flags = change_flags(step, win, a.step_tau, a.win_tau)
    # boundaries
    br = boundary_report(timing, step, a.step_tau)
    quiet = [b for b in br if not b[3]]
    line(f"boundaries  {len(br)} shot starts checked; {len(quiet)} show no visible change at the cut (step difference <= {a.step_tau})")
    for shot, f, d, vis in quiet:
        line(f"  shot {shot:02d} starts at frame {f} ({tc(f)}): difference {d:.3f}")
    result["boundaries"] = {"checked": len(br), "no_visible_change": [{"shot": s, "frame": f, "diff": round(d, 4)} for s, f, d, v in quiet],
                            "min_diff": round(min(d for _, _, d, _ in br), 4)}
    # R-D1
    runs = static_runs(flags, int(STATIC_MAX_S * FPS) + 1)
    all_runs = static_runs(flags, 1)
    line(f"R-D1 (aid, thresholds step {a.step_tau}, window {a.win} frames {a.win_tau}, 160x90 grey, 0-255 scale)  "
         f"{'PASS' if not runs else 'FINDINGS'}  {len(runs)} static interval(s) longer than {STATIC_MAX_S:g} s; "
         f"static seconds in all runs > 1 s: {sum(l for _, l in all_runs if l > FPS) / FPS:.1f}")
    rows = []
    for first, length in runs:
        sh = overlapping_shots(timing, first, length)
        rows.append({"start_s": round(first / FPS, 3), "end_s": round((first + length) / FPS, 3), "seconds": round(length / FPS, 2),
                     "start_tc": tc(first), "end_tc": tc(first + length), "shots": sh})
        line(f"  {tc(first)} to {tc(first + length)}  {length / FPS:6.2f} s  shots {', '.join(f'{s:02d}' for s in sh)}")
    result["R-D1"] = {"step_tau": a.step_tau, "win_tau": a.win_tau, "win": a.win, "intervals_over_6s": rows,
                      "count": len(rows), "longest_s": round(max([l for _, l in all_runs] + [0]) / FPS, 2),
                      "note": "frame-difference aid; the independent reviewer on the master is the judge"}
    # R-D4
    excl = [int(x) for x in a.exclude_shots.split(",") if x.strip()]
    d4 = plate_share_report(timing, plan, excl)
    result["R-D4"] = d4
    line(f"R-D4 (from the plan) {'PASS' if d4['pass'] else 'FAIL'}  rendered Earth plates {d4['counted_seconds']} s of {d4['master_seconds']} s = "
         f"{d4['share'] * 100:.1f} % (at least 35 %); {len(d4['shots_counted'])} shots counted: "
         + ", ".join(f"{s:02d}" for s in d4["shots_counted"]) + (f"; excluded {excl}" if excl else ""))
    ok_all &= d4["pass"]
    ok_all &= not runs
    result["all_pass"] = bool(ok_all)
    if a.report:
        Path(a.report).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    line("RESULT " + ("PASS" if ok_all else "NOT PASSED (see lines above)"))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
