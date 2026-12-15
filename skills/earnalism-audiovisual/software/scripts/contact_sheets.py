#!/usr/bin/env python3
"""Contact sheets for the owner's stills picks, one page per 8 shots, plus a recommended-picks draft (never a recorded pick).

usage: python3 contact_sheets.py TITLE_ROOT FILM_N [--out DIR] [--scenes f01s004,f01s005] [--per-page 8]
Reads every imported stills job (stills/<job>/<key>--cN.png with its .gate.json, import order from record.json), the approved
plans (shot framing, subject) and writes DIR/<scene>-pN.jpg (default DIR picks/sheets), DIR/index.md and DIR/recommended.json.
Each row is one shot: its key, framing, plan subject, then every candidate of every job, labelled "<job> cN" with a border:
green = no gate note, amber = needs review / possible-anachronism advice, red = hard fail (anachronism, eye or hand), blue =
a hard fail that is only the bible's spectacles (owner override), grey = no gate result (older jobs). A star marks the
recommendation: the newest candidate without a hard fail, preferring gate-clean over advisory. recommended.json is
{"<job>": {"<key>": <n>}} in the shape `eav pick --job J --choices FILE` takes, so the owner (or an owner-authorised call)
can record it as is; root never records a pick for the owner. The identity gate is not run here (it needs the anchor picks).
"""
import glob, json, os, re, sys
from PIL import Image, ImageDraw, ImageFont

args = sys.argv[1:]
opt = {"--out": None, "--scenes": "", "--per-page": "8"}
for k in opt:
    if k in args:
        i = args.index(k); opt[k] = args[i + 1]; del args[i:i + 2]
root, film = args[0].rstrip("/"), int(args[1])
out = opt["--out"] or f"{root}/picks/sheets"
only = {s for s in opt["--scenes"].split(",") if s}
per = int(opt["--per-page"])
os.makedirs(out, exist_ok=True)
rec = json.load(open(f"{root}/record.json"))
order = [e["detail"].get("job_id") for e in rec["events"] if e["stage"] == "import" and e["result"] == "accepted"]
order = [j for j in order if j and os.path.isdir(f"{root}/stills/{j}")]
spectacled = set()
try:
    chars = json.load(open(f"{root}/specs/world-bible.json"))["characters"]
    glasses = {k for k, v in chars.items() if "spectacles" in (v.get("appearance") or "").lower()}
except (OSError, KeyError, ValueError):
    glasses = set()
plans = {}
for f in sorted(glob.glob(f"{root}/film/film-{film:02d}/shots/*.json")):
    if f.endswith((".input.json", ".timing.json")):
        continue
    d = json.load(open(f))
    for s in d["shots"]:
        plans[f"{d['scene_id']}-{s['n']}"] = s
        if glasses & set(s.get("bible_refs") or []):
            spectacled.add(f"{d['scene_id']}-{s['n']}")

cands = {}   # key -> [(job, n, png, status)]
for rank, j in enumerate(order):
    for png in sorted(glob.glob(f"{root}/stills/{j}/*--c*.png")):
        m = re.match(r"(.+)--c(\d+)\.png$", os.path.basename(png))
        if not m:
            continue
        key, n = m.group(1), int(m.group(2))
        gp = png[:-4] + ".gate.json"
        if not os.path.exists(gp):
            st = "none"
        else:
            g = json.load(open(gp))
            # same rule as `eav pick`: a certain fail is pass false with needs_review false
            hard = g.get("pass") is False and not g.get("needs_review")
            if hard:
                st = "spectacles" if (key in spectacled and g.get("anachronisms") == ["modern eyeglasses"]
                                      and not g.get("hands_detached") and g.get("eyes") in (0, 2, None) and len(g.get("notes") or []) <= 1) else "hard"
            else:
                st = "clean" if g.get("pass") and not g.get("notes") else "advice"
        cands.setdefault(key, []).append((j, n, png, st))

