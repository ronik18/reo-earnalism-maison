#!/usr/bin/env python3
"""Fill a clips folder and an audio file for a timed DRY RUN of the Earth-stops assembly (an animatic, never a candidate).

    python3 make_dryrun.py --out DIR --size 960x540            clips DIR/shot-NN.mp4 (65 of them)
    python3 make_dryrun.py --out DIR --audio-only              DIR/narration-placed.wav (the takes placed on timing v4)

Per shot, on timing v4's exact frame count (24 fps), whatever exists:
  * a finished vector clip (--diagrams, default the scratch rollout folders; the shot names are found from the file
    names): the clip is trimmed or its last frame held to timing v4's frame count (for this dry run ONLY: the clips were
    made to timing v3) and "DRY RUN" is burnt in;
  * a rendered Earth plate still (--plates, newest of plates4, plates3, plates2, plates1 for the plate the plan names):
    held still, "PLACEHOLDER STILL" burnt in with the plate id; moving-clip shots (MV-n) use a still too;
  * every other shot: a grey slate with the shot number, the plan's line, its mode and lane, and "DRY RUN".
Nothing here is a candidate for release; none of these files goes into git.  Audio: the twelve selected takes are placed
on the master's clock by timing v4's passage table (first word at its start), so the sound lines up with the pictures and
the captions by construction; narration-preview-v4.mp3 does not (it is 521.17 s against a last word at 524.24 s).
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import plan as P  # noqa: E402

SCRATCH = Path("/tmp/claude-0/s/225564268549/scratchpad")
DIAGRAM_DIRS = [SCRATCH / "look/rollout/clips", SCRATCH / "look/rollout/fix"]
PLATE_DIRS = [SCRATCH / f"render/plates{n}" for n in (4, 3, 2, 1)]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TAKES = P.EARTH / "voice/takes-20261217"
MV_STILL = {"MV-1": "PL-2", "MV-2": "PL-2", "MV-3": "PL-1"}


def ff(args, threads=2):
    r = subprocess.run(["nice", "-n", "10", "ffmpeg", "-hide_banner", "-v", "error", "-y", "-threads", str(threads), *args],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-1500:])


def find_diagrams(dirs=DIAGRAM_DIRS):
    out = {}
    for d in dirs:
        for p in sorted(Path(d).glob("shot-*-finished.mp4")):
            m = re.match(r"shot-(\d+)-finished\.mp4", p.name)
            if m:
                out[int(m.group(1))] = p      # a later folder (fix) overrides
    return out


def find_plate(pl, dirs=PLATE_DIRS):
    """Newest still of 'PL-n' (first id of a 'PL-a + PL-b' text) in the plate folders; None when there is none."""
    m = re.search(r"PL-(\d+)", pl)
    if not m:
        return None
    n = int(m.group(1))
    best = None
    for d in dirs:
        for p in Path(d).glob(f"pl-{n:02d}_*.png"):
            if best is None or p.stat().st_mtime > best.stat().st_mtime:
                best = p
    return best


def plate_for(row):
    t = row["plate"]
    if t.startswith("MV-"):
        return MV_STILL[t.split()[0]]
    return t


def clean(s):
    return re.sub(r"[^A-Za-z0-9 .,:;'\-+/()]", "", s)


def slate_text(shot, row, frames):
    return clean(f"SHOT {shot:02d}\n{row['line']}\n{row['mode']} {row['lane']} {row['template']}\n{frames} frames {frames / 24:.1f} s\nDRY RUN")


def label_filter(size, text_file, fontsize_div=22, box_y="h*0.06"):
    w, h = size
    return (f"drawtext=fontfile={FONT}:textfile={text_file}:fontcolor=white:fontsize={h // fontsize_div}:"
            f"box=1:boxcolor=black@0.6:boxborderw=8:x=(w-text_w)/2:y={box_y}")


def enc():
    return ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "24", "-an"]


def make_clip(shot, row, frames, size, out, work, diagrams, plates_dirs):
    w, h = size
    tf = Path(work) / f"label-{shot:02d}.txt"
    if shot in diagrams:
        tf.write_text("DRY RUN", encoding="utf-8")
        flt = f"scale={w}:{h},fps=24,tpad=stop_mode=clone:stop={frames},trim=end_frame={frames},setpts=PTS-STARTPTS,{label_filter(size, tf, 14, 'h*0.04')}"
        ff(["-i", str(diagrams[shot]), "-vf", flt, "-frames:v", str(frames), *enc(), str(out)])
        return "diagram"
    img = find_plate(plate_for(row), plates_dirs) if row["mode"] == "P" else None
    if img:
        tf.write_text(clean(f"PLACEHOLDER STILL {plate_for(row)}"), encoding="utf-8")
        ff(["-loop", "1", "-framerate", "24", "-i", str(img),
            "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,{label_filter(size, tf, 14, 'h*0.04')}",
            "-frames:v", str(frames), *enc(), str(out)])
        return "plate"
    tf.write_text(slate_text(shot, row, frames), encoding="utf-8")
    ff(["-f", "lavfi", "-i", f"color=c=0x555555:s={w}x{h}:r=24",
        "-vf", label_filter(size, tf, 18, "(h-text_h)/2"), "-frames:v", str(frames), *enc(), str(out)])
    return "slate"


def place_audio(timing, out_wav):
    """Mono-to-stereo 48 kHz wav of the selected takes at their places on the master's clock."""
    sr = 48000
    n = int(round(timing["totals"]["master_s"] * sr))
    mix = np.zeros((n, 2), np.float32)
    sel = json.loads((TAKES / "takes-v4.json").read_text())["selected"]
    for p in timing["passages"]:
        take = TAKES / f"{p['id']}-{sel[p['id']]}.mp3"
        scribe = json.loads(take.with_suffix(".scribe.json").read_text())
        w0 = next(x for x in scribe["words"] if x.get("type", "word") == "word")["start"]
        r = subprocess.run(["ffmpeg", "-v", "error", "-threads", "2", "-i", str(take), "-f", "f32le", "-ac", "2", "-ar", str(sr), "-"],
                           capture_output=True)
        a = np.frombuffer(r.stdout, np.float32).reshape(-1, 2)
        head = p["head_trim_ms"] / 1000
        # file time t sits at master time first_word_start + (t - w0); the kept part starts at head_trim
        t_file0 = head
        pos = p["first_word_start_ms"] / 1000 + (t_file0 - w0)
        i0 = int(round(t_file0 * sr))
        i1 = min(len(a), i0 + int(round((p["kept_ms"] / 1000 + (w0 - head if w0 < head else 0)) * sr)) + int(0.2 * sr))
        seg = a[i0:i1]
        s = int(round(pos * sr))
        if s < 0:
            seg, s = seg[-s:], 0
        e = min(n, s + len(seg))
        mix[s:e] += seg[:e - s]
    pk = float(np.abs(mix).max())
    if pk > 0.99:
        mix *= 0.99 / pk
    import wave
    with wave.open(str(out_wav), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", default="960x540")
    ap.add_argument("--audio-only", action="store_true")
    ap.add_argument("--only", help="comma list of shots (for tests)")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    timing = P.load_timing()
    if a.audio_only:
        place_audio(timing, out / "narration-placed.wav")
        print("wrote", out / "narration-placed.wav")
        return 0
    size = tuple(int(x) for x in a.size.split("x"))
    plan = P.load_plan()
    diagrams = find_diagrams()
    work = out / "_labels"
    work.mkdir(exist_ok=True)
    kinds = {}
    t0 = time.time()
    only = {int(x) for x in a.only.split(",")} if a.only else None
    for s in timing["shots"]:
        n = s["shot"]
        if only and n not in only:
            continue
        kinds[n] = make_clip(n, plan[n], s["frames"], size, out / f"shot-{n:02d}.mp4", work, diagrams, PLATE_DIRS)
    from collections import Counter
    print(f"clips in {time.time() - t0:.1f} s: {dict(Counter(kinds.values()))}")
    (out / "dryrun-kinds.json").write_text(json.dumps({f"{k:02d}": v for k, v in kinds.items()}, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
