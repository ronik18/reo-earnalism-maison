# Independent review: look proof v4 (shots 14, 21, 11), 17 December 2026

Reviewer: an independent Claude sub-agent that did not make this work. No repository file other than this one was written.
Nothing was re-rendered and no provider was called.

## What was reviewed and how
- Clips in the maker's scratch folder `look/v4/`: `shot-14.mp4` (279 frames), `shot-21.mp4` (266), `shot-11.mp4` (169); all
  1920 x 1080, 24 fps. The sha256 of each was checked before review and equals the value in the README "Look proof v4" section
  (`e9a52da1...`, `2a908a96...`, `37311809...`). Frame counts checked with ffprobe `-count_frames`.
- Every frame decoded and measured by script; every 6th frame saved and looked at, plus every frame or every 2nd frame around
  the turn (21: 60-120, 196-226), the hand-off (14: 196-278) and the laying of the blocks (11: 64-100). Full size and 640 x 360.
  Frame numbers are 0-based (t = frame / 24). Scratch crops only in `compare/look-v4/`.
- Measured: in 21, the rows of both star lines and their arrowhead tips against the Sun's centre on every frame; the mark's
  origin and the Earth's vertical extent; best rotation of the Earth texture between frames 66, 114 and 265; fade-in of each
  label (mean level in its box). In 14, the label and statement fades, cyan pixel counts per arrow band, the ground's floor
  texture shift against the static wall (frame pairs 150-278), the column-difference seam test on frames 0-8. In 11, the
  brightness profile along the bar at full size and at 640 x 360, block count per frame, label fades. In all three: pixels above
  luma 120 in rows 929-1080 and outside x 96-1824 on every frame; mean absolute frame difference on every frame.
- Judged against `look-spec-v1.md` (sections 7, 8, 11), the v3 review (same ids and scale), plan v4 rows 11, 14, 21 and its
  amendment 1 (third clarification on shot 21), and the README "Look proof v4" claims, which were tested, not taken.

Scale as before: MEETS = at the reference on look and truth with no high defect; NEAR = at most one attribute below, no high
defect; BELOW = anything else.

## 1. Verdicts
| shot | verdict | premium documentary as is | reason |
|---|---|---|---|
| 21 | NEAR (low end) | no | The v3 high defect is gone: both star lines stay on the Sun's row within 1 px on every frame 48-265 and nothing for the star moves; the end picture states the right fact (star direction unchanged, Sun direction turned, `23 h 56 min` on the star line, `24 h` on the Sun line). Below on clarity: the angle arc overshoots the star line into `23 h 56 min` (V31), the first star line floats in empty sky through the Sun with no star shown (V32), the travelled path still reads as an arrow dropping onto the planet (V26) |
| 14 | NEAR | no | The statement now reads as three lines of text, not a stamp (V19 fixed); the viewpoint at 50 degrees shows the cut as a section; no seam. Below: the hand-off glow floods the sea and air bands for about 1 s and hides the arrowheads (V33), and the ground has no name for the last 2.6 s, the moment the conclusion is about it (V20) |
| 11 | NEAR | no | The two speeds are on the planet, the 24 blocks are separable at phone size, labels clear. Below: the middle of the frame is still empty and `24 x` floats with no bracket (V09); the blocks alternate bright and dim, so what stands out is 12 pieces, not 24 (V35) |

Roll-out bar (section 11: all three NEAR or better, no high defect, at least one MEETS): **not met.** No high defect remains
and all three are NEAR, but none reaches MEETS. Shot 21 is close to BELOW: two of its three medium defects are new in v4.

