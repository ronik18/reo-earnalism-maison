#!/usr/bin/env python3
"""Make the derived data files earth_scene.py needs, from files fetched by fetch_earth_data.py.

Usage: python prepare_earth_data.py DATA_DIR      (needs Pillow and numpy, both in the render venv)
Writes DATA_DIR/clouds_map.png (derive_cloud_map.py) DATA_DIR/water_mask.png (derive_water_mask.py) and DATA_DIR/night_soft.png (derive_night_soft.py).
If DATA_DIR/raw/land_shallow_topo_21600.jpg exists it also writes day_8192.jpg (Lanczos downscale, quality 92).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(*a):
    print("+", " ".join(a))
    subprocess.check_call([sys.executable, "-I", *a])


def main():
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr); return 2
    d = sys.argv[1]
    day = os.path.join(d, "land_shallow_topo_3840.jpg")
    run(os.path.join(HERE, "derive_cloud_map.py"), os.path.join(d, "raw", "cloud_composite_3840.jpg"), day,
        os.path.join(d, "clouds_map.png"))
    run(os.path.join(HERE, "derive_water_mask.py"), day, os.path.join(d, "water_mask.png"))
    run(os.path.join(HERE, "derive_night_soft.py"), os.path.join(d, "night_lights.jpg"), os.path.join(d, "night_soft.png"))
    big = os.path.join(d, "raw", "land_shallow_topo_21600.jpg")
    if os.path.exists(big):
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        im = Image.open(big).convert("RGB").resize((8192, 4096), Image.LANCZOS)
        im.save(os.path.join(d, "day_8192.jpg"), quality=92)
        print("wrote day_8192.jpg")
    else:
        print("no 21600 px original: day_8k not made (specs that ask for maps.day=day_8k will refuse)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
