# Independent review: finished composite shots 02, 03, 04 and 53 (package D), 18 December 2026

Reviewer: an independent visual reviewer. I made none of this material and fixed nothing. Each verdict is for a clip only.
It accepts no shot, film or reference row. Sound, sync by ear and pacing are NOT ASSESSED, and a person's real-time viewing
is still owed.

## Material (hashes verified)

| Clip | sha256 | Frames | Timing v5 | Source |
|---|---|---|---|---|
| shot-02.mov | c80f6150f8d00b4597a777ec9a61a709c3d82eccecfac23c57207362759d3b29 | 107 | 107 (S03, 10.4583-14.9167 s) | MV-1 files 252-358, 1:1 |
| shot-03.mov | c355dcbe636c2252e9be978117319738ddd838d64708d051d45c9812b33c3489 | 221 | 221 | PL-2 = MV-1 file 358 |
| shot-04.mov | fe711c87464b697de2943010ac82b870173ada0c12b9a9e247c0a2800e25de0f | 218 | 218 | PL-2 |
| shot-53.mov | 6b98e2df7d31ff64120726d04a15917e7924efa4e2ca01c01a84b0998b16fce7 | 91 | 91 | PL-2, zoom 0.965 to 1.0 |

All four files are ProRes 422 HQ (apch), yuv422p10le, 1920x1080, 24 fps, tagged bt709 tv. I extracted the inputs
from the MV-1 tar (files 246-358). Each file's sha256 matches `MV-1-MANIFEST.json`, and each input sha256 in the frame
records of all four clips matches too: 02 uses 252-358, consecutive and distinct, and 03, 04 and 53 use file 358
(685647eb...). The windows match the manifests: 03 drifts (0,0) to (-4,6), 04 drifts (-4,6) to (-8,14), and 53 runs
from window 1.0363 (zoom 0.965) to 1.0 at a constant rate.

## Method

I decoded every frame of every clip twice, at low priority on two cores. The first decode read the 10-bit Y for its
minimum and maximum, the counts below 64 and 60 and above 940, the frame-to-frame difference and repeated frames. The
second decode was an RGB conversion (bt709, tv to full range). On shot 02 I compared every frame with its own MV-1
input to get an overlay union mask and the encode error. On shots 03, 04 and 53 I compared the first and last frames
with the plate placed at the recorded window. I tracked every overlay box per frame for its entrance and exit frames.
I measured motion in the shot 02 footage by optical flow on land and cloud pixels and by phase correlation. I looked
at frames at 1920, at 390 px wide, in crops at 2x to 4x, and with an 8x lift on the dark sky. I measured cap and
ascender heights by connected components. Frame dumps were deleted when each clip had been judged.

## Measured, all four clips

- Repeated or identical frames: none. Dropped inputs: none. Flashes: none. Mean Y changes smoothly (02: 162 to 171 as
  cloud moves onto the lit side; stills under 0.5 per frame except at element entrances).
- Luma: minimum Y 62 (10-bit) on every clip; no pixel below 60; none above 940; 0 per cent outside 20-984. The pixels at
  62-63 are the plate's own black near the night side; nothing visible.
- Encode against the source, away from overlays: at most 17 8-bit code values by my conversion (the maker states 13
  by theirs), p99.9 at most 10, at high-contrast cloud edges by the right limb and on the limb line; a mean offset of
  about -1 code value. Not visible at 1x or at 4x. On the stills the frame-to-frame Y change is 0.27 to 0.35 code
  values on average (sub-pixel resampling of the drift); no shimmer or breathing is visible.
- Standing overlays (tags, bar, credit units, captions) are steady to 0.01 code values across their frames: no flicker.
- Shot 53 edges: every pixel in the outer 40 px rows and 60 px columns is exactly Y 64 on all 91 frames (plate border
  0,0,0); with an 8x lift on frame 0 no band, edge, rectangle or cut-off is visible. Stars are off in MV-1, so there is
  nothing to cut off.

