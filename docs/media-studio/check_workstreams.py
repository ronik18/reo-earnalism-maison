#!/usr/bin/env python3
"""Check WORKSTREAMS.json: required fields, and no path claimed by two writers.

    python3 docs/media-studio/check_workstreams.py            exit 0 when clean
    python3 docs/media-studio/check_workstreams.py --owner P  print the workstream that owns path P

A claim is a glob (`**` crosses directories) with an optional " except ..." or " (new...)" note after
it; only the glob is compared. Overlap is tested on tracked files plus the literal claim itself, so a
claim on a file that does not exist yet is still seen.
"""
import fnmatch
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FIELDS = ("id", "title", "requirements", "writer", "reviewer", "base_commit", "branch", "claimed_paths",
          "acceptance", "dependencies", "status", "next_action", "blocker", "evidence", "gpu", "handoff",
          "integration")
EXCEPT = " except "


def glob_of(claim):
    return claim.split(EXCEPT)[0].split(" (")[0].strip()


def excepted(claim):
    return claim.split(EXCEPT)[1] if EXCEPT in claim else ""


def party(writer):
    return writer.split()[0]


def owners(path, streams):
    """Workstreams that own a path. A claim "X except the paths claimed by ..." is residual: it owns
    what no other workstream claims."""
    hit, residual = [], []
    for w in streams:
        for claim in w["claimed_paths"]:
            g = glob_of(claim)
            if path == g or fnmatch.fnmatch(path, g):
                rest = excepted(claim)
                if "claimed by" in rest:
                    residual.append(w["id"])
                elif rest and (Path(path).name in rest or path in rest):
                    continue
                else:
                    hit.append(w["id"])
                break
    return hit or residual


def main(argv):
    reg = json.loads((HERE / "WORKSTREAMS.json").read_text(encoding="utf-8"))
    streams = reg["workstreams"]
    if argv[:1] == ["--owner"]:
        print(", ".join(owners(argv[1], streams)) or "unclaimed")
        return 0
    problems = []
    for w in streams:
        problems += [f"{w.get('id')}: field {f} is missing" for f in FIELDS if f not in w]
    ids = [w["id"] for w in streams]
    if len(ids) != len(set(ids)):
        problems.append("a workstream id appears twice")
    tracked = subprocess.run(["git", "-C", str(REPO), "ls-files"], capture_output=True, text=True, check=True)
    paths = set(tracked.stdout.split("\n")) | {glob_of(c) for w in streams for c in w["claimed_paths"]}
    by_id = {w["id"]: w for w in streams}
    seen = set()
    for p in sorted(paths):
        own = owners(p, streams)
        parties = {party(by_id[i]["writer"]) for i in own}
        if len(parties) > 1 and tuple(own) not in seen:
            seen.add(tuple(own))
            problems.append(f"{p}: claimed by {own} with different writers")
    for line in problems:
        print("PROBLEM", line)
    print(f"workstreams: {len(streams)}; problems: {len(problems) or 'none'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
