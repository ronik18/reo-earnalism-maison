#!/usr/bin/env python3
"""Write arrange-mix-proof-v2.json from a finished mix 2 run (arrange_mix2 record, measure_mix2 output, asr_wer results, the listening copies).

  python3 -B -I make_mix2_records.py --run DIR --listen DIR --run-utc 2026-12-18T09:..Z

music-rights-draft-v2.json is NOT written: the plan's cue windows, the stems used and the effects are the placements of mix 1; only processing changed (a 25 Hz
high-pass on the music, a narrow notch at 86.06 Hz in two stems, M09's phrase stem continued by a crossfade of the same stem). The proof record says so, with the
derived stem's hash, so root can decide whether the v1 draft needs a processing note.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--listen", required=True)
    ap.add_argument("--run-utc", required=True)
    ap.add_argument("--tag", default="mix2-")
    a = ap.parse_args(argv)
    run = Path(a.run)
    rec = json.loads((run / f"{a.tag}record.json").read_text()) if (run / f"{a.tag}record.json").is_file() else json.loads((run / "mix2-record.json").read_text())
    ms = json.loads((run / f"{a.tag}measure.json").read_text()) if (run / f"{a.tag}measure.json").is_file() else json.loads((run / "mix2-measure.json").read_text())
    ac = rec["audio_check"]["report"]
    th = ac["thresholds"]
    mg, nst, ld = ms["margin"], ms["narration_short_term"], ms["loudness"]
    wer = {}
    for name in ("whisper-master", "parakeet-master", "whisper-narration-only", "parakeet-narration-only"):
        p = run / f"mix2-wer-{name}.json"
        if p.is_file():
            w = json.loads(p.read_text())
            c = w["strict_eav_audio_check"]
            wer[name] = {"strict_wer": round(c["rate"], 4), "strict_errors": c["errors"], "reference_words": c["reference_words"], "substitutions": c["substitutions"], "insertions": c["insertions"], "deletions": c["deletions"],
                         "differences_by_class_after_verify_narration": w["differences_by_class"], "content_differences": [{"script": d["script"], "heard": d["heard"], "context": d["context"]} for d in w["content_differences"]],
                         "audio_sha256": w["audio_sha256"], "transcript_sha256": w["transcript_sha256"], "script_sha256": w["script_sha256"]}
    strict_ok = bool(wer) and all(v["strict_wer"] <= th["max_wer"] for v in wer.values())
    rows = {
        "R-C2 integrated": {"threshold": f"{th['integrated_target']} LUFS +/- {th['integrated_tolerance']}", "measured": ld["master"]["lufs"], "verdict": "PASS" if abs(ld["master"]["lufs"] - th["integrated_target"]) <= th["integrated_tolerance"] else "FAIL"},
        "R-C2 true peak": {"threshold": f"no higher than {th['max_true_peak']} dBTP", "measured": ld["master"]["true_peak"], "verdict": "PASS" if ld["master"]["true_peak"] <= th["max_true_peak"] else "FAIL"},
        "R-C2 narration short-term floor": {"threshold": f"no lower than {th['min_short_term']} LUFS over windows at least half speech", "measured_min": nst["min_lufs"], "windows": nst["windows"],
                                            "verdict": "PASS" if nst["min_lufs"] >= th["min_short_term"] else "FAIL", "note": "the narration is mix 1's, unchanged except the 1.0 s tail fade; its minimum sits exactly on the floor, as before"},
        "R-C3 music and effects under narration": {"threshold": f"at least {th['min_margin']} LU below while speech is present", "measured_min_lu": mg["min_lu"], "median_lu": mg["median_lu"], "p10_lu": mg["p10_lu"], "p90_lu": mg["p90_lu"],
                                                   "windows": mg["windows"], "windows_below": mg["windows_below_contract_threshold"], "windows_below_12_5": mg["windows_below_12_5"],
                                                   "verdict": "PASS" if mg["windows_below_contract_threshold"] == 0 else "FAIL"},
        "R-C1 word error rate": {"verdict": "NOT PASSED UNDER THE STRICT NORMALISATION; content differences listed" if not strict_ok else "PASS", "threshold": f"at most {th['max_wer']}", "runs": wer,
                                 "reading": "the strict check (eav audio-check, numbers and number words not equated) is above 3 per cent in each run because the script spells numbers and units out and the recognisers write digits and 'km' "
                                            "and American spellings; the verify_narration classes (form, homophone, name) set those aside and leave the content differences listed. A recogniser is not a hearing."},
        "R-C4 pronunciation": {"verdict": "NEEDS A LISTENER", "reason": "subjective row; nothing here can hear"},
    }
    listen = {p.name: {"sha256": sha(p), "bytes": p.stat().st_size} for p in sorted(Path(a.listen).glob("*.m4a"))}
    scratch = {p.name: sha(p) for p in sorted(run.glob("mix2-*.wav"))}
    stems = rec["stems"]
    notches = {k: {lab: d for lab, d in v["lines_before"].items() if d.get("notched")} for k, v in stems.items() if v["notched_hz"]}
    lines = {k: {lab: {"over_neighbours_db": d["over_neighbours_db"], "peak_hz": d["peak_hz"]} for lab, d in v["lines_before"].items()} for k, v in stems.items()}
    derived = {p.name: sha(p) for p in sorted((run / "stems-stage").glob("*.wav")) if not p.is_symlink()}
    out = {"schema": "earth-stops.arrange-mix-proof/2", "kind": "REAL stems (job music-4285f52d, ACE-Step v1 3.5B), margin-targeting bed; measured by scripts, not heard", "run_utc": a.run_utc,
           "command": "arrange_mix2.py --stems music/music-4285f52d --sfx sfx --narration-master-level mix1-narration-at-master-level.wav --fx-master-level mix1-fx-at-master-level.wav --out DIR; "
                      "measure_mix2.py; asr_wer.py --recogniser whisper|parakeet on the master and on the narration alone",
           "script_note": "arrange_mix2.py's module docstring (a comment) was reworded after the run; no code line changed after it",
           "script_sha256": {n: sha(HERE / n) for n in ("arrange_mix2.py", "measure_mix2.py", "asr_wer.py", "arrange_mix.py")},
           "inputs": {"timing": "timing/timing-v5.json", "plan_sha256": sha(HERE / "arrangement-plan-v1.json"), "contract": "prove/contract-v3.json",
                      "narration": "mix 1's levelled narration at master level (sha256 59d37fef43f8e6711ca6c37f0dfbace5faf7e1a827e4805d5eb20a78ebb35143), unchanged except the last 1.0 s faded to zero",
                      "effects": "mix 1's effects at master level, unchanged (same placements and level; sha256 ef9d58eb586ad8aaf83909f2a245b7b3b2b633b4d468752e48de5e2a2026435e)",
                      "stems": {k: v["file"] for k, v in rec["bed_build"]["stems"].items()}},
           "settings": rec["settings"], "contract_rows": rows,
           "overall": "R-C2 and R-C3 measured PASS; R-C1 strict check not passed under the contract's normalisation (numbers and units), content differences few and listed; R-C4 and every listening judgement NEEDS A LISTENER; "
                      "a mix that passes its meters is not an accepted mix",
           "margin": {k: v for k, v in mg.items() if k != "worst_10s_windows_mean_lu"}, "margin_worst_10s_windows": mg["worst_10s_windows_mean_lu"],
           "gaps_0_8_s_or_more": ms["gaps_0_8_s_or_more"], "short_gaps_stay_ducked": ms["short_gaps"], "gain_steps": ms["gain_steps"], "gain_curve_build": rec["gain_curve"], "guard": rec["guard"],
           "k_weighting_model_vs_ebur128": rec["k_weighting_model_vs_ebur128_narration_st_db"],
           "exit_ramp_cause": ("Mix 1's ducker released to 0 dB and re-ducked in each very short, digitally silent gap between words (183.53 to 183.81 s and 261.23 to 261.51 s are 0.28 s long): its 300 ms bridge and 150 ms hold "
                               "do not cover them, so the bed rose for about 0.4 to 0.5 s and fell again. The '1.55 s exit ramps' that measure_mix.py reported were its own artefact: its +-1.5 s ramp finder picked up the next entry's ramp. "
                               "Mix 2 has no ducker: a gap shorter than 0.8 s never lifts the bed. Measured: the gain rises at most " + str(ms["short_gaps"]["max_gain_rise_db_inside_the_gap_plus_0_1s"]) +
                               " dB inside any of the " + str(ms["short_gaps"]["count"]) + " short gaps (" + str(ms["short_gaps"]["count_over_1_5_db"]) + " above 1.5 dB), and " + str(ms["short_gaps"]["gain_rise_db_around_mix1_exit_ramp_spots_within_1_5s"]["183.55"]) + " and " +
                               str(ms["short_gaps"]["gain_rise_db_around_mix1_exit_ramp_spots_within_1_5s"]["261.3"]) + " dB over the 1.5 s after the two spots, which is the follower tracking the narration's level (4 dB/s at most), not an exit ramp."),
           "the_43_hz_line": {"finding": "The 10 to 19 dB 'line over its neighbours' reported at 43.2 Hz in mix 1's first look was an artefact of the measure: with the low bin at 59 the lower neighbour slice (k-60:k-8) was empty, so the line was compared with "
                                         "bins 49 to 87 Hz only, where the spectrum is lower. Measured both-sided (bins 2.5 to 12 Hz away), at 262,144 points (0.18 Hz a bin), no stem stands 10 dB over its neighbours at 43.07 Hz (the largest is deep-phrase at 6.1 dB), so no notch was put there.",
                              "at_86_13_hz": "two drone stems stand over 10 dB at 86.06 Hz (warm-drone 17.1 dB, deep-drone 12.0 dB), and were notched (Q and the before and after figures are in `notches`); no other stem reaches 10 dB (next: warm-phrase and round-solo 9.5 dB).",
                              "per_stem_over_neighbours_db_before": lines, "notches": notches,
                              "highpass": "25 Hz, 2-pole, on the whole music bed; the music's power below 25 Hz is " + str(ms["low_end"]["music_power_below_25hz_db_re_total_mix2"]) + " dB re total against " + str(ms["low_end"]["music_power_below_25hz_db_re_total_mix1"]) + " dB in mix 1.",
                              "figure": "mix2-lines.png (scratch): before/after of the 86.1 Hz line and the low end", "low_end": ms["low_end"]},
           "tide_phrase_m09": {"choice": "A: crossfaded continuation of the same stem", **{k: v for k, v in ms["tide_phrase"].items() if k not in ("stem_rms_dbfs_per_second_from_20s",)},
                               "stem_rms_dbfs_per_second_from_20s": ms["tide_phrase"]["stem_rms_dbfs_per_second_from_20s"], "derived_stem_sha256": derived},
           "tail": ms["tail"], "silence": ms["silence"], "clipping": ms["clipping"], "masking_2_5khz": ms["masking_2_5khz"], "moments": ms["moments"],
           "loudness": ld, "final_linear_gain_db_after_the_bed_was_built": rec["final_linear_gain_db"],
           "rights": "music-rights-draft-v2.json NOT written: no placement changed (same cue windows, stems and effects as mix 1; music-rights-draft-v1.json stands). Processing changed and is recorded here: 25 Hz high-pass on the bed, "
                     "a notch at 86.06 Hz in warm-drone and deep-drone, tide-phrase continued by a crossfade of the same stem (derived stem hash above). Nothing was entered in the rights ledger.",
           "needs_a_listener": ["whether the bed is now audible and pleasant on a phone and on speakers, under narration and in the gaps", "whether the gap lifts (about 7 to 10 dB inside 0.4 to 0.5 s ramps) sound natural or pump",
                                 "the join in the tide-phrase layer (28.5 s into the stem, re-entered at 13.75 s, crossfade 1.5 s) in cue M09 at 363 to 390 s", "whether the bed masks consonants in 2 to 5 kHz (worst moment 340.9 s, bed 4.1 dB over a weak narration band)",
                                 "the notches at 86.06 Hz and the 25 Hz high-pass: whether the drone loses weight", "R-C4 pronunciation", "the 1.0 s tail fade: whether the end feels abrupt or natural"],
           "scratch_audio_sha256": scratch, "listening_copies_sha256": listen, "wall_s": rec["wall_s"]}
    Path(HERE / "arrange-mix-proof-v2.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    print("written arrange-mix-proof-v2.json", len(json.dumps(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