## 2. Status of the v3 open defects
| id | v3 sev | status | frames; what I saw or measured |
|---|---|---|---|
| V01 | medium | PARTLY | 0-265: no glyph now (correctly, see V25), but the plan's "fixed star dots" are not drawn at all; nothing on screen says what the two arrows point at (see V32) |
| V06 | low | NOT FIXED | merged into V26 |
| V08 | low | FIXED | 0-168: a dimension mark with end ticks spans the unit block (x 420-470); the unit is also the only white-filled block. The ticks (about 3 px) vanish at 640 x 360; the white fill still marks the unit |
| V09 | medium | PARTLY (still medium) | 168: planet radius about 250 px (23 % of frame height); `24 x` at x 1330-1570, y 320-432, 250 px above `escape speed` and 330 px above the bar, with no bracket or leader (plan: "bracket '24 x'"); x 700-1300, y 250-700 empty on every frame |
| V15 | medium | PARTLY (still medium) | 196 against 278: air arrow loses about a quarter of its length from the tail, ground arrow grows; visible. The transfer is now on the boundaries but floods the bands (V33) |
| V17 | low | NOT FIXED | 0-278: core and ground leaders cross 250-400 px of globe (maker agrees) |
| V18 | medium | PARTLY (now low) | 0, 150, 278: viewpoint 50 degrees; both walls visible with thickness (sea wall about 50 px, ground wall about 220 px); faces are plain dark fills with faint strata |
| V19 | medium | FIXED | 34-44 `not final`, 62-72 `spin cannot vanish`, 226-236 `spin is conserved` (amber): one left edge (x 112), lower case, white label role, 84 px pitch; no eyebrow. At 640 x 360 it reads as a statement, not a watermark. Residue: `not final` has no subject on screen; the narration carries it |
| V20 | medium | PARTLY (still medium) | 226-278: the conclusion is no longer on the ground's leader; the four arrows brighten together for about 0.6 s as it lands (cyan counts rise in air and sea bands 224-240). But `ground: stopped` and its leader fade out on 208-216, so from 216 to 278 (2.6 s) the ground layer has no name while the statement about it is on screen; the only tie between statement and layers is the brief glow |
| V21 | low | FIXED | 0-8: largest column difference in x 1050-1250, rows 520-800 is 6.7-7.5 against a median of 5.1-5.7 (ratio at most 1.35; v3 3.8); no seam at the cut's centre line |
| V22 | low | PARTLY | floor patch x 1020-1260, y 648-672 against the static wall: relative shift 0 px before frame 236, then +3, +6, +1 px over 236-250, 250-264, 264-278 (about 10 px east in 1.75 s; correlations 0.33-0.71 because of the glow). Measurable, not visible by eye at speed |
| V23 | low | FIXED | 226-262: no radial streaks; the glow follows the air-sea, sea-ground and core-ground arcs. New problem with it: V33 |
| V24 | low | NOT FIXED | sea shell continues under the land and up both walls to the pole; `schematic, not to scale` on screen all shot |
| V25 | high | FIXED | first line rows 372-374 at frame 60 (Sun centre y 373.2), 367-369 at 114 (367.7), 359-361 at 198 (360.1), 354-356 at 264: the line stays on the Sun's centre within 1 px; the 18 px common drift is the camera push, which moves the Sun the same way. Second line appears on frame 94 (rows 656-657), then 655-657 at 114 and 647-649 at 264; its distance from the first grows 288 to 293 px, the push's scale (arrowheads 1775 to 1801). No glyph on any frame. The mark lies on the second line at 114 (origin row 654). Texture after the turn: frame 114 best matches frame 66 at 0 degrees (r 0.87): one full turn against the stars. Frame 265 is 24 degrees counter-clockwise of 114, the mark lies on the Sun line, `24 h` fades in 213-223. The fact is drawn right |
| V26 | medium | NOT FIXED | 96-265: what reads is a 90 px cyan segment from the start dot (570, 367 at frame 114) straight down to the north limb (y about 459) with a chevron at y about 405 pointing down into the disc. The dashed orbit ahead of the Earth is not visible after the step. Same reading as v3: something falling onto the planet |
| V27 | low | FIXED | no faint ghost; the first line is kept at full ink with an arrowhead. Its new reading is V32 |
| V28 | low | FIXED | the start dot first shows on about frame 96, when the Earth's top limb is already below it |
| V29 | low | PARTLY | 168 at 640 x 360, along the bar: 24 blocks with dips to luma 72-93 between them; separable. But see V35 |
| V30 | low | FIXED | 73-168: `escape speed` box starts at x 1330, more than 600 px from the limb |

