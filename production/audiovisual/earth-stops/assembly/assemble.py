#!/usr/bin/env python3
"""Assemble the Earth-stops master from finished shot clips and one audio file, on timing v4.

    python3 assemble.py --clips DIR --audio FILE --out master.mp4 [--manifest master.manifest.json]
                        [--size 1920x1080] [--preset medium] [--crf 16] [--threads 2] [--pad-audio]

DIR holds one finished clip per shot of timing/timing-v4.json, named by shot number: shot-01.mp4 ... shot-65.mp4
(also accepted: 01.mp4, shot-01-finished.mp4).  Every clip must already be exactly its shot's frame count, the size
asked for (default 1920x1080) and 24 fps; one that is not is REFUSED, as is a missing shot, a surplus shot number, a
clip that is not H.264 video or has no video, or an audio file whose length is not the master's within 0.1 s
(--pad-audio accepts a shorter file and pads it with silence, never a longer one).  Nothing is re-timed, trimmed,
padded or scaled to make a clip fit: a wrong clip is a failure to be fixed at its source.

The clips are joined in order by hard cuts (no overlap, no dissolve: the plan's shot lengths are exact frames), the
video re-encoded once (libx264 high, yuv420p, 24 fps, closed 2-second GOP) and the audio to AAC 48 kHz stereo, with the
moov atom first (faststart), as R-F4 asks.  The result's frame count is verified against timing v4's master frames.
Writes MANIFEST (json): sha256 of every clip, the audio, the master and the timing file, the ffmpeg command, the ffmpeg
version, the clock times.  Wall time is printed.  Uses `nice`-friendly ffmpeg with -threads (default 2).
"""
import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import plan as P  # noqa: E402

NAME = re.compile(r"^(?:shot-)?(\d{1,2})(?:-finished)?\.mp4$")
AUDIO_TOL_S = 0.1


