# Retest of the version 10 diagram clips and captions 7.5 (23 December 2026)

**Result: 28 of the 29 rebuilt shots ACCEPT AS CLIP; shot 17 ACCEPT WITH CONDITIONS; none sent back. Shots 29 and 40 (unchanged since version 9) ACCEPT AS CLIP. Captions 7.5 may be used; nothing in them blocks a build.** **Update: shot 17 was then rebuilt and is now ACCEPT AS CLIP; see Part 7.**

This is a picture verdict on clips. It is not acceptance of the film. **Watching in real time: UNTESTED. Sound: UNTESTED.** The human caption review (R-F1) and the rights rows stay open.

- Reviewer: a model, claude-opus-5-6. It built none of these clips or captions. The maker's notes were read first, so this was not a blind view.
- Clip list: `production/audiovisual/earth-stops/master-v10/inputs/fix-clips-a.json`. Comparison: the clips each row names as replaced, which are the version 9 ones.

## Part 1. What was checked

| Check | Coverage | Result |
|---|---|---|
| sha256 and size | 29 new clips, 29 replaced clips, shots 29 and 40 | All match their records |
| Format | 29 pairs | 1920x1080, 24 fps, same frame count as version 9. **Not 3840x2160**: same size as the version 9 clips. All new clips carry BT.709 tags. |
| Picture against version 9 | Every frame of every pair, reduced to 480x270 | 22 shots: largest brightness difference 15 of 255, so no content change. The other 7 (6, 17, 28, 41, 52, 58, 60) differ where a change was intended. |
| Frames looked at | At least two per shot at half size, one per shot at 390 px wide; six frames and version 9 beside them for the 7 changed shots; shots 17 and 60 at full size | No clipped or newly overlapping text, no wrong label found |
| Grain | One pair of consecutive frames per clip, dark areas | 0.27 to 0.87 (was 3.6 to 4.3) |

At 390 px the main text reads in every shot. The small grey notes ("schematic, not to scale", source notes) are readable but small, as in version 9.

## Part 2. Verdict per shot

"Grain" is the mean frame-to-frame brightness difference in dark areas, of 255.

