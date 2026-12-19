# Independent review: look proof v5 (shots 14, 21, 11), 17 December 2026

Reviewer: an independent Claude sub-agent that did not make this work. No repository file other than this one was written.
Nothing was re-rendered, no provider was called, nothing was committed. Private reference images are cited by id only.

## 1. What was reviewed and how
- Clips in the maker's scratch folder `look/v5/raw/`: `shot-14-finished.mp4`, `shot-21-finished.mp4`, `shot-11-finished.mp4`.
  sha256 checked before anything else and equal to the README "Look proof v5" table (`1dab80d3...`, `a4d2fd71...`,
  `6e3c980f...`). ffprobe `-count_frames`: 279, 266, 169 frames; all h264, 1920 x 1080, 24 fps, no audio.
- Same method as the v4 review. Every frame decoded and measured by script (luma above 120 in rows 929-1079 and outside
  x 96-1824; mean absolute frame difference; 8 x 8 block difference at 640 x 360 to find local pops; label fade curves).
  Every 6th frame saved at full size and every frame kept at 640 x 360; every 2nd frame at full size around the events
  (21: 60-130 and 186-265; 14: 196-278 and 30-70; 11: 56-168); every frame cropped at full size for 11: 62-91, 14: 205-210.
  Frame numbers are 0-based (t = frame / 24). Word times from `timing-v2.json` (shot-relative frames).
- Measured in 21: Sun centre, both star-line rows and the mark (position and angle) on every saved frame; texture
  rotation 66 to 114 (polar cross-correlation); arc ends and label gaps at 3x. In 14: label levels, cyan in the ground band,
  floor-texture drift against the static wall. In 11: bar end and arrowhead per frame, the 24 blocks at frame 168 at full
  size and at 640 x 360, bracket rows, emptiness of the frame.
- Judged against `look-spec-v1.md` sections 7, 8 and 11, plan v4 rows 11, 14, 21 and amendment 1 (third clarification),
  the shot specs, and the v4 review (same ids and scale). Reference ids compared, by attribute: R01, R04 (globe finish,
  naturalistic colour), R02, R03, R06 (day-night boundary), S01 (labels inside a layered picture, hierarchy), S02 (motion
  informed by the subject). Maker's contact sheet not relied on.

Scale as before: MEETS = at the reference on look and truth with no high defect; NEAR = at most one attribute below, no high
defect; BELOW = anything else.

