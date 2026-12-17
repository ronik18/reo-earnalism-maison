#!/usr/bin/env python3
"""Fetch the NASA Earth maps used by earth_scene.py from NASA's own hosts and check them against pinned values.

Usage: python3 fetch_earth_map.py DEST_DIR
Standard library only. Exit 0 only if every file is present and matches its pinned size, pixel size and SHA-256; exit 1 on any
failure or mismatch (a file that does not match is not kept). Round 6: replaces the round 1 to 5 Wikimedia Commons thumbnail
(land_shallow_topo_3840.jpg, sha256 2259add1...) and the estimated cloud maps, which are history and no longer inputs.

Hosts: assets.science.nasa.gov only (the files NASA's own pages link: the Blue Marble Next Generation base-map page
https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-map/ and the Blue Marble collection page
https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/). No mirror is used.
Polite client: generic User-Agent, one request per file, one retry after 60 s on HTTP 429 or a reset connection.
Licence and credit record: assets.md. Licence recorded, clearance decided in the rights ledger (P0-12). Files stay out of git.

Not fetched: the 8192 px cloud file (https://eoimages.gsfc.nasa.gov/images/imagerecords/57000/57747/cloud_combined_8192.tif):
two attempts on 2026-12-17 (11:35Z, 11:36Z by the principal; 11:39Z, 11:40Z by the render lane) ended in a reset connection with
zero bytes, so there is nothing to pin. Derived files (the 8192 px working copy of the day map, the water mask, the soft night
map) are made by prepare_earth_data.py.
"""
import hashlib
import os
import struct
import sys
import time
import urllib.error
import urllib.request

USER_AGENT = "render-lane-fetch/1.0 (automated; low volume)"
A = "https://assets.science.nasa.gov/content/dam/science/esd/eo/"

# name on disk, exact URL fetched, expected bytes, expected pixel size (w, h), expected sha256 of the downloaded bytes
FILES = [
    ("world.200401.3x5400x2700.jpg",
     A + "images/bmng/bmng-base/january/world.200401.3x5400x2700.jpg",
     1884678, (5400, 2700), "99f5faad74efe985fbf1714c8be7296ca9999759a1215b65f99b7f1df278dde5"),
    ("world.200401.3x21600x10800.jpg",
     A + "images/bmng/bmng-base/january/world.200401.3x21600x10800.jpg",
     23716627, (21600, 10800), "c2f2c80a352518cfea23d462dad6f6e778375ddd74bbec5786bcfc85cc49c61d"),
    ("world.200406.3x21600x10800.jpg",
     A + "images/bmng/bmng-base/june/world.200406.3x21600x10800.jpg",
     21793655, (21600, 10800), "282608580a290723655bfbe917e69ea2f93f4da068dfa96ff4a152b1c6ec36be"),
    ("cloud_combined_2048.tif",
     A + "content-feature/bluemarble/images/cloud_combined_2048.tif",
     2687040, (2048, 1024), "cf8624a20779435f70d32372f0ab0c43f2c781e527c1f902c6b3c894d2e0455c"),
]


def jpeg_size(b):
    """(width, height) from the first SOFn marker of a JPEG, or None."""
    i = 2
    while i + 9 < len(b) and b[0:2] == b"\xff\xd8":
        if b[i] != 0xFF:
            return None
        m = b[i + 1]
        if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return w, h
        i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    return None


def tiff_size(b):
    """(width, height) from the first IFD of a TIFF, or None."""
    if b[:2] == b"II":
        e = "<"
    elif b[:2] == b"MM":
        e = ">"
    else:
        return None
    off = struct.unpack(e + "I", b[4:8])[0]
    n = struct.unpack(e + "H", b[off:off + 2])[0]
    got = {}
    for k in range(n):
        tag, typ, cnt = struct.unpack(e + "HHI", b[off + 2 + 12 * k:off + 10 + 12 * k])
        raw = b[off + 10 + 12 * k:off + 14 + 12 * k]
        got[tag] = struct.unpack(e + ("H" if typ == 3 else "I"), raw[:2] if typ == 3 else raw)[0]
    return (got[256], got[257]) if 256 in got and 257 in got else None


def pixel_size(name, b):
    return tiff_size(b) if name.lower().endswith((".tif", ".tiff")) else jpeg_size(b)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                if r.status != 200:
                    raise RuntimeError(f"HTTP {r.status}")
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt == 1:
                print("HTTP 429, waiting 60 s and trying once more", file=sys.stderr)
                time.sleep(60)
                continue
            raise
        except (ConnectionError, urllib.error.URLError) as e:
            if attempt == 1:
                print(f"{e}, waiting 60 s and trying once more", file=sys.stderr)
                time.sleep(60)
                continue
            raise


def check(name, data, size, px, sha):
    """Empty string when data matches every pinned value, else the reason."""
    got = hashlib.sha256(data).hexdigest()
    if got != sha or len(data) != size:
        return f"sha256 {got} bytes {len(data)} (expected {sha}, {size})"
    if pixel_size(name, data) != px:
        return f"pixel size {pixel_size(name, data)} (expected {px})"
    return ""


def main():
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    dest = sys.argv[1]
    os.makedirs(dest, exist_ok=True)
    bad = 0
    for name, url, size, px, sha in FILES:
        path = os.path.join(dest, name)
        data = None
        if os.path.exists(path):
            with open(path, "rb") as f:
                data = f.read()
            if check(name, data, size, px, sha):
                data = None            # stale or corrupt: fetch again
        if data is None:
            try:
                data = fetch(url)
            except Exception as e:      # network or HTTP failure
                print(f"FAIL {name}: {e}", file=sys.stderr)
                bad += 1
                continue
        why = check(name, data, size, px, sha)
        if why:
            print(f"MISMATCH {name}: {why}", file=sys.stderr)
            bad += 1
            continue
        with open(path, "wb") as f:
            f.write(data)
        print(f"OK {name} {len(data)} bytes {px[0]}x{px[1]} sha256 {sha}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
