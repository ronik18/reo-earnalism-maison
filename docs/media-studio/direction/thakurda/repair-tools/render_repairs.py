#!/usr/bin/env python3
"""Thakurda repair assets: re-frame an existing still into an isolated clip for one timeline slot.

No generation: every frame is one resampling (bicubic, the resampler of eav.glide) of a rectangle of an existing
still, moved from `box0` to `box1`. Output is what eav.film.render_shot caches for a shot: 1920x1080, 24 fps,
libx264 preset medium crf 15, yuv420p, no audio, no caption. The clip carries `head` and `tail` handle frames around
the slot; the move runs over handles and slot together, so a cut moved by a few frames stays on a moving camera.

    python3 render_repairs.py --recipes ../repair-assets-20261222.json --root <title root> --out <folder>
        [--only ID ...] [--slot ID=IN:OUT]   # IN and OUT are cut-j frame numbers, OUT inclusive

Reads the title root, writes only under --out. Needs numpy, opencv-python-headless and ffmpeg.
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np

W, H, FPS = 1920, 1080, 24


def smoother(t):
    return t * t * t * (t * (6 * t - 15) + 10)


def ease(kind, t, hold=0.0):
    """Progress 0..1 at time fraction t. both: smootherstep (the film's glide); in: from rest, accelerating;
    linear; still: no move; hold_then: nothing for the first `hold` fraction, then smootherstep."""
    if kind == "both":
        return smoother(t)
    if kind == "in":
        return t * t
    if kind == "linear":
        return t
    if kind == "still":
        return 0.0
    if kind == "hold_then":
        return 0.0 if t <= hold else smoother((t - hold) / (1 - hold))
    raise ValueError(f"unknown ease {kind!r}")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check_box(box, size, rows, name):
    x0, y0, x1, y1 = box
    sw, sh = size
    top, bot = rows
    if x0 < -0.01 or x1 > sw + 0.01 or y0 < top - 0.01 or y1 > bot + 1.01:
        raise ValueError(f"{name}: box {box} leaves the picture area x 0..{sw}, y {top}..{bot + 1}")
    if abs((x1 - x0) / (y1 - y0) - W / H) > 0.004:
        raise ValueError(f"{name}: box {box} is not 16:9")


def frame_at(src, box, sharpen=0.0):
    x0, y0, x1, y1 = box
    xs = x0 + (np.arange(W, dtype=np.float32) + 0.5) * ((x1 - x0) / W) - 0.5
    ys = y0 + (np.arange(H, dtype=np.float32) + 0.5) * ((y1 - y0) / H) - 0.5
    mx, my = np.meshgrid(xs.astype(np.float32), ys.astype(np.float32))
    out = cv2.remap(src, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    if sharpen:
        blur = cv2.GaussianBlur(out, (0, 0), 1.2)
        out = cv2.addWeighted(out, 1 + sharpen, blur, -sharpen, 0)
    return out


def render(recipe, root, out_dir, slot=None):
    rid = recipe["id"]
    src_path = Path(root) / recipe["source"]
    got = sha256(src_path)
    if got != recipe["source_sha256"]:
        raise ValueError(f"{rid}: source {recipe['source']} is {got[:16]}, recipe wants {recipe['source_sha256'][:16]}")
    src = cv2.imread(str(src_path))
    size = (src.shape[1], src.shape[0])
    rows = recipe.get("picture_rows", [0, src.shape[0] - 1])
    b0, b1 = np.array(recipe["box0"], np.float64), np.array(recipe["box1"], np.float64)
    check_box(b0, size, rows, rid + " box0")
    check_box(b1, size, rows, rid + " box1")
    j_in, j_out = slot or (recipe["j_in"], recipe["j_out"])
    n_slot = j_out - j_in + 1
    head, tail = recipe.get("head", 12), recipe.get("tail", 12)
    n = head + n_slot + tail
    out = Path(out_dir) / f"{rid}.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), str(out)], stdin=subprocess.PIPE)
    raw = hashlib.sha256()
    hold = recipe.get("hold_frames", 0)
    try:
        for i in range(n):
            if recipe["ease"] == "hold_then":   # the hold is counted from the slot's first frame
                t = min(1.0, max(0.0, (i - head) / max(1, n_slot + tail - 1)))
                e = ease("hold_then", t, hold / max(1, n_slot + tail - 1))
            else:
                e = ease(recipe["ease"], i / max(1, n - 1))
            f = frame_at(src, b0 + (b1 - b0) * e, recipe.get("sharpen", 0.0))
            raw.update(f.tobytes())
            p.stdin.write(f.tobytes())
    finally:
        p.stdin.close()
        rc = p.wait()
    if rc:
        raise ValueError(f"{rid}: ffmpeg exit {rc}")
    return {"id": rid, "file": out.name, "frames": n, "head": head, "slot_frames": n_slot, "tail": tail,
            "j_in": j_in, "j_out": j_out, "sha256": sha256(out), "raw_frames_sha256": raw.hexdigest(),
            "enlargement": round(W / float(min(b0[2] - b0[0], b1[2] - b1[0])), 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--recipes", required=True)
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--slot", action="append", default=[])
    a = ap.parse_args()
    doc = json.loads(Path(a.recipes).read_text(encoding="utf-8"))
    slots = {}
    for s in a.slot:
        k, v = s.split("=")
        slots[k] = tuple(int(x) for x in v.split(":"))
    Path(a.out).mkdir(parents=True, exist_ok=True)
    res = []
    for r in doc["assets"]:
        if a.only and r["id"] not in a.only:
            continue
        res.append(render(r, a.root, a.out, slots.get(r["id"])))
        print(json.dumps(res[-1]))
    (Path(a.out) / "render-result.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
