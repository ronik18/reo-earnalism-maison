# Earth flagship: whole-film adversarial review of the v11 baseline (24 December 2026)

**Candidate:** `production/audiovisual/earth-stops/master-v15/media/private-master-v15.mp4`,
sha256 `4f2313eebf14c6ec5074336f15e5308b31d1d91d8405d8769e3ab49caec6a4aa` (checked). The file name says v15; it is the new cut.
13,323 frames, 24 fps, 555.125 s, 1920x1080. **Contract:** `prove/contract-v11.json` (row R-G1: this is the adversarial review of v1).

**Reviewer:** an AI reviewer that made no part of the film. It did judge some of these clips earlier; here they were judged again in the cut.
**I have heard nothing and watched nothing at normal speed.** This is not acceptance, a rights clearance or a release decision. No paid call was made.

## What was inspected, and by what

| Area | Method |
|---|---|
| Picture | all 13,323 frames decoded and difference-measured; a contact frame every 0.5 s; every cut as a before/after pair; consecutive-frame strips in moving shots; full-size checkpoints; a 390 px sheet of the dense frames |
| Captions | muxed track extracted: equal to `captions/earth-stops-v7.6.en.srt` cue for cue (140/140) |
| Caption timing | audio energy onsets on the narration master (+14.9 ms offset): 126 cues that follow a pause, none over 200 ms. The other 14 rest on the alignment's word times only |
| Sound, measured | `ebur128`; the levelled narration stem rebuilt with the film's own rider code |
| Sound, transcribed | local faster-whisper `base.en` on the master (public model, run offline). Extra or missing words it reported were re-run in short windows and did not reproduce |
| Sound, existing model review | the validated Gemini audio review of the V15 sound (`sound/gemini-review/v15/results/es-v15-audio-01`, 9 of 9 yes). I matched its audio to this master: same length, lag 0, one constant gain, only MP3-sized residual, and the same caption text. I did not run it |

## Result in short

- **No critical picture defect found.** No black frame, flicker, duplicate or dropped step in the Earth shots, or watermark over text.
- **Not releasable and not near 95.** On my marks the contract's own pass line (90) cannot be reached even if every unscored dimension were 10.
- **Contract rows:** 26 PASS, 5 FAIL (R-A2, R-C1, R-E1, R-E2, R-E3), 12 NOT TESTABLE BY ME, of 43.

## 1. Defect list

Times are master time. Severity: none critical.

