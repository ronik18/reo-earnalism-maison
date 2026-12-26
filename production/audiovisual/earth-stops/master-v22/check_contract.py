#!/usr/bin/env python3
"""Refuses a build of this review version unless the contract pinned in inputs/build-inputs.json is the file as pinned,
is frozen and unchanged down its chain, and allows this revision (versions after v1 count as revisions, R-G1).

    check_contract.py                  exit 0 when the pin may be built on, 1 with the reasons otherwise (run with python -B)
"""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
V = Path(__file__).resolve().parent
E = V.parent
sys.path.insert(0, str(E.parents[2] / "skills/earnalism-audiovisual/software"))
from eav import prove  # noqa: E402

REVIEW_VERSION = 7  # what this folder builds


def problems(root, inputs, review_version=REVIEW_VERSION):
    pin = json.loads(Path(inputs).read_text())["files"]["contract"]
    path = Path(root) / pin["path"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != pin["sha256"]:
        return [f"{pin['path']} is not the file build-inputs.json pins"]
    doc = json.loads(path.read_text())
    bad = prove.check_frozen(Path(root), doc["version"])
    if bad:
        return bad
    revision, limit = review_version - 1, doc["budget"]["iterations_max"]
    if revision > limit:
        return [f"review version {review_version} is revision {revision} after v1; contract v{doc['version']} allows {limit}"]
    return []


def main():
    bad = problems(E, V / "inputs/build-inputs.json")
    for line in bad:
        print("REFUSED:", line)
    if not bad:
        print("contract pin ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