Count: 8 FIXED (V08, V19, V21, V23, V25, V27, V28, V30), 7 PARTLY (V01, V09, V15, V18, V20, V22, V29), 4 NOT FIXED
(V06, V17, V24, V26), 0 WORSE.

## 3. New defects
| id | shot | sev | frames | what I see | fix |
|---|---|---|---|---|---|
| V31 | 21 | medium | 200-265 | The angle arc between the Sun line and the second star line does not stop at the star line: it crosses it at about x 1125 and runs about 20 px further down, touching the top of the `6` in `23 h 56 min` (crop at 3x, frame 265). This is the maker's 18 px end offset made visible, and a line striking a label (spec section 7) | end the arc on the drawn star line (clip it there, or put its vertex where the line was laid, the Earth's place at frame 114); move `23 h 56 min` left or down so it clears the arc by 20 px or more |
| V32 | 21 | medium | 96-265 | After the Earth leaves, the first star line begins in empty sky at x about 785-790, about 215 px right of the start dot, and passes exactly through the Sun's centre on every frame. With no Earth at its tail and no star at its head, at the end it reads as a ray from the Sun or a second Sun line, not as "the star's direction from where the Earth was". Neither arrow is identified as pointing at a star (plan row 21: "fixed star dots") | draw the first line from the start dot (dim where the Earth was); add the plan's star dots as two small still marks just beyond the two arrowheads at the frame edge (same star, parallel lines, so nothing tilts); keep both still relative to the Sun as now |
| V33 | 14 | medium | 232-262 | The hand-off glows are the same sky blue and nearly the width of the arrows. For about 1 s they cover the sea and air bands: the floor shows six or seven parallel blue arcs, the air and sea arrowheads cannot be told apart from the glows (frames 238-256), and the sea texture disappears. The shortening that carries the fact happens under this wash | make the glow a thin line of light (4-6 px, lower alpha, a whiter tone) riding exactly on the interface; draw the arrows and their heads above it; keep the sea texture visible |
| V34 | 14 | low | 0-278 | `not final`, as the first of three stacked lines, is a fragment without a subject; with the narration missed it reads as a heading | acceptable as is with the narration; optionally hang it on `ground: stopped` (`ground: stopped, not final` is not a plan string, so only position can do this) |
| V35 | 11 | medium | 91-168 | Blocks alternate in lightness: at 640 x 360 twelve blocks at luma about 225 and twelve at about 142. What stands out is 12 bright pieces, so a viewer who counts what is visible gets 12 for `24 x`; only the unit and every second copy look like the unit | give all 24 copies the unit's lightness and keep the clean dark gaps (now 72-93); if grouping helps, a small tick every sixth block |
| V36 | 11 | low | 67-91 | The long arrow shoots out in 10 frames (67-77) and the 24 blocks are laid in 10 frames (81-91, 0.42 s; v3 about 20 frames). The repetition of the unit is too quick to be seen as counting | lay the blocks over about 1 s, ending before `24 x` (fades in 91-99, cue 4.0 s) |
| V37 | 21 | low | 213-265 | `24 h` sits 6-7 px below the first star line (figure top about y 362, line at 355) | lower it 15-20 px or move it right of the Sun line's midpoint |

Checked and correct: caption zone (rows 929-1080) and outside title-safe have no pixel above luma 120 on any frame of the
three clips. Largest mean frame difference: 21 5.7 (the turn, grain level about 4.1), 14 4.3 (hand-off), 11 5.3 (arrow growth);
no flicker. 21: label fades 115-125 (`23 h 56 min`, mark on line at 114), 196-205 (Sun line and `angle exaggerated`), 213-223
(`24 h`, held 1.75 s); the lit side stays toward the Sun through the turn (frames 66, 78, 90, 102). 14: `spin is conserved`
held 1.8 s (236-278); every arrow east. 11: `24 x` 91-99, after the last block; ground label 117-129; 11.2 / 0.465 = 24.1, so
24 : 1 is true. Every on-screen string in the three clips is a plan or amendment string. Legible at 640 x 360.

