# Word times: take f01s010 (The Selfish Giant, source units 004-005)

Created 2026-12-18T12:27:53Z. Inputs: take sha256 `9eeb4785ee7e95aa25c5048d5ff1a06de0881a6dd48179bdbea49fdc85458220` (80.588 s, 44.1 kHz), script sha256 `c002470d49cc334bc61499d5084c85547c3b9dea35a27e58ba0fa06f7c8bc2aa`. Full data: `word-times.json` (schema `eav.word-times/1`).

**Limits.** Recogniser timestamps and energy runs, not forced alignment and not a listening test. They locate pauses; they do not certify a splice. The workstream's owner validates the cut points.

Tools: sherpa-onnx 2.0.4 (whisper small.en int8, parakeet tdt 0.6b v2 int8; file hashes in the JSON), ffmpeg 6.1.1-3ubuntu5, one thread. Timeline = decoded take (sample 0 = 0 s; the mp3 container start_time of 0.025057 s is not added; sample = seconds x 44100).

Time resolution: parakeet gives token starts on an 0.08 s grid and no true ends (`end_s` null). Whisper via sherpa 2.0.4 gave NO timestamps (empty list); it is used for text agreement only. Energy = 20 ms RMS steps, speech above -38 dB. Chunks (cut at silences): 0.0-24.182, 24.182-46.351, 46.351-70.585, 70.585-80.56 s.

Script match (bracketed tags stripped, 162 words): parakeet 162/162 matched, 0 not recognised, 0 extra; whisper 162/162 matched, 0 not recognised, 0 extra.

## Measurements (seconds of the decoded take; samples at 44100)

| | last speech ends (energy / silencedetect start) | next speech starts (energy / silencedetect end) | safe interval (60 ms margins) s | safe interval samples | width |
|---|---|---|---|---|---|
| (a) "...into the tree." -> "And" | 41.52 / 41.5361 | 42.8 / 42.7987 | 41.5961 to 42.7387 | 1834389 to 1884776 | 1142.6 ms |
| (b) "...and kissed him." -> "And the other children" | 57.46 / 57.4771 | 58.86 / 58.8653 | 57.5371 to 58.8 | 2537387 to 2593080 | 1262.9 ms |
| (d) "...Giant coming." -> "And the Giant stole up" | 30.86 / 30.8673 | 32.48 / 32.4682 | 30.9273 to 32.4082 | 1363894 to 1429201 | 1480.9 ms |

Rule: lower = max(energy end, silencedetect start) + 0.060; upper = min(energy next start, silencedetect end) - 0.060; samples = ceil / floor of seconds x 44100. At -50 dB the edges are: (a) tail ends 41.56, next onset 42.78; (b) 57.5, 58.86; (d) 30.88, 32.46. Onsets are hard (about -85 dB to -36 dB within 40 ms).

Last words: (a) "tree" (parakeet start 41.222); next "And" parakeet start 42.742. (b) "him" (parakeet start 57.791); next "And" parakeet 58.751. (d) previous sentence ends "coming"; "And" parakeet 32.342.

Sender values, comparison only: start 31.665 s (sample 1396426) lies in the silence 30.86-32.48 s (before "And the Giant stole up"); boundary 40.490 s (1785609) lies in a short 0.18 s silence 40.40-40.58 s between "up" and "into", inside the sentence, before "the tree"; end 56.455 s (2489665) lies in the 0.30 s silence 56.30-56.60 s between "neck," and "and kissed him", not after "him" (that pause is 57.46-58.86 s).

## Disagreements and notes (no winner picked)

- b: end of "him.": parakeet gives start 57.791 s (tdt span end 58.43) for "him.", but energy shows the last speech ends 57.46 and silence runs 57.46-58.86 s. Parakeet start is 0.53 s after the word onset in the energy table (57.26 s) and 0.33 s after the last speech ended. Difference > 150 ms; no winner picked. Whisper gives no times.
- a: "And" after "tree.": parakeet start 42.742 s, energy onset 42.80 s (diff -0.058 s). Within 150 ms.
- b: "And" after "him.": parakeet 58.751 s, energy onset 58.86 s (diff -0.109 s). Within 150 ms.
- d: "And" (stole up): parakeet 32.342 s, energy onset 32.48 s (diff -0.138 s). Within 150 ms, close to it.
- a: "tree.": parakeet start 41.222 s; energy has speech 41.14-41.52 s. Parakeet gives no end; the energy end (41.52 s) is the only end measured.

## Region 39.0-43.5 s

| script word | parakeet word | parakeet start | parakeet TDT span end (not a true end) | whisper word (no time) |
|---|---|---|---|---|
| and | and | 39.222 | 39.462 | and |
| put | put | 39.462 | 39.702 | put |
| him | him | 39.942 | 40.262 | him |
| up | up | 40.262 | 40.582 | up |
| into | into | 40.582 | 40.902 | into |
| the | the | 40.982 | 41.222 | the |
| tree | tree | 41.222 | 41.942 | tree. |
| and | and | 42.742 | 42.902 | And |
| the | the | 42.902 | 43.142 | the |
| tree | tree | 43.142 | 43.702 | tree |

silencedetect (-38 dB, 0.18 s): 38.6301-39.3974; 41.5361-42.7987

Energy runs (20 ms, -38 dB): silence 38.54-39.38, speech 39.38-39.74, silence 39.74-39.76, speech 39.76-39.82, silence 39.82-39.84, speech 39.84-40.06, silence 40.06-40.18, speech 40.18-40.4, silence 40.4-40.58, speech 40.58-40.82, silence 40.82-40.84, silence 40.9-40.92, speech 40.92-41.08, silence 41.08-41.14, speech 41.14-41.52, silence 41.52-42.8, speech 42.8-43.04, silence 43.04-43.12, speech 43.12-43.72

## Region 55.0-59.5 s

| script word | parakeet word | parakeet start | parakeet TDT span end (not a true end) | whisper word (no time) |
|---|---|---|---|---|
| giant's | giant's | 55.151 | 55.951 | giant's |
| neck | neck | 55.951 | 56.351 | neck |
| and | and | 56.511 | 56.751 | and |
| kissed | kissed | 56.751 | 57.471 | kissed |
| him | him. | 57.791 | 58.431 | him. |
| and | And | 58.751 | 58.991 | And |
| the | the | 58.991 | 59.151 | the |
| other | other | 59.151 | 59.471 | other |
| children | children, | 59.471 | 60.671 | children, |

silencedetect (-38 dB, 0.18 s): 56.3392-56.6063; 57.4771-58.8653

Energy runs (20 ms, -38 dB): speech 53.88-55.14, silence 55.14-55.2, speech 55.2-55.76, silence 55.76-55.78, speech 55.78-56.1, silence 56.1-56.28, silence 56.3-56.6, speech 56.6-56.78, silence 56.78-56.82, speech 56.82-56.88, silence 56.88-56.9, speech 56.9-57.16, silence 57.16-57.2, silence 57.24-57.26, speech 57.26-57.46, silence 57.46-58.86, speech 58.86-59.42, silence 59.42-59.46, speech 59.46-59.76

Whole-take silencedetect table and both recognisers' full word lists are in `word-times.json`.

**Limits.** Recogniser timestamps and energy runs, not forced alignment and not a listening test. They locate pauses; they do not certify a splice. The workstream's owner validates the cut points.
