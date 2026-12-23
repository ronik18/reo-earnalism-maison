# FV-1 full-length review of the Earth private master version 10 (23 December 2026)

**Verdict: NOT READY.** Score 59 of 100, with only 70 points judgeable; the pass mark is 90. No high-severity picture defect was found and nothing regressed. **One build fault: shot 06 in this file is the old version 9 clip, not the rebuilt one** (V10-M1).

- Reviewed file: `private-master-v10.mp4`, sha256 `320dc50335447cf6b10862092399b264389044f3ab827e97a686050b71a12028`, checked by this review.
- Contract: `production/audiovisual/earth-stops/prove/contract-v6.json` (frozen, unchanged). Captions: `earth-stops-v7.5.en.srt`.
- Reviewer: a model, claude-opus-5-6, the same model as earlier reviewers. It built no part of this film and does not accept it. No paid call was made.

## Part 1. How it was reviewed

| Kind | What was done |
|---|---|
| **Frames, whole film** | Two a second for the full 8:56.6, as contact sheets at 480 px a frame. Both sides of all 64 cuts at small size. |
| **Frames, closer** | 22 frames seen near full size (1080p). About 65 frames at phone width (390 px). |
| **Measurement, picture** | Every frame at 320x180: change between frames and brightness at cuts. Every third frame compared with version 9. |
| **Measurement, sound** | Loudness, peak, silences, click candidates. |
| **Captions** | Embedded track against the 7.5 file, all 140 cues. |

**Limits**
- **I cannot listen.** Narration delivery, pronunciation, music and sound effects are **NOT ASSESSED by ear**.
- **I cannot watch at normal speed.** Pacing, flicker and the feel of the cuts are **UNTESTED**.
- The version 9 review was opened only after the whole film had been viewed. The brief, contract and shot list were read before.
- The private reference pack was not available. Facts and rights were not researched again.

## Part 2. First view

What works: the question and its stake are on screen by about 0:14. The three cases stay labelled throughout. Directions are right wherever checked: air and sea run east after the stop, the Sun drifts east, the single wind cell turns the right way, and the tide bulge follows the Moon. The day-length chart, the energy figure and "None of this is a forecast" are clear without sound.

What weakens it:
- Many diagrams put a small object in a large black frame (shots 44, 47, 48, 49, 50).
- The Moon is often an unnamed dot (shots 28, 43, 44, 45, 47, 48).
- The polar views carry a flat white ice shape that looks pasted on.
- Several shots open almost empty for one to three seconds.

## Part 3. New findings on this master

| Id | Time | What is seen | Row | Severity | Smallest correction |
|---|---|---|---|---|---|
| **V10-M1** | 0:37.5 to 0:48.2, shot 06 | The edit list chose the old clip (`fffd1c9ea7d1`). It marks the rebuilt and accepted one (`c717c9f4ad8b`) "SUPERSEDED". The picture is identical to version 9: only a sliver of the block shows at the cut, and the old film grain is still there. | V8-07, V8-04; exact provenance | **medium** | Update the shot 06 row in `master-v10/inputs/shots-06-08.json`, rebuild, and check every chosen hash against the fix lists. |
| **V10-M2** | 4:44.6, 5:34.2, 5:40.3, 5:57.3, 6:08.4, 7:57.4 (shots 36, 42, 43, 45, 46, 57) | The sea ice is one flat, near-white shape with no texture, brighter than Greenland beside it. It reads as a paper cut-out on an otherwise photographic globe. The disclosure is present. | X-C3, X-EF-H3 | **medium** | Lower its brightness to match Greenland and add the source's own texture or a soft edge. |
| **V10-M3** | 0:58 to 1:07.4, shot 08 | The speed chart's upright axis has no title or unit. The 1,184 km/h point does not say 45 degrees. The R-B3 threshold is "every axis labelled". | R-B3; extends E20 | **medium**: a mandatory row | Add "ground speed, km/h" and "45°". |
| V10-M4 | 6:42.2 to 6:57.2, shot 50 | The satellite's ground point, a bright dot, sits off the edge of the globe (seen at 6:54.5). The line ends in empty space. | X-C3 | low | Hide the point when it is behind the globe. |
| V10-M5 | 3:44.0 to 3:49.6, shot 28 | "About 27 days" is the only word. The Moon is a white dot close in look to the stars. | X-C3 | low | Label it "the Moon". |
| V10-M6 | 1:07.4 to 1:09.5, shot 09; 1:31.4 to 1:34, shot 12 | About two seconds of empty ground; then a bar with no label. | X-C3 | low | Start with the first object or label present. |
| V10-M7 | 3:27 (shot 23), 7:53 (shot 56) | The glow of the "Sun rises" arrow sits above its tip as a separate smudge. | X-C3 | low | Attach the glow to the arrow head. |
| V10-M8 | 2:18.2 to 2:29.7, shot 17 | "today's continents" crosses the globe's bright edge. It is readable. | X-C3 | low | Move it about 60 px left or down. |
| V10-M9 | Records | The technical check says `release_master: false`; the build sidecar says `true`. | Exact provenance | low | Make the two agree; this file is not a release master. |

