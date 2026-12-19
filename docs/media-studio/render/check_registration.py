#!/usr/bin/env python3
"""Registration check (round 6): the day map, the water mask, the night-lights map and the cloud map share ONE plate carree frame:
longitude -180 (left edge) to +180 (right edge), latitude +90 at the top, -90 at the bottom.

Usage: python check_registration.py DATA_DIR       (needs Pillow and numpy; exits 0 only if every check passes)
Each map is sampled at known places (a box of a few texels around a longitude and latitude) and must show what the place is: sea,
forest, desert, ice, a lit city, a cloud-free desert. The tables are chosen so that a half-map shift (longitude + 180 degrees) or a
vertical flip (latitude sign) fails several of them: no point is on the equator or on the 0 / 180 degree meridian where a flip or a
shift would not move it. `run(arrays)` returns the list of failures; tests/test_registration.py also feeds it shifted and flipped
copies of the real maps and of a synthetic world, and requires failures.
"""
import os
import sys

import numpy as np

# (name, lon, lat, class). Classes are tested on the day map (RGB 0..255) and, for sea and land, on the water mask.
DAY_POINTS = [
    ("Gulf of Guinea", 0.0, 0.0, "sea"), ("mid Pacific", -150.0, 0.0, "sea"), ("Indian Ocean", 80.0, -30.0, "sea"),
    ("Ionian Sea", 18.0, 35.0, "sea"), ("North Atlantic", -30.0, 30.0, "sea"),
    ("Congo basin", 22.0, 0.0, "forest"), ("Amazon", -62.0, -4.0, "forest"),
    ("Sahara", 10.0, 23.0, "desert"), ("central Australia", 134.0, -25.0, "desert"),
    ("Greenland", -40.0, 72.0, "ice"), ("Antarctica", 0.0, -85.0, "ice"),
    ("Tibet", 88.0, 33.0, "brown"),
]
# lit cities (night map must be bright) and dark controls (must be dark)
NIGHT_LIT = [("Cairo", 31.2, 30.0), ("Tokyo", 139.7, 35.7), ("New York", -74.0, 40.7), ("London", 0.0, 51.5), ("Delhi", 77.2, 28.6),
             ("Chicago", -87.6, 41.9)]
NIGHT_DARK = [("Sahara", 10.0, 23.0), ("Amazon", -62.0, -4.0), ("mid Pacific", -150.0, 0.0), ("Gulf of Guinea", 0.0, 0.0)]
# cloud-free deserts: boxes (lon0, lon1, lat0, lat1) whose cloud-map mean is below CLOUD_DRY_MAX
CLOUD_DRY = [("Sahara", 0, 20, 18, 28), ("Libyan desert", 20, 30, 22, 28), ("Rub al Khali", 46, 54, 18, 24), ("Gobi", 100, 110, 40, 44),
             ("Australian outback", 125, 140, -30, -22)]
CLOUD_DRY_MAX = 0.06       # each desert box, true position (measured 0.004 to 0.047)
CLOUD_ELSEWHERE_MIN = 0.08  # the same boxes flipped in latitude or shifted by 180 degrees in longitude (measured 0.087 to 0.27)


def _px(arr, lon, lat):
    h, w = arr.shape[:2]
    return min(w - 1, max(0, int((lon + 180.0) / 360.0 * w))), min(h - 1, max(0, int((90.0 - lat) / 180.0 * h)))


def sample(arr, lon, lat, half=2):
    """Mean of the (2 half + 1) square box around the point, scaled so one box is a few texels on a 2048 px map and more on a larger one."""
    x, y = _px(arr, lon, lat)
    r = max(1, int(round(half * arr.shape[1] / 2048.0 / 2)))
    return arr[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, *arr.shape[2:]).mean(0)


def box_mean(arr, lon0, lon1, lat0, lat1):
    h, w = arr.shape[:2]
    x0, x1 = int((lon0 + 180.0) / 360.0 * w), int((lon1 + 180.0) / 360.0 * w)
    y0, y1 = int((90.0 - lat1) / 180.0 * h), int((90.0 - lat0) / 180.0 * h)
    return float(arr[y0:y1, x0:x1].mean())


def _lum(c):
    return float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def day_class_ok(cls, c):
    r, g, b = (float(x) for x in c[:3])
    if cls == "sea":
        return b > r + 8 and b >= g and _lum(c) < 90
    if cls == "forest":
        return g > r and g > b and _lum(c) < 110
    if cls == "desert":
        return r > g > b and r > 120 and r - b > 40
    if cls == "ice":
        return min(r, g, b) > 190
    if cls == "brown":
        return r > g > b and r - b > 30
    raise ValueError(cls)


def run(a):
    """a: dict of arrays (any size, 2:1): "day" (H, W, 3) 0..255, "water_mask" (H, W) 0..255, "night" (H, W, 3) 0..255,
    "clouds" (H, W) 0..1. Returns a list of failure strings (empty = registered)."""
    bad = []
    for name, lon, lat, cls in DAY_POINTS:
        c = sample(a["day"], lon, lat)
        if not day_class_ok(cls, c):
            bad.append(f"day map at {name} ({lon}, {lat}) is {np.round(c).tolist()}, not {cls}")
        if cls in ("sea",) and sample(a["water_mask"], lon, lat) < 200:
            bad.append(f"water mask at {name} not water")
        if cls in ("forest", "desert", "ice", "brown") and sample(a["water_mask"], lon, lat) > 50:
            bad.append(f"water mask at {name} not land")
    for name, lon, lat in NIGHT_LIT:
        if _lum(sample(a["night"], lon, lat, half=3)) < 150:
            bad.append(f"night map at {name} ({lon}, {lat}) is not lit")
    for name, lon, lat in NIGHT_DARK:
        if _lum(sample(a["night"], lon, lat, half=3)) > 80:
            bad.append(f"night map at {name} ({lon}, {lat}) is not dark")
    for name, lo0, lo1, la0, la1 in CLOUD_DRY:
        if box_mean(a["clouds"], lo0, lo1, la0, la1) > CLOUD_DRY_MAX:
            bad.append(f"cloud map over {name} is not clear")
        fl = box_mean(a["clouds"], lo0, lo1, -la1, -la0)
        sh = box_mean(a["clouds"], lo0 + 180 if lo0 < 0 else lo0 - 180, lo1 + 180 if lo0 < 0 else lo1 - 180, la0, la1)
        if fl < CLOUD_ELSEWHERE_MIN or sh < CLOUD_ELSEWHERE_MIN:
            bad.append(f"cloud map: the flipped or shifted copy of {name} is also clear (cannot tell the frame)")
    return bad


def load(data_dir):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import earth_spec as ES

    def rgb(k):
        return np.asarray(Image.open(os.path.join(data_dir, ES.DATA_FILES[k])).convert("RGB"), dtype=np.float64)
    return {"day": rgb("day_8k"),
            "water_mask": np.asarray(Image.open(os.path.join(data_dir, ES.DATA_FILES["water_mask"])).convert("L"), dtype=np.float64),
            "night": rgb("night"),
            "clouds": np.asarray(Image.open(os.path.join(data_dir, ES.DATA_FILES["clouds"])).convert("L"), dtype=np.float64) / 255.0}


def main():
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    bad = run(load(sys.argv[1]))
    for b in bad:
        print("FAIL", b, file=sys.stderr)
    print("registration OK" if not bad else f"{len(bad)} failure(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
