# Earth stops: the shot plan re-timed to the measured narration (timing-v4)

Written by `make_timing.py` from the 12 takes of 17 December 2026 and `direction-manifest-v4.md`; every figure below is computed, none typed. Word times are the generator's own alignment (not an independent hearing). The manifest states no rule for where a shot starts relative to its first word (its paper timing puts the first word at offset 0.0 at 150 wpm). Each shot starts 0.2 s before its first word.

## Master length

- Master 530.75 s = 8:50.8 (12738 frames at 24 fps); the contract asks 8:00 to 10:00: PASS. The plan at 150 wpm was 576.2 s (9:36.2).
- Made of: speech 512.06 s (159.1 wpm over first word to last word of each take), gaps between passages 12.18 s (11 joins: 10 planned pauses and 1 natural gap of 0.18 s), closing hold 2.0 s, end card 4.5 s, frame rounding +0.01 s.

## Plan rules at the measured timing

| Rule | Figure | Limit | Result |
|---|---|---|---|
| Master length | 530.8 s | 480 to 600 s | PASS |
| Counted plate share | 229.6 s of 530.8 s = 43.3% | at least 35.0% | PASS |
| Longest stretch without a real change | 4.64 s (shot 08) | at most 6.0 s | PASS |
| Longest run in one visual mode | 37.5 s (shots 01 to 05) | at most 40.0 s | PASS |
| Longest run with no rendered planet | 32.0 s (shots 20 to 22) | at most 40.0 s | PASS |
| Newly rendered moving seconds | 41.75 s = 1002 frames | at most 45.0 s | PASS |
| 'not at a standstill' before the end card | 3.26 s | at least 3.0 s | PASS |
| Pauses in all (12 of them) | 14.08 s (plan 14.5 s) | at least 12.0 s | PASS |

- Clips: MV-1 358 frames (plan 355); MV-2 226 frames (plan 221); MV-3 418 frames (plan 482). A clip is as long as its own shots at their measured length; a reuse shot keeps its planned offset into its host shot.
- Real-change stretch: 306 spoken cue anchors placed on the word nearest the plan's own offset, 41 unspoken cues kept at their offset (1 of them past the shot's end and left out), 16 unplaced. Highlights, pulses and holds and MOVING shots are not counted, as in the checker.
- Longest run with no counted plate shot (no limit): 69.9 s (shots 47 to 52).

## Pauses, planned against measured

