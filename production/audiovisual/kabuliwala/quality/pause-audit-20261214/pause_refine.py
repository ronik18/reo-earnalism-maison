"""Second pass over pause-audit.json: separate real pause problems from line-cut artefacts and place each on the
review-mix clock (take start = previous take start + its duration + the gap after its last line; anchored and checked
against review.json's voicecheck flags, whose start_s and t_s give a take's exact start)."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(sys.argv[1]); AUD = ROOT / "quality/pause-audit-20261214"
a = json.loads((AUD / "pause-audit.json").read_text())
rev = json.loads((ROOT / "maison/review/review.json").read_text())
JOBS = ["narration-elevenlabs-b4986301", "narration-elevenlabs-b4986301-u1", "narration-elevenlabs-b4986301-u2"]
final, gaps = {}, {}
for j in JOBS:
    m = json.loads((ROOT / "jobs" / j / "take-manifest.json").read_text())
    for t in m["takes"]:
        final[t["take_id"]] = t
    for u in m["units"]:
        gaps[u["unit_key"]] = (u.get("gap_after") or {}).get("ms") or 0


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(p)], capture_output=True, text=True).stdout)


anchors = {}
for f in rev["voicecheck_flags"]:
    if "start_s" in f and "t_s" in f:
        anchors.setdefault(f["take_id"], round(f["start_s"] - f["t_s"], 3))
order = sorted(final)
start, t0, drift = {}, None, []
for tid in order:
    if tid in anchors:
        if t0 is not None:
            drift.append(round(anchors[tid] - t0, 3))
        t0 = anchors[tid]
    elif t0 is None:
        t0 = 0.0
    start[tid] = t0
    last = final[tid]["spans"][-1]["unit_key"]
    t0 = t0 + dur(ROOT / final[tid]["audio"]) + gaps.get(last, 0) / 1000
first_anchor = next(t for t in order if t in anchors)
# takes before the first anchor: count back from it
back = anchors[first_anchor]
for tid in reversed(order[:order.index(first_anchor)]):
    last = final[tid]["spans"][-1]["unit_key"]
    back = back - gaps.get(last, 0) / 1000 - dur(ROOT / final[tid]["audio"])
    start[tid] = back

rows = {(r["take"], r["unit"]): r for r in a["rows"]}
real_short, artefact, mid_long, mid_breath, longp = [], [], [], [], []
for f in a["findings"]:
    mix = lambda t: round(start[f["take"]] + t, 1)
    if f["kind"] == "short_end_pause":
        r = rows[(f["take"], f["unit"])]
        span = r["end_s"] - r["start_s"]
        tail = [p for p in r["inner_pauses"] if p[0] >= r["start_s"] + 0.75 * span and p[1] >= 0.30]
        (artefact if tail else real_short).append(dict(f, mix_s=mix(f["at_s"]), real_pause=tail))
    elif f["kind"] == "pause_without_punctuation":
        r = rows[(f["take"], f["unit"])]
        span = r["end_s"] - r["start_s"]
        near_end = f["at_s"] >= r["start_s"] + 0.75 * span and r.get("end_mark") is not None
        if near_end and r.get("end_pause_s", 1) < 0.30:
            continue   # it is this line's own sentence-end pause; the line cut sits after it
        (mid_long if f["pause_s"] >= 0.60 else mid_breath).append(dict(f, mix_s=mix(f["at_s"])))
    elif f["kind"] == "long_pause":
        longp.append(dict(f, mix_s=mix(f["at_s"])))
out = {"anchor_drift_s": drift, "real_short_sentence_end": real_short, "cut_artefacts": len(artefact),
       "mid_phrase_long": mid_long, "mid_phrase_breaths": len(mid_breath), "long_pauses": longp,
       "breaths": mid_breath}
(AUD / "pause-refined.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print("anchor drift (s):", drift[:20], "max", max(map(abs, drift)) if drift else None)
print("cut artefacts (pause is there, line cut placed after it):", len(artefact))
print("REAL short sentence ends:", len(real_short))
for f in real_short:
    print(f"  {f['mix_s']:>7.1f}s {f['unit']} pause {f['pause_s']} s  …{f['text_end'][-30:]}")
print("mid-phrase pauses >= 0.6 s away from punctuation:", len(mid_long))
for f in mid_long:
    print(f"  {f['mix_s']:>7.1f}s {f['unit']} {f['pause_s']} s  near: {f['near_text']}")
print("mid-phrase breaths 0.35-0.6 s:", len(mid_breath))
print("long pauses > 1.6 s:", [(x['mix_s'], x['pause_s']) for x in longp])
