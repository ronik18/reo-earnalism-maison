#!/usr/bin/env python3
"""V8-01 (review fv1-full-master-review-9b73a0cfa843.md): shot 36 without the one-frame plate swap. Maker's state.

  rev10_36.py --check | --out DIR          (run with python -B)

The v9 spec is shots-v7/v9/shot-36.json; the earlier spec, clip and engines are not edited."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pkge as E     # noqa: E402

E.B.spec_path = lambda n, variant=None: HERE / "shots-v7" / "v9" / f"shot-{n:02d}.json"

ap = argparse.ArgumentParser()
ap.add_argument("--check", action="store_true")
ap.add_argument("--out", type=Path)
a = ap.parse_args()
spec = E.load(36)
E.band_for(spec)
if a.check:
    errs = E.check(spec)
    print(errs or "ok")
    sys.exit(1 if errs else 0)
m = E.build(spec, a.out)
print(m["clip"], m["clip_sha256"])
