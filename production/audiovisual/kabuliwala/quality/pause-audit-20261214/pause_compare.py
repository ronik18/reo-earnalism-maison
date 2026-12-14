"""Compare two review mixes' pauses after the pause edits (narration/pause-edits.json, 14 Dec 2026).

The mixes have no music bed, so silencedetect on the mix measures the narration's pauses. Every pause of the old
mix is matched to the new mix after the cumulative shift of the edits before it; an edited pause must have grown
by its add_ms, and every other pause must be unchanged. A breath in a pause splits silencedetect's pause, so each
edit is also measured as the gap between speech frames (40 ms frames above SPEECH_DB) and for the level of the
added tone against the quietest frames of the old pause. Usage: pause_compare.py OLD.mp3 NEW.mp3 PAUSE_EDITS OUT.json
"""
import json, re, subprocess, sys
from pathlib import Path

NOISE_DB, MIN_SIL, TOL, SPEECH_DB = -38, 0.10, 0.03, -30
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


def pcm(p):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                       capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64)


def frames_db(x, a, b, f=640):
    import numpy as np
    w = x[int(a * 16000):int(b * 16000)]
    return [float(20 * np.log10(np.sqrt(np.mean(w[k:k + f] ** 2)) + 1e-12)) for k in range(0, len(w) - f + 1, f)]


def speech_gap(x, t):
    """Seconds between the last speech frame before t and the first after it (40 ms frames above SPEECH_DB)."""
    fr = frames_db(x, t - 2.0, t + 3.0)
    i = int(2.0 / 0.04)
    a = max(k for k in range(0, i + 1) if fr[k] > SPEECH_DB)
    b = min(k for k in range(i, len(fr)) if fr[k] > SPEECH_DB)
    return round((b - a - 1) * 0.04, 3), fr[a + 1:b]


xo, xn = pcm(OLD), pcm(NEW)
shift_at = 0.0
for r in sorted(rows, key=lambda r: r["old_s"]):
    g0, f0 = speech_gap(xo, r["old_s"] + r["old_len"] / 2)
    g1, f1 = speech_gap(xn, r["old_s"] + shift_at + r["old_len"] / 2)
    r["speech_gap_old_s"], r["speech_gap_new_s"] = g0, g1
    r["gap_growth_s"] = round(g1 - g0, 3)
    r["quietest_old_db"] = round(min(f0), 1) if f0 else None
    r["quietest_new_db"] = round(min(f1), 1) if f1 else None
    r["loudest_new_pause_db"] = round(max(f1), 1) if f1 else None
    r["gap_ok"] = abs(r["gap_growth_s"] - r["expected_growth"]) <= 0.06
    shift_at += r["expected_growth"]
doc = {"old": {"file": str(OLD.name), "duration_s": round(probe(OLD), 3), "pauses": len(old)},
       "new": {"file": str(NEW.name), "duration_s": round(probe(NEW), 3), "pauses": len(new)},
       "expected_added_s": round(sum(add.values()), 3), "edited": rows, "mismatched": bad,
       "settings": {"noise_db": NOISE_DB, "min_silence_s": MIN_SIL, "tolerance_s": TOL}}
doc["added_s"] = round(doc["new"]["duration_s"] - doc["old"]["duration_s"], 3)
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: doc[k] for k in ("old", "new", "expected_added_s", "added_s")}, indent=1))
for r in rows:
    print({k: r[k] for k in ("unit", "expected_growth", "speech_gap_old_s", "speech_gap_new_s", "gap_growth_s",
                             "gap_ok", "quietest_old_db", "quietest_new_db", "loudest_new_pause_db")})
print(f"{len(bad)} mismatched pause(s)")
for r in bad[:15]:
    print(" ", r)
