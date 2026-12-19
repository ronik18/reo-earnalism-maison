# Independent review: package E finished composite shots 36, 40, 42, 43 and 45 (Earth flagship)

Reviewer: independent visual reviewer (did not make the clips). Date: 18 December 2026.
Scope: the five maker's clips in `production/audiovisual/earth-stops/media/composite-packageE/`, judged as clips. A clip verdict
here is never a shot acceptance, a film acceptance or a rights clearance. Nothing in the repository was edited.

## Verdicts

| Shot | Verdict | Open findings |
|---|---|---|
| 36 | ACCEPT AS A CLIP | Low only (R36-01, R36-02, R36-03) |
| 40 | ACCEPT AS A CLIP | none of its own (cross-shot note X-02) |
| 42 | ACCEPT AS A CLIP | Low only (R42-01, plus a plan departure to record) |
| 43 | FIX NEEDED | R43-01 Medium; R43-02, R43-03 Low |
| 45 | FIX NEEDED | R45-01 Medium (needs the principal's ruling on the geometry); R45-02 to R45-05 Low |

## Integrity (checked first)

- sha256 of all five files equal the brief's values; decoded frame counts 159, 142, 146, 211, 267 equal timing v5 (`frames` of shots
  36, 40, 42, 43, 45). ProRes 422 HQ, 1920x1080, yuv422p10le, 24 fps, tagged tv range, bt709 primaries, transfer and matrix.
- Plate windows (from the frame records) against the independent 4K plate review: PL-6 windows 3657 to 3840 px wide (limit: at least
  3200 wherever the Arctic is in the window, zoom at most 1.2; largest zoom used 1.05); PL-5 windows 3694 to 3840 px (limit: to 1920).
  The black extension past the plates' left edges is declared and measured constant in the manifests.
- Rebuild: I cut the 4K plates by the recorded windows (black pad, Lanczos to 1920x1080) and differenced against decoded frames in boxes
  away from overlays (shot 36 frames 0, 57, 86, 87, 120, 158; 40 frames 0, 141; 42 frame 145; 43 frame 120; 45 frames 0, 214). Mean
  difference 1.0 to 1.5 8-bit levels, p99.9 11 to 12, maxima 18 to 38 at ice edges, snow and coasts; the larger values in some boxes
  were located on overlay strokes, not on the plate. That is 4:2:2 chroma at sharp colour edges plus my 8-bit RGB conversion; no
  geometric offset, level or colour shift. I could not reproduce the maker's "0 differing pixels before encoding" (no pre-encode frames
  are stored); the encoded result is consistent with it.
- No pop or flicker: per-frame differences are steady through every move; the only spikes are the planned plate cut inside shot 36
  (frame 87) and the start of shot 42's closing move (frame 97).
- Dark areas at 8x gain: PL-6's dark upper disc and sky are clean. PL-5 (shot 36, frames 87 to 158) shows the plate's carried vertical
  terminator line and 8-bit contour steps near the terminator at 8x gain (4K review P4K-03 and PL-5-1); invisible at 1x, the push is
  only 1.0 to 1.04. No action for the clip.

## Findings

Severity: High / Medium / Low. Frames are clip frames from 0; seconds = frame / 24.

### Shot 36

- **R36-01 Low, frames 134 to 150 (5.58 to 6.25 s).** The "question mark pulses" cue is a separate thin ring (radius 8 to 26 px, one
  cycle) about 24 px to the right of the '?' at about x 640, y 370; it reads as a stray small circle rather than as the question mark
  pulsing, and at 390 px wide it is about 5 px across. Fix: pulse the '?' glyph itself (brightness or scale), or centre a larger ring on it.
- **R36-02 Low, frames 104 to 158.** The tag 'schematic' stands alone at x 110, y 610, under 'spin: none', away from the dial it tags; it
  reads as a third line of the statement ("spin: none / schematic"). Fix: set it against the dial (under it, within about 20 px), or drop
  it (a gauge without numerals reads as schematic).
- **R36-03 Low (plan departure, not a viewer defect).** The plan row asks for "a different crop and a slow drift on the second" plate;
  PL-5 is pushed 1.0 to 1.04 like PL-6. Record it; no change needed.

Declared items (question 3), judged:
- The hard cut from PL-6 to PL-5 at frame 87 falls on the first frame of 'without' (87 to 93), as the plan row says; the title, question
  and credit Basis lines hold their places across it. Not a defect: it is the planned cut and the narration carries it.
- Credit swap at the cut: frames 0 to 86 show 'sea ice added from a / separate composite' above the Basis lines; from frame 87 the ice
  lines leave and 'night side lightened' appears below them; the Basis lines do not move. Correct for each plate's record.
