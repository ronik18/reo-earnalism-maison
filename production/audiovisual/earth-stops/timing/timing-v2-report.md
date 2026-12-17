# Earth stops: the shot plan re-timed to the measured narration (timing-v2)

Written by `make_timing.py` from the 12 takes of 17 December 2026 and `direction-manifest-v4.md`; every figure below is computed, none typed. Word times are the generator's own alignment (not an independent hearing). The manifest states no rule for where a shot starts relative to its first word (its paper timing puts the first word at offset 0.0 at 150 wpm). Each shot starts 0.2 s before its first word.

## Master length

- Master 556.58 s = 9:16.6 (13358 frames at 24 fps); the contract asks 8:00 to 10:00: PASS. The plan at 150 wpm was 576.2 s (9:36.2).
- Made of: speech 537.79 s (155.6 wpm over first word to last word of each take), gaps between passages 12.28 s (11 joins: 10 planned pauses and 1 natural gap of 0.28 s), closing hold 2.0 s, end card 4.5 s, frame rounding +0.01 s.

## Plan rules at the measured timing

| Rule | Figure | Limit | Result |
|---|---|---|---|
| Master length | 556.6 s | 480 to 600 s | PASS |
| Counted plate share | 236.7 s of 556.6 s = 42.5% | at least 35.0% | PASS |
| Longest stretch without a real change | 4.96 s (shot 08) | at most 6.0 s | PASS |
| Longest run in one visual mode | 37.7 s (shots 01 to 05) | at most 40.0 s | PASS |
| Longest run with no rendered planet | 32.5 s (shots 20 to 22) | at most 40.0 s | PASS |
| Newly rendered moving seconds | 43.92 s = 1054 frames | at most 46.0 s (plan 45.0 s; override by root, 2026-12-17T11:44Z, reason in timing-overrides-v2.json) | PASS |
| 'not at a standstill' before the end card | 3.31 s | at least 3.0 s | PASS |
| Pauses in all (12 of them) | 14.08 s (plan 14.5 s) | at least 12.0 s | PASS |

- Clips: MV-1 360 frames (plan 355); MV-2 238 frames (plan 221); MV-3 456 frames (plan 482). A clip is as long as its own shots at their measured length; a reuse shot keeps its planned offset into its host shot.
- Real-change stretch: 322 spoken cue anchors placed on the word nearest the plan's own offset, 41 unspoken cues kept at their offset (0 of them past the shot's end and left out), 0 unplaced. Highlights, pulses and holds and MOVING shots are not counted, as in the checker.
- Longest run with no counted plate shot (no limit): 72.3 s (shots 47 to 52).

## Pauses, planned against measured

Planned / measured seconds, gap from last word to next first word: P1 after S05 (shot 04) 1.5 / 1.50; P2 after S16 (shot 14) 1.5 / 1.50; P3 after S23 (shot 19) 1.5 / 1.50; P4 after S24 (shot 20) 1.0 / 1.00; P5 after S37 (shot 32) 1.0 / 1.00; P6 after S41 (shot 35) 1.0 / 1.00; P7 after S50 (shot 42) 1.0 / 1.00; P8 after S57 (shot 48) 1.0 / 1.00; P9 after S60 (shot 50) 1.0 / 1.00; P10 after S64 (shot 52) 1.5 / 1.50; P11 after S70 (shot 59) 1.0 / 0.08; P12 after S75 (shot 64) 1.5 / 2.00.
- P12 override by root (2026-12-17T08:14Z): plan 1.5 s, applied 2.0 s. the plan's 1.5 s closing hold left 'not at a standstill' on screen 2.82 s before the end card at the measured voice; the plan's rule is at least 3.0 s (decision N-9); the hold is lengthened, the audio is untouched
- P11 falls inside a passage: the voice left 0.08 s against 1.0 s planned. Audio not cut; the shortfall is 0.92 s. The others are set to the plan by placing the takes.

## Pace per passage (words a minute, first word to last word)