| ID | Time (frames) | Severity | Modality | What is wrong | Free fix |
|---|---|---|---|---|---|
| D01 | whole release | high | rights record | rights rows on HOLD: 64 of 85 say `commercial_use: unverified`; use outside the United States is open on the NASA-host rows | close with recorded evidence; what needs a legal opinion stays held |
| D02 | whole picture | high | release gate | X-C7: no model video review of this sha. The one on file is of master `0db88f85`; shots 23, 34, 37, 56 and the end sequence have changed since | one review of the final master, if the principal holds it allowed under the no-spend direction |
| D03 | 0:37.5-0:48.2, 1:07.4-1:15.1, 4:35.9-4:44.6, 7:26.9-7:41.8 (900-1157, 1618-1802, 6622-6829, 10725-11082) | medium | picture craft | flat cartoon schematics (bus and cube, car and rock, striped ball, core panel), far below the globe renders beside them; hard cuts between the two styles | redraw with the globe renders' light, depth and palette; soften the style jumps |
| D04 | about 0:24-0:27 (from frame 579; seen at 600) | medium | picture | "Three cases" over three empty outline circles; reads as unloaded placeholders | show the three globes dimmed from the first frame, then light each |
| D05 | shots 1-4, about 0:00-0:33 (e.g. frame 790) | medium | picture, science | the "east" arrows slant about 20-25 degrees below the latitude line and read as south-east | draw them along the local latitude, as the later shots do |
| D06 | 8:46.6-8:48.7 (12638-12689) | medium | sound (measured) | 2.06 s of near silence (about -87 dBFS) before the end-card music | carry the bed's tail or start the end music earlier |
| D07 | 3:53.8-4:09.6 (5611-5991; seen at 5890) | medium | on-screen text | "-178 C" and "+117 C" without the degree sign | write °C and re-render the shot |
| D08 | 6:57.3-7:23.1 (10014-10633) | medium | composition | about 10 s of text alone on flat black (shot 52); before it the globe is cut by the left frame edge (shot 51) | add the picture the words describe; recentre the globe |
| D09 | 0:53.3 (1278-1383); 7:27.8 (10747-11082) | low | watermark | the emblem vanishes and returns mid-shot. At shot 7 the time-lapse box justifies it; at shot 54 only a panel corner touches its box | move shot 54's panel down about 20 px and keep the emblem on |
| D10 | 7:36-7:41 (shot 54) | low-medium | phone legibility | "air", "sea", "core" are about 4-5 px capitals at 390 px wide | set at the look-spec label size |
| D11 | 8:48.6-9:15.1 (12687-end) | low-medium | phone legibility | credits in thin small serif over a globe collage; the "next film" sub-line is unreadable at 390 px | plain dark backing, heavier weight, larger sub-line |
| D12 | 5:45-5:46 (near 8290) | low-medium | composition | a dim blue ring band passes behind and through the heading "The sea and the Moon" | move the ring or heading |
| D13 | 3:25.4-3:28.5 and 7:50.8-7:57.4 (4930-5004, 11299-11457) | low | on-screen text, R-A2 | "400 km above 5 N": no degree sign, and neither number has a register row | write 5° N; add the register note |
| D14 | 4:29.4-4:35.9 (6466-6621) | low | picture | hard brushed streaks in the thin cloud along the limb band (the composite's own); soft blue limb band. The line through the words is gone | none without altering the composite; record it |
| D15 | 8:05.5-8:18.3 (11653-11958) | low | chart | tag "In 2015" stays while 2020-2025 bars show; the bars below zero have no scale | drop the tag when they enter; add a negative tick |
| D16 | 1:31.4-1:38.3 (2194-2359) | low | on-screen text | "per cent" and "percent" on the same screen | use one |
| D17 | about 1:42.4 (2457); 3:50 (5520-5557) | low | motion | text boxes widen or appear in one step | a few frames of ease |
| D18 | 3:38.5-3:42.3, 4:55-4:59, 5:47, 6:19.7-6:32.4 | low | composition | Sun-arrow icon crowds the composite note; a leader line runs close to "schematic, not to scale"; long "far side" leaders cross the globe; an odd wedge glyph before "exaggerated" | nudge each |
| D19 | about 6:55.5-6:57 (to 10013) | low | on-screen text | "hovering" is struck through. It reads as deliberate; a line through words was asked off shot 34 | replace the word rather than strike it, if that taste applies here too |
| D20 | release pack | medium | package | `release/media/thumbnails.json` hashes differ from all the image files beside it and name an older master; description v7 is written for V15 | regenerate the record and re-pin the pack to this sha |
| D21 | records | low | evidence | `derived-night-soft-v15` has no date; the altered-content decision is logged without the policy text read | add both |

## 2. Contract rows

"PASS (record)" means I checked that the evidence on file exists, binds to this content and says so; I did not redo it.

| Row | Verdict | Evidence in one line |
|---|---|---|
| R-ref-R01 | NOT TESTABLE BY ME | needs a matched view I did not build; the record on the identical host clips (`reference-check-0db88f85`) says COMPARABLE, by reprojection |
| R-ref-R02 | PASS | shots 23, 56 against reference `70c84755...`: COMPARABLE, sunrise and layering only narrowly; at the 20 degree framing; not watched |
| R-ref-R03 | PASS | shot 24 against `b39d04f3...`: COMPARABLE; upper blue glow thinner than the reference, inset covers part of it |
| R-ref-R04 | PASS | shots 31, 34, 37, 59, 61, 64 against `54384f0a...`: COMPARABLE, narrowly; movement from consecutive frames (no repeated or jumping step), not watched |
| R-ref-R05 | NOT TESTABLE BY ME | matched view not built; record on identical clips: COMPARABLE, narrowly, with far fewer faint lights than the reference |
| R-ref-R06 | NOT TESTABLE BY ME | matched view not built; record on identical clips: COMPARABLE |
| R-CLASSES | NOT TESTABLE BY ME | checker passes (53 factual, no class X); I did not re-judge sentence classes against sources |
| R-A1 | PASS | `check-script-v7.7.py`: no problems; every cited F and P id has an opened row |
| R-A2 | FAIL | "400 km above 5 N" is on screen and has no register row (not an exhaustive audit of other numbers) |
| R-A3 | NOT TESTABLE BY ME | sources not re-read; exceptions for S20, S64 and the earlier ones are recorded as approved |
| R-A4 | PASS | the three cases are tagged on screen and named in speech; no mixing sentence found |
| R-A5 | PASS | each sentence of the weather and magnetic-field passages carries or sits beside a limit |
| R-A6 | PASS | none of the unsupported popular claims is asserted in the captions |
| R-A7 | PASS (record) | independent read of script v7.7: no unsupported claim, no high finding |
| R-B1 | NOT TESTABLE BY ME | a 0.3 % flattening cannot be measured reliably on these partly lit discs |
| R-B2 | PASS | no stopped-Earth map; cross-sections labelled "schematic, not to scale"; map datasets have licence entries |
| R-B3 | NOT TESTABLE BY ME | axes and units seen; values not diffed against the chart data files (see D15) |
| R-B4 | PASS | no westward air or water found in sampled and consecutive frames; slant noted in D05 |
| R-B5 | PASS | no generative shot in the edit list |
| R-B6 | PASS | same |
| R-C1 | FAIL | strict tool figure above 3 %: mine 5.55 % (`base.en`), film team 3.36 % (`small.en`). Written-form mapped: 2.99 % and 1.02 %. It is a number-spelling effect, but the row's procedure is the strict one |
| R-C2 | PASS | -14.1 LUFS, true peak -1.9 dBTP, narration-only short-term minimum -16.8 LUFS |
| R-C3 | PASS | music and effects at least 12.9 LU below narration (median 14.4) over 4,816 speech windows |
| R-C4 | PASS | validated model pronunciation check (one control) on this sound, and my transcript matches the listed numbers and names; accent and stress judged by nobody |
| R-D1 | PASS | longest still run 2.50 s |
| R-D2 | PASS | question and 1,674 km/h stake within 15 s |
| R-D3 | PASS | 9:15.1 |
| R-D4 | PASS | 36.1 % by my frame count (35.4 % whole shots); thin margin that rests on shots 23, 56 and 37 counting; shot 45 not counted |
| R-D5 | PASS | no flicker, morph or popping render found; text-box steps in D17 are low |
| R-E1 | FAIL | one asset used in this master has no date |
| R-E2 | FAIL | dataset rows still `commercial_use: unverified` |
| R-E3 | FAIL | decision logged (label ON) but not "with the policy text read" |
| R-E4 | NOT TESTABLE BY ME | publication gate, outside the production verdict |
| R-E5 | PASS | no agency named as owner of a figure in captions or frames outside credits and the 24/34 captions |
| R-E6 | PASS | source line about 9 s, cap about 3.1 %; description reference complete; rows F-19.2, F-19.3, F-34 unchanged |
| R-E7 | NOT TESTABLE BY ME | caption word for word, 6.3 px at 390, stopped-Earth labels inside the inset, a viewer would not take it for a stopped Earth; lossless pixel identity not tested; rights clause held |
| R-E8 | NOT TESTABLE BY ME | caption, "Today" tag and inset correct, not mistakable for a stopped Earth; pixel identity not tested; the changed shot has had no model video review |
| R-F1 | PASS | captions equal the narration; timing as above; validated word check (w1) on this sound and this text answered yes (record) |
| R-F2 | NOT TESTABLE BY ME | principal's review, none on record. My note: title and thumbnail 1 look truthful |
| R-F3 | PASS | listed sources are opened rows; illustrative parts are stated |
| R-F4 | PASS | 1920x1080 H.264 and AAC, `moov` before `mdat` |
| R-G1 | NOT TESTABLE BY ME | v1 registered by sha256 with cumulative spend and matching manifest hashes; the row closes only after defects are entered, corrected and retested |
| R-G2 | PASS (record) | each comparison on file and here carries one class with its evidence |

### Gates

| Gate | Verdict | Evidence |
|---|---|---|
| fact | FAIL | R-A2 open |
| rights | FAIL | R-E1, R-E2 open; release check says HOLD |
| pixels | NOT TESTABLE BY ME | no lossless composite rebuilt |
| defects | NOT TESTABLE BY ME | no critical picture or measured-sound defect; sound unheard by me |
| inspected | NOT TESTABLE BY ME | frames and measurements only; no model video review of this sha |
| regression | NOT TESTABLE BY ME | tests not run |
| human | NOT TESTABLE BY ME | owner's decision |
| c1 | FAIL | rights ledger not clear |
| c2 | NOT TESTABLE BY ME | source fidelity not re-read |
| c3 | PASS | no patch, halo, seam, ghost or jitter seen; shots 24 and 34 are approved stills with a crop move |
| c4 | NOT TESTABLE BY ME | no repair or mask audit |
| c5 | NOT TESTABLE BY ME | this master's sound has a model review with no finding; the other output composition is not covered |
| c6 | NOT TESTABLE BY ME | not audited |
| c7 | NOT TESTABLE BY ME | release gate, owner |

### Rejection criteria (FAIL = the criterion is not satisfied)

| Criterion | Verdict | Criterion | Verdict |
|---|---|---|---|
| X-C1 ledger and rights | FAIL (D01) | X-EF-H1 claim ledger | NOT TESTABLE BY ME |
| X-C2 canon and fidelity | NOT TESTABLE BY ME | X-EF-H2 geometry stable | PASS (D05 noted) |
| X-C3 visual craft | PASS (as gate c3) | X-EF-H3 patches, flicker | PASS |
| X-C4 repair and freeze | NOT TESTABLE BY ME | X-EF-H4 lossless repair | NOT TESTABLE BY ME |
| X-C5 audio and captions | NOT TESTABLE BY ME (as gate c5) | X-EF-H5 heals | NOT TESTABLE BY ME |
| X-C6 financial and security | NOT TESTABLE BY ME | X-EF-H6 provenance cleared | FAIL (D01) |
| X-C7 release | FAIL (D02; rights and platform checks open) | X-EF-H7 footage and audio end to end | NOT TESTABLE BY ME |
| X-FS-1 no class X sentence | PASS | X-FS-2 no stopped-Earth map | PASS |

## 3. Scorecard (0-10, only what I inspected)

| Dimension (weight) | Mark | Basis |
|---|---|---|
| Domain and source accuracy (25) | null | sources not re-read |
| Visual fidelity and craft (20) | 7.5 | globe renders and limb shots good; diagram shots flat and uneven |
| Motion, camera and continuity (20) | 8.0 | decoded frames only: smooth and clean; hard style cuts and long holds |
| Storytelling, learning, emotion (15) | 8.0 | structure and clarity from frames and transcript; emotion not judged |
| Voice, music and captions (10) | null | I heard nothing |
| Platform composition and readability (10) | 7.5 | safe layout; several labels and the end card weak on a phone |

No total can be honestly stated. The scored dimensions give 50.5 of their 65 points, so **the most this master could total with 10 in both
unscored ones is 85.5**, under the contract's 90; visual and composition are also under the 80 % dimension floor.

## 4. What would have to change to earn 95 or more

Fixing typos will not do it. A 95 needs about 9.5 in every dimension.

1. **Redo the diagrams to the standard of the globe shots.** Diagram shots are about 43 % of the runtime (239 s). This is the main gap, and a
   real re-render, not a touch-up: one visual language, depth and light, no clip-art, no text-only or empty-ring stretches, joins that carry
   the eye from photo-real to schematic.
2. **Clear the free defects** (D04-D19): arrows, degree signs, emblem continuity, the silent 2 s, phone-size labels and credits.
3. **Close the records** (R-A2, R-E1, R-E3, D20) and the rights holds (R-E2, D01). Some rights questions need evidence that rendering cannot supply.
4. **Get the missing evidence:** a model video review of the exact final sha; matched-view rows re-run on that sha; lossless pixel-identity for 24 and 34.
5. **Sound.** The validated model checks cover words, pronunciation, artefacts, pauses and completeness. Delivery, emotion and mix balance are
   judged by nobody. Where a 95 is required from a scorecard with the sound heard and the picture watched, nobody in this pipeline can supply
   it today; that is a blocker to report, not to score around.

At most three revisions remain after v1, none with a new paid call.
