#!/usr/bin/env python3
"""The small globe's maps from NASA-host rows only (rights/assets.json), written to media/diagram-master-v20b/.

  day    derived-day-8192-jun-ice-v2 (d3438d27), resampled to 3840 x 1920 (Lanczos)
  cloud  nasa-cloud-2048 (cf8624a2), grey to cover by the curve of shots/mv-1.json: clamp((g - 0.03) / 0.82, 0, 1)
  water  derived-water-mask (8e7cfac9), unchanged
Nothing from Commons.    nasa_maps.py CLOUD_TIF WATER_PNG      (run with python -B)
"""
import hashlib
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

EARTH = Path(__file__).resolve().parents[2]
OUT = EARTH / "media/diagram-master-v20b"
DAY_SRC = EARTH / "media/plates-4k-v10/day_8192_june_ice-mended.png"
FILES = {"day": OUT / "input-day-3840.png", "cloud": OUT / "input-cloud-cover-2048.png", "water": OUT / "input-water-mask.png"}
SOURCES = {"day": "d3438d2775ed06845b1e5a631b77e2a03310e021aae2863e8dd4b6ae37bbc308",
           "cloud": "cf8624a20779435f70d32372f0ab0c43f2c781e527c1f902c6b3c894d2e0455c", "water": "8e7cfac92322"}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(cloud_tif, water_png):
    Image.MAX_IMAGE_PIXELS = None
    for key, src in (("day", DAY_SRC), ("cloud", cloud_tif), ("water", water_png)):
        if not sha(src).startswith(SOURCES[key]):
            sys.exit(f"REFUSED: {key}: not the recorded row's bytes")
    OUT.mkdir(parents=True, exist_ok=True)
    Image.open(DAY_SRC).convert("RGB").resize((3840, 1920), Image.LANCZOS).save(FILES["day"])
    g = np.asarray(Image.open(cloud_tif).convert("L"), dtype=np.float32) / 255.0
    Image.fromarray(np.round(np.clip((g - 0.03) / 0.82, 0, 1) * 255).astype(np.uint8), "L").save(FILES["cloud"])
    shutil.copyfile(water_png, FILES["water"])
    for k, p in FILES.items():
        print(k, p.name, sha(p), p.stat().st_size)


if __name__ == "__main__":
    main(*sys.argv[1:3])
