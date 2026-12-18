# Independent review: finished composite shots 59, 37 and 01 (moving plates, first set), 18 December 2026

Status: an independent reviewer's reading of the maker's states. It accepts no film, no shot and no reference row. The
reviewer made none of the material and fixed nothing. A clip verdict below is a clip verdict only: sound, sync by ear,
pacing, a person's real-time viewing and the whole film were not judged.

## Material (hashes verified)

| Clip | sha256 | Frames | Inputs |
|---|---|---|---|
| shot-59.mov | 0c28b578...b9d4 | 69 (container and timing v5 agree) | MV-3 files 1-69 |
| shot-37.mov | 50069e19...2b79 | 140 | MV-3 files 70-209 |
| shot-01.mov | cfca4cfe...1f20 | 251 | MV-1 files 1-251 |

All three: ProRes 422 HQ, yuv422p10le, 1920x1080, 24 fps, tagged bt709 / tv range. Folder
`production/audiovisual/earth-stops/media/composite-moving1/`.

Inputs: every input PNG was read from the stored tars and hashed: all 460 match the frame records, and the frame records
match the source manifests (MV-3 tar manifests: 209 of 209; `moving-mv1-run1/MV-1-MANIFEST.json`: 251 of 251). Input
numbers are consecutive and every input is distinct on all three clips (the maker's claim holds). The MV-3 tar manifests
still say `accepted: false` (conditional production admission; the temporal and 30/150 checks open).

## Method

Every frame of each clip decoded (ffmpeg, bt709 limited to full, 8-bit RGB). Each source frame rebuilt from the tar with
the manifest's window box and Lanczos (PIL), and differenced against the decoded frame away from overlays (overlay
areas found as connected regions of difference above 12 levels and 40 px or more, dilated 29 px). Rotation rate and
steadiness by template matching at lags of 1, 4 and 24 frames at several points of the disc; frame-to-frame statistics,
limb-band stability on the lit arc, sky stability. Element timing from per-frame region means. Looked at first, middle,
last and cue frames at 1920 and at 390 px wide, contact sheets of 12 frames per clip, every frame 53-71 of shot 01 side
by side, native crops of limb, terminator, clouds and dark sky at 1x and 8x to 12x gain, and the cut frames.

What an every-frame decode can stand in for: repeated, dropped or out-of-order frames; single-frame flashes; level and
colour steps; encode error against the source; the rate and steadiness of the turn to a hundredth of a pixel per frame;
exact arrival and departure frames of every overlay. What it cannot stand in for: perceived judder or strobing of a
2.5 px/frame turn on a real display at 24 fps, eye tracking, reading comfort at speed, the impression a 3-frame text
cross-over leaves, and everything heard. The admission review's request to watch MV-3 played at delivery size is NOT met
by this review.

## Measured, all three clips

| Measure | 59 | 37 | 01 |
|---|---|---|---|
| Encode difference away from overlays, max (8-bit) | 19 | 27 | 24 (see note) |
| mean | 0.317 | 0.340 | 0.195 |
| p99.9, worst frame | 8 | 11 (frame 97, inset fading in) | 10 (frame 203, sea arrows fading in) |
| Turn at the disc centre, px/frame at 1920 | +2.46 x, -0.03 y | +2.56 x | 2.754 x, +1.191 y at 120 px off centre |
| Predicted for 6 deg/s from the render file's camera | 2.46 | 2.56 | about 2.97 in magnitude (measured 3.00) |
| Frame-to-frame step, sd (lag 1) | 0.017 px | not separately recorded | not separately recorded |
| Source frame-to-frame mean difference, range | 3.000-3.041 | 3.247-3.406 | 2.264-2.536 |
| Largest step of mean luma between frames | 0.026 | 0.030 | 0.030 |
| Limb edge band: mean level over the clip; band just outside | 11.36-11.42 (frame-to-frame 0.054); outside about 0 | 1.90-1.91; outside about 0 | not measured (leaders cross it) |
| Luma range, 10-bit | 62-888 | 62-888 | 62-888 |

