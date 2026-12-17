# Independent review: look proof v2 (shots 21, 11, 14), 17 December 2026

Reviewer: an independent Claude sub-agent that did not make this work. No repository file other than this one and the round-5 Earth review was written.
Nothing was re-rendered and no provider was called.

## What was reviewed and how
- The three finished clips from the maker's scratch folder `look/v2/` (`shot-21-finished.mp4` 267 frames, `shot-11-finished.mp4`
  169, `shot-14-finished.mp4` 279; all 1920 x 1080, 24 fps, H.264 at about 66 to 72 Mb/s, video only, no audio).
- Every frame decoded with ffmpeg at 1920 x 1080 and at 640 x 360. Frame numbers below are 0-based (t = frame / 24); times are
  seconds into the clip.
- Measured: the spin mark's angle frame by frame in 21 and the positions of the start ghost, the end Earth and the Sun (frames 72,
  73, 97, 112-124, 150, 196-217, 266); the orbit radius from the Sun; block count, pitch and arrow lengths in 11 (frames 1, 100,
  148-163, 168); arrow widths and layer colours in 14 (frames 0, 211-240, 279); bright pixels in the caption zone (rows 929-1080)
  and outside title-safe (x 96-1824) on every frame; frame-to-frame difference and second difference of mean luma on every frame.
- Judged against `look-spec-v1.md` (section 11 in particular), `review-look-proof-v1-20261217.md`, `direction-manifest-v4.md`
  (table 2 rows 11, 14, 21), `direction-manifest-v4-amendment-1.md` (clause 3), the shot specs `shots/shot-11.json`,
  `shot-14.json`, `shot-21.json` (cue times), and, for standard, the owner's references S01, S02, W01, W02, R01 to R06 (by id
  only). Side-by-side frames with S01 were made in scratch `compare/look-v2/` only.

Scale as in v1: MEETS = at the reference on look and truth with no high defect; NEAR = at most one attribute below, no high
defect; BELOW = anything else.

## 1. Verdicts

