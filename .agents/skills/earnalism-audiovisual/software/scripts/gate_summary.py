#!/usr/bin/env python3
"""Summarise the still gates of imported stills jobs: hard anachronism fails (redo them) vs advisory 'possible' flags (review at pick).

usage: python3 gate_summary.py TITLE_ROOT JOB_ID [JOB_ID...]
Prints one line per job and each hard-failed key. A hard fail is a gate note starting 'anachronism:' (not 'possible anachronism:'),
or an eye/hand failure; every other note is advice for the owner's pick.
"""
import glob, json, sys

root, jobs = sys.argv[1], sys.argv[2:]
for j in jobs:
    fs = sorted(glob.glob(f"{root}/stills/{j}/*.gate.json"))
    hard, soft = [], 0
    for f in fs:
        g = json.load(open(f))
        key = f.rsplit("/", 1)[1].split(".gate")[0]
        notes = g.get("notes") or []
        if g.get("anachronisms") or g.get("hands_detached") or g.get("eyes") not in (0, 2, None):
            hard.append((key, notes))
        elif not g.get("pass"):
            soft += 1
    print(f"{j}: {len(fs)} gated, {len(hard)} hard fail, {soft} advisory only")
    for k, n in hard:
        print("  HARD", k, "; ".join(n)[:140])