- The cloud caption is absent: correct for a plate without a cloud layer (amendment 6 reading 11; contract es09 item 1's parenthesis).
- Dial and 'spin: none' fade in from about frame 104 and are full by about 114, at 'the' (108), right after 'spin' (95 to 105): it reads
  as the answer to the spoken 'spin'. Acceptable.

### Shot 40

No finding of its own. The four contract labels arrive on 'limiting' (22), 'flow' (52), 'forecast' (79) and 'planet' (100; 'without'
is 108). Question 4: read as one hedge, not clutter: four short lines in one column, one role, spoken order, all left of the globe, and
the last label lands as the narrator says "a planet", which is its first two words. Cap heights about 35 px (about 7 px at 390 wide).
The drift is to the right as the plan says (about 30 px over the shot). See X-02 on "lower third".

### Shot 42

- **R42-01 Low, frames 96 to 145 (4.0 to 6.08 s).** The closing move starts at full speed at frame 97 after a 96-frame hold (no ease-in)
  and at the cut becomes shot 43's slower leftward drift. At normal playback it is a gentle start (the limb moves about 0.5 px a frame);
  still, a "linear ease" is not an ease. Fix: ease in over the first 8 to 12 frames.
- **Plan departure to record (not a viewer defect).** Amendment 6 reading 11 says a 1.0 s dissolve between two crops in the pause. Built
  as one continuous zoom 1.0 to 1.05 about the globe's centre from 4.0 s (during "give no answer about the field") to shot 43's opening
  window. Question 5: smooth (constant rate, no stepping), and the cut 42 to 43 is clean: the limb on row 540 is at x 701 and 1738 on
  42's last frame and 700 and 1739 on 43's first; at row 300, 946 and 949; radius differs by about 0.5 px. I judge the move better than
  the dissolve (no double globe), so acceptable as built once recorded.
- 'no answer' is anchored to 'answer' (frame 98); "Not answered:" at 'For' (5) and 'a core with no spin' at 'core' (18). Panel text cap
  about 35 px (about 7 px at 390 wide). Wording word for word.

### Shot 43

- **R43-01 Medium, frames 103 to 210 (4.3 to 8.8 s), at 1920 and 390.** The two bulges do not read as two bulges toward and away from the
  Moon. The outline (a 572, b 522 px) round a globe of about 516 px radius is 6 px off the limb at the sides and about 56 px at the tips,
  and both it and the ring are clipped to y 200 to 929, so what shows is two thin blue arcs ( ) nearly concentric with the limb. The
  dashed Moon ring (545 px) runs inside the outline, so the Moon marker (about x 700, y 310) sits inside the water outline; the blue
  outline reads as an orbit or halo. At 390 px wide the outline is a 1 px halo with no lobe shape. The accepted shot 44 that follows
  draws the opposite relationship (the Moon well outside a clearly elongated bulge), so the pair is inconsistent. What does work: the arc
  on the Moon's side brightens at 'one' and the opposite arc at 'far', the labels 'not to scale' (leader to the Moon), 'exaggerated' and
  'near side' (leaders to the outline) and 'far side' are clear and word for word. Smallest fix: the Moon is fixed at 155 degrees and the
  ring is clipped anyway, so put the Moon outside the near tip (ring radius about 610 px; the marker then sits at about x 670, y 285),
  and make the lobes read as water (a light translucent fill between the limb and the outline, or a larger a minus b).
- **R43-02 Low, frames 165 to 193.** 'far side' and the far-lobe highlight arrive at frame 169 (7.04 s) for the word 'far' at 193
  (8.04 s): 1.0 s early, during "and one on the". The reading-tail rule forced it and the manifest records it; it reads as anticipation,
  not as a contradiction. This shift was not among the maker's declared items. Accept or have it ruled.
- **R43-03 Low, frames 169 to 210.** The 'far side' leader ends at the upper end of the right arc (about x 1665, y 283), about 46 degrees
  from the far tip (about x 1738, y 782), where the arc is clipped; it points at the top of a bracket rather than at a bulge. Fix: end
  it nearer the far tip, with the label in the right margin.

Question 6: the title leaves at frames 151 to 159 (on "near"), before 'far side' arrives; the five-item limit holds. The fixed Moon
angle is right for the words. The highlights carry 'one' and 'far' without text. Toward and away: the side arcs are placed correctly
(the near arc on the Moon's side), and 'not to scale' and 'exaggerated' carry "schematic, not to scale". The lobes themselves do not
read (R43-01).

### Shot 45

- **R45-01 Medium, frames 39 to 266 (1.6 to 11.1 s); needs the principal's ruling on geometry.** The Moon's ring (radius 510) is about
  19 px outside the 491 px globe, and the Moon marker (radius 19, dark halo to 24) overlaps the limb glow on the whole lap (for example
  frame 120 lower left, frame 141 at the bottom). The bulge outline (536 by 492) passes outside the ring at the tips, so the Moon always
  sits inside the water outline. The solid blue ellipse is the most visible closed curve round the planet and reads as the orbit, with
  the dashed ring and the Moon inside it. The elongation (9 per cent) shows only as a slightly oval halo, and at 390 px no lobes read.
  Coming straight from the accepted shot 44 (Moon far outside a clearly elongated bulge), the relationship flips across the 44 to 45
  cut. Contract es10's words are met (Moon circling, bulges following, coast fixed, schematic). The physics of the motion is right (see
  question 2). Why this is a ruling and not a simple fix: with the full disc at R-D4 fill (radius at least about 470 px) and a ring that
  stays in a 1080-high frame, a ring outside exaggerated tips does not fit. Options, smallest first: (a) a light translucent fill between
  limb and outline plus the 'exaggerated' label on 45, so the outline reads as water and the dashed ring as the orbit, accepting the
  Moon inside the tips as schematic; (b) a smaller Moon marker (radius about 10) so it clears the limb; (c) the Moon's circling in a
  small inset with the bulges on the globe.
- **R45-02 Low, frames 101 to 109 and 195 to 203.** Nothing marks the moment a bulge "meets" the coast. The geometry is right (the Moon
  passes the coast's direction, about 184.5 degrees, at frame 105, the cue 'meet'; the far tip passes it at about frame 199, on
  'tide'/'about'), but the coast highlight fired at 'coast' (91) and simply holds, and the outline never reaches the marker, which is
  148 px inside the limb. Fix: a short second pulse on the coast marker at frames 105 and about 199.
- **R45-03 Low, frames 39 to 266.** The tag 'schematic' (x 110, y 700) stands 76 px above the credit block's first baseline at the same
  left edge; at 390 px it reads as the credit's first word ("schematic sea ice added from a separate composite"), which says the wrong
  thing about the ice. Fix: move the tag beside the ring (right margin) or above 'coast'.
- **R45-04 Low, frames 103 to 107.** The Moon passes over the 'coast' leader (about x 690 to 740, y 545 to 560); for four frames the
  leader seems to end at the Moon. Harmless at speed; optional fix: route the leader so it does not cross the ring at that moment.
- **R45-05 Low.** The Moon marker's halo comes within about 6 px of the top edge (Moon at 90 degrees, about frame 246) and the bottom edge
  (270 degrees, about frame 150): outside the action-safe band. Fine on phones and computer players; note for any overscan display.
- **Plan departures to record (not defects).** No push toward the coast: the window is held at zoom 1.0 for the whole shot (the moving
  Moon gives the change; root's earlier "zoom 1.0 with a smaller ring" decision covers the framing). The Moon makes 1.07 laps, not "half
  way round at 'moves'": two coast meetings in the shot, which fits "a high tide about every 13.7 days".

Question 1 (ring radius, Moon near the edge): judged on 45 alone, the ring fits the frame (marker at least about 6 px inside every edge)
but sits too close to the planet (R45-01). For the 45 to 46 cut: 46 must open on 45's last state as well as its window. That means
zoom 1.0 with offset 260, ring 510, bulge 536 by 492 with no lag, the Moon at about 131 degrees still moving counter-clockwise at about
45.6 degrees a second, and the left-column panels, 'coast', 'schematic' and credit unit as at frame 266, or a clean exit for them. The
stored 46 starts at -30 degrees on a 545 ring around a globe 5 per cent larger, with its credit on the right. Each of those would jump.
The cut itself is NOT ASSESSED until 46 is rebuilt.

Question 2: readable. Densest frame 214 (37 words on 7 plain baselines, 4 items by the rule; my count agrees). The only new text at that
moment is row 2 (6 words, fading in from frame 212, full by about 222, on screen to frame 266, about 1.9 s at full strength). Row 1 has
had 3.4 s. Cap heights: panel text about 33 to 35 px (6.7 to 7.1 px at 390 wide), credit about 32 px (about 6.5 px). At 1920, 480 and
390 px everything reads (see the 390 px still I checked at frames 230 and 266). The two panels touch (box edges at y 300) and read as a
two-row table, as intended. Moon motion: counter-clockwise on screen. That is prograde seen from above the north pole, which is the
plate's view, so the direction is correct. Measured from the frames: 107 degrees still from frame 39 to 57; then about 1.9 degrees a
frame (45.6 degrees a second) from frame 72 to 264, steady within about 0.6 degrees per 6 frames. The bulge axis follows the Moon with no
lag, which is right for an Earth that does not turn. The ramp from rest (0.6 s from 'follow') does not mislead: the Moon has been on
screen only 0.75 s, and the start reads as "the bulges follow the Moon" starting with the words. The leader crossing: R45-04.

### Cross-shot

- **X-01 (question 7), no defect.** Luma minimum 62 (10-bit) in all five clips. Pixels below 64 per frame: 36 up to 4,643; 40 up to 4,421;
  42 up to 3,049; 43 up to 5,911; 45 up to 6,296 (0.15 to 0.30 per cent of a frame). Where: 86 to 88 per cent (36, 40, 42) and 54 to 67
  per cent (43, 45) lie left of x 760, as a thin undershoot on the dark side of text glyph and panel edges. The rest follows the ring and
  bulge strokes, the limb, and the ice and coast edges. That is encode ringing at sharp light-on-black edges, 1 to 2 codes, about half an
  8-bit level, clipped by any player. Not visible at 1x or at 8x gain in motion. No action.
- **X-02 note for root (contract es09 items 4 and 6).** The contract says "lower-third labels" (40) and "The lower third 'Not answered:
  a core with no spin'" (42). Both are built in the upper left (y 225 to 510), because the credit unit holds the lower left. The words
  and the spoken order are exact. I read "lower third" as the element's kind, not a position requirement, and judge the clause met, but
  it is root's ruling.
- **X-03 Low (typographic), all five.** The credit breaks as 'sea ice added from a / separate composite', leaving 'a' at a line end. The
  wording is root's ruling (R46-02, R57-03). Optional re-break: 'sea ice added from / a separate composite'.

## Cuts to neighbours (question 8)

Neighbour builds are the accepted hashes in `assembly/source-rulings.json` and `review-state.json` (35 roll-out 2, 37 composite-moving3,
39 fix 2, 41 roll-out 2, 44 fix 5); all hashes verified. Mean luma is Rec. 709 on 8-bit RGB, whole frame.

| Cut | Last / first frames | Mean luma | Judgment |
|---|---|---|---|
| 35 to 36 | 207 / 0 | 21.1 to 23.4 | Clean. Vector card ("Today") to the pole-on globe ("Case 3"); vector navy background (median 7.7) to plate black (0): a small, expected background step. |
| 36 to 37 | 158 / 0 | 11.0 to 43.3 | A large brightness step. The dark half-lit PL-5 globe gives way to the fully sunlit full disc, with 'Case 3' becoming 'Today'. It follows from the content and the plan (PL-5 is half lit by design; 37 is today's Earth) and I do not count it as a defect of 36. Listed for a person's real-time viewing; a few frames of dip are possible if the viewing finds it harsh. |
| 39 to 40 | 272 / 0 | 24.4 to 25.5 | Clean. 39's tag "limiting case: no motion in the core at all" is followed by 40's first label 'limiting case' at frame 22: consistent wording. |
| 40 to 41 | 141 / 0 | 28.1 to 7.6 | Clean. 41 opens on its tag over the card background. The narration's 'spin.' runs 3 frames past 40's end (timing, not picture). |
| 41 to 42 | 294 / 0 | 22.9 to 23.4 | Clean. |
| 42 to 43 | 145 / 0 | 27.9 to 25.5 | Clean: same window within about 1 to 3 px (see 42). The overlays change completely (new section): 'Not answered' and 'no answer' leave and 43's title arrives at frame 5. The credit unit is identical in place. |
| 43 to 44 | 210 / 0 | 28.2 to 10.2 | Clean as a cut. The two depictions of bulges disagree (R43-01). The Moon moves from upper left (43) to the right (44): a different diagram, acceptable. |
| 44 to 45 | 195 / 0 (extra) | 12.1 to 23.4 | Clean as a cut. 44 ends with the Moon outside an elongated bulge; 45 then shows the opposite relationship (R45-01). |
| 45 to 46 | - | - | NOT ASSESSED: 46 is SENT_BACK and being rebuilt; continuity conditions under question 1. |

Colour: composites are ProRes tv range with plate black at code 64; the vector neighbours are H.264 tv range (39 untagged). White text
in composites peaks at 242 (8-bit RGB) against 255 in vector shots; not noticeable.

## Contract v4 rows and scene items for these shots

| Item (word for word where quoted) | Carried by | Verdict |
|---|---|---|
| es09 must_show 1: "The title 'The magnetic field' over the pole-on stopped globe, then the question 'Without spin, does the field vanish?' and the dial 'spin: none'; ... (where the plan's stand-in plate without a cloud layer is used, no cloud caption)" | 36 | MET (title over PL-6 pole-on from frame 5; question at 58; dial and 'spin: none' at 108 over PL-5; no cloud caption) |
| es09 must_show 4: "The lower-third labels in spoken order: 'limiting case', 'no flow', 'not a forecast', 'a planet without spin'" | 40 | MET (words and order exact; position see X-02) |
| es09 must_show 6: "The lower third 'Not answered: a core with no spin'" | 42 | MET (exact, set as 'Not answered:' / 'a core with no spin' in one panel; position X-02) |
| es09 must_show 7: corner tags "'Case 3: no spin left' on shots 36 and 39 to 42" | 36, 40, 42 | MET on every frame |
| es09 must_not_show: field lines; field fading or surviving; 30,000 years as forecast; fate stated as settled; rotation alone creates the field; generative shot; wrong or missing tag; agency named as speaker | 36, 40, 42 | MET (none present; 36 asks a question, 42 says 'Not answered') |
| es10 must_show 1: "The title 'The sea and the Moon' with two bulge outlines labelled 'near side' and 'far side' and a Moon marker, all drawn schematic and not to scale" | 43 | MET in words; craft open: R43-01 |
| es10 must_show 3: "The stopped Earth with the Moon marker circling and the bulge outlines following it, a coast marker fixed on the ground, and the timeline panel 'every 12 h 25 min' then 'about every 13.7 days'" | 45 | MET (Moon circles, bulges follow with no lag, coast marker fixed, rows 'today: every 12 h 25 min' at 'high' and 'stopped Earth: about every 13.7 days' at '13.7'); craft open: R45-01 |
| es10 must_show 7: "Corner tags: 'Case 3: no spin left' on shots 43, 45, 46 and 48 ..." | 43, 45 | MET |
| es10 must_not_show: end-state land and sea; timescale or end state for the Moon's inward drift; the Sun's tides as if included; "The bulges drawn to scale or the Moon shown at a real distance"; "A tide figure for a real place or date"; generative; wrong tag; Phobos or Mars | 43, 45 | MET. The coast marker sits on a real coast (the Hudson Bay shore), but it is labelled only 'coast' and the panel gives the period for "stopped Earth" in general, so it is not a tide figure for that place. |
| R-D4 (shot condition): "a shot's seconds count only when the rendered planet fills at least a third of the frame area and overlay panels cover less than half of the visible planet" | all five | MET as measured: PL-6 disc radius 491 to 519 px, whole disc in frame (about 36.5 to 40.8 per cent of the area); PL-5 at about the plan's 39.5 per cent; panels and labels lie left of the limb, and ring and bulge are thin lines. |
| R-D1: "zero intervals longer than 6 s with no change on screen" | all five | MET (longest static plate: 42, frames 0 to 96, with text arrivals at 5, 18 and 98) |
| R-D5: "zero open high defects of this kind" (flicker, popping, morphing, identity drift) | all five | MET (no spikes beyond the planned cut and the 42 move start) |
| R-E5: no on-screen string naming an agency as a statement's owner | all five | MET (no agency name on screen) |
| R-A2: "zero spoken or on-screen numbers without a register row or a numbered A2 calculation" | 45 ('12 h 25 min', '13.7 days') | Both strings are the contract's own es10 wording. I did not open sources.md rows: NOT ASSESSED against the register. Credits carry no digit. |
| X-EF-H2: "... no ... reversed physical relationship or wrong annotation" | 43, 45 | OPEN as craft: the Moon inside the water outline (R43-01, R45-01). Labelled schematic, so I rate it Medium, not High. |
| Reference rows | none | The plan's reference column is '-' for 36, 40, 42, 43 and 45, and no reference row names these shots. |

## What I did not assess

- Sound, narration, music, sync by ear and pacing. A person's real-time viewing of every shot is still owed, in particular the 36 to 37
  brightness step, 42's move start, 43's 'far side' arriving 1.0 s early, and whether a first viewer reads 45's outline as water or as
  an orbit.
- The 45 to 46 cut (46 being rebuilt).
- Pre-encode frames: the maker's 0-differing-pixel claim is not reproduced, only checked for consistency (see Integrity).
- Register rows for the on-screen numbers (R-A2), rights and licence rows (R-E1, R-E2), and the plate geometry beyond the frame
  (WGS 84 flattening, R-B1): not re-measured; I relied on the plates' own review for what it covers.
- The master and any H.264 platform encode of these shots.