| Shot | sha256 starts | Frames | Grain | Verdict | Note |
|---|---|---|---|---|---|
| 6 | `c717c9f4ad8b` | 258 | 0.51 | ACCEPT AS CLIP | V8-07 FIXED: block inside the frame from frame 0. The block's path is 250 px further east until it fades at frame 134; the bus half is unchanged. About a third of a second of empty ground between block and bus (near frames 134 to 140) is as in V9. |
| 9 | `59a4c53bada9` | 185 | 0.50 | ACCEPT AS CLIP | Faint soft bands in the sky only when brightened 2.5 times. |
| 10 | `eb13adaa39b4` | 234 | 0.38 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 11 | `3bc04cc56016` | 157 | 0.39 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 12 | `a6ac93e07197` | 166 | 0.46 | ACCEPT AS CLIP | "per cent" and "percent" both on screen, as in V9; low. |
| 14 | `e7d0bf129830` | 283 | 0.27 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 17 | `965ff0ab3c51` | 278 | 0.57 | **ACCEPT WITH CONDITIONS** (C1) | V8-03 PARTLY FIXED: see condition C1. |
| 20 | `5b7769432db7` | 204 | 0.28 | ACCEPT AS CLIP | "schematic" note still crosses the globe's glow, as in V9; readable. |
| 21 | `cf2a3ba02213` | 263 | 0.42 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 22 | `32a9ef57cb7b` | 302 | 0.32 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 25 | `c6e6ddd88aeb` | 152 | 0.47 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 28 | `1fa3ed8f45a8` | 133 | 0.34 | ACCEPT AS CLIP | V8-07 FIXED: ring, stars and Sun from frame 0; same picture as V9 from frame 11. |
| 30 | `d02a975b9a24` | 381 | 0.32 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 32 | `a74e972edf43` | 166 | 0.72 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 33 | `140f74bb9ee0` | 234 | 0.31 | ACCEPT AS CLIP | Join with 34: Part 4. |
| 35 | `6f425b5f1d38` | 208 | 0.32 | ACCEPT AS CLIP | Join with 34: Part 4. |
| 38 | `a68586865af6` | 131 | 0.38 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 39 | `7993b90b84f5` | 273 | 0.29 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 41 | `f7112fc57cc4` | 295 | 0.33 | ACCEPT AS CLIP | V8-07 FIXED: Venus, divider and "schematic" from frame 0. |
| 44 | `fbbd04c3e705` | 196 | 0.53 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 47 | `25f40c871730` | 156 | 0.44 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 48 | `c03f60331f92` | 306 | 0.31 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 51 | `6a9130af3e4f` | 382 | 0.87 | ACCEPT AS CLIP | V9-02 (basis of 360 million years) still open; not a clip fault. |
| 52 | `a745497e59c6` | 238 | 0.37 | ACCEPT AS CLIP | V8-07 FIXED: first line from frame 0; same as V9 from frame 9. |
| 55 | `cafbd340b761` | 216 | 0.32 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 58 | `b628bc8d8af2` | 44 | 0.36 | ACCEPT AS CLIP | V8-07 FIXED: card from frame 0; same as V9 from frame 8. |
| 60 | `86a6bdeb64ef` | 306 | 0.36 | ACCEPT AS CLIP | V8-09 FIXED on stills: note ends near y 845, about 85 px above the caption zone (y 929). Title clears the corner tag and starts about 55 px from the top. Values and bars unchanged. |
| 62 | `dab9a08e9bd4` | 140 | 0.50 | ACCEPT AS CLIP | Same picture as V9 apart from grain. |
| 63 | `5b19b0f6307d` | 238 | 0.35 | ACCEPT AS CLIP | V9-04 still open (label almost touches its bar), low. |

### Condition

**C1, shot 17 (V8-03).** "today's continents" is legible and stands from frame 0. When the date arrives, it sits just above "600 million years ago" (seen at frame 272). The two lines can be read as one phrase: "today's continents, 600 million years ago". That is close to the misreading the label was added to prevent. Severity low.
- Smallest correction: put the label under the globe, away from the date column.
- If the clip is used as it is, keep V8-03 OPEN and ask the first human viewer what the globe shows.

### Shots 29 and 40

The version 9 full-master review already gave both a clip acceptance (its Part 3). The pending list was not updated afterwards. This retest checked them again.

| Shot | sha256 starts | Frames | Verdict | Note |
|---|---|---|---|---|
| 29 | `39c996eb38df` | 101 | ACCEPT AS CLIP | Panel, tag and disclosures present and clear. V9-01 stays open, low: halfway through the dissolve (seen at frames 55 to 62), two sets of city lights overlap on one globe. |
| 40 | `0f1ab732d8ad` | 142 | ACCEPT AS CLIP | All four labels, tag and disclosures present and clear of the globe. The dark limb just reaches the right edge by frame 136; no lit part is cut. Low. |

## Part 3. Grain (V8-04)

**FIXED in these 29 clips.** They now sit at the level of the still globe shots measured the same way (shots 24, 34 and 36: 0.72, 0.35 and 0.28). Moving globe shots read higher because their picture moves, so they are not a fair comparison. Shot 65 keeps its grain, by the maker's note, so the finding is not closed for the whole film.

**The raw difference on shot 25 does not matter visibly.** This review found up to 53, higher than the maker's 31.

| Frame | Largest | Pixels above 20 (of 2.07 million) | Largest average over an 8x8 block |
|---|---|---|---|
| 0 | 53 | 309 | 5.4 |
| 75 | 33 | 122 | 4.8 |
| 146 | 38 | 81 | 5.2 |

