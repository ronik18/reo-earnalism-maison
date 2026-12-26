# FV-1 full-length review of the Earth private master version 8 (22 December 2026)

**Verdict: NOT READY.** Score 58 of 100; only 70 points could be judged, and the pass mark is 90. No high-severity picture defect was found.

- Reviewed file: `private-master-v8.mp4`, sha256 `9b73a0cfa843eea4850582a8db73e405d11e92b88c3c9fcf2c15a9f858d05876` (checked by this review).
- Contract: `production/audiovisual/earth-stops/prove/contract-v6.json` (frozen). Brief: `fv1-full-master-review-brief-20261222.md`.
- Reviewer: a model, claude-opus-5-6. It built and corrected no part of this film.

## Part 1. What was and was not inspected

**This reviewer cannot play the film in real time and cannot hear.** Nothing below is a claim to have watched or listened.

| Inspected | How |
|---|---|
| The whole picture, sampled | 430 frames, one every 1.25 s, as contact sheets |
| All 64 cuts | The frames on both sides of each cut |
| All 12,879 frames, by measurement | Full-size difference from frame to frame, with and without grain |
| Suspected jumps and shots 19 and 57 | Runs of consecutive or closely spaced frames |
| Phone width | 11 frames at 390 px wide |
| Captions over the picture | 3 frames, drawn by a test renderer, not by a real phone player |
| Sound, by meter only | Loudness, peaks and silences on the master's own audio |
| Words, by machine only | Two offline speech recognisers on the master's own audio |
| Captions | The track embedded in the file, all 135 cues |

**Limits**
- The first view was not blind: the earlier review was read before the frames.
- **Insufficient evidence:** how motion feels at speed, emotional delivery, pronunciation, music quality, sound effects, and sync by ear.
- The private reference pack was not available, so no reference comparison was made.
- Fact and rights rows are taken from the records on file. They were not re-researched.

## Part 2. Measurements

**File.** 536.625 s, 1920x1080, 24 frames a second, H.264 with AAC 48 kHz stereo. Every frame decoded. One English caption track.

**Motion and joins**
- All 64 cuts fall on the frame the edit list names. No blank frame, stray frame or single-frame flash was found.
- The longest stretch with almost no change is 3.0 s (5:35.2 to 5:38.2, shot 42). A second is about the same length (0:22.6 to 0:25.7). The limit is 6 s.
- Two one-frame picture swaps happen inside shots, not at cuts: 3:52.04 (shot 29) and 4:48.21 (shot 36).
- Slow zooms repeat frames: about 52 per cent of frames in shot 42, 24 in shot 3, 18 in shot 45, 11 in shot 49. This may look like stepping. Only playback can tell.
- Largest brightness steps at cuts (scale 0 to 255): +62 at 4:29.4, -65 at 4:35.9, -51 at 1:44.2, +42 at 0:48.2.

**Sound**
- Loudness -14.0 LUFS, true peak -2.2 dBTP, no clipping: R-C2 is met.
- The whole mix, music included, falls below -60 dB from 8:46.6 to the end (10.0 s).
- It also drops out for about 1.6 s at 0:31.9, 1:54.7, 2:52.0 and 7:21.7, for 1.05 s at 5:39.5, and for about 0.4 s at 1:44.0 and 3:53.5.

**Narration against script v7.7.** The recognisers differ from the script by 3.50 and 3.43 per cent of 1,370 words before normalising. The differences are number and unit forms, US spelling, sound-alikes, one phrase each that the other recogniser heard, and a false "you" in the silent ending. No confirmed wrong word remains, which supports R-C1. This is not a listen.

**Captions**
- The text equals the caption file for script v7.7.
- At most 2 lines, 42 characters a line and 18.1 characters a second. No cue is under 1 s. The smallest gap is 40 ms.
- 120 cues follow a pause clear enough to measure. The middle offset from the voice is 0.01 s, and 90 per cent lie between -0.08 and +0.14 s.
- **Two cues lead the voice by about 0.3 s, against a limit of 0.2 s, and a third probably does.** See V8-02.
- The three cues that were late in the last master (3:38.7, 3:49.8, 8:22.9) are now within the limit.

## Part 3. Contract rows

**Supported on this file**

| Row | Basis |
|---|---|
| R-C1, R-C2 | Measurements above |
| R-D1 | Longest near-still stretch 3.0 s, by measurement |
| R-D2 | Question on screen at the start; stake by 0:12.5 |
| R-D3, R-F4 | Length and format |
| R-E6, R-E7, R-E8 | Source line, captions and tags present on every frame sampled in those shots |
| End card (es15) | All five credit lines as version 6 words them, 8:49 to 8:56 |
| R-A5, R-A7 | Met, by the independent read on file |

