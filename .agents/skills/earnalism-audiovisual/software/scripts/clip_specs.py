#!/usr/bin/env python3
"""Build the film_clips specs of a film from its approved shot plans and the owner's recorded stills picks.

usage: python3 clip_specs.py TITLE_ROOT FILM_N [--takes 2] [--scenes SID,SID...] [--price RATES.json]
For every scene with a motion == "wan" shot it writes specs/<sid>.film_clips.json ({"scene", "art_dir", "items"}) for
`job film_clips --spec` (or, joined, a film-wide spec with "scenes"). Each Wan shot gets `--takes` takes (the first pass is 2),
each a chain of clips long enough to cover the shot's render length (shotplan.clips_for), the first clip from the shot's picked
still, every further clip a continuation (continue_from) carrying the plan's next `actions` entry. The picked still is
copied byte for byte (sha256 checked against the pick) to <root>/clip-sources/<sid>-<n>.png because art_dir images are plain
<name>.png files. Prompts say one physical action plus a locked-off camera and name nothing negative (the builder carries the
negative prompt). Keys: <sid>-<n> (take 1), <sid>-<n>-t2 (take 2) and -cK for the continuations. Seeds are deterministic.
--price RATES prints the per-scene forecast CU (the builder's own forecast) and the film total; it writes nothing.
A Wan shot without a pick is listed and skipped (the owner's pick comes first).
"""
import glob, hashlib, json, os, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from eav import colab_jobs as cj, shotplan, budget

args = sys.argv[1:]
opt = {"--takes": "2", "--scenes": "", "--price": None}
for k in opt:
    if k in args:
        i = args.index(k); opt[k] = args[i + 1]; del args[i:i + 2]
root, film = args[0].rstrip("/"), int(args[1])
takes = int(opt["--takes"])
only = {s for s in opt["--scenes"].split(",") if s}
rates = json.load(open(opt["--price"])) if opt["--price"] else None

picks = {}   # key -> {"file","sha256"} (the latest pick file of each job wins; later jobs win per key)
for f in sorted(glob.glob(f"{root}/picks/*.pick-*.json"), key=lambda p: (os.path.getmtime(p), p)):
    for key, c in json.load(open(f)).get("choices", {}).items():
        picks[key] = c

total, missing = 0.0, []
os.makedirs(f"{root}/clip-sources", exist_ok=True)
for plan_path in sorted(glob.glob(f"{root}/film/film-{film:02d}/shots/f*[0-9].json")):
    plan = json.load(open(plan_path))
    sid = plan["scene_id"]
    wans = [s for s in plan["shots"] if s["motion"] == "wan"]
    if not wans or (only and sid not in only):
        continue
    need = shotplan.render_frames(plan["shots"])
    items = []
    for s in wans:
        n = s["n"]; key = f"{sid}-{n}"
        pk = picks.get(key)
        if not pk:
            missing.append(key); continue
        src = f"{root}/{pk['file']}"
        if hashlib.sha256(open(src, "rb").read()).hexdigest() != pk["sha256"]:
            sys.exit(f"{key}: picked still {pk['file']} changed since it was picked")
        dst = f"{root}/clip-sources/{key}.png"
        if rates is None:
            shutil.copyfile(src, dst)
        w, h = (int(x) for x in s["wan_res"].split("x"))
        acts = s.get("actions") or [s["subject"]]
        k_clips = shotplan.clips_for(need[n])
        for t in range(1, takes + 1):
            base = key if t == 1 else f"{key}-t2" if t == 2 else f"{key}-t{t}"
            for c in range(k_clips):
                act = acts[c] if c < len(acts) else f"{acts[-1]}; the movement settles gently"
                items.append({"key": base if c == 0 else f"{base}-c{c}", "shot": n,
                              "image": f"{key}.png" if c == 0 else None,
                              "continue_from": None if c == 0 else (base if c == 1 else f"{base}-c{c - 1}"),
                              "seed": 71000 + int(sid[-3:]) * 100 + n * 4 + (t - 1) * 2 + (c % 2) + 7 * (c // 2),
                              "width": w, "height": h,
                              "prompt": f"{act}. Static locked-off camera, smooth natural motion."})
    if not items:
        continue
    spec = {"scene": sid, "art_dir": f"{root}/clip-sources", "items": items}
    if rates is not None:
        comp = cj.derive_compute("film_clips", {"items": items}, rates, len(items))
        job = {"kind": "film_clips", "compute": comp, **comp}
        try:
            cu = budget.forecast(job, rates)
        except Exception as e:   # the forecast needs the job as the builder shapes it
            cu = float("nan"); print("forecast:", e)
        total += cu
        print(f"{sid}: {len(items)} clips, ~{cu:.2f} CU (without depth maps and session set-up)")
    else:
        json.dump(spec, open(f"{root}/specs/{sid}.film_clips.json", "w"), indent=1, ensure_ascii=False)
        print(f"{sid}: {len(items)} clip items")
if rates is not None:
    print(f"total ~{total:.2f} CU")
if missing:
    print("NO PICK (skipped):", ", ".join(missing))
