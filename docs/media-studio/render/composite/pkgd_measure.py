#!/usr/bin/env python3
"""Measures of an encoded package-D clip (run with python -I):
  pkgd_measure.py SHOT CLIP   integrity after encoding away from overlays, block-boundary ratio at 8 and 16 px before and after the encode in the
                              limb bands and the dark sky, legal-black share (10-bit decode), the input-file continuity read from the frame
                              records beside the clip, the row report at the densest frame, the text clearance minimum (visible luma 6) and the
                              cue frames."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import limb_measure as M    # noqa: E402  (this lane)
import moving as V          # noqa: E402
import pkgd as D            # noqa: E402
import photo as X           # noqa: E402

REGIONS = {"limb_left_band": (380, 560, 300, 780), "limb_right_band": (1380, 1560, 300, 780), "dark_sky_left": (100, 300, 300, 560)}


def main():
    shot, clip = int(sys.argv[1]), Path(sys.argv[2])
    spec = D.load(shot)
    enc = X.decode(clip)
    nf = len(enc)
    out = {"shot": shot, "frames": nf, "frames_expected": int(spec["frames"])}
    pre = np.zeros_like(enc)
    frees = []
    for i in range(nf):
        fr, a, _ = D.render_frame(spec, i, True)
        pre[i] = fr
        frees.append(a <= 0)
    d_sum, n_px, mx, p = 0.0, 0, 0, []
    for i in range(nf):
        free = M.erode(frees[i])
        d = np.abs(enc[i].astype(np.int16) - pre[i].astype(np.int16)).max(axis=2)[free]
        d_sum += float(d.sum()); n_px += d.size; mx = max(mx, int(d.max()))
        p.append(float(np.percentile(d, 99.9)))
    out["integrity_after_encoding"] = {"max_diff_code_values": mx, "mean_diff_code_values": round(d_sum / n_px, 4), "p99.9_worst_frame": round(max(p), 1)}
    out["block_boundary_ratio"] = {}
    for name, (x0, x1, y0, y1) in REGIONS.items():
        out["block_boundary_ratio"][name] = {lab: {str(n): round(float(np.mean([M.block_ratio(M.gray(arr[i, y0:y1, x0:x1]), n) for i in range(0, nf, 4)])), 3)
                                                   for n in (8, 16)} for lab, arr in (("before_encode", pre), ("after_encode", enc))}
    out["legal_black_Y64_10bit"] = M.legal_black(clip, frees, nf)
    out["densest_frame"] = D.densest(spec)
    out["text_clearance_floor_6"] = D.text_distances(spec)
    out["clearance_minimum_px"] = min(v["worst_distance_px"] for v in out["text_clearance_floor_6"].values())
    out["cue_frames"] = {c["action"]: int(round(c["t"] * 24)) for c in spec["cues"]}
    rec = clip.with_name(f"shot-{shot:02d}.frame-records.json")
    if rec.exists():
        r = json.loads(rec.read_text())
        rows = r["frames"] if isinstance(r, dict) and "frames" in r else r
        nums = [x["input_number"] for x in rows]
        if spec.get("kind") == "pkgd-still":
            out["input_continuity"] = {"still_plate_file": nums[0], "all_frames_use_it": all(n == nums[0] for n in nums), "count": len(nums)}
        else:
          out["input_continuity"] = {"first": nums[0], "last": nums[-1], "count": len(nums),
                                     "consecutive": all(b - a == 1 for a, b in zip(nums, nums[1:])), "distinct": len(set(nums)) == len(nums)}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