## Shot 02: FIX NEEDED (one Medium)

Footage, measured: ground and cloud move together, east, until the stop. Land pixels in the disc centre move 1.9 to
2.6 px per frame to the right and down along the tilted equator (about 24 degrees). After that the land falls to 0.0
px per frame from about frame 48. Between frames 50 and 106 the land pixels have a median difference of 0. The camera
is locked: the limb is fixed. Cloud keeps moving east at 2.5 to 1.8 px per frame until the last frame, so the ground is
visibly stopped and the cloud layer visibly keeps going east at 1x. The render's own stop is at 1.30 to 1.50 s (frames
31 to 36), on the word 'stops' (1.30 s).

On screen (frame numbers, with the word from timing v5):
- Carried from shot 01, at full strength on frame 0: 'air moves with you', 'sea moves with you (schematic)', their
  leaders and the three sea arrows. They fade over frames 0-9 and are gone from frame 10.
- The 'schematic' inset: frames 19-28 ('ground' 0.90 s). Before the stop the bar's ticks move with the figure.
  The ticks stop at about frame 35 and the figure keeps walking east at 2.5 px per frame (60 px/s) to the end.
- 'ground: stopped' with its leader: frames 29-37 ('stops' 1.30 s). The leader ends on land in north-east Brazil.
- 'air and sea: still moving east': frames 63-71 ('air' 2.74 s; the maker forced the cue 0.033 s early for the reading
  tail). It is fully up for 1.5 s and on screen for 1.8 s, 5 words, spoken at the same moment. Readable.
- The new sea arrows: first ink at frame 80 ('sea' 3.30 s), grown by about 95.
- The cloud leader from the label: frames 93-98 ('not' 3.94 s). Its end dot tracks the cloud (about 2 px per frame).
- The question bar, the case tag 'Case 1: the ground stops' and the eight-line credit unit stand from frame 0 to the end.

Sizes: tag ascender about 42 px. Bar, credit and inset text have an ascender of 32-36 px and an x-height of 24-26 px:
6.5 to 7.3 px at 390 px wide, above the 6 px floor. Credit unit: x 1490-1818, y 515-914 (title-safe 929). It clears
the limb by at least 33 px (36 px horizontally by my measure); the bar panel clears it by 25 px.

