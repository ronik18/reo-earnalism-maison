# Independent review: finished composite shots 26, 27, 46 and 57 (package B), 18 December 2026

Reviewer: independent model reviewer. I did not make these clips. Maker's state judged; nothing here accepts a shot or the film.
I cannot hear: sound, sync by ear and pacing are NOT ASSESSED, and a person's real-time watch is still owed.

## Inputs verified

| File | sha256 (verified) | Frames decoded |
|---|---|---|
| shot-26.mov | 53d0370a...e9d3 | 91 |
| shot-27.mov | 610ca9e8...8edd | 41 |
| shot-46.mov | 17d9543d...62db | 115 |
| shot-57.mov | fa544245...5a90 | 82 |
| pl-09.png / pl-10.png / pl-06.png (4K) | 2294a988... / 73d7ca44... / 6e173c0c... (match the manifests) | - |
| neighbours: shot-23 rev 2b d2163e07..., shot-56 rev 2c 2d5220ff..., shot-25 fix1 e3fb7689..., shot-28 rollout2 ad1c634f..., shot-47 fix5 1cd157a1..., shot-58 rollout2 51e9e3c4... (all match source-rulings or the board) | | |

All four clips: ProRes 422 HQ, yuv422p10le, 1920 x 1080, 24 fps, tagged tv range, bt709 matrix, transfer and primaries.

Plate limits: PL-9 window 3622.6 px wide (limit at least 2560): inside. PL-10 window 3657 px, drift only: inside. PL-6 window 3657 px
(limit at least 3200 with the pole and ice), zoom 1.05 (limit 1.2): inside on both 46 and 57.

## Method

Every frame decoded (BT.709, limited to full range, accurate rounding), at low priority on two cores. Each frame's plate window
rebuilt from the frame records' window boxes with Lanczos from the 4K plate and differenced against the decoded frame, overlays
masked by hand-set boxes plus a dilated large-difference mask. Raw 10-bit luma read for range. Stills at 1920, 480 x 270 and
390 px of first, cue and last frames; contact sheets; native crops at the limb, terminator, night lights, ice edge, pole, dark sky at
1x to 12x gain; cap heights measured on the decoded frames; bulge-outline radius measured against the limb by angle; night-light
peak stability measured on points tracked through the drift; first and last frames of each neighbour compared for the cuts.

## Verdicts

