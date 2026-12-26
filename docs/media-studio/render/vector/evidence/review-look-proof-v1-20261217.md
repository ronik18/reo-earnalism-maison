# Independent review: look proof v1 (shots 21, 11, 14), 17 December 2026

Reviewer: an independent Claude sub-agent that did not make this work. No repository file other than this one was written.
Nothing was re-rendered and no provider was called.

## What was reviewed and how
- The three finished clips from the maker's scratch folder (`shot-21-finished.mp4` 267 frames, `shot-11-finished.mp4` 169,
  `shot-14-finished.mp4` 279; all 1920 x 1080, 24 fps, H.264 4:2:0 at about 69 Mb/s, video only, no audio), the old clips and
  `look-proof-v1.jpg`.
- Frames decoded with ffmpeg: every 6th frame at 1920 x 1080 and at 480 x 270; every 12th frame as numbered contact sheets;
  consecutive frames at 21 3.5-4.2 s and 8.2-9.0 s, 11 0-0.7 s, 3.7-5.2 s and 5.8-7.0 s, 14 0-0.7 s and 8.2-10.4 s.
- Measured: arrow lengths in 14 by colour on every frame 196-250 and on frame 270; block count against the counter in 11
  (frames 90, 97, 104, 112, 120); bar and block lengths in 11 (frame 168); top of any bright pixel under the case tag
  (rows 163-215 across the tag's width) on every frame of 11 and 14, and the same test on 21; bright pixels in the caption
  zone (rows 929-1080) on every frame; frame-to-frame grain in flat patches; mean-luma flicker and still runs on every
  frame at 480 x 270; the spin track of 21 (`shot-21-tracks.json`) frame by frame.
- Judged against `look-spec-v1.md`, `review-tranche2-20261217.md`, `direction-manifest-v4.md` (table 2 rows 11, 14, 21),
  `direction-manifest-v4-amendment-1.md`, the shot specs `shots/shot-11.json`, `shot-14.json`, `shot-21.json` (measured cue
  times), and, for standard, the owner's references S01, S02, W01, W02, R01 to R06 (by id only).

Times below are seconds into the clip.

## 1. Verdicts

| shot | ground | against look spec v1 | premium documentary as is | reason |
|---|---|---|---|---|
| 21 | G-orbit | NEAR (but carries a high truth defect, so it may not enter the assembly under spec section 9) | no | a real lit Earth with labels that land on the beat is the right kind of picture; the drawn geometry contradicts the 24 h fact, the Sun is a clip-art disc and a second planet's limb glows under a pole view |
| 11 | G-deep | BELOW | no | still a bar chart on a gradient; empty outline boxes for 2.7 s, the counter counts a unit that is not yet shown, the final lift lasts under 1 s and the layout is jammed against the tag and the right edge |
| 14 | G-horizon | BELOW | no | four flat colour stripes with thin arrows and a centred text stack; nothing in air, sea or core moves, the hand-off is a 9 per cent shrink nobody will see, and the ground row ends unlabelled |

## 2. Defects by clip

### Shot 21 (G-orbit, 11.1 s)

| id | sev | time | what I see | rule / attribute |
|---|---|---|---|---|
| L01 | high | 0.2-11.1 | The geometry does not explain, and contradicts, the solar day. The mark starts on the star line (track 4.0 deg) while the Sun already sits 22 deg further round (visible from 0.2 s). During the turn the mark sweeps past the Sun direction at about 3.4 s, then completes 360 deg to the star (5.1 s), then turns 22 deg more to the Sun line (8.4-8.9 s) labelled '24 h'. Sun-facing to Sun-facing is therefore 360 deg in this drawing, the same as the sidereal turn; the extra 22 deg exists only because the clock was started on the star, not the Sun. Nothing moves along an orbit, so the cause (the Earth's orbital step changes the Sun's direction) is absent. The plan's own wording ("the mark needs more to face the Sun *again*") presupposes the mark faced the Sun at the start. The earlier review (D14) called this correct; it is not. | section 8 truth; plan v4 row 21 |
| L02 | medium | whole shot | A bright edge-on planetary limb with airglow fills the bottom of frame (G-orbit ground) under a top-down view of the Earth: the picture shows two planets, one seen from above its pole and one from low orbit beside it. | section 8 (nothing added the script does not say); clarity; R03 (a limb is read as "this planet, seen edge-on") |
| L03 | medium | whole shot | The Sun is a flat yellow disc with a gaussian halo, no core brightness, no bloom spill on the Earth or the type, no flare: it reads as an icon pasted on a photograph, and it is the weakest object in the frame. | section 6 bloom; R01 to R06 finish |
| L04 | medium | whole shot | The night half has no detail (no lights, no rim separation except a thin blue line), so at 480 x 270 the disc reads as a half-moon floating in black. The blue atmospheric rim is drawn at similar strength on the night limb, which a lit atmosphere would not show. | R05, R06 (day-night: the night side is a readable surface); section 3 |
| L05 | medium | 3.2-5.2 | One full turn in 2.0 s, peak about 11 deg per frame (3.75-4.25 s), no motion blur: the textured globe and the white mark step visibly frame to frame (strobing on a 1,000 px wide texture). | section 7 "eases are smooth; nothing pops" |
| L06 | medium | 0.2-11.1 | The fixed star is a dot about 1.3 Earth diameters from the limb, nearer than the Sun; only the Sun carries 'not to scale' and the label sits by the Sun. A viewer can read the star as closer than the Sun. | amendment 1 rule 2 (label next to the element it qualifies) |
| L07 | low | 4.74-5.1 | '23 h 56 min' starts to fade in while the mark is at 324 deg, 0.35 s before it meets the star; the plan says "as the mark meets the star". | plan row 21 cue 4.0 |
| L08 | low | 0.2-1.0 | Title, 'not to scale' and the Sun arrive together (three elements inside 0.4 s). | section 7 one new element per 0.4 s |
| L09 | low | 0.2 on | 'THE SKY' floats centre-top, attached to nothing and far from the picture's centre of interest; it is the only eyebrow among the three shots (11 and 14 use a bold heading), so the type system is not one system yet. Plan string is 'The sky'; capitals are the spec's eyebrow style, accepted. | section 4 |
| L10 | low | 8.8-11.1 | '24 h' (amber, takeaway) sits beside the Sun (warm yellow) and the yellow Sun line; at 480 x 270 the three warm yellows merge into one blob. | section 5 one meaning per colour |

Checked and correct: lit hemisphere faces the drawn Sun direction (terminator tilted about 21-26 deg, matching the Sun at 26 deg);
texture turns with the mark while the lighting stays fixed; turn is counter-clockwise seen from above the North Pole (west to
east); strings 'Today', 'The sky', '23 h 56 min', '24 h', 'angle exaggerated', 'not to scale' are all allowed (plan v4 and
amendment 1); dwell: '23 h 56 min' 6.0 s, 'angle exaggerated' 2.9 s, '24 h' about 2.1 s fully visible; no content enters the
tag box; nothing but the ground glow enters the caption zone (at most 41 bright pixels, glow only); no still run of 0.5 s or
more; no luma flicker (largest second difference of mean luma 0.2/255); grain about 4/255 frame to frame, no banding; at
480 x 270 every string is legible.

### Shot 11 (G-deep, 7.04 s)

| id | sev | time | what I see | rule / attribute |
|---|---|---|---|---|
| L11 | high (look) | whole shot | A horizontal bar chart on a blue gradient. The bars are flat grey-blue slabs with a bevelled end face; the "depth" is an office-chart extrusion, not an object. Nothing in the picture is the ground, the equator, a thrown object or the planet, although the fact (nothing is flung off) has an obvious object to be drawn on. Against S01 (labels living inside an illustrated, layered picture) this is the slide-deck look the tranche-2 review rejected. | section 1 the one idea; section 6 point 3; S01, S02 |
| L12 | medium | 0-2.67 | Base picture is two empty outlined rectangles and a zero rule; title fades in 0.2-0.5 s. For 2.7 s the viewer looks at what reads as placeholder boxes or a form to be filled. | section 7 base picture complete at frame 0 (met in letter, not in effect); D03 |
| L13 | medium | 3.75-4.95 | The counter (1 x to 24 x) counts blocks of the short bar's length while the short bar is still an empty outline (it fills at 4.94). The counts are true of the drawn dividers (6, 12, 19, 24 checked against divider count), so amendment 1 clarification 2 is met in letter, but the unit is undefined when it is counted. And the narrator says "twenty-four" at 3.75 while the screen shows 1 x to about 10 x: picture and voice disagree for about half a second. | amendment 1 clarification 2; section 7 a fact arrives by transformation from the thing it describes |
| L14 | medium | 6.11-7.04 | The "copy of the short bar" that lifts onto the first block is a white outline, not the filled bar; it rises through the label 'speed of the ground at the equator' (frames 152-154, about 6.35 s) and settles at about 6.75 s, 0.3 s before the cut. Total life 0.9 s. | section 7 dwell 1.5 s; K4 collision |
| L15 | medium | 5.5-7.04 | Layout jammed: the end push (scale 1.03) puts the bar's right end at x 1,870 and '24 x' at x 1,855, outside the 90 per cent title-safe line (1,824); the title's top sits at y 176, 7 px under the tag reserve (y 169) and about 16 px under the tag's drawn edge, across the tag's whole width. On a TV overscan or a platform UI the bar end is clipped. | section 2 caption zone and safe framing; maker's own "nothing checks" note |
| L16 | medium | 0.2-7.04 | Type hierarchy: 'Nothing would be flung into space' is set as a bold 5.6 per cent heading, a role the spec does not have (eyebrow 2.4 per cent or hero 9-11 per cent), and competes with the hero '24 x'. 21 uses an eyebrow for its title; 11 and 14 do not. | section 4 |
| L17 | low | 3.75-4.95 | 23 values in about 1 s (about 45 ms each) read as a slot-machine flicker, not a count. | section 7 at most one new element per 0.4 s |
| L18 | low | whole | Bloom, shadow and grain are present but invisible in practice on dark slabs; the finishing pass adds nothing a viewer would notice. | section 6 |

Checked and correct: ratio drawn true (24 blocks of about 68.8 px against a 68 px short bar front face, 24.0 : 1 within
rounding); every string is a plan string ('Case 1: the ground stops', 'Nothing would be flung into space', 'escape speed',
'speed of the ground at the equator', '24 x'); '24 x' settles about 4.9 s and holds 2.1 s; ground label 2.1 s; hero cap height
about 105 px (9.7 per cent); caption zone clear; at 480 x 270 all text legible, the tag and title crowd each other.

### Shot 14 (G-horizon, 11.6 s)

| id | sev | time | what I see | rule / attribute |
|---|---|---|---|---|
| L19 | high (look) | whole shot | The ground is four flat horizontal bands (sky gradient, sea, brown crust, dark core) with hard edges, no texture, no depth haze, no curvature, no scale cue. With thin 12 px straight arrows on it, it reads as a coloured table, not a section through a planet. Nothing in the air, the sea or the core moves; the "spin" of the plan is a static arrow. | section 2 G-horizon (sea surface, layered sky with depth haze), section 1; S01 layered illustrated section; S02 data-driven motion |
| L20 | medium | 8.55-10.4 | The hand-off is arithmetically right (each of air, sea and core loses about 116 px on screen, 149 px in layer units, the ground arrow grows to 454 px, sum conserved within 2 per cent) but visually it is a 9 per cent shrink of three long arrows and an unrelated new arrow growing from nothing. Nothing travels from the three layers into the crust, so "arrows hand a share back" is not seen. | plan row 14 motion; section 7 transformation |
| L21 | medium | 8.55-11.6 | 'ground: stopped' fades and nothing else names the crust row; the final frame shows labelled 'air', 'sea', 'core' and one unlabelled row with an arrow and 'spin is conserved'. A viewer cannot tell which layer picked up spin. | section 4 labels attached; plan row 14 |
| L22 | medium | 0-4.75 | 4.7 s of stripes and a centred text stack ('not final', 'spin cannot vanish', 'schematic, not to scale') before the first arrow. The rows for air, sea and core could be in the base picture unlabelled-by-fact; as built it is a title card on a striped ground. | section 7 base picture; D03 |
| L23 | medium | 1.4-11.6 | Text stack crowded: 'not final' (amber hero), 'spin cannot vanish' (bold white), 'schematic, not to scale' (grey) with almost no leading; the scale note sits 25 px above the air arrow and reads as a label for the air row. 'not final' rises to y 170-175 at 5.5-7.1 s (frames 132-171), 1-6 px under the tag reserve and about 10 px under the tag edge, overlapping the tag's width. | section 4; safe framing |
| L24 | medium | 0.5-11.6 | 'schematic, not to scale' at about 2.7 per cent cap height, light grey on the light part of the sky gradient: at 480 x 270 it is 7 px tall and low contrast, barely readable. It qualifies the whole picture but is placed in the headline stack. | section 4 credit at least 2.4 per cent and readable at 480 x 270; K9 |
| L25 | low | whole | Arrows are drawn straight; the plan says "still pointing east and turning". The spec note records the choice; acceptable but it removes the only motion the plan gives these layers. | plan row 14 |
| L26 | low | whole | 'not final' is the hero (largest, amber) while the shot's takeaway in the narration and the plan's last label is 'spin is conserved', set as a 4 per cent label. | section 4 hero, section 5 amber once for the takeaway |

Checked and correct: order air, sea, ground, core (D10 fixed); all arrows point east, none west; strings are plan or
amendment strings ('schematic, not to scale' listed in the spec notes, allowed by clarification 1); dwell: 'spin is conserved'
2.1 s, 'core' 5.5 s; core label bottom at about y 915, so the caption zone (y 929 on) stays clear; no luma flicker; no still run.

### All three
- No compression artefacts, banding or blocking at the master bitrate. Grain is per-frame (about 4/255 on dark flats) and
  dithers the gradients well; it is a risk after a platform re-encode at 8-12 Mb/s (crawling blocks on near-black), not
  tested here.
- No kit check keeps content off the tag box, inside title-safe or out of the caption zone; the proof passes the caption zone by
  luck in 14 (14 px) and fails title-safe in 11.

## 3. Earlier defects and kit findings

| item | status | evidence |
|---|---|---|
| D03 (11, 14, 21 open empty) | 21 fixed; 11 partly (empty outlines 0-2.7 s, L12); 14 partly (ground present, no arrow until 4.75 s, L22) | contact sheets |
| D10 (14 'stopped' with east arrow; no hand-back; core above ground) | fixed in substance (fades, sum conserved, order corrected); new issues L20, L21 | arrow measurements 196-270 |
| D11 (14 empty box 0-2.4 s) | fixed | frame 0 |
| D14 (21 flat disc; Sun unscaled) | fixed (raster Earth inset, 'not to scale'); but the geometry the old review accepted is wrong (L01) | track and frames |
| D31 (colour reuse) | fixed in these three (grey-blue data, blue motion, amber once); minor warm-yellow clash in 21 (L10) | frames |
| D32 (phone legibility: case tags, 'ground: stopped') | partly: case tags and 'ground: stopped' now legible at 480 x 270; 'schematic, not to scale' marginal (L24) | 480 x 270 frames |
| D33 (11 brace from zero; ground bar late) | partly: brace replaced by 24 repeated blocks (fixed); unit still shown after it is counted (L13) | frames 90-120 |
| K1 slide-deck look | partly: 21 lifted to NEAR by the rendered Earth; 11 and 14 remain charts on grounds | section 4 below |
| K2 base picture at frame 0 | partly (21 yes; 11 boxes; 14 no rows) | |
| K3 minimum dwell | fixed for required strings; the 11 lift is 0.9 s | |
| K4 collision check | not fixed (outline through label in 11; tag and title-safe unchecked) | L14, L15, L23 |
| K5 colour grammar | fixed for these three | |
| K6 ratio idiom | fixed (11) | |
| K7 reading grammar | partly: right = east held; title role differs per shot (L16) | |
| K8 'not to scale' component | fixed (21, 14); placement in 21 qualifies the Sun only (L06) | |
| K9 phone floor | partly (L24) | |

## 4. The look itself

The finishing pass (shadow, bloom, grain, vignette, camera drift) is competent and costs nothing, but in these clips it is
nearly invisible; it is not what decides the level. What decides it is the base picture. Where the base is a rendered,
lit image of the subject (21: the Earth lane's own colour and cloud maps on a lit sphere) the shot reaches NEAR and could reach
the benchmark once the physics and the Sun are fixed. Where the base is a gradient or stripes and the content is flat vector
marks (11 and 14), the result stays a chart with a nicer background however the marks are finished. So the compositor is not
the ceiling; flat vector marks on synthetic grounds are. Rolling this look out to forty shots as built would produce forty
shots at the level of 11 and 14, not of 21.

Best ground: G-orbit, because it is the only one that carries real image content (rendered planet, light, texture,
atmosphere), so labels are attached to a picture rather than to a page. Its bottom limb glow must go or be made consistent
with the viewpoint (L02). G-deep is acceptable only for a true pure-ratio card and needs an object, not slabs. G-horizon as
built is the weakest: stripes invite a reading as a table.

What each shot needs instead (no new strings or figures):
- 21: keep the approach. Corrected geometry with an orbital step (short exaggerated orbit arc or a Sun line that swings by
  the labelled exaggerated angle while the Earth turns), a Sun drawn as a light source (hot core, bloom that spills onto the
  day limb and nearby type), a night side with a faint lights layer from the Earth lane's maps, motion blur on the spin, no
  second limb.
- 11: the ratio drawn on the planet. A rendered Earth plate (the Earth lane's limb or full-disc view) with a short luminous
  streak riding the equator (the ground's speed) and a long streak leaving the planet along an escape path, the 24 copies of
  the short streak laid along the long one as light segments; labels attached to the streaks; same strings. If a bar idiom is
  kept, the bars should be lit rods in depth over G-orbit, not slabs on a gradient.
- 14: an illustrated cut-away of the planet (a wedge removed from a rendered sphere, or a painted layered section in the S01
  manner), with curved shells for air, sea, crust and core, texture and haze, and motion in the material itself: particle or
  streak flow eastward in air, sea and core, the crust still, then flow visibly passing from the three into the crust as it
  starts to move. The arrows can stay as the key, but the picture must move.

## 5. The five changes that lift most, in order

1. Fix 21's geometry and finish (L01 to L05): start with the star and the Sun on one line through the mark; while the Earth
   turns once, step it along an orbit arc (or swing the Sun line) by the labelled exaggerated angle; land '23 h 56 min' when the
   mark meets the star and '24 h' when it meets the Sun again. Remove the bottom limb glow from G-orbit for pole views; draw
   the Sun as a light source with bloom spill; add a night lights layer; slow the turn to 3 s or add 180-degree shutter motion
   blur.
2. Replace the G-horizon stripes in 14 with a curved, textured cut-away section and make air, sea and core visibly flow
   eastward (particles or streak lines at a steady rate); stage the hand-off as flow segments travelling from the three layers
   into the crust while their arrows shorten; keep the crust identifiable after 'ground: stopped' fades (texture and position,
   or a plan-approved label); give 'spin is conserved' the hero role or the amber.
3. Rebuild 11 on a picture: draw the two speeds as streaks on a rendered Earth plate (or lit rods in depth on G-orbit); fill
   the short bar first and count only after the unit exists; time the count so '24 x' lands on the word "twenty-four"; delete
   the empty outline slots; lift a filled copy and hold it at least 1.5 s, clear of the label.
4. Add a framing check to the kit and fix the type stack: every element at least 40 px outside the tag box, inside 90 per cent
   title-safe (x 96-1,824, y 54-929), nothing above y 929 in the caption zone; one title role for all shots (eyebrow); leading
   at least 0.25 em between stacked lines; move 'schematic, not to scale' to a credit position near the picture's lower right,
   at least 2.8 per cent cap height and at least 4.5 : 1 contrast.
5. Make the finishing pass visible where it matters: arrows and bars as shaded, thicker strokes with real glow; motion blur on
   any move over about 4 px per frame; then encode a test through a platform-like 8-12 Mb/s H.264 pass and check that the
   grain does not turn into crawling blocks on the dark grounds.

## 6. What I could not judge
- Sound: the clips have no audio; sync was checked only against the measured cue times in the shot specs, not heard.
- The shots in the cut: neighbouring shots, plate-to-diagram transitions, and whether 21's Earth matches the Earth lane's
  plates in colour and lighting.
- Platform re-encode behaviour of the grain (no encode was run, to keep CPU use light).
- Colour-vision simulation and exact cap heights beyond the spot measurements given above.
- Whether the Earth lane's maps used in the 21 inset are cleared for this use (rights ledger not checked).

Counts: high 3 (L01, L11, L19), medium 15, low 8.
