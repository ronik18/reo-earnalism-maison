#!/usr/bin/env python3
"""Derive the 8192 x 4096 working copy of NASA's Blue Marble Next Generation day map (round 6). Deterministic.

Usage: python derive_day_8k.py world.200401.3x21600x10800.jpg day_8192.png
Needs Pillow. One operation: a Lanczos downscale (Pillow 13, Image.resize with Image.LANCZOS, no reducing gap, no
sharpening, no colour change) from the 21600 x 10800 NASA original to 8192 x 4096, saved as lossless 8-bit RGB PNG
(no second JPEG generation). Nothing is added: every output pixel is a weighted mean of source pixels. Both maps are 2:1, so the aspect ratio is unchanged. The output hash depends on the Pillow and
zlib versions; the one recorded in assets.md is from the render venv.
"""
import hashlib
import sys

from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def main():
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    im = Image.open(sys.argv[1]).convert("RGB")
    if im.size != (21600, 10800):
        print(f"unexpected size {im.size}, expected (21600, 10800)", file=sys.stderr)
        return 1
    out = im.resize((8192, 4096), Image.LANCZOS)
    out.save(sys.argv[2], format="PNG", compress_level=6)
    with open(sys.argv[2], "rb") as fh:
        print(f"wrote {sys.argv[2]} 8192x4096 sha256 {hashlib.sha256(fh.read()).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
