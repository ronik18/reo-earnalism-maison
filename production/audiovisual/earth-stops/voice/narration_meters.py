#!/usr/bin/env python3
"""Measured properties of each narration take: the things no audio model heard on the known-answer controls.

On 17 December 2026 five Gemini models were given takes with planted defects (gemini_narration_review.py). None
reported hard clipping or added hiss, none reported a monotone, and only one reported a doubled speed. Those are
properties a meter reads better than a listener, so they are measured here, for every selected take AND for the same
control files, so the record shows each meter catching the control the models missed.

    python3 narration_meters.py [--write]

Needs ffmpeg, and praat-parselmouth for pitch (PITCH_PYTHON names an interpreter that has it; without it the pitch
rows say "not measured" and the take is not marked measured-clean). Limits are fixed here, before any take is read:

    crest factor   >= 9 dB     (peak over RMS; hard clipping flattens it; the clipped control reads under 4 dB)
    noise floor    <= -60 dBFS (the quietest stretch; the hiss control reads about -38 dBFS)
    pace           110 to 190 words a minute (the doubled-speed control reads about 290)
    longest pause  <= 1.5 s between two words of one sentence (the silence control has 3 s)
    pitch spread   >= 2.0 semitones standard deviation of voiced pitch (the monotone control reads under 0.5)

A take inside every limit is "measured clean" for level, noise, pace, pauses and flatness. That is a measurement.
It does not say the emphasis fits the meaning: no meter and no validated model check says that.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAKES = HERE / "takes-20261217"
LIMITS = {"crest_db_min": 9.0, "noise_floor_db_max": -60.0, "wpm_min": 110, "wpm_max": 190,
          "pause_in_sentence_s_max": 1.5, "pitch_sd_semitones_min": 2.0}
PITCH_PYTHON = os.environ.get("PITCH_PYTHON", sys.executable)
PITCH_CODE = ("import sys, json, math, parselmouth as pm\n"
              "f = pm.Sound(sys.argv[1]).to_pitch(time_step=0.01, pitch_floor=60, pitch_ceiling=400)"
              ".selected_array['frequency']\n"
              "v = sorted(x for x in f if x > 0)\n"
              "st = [12 * math.log2(x / v[len(v) // 2]) for x in v]\n"
              "m = sum(st) / len(st)\n"
              "print(json.dumps({'median_hz': round(v[len(v) // 2], 1), "
              "'sd_semitones': round((sum((x - m) ** 2 for x in st) / len(st)) ** 0.5, 2), "
              "'range_5_95_semitones': round(st[int(len(st) * .95)] - st[int(len(st) * .05)], 2), "
              "'voiced_frames': len(v)}))\n")


def astats(path):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "astats=metadata=0", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    def last(name):
        m = re.findall(rf"{name}: (-inf|[-\d.]+)", err)
        return None if not m or m[-1] == "-inf" else float(m[-1])
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    return {"crest_db": None if last("Crest factor") is None else round(20 * math.log10(last("Crest factor")), 2),
            "peak_db": last("Peak level dB"), "rms_db": last("RMS level dB"), "noise_floor_db": last("Noise floor dB"),
            "duration_s": round(int(dur[1]) * 3600 + int(dur[2]) * 60 + float(dur[3]), 3) if dur else None}


def pitch(path):
    wav = Path(str(path) + ".meter.wav")
    try:
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path), "-ac", "1", "-ar",
                        "22050", str(wav)], check=True)
        r = subprocess.run([PITCH_PYTHON, "-I", "-c", PITCH_CODE, str(wav)], capture_output=True, text=True)
        return json.loads(r.stdout) if r.returncode == 0 else None
    finally:
        wav.unlink(missing_ok=True)


def pauses(words):
    """(longest gap between two words of one sentence, where) from word times; a gap after . ? ! is between sentences."""
    worst, where = 0.0, None
    for a, b in zip(words, words[1:]):
        if a["text"].rstrip().endswith((".", "?", "!")):
            continue
        gap = b["start"] - a["end"]
        if gap > worst:
            worst, where = gap, f"{a['text']} | {b['text']} at {a['end']:.2f} s"
    return round(worst, 3), where


def silences(path, floor_db=-45, min_s=1.5):
    """Silent stretches of at least min_s anywhere in the file (for files with no word times)."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af",
                          f"silencedetect=noise={floor_db}dB:d={min_s}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return [round(float(x), 2) for x in re.findall(r"silence_duration: ([\d.]+)", err)]