**Checked and cleared**
- **Shot 38 does not open on a still core.** Between frames the core's texture moves about 3 px up on the left and 3 px down on the right, from the first half second. The flow is subtle at phone size.
- **Shot 20** shows spin arrows only until they are removed; it ends with none and "spin: none".
- **End card** matches the contract's credit lines.

## Part 4. Measurements

**Picture**

| Check | Result |
|---|---|
| Format | H.264, 1920x1080, 24 fps, 12,879 frames, 536.625 s, AAC 48 kHz, streaming-ready |
| Compared with version 9 | 35 shots use a different clip. Shot 06 does not. |
| Longest stillness | No six-second window without change was found. The builder's figure is 3.96 s; the limit is 6 s. |
| Flashes or blank frames | None found. The largest changes inside a shot are the push-in at 6:09.6 and the last dissolve. |

**Largest brightness steps at cuts** (0 to 255 scale)

| Cut | Step |
|---|---|
| 4:35.9, out of shot 34 | -66 |
| 4:29.4, into shot 34 | +62 |
| 1:44.2, into shot 14 | -51 |
| 0:48.2, into shot 07 | +42 |
| 0:57.7, 1:38.3, 0:33.2, 0:37.5 | -39, +38, +38, -37 |

These match version 9. Whether they feel harsh is for a person watching.

**Sound.** The sound stream is bit-for-bit the same as version 9's.

| Check | Result |
|---|---|
| Loudness and peak | -14.0 LUFS, -2.2 dBTP: R-C2 met on these two clauses |
| Short-term loudness | -20.3 to -12.3. It is below -18 for 5.4 s in all, first from 0:33.5, after a pause. |
| Near-total silence | 1.0 to 1.6 s at 0:31.9, 1:54.7, 2:52.1, 5:39.5 and 7:21.8, and the last 10 s. Music stops too. |
| Clicks | No proven click. The strongest candidates sit where speech starts, and need an ear. |
| Music under speech (R-C3) | Not measurable from the mix alone; needs the separate stems |

**Captions.** The embedded track equals the 7.5 file in text and time for all 140 cues: no overlap, at most two lines and 42 characters. The highest reading speed is 18.2 characters a second. Times are those of 7.4, which the version 9 review matched to this same sound. The human review is still owed.

**Phone width.** Titles, case tags and main figures read well. The grey disclosure lines, shot 37's seven-line text and core inset, and the small insets in shots 23, 24, 26 and 54 are too small to read comfortably.

## Part 5. Contract rows

