# Independent review: look proof v3 (shots 14, 21, 11), 17 December 2026

Reviewer: an independent Claude sub-agent that did not make this work. No repository file other than this one was written.
Nothing was re-rendered and no provider was called.

## What was reviewed and how
- The three finished clips from the maker's scratch folder `look/v3/`: `shot-14-finished.mp4` (279 frames, sha256 `506a598a...`),
  `shot-21-finished.mp4` (266, `cadb6296...`), `shot-11-finished.mp4` (169, `07d78f18...`); all 1920 x 1080, 24 fps, H.264,
  video only. The three sha256 values were checked before review and match the ones given in the maker's README.
- Every frame decoded with ffmpeg. Frames looked at at 1920 x 1080 (start, each cue, middle, end, and the fast frames of the
  turn in 21 and the hand-off in 14) and at 640 x 360. Frame numbers are 0-based (t = frame / 24).
- Measured: shell radii and disc centre in 14 (frame 0, row 480 and column 1150); a seam test (column-to-column difference) on
  every frame of 14; texture drift per layer in 14 (best horizontal shift between frame pairs); ground-band colour (frames 0,
  150, 215, 240, 278); the star glyph's position on frames 30-265 of 21; the label landing frames in 21 and 11; whether the
  Earth texture turns with the mark in 21 (best rotation of frame 196 onto frame 222 about the pole); block count, length and
  pitch in 11 (frames 72-168); the frame on which `24 x` appears; bright pixels in the caption zone (rows 929-1080) and outside
  title-safe (x 96-1824) on every frame; frame-to-frame difference and second difference of mean luma on every frame.
- Judged against `look-spec-v1.md` (section 11), the v2 review (same method and scale), `direction-manifest-v4.md` (table 2 rows
  11, 14, 21), `direction-manifest-v4-amendment-1.md`, the shot specs (cue times) and the "Look proof v3" section of the
  vector README, whose claims were tested, not taken. For standard: the owner's references S01, S02, W01, W02, R01 to R06, by id
  only. Comparison crops were made in scratch `compare/look-v3/` only.

Scale as in v1 and v2: MEETS = at the reference on look and truth with no high defect; NEAR = at most one attribute below, no
high defect; BELOW = anything else.

## 1. Verdicts

| shot | against look spec v1 (section 11) | premium documentary as is | reason |
|---|---|---|---|
| 14 | NEAR | no | the cut-away is now true: core, ground, sea and air are concentric about the globe's centre, and the material of sea and core moves while the ground stays still; but `NOT FINAL` is set as the shot's eyebrow and reads as a draft stamp, `spin is conserved` is pinned to the ground alone, and the hand-off still reads as streaks rather than a transfer |
| 21 | BELOW | no | the star glyph now exists but it slides 283 px down the frame with the Earth while the Sun stays still: the picture shows the "fixed" star moving and the Sun fixed, the reverse of what the shot is for (high) |
| 11 | NEAR | no | the two speeds are now drawn on the planet (unit arrows around the equator, the long arrow leaving from the unit), 24 equal blocks are laid before `24 x` lands; but the planet is small, the upper right of the frame is empty, and the blocks read as a dashed line at phone size |

Roll-out bar (section 11: all three NEAR or better with no high defect, and at least one MEETS): **not met.** Shot 21 is BELOW
with a high defect, and no shot reaches MEETS.

## 2. Status of the v2 defects