**Failed or open**

| Row | Why |
|---|---|
| R-F1 | Two early cues, probably three; no human caption review |
| R-E1, R-E2 | Rights rows on hold, by the records on file |
| R-A3 | Partly met: sentences S64 and S74 lack a second source or a recorded exception |
| R-F2, R-F3 | Title, thumbnail and description are outside this file; not reviewed |
| Human acceptance and release | Owner-only gates; still open |

**Insufficient evidence**

| Row | What is missing |
|---|---|
| R-ref-R01 to R06, R-G2 | The reference pack, plus moving-picture judgement |
| R-C3 | Not re-measured; the mix record says 12.8 to 12.9 LU against 12 |
| R-C4 | Hearing |
| R-D4 | Not recomputed. The assembler reports 39.6 per cent against 35, but its list includes shots whose panels may disqualify them |
| R-D5, X-C3 (motion part), X-C5, X-EF-H7 | Real-time playback |

Rows not named here were not independently established by this review.

## Part 4. New findings on this master

| Id | Time | What is seen | Row | Severity | Smallest correction |
|---|---|---|---|---|---|
| V8-01 | 4:48.2 to 4:51.2, shot 36 | The Arctic globe is swapped in one frame for a different, almost black globe, held for 3 s under the title. The place and the light both change with no cause. | es09, R-D5 | medium | Stay on the Arctic view, or dissolve to a lit globe. |
| V8-02 | 3:03.81 (cue 47), 6:34.11 (cue 100), probably 4:21.51 (cue 67) | The caption appears about 0.3 s before the voice. For cue 67 the two methods disagree (0.32 and 0.17 s). | R-F1 | medium | Start each cue 0.2 to 0.3 s later. |
| V8-03 | 2:23 to 2:29.7, shot 17 | "600 million years ago" and a 22-hour day stand beside an Earth with today's continents. It can be read as Earth at that time. | X-C3 | low | Add "today's continents". |
| V8-04 | Most cuts between diagram and globe shots | Diagram shots carry moving film grain; globe shots have none. The texture switches on and off at the cuts. | X-EF-H3 | low, for a viewer | Use one grain level, or none, throughout. |
| V8-05 | 4:53 to 4:59, shot 37 | The white shapes in the core inset jump about once a second. In stills they look like broken bars, not flowing iron. | X-C3 | low | A continuous flow with no visible wrap. |
| V8-06 | 1:53.5, 6:16.8, 6:24.4, 6:39.3, 7:48.3, 7:55.1 | Cues break inside a phrase, such as "some of / it back" and "circle faster / than". | R-F1 | low | Break at the phrase, with the S-03 fix. |
| V8-07 | 0:37.5, 3:44.0, 5:21.9, 7:13.2, 8:00.8 | The shot opens almost empty after the cut, and its content arrives later. | X-C3 | low | Begin with the first element already present. |
| V8-08 | 5:36 and 5:48 inspected; the same view is used in shots 40 to 46 and 57 | At full size the sea ice has stair-stepped edges and one straight vertical cut near the Bering Strait. | X-C3 | low | Smooth the ice mask and mend the join. |
| V8-09 | 8:17, shot 60 | In the test render, the caption covers the end of the on-screen source note. | R-F1 | low, check on a phone | Raise the source note. |

## Part 5. Every earlier finding, on this master

FIXED means fixed on the frames seen or by the measurement named. The effect at speed is still untested. **No REGRESSED finding was found.**

### Full-master review of version 7

| Finding | Status | Note |
|---|---|---|
| M-01 | FIXED | The card matches contract version 6. |
| M-02 | FIXED | The cutaway is now the main picture in shots 18 and 19. A near-black globe remains elsewhere: V8-01. |
| M-03 | FIXED | Air, sea and core are labelled, in small type. |
| M-04 | OPEN | The last 10 s are silent. For a listener. |
| M-05 | OPEN | The drop-outs are unchanged. For a listener. |
| M-06 | OPEN | Text touches its box; the note ends on a comma. |
| M-07 | OPEN | The note is still split. |
| M-08 | OPEN | The leader still crosses the bulge. |
| M-09 | OPEN | The label still lies on the globe's glow. |
| M-10 | OPEN | Values in Part 2. For a viewer. |
| M-11 | OPEN | The contract requires both labels. |
| M-12 | OPEN | Small Earth, well off centre. |
| M-13 | OPEN | The two lines still read as separate claims. |

