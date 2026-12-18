# Independent review, round 2: moving-plate shots 37, 01 and 59 (re-checks) and shot 61 (first review), 18 December 2026

Status: an independent reviewer's reading of the maker's states in
`production/audiovisual/earth-stops/media/composite-moving3/`. Same role and rules as the first round
(`docs/media-studio/render/composite/evidence/review-moving1-20261218.md`): the reviewer judges and fixes nothing. A clip
verdict accepts no shot, no scene, no reference row and no film. Sound, sync by ear, pacing and a person's real-time
viewing were not assessed and are still owed.

Earlier builds compared against: `composite-moving1/` (the builds of the first round, on disk, hashes as in the first
review). No `composite-moving2/` folder is on disk, so the comparison is round 1 against round 3 directly.

## Material (verified)

| Clip | sha256 | Frames | Inputs | Inputs vs records and source manifests |
|---|---|---|---|---|
| shot-37.mov | 9b0e500c...94ea3 | 140 | MV-3 70-209 | 140 of 140 match; consecutive, distinct |
| shot-01.mov | 8a018dcb...0b2 | 251 | MV-1 1-251 | 251 of 251 match (`moving-mv1-run1/MV-1-MANIFEST.json`); consecutive, distinct |
| shot-59.mov | 7bc5ebfd...2d3 | 69 | MV-3 1-69 | 69 of 69 match; consecutive, distinct |
| shot-61.mov | 1abdb668...545d | 154 | MV-3 70-223 | 154 of 154 match (MV-3 tar manifests); consecutive, distinct |

Every input PNG was read from the stored tar and hashed; each matches its frame record and the tar manifest. No
repeated or dropped input. Frame counts equal timing v5 (140, 251, 69, 154). All four: ProRes 422 HQ, yuv422p10le,
1920x1080, 24 fps, bt709 tv. Luma on every frame of all four: 62 to 888 (10-bit); sky 2 codes under nominal black,
invisible, inside 20-984.

Code provenance: shots 01, 37 and 59 record `moving.py` sha256 0585406f...c67b, the final file on disk. Shot 61 records
`moving.py` 105a9a6e...6d89 (git head ceb81f13), an earlier revision (finding R61-02).

## Method

Every frame of each new clip decoded (ffmpeg, bt709 limited to full, 8-bit RGB) and, for 37, 01 and 59, the round-1 build
decoded alongside it. Per frame: the plate rebuilt from the tar PNG with the manifest's window box (Lanczos) and
differenced against the decode away from overlays; the new build differenced against the old one, with every region
where they differ by more than 8 levels (20 px or more) located and timed. Clearances measured as the distance from
each overlay group to the plate's planet mask (rebuilt plate luma at least 3, and at least 18, 8-bit). Shot 61's marks
tracked by weighted centroid on all 154 frames. Rotation by template matching at five points per clip, lags 1, 4 and 24.
Frames looked at at 1920 and at 390 px wide; shot 38's stored clip (`diagram-clips-fix5/shot-38-finished.mp4`, 30f32963...,
the build `assembly/source-rulings.json` names) decoded at frames 0-72.

| Measure | 37 | 01 | 59 | 61 |
|---|---|---|---|---|
| Encode difference away from overlays: max / mean / worst-frame p99.9 (8-bit) | 27 / 0.341 / 11 | 24 / 0.195 / 10 | 19 / 0.317 / 8 | 27 / 0.301 / 8 |
| Maker's figures | 27 / 0.321 / 7 | 15 / 0.188 / 5 | 19 / 0.305 / 7 | 27 / 0.295 / 7 |

The worst points are on the same bright moving inland-water feature as in round 1 (about x 1290-1320, y 235-250 on 37
and 61), and on 01 at the soft edges of fading overlays that my mask misses (as in round 1). No block pattern, flash or
flicker; no frame-pair jump.

## Shot 37: ACCEPT AS A CLIP (Low items and principal rulings only; a person's real-time viewing still owed)

What changed against the round-1 build (located on every frame): the 'magnetic field' leader end only (x 491-552,
y 233-244, frames 15-139); the spin arrow (a dark keyline added, frames 55-139); the inset and its panel (frames 95-139).
Nothing else differs: the required sentence, the credit unit, the tag and the label text are identical on all 140
frames, so the item count (4 at the densest frame) and words (34) are unchanged.