| Shot | Verdict | Highest open |
|---|---|---|
| 26 | FIX NEEDED | R26-01 High (needs the principal's ruling) |
| 27 | FIX NEEDED | R27-01 Medium |
| 46 | FIX NEEDED | R46-01 Medium, R46-02 Medium |
| 57 | FIX NEEDED | R57-01 High, R57-02 High |

None is NOT FIT: every finding is overlay-only or a ruling; the plate picture and the encode are sound on all four.

## Defects

### Shot 26

- **R26-01 High (needs the principal's ruling). Scene es06 shows the labelled latitude inset nowhere.** Shot 26 is built without
  it (declared item 1). Root's provisional ruling rests on shots 23 and 56 carrying it. Checked on the stored shot 23 (rev 2b,
  d2163e07...), frames 0, 20, 40 and 74: shot 23 carries only the text-free globe glyph in a panel headed 'schematic' (the polar cap
  hatched, the equator dashed), with no label: neither 'western half of the horizon' nor 'at some longitudes, depends on how Earth
  stopped' appears; the lane README (shots 23 and 56, revision 2) says the same ("the inset with words is on shot 56 only"). The
  labelled form is on shot 56 (rev 2c, frame 158: 'at some longitudes, depends on how Earth stopped' and 'rises in the western half of
  the horizon', legible at 390 px, about 4 s on screen), but shot 56 is in scene es13, not es06. Shot 24's inset is a glyph too.
  So contract v4 scene es06's must-show item "The equal-area latitude inset ... with the band within 66.56 degrees shaded as 'western
  half of the horizon' and the polar caps labelled ..." is met by no shot of es06 as stored. Amendment 7 revision 5 moved the
  labelled inset to shot 26 under "Almost anywhere you stood…", with the fallback "the inset gets a beat of its own instead of
  smaller text"; that beat was not built. What shot 26 loses: the narration makes the "almost" caveat in words; the picture
  (observer, Sun arrow, half-lit year clock) does not contradict it, but nothing on screen shows where the exception lies, and it is
  the one place in es06 the plan now gives the caveat a picture. Smallest fix: a beat of its own for the inset during "Almost anywhere
  you stood," (0.19 to 1.63 s, frames 5 to 39) at kit size, before the Sun arrow and clock arrive at "Sun"; or a principal's ruling,
  recorded, on whether es13's shot 56 can satisfy an es06 item (a reading of a frozen contract, so not the maker's or mine to make).
- **R26-02 Medium. The observer marker slides over the ground.** The marker is fixed on screen at (760, 470) while the plate drifts
  about 40 px (window x 147 to 71 at 4K, scale 0.53). Frame 0: the marker sits over the sea east of the Iberian coast; frame 90: over
  land in the south-east of the peninsula. A viewer reads the ring-and-dot as "you"; on a stopped Earth "you" glides over the map at
  about 10 px a second. Smallest fix: anchor the marker to the plate (as shot 57's leader already does, `follows_plate`) at a land
  point.
- **R26-03 Low. Corner tag over the planet's limb** (declared item 6). The tag panel lies over visible plate content (luminance 6 and
  over): 4,525 px at frame 0, 1,913 px at frame 90; at 1x the translucent panel's right end sits on Greenland's limb and the
  atmosphere rim runs under it. The text stays fully legible. Acceptable as built if the kit position is ruled fixed; a 120 px or
  greater rightward globe offset would clear it but changes the framing.
- **R26-04 Low (for a person's real-time viewing). Night-light twinkle in the drift.** 40 light peaks tracked through the drift
  (0.44 px a frame): peak brightness varies by a median 16.5 per cent of its mean over the shot (90th percentile 24 per cent), with
  frame-to-frame steps of a median 16 per cent. This is sub-pixel Lanczos phase at about 2 frames a pixel, present before the encode.
  Not seen in stills; it may read as shimmer on a large screen in motion. Fix if a person sees it: a slightly softer resample of the
  lights, or a slower drift.

### Shot 27

- **R27-01 Medium. The year clock pops at the cut 26 to 27.** Shot 26 ends with the clock at centre (1690, 280), upper half full
  yellow at alpha 0.9, label below. Shot 27 frame 0 shows it at (1650, 300), 45 px away, fading in from near zero (faint at frame 0,
  full by frame 11 at the latest), with the upper half dimmed to alpha 0.55; the label is gone. The clock is the one graphic that carries the
  split sentence ("up for about half the year / and down for the other half") across the cut, and it blinks and jumps. Smallest fix:
  same centre and radius as 26's last frame, full alpha at frame 0; dim the upper half over several frames after the cut if wanted.
- **R27-02 Low. Tag edge touches the faint night limb** (undeclared): 1 to 21 px of tag over plate pixels at luminance 6 and over,
  visible only at 6x gain. No visible harm; no action.
- **R27-03 Low (for a person's real-time viewing). Night-light twinkle**: median 11.9 per cent peak range (90th percentile 22),
  frame steps median 11.5 per cent, at about 0.6 px a frame. As R26-04.

### Shot 46

- **R46-01 Medium. The tidal bulges cannot be seen.** The outline is an ellipse of semi-axes 534 and 524 px; measured on frame 66 it
  lies 527 to 532 px from the globe's centre against a limb at about 520 px: a 5 to 7 px variation over 70 degrees, sitting 3 to 12 px
  outside the limb, clipped top and bottom. At 1920, 480 and 390 px it reads as a blue rim hugging the planet (alongside the
  atmosphere rim and the dashed ring 23 px out, three near-concentric curves), not as two bulges, and its turn with the Moon (55
  degrees over the shot) is invisible. "the bulge outlines follow it" is carried by the caption alone. Smallest fix: draw the bulges
  visibly exaggerated (shot 48 already draws a clearly elongated outline) and keep them inside the schematic, not-to-scale framing.
- **R46-02 Medium (needs the principal's ruling). The PL-6 credit condition is not on the shot.** The round 8b review found PL-6
  fit only "provisionally, under a credit that says the ice is a 2002 composite on a 2004 base"; the 4K review carries that verdict
  and adds only window limits. The credit record (`credits.py`, PL-6: `{}`) and both shots carry only 'rendered from satellite data,
  not a live view or a photograph'. The Arctic ice dominates both shots. Smallest fix: add the composite-ice line to PL-6's record
  (and the unit), or a recorded ruling that the general credit suffices.
- **R46-03 Low (undeclared). The plan's "slow 2D pull toward the Moon side" is not built.** The window is identical on all 115
  frames (mean frame-to-frame change 0.10 code values, overlays only). Not an R-D1 problem (4.8 s), but undeclared in the README.
  Fix: build the pull within zoom 1.2, or declare it.
- **R46-04 Low. The bulge line is drawn over the Moon marker.** A 4 px blue line crosses the left part of the Moon disc (frame 66,
  around (1490, 650)); the marker's dark halo reaches the limb (declared distance 0 px). Visible at 1x full screen. Fix: draw the
  Moon marker last.

### Shot 57

- **R57-01 High. The Moon runs the wrong way.** The Moon marker moves clockwise on screen (spec angles 8 to -4 degrees; on the frames
  it descends from about y 480 at frame 20 to about y 569 at frame 81, about 114 px of arc). The plate is pole-on from above the north
  pole with east counter-clockwise (Europe at the bottom, Siberia to the right), so the real orbit is counter-clockwise; shot 46
  moves it counter-clockwise (rising, -30 to 25 degrees) and shot 48 draws it counter-clockwise too. With the clockwise motion, the
  bulge placed 24 degrees clockwise of the Moon lies AHEAD of the Moon's visible motion: today's leading configuration, the opposite
  of the trailing bulge the narration ("the Moon's tides would begin to spin Earth back up") rests on. The spin arrow itself is
  correct (counter-clockwise, west to east). Smallest fix: a1 greater than a0 (counter-clockwise), bulge kept at Moon minus lag.
- **R57-02 High. The trailing bulge is not visible, and 'exaggerated' labels nothing a viewer can see.** Same ellipse as 46
  (534 / 524 px); measured on frame 81 at 525 to 532 px from the centre against a limb at about 520 px. The 24 degree lag cannot be
  read at 1920, 480 or 390 px. 'exaggerated' stands alone in the top band at (1100, 112) with no leader. Scene es13's must-show
  "the pole-on Earth with the trailing bulge" is therefore not shown. Smallest fix: a visibly elongated bulge with its lag, as in
  shot 48, and a leader from 'exaggerated' to it.
- **R57-03 Medium (needs the principal's ruling).** The PL-6 composite-ice credit, as R46-02.
- **R57-04 Low.** The bulge line over the Moon marker, as R46-04.

## Declared deviations: judgment

| # | Item | Judgment |
|---|---|---|
| 1 | Shot 26 without the labelled latitude inset | Needs the principal's ruling; the premise is half wrong: shot 23 carries only the unlabelled glyph, so es06 has no labelled inset at all (R26-01, High) |
| 2 | Label and Sun arrow of 26 together at 1.91 s (label visible from about frame 44, cue word 'Sun' at frame 46) | Acceptable as built: the label leads "about half the year" (2.75 s) by about 0.84 s and stays 1.9 s; clock fills 'Sun' to 'half' (frames 46 to 77), arrow whole at 'up' (frame 58) |
| 3 | 46: caption in the top band; ring and bulge clipped at y 200 and 929; bulge 3 to 5 px from the limb | Caption in the top band: acceptable (the globe fills the lower frame; the caption is clear of the tag and the limb, legible at 390 px). Clipped ring: acceptable (reads as two side arcs). Bulge so close to the limb: a defect, not for clearance but because it makes the bulge invisible (R46-01, R57-02) |
| 4 | Unlabelled Moon, Sun and observer markers; 27's unlabelled clock | Acceptable as built (the narration and captions name them; 27's clock follows 26's label), except the observer marker's slide (R26-02) |
| 5 | 57 without the plan's slow rotation drift | Acceptable as built: a small crop drift is present (window centre 0.5 to 0.492, 0.504); the spin arrow carries the turning |
| 6 | Corner tag crosses the limb on 26 | Low, acceptable as built under a kit-level ruling (R26-03); it also touches 27's faint limb, invisibly (R27-02) |
| 7 | Encode differences of 19 to 27 code values at night lights and the ice edge | Confirmed independently, not visible: see Integrity |
| - | Not declared: 46 has no pull | R46-03, Low |

## Integrity and encode (my measurements, away from overlays, 8-bit RGB after decode)

| Shot | Max difference from the rebuilt plate window | Where | Largest per-frame p99.9 | Mean |
|---|---|---|---|---|
| 26 | 20 | frame 14, x 1452 y 596 (night lights near the right limb) | 8 | 0.31 |
| 27 | 27 | frame 3, x 1475 y 599 (night lights) | 9 | 0.25 |
| 46 | 19 | x 1345 y 762 (ice and coast), the same on every frame (static window) | 8 (6 on most frames) | 0.36 |
| 57 | 19 | frame 33, x 1377 y 77 (17 px from 'exaggerated': text ringing) | 7 | 0.30 |

These are consistent with the maker's figures (20, 27, 19, 27 max; p99.9 at most 9); my lower maximum on 57 comes from wider overlay masking. My Lanczos rebuild from the recorded windows agrees with the
decoded picture to codec error everywhere away from overlays, which is consistent with the maker's claim of 0 differing pixels
before encoding (I had no pre-encode frames to test that claim directly). Crops at 3x to 12x gain at the limb, terminator, night
lights, ice edge, pole, Greenland coast and dark sky: no banding, ringing, blocking or breathing seen; the PL-6 pole seam (P4K-07, a
plate defect) is faintly visible at 1:1 crop only. Raw 10-bit luma: minimum 62 on all four, maximum 888 to 892; pixels below 64:
411,614 / 231,476 / 525,679 / 315,173 (identical to the maker's totals), codec undershoot at black sky and night side, about 0.2 to
0.3 per cent of a frame, none outside 20 to 984 found. Sky black sits at code 64 (not lifted, not crushed). No level or colour
shift seen between plate and clip. Frame-to-frame mean change shows no spike (26: median 0.78, maximum 0.96 at frame 50 where the
arrow and label grow; 27: 0.70; 46: 0.10; 57: 0.55).

## Overlays and truthfulness

- Cap heights measured on decoded frames: tag 'C' 42 px (8.5 px at 390); credit unit about 32 px (6.5 px at 390); labels and
  captions (inset role) 35 px (7.1 px at 390). All above the 6 px floor; all read at 390 and at 480 x 270 (checked on last frames).
- Strings against the plan: 26/27 merged credit 'rendered and composited from satellite data, not a live view or a photograph'
  in place of the plan's label 'composite built from satellite data, not a live view' (root's 29-N4 merge; every element kept;
  truthful); 'night side lightened' on 26 as well as 27 (the credit record gives PL-9 a lightened night side; faint land is visible
  on 26's night side, so truthful); 'today's lights, for place only' verbatim; 'about half the year' verbatim (two lines);
  46 'assumes the water follows the Moon,' / 'ignores the Sun's tides' verbatim; 57 'exaggerated', 'direction only' verbatim; 46 and
  57 credit is the Basis string, broken into five short lines (awkward breaks 'data, not a / live view or a', legible).
- Nothing presents the composite as a live view or photograph; nothing names an agency. The bulge is not drawn to scale (2 per cent
  ellipticity) and is labelled 'exaggerated' on 57, but it is too faint to be read at all (R57-02).
- Row rule at the densest frame, my count: 26: 3 items (unit, two label baselines), 25 words without the tag, 30 with it; 27: 1
  item, 21/26 words; 46: 3 items, 21/26 words; 57: 3 items, 14/19 words. Matches the maker; under five. Reading time: label 26 1.9 s
  for 4 words; 46 second line 2.0 s for 4 words; 57 'direction only' 1.9 s; the 25-word standing unit is on 26 and 27 for 5.5 s in
  one place.
- Clearance: text and panels in the sky are 45 px or more from visible plate except the corner tag (R26-03, R27-02); the Sun arrow
  and sun marker 96 px; the ring 23 px and the Moon marker 0 px (shapes, declared; harm only as R46-04).
- Cue timing against timing v5: 26 arrow from 'Sun' (frame 46) whole at 'up' (58), clock 'Sun' to 'half' (46 to 77); 27 lower half
  'down' (11) to 'half.' (31); 46 caption at 'That' (5), Moon moves from 'follows' (36), second line and struck Sun at 'ignores' (68);
  57 'exaggerated' at 'tides' (20), spin arrow and 'direction only' from 'begin' (37), arrow whole at 'up' (67). All as built.
- Science: 46 Moon counter-clockwise (correct), bulge aligned with the Moon (lag 0, consistent with "follows"), Sun's tides struck
  (correct). 57 spin arrow counter-clockwise (correct, west to east); Moon clockwise (wrong, R57-01).

## Cuts (frames are outgoing last / incoming first; mean luminance on 0 to 255)

| Cut | Finding |
|---|---|
| 25 to 26 | Diagram navy ground (median 8.9) to pure black sky (median 0); mean 23.0 to 19.4; tag 'Today' to 'Case 3: no spin left' in the same place; unit, clock and marker arrive (clock and marker fade in). Lane-wide ground-to-black step, Low, not a defect of 26. 25 is untagged and read under root's colour ruling (tv, BT.601) |
| 26 to 27 | Mean 21.2 to 7.0 (the intended day to night); unit identical; clock jump and re-fade (R27-01) |
| 27 to 28 | Black to navy (28 mean 9.0); tag identical; lane-wide step, Low. 28 read under its colour ruling (tv, BT.601) |
| 45 to 46 | NOT ASSESSED: no clip of 45 is stored |
| 46 to 47 | Mean 27.9 to 10.4, black to navy, large globe to small, tag changes to 'Today' as planned; no defect |
| 56 to 57 | Mean 34.5 to 25.7; limb to pole-on; tag identical; the credit unit moves from lower left to right: a layout jump at a hard cut between different pictures, Low; 56 is held, 57 starts a small drift |
| 57 to 58 | Mean 27.1 to 8.0, black to navy title card with 'Today'; no defect |

## Contract v4 rows and clauses

| Row or clause | Shots | Verdict |
|---|---|---|
| R-ref-R06 (frozen procedure: side-by-side at matched view and resolution) | 26 | INSUFFICIENT EVIDENCE: the reference's view cannot be matched by a finished full-disc shot; stills support still attributes only |
| R-ref-R05 (same procedure) | 27 | INSUFFICIENT EVIDENCE, same reason |
| es06: composite and night plate each labelled 'composite built from satellite data, not a live view' and captioned 'today's lights, for place only', clock lit half then the other half | 26, 27 | Caption PASS (verbatim); label PASS in substance under root's 29-N4 merged wording (the exact string is not on screen; the principal should confirm the merge satisfies the frozen string); clock PASS (with R27-01) |
| es06: 'night side lightened' on shot 27 | 27 | PASS |
| es06: corner tags 'Case 3: no spin left' on 26 to 28 | 26, 27 | PASS |
| es06: the labelled equal-area latitude inset | scene | FAIL as stored for scene es06 (R26-01); needs the principal's ruling |
| es06 must-not: composites without the lights caption; a composite presented as live view or photograph; ground-level view; unlisted numbers; wrong case tag | 26, 27 | PASS |
| es10: lower third 'assumes the water follows the Moon, ignores the Sun's tides' with the Sun marker dashed and struck through | 46 | PASS (top band, not lower third: declared, acceptable) |
| es10: bulge outlines following the Moon (as a picture) | 46 | FAIL as a picture (R46-01); the words are on screen |
| es10 must-not: bulges to scale or the Moon at real distance; Sun's tides included; end state; wrong tag | 46 | PASS |
| es13: pole-on Earth with the trailing bulge, the Moon marker and the spin arrow growing, direction only | 57 | Spin arrow and 'direction only' PASS; trailing bulge FAIL (R57-01, R57-02) |
| es13 must-not: end state for the Moon's drift or the spin-up; wrong tag | 57 | PASS |
| R-A2 (numbers shown) | all | PASS: no number on screen besides the case tag's name |
| R-A4 (case labelled on screen) | all | PASS on screen; speech NOT ASSESSED |
| R-B1 rotation direction west to east | 57 | PASS (spin arrow counter-clockwise from above the north pole); oblateness NOT ASSESSED here (plate-level) |
| R-B2 (no end-state map) | all | PASS |
| R-D1 (no 6 s without change) | all | PASS at clip level (all shorter than 6 s); judged on the master |
| R-D4 fill and overlay condition | all | PASS per shot (disc about 41 per cent of the frame; overlays cover far less than half the planet) |
| R-D5 temporal coherence at normal playback | all | INSUFFICIENT EVIDENCE (no real-time playback); frame data show no popping or flicker spike; R26-04 and R27-03 are for a person's viewing |
| R-E5 (no agency as speaker) | all | PASS |

## Not assessed

Sound, sync by ear, pacing; real-time playback by a person; the cut 45 to 46 (no clip); pre-encode pixel equality directly (no
pre-encode frames; consistent within codec error); block-boundary ratios (not recomputed); oblateness and plate-level R-B1
parameters; R05 and R06 by their frozen procedure; rights rows.