- The large values are isolated pixels; the largest, at frame 0, is at the corner tag. No area has shifted.
- The proposed limit of 20 is a poor test here: removing the old grain alone produces differences of this kind. A limit on block averages would test the picture.
- One thing to watch: less grain hides banding less well. Shot 9's sky shows faint soft bands when brightened 2.5 times, and none at normal brightness. Check shots 6 and 9 on the platform's own encode.

## Part 4. Joins with shot 34

| Join | Version 9 | Version 10 |
|---|---|---|
| 33 to 34 | +61.7 | +61.7 |
| 34 to 35 | -65.4 | -65.5 |

**The brightness step is unchanged and OPEN.** The new clips neither cure it nor worsen it. Shot 34 may not be altered (R-E8), so any softening has to come from shots 33 and 35 or be accepted by a person who has watched the cuts. Grain no longer switches at these two joins.

## Part 5. Captions 7.5

File: `earth-stops-v7.5.en.srt`, sha256 `cfa0a9c5c0aa37d73b8e46bad3f777e92b7058d4f0bbbc2a4b5eaec525eb47a6`.

| Check | Result |
|---|---|
| Words | 1,362, identical in order to 7.4 and 7.1 |
| Times | All 140 cues identical to 7.4; in order; no overlap; smallest gap 40 ms |
| Layout | At most 2 lines and 42 characters a line |
| Change from 7.4 | Line breaks only, in 16 cues |
| VTT | Same text and times as the SRT |
| Project checker | Passes; the same 7 cues are above 17 characters a second |

**Cues asked about: all eight still split inside a phrase.** None blocks release by itself: contract version 6 has no line-break row, and the text and times are right.

| Cue | Break | How bad |
|---|---|---|
| 78 | "organise the / liquid iron" | Worst: splits "the" from its noun |
| 51 | "the Sun would / still move" | Poor |
| 9 | "a body keeps / moving" | Poor |
| 18 | "is more / than four times" | Poor |
| 131 | "since then it / has averaged" | Poor; moved, not cured |
| 58 | "for about / half the year" | Mild |
| 63 | "from about / minus 178" | Mild |
| 109 | "about / 2.14 times" | Mild |

Every possible two-line break of these cues was tried. The maker is right that 42 characters does not allow a clean one. **Four of them (9, 18, 58, 131) miss it by a single character:** one line of 43, for example "the Sun would be up for about half the year / and down for the other half." The owner of the caption rule could allow 43 for these four. Cues 51, 63, 78 and 109 need words moved between cues.

The human caption review that R-F1 requires is still owed.

## Part 6. Not covered

- Playback at normal speed, sound, and the timing of labels against speech.
- The clips inside a built master, and any platform encode.
- Facts and rights: not researched again. Labels were compared with version 9 and the narration only.

## Part 7. Shot 17, second build (added 23 December 2026)

**Verdict: ACCEPT AS CLIP.** Condition C1 is met and V8-03 is FIXED on stills. This replaces the shot 17 verdict in Part 2, which was for the first build (`965ff0ab3c51`).

File: `shot-17-finished-r2.mp4`, sha256 `59ca49bfabcf231aa6f73d2f7497bc58834d774e6096af5afc46ffbe47447e57`, checked against its row.

| Check | Result |
|---|---|
| Format | 1920x1080, 24 fps, 278 frames, BT.709; as before |
| Label | "today's / continents", lower left of the globe, on all four frames viewed (0, 90, 185, 272). It is well away from the date column and no longer reads together with "600 million years ago". |
| At 390 px wide | Both lines legible |
| Anything else changed | No. All 278 frames were compared with the first build at 480x270; see the figure below. |

Largest brightness difference outside the two label areas: 14 of 255, which is encoding noise.

One low point: the last letter or two of each line lie over the globe's rim. They stay readable against the clouds, and no landmass is hidden that the shot needs. No change is required.

Real-time viewing and sound: UNTESTED.
