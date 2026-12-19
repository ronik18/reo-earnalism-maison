# Independent review: look roll-out, half B (shots 17, 33, 35, 51, 20, 39, 06, 09), 17 December 2026

Reviewer: an independent sub-agent that did not make this work, written 2026-12-17T20:46Z. No repository file other than
this one was written. Nothing was re-rendered, no provider was called, nothing was committed. Private reference images
are cited by id only; crops and sheets stay in scratch (`compare/rollout-B/`).

## 1. What was reviewed and how
- Clips `look/rollout/clips/shot-NN-finished.mp4`. sha256 checked first, all eight equal to the README "Look roll-out"
  table (17 `79984085...`, 33 `44bc81c5...`, 35 `6f0e7504...`, 51 `24a463e1...`, 20 `038065cd...`, 39 `ba21d0d0...`,
  06 `f2674930...`, 09 `a56bb4ae...`). ffprobe `-count_frames`: 277, 228, 183, 382, 205, 273, 258, 184; all 1920 x 1080,
  24 fps; equal to timing v3. Frame numbers are 0-based (t = frame / 24).
- Every frame decoded (rgb24) and measured by script: max luma in rows 929-1079 and outside x 96-1824 (with location);
  mean absolute frame difference (MAD) at 640 x 360 with the README's pop rule (step > 3 x local median + 0.8); change
  at 160 x 90 over 0.5 s windows for still intervals; horizontal feature shift inside the globes (direction of turning and
  whether a layer moves); dark share (luma < 30) of the title-safe area; band contrast in 35. Every frame kept at full
  size and at 640 x 360; sheets of every 12th frame (every 18th for 51) looked at, plus full-size frames around every
  event (17: 0-60, 96-140, 230-276; 33: 148-227 every 4th, cropped; 35: 0-60, 76-110, 182; 51: 0-130, 230-260, 381;
  20: 0-30, 84-160, 176-204; 39: 30-50, 110-130, 176-272; 06: 0-30, 90-120, 160-200, 200-257; 09: 0-20, 50-110, 130-183).
- Label fade times read from `rollout.py` (deterministic) and checked on frames against word times of `timing-v3.json`
  (shot-relative). Judged against `look-spec-v1.md` sections 7, 8, 11, plan v4 rows 06, 09, 17, 20, 33, 35, 39, 51,
  amendments 1, 2 and 4 (draft), `script-v7.4.md` sentences 97, 100, 113, 120, 143, 145, 153, 178, and the v6 review.
- Reference ids compared, by attribute: R01, R04 (globe finish and how much of the frame the planet fills), R05, R06
  (night side), S01 (labels and arrows living inside an illustrated, layered picture; hierarchy), S02 (motion in the
  material). Maker's contact sheets not relied on.

Checked on every frame of all eight, all clean except where noted: no pixel at luma 120 or more in the caption zone
(max 96.6-106.6, a fixed star near x 600 y 1065-1075); none outside x 96-1824 except shot 06 frames 14-25 (12 frames,
max 230.5 at x 64, the block entering; see V86); no pop (MAD medians 0.96-1.26, max 2.34 in 06 frame 198, the block and
ground fade); no still interval (longest window with no change above the push and grain: 1.5 s, shot 09 frames 10-58);
all labels inside the frame; no leader or axis through a label (17 and 35 axis ends cropped: 12-20 px clear). Every
on-screen string is a plan string. Turning: 17 and 51 surface features move right (east) by 20 px / 30 frames and
19 px / 10 frames; the 17 and 35 turn arrows run left to right on the near side (east). Facts checked against the
script: 600 million years, about 22-hour day, one estimate (17); 2.14 x 10^29 J, roughly 360 million years at the 2024
rate (51, set with a true multiplication sign and a raised exponent); 0 to 30,000 years (39); cell up at the equator,
poleward aloft, down at the pole, back along the surface (33); nine equal bands with edges near 6, 20, 34 and 51 degrees,
none at 30 or 60 (35, amendment 2 met). Shot 39 meets amendment 4: `Deguen and Lasbleis, lecture notes` full at 1.90 s
(word `lecture` ends 1.89 s), on to the last frame (9.5 s), credit size 32 px cap, never crossed, the only credit.

## 2. Per shot
Scale as in v6: MEETS = at the reference on look and truth, no high; NEAR = at most one attribute below, no high;
BELOW = anything else.

