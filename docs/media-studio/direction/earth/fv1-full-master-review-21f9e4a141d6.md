# FV-1 full-length review of the Earth private master version 9 (23 December 2026)

**Verdict: NOT READY.** Score 60 of 100. Only 70 points could be judged; the pass mark is 90. No high-severity picture defect was found, and nothing regressed.

**Shots 29, 36, 40 and 63: ACCEPT as clips** (picture only; motion at normal speed is untested).

- Reviewed file: `private-master-v9.mp4`, sha256 `21f9e4a141d6654766f2ffb18687b471ecd35b062eb717063fc28709e41d5a4c` (checked by this review).
- Contract: `production/audiovisual/earth-stops/prove/contract-v6.json` (frozen, unchanged). Brief: `fv1-full-master-review-brief-20261222.md`.
- Reviewer: a model, claude-opus-5-6, the same model as the version 8 reviewer. It built and corrected no part of this film. No paid call was made.

## Part 1. What each kind of evidence covers

| Kind | What was done |
|---|---|
| **Sampled frames** | 269 frames, one every 2 s, as small contact sheets. About 35 further frames in and around the four changed shots, some at phone width (390 px). |
| **Measurement, picture** | All 12,879 frames of versions 8 and 9 compared with each other at 480x270. Frame-to-frame change, and brightness at all 64 cuts, in version 9. |
| **Measurement, sound and captions** | Loudness and peak. An offline speech recogniser on this master's own sound, against all 140 cue starts. Voice energy at six cues. |
| **Real-time viewing** | **None. UNTESTED.** |
| **Listening** | **None. UNTESTED.** |

**Limits**
- The first view was not blind: the earlier reviews and the maker's notes were read first.
- The private reference pack was not available, so no reference comparison was made.
- Fact and rights rows come from the records on file. They were not re-researched.

## Part 2. Measurements

**What changed from version 8**
- The sound stream is bit-for-bit the same as version 8's. Version 8's sound results therefore still apply.
- Only shots 29, 36, 40 and 63 differ in picture. In the other 61 shots the largest average difference is 0.32 of 255, which is encoding noise.
- 536.625 s, 12,879 frames, all decoded.

**Brightness at cuts** (scale 0 to 255)

| Cut | Step | Note |
|---|---|---|
| 4:29.4, into shot 34 | +62 | As in version 8 |
| 4:35.9, out of shot 34 | -65 | As in version 8 |
| 1:44.2, into shot 14 | -51 | As in version 8 |
| 0:48.2, into shot 7 | +42 | As in version 8 |
| 0:57.7, 1:38.3, 0:33.2, 0:37.5 | -39, +38, +38, -37 | Unchanged clips |
| Shot 29, in and out | +3.5, +3.4 | Changed shot |
| Shot 36, in and out | -1.4, +18.3 | Out was about +36 in version 8 |
| Shot 40, in and out | -3.9, -13.5 | Out was -21 in version 8, by the direction note |
| Shot 63, in and out | -5.3, +11.4 | Changed shot |

No changed shot adds a large jump. Inside shots, no single-frame brightness jump above 3.4 was found; the largest belong to the closing fade.

**Stillness.** The longest near-still stretch is 3.6 s by this measure, from about 5:34.7. The builder's check gives 3.96 s. The limit is 6 s.

**Sound.** -14.0 LUFS and -2.2 dBTP: R-C2 is met.

## Part 3. The four changed shots

| Shot | Time | sha256 of the clip | Verdict |
|---|---|---|---|
| 29 | 3:49.6 to 3:53.8 | `39c996eb38df0f87da969f3b40c8da461834bfa28aff1257c7488e54ad0a1046` | **ACCEPT** |
| 36 | 4:44.6 to 4:51.2 | `1becde27cecde0833494703d73c58f0ed1f850d3b38fc6d557953fb6e9ab223a` | **ACCEPT** |
| 40 | 5:16.0 to 5:21.9 | `0f1ab732d8aded51aa6851b10bdd6bf0bc4f33d29a2823e7c75fce8a860c6b8e` | **ACCEPT** |
| 63 | 8:30.5 to 8:40.5 | `f8e74b9eb91da5730ba326712d36edcabf5007f79472082899641288002957c8` | **ACCEPT** |

These are the files the version 9 edit list names. The verdict on each covers the picture as built into this master.

**Shot 29.** The one-frame swap is gone. The two views now dissolve over half a second, and the largest frame-to-frame change is 1.9 of 255. The panel, composite note, lights caption and tag that scene es07 asks for are present. Halfway through, two sets of coastlines and city lights overlap (V9-01, low).

**Shot 36.** One lit Arctic view for the whole shot; largest change between frames 0.3. The title, question, "spin: none" dial and tag of scene es09 are present, with no field lines.