First-round findings:

| Finding | State | Evidence |
|---|---|---|
| R37-01 inset contradicts shot 38 across the cut | CLOSED | the inset now shows a textured red-orange mantle, a brown, unfilled outer core and a cream inner core, the palette, texture and state of shot 38's frame 0; at the cut the same picture reads as enlarged (inset about 245 px wide at right to a centred disc about 580 px), with the same words 'schematic, not to scale' moving from a panel under the inset to plain text bottom centre, and the ground changing from black sky to the diagram's navy. One state, one picture, a cut to a closer view. Shot 38 then labels 'liquid iron' on the outer core. The narration's 'molten iron and nickel' (4.05 s) is spoken over an unfilled outer core; root ruled that this stands, and nothing on screen contradicts the words |
| R37-02 leader ends in empty sky | CLOSED | the dot now ends at x 550, y 238 on every frame; along y 226-250 the sky is 0 up to x 552-556, the planet's halo starts at x 556-560 and the lit ground (luma 18) at x 568-576. The leader stops 6-10 px short of the visible halo (1-2 px at 390 px wide), so it reads as touching the limb. Round 1 it stopped 53 px short |
| R37-03 crop not the plan's upper-left crop | STANDS, accepted by root | it does not hurt the picture of 37 itself (planet 40 per cent of the frame, clean margins). It now matters slightly more because shot 61 shows the same MV-3 frames 70-209 at almost the same framing (see Cuts) |
| R37-04 no time-lapse disclosure on screen | STANDS, principal's ruling | unchanged |
| R37-05 spin arrow hard to see at 390 | CLOSED | a dark keyline now separates the arrow from the bright cloud; clearly visible at 390 px wide |

New findings: none.

R04 movement on 37 (measured on the moving footage, frames 0-139): the surface moves to screen-right at 2.56 px/frame at
the disc centre (sd 0.017 at lag 1, 0.009 at lag 4), 2.10 px/frame at latitude about 20 degrees north (y 350) and
2.69 px/frame at about 20 degrees south (y 800); off-centre points carry the small vertical drift expected for a tilted,
turning sphere (dy +0.28 and -0.33 px/frame at x 771 and 1171). Lag-1 match correlation at least 0.977 at every point (no
swimming or boiling texture); no frame-pair jump; frame-to-frame mean difference 3.24-3.65, smooth. The disc is fully lit in
MV-3, so there is no terminator; the limb is stable. Verdict: **COMPARABLE**.

## Shot 01: ACCEPT AS A CLIP (Low items and principal readings only; a person's real-time viewing still owed)

What changed against the round-1 build: the title cross-over (frames 65-66 only); the hyphen of the time-lapse label
(frames 142-201, x 1299-1415, y 71-105); the arrival of 'air moves with you' (frames 165-198; identical to the old build
from frame 199 on). Nothing else differs; frames 0-64, 67-141 and 202-250 are identical apart from the label's hyphen.

First-round findings:

| Finding | State | Evidence |
|---|---|---|
| R01-01 'air moves with you' on the wrong 'calm' | CLOSED | text box x 110-430, y 595-635, peak 8-bit level per frame: 0 at frame 163, 4 at 164, 18 at 165 (6.875 s), 240 (full) at 173 (7.21 s). Timing v5: 'Calm' 6.96-7.28 s, 'air' 7.36-7.68 s. The tag is complete before 'air' is spoken: es01 must_show 3 is met for both tags. The arrivals are now 0.96 s after the time-lapse label (6.00 s) and 1.60 s before the sea tag (8.56 s); the round-1 crowding at 7.96-8.83 s is gone. Manifest cue 'calm' 6.96 with no forced move |
| R01-02 shrink at 2.36 s, not 3.0 s | STANDS, accepted by root | unchanged |
| R01-03 title cross-over | CLOSED | the cross-over is now sequential: frame 65, the three-line title alone at about 63 per cent (peak 154 of 244); frame 66, the two-line bar at about 36 per cent (peak 89) with the title's remnant at about 4 per cent (peak 10, invisible); frame 67, the bar at 97 per cent; frame 68 on, full. No colliding letters and no ghost line under the panel. A 2-frame dip in text strength, which at 24 fps reads as a quick swap |
| R01-04 spaced hyphen | CLOSED | 'time-lapse' now set with normal spacing |
| R01-05 time-lapse label only 5.88-8.4 s | STANDS, principal's reading | unchanged |
| R01-06 R-D4 lit planet against geometric disc | STANDS, principal's reading | unchanged |