| shot | ground | against look spec v1 (section 11) | premium documentary as is | reason |
|---|---|---|---|---|
| 21 | G-orbit | NEAR | no | the orbit geometry is now true and the labels land on the right events; but there is no fixed-star glyph (the star line reads as the Sun's line), the ghost outline and orbit arc are drawn over the Earth, and the turn is a 1.4 s blur swirl |
| 11 | G-orbit pole-on inset over G-deep | NEAR | no | the ratio is now drawn as 24 copies of the ground streak, counted only after the unit exists; but which label belongs to which bar is ambiguous and the arrows sit in empty space beside the planet, not on it |
| 14 | rendered globe cutaway | BELOW | no | a lit globe with a wedge cutaway and moving clouds is the right kind of picture, but the cutaway's geometry is false: core, ground, sea and air are concentric about a point on the North Pole surface, not about the centre |

Roll-out bar (section 11: all three NEAR or better with no high defect, and at least one MEETS): not met. Shot 14 is BELOW with a
high defect, and no shot reaches MEETS.

## 2. Defects by clip

### Shot 21 (G-orbit, 11.1 s)

| id | sev | time | what I see | rule / attribute |
|---|---|---|---|---|
| V01 | medium | 0-11.1 | No fixed-star glyph. At the start the dashed star line runs from the mark through the Sun and ends at x about 1781 in empty sky; frames 73 and 150 show no bright pixel beyond the line's end. With no star drawn, the horizontal line reads as the Sun's line, and the '23 h 56 min' event (mark meets the star line) has no star to meet. | amendment 1 clause 3 (star direction shown and fixed); section 11 a ratio or relation shot shows the thing counted |
| V02 | medium | 1.9-11.1 | The start ghost outline (a circle at (575, 350)) and the orbit arc are drawn over the Earth disc where they cross it (frames 97 and 266); the ghost is unlabelled, so it reads as a second, empty planet. | clarity; section 4 labels attached |
| V03 | medium | 3.25-4.67 | The full turn takes about 1.4 s (frames 78-112) against the plan's 2.0 s; heavy rotational blur smears the globe into a swirl and the mark into a translucent wedge with a pin head (frames 85, 97). The texture is unreadable during the one move the shot is about. | plan row 21 turn 2.0 s; section 7 motion |
| V04 | low | 0-11.1 | The terminator is a hard straight line: at row 300 luminance goes from 9 to 55 across x 568 to 576 (frame 0). | R06 (soft, reddened terminator) |
| V05 | low | 8.8-11.1 | Amber '24 h' (x 850-1095, y 340-450) sits beside the yellow Sun line; at 640 x 360 the two warms read close. | section 5 one meaning per colour |
| V06 | low | 1.9-11.1 | The cyan motion arrow on the orbit is straight and vertical (x 575, y 355-470) while the path is an arc. | truth of the drawn path |
| V07 | low | 1.0-11.1 | 'not to scale' sits by the Sun and qualifies only it; the orbit step, the Earth size and the Earth-Sun distance are all exaggerated too. | amendment 1 rule 2 |

Checked and correct: the Earth inset is complete at frame 0; 'THE SKY' at about 0.5 s and 'not to scale' at about 1.0 s. The orbit
arc is centred on the Sun: distance from the Sun (1340, 355) is 765 px both to the start ghost (575, 350) and to the end Earth
(640, 665) in frame 266; orbit and spin both counter-clockwise seen from the north; the step is about 24 degrees. The star line
stays horizontal (frames 73 and 266). Mark, star line and Sun lie on one line at the start (frame 72). The mark reaches the star
line at frames 112-114 (4.67-4.75 s); '23 h 56 min' starts fading in at frame 116 (4.83 s) and is full by frame 124. The Sun
line appears at about frame 196; the mark turns from 0 to about 24 degrees over frames 203-217 (8.46-9.04 s) and '24 h' fades in
from about frame 212; the angle opens counter-clockwise, in the spin direction. No edge-on limb. City lights on the night side
plus a floor (night side mean luminance 19.9). Caption zone clear; every string legible at 640 x 360. No pops above the grain
(largest frame difference 6.0 at frame 207); largest second difference of mean luma 0.41.

### Shot 11 (pole-on Earth and ratio bars, 7.04 s)

| id | sev | time | what I see | rule / attribute |
|---|---|---|---|---|
| V08 | medium | 5.0-7.04 | 'speed of the ground at the equator' (fades in 5.0-5.3 s, y about 860-910) runs from x 290 to x 1315, under the whole long arrow, while 'escape speed' sits above that same arrow; the short ground bar is a streak of about 65 px with a comet head (x 330-395, frame 1). Which label belongs to which bar is ambiguous: the ground label reads as a second label for the long bar. | section 4 labels attached to their element |
| V09 | medium | 0-7.04 | The bars sit in empty space below the planet; the right half of the frame is black with the hero '24 x' floating in it (frame 168). The ratio is drawn beside the Earth, not on it; against S01 (labels living inside one illustrated picture) it is still a chart next to a picture. | section 11 the base picture decides the level; S01 |
| V10 | low | 6.04-6.9 | An unexplained white ring pulses at the shared zero (frames 145-165) and crosses the 's' of 'speed' (frames 148-163). | collision; section 8 nothing the script does not say |
| V11 | low | 6.9-7.04 | The Earth limb reaches x about 8 at frame 168, outside title-safe. | section 11 framing checked by the kit |
| V12 | low | 0-7.04 | The short bar's length is approximate (a soft comet streak, about 65 px, against a block pitch of about 58.8 px); a viewer cannot check that the unit equals the block. | section 11 a ratio shot shows the thing counted |

Checked and correct: pole-on Earth inset complete at frame 0; a cyan ground streak at the 6 o'clock limb pointing right (east),
present from frame 0. The escape arrow grows 2.7-2.96 s; its 24 blocks are laid 3.0-3.6 s (24 runs at a pitch of about 58.8 px from
x 324 to x 1733, frame 100); no passing counts are shown. '24 x' fades in 3.83-4.08 s, close to the narrator's "twenty-four" at
3.75 s; hero cap height about 110 px (10 per cent). The title is an eyebrow ('NOTHING WOULD BE FLUNG INTO SPACE' at y 195-235, tag
at y 68-148). Arrow end x 1730, inside title-safe; nothing bright in the caption zone. No pops above the grain (largest frame
difference 5.35 at frame 73); largest second difference of mean luma 0.19. Legible at 640 x 360.

### Shot 14 (rendered globe cutaway, 11.6 s)

| id | sev | time | what I see | rule / attribute |
|---|---|---|---|---|
| V13 | high | 0-11.6 | The cutaway is geometrically false. The wedge's apex, about which core, ground, sea and air are concentric, sits at the North Pole on the globe's surface (frame 279: apex at (1140, 190); globe centre about (1140, 450), radius about 410). The core is drawn just under the pole; air and sea are bands across the southern part of the disc, and their straight cut ends stick out about 25 px past the limb (x 805 and x 1480, y 700-720). A planet's layers are concentric about its centre; this one shows the core at the surface. | section 8 truth; section 11 a layered subject is a curved cutaway (about the centre) |
| V14 | medium | 8.96-10.0 | The ground band changes from brown (101, 92, 83) at frame 215 to blue-grey (122, 135, 139) at frame 240. Blue carries motion in the colour grammar, and the crust now looks like water at the moment it should read as ground that starts to move. | section 5 colour grammar |
| V15 | medium | 8.8-9.9 | The hand-off is soft cyan blobs drifting toward the ground (frames 211-238); the air and sea arrows do not visibly shorten, and the core arrow's cyan width only goes from 146 to 130 px. "Hand some back" is not seen as a transfer. | plan row 14 motion; section 7 transformation |
| V16 | medium | 0-11.6 | Texture pole pinch: radial streaks at the North Pole, x 1100-1200, y 110-190 (frame 279), right at the wedge apex where the eye goes. | R01 finish |
| V17 | low | 4.7-11.6 | Leader lines cross the globe surface to reach their labels. | section 4 |
| V18 | low | 0-11.6 | The wedge's side faces are flat fills; no shading or depth on the cut. | S01 layered section |

Checked and correct: a rendered globe with a wedge cutaway is complete at frame 0, all layers present. Labels sit on leader lines;
the east arrows are curved. 'NOT FINAL' is an eyebrow at y 195-235, 'spin cannot vanish' below it. 'spin is conserved' is amber
and replaces 'ground: stopped'. 'schematic, not to scale' sits at the lower right (x 1350-1820, y 875-910), legible at 640 x 360.
The globe's clouds drift while the land stays still. Arrows on cue: air about 5.0 s, sea about 5.67 s, core about 6.5 s; the
hand-off moves about 8.7-9.9 s and the ground arrow is visible by about 9.7 s. Caption zone clear. No pops above the grain
(largest frame difference 4.4 at frame 229).

## 3. Earlier defects and kit findings

| item | status | evidence |
|---|---|---|
| L01 (21 geometry contradicts the solar day) | fixed | frames 72, 112-124, 196-217, 266: one line at start, orbit step about 24 degrees centred on the Sun, labels on the two events |
| L02 (21 second planet's limb) | fixed | no edge-on limb in any frame |
| L03 (21 Sun clip-art disc) | partly | Sun drawn with a bright core and glow (frame 150); still the plainest object in the frame |
| L04 (21 night half without detail) | fixed | city lights and floor, night mean luminance 19.9 |
| L05 (21 strobing turn) | partly | strobing gone under heavy blur; turn now 1.4 s and unreadable (V03) |
| L06 (21 star nearer than the Sun) | changed, not fixed | the star glyph is gone altogether (V01) |
| L07 (21 '23 h 56 min' early) | fixed | fades in at frame 116, after the mark meets the line at 112-114 |
| L08 (21 three elements in 0.4 s) | fixed | title about 0.5 s, 'not to scale' about 1.0 s |
| L09 (21 lone eyebrow) | fixed | 11 and 14 now use the eyebrow role too |
| L10 (21 warm yellows merge) | partly | still close at 640 x 360 (V05) |
| L11 (11 bar chart, high) | partly | Earth inset and ground streak added; ratio still drawn beside the planet (V09); no longer high |
| L12 (11 empty outlines 0-2.7 s) | fixed | frame 0 has the Earth and the ground streak |
| L13 (11 counting an undefined unit) | fixed | blocks laid 3.0-3.6 s from the ground streak's length, no passing counts; '24 x' at 3.83 s |
| L14 (11 outline lift through the label) | partly | lift replaced by a ring pulse that still crosses 'speed' (V10) |
| L15 (11 outside title-safe, under the tag) | fixed | arrow end x 1730; title y 195-235 |
| L16 (11 heading role) | fixed | eyebrow |
| L17 (11 slot-machine count) | fixed | no passing counts |
| L18 (11 finish invisible) | partly | glow visible on the streaks; slabs gone |
| L19 (14 flat stripes, high) | partly | rendered globe cutaway, moving clouds; geometry false (V13, high) |
| L20 (14 hand-off unseen) | partly | blobs drift, arrows barely shorten (V15) |
| L21 (14 ground row unlabelled) | fixed | 'spin is conserved' takes the row |
| L22 (14 stripes and a title card for 4.7 s) | fixed | globe complete at frame 0 |
| L23 (14 crowded stack under the tag) | fixed | eyebrow at y 195-235 |
| L24 (14 scale note unreadable) | fixed | lower right, legible at 640 x 360 |
| L25 (14 straight arrows) | fixed | curved |
| L26 (14 hero on the wrong line) | fixed | 'spin is conserved' amber |
| D03 (open empty) | fixed in all three | frame 0 of each |
| D10 (14 'stopped' with east arrow; order) | fixed | order and labels; new V14 colour change |
| D11 (14 empty box) | fixed | frame 0 |
| D14 (21 flat disc; geometry) | fixed | L01 |
| D31 (colour reuse) | partly | 14 ground turns blue (V14); 21 warms (V05) |
| D32 (phone legibility) | fixed | all strings legible at 640 x 360 |
| D33 (11 unit after count) | fixed | L13 |
| K1 slide-deck look | partly | 21 and 14 on rendered pictures; 11 still a chart beside a picture (V09) |
| K2 base picture at frame 0 | fixed | all three |
| K3 minimum dwell | fixed | '24 x' holds from 4.08 s to the end (2.9 s); '23 h 56 min' about 6 s |
| K4 collision check | partly | ring through 'speed' (V10), ghost and arc over the Earth (V02), leaders across the globe (V17) |
| K5 colour grammar | partly | V14 |
| K6 ratio idiom | fixed | 24 copies of the unit (11) |
| K7 reading grammar | fixed | right = east held; one title role (eyebrow) |
| K8 'not to scale' component | partly | in 21 it qualifies the Sun only (V07) |
| K9 phone floor | fixed | 640 x 360 legible |

Count: 28 fixed, 13 partly, 1 changed (L06). Of the three v1 highs: L01 fixed, L11 partly (now medium V09), L19 partly with a new
high (V13).

## 4. The look itself

The change in kind from v1 is real: two of three shots now stand on a rendered, lit Earth, and section 11's first rule (the base
picture decides the level) is the reason 21 and 14 look closer to the references than any v1 frame. It is not yet the reference
level. Against S01 the pictures are still marks laid next to a picture (11) or a picture whose construction is wrong (14), and
against S02 the motion is decorative (blobs, a ring pulse, a blurred spin) where the data should move. None of the three would pass
as premium documentary as it stands.

## 5. Changes that would lift most, in order

1. 14: rebuild the cutaway about the globe's centre (wedge apex at the centre, shells concentric with the limb, cut ends inside the
   disc); keep the crust brown; show the hand-off as flow from air, sea and core into the crust while their arrows visibly shorten.
   Removes the only high defect.
2. 21: draw the fixed star as a glyph at the end of the star line, far beyond the Sun, labelled by position only; drop or label the
   ghost outline and stop the arc at the Earth's limb; slow the turn to the planned 2.0 s with lighter blur so the texture reads.
3. 11: put the ratio on the planet (the ground streak riding the equator and the escape arrow leaving it), and place each label
   against its own bar; remove the zero ring pulse; keep the limb inside title-safe.

## 6. What I could not judge
- Sound: no audio; sync checked against the cue times in the shot specs only.
- The shots in the cut, next to the Earth plates (colour and lighting match not checked).
- A platform re-encode at 8 to 12 Mb/s (not run).
- Colour-vision simulation.
- The rights record of the maps used in the insets.

Counts: high 1 (V13), medium 8, low 9.
