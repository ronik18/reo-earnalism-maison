# Plate-and-overlay compositor (earth-stops)

The plan's "T1 Plate + ..." shots are a rendered Earth plate (a still, or frames of a moving clip) with the vector
lane's labels, panels, markers, dials and insets over it. This folder holds the compositor that makes them, its tests, and
the proof on three shots (31, 29, 18). Nothing here is accepted: the clips are for an independent reviewer to judge.

| file | what it is |
|---|---|
| `composite.py` | the engine and its command line (`--check`, `--stills`, render) |
| `geo.py` | a plate's camera from its Earth lane shot file: latitude and longitude, or a limb position angle, to plate pixels |
| `measure.py` | the self-check by measurement, and the contact sheets in `evidence/` |
| `shots/shot-NN.json` | one spec per shot |
| `tests/` | `test_geo.py`, `test_composite.py` |
| `evidence/` | small JPEG contact sheets of the encoded proof clips |

Clips, stills and measure reports are written to the scratch folder, never here
(`/tmp/claude-0/s/225564268549/scratchpad/composite/`; `COMPOSITE_OUT` and `COMPOSITE_PLATES` change the output and plate
folders).

## What one frame is

1. **The plate, moved.** The plate is opened once at full size as float planes. Each frame cuts a continuous crop box out
   of it (fractional, never rounded to whole pixels) and resamples that box to 1920 x 1080 with a Lanczos filter. The move
   is keyed in the spec: zoom relative to the plate fitted to the frame, centre in plate fractions. Zoom is interpolated
   geometrically (a constant rate of scale change), position linearly, both at constant speed; `"ease": "ends"` eases a
   key pair in and out, used only where the plan's "Camera / move" column names eased ends (none of the three proofs).
   A plate is a single still of any size or a numbered frame sequence (`"sequence": {"pattern": "...%04d.png", "first":
   N}`); frame i of the shot reads frame `first + i`.
