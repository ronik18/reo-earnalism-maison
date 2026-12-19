#!/usr/bin/env python3
"""Round 5: clean the derived cloud map (clouds_map.png -> clouds_map_r5.png). Invents no cloud detail.

HISTORY (round 6): kept for the record only. It cleaned the estimated cloud map of rounds 2 to 5; the film now uses NASA's own
cloud_combined map unfiltered (no floor, opening or blur), so nothing in the render path reads this script's output.

Usage: python clean_cloud_map.py CLOUDS_IN.png CLOUDS_OUT.png
Needs Pillow and numpy. Deterministic. The input is the round-2 estimate from derive_cloud_map.py (kept unchanged
as history; the registry in earth_spec.py no longer names either file).

Steps, in this order (all in texels of the 3840 x 1920 equirectangular map; longitude wraps, latitude clamps):
  1. Higher floor: a' = max(a - FLOOR, 0) / (1 - FLOOR) with FLOOR 0.10 (on top of the derivation's own 0.12):
     the faint false cloud from colour differences between the two NASA products is dropped.
  2. Morphological opening (grey-scale erosion then dilation) with a disc of radius 2.5 texels (21 offsets): bright
     specks narrower than about 5 texels (50 km) are removed, which is the "confetti"; larger shapes keep their extent.
  3. Gaussian blur, sigma 1.2 texels, so cloud edges fall off over 2 to 3 texels instead of cutting at the shader's
     contrast threshold.
What it costs: real small cumulus fields under 50 km are removed with the false ones (the 3840 px estimate cannot
tell them apart), and every edge is softer than the data.
"""
import sys

import numpy as np
from PIL import Image

FLOOR = 0.10
OPEN_RADIUS = 2.5
BLUR_SIGMA = 1.2


def _shift(a, dy, dx):
    """a shifted by (dy, dx): longitude (x) wraps, latitude (y) repeats the edge row."""
    out = np.roll(a, dx, axis=1)
    if dy > 0:
        out = np.concatenate([np.repeat(out[:1], dy, axis=0), out[:-dy]], axis=0)
    elif dy < 0:
        out = np.concatenate([out[-dy:], np.repeat(out[-1:], -dy, axis=0)], axis=0)
    return out


def disc_offsets(radius):
    r = int(np.floor(radius))
    return [(dy, dx) for dy in range(-r, r + 1) for dx in range(-r, r + 1) if dy * dy + dx * dx <= radius * radius]


def opening(a, radius):
    offs = disc_offsets(radius)
    ero = np.min(np.stack([_shift(a, dy, dx) for dy, dx in offs]), axis=0)
    return np.max(np.stack([_shift(ero, dy, dx) for dy, dx in offs]), axis=0)


def gaussian(a, sigma):
    r = int(np.ceil(3 * sigma))
    x = np.arange(-r, r + 1)
    k = np.exp(-0.5 * (x / sigma) ** 2); k /= k.sum()
    tmp = sum(w * _shift(a, 0, int(dx)) for w, dx in zip(k, x))
    return sum(w * _shift(tmp, int(dy), 0) for w, dy in zip(k, x))


def clean(a):
    """a: float array 0..1 (cloud cover estimate). Returns the cleaned map, 0..1."""
    a = np.maximum(a - FLOOR, 0.0) / (1.0 - FLOOR)
    a = opening(a, OPEN_RADIUS)
    return np.clip(gaussian(a, BLUR_SIGMA), 0.0, 1.0)


def main():
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    a = np.asarray(Image.open(sys.argv[1]).convert("L"), dtype=np.float64) / 255.0
    b = clean(a)
    Image.fromarray((b * 255.0 + 0.5).astype(np.uint8), "L").save(sys.argv[2])
    print(f"mean cover {a.mean():.4f} -> {b.mean():.4f}; texels above 0.5: {(a > 0.5).mean():.4f} -> {(b > 0.5).mean():.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