**17 (oblate side Earth): NEAR.** Globe finish at R01 for a diagram of this size, night side dark (R06 in kind); oblate
shape visible (445 x 408 px, 0.92) and covered by `schematic, not to scale`; centrifugal arrows equal and opposite;
labels full before their words (`600 million years ago` 5.70 s, word `million` ends 5.90; `one estimate` 7.38 / 7.90;
`about 22-hour day` 9.54 / 10.06), each on 2.0 s or more. One attribute below: composition (V99). Maker's items: spin
arrow "a hat" = low (V103); "no tick for today" is not true: the tick is drawn at x about 1800 (frame 276); the
unlabelled end is low (V102).

**33 (cloudless side Earth, one cell): BELOW (finish).** The cell is the right cell and `no rotation` turns amber on
`without` (3.98-4.48 s). Below on two attributes: the cell's marks (V97, the maker's "clumsy arrowheads": medium, not
low) and composition (V99). Lows V98.

**35 (banded disc): BELOW (finish, with a kit picture that already exists).** Below on base picture (V100) and
composition (V99); bands dim from 32.8 to 18.2 luma peak-to-peak and stay visible at 640 x 360 (16.3), as amendment 2
asks. Maker's "leader is long" = low (V101).

**51 (turning Earth, sentence): NEAR.** Every figure right; amber only on `roughly 360 million years`. One attribute
below: composition (V99, the maker's "Earth small"). Lows V104.

**20 (cut-away, case card): BELOW (finish).** Layers ease to rest at 6.34-7.24 s (surface-region MAD per 20 frames 13.5-
14.7 before, 4.7-6.0 after); `spin: none` full 6.59 s (word `no` ends 6.62), on 1.95 s. Below on hierarchy/legibility
(V89: the maker's "a few seconds" is about 7.8 s) and the truth rule on scale (V90). Lows V92-V95; maker's "synthetic
fills" = low (V95, carried V18).

**39 (cut-away and timescale): BELOW (finish).** Bar and markers right; source line as amendment 4 requires. Below on
truth (V91: air and sea still flow in a Case 3 shot) and scale (V90). Maker's "bar apart from the Earth" and
"synthetic fills" = low (V96, V95).

**06 (stage, Newton): BELOW (design).** One high (V80, the maker's "sea arrow through the block": high, not cosmetic),
base picture (V82), physics of the force arrow (V83), facts under 1.5 s (V84). Maker's "cube touching x < 96" = low
(V86, an object entering, not text); "simple glyphs" = low (V87).

**09 (stage, same speed): BELOW (finish for the high, design for MEETS).** One high (V81). Base picture (V82). Arrows
equal (187 px) and at one height (y 460) as the plan asks; glyph timing on the words. Maker's "simple glyphs, no face" =
low, the no-face is correct (V87).

### Defects (V80-V104)
| id | shot | frames | sev | what I see; cause | smallest fix |
|---|---|---|---|---|---|
| V80 | 06 | 166-197 | high | The sea arrow (east) runs through the block, and the amber force arrow (west) lies on the sea arrow's shaft inside the blue sea band, while the voice says "the sea carry on east" (frame 184). Cause: block and force fade only at 7.7-8.2 s; sea arrow y 620 crosses the block (x 865-1023, y 572-720) from 6.83 s | fade block and force arrow out before the ground bar arrives (out by 6.0 s); nothing of the block left when air and sea draw |
| V81 | 09 | 0-183 | high | The stopped ground bar runs straight into an arrowhead labelled `east` (bar to x 1490, head from 1480): it reads "the ground moves east" under `Case 1: the ground stops`, against "moving east over the ground". Cause: the plan's east marker built as the bar's head | draw the bar headless and dim (STOPPED); put `east` with its own short arrow apart from the ground (e.g. above the label, upper right) |
| V82 | 06, 09 | all | medium | Base is G-space (dark field with stars) plus a floor slab; stars show below the floor; no sky, horizon or sea surface. Look-spec 2 names G-horizon for 06 and 09; 11.1 (an empty dark field is not a base picture) and 11.4 (ground agrees with viewpoint). Far below S01 on layered picture and finish | design: a horizon section (sky gradient with haze, ground in section, a sea surface for 06); the objects stand on it |
| V83 | 06 | 114-197 | medium | The amber force arrow stays on for about 3.3 s after the block is at rest (rest from 4.77 s): an unbalanced force on a body that does not move, in the shot that teaches the first law | fade the force arrow as the block's speed reaches 0 (4.4-4.8 s) |
| V84 | 06 | 160-257 | medium | Two facts under spec 7's 1.5 s: the sea arrow is full length and opaque only 7.63-8.05 s (0.42 s); the passenger's drift runs from the brake (9.87 s) to the last frame (0.88 s, 110 px, a 40 px disc in a window) | keep air, sea and ground to 8.6 s and bring the bus in on the same stage; the passenger beat is bounded by the word `brakes`: carry the held end into the next shot's head or report it to root as a plan-timing limit |
| V85 | 06 | 93-197 | low | Amber carries a force, not the takeaway (spec 5) | force arrow in ink or warm grey |
| V86 | 06 | 8-25 | low | Block fades in while entering across x < 96 (12 frames over luma 120); an object, not text: acceptable | start it opaque off frame |
| V87 | 06, 09 | all | low | Glyphs are flat clip art (cube, bus, car, boulder, person); the passenger reads as a lamp at 640 x 360 | with V82: shaded objects at the reference's finish |
| V88 | 09 | 111-183 | low | The slide eases in and out over 2.8 s and stops at frame 178 with the speed arrows still on: "accelerates from rest and stops", not "starts out moving at that speed" | constant-speed slide from `start` to the last frame |
| V89 | 20 | 10-197 | medium | Hero card `no spin left`: `ft` and the halo of `le` sit on the globe limb for about 7.8 s, low contrast over cloud tops (x 760-880, y 350-450) | globe right by about 110 px (C20 x 1150 to 1260; right limb 1680) or card at 0.85 scale |
| V90 | 20, 39 | all | medium | The cut-away draws sea and air as shells of about 13 % of the radius with no `schematic, not to scale`; shot 14, the same picture, carries it (amendment 1 rules 1-2) | add the string by the globe (allowed by amendment 1 rule 3; list in spec notes) |
| V91 | 39 | 0-272 | medium | Case 3, yet air and sea stream east over a still ground for the whole shot (band and cloud region MAD 13.8-15.3 per 20 frames, against 4.7-4.9 in 20 after its stop), straight after 20 stopped them under `spin: none`; it implies a zonal east flow with no spin, against 33's back-and-forth cell. Cause: `cut_flow` air 9, sea 7 deg/s in scene_39 | air and sea rates 0 in 39; only the core moves, and stops at `no` |
| V92 | 20 | 0-152 | low | Before the stop the layers turn at three rates over a ground that never turns (shot 14's Case 1 vocabulary); the planet's own spin is never shown. Reads as "now these stop too" | optional: ground and layers turn as one body, all stop together |
| V93 | 20 | 176-197 | low | Card dissolves in place while the tag fades in: two copies of the string; spec note says "shrinks into the corner tag", spec 7 forbids cross-fades between states | move and scale the card into the tag box over `settle_s` |
| V94 | 20 | 84-160 | low | Core arrow about 90 px inside the bright core: a blob at 640 x 360 (as V50) | narrower glow or a cyan edge |
| V95 | 20, 39 | all | low | Carried V18 (mottled synthetic fills) and V24 (complete sea shell) | design, as v6 |
| V96 | 39 | 180-272 | low | Fill bar renders near-white with heavy bloom, the brightest mark, DATA tint lost; bar apart from the globe, middle left empty | lower bloom on the bar |
| V97 | 33 | 160-227 | medium | The cell is four arrows with four corner heads: the `up` head points right into empty space, the aloft head left at the pole, rings sit on heads; at 640 x 360 clutter; the rightward `up` arrow at the equator reads as an east arrow (spec 7) | one closed rounded loop with two heads (mid-aloft, mid-surface), no corner heads, rings outside the loop |
| V98 | 33 | 168-227 | low | `back and forth` full 7.31 s, word ends 7.22 (2 frames late); equator ring full 1.29 s, pole ring 0.49 s before the end | lead 0.25 s on the label; ring fade 0.2 s |
| V99 | 17, 33, 35, 51 | last frames | medium | Planet small (R 200-240 px, about 40 % of the height; R01 fills about 87 %) at the left; title-safe area below luma 30 on the last frame: 87.6, 89.4, 87.9, 85.2 % (v6 V09 pattern, which v6 asked not to copy) | planet R about 320-340 px, centred near x 560; text column closer |
| V100 | 35 | all | medium | The banded disc is a grey-blue ball with no land, sea or cloud: reads as a gas giant, not the Earth (11.1: a stripe pattern is not a base picture) | nine translucent band tints over the lit side Earth (`side_img`, in the kit); keeps amendment 2's bands and `schematic` |
| V101 | 35 | 30-182 | low | `schematic` floats 210 px right of the disc (amendment 1 rule 2: next to its element); 340 px diagonal leader | `schematic` under the disc as in 17 |
| V102 | 17 | 110-276 | low | Timeline right end has a tick but no label; the viewer must infer "today" | none without a new string; accept |
| V103 | 17 | 96-276 | low | Spin arrow floats 40-60 px above the pole (a halo); amber twice (marker dot and figure, one fact); `22` and `-hour` set with visible gaps, reading "22 - hour" | arrow closer to the limb; dot in ink; kern the hyphen to the figure |
| V104 | 51 | 70-240 | low | Word-by-word fades trail the voice: `The` 0.15 s, `in` 0.26 s, `Earth's` 0.24 s, `of` 0.23 s, `the` 0.34 s after their words end; `roughly 360 million years` full at 10.00 s (`360` ends 9.87); two hero-size figures against "one hero per shot" | key each word's fade to its own word start; set 2.14 x 10^29 J at label-plus size |

## 3. Shots 14 and 21 (V47, V48)
Not in half B; judged by half A.

## 4. Table
| shot | verdict | highs | mediums | lows | fit for the film as it is |
|---|---|---|---|---|---|
| 17 | NEAR | 0 | 1 | 2 | yes |
| 33 | BELOW | 0 | 2 | 1 | no |
| 35 | BELOW | 0 | 2 | 1 | no |
| 51 | NEAR | 0 | 1 | 1 | yes |
| 20 | BELOW | 0 | 2 | 4 | no |
| 39 | BELOW | 0 | 2 | 2 | no |
| 06 | BELOW | 1 | 3 | 3 | no |
| 09 | BELOW | 1 | 1 | 2 | no |
Distinct defects: high 2 (V80, V81), medium 9 (V82, V83, V84, V89, V90, V91, V97, V99, V100), low 14.

## 5. Shortest path to the bar, in order of value
1. 09 V81: headless dim ground bar, `east` apart. One render; removes a high; 09 then NEAR (V82 left). Finish.
2. 06 V80 + V83: block and force arrow gone by 6.0 s, force fades as the block stops. One render; removes the high.
3. 39 V91 + V90 and 20 V90: air and sea rates 0 in 39; `schematic, not to scale` on both. One render each; 39 NEAR.
4. 20 V89: globe right 110 px (or card 0.85). With 3, 20 NEAR. Finish.
5. 33 V97: one loop, two heads. 33 NEAR. Finish.
6. 35 V100 + V101: bands as tints over the lit side Earth, `schematic` under it. 35 NEAR. Finish (existing kit picture).
7. V99 on 17, 33, 35, 51: larger planet, tighter column; lifts 17 and 51 toward MEETS and keeps 33 and 35 at NEAR if
   step 5 or 6 leaves a residue. Finish.
8. 06 and 09 V82, and 06 V84: a horizon-section stage base (look-spec 2, G-horizon) and keeping air, sea and ground on
   with the bus. Design: a new base picture; 06 cannot reach NEAR without it and without V84, whose passenger beat is
   bounded by the word `brakes` and needs a root decision (carry into the next shot or accept as a plan-timing limit).

After 1-6 every shot except 06 is NEAR or better with no high; 06 needs 8.

## 6. What I did not verify
- Sound, and the shots in their cut (neighbouring shots, how 20 and 39 sit beside 33 in Case 3).
- Timing v4 (amendment 4 re-timing of 39 by one frame, and the cue `[A]`, `[all]` anchors): the clip is at v3.
- Whether the starfield of G-space carries the "stars invented" credit the plan uses for G-orbit.
- Sources beyond `script-v7.4.md` and the plan rows: I did not re-open F-10.7, F-10.8, F-19.2, F-19.3, F-27, F-28.2.
- Colour fidelity on a calibrated display; frames judged from 8-bit decodes of the delivered H.264.
- The kit's tests and `retime.py --check`.