p01 148.7; p02 135.9; p03 160.5; p04 150.9; p05 119.7; p06 170.6; p07 154.9; p08 149.0; p09 160.7; p10 128.4; p11 145.6; p12 159.8; overall 155.6.
More than 12 per cent from the overall pace: p02 135.9 (-12.7%); p05 119.7 (-23.1%); p10 128.4 (-17.5%).

## Shots (plan = 0.4 s a word plus pause at 150 wpm; measured = whole frames)

Shorter than 2.0 s: 27, 58. More than 30 per cent from plan: 16 (+46%), 26 (-32%), 32 (-31%), 49 (+62%). Flagged: 6 of 65.

| Shot | Start | Plan s | Measured s | Diff s | Diff % | Flag |
|---|---|---|---|---|---|---|
| 01 | 0:00.0 | 9.6 | 10.46 | +0.86 | +9 |  |
| 02 | 0:10.5 | 5.2 | 4.54 | -0.66 | -13 |  |
| 03 | 0:15.0 | 8.0 | 9.21 | +1.21 | +15 |  |
| 04 | 0:24.2 | 8.7 | 9.08 | +0.38 | +4 |  |
| 05 | 0:33.3 | 3.6 | 4.46 | +0.86 | +24 |  |
| 06 | 0:37.8 | 12.0 | 11.29 | -0.71 | -6 |  |
| 07 | 0:49.0 | 9.2 | 9.92 | +0.72 | +8 |  |
| 08 | 0:59.0 | 8.8 | 10.08 | +1.28 | +15 |  |
| 09 | 1:09.0 | 8.4 | 8.08 | -0.32 | -4 |  |
| 10 | 1:17.1 | 10.8 | 10.33 | -0.47 | -4 |  |
| 11 | 1:27.5 | 8.0 | 7.04 | -0.96 | -12 |  |
| 12 | 1:34.5 | 8.8 | 6.88 | -1.93 | -22 |  |
| 13 | 1:41.4 | 7.6 | 6.25 | -1.35 | -18 |  |
| 14 | 1:47.6 | 14.7 | 11.62 | -3.08 | -21 |  |
| 15 | 1:59.3 | 6.0 | 7.21 | +1.21 | +20 |  |
| 16 | 2:06.5 | 10.4 | 15.17 | +4.77 | +46 | >30% |
| 17 | 2:21.6 | 11.2 | 11.58 | +0.38 | +3 |  |
| 18 | 2:33.2 | 15.2 | 12.29 | -2.91 | -19 |  |
| 19 | 2:45.5 | 15.9 | 12.12 | -3.77 | -24 |  |
| 20 | 2:57.6 | 7.0 | 8.54 | +1.54 | +22 |  |
| 21 | 3:06.2 | 9.6 | 11.08 | +1.48 | +15 |  |
| 22 | 3:17.3 | 15.2 | 12.83 | -2.37 | -16 |  |
| 23 | 3:30.1 | 3.6 | 2.92 | -0.68 | -19 |  |
| 24 | 3:33.0 | 4.8 | 3.79 | -1.01 | -21 |  |
| 25 | 3:36.8 | 6.8 | 6.71 | -0.09 | -1 |  |
| 26 | 3:43.5 | 5.6 | 3.83 | -1.77 | -32 | >30% |
| 27 | 3:47.3 | 2.4 | 1.88 | -0.53 | -22 | <2.0 |
| 28 | 3:49.2 | 6.4 | 5.50 | -0.90 | -14 |  |
| 29 | 3:54.7 | 6.0 | 4.54 | -1.46 | -24 |  |
| 30 | 3:59.3 | 16.4 | 16.83 | +0.43 | +3 |  |
| 31 | 4:16.1 | 3.2 | 3.17 | -0.03 | -1 |  |
| 32 | 4:19.3 | 10.2 | 7.04 | -3.16 | -31 | >30% |
| 33 | 4:26.3 | 12.8 | 14.08 | +1.28 | +10 |  |
| 34 | 4:40.4 | 8.4 | 6.46 | -1.94 | -23 |  |
| 35 | 4:46.8 | 12.6 | 12.21 | -0.39 | -3 |  |
| 36 | 4:59.0 | 6.0 | 6.75 | +0.75 | +12 |  |
| 37 | 5:05.8 | 5.6 | 6.29 | +0.69 | +12 |  |
| 38 | 5:12.1 | 4.8 | 5.38 | +0.57 | +12 |  |
| 39 | 5:17.5 | 12.0 | 11.92 | -0.08 | -1 |  |
| 40 | 5:29.4 | 6.4 | 5.54 | -0.86 | -13 |  |
| 41 | 5:34.9 | 12.0 | 12.08 | +0.08 | +1 |  |
| 42 | 5:47.0 | 7.4 | 6.58 | -0.82 | -11 |  |
| 43 | 5:53.6 | 10.0 | 9.21 | -0.79 | -8 |  |
| 44 | 6:02.8 | 8.0 | 8.58 | +0.58 | +7 |  |
| 45 | 6:11.4 | 12.4 | 11.17 | -1.23 | -10 |  |
| 46 | 6:22.5 | 5.2 | 4.92 | -0.28 | -5 |  |
| 47 | 6:27.5 | 6.4 | 6.54 | +0.14 | +2 |  |
| 48 | 6:34.0 | 17.4 | 15.12 | -2.27 | -13 |  |
| 49 | 6:49.1 | 6.0 | 9.75 | +3.75 | +62 | >30% |
| 50 | 6:58.9 | 15.4 | 15.08 | -0.32 | -2 |  |
| 51 | 7:14.0 | 13.2 | 15.92 | +2.72 | +21 |  |
| 52 | 7:29.9 | 11.9 | 9.88 | -2.02 | -17 |  |
| 53 | 7:39.8 | 3.2 | 3.96 | +0.76 | +24 |  |
| 54 | 7:43.7 | 15.6 | 15.50 | -0.10 | -1 |  |
| 55 | 7:59.2 | 12.4 | 9.83 | -2.57 | -21 |  |
| 56 | 8:09.0 | 8.8 | 6.79 | -2.01 | -23 |  |
| 57 | 8:15.8 | 4.4 | 3.62 | -0.78 | -18 |  |
| 58 | 8:19.5 | 2.4 | 1.92 | -0.48 | -20 | <2.0 |
| 59 | 8:21.4 | 4.2 | 3.04 | -1.16 | -28 |  |
| 60 | 8:24.4 | 12.0 | 15.46 | +3.46 | +29 |  |
| 61 | 8:39.9 | 7.2 | 7.58 | +0.38 | +5 |  |
| 62 | 8:47.5 | 7.6 | 6.08 | -1.52 | -20 |  |
| 63 | 8:53.5 | 12.0 | 10.17 | -1.83 | -15 |  |
| 64 | 9:03.7 | 8.7 | 8.38 | -0.33 | -4 |  |
| 65 | 9:12.1 | 4.5 | 4.50 | +0.00 | +0 |  |

## Not determined or to note

- MV-1 is planned to stop the ground at 11.2 s; the word 'stops' now falls 11.76 s into the clip. The clip must be rendered to the measured time.
- The alignment's word ends run late (they include the voice's decay), so every gap here is end-of-word to start-of-word and is shorter than the audible silence.
- In 12 of 12 takes the alignment puts the last word's end past the end of the decoded audio (0.08 to 0.17 s); it is cut back to the audio. The first word starts at 0.00 s in the alignment while sound starts 0.01 to 0.06 s later.
- The takes were not heard here; the master's acoustic quality, pronunciation and pacing against the pictures are not judged.
- The 140 wpm column of the manifest is not re-computed: the measured voice replaces it.
- Reuse-shot offsets into a clip follow the plan's start inside its host shot; if the owner moves them, the clip frames change.
