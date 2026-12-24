# Earth flagship, whole-film review of version v3 (master 3b5e337fdaae)

Reviewer: an independent model reviewer (an AI model, a sub-agent session) that made none of this film. I cannot hear and I cannot watch in real time; nothing below claims either.

## First view (written before any earlier review or maker note was opened)

The film promises to answer "what if Earth stopped rotating" as three separate cases, and to say what is known, what is computed and what nobody has modelled. From the frames it delivers that structure clearly: a case tag stays top left, "Today" is used for real-Earth facts, unknowns are boxed ("Not modelled", "Not answered"), and it closes with three answers and "None of this is a forecast".

What is weak on first view:

- Much of it is flat diagrams and text cards on dark fields. The cube, bus with a ball for a passenger, toy car and figure (about 38 to 75 s) look like a children's explainer next to the globe shots. The Moon (233 to 249 s) is a two-tone disc. The wind belts (276 to 285 s) are a striped ball. Venus and Mercury (322 to 335 s) are a text table.
- Small grey notes (source and "not a live view" lines, "schematic, not to scale", "night side lightened") are unreadable or close to it on a 390 px phone copy. So is the closing credits card.
- Small insets beside large idle globes: the oblateness diagram with its radii (126 to 138 s); the textbook box with a large empty half (270 to 275 s); the "ground: stopped" panel, mostly empty for several seconds (448 to 456 s).
- At 140 to 150 s "about 22-hour day" sits tight on "continents shown as today".
- At 232 to 249 s and elsewhere some holds are sparse.
- The emblem did not cover any text in any frame I checked.

## Candidate and what was inspected

- Candidate: `production/audiovisual/earth-stops/master-v18/media/private-master-v18.mp4`, sha256 `3b5e337fdaaecb9b60240defc1fc4cb1f06dc3a134d6ba7c3b5afd0d7f063fd4` (checked, matches). 13,323 frames, 24 fps, 555.125 s, 1920x1080, H.264/AAC. Contract: `prove/contract-v11.json`.
- Picture: one frame every 2 s on contact sheets; frame sequences in some moving shots; both sides of most hard cuts; 390 px copies of 24 text frames; full-size checkpoints; emblem area screened every 3rd frame, with flagged places looked at.
- Against v2 (`master-v17`): every frame differenced at 480x270; each changed stretch looked at side by side.
- Sound: decoded s16le is identical to v2 (sha256 `60b38ca0…57e3a3f` for both), so it was not re-transcribed. Meter: -14.1 LUFS, LRA 2.9 LU, true peak -1.9 dBFS; near silence 526.62-528.65 s. I heard nothing.
- Not inspected: real-time motion or transitions; listening; the reference pack; source pages; chart values against data files; pixel identity of shots 24 and 34; caption timing; Shorts.

## Status of the v2 review's defects

**21 FIXED, 12 OPEN, 0 REGRESSED, 1 UNTESTED** (34: D01-D21 and N01-N13). One new fault in v3 is a regression in type size; it had no v2 number (V01 below).