**Shot 40.** The day-and-night globe replaces the Arctic view. All four contract labels, the tag and the disclosures are present and clear of the globe and the caption zone. No field lines or fading field are shown. "a planet without spin" appears about 0.3 s before it is spoken, and still reads as a separate claim (M-13, low).

**Shot 63.** The axis, both ticks, the dashed line and both row labels stand from the first frame. The bars measure 1.78 and 1.09 against the drawn axis. Each figure and bar comes in without a jump. The second label sits almost on its bar (V9-04, low).

## Part 4. Captions 7.4

Tested file: `earth-stops-v7.4.en.srt`, sha256 `846ed25e97b0c16765ac8c4e2960c6a369fe387917a51239f1201d6349a7dee6`. The track inside the master has the same text and times.

| Check | Result |
|---|---|
| Words | Identical to 7.3: 1,362 words, same order, now in 140 cues |
| Layout | At most 2 lines and 42 characters a line; shortest cue 1.03 s; smallest gap 40 ms |
| Start times | All 140 matched by the recogniser. 137 are within 0.2 s. Cues 25, 61 and 64 read 0.24 s late, but voice energy puts each within about 0.15 s, so no miss is confirmed. |
| The ten new start times | All within 0.18 s |
| Project checker | Passes, with its cue count taken from this set |

**Reading speed: improved, not cured.** Seven cues exceed the project's 17 characters a second, down from ten. The highest is 18.2, down from 18.5.

| Cue | 22 | 23 | 29 | 44 | 121 | 123 | 128 |
|---|---|---|---|---|---|---|---|
| Characters a second | 17.7 | 17.0 | 18.2 | 17.4 | 17.8 | 17.5 | 17.1 |

In all seven the speech itself is faster than 17. Contract version 6 sets no reading-speed limit, so this fails no contract row. It is low severity.

**Line breaks: improved, not cured.** The places named in V8-06 and S-03 are fixed. These lines still end inside a phrase:
- Cue 78, 4:59.4: "organise the / liquid iron". Version 7.4 made this break.
- Cue 51, 3:16.9: "the Sun would / still move". Version 7.4 made this break too.
- Cue 131, 8:13.8: "it has / averaged".
- Cue 35, 2:18.4: "centrifugal / force".
- Cue 113, 7:15.1: "have to take / that spin".
- Cue 93, 6:00.8: "would meet / one only".

**R-F1 stays open.** Its timing and text clauses are supported by machine. Its human review has not been done.

## Part 5. Contract rows

| State | Rows | Basis |
|---|---|---|
| Supported on this file | R-C1, R-C2 | Same sound as version 8; loudness measured again |
| | R-D1, R-D2, R-D3, R-F4 | Measurement and frames |
| | R-E6, R-E7, R-E8, end card es15 | Unchanged clips; present in the frames sampled |
| | R-A5, R-A7 | The independent read on file |
| | **R-A3, changed from partly met** | S74 now has two first-hand sources. S64 stands on the exception the principal recorded. See V9-02. |
| **Failed or open** | R-F1 | No human caption review |
| | R-E1, R-E2 | 0 of 63 rights rows complete, by the 23 December record |
| | R-F2, R-F3 | Outside this file; not reviewed |
| | Human acceptance and release | Owner-only gates |
| **Insufficient evidence** | R-ref-R01 to R06, R-G2 | Reference pack and moving-picture judgement |
| | R-C3, R-C4 | Not re-measured; needs hearing |
| | R-D4 | Builder reports 39.6 per cent against 35; not recomputed here |
| | R-D5, X-C3 (motion part), X-C5, X-EF-H7 | Real-time playback |

Rows not named here were not independently established by this review.

## Part 6. New findings on this master

| Id | Time | What is seen | Row | Severity | Smallest correction |
|---|---|---|---|---|---|
| V9-01 | 3:52.0 to 3:52.5, shot 29 | Mid-dissolve, Indian and Arabian city lights lie over the Sahara. The change of face could also suggest that a stopped Earth turned. | X-EF-H2 | low, for a viewer | Hold one view, or dip through black. |
| V9-02 | 7:06 to 7:13, shot 51 | "Roughly 360 million years" depends on a 592 EJ world total. The register review found a second-hand figure of 648 EJ, which would give about 330 million. The recorded exception predates that. | R-A3 | low, for the principal | Name the basis of the total in the description, or re-decide the exception. |
| V9-03 | Shots 26, 29 and 40 | The same day-and-night view now serves three shots. This is the cost of relieving the Arctic view. | X-C3 | low | A second plate, with E15. |
| V9-04 | 8:38 to 8:40, shot 63 | "1680 to 2020" almost touches the bar below it, and the bar nearly touches the axis. | X-C3 | low | Move the second row up slightly. |
| V9-05 | Records, not picture | No build manifest was found for shot 63. Those of shots 29 and 40 name timing version 5, not 7. The shot lengths are equal and the first words agree within 0.02 s. | Exact provenance | low | Add the manifest; name timing version 7. |

