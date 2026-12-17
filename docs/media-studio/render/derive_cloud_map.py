#!/usr/bin/env python3
"""Derive a cloud-cover map from two NASA Blue Marble composites on Wikimedia Commons.

HISTORY (round 6): kept for the record only. The film no longer uses this estimate: the cloud layer is NASA's own
cloud_combined map (fetch_earth_map.py). Nothing in the render path reads this script's output.

Usage: python derive_cloud_map.py CLOUDY.jpg CLEAR.jpg OUT_CLOUDS.png
  CLOUDY  = Land_ocean_ice_cloud_hires.jpg  (land, ocean, ice and cloud composite; a still, not a time series)
  CLEAR   = land_shallow_topo (the cloud-free colour map the film already uses)
Needs Pillow and numpy. Both inputs must have the same size (resize CLEAR with the same filter first if not).

Method (an estimate, NOT NASA's own cloud-only layer; I did not find one that this machine can fetch):
  The cloudy image is clear surface plus white cloud:  C = a*W + (1-a)*S   with W the cloud colour (0.96).
  Per pixel a = (C - S) / (W - S) in linear light, using the channel where the clear surface S is darkest
  (the widest gap, so surface differences between the two products leak in least), clipped to 0..1.
  Values below 0.12 are set to zero and the rest rescaled, then a 0.6 px blur. Where the clear surface is
  itself bright in every channel (darkest channel above 0.35 linear: ice caps, Greenland) cloud cannot be
  separated from snow and a = 0. Poleward of 60 deg the result is faded to zero at 72 deg. Those regions get
  no cloud, which is the honest limit of the method.
Known weaknesses: thin cirrus over bright desert and cloud over snow are lost; ocean colour differences
between the two products show as faint false cloud near coasts; some haze is under-estimated.
Output: 8-bit greyscale PNG (255 = opaque cloud). Deterministic for a given Pillow/numpy.
"""
import sys
import numpy as np
from PIL import Image, ImageFilter


def srgb_to_lin(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def derive(cloudy, clear, white=0.96, floor=0.12, ice_min=0.35):
    c = srgb_to_lin(np.asarray(cloudy, dtype=np.float64) / 255.0)
    s = srgb_to_lin(np.asarray(clear, dtype=np.float64) / 255.0)
    w = srgb_to_lin(np.float64(white))
    k = np.argmin(s, axis=2)[..., None]
    cs = np.take_along_axis(c, k, axis=2)[..., 0]
    ss = np.take_along_axis(s, k, axis=2)[..., 0]
    a = np.clip((cs - ss) / np.maximum(w - ss, 1e-3), 0.0, 1.0)
    a = np.where(ss > ice_min, 0.0, a)
    a = np.where(a < floor, 0.0, (a - floor) / (1.0 - floor))
    # sea ice and snow fool the estimate poleward of about 65 deg: fade the cloud out between 60 and 72 deg
    lat = np.abs(90.0 - (np.arange(a.shape[0]) + 0.5) * 180.0 / a.shape[0])[:, None]
    t = np.clip((72.0 - lat) / 12.0, 0.0, 1.0)
    return a * (t * t * (3 - 2 * t))


def main():
    if len(sys.argv) != 4:
        print(__doc__, file=sys.stderr); return 2
    cl = Image.open(sys.argv[1]).convert("RGB")
    cr = Image.open(sys.argv[2]).convert("RGB")
    if cr.size != cl.size:
        cr = cr.resize(cl.size, Image.LANCZOS)
    a = derive(cl, cr)
    out = Image.fromarray((a * 255 + 0.5).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.6))
    out.save(sys.argv[3])
    print(f"cloud fraction (mean alpha) {a.mean():.3f}; size {cl.size}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
