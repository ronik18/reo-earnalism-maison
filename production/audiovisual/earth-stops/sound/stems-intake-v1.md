# Stems intake v1: 21 generated stems, measured (job music-4285f52d)

Written by `stems_intake.py` and `make_intake_report.py` from `stems-intake-v1.json`. **Nobody has listened to any of these stems; I cannot hear.** Every figure is a measurement; every judgement of beauty, mood, vocal-like timbre, audible pulse and tonal clash is marked **NEEDS A LISTENER**. A verdict below is a verdict on the measurements, not on the music. Nothing here is called good.

Source: `music/music-4285f52d/<mood>-<role>-<seed>.wav`, ACE-Step v1 3.5B, 60 steps, lyrics "[instrumental]", generated 18 December 2026; 16-bit stereo 48 kHz as delivered. Hashes are compared with that folder's `.media.json`.

Speech measure, positive control: narration master v5, first 60 s, 10 s windows: syllable-rate share (2.5-8 Hz of the 1-20 Hz modulation) median 0.548, minimum 0.409; envelope depth (std/mean of the 300-3400 Hz band envelope) median 1.317, minimum 1.004. Synthetic checks in `tests/test_stems_intake.py`: steady band noise gives share 0.25 and depth 0.09, 4 Hz amplitude-modulated band noise share 0.99.

## Verdict summary

USABLE 3, USABLE WITH LIMIT 18, NOT USABLE 0. NOT USABLE rules: sha256 differs from .media.json; any clipped sample; an exact-zero or below -90 dBFS run over 0.25 s inside the music; 3 or more isolated clicks; a speech-like formant-band modulation (band share 0.3 or more with envelope depth 0.9 or more); 4 or more mains harmonics 10 dB over their neighbours; more than 10 per cent shorter than spec. USABLE WITH LIMIT rules: trailing silence over 1.5 s, leading silence over 0.5 s, true peak over 0 dBTP, onset pulse 0.6 or more (0.5 for a drone), tonic D below rank 2 of 12. Pulse scale: white noise 0.06, a 120 BPM burst train 0.94 (controls in the tests).

## Table 1: file, integrity, level