Note on 01: my maximum of 24 (and 21, 16) falls on frames 16, 192 and 203 at the soft edges of overlays fading in (the
'you' leader, the 'air' leader and the sea arrows), which my mask misses below 12 levels; elsewhere the maximum is 11-13.
The maker's 19 / 27 / 15 and means 0.305 / 0.32 / 0.19 are consistent with this. The worst true encode points on 59 and
37 ride on a high-contrast inland-water feature in the north-east of the disc (about x 1100-1330, y 230-360); at 8x gain no
block pattern, ringing or banding is visible there or at the limb, terminator or sky. No frame is repeated or skipped,
no flash, no flicker, no limb shimmer, no boiling at the disc centre (aligned crops of six consecutive frames show the
same texture). Picture levels: sky is code 0 in 8-bit; luma reaches 62 in 10-bit (2 codes under nominal black) in sky
pixels on every frame, invisible and inside the 20-984 range; peak 888.

Rate: the measured turn equals 6.0 degrees per second within about 1 per cent on 59 and 37 and about 2 per cent on 01,
so 60 s per turn, 1,436 times real speed; 'about 1,400' is truthful. Direction: the surface moves to screen-right on 59
and 37 (north up) and down-right along the equator at 23.4 degrees on 01 (the MV-1 axis roll of 23.44): west to east on
all three. The cloud layer moves with the ground: patches on cloud and on clear ground move alike (aligned crops), no cloud moves against the surface.

## Shot 59: ACCEPT AS A CLIP (Low items only; a person's real-time viewing still owed)

