#!/usr/bin/env python3
"""Thakurda scene 23, Kusum, batch g7 (23 December 2026): shot 6's wide again, for one fault. Deterministic; no generation.

    python3 make.py stills     # paints stills/
    python3 make.py clips      # renders clips/ and writes results.json
    python3 make.py checks     # decodes the clip and writes checks.json

Builds on ../repair-assets-20261223g6/make.py, whose drawing, room, camera, sob and grade are used unchanged.
One thing is added (retest P-01): her far arm now has its upper arm, from the elbow on the mat to her far shoulder.
While she lies with her face on that arm it is wholly under her head and neck, so the picture is batch g6's; when
her head and shoulders lift at the end of shot 6 the arm stays joined to her instead of ending in the open.
Earlier batches' files and clips are not touched.
Needs numpy, opencv-python-headless and ffmpeg. Run from this folder; writes only here.
"""
import importlib.util
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("make_g6", HERE.parent / "repair-assets-20261223g6" / "make.py")
m6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m6)
m5 = m6.m5
m5.HERE = HERE                                   # save() and write_clip() write here
g = m5.g
W, H, HEAD, TAIL = m6.W, m6.H, m6.HEAD, m6.TAIL
u8, sha256 = m6.u8, m6.sha256
SKIN, SKIN_SHADE = m6.SKIN, m6.SKIN_SHADE
ELBOW = ((592.0, 512.0), (592.0, 528.0))         # where the upper arm leaves the forearm, on the mat (fixed)
SHOULDER = (646.0, 512.0)                        # where it enters her far shoulder, under her neck; moves with her
ARM_W = 16.5
G6_PEN = m6.Pen


class Pen(G6_PEN):
    """Batch g6's pen. The first closed shape batch g6 draws is her far forearm; the upper arm goes in under it."""
    far_done = False

    def shape(self, pts, col, lw=m6.LW, curve=True):
        if self.far_done:
            return super().shape(pts, col, lw, curve)
        self.far_done = True
        assert tuple(pts[0]) == (596, 512) and len(pts) == 12, "batch g6's figure no longer starts with the far forearm"
        s = self.pose([SHOULDER], top=0.5)[0]
        e0, e1 = np.array(ELBOW[0], np.float32), np.array(ELBOW[1], np.float32)
        d = s - (e0 + e1) / 2
        n = np.array([-d[1], d[0]], np.float32) / max(float(np.hypot(*d)), 1e-6)
        if n[1] > 0:
            n = -n                                   # n points up
        ring = [e0, s + n * ARM_W / 2, s - n * ARM_W / 2, e1]
        al_u = super().shape(ring, SKIN, lw, curve=False)
        mid0, mid1 = (e0 + e1) / 2 + (0, 0.5), s + (0, 0.5)
        shade = self._alpha([np.array([mid0, mid1, s - n * ARM_W / 2, e1], np.float32)]) * al_u * 0.7      # her head shades its lower half
        self.c[:] = self.c * (1 - shade) + SKIN_SHADE * shade
        al = super().shape(pts, col, lw, curve)      # the forearm, as batch g6 draws it
        # the forearm's rounded end is the elbow: take its ink out where the two parts of the arm overlap
        h, w = self.c.shape[:2]
        xs = (np.arange(w, dtype=np.float32) / self.k + self.ox)[None, :, None]
        win = np.clip((xs - 592.0) / 1.0, 0, 1) * np.clip((606.0 - xs) / 1.0, 0, 1)
        m = al_u * win
        self.c[:] = self.c * (1 - m) + SKIN * m
        self.c[:] = self.c * (1 - shade * win) + SKIN_SHADE * shade * win
        return al


def figure(canvas, k, ox, oy, heave=0.0, lift=0.0):
    m6.Pen = Pen
    try:
        return m6.figure(canvas, k, ox, oy, heave, lift)
    finally:
        m6.Pen = G6_PEN