Planned / measured seconds, gap from last word to next first word: P1 after S05 (shot 04) 1.5 / 1.50; P2 after S16 (shot 14) 1.5 / 1.50; P3 after S23 (shot 19) 1.5 / 1.50; P4 after S24 (shot 20) 1.0 / 1.00; P5 after S37 (shot 32) 1.0 / 1.00; P6 after S41 (shot 35) 1.0 / 1.00; P7 after S50 (shot 42) 1.0 / 1.00; P8 after S57 (shot 48) 1.0 / 1.00; P9 after S60 (shot 50) 1.0 / 1.00; P10 after S64 (shot 52) 1.5 / 1.50; P11 after S70 (shot 59) 1.0 / 0.08; P12 after S75 (shot 64) 1.5 / 2.00.
- P12 override by root (2026-12-17T08:14Z): plan 1.5 s, applied 2.0 s. the plan's 1.5 s closing hold left 'not at a standstill' on screen 2.82 s before the end card at the measured voice; the plan's rule is at least 3.0 s (decision N-9); the hold is lengthened, the audio is untouched
- Shot 39: the cue anchored on 'one' is placed on 'a' (root, 2026-12-17T19:45Z): script v7.4 (owner's wording, 17 December 2026, change C36) no longer speaks this word in the sentence of shot 39; the cue keeps its place in the sentence (direction-manifest-v4-amendment-4.md)
- Shot 39: the cue anchored on 'no' is placed on 'all' (root, 2026-12-17T19:45Z): script v7.4 (owner's wording, 17 December 2026, change C36) no longer speaks this word in the sentence of shot 39; the cue keeps its place in the sentence (direction-manifest-v4-amendment-4.md)
- P11 falls inside a passage: the voice left 0.08 s against 1.0 s planned. Audio not cut; the shortfall is 0.92 s. The others are set to the plan by placing the takes.

## Pace per passage (words a minute, first word to last word)

p01 148.7; p02 135.9; p03 165.9; p04 152.6; p05 119.7; p06 173.5; p07 167.6; p08 149.5; p09 164.3; p10 128.4; p11 145.6; p12 167.0; overall 159.1.
More than 12 per cent from the overall pace: p02 135.9 (-14.6%); p05 119.7 (-24.8%); p10 128.4 (-19.3%).

## Shots (plan = 0.4 s a word plus pause at 150 wpm; measured = whole frames)

Shorter than 2.0 s: 27, 58. More than 30 per cent from plan: 16 (+45%), 26 (-32%), 32 (-32%), 35 (-39%), 49 (+62%), 59 (-32%). Flagged: 8 of 65.

| Shot | Start | Plan s | Measured s | Diff s | Diff % | Flag |
|---|---|---|---|---|---|---|
| 01 | 0:00.0 | 9.6 | 10.46 | +0.86 | +9 |  |
| 02 | 0:10.5 | 5.2 | 4.46 | -0.74 | -14 |  |
| 03 | 0:14.9 | 8.0 | 9.21 | +1.21 | +15 |  |
| 04 | 0:24.1 | 8.7 | 9.08 | +0.38 | +4 |  |
| 05 | 0:33.2 | 3.6 | 4.29 | +0.69 | +19 |  |
| 06 | 0:37.5 | 12.0 | 10.75 | -1.25 | -10 |  |
| 07 | 0:48.3 | 9.2 | 9.42 | +0.22 | +2 |  |
| 08 | 0:57.7 | 8.8 | 9.75 | +0.95 | +11 |  |
| 09 | 1:07.4 | 8.4 | 7.71 | -0.69 | -8 |  |
| 10 | 1:15.1 | 10.8 | 9.75 | -1.05 | -10 |  |
| 11 | 1:24.9 | 8.0 | 6.54 | -1.46 | -18 |  |
| 12 | 1:31.4 | 8.8 | 6.92 | -1.88 | -21 |  |
| 13 | 1:38.3 | 7.6 | 5.92 | -1.68 | -22 |  |
| 14 | 1:44.3 | 14.7 | 11.79 | -2.91 | -20 |  |
| 15 | 1:56.0 | 6.0 | 7.04 | +1.04 | +17 |  |
| 16 | 2:03.1 | 10.4 | 15.08 | +4.68 | +45 | >30% |
| 17 | 2:18.2 | 11.2 | 11.58 | +0.38 | +3 |  |
| 18 | 2:29.8 | 15.2 | 12.00 | -3.20 | -21 |  |
| 19 | 2:41.8 | 15.9 | 11.62 | -4.28 | -27 |  |
| 20 | 2:53.4 | 7.0 | 8.50 | +1.50 | +21 |  |
| 21 | 3:01.9 | 9.6 | 10.96 | +1.36 | +14 |  |
| 22 | 3:12.8 | 15.2 | 12.58 | -2.62 | -17 |  |
| 23 | 3:25.4 | 3.6 | 3.12 | -0.47 | -13 |  |
| 24 | 3:28.5 | 4.8 | 3.67 | -1.13 | -24 |  |
| 25 | 3:32.2 | 6.8 | 6.33 | -0.47 | -7 |  |
| 26 | 3:38.5 | 5.6 | 3.79 | -1.81 | -32 | >30% |
| 27 | 3:42.3 | 2.4 | 1.71 | -0.69 | -29 | <2.0 |
| 28 | 3:44.0 | 6.4 | 5.54 | -0.86 | -13 |  |
| 29 | 3:49.6 | 6.0 | 4.21 | -1.79 | -30 |  |
| 30 | 3:53.8 | 16.4 | 15.88 | -0.53 | -3 |  |
| 31 | 4:09.7 | 3.2 | 3.08 | -0.12 | -4 |  |
| 32 | 4:12.8 | 10.2 | 6.92 | -3.28 | -32 | >30% |
| 33 | 4:19.7 | 12.8 | 9.54 | -3.26 | -25 |  |
| 34 | 4:29.2 | 8.4 | 6.38 | -2.02 | -24 |  |
| 35 | 4:35.6 | 12.6 | 7.67 | -4.93 | -39 | >30% |
| 36 | 4:43.3 | 6.0 | 6.62 | +0.62 | +10 |  |
| 37 | 4:49.9 | 5.6 | 5.83 | +0.23 | +4 |  |
| 38 | 4:55.7 | 4.8 | 5.46 | +0.66 | +14 |  |
| 39 | 5:01.2 | 12.0 | 11.33 | -0.67 | -6 |  |
| 40 | 5:12.5 | 6.4 | 5.92 | -0.48 | -8 |  |
| 41 | 5:18.4 | 12.0 | 12.33 | +0.33 | +3 |  |
| 42 | 5:30.8 | 7.4 | 6.08 | -1.32 | -18 |  |
| 43 | 5:36.8 | 10.0 | 8.79 | -1.21 | -12 |  |
| 44 | 5:45.6 | 8.0 | 8.17 | +0.17 | +2 |  |
| 45 | 5:53.8 | 12.4 | 11.12 | -1.27 | -10 |  |
| 46 | 6:04.9 | 5.2 | 4.79 | -0.41 | -8 |  |
| 47 | 6:09.7 | 6.4 | 6.46 | +0.06 | +1 |  |
| 48 | 6:16.2 | 17.4 | 12.79 | -4.61 | -26 |  |
| 49 | 6:29.0 | 6.0 | 9.75 | +3.75 | +62 | >30% |
| 50 | 6:38.7 | 15.4 | 15.04 | -0.36 | -2 |  |
| 51 | 6:53.8 | 13.2 | 15.96 | +2.76 | +21 |  |
| 52 | 7:09.7 | 11.9 | 9.88 | -2.02 | -17 |  |
| 53 | 7:19.6 | 3.2 | 3.79 | +0.59 | +18 |  |
| 54 | 7:23.4 | 15.6 | 14.92 | -0.68 | -4 |  |
| 55 | 7:38.3 | 12.4 | 9.00 | -3.40 | -27 |  |
| 56 | 7:47.3 | 8.8 | 6.67 | -2.13 | -24 |  |
| 57 | 7:54.0 | 4.4 | 3.38 | -1.02 | -23 |  |
| 58 | 7:57.3 | 2.4 | 1.88 | -0.53 | -22 | <2.0 |
| 59 | 7:59.2 | 4.2 | 2.88 | -1.32 | -32 | >30% |
| 60 | 8:02.1 | 12.0 | 13.83 | +1.83 | +15 |  |
| 61 | 8:15.9 | 7.2 | 6.38 | -0.82 | -11 |  |
| 62 | 8:22.3 | 7.6 | 5.88 | -1.73 | -23 |  |
| 63 | 8:28.2 | 12.0 | 9.92 | -2.08 | -17 |  |
| 64 | 8:38.1 | 8.7 | 8.17 | -0.53 | -6 |  |
| 65 | 8:46.3 | 4.5 | 4.50 | +0.00 | +0 |  |

## Not determined or to note

- MV-1 is planned to stop the ground at 11.2 s; the word 'stops' now falls 11.76 s into the clip. The clip must be rendered to the measured time.
- The alignment's word ends run late (they include the voice's decay), so every gap here is end-of-word to start-of-word and is shorter than the audible silence.
- In 12 of 12 takes the alignment puts the last word's end past the end of the decoded audio (0.08 to 0.18 s); it is cut back to the audio. The first word starts at 0.00 s in the alignment while sound starts 0.01 to 0.06 s later.
- The takes were not heard here; the master's acoustic quality, pronunciation and pacing against the pictures are not judged.
- The 140 wpm column of the manifest is not re-computed: the measured voice replaces it.
- Reuse-shot offsets into a clip follow the plan's start inside its host shot; if the owner moves them, the clip frames change.
