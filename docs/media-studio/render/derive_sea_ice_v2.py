#!/usr/bin/env python3
"""V10 mend of the PL-6 sea-ice composite (review finding V8-08: stair-stepped ice edges and one straight vertical cut near the
Bering Strait). Maker's state. derive_sea_ice.py and its output are not edited; this writes a second file.

Usage: python -I derive_sea_ice_v2.py ICE_2048.tif DAY_8192_JUNE.png WATER_MASK.png OUT.png [--report FILE.json]
Needs Pillow, numpy and scipy (the render venv). Deterministic; no randomness.

Same source, same ice rule and same water rule as derive_sea_ice.py (the 2002 Blue Marble `land_ocean_ice_2048.tif`, pinned
by bytes and sha256; a pixel is ice when bright and near-neutral, at or poleward of 50 N; cover only over the water mask).
What is different, and why:

  1. The edge is smoothed on the sphere, not on the map. The 0/1 ice pixels are resampled to a north-polar azimuthal
     equidistant grid (POLAR_N px across, centre the pole, edge at POLAR_COLAT degrees of colatitude; about 2.3 km a pixel),
     blurred with a Gaussian of SIGMA_KM and cut back to a cover with a soft step of EDGE_KM round the 0.5 level. The first
     file upsampled the 0/1 pixels bilinearly on the map, which keeps every square corner of the 2048 grid and of the coarser
     blocks inside the source: the stair steps.
     Cost, stated: an ice edge may move by up to about SIGMA_KM, and a hole or a floe narrower than about 2 x SIGMA_KM closes
     or goes. No ice is added away from the source's own edge.
  2. The join at the 180 degree meridian is mended. The source has ice up to the meridian on its west side and open water on
     its east side between about 69.2 and 70.4 N: a straight cut about 135 km long that is the source file's own seam, not a
     coast. Inside SEAM_RADIUS_KM of SEAM_AT the blur is widened to SEAM_SIGMA_KM (blended in with a smooth weight), so the
     edge crosses the meridian as a curve. That stretch of the edge is an interpolation, NOT data.
  3. The 50 N limit of the rule is a ramp from 50 to 52 N, not a row.
  4. The ice colour is the source's own ice colour averaged over ice pixels only (a normalised blur), so a texel just outside
     the source's edge takes ice white, not the source's ocean colour.

The result still shows the 2002 composite's ice extent on the June 2004 base; it is NOT a measured June ice extent.
"""
import hashlib
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import derive_sea_ice as D1  # noqa: E402  (read only: the pinned record and the ice rule)

EARTH_KM = 6371.0
POLAR_N = 4096
POLAR_COLAT = 42.0            # the grid's edge: 48 N
SIGMA_KM = 22.0
EDGE_KM = 9.0                 # width of the soft step round the 0.5 level, in km of edge movement at SIGMA_KM's slope
SEAM_AT = (69.9, 180.0)       # degrees north, degrees east
SEAM_RADIUS_KM = 330.0
SEAM_SIGMA_KM = 75.0
RAMP_N = (50.0, 52.0)
COLOUR_SIGMA_KM = 40.0
KM_PER_PX = POLAR_COLAT * math.pi / 180.0 * EARTH_KM / (POLAR_N / 2.0)


def _bilinear_wrap(x, row, col):
    """Sample an equirectangular (H, W[, C]) array at fractional (row, col); longitude wraps, latitude clamps."""
    H, W = x.shape[:2]
    r0 = np.floor(row).astype(np.int64); fr = row - r0
    c0 = np.floor(col).astype(np.int64); fc = col - c0
    ra, rb = np.clip(r0, 0, H - 1), np.clip(r0 + 1, 0, H - 1)
    ca, cb = c0 % W, (c0 + 1) % W
    if x.ndim == 3:
        fr, fc = fr[..., None], fc[..., None]
    return (x[ra, ca] * (1 - fr) * (1 - fc) + x[ra, cb] * (1 - fr) * fc + x[rb, ca] * fr * (1 - fc) + x[rb, cb] * fr * fc)


