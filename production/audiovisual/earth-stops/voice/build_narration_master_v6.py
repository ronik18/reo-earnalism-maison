#!/usr/bin/env python3
"""Narration master for the takes of takes-v6.json (script v7.6, PROPOSED), with room tone that does not repeat.

  python3 -B build_narration_master_v6.py --out DIR [--takes takes-v5.json]

Placement, edge crossfades and checks are those of sound/build_narration_master.py, imported and not edited. Two things differ:
the fill is voice/room_tone.py in place of the skill's looped 0.25 s piece, and after the last word the room tone fades to
silence over 1.5 s. There is no timing v6: the layout is timing-v5's, with passages 8 and 12 at their new lengths and everything
after them moved by the difference; every planned pause, the 2.0 s closing hold and the 192-frame end card are kept.
Writes DIR/narration-master-v6.wav and voice/narration-master-v6.json. With --takes takes-v5.json nothing moves and no record is
written: that build shows the fill is the only change against narration master v5.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
EARTH = HERE.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


B = load("earth_master_builder", EARTH / "sound/build_narration_master.py")
RT = load("earth_room_tone", HERE / "room_tone.py")
SR = B.SR
GAPS = {"0:31": "p03", "1:54": "p04", "2:52": "p05", "7:20": "p12"}     # the gap before this passage


def layout(timing, selected, takes_dir):
    """timing-v5 with each re-made passage at its own length; its edge silences are the old take's, whose edges it keeps."""
    t = copy.deepcopy(timing)
    shift = 0
    for p in t["passages"]:
        p["start_ms"] += shift
        take = f"{p['id']}-{selected[p['id']]}"
        n = len(B.retime.read(takes_dir / f"{take}.mp3"))
        kept = round(n * 1000 / SR) - p["head_trim_ms"] - p["tail_trim_ms"]
        if abs(kept - p["kept_ms"]) > 1:
            shift += kept - p["kept_ms"]
            p["kept_ms"] = kept
        p["end_ms"] = p["start_ms"] + p["kept_ms"]
        p["take"] = take
    card = next(s for s in t["shots"] if s["shot"] == 65)["frames"]
    hold = t["totals"]["closing_hold_s"]
    t["totals"]["master_frames"] = math.floor((t["passages"][-1]["end_ms"] / 1000 + hold) * t["fps"] + 0.5) + card
    return t


def gaps(master, t):
    out, prev = {}, 0
    for p in t["passages"]:
        a = round(p["start_ms"] * SR / 1000)
        if a > prev:
            out[p["id"]] = (prev, a)
        prev = round(p["end_ms"] * SR / 1000)
    out["end"] = (prev, len(master))
    return out


def tone_report(master, t):
    rows = {}
    for k, (a, b) in gaps(master, t).items():
        seg = master[a:b]
        if k == "end" and not np.any(seg[-SR:]):
            seg = seg[:int(RT.FADE_S * SR)]          # the fade; exact silence follows
        row = {"from_s": round(a / SR, 3), "to_s": round(b / SR, 3), "rms_dbfs": round(RT.rms_db(seg), 1),
               "peak_dbfs": round(20 * math.log10(float(np.abs(seg).max()) + 1e-12), 1)}
        if len(seg) >= SR:
            c, lag = RT.repetition(seg)
            row.update(repetition=round(c, 3), at_lag_s=round(lag, 3))
        rows[k] = row
    return rows


def build(timing, takes_dir, selected):
    tone = RT.Tone()
    real = B.retime
    B.retime = SimpleNamespace(read=real.read, room_tone=tone.fill)      # this module's name only; the skill is not touched
    try:
        master, recs = B.place(timing, takes_dir, selected)
    finally:
        B.retime = real
    return RT.fade_out(master, recs[-1]["end_sample"]), recs


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--takes", default="takes-v6.json", choices=("takes-v5.json", "takes-v6.json"))
    a = ap.parse_args(argv)
    takes_dir = HERE / "takes-20261217"
    selected = json.loads((takes_dir / a.takes).read_bytes())["selected"]
    v5 = json.loads((EARTH / "timing/timing-v5.json").read_bytes())
    t = layout(v5, selected, takes_dir)
    master, recs = build(t, takes_dir, selected)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    wav = out / ("narration-master-v6.wav" if a.takes == "takes-v6.json" else "narration-v5-takes-new-tone.wav")
    B.write_wav24(wav, master)
    back = B.read_wav24(wav)
    lags = B.lag_check(back, recs)
    m = B.mix.measure(wav)
    heard_to = recs[-1]["end_sample"] + int(RT.FADE_S * SR)
    z = np.diff(np.concatenate([[0], (back[:heard_to - SR // 20] == 0).astype(np.int8), [0]]))
    runs = np.nonzero(z == -1)[0] - np.nonzero(z == 1)[0]
    zero_ms = float(runs.max()) * 1000 / SR if len(runs) else 0.0
    peak = float(np.abs(back).max())
    checks = {"length_samples": len(back), "length_s": round(len(back) / SR, 6), "length_frames_at_24": len(back) * 24 / SR,
              "worst_passage_start_error_ms": max(abs(x["best_lag_ms"]) for x in lags), "no_clipped_sample": bool(peak < 0.9999),
              "sample_peak_dbfs": round(20 * math.log10(peak), 2), "digital_zero_longest_run_ms_before_the_final_fade_ends": round(zero_ms, 2),
              "silent_after_s": round(heard_to / SR, 3), "integrated_lufs": m["lufs"], "true_peak_dbtp": m["true_peak"],
              "loudness_range_lu": m["lra"]}
    after = tone_report(back, t)
    worst = max(r["repetition"] for r in after.values() if "repetition" in r)
    checks["highest_repetition_in_a_filled_gap"] = worst
    ok = (len(back) * 24 == t["totals"]["master_frames"] * SR and checks["worst_passage_start_error_ms"] <= 10 and checks["no_clipped_sample"]
          and zero_ms <= 50 and worst < 0.5)
    print(json.dumps({"wav": wav.name, "sha256": B.sha(wav), "ok": ok, **checks, "gaps": after}, indent=1))
    if a.takes == "takes-v6.json":
        old = B.read_wav24(EARTH / "media/narration-master-v5/narration-master-v5.wav")
        doc = {"schema": "earth-stops.narration-master/1", "status": "PROPOSED: not in the film; the timeline owner adopts it with a new timing",
               "file": "media/narration-master-v6/narration-master-v6.wav (private media, outside git)", "sha256": B.sha(wav), "bytes": wav.stat().st_size,
               "sample_rate_hz": SR, "bit_depth": 24, "channels": 1, "takes_file": "voice/takes-20261217/takes-v6.json",
               "takes_sha256": B.sha(takes_dir / "takes-v6.json"), "timing_basis": "timing/timing-v5.json",
               "timing_basis_sha256": hashlib.sha256((EARTH / "timing/timing-v5.json").read_bytes()).hexdigest(),
               "layout": [{k: p[k] for k in ("id", "take", "start_ms", "end_ms", "kept_ms", "head_trim_ms", "tail_trim_ms")} for p in t["passages"]],
               "master_frames": t["totals"]["master_frames"], "method": __doc__.split("\n\n")[2],
               "takes": [{k: v for k, v in q.items() if k != "_x"} for q in recs], "checks": checks,
               "room_tone": {"named_gaps": GAPS, "before_master_v5": tone_report(old, v5), "after": after,
                             "measure": "highest correlation of a gap with itself at lags 0.1 to 1.0 s (room_tone.repetition); limit 0.5"},
               "not_shown": "no person has listened to the master or its joins"}
        (HERE / "narration-master-v6.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
