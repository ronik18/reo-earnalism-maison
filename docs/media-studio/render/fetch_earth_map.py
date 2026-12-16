#!/usr/bin/env python3
"""Download the Earth colour map used by earth_spin.py and check it against a pinned SHA-256.

Usage: python3 fetch_earth_map.py DEST_DIR
Standard library only. Exit 0 only if every file is present and matches its pinned hash and size.
Polite client: generic User-Agent, one request per file, one retry after 60 s on HTTP 429.
See assets.md for the licence record. Licence recorded, clearance for publication pending.
"""
import hashlib, os, sys, time, urllib.error, urllib.request

USER_AGENT = "render-lane-fetch/1.0 (automated; low volume)"

# name on disk, exact URL fetched, expected bytes, expected sha256 (of the downloaded bytes)
FILES = [
    (
        "land_shallow_topo_3840.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/9/91/"
        "Land_shallow_topo_2048.jpg/3840px-Land_shallow_topo_2048.jpg",
        1105175,
        "2259add157c46894faab34646ec1a4cb3c3bd3ca9de4753300a58899ef2fbdf6",
    ),
]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt == 1:
                print("HTTP 429, waiting 60 s and trying once more", file=sys.stderr)
                time.sleep(60)
                continue
            raise


def main():
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    dest = sys.argv[1]
    os.makedirs(dest, exist_ok=True)
    bad = 0
    for name, url, size, sha in FILES:
        path = os.path.join(dest, name)
        data = None
        if os.path.exists(path):
            with open(path, "rb") as f:
                data = f.read()
            if hashlib.sha256(data).hexdigest() != sha:
                data = None            # stale or corrupt: fetch again
        if data is None:
            try:
                data = fetch(url)
            except Exception as e:      # network or HTTP failure
                print(f"FAIL {name}: {e}", file=sys.stderr)
                bad += 1
                continue
        got = hashlib.sha256(data).hexdigest()
        if got != sha or len(data) != size:
            print(f"MISMATCH {name}: sha256 {got} bytes {len(data)} (expected {sha}, {size})", file=sys.stderr)
            bad += 1
            continue
        with open(path, "wb") as f:
            f.write(data)
        print(f"OK {name} {len(data)} bytes sha256 {got}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
