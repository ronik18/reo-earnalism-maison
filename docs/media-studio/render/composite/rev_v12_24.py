#!/usr/bin/env python3
"""V12: shot 24's corner tag 'Today' moved to the photograph's caption. Maker's state: nothing here is accepted.

  rev_v12_24.py --check | --out DIR      (run with python -B)

photo.py builds it; only the spec path is pointed at shots-v12/shot-24.json (shots-v11 with "tag_xy")."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import photo as M       # noqa: E402

M.SPEC_PATH = HERE / "shots-v12" / "shot-24.json"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    spec = M.load()
    if a.check:
        errs = M.check(spec)
        print("shot 24:", errs[:6] if errs else "ok")
        return 1 if errs else 0
    M.build(spec, a.out.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