| id | v2 sev | status | frames checked; what I saw or measured |
|---|---|---|---|
| V01 | medium | PARTLY | 46-265: a white four-spike star glyph now ends the star line beyond the Sun (x 1699 against the Sun at about 1300 at frame 60). But it is not fixed: see V25 |
| V02 | medium | FIXED | 100, 133, 265: no ghost circle; orbit arc and travelled arrow stop outside the limb. A faint remnant line remains (V27) and the start dot passes over the disc on 72-84 (V28) |
| V03 | medium | FIXED | 66-114: one full turn in 48 frames (2.0 s, the plan's figure); continents and clouds readable at full size on 78, 90, 102; no swirl. Still fast (about 7.5 degrees a frame) but readable |
| V04 | low | FIXED | 0, 100, 265: soft terminator about a third of the disc wide; at row 370 of frame 0 luminance rises over x 540-720. The warm band reads slightly maroon on the night side (not raised) |
| V05 | low | FIXED | 215-265 and 640 x 360: `24 h` saturated amber; the Sun a pale yellow-white glow and the Sun line pale dashed; separable at phone size |
| V06 | low | PARTLY | 100-265: the travelled arrow follows the orbit but is a short straight cyan arrow pointing into the Earth's north limb; replaced by V26 |
| V07 | low | FIXED | 20-265: `not to scale` is a credit at lower right for the whole picture, legible at 640 x 360 |
| V08 | medium | PARTLY (now low) | 126-168: `escape speed` sits above the long arrow's head, the two-line ground label sits below the unit at the planet's foot, left-aligned; no label runs under the other bar. Left: the leader to the unit is a hairline tick about 15 px long (invisible at 640 x 360), and the unit is also the long bar's first block, so the eye has to infer which is the unit from the glow |
| V09 | medium | PARTLY (still medium) | 0-168: unit arrows ride the limb (the equator in a pole-on view) counter-clockwise, and the long arrow leaves from the unit at 6 o'clock: the speeds are on the planet. But the planet is small (about 22 per cent of frame height), more than half in shadow, and x 1300-1824, y 150-700 is empty black for the whole shot apart from `escape speed`. Against S01 it is still a diagram next to a planet |
| V10 | low | FIXED | 140-168: no ring pulse; on 116-136 a highlight runs along the blocks (the unit repeated), crossing no text |
| V11 | low | FIXED | all frames: nothing above luma 80 outside x 96-1824 except single star points (at most 1 px) |
| V12 | low | FIXED | 72-168: unit and copies are square-ended blocks of 48-50 px at a pitch of about 54 px; 24 blocks from x 380 to 1698 at frame 168 |
| V13 | high | FIXED | 0: disc x 741-1558 and y 72-890, centre (1150, 481), radius 409; along column 1150 the core begins at y 481 (the centre) and the shell boundaries fall at about 116, 297, 360 and 409 px from it; the floor of the cut is a sector with its apex at the centre and the cut ends inside the disc. Layers are concentric about the centre |
| V14 | medium | FIXED | 0, 150, 215, 240, 278: ground band at (55-98, 45-78, 36-58), brown throughout, warming at the end; no blue |
| V15 | medium | PARTLY (still medium) | 200 against 278: air and sea arrows lose about a quarter of their length from the tail and the ground arrow grows to the longest; the shortening is visible. The transfer itself is six radial streaks per layer (218-252) that hatch across the arrows (V23) |
| V16 | medium | FIXED | 150, 226, 278: no radial streaks at the pole. The polar cap is now a flat grey-blue haze about 250 px across, just above the wedge's apex (low, not raised separately) |
| V17 | low | PARTLY | 160-278: air and sea leaders end on the cut at the lower-left rim; core and ground leaders still cross about 300-450 px of globe surface |
| V18 | low | PARTLY (now medium) | 0, 278: walls carry a lit lip and some fall-off but are plain dark slivers; seen from 78 degrees above the equator the walls are nearly edge-on, so the cut reads as a flat pie slice laid on the globe more than as a section with depth. Against S01 this is the weakest part of the picture |

Count: 11 fixed, 7 partly (V01, V06 replaced by V26, V08, V09, V15, V17, V18), 0 not fixed, 0 worse. V01 is listed
as partly because the glyph was added, but its new behaviour carries the only high defect (V25).

## 3. New defects

### Shot 14 (11.6 s)

| id | sev | frames | what I see | fix a maker could apply |
|---|---|---|---|---|
| V19 | medium | 33-278 | `NOT FINAL` is set in the eyebrow role (letter-spaced grey capitals, top left, the same role as `THE SKY` in 21), above `spin cannot vanish`. The words are intended copy (plan row 14: "2.4 [final] words 'not final'", script "the stop would not be final"), but the plan does not make them a title. As a held, grey, capitalised line at the top of the frame they are the standard form of a draft watermark; a viewer who misses the narration for a moment reads the clip as unfinished | set `not final` in the label role, lower case, as the first line of one two-line statement with `spin cannot vanish` (same face, same colour), or attach it to `ground: stopped` on the same leader so it qualifies the stop; do not use the eyebrow role for it |
| V20 | medium | 226-278 | `spin is conserved` takes the slot and leader of `ground: stopped`, so it labels the ground alone ("ground: spin is conserved"). What is conserved is the total carried by air, sea, core and ground; the ground's own spin is precisely what changes. The ground layer also loses its name once the old label fades | attach `spin is conserved` to a brace or bracket spanning all four arrows (or set it under `spin cannot vanish` as the conclusion), and keep the ground identified by position between `sea` and `core`; no new string needed |
| V21 | low | 0-5 | A vertical seam at x 1149 down the core and down the sea and air bands at the foot of the cut: column difference 17.9 against a median of 4.6 in the sea band, 3.8 times the median in the core; it drifts right with the texture scroll and is gone by frame 6, so it is seen on the first frame of the shot | make the cut-face textures wrap without a join, or start the scroll some frames before frame 0 |
| V22 | low | 0-278 | The ground's texture never moves (best shift 0 px between frames 20-30 and 266-276), while sea and core textures scroll east at about 0.4-0.7 px a frame. Correct while the ground is stopped; after the hand-back the arrow says the ground turns but its material stays still (section 11 rule 3: motion in the material itself) | start a slow east drift of the ground texture with the ground arrow, in proportion to its length |
| V23 | low | 218-252 | The hand-off is drawn as radial streaks running across the layers and across the arrows, forming a hatch. Physically the spin is passed on by drag at the boundaries, not by matter flowing from the sea into the rock; the streaks suggest the latter | move the transfer along the boundaries (a glow running east along the sea-ground and core-ground interfaces into the ground arrow) and keep it off the other arrows |
| V24 | low | 0-278 | The sea is a complete shell about 17 per cent of the radius thick under the continents (the land texture lies over it at the cut lip), and the core is about 0.28 of the radius. `schematic, not to scale` is on screen, so this is not a truth failure, but "sea under the land" is a picture a teacher would correct | thin the sea band and break it where the surface at the lip is land, or accept and keep the scale note visible for the whole shot (it is) |

Checked and correct in 14: the base picture is complete at frame 0; clouds drift over a still surface; the surface map is not
mirrored (Greenland lies counter-clockwise, that is east, of the Canadian Arctic islands seen from above the North Pole); every
arrow is east (counter-clockwise from above the pole: rightward at the bottom of the floor); no arrow ever points west. Cues:
`not final` from about frame 33, `spin cannot vanish` 61, air 114, sea 131, core 147, ground arrow head 205-212,
`ground: stopped` fading 212-226, `spin is conserved` amber by 240, held 1.6 s to the end. Caption zone clear; largest frame
difference 4.5 (frame 250, grain level 4.1); largest second difference of mean luma 0.14. Legible at 640 x 360.

### Shot 21 (11.1 s)

| id | sev | frames | what I see | fix a maker could apply |
|---|---|---|---|---|
| V25 | high | 66-114 | The "fixed" star slides. Its glyph is at (1699, 372) at frame 66 and (1714, 655) at frame 114: 283 px, about a quarter of the frame height, in the same 2 s as the turn, then it stays. The Sun does not move. A viewer sees the Sun fixed and the star travelling with the Earth, which is the opposite of the shot's fact (amendment 1 clause 3: the star's direction does not change; plan row 21: "fixed star dots"). Keeping the line horizontal is right as a direction, but a glyph at a finite place on screen is read as a place | keep the star glyph still on screen. Put it at the right frame edge as the head of an arrow pointing off frame (a distant star), and show its direction by two parallel dashed lines, one from the start position (V27's remnant already is one) and one from the end position. A glyph kept still at a finite place would tilt the line; to hold the tilt under 1 degree over 283 px it would have to sit about 16,000 px away, so off frame is the only true option |
| V26 | medium | 100-265 | The travelled arrow is a short straight cyan arrow from an unlabelled dot straight down into the Earth's north limb. It reads as something falling onto the planet, not as the Earth's path round the Sun | brighten the dashed orbit from the start dot to the Earth's trailing edge as the travelled path and put the arrowhead beside the Earth, pointing along the orbit, not into the disc |
| V27 | low | 80-200 | The original mark-Sun-star line stays as a faint dashed line (luma about 100) through the Sun, ending in empty sky where the star was; unlabelled, it reads as a second Sun line | either fade it with the end of the turn, or keep it deliberately as the first of the two parallel star directions in the V25 fix |
| V28 | low | 72-84 | The 6 px start dot lies on the Earth's disc while the planet moves off it | draw the dot under the Earth layer, or bring it in after the Earth has left it |

Checked and correct in 21: the Earth and the Sun are present at frame 0; `THE SKY` by about frame 20; mark, star line and
Sun on one line at frame 66; spin and orbit both counter-clockwise from above the pole (the mark goes right, up, left, down;
the Earth moves down from the left of the Sun); the mark meets the star line at frame 114 and `23 h 56 min` appears from frame
121; the Sun line and `angle exaggerated` appear from about frame 202 (cue 8.10 s); the mark reaches the Sun line at about frame
211 and `24 h` fades in from 212, full by 220. The Earth texture turns with the mark: frame 196 rotated 24 degrees
counter-clockwise about the pole best matches frame 222. Caption zone and title-safe clear; largest frame difference 6.0 (frames
93-101, the turn); largest second difference of mean luma 0.09. Legible at 640 x 360.

### Shot 11 (7.04 s)

| id | sev | frames | what I see | fix a maker could apply |
|---|---|---|---|---|
| V29 | low | 72-168 | The blocks are about 10 px tall with 4-6 px gaps over a white shaft; at 640 x 360 the 24 copies read as one dashed line and cannot be counted. The ratio is earned at full size and by the laying animation, not on a phone | make the blocks about twice as tall with clean gaps (no shaft showing through them), so 24 separate pieces survive downscaling |
| V30 | low | 60-70 | `escape speed` starts its travel behind the planet: its first letters are hidden by the limb and the unit arrows as it fades in | start the label's travel at the right edge of the limb |

Checked and correct in 11: the planet, its unit arrows (counter-clockwise: down on the left limb, up on the right, rightward at
6 o'clock, so east) and the unit are complete at frame 0; the long arrow grows from about frame 64; blocks laid 72-92 (2 at
frame 72, 10 at 80, 18 at 86, 23 at 90, 24 by about 92); no passing counts appear; `24 x` appears at frame 95 (3.96 s), 0.21 s
after the narrator's "twenty-four" and after the last block; the ground label fades in 118-126; nothing in the caption zone;
largest frame difference 5.1 (frame 73); largest second difference of mean luma 0.13. Escape speed over the equator's speed
is about 11.2 / 0.465 = 24.1, so the drawn 24 : 1 is true. Legible at 640 x 360.

## 4. Caption zone and title-safe

On every frame of all three clips: no pixel above luma 120 in rows 929-1080 or outside x 96-1824; above luma 80 at most 4 px in
the caption zone and at most 1 px outside title-safe, all of them single star points of the ground plate.

## 5. The look itself

The v2 high defect is gone: 14's cut-away is now a true section, and the textured, moving sea and core next to a still ground
is the first place in this lane where the material itself carries the fact (section 11 rule 3). 11 now draws both speeds on
the planet. These are real changes and both shots are NEAR. Neither reaches MEETS: 14 is let down by its type (a draft-looking
eyebrow, a misattached conclusion) and by flat, edge-on walls; 11 by a small planet and an empty upper right. 21, which was the
closest to the reference in v2, has gone backwards on truth: the star glyph that v2 asked for was added in a way that moves it.

## 6. What must change before roll-out, in order

1. 21: stop the star from moving on screen (V25); the star direction is shown by parallel lines to an off-frame star, not by a
   glyph that travels with the Earth. Then redraw the travelled arrow along the orbit beside the Earth (V26) and settle V27.
2. 14: move `not final` out of the eyebrow role (V19) and attach `spin is conserved` to all four arrows, not to the ground (V20).
3. 14: make the hand-off a flow along the layer boundaries and let the ground's material start to move with its arrow (V15,
   V22, V23); consider a lower viewpoint (about 30-45 degrees above the equator) so the walls show depth (V18).
4. 11: give the planet more of the frame or bring the ratio into the empty upper right (V09); thicker, countable blocks (V29).
5. 14: remove the seam at frame 0 (V21). Then a fresh independent look at all three, since the bar asks for one MEETS.

## 7. What I could not verify
- Sound and narration sync beyond the cue times in the shot specs (clips have no audio).
- That the terminator in 21 turns with the Sun's changed direction after the orbit step (not measured).
- That the 360-degree turn in 21 ends with the texture in its starting orientation (only the last 24 degrees were measured).
- Exact arrow angles in 14 (the maker's 76, 54 and 66 degrees were not measured; only the visible shortening was seen).
- The shots in the cut next to the Earth plates; a platform re-encode at 8 to 12 Mb/s; colour-vision simulation; the rights
  record of the maps used in the insets.

Counts of open defects (new plus carried, at current severity): high 1 (V25); medium 6 (V09, V15, V18, V19, V20, V26); low 10
(V08, V17, V21, V22, V23, V24, V27, V28, V29, V30).
