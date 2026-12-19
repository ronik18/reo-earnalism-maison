# Independent review A: diagram clips of roll-out 2 (shots 22, 28, 38, 44, 47, 48)

Film: "What Would Happen If Earth Stopped Rotating?". Reviewer did not make these clips. Read only; nothing in the
repository was changed. Date: 18 December 2026.

Clips: `production/audiovisual/earth-stops/media/diagram-clips-rollout2/shot-NN-finished.mp4`. Specs:
`docs/media-studio/render/vector/shots/shot-NN.json`. Plan: `docs/media-studio/flagship/earth-stops/direction-manifest-v4.md`
table 2 and amendments 1, 2 and 7. Timing: `production/audiovisual/earth-stops/timing/timing-v5.json`. Script:
`docs/media-studio/flagship/earth-stops/script-v7.5.md`. Rules: `docs/media-studio/flagship/earth-stops/look-spec-v1.md`,
contracts v2 to v4 (rows R-B1, R-E5).

## Method (own measurements, no maker figures used)

- sha256 of every clip computed and compared with `production/audiovisual/earth-stops/assembly/source-rulings.json`: all six match
  (22 `cdbb8c6a...`, 28 `ad1c634f...`, 38 `37d754e9...`, 44 `82b246f1...`, 47 `7b96ff61...`, 48 `ed71eea6...`).
- ffprobe: h264, 1920 x 1080, yuv420p, 24 fps, no colour tags. Frames decoded and counted: 302, 133, 131, 196, 156, 306, equal
  to each spec's `frames`.
- Frames extracted at 1920: every 12th frame, the last frame, and each cue frame with +6 and +12 frames (24 to 48 frames a shot).
  Contact sheets at 480 px, the last frames at 960 px and a 390 px wide copy of the end state of every shot were viewed.
- Whole-clip motion: every frame decoded at 480 x 270 grey, frame-to-frame differences for pops and still stretches.
- Text extents measured on the 1920 frames (title-safe 96 px sides, caption zone below y 929); caption zone luma on every frame.
- Marker tracking on the 1920 frames of shot 48 (Moon centre); Earth texture rotation estimated by rotating one frame onto a
  frame 6 later (shots 44, 47); Earth crops compared over time (22, 48: texture must not turn).
- Y and U ranges with ffmpeg signalstats (every 24th frame); a contrast stretch (x6) of a dark background for banding.

## Common observations (all six)

- **Colour.** Untagged; Y runs 7 to 10 at the bottom and 242 to 248 at the top, which is lossy-coding overshoot of grain and
  bright marks, not a full-range encode. Read with the declared BT.601 limited matrix (source rulings), the colours are as
  intended. If a player read them as BT.709 the shift is small (sky blue (91,184,240) would show as about (82,178,244), amber
  (240,170,60) as about (248,170,54)): visible only side by side with a BT.709 neighbour. Not a defect of the clips, provided the
  assembly honours the declaration. Super-black and super-white codes are clipped on decode; no visible effect seen.
- **Caption zone and margins.** No pixel above luma 42 below y 929 in any frame of any clip; every label inside 96 px side margins
  (rightmost ink: 'exaggerated' at x 1736, 'east' at x 1679).
- **Frame 0 is not the complete base picture** (look spec 7): in 22 and 28 the sky ring, stars and Sun, in 44 the bulge ellipse,
  Moon and coast marker, in 47 the Moon and spin arrow, in 48 the dashed orbit, in 38 the shell outline fade in over frames 0 to 6.
  At a hard cut this reads as a quick build. Low (L-all-1), frames 0 to 6 of each clip.
- **No hero figure**: '27 days', '12 h 25 min', '3.8 cm a year' are set at label size (cap about 3.7 per cent of frame height), not
  the look spec's hero size (9 to 11 per cent). Low (L-all-2).
- **Background banding**: broad horizontal bands visible only after a x6 contrast stretch; not visible at normal viewing with grain.
  No defect.
- Corner tags agree with the plan rows and amendment 7 item 2 (22, 28, 48 'Case 3: no spin left'; 38, 44, 47 'Today'). No agency
  name on screen (R-E5).

## Shot 22 (S27 to S28, 302 frames) - FIX NEEDED

Cues against timing v5 hold: 'no turning' readable by f12 (word 0.46 s), 'stop the turning' f97 to f103 (word 4.06 s), 'a little
less than one degree a day' f232 (9.66 s), 'east' f243 (eastward 10.14 s), 'against the fixed stars' f249 (word 11.58 s, early by
the 1.5 s rule), all held to the end. Earth texture does not turn (f0, f144, f301 compared); the lit half follows the Sun. Sun
moves counter-clockwise (eastward seen from above the north pole), with the 'east' arrow and the trail arrow agreeing.