| ID | Status | What v3 shows |
|---|---|---|
| D01 | OPEN | 7 rows in `rights/assets.json` still unverified, one of them the cloud-estimate layer credited on the end card |
| D02 | OPEN | I found no model video review naming this sha |
| D03 | OPEN | desert now has ground and horizon and the core schematic is large; vehicles, figure, Moon and belts are still flat |
| D04, D05, D07, D08, D10, D11, D13, D16, D17, D18 | FIXED (still) | dimmed globes in circles; latitude line; minus signs; globe in shot 52; larger layer labels; credits plate; "5° N"; "per cent"; no one-frame step seen; Sun arrow clear |
| D06 | OPEN | 2.03 s silence, measured; audio unchanged |
| D09 | FIXED | emblem now stays through 53-58 s and 447-462 s |
| D12 | FIXED | heading readable on its plate (the plate does sit over the top of the ring) |
| D14 | OPEN | composite unchanged; streaks in the thin cloud are its own |
| D15 | OPEN | a tick was added below zero but with no number (V04). The "In 2015" tag is **required** by es15 and should not be removed |
| D19 | OPEN | "hovering" struck through. es13 **requires** it; close as not a defect |
| D20 | OPEN | `thumbnails.json` still names master `822418ad…`, revision-2 sha PENDING; description v8 says PENDING |
| D21 | UNTESTED | record only, not re-audited |
| N01 | FIXED | shot 38 opens with flow arrows |
| N02 | FIXED | core schematic is now the main picture, flow then currents then field. The typed line stays, and es09 **requires** it, so "drop the paragraph" was wrong |
| N03 | FIXED | "weight rises" with an upward bar and arrow |
| N04 | FIXED | "continents shown as today", moved (but see V02) |
| N05 | OPEN | Moon and belts unchanged. The contract asks for a "plain disc" for both, so a photographic texture is not the fix |
| N06 | FIXED | outward arrow and "moving away" |
| N07 | OPEN | no field drawn. es09 **forbids** field lines or a fading field; close as not a defect |
| N08 | FIXED | "using the Moon only for scale" |
| N09 | FIXED | "spin" labelled where listed (other unlabelled dials: V03) |
| N10 | FIXED | "pole"/"equator", "fixed stars", "single days vary, size not shown", "only the ground" |
| N11 | FIXED | the time-lapse box is folded into the bottom note (at a cost: V01) |
| N12 | OPEN | some notes brighter; many still unreadable at 390 px |
| N13 | OPEN | `sound/mix6` and `sound/mix7` hold records only; no stems found there |

## New defects in v3 (critical 0, high 0, medium 1, low 8)

| ID | Shot / time | Severity | What is wrong | Free fix |
|---|---|---|---|---|
| V01 | shot 7, 48-58 s | medium (regression) | "rendered from satellite data… / cloud drift…" is now much smaller type than in v2 (roughly 22 px against 30 px) and unreadable on a phone | keep the merged note at v2's size |
| V02 | 2:26-2:30 | low | "about 22-hour day" sits tight on "continents shown as today" and reads as one block | move the note lower or to the left |
| V03 | 7:52-7:57 | low | small dials at the right edge of the sunrise recap carry no label; the year lap es14 asks for says nothing silently | label "spin" and "a year", enlarge |
| V04 | 8:06-8:18 | low | a lone "–" under the 0 of the axis reads as a typo | give the tick its value or remove it |
| V05 | 4:58-4:59 | low | "magnetic field", the conclusion of the shot, is up for under 1 s | start it earlier or hold the shot |
| V06 | about 0:56-0:58 | low | a second, unlabelled white curve draws over the blue arrow (also in v2) | draw it after the arrow has gone |
| V07 | 4:30-4:35, 7:28-7:34 | low | boxes with large empty halves | size the box to its content |
| V08 | 2:06-2:18 | low | the oblateness inset is small beside a large globe that does nothing | enlarge the inset |
| V09 | 9:00-9:04 | low | "Coming next" almost touches the globe | move the globe up or the text down |

No flash frame, one-frame blink or new clipping was found, and no jump at a cut beyond the ordinary hard change of style. The emblem covered no text in any frame flagged by the screen.

## Contract rows: 16 PASS, 2 FAIL, 25 NOT TESTABLE BY ME (43)