| Stem | Seed | sha256 = .media.json | Seconds (spec) | Peak dBFS | True peak dBTP | Integrated LUFS | LRA | DC L / R | Lead / trail silence s | Clipped | Longest zero / below -90 dB run s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| still-drone | 2026121700 | yes | 35.94 (36) | -1.11 | -1.1 | -15.6 | 13.2 | +0.0044 / +0.0049 | 0.00 / 0.00 | 0 | 0.0000 / 0.0000 |
| still-solo | 2026121701 | yes | 35.94 (36) | -0.71 | -0.7 | -12.6 | 1.3 | +0.0012 / +0.0011 | 0.00 / 0.03 | 0 | 0.0000 / 0.0000 |
| still-phrase | 2026121702 | yes | 35.94 (36) | -0.48 | -0.5 | -13.4 | 0.6 | +0.0009 / +0.0007 | 0.00 / 0.04 | 0 | 0.0001 / 0.0006 |
| dry-drone | 2026121710 | yes | 79.97 (80) | -0.62 | -0.6 | -14.8 | 7.4 | +0.0025 / +0.0022 | 0.00 / 0.04 | 0 | 0.0000 / 0.0000 |
| dry-solo | 2026121711 | yes | 79.97 (80) | -1.92 | -1.9 | -15.8 | 9.6 | -0.0001 / -0.0006 | 0.00 / 0.09 | 0 | 0.0001 / 0.0003 |
| dry-phrase | 2026121712 | yes | 79.97 (80) | -0.24 | -0.2 | -12.6 | 3.5 | +0.0010 / +0.0008 | 0.00 / 0.05 | 0 | 0.0000 / 0.0002 |
| round-drone | 2026121720 | yes | 57.96 (58) | -0.13 | -0.1 | -11.5 | 6.6 | +0.0014 / +0.0012 | 0.54 / 0.07 | 0 | 0.0000 / 0.0000 |
| round-solo | 2026121721 | yes | 57.96 (58) | -0.58 | -0.6 | -14.7 | 13.4 | +0.0019 / +0.0025 | 0.00 / 0.44 | 0 | 0.0001 / 0.0007 |
| round-phrase | 2026121722 | yes | 57.96 (58) | -0.26 | -0.3 | -11.9 | 13.3 | +0.0027 / +0.0022 | 0.12 / 0.55 | 0 | 0.0000 / 0.0000 |
| cold-drone | 2026121730 | yes | 119.91 (120) | -0.12 | -0.1 | -11.3 | 5.1 | +0.0027 / +0.0018 | 0.00 / 0.00 | 0 | 0.0000 / 0.0000 |
| cold-solo | 2026121731 | yes | 119.91 (120) | -0.16 | -0.2 | -12.7 | 5.8 | +0.0010 / +0.0007 | 0.24 / 0.58 | 0 | 0.0001 / 0.0006 |
| cold-phrase | 2026121732 | yes | 119.91 (120) | -0.76 | -0.8 | -12.0 | 2.6 | +0.0007 / +0.0006 | 0.00 / 0.00 | 0 | 0.0000 / 0.0000 |
| deep-drone | 2026121740 | yes | 49.97 (50) | -0.73 | -0.7 | -13.0 | 4.6 | +0.0032 / +0.0008 | 0.00 / 0.04 | 0 | 0.0001 / 0.0008 |
| deep-solo | 2026121741 | yes | 49.97 (50) | -0.21 | -0.2 | -11.5 | 8.7 | +0.0038 / +0.0017 | 0.24 / 0.00 | 0 | 0.0000 / 0.0000 |
| deep-phrase | 2026121742 | yes | 49.97 (50) | -1.26 | -1.3 | -13.6 | 3.6 | +0.0025 / +0.0020 | 0.00 / 1.00 | 0 | 0.0000 / 0.0000 |
| tide-drone | 2026121750 | yes | 54.98 (55) | -0.71 | -0.7 | -14.2 | 3.6 | +0.0005 / +0.0004 | 0.05 / 0.46 | 0 | 0.0000 / 0.0001 |
| tide-solo | 2026121751 | yes | 54.98 (55) | -0.21 | -0.2 | -10.2 | 3.0 | +0.0012 / +0.0013 | 0.00 / 0.48 | 0 | 0.0000 / 0.0000 |
| tide-phrase | 2026121752 | yes | 54.98 (55) | -0.13 | -0.1 | -9.1 | 4.3 | +0.0007 / +0.0008 | 0.00 / 8.63 | 0 | 0.0000 / 0.0001 |
| warm-drone | 2026121760 | yes | 53.96 (54) | -0.37 | -0.4 | -13.4 | 12.1 | +0.0016 / +0.0016 | 0.00 / 0.08 | 0 | 0.0000 / 0.0000 |
| warm-solo | 2026121761 | yes | 53.96 (54) | -0.11 | 0.6 | -11.6 | 1.4 | +0.0044 / +0.0046 | 0.00 / 0.08 | 0 | 0.0000 / 0.0000 |
| warm-phrase | 2026121762 | yes | 53.96 (54) | -2.27 | -1.9 | -15.2 | 5.1 | +0.0016 / +0.0022 | 0.00 / 0.36 | 0 | 0.0000 / 0.0000 |

