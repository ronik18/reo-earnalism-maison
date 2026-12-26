#!/usr/bin/env python3
"""Round 8 part 2 (PL-6 sea ice, review N4 and P7): composite the sea-ice cover of NASA's 2002 Blue Marble
`land_ocean_ice_2048.tif` onto the June 2004 Blue Marble Next Generation 8192 working copy, over water only.

Usage: python -I derive_sea_ice.py ICE_2048.tif DAY_8192_JUNE.png WATER_MASK.png OUT.png
Needs Pillow and numpy (the render venv). Deterministic; no randomness.

What it does, and nothing more (assets.md section 0.5 is the record):
  1. Checks the ice file's bytes, sha256 and pixel size against the pinned record below (exit 1 on a mismatch).
  2. Ice rule, on the ice file's own 2048 x 1024 pixels: a pixel is ICE when its darkest channel is at least
     ICE_MIN_CHANNEL (200) and its channels differ by at most ICE_MAX_SPREAD (40) (bright and near-neutral: the file's
     ice and snow are white; its open ocean is dark navy, its land green or tan), AND its centre is at or poleward of
     ICE_MIN_LAT_N (50 degrees north). Antarctica and the southern sea ice are not used (PL-6 looks at the north pole).
  3. The 0/1 ice pixels are resampled to 8192 x 4096 bilinearly (wrap in longitude) to a cover fraction c, and the ice
     colour is the ice file's own colour resampled the same way.
  4. Cover only over water: c is multiplied by the water mask (0..1, derived from the January day map,
     derive_water_mask.py). Land, Greenland and the land snow of the June map are untouched.
  5. out = day x (1 - c) + ice_colour x c, rounded to 8 bits.
The result shows the 2002 composite's ice extent on a 2004 base at the ice file's 2048 px (about 20 km per pixel at the
equator); it is NOT a measured June ice extent.
"""
import hashlib
import os
import sys

import numpy as np

ICE_FILE = "land_ocean_ice_2048.tif"
ICE_URL = "https://assets.science.nasa.gov/content/dam/science/esd/eo/content-feature/bluemarble/images/land_ocean_ice_2048.tif"
ICE_BYTES = 2714554
ICE_SHA256 = "417bd479fac68003b8cf7e0b8fabc8d51137f14ff7aa76b460fa0ac813eafa88"
ICE_SIZE = (2048, 1024)
ICE_MIN_CHANNEL = 200
ICE_MAX_SPREAD = 40
ICE_MIN_LAT_N = 50.0


def ice_pixels(rgb):
    """(H, W) bool: the ice rule on an equirectangular RGB array (north up, row 0 at 90 N)."""
    a = rgb.astype(np.int16)
    mn = a.min(axis=-1); sp = a.max(axis=-1) - mn
    H = a.shape[0]
    lat = 90.0 - (np.arange(H) + 0.5) * 180.0 / H
    return (mn >= ICE_MIN_CHANNEL) & (sp <= ICE_MAX_SPREAD) & (lat[:, None] >= ICE_MIN_LAT_N)


def upsample_wrap(x, W2, H2):
    """Bilinear resample of an equirectangular (H, W[, C]) float array to (H2, W2[, C]); longitude wraps, latitude clamps."""
    flat = x.ndim == 2
    if flat:
        x = x[..., None]
    H, W = x.shape[:2]
    xs = (np.arange(W2) + 0.5) * W / W2 - 0.5
    ys = (np.arange(H2) + 0.5) * H / H2 - 0.5
    x0 = np.floor(xs).astype(np.int64); fx = (xs - x0)[None, :, None]
    y0 = np.floor(ys).astype(np.int64); fy = (ys - y0)[:, None, None]
    xa, xb = x0 % W, (x0 + 1) % W
    ya, yb = np.clip(y0, 0, H - 1), np.clip(y0 + 1, 0, H - 1)
    top = x[ya][:, xa] * (1 - fx) + x[ya][:, xb] * fx
    bot = x[yb][:, xa] * (1 - fx) + x[yb][:, xb] * fx
    out = top * (1 - fy) + bot * fy
    return out[..., 0] if flat else out


def composite(day, ice_rgb, water):
    """day (H2, W2, 3) uint8, ice_rgb (H, W, 3) uint8, water (H2, W2) uint8 0..255 -> (out uint8, cover float)."""
    H2, W2 = day.shape[:2]
    c = upsample_wrap(ice_pixels(ice_rgb).astype(np.float64), W2, H2) * (water.astype(np.float64) / 255.0)
    col = upsample_wrap(ice_rgb.astype(np.float64), W2, H2)
    out = day.astype(np.float64) * (1.0 - c[..., None]) + col * c[..., None]
    return np.clip(np.rint(out), 0, 255).astype(np.uint8), c


def check_record(path):
    b = open(path, "rb").read()
    h = hashlib.sha256(b).hexdigest()
    if len(b) != ICE_BYTES or h != ICE_SHA256:
        raise SystemExit(f"{path}: {len(b)} bytes, sha256 {h}; expected {ICE_BYTES}, {ICE_SHA256}")


def main(argv):
    if len(argv) != 5:
        print(__doc__, file=sys.stderr); return 2
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    check_record(argv[1])
    ice = Image.open(argv[1]).convert("RGB")
    if ice.size != ICE_SIZE:
        raise SystemExit(f"{argv[1]}: size {ice.size}, expected {ICE_SIZE}")
    day = np.asarray(Image.open(argv[2]).convert("RGB"))
    water = np.asarray(Image.open(argv[3]).convert("L"))
    out, c = composite(day, np.asarray(ice), water)
    Image.fromarray(out, "RGB").save(argv[4])
    H2 = day.shape[0]
    print(f"ice pixels (2048 map) {int(ice_pixels(np.asarray(ice)).sum())}; cover > 0.5 at 8192: {int((c > 0.5).sum())}; "
          f"cover at the pole row mean {c[:8].mean():.3f}; wrote {argv[4]} ({os.path.getsize(argv[4])} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