def polar_latlon(n=POLAR_N):
    """(lat, lon, inside) of every pixel of the polar grid. Longitude 0 points down the grid (the choice has no effect on the result)."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float64)
    dx, dy = x + 0.5 - n / 2.0, y + 0.5 - n / 2.0
    rho = np.hypot(dx, dy) / (n / 2.0) * POLAR_COLAT
    lon = np.degrees(np.arctan2(dx, dy))
    return 90.0 - rho, lon, rho <= POLAR_COLAT


def to_polar(eq, lat, lon):
    H, W = eq.shape[:2]
    return _bilinear_wrap(eq, (90.0 - lat) * H / 180.0 - 0.5, (lon + 180.0) * W / 360.0 - 0.5)


def from_polar(pol, H2, W2, lat_min):
    """Resample a polar-grid field to the rows of an (H2, W2) equirectangular map at or poleward of lat_min; other rows are 0."""
    n = pol.shape[0]
    lat = 90.0 - (np.arange(H2) + 0.5) * 180.0 / H2
    rows = np.nonzero(lat >= lat_min)[0]
    lon = -180.0 + (np.arange(W2) + 0.5) * 360.0 / W2
    rho = (90.0 - lat[rows])[:, None] / POLAR_COLAT * (n / 2.0)
    lo = np.radians(lon)[None, :]
    x = n / 2.0 + rho * np.sin(lo) - 0.5
    y = n / 2.0 + rho * np.cos(lo) - 0.5
    x0 = np.clip(np.floor(x).astype(np.int64), 0, n - 2); y0 = np.clip(np.floor(y).astype(np.int64), 0, n - 2)
    fx, fy = np.clip(x - x0, 0, 1), np.clip(y - y0, 0, 1)
    if pol.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    v = (pol[y0, x0] * (1 - fy) * (1 - fx) + pol[y0, x0 + 1] * (1 - fy) * fx + pol[y0 + 1, x0] * fy * (1 - fx) + pol[y0 + 1, x0 + 1] * fy * fx)
    out = np.zeros((H2, W2) + pol.shape[2:], dtype=np.float64)
    out[rows] = v
    return out


def great_circle_km(lat, lon, lat0, lon0):
    a, b = np.radians(lat), np.radians(lat0)
    c = np.sin(a) * math.sin(b) + np.cos(a) * math.cos(b) * np.cos(np.radians(lon - lon0))
    return EARTH_KM * np.arccos(np.clip(c, -1.0, 1.0))


def smooth_cover(ice_rgb):
    """The mended cover and the ice colour on the polar grid: (cover 0..1, colour (n, n, 3) 0..255, the blurred field)."""
    from scipy.ndimage import gaussian_filter
    lat, lon, inside = polar_latlon()
    rule = D1.ice_pixels(ice_rgb).astype(np.float64)
    m = to_polar(rule, lat, lon) * inside
    g = gaussian_filter(m, SIGMA_KM / KM_PER_PX, mode="nearest")
    gw = gaussian_filter(m, SEAM_SIGMA_KM / KM_PER_PX, mode="nearest")
    d = great_circle_km(lat, lon, *SEAM_AT)
    u = np.clip(1.0 - d / SEAM_RADIUS_KM, 0.0, 1.0)
    w = u * u * (3.0 - 2.0 * u)
    f = g * (1.0 - w) + gw * w
    # a soft step round 0.5: the blurred edge of a straight front has slope 1 / (sigma sqrt(2 pi)) per km at the 0.5 level
    half = 0.5 * EDGE_KM / (SIGMA_KM * math.sqrt(2.0 * math.pi))
    s = np.clip((f - (0.5 - half)) / (2.0 * half), 0.0, 1.0)
    c = s * s * (3.0 - 2.0 * s)
    ramp = np.clip((lat - RAMP_N[0]) / (RAMP_N[1] - RAMP_N[0]), 0.0, 1.0)
    c = c * ramp * inside
    rgb = to_polar(ice_rgb.astype(np.float64), lat, lon)
    sg = COLOUR_SIGMA_KM / KM_PER_PX
    den = gaussian_filter(m, sg, mode="nearest")
    col = np.dstack([gaussian_filter(rgb[..., k] * m, sg, mode="nearest") for k in range(3)]) / np.maximum(den, 1e-6)[..., None]
    col = np.where(den[..., None] > 1e-4, col, 255.0)
    return c, np.clip(col, 0.0, 255.0), f, w


def composite(day, ice_rgb, water):
    H2, W2 = day.shape[:2]
    c_pol, col_pol, f, w = smooth_cover(ice_rgb)
    raw = np.clip(from_polar(c_pol, H2, W2, RAMP_N[0]), 0.0, 1.0)
    col = from_polar(col_pol, H2, W2, RAMP_N[0])
    c = raw * (water.astype(np.float64) / 255.0)
    out = day.astype(np.float64) * (1.0 - c[..., None]) + col * c[..., None]
    return np.clip(np.rint(out), 0, 255).astype(np.uint8), c, raw


def axis_share(c, lat_rows):
    """Share of edge texels (cover 0.2 to 0.8) whose cover gradient lies within 5 degrees of a map axis (a meridian or a parallel):
    the measure of a stair-stepped edge. c is the (rows, W) cover of the given latitudes (degrees, one per row)."""
    gy = np.gradient(c, axis=0)
    gx = (np.roll(c, -1, axis=1) - np.roll(c, 1, axis=1)) / 2.0 / np.maximum(np.cos(np.radians(lat_rows))[:, None], 1e-3) * 1.0
    # the map is 2:1, so a row step and a column step are the same angle; the column step is shorter on the ground by cos(lat)
    edge = (c > 0.2) & (c < 0.8) & ((np.abs(gx) + np.abs(gy)) > 1e-6)
    ang = np.degrees(np.arctan2(np.abs(gy[edge]), np.abs(gx[edge])))
    near = (ang < 5.0) | (ang > 85.0)
    return float(near.mean()) if near.size else 0.0, int(edge.sum())


def seam_run_km(c, H2, W2):
    """Longest run of rows, in km, on which the cover differs by 0.5 or more between the two texels each side of the 180 degree meridian."""
    lat = 90.0 - (np.arange(H2) + 0.5) * 180.0 / H2
    jump = np.abs(c[:, 2] - c[:, W2 - 3]) >= 0.5
    best = run = 0
    for j in jump:
        run = run + 1 if j else 0
        best = max(best, run)
    return best * 180.0 / H2 * math.pi / 180.0 * EARTH_KM


def main(argv):
    rep = None
    if "--report" in argv:
        k = argv.index("--report"); rep = argv[k + 1]; argv = argv[:k] + argv[k + 2:]
    if len(argv) != 5:
        print(__doc__, file=sys.stderr); return 2
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    D1.check_record(argv[1])
    ice = Image.open(argv[1]).convert("RGB")
    if ice.size != D1.ICE_SIZE:
        raise SystemExit(f"{argv[1]}: size {ice.size}, expected {D1.ICE_SIZE}")
    ice = np.asarray(ice)
    day = np.asarray(Image.open(argv[2]).convert("RGB"))
    water = np.asarray(Image.open(argv[3]).convert("L"))
    out, c, raw = composite(day, ice, water)
    Image.fromarray(out, "RGB").save(argv[4])
    H2, W2 = day.shape[:2]
    _, c_old = D1.composite(day, ice, water)
    raw_old = D1.upsample_wrap(D1.ice_pixels(ice).astype(np.float64), W2, H2)       # the first file's cover before the water rule
    lat = 90.0 - (np.arange(H2) + 0.5) * 180.0 / H2
    rows = np.nonzero(lat >= 52.0)[0]
    sh = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    r = {"schema": "earth-stops.sea-ice-mend/1", "out": os.path.basename(argv[4]), "out_sha256": sh(argv[4]), "out_bytes": os.path.getsize(argv[4]),
         "inputs": {os.path.basename(p): sh(p) for p in argv[1:4]},
         "params": {"POLAR_N": POLAR_N, "POLAR_COLAT": POLAR_COLAT, "SIGMA_KM": SIGMA_KM, "EDGE_KM": EDGE_KM, "SEAM_AT": SEAM_AT,
                    "SEAM_RADIUS_KM": SEAM_RADIUS_KM, "SEAM_SIGMA_KM": SEAM_SIGMA_KM, "RAMP_N": RAMP_N, "COLOUR_SIGMA_KM": COLOUR_SIGMA_KM,
                    "km_per_polar_px": round(KM_PER_PX, 3)},
         "cover_above_half": {"first_file": int((c_old > 0.5).sum()), "mended": int((c > 0.5).sum())},
         "pole_rows_mean": {"first_file": round(float(c_old[:8].mean()), 4), "mended": round(float(c[:8].mean()), 4)},
         "measured_on": "the ice cover before the water rule (the coast's own edge is not the ice's)",
         "edge_axis_share_within_5deg": {"first_file": axis_share(raw_old[rows], lat[rows]), "mended": axis_share(raw[rows], lat[rows])},
         "seam_180_longest_jump_km": {"first_file": round(seam_run_km(raw_old, H2, W2), 1), "mended": round(seam_run_km(raw, H2, W2), 1)},
         "texels_changed_by_half_or_more": int((np.abs(c - c_old) >= 0.5).sum()),
         "max_abs_change_outside_seam_zone_note": "an edge moves by up to about SIGMA_KM; inside the seam zone the edge is interpolated, not data"}
    print(json.dumps(r, indent=1))
    if rep:
        with open(rep, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(r, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
