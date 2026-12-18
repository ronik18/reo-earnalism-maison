# Independent review, diagram clips fix pass 5, reviewer A: shots 22, 38, 44, 47, 48, 52

Clips: `production/audiovisual/earth-stops/media/diagram-clips-fix5/shot-NN-finished.mp4` (maker's state).
Method: ffprobe decode count and colour tags; contact sheets of every 12th frame (every 8th for 38, every 10th for 47);
full 1920 frames at cue frames and at the last frame; 390 px copies for phone legibility; pixel measurements (Moon track
in 48, material change in 38, line brightness in 52, ellipse size in 44). Narration from timing v5 words; script v7.5;
contract v4 rows R-B1 and R-E5. No sound was heard; no clip was played in real time.

## Encoding (all six)
| Shot | Frames (spec / decoded) | Tags |
|---|---|---|
| 22 | 302 / 302 | yuv420p, tv, bt709 x3 |
| 38 | 131 / 131 | same |
| 44 | 196 / 196 | same |
| 47 | 156 / 156 | same |
| 48 | 306 / 306 | same |
| 52 | 238 / 238 | same |
No banding or blocking seen on the dark grounds or on the cut-away gradients at 1920.

## Earlier findings
| Id | Status | My measurement |
|---|---|---|
| M22-1 | CLOSED | "sped up, not to scale" is on screen from f130 (the `sun` cue, 5.42 s), when the Sun starts to sweep, to the last frame; legible at 390 px (grey, small, just readable). |
| M22-2 | NOT CLOSED | The "orbit arrow" is a cyan loop about 100 px across drawn round the Sun marker itself (drawn in f187 to f196, then carried with the Sun to f301). It does not pass round the Sun at Earth's distance and Earth sits still at the centre, so it reads as the Sun spinning or as a highlight ring, not as Earth circling the Sun. The picture still reads as the Sun going round a stopped Earth while the narration says "because we still circle it". |
| H38-1 | CLOSED (Low residual) | Textured mantle and outer core, radial lighting, a dark crust rim; the material moves (mean frame difference 9 levels in the mantle and 17 in the outer core over 6 frames, f112 to f130). Residual: it is a flat textured disc, not a cut into a visible sphere. |
| M38-1 | CLOSED | "liquid iron", "columns" and "axis" are labelled with leaders; reads as a planet's interior with "Today" and "schematic, not to scale". |
| M44-1 | CLOSED | "exaggerated, not to scale" under the planet from f0 to f195. The ellipse measures 466 by 378 px (1.23 to 1) at f195. |
| M47-1 | CLOSED | "not to scale" enters with "3.8 cm a year" at f101 and stays to f155. |
| H48-1 | CLOSED | Moon centre tracked: (1084,289) f96, (711,471) f175, (694,591) f216, (750,645) f240, (802,731) f280, (824,753) f292, (850,773) f305: it moves on every sampled frame to the end. |
| M48-1 | CLOSED | Moon distance from the planet centre about 287 to 293 px at f175 to f216, about 252 to 256 px from f240 on: a step of about 35 to 40 px, visible against the dashed orbit at 1920 (about 8 px at 390 px). |
| L48-1 | CLOSED | "exaggerated" fades in over several frames from about f156. |
| M52-1 | CLOSED (wording) | The card reads "To stop the whole planet / something outside Earth / would have to take that spin away". See M52-2 for how long it stays. |

## New strings flagged by the maker
- "sped up, not to scale" (22): true (the Sun sweeps about 17 degrees a second on screen against a true rate of under one degree a day; markers are not to scale); needed (M22-1); legible at 390 px, just. R-B1 is about the globe's oblateness and the globe here is seen pole-on, so no factor is owed under R-B1's wording; a time factor would be root's ruling.
- "exaggerated, not to scale" (44): true (the drawn bulge is about 0.2 of the radius, the real one far below a pixel); needed; legible. It sits under the planet with no leader, so it covers the whole drawing rather than the ellipse alone; acceptable. No factor owed under R-B1's wording (tide bulge, not oblateness); a factor would be very large and is root's ruling.
- "not to scale" (47): true (the drift on screen is about 100 px for 3.8 cm a year); needed; legible. It sits directly under "3.8 cm a year", so it can be read as qualifying the figure; Low.
- "liquid iron", "columns", "axis" (38): all three are words of the sentence the shot sits under ("Rotation also helps organise the liquid iron into columns along the axis."); true, needed, legible.

## Shot 38 against the script
Layers drawn: a thin dark rim (crust), a textured mantle, the outer core with six alternating column arrows (left up, down, up; right down, up, down) outside the inner core, a pale inner core, a dashed vertical axis and a spin arrow above. The narration names liquid iron, columns and the axis; the previous sentence names "a core of molten iron and nickel". The mantle, crust and a separate inner core are drawn but not named or claimed; no label states anything the script does not say. Marked "schematic, not to scale" on every frame. Spin arrow's front edge moves right, consistent with west-to-east as seen from the equator with north up.

## Per clip

### 22: FIX NEEDED
- Medium, M22-2 not closed (f187 to f301): loop round the Sun marker reads as the Sun spinning, not as Earth's path round the Sun.
- Low (f96 to f120): the Sun marker passes over star dots on the ring and merges with them into one blob for a few frames.
First-time viewer: "Earth has stopped and the Sun goes round it, a little under a degree a day."

### 38: ACCEPT AS A CLIP
- Low (f78 to f130): "axis" and "schematic, not to scale" are about 20 px apart and read as one block.
- Low (all): flat textured disc rather than a cut into a sphere (H38-1 residual).
First-time viewer: "Spin organises the liquid iron in the core into columns along the axis."

### 44: ACCEPT AS A CLIP
- Low (all frames): the tide ellipse is still a thin pale outline and is not named; at 390 px it can read as a halo rather than water (the residual half of the earlier M44-1 text).
First-time viewer: "As Earth turns, a place passes through two tide bulges, so high tide comes about every 12 h 25 min."

### 47: ACCEPT AS A CLIP
- Low (f71 to f100): the exaggerated drift starts at the `drifts` cue, about 1.25 s before "not to scale" arrives.
- Low: "not to scale" under the figure can be read as qualifying the figure.
- Low, L47-1 unchanged: the ghost ring is about 6 px at 390 px.
First-time viewer: "The Moon slows our spin and drifts away 3.8 cm a year."

### 48: FIX NEEDED
- Medium (about f100 to f115, worst at f108): the Moon's glow touches the last word of the tag line "direction only, not to scale, no timescale" at the top of its orbit; at f120 the gap is about 10 px.
- Medium (about f230 to f305): the leader of "exaggerated" ends with its arrowhead next to the Moon's glow (the brush the maker flagged near f175 continues to the end), so the label reads as pointing at the Moon rather than at the lag angle between bulge and Moon.
- Low (f276 to f305): the Earth spin-up arrow and the Moon's direction arrow are two parallel cyan arrows side by side under the planet; the spin-up arrow is not clearly attached to Earth.
Trailing direction checked at f305: bulge axis at about 200 degrees, Moon at about 238 degrees, motion counter-clockwise, so the bulge trails. Correct.
First-time viewer: "On a stopped Earth the Moon circles, its tide lags and drags it inward."

### 52: FIX NEEDED
- Medium, new M52-2 (f97 to f118): the third line "would have to take that spin away" is at full brightness for 22 frames (0.92 s) and the card fades out by f126, while the next card's first word is at f136: f127 to f135 are empty. The sentence's key line is on screen for under the 1.5 s dwell used elsewhere for a fact, with time free to hold it.
First-time viewer: "Only something outside Earth could stop its spin; the film does not claim how."

## What I could not judge
Sound and the sync of words to the voice heard; cuts to neighbouring shots and the whole film; a real phone or television
(390 px copies only); motion judged from sampled frames, not real-time playback (smoothness between samples in 38's
shimmer and 48's Moon not watched); whether a numeric factor is wanted for 22, 44 and 47 (R-B1 does not ask for one here
by its wording; root's ruling).
