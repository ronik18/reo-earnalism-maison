#!/usr/bin/env python3
"""Make the derived data files earth_scene.py needs, from the files fetch_earth_map.py and fetch_earth_data.py fetched.

Usage: python prepare_earth_data.py DATA_DIR      (needs Pillow and numpy, both in the render venv)
Round 6. Writes DATA_DIR/day_8192.png (derive_day_8k.py, from the 21600 px NASA original), DATA_DIR/water_mask.png
(derive_water_mask.py, from that 8192 px map) and DATA_DIR/night_soft.png (derive_night_soft.py, from night_lights.jpg).
No cloud file is derived: the cloud layer is NASA's cloud_combined_2048.tif as fetched (the estimated cloud maps are history).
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
    day8 = os.path.join(d, "day_8192.png")
    run(os.path.join(HERE, "derive_day_8k.py"), os.path.join(d, "world.200401.3x21600x10800.jpg"), day8)
    run(os.path.join(HERE, "derive_water_mask.py"), day8, os.path.join(d, "water_mask.png"))
    run(os.path.join(HERE, "derive_night_soft.py"), os.path.join(d, "night_lights.jpg"), os.path.join(d, "night_soft.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
