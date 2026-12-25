"""Fail when a release record does not name the master being released (lesson PI-0234).

Usage: python3 check_pins.py MASTER_SHA256 RECORD [RECORD ...]
"""
import sys


def stale(master, paths):
    """The records that do not name the master."""
    return [p for p in paths if master not in open(p, encoding="utf-8").read()]


if __name__ == "__main__":
    bad = stale(sys.argv[1], sys.argv[2:])
    for p in bad:
        print("STALE:", p)
    print("pins:", "FAIL" if bad or len(sys.argv) < 3 else "ok")
    sys.exit(1 if bad or len(sys.argv) < 3 else 0)