| State | Rows |
|---|---|
| Supported on this file | R-D1 (frames and measurement), R-D2, R-D3, R-F4, R-C2, R-E6, R-E7, R-E8, end card |
| Supported by records, not re-checked | R-A3, R-A5, R-A7; R-C1 (same sound); R-D4 (builder's figure 39.6 per cent against 35) |
| **Failed or open** | **R-B3** (V10-M3); **R-F1** (no human review); **R-E1, R-E2** (rights: 51 of 69 ledger rows still say commercial use "unverified"); owner acceptance and release |
| Insufficient evidence | R-ref-R01 to R06; R-C3, R-C4; R-D5, X-C5, X-EF-H7 and the motion part of X-C3 |

R-D4 counts shots 18 and 19, where a cutaway covers much of the globe. Without them the share is about 35.2 per cent, so it still passes, narrowly. Rows not named were not established here.

## Part 6. Version 9 findings, on this master

**REGRESSED: none.** Each status rests on frames, measurement, or an unchanged clip.

| Finding | Status | Note |
|---|---|---|
| V9-01 | OPEN | Shot 29 is unchanged; city lights overlap mid-dissolve. |
| V9-02 | OPEN | "360 million years": the basis is still the principal's decision. |
| V9-03 | OPEN | One day-and-night view serves shots 26, 29 and 40. |
| V9-04 | OPEN | "1680 to 2020" still nearly touches its bar. |
| V9-05 | OPEN, narrowed | Fixed for the new globe clips; shots 29 and 40 are unchanged. |
| V8-01, 02, 06 | FIXED | Hold. |
| V8-03 | FIXED | The label stands from the first frame, away from the date. See V10-M8. |
| V8-04 | OPEN, narrowed | Grain gone from 28 diagram shots; it remains in shots 06 and 65. |
| V8-05 | FIXED on frames | By the clip retest's frame study. At speed: UNTESTED. |
| V8-07 | OPEN, narrowed | Fixed in shots 28, 41, 52 and 58. **Not in shot 06** (V10-M1). |
| V8-08 | FIXED | No steps or straight seam seen. The flat look is V10-M2. |
| V8-09 | FIXED | Shot 60's source note is raised. On a real phone: UNTESTED. |
| N9-1 | FIXED | |
| N9-2 | OPEN | Some lines still break inside a phrase, such as "organise the / liquid iron". |
| N9-3 | FIXED | Shot 36 has its own view and a slow push. |
| E15 (was medium) | FIXED | The polar shots no longer share one view. |
| E19, E22, S-03, M-01, M-02, M-03 | FIXED | Hold. |
| M-04, M-05 | OPEN | Silences unchanged; for a listener. |
| M-06 | OPEN, narrowed | The box is fixed; the comma stays, by contract. |
| M-07 to M-13 | OPEN | Seen again in this file. |
| E3, 9, 11 to 14, 20, 21, 23 | OPEN | E13 rests on the old shot 06. E20 is raised to medium as V10-M3. |
| E1, 2, 4 to 8, 10, 16; P-08; N-1, 2, 3 | FIXED | Hold. |
| P-02 to P-07; S-01, S-02; N-4, N-5; E6R-19 | OPEN | Clips or timing unchanged. |
| RV-01, 02, 13, 16, 20, 21; E6R-01, 16, 17 | FIXED | Hold. |
| RV-03 to 08, 11, 12, 15, 19, 22, 25, 27 to 34 | OPEN | Low. Not each re-inspected; no correction is claimed for them. |
| E17, E18; P-01; RV-09, 10, 14, 17, 18, 23, 24, 26; E6R-02 to 15, 18 | UNTESTED | They need playback or sound, concern records, or concern a variant not in this file. |

The clip retest's V10-B1 (the Moon's ring in shots 45 and 46) is FIXED here: the accepted second builds are the ones in the file.

## Part 7. Score

| Dimension | Weight | Version 9 | Version 10 | Reason |
|---|---|---|---|---|
| Source accuracy | 25 | 23 | 22 | No false statement seen. The unlabelled axis counts here. |
| Visual fidelity | 20 | 17 | 17 | Cleaner grain and more varied polar views; the flat ice cancels the gain. |
| Motion and continuity | 20 | 0 | 0 | **INSUFFICIENT EVIDENCE.** Needs normal-speed viewing. |
| Storytelling and learning | 15 | 12 | 12 | Clear order; unnamed Moon, empty openings, small bus. |
| Voice, music and captions | 10 | 0 | 0 | **INSUFFICIENT EVIDENCE.** Needs hearing. |
| Platform composition | 10 | 8 | 8 | Titles hold on a phone; disclosures do not. |
| **Total** | **100** | **60** | **59** | 59 of the 70 points that could be judged |

A zero means "not judged", not "bad". The one-point drop is a stricter reading of a chart that has not changed, not a regression. All four judged dimensions are at or above the 80 per cent floor.

## Part 8. Verdict and next steps

**NOT READY.** Each of these is enough alone: the open gates (R-F1, R-E1, R-E2), the open R-B3 row, and motion and sound that no one has judged.

1. Rebuild with the accepted shot 06 clip.
2. Label shot 08's axis, and tone down the sea ice in the six polar shots.
3. Have a person watch and listen once at normal speed, with captions on a phone. Ask about the silences and the jumps at 4:29 and 4:36.
4. Complete the rights rows and the reference comparison.

This verdict belongs to the exact file named above. Any rebuild needs its own review.
