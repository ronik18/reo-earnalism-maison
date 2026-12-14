"""Punctuation-aware pause audit of the Kabuliwala Bengali narration takes that the review mix uses.

For every take in the final take set (u2 over u1 over the base job), detect silences, place each line (unit)
between the take-manifest boundaries, then check:
  - every line end: a sentence end (। ? !) needs a pause of at least SENT_MIN s, a clause end (, ; — :) CLAUSE_MIN s;
  - no pause longer than LONG_MAX s inside a take;
  - inside a line: a pause of at least MID_MIN s with no punctuation mark near it in the text (a break mid-phrase),
    and a line with internal sentence ends but no internal pause at all (rushed).
Position inside a line is estimated by character share (no word timings were kept), so a mid-line flag is a place to
listen, not a verdict. Writes JSON + a readable table."""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(sys.argv[1])
OUT = Path(sys.argv[2])
JOBS = ["narration-elevenlabs-b4986301", "narration-elevenlabs-b4986301-u1", "narration-elevenlabs-b4986301-u2"]
SENT = "।?!॥"
CLAUSE = ",;:—–-"
SENT_MIN, CLAUSE_MIN, LONG_MAX, MID_MIN, NOISE_DB, MIN_SIL = 0.30, 0.12, 1.60, 0.35, -38, 0.10
TRAIL = "\"'”’)]»"

final, units = {}, {}
for j in JOBS:
    m = json.loads((ROOT / "jobs" / j / "take-manifest.json").read_text())
    for t in m["takes"]:
        final[t["take_id"]] = (j, t)
    for u in m["units"]:
        units[u["unit_key"]] = u


def silences(path: Path) -> list:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af",
                        f"silencedetect=noise={NOISE_DB}dB:d={MIN_SIL}", "-f", "null", "-"],
                       capture_output=True, text=True)
    out, s = [], None
    for line in r.stderr.splitlines():
        a = re.search(r"silence_start: ([\d.]+)", line)
        b = re.search(r"silence_end: ([\d.]+)", line)
        if a:
            s = float(a.group(1))
        if b and s is not None:
            out.append((s, float(b.group(1))))
            s = None
    return out


def dur(path: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def end_mark(text: str) -> str:
    t = text.rstrip().rstrip(TRAIL).rstrip()
    t = t.rstrip("…").rstrip() if t.endswith("…") and len(t) > 1 and t[-2] in SENT else t
    return t[-1] if t else ""


findings, rows = [], []
for tid in sorted(final):
    j, t = final[tid]
    audio = ROOT / t["audio"]
    sil = silences(audio)
    total = dur(audio)
    keys = [s["unit_key"] for s in t["spans"]]
    cuts = [b["at_s"] for b in t["boundaries"]]
    bsil = [b.get("silence_s") for b in t["boundaries"]]
    edges = [0.0] + cuts + [total]
    for (a, b) in sil:
        if b - a > LONG_MAX and a > 0.2 and b < total - 0.2:
            findings.append({"take": tid, "kind": "long_pause", "at_s": round(a, 2), "pause_s": round(b - a, 2)})
    for i, k in enumerate(keys):
        text = units[k]["text"]
        lo, hi = edges[i], edges[i + 1]
        row = {"take": tid, "job": j, "unit": k, "start_s": round(lo, 2), "end_s": round(hi, 2), "text": text}
        if i < len(cuts):
            s = bsil[i]
            p = round(s[1] - s[0], 2) if s else 0.0
            mark = end_mark(text)
            row.update(end_mark=mark, end_pause_s=p, method=t["boundaries"][i].get("method"))
            need = SENT_MIN if mark in SENT else CLAUSE_MIN if mark in CLAUSE else None
            if need and p < need:
                findings.append({"take": tid, "unit": k, "kind": "short_end_pause", "mark": mark, "pause_s": p,
                                 "need_s": need, "at_s": cuts[i], "text_end": text[-40:]})
        # inside the line: pauses away from the edges
        inner = [(a, b) for (a, b) in sil if a > lo + 0.15 and b < hi - 0.15 and b - a >= MID_MIN]
        n = len(text)
        marks = [m.start() for m in re.finditer(f"[{re.escape(SENT + CLAUSE)}…]", text[:-1].rstrip(TRAIL + SENT))]
        row["inner_pauses"] = [[round(a, 2), round(b - a, 2)] for a, b in inner]
        for (a, b) in inner:
            frac = (a - lo) / max(hi - lo, 0.01)
            pos = int(frac * n)
            near = [m for m in marks if abs(m - pos) <= max(8, n * 0.12)]
            if not near:
                findings.append({"take": tid, "unit": k, "kind": "pause_without_punctuation", "at_s": round(a, 2),
                                 "pause_s": round(b - a, 2), "near_text": text[max(0, pos - 15):pos + 15]})
        inner_sent = [m for m in re.finditer(f"[{re.escape(SENT)}]", text.rstrip().rstrip(TRAIL).rstrip(SENT))]
        short_inner = [(a, b) for (a, b) in sil if a > lo + 0.15 and b < hi - 0.15 and b - a >= 0.15]
        if inner_sent and len(short_inner) < len(inner_sent):
            findings.append({"take": tid, "unit": k, "kind": "rushed_inner_sentence_end",
                             "inner_sentence_ends": len(inner_sent), "inner_pauses": len(short_inner)})
        rows.append(row)

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "pause-audit.json").write_text(json.dumps({"thresholds": {"sentence_end_min_s": SENT_MIN,
    "clause_end_min_s": CLAUSE_MIN, "long_pause_max_s": LONG_MAX, "mid_line_pause_s": MID_MIN,
    "silence_db": NOISE_DB}, "takes": len(final), "lines": len(rows), "findings": findings, "rows": rows},
    ensure_ascii=False, indent=1))
by = {}
for f in findings:
    by.setdefault(f["kind"], []).append(f)
print(f"takes {len(final)}, lines {len(rows)}, findings {len(findings)}")
for k, v in by.items():
    print(f"== {k}: {len(v)}")
    for f in v[:60]:
        print("  ", json.dumps(f, ensure_ascii=False))
ends = [r["end_pause_s"] for r in rows if "end_pause_s" in r and r.get("end_mark") in SENT]
if ends:
    ends.sort()
    print("sentence-end pauses: min", ends[0], "median", ends[len(ends) // 2], "max", ends[-1], "n", len(ends))
