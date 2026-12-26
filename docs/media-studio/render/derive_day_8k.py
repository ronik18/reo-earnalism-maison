#!/usr/bin/env python3
"""Derive the 8192 x 4096 working copy of NASA's Blue Marble Next Generation day map (round 6). Deterministic.

Usage: python derive_day_8k.py world.2004MM.3x21600x10800.jpg day_8192[_june].png
Needs Pillow. One operation (wrap-aware since round 7, see below): a Lanczos downscale (Pillow 13, Image.resize with Image.LANCZOS, no reducing gap, no
sharpening, no colour change) from the 21600 x 10800 NASA original to 8192 x 4096, saved as lossless 8-bit RGB PNG
(no second JPEG generation). Nothing is added: every output pixel is a weighted mean of source pixels. Both maps are 2:1, so the aspect ratio is unchanged. The output hash depends on the Pillow and
zlib versions; the one recorded in assets.md is from the render venv.
"""
import hashlib
import sys

from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def repair_seam(im, wedge_rows=382, blend=40):
    """Round 7 (review N11): the NASA file is not continuous across its own left/right edge (the 180 degree meridian). Two
    defects, both in the file as fetched: (1) a bright grey triangle of streaks in the top rows (row 0 is bright from column 14960 to the edge, narrowing to the
    last 4 columns by row 100 and ending at row 382) over what is otherwise the dark Arctic Ocean; (2) a step between the last
    and first column (mean 4.7 levels against 0.2 between neighbours; up to 40 levels along the Chukotka coast). Repair, with
    nothing drawn: (1) pixels of that region brighter than 40 in luminance (and of rows 0 to 119 anywhere) are replaced by the same row's median
    in columns 13000 to 13999; (2) a cross-fade over `blend` source pixels on each side moves both edges to their mean."""
    import numpy as np
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    fc, fr = w / 21600.0, h / 10800.0                                           # the figures below are for the 21600 x 10800 file
    wedge_rows, c0, r0, r1, top = int(round(wedge_rows * fr)), int(14000 * fc), int(13000 * fc), int(14000 * fc), int(round(120 * fr))
    lum = a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    ref = np.median(a[:wedge_rows, r0:r1], axis=1)[:, None, :]                  # the row's own Arctic Ocean, left of the wedge
    bad = np.zeros(lum.shape, dtype=bool)
    bad[:wedge_rows, c0:] = lum[:wedge_rows, c0:] > 40.0                          # the wedge: row 0 is bright from column 14960
    bad[:top, :] |= lum[:top, :] > 40.0                                           # rows 0 to 119 are latitude 86.7 N and up: open ocean only
    for r in np.nonzero(bad.any(1))[0]:
        a[r, bad[r]] = ref[r, 0]
    blend = max(2, int(round(blend * fc)))
    d = (a[:, w - 4:].mean(1) - a[:, :4].mean(1)) / 2.0               # right edge minus left edge, per row and channel
    t = 1.0 - np.arange(blend, dtype=np.float32) / blend
    t = t * t * (3.0 - 2.0 * t)
    a[:, :blend] += d[:, None, :] * t[None, :, None]
    a[:, w - blend:] -= d[:, None, :] * t[::-1][None, :, None]
    return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))


def main():
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    im = Image.open(sys.argv[1]).convert("RGB")
    if im.size != (21600, 10800):
        print(f"unexpected size {im.size}, expected (21600, 10800)", file=sys.stderr)
        return 1
    # round 7: wrap-aware. A plain resize treats the left and right edges as borders, so the two edge columns (the 180 degree
    # meridian) differ from each other by more than neighbouring columns do: a faint line at the seam (review N11). The source is
    # padded with 675 wrapped columns on each side (675 source px = exactly 256 output px), resized, and the padding is cropped.
    im = repair_seam(im)
    pad = 675
    w = im.size[0]
    big = Image.new("RGB", (w + 2 * pad, im.size[1]))
    big.paste(im.crop((w - pad, 0, w, im.size[1])), (0, 0))
    big.paste(im, (pad, 0))
    big.paste(im.crop((0, 0, pad, im.size[1])), (pad + w, 0))
    out = big.resize((8192 + 512, 4096), Image.LANCZOS).crop((256, 0, 256 + 8192, 4096))
    out.save(sys.argv[2], format="PNG", compress_level=6)
    with open(sys.argv[2], "rb") as fh:
        print(f"wrote {sys.argv[2]} 8192x4096 sha256 {hashlib.sha256(fh.read()).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