def wide_at(big, j, k=2, heave=None, lift=None):
    """Batch g6's wide at cut-j frame j with the joined arm: same room, push, sob clock and grade."""
    x0, y0, x1, y1 = m6.FIG_ROI
    roi = big[y0 * k:y1 * k, x0 * k:x1 * k].copy()
    figure(roi, k, x0, y0, heave=m5.sob5(j) if heave is None else heave, lift=m6.smooth(m6.lin(j, *m5.LIFT_T)) if lift is None else lift)
    keep = big[y0 * k:y1 * k, x0 * k:x1 * k].copy()
    big[y0 * k:y1 * k, x0 * k:x1 * k] = roi
    b = m5.wide_box(j) * k
    sx, sy = (b[2] - b[0]) / W, (b[3] - b[1]) / H
    M = np.array([[sx, 0, b[0] + (sx - 1) / 2], [0, sy, b[1] + (sy - 1) / 2]], np.float32)
    out = cv2.warpAffine(big, M, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    big[y0 * k:y1 * k, x0 * k:x1 * k] = keep
    return out * m5.WIDE_GAIN


def wide_frames(big, j_in, j_out):
    for j in range(j_in - HEAD, j_out + TAIL + 1):
        yield u8(wide_at(big, j))


NAME = "THK-F5-S6-kusum-wide-v3"
WORDS = "আমাকে হঠাৎ ঘরে প্রবেশ করিয়া হাসিতে দেখিয়া সে"


def cmd_clips():
    a, b = m5.S6_IN, m5.S6_OUT
    rb = lambda v: [round(float(x), 2) for x in v]
    r = m5.write_clip(NAME, wide_frames(m6.wide_big(), a, b))
    r.update({"j_in": a, "j_out": b, "enlargement": round(W / float(m5.wide_box(b + TAIL)[2] - m5.wide_box(b + TAIL)[0]), 3),
              "box_first": rb(m5.wide_box(a - HEAD)), "box_last": rb(m5.wide_box(b + TAIL)), "slot_frames": b - a + 1, "words": WORDS})
    print(json.dumps(r, ensure_ascii=False), flush=True)
    (HERE / "results.json").write_text(json.dumps([r], indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def cmd_checks():
    r = json.loads((HERE / "results.json").read_text(encoding="utf-8"))[0]
    means, prev, repeats = [], None, 0
    for f in g.decode(HERE / "clips" / r["file"]):
        means.append(g.luma(f))
        small = f[::8, ::8].astype(np.int16)
        if prev is not None and np.abs(small - prev).max() == 0:
            repeats += 1
        prev = small
    m = np.array(means)
    res = [{"id": r["id"], "decoded_frames": len(means), "expected_frames": r["frames"], "repeated_frames": repeats,
            "mean_luma_first_slot_frame": round(float(m[HEAD]), 2), "mean_luma_last_slot_frame": round(float(m[-TAIL - 1]), 2),
            "max_luma_step": round(float(np.abs(np.diff(m)).max()), 3)}]
    print(json.dumps(res[0]))
    (HERE / "checks.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


def still_at(heave, lift, k=2):
    big = cv2.resize(m6.plate()[0], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    x0, y0, x1, y1 = m6.FIG_ROI
    roi = big[y0 * k:y1 * k, x0 * k:x1 * k].copy()
    figure(roi, k, x0, y0, heave, lift)
    big[y0 * k:y1 * k, x0 * k:x1 * k] = roi
    return big


def cmd_stills():
    for nm, h, lf in (("rising-half", 0.1, 0.5), ("rising", 0.0, 1.0)):
        m5.save(f"f01s023-6-face-down-covered-arm-joined-{nm}", cv2.resize(still_at(h, lf), (1344, 768), interpolation=cv2.INTER_AREA) * m5.WIDE_GAIN)
    rec = {"added_to_batch_g6": "the far upper arm", "elbow_on_the_mat": ELBOW, "enters_her_shoulder_at": SHOULDER, "width_still_px": ARM_W,
           "rise_frames": m5.LIFT_T, "rise_degrees": 7.0, "everything_else": "batch g6's make.py, unchanged"}
    (HERE / "recipes.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    for q in sorted((HERE / "stills").glob("*.png")):
        print(q.name, sha256(q))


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