| Id | Severity | Frames / place | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R02-01 | Medium | 80-83 (3.33-3.46 s), x about 1060-1290, y 760-940 | The three sea arrows enter head first. Their arrowheads appear before any shaft, pointing roughly north to north-north-east, and swing round to east-south-east by frame 84. Three bright blue triangles pop in and rotate on the word 'sea', on the shot whose message is 'still moving east'. At 1x this reads as a twitch at the arrows' birth (R-D5: popping). | Set the head direction from the arrow's whole path (lon0 to lon1), not the momentary segment, and draw the head only once the shaft is at least one head long (or fade each arrow in at full length). This is an overlay-only rebuild; the picture is untouched. The same fix covers R03-02. |
| R02-02 | Low | 0-106, credit line 6 | 'time - lapse' is set with spaces around the hyphen, as in R59-01 and R01-04. | As R59-01. |
| R02-03 | Low (principal's reading) | 80-106 | The new sea arrows have no 'schematic' mark. Shot 01's '(schematic)' fades at frames 0-9, and the unit's 'not a model' is tied to 'cloud drift' only, so a viewer can take the blue arrows for computed currents. The wording that is there is truthful: the cloud drift is the fixed cloud map turned at the old spin rate, an illustration and not a weather or ocean model. | Widen the line to cover the arrows (for example 'cloud drift and arrows: time-lapse illustration, not a model'), or accept by ruling. |
| R02-04 | Low | 93-106 | The plan's 'arrow from the label to the moving cloud layer' is built as a leader with an end dot. It is fully up only 0.35 s before the cut. It ends on bright cloud, white on white, so its end is weak. It does land on cloud and follows it. | Accept, or bring the leader in with the label at 'air'. |
| R02-05 | Low | 0-31 and the cut from 01 | The unit's lower block swaps on the cut from 'cloud map held fixed: weather not animated' to 'cloud drift: time-lapse illustration, not a model'. The cloud does not drift relative to the ground until 1.3 s. | Accept by ruling; R5 wants the required line on every frame. |

Reading load: the densest frame is frame 0 (5 items with exception b on the bar, 39 words with the tag, most of them
fading). The densest second for new reading is 2.6-3.6 s: one new 5-word label, spoken at the same time, with 'ground:
stopped' already up. At the tail there are 4 items and 40 words, 20 of them in the standing unit. A first-time viewer
can read the new words. The unit's eight lines read as two blocks, the Basis credit and the cloud-drift note, separated
by a 22 px gap. That is one unit, not a wall of text, and four of its lines have been up through shot 01.

## Shot 03: ACCEPT AS A CLIP (Low items only)

On screen: the caption 'Earth held still / for the question' (panel) at frames 2-11 ('Precisely' 0.19 s), held to the
end. The dial and 'turning against the stars' appear at frames 52-61 ('turning' 2.27 s). The rotation arrow grows
counter-clockwise round a small Earth disc. Eight invented star dots appear on the rim at frames 78-84 ('distant'
3.23 s) and stay fixed. The dial and its label leave at frames 136-141. The struck Sun and 'not the Sun' are up at
frames 108-118 ('not' 4.59 s) and leave at 170-176. 'gravity: left alone' arrives at 142-151 ('gravity' 6.03 s),
'the Moon: left alone' at 165-174 ('Moon' 6.99 s) and 'our orbit: left alone' at 176-185 (forced 0.33 s before 'orbit'
for the tail). All three stay to the end. The longest gap with no new element is 1.7 s (frames 11-52). Dial label to
limb: 32 px horizontally (the maker gives 25.7 px Euclidean). Unit to limb: 32 px or more.

Item 3e, meaning: the dial, 'turning against the stars', the struck Sun and 'not the Sun', heard with 'stop Earth
turning against the distant stars, not the Sun', say that the spin is stopped relative to the stars (sidereal), not
relative to the Sun. That is correct for the question as the film defines it. No constellation is named.

| Id | Severity | Frames / place | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R03-01 | Low | 142-176, struck Sun at x 1714-1766, y 92-144, beside the 'left alone' list on the left | For 1.4 s the struck Sun stands on screen while 'gravity: left alone' and 'the Moon: left alone' arrive. A struck Sun is a common 'no Sun' sign, and beside a list of things left alone it can be read as 'the Sun is switched off or changed' (es02 must_not_show 2). 'not the Sun' beside it, and the narration, make the right reading likely. | Retire the Sun icon and 'not the Sun' with the dial at 'gravity', so that it belongs only to the 'against the stars' statement. |
| R03-02 | Low | 56-58 (partial alpha), dial at (1690, 270) | The rotation arrow's head first points up and to the right, clockwise, then swings to the counter-clockwise tangent by frame 60. It has the same cause as R02-01. The final head at frames 84-136 points east, not along the arc's tangent. | The fix in R02-01. |
| R03-03 | Low | 78-136, dial r 62 px | At 390 px wide the dial is about 25 px across and the star dots are under a pixel. The strike through the Sun is faint. 'fixed star dots' (es02 must_show 1) can be seen at 1920 and 480 x 270 but not read on a phone. | Accept, or enlarge the dial (r about 90) and its dots (about 6 px). |
| R03-04 | Low (principal's ruling, shared with 04) | whole shot | The plan's slow push toward the lower-left limb, and its text 'Stop Earth turning against the distant stars', are not built (declared). The drift is 4 px right and 6 px up over 9.2 s (0.4-0.7 px/s), below what a viewer can see, so the picture is a still for 9.2 s. With the caption 'Earth held still for the question' it reads as intended, a deliberate hold, not a frozen video. There is no dead time inside the shot. | Rule on the deviation. A push needs material above 1080 (a render-side push) or a pull-out from a smaller start; neither is a fix to this clip. |

Reading load: the densest frames are 168-175: caption (two lines, exception b), 'not the Sun', 'gravity', 'the Moon' and
the unit. That is 5 items and about 29 words with the tag. The new words in the densest second are 'the Moon: left
alone' and 'our orbit: left alone', 8 words, each spoken as it appears. Readable.

## Shot 04: ACCEPT AS A CLIP (Low items only)

On screen: the caption stands from frame 0, as on shot 03's last frame. 'Three cases' appears at frames 2-10 ('Three'
0.18 s) and leaves at 33-37. The tiles arrive in spoken order: 'Case 1: the ground stops' at 39-47 ('solid' 1.70 s),
'Case 2: a slow fade' at 94-103 ('slow' 4.02 s) and 'Case 3: no spin left' at 129-137 ('planet' 5.46 s). All three hold
to frame 217, through the pause after 7.77 s. Each tile's text matches the contract word for word, one case per tile.
The tiles are panels in the same form as the corner tag (dark fill, thin light border, Inter). Their cap is about 32 px
(6.5 px at 390 px wide, legible), against the tag's 40 or so. The planet's top glow is at y 29 on the last frame, so
nothing is clipped. Unit to limb: 28 px horizontally on the last frame (the maker gives 25 px), over 24.

| Id | Severity | Frames / place | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R04-01 | Low | 39-217, tiles at x 97-648, y 160-392 | The tiles carry the shot's message but are set at credit size (cap about 2.96 per cent of the frame height), under the look spec's 3.2 per cent label floor. They are smaller than the 'Today' tag directly above them, which inverts the hierarchy. | Raise the tiles to the tag's size if the margin allows, or accept by ruling (6.5 px at 390 meets the lane's 6 px floor). |
| R04-02 | Low (shared with R03-04) | 137-217 (5.7-9.08 s) | 3.4 s with no visible change: the drift is 4 px right and 8 px up over 9.08 s. This is inside R-D1's 6 s and reads as the planned pause, but the plan's left-to-right drift cannot be seen. Shots 03 and 04 hold one still for 18.3 s in all. | As R03-04. |

