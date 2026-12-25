#!/usr/bin/env python3
"""V22 second pass, shots 23 and 56: a finishing pass over the clips of base2356.py (the clips in use rebuilt with the shorter
viewpoint caption, proof review b). The caption stands at full strength from frame 0, also through the fade-up.

  P19  the inset's schematic globe is shaded as a lit sphere (its lines keep their strength); P29: shot 56's two dials
       get a dim lit face.
  P26  the first 8 frames come up from dim (22 to 23, 55 to 56).
  M5   shot 56: the inset and `at some longitudes, depends on how Earth stopped` (not narrated here) stand from the first
       frame; `rises in the western half of the horizon` from "rise" (frame 70; LR-064).  Both were about frame 90.

    s2356.py {23|56} --stills DIR F.. | --out       (python -B)
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
sys.path.insert(0, str(EARTH / "master-v19/composite"))
import rev_v19 as V19       # noqa: E402

W, H = 1920, 1080
BASE = EARTH / "media/composite-master-v22b/base2356"      # made by base2356.py; its manifests name the chain
SOURCE = {23: BASE / "shot-23.mov", 56: BASE / "shot-56.mov"}
CAPTION = (96, 806, 1180, 856)                    # the view caption's line (baseline 845) alone
GLOBE = {23: (193, 335, 75), 56: (193, 303, 75)}
DIALS, DR = ((1750, 330), (1750, 460)), 67
LINES_AT, LINES_RAMP = 70, 6                      # shot 56: the inset's new first frame
# the inset with its first statement, then the second statement; both clear of the Sun arrow
BOXES_A = ((96, 158, 380, 412), (380, 158, 1090, 266))
BOXES_B = ((380, 266, 1090, 344), (380, 344, 938, 412))
FADE_FROM = 0.28
LIGHT = np.array((-0.55, 0.50, 0.67), np.float32) / np.linalg.norm((-0.55, 0.50, 0.67))


def disc(cx, cy, R):
    y, x = np.mgrid[cy - R:cy + R + 1, cx - R:cx + R + 1].astype(np.float32)
    nx, ny = (x - cx) / R, -(y - cy) / R
    r = np.sqrt(nx * nx + ny * ny)
    nz = np.sqrt(np.clip(1 - r * r, 0, 1))
    ndl = np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2], 0, 1)
    spec = np.clip(nx * -0.30 + ny * 0.38 + nz * 0.875, 0, 1) ** 22
    return r, nz, ndl, spec, (slice(cy - R, cy + R + 1), slice(cx - R, cx + R + 1))


def shade_globe(planes, cx, cy, R):
    Y, U, V = (p for p in planes)
    r, nz, ndl, spec, s = disc(cx, cy, R)
    inside = np.clip((0.95 - r) * R / 2.0, 0, 1)
    k = (0.34 + 1.22 * ndl ** 0.9) * (0.68 + 0.32 * nz ** 0.5) + 0.55 * spec
    y = Y[s].astype(np.float32) - 64.0
    keep = np.clip((600.0 - y) / 100.0, 0, 1) * inside          # the bright lines and hatching are not dimmed
    Y[s] = np.clip(64.0 + y * (1.0 + (k - 1.0) * keep) + 0.5, 64, 940).astype(Y.dtype)
    cw = Y.shape[1] // U.shape[1]
    w = (1.0 + (np.minimum(k, 1.25) - 1.0) * keep)[:, (cx - R) % cw::cw]
    sl = (s[0], slice((cx - R + cw - 1) // cw, (cx - R + cw - 1) // cw + w.shape[1]))
    for C in (U, V):
        C[sl] = np.clip(512.0 + (C[sl].astype(np.float32) - 512.0) * w + 0.5, 64, 960).astype(C.dtype)


def ring(Y, cx, cy):
    r, _, _, _, s = disc(cx, cy, DR)
    m = (r > 0.80) & (r <= 1.0)
    return float(np.mean(Y[s][m].astype(np.float32) - 64.0))


def shade_dial(planes, cx, cy, a):
    Y, U, V = planes
    r, nz, ndl, spec, s = disc(cx, cy, DR)
    inside = np.clip((0.90 - r) * DR / 2.0, 0, 1)
    face = (14.0 + 62.0 * ndl ** 1.4 + 26.0 * spec) * 3.43 * inside * a
    y = Y[s].astype(np.float32) - 64.0
    under = np.clip((face - y) / 60.0, 0, 1)
    Y[s] = np.clip(64.0 + np.maximum(y, face) + 0.5, 64, 940).astype(Y.dtype)
    cw = Y.shape[1] // U.shape[1]
    w = under[:, (cx - DR) % cw::cw]
    sl = (s[0], slice((cx - DR + cw - 1) // cw, (cx - DR + cw - 1) // cw + w.shape[1]))
    U[sl] = np.clip(U[sl].astype(np.float32) + 16.0 * w + 0.5, 64, 960).astype(U.dtype)
    V[sl] = np.clip(V[sl].astype(np.float32) - 9.0 * w + 0.5, 64, 960).astype(V.dtype)


def fade_in(planes, i):
    if i >= 8:
        return
    x0, y0, x1, y1 = CAPTION
    kept = [planes[0][y0:y1, x0:x1].copy()]
    t = i / 8.0
    k = FADE_FROM + (1 - FADE_FROM) * t * t * (3 - 2 * t)
    Y, U, V = planes
    Y[...] = (64.0 + (Y.astype(np.float32) - 64.0) * k + 0.5).astype(Y.dtype)
    for C in (U, V):
        C[...] = (512.0 + (C.astype(np.float32) - 512.0) * k + 0.5).astype(C.dtype)
    now, was = Y[y0:y1, x0:x1], kept[0]           # the lettering (and its soft edge) keeps its own strength
    m = np.clip((was.astype(np.float32) - 180.0) / 240.0, 0, 1)
    now[...] = (now + (was.astype(np.float32) - now) * m + 0.5).astype(now.dtype)


def build(shot, stills):
    src = SOURCE[shot]
    clip = V19.Clip(src)
    late, peaks = None, None
    if shot == 56:
        rows = []
        for i, pl in enumerate(clip.frames()):
            rows.append([ring(pl[0], *c) for c in DIALS])
            if i == clip.n - 1:
                late = [p.copy() for p in pl]
        peaks = np.array(rows)

    def apply(planes, i):
        planes = list(planes)
        if shot == 56 and i < 100:                        # from frame 100 the clip has them at full strength itself
            t = max(0.0, min(1.0, (i - LINES_AT + 1) / LINES_RAMP))
            for a, boxes in ((1.0, BOXES_A), (t * t * (3 - 2 * t), BOXES_B)):
                for x0, y0, x1, y1 in (boxes if a else ()):   # lighten only: the Sun's halo under a box is never cut
                    Y, q = planes[0][y0:y1, x0:x1], late[0][y0:y1, x0:x1]
                    gain = np.clip(q.astype(np.float32) - Y.astype(np.float32), 0, None)
                    Y[...] = (Y + gain * a + 0.5).astype(Y.dtype)
                    cw = W // planes[1].shape[1]
                    w = a * np.clip(gain[:, ::cw] / 24.0, 0, 1)
                    for p, q in zip(planes[1:], late[1:]):
                        sl = (slice(y0, y1), slice(x0 // cw, x0 // cw + w.shape[1]))
                        o = p[sl].astype(np.float32)
                        p[sl] = (o + (q[sl].astype(np.float32) - o) * w + 0.5).astype(p.dtype)
        cx, cy, R = GLOBE[shot]
        shade_globe(planes, cx, cy, R)
        if shot == 56:
            for k, c in enumerate(DIALS):
                lo, hi = peaks[:, k].min(), peaks[:, k].max()
                a = float(np.clip((peaks[i, k] - lo) / max(1.0, hi - lo), 0, 1))
                if a > 0.02:
                    shade_dial(planes, c[0], c[1], a)
        fade_in(planes, i)

    change = {"P19": "inset globe shaded as a lit sphere", "P26": "first 8 frames fade up from 0.28",
              "driver": {"path": str(Path(__file__).resolve().relative_to(V19.ROOT)), "sha256": V19.R.sha(__file__)}}
    if shot == 56:
        change.update({"M5": f"inset and first statement from frame 0, second from frame {LINES_AT} (both were about 90)", "P29": "dim lit face under the two dials"})
    V19.encode(shot, clip, src, V19.R.sha(src), apply, stills, EARTH / "media/composite-master-v22b", change)


def main(argv):
    shot = int(argv[0])
    if argv[1] == "--stills":
        build(shot, (Path(argv[2]), [int(x) for x in argv[3:]]))
    else:
        build(shot, None)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
