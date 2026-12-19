#!/usr/bin/env python3
"""Derive a soft night-light radiance map from the NASA night map (round 3).

Usage: python derive_night_soft.py NIGHT.jpg OUT.png [floor ceiling]      (Pillow and numpy; deterministic)

Method: luminance L = Rec.709 of the LINEAR values (sRGB decoded, as the renderer's texture node does); core = clip((L - floor) / (ceiling - floor), 0, 1)
(the same floor and ceiling as night_lights.floor and ceiling, 0.02 and 0.6 by default). A glow is added so that a bright city has a
falloff instead of a flat edge: out = clip(core + 0.45 * blur(core, 2 px) + 0.25 * blur(core, 6 px), 0, 1), blur = Gaussian, radius in source
pixels (about 10 km per pixel at the equator on a 3840 px map). The glow is a presentation choice (it stands in for the atmospheric
and sensor spread of real night imagery) and does not add light where the data has none beyond about 20 km.
Output: 8-bit greyscale PNG, 255 = brightest.
"""
import sys
import numpy as np
from PIL import Image, ImageFilter


def soft_map(rgb, floor=0.02, ceiling=0.6):
    a = rgb.astype(np.float32) / 255.0
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    core = np.clip((lum - floor) / (ceiling - floor), 0.0, 1.0)
    im = Image.fromarray((core * 255).astype(np.uint8), "L")
    g1 = np.asarray(im.filter(ImageFilter.GaussianBlur(2)), dtype=np.float32) / 255.0
    g2 = np.asarray(im.filter(ImageFilter.GaussianBlur(6)), dtype=np.float32) / 255.0
    return np.clip(core + 0.45 * g1 + 0.25 * g2, 0.0, 1.0)


def main():
    if len(sys.argv) not in (3, 5):
        print(__doc__, file=sys.stderr); return 2
    fl, ce = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) == 5 else (0.02, 0.6)
    img = Image.open(sys.argv[1]).convert("RGB")
    out = soft_map(np.asarray(img), fl, ce)
    Image.fromarray((out * 255).astype(np.uint8), "L").save(sys.argv[2])
    print(f"size {img.size} mean {out.mean():.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
