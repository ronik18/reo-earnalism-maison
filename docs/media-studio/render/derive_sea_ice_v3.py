#!/usr/bin/env python3
"""V11 sea ice (review finding V10-M2: the ice reads as a flat white cut-out, brighter than Greenland). Maker's state.

Usage: python -I derive_sea_ice_v3.py ICE_2048.tif DAY_8192_JUNE.png WATER_MASK.png OUT_DIR
Writes OUT_DIR/day_8192_june_ice.png, OUT_DIR/water_mask.png and OUT_DIR/sea-ice-v3.json. Deterministic.

Cause: the renderer multiplies the value of everything under the water mask by the look's water_value (3.5, to lift the dark
ocean). derive_sea_ice*.py lay the ice over water but leave the mask, so the ice (255 in the source) is rendered 3.5 times
brighter than Greenland (253) and clips to a flat white.
Change: (1) the water mask is taken down under the ice, so the ice gets the same surface treatment as land ice; at partly covered
edge texels the mask value is solved so that the rendered value is the area mix of lifted ocean and unlifted ice (no bright fringe).
(2) The edge is the v2 mend's smoothed source edge with a wider soft step (EDGE_KM 45, was 9). No texture is added: the source's
ice pixels are saturated white, so it holds none inside the pack. No new data.
"""
import hashlib
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import derive_sea_ice as D1     # noqa: E402
import derive_sea_ice_v2 as D2  # noqa: E402

D2.EDGE_KM = 45.0
WATER_VALUE = 3.5               # shots/pl-06.json surface.water_value, kept by every plate made from it


def lin(a):
    x = a / 255.0
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def lum(a):
    y = lin(a.astype(np.float32))
    return 0.2126 * y[..., 0] + 0.7152 * y[..., 1] + 0.0722 * y[..., 2]


def main(argv):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    if len(argv) != 5:
        print(__doc__, file=sys.stderr)
        return 2
    D1.check_record(argv[1])
    ice = np.asarray(Image.open(argv[1]).convert("RGB"))
    day = np.asarray(Image.open(argv[2]).convert("RGB"))
    water = np.asarray(Image.open(argv[3]).convert("L"))
    out_dir = argv[4]
    os.makedirs(out_dir, exist_ok=True)
    out, c, raw = D2.composite(day, ice, water)
    del raw
    mask = water.copy()
    rows = int(np.nonzero(c.max(axis=1) > 0)[0].max()) + 1
    for a in range(0, rows, 256):
        s = slice(a, min(a + 256, rows))
        cc = c[s].astype(np.float32)
        w = water[s].astype(np.float32) / 255.0
        lo, lt = lum(day[s]), lum(out[s])
        # the ice colour of this texel, recovered from the mix (white where the cover is too thin to recover it)
        ice_l = np.where(cc > 0.05, lum(np.clip((out[s] - day[s] * (1.0 - cc[..., None])) / np.maximum(cc, 0.05)[..., None], 0, 255)), 1.0)
        share = np.where(w > 0, np.clip(cc / np.maximum(w, 1e-6), 0, 1), 0.0)     # the cover as a share of the texel's water
        target = lo * (1.0 + (WATER_VALUE - 1.0) * w) * (1.0 - share) + ice_l * share
        solved = np.clip((target / np.maximum(lt, 1e-6) - 1.0) / (WATER_VALUE - 1.0), 0.0, 1.0)
        solved = np.minimum(solved, w)
        mask[s] = np.where(cc > 1.0 / 512, np.rint(solved * 255.0), water[s]).astype(np.uint8)
    Image.fromarray(out, "RGB").save(os.path.join(out_dir, "day_8192_june_ice.png"))
    Image.fromarray(mask, "L").save(os.path.join(out_dir, "water_mask.png"))
    sh = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    rec = {"schema": "earth-stops.sea-ice-v3/1", "inputs": {os.path.basename(p): sh(p) for p in argv[1:4]},
           "params": {"EDGE_KM": D2.EDGE_KM, "SIGMA_KM": D2.SIGMA_KM, "WATER_VALUE": WATER_VALUE},
           "outputs": {f: sh(os.path.join(out_dir, f)) for f in ("day_8192_june_ice.png", "water_mask.png")},
           "mask_texels_changed": int((mask != water).sum())}
    with open(os.path.join(out_dir, "sea-ice-v3.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
