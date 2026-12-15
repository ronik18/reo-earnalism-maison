#!/usr/bin/env python3
"""Check every sound name the approved plans use against specs/sfx-words.json and write the `job sfx` spec.

usage: python3 sfx_job.py TITLE_ROOT FILM_NUMBER OUT.json
Fails (exit 1) listing plan sound names with no search words. OUT.json is {"sfx": {"<name>": "<words>"}} for
`python3 -m eav.cli job sfx --root R --film N --rates rates.json --spec OUT.json` (a CPU-only Colab job).
"""
import glob, json, sys

root, film, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
cat = json.load(open(f"{root}/specs/sfx-words.json"))["sfx"]
used, missing = set(), set()
for f in sorted(glob.glob(f"{root}/film/film-{film:02d}/shots/*.input.json")):
    for s in json.load(open(f))["shots"]:
        for n in (s.get("sound") or {}).get("sfx", []):
            (used if n in cat else missing).add(n)
if missing:
    sys.exit("no search words for: " + ", ".join(sorted(missing)))
json.dump({"sfx": {cat[n]["name"]: cat[n]["words"] for n in sorted(used)}}, open(out, "w"), ensure_ascii=False, indent=2)
print(f"{len(used)} sounds -> {out}")
