#!/usr/bin/env python3
"""Fetch the night-lights map for earth_scene.py into DEST_DIR and verify its pinned SHA-256 (round 6: night lights only).

Round 6: the day map and the cloud map now come from NASA's own hosts through fetch_earth_map.py. The two Commons files this
script used to fetch for them (the 3840 px day thumbnail and the cloud composite) are history, no longer inputs, and were
removed from the list; their hashes stay in assets.md. The night map is still the Commons copy of NASA Earth Observatory's
Black Marble 2012 (assets.md, section 10): no NASA-host copy has been fetched yet.

Usage: python3 fetch_earth_data.py DEST_DIR      (also run fetch_earth_map.py DEST_DIR, then prepare_earth_data.py DEST_DIR)
Standard library only. Exit 0 only if every file is present and matches its pinned size and hash.
Polite client: generic User-Agent, one request at a time, waits 60/120/240 s after HTTP 429 (Wikimedia
throttles hard from shared addresses). Never disables TLS verification and never changes proxy settings;
a host the environment refuses is reported as a failure.
Licence record and source pages: assets.md (licence recorded, clearance pending). Files stay out of git.

"""
import hashlib
import os
import sys
import time
import urllib.error
import urllib.request

USER_AGENT = "render-lane-fetch/1.0 (automated; low volume)"
C = "https://upload.wikimedia.org/wikipedia/commons/"

# (path under DEST, URL, bytes, sha256, optional)
FILES = [
    ("night_lights.jpg",
     C + "thumb/b/ba/The_earth_at_night.jpg/3840px-The_earth_at_night.jpg",
     683992, "b4fdd3f53133ca2352d7fb7902ec97e292fa5f61226e22387adfa32bf77b16bb", False),
]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for wait in (60, 120, 240, None):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and wait is not None:
                print(f"HTTP 429, waiting {wait} s", file=sys.stderr)
                time.sleep(wait)
                continue
            raise


def main():
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    dest = sys.argv[1]
    bad = 0
    for rel, url, size, sha, optional in FILES:
        path = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = None
        if os.path.exists(path):
            with open(path, "rb") as f:
                data = f.read()
            if hashlib.sha256(data).hexdigest() != sha:
                data = None
        if data is None:
            try:
                data = fetch(url)
            except Exception as e:
                print(f"FAIL {rel}: {e}", file=sys.stderr)
                bad += 0 if optional else 1
                continue
        got = hashlib.sha256(data).hexdigest()
        if got != sha or len(data) != size:
            print(f"MISMATCH {rel}: sha256 {got} bytes {len(data)} (expected {sha}, {size})", file=sys.stderr)
            bad += 1
            continue
        with open(path, "wb") as f:
            f.write(data)
        print(f"OK {rel} {len(data)} bytes sha256 {got}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
