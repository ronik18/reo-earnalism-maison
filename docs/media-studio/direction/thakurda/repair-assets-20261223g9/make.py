#!/usr/bin/env python3
"""Thakurda scene 23, shot 3 (the laughing man), batch g9 (23 December 2026): his teeth, the whole shot. Deterministic; no generation.

    python3 make.py stills     # paints stills/
    python3 make.py clips      # renders clips/ and writes results.json
    python3 make.py checks     # decodes the clip and writes checks.json

Batch g8 repaired film frames 32289 to 32324, which is only where the returned excerpt starts. The timeline owner
says the shot starts at 32235. This batch covers 32235 to 32324 (90 frames) with 12 handle frames at each end.
The paint is batch g8's, unchanged (its make.py is imported): the two long corner teeth of the picked still 372f4bbf
painted out with the dark of his open mouth, nothing else touched.
The motion is the film's own renderer (eav/glide.py, a flat glide) with the shot's approved camera (zoom 0.03,
pan_x 0.05 px, ease both), so the still is resampled exactly as the shot was. One thing is fitted: when the ease runs.
  SEEN: film frames 32289 to 32324. The picked still was fitted to each of these 36 cut frames; the model below lies
        within 0.12 still pixels of the fitted widths.
  NOT SEEN: film frames 32235 to 32288. No file returned to this workstream shows them. They are the same curve run
        back to its start, which the fit puts 54 frames before 32289, the frame the timeline owner names as the cut.
Needs numpy, opencv-python-headless and ffmpeg, and this repository's eav package. Run from this folder; writes only here.
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
_spec = importlib.util.spec_from_file_location("make_g8", HERE.parent / "repair-assets-20261223g8" / "make.py")
g8 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g8)
sys.path.insert(0, str(ROOT / "skills" / "earnalism-audiovisual" / "software"))
from eav import glide  # noqa: E402  (the film's renderer: cover, overscan, warp_maps, smoother)

W, H, FPS, HEAD, TAIL = 1920, 1080, 24, 12, 12
STILL_REL, STILL_SHA, MOUTH_BOX = g8.STILL_REL, g8.STILL_SHA, g8.MOUTH_BOX
load_still, paint, sha256, decode = g8.load_still, g8.paint, g8.sha256, g8.decode
J_IN, J_OUT = 32235, 32324                       # the whole shot, as the timeline owner gives its first frame
SEEN_FROM = 32289                                # the first frame of the shot that any returned file shows
NAME = "THK-S23-3-laugh-teeth-v2"
WORDS = "এবং সেখানে হাসির উচ্ছ্বাস উন্মুক্ত করিয়া দিয়া"
ZOOM, PAN_X, NEAR_GAIN, EASE = 0.03, 0.05, 1.2, "both"      # shot 3 of production/audiovisual/thakurda/film/film-01/shots/f01s023.json
EASE_FRAMES = 89                                 # fitted on 32289 to 32324: the ease starts at J_IN and is complete at 32323; 32324 holds
GROW = 8                                         # frame pixels round the mouth that the two resamplings can carry a change into


def u8(a):
    return np.clip(np.asarray(a, np.float32) + 0.5, 0, 255).astype(np.uint8)


def painted():
    """The picked still and its repaint, as 8-bit pictures. Stops, before anything is written, on any change outside MOUTH_BOX."""
    still = load_still()
    pic, _ = paint(still.copy())                 # a painter that writes in place must not change both sides
    x0, y0, x1, y1 = MOUTH_BOX
    for a, b in ((pic, still), (u8(pic), u8(still))):
        diff = (a != b).any(axis=2) if a.ndim == 3 else a != b
        diff[y0:y1, x0:x1] = False
        if diff.any():
            raise SystemExit("the paint changed the picture outside the mouth box: nothing written")
    return u8(still), u8(pic)


def progress(j):
    """Eased progress of the push at film frame j: 0 before the shot and at its first frame, 1 from 32323 on."""
    t = min(1.0, max(0.0, (j - J_IN) / (EASE_FRAMES - 1.0)))
    return float(glide._ease(EASE, t))


_GRID = None


def frame_at(cover, j):
    """One frame as the film's flat glide makes it: the covered still scaled about the centre, cubic."""
    global _GRID
    if _GRID is None:
        _GRID = np.mgrid[0:H, 0:W].astype(np.float32)
    yy, xx = _GRID
    e = progress(j)
    base = glide.overscan(PAN_X, 0.0, NEAR_GAIN, size=(W, H))
    mx, my = glide.warp_maps(xx, yy, base * (1 + ZOOM * e), PAN_X * e, 0.0, size=(W, H))
    return cv2.remap(cover, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def mouth_in_frame(j):
    """MOUTH_BOX as it lies in the frame at film frame j, grown by GROW: x0, y0, x1, y1 (frame pixels)."""
    sh, sw = 768, 1344
    s = max(W / sw, H / sh)
    cw, ch = round(sw * s), round(sh * s)
    ox, oy = (cw - W) // 2, (ch - H) // 2
    e = progress(j)
    z = glide.overscan(PAN_X, 0.0, NEAR_GAIN, size=(W, H)) * (1 + ZOOM * e)
    x0, y0, x1, y1 = MOUTH_BOX
    fx = lambda x: ((x + 0.5) * cw / sw - 0.5 - ox + PAN_X * e - W / 2) * z + W / 2
    fy = lambda y: ((y + 0.5) * ch / sh - 0.5 - oy - H / 2) * z + H / 2
    return (int(np.floor(fx(x0))) - GROW, int(np.floor(fy(y0))) - GROW, int(np.ceil(fx(x1))) + GROW, int(np.ceil(fy(y1))) + GROW)


def span():
    return range(J_IN - HEAD, J_OUT + TAIL + 1)


def covers():
    """The two 1920x1080 pictures the glide moves: from the still and from its repaint (Lanczos, as the renderer covers)."""
    still, pic = painted()
    return glide.cover(still, W, H), glide.cover(pic, W, H)


def verify_frames(cov_still, cov_pic):
    """Every frame of the clip against the same frame made from the unpainted still: they may differ only round the mouth."""
    worst = 0
    for j in span():
        a, b = frame_at(cov_still, j), frame_at(cov_pic, j)
        diff = (a != b).any(axis=2)
        x0, y0, x1, y1 = mouth_in_frame(j)
        inside = int(diff[y0:y1, x0:x1].sum())
        diff[y0:y1, x0:x1] = False
        if diff.any():
            raise SystemExit(f"frame {j}: the repaint shows outside the mouth: nothing written")
        if not inside:
            raise SystemExit(f"frame {j}: the repaint does not show at all: nothing written")
        worst = max(worst, inside)
    return worst


def frames(cov_pic):
    for j in span():
        yield frame_at(cov_pic, j)


def write_clip(name, fr):
    out = HERE / "clips" / f"{name}.mp4"
    out.parent.mkdir(exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-threads", "2",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), str(out)], stdin=subprocess.PIPE)
    raw = hashlib.sha256()
    n = 0
    try:
        for f in fr:
            raw.update(f.tobytes())
            p.stdin.write(f.tobytes())
            n += 1
    finally:
        p.stdin.close()
        rc = p.wait()
    if rc:
        raise SystemExit(f"{name}: ffmpeg exit {rc}")
    return {"id": name, "file": out.name, "frames": n, "head": HEAD, "tail": TAIL, "bytes": out.stat().st_size,
            "sha256": sha256(out), "raw_frames_sha256": raw.hexdigest()}


def want_frames():
    return J_OUT - J_IN + 1 + HEAD + TAIL


def cmd_stills():
    still, pic = painted()
    (HERE / "stills").mkdir(exist_ok=True)
    p = HERE / "stills" / "f01s023-3-teeth-even.png"
    cv2.imwrite(str(p), pic)
    diff = np.abs(pic.astype(np.int16) - still.astype(np.int16)).max(axis=2)
    rec = {"still": STILL_REL, "still_sha256": STILL_SHA, "painted": p.name, "painted_sha256": sha256(p),
           "paint": "batch g8's make.py, unchanged", "pixels_changed_by_more_than_2": int((diff > 2).sum()), "mouth_box_xyxy": MOUTH_BOX,
           "motion": {"renderer": "skills/earnalism-audiovisual/software/eav/glide.py, flat glide", "zoom": ZOOM, "pan_x_px": PAN_X, "ease": EASE,
                      "ease_frames": EASE_FRAMES, "ease_starts_at": J_IN, "seen_in_the_cut_from": SEEN_FROM},
           "level": "none applied: the still as it is"}
    (HERE / "recipes.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(p.name, rec["painted_sha256"], rec["pixels_changed_by_more_than_2"])


def cmd_clips():
    cov_still, cov_pic = covers()
    most = verify_frames(cov_still, cov_pic)     # before the encoder is opened
    r = write_clip(NAME, frames(cov_pic))
    if r["frames"] != want_frames():
        raise SystemExit(f"{r['frames']} frames were written; the shot and handles need {want_frames()}")
    r.update({"j_in": J_IN, "j_out": J_OUT, "slot_frames": J_OUT - J_IN + 1, "seen_in_the_cut": [SEEN_FROM, J_OUT],
              "not_seen_in_any_returned_file": [J_IN, SEEN_FROM - 1], "scale_first": round(glide.overscan(PAN_X, 0.0, NEAR_GAIN, size=(W, H)), 5),
              "scale_last": round(glide.overscan(PAN_X, 0.0, NEAR_GAIN, size=(W, H)) * (1 + ZOOM), 5),
              "most_pixels_changed_in_a_frame": most, "words": WORDS})
    print(json.dumps(r, ensure_ascii=False), flush=True)
    (HERE / "results.json").write_text(json.dumps([r], indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def cmd_checks():
    r = json.loads((HERE / "results.json").read_text(encoding="utf-8"))[0]
    clip = HERE / "clips" / r["file"]
    if sha256(clip) != r["sha256"]:
        raise SystemExit("the clip is not the one results.json records (SHA-256 differs)")
    want = want_frames()
    if r.get("frames") != want:
        raise SystemExit(f"results.json declares {r.get('frames')} frames; the shot and handles need {want}")
    means, prev, repeats = [], None, 0
    for f in decode(clip):
        means.append(float(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).mean()))
        if prev is not None and np.abs(f.astype(np.int16) - prev).max() == 0:
            repeats += 1
        prev = f.astype(np.int16)
    if len(means) != want:
        raise SystemExit(f"the clip decodes to {len(means)} frames; the shot and handles need {want}")
    m = np.array(means)
    res = [{"id": r["id"], "decoded_frames": len(means), "expected_frames": want, "identical_neighbour_frames": repeats,
            "note": "the head handle holds the shot's first picture and the tail handle its last; the push is all but still in its first and last frames",
            "mean_luma_first_slot_frame": round(float(m[HEAD]), 2), "mean_luma_last_slot_frame": round(float(m[-TAIL - 1]), 2),
            "max_luma_step": round(float(np.abs(np.diff(m)).max()), 3)}]
    print(json.dumps(res[0]))
    (HERE / "checks.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "stills":
        cmd_stills()
    elif cmd == "clips":
        cmd_clips()
    elif cmd == "checks":
        cmd_checks()
    else:
        raise SystemExit(__doc__)
