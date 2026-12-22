#!/usr/bin/env python3
"""Narration master v7 (takes-v7.json, passages-v8.json): the longer day-length line, joins in PCM, room tone at the real floor.

  python3 -B build_narration_master_v7.py --out DIR

Placement, edge crossfades and the lag check follow sound/build_narration_master.py; the fill is voice/room_tone.py as corrected
for E6R-13. The ten unchanged passages are decoded from their mp3 once; passages 8 and 12 are the PCM joins of join_pickups_v7.py,
so nothing in the master has been through a second lossy encode. No gain and no normalisation anywhere, as in v5 and v6.
The layout is timing-v6's with passages 8 and 12 measured by make_timing's own rule (10 ms windows at -50 dBFS, at most 150 ms of
edge silence kept); every planned pause, the 2.0 s closing hold and the 192-frame end card are kept, and what follows moves.
Writes DIR/narration-master-v7.wav and voice/narration-master-v7.json. The integration owner's timing v7 must give this layout.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):   # before numpy: threaded dot products take minutes here
    os.environ.setdefault(_v, "1")
import argparse
import copy
import importlib.util
import json
import math
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
TAKES = HERE / "takes-20261217"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


B = load("earth_master_builder", EARTH / "sound/build_narration_master.py")
RT = load("earth_room_tone", HERE / "room_tone.py")
SR = B.SR
KEEP_MS, SILENCE_DB = 150, -50.0            # make_timing's
GAPS = {"0:31": "p03", "1:54": "p04", "2:52": "p05", "7:20": "p12"}


def source(take):
    """The take's file: the PCM join where there is one, else the generator's mp3."""
    f = TAKES / f"{take}.wav"
    return f if f.exists() else TAKES / f"{take}.mp3"


def edges(x):
    """(decoded, lead, tail) in ms by make_timing.analyse_take's rule."""
    w = SR // 100
    lev = 20 * np.log10(np.maximum(np.sqrt((x[:len(x) // w * w].reshape(-1, w).astype(np.float64) ** 2).mean(1)), 1e-9))
    loud = np.nonzero(lev > SILENCE_DB)[0]
    decoded = round(len(x) * 1000 / SR)
    return decoded, int(loud[0]) * 10, max(0, decoded - (int(loud[-1]) + 1) * 10)


def layout(timing, selected, audio):
    t = copy.deepcopy(timing)
    shift = 0
    for p in t["passages"]:
        p["start_ms"] += shift
        p["take"] = f"{p['id']}-{selected[p['id']]}"
        decoded, lead, tail = edges(audio[p["id"]])
        head_trim, tail_trim = max(0, lead - KEEP_MS), max(0, tail - KEEP_MS)
        kept = decoded - head_trim - tail_trim
        if p["id"] not in ("p08", "p12") and (kept, head_trim, tail_trim) != (p["kept_ms"], p["head_trim_ms"], p["tail_trim_ms"]):
            raise SystemExit(f"{p['id']} is unchanged but measures differently: {kept}, {head_trim}, {tail_trim}")
        shift += kept - p["kept_ms"]
        p.update(decoded_ms=decoded, lead_silence_ms=lead, tail_silence_ms=tail, head_trim_ms=head_trim, tail_trim_ms=tail_trim, kept_ms=kept,
                 end_ms=p["start_ms"] + kept)
    card = next(s for s in t["shots"] if s["shot"] == 65)["frames"]
    t["totals"]["master_frames"] = math.floor((t["passages"][-1]["end_ms"] / 1000 + t["totals"]["closing_hold_s"]) * t["fps"] + 0.5) + card
    return t


def place(t, audio, tone):
    n = t["totals"]["master_frames"] * SR // t["fps"]
    master, recs, prev = np.zeros(n, np.float32), [], 0
    fade = round(B.FADE_MS * SR / 1000)
    for p in t["passages"]:
        x = audio[p["id"]]
        x = x[round(p["head_trim_ms"] * SR / 1000):len(x) - round(p["tail_trim_ms"] * SR / 1000)]
        a = round(p["start_ms"] * SR / 1000)
        if a > prev:
            master[prev:a] = tone.fill(x, a - prev)
        fi = min(fade, max(0, round((p["lead_silence_ms"] - p["head_trim_ms"]) * SR / 1000)) // 2)
        fo = min(fade, max(0, round((p["tail_silence_ms"] - p["tail_trim_ms"]) * SR / 1000)) // 2)
        seg = x.copy()
        if fi:
            th = np.linspace(0, np.pi / 2, fi, dtype=np.float32)
            seg[:fi] = seg[:fi] * np.sin(th) + tone.fill(x, fi) * np.cos(th)
        if fo:
            th = np.linspace(0, np.pi / 2, fo, dtype=np.float32)
            seg[-fo:] = seg[-fo:] * np.cos(th) + tone.fill(x, fo) * np.sin(th)
        master[a:a + len(x)] = seg
        f = source(p["take"])
        recs.append({"id": p["id"], "take": p["take"], "file": f.name, "file_sha256": B.sha(f), "start_sample": a, "end_sample": a + len(x),
                     "samples": len(x), "edge_fade_in_samples": fi, "edge_fade_out_samples": fo, "_x": x})
        prev = a + len(x)
    master[prev:] = tone.fill(recs[-1]["_x"], n - prev)
    return RT.fade_out(master, prev), recs


def tone_rows(m, spans):
    """Level of each fill without its offset (what is noise) and with it, and its repetition. The end is measured up to the fade's middle."""
    rows = {}
    for k, (a, b) in spans.items():
        seg = m[a + 480:b - 480]
        if k == "end" and not np.any(m[-SR:]):
            seg = m[a + 480:a + int(RT.FADE_S * SR)]
        r = {"from_sample": a, "to_sample": b, "noise_dbfs": round(RT.rms_db(RT.high_passed(seg)), 1), "with_offset_dbfs": round(RT.rms_db(seg), 1)}
        if len(seg) >= 0.9 * SR:
            c, lag = RT.repetition(RT.high_passed(seg))
            r.update(repetition=round(c, 3), at_lag_s=round(lag, 3))
        rows[k] = r
    return rows


def spans_of(recs, n):
    out, prev = {}, 0
    for r in recs:
        if r["start_sample"] > prev:
            out[r["id"]] = (prev, r["start_sample"])
        prev = r["end_sample"]
    return out | {"end": (prev, n)}


def lufs(x):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", "ebur128", "-f", "null", "-"],
                       input=np.asarray(x, "<f4").tobytes(), capture_output=True).stderr.decode()
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1])


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    selected = json.loads((TAKES / "takes-v7.json").read_bytes())["selected"]
    v6t = json.loads((EARTH / "timing/timing-v6.json").read_bytes())
    joins = json.loads((HERE / "joins-v7.json").read_bytes())["joins"]
    audio = {p: B.retime.read(source(f"{p}-{t}")) for p, t in selected.items()}
    t = layout(v6t, selected, audio)
    master, recs = place(t, audio, RT.Tone())
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    wav = out / "narration-master-v7.wav"
    B.write_wav24(wav, master)
    m = B.read_wav24(wav)
    lags = B.lag_check(m, recs)
    meter = B.mix.measure(wav)
    at = {r["id"]: r for r in recs}
    old, new = {}, None
    for v in ("v5", "v6"):
        f = EARTH / f"media/narration-master-{v}/narration-master-{v}.wav"
        d = json.loads((EARTH / f"voice/narration-master-v6.json" if v == "v6" else EARTH / "sound/narration-master-v5.json").read_bytes())
        if B.sha(f) != d["sha256"]:
            raise SystemExit(f"master {v} is not the recorded file")
        old[v] = (B.read_wav24(f), {q["id"]: q for q in d["takes"]})
    same = {}
    for v, (x, q) in old.items():
        for p, r in at.items():
            if p in ("p08", "p12"):
                continue
            i, j = q[p]["start_sample"], r["start_sample"]
            k0, k1 = r["edge_fade_in_samples"], r["samples"] - r["edge_fade_out_samples"]
            same[f"{p} against {v}"] = float(np.abs(x[i + k0:i + k1] - m[j + k0:j + k1]).max())
    table = {}
    for name, j in joins.items():
        r = at[name[:3]]
        s = r["start_sample"] - round(next(p for p in t["passages"] if p["id"] == name[:3])["head_trim_ms"] * SR / 1000)
        v5x, v5q = old["v5"]
        base = v5q[name[:3]]["start_sample"]
        row = {"take": name, "passage_start_sample": r["start_sample"]}
        for k in ("join_1_samples", "join_2_samples", "new_sentence_sound_samples"):
            row["master_" + k] = [s + n for n in j[k]]
        k1, k2 = j["base_samples_kept"]
        cut1, cut2 = j["join_1_samples"][0], j["join_2_samples"][1]
        tail = k2[0] + (cut2 - j["join_2_samples"][0])          # base sample at the end of join 2
        last = min(r["end_sample"] - (s + cut2), v5q[name[:3]]["end_sample"] - (base + tail)) - 480   # both end in their own edge fade
        row["outside_the_new_sentence_against_master_v5_max_difference"] = [
            float(np.abs(v5x[base + 480:base + cut1] - m[s + 480:s + cut1]).max()),
            float(np.abs(v5x[base + tail:base + tail + last] - m[s + cut2:s + cut2 + last]).max())]
        clicks = {}
        for n, (p, q) in (("join_1", row["master_join_1_samples"]), ("join_2", row["master_join_2_samples"])):
            w = m[p - 960:q + 960]
            clicks[n] = {"peak_dbfs_within_20_ms": round(20 * math.log10(float(np.abs(w).max()) + 1e-12), 1), "largest_step": float(np.abs(np.diff(w)).max()),
                         "largest_step_inside_the_new_sentence": float(np.abs(np.diff(m[row["master_new_sentence_sound_samples"][0]:row["master_new_sentence_sound_samples"][1]])).max())}
        row["click_check"] = clicks
        table[name[:3]] = row
    n_end = recs[-1]["end_sample"]
    z = np.diff(np.concatenate([[0], (m[:n_end + int(RT.FADE_S * SR) - SR // 20] == 0).astype(np.int8), [0]]))
    runs = np.nonzero(z == -1)[0] - np.nonzero(z == 1)[0]
    after = tone_rows(m, spans_of(recs, len(m)))
    worst = max(r["repetition"] for r in after.values() if "repetition" in r)
    x6, q6 = old["v6"]
    x5, q5 = old["v5"]
    before = {v: tone_rows(x, spans_of([{**q, "id": i} for i, q in qs.items()], len(x))) for v, (x, qs) in old.items()}
    floors = {p: round(RT.profile(r["_x"])[0], 1) for p, r in at.items()}
    checks = {"samples": len(m), "seconds": round(len(m) / SR, 6), "frames_at_24": len(m) * 24 / SR, "integrated_lufs": meter["lufs"],
              "true_peak_dbtp": meter["true_peak"], "loudness_range_lu": meter["lra"], "clipped_samples": int((np.abs(m) >= 0.9999).sum()),
              "worst_passage_start_error_ms": max(abs(q["best_lag_ms"]) for q in lags), "digital_zero_longest_run_ms_before_the_final_fade_ends":
              round(float(runs.max()) * 1000 / SR, 2) if len(runs) else 0.0, "silent_from_sample": n_end + int(RT.FADE_S * SR),
              "unchanged_passages_largest_difference_from_v5_and_v6": max(same.values()), "highest_repetition_in_a_filled_gap": worst,
              "passage_lufs": {p: lufs(r["_x"]) for p, r in at.items()}}
    ok = (len(m) * 24 == t["totals"]["master_frames"] * SR and checks["worst_passage_start_error_ms"] == 0 and not checks["clipped_samples"]
          and checks["digital_zero_longest_run_ms_before_the_final_fade_ends"] <= 50 and max(same.values()) == 0 and worst < 0.5
          and all(max(r["outside_the_new_sentence_against_master_v5_max_difference"]) < 2e-7 for r in table.values()))
    doc = {"schema": "earth-stops.narration-master/1", "status": "PROPOSED: not in the film; needs timing v7 and the timeline owner",
           "written_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "file": "media/narration-master-v7/narration-master-v7.wav (private media, outside git)", "sha256": B.sha(wav), "bytes": wav.stat().st_size,
           "sample_rate_hz": SR, "bit_depth": 24, "channels": 1, "inputs_sha256": {n: B.sha(f) for n, f in (
               ("takes-v7.json", TAKES / "takes-v7.json"), ("passages-v8.json", HERE / "passages-v8.json"), ("joins-v7.json", HERE / "joins-v7.json"),
               ("room_tone.py", HERE / "room_tone.py"), ("build_narration_master_v7.py", Path(__file__)), ("timing-v6.json", EARTH / "timing/timing-v6.json"))},
           "method": __doc__.split("\n\n")[2], "master_frames": t["totals"]["master_frames"],
           "layout": [{k: p[k] for k in ("id", "take", "start_ms", "end_ms", "kept_ms", "decoded_ms", "lead_silence_ms", "tail_silence_ms", "head_trim_ms", "tail_trim_ms")}
                      for p in t["passages"]],
           "takes": [{k: v for k, v in q.items() if k != "_x"} for q in recs], "checks": checks, "joins": table,
           "room_tone": {"named_gaps": GAPS, "measure": "noise_dbfs has the constant offset and everything well under 40 Hz taken out; with_offset_dbfs is the plain RMS, "
                         "which v5 and v6 records quoted", "take_floor_dbfs": floors, "before_v5": before["v5"], "before_v6": before["v6"], "after_v7": after},
           "not_shown": "no person has listened to this master or its joins"}
    (HERE / "narration-master-v7.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"ok": ok, "sha256": doc["sha256"], **checks, "joins": table, "floors": floors}, indent=1))
    for k in after:
        print(k, before["v5"][k], before["v6"][k], after[k], sep="\n   ")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