New finding:

| Id | Severity | Frames | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R01-r2-01 | Low | 173-197 (7.2-8.2 s) | the densest stretch is now earlier and longer: question bar, time-lapse label (two lines on one leader), 'air moves with you', the credit unit and the 'you' marker with its east arrow on screen together, 5 items at most (the tag not counted), 35 words with the tag, for 1.0 s; at the limit of five, not over it | none required; for the person's viewing |

## Shot 59: ACCEPT AS A CLIP (the round-1 acceptance carries over to the new bytes)

The maker's claim that only the hyphen changed is not accurate. On every frame two things differ from the accepted
build (0c28b578...):

1. the hyphen of the label (now plain); the label's block starts at x 1413 instead of 1403; clearance to the planet
   132 px (was 125);
2. the standing unit at left is re-set: 'cloud map held / fixed: weather / not animated' now stands above 'rendered from
   / satellite data, / not a photograph', the credit's last line is no longer broken, and the unit now spans y 440-749
   instead of y 536-889. Clearances to the visible planet (luma 18): the 'cloud map' block 65.8 px and the credit block
   46.1 px at worst (round 1, 73 px for the whole unit); both well over 24 px. Item count unchanged (unit 1, label 1,
   turn arrow 1; tag not counted); words unchanged (21 with the tag); the unit stands from frame 0 to the last frame,
   unchanged within the clip.

The arrow, the plate and the timing are identical. The change is the fix the first round asked for (R59-02), and it is
an improvement. Measures otherwise identical to round 1 (encode 19 / 0.317 / 8; rotation 2.46 px/frame).

| Finding | State |
|---|---|
| R59-01 spaced hyphen | CLOSED |
| R59-02 credit broken as 'not a / photograph' | CLOSED (by the unit re-set, not declared by the maker) |
| R59-03 reading load on a 2.9 s shot | STANDS, Low; for the person's viewing |
| R59-04 green inland water (carried from the plate) | STANDS, Low-Medium, plate-level; also visible on 61 and 37 |
| R59-r2-01, Low (documentation) | the maker's statement of what changed is incomplete: the unit was re-ordered and re-broken. Record the change in the manifest or decisions log so the next review is not told 'only the hyphen' |

## Shot 61 (first review): ACCEPT AS A CLIP (Low items and principal rulings only; a person's real-time viewing still owed)

On screen, with times measured on the decode (timing v5 words in brackets, seconds into the shot):

| Element | Measured | Cue |
|---|---|---|
| 'Today' tag | frame 0 to end | - |
| credit unit 'rendered from / satellite data, / not a live view / or a photograph' at x 112-438, y 696-887 | every frame, unchanged (its region's mean level is the same on all 154 frames) | - |
| turn arrow on the equator, screen-locked, x 758-1333 | from frame 0; shrinks frames 38-66 (1.58-2.75 s) to x 759-1026, 46 per cent of its length | 'slowing' 1.57 |
| row of seven marks, x 1513.3 to 1753.3 every 40 px, centre line y 682.7, diameter about 18 px | first ink frame 73 (3.04 s), full frame 79 (3.29 s); still in a level row to frame 94 | 'length' 3.05 |
| jitter | first movement frame 95 (3.96 s), continuous to the end | 'single' 3.93 |
| caption panel 'single days vary, / size not shown', right-aligned, x 1443-1824, y 764-878 | first ink frame 109 (4.54 s), full frame 118 (4.92 s) | 'cannot' 4.65 |

The arrow stands from frame 0; the marks arrive at 3.04 s and the caption at 4.54 s (first ink), 1.50 s apart; every gap is over 0.4 s. Each element is full
about 0.25 s after its word.

Lane rules:
- Item count: at most 4 (unit, arrow, marks, caption; 3 if the marks and their caption count as one group); 18 words
  with the tag. Under five.
- Clearances to the visible planet, all 154 frames: marks 56.1 px at worst (frame 103; 57.3 at luma 18), caption panel
  33.0 px (frame 112), credit unit 90.9 px; all over 24 px. The maker's 66.2 / 31.3 / 85.1 are consistent (different
  edge definition).