| Rows | Verdict | Reason |
|---|---|---|
| R-ref-R01 to R06 | NOT TESTABLE BY ME | reference pack not available |
| R-CLASSES, R-A2, R-A3, R-A7 | NOT TESTABLE BY ME | sources and register not re-judged |
| R-A1 | PASS | `check-script-v7.7.py`: "problems: none" |
| R-A4, R-A5 | PASS | three cases tagged and not mixed; limits stated in weather and field passages |
| R-A6 | PASS | captions assert none of the unsupported popular claims in `sources.md` |
| R-B1, R-B3 | NOT TESTABLE BY ME | flattening not measurable; chart data not diffed |
| R-B2, R-B4 | PASS | no stopped-Earth map; eastward motion where seen |
| R-B5, R-B6 | PASS | edit list: 35 earth-scene, 25 manim, 5 title-card; no generative lane |
| R-C1 | NOT TESTABLE BY ME | not re-run. v2 measured 4.60 % strict, 2.63 % with a written-form mapping (limit 3 %); which normalisation governs is the principal's call |
| R-C2, R-C3, R-C4 | NOT TESTABLE BY ME | loudness and peak are inside limits; narration floor and ducking need stems; pronunciation needs hearing |
| R-D1 | PASS | longest near-static stretch about 3.7 s |
| R-D2, R-D3 | PASS | question and stake by 15 s; 9:15.1 |
| R-D4 | NOT TESTABLE BY ME | not re-measured; v2's estimate had a thin margin |
| R-D5 | PASS | no flicker, popping or morphing found in the frame differences and sequences |
| R-E1 | FAIL | `ai-still-ocean-first-image` still has no date (not used in this film) |
| R-E2 | FAIL | `derived-cloud-estimate-8192` is credited here and says commercial use unverified |
| R-E3, R-E5, R-E6 | PASS | label decision recorded; no agency named as owner of a figure; authors' line on screen to the shot's end |
| R-E4 | NOT TESTABLE BY ME | publication gate |
| R-E7, R-E8 | NOT TESTABLE BY ME | both captions present where checked, word for word; size rule and pixel identity not checked |
| R-F1 | NOT TESTABLE BY ME | muxed captions equal the SRT, 140 of 140; timing and word check not done |
| R-F2, R-F3 | NOT TESTABLE BY ME | principal's title review; description still PENDING |
| R-F4 | PASS | 1920x1080 H.264/AAC, `moov` before `mdat` |
| R-G1, R-G2 | NOT TESTABLE BY ME | records not re-audited |

Scenes: I saw no failing must_show or must_not_show item (es09 and es03, failing on v2, now look satisfied). This was not an item-by-item check of every frame.

| Rejection criterion | Verdict | Reason |
|---|---|---|
| X-C1, X-EF-H6 | FAIL | rights rows unverified |
| X-C7 | FAIL | no model video review of this sha found; rights and platform checks open |
| X-FS-1, X-FS-2 | PASS | script checker clean; no end-state map |
| X-C3, X-EF-H2, X-EF-H3 | NOT TESTABLE BY ME | no patch, seam, flicker or melting geography seen in stills and strips; not seen in motion |
| X-C2, X-C4, X-C5, X-C6, X-EF-H1, X-EF-H4, X-EF-H5, X-EF-H7 | NOT TESTABLE BY ME | need sources, lossless plates, hearing, ledgers or real-time viewing |

## Scorecard (0-10, only what I inspected)

| Dimension (weight) | Mark | Basis |
|---|---|---|
| Domain and source accuracy (25) | null | sources not re-read |
| Visual fidelity and craft (20) | 7.5 | globes and limb shots are good; diagrams flat, toy-like and uneven beside them |
| Motion, camera and continuity (20) | 8.0 | clean in decoded frames; diagrams move little; hard style changes |
| Storytelling, learning and emotion (15) | 8.0 | clear three-case shape, most devices now labelled; long stretches of text cards and recap; emotion with sound not judged |
| Voice, music and captions (10) | null | I heard nothing |
| Platform composition and readability (10) | 7.0 | safe layout; small notes, the credits and some insets fail on a phone |

The marked dimensions give 50 of their 65 points. Even with 10 in both unmarked ones the total would be **85, under the contract's 90**, and visual (75 %) and platform (70 %) are under the 80 % floor. These are one reviewer's judgements from stills and strips.

## What to change, in order of score gained per effort (no paid cost)

1. **One type-size pass:** restore the shot 7 note (V01), set one brighter minimum size for every source and schematic note, and check at 390 px (N12). Largest lift to platform for least work.
2. **One layout and cue pass on the vector specs:** V02 to V09.
3. **Restyle the diagram objects in the globes' lighting**, inside what the contract asks: shaded bus, car, rock and figure; a softly lit plain Moon disc and belt disc (keep the passenger dot and unlabelled bands). Most work, and the main way past 7.5 on visual.
4. **Records:** replace or clear the cloud-estimate layer (R-E2), date the blank row (R-E1), re-pin thumbnails and description to this sha (D20).
5. **Sound, if a remix is made:** close the 2 s gap (D06) and export the stems (N13); the audio checks then need re-running.

After the last picture change the matched-reference rows and a model video review of the exact final file are still needed. That review is a paid call under its own authority and is not part of the list above. No mark here covers how the film sounds.