### First-viewer review

| Finding | Status | Note |
|---|---|---|
| E1, E2, E4, E5, E10, E16 | FIXED | As before. |
| E6 | FIXED | A time axis with a moving pointer. The pointer starts late, at about 5:12. |
| E7 | FIXED | Venus and Mercury are now shown as discs. |
| E8 | FIXED | A plain banded disc replaces the stripes over the real globe. |
| E3 | OPEN | The field is still only a word. The contract forbids field lines. |
| E9 | OPEN | Shot 33 is cured. The struck-out line in shot 34 stays, by contract. Low. |
| E11 | OPEN | Continues as P-02. |
| E12 | OPEN | Many small texts at once; hard to read at 390 px. |
| E13 | OPEN | The bus is small and brief; no "force" label. |
| E14 | OPEN | The inset shows no Sun path. |
| E15 | OPEN | One Arctic view serves seven shots. **Medium.** |
| E17, E18 | UNTESTED | Slide distance was not measured. |
| E19 | OPEN | Both one-frame swaps remain; 4:48.21 is V8-01. |
| E20 | OPEN | White line over the arrow; no "45°". |
| E21 | OPEN | Arrows round Earth point several ways, 8:26 to 8:30. |
| E22 | OPEN | Nearly empty chart at 8:30.5; second bar at about 8:38. |
| E23 | OPEN | No Moon; the last idea is small text at the edge. |

### Other reviews

| Finding | Status | Note |
|---|---|---|
| P-01 | UNTESTED | Needs playback. |
| P-02 to P-07 | OPEN | The clip is unchanged. |
| P-08 | FIXED | The cloud map now has a rights row. Its clearance is still on hold, counted under R-E1 and R-E2. |
| S-01, S-02 | OPEN | Clouds vanish at the 0:57.7 cut; the disclosure moves. |
| S-03 | OPEN | A cue still ends "speed: up". |
| RV-01, 02, 13, 16, 20, 21 | FIXED | As retested earlier; frames here agree. |
| RV-03 to 08, 11, 12, 15, 19, 22, 25, 27 to 34 | OPEN | Low; carried forward, with no correction seen. |
| RV-09, 10, 18, 26 | UNTESTED | Need a person at normal speed. |
| RV-14, 17, 23, 24 | UNTESTED | They concern a variant that is not in this master. |
| E6R-01, 16, 17 | FIXED | |
| E6R-19 | OPEN | "Magnetic field" is on screen from 4:51.2, before it is spoken. |
| E6R-02 to 15, 18 | UNTESTED | They need the sound, or concern records. |
| N-1, N-2, N-3 | FIXED | |
| N-4 | OPEN | Shot 54 labels start dark. Low. |
| N-5 | OPEN | The credits card is nearly still for about 7 s, but a slow push keeps it moving. Low. |

**Counts, 105 earlier findings:** FIXED 25, OPEN 54, REGRESSED 0, UNTESTED 26. **New:** 9 (2 medium, 7 low).

## Part 6. Score

| Dimension | Weight | Score | Reason |
|---|---|---|---|
| Source accuracy | 25 | 22 | Figures agree with the contract; R-A3 is partly met. |
| Visual fidelity | 20 | 16 | Exactly on the 80 per cent floor, up from 15. V8-01 and E15 hold it there. |
| Motion and continuity | 20 | 0 | **Not judged.** Measurements are clean apart from two one-frame swaps, but no one here can watch it. |
| Storytelling and learning | 15 | 12 | Clearer field-decay, wind and planet passages; weak bus and closing beats. |
| Voice, music and captions | 10 | 0 | **Not judged.** Meters and word checks pass; no one here can hear it. |
| Platform composition | 10 | 8 | Main titles hold at phone width; disclosures do not. |
| **Total** | **100** | **58** | 58 of the 70 points that could be judged. |

The zeros mean "not judged", as the brief requires. They do not mean the motion or sound is bad.

## Part 7. Verdict and next steps

**NOT READY.** Each of these is enough alone:

1. Contract gates are open: R-F1, R-E1, R-E2 and R-A3.
2. Motion and sound have not been judged, so the score cannot reach 90.
3. The reference comparison has no evidence here.

**Shortest path**

1. Correct V8-01 and the early caption cues in V8-02.
2. Give S64 and S74 a second source or a recorded exception, and close the rights holds.
3. Have a person watch and listen to the whole film once at normal speed. Ask about the silences, the grain switching, the slow zooms, the two brightness jumps and phone captions.
4. Vary the repeated Arctic view (E15) to lift visual fidelity clear of its floor.
