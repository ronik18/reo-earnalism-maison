#!/usr/bin/env python3
"""Measures of an encoded package C clip (15, 16, 19) against the frames before encoding (run with python -I):
  pkgc_measure.py SHOT CLIP   integrity after encoding away from overlays, block-boundary ratio at 8 and 16 px before and after the encode
                              in the limb bands and the dark sky, legal-black and EBU R 103 share (10-bit decode). Frames are streamed one at a time."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import limb_measure as M    # noqa: E402  (this lane)
import pkgc as Q            # noqa: E402
import photo as X           # noqa: E402

REGIONS = {"limb_left_band": (380, 560, 300, 780), "limb_right_band": (1150, 1330, 300, 780), "dark_sky_left": (100, 300, 300, 560)}


def main():
    shot, clip = int(sys.argv[1]), Path(sys.argv[2])
    spec = Q.load(shot)
    enc = X.decode(clip)
    nf = len(enc)
    out = {"shot": shot, "frames": nf, "frames_expected": int(spec["frames"])}
    frees = []
    dith = Q.dither_declared(spec)
    mx_plain, off_plain = 0, 0
    d_sum, n_px, mx, p = 0.0, 0, 0, []
    ratios = {name: {"before_encode": {8: [], 16: []}, "after_encode": {8: [], 16: []}} for name in REGIONS}
    for i in range(nf):
        fr, a, _ = Q.render_frame(spec, i, True)
        free = a <= 0
        frees.append(free)
        if dith:        # declared dither mode: the pre-encode frame against the UNdithered plate, away from overlays
            dp = np.abs(fr.astype(np.int16) - Q.plate_layer(spec, i, plain=True).astype(np.int16)).max(axis=2)
            mx_plain = max(mx_plain, int(dp[free].max()) if free.any() else 0)
            off_plain += int(((dp > 1) & free).sum())
        fe = M.erode(free)
        d = np.abs(enc[i].astype(np.int16) - fr.astype(np.int16)).max(axis=2)[fe]
        d_sum += float(d.sum())
        n_px += d.size
        mx = max(mx, int(d.max()))
        p.append(float(np.percentile(d, 99.9)))
        if i % 4 == 0:
            for name, (x0, x1, y0, y1) in REGIONS.items():
                for lab, arr in (("before_encode", fr), ("after_encode", enc[i])):
                    for n in (8, 16):
                        ratios[name][lab][n].append(M.block_ratio(M.gray(arr[y0:y1, x0:x1]), n))
    out["integrity_after_encoding"] = {"max_diff_code_values": mx, "mean_diff_code_values": round(d_sum / n_px, 4), "p99.9_worst_frame": round(max(p), 1)}
    if dith:
        out["integrity_before_encoding"] = {"mode": "within one level", "dither": Q.DITHER_MODE, "max_diff_vs_undithered_plate": mx_plain,
                                            "pixels_more_than_one_level_off": off_plain}
    out["block_boundary_ratio"] = {name: {lab: {str(n): round(float(np.mean(v)), 3) for n, v in labs[lab].items()} for lab in labs} for name, labs in ratios.items()}
    out["legal_black_Y64_10bit"] = M.legal_black(clip, frees, nf)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
