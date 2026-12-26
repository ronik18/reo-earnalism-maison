#!/usr/bin/env python3
"""Package E measures: pkgb_measure.py's integrity, block-boundary and legal-black measures on a package E clip. The only difference is that the
spec is loaded by pkge.load (segments, the shot's ring band) so the re-rendered frames are the ones the build drew.   pkge_measure.py N CLIP
(a variant spec, such as shot 57's tide variant, is named in the environment: PKGE_VARIANT=tide)"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vector"))
sys.path.insert(0, str(HERE))
import pkgb as B            # noqa: E402
import pkge as E            # noqa: E402
import pkgb_measure as M    # noqa: E402


_ORIG = B.load


def _load(n):
    B.load = _ORIG                  # pkge.load calls pkgb.load: give it the original for this call
    try:
        s = E.load(n, os.environ.get("PKGE_VARIANT") or None)
    finally:
        B.load = _load
    E.band_for(s)
    return s


B.load = _load
if __name__ == "__main__":
    raise SystemExit(M.main())
