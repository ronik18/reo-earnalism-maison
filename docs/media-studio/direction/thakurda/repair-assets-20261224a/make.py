"""Batch 20261224a: zero-generation repairs for Thakurda (scene 23 shots 12 and 14; scene 20 shot 14).

    python make.py stills | clips | checks

Outputs go to production/audiovisual/thakurda/review/repair-assets-20261224a/ (media git-ignored there).
Both clips are silent, 1920x1080, 24 fps, clean (no logo, no caption), with 12 handle frames at each end.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
TITLE = ROOT / "production" / "audiovisual" / "thakurda"
OUT = TITLE / "review" / "repair-assets-20261224a"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "skills" / "earnalism-audiovisual" / "software"))
import s12  # noqa: E402
import s14  # noqa: E402
import s14guest  # noqa: E402
from eav import glide  # noqa: E402  (the film's renderer)

W, H, FPS, HANDLE = 1920, 1080, 24, 12
CLIPS = {
    "THK-S23-12-head-bowed-v1": (33058, 33102),
    "THK-S23-14-kusum-veiled-v1": (33161, 33298),
    "THK-F4-S14-guest-v5": (29216, 29339),
}
BOX0, BOX1 = (250.0, 70.0, 1130.0, 565.0), (200.0, 50.0, 1180.0, 601.25)      # shot 14 camera, source pixels


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(rel, sha, short=False):
    p = TITLE / rel
    got = sha256(p)[:len(sha)] if short else sha256(p)
    if got != sha:
        raise SystemExit(f"{rel}: hash {got} is not the recorded source {sha}: nothing written")
    return cv2.imread(str(p))


def u8(a):
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


def smooth01(t):
    return float(glide.smoother(min(1.0, max(0.0, t))))


def frame12(layers, j, cache={}):
    """Shot 12: the cut's own push (scale 1.03 to 1.0815 about the centre over 44 frames, fitted on the J4 draft);
    his head bows from 33068 to 33092."""
    bow = round(smooth01((j - 33068) / 24.0), 4)
    if bow not in cache:
        cache[bow] = glide.cover(u8(s12.state(layers, bow)), W, H)
    z = 1.03 * (1 + 0.05 * smooth01((j - 33058) / 43.0))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    mx, my = glide.warp_maps(xx, yy, z, 0.0, 0.0, size=(W, H))
    return cv2.remap(cache[bow], mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def frame14(layers, j):
    """Shot 14: a slow pull back from her, sobbing."""
    j_in, j_out = CLIPS["THK-S23-14-kusum-veiled-v1"]
    e = smooth01((j - j_in) / float(j_out - j_in))
    box = [a + (b - a) * e for a, b in zip(BOX0, BOX1)]
    pic = s14.state(layers, j - j_in)
    x0, y0, x1, y1 = (v * s14.S for v in box)
    sx, sy = (x1 - x0) / W, (y1 - y0) / H
    m = np.array([[sx, 0, x0 + 0.5 * sx - 0.5], [0, sy, y0 + 0.5 * sy - 0.5]], np.float64)
    return u8(cv2.warpAffine(pic, m, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT))


def frame_guest(layers, j):
    n, fr = layers
    return u8(fr(min(n - 1, max(0, j - CLIPS["THK-F4-S14-guest-v5"][0] + HANDLE))))


def layers_for(name):
    if "guest" in name:
        load(s14guest.SOURCE, "2f8ef8c0f99c0e01", short=True)
        return s14guest.build(), frame_guest
    if "-12-" in name:
        return s12.build(load(s12.SRC_REL, s12.SRC_SHA)), frame12
    return s14.build(load(s14.SRC_REL, s14.SRC_SHA)), frame14


def write_clip(path, frames):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-threads", "2",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), str(path)], stdin=subprocess.PIPE)
    n = 0
    for f in frames:
        p.stdin.write(f.tobytes())
        n += 1
    p.stdin.close()
    if p.wait():
        raise SystemExit(f"{path}: ffmpeg failed")
    return n


def stills():
    OUT.mkdir(parents=True, exist_ok=True)
    layers, _ = layers_for("-12-")
    cv2.imwrite(str(OUT / "f01s023-12-head-up.png"), u8(cv2.resize(s12.state(layers, 0), (1344, 768), interpolation=cv2.INTER_AREA)))
    cv2.imwrite(str(OUT / "f01s023-12-head-bowed.png"), u8(cv2.resize(s12.state(layers, 1), (1344, 768), interpolation=cv2.INTER_AREA)))
    layers, _ = layers_for("-14-")
    cv2.imwrite(str(OUT / "f01s023-14-kusum-veiled.png"), u8(cv2.resize(s14.state(layers, 8), (1344, 768), interpolation=cv2.INTER_AREA)))


def clips(*names):
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (j_in, j_out) in CLIPS.items():
        if names and name not in names:
            continue
        layers, fn = layers_for(name)
        n = write_clip(OUT / f"{name}.mp4", (fn(layers, j) for j in range(j_in - HANDLE, j_out + HANDLE + 1)))
        print(name, n, "frames", sha256(OUT / f"{name}.mp4"))


def checks():
    """Decode every clip again and record what can be measured."""
    res = {}
    for name, (j_in, j_out) in CLIPS.items():
        cap = cv2.VideoCapture(str(OUT / f"{name}.mp4"))
        frames = []
        while True:
            ok, f = cap.read()
            if not ok:
                break
            frames.append(f)
        steps = [float(cv2.absdiff(a, b).mean()) for a, b in zip(frames, frames[1:])]
        res[name] = {
            "film_frames_slot": [j_in, j_out], "handles_each_end": HANDLE,
            "trim": f"use decoded frames {HANDLE} to {HANDLE + j_out - j_in} inclusive (0-based) = film frames {j_in} to {j_out}",
            "frames": len(frames), "expected": j_out - j_in + 1 + 2 * HANDLE,
            "size": [frames[0].shape[1], frames[0].shape[0]],
            "mean_luma_first_slot": round(float(frames[HANDLE].mean()), 2),
            "mean_step": round(float(np.mean(steps)), 3), "max_step": round(float(np.max(steps)), 3),
            "max_step_at_decoded_frame": int(np.argmax(steps)) + 1,
            "identical_neighbours": sum(1 for v in steps if v == 0.0),
            "sha256": sha256(OUT / f"{name}.mp4"),
        }
    res["sources"] = {s12.SRC_REL: s12.SRC_SHA, s14.SRC_REL: s14.SRC_SHA, s14guest.SOURCE: sha256(TITLE / s14guest.SOURCE)}
    res["stills"] = {p.name: sha256(p) for p in sorted(OUT.glob("*.png"))}
    (HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"stills": stills, "clips": clips, "checks": checks}[sys.argv[1]](*sys.argv[2:])
