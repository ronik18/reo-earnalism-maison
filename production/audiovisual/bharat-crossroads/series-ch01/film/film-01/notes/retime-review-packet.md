# Bharat Ch1 plan re-time: review packet (10 Dec 2026)

Plans re-timed to the regenerated narration (voice/fNNN.wav, 9 Dec 2026) by `skills/earnalism-audiovisual/software/scripts/retime_rows.py`; laid by `plan-shots` **without `--approve`**. Approval needs an independent reviewer (a model other than the author, shown only this packet and the plan/av.md files, not the author's reasoning).

Method: every old shot start is mapped to the nearest legal new start (clause boundary of timing.json, or a pause measured with ffmpeg silencedetect -30 dB / 0.05 s) by characters, in order, one per shot; a pause within 8 letters keeps the old words. Cuts fall in measured pauses only (`cut_at` where the middle would leave a shot over 6 s or the peak shot under 4 s). Words never change. Sketch and hosted shots keep their fields; only `beats` and `cut_at` change. Hosted clips are 6-8 s long, longer than every new span.

## Scene table

| scene | old plan s | new plan s | voice s | breath_min old>new | cut_at | peak.at old>new | sketch/hosted span old>new |
|---|---|---|---|---|---|---|---|
| f01s001 | 75.215 | 75.411 | 75.411 | 0.11>0.07 | 10,11 | 61.945>62.05 | 4s 4.05>4.80, 10h 5.98>6.00 |
| f01s002 | 46.248 | 46.171 | 46.171 | 0.11>0.12 | 5,6 | 34.765>34.34 | 5s 5.86>6.00, 6h 3.38>3.49 |
| f01s003 | 51.465 | 52.038 | 52.038 | 0.13>0.07 | 2 | 38.3>39.16 | 3h 4.07>3.85 |
| f01s004 | 36.266 | 36.489 | 36.489 | 0.15>- | - | 29.9>30.11 |  |
| f01s005 | 59.741 | 60.875 | 60.875 | 0.15>0.05 | - | 43.3>43.85 | 2h 5.17>5.22, 7s 5.95>5.36, 8h 2.91>2.82 |
| f01s006 | 53.774 | 53.728 | 53.728 | 0.14>0.11 | 5,6 | 38.345>38.31 |  |
| f01s007 | 56.053 | 55.840 | 55.840 | 0.12>0.12 | 12,13 | 39.7>39.28 | 4s 5.78>4.67, 7h 4.61>5.55 |
| f01s008 | 41.617 | 41.900 | 41.900 | 0.133>0.08 | - | 34.85>35.16 | 1s 4.79>4.80 |
| f01s009 | 37.637 | 37.828 | 37.828 | 0.15>- | - | 28.53>28.92 | 5h 4.62>4.55 |
| f01s010 | 44.730 | 44.470 | 44.470 | 0.15>- | 3,4 | 36.8>37.25 | 3h 5.89>6.00, 8s 4.51>4.43 |
| f01s011 | 43.151 | 43.109 | 43.109 | 0.105>0.1 | 8,9 | 32.6>32.14 | 4s 3.58>3.81, 9h 4.03>4.89 |
| f01s012 | 56.200 | 56.671 | 56.671 | 0.09>0.06 | 9,10,11,12 | 46.31>46.55 |  |
| f01s013 | 58.362 | 58.631 | 58.631 | 0.137>- | 3,4,11,12 | 42.68>42.34 | 3s 5.69>6.00, 5h 4.27>4.14 |
| f01s014 | 70.592 | 70.654 | 70.654 | 0.08>- | - | 56.1>55.96 | 3s 4.62>2.86, 13h 5.18>4.17 |
| f01s015 | 76.131 | 76.092 | 76.092 | 0.07>0.05 | 17,18 | 54.5>54.31 | 6h 2.43>3.54, 12s 6.00>5.93 |
| f01s016 | 33.785 | 33.945 | 33.945 | 0.15>- | - | 28.65>28.83 | 10h 5.37>5.33 |
| f01s017 | 43.839 | 44.039 | 44.039 | 0.15>0.1 | - | 32.5>32.29 | 6h 4.39>3.21 |
| f01s018 | 49.323 | 49.523 | 49.523 | 0.13>0.05 | 6,7 | 38.1>38.4 | 11s 5.79>5.60 |
| f01s019 | 67.623 | 67.351 | 67.351 | 0.15>0.14 | - | 52.0>52.03 | 14h 4.42>4.41 |
| f01s020 | 34.184 | 33.630 | 33.630 | 0.15>0.08 | - | 24.9>24.82 | 2s 5.80>5.62, 6h 5.81>5.83 |
| f01s021 | 46.405 | 46.395 | 46.395 | 0.15>- | - | 37.4>37.36 | 9h 4.19>4.11, 11h 4.87>4.87 |
| f01s022 | 48.813 | 49.160 | 49.160 | 0.15>- | - | 39.0>38.9 | 11h 4.00>5.35 |
| f01s023 | 47.634 | 48.858 | 48.858 | 0.15>0.14 | - | 37.6>38.35 | 2s 4.58>4.73 |
| f01s024 | 27.420 | 27.975 | 27.975 | 0.15>- | - | 20.5>21.0 | 1s 5.76>5.82, 7h 4.09>4.19 |
| f01s025 | 35.426 | 36.782 | 36.782 | 0.12>0.11 | 2,3 | 29.2>30.39 | 9h 5.30>5.48 |
| f01s026 | 36.310 | 35.732 | 35.732 | 0.15>- | - | 28.6>26.26 | 2h 2.99>3.01 |

## Shot starts that moved to different words (letters; + later, - earlier)

f01s003 shot 11 (glide) +11; f01s008 shot 2 (glide) +9; f01s008 shot 3 (glide) +8; f01s008 shot 6 (glide) +5; f01s008 shot 8 (glide) -3; f01s008 shot 9 (glide) -8; f01s009 shot 5 (hosted) -3; f01s010 shot 2 (glide) -6; f01s010 shot 11 (glide) -2; f01s011 shot 2 (glide) -4; f01s011 shot 6 (glide) -9; f01s011 shot 9 (hosted) +5; f01s011 shot 10 (glide) +21; f01s011 shot 11 (glide) +13; f01s012 shot 9 (glide) -3; f01s013 shot 3 (sketch) -6; f01s013 shot 5 (hosted) -12; f01s013 shot 11 (glide) +41; f01s013 shot 13 (glide) -3; f01s014 shot 2 (glide) -17; f01s014 shot 10 (glide) -2; f01s014 shot 11 (glide) -2; f01s014 shot 13 (hosted) +16; f01s014 shot 17 (glide) +7; f01s015 shot 14 (glide) -3; f01s015 shot 17 (glide) +5; f01s015 shot 19 (glide) +18; f01s015 shot 21 (glide) -3; f01s016 shot 2 (glide) +7; f01s016 shot 9 (glide) -3; f01s017 shot 4 (glide) -19; f01s018 shot 2 (glide) -9; f01s018 shot 6 (glide) -8; f01s019 shot 3 (glide) -2; f01s019 shot 5 (glide) -3; f01s019 shot 9 (glide) -3; f01s019 shot 16 (glide) -1; f01s021 shot 2 (glide) +9; f01s022 shot 4 (glide) -11; f01s022 shot 7 (glide) +12; f01s022 shot 12 (glide) +7.

## Not fixed by re-timing

- **f01s007 shot 3** (beat 2, "Junagadh's accession to Pakistan was rejected by India on grounds of ...", words 6.43-12.63 s): 6.2 s of speech; a shot cannot hold under 6.0 s. Pauses inside (silencedetect -30 dB): 9.232-9.312 s (0.08), 11.560-11.652 s (0.09). Needs a new shot (a split at 9.23-9.31 s) or a Wan beat (R12 limit 1).
- **f01s014 shot 12** (beat 13, "But it showed that even adversarial states could create a working mech...", words 35.40-41.67 s): 6.27 s of speech. Pause inside: 36.537-36.617 s (0.08). Needs a new shot or a Wan beat.

Both plans are written and validated except R1 on that one shot; every other rule passes. `plan-shots` also prints advice-only L-lines (L3/L12/L15 etc.) that were already in the plans' prompts and are the reviewer's to judge.

## Reviewer's checklist
- Each cut sits in a pause, no word is cut; R1 (<= 6 s), R2, R3 (peak 70-85 %, >= 4 s, planted) hold in each plan.json.
- A moved shot start puts a few words in the neighbouring shot: does the picture still fit its words (R7)?
- Sketch spans changed: the sketch clips must be drawn to the new spans (f01s001, 002, 005, 007, 010, 013, 014, 015, 017-018, 020, 023, 024 per the table).
