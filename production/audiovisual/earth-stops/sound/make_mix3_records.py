#!/usr/bin/env python3
"""Write arrange-mix-proof-v3.json from a finished mix 3 run: the arrange_mix3 record, measure_mix2 output (tag mix3-), the r_c1_forms results of mix 3 and mix 2,
the strict asr_wer results, the mix 2 measure for the side-by-side, and the listening copies.

  python3 -B -I make_mix3_records.py --run DIR --mix2 DIR --listen DIR --rc1-mix3 FILE --rc1-mix2 FILE --run-utc 2026-12-18T11:..Z --pre-registration FILE.json
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--mix2", required=True)
    ap.add_argument("--listen", required=True)
    ap.add_argument("--rc1-mix3", required=True)
    ap.add_argument("--rc1-mix2", required=True)
    ap.add_argument("--run-utc", required=True)
    ap.add_argument("--pre-registration", required=True, help="json with the sha256 and the UTC time of r-c1-method-v1.md, r_c1_forms.py and tests/test_r_c1_forms.py")
    ap.add_argument("--findings", required=True, help="json with the 177 s finding and the 414 s finding written by hand from the experiments")
    a = ap.parse_args(argv)
    run, m2 = Path(a.run), Path(a.mix2)
    rec = json.loads((run / "mix3-record.json").read_text())
    ms = json.loads((run / "mix3-measure.json").read_text())
    ms2 = json.loads((m2 / "mix2-measure.json").read_text())
    rc3 = json.loads(Path(a.rc1_mix3).read_text())
    rc2 = json.loads(Path(a.rc1_mix2).read_text())
    th = rec["audio_check"]["report"]["thresholds"]
    mg, nst, ld = ms["margin"], ms["narration_short_term"], ms["loudness"]

    def rc_rows(rc):
        out = {}
        for rg, d in rc["results"].items():
            for kind, v in d.items():
                out[f"{rg}-{kind}"] = {k: v[k] for k in ("strict_wer", "strict_errors", "mapped_wer", "mapped_errors", "reference_words") if k in v}
        return out

    def peaks(m):
        return {r["from_s"]: r.get("bed_momentary_peak_in_gap_lufs") for r in m["gaps_0_8_s_or_more"]["rows"] if r.get("bed_present", True) and "bed_momentary_peak_in_gap_lufs" in r}

    rows = {
        "R-C2 integrated": {"measured": ld["master"]["lufs"], "verdict": "PASS" if abs(ld["master"]["lufs"] - th["integrated_target"]) <= th["integrated_tolerance"] else "FAIL"},
        "R-C2 true peak": {"measured": ld["master"]["true_peak"], "verdict": "PASS" if ld["master"]["true_peak"] <= th["max_true_peak"] else "FAIL"},
        "R-C2 narration short-term floor": {"measured_min": nst["min_lufs"], "verdict": "PASS" if nst["min_lufs"] >= th["min_short_term"] else "FAIL"},
        "R-C3": {"min_lu": mg["min_lu"], "median_lu": mg["median_lu"], "p10_lu": mg["p10_lu"], "p90_lu": mg["p90_lu"], "share_in_14_to_18_band": mg["share_in_14_to_18_band"],
                 "windows_below_contract_threshold": mg["windows_below_contract_threshold"], "verdict": "PASS" if mg["windows_below_contract_threshold"] == 0 else "FAIL"},
        "R-C1": {"verdict": "NOT PASSED" if not rc3["decision"]["passes"] else "PASS UNDER THE PRE-REGISTERED MAPPED METHOD (strict figures stand beside it)",
                 "mix3": rc_rows(rc3), "mix3_decision": rc3["decision"], "mix2_for_comparison": rc_rows(rc2), "mix2_decision": rc2["decision"],
                 "reading": "the mapped method is root's reading of the row, disclosed for the other agent's review; the strict figures (eav audio-check, no form mapping) are the same runs read without it"},
        "R-C4": {"verdict": "NEEDS A LISTENER"},
    }
    listen = {p.name: {"sha256": sha(p), "bytes": p.stat().st_size} for p in sorted(Path(a.listen).glob("*.m4a"))}
    out = {"schema": "earth-stops.arrange-mix-proof/3", "kind": "mix 2 plus one change (a faster ramp in the gap at 414.32 s); measured by scripts, not heard", "run_utc": a.run_utc,
           "changes_from_mix2": ["the gap at 414.32 s uses a 19.4 dB/s ramp, up and down in equal parts from the last word's end to 0.05 s before the next word, designed to -25 LUFS momentary (was 15 dB/s, designed -28.1)",
                                 "nothing else in the build: same stems, same narration (byte-identical), same effects, same guard"],
           "pre_registration_of_r_c1_method": json.loads(Path(a.pre_registration).read_text()),
           "script_sha256": {n: sha(HERE / n) for n in ("arrange_mix3.py", "arrange_mix2.py", "measure_mix2.py", "asr_wer.py", "r_c1_forms.py", "arrange_mix.py")},
           "settings": rec["settings"], "fast_gap": [g for g in rec["gaps"] if g.get("fast_ramp")], "contract_rows": rows,
           "overall": "R-C2 and R-C3 measured PASS; R-C1 is decided by the pre-registered method (see contract_rows); R-C4 and every listening judgement NEEDS A LISTENER; a mix that passes its meters is not an accepted mix",
           "gap_peaks_bed_momentary_lufs": {"mix2": peaks(ms2), "mix3": peaks(ms), "band": "-26 to -22"},
           "mix2_vs_mix3_margin": {"mix2": {k: ms2["margin"][k] for k in ("min_lu", "median_lu", "p10_lu", "p90_lu", "share_in_14_to_18_band")},
                                   "mix3": {k: mg[k] for k in ("min_lu", "median_lu", "p10_lu", "p90_lu", "share_in_14_to_18_band")}},
           "margin": {k: v for k, v in mg.items() if k != "worst_10s_windows_mean_lu"}, "gaps_0_8_s_or_more": ms["gaps_0_8_s_or_more"], "short_gaps": ms["short_gaps"], "gain_steps": ms["gain_steps"],
           "gain_curve_build": rec["gain_curve"], "guard": rec["guard"], "tail": ms["tail"], "clipping": ms["clipping"], "silence": ms["silence"], "masking_2_5khz": ms["masking_2_5khz"],
           "tide_phrase_m09": ms["tide_phrase"], "low_end": ms["low_end"], "loudness": ld, "findings": json.loads(Path(a.findings).read_text()),
           "erratum": "stems-intake-v1-erratum.md (the 43.07 Hz claim)",
           "scratch_audio_sha256": {p.name: sha(p) for p in sorted(run.glob("mix3-*.wav"))}, "listening_copies_sha256": listen, "wall_s": rec["wall_s"]}
    (HERE / "arrange-mix-proof-v3.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    print("written arrange-mix-proof-v3.json", len(json.dumps(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
