#!/usr/bin/env python3
"""Measures of an encoded package B clip (26, 27, 46, 57) against the frames before encoding (run with python -I):
  pkgb_measure.py SHOT CLIP   integrity after encoding away from overlays, block-boundary ratio at 8 and 16 px before and after the
                              encode in the limb bands and the dark sky, legal-black and EBU R 103 share (10-bit decode)."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import limb_measure as M    # noqa: E402  (this lane)
import pkgb as B            # noqa: E402
import photo as X           # noqa: E402

REGIONS = {"limb_left_band": (380, 560, 300, 780), "limb_right_band": (1380, 1560, 300, 780), "dark_sky_left": (100, 300, 300, 560)}


def main():
    shot, clip = int(sys.argv[1]), Path(sys.argv[2])
    spec = B.load(shot)
    enc = X.decode(clip)
    nf = len(enc)
    out = {"shot": shot, "frames": nf, "frames_expected": int(spec["frames"])}
    pre = np.zeros_like(enc)
    frees = []
    for i in range(nf):
        fr, a, _ = B.render_frame(spec, i, True)
        pre[i] = fr
        frees.append(a <= 0)
    regions = dict(REGIONS)
    if spec["plate"].get("offset_px"):          # off-centre globe (26, 27): the limb bands follow the visible planet of the first frame
        import limbshots as L
        ys, xs = np.nonzero(L.visible_mask(B.plate_layer(spec, 0)))
        regions["limb_left_band"] = (int(xs.min()) + 10, int(xs.min()) + 190, 300, 780)
        regions["limb_right_band"] = (int(xs.max()) - 190, int(xs.max()) - 10, 300, 780)
        out["limb_band_columns"] = {"left": [regions["limb_left_band"][0], regions["limb_left_band"][1]], "right": [regions["limb_right_band"][0], regions["limb_right_band"][1]]}
    d_sum, n_px, mx, p = 0.0, 0, 0, []
    for i in range(nf):
        free = M.erode(frees[i])
        d = np.abs(enc[i].astype(np.int16) - pre[i].astype(np.int16)).max(axis=2)[free]
        d_sum += float(d.sum()); n_px += d.size; mx = max(mx, int(d.max()))
        p.append(float(np.percentile(d, 99.9)))
    out["integrity_after_encoding"] = {"max_diff_code_values": mx, "mean_diff_code_values": round(d_sum / n_px, 4), "p99.9_worst_frame": round(max(p), 1)}
    out["block_boundary_ratio"] = {}
    for name, (x0, x1, y0, y1) in regions.items():
        out["block_boundary_ratio"][name] = {lab: {str(n): round(float(np.mean([M.block_ratio(M.gray(arr[i, y0:y1, x0:x1]), n) for i in range(0, nf, 4)])), 3)
                                                   for n in (8, 16)} for lab, arr in (("before_encode", pre), ("after_encode", enc))}
    out["legal_black_Y64_10bit"] = M.legal_black(clip, frees, nf)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
