#!/usr/bin/env python3
"""Measures of the encoded shot 24 against the frames before encoding (run with python -I): integrity after encoding, frame-to-frame
change in the dark ground and the band, block-boundary ratio, and the evidence sheets.  photo_measure.py CLIP [--sheet DIR]"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import photo as X   # noqa: E402

REGIONS = {"dark_ground_below": (0, 1920, 660, 790), "dark_sky_left": (0, 700, 170, 440), "band": (0, 1920, 480, 620)}


def gray(a):
    return a.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)


def block_ratio(g, n):
    d = np.abs(np.diff(g, axis=1))
    cols = np.arange(d.shape[1])
    at = d[:, cols % n == n - 1].mean()
    off = d[:, cols % n != n - 1].mean()
    return float(at / off) if off > 0 else float("nan")


def main():
    clip = Path(sys.argv[1])
    spec = X.load()
    enc = X.decode(clip)
    nf = len(enc)
    pre, frees = [], []
    for i in range(nf):
        fr, a, _ = X.render_frame(spec, i, True)
        pre.append(fr)
        frees.append(a <= 0)
    pre = np.stack(pre)
    out = {"frames": nf}
    # integrity after encoding, away from overlays (alpha zero and 4 px clear of any overlay)
    def binary_erosion(m, iterations=4):
        r = m.copy()
        for _ in range(iterations):
            q = r.copy()
            q[1:] &= r[:-1]; q[:-1] &= r[1:]; q[:, 1:] &= r[:, :-1]; q[:, :-1] &= r[:, 1:]
            r = q
        return r
    d_all, n_all, mx = 0.0, 0, 0
    for i in range(nf):
        free = binary_erosion(frees[i], iterations=4)
        d = np.abs(enc[i].astype(np.int16) - pre[i].astype(np.int16)).max(axis=2)[free]
        d_all += float(d.sum())
        n_all += d.size
        mx = max(mx, int(d.max()))
    out["integrity_after_encoding"] = {"max_diff_code_values": mx, "mean_diff_code_values": round(d_all / n_all, 4)}
    # frame to frame change per region: before encoding and after, and the churn the codec adds
    out["frame_to_frame"] = {}
    for name, (x0, x1, y0, y1) in REGIONS.items():
        p = pre[:, y0:y1, x0:x1].astype(np.float32).mean(axis=3)
        e = enc[:, y0:y1, x0:x1].astype(np.float32).mean(axis=3)
        dp = np.abs(np.diff(p, axis=0))
        de = np.abs(np.diff(e, axis=0))
        churn = np.abs((e[1:] - e[:-1]) - (p[1:] - p[:-1]))
        out["frame_to_frame"][name] = {
            "mean_change_before_encode": round(float(dp.mean()), 3), "mean_change_after_encode": round(float(de.mean()), 3),
            "codec_churn_mean": round(float(churn.mean()), 3), "codec_churn_p99.9": round(float(np.percentile(churn, 99.9)), 2),
            "codec_churn_max": round(float(churn.max()), 1),
            "per_frame_churn_mean_max": round(float(churn.mean(axis=(1, 2)).max()), 3),
            "static_second_difference_before": round(float(np.abs(p[2:] - 2 * p[1:-1] + p[:-2]).mean()), 3),
            "static_second_difference_after": round(float(np.abs(e[2:] - 2 * e[1:-1] + e[:-2]).mean()), 3)}
    # block boundary ratio (1.0 = no block lattice) on every 4th frame
    out["block_boundary_ratio"] = {}
    for name, (x0, x1, y0, y1) in REGIONS.items():
        r = {}
        for lab, arr in (("before_encode", pre), ("after_encode", enc)):
            r[lab] = {str(n): round(float(np.mean([block_ratio(gray(arr[i, y0:y1, x0:x1]), n) for i in range(0, nf, 4)])), 3) for n in (8, 16)}
        out["block_boundary_ratio"][name] = r
    print(json.dumps(out, indent=1))
    if "--sheet" in sys.argv:
        D = Path(sys.argv[sys.argv.index("--sheet") + 1])
        D.mkdir(parents=True, exist_ok=True)
        np.save(D / "pre24.npy", pre[[0, 40, 87]]); np.save(D / "enc24.npy", enc[[0, 40, 87]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