Checked and correct on every frame of all three: no pixel above luma 120 in the caption zone (max 101.7, 106.7, 100.7 in
21, 14, 11) or outside x 96-1824 (max 85). Largest mean frame difference 5.9 (21, frames 203-208, the Sun line and the
mark's last turn; grain median 4.1), 4.5 (14), 5.0 (11, laying); no global flicker. Every on-screen string is a plan or
amendment string.

## 2. Status of the v4 open defects and the maker's list
The README renumbers three ids: its "V32 (label on a line)" is the second half of v4 V31, its "V33 (first star line)" is
v4 V32, and its "V15 (hand-off glow)" is v4 V33. Statuses below use the v4 review's ids.

| id | v4 sev | status | frames; what I measured |
|---|---|---|---|
| V31 | medium | FIXED | 264 at 3x: the arc meets the Sun line at about (1125, 455) and stops on star line 2 (rows 647-649) at x 1168, no overshoot. `23 h 56 min` rows 683-734: 34 px under the line, clear of the arc |
| V32 | medium | FIXED | 114-265: star line 1 starts at the start dot (573, 355 at 264); both lines end in a still four-point star mark at x about 1805. Line 1 stays on the Sun's row (264: rows 354-356, Sun y 355.6; 114: 367-369, Sun 367.9). Residual: the marks are small and two of them can read as two stars (low, kept in V42) |
| V26 | medium | FIXED | 70-265: the path is a cyan arc 270 px left of the orbit, head at (360, 665) level with the Earth's centre, pointing down; nothing aims into the disc. Residual reading in V42 |
| V33 | medium | FIXED | 205-262: the interface glow is a thin white line on each boundary, arrows and heads drawn above it; the sea texture stays visible. Residual: V45 |
| V20 | medium | FIXED as asked, superseded by V38 (high) | `ground: stopped` level constant (p99 luma 209-212) on frames 0-278; but see V38 |
| V15 | medium | FIXED | 204 against 278: air, sea and core arrows visibly shorter from the tail, ground arrow grows; transfer now reads without a wash |
| V35 | medium | FIXED | 168: 24 runs at full size, 48-49 px long, pitch 55 px, all RGB about (173, 253, 254), luma 235.4-238.2 |
| V36 | low | FIXED | bar end 495 px at 66 to 1759 px at 90, about 50 px a frame; last block on frame 90 = start of `twenty-four`. Residual: one block per frame reads as a sweep, not as counting (low, not reopened) |
| V09 | medium | PARTLY (still medium) | 168: thin bracket under the bar (rows 770-789, x 420-1745) with a notch at x 1215; `24 x` hangs from it. x 700-1900, y 250-650 holds nothing (99.9th percentile luma 17); 82 % of the title-safe area is below luma 30 at 168, 92 % at frame 0 |
| V29 | low | FIXED | 168 at 640 x 360: 23 dips between blocks (luma 116-135 against peaks 237); separable. The README's "lowest luma 222, no dips" is not what the clip shows (see V46) |
| V37 | low | FIXED | 264: `24 h` rows 374-481, 18 px under star line 1 and about 30 px above the Sun line at the `h` |
| V08 | low | still FIXED | the unit now has the copies' colour; it is picked out by its label and the bracket's left tick |
| V18 | low | PARTLY | 150: walls lighter brown with mottled strata, read as a section; still a synthetic fill |
| V17 | low | NOT FIXED | 0-278: core and ground leaders cross 300-450 px of globe (maker agrees) |
| V24 | low | NOT FIXED | sea shell complete to the pole; `schematic, not to scale` on screen all shot |
| V22 | low | NOT FIXED | floor patch x 1020-1260, y 648-672 against the static wall: -1 px over 192-204, then +1, +2, +2, +3 px per 0.75 s over 204-276; measurable, not visible |
| V34 | low | NOT FIXED | `not final` still a fragment; acceptable with narration |
| V01, V06 | - | FIXED | carried inside V32 and V26 |
| V19, V21, V23, V25, V27, V28, V30 | - | still FIXED | spot-checked: statement lines one left edge (14); star lines on the Sun's row within 1 px (25); start dot under the disc until it leaves (28); `escape speed` far from the limb (30). V21 seam not re-measured |

Fact checks asked for. 21: at the start the mark lies on the Sun line (frames 54-66 mark rows 371-374, Sun y 372-374, star
line 1 rows 371-375); the mark turns counter-clockwise (east) through 360 degrees over 74-112 and is horizontal on star line
2 at 114 (mark rows 654-656, line 655-657); texture 114 against 66: best shift -0.5 degrees (r 0.65), so one full turn
against the stars. The Earth advances along an orbit centred on the Sun, counter-clockwise like the spin; at 264 the mark is
at 24.7 degrees and the direction to the Sun 24.1 degrees, so the extra angle is in the sense of the spin and labelled
`angle exaggerated`. `24 h` lands 213-224 as the mark reaches the Sun line (turn done by 210). True. 14: false, see V38.
11: 24 equal blocks; the bar is 24 x the unit (escape 11.2 / 0.465 = 24.1); no passing counter is drawn, only `24 x` after
the last block; true of what is drawn.

## 3. New defects
| id | shot | sev | frames | what I see | fix |
|---|---|---|---|---|---|
| V38 | 14 | high | 208-278 | `ground: stopped` stays at full level beside a growing, then full-length, east arrow on the ground (cyan in the ground band 48 px at 208 rising to 150-250 px from 228). For 2.9 s, including the whole of `spin is conserved` (237-278), the screen says the ground is stopped while drawing it turning. The shot spec's own notes say "'ground: stopped' fades as the ground arrow starts"; the new test's docstring claims plan row 14 keeps the label, which the row does not say. The v4 review asked for the ground to stay named, not for this string to stay | root decides the string: either `ground: stopped` fades on `hand` and the ground arrow gets a name the plan allows (an amendment adding `ground` as a label from `hand` on), or only `: stopped` fades leaving `ground` (also needs root's word, as it is a new string). Replace the restored test with: no frame shows `stopped` while the ground arrow's length is above zero |
| V39 | 14 | medium | 226-278 | Each of air, sea and core gives 22 of 76 degrees and the ground arrow gets the sum: 66 degrees against 54 for each giver (`pictures.py` GIVE_DEG). The ground ends with the largest arrow in the picture, while the plan says "a small east arrow" and the narration "hand some of it back". The material rates in the same shot (ground 6 deg/s, others 5.6-7.2) disagree with the arrows | keep the sum rule but give less: GIVE_DEG at most about 12 (ground 36, givers 64), so the ground arrow stays visibly the smallest |
| V40 | 14, 21 | low | 14: 207-208; 21: 69-70 | The ground's arrowhead appears at full size in one frame (local block difference 3.84 against 1.2), then the shaft grows behind it; the same for the cyan path's head in 21 | ease the head in over 4-6 frames with the shaft |
| V41 | 11 | high | 65-68, 78-82 | Visible glitch while the blocks are laid. Frame 65: the bright unit block drops to two thin cyan edges with a dark shape over it (white pixels in the head region 783 at 64, 0 at 65-66). 66-68 and 78-82: the arrowhead splits into two separate white slivers with a dark wedge between them, shrinking, then is whole again at 83 (crops at full size). The brightest element on screen flickers twice in one second | find the layer that draws over the head (the soft shadow pass or the head's alpha as a block is laid) and fix it; add a test that the head's area and the unit block keep their level on every frame of the laying |
| V42 | 21 | low | 70-265 | The path floats 270 px from the orbit it stands for, joined by grey dotted leaders; the upper leader is collinear with star line 1, so at viewing size line 1 seems to start at x 290 instead of at the start dot. The two star marks can read as two stars | drop or shorten the upper leader (or offset it), bring the path closer to the orbit; one note-free option is a single star mark on line 1 only, line 2 ending in an arrowhead |
| V43 | 21, 11 | medium | 21: 80-150 clearest; 11: all | The Earth inset's night half is lifted to grey with clouds clearly lit, and a mauve band runs along the terminator (21 frame 96, region x 590-640, y 480-560: RGB 51, 34, 40; 11 frame 168: 39, 26, 23). Against R02, R03, R06 the day-night boundary is not naturalistic; against R01 and R04 the colour is muddier | in the inset shader, darken the night side toward black with city lights only and remove the magenta in the terminator ramp; this is the one look attribute holding 21 below MEETS |
| V44 | 21, 14, 11 | low | 21: 197-203; 14: 134-141; 11: 82-117 | Fades end just after their words: `angle exaggerated` full at 203 (`Sun` ends 200); `sea` full at 141 (`sea` ends 139); the bracket reaches full only at 117, after `24 x` (full 98) and `twenty-four` (ends 103), so the figure hangs from a notch not yet drawn | start each fade 3-4 frames earlier; bring the bracket in before `24 x` |
| V45 | 14 | low | 236-262 | When `spin is conserved` lands, the arrows' own brightening widens them into soft bands; at 640 x 360 the air and sea heads are hard to tell (the thin interface glow is not the cause) | keep the brightening inside the arrow's width, or brighten the core of the stroke only |
| V46 | 14, 11 | low | - | Bookkeeping: README ids misnumbered (see section 2); its V29 claim ("lowest luma 222, no dips") does not match the clip; the restored test enshrines V38 | correct the README ids and claims; replace the test (V38) |

## 4. Verdicts
| shot | verdict | what keeps it from the next level |
|---|---|---|
| 21 | NEAR (high end) | All four v4 mediums are fixed and the fact is drawn right on every measured frame. Not MEETS: the Earth inset's night half and mauve terminator fall below R02/R06/R04 on finish (V43); the path floats off the orbit with a leader that misreads line 1 (V42, low) |
| 14 | BELOW | One high defect: `ground: stopped` is false for the last 2.9 s (V38), new in v5. Without it NEAR: the ground arrow ending largest (V39, medium) and the plain wall fills (V18) |
| 11 | BELOW | One high defect: the unit-block and arrowhead flicker during the laying (V41). Without it NEAR: the empty middle of the frame (V09, medium) and the Earth finish (V43) |

## 5. Section 11 bar
**Not met:** two shots carry a high defect (14 V38, 11 V41), so they are not NEAR, and no shot MEETS.

## 6. Shortest list to meet the bar
1. 14: end the contradiction (V38) with a root decision on the string from `hand` on, and a test that `stopped` is never
   on screen while the ground arrow has length; reduce GIVE_DEG so the ground arrow stays the smallest (V39).
2. 11: fix the layer that blanks the unit block and splits the arrowhead (V41), with an every-frame test on the laying.
3. 21 to MEETS: night side dark with lights only and no magenta at the terminator (V43); shorten or move the upper path
   leader so line 1 visibly starts at the start dot (V42); fade `angle exaggerated` in by frame 199 (V44).
Then a fresh independent look at all three; the bar needs 21 at MEETS with 14 and 11 at NEAR.

Can a sixth round on the same approach meet it? Yes, I think so: the two highs are a string decision and a compositing bug,
not limits of the approach, and 21's remaining gap is one shader setting in the inset that the Earth lane can change. A
change of approach is not needed for the bar. It would be needed for 11 or 14 to reach MEETS: 11's frame stays 80 % empty
and 14's walls stay synthetic, which this pipeline has not closed in five rounds; that is a matter for the full review, not
this bar.

Open defects at current severity: high 2 (V38, V41); medium 3 (V09, V39, V43); low 10 (V17, V18, V22,
V24, V34, V40, V42, V44, V45, V46).