def probe(path):
    """{width, height, fps, frames, codec, pix_fmt, has_audio, duration} of a media file (frames counted by packets)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-show_format", "-of", "json", str(path)],
                       capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    out = {"has_audio": any(s["codec_type"] == "audio" for s in d["streams"]),
           "duration": float(d["format"].get("duration", 0))}
    if v:
        num, den = (int(x) for x in v["r_frame_rate"].split("/"))
        out.update(width=v["width"], height=v["height"], fps=num / den if den else 0.0, codec=v["codec_name"],
                   pix_fmt=v.get("pix_fmt"), frames=int(v.get("nb_read_packets") or 0))
    return out


def find_clips(folder):
    """{shot: Path} from a folder; ValueError for two files with one shot number."""
    found = {}
    for p in sorted(Path(folder).iterdir()):
        m = NAME.match(p.name)
        if m:
            n = int(m.group(1))
            if n in found:
                raise ValueError(f"two clips for shot {n}: {found[n].name} and {p.name}")
            found[n] = p
    return found


def validate(timing, clips, infos, size, fps=P.FPS):
    """List of refusal reasons, [] when every shot has exactly one right clip.  Pure: infos = {shot: probe dict}."""
    bad = []
    want = {s["shot"]: s["frames"] for s in timing["shots"]}
    for n in sorted(want):
        if n not in clips:
            bad.append(f"shot {n:02d}: no clip")
            continue
        i = infos[n]
        if "frames" not in i:
            bad.append(f"shot {n:02d}: no video stream")
            continue
        if i["codec"] != "h264":
            bad.append(f"shot {n:02d}: codec {i['codec']}, not h264")
        if i["frames"] != want[n]:
            bad.append(f"shot {n:02d}: {i['frames']} frames, timing v4 says {want[n]} (difference {i['frames'] - want[n]:+d})")
        if (i["width"], i["height"]) != size:
            bad.append(f"shot {n:02d}: {i['width']}x{i['height']}, not {size[0]}x{size[1]}")
        if abs(i["fps"] - fps) > 1e-6:
            bad.append(f"shot {n:02d}: {i['fps']:g} fps, not {fps}")
    for n in sorted(set(clips) - set(want)):
        bad.append(f"shot {n:02d}: a clip for a shot the plan does not have")
    return bad


def audio_problem(audio_info, master_s, pad):
    if not audio_info["has_audio"]:
        return "the audio file has no audio stream"
    d = audio_info["duration"]
    if d > master_s + AUDIO_TOL_S:
        return f"audio is {d:.3f} s, longer than the master's {master_s:.3f} s by more than {AUDIO_TOL_S} s"
    if d < master_s - AUDIO_TOL_S and not pad:
        return f"audio is {d:.3f} s, shorter than the master's {master_s:.3f} s by more than {AUDIO_TOL_S} s (--pad-audio pads with silence)"
    return None


def ffmpeg_version():
    return subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]


def build_command(listfile, audio, out, size, preset, crf, threads, master_s, fps=P.FPS):
    return ["nice", "-n", "10", "ffmpeg", "-hide_banner", "-y", "-threads", str(threads),
            "-f", "concat", "-safe", "0", "-i", str(listfile), "-i", str(audio),
            "-map", "0:v:0", "-map", "1:a:0",
            "-af", f"apad=whole_dur={master_s:.6f},atrim=0:{master_s:.6f},aresample=48000",
            "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-preset", preset, "-crf", str(crf),
            "-r", str(fps), "-g", str(2 * fps), "-keyint_min", str(fps), "-sc_threshold", "0",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", "-threads", str(threads), str(out)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--clips", required=True)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest")
    ap.add_argument("--timing", default=str(P.TIMING))
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--pad-audio", action="store_true")
    a = ap.parse_args(argv)
    size = tuple(int(x) for x in a.size.split("x"))
    timing = P.load_timing(a.timing)
    master_frames, master_s = timing["totals"]["master_frames"], timing["totals"]["master_frames"] / P.FPS
    clips = find_clips(a.clips)
    infos = {n: probe(p) for n, p in clips.items()}
    problems = validate(timing, clips, infos, size)
    ai = probe(a.audio)
    ap_ = audio_problem(ai, master_s, a.pad_audio)
    if ap_:
        problems.append(ap_)
    if problems:
        print(f"REFUSED: {len(problems)} problem(s); nothing was built")
        for p in problems:
            print("  -", p)
        return 1
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    listfile = out.with_suffix(".concat.txt")
    listfile.write_text("".join(f"file '{clips[s['shot']].resolve()}'\n" for s in timing["shots"]), encoding="utf-8")
    cmd = build_command(listfile, a.audio, out, size, a.preset, a.crf, a.threads, master_s)
    t0 = time.time()
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = subprocess.run(cmd, capture_output=True, text=True)
    wall = time.time() - t0
    if r.returncode != 0:
        print("ffmpeg failed:\n" + r.stderr[-2000:])
        return 2
    info = probe(out)
    if info["frames"] != master_frames:
        print(f"FAILED: the master has {info['frames']} frames, timing v4 says {master_frames}")
        return 3
    manifest = {
        "schema": "earth-stops.assembly-manifest/1", "built_utc": started, "wall_seconds": round(wall, 1),
        "timing": {"file": str(Path(a.timing).name), "sha256": P.sha256(a.timing), "master_frames": master_frames},
        "ffmpeg_version": ffmpeg_version(), "command": cmd, "size": list(size),
        "clips": {f"{n:02d}": {"file": clips[n].name, "sha256": P.sha256(clips[n]), "frames": infos[n]["frames"]} for n in sorted(clips)},
        "audio": {"file": Path(a.audio).name, "sha256": P.sha256(a.audio), "duration_s": ai["duration"]},
        "master": {"file": out.name, "sha256": P.sha256(out), "frames": info["frames"], "bytes": out.stat().st_size},
    }
    mpath = Path(a.manifest) if a.manifest else out.with_suffix(".manifest.json")
    mpath.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"built {out} ({info['frames']} frames) in {wall:.1f} s; manifest {mpath}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