## Part 7. Every earlier finding, on this master

FIXED means fixed on the frames seen or by the measurement named. An unchanged clip keeps its version 8 status: the comparison in Part 2 shows its picture is the same. **REGRESSED: none.**

### Findings raised on version 8

| Finding | Status | Note |
|---|---|---|
| V8-01 | **FIXED** | One lit view in shot 36. |
| V8-02 | **FIXED** | Cues 48, 68 and 103 (47, 67 and 100 in version 8) start within the limit. |
| V8-03 | OPEN | "600 million years ago" still beside today's continents. |
| V8-04 | OPEN | Grain still switches at cuts; those clips are unchanged. |
| V8-05 | OPEN | Broken white bars in shot 37's inset. |
| V8-06 | **FIXED** | At the six places named. Others remain under N9-2. |
| V8-07 | OPEN | Unchanged at all five times. |
| V8-08 | OPEN | Jagged ice edge; no longer in shot 40. |
| V8-09 | OPEN | Shot 60's source note is unchanged. |

### Raised in the version 9 clip retest

| Finding | Status | Note |
|---|---|---|
| N9-1 | FIXED | The two cues are separate. |
| N9-2 | OPEN | Fewer; see Part 4. |
| N9-3 | OPEN | Shot 36 holds the Arctic view for its full length. |

### Earlier reviews: what changed

| Finding | Was | Now | Note |
|---|---|---|---|
| E19 | OPEN | **FIXED** | Both one-frame swaps are gone. |
| E22 | OPEN | **FIXED** | The chart is populated from the first frame. |
| S-03 | OPEN | **FIXED** | Cue 11 now ends "old speed:". |
| E15 | OPEN | OPEN, **medium** | The Arctic view serves six shots, not seven. |

### Earlier reviews: status unchanged

| Review | FIXED | OPEN | UNTESTED |
|---|---|---|---|
| Version 7 full master | M-01, 02, 03 | M-04 to M-13 | none |
| First viewer | E1, 2, 4 to 8, 10, 16 | E3, 9, 11 to 14, 20, 21, 23 | E17, 18 |
| Shot 07 | P-08 | P-02 to P-07 | P-01 |
| Sequence 05 to 09 | none | S-01, 02 | none |
| Revisions | RV-01, 02, 13, 16, 20, 21 | RV-03 to 08, 11, 12, 15, 19, 22, 25, 27 to 34 | RV-09, 10, 14, 17, 18, 23, 24, 26 |
| Version 6 | E6R-01, 16, 17 | E6R-19 | E6R-02 to 15, 18 |
| Later notes | N-1, 2, 3 | N-4, N-5 | none |

UNTESTED reasons are those of the version 8 review: they need playback or sound, concern records, or concern a variant not in this master.

**Counts**

| Set | FIXED | OPEN | REGRESSED | UNTESTED |
|---|---|---|---|---|
| 105 findings before version 8 | 28 | 51 | 0 | 26 |
| 9 raised on version 8 | 3 | 6 | 0 | 0 |
| 3 raised in the clip retest | 1 | 2 | 0 | 0 |

New in this review: 5, all low.

## Part 8. Score

| Dimension | Weight | Version 8 | Version 9 | Reason |
|---|---|---|---|---|
| Source accuracy | 25 | 22 | 23 | R-A3 is now supported on file; V9-02 is open. |
| Visual fidelity | 20 | 16 | 17 | V8-01 and E19 are cured. E15 still holds it down. |
| Motion and continuity | 20 | 0 | 0 | **Not judged.** No one here can watch it. |
| Storytelling and learning | 15 | 12 | 12 | A clearer last chart; the weak bus and closing beats remain. |
| Voice, music and captions | 10 | 0 | 0 | **Not judged.** No one here can hear it. |
| Platform composition | 10 | 8 | 8 | Main titles hold at phone width; disclosures do not. |
| **Total** | **100** | **58** | **60** | 60 of the 70 points that could be judged. |

The zeros mean "not judged". They do not mean the motion or sound is bad.

## Part 9. Verdict and next steps

**NOT READY.** Each of these is enough alone:

1. Gates are open: R-F1 (human caption review), R-E1 and R-E2 (rights).
2. Motion and sound have not been judged, so the score cannot reach 90.
3. The reference comparison has no evidence here.

The file is also stamped as not a release master, because shots 29, 40 and 63 had no clip acceptance when it was built. This review supplies those three verdicts; it does not change the stamp.

**Shortest path**

1. Have a person watch and listen to the whole film once at normal speed, with captions on a phone. Ask about the silences, the jumps at 4:29 and 4:36, the grain switching and the dissolve at 3:52.
2. Complete the rights rows.
3. Do the reference comparison with the pack and moving footage.
4. Decide V9-02, and add a second pole-side view to close E15.