Reading load: the densest frames are 129-217: three tiles, caption and unit, 5 items and 33 words with the tag. At most
5 new words arrive in any second, each spoken. Readable.

## Shot 53: ACCEPT AS A CLIP (Low items only)

On screen: 'What would happen if' and the caption fade in from frame 0 (partial on frame 0, full by about 9).
'Earth stopped rotating?' appears at frames 45-52 ('Earth' 2.02 s). The tag 'Today' and the unit stand throughout. The
push runs 0.965 to 1.0 at a constant rate (window width falling by 0.0004 per frame). It can be seen as a gentle push.
It is centred on the frame, not aimed at the equator as the plan says, and it ends without easing on the last frame
(shot 54 is not built). Item 3g: no frame edge, band or cut-off at any frame, at normal level or with an 8x lift (see
'Measured'). The shot reads as a return to the question: the same held globe and caption as shots 03 and 04, with the
question beneath the tag. 'Today' fits es13 (the picture is the held Earth, no case).

| Id | Severity | Frames / place | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R53-01 | Low (principal's note) | 0-90, x 112-640, y 180-275 | The returning question is plain sentence-case text. In shots 01-02 the question is a title-case bar in a panel ('What Would Happen If / Earth Stopped Rotating?'), so the return does not echo the bar's form. Each string meets its own clause. | Accept, or set 53's question in the bar's panel style (the contract quotes sentence case for es13). |
| R53-02 | Low (principal's reading) | 0-90 | The push is centred on the frame, not aimed at the equator (plan: 'toward the equator'). | Accept, or shift the push's end point. |

Reading load: 4 items and 25 words; one new 3-word line at 2.0 s, spoken. Readable.

## Item 3 in terms

- a. Credit unit on 02: eight lines, one unit in two blocks, bottom edge at y 914 (safe 929), 6.5 px cap at 390.
  Readable in its 4.46 s because four lines were already up through shot 01; the new six words are readable if the eye
  goes there. 'not a model' says truthfully what the cloud drift is (the fixed cloud map turned at the old spin rate). It
  says nothing about the sea arrows (R02-03).
- b. Carried overlays fade cleanly over frames 0-9. The cut reads as continuous: same picture, same places, the
  consecutive render frame. Nothing misleads while it fades, because the ground is still turning until 1.3 s, so 'moves
  with you' is still true. 'air and sea: still moving east' is up for 1.8 s (1.5 s at full strength), readable.
- c. 'ground: stopped' and 'air and sea: still moving east' match the plan word for word and are legible at 390. The
  ground leader ends on land and the cloud leader ends on cloud and follows it. 'schematic' labels the inset. The case
  tag is word for word. The footage measures as above: the ground is stopped from frame 36 and the cloud moves east to
  the last frame.
- d. Shots 03 and 04: a deliberate hold, not a frozen video, because the caption says so from 0.1 s. No dead time
  longer than 3.4 s. The drift cannot be seen (R03-04, R04-02).
- e. Correct and clear (sidereal); misreading risk R03-01.
- f. Word for word, legible at 390, the same form as the tags at a smaller size (R04-01).
- g. No edge or band at any frame or level. It reads as a return to the question. 'Today' fits.
- h. See 'Reading load' under each shot. A first-time viewer can read each shot; 02 and 03 carry the flag for a
  person's real-time viewing (exception b in use).

## Cuts

| Cut | Neighbour | Finding |
|---|---|---|
| 01 to 02 | `composite-moving1/shot-01.mov` (cfca4cfe..., SENT BACK) | The picture is continuous: render files 251 and 252, camera locked. The carried overlays are in the same places at full strength. What changes on the cut: the tag 'Today' becomes 'Case 1: the ground stops' (contract), and the unit's lower block swaps (R02-05). Nothing pops in the picture. **This cut must be re-judged against the rebuilt shot 01.** |
| 02 to 03 | built here | The same picture (file 358 on both sides). The cloud drift (about 1.8 px per frame) halts exactly on the cut. Every overlay of 02 clears at once, and the tag goes from 'Case 1: the ground stops' to 'Today' on the same frozen picture until the caption arrives at frames 2-11. It reads as a deliberate hold for the question. Note for the principal: the same frame is tagged first as Case 1, then as 'Today'. |
| 03 to 04 | built here | The plate matches across the cut (0 difference in the plate region) and the drift continues at the same rate. Shot 03's three labels cut off and 'Three cases' fades in at the same place at frames 2-10. This is a text change on an unchanged picture, and it is acceptable. |
| 52 to 53 | `diagram-clips-fix6/shot-52-finished.mp4` (8615a92d..., per source rulings) | The ground steps from navy with faint stars (corner about 5,8,19 RGB) to black, and the mean luma goes from about 11 to 22. This is the film-wide style step already noted at 58 to 59 (Low). The tag goes from 'Case 3: no spin left' to 'Today' in the same place and at the same height. Text fades in from frame 0. Nothing pops. |
| 04 to 05, 53 to 54 | not built | NOT ASSESSED |

## Contract v4 clauses (clip level)

es01, shot 02:
- must_show 0 (question bar stays until the stop): MET. The bar stands through the stop to the shot's end.
- must_show 1, 2, 3: shot 01's clauses. NOT ASSESSED here (they are carried only while fading).
- must_show 4 (ground stops dead at 'stops'; both labels; cloud and ocean arrows keep going east): MET. The stop is
  measured at frames 31-36 on 'stops'. The labels are word for word. Cloud east is measured. The ocean arrows grow east,
  with the entrance defect R02-01 at frames 80-83.
- must_show 5 (inset 'schematic', figure moving east over a stopped bar): MET (measured).
- must_show 6 (tag 'Case 1: the ground stops' on 02): MET.
- must_not_show: label on a glint MET (glint is off in MV-1; the leaders end on land and cloud); air, cloud or sea
  moving west after the stop MET (cloud measured east; the arrowheads in R02-01 point roughly north for 3 frames, never
  west); damage, waves or landscape MET; generative shot MET; a speed figure MET (none on 02); ground view or face MET
  (a stick figure, no face).

es02, shots 03 and 04:
- must_show 0 (stopped globe, caption): MET.
- must_show 1 (dial with fixed star dots; struck Sun with 'not the Sun'): MET at 1920 and 480 (dots below a pixel at
  390, R03-03).
- must_show 2 (three labels marked 'left alone'): MET.
- must_show 3 (three tiles in spoken order, holding through the pause): MET.
- must_show 4 ('Today' on both): MET.
- must_not_show: named constellation MET; tile mixing two cases MET; claim that the Sun, Moon or orbit changes MET (the
  misreading risk is R03-01); generative shot MET.

es13, shot 53:
- must_show 0 (caption and 'What would happen if Earth stopped rotating?'): MET, word for word over two lines.
- must_show 5 ('Today' on 53): MET.
- must_not_show: wrong-case tag or no tag MET; generative shot MET; the others name other shots.

Rows:
- R-A2: MET at clip level. There is no quantity on screen in the four shots. The case numerals are names, not figures.
- R-A4: on screen MET for these shots (02 tagged Case 1 while its case is described; 04's three tiles, one case each).
  The speech side is NOT ASSESSED by ear; the script text read agrees.
- R-B1: rotation west to east MET (measured on 02 before the stop). Tilt as recorded in the render file. Flattening
  INSUFFICIENT EVIDENCE on finished frames.
- R-B2: MET (no map, no end state).
- R-D1: MET within each clip. The longest interval with no visible change is 3.4 s (04, frames 137-217). Across 04 to
  05 and on the master: NOT ASSESSED.
- R-D4: the geometric disc is about 993 px tall, about 37 per cent of the frame, and the overlays cover well under half
  of it. The lit share is smaller because of the night side on the left, so the reading question of R01-06 applies
  equally. The master count is NOT ASSESSED.
- R-D5: one open Medium (R02-01, popping arrowheads). No flicker, morphing or identity drift elsewhere. Frame-by-frame,
  not normal playback.
- R-E5: MET. No agency is named in any on-screen string of the four shots.

## Not assessed

Sound, sync by ear, pacing; real-time playback (judged frame by frame); 480 x 270 viewed only on selected frames (390
checked as the stricter size); 01 to 02 against the rebuilt shot 01; 04 to 05 and 53 to 54 (neighbours not built);
master-level R-D1 and R-D4; flattening; a full per-pixel plate rebuild of every still frame (checked on first and last
frames and by frame-to-frame differences).

## Doubts (most important first)

1. R02-01 is graded from frames. At 24 fps three frames of rotating heads may pass as a small twitch for some viewers,
   or may stand out on the shot's key word. A person's real-time viewing should confirm the grade.
2. Whether 18.3 s on one still (03 and 04) feels like a deliberate hold or a stalled film is a matter of taste. I judged
   it from the caption and the steady arrival of graphics. A person's viewing should confirm it.
3. The struck-Sun misreading (R03-01) is a judgement about first-time viewers, not a measurement.
4. My encode error (17 at most) differs from the maker's (13 at most). I read the difference as a difference of
   conversion paths (4:2:2 upsampling and matrix), not of the clip. Neither is visible.
5. I did not search the whole drifting cloud layer for a texture seam entering from the night side; none showed on the
   frames I viewed.
