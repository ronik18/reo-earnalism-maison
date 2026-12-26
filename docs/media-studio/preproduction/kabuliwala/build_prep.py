#!/usr/bin/env python3
"""Rebuild captions, chapters and the edit map of the Kabuliwala preparation pack.

Reads only: production/audiovisual/kabuliwala{,-en} (plan, take manifest, review records, scene draft) and
timing/review-mix-timing.{bn,en}.json (per-unit times of the two review mixes, taken from a rebuild whose mix was
byte-identical to the recorded one). Writes only inside this folder. No network, no spend.
"""
import csv, glob, hashlib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "skills/earnalism-audiovisual/software"))
sys.dont_write_bytecode = True
from eav import film  # noqa: E402  (captions(): the house cue rules)

AV = REPO / "production/audiovisual"
ED = {"bn": "kabuliwala", "en": "kabuliwala-en"}
# title, author and closing word, located in each mix with ffmpeg silencedetect (-45 dB, 0.25 s)
FRAMES = {"bn": [(1.06, 2.25, "কাবুলিওয়ালা"), (3.06, 4.24, "রবীন্দ্রনাথ ঠাকুর"), (1393.20, 1393.80, "সমাপ্ত।")],
          "en": [(1.06, 2.16, "The Kabuliwala"), (2.93, 4.41, "Rabindranath Tagore"), (1414.78, 1415.38, "The End.")]}


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def units_of(ed):
    base = sorted(p for p in glob.glob(str(AV / ED[ed] / "jobs/narration-elevenlabs-*/take-manifest.json"))
                  if not re.search(r"-u\d+/", p))
    assert len(base) == 1, base
    return {u["unit_key"]: u["text"] for u in load(base[0])["units"]}


def timing_of(ed):
    d = load(HERE / f"timing/review-mix-timing.{ed}.json")
    return d, {u["unit_key"]: [u["start_s"], u["end_s"]] for u in d["unit_times"]}


def captions(ed):
    text, (_, t) = units_of(ed), timing_of(ed)
    notes = []
    if ed == "bn":
        # heading run straight into sentence 1 (quality/owner-listen-20261212): measured pause 6.45-6.75 s
        t["f01s001-001"][1] = 6.75
        t["f01s001-002"] = [6.75, t["f01s001-002"][1]]
        # "...।" is an elision mark with nothing spoken; its pause falls inside the next sentence
        t["f01s017-003"][0] = t.pop("f01s017-002")[0]
        del text["f01s017-002"]
        notes.append("f01s001-001/002 re-split at the measured pause; f01s017-002 (spoken as nothing) folded into 003")
    timing = [{"unit_key": k, "start": a, "end": b} for k, (a, b) in t.items()]
    units = [{"unit_key": k, "text": v} for k, v in text.items() if k in t]
    for i, (a, b, s) in enumerate(FRAMES[ed]):
        key = f"frame-{i}"
        timing.append({"unit_key": key, "start": a, "end": b})
        units.append({"unit_key": key, "text": s})
    for fmt in ("srt", "vtt"):
        out = film.captions(timing, units, ed, fmt=fmt)
        (HERE / f"captions/kabuliwala.{ed}.review-mix.{fmt}").write_text(out, encoding="utf-8")
    return out.count("-->"), notes


def paragraphs(ed):
    """{unit_key: paragraph number} (0 = heading) by walking the plan's blocks in order."""
    src = load(AV / ED[ed] / "source.json")["units"][0]["paragraphs"]
    number = {p["anchor_id"]: i for i, p in enumerate(src)}
    plan = load(AV / ED[ed] / "plan.json")["plan"]["films"][0]["scenes"]
    squash = lambda s: re.sub(r"\s+", "", s)
    text, out = units_of(ed), {}
    for sc in plan:
        blocks, i, pos = sc["blocks"], 0, 0
        for key in sorted(k for k in text if k.startswith(sc["scene_id"] + "-")):
            u = squash(text[key])
            while True:
                at = squash(blocks[i]["text"]).find(u, pos)
                if at >= 0:
                    out[key], pos = number[blocks[i]["anchor_id"]], at + len(u)
                    break
                i, pos = i + 1, 0
                assert i < len(blocks), (ed, key, text[key])
    return out


def ts(s):
    return f"{int(s // 60):02d}:{s % 60:05.2f}"


def edit_map():
    scenes = load(AV / "kabuliwala/preproduction/scenes.json")["scenes"]
    span = {}
    for ed in ED:
        para, (d, t) = paragraphs(ed), timing_of(ed)
        if ed == "bn":   # same re-split as the captions
            t["f01s001-002"] = [6.75, t["f01s001-002"][1]]
        for key, n in para.items():
            if key in t and n:
                a, b = span.setdefault((ed, n), [t[key][0], t[key][1]])
                span[(ed, n)] = [min(a, t[key][0]), max(b, t[key][1])]
    places = {"study": "plate-study-day", "study window": "plate-study-day", "study door": "plate-study-day",
              "study at dusk": "plate-study-day", "street_door": "plate-street-door-day", "lane": "plate-lane-day",
              "winter_lane": "plate-lane-winter", "inner_courtyard": "plate-inner-courtyard-day",
              "wedding_courtyard": "plate-wedding-courtyard-day", "gate_platform": "plate-gate-platform-dawn",
              "pass_vision": "plate-pass-vision-day", "homeland_vision": "plate-homeland-vision-day",
              "novel_vision": "plate-novel-vision-night"}
    rows = []
    for sc in scenes:
        n = int(sc["scene_id"][-3:])
        refs, extra = [], []
        for c in sc["characters"]:
            r = {"mini_child": "anchor-mini-default", "mini_bride": "anchor-mini-bride",
                 "rahamat": "anchor-rahamat-default", "rahamat_after": "anchor-rahamat-after",
                 "narrator": "anchor-narrator-later" if n >= 19 else "anchor-narrator-default",
                 "mother": "anchor-mother-default", "constables": "anchor-constables-default"}.get(c)
            (refs if r else extra).append(r or c)
        for p in sc["location"].split(" / "):
            r = places.get(p.strip().replace(" at dusk", ""))
            if r:
                refs.append(r)
            else:
                extra.append(p.strip())
        row = {"scene": sc["scene_id"], "paragraphs": " ".join(dict.fromkeys(map(str, sc["bn_paragraphs"])))}
        for ed in ED:
            a = min(span[(ed, p)][0] for p in sc["bn_paragraphs"] if (ed, p) in span)
            b = max(span[(ed, p)][1] for p in sc["bn_paragraphs"] if (ed, p) in span)
            row.update({f"{ed}_in": ts(a), f"{ed}_out": ts(b), f"{ed}_speech_s": round(b - a, 1)})
        row.update({"place": sc["location"], "time": sc["time_of_day"], "mood": sc["mood"],
                    "references": " ".join(dict.fromkeys(refs)), "no_reference_sheet": " ".join(dict.fromkeys(extra)),
                    "wan_candidate": sc.get("wan_tier") or "", "beat": sc["beat"], "picture_status": "MISSING"})
        rows.append(row)
    with open(HERE / "edit-map.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    for ed in ED:
        print(ed, "cues", captions(ed))
    rows = edit_map()
    print("scenes", len(rows))