- **M22-1, Medium (f144 to f301).** The Sun sweeps about 110 to 130 degrees on screen in about 6 s while the label says 'a little
  less than one degree a day'. The time-lapse is not stated anywhere on screen. A first-time viewer has no way to know how many
  days pass; the brief's open point is confirmed: the exaggeration is not labelled. Needs a qualifier (amendment 1 rule 3 allows
  'not to scale'; a time qualifier such as shot 48's 'no timescale' is a plan string, so this is root's ruling).
- **M22-2, Medium (f184 to f301).** Plan cue 9.2 [circle] asks for an 'orbit arrow round the Sun', the cause ('because we still
  circle it'). What is drawn at the cue (f190) is a cyan arrow along the ecliptic beside the Sun, i.e. the Sun's apparent path.
  Nothing on screen shows Earth circling the Sun, so the picture reads as the Sun circling a stopped Earth.
- L22-1, Low: two cyan arrows (left, trail; right, 'east') carry the same direction; acceptable but redundant.

First-time viewer: "Earth has stopped turning, the stars stay put, and the Sun still creeps round the sky eastward."

## Shot 28 (S32, 133 frames) - ACCEPT AS A CLIP

Moon leaves the Sun at f25 (word 'race' 1.05 s), laps counter-clockwise (the same eastward sense as shot 22) and closes the lap on
its starting stars at about f120; the Sun meanwhile moves about 27 degrees (measured from the Earth centre on f0 and f132), which
matches the sidereal month against the year. 'about 27 days' from f80 (3.33 s; word '27' at 4.01 s), 2.2 s on screen to the end,
legible at 390 px. No pop (largest changes f78 to f84 are the label fade); no still stretch.

- L28-1, Low: the Sun and the Moon are unlabelled (plan gives no labels). The yellow Sun against the white Moon, plus the narration
  naming both on the cue, make them readable; a silent viewer would have to guess which dot is the Moon.
- L-all-1 (frame 0 build), L-all-2.

First-time viewer: "The Moon would run once round the sky in about 27 days while the Sun barely moves."

## Shot 38 (S45, 131 frames) - FIX NEEDED

Cues hold: outline and 'schematic, not to scale' f5 to f11 (word 'Rotation' 0.22 s), outer core fill f60 onward (liquid 2.46 s),
columns f86 to f109 (3.58 s), dashed axis f109 to f115 (4.54 s). Proportions measured on f130 agree with the notes (inner core about
0.2, outer core about 0.55 of the radius); the six columns lie outside the inner core's tangent cylinder, parallel to the axis.
Caption cap height about 30 px (2.8 per cent, meets the credit size); at 390 px it is legible only just.

- **H38-1, High (all frames).** The base picture is a flat grey disc with flat fills and straight vector lines: no rendered,
  lit cut-away, no texture, no motion in the material (columns are static once drawn). Look spec section 11 items 1 and 3 say
  flat vector marks on a synthetic ground are not rolled out to any further shot and a sectional subject is a curved, textured
  cut-away with motion in the material. Judged against section 9 this shot is BELOW.
- **M38-1, Medium (all frames).** Nothing says this is Earth: no crust or surface, no label for liquid iron, core or columns (plan
  gives none, as the maker notes). Without sound it is concentric circles with blue arrows. The narration names 'liquid iron' and
  'columns' but not the core; the brief's open point is confirmed as a comprehension defect that needs a plan string or a picture
  that reads as Earth's interior.
- L38-1, Low: arrows read up, up, down on each side (f109), not strictly alternating as the notes say; the inner core is a shaded
  sphere inside a flat section (mixed drawing modes).

First-time viewer: "Something about spinning arranges flows into vertical columns inside a ball."

## Shot 44 (S53, 196 frames) - FIX NEEDED

Coast marker turns counter-clockwise; one full turn f36 to f168 (5.5 s); the Earth texture turns the same way (estimated 18 to 19
degrees per 6 frames, the marker about 16; same sense, rate agrees within the precision of the estimate). Marker swells at the far
bulge f103 (word 'high' 4.05 s) and the near bulge f168 (word 'minutes' 7.41 s). 'high tide about' from f97, 'every 12 h 25 min'
from f138 (word '12' 5.73 s), 2.4 s to the end; both legible at 390 px. The split label reads in order; acceptable (Low at most,
the first line stands alone for 1.7 s).

- **M44-1, Medium (f6 to f195).** The tide bulges are an ellipse about 1.24 times wider than the Earth disc (measured on f195,
  232 by 187 px at half size). The real bulge is far below a pixel; the shot carries no 'not to scale' or 'exaggerated' note
  (amendment 1 rule 2 applies and rule 3 allows the string; shot 48 labels the same kind of drawing). At 390 px the ellipse reads
  as a halo or outline round the planet, not as water.
- L44-1, Low: the first pass through the near bulge (f36, word 'carries') shows no swell; the half-turn equals exactly half a
  rotation with a fixed Moon, so the drawing itself implies 12 h, not 12 h 25 min (the label carries the true figure).
- L44-2, Low: the Moon is an unlabelled white dot at about two Earth diameters (no scale claim, no note).

First-time viewer: "As Earth turns, a point on the coast passes the two sides of an oval twice a turn: high tide about every
12 h 25 min."

## Shot 47 (S56, 156 frames) - FIX NEEDED

Earth turns counter-clockwise, the blue spin arrow under it agrees; the amber brake arrow (opposite) from f47 (word 'brakes'
1.73 s); the Moon drifts right from about f71 ('drifts' 2.97 s); '3.8 cm a year' from f101 (word 4.21 s), 2.3 s to the end,
legible at 390 px.

- **M47-1, Medium (f71 to f155).** The Moon moves about 100 px outward on screen under a label of 3.8 cm a year, with no
  'not to scale' or 'exaggerated' note. The maker's own note calls the drift hugely exaggerated; amendment 1 rule 2 applies and
  rule 3 lets the shot carry the string without a plan change. The brief's open point is confirmed.
- L47-1, Low: the ghost ring left at the Moon's start is a small dim dashed circle, about 6 px wide at 390 px; the drift is
  readable mainly from the Moon's motion, not from the ring.
- L47-2, Low: amber is used for the brake arrow, while the look spec keeps amber for the one takeaway; the takeaway figure is white.

First-time viewer: "The Moon slows Earth's spin and moves away from us by 3.8 cm a year."

## Shot 48 (S57, 306 frames) - FIX NEEDED

Tag line 'direction only, not to scale, no timescale' under the corner tag from f6, cap about 31 px (2.9 per cent); at 390 px
it is about 6 px and legible only just. 'runs backwards' f41 to f47 (word 2.03 s). Moon appears f83 (3.46 s), circles
counter-clockwise (prograde) with its arrow from f108 ('faster' 4.27 s). Bulge ellipse and 'exaggerated' from f158 ('tides'
6.51 s): the bulge axis lies about 22 degrees behind the Moon in its direction of travel (Moon at about 22 degrees above the
horizontal from the Earth centre, bulge axis horizontal), which is the right sense. Earth texture does not turn (f0, f144, f240).
Spin arrow from f262 ('spin' 10.67 s), counter-clockwise, the same sense as the orbit: correct for spin-up. The Phobos inset
is absent, as amendment 2 (`direction-manifest-v4-amendment-2.md`, row 48) requires; the tag line is the plan's own string and
sits under the corner tag as the plan row asks. Neither is a defect.

- **H48-1, High (f168 to f305, 5.75 s).** The Moon stops circling at about f168 (7.0 s): measured centre (1260, 484) at f168,
  (1258, 476) at f216, then (1242, 480) from f240 to f305; the only change is the 16 px inward step. The narration over this
  span says the tides 'would trail behind it, drag it inward and begin to spin Earth up'; the plan row asks for 'the Moon marker
  circling'. A trailing bulge beside a Moon that is not moving shows the effect without its cause, and a first-time viewer sees
  the Moon park.
- **M48-1, Medium (f216 to f240).** The plan row's main motion, 'one small inward step against the dashed orbit', is 16 px
  (0.8 per cent of the frame width): about 3 px at 390 px and hard to see even at 1920 against the dashed orbit. It does not read
  as 'drag it inward'.
- L48-1, Low (f157 to f158): 'exaggerated' and its leader appear in one frame at full brightness (pop; look spec 7 'nothing
  pops').
- L48-2, Low: the tag line, the one disclosure of the exaggerations, is at credit size and only just legible at 390 px.

First-time viewer: "On a stopped Earth the Moon's tides would lag behind it and start spinning Earth up again" (if they notice the
small step; if not, "the Moon stops and Earth starts to spin").

## Verdicts

| Shot | Verdict | High | Medium |
|---|---|---|---|
| 22 | FIX NEEDED | - | M22-1 unlabelled Sun time-lapse; M22-2 no orbit arrow round the Sun (plan cue [circle]) |
| 28 | ACCEPT AS A CLIP | - | - |
| 38 | FIX NEEDED | H38-1 flat vector section, look spec 11 | M38-1 does not read as Earth's interior, no labels |
| 44 | FIX NEEDED | - | M44-1 tide ellipse exaggerated, unlabelled |
| 47 | FIX NEEDED | - | M47-1 Moon drift exaggerated, unlabelled |
| 48 | FIX NEEDED | H48-1 Moon stops orbiting for the last 5.75 s | M48-1 inward step too small to read |

A clip accepted here is accepted as a clip only, not as part of the film.

## Not judged

Sound and the voice against the picture (only timing v5 word times were used), the cuts to the neighbouring shots (including
whether the frame-0 build and the Earth-Moon distances differ from shots 21, 23, 27, 43, 45, 46 and 49), a real phone or
television screen (390 px copies were judged on a monitor), and the assembly's actual colour conversion of the untagged clips.