## 4. The three changed tests (question d)
Read in `docs/media-studio/render/vector/tests/test_pictures.py` (v4) against the v3 file in commit `10f03beb`.
1. **Star (21).** Old: a glyph exists at 4.0 s, 6.0 s and the end, beyond the Sun, *on the line from the Earth* (its y equal to
   the Earth's y), the line ends at it, no ghost ring. The y condition is what made the glyph move: the old test asserted the
   defect. New: no glyph on any frame; both lines horizontal, ending at the frame edge beyond the Sun and starting left of it;
   each line has one position for the whole shot (sampled every 2nd frame); rows equal the Earth's start and the Earth at the
   sidereal cue; offset over 200 px; arrival times; no ghost ring; start dot only after the Earth has left. **At least as
   strict, and stricter on the fact that matters (stillness).** Not covered by either: that something identifies a star (V32),
   and that the angle arc ends on the star line (V31).
2. **Crust (14).** Old: on every frame a ground label (`ground` or `conserved`) at alpha 0.4 or more and the ground leader
   present. New: the label and leader only up to the arrow's start plus 0.5 s; after the label cue only that an `arrow-ground`
   primitive exists (no alpha, no text); nothing at all between those two times. **Weaker: a check was lost.** The v3 test passed
   on the misattached conclusion, which the review rejected; the fix was to keep the ground named some other way, not to drop the
   requirement. The clip shows the result: no ground name on frames 216-278 (V20).
3. **Title (14 vs 11, 21).** Old: an eyebrow in all three. New: an eyebrow required in 11 and 21, forbidden in 14; the
   strings-from-the-plan and no-title-role checks are unchanged. Plan row 14 has no title, so the new assertion matches the plan
   and pins a fact. **At least as strict.**

## 5. What must change before roll-out, in order
1. 21: end the angle arc on the star line and clear `23 h 56 min` (V31); start the first star line at the start dot and show
   the star as still marks beyond the arrowheads (V32).
2. 21: redraw the travelled path so the arrowhead is not aimed into the disc (V26), for example the path along the orbit
   beside the Earth's left limb with its head level with the Earth's centre.
3. 14: thin the hand-off glow and keep arrowheads above it (V33); keep the ground named to the end, by its label or a
   leader to its arrow (V20), and restore a test that the ground is named on every frame.
4. 11: equal-lightness blocks (V35), laid over about 1 s (V36); tie `24 x` to the bar with the plan's bracket and use the empty
   middle (V09).
5. Add tests: arc ends on its line; no line crosses a label's box; each arrow's head stays visible through the hand-off.
   Then a fresh independent look at all three; MEETS on at least one is still required.

## 6. Not verified
- Sound and narration sync (clips have no audio); cue times compared only with the shot specs as the v3 review reported them.
- Exact arrow angles in 14 and the maker's 22-of-76-degree shortening (only the visible shortening was seen).
- That the hand-off glow runs east: stills show its position on the boundaries; its direction of travel was not measured.
- The ground-material turn in 14 beyond the noisy 10 px measured; the renderer's own figures were not reproduced.
- The orbit law in 21 (phi = theta x rot / (360 + theta)) beyond the 24 degree end rotation; the terminator's angle after
  the orbit step was looked at, not measured.
- The tests were read, not run. The shots next to the Earth plates; a platform re-encode; colour-vision simulation; the
  rights record of the maps.

Open defects at current severity: high 0; medium 8 (V09, V15, V20, V26, V31, V32, V33, V35); low 8 (V17, V18, V22, V24,
V29, V34, V36, V37). V01 is carried inside V32 and V06 inside V26.
