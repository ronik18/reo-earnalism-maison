#!/usr/bin/env python3
"""Grant a scene's `breath_min` and embed the split timing rows (root's recipe, used for f01s006-f01s028).

usage: python3 grant_breath.py SCENE SECONDS "a-b,c-d" [--root TITLE_ROOT] [--film N] [--by "the authority"]
  SCENE    f01s0NN
  SECONDS  breath_min seconds (0.05-0.15): at most the smallest pause (gap between the two new rows) you cut on
  "a-b,.." measured pauses (start-end, seconds, ffmpeg silencedetect -30 dB, 0.05 s) you cut on, each inside one timing row
  --by     the authority recorded in the reason: the owner's quoted words, or (default) the standing delegation of
           5 Dec 2026 (references/autonomy.md). Always cut inside a measured pause; the floor stays 0.05 s.

Embeds the timing rows (each chosen pause split into two rows by scenevoice._split_by_position), `length_s` and the
`breath_min` block into <scene>.input.json, then prints the old and the new beats so you can remap the shots' `beats`
(a split beat becomes two; every later beat index shifts). Then: fix the split rows' texts if the word boundary is wrong
(the words must stay identical), split the over-long shot, renumber beats/plants/peak, run plan-shots, and log the decision
(software/scripts/decide.py).
"""
import argparse, copy, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from eav import scenevoice, shotplan  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("scene"); ap.add_argument("seconds", type=float); ap.add_argument("pauses")
ap.add_argument("--root", default=str(HERE.parents[4] / "production/audiovisual/thakurda"))
ap.add_argument("--film", type=int, default=1)
ap.add_argument("--by", default="Standing delegation (owner, 5 Dec 2026, references/autonomy.md)")
a = ap.parse_args()
pauses = [tuple(float(x) for x in p.split("-")) for p in a.pauses.split(",")]
P = pathlib.Path(a.root) / "film" / f"film-{a.film:02d}" / "shots"
t = json.load(open(P / f"{a.scene}.timing.json"))
inp = P / f"{a.scene}.input.json"
d = json.load(open(inp))
rows = copy.deepcopy(d.get("timing") or t["timing"])
text = " ".join(r["text"] for r in t["timing"])
old = shotplan.beats(text, t["timing"], shotplan.BREATH_MIN_S)
for lo, hi in pauses:
    i = next((k for k, r in enumerate(rows) if r["start"] < lo and hi < r["end"]), None)
    if i is None:
        print(f"pause {lo}-{hi} is not inside one timing row (it may already be a row boundary): skipped"); continue
    res = scenevoice._split_by_position(rows[i], (lo, hi))
    if res is None:
        print(f"pause {lo}-{hi}: the row has no word boundary"); continue
    left, right = res
    right["unit_key"] = rows[i].get("unit_key")
    rows[i:i + 1] = [left, right]
    print(f"split row at {lo}-{hi}: [{left['text']}] | [{right['text']}]")
d["timing"], d["length_s"] = rows, t["length_s"]
d["breath_min"] = {"seconds": a.seconds, "reason": f"{a.by}: cut on the measured pauses " + ", ".join(f"{lo:g}-{hi:g} s" for lo, hi in pauses)
                   + f" inside unpunctuated clauses, measured on voice/{a.scene}.wav with ffmpeg silencedetect (-30 dB, 0.05 s minimum); "
                   "the standard stays 0.15 s at -38 dBFS for every other scene. Word positions in the split rows are estimated at an "
                   "even rate, so the pictures may sit up to about 1 s off their words."}
json.dump(d, open(inp, "w"), ensure_ascii=False, indent=1)
new = shotplan.beats(text, rows, a.seconds)
print("OLD beats:"); [print(" ", b["n"], round(b["start"], 2), round(b["end"], 2), b["text"][:50]) for b in old]
print("NEW beats:"); [print(" ", b["n"], round(b["start"], 2), round(b["end"], 2), b["text"][:50]) for b in new]
