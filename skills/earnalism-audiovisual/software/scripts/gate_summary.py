#!/usr/bin/env python3
"""Summarise the still gates of imported stills jobs and, with --redo, write the redo spec for the hard fails.

usage: python3 gate_summary.py TITLE_ROOT JOB_ID [JOB_ID...] [--redo SPEC --out OUT [--seed-add N]]
Prints one line per job and each hard-failed key. A hard fail is a gate note starting 'anachronism:' (not 'possible anachronism:'),
or an eye/hand failure; every other note is advice for the owner's pick.
A hard fail whose only anachronism is 'modern eyeglasses' on a shot whose bible character lists spectacles (the deputy babu) is
a known false positive: it is printed as BIBLE-SPECTACLES, left out of the redo, and the owner overrides it at the pick.
--redo SPEC (the merged specs/stills-*.json that built the jobs) --out OUT writes OUT: the same items for the redo keys with
seed + N (default 7000), scenes listed; build it with `job stills --candidates 3 --spec OUT` (3 candidates per redo shot,
lessons.md). Do not hand-edit prompts first: look at one failed still of a repeated failure (lessons.md), then reword.
"""
import glob, json, sys

args = sys.argv[1:]
opts = {}
for flag in ("--redo", "--out", "--seed-add"):
    if flag in args:
        i = args.index(flag); opts[flag] = args[i + 1]; del args[i:i + 2]
root, jobs = args[0], args[1:]


def spectacled_shots():
    """{'f01s018-4', ...}: shots whose bible_refs name a character whose bible appearance lists spectacles."""
    try:
        chars = json.load(open(f"{root}/specs/world-bible.json"))["characters"]
    except (OSError, KeyError, ValueError):
        return set()
    glasses = {k for k, v in chars.items() if "spectacles" in (v.get("appearance") or "").lower()}
    out = set()
    for f in glob.glob(f"{root}/film/film-*/shots/*.json"):
        if f.endswith((".input.json", ".timing.json")):
            continue
        d = json.load(open(f))
        for s in d.get("shots", []):
            if glasses & set(s.get("bible_refs") or []):
                out.add(f"{d['scene_id']}-{s['n']}")
    return out


spectacled = spectacled_shots()
redo, owner = [], []
for j in jobs:
    fs = sorted(glob.glob(f"{root}/stills/{j}/*.gate.json"))
    hard, soft = [], 0
    for f in fs:
        g = json.load(open(f))
        key = f.rsplit("/", 1)[1].split(".gate")[0]
        notes = g.get("notes") or []
        if g.get("anachronisms") or g.get("hands_detached") or g.get("eyes") not in (0, 2, None):
            hard.append((key, notes, g))
        elif not g.get("pass"):
            soft += 1
    print(f"{j}: {len(fs)} gated, {len(hard)} hard fail, {soft} advisory only")
    for k, n, g in hard:
        shot = k.split("--")[0]
        false_pos = (shot in spectacled and g.get("anachronisms") == ["modern eyeglasses"]
                     and not g.get("hands_detached") and g.get("eyes") in (0, 2, None))
        print("  BIBLE-SPECTACLES" if false_pos else "  HARD", k, "; ".join(n)[:140])
        (owner if false_pos else redo).append(shot)

# a shot is only a problem when EVERY candidate of it hard-failed (pick takes a clean one)
by_shot = {}
for j in jobs:
    for f in glob.glob(f"{root}/stills/{j}/*.gate.json"):
        k = f.rsplit("/", 1)[1].split(".gate")[0]
        g = json.load(open(f))
        bad = bool(g.get("anachronisms") or g.get("hands_detached") or g.get("eyes") not in (0, 2, None))
        by_shot.setdefault(k.split("--")[0], []).append(bad)
multi = {k: v for k, v in by_shot.items() if len(v) > 1}
if multi:
    allbad = sorted(k for k, v in multi.items() if all(v))
    print(f"{len(multi)} shots with several candidates: {len(multi) - len(allbad)} have a candidate without a hard fail; "
          f"all candidates hard-failed: {', '.join(allbad) or 'none'}")
    redo = [k for k in redo if k not in multi or k in allbad]

if "--redo" in opts:
    spec = json.load(open(opts["--redo"]))
    add = int(opts.get("--seed-add", 7000))
    items = {i["key"]: i for i in spec["items"]}
    keys = [k for k in dict.fromkeys(redo) if k in items]
    out = {"scenes": sorted({k.split("-")[0] for k in keys}),
           "items": [dict(items[k], seed=items[k]["seed"] + add) for k in keys]}
    json.dump(out, open(opts["--out"], "w"), ensure_ascii=False, indent=1)
    print(f"redo spec {opts['--out']}: {len(keys)} shots in {len(out['scenes'])} scenes; "
          f"{len(set(owner))} bible-spectacles shots left for the owner's override: {', '.join(sorted(set(owner)))}")
