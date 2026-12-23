#!/usr/bin/env python3
"""V9 direction, section 1 (E15): shot 40 on plate PL-9 instead of the Arctic plate. Maker's state.

  rev_v9_40.py --check | --out DIR          (run with python -B)

The spec is shots-v7/v9/shot-40.json; the earlier spec, clip and engines are not edited."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pkge as E     # noqa: E402

E.B.spec_path = lambda n, variant=None: HERE / "shots-v7" / "v9" / f"shot-{n:02d}.json"

# The direction asks for shot 26's disclosure lines word for word; credits.py gives that literal form to shots 26 and 27 only and the
# merged form (shot 29's) elsewhere.  In this process only, shot 40 is treated as 26/27 are.  Both forms state the same facts.
import credits as CR     # noqa: E402
CR.LITERAL_LABEL_SHOTS = CR.LITERAL_LABEL_SHOTS | {40}

ap = argparse.ArgumentParser()
ap.add_argument("--check", action="store_true")
ap.add_argument("--out", type=Path)
a = ap.parse_args()
spec = E.load(40)
E.band_for(spec)
if a.check:
    errs = E.check(spec)
    print(errs or "ok")
    sys.exit(1 if errs else 0)
m = E.build(spec, a.out)
print(m["clip"], m["clip_sha256"])
