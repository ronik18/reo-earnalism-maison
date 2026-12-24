"""Batch 20261224b: v2 of the two scene 23 clips of batch 20261224a, for the findings of
repair-clip-review-20261224a.md. v1's scripts and media are untouched.

    python make_v2.py stills | clips | checks
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make as v1  # noqa: E402
import s12  # noqa: E402
import s14_v2  # noqa: E402

OUT = v1.TITLE / "review" / "repair-assets-20261224b"
S = s12.S


def lid(head, amount):
    """The eye in three clean cel states: open, lid half down, closed. Painted with flat skin colours; no blending."""
    if amount < 0.3:
        return head
    shp = head.shape
    out = head.copy()
    lit = np.median(head[163 * S:167 * S, 739 * S:742 * S].reshape(-1, 3), axis=0)     # the skin over the eye
    back = np.median(head[182 * S:188 * S, 724 * S:729 * S].reshape(-1, 3), axis=0)
    low = np.median(head[198 * S:202 * S, 735 * S:739 * S].reshape(-1, 3), axis=0)
    closed = amount >= 0.65
    if closed:
        eye = [(731.0, 172), (735.5, 172.5), (740, 170), (744.2, 171.5), (743.2, 179), (743.0, 184), (743.4, 188),
               (742.6, 192), (739, 194), (734.5, 191), (731.0, 182)]
    else:
        eye = [(731.0, 172), (735.5, 172.5), (740, 170), (744.2, 171.5), (743.2, 180), (739, 182.5), (732, 180)]
    c = s12.cover(shp, eye, smooth=False)
    yy, xx = (g.astype(np.float32) / S for g in np.mgrid[0:shp[0], 0:shp[1]])
    lower = np.clip((yy - 186.0) / 3.0, 0, 1)[..., None]
    col = lit * (1 - lower) + low * lower
    col[xx < 732.4] = back
    out = out * (1 - c[..., None]) + col * c[..., None]
    if closed:
        curve = [(732.0, 182.0), (735, 184.8), (738.5, 185.8), (741.4, 184.6), (743.8, 182.4)]
        out = s12.over(out, s12.INK, s12.line(shp, curve, 2.0, smooth=True))
    else:
        out = s12.over(out, s12.INK, s12.line(shp, [(732.0, 179.8), (736, 182.0), (740, 182.4), (744.0, 180.4)], 2.1, smooth=True))
    return out


s12.lid = lid
v1.OUT = OUT
v1.BOX0, v1.BOX1 = (220.0, 90.0, 1200.0, 641.25), (150.0, 50.0, 1230.0, 657.5)
v1.s14 = s14_v2
NAMES = {"THK-S23-12-head-bowed-v2": "THK-S23-12-head-bowed-v1", "THK-S23-14-kusum-veiled-v2": "THK-S23-14-kusum-veiled-v1"}
SLOTS = {new: v1.CLIPS[old] for new, old in NAMES.items()}


def layers_for(name):
    if "-12-" in name:
        return s12.build(v1.load(s12.SRC_REL, s12.SRC_SHA)), v1.frame12
    return s14_v2.build(v1.load(s14_v2.SRC_REL, s14_v2.SRC_SHA)), frame14


def frame14(layers, j):
    j_in, j_out = SLOTS["THK-S23-14-kusum-veiled-v2"]
    e = v1.smooth01((j - j_in) / float(j_out - j_in))
    box = [a + (b - a) * e for a, b in zip(v1.BOX0, v1.BOX1)]
    pic = s14_v2.state(layers, j - j_in)
    x0, y0, x1, y1 = (v * s14_v2.S for v in box)
    sx, sy = (x1 - x0) / v1.W, (y1 - y0) / v1.H
    m = np.array([[sx, 0, x0 + 0.5 * sx - 0.5], [0, sy, y0 + 0.5 * sy - 0.5]], np.float64)
    return v1.u8(cv2.warpAffine(pic, m, (v1.W, v1.H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT))


def stills():
    OUT.mkdir(parents=True, exist_ok=True)
    small = lambda p: v1.u8(cv2.resize(p, (1344, 768), interpolation=cv2.INTER_AREA))
    layers, _ = layers_for("-12-")
    cv2.imwrite(str(OUT / "f01s023-12-head-bowed-v2.png"), small(s12.state(layers, 1)))
    layers, _ = layers_for("-14-")
    cv2.imwrite(str(OUT / "f01s023-14-kusum-veiled-v2.png"), small(s14_v2.state(layers, 8)))


def clips(*names):
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (j_in, j_out) in SLOTS.items():
        if names and name not in names:
            continue
        layers, fn = layers_for(name)
        n = v1.write_clip(OUT / f"{name}.mp4", (fn(layers, j) for j in range(j_in - v1.HANDLE, j_out + v1.HANDLE + 1)))
        print(name, n, "frames", v1.sha256(OUT / f"{name}.mp4"))


def checks():
    res = {}
    for name, (j_in, j_out) in SLOTS.items():
        cap = cv2.VideoCapture(str(OUT / f"{name}.mp4"))
        frames = []
        while True:
            ok, f = cap.read()
            if not ok:
                break
            frames.append(f)
        steps = [float(cv2.absdiff(a, b).mean()) for a, b in zip(frames, frames[1:])]
        res[name] = {"film_frames_slot": [j_in, j_out], "handles_each_end": v1.HANDLE, "frames": len(frames),
                     "expected": j_out - j_in + 1 + 2 * v1.HANDLE, "max_step": round(max(steps), 3),
                     "max_step_at_decoded_frame": int(np.argmax(steps)) + 1,
                     "sha256": v1.sha256(OUT / f"{name}.mp4")}
    res["stills"] = {p.name: v1.sha256(p) for p in sorted(OUT.glob("*.png"))}
    (HERE / "results_v2.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"stills": stills, "clips": clips, "checks": checks}[sys.argv[1]](*sys.argv[2:])
