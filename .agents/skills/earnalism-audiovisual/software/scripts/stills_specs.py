#!/usr/bin/env python3
"""Build the stills specs of a film from its approved shot plans (no hand-written prompts, no round trips with the builder).

usage: python3 stills_specs.py TITLE_ROOT FILM_N [--skip SID,SID...] [--fixes FIXES.json] [--out NAME]
Reads film/film-NN/shots/<sid>.json (approved plans), specs/world-bible.json and specs/stills-style.json and writes
specs/stills-<sid>.json per scene plus the merged specs/stills-film-NN-<NAME>.json ("scenes" + "items", default NAME 'rest')
for `job stills --candidates N --spec`. Prompt = the bible's appearance lines of the shot's bible_refs word for word, then
the plan's subject, the framing, then the place, palette and light (stills-style.json).
The builder refuses a prompt over its token limit (180 minus the house style about 63 minus the style pack prefix, 29 for
Thakurda: item budget about 88 tokens). This script uses the builder's own estimator and shortens in steps: appearance lines
cut to 30, 22, 14 words (clause by clause), the palette dropped. A subject still too long is listed: put a shorter subject
for that key in FIXES.json ({"f01s015-5": "..."}), which replaces the plan's subject only in the prompt. Positive-only words
and period terms ("pole" for a coach shaft) are checked by the builder; reword the subject, never the plan.
"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from eav import colab_jobs as cj

args = sys.argv[1:]
opt = {"--skip": "", "--fixes": None, "--out": "rest"}
for k in opt:
    if k in args:
        i = args.index(k); opt[k] = args[i + 1]; del args[i:i + 2]
root, film = args[0].rstrip("/") + "/", int(args[1])
style = json.load(open(root + "specs/stills-style.json"))
chars = json.load(open(root + "specs/world-bible.json"))["characters"]
fixes = json.load(open(opt["--fixes"])) if opt["--fixes"] else {}
skip = {s for s in opt["--skip"].split(",") if s}
LIM = cj.T5_ESTIMATE_LIMIT - cj.estimate_t5_tokens(cj.HOUSE_STYLE) - style.get("pack_tokens", 0)
W, H = style.get("size", [1344, 768])


def light_of(text):
    for r in style["lights"]:
        if any(w in text for w in r["words"]):
            return r["light"]
    return style["default_light"]


def tail(s, short):
    t = s["subject"].lower()
    if s["layer"] == "memory" or "nayanjor" in t or "mansion" in t:
        m = style["memory"]; sub = m["grey"] if any(w in t for w in m["grey"]["words"]) else m["gold"]
        return f"{m['place']} {sub['light']}" if short else f"{m['place']} {sub['palette']} {sub['light']}"
    p = style["present"]
    return f"{p['place']} {light_of(t)}" if short else f"{p['place']} {p['palette']} {light_of(t)}"


def build(s, subj, cap, short):
    parts = []
    for r in s["bible_refs"]:
        if r not in chars:
            continue
        a = chars[r]["appearance"]
        if cap:
            keep = []
            for c in a.split(", "):
                if len(" ".join(keep + [c]).split()) > cap:
                    break
                keep.append(c)
            a = ", ".join(keep)
        parts.append(a + ".")
    return re.sub(r"\s+", " ", (" ".join(parts) + " " if parts else "") + subj.rstrip(".") + ", " + s["framing"] + ". " + tail(s, short))


out, problems = {}, []
for f in sorted(glob.glob(f"{root}film/film-{film:02d}/shots/*.json")):
    if f.endswith((".input.json", ".timing.json")):
        continue
    d = json.load(open(f)); sid = d["scene_id"]
    if sid in skip:
        continue
    if not d.get("approved"):
        sys.exit(f"{sid}: the plan is not approved (plan-shots --approve first)")
    items = []
    for s in d["shots"]:
        key = f"{sid}-{s['n']}"
        subj = fixes.get(key, s["subject"])
        for cap, short in ((0, False), (30, False), (22, False), (22, True), (14, True)):
            p = build(s, subj, cap, short)
            if cj.estimate_t5_tokens(p) <= LIM:
                break
        if cj.estimate_t5_tokens(p) > LIM or cj.negative_words(p):
            problems.append((key, cj.negative_words(p), cj.estimate_t5_tokens(p)))
        items.append({"key": key, "prompt": p, "seed": int(sid[-3:]) * 1000 + s["n"], "width": W, "height": H})
    out[sid] = items
    json.dump({"scene": sid, "items": items}, open(root + f"specs/stills-{sid}.json", "w"), ensure_ascii=False, indent=1)
merged = root + f"specs/stills-film-{film:02d}-{opt['--out']}.json"
json.dump({"scenes": list(out), "items": [i for v in out.values() for i in v]}, open(merged, "w"), ensure_ascii=False, indent=1)
print(f"{len(out)} scenes, {sum(map(len, out.values()))} items -> {merged}; item budget {LIM} tokens")
for k, n, e in problems:
    print(f"  over budget or negative: {k} negatives={n} tokens={e} -> shorten its subject in FIXES.json")
