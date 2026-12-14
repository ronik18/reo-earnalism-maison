"""Compare two review mixes' pauses after the pause edits (narration/pause-edits.json, 14 Dec 2026).

The mixes have no music bed, so silencedetect on the mix measures the narration's pauses. Every pause of the old
mix is matched to the new mix after the cumulative shift of the edits before it; an edited pause must have grown
by its add_ms, and every other pause must be unchanged. Usage: pause_compare.py OLD.mp3 NEW.mp3 PAUSE_EDITS OUT.json
"""
import json, re, subprocess, sys
from pathlib import Path

NOISE_DB, MIN_SIL, TOL = -38, 0.10, 0.03
OLD, NEW, EDITS, OUT = (Path(a) for a in sys.argv[1:5])
# the six edits' places on the old mix clock (pause-refined.json mix_s, the sentence end inside each pause)
AT = {"f01s002-004": 74.6, "f01s007-006": 306.2, "f01s014-002": 651.8, "f01s016-002": 774.3,
      "f01s021-002": 1011.4, "f01s025-001": 1198.8}


def probe(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(p)], capture_output=True, text=True).stdout)


def silences(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af",
                        f"silencedetect=noise={NOISE_DB}dB:d={MIN_SIL}", "-f", "null", "-"],
                       capture_output=True, text=True)
    out, s = [], None
    for line in r.stderr.splitlines():
        a = re.search(r"silence_start: ([\d.]+)", line)
        b = re.search(r"silence_end: ([\d.]+)", line)
        if a:
            s = float(a.group(1))
        elif b and s is not None:
            out.append((s, float(b.group(1))))
            s = None
    return out


add = {k: v["add_ms"] / 1000 for k, v in json.loads(EDITS.read_text())["edits"].items()}
old, new = silences(OLD), silences(NEW)
edited = {}                      # old pause index -> unit
for k, t in AT.items():
    i = min(range(len(old)), key=lambda j: 0 if old[j][0] - 0.3 <= t <= old[j][1] + 0.3 else
            min(abs(old[j][0] - t), abs(old[j][1] - t)))
    edited[i] = k
rows, bad, shift = [], [], 0.0
for i, (a, b) in enumerate(old):
    grow = add[edited[i]] if i in edited else 0.0
    # match: the new pause whose start is nearest the shifted old start
    j = min(range(len(new)), key=lambda j: abs(new[j][0] - (a + shift)))
    na, nb = new[j]
    d_start, d_len = na - (a + shift), (nb - na) - (b - a)
    ok = abs(d_start) <= TOL and abs(d_len - grow) <= max(TOL, 0.12 * grow)
    row = {"old_s": round(a, 3), "old_len": round(b - a, 3), "new_s": round(na, 3), "new_len": round(nb - na, 3),
           "expected_growth": round(grow, 3), "ok": ok}
    if i in edited:
        row["unit"] = edited[i]
        rows.append(row)
    if not ok:
        bad.append(row)
    shift += grow
doc = {"old": {"file": str(OLD.name), "duration_s": round(probe(OLD), 3), "pauses": len(old)},
       "new": {"file": str(NEW.name), "duration_s": round(probe(NEW), 3), "pauses": len(new)},
       "expected_added_s": round(sum(add.values()), 3), "edited": rows, "mismatched": bad,
       "settings": {"noise_db": NOISE_DB, "min_silence_s": MIN_SIL, "tolerance_s": TOL}}
doc["added_s"] = round(doc["new"]["duration_s"] - doc["old"]["duration_s"], 3)
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: doc[k] for k in ("old", "new", "expected_added_s", "added_s")}, indent=1))
for r in rows:
    print(r)
print(f"{len(bad)} mismatched pause(s)")
for r in bad[:15]:
    print(" ", r)
