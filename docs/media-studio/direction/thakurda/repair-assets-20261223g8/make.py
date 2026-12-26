#!/usr/bin/env python3
"""Thakurda scene 23, shot 3 (the laughing man), batch g8 (23 December 2026): his teeth. Deterministic; no generation.

    python3 make.py stills     # paints stills/
    python3 make.py clips      # renders clips/ and writes results.json
    python3 make.py checks     # decodes the clip and writes checks.json

The shot in the cut (film frames 32289 to 32324) is a slow push on the picked still 372f4bbf. Finding R-1: the two
long pointed corner teeth read as fangs. Here the two corner teeth are painted out with the dark of his open mouth,
so the upper teeth are one even band that tapers to the corners of the mouth. Nothing else in the picture is touched.
The clip is rebuilt from that still with the shot's own motion, measured from the cut (see MOTION), so it carries no
logo and no caption: the timeline lays those.
Needs numpy, opencv-python-headless and ffmpeg. Run from this folder; writes only here.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
STILL_REL = "production/audiovisual/thakurda/stills/stills-42efe319-c2of2/f01s023-3--c3.png"
STILL_SHA = "372f4bbf460b8be453c4ea84227983b34acfd18b3d593070ae9f25b111f6fdea"
W, H, FPS, HEAD, TAIL = 1920, 1080, 24, 12, 12
J_IN, J_OUT = 32289, 32324
NAME = "THK-S23-3-laugh-teeth-v1"
WORDS = "এবং সেখানে হাসির উচ্ছ্বাস উন্মুক্ত করিয়া দিয়া"

# MOTION, measured on the cut's 36 frames (an affine fit of the still to each frame, logo and caption masked): a push
# about a fixed centre that eases out and then holds. Width of the still seen, in still pixels, t frames after 32289:
#   width(t) = 1266.79 + 11.00 * (1 - t/31)^2.1 for t < 31, then 1266.79. Largest error against the 36 fits: 0.07 px.
# Before 32289 (the head handle) the same curve runs on backwards; after 32324 (the tail handle) the picture holds.
CENTRE = (671.82, 383.17)
W_END, W_ADD, T_EASE, P_EASE = 1266.79, 11.00, 31.0, 2.1
ASPECT = 1.77745                                 # width over height of what the cut shows of the still
SKEW = (0.00006, -0.00083)                       # the fit's two off-diagonal terms, kept so the rebuilt frames lie on the cut's
# LEVEL: none is applied. The cut shows the still about 3 of 255 lower (B, G, R: 2.6, 2.7, 3.1), and most of that is the loss
# of this same encoding step: this clip, decoded, is 2.4, 1.4 and 2.3 lower than the frames given to the encoder.


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_still():
    p = ROOT / STILL_REL
    if sha256(p) != STILL_SHA:
        raise SystemExit("the picked still is not the one this was measured on")
    return cv2.imread(str(p)).astype(np.float32)


# The two corner teeth, in still pixels. Each shape lies wholly inside his open mouth: its upper side is the new lower
# edge of the upper teeth, rising to the corner of the mouth; the rest goes round the long tooth with room to spare.
LEFT = [(596.3, 373.2), (590.5, 372.4), (584.5, 370.6), (579.0, 367.8), (574.5, 364.2), (570.8, 360.0), (567.6, 355.6),
        (562.0, 356.5), (559.5, 366.0), (559.8, 398.0), (564.0, 409.0), (572.0, 412.5), (580.5, 409.0), (585.5, 398.0),
        (588.0, 386.0), (592.0, 379.0)]
RIGHT = [(686.0, 374.2), (692.0, 373.4), (698.0, 371.4), (703.5, 368.4), (708.0, 364.6), (711.6, 360.2), (714.6, 355.8),
         (720.5, 357.0), (724.5, 367.0), (724.6, 400.0), (721.0, 411.0), (713.5, 414.0), (705.5, 410.5), (700.0, 400.0),
         (697.0, 388.0), (691.0, 380.0)]
MOUTH_BOX = (540, 330, 745, 425)                 # x0, y0, x1, y1: the only part of the still that can change
SS = 8


def _alpha(shape):
    x0, y0, x1, y1 = MOUTH_BOX
    m = np.zeros(((y1 - y0) * SS, (x1 - x0) * SS), np.uint8)
    pts = np.array([[(x - x0) * SS, (y - y0) * SS] for x, y in shape], np.float32)
    # a closed smooth curve through the points
    n = len(pts)
    dense = []
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for t in np.linspace(0, 1, 12, endpoint=False):
            dense.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    cv2.fillPoly(m, [np.round(np.array(dense)).astype(np.int32)], 255, lineType=cv2.LINE_AA)
    a = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    return cv2.GaussianBlur(a, (0, 0), 0.55)     # the still's own edges are about this soft


def paint(still):
    """The still with the two long corner teeth painted out. Returns the picture and the mask of what changed."""
    x0, y0, x1, y1 = MOUTH_BOX
    out = still.copy()
    roi = out[y0:y1, x0:x1]
    changed = np.zeros(roi.shape[:2], np.float32)
    for shape in (LEFT, RIGHT):
        a = _alpha(shape)
        inside = a > 0.98
        lum = roi.mean(axis=2)
        dark = inside & (lum < 16)               # the mouth's own dark, inside this shape
        if dark.sum() < 40:
            raise SystemExit("too little of the mouth's dark inside a shape: the shapes do not fit this still")
        fill = np.median(roi[dark], axis=0)
        roi[:] = roi * (1 - a[..., None]) + fill * a[..., None]
        changed = np.maximum(changed, a)
    return out, changed


def painted():
    """The picked still and its repaint. Stops, before anything is written, on any change outside MOUTH_BOX."""
    still = load_still()
    pic, _ = paint(still.copy())          # a painter that writes in place must not change both sides
    x0, y0, x1, y1 = MOUTH_BOX
    diff = pic != still
    diff[y0:y1, x0:x1] = False
    if diff.any():
        raise SystemExit("the paint changed the picture outside the mouth box: nothing written")
    return still, pic


def width_at(t):
    return W_END + W_ADD * max(0.0, 1.0 - t / T_EASE) ** P_EASE


def matrix_at(j):
    """Still pixels to frame pixels at film frame j."""
    t = float(min(j, J_OUT) - J_IN)
    w = width_at(t)
    h = w / ASPECT
    sx, sy = W / w, H / h
    a = np.array([[sx, SKEW[0]], [SKEW[1], sy]], np.float64)
    tr = np.array([W / 2.0 - sx * CENTRE[0], H / 2.0 - sy * CENTRE[1]])      # as the fit has it: the skew terms act about the still's origin
    return np.hstack([a, tr[:, None]]).astype(np.float32)


def frame_at(pic, j):
    return cv2.warpAffine(pic, matrix_at(j), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def u8(a):
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


def frames(pic):
    for j in range(J_IN - HEAD, J_OUT + TAIL + 1):
        yield u8(frame_at(pic, j))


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


def box_at(j):
    m = matrix_at(j)
    inv = cv2.invertAffineTransform(m)
    a = inv @ np.array([0.0, 0.0, 1.0])
    b = inv @ np.array([W - 1.0, H - 1.0, 1.0])
    return [round(float(v), 2) for v in (a[0], a[1], b[0], b[1])]


def cmd_stills():
    still, pic = painted()
    (HERE / "stills").mkdir(exist_ok=True)
    p = HERE / "stills" / "f01s023-3-teeth-even.png"
    cv2.imwrite(str(p), u8(pic))
    diff = np.abs(pic - still).max(axis=2)
    x0, y0, x1, y1 = MOUTH_BOX
    outside = diff.copy()
    outside[y0:y1, x0:x1] = 0
    rec = {"still": STILL_REL, "still_sha256": STILL_SHA, "painted": p.name, "painted_sha256": sha256(p),
           "pixels_changed_by_more_than_2": int((diff > 2).sum()), "pixels_changed_outside_the_mouth_box": int((outside > 0).sum()),
           "mouth_box_xyxy": MOUTH_BOX, "shapes": {"left": LEFT, "right": RIGHT},
           "motion": {"centre": CENTRE, "width_end": W_END, "width_add": W_ADD, "ease_frames": T_EASE, "ease_power": P_EASE, "aspect": ASPECT, "skew": SKEW},
           "level": "none applied: the still as it is"}
    (HERE / "recipes.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(p.name, rec["painted_sha256"], rec["pixels_changed_by_more_than_2"], rec["pixels_changed_outside_the_mouth_box"])


def cmd_clips():
    _, pic = painted()
    r = write_clip(NAME, frames(pic))
    r.update({"j_in": J_IN, "j_out": J_OUT, "slot_frames": J_OUT - J_IN + 1, "box_first": box_at(J_IN - HEAD), "box_at_in": box_at(J_IN),
              "box_last": box_at(J_OUT + TAIL), "enlargement": round(W / W_END, 4), "words": WORDS})
    print(json.dumps(r, ensure_ascii=False), flush=True)
    (HERE / "results.json").write_text(json.dumps([r], indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def decode(path):
    cap = cv2.VideoCapture(str(path))
    while True:
        ok, f = cap.read()
        if not ok:
            break
        yield f


def cmd_checks():
    r = json.loads((HERE / "results.json").read_text(encoding="utf-8"))[0]
    clip = HERE / "clips" / r["file"]
    if sha256(clip) != r["sha256"]:
        raise SystemExit("the clip is not the one results.json records (SHA-256 differs)")
    want = J_OUT - J_IN + 1 + HEAD + TAIL
    if r.get("frames") != want:
        raise SystemExit(f"results.json declares {r.get('frames')} frames; the slot and handles need {want}")
    means, prev, repeats = [], None, 0
    for f in decode(clip):
        means.append(float(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).mean()))
        if prev is not None and np.abs(f.astype(np.int16) - prev).max() == 0:
            repeats += 1
        prev = f.astype(np.int16)
    if len(means) != want:
        raise SystemExit(f"the clip decodes to {len(means)} frames; the slot and handles need {want}")
    m = np.array(means)
    res = [{"id": r["id"], "decoded_frames": len(means), "expected_frames": want, "identical_neighbour_frames": repeats,
            "note": "the shot's own motion stops at film frame 32320; the frames after it, and the tail handle, hold one picture",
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
