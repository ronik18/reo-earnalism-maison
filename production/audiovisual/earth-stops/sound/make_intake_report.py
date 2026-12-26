#!/usr/bin/env python3
"""Write stems-intake-v1.md from stems-intake-v1.json (made by stems_intake.py). The verdict rules are in `verdict()`; nothing here is heard.

  python3 -B -I make_intake_report.py IN.json OUT.md
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
MOODS = ["still", "dry", "round", "cold", "deep", "tide", "warm"]
ROLES = ["drone", "solo", "phrase"]
NOT_REASONS = "sha256 differs from .media.json; any clipped sample; an exact-zero or below -90 dBFS run over 0.25 s inside the music; 3 or more isolated clicks; a speech-like formant-band modulation (band share 0.3 or more with envelope depth 0.9 or more); 4 or more mains harmonics 10 dB over their neighbours; more than 10 per cent shorter than spec"


def verdict(r):
    not_, lim = [], []
    if not r["sha256_equals_media_json"]:
        not_.append("sha256 differs from .media.json")
    if r["clipped_samples_ge_0.999"]:
        not_.append(f"{r['clipped_samples_ge_0.999']} clipped samples")
    if max(r["longest_exact_zero_run_inside_s"], r["longest_below_m90dbfs_inside_s"]) > 0.25:
        not_.append("digital silence inside")
    if r["hard_clicks"]["count"] >= 3:
        not_.append(f"{r['hard_clicks']['count']} clicks")
    sp = r["speech_likeness"]
    if sp["band_300_3400_energy_share"] >= 0.3 and sp["envelope_depth"] >= 0.9:
        not_.append("speech-like formant-band modulation")
    h = r["hum_peak_to_neighbour_db"]
    if max(h["harmonics_over_10db_of_first_8_at_50"], h["harmonics_over_10db_of_first_8_at_60"]) >= 4:
        not_.append("mains hum harmonics")
    if r["seconds"] < 0.9 * r["spec_seconds"]:
        not_.append("more than 10 per cent short of spec")
    if not_:
        return "NOT USABLE", not_
    usable = round(r["seconds"] - r["trailing_silence_s_below_m60dbfs"], 1)
    if r["trailing_silence_s_below_m60dbfs"] > 1.5:
        lim.append(f"music ends at {usable} s of {r['seconds']:.1f} s (trailing silence {r['trailing_silence_s_below_m60dbfs']:.1f} s): use only 0 to {usable} s")
    if r["leading_silence_s_below_m60dbfs"] > 0.5:
        lim.append(f"leading silence {r['leading_silence_s_below_m60dbfs']:.2f} s")
    if r["true_peak_dbtp"] > 0:
        lim.append(f"true peak {r['true_peak_dbtp']:+.1f} dBTP before scaling (inter-sample over; scaled down in the mix)")
    lim_p = 0.5 if r["role"] == "drone" else 0.6
    if r["pulse"]["peak"] >= lim_p:
        lim.append(f"pulse {r['pulse']['peak']:.2f} at {r['pulse']['bpm']} BPM (a {'drone' if r['role'] == 'drone' else 'role'} should have little); audibility as a beat NEEDS A LISTENER")
    if r["tonal"]["rank_of_D"] > 2:
        lim.append(f"tonic D is rank {r['tonal']['rank_of_D']} of 12 (strongest {r['tonal']['strongest_class']}); whether it clashes NEEDS A LISTENER")
    return ("USABLE WITH LIMIT", lim) if lim else ("USABLE", [])


def chroma(r):
    c = r["tonal"]["chroma"]
    return np.array([c[k] for k in ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]])


def main(a):
    d = json.loads(Path(a[0]).read_text())
    S = d["stems"]
    out = []
    w = out.append
    w("# Stems intake v1: 21 generated stems, measured (job music-4285f52d)\n")
    w("Written by `stems_intake.py` and `make_intake_report.py` from `stems-intake-v1.json`. **Nobody has listened to any of these stems; I cannot hear.** Every figure is a measurement; "
      "every judgement of beauty, mood, vocal-like timbre, audible pulse and tonal clash is marked **NEEDS A LISTENER**. A verdict below is a verdict on the measurements, not on the music. "
      "Nothing here is called good.\n")
    w("Source: `music/music-4285f52d/<mood>-<role>-<seed>.wav`, ACE-Step v1 3.5B, 60 steps, lyrics \"[instrumental]\", generated 18 December 2026; 16-bit stereo 48 kHz as delivered. "
      "Hashes are compared with that folder's `.media.json`.\n")
    ctl = d["narration_control_first_60s"]
    w(f"Speech measure, positive control: narration master v5, first 60 s, 10 s windows: syllable-rate share (2.5-8 Hz of the 1-20 Hz modulation) median {ctl['median_syllable_share']}, minimum {ctl['min_syllable_share']}; "
      f"envelope depth (std/mean of the 300-3400 Hz band envelope) median {ctl['median_depth']}, minimum {ctl['min_depth']}. Synthetic checks in `tests/test_stems_intake.py`: steady band noise gives share 0.25 and depth 0.09, 4 Hz amplitude-modulated band noise share 0.99.\n")
    cnt = {"USABLE": 0, "USABLE WITH LIMIT": 0, "NOT USABLE": 0}
    rows = []
    for m in MOODS:
        for ro in ROLES:
            r = S[f"{m}-{ro}"]
            v, why = verdict(r)
            cnt[v] += 1
            rows.append((m, ro, r, v, why))
    w("## Verdict summary\n")
    w(f"USABLE {cnt['USABLE']}, USABLE WITH LIMIT {cnt['USABLE WITH LIMIT']}, NOT USABLE {cnt['NOT USABLE']}. NOT USABLE rules: {NOT_REASONS}. "
      "USABLE WITH LIMIT rules: trailing silence over 1.5 s, leading silence over 0.5 s, true peak over 0 dBTP, onset pulse 0.6 or more (0.5 for a drone), tonic D below rank 2 of 12. "
      "Pulse scale: white noise 0.06, a 120 BPM burst train 0.94 (controls in the tests).\n")
    w("## Table 1: file, integrity, level\n")
    w("| Stem | Seed | sha256 = .media.json | Seconds (spec) | Peak dBFS | True peak dBTP | Integrated LUFS | LRA | DC L / R | Lead / trail silence s | Clipped | Longest zero / below -90 dB run s |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for m, ro, r, v, why in rows:
        w(f"| {m}-{ro} | {r['seed']} | {'yes' if r['sha256_equals_media_json'] else 'NO'} | {r['seconds']:.2f} ({r['spec_seconds']:.0f}) | {r['peak_dbfs']} | {r['true_peak_dbtp']} | {r['integrated_lufs']} | {r['lra']} | "
          f"{r['dc_offset'][0]:+.4f} / {r['dc_offset'][1]:+.4f} | {r['leading_silence_s_below_m60dbfs']:.2f} / {r['trailing_silence_s_below_m60dbfs']:.2f} | {r['clipped_samples_ge_0.999']} | {r['longest_exact_zero_run_inside_s']:.4f} / {r['longest_below_m90dbfs_inside_s']:.4f} |")
    w("\nAll 21 are 48 kHz, 2 channels, 16-bit (delivered), 0.015 to 0.092 s shorter than the spec duration (the model's own rounding). Silence is measured as the span below -60 dBFS at the ends of the file.\n")
    w("## Table 2: spectral checks for things that are not instrumental music\n")
    w("| Stem | Speech: 300-3400 Hz share of energy | Syllable share (2.5-8 Hz) | Envelope depth | Clicks | Mains lines 50 / 60 Hz (harmonics over 10 dB) | 43.07 Hz line: over neighbours dB / below total dB | Quietest 10 % frames dBFS | Above 16 kHz dBFS | L-R correlation |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for m, ro, r, v, why in rows:
        sp, h = r["speech_likeness"], r["hum_peak_to_neighbour_db"]
        w(f"| {m}-{ro} | {sp['band_300_3400_energy_share']} | {sp['syllable_rate_share_2_8hz']} | {sp['envelope_depth']} | {r['hard_clicks']['count']} | {h['harmonics_over_10db_of_first_8_at_50']} / {h['harmonics_over_10db_of_first_8_at_60']} | "
          f"{h['line_43_07hz_peak_to_neighbour_db']} / {h['line_43_07hz_level_below_total_db']} | {r['noise']['quietest_10pct_frames_rms_dbfs']} | {r['noise']['level_above_16khz_dbfs']} | {r['stereo']['lr_correlation']} |")
    depths = [r["speech_likeness"]["envelope_depth"] for _, _, r, _, _ in rows]
    hz43 = sorted(((r["hum_peak_to_neighbour_db"]["line_43_07hz_peak_to_neighbour_db"], f"{m}-{ro}") for m, ro, r, _, _ in rows), reverse=True)[:4]
    nf = [r["noise"]["quietest_10pct_frames_rms_dbfs"] for _, _, r, _, _ in rows]
    hf = [r["noise"]["level_above_16khz_dbfs"] for _, _, r, _, _ in rows]
    dc = max(abs(x) for _, _, r, _, _ in rows for x in r["dc_offset"])
    w(f"\nReading. No stem shows the deep, syllable-rate modulation of the formant band that the narration shows (envelope depth 1.0 and over; stems {min(depths)} to {max(depths)}), measured on the music only (a silent tail is cut first). "
      "The measure is blind to a sustained vowel-like pad: **whether any pad, solo or phrase has a sung or vocal-like timbre is NEEDS A LISTENER**; the prompts asked for no vocals and no choir, and the measure found nothing syllabic, which is all it can say. "
      "No isolated click (second difference over 12 times its own 100 ms neighbourhood) in any stem. No 50 or 60 Hz mains line with harmonics (at most one harmonic over 10 dB, a note and not a hum). "
      "A line at 43.07 Hz (= 44,100 / 1,024, a frame rate of a 44.1 kHz model: read as a probable vocoder line, not a note) is present in many stems; the strongest, as sub-bass energy, are "
      + ", ".join(f"{n} ({v} dB over its neighbours)" for v, n in hz43) +
      ". It is far under what K-weighted loudness counts, but it takes true-peak headroom and speaker excursion; the mix chain has no high-pass and I did not add one. Whether it is audible as a rumble NEEDS A LISTENER. "
      f"The noise floor is not a hiss: the quietest 10 per cent of 100 ms frames sit at {max(nf)} to {min(nf)} dBFS (these are continuous pads; tide-phrase's low figure is its silent tail) and content above 16 kHz is at {min(hf)} to {max(hf)} dBFS. "
      f"DC offset is at most {dc:.4f} (about -46 dBFS, 31 dB or more under the stems' RMS) and is not removed.\n")
    w("## Table 3: tonal centre and pulse (whole-stem averages)\n")
    w("| Stem | Strongest pitch class (share) | Second | Tonic D: rank of 12 (share) | Lowest strong peak (below 200 Hz) | Best key (r) | Tuning vs A440 cents | Pulse (BPM) |")
    w("|---|---|---|---|---|---|---|---|")
    for m, ro, r, v, why in rows:
        t = r["tonal"]
        lp = t["lowest_strong_peak"]
        w(f"| {m}-{ro} | {t['strongest_class']} ({t['share_strongest']}) | {t['second_class']} | {t['rank_of_D']} ({t['share_D']}) | {lp['hz']} Hz = {lp['pitch_class']} {lp['cents_off_12tet']:+.0f} c | {t['ks_best']} ({t['ks_r']}) | {t['tuning_cents_vs_A440']:+.1f} | {r['pulse']['peak']} ({r['pulse']['bpm']}) |")
    r1 = [f"{m}-{ro}" for m, ro, r, _, _ in rows if r["tonal"]["rank_of_D"] == 1]
    r2 = [f"{m}-{ro}" for m, ro, r, _, _ in rows if r["tonal"]["rank_of_D"] == 2]
    rest = [r["tonal"]["rank_of_D"] for m, ro, r, _, _ in rows if r["tonal"]["rank_of_D"] > 2]
    tmax = max(abs(r["tonal"]["tuning_cents_vs_A440"]) for _, _, r, _, _ in rows)
    pl = sorted(((r["pulse"]["peak"], f"{m}-{ro}") for m, ro, r, _, _ in rows if r["pulse"]["peak"] >= 0.6), reverse=True)
    w(f"\nReading. The plan wants tonic D in every mood. The chroma is an average of spectral peaks over the whole stem (65,536-point spectra, parabolic peak interpolation, tuning corrected), so it shows which pitch classes dominate, not where a bass note sits at a given second; "
      "it is blunt for modes (D dorian puts as much weight on A, F, C and G as on D). "
      f"Tonic D is the strongest class in {', '.join(r1)}; second in {', '.join(r2)}; in the other {len(rest)} stems D is ranked {min(rest)} to {max(rest)} of 12. "
      "That is what the numbers say. **Whether a drone on another note (deep-drone: strongest G, lowest strong peak C; warm-drone: strongest B; still-drone: strongest E) sounds wrong against D-based material is NEEDS A LISTENER**; cues never overlap, so a clash can only arise between two roles of one mood (Table 4). "
      f"Tuning is within {tmax:.1f} cents of A440 everywhere, so no stem is out of tune with the 12-tone grid. Pulse is 0.6 or more in {', '.join(f'{n} ({v})' for v, n in pl)}: a periodic onset flux, "
      "which in a slow pad can be a slow swell or a repeated note; whether anyone hears a beat NEEDS A LISTENER.\n")
    w("## Table 4: do the roles of one mood share pitch classes? (chroma correlation, 1.0 = same profile)\n")
    w("| Mood | drone-solo | drone-phrase | solo-phrase |")
    w("|---|---|---|---|")
    for m in MOODS:
        c = {ro: chroma(S[f'{m}-{ro}']) for ro in ROLES}
        cc = lambda x, y: float(np.corrcoef(c[x], c[y])[0, 1])  # noqa: E731
        w(f"| {m} | {cc('drone', 'solo'):.2f} | {cc('drone', 'phrase'):.2f} | {cc('solo', 'phrase'):.2f} |")
    w("\nThe plan sums drone with one or two other roles in every cue. A low correlation means the layers emphasise different pitch classes (not necessarily a clash in a modal texture). NEEDS A LISTENER.\n")
    w("## Table 5: verdict per stem\n")
    w("| Stem | Verdict | Limit or reason (measured) | Needs a listener |")
    w("|---|---|---|---|")
    for m, ro, r, v, why in rows:
        w(f"| {m}-{ro} | {v} | {'; '.join(why) if why else 'none by the measures'} | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |")
    w("")
    Path(a[1]).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(cnt)
    for m, ro, r, v, why in rows:
        print(f"{m}-{ro}", v, why)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