On screen: 'Today' tag; the standing unit at left (x 110, y 536-892) 'rendered from / satellite data, / not a /
photograph' and 'cloud map held / fixed: weather / not animated' from frame 0 at full strength; the label 'time-lapse:
about / 1,400 times / real speed' top right, first ink frame 2 (0.08 s), full frame 11 (0.46 s), cue word 'The' 0.198 s;
the turn arrow on the equator, screen-locked, growing frames 22-31 (0.92-1.29 s), cue word 'doing' 1.078 s. Items at the
densest frame: unit 1 + label 3 baselines = 4 (the tag is not counted); 21 words with the tag. Text heights at 1920:
label cap 35 px (7.1 px at 390), credit x-height 25 px and ascender about 33 px (5.1 and 6.7 px at 390). Clearance from
the limb: label 96 px, unit 66 px at worst (maker's figures confirmed by eye). Disc 36.9 per cent of the frame.

| Id | Severity | Frames / place | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R59-01 | Low | 2-68, label line 1, x 1497-1535, y 72-104 | 'time - lapse': the hyphen stands with 11 and 12 px gaps on each side where letters are 5-7 px apart and the word gap is 19 px, so it reads as a spaced dash | set the hyphen with normal side bearings (or a plain hyphen glyph of the same font) |
| R59-02 | Low | 0-68, unit lines 3-4 | 'not a' alone on a line, then 'photograph': an orphaned article in the disclosure | 'rendered from / satellite data, / not a photograph' (ends near x 440, about 49 px from the limb at that height) |
| R59-03 | Low | 0-68, whole shot | 21 words of text stand on a 2.9 s shot over 8 spoken words; the label can be read (2.4 s at full strength), the unit cannot be read in full on this shot | none required; for the person's viewing |
| R59-04 | Low-Medium (carried, plate) | 0-68, about (1090-1110, 270-290) and the inland seas north-east | saturated green inland water, visible at 1920; the advisory's A3, still present in the finished shot | grade fix as the advisory proposed, or accept by ruling |

## Shot 37: FIX NEEDED

On screen: 'Today'; the required sentence as one right-aligned block of six lines at x 1808 (right edge), y 68-370,
white (8-bit about 239), cap 32 px (6.5 px at 390, 8 px at 480x270), from frame 0 to frame 139 unchanged (its region's
mean is constant on all 140 frames); the Basis unit 'rendered from / satellite data, / not a live view / or a photograph'
at x 110, y 698-885; 'magnetic field' with a short leader, first ink frame 12 (0.50 s), full frame 21 (0.875 s), word
'field' 0.612 s; the spin arrow at latitude 62 pointing east, growing frames 51-57 (2.13-2.38 s), word 'spin' 2.212 s; the
inset (three concentric discs: blue, orange, grey-blue) in a panel at x 1528-1772, y 488-730 with the caption panel
'schematic, / not to scale' below it, first ink frame 94 (3.92 s), full frame 103 (4.29 s), word 'molten' 4.052 s. Items
at the densest frame (95-139): sentence 1 under exception (d), 'magnetic field' 1, caption 1 under exception (b), unit 1 =
4; 34 words with the tag; 13 lines of text on screen. Disc 40.0 per cent of the frame; top of the disc 26 px and bottom
15 px from the frame edges.

| Id | Severity | Frames / place | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R37-01 | Medium | 94-139 against shot 38 frames 0-60 (cut at 297.04 s) | the inset's colour code is the opposite of the next shot's cross-section, across a direct cut: here the mantle is blue, the liquid outer core orange (filled) and the inner core grey-blue; shot 38 opens with a textured red-orange mantle, a brown, unfilled outer core and a cream inner core, and fills the core orange again at 'liquid'. The same picture changes colours and goes from 'filled' to 'unfilled' on the cut | overlay-only rebuild of the inset in shot 38's palette and state (mantle red-orange, liquid core in the colour 38 uses once filled, inner core cream); shot 38 is an accepted clip, so change 37 |
| R37-02 | Low | 12-139, leader end about (496, 238) | the 'magnetic field' leader ends on a dot 53 px outside the limb, in empty sky, so the label points at nothing; rule R6 asks a leader to start at a feature (limb or place), never a frame point | run the leader to the limb, or drop it |
| R37-03 | Low (principal's ruling) | whole shot | the plan asks for a locked crop toward the upper left, different from 59 and 61; the window is zoom 1.04 centred (window centre 1279.8, 712.3 in a 2560x1440 source), so 37 and 59 show nearly the same framing (disc 95 against 92 per cent of the height) | build the upper-left crop the plan names (within the 1.15 limit), or record a ruling that the centred window stands |
| R37-04 | Low (principal's ruling) | whole shot | the globe visibly turns at about 1,400 times real speed with no time-lapse label and no 'cloud map held fixed' line, while 01 and 59 carry both; the credit says 'not a live view', which stops the reading as live but not the reading as real-time speed. The plan names the label for 01, 07 and 59 only | add the label line to the unit, or record that 37 needs none |
| R37-05 | Low | 51-139, x 730-1190, y 115-150 | at 390 px the spin arrow at latitude 62 is a thin line over bright cloud and sea ice and is hard to pick out | widen it or give it a dark keyline |

Not a defect: the inset carries no layer labels; the narration's 'molten iron and nickel' names the orange ring at the
moment it arrives, and the plan asks for no labels.

## Shot 01: FIX NEEDED

On screen and when (frame, seconds): title three lines at x 110, cap 40 px, ramps up frames 0-6 (partial from frame 0,
full at 0.25 s), full to frame 57; shrinks and travels frames 58-64; cross-over 65-67; bar settled at frame 68 (2.83 s),
cap 32 px, to the end. 'you' text and leader frames 15-53 (full 24-48: 1.0 s), fading out 2.04-2.21 s; marker on the
equator from 0.63 s; east arrow from 1.96 s, slope 23.7 degrees, the equator's; '1,674 km/h' frames 74-140 (3.08-5.83 s,
full 3.46-5.67 s), word 3.20 s; time-lapse label (two lines) frames 141-201 (5.88-8.38 s, full 6.25-8.2 s), word 'an'
6.00 s, its leader ending on the limb; 'air moves with you' first ink frame 191 (7.96 s), full frame 200 (8.33 s); sea
arrows and 'sea moves with you / (schematic)' first ink frame 203 (8.46 s), full frame 212 (8.83 s), word 'sea' 8.56 s;
the marker and east arrow leave at 'sea'; the standing unit (seven lines, right) from frame 0. Rotation 6 deg/s west to
east, cloud layer with the ground, camera locked (the plan's push-in not built, by root's ruling). Densest frame 204: bar
(two baselines, exception b) 1 + air 1 + sea 2 baselines (1 if exception b were used) + unit 1 = 5 at most; 35 words with
the tag. Caps at 1920: title 40, bar 32, readout 35, label 32, tags about 33 (ascender); all 6.5 px or more at 390;
lower-case x-heights about 25 px (5 px at 390). Clearances: unit 33 px, bar panel 25.6 px (both over 24; the bar panel's
right part lies over the unlit night side of the disc, which shows no picture).

| Id | Severity | Frames / place | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R01-01 | Medium | 191-212, x 110-560, y 596-640 and leader | 'air moves with you' arrives on the second 'calm' (word at 8.08 s, 'calm sea') instead of 'Calm' at 6.96 s, which the spec and timing v5 give; it comes 0.28 s after the word 'air' has ended, so the tag no longer arrives 'as the words reach calm air' (contract es01 must_show 3). It also makes a cluster: the time-lapse label leaves (8.2-8.4 s), 'air' arrives (7.96-8.33 s) and 'sea' with three arrows arrives (8.46-8.83 s) within 0.9 s. The manifest's cue list has 8.08 with no forced move or retime entry | rebuild with the cue on 6.96 s (the R2 spacing to 'lapse' at 6.00 s is 0.96 s); find why the cue resolved to the second occurrence |
| R01-02 | Low (principal's reading) | 58-68 | the title shrinks at 2.36-2.80 s; the plan and timing v5 put the shrink at 3.0 s ('the first three seconds'), and the manifest records no forced move or reason. The title is fully readable for 2.1 s (frames 6-57) instead of about 2.75 s; the bar keeps the words, so nothing is lost | record the reason (likely the 0.4 s spacing to the readout at 3.20 s) or move the shrink to 3.0 s and the bar after the readout |
| R01-03 | Low (for the person's viewing) | 65-67 (2.71-2.79 s), x 110-640, y 180-390 | the three-line title and the two-line bar overlap at partial strength: letters collide ('Happen If Earth' across 'Earth Stopped Rotating?') on 65 and 66, and a faint third line 'Stopped Rotating?' hangs under the panel on 67; frames 56-64 scale and travel cleanly, 68 on is clean. Three frames, 0.125 s; as root's ruling describes it | if the viewing finds it busy: fade the three-line block out over frames 62-65 before the bar fades in, or swap on one frame |
| R01-04 | Low | 141-201, label line 1 | the same spaced hyphen as R59-01 ('time - lapse') | as R59-01 |
| R01-05 | Low (principal's reading) | 0-140 and 202-250 | the globe turns at about 1,400 times real speed for 5.9 s before the time-lapse label appears and for 2.1 s after it leaves; the unit's 'cloud map held fixed' line is up throughout. It follows the plan's cue ([an]); a first-time viewer may take the opening turn as real speed | keep the label from frame 0 at a small size, or accept the plan's timing by ruling |
| R01-06 | Low (principal's reading) | whole shot | R-D4: the geometric disc covers 37.2 per cent of the frame, but the lit, visible planet covers 29.5 per cent (luma over 18) to 33.2 per cent (over 3), because the left third is night side; whether the shot's seconds count depends on how 'fills' is read | a ruling on the reading |

## Declared items (brief section 3)

| Item | Judgment |
|---|---|
| (a) shot 37: the required sentence, six lines at credit size, top right, from frame 0 to the end, one item under exception (d) as extended by name | Acceptable as built. The conditions hold on the decoded clip: the words are the contract's string word for word (straight apostrophe, no quotation marks, no speaker), one right-aligned block (one x, the right edge 1808), leading 1.2, unchanged strength and place on all 140 frames. The narration speaks the same sentence 0.21-5.09 s, so reading and hearing agree. Load at frames 95-139: 4 items, 13 lines, 34 words; the flag for a person's real-time viewing stands and is owed |
| (b) shot 59: the contract's literal credit, the time-lapse label and 'cloud map held fixed: weather not animated' | Acceptable. The added line answers the advisory's truthfulness point (a frozen cloud layer under a time-lapse label): the label now says the turn is sped up and the unit says the weather is not. Typography Low (R59-01, R59-02) |
| (c) shot 01: title scales and travels into the bar over 0.44 s, three lines settling into two in a short cross-over | Acceptable as ruled, every frame 55-70 seen: the move is smooth (56-64), the cross-over is frames 65-67 with colliding letters at partial strength (R01-03, Low), never both whole, clean from 68. Timing differs from the plan (R01-02) |
| (d) shot 01: 'you' and its leader fade while the marker and east arrow stay | Acceptable. The fade runs 2.04-2.21 s (frames 49-53), finishing before the 2.36 s 'shrink' the maker names; 'you' is fully up for 1.0 s, one word, enough |
| (e) shot 01: densest frame five items with exception (b) on the bar | Confirmed: at most 5 items at frame 204 (4 if the two-line sea tag also took exception b), 35 words; no frame over five. Flag for real-time viewing stands |

## Contract v4 clauses (finished-clip level)

es01 (shot 01 only; shot 02's clauses NOT ASSESSED):
- must_show 0, title over the turning Earth shrinking to a bar that stays until the stop: MET for shot 01 under root's ruling (title in the dark margin beside the planet, not over it; bar stands to the last frame); 'until the stop' is shot 02.
- must_show 1, Earth turning west to east with the label 'time-lapse: about 1,400 times real speed': MET (direction and rate measured; label word for word, hyphen spacing typographic only).
- must_show 2, 'you' marker on the equator, east arrow, readout '1,674 km/h': MET.
- must_show 3, the tags 'as the words reach calm air and calm sea': NOT MET for 'air moves with you' (R01-01); MET for the sea tag.
- must_show 6, case tag 'Today' on shot 01: MET.
- must_not_show: no glint label, no damage or landscape, no generative shot, no speed figure other than the spoken one ('1,400' is the time-lapse factor), no ground view or face: all MET; 'air or sea moving west after the stop': not applicable to 01.

es09 (shot 37):
- must_show 1, the plain-text line, not a quotation, no speaker, and a cross-section inset captioned 'schematic, not to scale': MET on 37; the continuation into 38's cross-section breaks colour continuity (R37-01).
- must_show 6, corner tag 'Today' on 37: MET.
- must_not_show: no field lines, no fate-of-the-field statement, no claim that rotation alone makes the field (the line names spin and core together), no generative shot, correct corner tag, no agency named as a speaker: all MET.

es14 (shot 59):
- must_show 0, Earth turning slowly with the label and the credit 'rendered from satellite data, not a photograph': MET (literal credit word for word, split over four lines).
- must_show 5, corner tag 'Today': MET.
- must_not_show: no stopped or end-state Earth, the only figure ('1,400') is in the plan's numbers table, no agency string, no generative shot: all MET.

Requirement rows:
- R-B1: rotation west to east MET on all three (measured); tilt as recorded (23.44 degrees; MV-1's 'leaning right' is the render file's chosen reading, seen as a 23.4 degree equator slope); flattening INSUFFICIENT EVIDENCE on the finished frames (the expected projected difference is about 1.5 px and limb darkening and the terminator defeat my limb fit); the render files record the parameters.
- R-D4: 59 (36.9 per cent) and 37 (40.0 per cent) MET, overlays well under half the planet; 01 needs a reading (R01-06).
- R-D1: no still interval inside any of the three clips (continuous turn): MET at clip level.
- R-D5 and X-C3 / X-EF-H3 (flicker, popping, morphing, compression defects): nothing found in the decoded frames; at normal playback NOT ASSESSED.
- R-D2 (question and stake by 15 s): question on screen from 0 s, stake spoken and shown at 3.2 s: met inside shot 01; the master's timestamps are root's check.
- R-ref-R01 (plan names it for shot 59): NOT ASSESSED here.

## R-ref-R04, attribute 'movement' (moving footage only; nothing inferred from a still)

What the attribute can be judged on here: how the planet and its cloud layer move: direction, steadiness, smoothness,
whether clouds keep their shape and place on the ground from frame to frame (no swimming, popping, teleporting), and
whether the motion reads as a planet turning. What it cannot be judged on: weather evolution or advection, because the
film's cloud map is held fixed by design and says so on screen (59, 01), and because the reference's own moving source,
as I watched it (frames 4 s apart and a sheet over about 50 s, at the source's small size), also carries a static cloud
layer turning with the globe. Evolution is therefore absent on both sides and is not counted either way. Separate layers
in motion: no motion cue (parallax) separates cloud from ground in either; the still verdict on layering is not changed
by the moving footage and no separate motion verdict is given for it.

- Shot 59 (MV-3 files 1-69 watched frame by frame at 1920): movement COMPARABLE. Smooth rigid turn, 6.0 deg/s,
  frame-to-frame step steady to 0.017 px, locked camera, clouds fixed to the ground with unchanged morphology; steadier
  and faster than the reference's turn. Consistent cloud morphology in motion: COMPARABLE.
- Shot 37 (MV-3 files 70-209 watched frame by frame at 1920): movement COMPARABLE, on the same evidence (rate 2.56 px/frame, steady). Consistent cloud morphology in motion: COMPARABLE.
- Limits: frame-by-frame, not real-time playback; frames 210 and after (shots 61 and 64) not seen; the row's overall
  verdict is the lowest over every hosting shot and stays open until those are judged.

## Cuts

| Cut | Neighbour (per source rulings / shot board) | Finding |
|---|---|---|
| 36 to 37 | shot 36 not stored | NOT ASSESSED |
| 37 to 38 | `diagram-clips-fix5/shot-38-finished.mp4` (30f32963...) | Colour-code reversal of the cross-section (R37-01, Medium). Ground goes from black sky to the diagram's dark navy (mean RGB about 0,0,0 to 15,12,17); mean luma 44.1 to 12.8; the 'Today' tag holds its place; the caption moves from the right panel to bottom centre |
| 58 to 59 | `diagram-clips-rollout2/shot-58-finished.mp4` (51e9e3c4...) | Card on navy ground (mean RGB 13,16,25) to the globe on black: mean luma 16.1 to 41.3, the ground colour steps from navy to black (Low, a film-wide style question, not 59's defect); tag in the same place |
| 59 to 60 | `diagram-clips-fix1/shot-60-finished.mp4` (72356bda..., decoded as BT.601 limited per the colour ruling) | Full bright disc to a near-empty navy frame with a small dark globe: mean luma 41.0 to 8.3; same navy-to-black ground step (Low); tag in the same place |
| 01 to 02 | shot 02 being rebuilt | NOT ASSESSED |

## Not assessed

Sound, narration sync by ear, pacing; real-time playback at delivery size (owed for all three clips, and specifically
for 37's every frame, 01's frames with exception (b), 01's cross-over, and the MV-3 admission's viewing request); the cuts
36 to 37 and 01 to 02; R-ref-R01 on shot 59; flattening measured on frames; MV-3 files after 209; real screens and
phones beyond the 390 px resample; the master's R-D4 totals; rights and clearance of the imagery.

## Doubts (most important first)

1. R37-01 rests on the reading that the viewer takes 37's inset and 38's cross-section as the same picture; the cut is
   direct and both are captioned 'schematic, not to scale', so I think they will, but a person's viewing should confirm.
2. The R04 movement verdicts rest on my reading that the reference's moving source carries a static cloud layer; I saw it
   at its small size only, over a sample of frames. If the reference were judged to show evolving weather, movement
   would be BELOW on both shots, since the film's clouds cannot move against the ground.
3. R01-01 assumes the spec's 6.96 s and timing v5 are the intended cue; if root ruled the second 'calm' deliberately, it is
   still against es01 must_show 3's wording.
4. The x-height of lower-case text at 390 px is about 5 px on all three shots; the 6 px floor is met only as cap height.
5. My encode maximum on 01 (24) is higher than the maker's (15); I attribute it to overlay fade edges my mask misses, by
   location and frame; I did not rebuild the maker's pre-encode frames to prove it.