2. **The overlay**, drawn in output pixels with the vector lane's own kit, imported read-only: `pictures.Layer` and its
   text, line and disc primitives, type roles and corner tag, `tokens` colours, `finish.finish_frame` for shadow and
   bloom. Cue times come from timing-v4 through the vector lane's `retime.retime`, applied in memory when the spec loads
   (the spec file keeps the plan's 150 wpm offsets). A label starts to fade in 0.15 s before its cue and is full 0.25 s
   after it.
3. **A finish that cannot change the plate.** Shadow and bloom are computed from the overlay marks only; grain is
   multiplied by the overlay's ink alpha; no vignette or grade is applied on a plate shot. Outside the overlay pixels and
   their shadow and glow, the finished frame is the moved plate (tested at 2 levels per channel; measured 0 or 1 level
   on the proofs).

Output: `shot-NN.mp4` (1920 x 1080, 24 fps, H.264 High, yuv420p, crf and preset from the vector lane's finish params,
exactly the timing-v4 frame count, `-frames:v` enforced) and `shot-NN.manifest.json` (every input with its sha256: plate,
Earth lane shot file, timing, finish params, fonts; the whole re-timed spec; git HEAD plus the sha256 of every code file
used, since the files are uncommitted; frame count; wall seconds).

### Scale limits

* No zoom on any plate goes above 1.0 native scale on a plate of 3840 px or more: `plate_view` refuses it
  (`test_never_above_native_on_a_final_plate`). A 3840 plate can therefore be pushed to 2.0 x the fitted frame before it
  would soften.
* A 1920 x 1080 plate is already at 1.0 native when fitted to the frame, so **the highest zoom it takes before softening is
  1.0**: any push past the fitted frame upsamples it. The proofs keep every 1920 plate at or below 1.0 (push 0.96 to 1.00,
  drift at 0.98 or 1.0). A zoom below 1.0 shows the plate's own edge, which the compositor allows only when every border
  pixel of the plate is within 2 levels of black (space): the plate is then padded with its own black. A plate with a
  non-black border that a move would leave is refused.
* Shot 64's plan move (a reverse push from a 1.08 crop) on 1920 frames would upsample by 1.08 at its start; it needs MV-3
  frames at 3840 (or a smaller crop).

### Positions never depend on the plate's pixel size

* Margin elements: `{"frame": [x / 1920, baseline y / 1080]}`.
* A place on the globe: `{"geo": [lat, lon]}`, through the plate camera of the Earth lane shot file (camera position,
  target, up, roll, lens and sensor, axis tilt and azimuth, start longitude, spin keys, WGS 84 flattening; the same
  `planet_matrix` as `earth_spec.py`, tested equal), then through the move. A place on the far side is refused.
* The limb: `{"limb": degrees clockwise from screen up, "out": px}`, found by bisection on the ray-ellipsoid test. Tested
  against the rendered coverage pass of PL-1 and PL-9: within 0.35 px at twelve angles.
* The same geo point lands on the same output pixel whether the plate is 1920 or 3840 wide (tested).

## How a shot spec is written

```json
{
  "shot": 31, "template": "T1 Plate + T2 Overlay", "case_tag": "Today",
  "plan_row": "<the row's content column, copied>",
  "plan_text": ["<every quoted string the row (with amendments) gives>"],
  "strings": {"label": "Earth: atmosphere today", "...": "..."},
  "duration": 3.2,
  "cues": [{"action": "plate", "t": 0.0, "word": "t"}, {"action": "label", "t": 1.2, "word": "earth"}],
  "plates": [{"id": "PL-1", "source": "plates4/pl-01_0001.png", "sha256": "...", "shot_file": "pl-01.json",
              "from": null,
              "move": {"keys": [{"t": 0, "zoom": 0.96, "centre": [0.5, 0.5]}, {"t": "end", "zoom": 1.0}]}}],
  "elements": [
    {"type": "text", "id": "label", "key": "label", "cue": "label", "role": "note", "align": "right",
     "at": {"frame": [0.9375, 0.1259]}, "lines": ["Earth:", "atmosphere", "today"], "leading": 1.35},
    {"type": "limb_marker", "id": "limb-mark", "cue": "label", "limb": 52, "inside": 8, "length": 30}
  ],
  "notes": "...", "questions": ["..."], "ref": "R01"
}
```

* `strings` may hold only strings that are in `plan_text`, and `plan_text` only strings that are char-for-char in the plan
  or its amendments (`test_every_string_is_char_for_char_in_the_plan`). A wrapped label gives `lines` that must join with
  single spaces to its string; a panel gives `pieces` (each with its own cue) that must join to its string. `--check`
  refuses anything else.
* Cue times are the plan's seconds from the shot start; `key_time` also takes `"end"`, a cue name, or `"cue+seconds"`.
* Plate cuts: a later plate with `"from": "<cue>"` takes over, as a hard cut, on that cue's frame.
* Element types: `text`, `panel` (a rounded dark plate whose words arrive piece by piece; `"opacity": 0` gives words
  revealed piece by piece with no plate), `limb_marker`, `geo_marker`, `leader` (a line between any two positions),
  `dial` (an arc and needle with no numbers; its value follows a schedule of `[time key, value]`), `section` (the T5
  cross-section inset of shot 18). Each element can be limited to one plate (`"plate": 1`) and faded out on a cue
  (`"out"`).
* Colours by token name only (`INK`, `INK2`, `SKY`, `DATA`, `AMBER`, `STOPPED`, `SUN`, `LINE`, `PANEL`); type by the kit's
  roles (`label`, `note`, `credit`, ...).

Commands:

```sh
PY=/tmp/claude-0/s/225564268549/scratchpad/venv/bin/python
$PY composite.py 31 --check            # spec, plate sha256, strings, framing on every frame
$PY composite.py 31 --stills 0 21 40   # PNG frames to the scratch folder
nice -n 10 $PY composite.py 31         # the clip and its manifest
$PY measure.py 31 --clip <scratch>/composite/clips/shot-31.mp4 --report <scratch>/composite/measure-31.json
$PY -m pytest -p no:cacheprovider --basetemp=<scratch>/pt-composite -q docs/media-studio/render/composite/tests
```

## The proof: shots 31, 29 and 18

Shot 29 was picked over 27 because 27 needs the T8 year-clock inset, which no kit has yet (its state also carries over
from shot 26 and its lower-half label is not given as a string), and 27 is 1.71 s long; shot 29's row is buildable in full
from plates that exist and passed review (PL-9 provisionally fit, PL-10 from round 7 as the round 8b review asks) and it
tests a plate cut, a lower-third panel revealed word by word and two credits.

Measures (from `measure.py`, every 6th frame plus every cue frame, cue + 0.25 s and cue + 1 s; R-D1 on the encoded clip
with `assembly/check_master.py`'s own functions: 160 x 90 grey, step 0.10, 12-frame window 0.50):

| measure | 31 | 29 | 18 |
|---|---|---|---|
| frames (ffprobe, = timing-v4) | 74 | 101 | 288 |
| cues on the measured voice (s, frame) | plate 0.00 (0); label 0.88 (21) | panel 0.19 (4); hot 1.87 (45); cut, cold, would 2.01 (48) | section 0 (0); rock 0.98 (24); dial 2.98 (72); bulge 4.26 (102); shrink 5.10 (122); slow 6.26 (150); fall 7.46 (179); pace 8.82 (212); round, together 9.80 (235) |
| strings on screen not in the plan | none | none | none |
| framing problems (safe area, tag clearance, line spacing) on every frame | 0 | 0 | 0 |
| overlay ink or glow in the caption zone (rows 929 to 1079), largest value | 0 | 0 | 0 |
| R-D4 share of the visible planet under panels (plan figure) | 0.0 % (5 %) | 16.2 % (22 %) | 0.0 % (12 %) |
| share of the visible planet under any overlay ink | 0.01 % | 16.2 % | 6.4 % |
| least planet fill of the frame | 34.5 % | 34.3 % | 39.4 % |
| largest difference from the moved plate outside overlay reach (64 px), levels | 1 | 0 | 0 |
| largest scale, output px per plate px | 0.999 | 0.998 | 1.000 |
| R-D1 longest run with no counted change | 0 frames | 0 frames | 2 frames (0.08 s) |
| least text contrast (WCAG, label colour vs the brightest 5 % behind it) | 10.47 | 10.47 | 4.77 ('rock can flow', white on the inset's rock fill; every other label 10.35 or more) |
| wall seconds to render (four shared cores, `nice -n 10`, the machine under other load: load average 7 to 11) | 153 | 186 | 487 |

Notes on the measures. The cover, caption, plate and contrast figures are measured on the finished frames in memory (before
encoding), the frame count and R-D1 on the encoded clip. Shot 18's inset sits wholly in the right margin, so it covers
none of the planet (the plan's 12 per cent assumed the inset touching the limb); its 6.4 per cent of ink over the planet is
the statement text over the dark night half. On shot 18 the first render, with the section drawn at 4 x 4 samples per
2x pixel, ran past 30 minutes on the shared machine and was stopped; the section is now drawn at 2 x 2 per 2x pixel (4 x 4
per output pixel) and cached on its shape, and the clip here is that render. All three clips and manifests are from the
same code revision (the sha256 of each file is in the manifests).

Frames for the reviewer (also on the contact sheets in `evidence/`):

* **31** (`evidence/shot-31-cues.jpg`: frames 0, 21, 27, 40, 60, 73). Frame 21 is the label's cue, frame 27 it is full;
  look at the limb marker on the lit right limb (position angle 52 degrees) and its leader, both moving with the push; the
  credit in the lower right margin. Frame 73 is the end of the push (scale 1.0).
* **29** (`evidence/shot-29-cues.jpg`: frames 0, 4, 10, 45, 47, 48, 54, 75, 100). Frame 4 the panel arrives, 10 it reads
  'Not modelled:'; 45 'how hot'; 48 the hard cut to PL-10 with 'and how cold' and 'that world would get' arriving
  together (see question 2); 54 the panel is full. The two credits stay in the upper margins.
* **18** (`evidence/shot-18-cues.jpg`: frames 0, 24, 72, 102, 122, 150, 179, 212, 235, 260, 287). Frame 24 'rock can flow'
  inside the rock body; 72 the dial; 102 the bulges tinted; 122 the bulges begin to shrink; 150 'slow spin-down'; 179 the
  dial falls; 212 'slowly enough for the rock to keep pace'; 235 'rock and sea round out together' (the one amber); 287
  both round.

## All 35 plate shots

Plate state is from the render lane's reviews (round 7 and round 8b): PL-1 and PL-3 fit; PL-2, PL-6, PL-7, PL-9
provisionally fit; PL-10 fit as its round 7 file; PL-11 and PL-13 not fit; PL-4, PL-5, PL-8, PL-12 exist only from early
rounds and are not reviewed recently. The moving clips MV-1, MV-2, MV-3 exist only as timing test frames, not as frame
sequences.

| shot | plate or clip | overlay family | buildable today? | what it lacks |
|---|---|---|---|---|
| 01 | MV-1 0.0-9.6 | T2: title that shrinks to a question bar, 'you' pictogram on the equator, time-lapse label | no | MV-1 frames; title-to-bar transition; pictogram marker |
| 02 | MV-1 9.6-14.8 | T2: labels, sea arrows, stake inset | no | MV-1 frames; arrows with heads; stake inset |
| 03 | PL-2 | T2: caption, dial 'turning against the stars' with invented star dots and a Sun | no | star-dot ring and Sun mark on the dial |
| 04 | PL-2 | T2: three case tiles in the left margin, caption | no | a case-tile element in the tag's look |
| 05 | MV-2 0.0-3.6 | T2: title tile shrinks to the tag, ground outline along the equator | no | MV-2 frames; tile-to-tag transition; geo polyline |
| 07 | MV-2 0.0-9.2 | T2: labels, east arrow, readout | no | MV-2 frames; arrows with heads; readout |
| 08 | PL-3 | T2: latitude lines on the globe, east arrows scaled by cosine, cosine-curve inset | no | geo polylines and arrows; a chart inset |
| 13 | MV-2 1.6-9.2 | T2: lower-third panel revealed word by word | elements yes, clip no | MV-2 frames only |
| 15 | PL-4 | T2: tile shrinks to the tag, spin dial falls | no | tile-to-tag; PL-4 review |
| 16 | PL-4 | T5: section inset with radius labels and 'about 21 km' | no | radius labels on the inset; PL-4 review |
| 18 | PL-5 | T5 | **built (proof)** | a fit PL-5 (open defect PL-5-1) |
| 19 | PL-5 | T5: same inset, the sea heaps then slides poleward | no | a sea state separate from the rock in the section; a fit PL-5 |
| 23 | PL-7 | T8: horizon labels, Sun arrow, latitude-band inset | no | T8 latitude inset; arrows |
| 24 | PL-8 | T8: latitude inset, year clock | no | T8 insets; PL-8 review |
| 26 | PL-9 | T8: composite label and caption, observer marker, Sun arrow, year clock | no | year clock; arrow; the credit question 1 |
| 27 | PL-10 | T8: year clock lower half | no | year clock |
| 29 | PL-9 + PL-10 | T2 | **built (proof)** | - |
| 31 | PL-1 | T2 | **built (proof)** | - |
| 34 | PL-11 | T2: lower third, then a strike through it | no | PL-11 is not fit (owner decision on R04); strike-through |
| 36 | PL-13 + PL-5 | T2: title, question, cut, small dial | no | PL-13 and PL-5 not fit; a title role over a plate |
| 37 | MV-3 4.2-9.8 | T5: quote line, inset with the liquid outer core filled | no | MV-3 frames; a core-filled section variant |
| 40 | PL-13 | T2: four lower-third labels in spoken order | elements yes, plate no | PL-13 not fit; the tag 'limiting case, not a forecast' is not one of the four case tags (question 5) |
| 42 | PL-13 + PL-6 | T2: panel, then the picture eases to PL-6 | no | PL-13 not fit; a dissolve between plates (only hard cuts now) |
| 43 | PL-6 | T6: bulge outlines on the rim, Moon marker on a sky ring, title | no | T6 orbit elements |
| 45 | PL-6 | T6: Moon circles the ring, bulges follow, timeline panel | no | T6 elements; timeline panel |
| 46 | PL-6 | T6: lower third, Moon advances, struck Sun marker | no | T6 elements; strike-through |
| 49 | PL-12 | T6: ring at 35,786 km, satellite dot | no | an orbit ring through the plate camera (geo.py has altitude); PL-12 review |
| 50 | PL-12 | T6: lap clock, struck word | no | lap clock; strike-through; PL-12 review |
| 53 | PL-2 | T2: caption and question, words arriving on a cue | **yes** (on provisional PL-2) | nothing: text and a no-plate panel for the arriving words |
| 54 | PL-3 | T3: glyphs slide east, arrows | no | glyph sprites; arrows |
| 56 | PL-7 | T8: panel title, latitude inset, year clock | no | T8 insets |
| 57 | PL-6 | T6: Moon marker, trailing bulge, spin arrow | no | T6 elements; curved arrow |
| 59 | MV-3 0.0-4.2 | T2: credit, time-lapse label, turn arrow | no | MV-3 frames; curved arrow |
| 61 | MV-3 4.2-11.4 | T2: text, a row of jittering marks | no | MV-3 frames; mark row |
| 64 | MV-3 11.4-20.1 | T2: text lines, reverse push from a 1.08 crop | elements yes, clip no | MV-3 frames at 3840 (a 1.08 crop of 1920 frames would upsample) |

Totals: 3 built as proofs (18, 29, 31); 1 more buildable today with the existing elements (53, on the provisionally fit
PL-2); 3 whose overlay is fully covered and that wait only for a plate or clip (13 and 64 for MV-2 and MV-3 frames, 40 for
a fit PL-13 and the tag question); 28 that need new overlay elements, most also waiting for a plate or clip. The missing
elements, by how many shots need them: arrows with heads or curved (02, 07, 08, 23, 26, 54, 57, 59: 8); T6 orbit ring,
Moon marker and bulge outlines (43, 45, 46, 49, 50, 57: 6); T8 year clock and latitude-band inset (23, 24, 26, 27, 56: 5);
strike-through (34, 46, 50: 3); tile and tile-to-tag (04, 05, 15: 3); geo polylines (05, 08: 2); and one each of a title
role over a plate, plate dissolve, chart inset, glyph sprites, mark row, star-dot dial, radius labels, core-filled section,
sea-only section state.

## Open questions for root

1. **Credit strings.** Shot 31's row gives 'rendered from satellite data, not a photograph'; the plan's Basis gives every
   plate shot 'rendered from satellite data, not a live view or a photograph'. 31 uses the row's string, 18 the Basis
   string (its row gives none). Which is meant on 31 (and 59, which gives the same short form)?
2. **Shot 29 cues under timing-v4.** The shot is 4.21 s and the vector lane's retime rule (a text cue at least 2.2 s before
   the end) moves 'how cold', 'that world would get' and, to keep the plan's order, the cut, all to 2.01 s; five cues land
   as three events. Accept, or should 29's text cues be exempted from the 2.2 s tail rule?
3. **'night side lightened'.** PL-9 and PL-10 are rendered with a lightened night side, but the plan names only shot 27's
   credit as adding 'night side lightened'. 29 draws no such credit; 18 (PL-5) sets it as its own line because the plan
   gives no combined string. Should 26 and 29 carry it, and is a separate line right?
4. **Lower-third panels and the caption zone.** The plan's R-D4 table puts shot 29's panel "across the bottom fifth of the
   frame"; the look spec keeps rows 929 to 1079 for the viewer's captions. The panel is held above row 929 (y 765 to 925).
   Same question for 13, 34, 40, 42, 45, 46.
5. **Shot 40's tag** 'limiting case, not a forecast' is not one of the four case tags the kit allows; the compositor
   refuses it. Is it a tag variant, or a label beside the 'Case 3: no spin left' tag?
6. **Shot 18 inset caption.** The content column says 'slow spin-down (schematic, not to scale)' while the cues bring the
   two parts at different times; the cue reading (two strings) is built.
7. **PL-5 is not fit** (early-round file, open defect PL-5-1), so shot 18 proves the overlay family, not the plate.
8. **Hyphen spacing in the kit.** 'spin-down' sets with a wide hyphen because the kit lays text with tabular figures
   (`tnum`) on every run; a vector-lane fix, not changed here.

## Tests

`tests/test_geo.py` pins `geo.py` to `earth_spec.py` (`planet_matrix` at three times on four plates, `spin_angle_deg`,
facing longitude) and the limb to the rendered coverage passes of PL-1 and PL-9. `tests/test_composite.py` pins the
signature of every vector-lane and `check_master.py` function the compositor and the measures import (a change in another
lane fails loudly), the kit constants, the char-for-char plan strings, the spec refusals, frame counts against timing-v4,
the 0.25 s full-label rule, framing on every frame of the three proofs, plate preservation within 2 levels on a synthetic
plate and on a proof frame of each shot, the identity move, a continuous sub-pixel move, the empty-border rule, the native
limit on a 3840 plate, the same output position from a 1920 and a 3840 plate, numbered sequences, and the 16:9 rule.
Last run: 63 passed in about 55 s (the brief's command above).
