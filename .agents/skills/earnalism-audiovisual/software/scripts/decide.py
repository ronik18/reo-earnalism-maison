#!/usr/bin/env python3
"""Append one autonomous decision to the title's decision log (<title root>/decisions.jsonl): what root decided under the
standing delegation (references/autonomy.md), on what evidence, who reviewed it, and later what came of it.

usage: python3 decide.py --root TITLE_ROOT --kind KIND --what "..." --evidence "..." [--scene S] [--reviewer R]
                         [--owner-quote "..."] [--outcome "..."]
KIND: job | pick | tooling | compute | plan | review | approve | breath_min | cut_at | hosted | sketch | outcome | other
KIND is free text and is not checked: these are the usual values. Prefer one of them to a new word (the log is read by kind).
`--owner-quote` records an explicit owner instruction; without it the authority is the standing delegation. Add the
`--outcome` of an earlier decision with a new line (kind "outcome", `--what` naming it): the log is append-only, and
references/lessons.md is where recurring outcomes become rules.
"""
import argparse, datetime, json, pathlib

ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True); ap.add_argument("--kind", required=True)
ap.add_argument("--what", required=True); ap.add_argument("--evidence", required=True)
ap.add_argument("--scene"); ap.add_argument("--reviewer"); ap.add_argument("--owner-quote"); ap.add_argument("--outcome")
a = ap.parse_args()
row = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "kind": a.kind, "scene": a.scene,
       "what": a.what, "evidence": a.evidence, "reviewer": a.reviewer, "outcome": a.outcome,
       "authority": {"owner_quote": a.owner_quote} if a.owner_quote else "standing delegation, owner, 5 Dec 2026"}
with open(pathlib.Path(a.root) / "decisions.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({k: v for k, v in row.items() if v is not None}, ensure_ascii=False) + "\n")
print("logged:", a.kind, a.scene or "")
