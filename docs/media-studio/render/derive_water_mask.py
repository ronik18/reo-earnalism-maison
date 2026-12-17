#!/usr/bin/env python3
"""Derive a water mask from the NASA Blue Marble colour map (no separate land/sea data is used).

Usage: python derive_water_mask.py DAY_MAP.jpg OUT_MASK.png [--max-channel N]
Needs Pillow and numpy (both are in the render venv).
--max-channel N (round 8f, the second mask `water_mask_capped`): water also needs the pixel's largest channel to be at most N
(0..255). January snow is bright and slightly blue, so it passes the colour rule; open water on the BMNG map is dark (about
(2, 5, 20)). Without the option the output is the original rule's, byte for byte.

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


def water_mask(rgb, max_channel=None):
    a = rgb.astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = ((b - r) >= 14) & (b >= g - 3) & ((b - r) >= 0.35 * (g - r) + 10)
    if max_channel is not None:
        m &= a.max(axis=-1) <= max_channel
    return m


def main():
    args = sys.argv[1:]
    cap = None
    if len(args) == 4 and args[2] == "--max-channel":
        cap = int(args[3])
        if not 0 <= cap <= 255:
            print("--max-channel: 0..255", file=sys.stderr); return 2
        args = args[:2]
    if len(args) != 2:
        print(__doc__, file=sys.stderr); return 2
    img = Image.open(args[0]).convert("RGB")
    m = water_mask(np.asarray(img), cap)
    out = Image.fromarray((m * 255).astype(np.uint8), "L").filter(ImageFilter.BoxBlur(0.75))
    out.save(args[1])
    print(f"water fraction {m.mean():.3f} size {img.size}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