COL = {"clean": (46, 160, 67), "advice": (230, 160, 20), "hard": (200, 40, 40), "spectacles": (50, 110, 220), "none": (140, 140, 140)}
try:
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    FB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)
except OSError:
    F = FB = ImageFont.load_default()
TW, TH, TXT, GAP = 320, 182, 360, 8


def recommend(lst):
    for want in (("clean",), ("advice", "none")):
        for c in reversed(lst):
            if c[3] in want:
                return c
    return None


def wrap(text, width):
    lines, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > width:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + ([cur] if cur else [])


def scene_of(k):
    m = re.match(r"(f\d+s\d+)-", k)
    return m.group(1) if m else "anchors"


def sortkey(k):
    m = re.match(r"(.+?)-(\d+)$", k)
    return (m.group(1), int(m.group(2))) if m else (k, 0)


scenes = {}
for k in cands:
    scenes.setdefault(scene_of(k), []).append(k)
recommended, lines_md, tot = {}, ["# Stills pick sheets\n"], 0
for sc in sorted(scenes):
    if only and sc not in only:
        continue
    keys = sorted(scenes[sc], key=sortkey)
    for p in range(0, len(keys), per):
        page = keys[p:p + per]
        rows = []
        for k in page:
            n = len(cands[k]); rows.append((k, (n + 3) // 4))
        H = sum(max(TH + 26, 130) * r + 10 for _, r in rows) + 40
        W = TXT + 4 * (TW + GAP) + 20
        im = Image.new("RGB", (W, H), (250, 247, 240)); dr = ImageDraw.Draw(im)
        dr.text((10, 8), f"{sc} page {p // per + 1}   star = recommended (newest candidate without a hard fail); border green clean, amber advice, red hard fail, blue deputy spectacles (owner override), grey no gate", font=F, fill=(40, 40, 40))
        y = 34
        for k, r in rows:
            plan = plans.get(k, {})
            hrow = max(TH + 26, 130) * r
            dr.text((10, y), k, font=FB, fill=(20, 20, 20))
            dr.text((10, y + 22), f"{plan.get('framing', '')}, {plan.get('motion', '')}", font=F, fill=(90, 90, 90))
            for i, ln in enumerate(wrap(plan.get("subject", ""), 44)[:7]):
                dr.text((10, y + 44 + i * 18), ln, font=F, fill=(40, 40, 40))
            rc = recommend(cands[k])
            for i, c in enumerate(cands[k]):
                j, n, png, st = c
                x = TXT + (i % 4) * (TW + GAP); yy = y + (i // 4) * (TH + 26)
                t = Image.open(png).convert("RGB"); t.thumbnail((TW, TH))
                dr.rectangle([x - 3, yy - 3, x + TW + 2, yy + TH + 2], fill=COL[st])
                im.paste(t, (x, yy))
                star = "★ " if rc is c else ""
                dr.text((x, yy + TH + 4), f"{star}{j[-14:]} c{n} {st}", font=F, fill=COL[st] if rc is not c else (0, 0, 0))
            y += hrow + 10
            if rc:
                recommended.setdefault(rc[0], {})[k] = rc[1]
            tot += 1
        name = f"{sc}-p{p // per + 1}.jpg"
        im.save(f"{out}/{name}", quality=80)
        lines_md.append(f"- [{name}]({name}): {page[0]} to {page[-1]} ({len(page)} shots)")
json.dump(recommended, open(f"{out}/recommended.json", "w"), indent=1)
open(f"{out}/index.md", "w").write("\n".join(lines_md) + f"\n\n{tot} shots; recommended.json holds {sum(len(v) for v in recommended.values())} suggested picks "
                                    "(not recorded). Record with `eav pick --job J --choices FILE` per job (owner's call).\n")
print(f"{tot} shots in {len(lines_md) - 1} sheets -> {out}; {sum(len(v) for v in recommended.values())} recommended")
