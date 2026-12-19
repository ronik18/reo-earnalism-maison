#!/usr/bin/env python3
"""Clearance of overlay boxes from the plate's visible content, measured at the lane's floor (limbshots.VISIBLE_LUMA_8BIT: 8-bit luma 6 of 255 of
the plate window), exact Euclidean distance in px, worst frame (least distance) per item. Run with python -I:
  limb_clearance.py 56      the opaque inset panel, its statements' leaders, the free statements, the dial and the clock, the caption, the unit
  limb_clearance.py 23      the same for shot 23's stored layout (record only)
  limb_clearance.py 24      shot 24's inset box (record only; reads photo.py without changing it)"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import limbshots as L   # noqa: E402


def shot_limb(n: int, step: int = 4) -> dict:
    spec = L.load(n)
    nf = int(spec["frames"])
    frames = sorted(set(list(range(0, nf, step)) + [nf - 1]))
    worst: dict = {}
    for i in frames:
        vis = L.visible_mask(L.plate_layer(spec, i))
        items = {"inset_panel": tuple(spec["inset"]["box"])}
        for p in L.text_prims(spec, i / L.FPS, i):
            if p["alpha"] > 0.02 and p.get("part") != "tag":
                items[p["key"]] = L.P.text_box(p)
        for ld in spec["inset"].get("leaders", []):
            (ax, ay), (bx, by) = ld["from"], ld["to"]
            items[f"leader_{ld['s']}"] = (min(ax, bx), min(ay, by), max(ax, bx), max(ay, by))
        for k in ("dial", "clock"):
            if k in spec:
                e = spec[k]
                items[k] = (e["xy"][0], e["xy"][1], e["xy"][0] + e["size"], e["xy"][1] + e["size"])
        for k, b in items.items():
            d = L.box_distance(vis, b)
            if k not in worst or d < worst[k][0]:
                worst[k] = (round(d, 1), i)
    return {"shot": n, "floor": f"8-bit luma {L.VISIBLE_LUMA_8BIT}", "rule_px": L.CLEAR, "frames_sampled": len(frames),
            "worst_clearance_px_and_frame": worst}


def shot_24() -> dict:
    import photo as PH
    spec = PH.load()
    box = tuple(spec["inset"]["box"])
    nf = int(spec["frames"]) if "frames" in spec else 88
    worst = (1e9, -1)
    for i in range(0, nf, 4):
        d = L.box_distance(L.visible_mask(PH.photo_layer(spec, i)), box)
        worst = min(worst, (round(d, 1), i))
    return {"shot": 24, "floor": f"8-bit luma {L.VISIBLE_LUMA_8BIT}", "rule_px": L.CLEAR, "worst_clearance_px_and_frame": {"inset_box": worst}}


if __name__ == "__main__":
    n = int(sys.argv[1])
    print(json.dumps(shot_24() if n == 24 else shot_limb(n), indent=1))