- Leaders: none; the arrow lies on the planet's equator.
- Legibility at 390 px wide: caption ascenders about 32 px at 1920 (6.5 px), x-height about 24 px (about 5 px, the same as
  every credit in the film); marks about 3.7 px across with a jitter of plus or minus 4.5 px; all readable.
- Required credit on every frame: yes, word for word.
- Legal black: luma 62-888 (10-bit) on every frame.
- Numbers on screen: none. No agency name, no 'NASA' text.

Contract v4, es14, shot 61:
- must_show "The turning Earth with an unlabelled jittering row of marks captioned 'single days vary, size not shown'": MET (string word for word; marks unlabelled; caption centred under the row: marks x-centre 1633, panel x-centre 1633.5; gap from the lowest mark position to the panel 53 px).
- must_not_show "A number for the individual days' variation": MET (no figure, no axis, no ticks, no values).
- must_not_show "Any stopped or end-state picture": MET (the globe turns west to east on every frame).
- must_not_show agency named as a speaker: MET.

The marks (all 154 frames tracked):
- Their x positions never change (to 0.05 px); only y moves, within 660.7-701.7 (plus or minus 21 px about 682.7; the spec's amplitude 22).
- After frame 95 the marks move in short strokes: each mark makes 4-6 strokes in 2.4 s, each a few frames long, travelling up to about 40 px, then holds; the row as a whole is never still (at least one mark moves on 57 of 58 frame pairs).
- Step per frame: median 2.0 px, 95th percentile 10.4 px, largest 13.5 px (two steps above 12 px, eleven above 9 px of 165 moving steps); the largest change of step between frames 8.5 px.
- Every step is smaller than a mark's diameter (18 px), so successive positions overlap and nothing doubles or strobes at 24 fps. The strokes start and stop abruptly enough to read as deliberate hops, not as an encoding fault: the marks keep their shape, edge and level (peak 238) on every frame, with no blocks or smear.
- Readability as "days vary": the marks are identical, unlabelled and equally spaced, with no axis, no drawn baseline, no ticks and no values. Their heights change, and keep changing, so no height can be read as a value; the caption says the size is not shown.
- One point for the person's viewing (not a defect): from frame 79 to 94 (0.65 s) the seven marks sit in a perfectly level row before they start to move, and a viewer could take that level as a resting line. Nothing is drawn there, and the caption arrives after the jitter has started.

Findings:

| Id | Severity | Frames | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R61-01 | Low (principal's ruling) | 0-153 | the globe turns at about 1,400 times real speed with no time-lapse line and no 'cloud map held fixed' line on screen, while the narration says Earth's spin is slowing; shot 59, 17 s earlier, carried both lines. Same question as R37-04 | add the two lines to the unit, or record that 61 needs none |
| R61-02 | Low (provenance) | - | the manifest records `moving.py` 105a9a6e...6d89 at git head ceb81f13, not the final 0585406f...c67b that built 01, 37 and 59; the clip's bytes are what was reviewed, but the record does not show that the final code reproduces them | record which revision is final for 61, or rebuild 61 with the final code and confirm identical bytes |
| R61-03 | Low-Medium (carried, plate) | 0-about 60, upper right of the disc | the green inland water of R59-04 is visible here too | as R59-04 |
| R61-04 | Low (observation, for the principal) | 0-139 | the same MV-3 frames 70-209 are shown in shot 37 (scene es09, at 291 s) at almost the same framing (zoom 1.04 against 1.00): the same continents and clouds in the same places, turning the same way, about 206 s apart. The grade is identical (same source pixels) and the two frames do not contradict each other; an attentive viewer may notice the repeat. Because the cloud map is fixed, any other MV-3 range would show the same clouds as well | none required; if wanted, the upper-left crop the plan named for 37 (R37-03) would also separate the two shots |

Continuity with shot 59 (not in scope, for information): 61 starts on MV-3 frame 70, the frame after 59's last, in the same
full window, so the globe in scene es14 picks up where it left off after shot 60.

R04 movement on 61 (measured on the moving footage, all 154 frames): 2.48-2.49 px/frame at the disc centre near the
equator (sd 0.015-0.018), 2.15-2.17 px/frame at y 400, 1.64-1.67 px/frame at y 250, with the expected small vertical
drift off centre (dy +0.27 and -0.22 to -0.28 px/frame at x 760 and 1160); lag-1 match correlation at least 0.985, at
least 0.979 at lag 4. Frame-to-frame mean difference 2.94-3.30, rising smoothly when the marks and caption arrive; largest
step of mean luma 0.18 (an overlay fade). No stutter, no frame-pair jump, no swimming texture; fully lit disc with no
terminator; limb stable. Verdict: **COMPARABLE**.

## R-ref-R04, attribute 'movement' (shots 61 and 37)

Judged only on the moving footage, never on a still. As in the first round, the reference's moving source carries a
static cloud layer that turns with the globe, and so does the film's MV-3 (the cloud map is held fixed and 59 and 01 say
so). Weather evolution is therefore absent on both sides and not counted either way. What was compared: the steadiness
and smoothness of the turn, frame-to-frame coherence of cloud and surface texture, and the absence of stutter, jumps or
swimming. The film's turn is far faster than the reference's drift (a time-lapse choice) and at least as steady in
relative terms.

- Shot 61: **COMPARABLE**.
- Shot 37: **COMPARABLE**.

What decoding and measuring cannot establish: perceived judder or strobing of a 2.5 px/frame turn on real displays at 24
fps; how the eye follows the marks' hops; whether the speed feels right for the words; and anything heard. Played,
real-time viewing by a person at delivery size, on a large screen and on a phone, is still owed for 61, 37, 01 and 59.
The row's overall verdict also depends on the other hosting shots (64, and any later MV-3 use).

## Cuts

| Cut | Finding |
|---|---|
| 37 to 38 | Now one state: same palette, texture and fill state, same caption words; it reads as a cut to a closer view of the same cross-section (R37-01 closed). Ground goes from black sky to dark navy, the inset's panel caption becomes plain centred text, and the 'Today' tag holds its place |
| 37 and 61 (shared MV-3 frame 70) | No contradiction in grade (same source frame, same pipeline) or in framing (zoom 1.04 against 1.00, the planet 40 per cent against 37 per cent of the frame); the reuse is noticeable to an attentive viewer (R61-04) |
| 59 to its neighbours, 36 to 37, 01 to 02 | NOT ASSESSED this round (out of scope, or neighbour not stored or being rebuilt) |

## Not assessed

Sound, narration sync by ear, pacing; played real-time viewing at delivery size, including the hop motion of 61's
marks, 01's frames 65-67 and the densest stretches; real phone screens beyond the 390 px resample; R-ref-R01; flattening
measured on frames; MV-3 frames after 223; rights and clearance of the imagery; the master's totals.

## Doubts (most important first)

1. The R04 movement verdicts rest on the reading that the reference's moving source has a static cloud layer. It was
   looked at on its small source only, now with motion measured over two 4 s windows. If evolving weather were judged
   present there, movement would be BELOW on both shots, because the film's clouds cannot move against the ground.
2. Whether a level row of marks for 0.65 s before the jitter (61, frames 79-94) reads to anyone as a resting line or zero
   is a viewing judgement that measuring cannot settle.
3. Whether the marks' hops (up to 13.5 px per frame, abrupt starts) look intentional rather than glitchy at playback
   speed is the same kind of judgement; the measures say they cannot strobe or break up.
4. Lower-case x-height on every credit and caption is about 5 px at 390 px wide; the 6 px floor is met by cap and
   ascender height only.
5. My encode maxima on 01 (24) and 37 (p99.9 11) are above the maker's; by location and frame they sit on fading
   overlay edges and a moving bright feature, not on the plate.