All 21 are 48 kHz, 2 channels, 16-bit (delivered), 0.015 to 0.092 s shorter than the spec duration (the model's own rounding). Silence is measured as the span below -60 dBFS at the ends of the file.

## Table 2: spectral checks for things that are not instrumental music

| Stem | Speech: 300-3400 Hz share of energy | Syllable share (2.5-8 Hz) | Envelope depth | Clicks | Mains lines 50 / 60 Hz (harmonics over 10 dB) | 43.07 Hz line: over neighbours dB / below total dB | Quietest 10 % frames dBFS | Above 16 kHz dBFS | L-R correlation |
|---|---|---|---|---|---|---|---|---|---|
| still-drone | 0.001 | 0.622 | 0.747 | 0 | 0 / 0 | 1.6 / -11.2 | -53.6 | -85.5 | 0.087 |
| still-solo | 0.227 | 0.471 | 0.524 | 0 | 1 / 0 | 2.0 / -15.7 | -20.4 | -103.1 | 0.247 |
| still-phrase | 0.405 | 0.352 | 0.346 | 0 | 0 / 0 | -0.9 / -20.6 | -20.9 | -84.4 | 0.144 |
| dry-drone | 0.051 | 0.695 | 0.596 | 0 | 0 / 0 | -2.1 / -18.2 | -29.9 | -79.1 | 0.249 |
| dry-solo | 0.174 | 0.561 | 0.424 | 0 | 0 / 0 | 1.0 / -18.8 | -30.4 | -106.4 | 0.211 |
| dry-phrase | 0.59 | 0.61 | 0.495 | 0 | 1 / 0 | 1.9 / -21.9 | -25.6 | -89.7 | 0.214 |
| round-drone | 0.234 | 0.509 | 0.343 | 0 | 0 / 0 | 4.9 / -13.9 | -23.5 | -98.2 | 0.222 |
| round-solo | 0.202 | 0.57 | 0.439 | 0 | 0 / 0 | 5.3 / -9.0 | -34.4 | -97.4 | 0.206 |
| round-phrase | 0.07 | 0.61 | 0.284 | 0 | 0 / 0 | 7.7 / -6.2 | -30.9 | -90.7 | 0.251 |
| cold-drone | 0.118 | 0.537 | 0.378 | 0 | 0 / 0 | 0.9 / -14.5 | -19.0 | -95.3 | 0.242 |
| cold-solo | 0.637 | 0.536 | 0.3 | 0 | 0 / 0 | 1.3 / -16.6 | -24.6 | -98.7 | 0.044 |
| cold-phrase | 0.483 | 0.556 | 0.317 | 0 | 0 / 0 | 0.2 / -18.8 | -21.0 | -103.6 | 0.174 |
| deep-drone | 0.081 | 0.421 | 0.634 | 0 | 0 / 0 | -0.0 / -13.6 | -23.1 | -87.0 | 0.13 |
| deep-solo | 0.28 | 0.589 | 0.258 | 0 | 0 / 0 | 7.6 / -8.7 | -26.9 | -79.9 | 0.193 |
| deep-phrase | 0.032 | 0.493 | 0.57 | 0 | 1 / 0 | 4.7 / -9.9 | -22.7 | -104.5 | 0.075 |
| tide-drone | 0.761 | 0.611 | 0.43 | 0 | 0 / 0 | 2.5 / -31.1 | -26.4 | -104.1 | 0.295 |
| tide-solo | 0.182 | 0.474 | 0.316 | 0 | 0 / 0 | -2.2 / -18.9 | -17.6 | -91.7 | 0.141 |
| tide-phrase | 0.194 | 0.455 | 0.243 | 0 | 0 / 0 | 0.2 / -15.6 | -88.7 | -87.2 | 0.104 |
| warm-drone | 0.116 | 0.56 | 0.346 | 0 | 1 / 0 | 1.3 / -12.3 | -32.5 | -103.5 | 0.089 |
| warm-solo | 0.131 | 0.622 | 0.534 | 0 | 0 / 0 | 5.9 / -9.1 | -29.8 | -67.9 | 0.218 |
| warm-phrase | 0.35 | 0.596 | 0.352 | 0 | 0 / 0 | -2.1 / -18.9 | -27.4 | -76.5 | 0.223 |

Reading. No stem shows the deep, syllable-rate modulation of the formant band that the narration shows (envelope depth 1.0 and over; stems 0.243 to 0.747), measured on the music only (a silent tail is cut first). The measure is blind to a sustained vowel-like pad: **whether any pad, solo or phrase has a sung or vocal-like timbre is NEEDS A LISTENER**; the prompts asked for no vocals and no choir, and the measure found nothing syllabic, which is all it can say. No isolated click (second difference over 12 times its own 100 ms neighbourhood) in any stem. No 50 or 60 Hz mains line with harmonics (at most one harmonic over 10 dB, a note and not a hum). A line at 43.07 Hz (= 44,100 / 1,024, a frame rate of a 44.1 kHz model: read as a probable vocoder line, not a note) is present in many stems; the strongest, as sub-bass energy, are round-phrase (7.7 dB over its neighbours), deep-solo (7.6 dB over its neighbours), warm-solo (5.9 dB over its neighbours), round-solo (5.3 dB over its neighbours). It is far under what K-weighted loudness counts, but it takes true-peak headroom and speaker excursion; the mix chain has no high-pass and I did not add one. Whether it is audible as a rumble NEEDS A LISTENER. The noise floor is not a hiss: the quietest 10 per cent of 100 ms frames sit at -17.6 to -88.7 dBFS (these are continuous pads; tide-phrase's low figure is its silent tail) and content above 16 kHz is at -106.4 to -67.9 dBFS. DC offset is at most 0.0049 (about -46 dBFS, 31 dB or more under the stems' RMS) and is not removed.

## Table 3: tonal centre and pulse (whole-stem averages)

| Stem | Strongest pitch class (share) | Second | Tonic D: rank of 12 (share) | Lowest strong peak (below 200 Hz) | Best key (r) | Tuning vs A440 cents | Pulse (BPM) |
|---|---|---|---|---|---|---|---|
| still-drone | E (0.155) | G | 11 (0.048) | 42.85 Hz = F -32 c | E minor (0.607) | -12.8 | 0.131 (46.2) |
| still-solo | F (0.178) | D | 2 (0.13) | 65.96 Hz = C +15 c | F major (0.653) | -1.0 | 0.79 (120.0) |
| still-phrase | A (0.159) | D | 2 (0.122) | 147.08 Hz = D +3 c | A minor (0.669) | -0.5 | 0.468 (166.7) |
| dry-drone | D (0.214) | G | 1 (0.214) | 72.21 Hz = D -29 c | D major (0.757) | -4.4 | 0.244 (136.4) |
| dry-solo | E (0.267) | G | 7 (0.048) | 86.04 Hz = F -25 c | E minor (0.872) | +4.8 | 0.469 (50.0) |
| dry-phrase | F (0.127) | B | 5 (0.111) | 73.97 Hz = D +13 c | C major (0.714) | +1.7 | 0.269 (176.5) |
| round-drone | D (0.225) | C# | 1 (0.225) | 73.03 Hz = D -9 c | D major (0.581) | -0.3 | 0.421 (200.0) |
| round-solo | F (0.204) | C | 7 (0.079) | 43.0 Hz = F -26 c | C major (0.705) | +0.3 | 0.143 (100.0) |
| round-phrase | F (0.187) | D | 2 (0.144) | 43.13 Hz = F -21 c | D minor (0.602) | -8.4 | 0.758 (115.4) |
| cold-drone | A (0.179) | D | 2 (0.139) | 72.73 Hz = D -16 c | D minor (0.767) | +11.2 | 0.665 (107.1) |
| cold-solo | E (0.147) | A | 6 (0.083) | 43.06 Hz = F -24 c | A major (0.814) | +0.1 | 0.353 (125.0) |
| cold-phrase | F (0.161) | A | 5 (0.094) | 86.42 Hz = F -18 c | A minor (0.629) | +0.5 | 0.258 (71.4) |
| deep-drone | G (0.177) | F | 8 (0.052) | 64.31 Hz = C -29 c | C major (0.762) | -4.0 | 0.269 (187.5) |
| deep-solo | F# (0.163) | B | 8 (0.066) | 43.08 Hz = F -23 c | B minor (0.505) | -3.8 | 0.771 (42.3) |
| deep-phrase | F (0.188) | G | 5 (0.09) | 43.23 Hz = F -17 c | F major (0.793) | -9.9 | 0.1 (46.2) |
| tide-drone | F# (0.169) | G | 7 (0.064) | 98.0 Hz = G +0 c | E minor (0.626) | -2.4 | 0.422 (107.1) |
| tide-solo | D (0.251) | A | 1 (0.251) | 72.6 Hz = D -19 c | D major (0.756) | +4.4 | 0.138 (166.7) |
| tide-phrase | D (0.208) | C | 1 (0.208) | 66.34 Hz = C +25 c | D major (0.695) | +3.5 | 0.128 (107.1) |
| warm-drone | B (0.149) | F | 6 (0.078) | 63.01 Hz = B +35 c | A minor (0.697) | +3.5 | 0.323 (107.1) |
| warm-solo | B (0.152) | G | 4 (0.107) | 43.06 Hz = F -24 c | B minor (0.796) | -5.2 | 0.711 (76.9) |
| warm-phrase | A (0.167) | D | 2 (0.141) | 73.38 Hz = D -1 c | D minor (0.807) | +0.0 | 0.643 (187.5) |

Reading. The plan wants tonic D in every mood. The chroma is an average of spectral peaks over the whole stem (65,536-point spectra, parabolic peak interpolation, tuning corrected), so it shows which pitch classes dominate, not where a bass note sits at a given second; it is blunt for modes (D dorian puts as much weight on A, F, C and G as on D). Tonic D is the strongest class in dry-drone, round-drone, tide-solo, tide-phrase; second in still-solo, still-phrase, round-phrase, cold-drone, warm-phrase; in the other 12 stems D is ranked 4 to 11 of 12. That is what the numbers say. **Whether a drone on another note (deep-drone: strongest G, lowest strong peak C; warm-drone: strongest B; still-drone: strongest E) sounds wrong against D-based material is NEEDS A LISTENER**; cues never overlap, so a clash can only arise between two roles of one mood (Table 4). Tuning is within 12.8 cents of A440 everywhere, so no stem is out of tune with the 12-tone grid. Pulse is 0.6 or more in still-solo (0.79), deep-solo (0.771), round-phrase (0.758), warm-solo (0.711), cold-drone (0.665), warm-phrase (0.643): a periodic onset flux, which in a slow pad can be a slow swell or a repeated note; whether anyone hears a beat NEEDS A LISTENER.

## Table 4: do the roles of one mood share pitch classes? (chroma correlation, 1.0 = same profile)

| Mood | drone-solo | drone-phrase | solo-phrase |
|---|---|---|---|
| still | 0.29 | 0.22 | 0.71 |
| dry | -0.07 | 0.42 | 0.48 |
| round | -0.08 | 0.15 | 0.45 |
| cold | 0.38 | 0.58 | 0.14 |
| deep | 0.55 | 0.65 | 0.24 |
| tide | 0.06 | -0.09 | 0.82 |
| warm | 0.52 | 0.45 | 0.20 |

The plan sums drone with one or two other roles in every cue. A low correlation means the layers emphasise different pitch classes (not necessarily a clash in a modal texture). NEEDS A LISTENER.

## Table 5: verdict per stem

| Stem | Verdict | Limit or reason (measured) | Needs a listener |
|---|---|---|---|
| still-drone | USABLE WITH LIMIT | tonic D is rank 11 of 12 (strongest E); whether it clashes NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| still-solo | USABLE WITH LIMIT | pulse 0.79 at 120.0 BPM (a role should have little); audibility as a beat NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| still-phrase | USABLE | none by the measures | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| dry-drone | USABLE | none by the measures | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| dry-solo | USABLE WITH LIMIT | tonic D is rank 7 of 12 (strongest E); whether it clashes NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| dry-phrase | USABLE WITH LIMIT | tonic D is rank 5 of 12 (strongest F); whether it clashes NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| round-drone | USABLE WITH LIMIT | leading silence 0.54 s | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| round-solo | USABLE WITH LIMIT | tonic D is rank 7 of 12 (strongest F); whether it clashes NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| round-phrase | USABLE WITH LIMIT | pulse 0.76 at 115.4 BPM (a role should have little); audibility as a beat NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| cold-drone | USABLE WITH LIMIT | pulse 0.67 at 107.1 BPM (a drone should have little); audibility as a beat NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| cold-solo | USABLE WITH LIMIT | tonic D is rank 6 of 12 (strongest E); whether it clashes NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| cold-phrase | USABLE WITH LIMIT | tonic D is rank 5 of 12 (strongest F); whether it clashes NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| deep-drone | USABLE WITH LIMIT | tonic D is rank 8 of 12 (strongest G); whether it clashes NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| deep-solo | USABLE WITH LIMIT | pulse 0.77 at 42.3 BPM (a role should have little); audibility as a beat NEEDS A LISTENER; tonic D is rank 8 of 12 (strongest F#); whether it clashes NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| deep-phrase | USABLE WITH LIMIT | tonic D is rank 5 of 12 (strongest F); whether it clashes NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| tide-drone | USABLE WITH LIMIT | tonic D is rank 7 of 12 (strongest F#); whether it clashes NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| tide-solo | USABLE | none by the measures | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| tide-phrase | USABLE WITH LIMIT | music ends at 46.4 s of 55.0 s (trailing silence 8.6 s): use only 0 to 46.4 s | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| warm-drone | USABLE WITH LIMIT | tonic D is rank 6 of 12 (strongest B); whether it clashes NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| warm-solo | USABLE WITH LIMIT | true peak +0.6 dBTP before scaling (inter-sample over; scaled down in the mix); pulse 0.71 at 76.9 BPM (a role should have little); audibility as a beat NEEDS A LISTENER; tonic D is rank 4 of 12 (strongest B); whether it clashes NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |
| warm-phrase | USABLE WITH LIMIT | pulse 0.64 at 187.5 BPM (a role should have little); audibility as a beat NEEDS A LISTENER | beauty, mood fit, vocal-like timbre, audible pulse, tonal fit with the other roles |

