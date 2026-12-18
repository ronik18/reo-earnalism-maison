# Independent review: shot 64, final build on finished MV-3 footage, 18 December 2026

Status: an independent reviewer's reading of the maker's state in
`production/audiovisual/earth-stops/media/composite-moving-shot64-final/`. The reviewer made none of it and fixed
nothing. A clip verdict accepts no shot, no scene, no reference row and no film. Sound, sync by ear, pacing and a
person's real-time viewing were not assessed and are still owed.

## Verdicts

| Item | Verdict |
|---|---|
| Shot 64 as a clip | **SEND BACK** (one Medium finding, R64-01; the rest Low) |
| R-ref-R04, attribute 'movement' (and 'consistent cloud morphology' in motion), on this finished footage | **COMPARABLE** |
| Temporal defects over all 196 frames | none found (no flicker, crawl, join step, banding or encode damage) |

## Material (verified)

- `shot-64.mov` sha256 592ac2881ff5539f921ce8572033569a5b7a1a382d2d1513c8af1192d9ae3324, 196 frames (timing v5: 196), ProRes 422 HQ, yuv422p10le, 1920x1080, 24 fps, bt709 tv.
- Spec `docs/media-studio/render/composite/shots/shot-64.json` sha256 2aa13d24...6aa04, as the manifest records.
- Inputs MV-3 224-419: every input PNG read from the stored tars (`mv-3-frames-0217-0270`, `-0271-0313`, `-0314-0324`, `-0325-0378`, `-0379-0430`) and hashed; all 196 match the frame records and the tar manifests. Consecutive, distinct, no repeat or drop.
- The tar manifests still read `accepted: false`, status HOLD_TIMING_AND_INDEPENDENT_ADMISSION ("conditional production admission only; frames30/150 and temporal24 review remain pending"). "Admitted for MV-3" is therefore a conditional production admission, not an acceptance.
- Code: the manifest records `moving.py` 441aeca8...c3a, which differs from the revision that built shots 01, 37 and 59 (0585406f...c67b). For information; the bytes reviewed are the bytes stored.

## Method

- Every frame decoded (bt709 limited to full, 8-bit RGB).
- Each frame's plate rebuilt from its tar PNG with that frame's own window box (the push changes it on every frame), using Lanczos, and differenced against the decode away from overlays.
- Overlay arrival and departure timed per frame in fixed boxes.
- Clearances measured to the rebuilt plate's planet at luma 3 and 18.
- The disc's reach to the frame edges measured on every frame.
- Rotation measured by template matching at five points (lags 1 and 4), and per frame at the centre with a smooth trend removed.
- The batch join checked on the source PNGs 372-385 themselves and on the finished frames around it.
- Frames watched in runs: frames 151-158 as native crops (clouds, limb, and dark sky at 8x gain).
- Text read at 1920 and at 390 px wide.

## Measured