def measure(path, n_words=None, words=None):
    row = astats(path)
    row["pitch"] = pitch(path)
    if n_words and row["duration_s"]:
        row["wpm"] = round(n_words / row["duration_s"] * 60)
    if words:
        row["longest_pause_in_sentence_s"], row["longest_pause_where"] = pauses(words)
    row["silences_of_1.5s_or_more"] = silences(path)
    fails = []
    if row["crest_db"] is None or row["crest_db"] < LIMITS["crest_db_min"]:
        fails.append("crest")
    if row["noise_floor_db"] is not None and row["noise_floor_db"] > LIMITS["noise_floor_db_max"]:
        fails.append("noise_floor")
    if "wpm" in row and not LIMITS["wpm_min"] <= row["wpm"] <= LIMITS["wpm_max"]:
        fails.append("pace")
    if row.get("longest_pause_in_sentence_s", 0) > LIMITS["pause_in_sentence_s_max"] or (
            "longest_pause_in_sentence_s" not in row and row["silences_of_1.5s_or_more"]):
        fails.append("pause")
    if row["pitch"] is None:
        fails.append("pitch_not_measured")
    elif row["pitch"]["sd_semitones"] < LIMITS["pitch_sd_semitones_min"]:
        fails.append("flat_pitch")
    row["outside_limits"] = fails
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--version", choices=("4", "5"), default="4", help="4: takes-v4 (script v7.4), meters.json; 5: takes-v5 (script v7.5), meters-v5.json")
    ap.add_argument("--controls-round", default="r7", help="the gemini-review round whose control files are measured")
    args = ap.parse_args()
    passages = {p["id"]: p for p in json.loads((HERE / ("passages-v5.json" if args.version == "4" else "passages-v6.json")).read_text())["passages"]}
    selected = json.loads((TAKES / f"takes-v{args.version}.json").read_text())["selected"]
    out = {"schema": "earth-stops.narration-meters/1", "limits": LIMITS, "takes": {}, "controls": {},
           "note": "Measured, not heard. A take inside every limit is measured clean for level, noise, pace, pauses "
                   "and flatness; whether the emphasis fits the meaning is not measured by anything here."}
    for p, t in sorted(selected.items()):
        take = f"{p}-{t}"
        words = [w for w in json.loads((TAKES / f"{take}.scribe.json").read_text())["words"]
                 if w.get("type", "word") == "word"]
        out["takes"][take] = measure(TAKES / f"{take}.mp3", passages[p]["words"], words)
        print(take, {k: v for k, v in out["takes"][take].items() if k not in ("longest_pause_where",)})
    man = HERE / "gemini-review" / args.controls_round / "manifest.json"
    if man.exists():
        for i in json.loads(man.read_text())["items"]:
            if i["role"] != "control_synthetic":
                continue
            f = HERE / "gemini-review" / args.controls_round / "packets" / i["review_id"] / "take.mp3"
            row = measure(f, passages[i["passage"]]["words"])
            row.update(defect=i["defect"], model_check=list(i["expect"])[0], candidate_sha256=i["candidate_sha256"])
            out["controls"][i["kind"]] = row
            print("control", i["kind"], row["outside_limits"], {k: row[k] for k in ("crest_db", "noise_floor_db", "wpm")},
                  (row["pitch"] or {}).get("sd_semitones"), row["silences_of_1.5s_or_more"])
    out["all_takes_inside_limits"] = all(not r["outside_limits"] for r in out["takes"].values())
    print("all takes inside limits:", out["all_takes_inside_limits"])
    if args.write:
        (HERE / "gemini-review" / ("meters.json" if args.version == "4" else "meters-v5.json")).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n",
                                                            encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
