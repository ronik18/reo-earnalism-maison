#!/usr/bin/env python3
"""Derive a water mask from the NASA Blue Marble colour map (no separate land/sea data is used).

Usage: python derive_water_mask.py DAY_MAP.jpg OUT_MASK.png
Needs Pillow and numpy (both are in the render venv).

Method (a heuristic on colour, stated so nobody mistakes it for a survey of coastlines):
  A pixel is water when blue clearly exceeds red and is not below green:
      (B - R) >= 14  and  B >= G - 3  and  (B - R) >= 0.35 * (G - R) + 10 .
  Snow, ice and cloud-free desert/forest have B close to R or G above B, so they fail.
  The 0/1 result is blurred by a small box filter (about 1.5 px) so the specular transition is not a staircase.
Known weaknesses: shallow turquoise coasts (G slightly above B) are classed as land-like, so glint is weaker
there; large lakes get glint only where their colour is blue enough; sea ice and the Antarctic shelf are
land-like (correct: ice is not glossy water). Not validated against a coastline dataset.
Output: 8-bit greyscale PNG, 255 = water. Deterministic.
"""
import sys
import numpy as np
from PIL import Image, ImageFilter


def water_mask(rgb):
    a = rgb.astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return ((b - r) >= 14) & (b >= g - 3) & ((b - r) >= 0.35 * (g - r) + 10)


def main():
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr); return 2
    img = Image.open(sys.argv[1]).convert("RGB")
    m = water_mask(np.asarray(img))
    out = Image.fromarray((m * 255).astype(np.uint8), "L").filter(ImageFilter.BoxBlur(0.75))
    out.save(sys.argv[2])
    print(f"water fraction {m.mean():.3f} size {img.size}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