| Measure | Value |
|---|---|
| Encode difference away from overlays: max / mean / worst-frame p99.9 (8-bit) | 18 / 0.304 / 10 (maker: 18 / 0.296 / 6); worst points on a bright moving cloud feature near x 1060-1310, y 490-530 |
| Luma, 10-bit, every frame | 62-888 (min 62 on all 196 frames: sky 2 codes under nominal black, invisible, within 20-984; maker's 62 confirmed) |
| Push | window zoom 1.0800 at frame 0 to 1.0000 at frame 195, centred (1280, 720) throughout; eased in and out (scale change per frame 0.0005 per cent at the ends, 0.062 per cent at most mid-shot; no jerk) |
| Turn at the disc centre | 2.68 px/frame at frame 0 falling smoothly to 2.52 at frame 195 as the push widens the view; residual about a smooth trend sd 0.007 px, largest 0.027 px |
| Turn elsewhere | 2.00 (y 300), 2.67 (y 800), 2.45 and 2.32 px/frame left and right of centre, with the small vertical drift of a tilted sphere; lag-1 match correlation at least 0.982 everywhere |
| Frame-to-frame mean difference | 3.39-3.99, smooth; largest step of mean luma 0.39 (frame 112, text fading out) |
| Planet fill | geometric frame fill about 44 per cent at frame 0, 37.7 per cent at frame 195 |

### Batch join (input 378 to 379, clip frame 154 to 155)

- On the source PNGs, mean RGB moves by 0.004-0.011 per frame on both sides of the join, with no step at the join itself.
- Source shift is 3.259 then 3.260 px per frame (at 2560), match correlation 0.9991 on both sides, and the frame-to-frame |dY| is 3.373 on both sides.
- On the finished frames, the turn residual around the join (frames 150-160) stays within ±0.016 px.
- The join cannot be seen.

### Temporal checks

- Frames 151-158, watched in sequence at native size: the cloud shapes keep their form and move together; the limb and the blue rim are steady; the dark sky at 8x gain is clean black, with no banding, blocks or ringing.
- No flicker or crawl on any measure.

## Timing and text (timing v5 words, seconds into the shot)

| Element | First ink | Full | Leaves | Word |
|---|---|---|---|---|
| 'braking ends' (x 1542-1805, y 297-338) | frame 44, 1.83 s | frame 53, 2.21 s | fades 110-114 (4.58-4.75 s) | 'end' 1.963 |
| 'when a day / matches a / lengthened / month' (four lines under it, to y 532) | frame 77, 3.21 s | frame 86, 3.58 s | fades 110-114 (4.58-4.75 s) | 'matched' 3.323 |
| panel 'not at a / standstill' (x 1590-1824, y 379-501) | frame 115, 4.79 s | frame 124, 5.17 s | stays to the last frame | 'not' 4.923 |
| credit unit 'rendered from / satellite data, / not a live view / or a photograph' at x 112-438, y 696-887 | frame 0 | frame 0 | identical on all 196 frames | - |
| 'Today' tag | frame 0 | - | to the end | - |

- **Arrivals:** 1.83 s, 3.21 s and 4.79 s. Every gap exceeds 0.4 s, and each element is full 0.25 s after its word.
- **Narration:** "Left alone, that braking would end only when a day matched a lengthened month, not at a standstill." It is spoken 0.20-6.17 s, followed by about 2.0 s of silent hold over the turning Earth.
- **Clearances to the visible planet, on every frame checked:**
  - text block 82.1 px at worst (frame 47);
  - panel 118.6 px;
  - credit unit 51.9 px (frame 0).

  All exceed 24 px. The maker's statement that text is at least 24 px from the disc holds.
- **Legibility:**
  - Right-hand lines at 1920: ascender to baseline about 32 px (6.5 px at 390), x-height about 24 px (about 5 px at 390, as every credit in the film).
  - The panel lines are the same size.
  - All of it is legible at 390 px wide, small but clear.
- **Truthfulness:** the credit says the picture is rendered from satellite data and is not a live view or a photograph, word for word, on every frame. Nothing presents the render as a photograph or a live view.

### Densest stretch (frames 78-113, 3.25-4.71 s)

- On screen, the tag not counted:
  - the credit unit (one item, exception a);
  - 'braking ends' (one baseline);
  - the four baselines of 'when a day / matches a / lengthened / month'.
- That is 6 items and 21 words with the tag, which confirms the maker's six rows.
- R7's limit is five, and no written exception covers a four-baseline statement (exception b is for exactly two). The maker has declared it as awaiting root's ruling.
- To the eye the stretch is not crowded: the right-hand five lines read as one right-aligned sentence in an empty margin. But that sentence is up at full strength for only 1.0 s; see R64-01.

## Findings

| Id | Severity | Frames | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R64-01 | Medium | 86-114 (3.58-4.75 s) | The contract's required text 'braking ends when a day matches a lengthened month' (es15 must_show a) is complete on screen at full strength for only 1.0 s: the last four lines are full from frame 86 (3.58 s) to frame 110 (4.58 s), counting the entry fade 1.37 s, then fade out by frame 114 (4.75 s). The look rule `rules.py` READ_S asks that every required fact be fully visible for at least 1.5 s. The words leave while "month" is still being spoken (4.20-4.88 s), so the text disappears under its own last word. They make room for the panel, which takes the same place (y 379-501 overlaps the block's y 349-532). This 1.0 s stretch is also the one at six items (R7 limit five, declared, awaiting root's ruling). The text reads as a chopped column of 2-3 words a line ('when a day / matches a / lengthened / month'), with an article left at a line end. | Set 'when a day matches / a lengthened month' as two lines (exception b), higher in the right margin, where the disc leaves room. At frame 80 the disc's right edge is at x 1278 at y 120 and x 1393 at y 240, against x 1462 at y 380, so a two-line block about 250 px wide fits above y 260 with 24 px and more. Then keep 'braking ends' and the two lines on screen at least until 5.08 s (1.5 s after full), or through the shot, and bring the panel in below them at 'not'. Items stay at 4 or fewer and R7 needs no exception. Root rules on the declared R7 exception if the build is kept. |
| R64-02 | Low | 0-16 (0-0.7 s) | At the opening the planet's halo (luma 18 or more) reaches the top and bottom rows of the frame: 0 px margin to frame 9, 1 px to frame 22, 4 px by frame 40, 37-40 px at the end. For about half a second after the cut from shot 63, the globe is cropped by the frame edges at top and bottom. The plan asks for a disc of 99 per cent of the height at the 1.08 crop; the lit limb fits, but the halo does not. | Start the push at about 1.07, or accept the plan's framing by ruling. |
| R64-03 | Low | 115-195 | 'not at a standstill' is on screen 3.38 s from its first ink, but 3.00 s exactly at full strength (frames 124-195). es15 must_show b ("at least 3 s before the end card") is met, with no margin at full strength: a one-frame trim of the tail at assembly would put the full-strength time under 3 s. | Keep the master's tail exact; or bring the panel in at the start of its word's fade-in window. |
| R64-04 | Low (principal's ruling) | 0-195 | The globe turns at about 1,400 times real speed with no time-lapse line and no 'cloud map held fixed' line (as R61-01 and R37-04), on the film's last picture and through its silent hold. The plan's text at line 188 says "the on-screen label says so", but the label is planned for shots 01, 07 and 59 only. | Record that 64 needs none, or add the line to the unit. |
| R64-05 | Low (provenance) | - | The manifest's `moving.py` (441aeca8...) is not the revision that built 01, 37 and 59, and the MV-3 batches are under conditional admission only (HOLD_TIMING_AND_INDEPENDENT_ADMISSION). | Record the final code revision for the film's moving shots, and carry the MV-3 admission state into the master's evidence. |

## Contract v4 rows (es15, shot 64)

| Row | Verdict |
|---|---|
| must_show a: "Today's Earth turning with a slow pull-back, and the text 'braking ends when a day matches a lengthened month' then 'not at a standstill', staying through the silent closing hold" | Turning and pull-back MET (measured); text present word for word and in order, and 'not at a standstill' stays through the hold MET; the first text's reading time FAILS the lane's 1.5 s rule (R64-01) |
| must_show b: the Earth still moving under the final sentence and through the closing hold, with 'not at a standstill' on screen for at least 3 s before the end card | MET (moving on every frame; 3.38 s on screen, 3.00 s at full; R64-03) |
| must_show d: the corner tag 'Today' on shot 64 | MET |
| must_not_show: a frozen Earth or a still image under the final sentence | MET (the turn is steady on all 196 frames) |
| must_not_show: a stopped or end-state Earth as the final picture | MET (frame 195 turns at 2.52 px/frame) |
| must_not_show: NASA insignia or wording implying endorsement | MET (none on screen) |
| must_not_show: any generative shot | MET (MV-3 render from the recorded inputs) |
| must_not_show: a wrong corner tag | MET |
| must_show c (end card) and the end card's must_not_show | NOT ASSESSED (shot 65) |
| R-B1 rotation west to east | MET (surface moves to screen-right); flattening INSUFFICIENT EVIDENCE on frames, as before |
| R-D4 planet fills at least a third, overlays under half | MET (about 44 to 38 per cent; text in the margins) |

## R-ref-R04, attribute 'movement' (procedure of `skills/earnalism-audiovisual/references/reference-comparison.md`)

Judged only on moving footage: all 196 finished frames, watched in runs and measured; nothing is inferred from a still.

**Reference.** The owner's reference R04 (image id R04 of the private pack; its moving source is identified by sha256 6d736414...). It is cited by id and hash only, and nothing of it is described here beyond the attribute.

**What the attribute covers here.** Whether the clouds move as a coherent layer:
- steady, smooth and continuous;
- shapes consistent from frame to frame, with no swimming, popping or teleporting;
- no stutter or frame-pair jump;
- read as a planet turning.

**Shared limitation.** Weather evolution and advection cannot be compared. The film's cloud map is held fixed by design, and on the reference's moving source the cloud layer is likewise fixed to the globe as it turns. Evolution is absent on both sides and is not counted either way.

**Findings on this footage.**
- The cloud and surface turn together at a steady rate (2.68 to 2.52 px/frame at the centre, following the push).
- After removing the smooth trend the residual is 0.007 px.
- Match correlation between consecutive frames is at least 0.982, and cloud shapes hold across every run watched.
- The batch join cannot be found, and the limb is stable.
- The motion is a smooth time-lapse turn under a slow, eased pull-back.

**Against the reference.** On the reference's moving source the globe drifts much more slowly. Its relative steadiness is lower than the film's, though still steady, and its consecutive-frame coherence is similar.

**Verdict: COMPARABLE.** Not EXCEEDS: the two speeds differ by design, and perceived smoothness at playback cannot be measured from decoded frames.

**What decoding and measuring cannot establish:**
- perceived judder of a 2.5 px/frame turn at 24 fps on real displays;
- how the turn and the push feel together;
- whether the motion supports the closing line emotionally.

A person's played viewing at delivery size, on a large screen and a phone, is still owed. The row's overall movement verdict is the lowest over every hosting shot: 37, 59, 61 and 64 are now judged COMPARABLE on moving footage.

## Not assessed

- Sound, narration sync by ear, pacing and the silent hold as heard.
- Real-time playback.
- The cut 63 to 64 and the cut 64 to 65 (the end card).
- The end card itself.
- Flattening measured on frames.
- Rights and clearance.
- The MV-3 admission conditions (frames 30/150 and temporal24), which belong to the host admission, not to this clip.

## Doubts (most important first)

1. R64-01 assumes the lane's 1.5 s reading rule applies to text that echoes the spoken words. If root rules that spoken text needs less reading time, R64-01 drops to Low, and only the declared R7 exception remains for root.
2. The R04 movement verdict rests on the reading that the reference's cloud layer is fixed to its globe. If it were judged to show evolving weather, movement would be BELOW, because the film's clouds cannot move against the ground.
3. The opening tangency (R64-02) is measured on the halo at luma 18 or more. Whether it reads as cropping at speed, straight after a diagram, is a viewing judgement.
4. My encode p99.9 (10) is above the maker's (6). By location it sits on fading text edges and a bright moving cloud feature, not on the plate.
