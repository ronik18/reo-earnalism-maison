# Plate-and-overlay compositor (earth-stops)

The plan's "T1 Plate + ..." shots are a rendered Earth plate (a still, or frames of a moving clip) with the vector
lane's labels, panels, markers, dials and insets over it. This folder holds the compositor that makes them, its tests, and
the maker's state of shots 31, 29 and 53 after fix pass 1 (shot 18 is HOLD). Nothing here is accepted: the clips are for an independent reviewer to judge.

| file | what it is |
|---|---|
| `composite.py` | the engine and its command line (`--check`, `--stills`, render) |
| `geo.py` | a plate's camera from its Earth lane shot file: latitude and longitude, or a limb position angle, to plate pixels |
| `rules.py` | the timing and text rules (R1 reading tail, R2 cue refusals, R7 rows) |
| `credits.py` | the plate-record table and the required credit lines (R5) |
| `measure.py` | the self-check by measurement, and the contact sheets in `evidence/` |
| `shots/shot-NN.json` | one spec per shot |
| `tests/` | `test_geo.py`, `test_composite.py`, `test_rules.py`, `test_overlay.py` |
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

Output: `shot-NN.mov` by default (ProRes 422 HQ, yuv422p10le, bt709 tags; `--encoder x264-10bit|prores-hq|x264-8bit-crf16|ffv1`), exactly the timing-v4 frame count, `-frames:v` enforced) and `shot-NN.manifest.json` (every input with its sha256: plate,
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
  revealed piece by piece with no plate), `geo_marker`, `leader` (a line between any two positions),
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

## Fix pass 1 (after the independent review of shots 18, 29 and 31)

Rules now in code (each has tests first; `--check` refuses a spec that breaks one):

* **R1** a composited label's reading tail is the compositor's 0.25 s entrance plus 1.5 s = 1.75 s (`rules.TAIL_TEXT`; the
  vector lane's `retime.TAIL_TEXT` is not used). Cues sit on their anchor word unless forced; every forced move is written
  to the manifest (`forced_moves`, with word time, new time, latest legal time and reason) and to the spec notes.
* **R2** `--check` refuses: more than one new element in any 0.4 s; a plate cut that is not on its anchor word (a cut
  anchored to `"t"` is refused); a cue earlier than its word without a recorded tail or order reason.
* **R5** credit lines come from a plate-record table (`credits.PLATE_RECORD`): night side lightened (PL-5, PL-9, PL-10),
  stars invented (PL-7, PL-8, PL-11), lights caption (PL-9, PL-10), clouds caption (shots 23, 36, 56). `--check` refuses a
  shot lacking a required line (every frame), a short-form credit, or an unknown plate. The credit is the Basis form.
* **R6** one leader element: one continuous `P.L` stroke, one colour (INK) and width (3 px), from the feature to the label.
  A limb position may carry `"band": f`; the compositor measures the plate's atmosphere band and sizes the mark to it
  (`atmosphere_band_px` in the manifest).
* **R7** `--check` refuses more than 5 text lines at once (the credit included; the case tag excluded). A line is one baseline
  row (baselines within 2 px). Specs have `dim: {cue, alpha}` and `out` to dim or retire earlier statements.
* **Panels** grow with the words that have arrived (no empty box), anchored top-left; the final box must clear 905 px at the
  bottom. Text keeps at least 24 px clear above the caption zone (rows 929+).
* **R3** the intermediate is ProRes 422 HQ, and the 16-bit float frame is converted to 8 bits with a deterministic TPDF
  dither (plus or minus one level, seeded per frame; pure black is not dithered).
* **HOLD**: a spec with `"status": "HOLD"`, `hold_reasons` and `waits_for` refuses to build; `--check` prints the reasons.
* Manifest additions: per cue `word_t` and `error_s`, `events`, `forced_moves`, `credit_lines_required`, `max_text_rows`,
  `atmosphere_band_px`, the encoder entry. `measure.py` adds cue-to-word error, event gaps, text rows, `clip_pulse`
  (the 4-frame detail-energy pulse), `--encode-compare` and `--banding-compare`.

### Encode comparison (R3), shot 31, three 256 px cloud patches

Pulse = mean absolute Laplacian of the patch, divided by its centred moving average, then the spread of the four phase
means (mod 4 frames) in per cent. Files in `/tmp/claude-0/s/225564268549/scratchpad/composite/enc-compare/`.

| encode | bytes | pulse |
|---|---|---|
| lossless ffv1 (reference) | 71.7 MB | 0.058 % |
| x264 8-bit crf 16 medium (the first proofs' settings) | 950 KB | 2.42 % |
| x264 10-bit crf 8, bframes 0, pbratio 1.0, preset slow | 6.63 MB | 0.72 % |
| ProRes 422 HQ | 52.3 MB (about 17 MB/s) | 0.045 % |

ProRes HQ is chosen: its pulse is at the lossless noise floor. The cost is size (52 to 65 MB per shot).

Banding on a terminator gradient (shot 18's PL-5 crop, `plates1/pl-05_0001.png`, window 860,300,1100,780, 12 frames):
low-pass error in levels / plateau width in px.

| variant | error | plateau | bytes |
|---|---|---|---|
| plain x264 8-bit | 0.236 | 5.77 | 120,748 |
| plain x264 10-bit | 0.072 | 2.63 | 376,686 |
| dither + x264 8-bit | 0.210 | 5.52 | 118,362 |
| dither + x264 10-bit | 0.063 | 2.50 | 451,673 |
| dither + ProRes HQ | 0.051 | 2.42 | 5,250,698 |

The dither helps a little at every bit depth; the big gain is the 10-bit intermediate.

### Measures after the rebuild (maker's state, clips in `/tmp/claude-0/s/225564268549/scratchpad/composite/clips-fix1/`)

All three clips are ProRes HQ, frame counts = timing-v4 (74, 101, 91). Reports: `measure-fix1-NN.json` in the scratch
folder `/tmp/claude-0/s/225564268549/scratchpad/composite/`. Contact sheets (each under 200 KB):
`evidence/shot-31-fix1-cues.jpg`, `evidence/shot-29-fix1-cues.jpg`, `evidence/shot-53-fix1-cues.jpg`. The old sheets stay.

| fix id | what | 31 | 29 |
|---|---|---|---|
| R1 / 29-H1, 29-H2 | forced moves; cue error to word (s) | none; label 0.000 | cold and would moved from 2.667 / 3.467 to 2.458 (reason: tail); cut -0.008 (inside half a frame); panel 0.000, hot 0.000 |
| R2 | events; least gap between events | 1 event | 3 events (0.187, 1.867, 2.458); gap 0.592 s; cold, cut and would share one |
| R5 / 31-M2 | credit lines required, on every frame | 1 (Basis form) | 4 (Basis, night side lightened, composite label, lights caption) |
| R6 / 31-M1 | leader | one INK stroke, 3 px, limb band 0.5 | none |
| R7 | max text rows at once | 5 | 5 |
| 29-M1 | panel grows with its words; no empty box | n/a | frame 4 words only, 12 'Not modelled:', box widens to frame 64 |
| reading 5 | caption-zone ink (rows 929+) | 0.0 | 0.0 |
| 29-M2 / 29-L1 | least contrast (WCAG) | 10.47 | 5.72 (composite label over the lit limb) |
| framing problems | every frame | 0 | 0 |
| plate diff outside the overlay reach (levels) | | 1 | 1 |
| 4-frame pulse (mean of three patches) | | 0.045 % | 0.567 % (spans the hard plate cut) |
| least planet fill | | 34.5 % | 34.3 % |

Shot 53 (new): cue 'earth' error -0.005 s (inside half a frame of the word), no forced moves, 1 event, 5 rows, credit lines
as required, caption ink 0.0, framing 0, pulse 0.089 %, planet fill 33.95 %. Least contrast 2.41 is the second question row
('Earth stopped rotating?') on the frames where it is fading in over the lit limb (frames 49 to 52); the held frame 90 is
white on dark.

Shot 29's night-side plate is the re-rendered `plates5/pl-10_0001.png` (sha256 7ea487bc25b3...), switched from the round 7
`plates3` file on the coordinator's message of 17 December; its sha256 is in the manifest. Shot 29's PL-9 is
`plates4/pl-09_0001.png`; shot 31's PL-1 is `plates4/pl-01_0001.png`; shot 53's PL-2 is `plates4/pl-02_0355.png`.

**The rebuilt shots 31, 29 and 53 are the maker's state. They are not accepted.** Shot 18 was rebuilt in fix pass 2 (see below).

## Shot 18 (fix pass 2): rebuilt, not accepted

The HOLD's seven reasons, one by one: (1) the independent review's NOT FIT was a redesign, and the redesign is built, but no
independent re-review of it exists, so this reason stays open and the spec's status is `REBUILT, NOT ACCEPTED` (the
compositor refuses only `HOLD`); (2) the cut-away inset exists (vector lane `cutaway.section_inset`), drawn through the new
`cutaway` element; (3) the plate is the plates6 render (`plates6/pl-05_0001.png`, sha256 25e59fad...), not plates1; (4)
'slow spin-down' is a caption of the inset; (5) the flat disc is gone; (6) one statement at a time ('pace' is retired before
'together' arrives, `out_offset -0.45`); (7) the credit is the disclosure unit with 'night side lightened'.

Layout: the disc is moved left (plate centre 0.585 to 0.64, drifting right to left as the row says) so the right margin is
free; the inset's ball is centred at x 1590, width 440 (ink 1387 to 1793, title-safe), and the 40 px gap of 18-L3 to the limb
holds; the three inset strings and the unit sit under it; the statement is one row at the upper left. Rows on screen: the
inset counts as three, the unit as one, one statement: five.

How the inset is timed: the kit runs on plan seconds; `cutaway_plan_time` maps each re-timed cue to its plan time
(piecewise linear), so the dial, bulge, shrink and round start on their own cues and not before. Drawn at 1x by the kit and
scaled to the 2x overlay (bicubic).

Root's ruling, 18 Dec 2026 (paper edit of plan row 18, recorded in amendment 6 revision 2): the last cue 'sea' keeps its action
and drops its text 'rock and sea round out together'; 'slowly enough for the rock to keep pace' is never retired and holds to
the end, so it is read 3.18 s (8.82 s to 12.0 s) and no more than five rows are on screen. This supersedes the earlier
retire-early (`out_offset`) arrangement and the open rule conflict.

Measured (maker's state, clip `clips-fix2/shot-18.mov`, 288 frames): fill_min 0.394; ink over the planet at most 0.043; caption
zone 0; framing problems 0; contrast 10.47 (unit) and 13.6 (statement); max text rows 5; every cue error 0.000 s, no forced
move; minimum gap between events 0.98 s. Viewed: `evidence/shot-18-fix2-cues.jpg`. The clip was built against timing v4;
timing v5 gives shot 18 the same 288 frames and cue times (test `test_built_shots_are_unchanged_between_timing_v4_and_v5`).

**Timing v5.** The lane reads `production/audiovisual/earth-stops/timing/timing-v5.json` (sha256 66f22aa0..., pinned in
`composite.TIMING_SHA256`). Shots 18, 29, 31 and 53 have the same frame counts and cue frames as in v4 (shot 53's 'earth' word
moves 0.02 s, inside frame 49); no rebuild needed.

## Fix pass 2 (second independent re-review, 18 December 2026)

Rules now enforced by `--check` (each with a test in `tests/test_fix2.py` that a breaking spec is refused):

- **R2**: each cue's anchor and plan time must equal the plan row's own cue list (read from plan v4, not from the spec; a
  `[t]` anchor is a time only where the row writes `[t]`); a cue is never later than its word; the reading tail (a text cue
  at least 1.75 s before the shot's end); at most one new element per 0.4 s (unrelated arrivals on one frame refused unless a
  plate cut is among them; a leader arrives with its label); what a cue brings in equals the cue's `text`.
- **R5**: the credit is visible on every plate of a shot for the whole shot: alpha at least 0.98 on every frame, contrast at
  least 4.5 against the brightest 1 per cent of the plate under it.
- **R6** as the first review wrote it: leader in INK, 3 px, starting on a `limb` or `geo` feature, one leader per label, a
  band in (0,1) for a limb feature, no separate marker, and the leader ends within 30 px of its label.
- **Disclosure layout**: the standing credit and disclosure are ONE `disclosure` element in the new `floor` role (26 px cap,
  2.4 % of the frame height): never cued, retired, dimmed or tied to one plate; the Basis credit broken after its comma; the
  composite label and place-only captions inside the unit; no required string also set as a separate text; no two strings
  sharing four words on adjacent lines; planet-free by 24 px and contrast on every plate and frame. It counts as one row.
- `credits.CLOUDS_CAPTION_SHOTS = {23, 56}` (shot 36 dropped); stars only on PL-11 (PL-7 and PL-8 are re-authored without
  stars, draft amendment 7 item 4); night side lightened on PL-5, PL-9, PL-10.
- ProRes output carries the limited colour range and bt709 colour tags (the mov's `colr` atom is rewritten from `nclc` to
  `nclx` with the range flag; ffprobe reads tv, bt709 on all three).
- The panel now wipes word by word behind its leading box edge, so no word is ever outside its box (29-N3).

Shots (maker's state, clips in `/tmp/claude-0/s/225564268549/scratchpad/composite/clips-fix2/`, not in the repository):

| shot | finding | state | measure |
|---|---|---|---|
| 31 | 31-N1 credit three lines, touching the limb | fixed | two-line unit bottom left; disc moved about 70 px right; contrast 10.47; fill 0.345 |
| 29 | 29-N2 four lines over the night side, near-identical stack, lone line | fixed | one six-line unit, disc moved 150 to 185 px right; contrast 10.47; rows 2 |
| 29 | 29-N3 panel box lagging its words | fixed | glyphs inside the box on every frame; viewed |
| 53 | 53-N1 question off-centre, contrast 2.42; 53-N2 credit on the limb | fixed on single frames only | question top left on near black, contrast 16.5 to 18.3; unit as 31; **final clip not built** |

Shot 53's plate is stale: `pl-02_0355.png`, to be replaced by frame 358 of MV-1 when rendered. Cover (R-D4) fills remain above
one third. Evidence: `evidence/shot-31-fix2-cues.jpg`, `shot-29-fix2-cues.jpg`, `shot-53-fix2-cues.jpg` (stills from the stale
plate), `shot-18-fix2-cues.jpg`. Amendment 6 revision 2 (DRAFT) is
`../../flagship/earth-stops/direction-manifest-v4-amendment-6.md`.

## Fix pass 3 (third independent review, 18 December 2026; root's rulings)

New rule (reading 10, revision 3): `composite.text_clearance_problems`, part of `--check`. No glyph of any statement, label or
caption (the unit has its own rule; panel words are held to it too, their opaque box does not hide the limb) lies on the limb or within 24 px
of it on any frame; text over the planet lies wholly on it, more than 24 px from the limb, at contrast 4.5 or more. Ink boxes are per
glyph (`glyph_boxes`). Tests: a label moved onto the limb with its leader end is refused (review attack A2b); 18's statement pushed onto
the limb is refused.

- 18-H1 statement: now three lines ('slowly enough' / 'for the rock' / 'to keep pace') wholly on the night side, clear of the limb on every
  frame (check passes). The two-line form root asked for cannot stand there: it is about 790 px wide and at most 485 px lie on the night side
  clear of the limb (about 420 px of sky at the left). Three lines is the smallest change that meets the rule.
- 18-H2 inset physics: the vector lane's (`cutaway.py`); shot 18 is NOT rebuilt. 18-M1/M2 done in the compositor: the kit is called with
  its captions and dial off; 'slow spin-down' is the head above the ball, 'schematic, not to scale' under it, the dial is the compositor's own
  element on the ball's axis (about 1.2 times the kit's). 18-L2 notes updated.
- **What the final 18 rebuild needs from the cutaway:** (1) `section_inset(width, t, *, captions=False, dial=False, rock_label=True, ...)`: a
  `rock_label` option that draws only 'rock can flow' with its leader beside the wedge (the compositor passes only parameters the kit has, so
  until it exists that label is absent); (2) `section_layout(width)` to add `rock_label_box` and `ball_top`; (3) the body oblate from frame 0,
  tint only at 'bulge', rock, cut faces and sea round out together with the dial, no dashed outline before frame 0 (or one from frame 0);
  (4) the schedule still takes plan seconds; the compositor maps the re-timed cues to them (`cutaway_plan_time`).
- **18 rows (root's ruling, five-row rule stands):** the head 'slow spin-down' is removed; 'rock can flow' leaves 0.35 s before the statement's
  last line arrives (`rock_out`, cue 'pace'; about 8 s of reading), so `--check` finds at most five rows on every frame. Sequencing is chosen over
  a two-line statement because two lines do not fit clear of the limb (about 790 px against 485 px of night side) and three lines at note size
  read better at 390 px. Spec and check only; the final 18 clip waits for the cutaway (rock_label, `rock_label_box`, `ball_top`).
- 29-N4: the Basis credit and the composite label merge into one credit ('rendered and composited from satellite data, / not a live view or a
  photograph'; `credits.MERGED_CREDIT`), the unit never repeats a phrase of four words (replaces the adjacent-line rule), the unit sits
  24 px lower under the tag. Shot 29 rebuilt: plates shifted a further 180 px right so the longer line clears the planet; 101 frames; contrast 10.47;
  fill 0.343; cover 0.113; rows 2; framing 0; viewed at full size and 390 px. At 390 px the four lines read as small print under the tag; the
  merged form is built (no per-plate alternative).
- Shot 53: spec current (notes, questions); disc shifted about 295 px right (centre 0.31) so the question and the caption stand in empty sky;
  the plate is marked `stale` and the check REFUSES it until MV-1 frame 358 replaces it (then the same check measures the end of 'rotating?'
  against the real frame); stills proof only (`evidence/shot-53-fix2-cues.jpg`).
- **Shot 31 (root's ruling A, no exception to 24 px):** plate centre x 0.4635 to 0.4695 (about 11 px); the label clears the limb on every frame; rebuilt,
  viewed at full size and 390 px; sha256 00c5c246cb056b496a49341bd3b486ddbfee8005139db9ec67fcf493cf0cc9d5; a passing test replaces the open-problem test.
- **Shot 29 panel (root's ruling C):** the old one-line panel's opaque box hid the limb under its words (glyph to limb 0 to 5 px, 37 to 75 limb px under
  the box on frames 58 to 100). The panel exemption is removed from the rule; the panel is three lines ('Not modelled:' / 'how hot and how cold' /
  'that world would get') at (0.0552, 0.585); nearest glyph to the limb on frames 58 to 100 is 160 px or more; the plates were moved to suit
  (PL-9's first key cannot go below about 0.2695 at zoom 0.965: the move would leave the plate). Rebuilt, sha256
  2d5ad987ae92bc076cea9263439c73d12023d5519da3414b6a87b267c1bd9f28, fill 0.343, framing 0, caption zone 0, contrast 10.47.
- **Reveal order (root, 18 December):** `composite.reveal_order_problems`, part of `--check`: on every frame the visible or fading words of a
  word-revealed text form a prefix in reading order. Cause of the 29 fault: 'how cold' and 'that world would get' share one cue frame (59,
  forced move), and each line wiped in over its own width, so the shorter line three ran ahead of line two. Groups that share a cue frame now
  wipe in reading order across lines (`_travel`), and a line's box height is complete before its first word shows. Tests: a line-broken panel
  passes, a mis-indexed one is refused. Shot 29 rebuilt, sha256 5436bbd0096b4991c66a9559816d9033889577b903415b7788282e045f69c1f3.
- Timing is v5 throughout. Last run: see Tests below.

## Plate shots that remain

Plate state (coordinator, 17 December): PL-1, PL-3 fit; PL-2, PL-6, PL-7, PL-9 provisionally fit; PL-10 re-rendered in
`plates5`; PL-11 not fit; PL-4, PL-5, PL-8, PL-12 only from early rounds; **PL-13 is no longer used** (decision N-10,
draft amendment 6 reading 11): shots 36, 40 and 42 use crops of PL-6 and shot 36 drops the caption 'today's clouds, for
place only'. A full current-round plate set is being rendered into `render/plates6/`; nothing here waits for it. The
moving clips MV-1, MV-2, MV-3 exist only as timing test frames. Those marked 3840 need a 3840 plate under R8
(longer than about 5 s, or a push over 4 %); no 3840 plate exists today.

| shot | plate or clip | overlay | waits for | 3840 (R8) |
|---|---|---|---|---|
| 01 | MV-1 0.0-9.6 | title to question bar, pictogram, time-lapse label | MV-1 frames; title-to-bar transition; pictogram marker | yes (moving) |
| 02 | MV-1 9.6-14.8 | labels, sea arrows, stake inset | MV-1 frames; arrows with heads; stake inset | no |
| 03 | PL-2 | caption, dial with star dots and Sun | star-dot ring and Sun mark on the dial | yes |
| 04 | PL-2 | three case tiles, caption | a case-tile element | yes |
| 05 | MV-2 0.0-3.6 | tile to tag, ground outline | MV-2 frames; tile-to-tag; geo polyline | no |
| 07 | MV-2 0.0-9.2 | labels, east arrow, readout | MV-2 frames; arrows; readout | yes (moving) |
| 08 | PL-3 | latitude lines, cosine arrows, chart inset | geo polylines and arrows; chart inset | yes |
| 13 | MV-2 1.6-9.2 | lower-third panel (built element) | MV-2 frames only | yes (moving) |
| 15 | PL-4 | tile to tag, spin dial | tile-to-tag; a current PL-4 | yes |
| 16 | PL-4 | section inset with radius labels | radius labels; a current PL-4 | yes |
| 18 | PL-5 (plates6) | cut-away inset | rebuilt, not accepted: independent re-review | yes |
| 19 | PL-5 | same inset, sea slides poleward | sea state separate from the rock; PL-5 re-make | yes |
| 23 | PL-7 | horizon labels, Sun arrow, latitude inset | T8 latitude inset; arrows; clouds caption (R5) | no |
| 24 | PL-8 | latitude inset, year clock | T8 insets; a current PL-8 | no |
| 26 | PL-9 | composite label, observer, Sun arrow, year clock | year clock; arrow | no |
| 27 | PL-10 | year clock lower half | year clock | no |
| 29 | PL-9 + PL-10 | T2 | built (maker's state) | no |
| 31 | PL-1 | T2 | built (maker's state) | no |
| 34 | PL-11 | lower third, strike-through | PL-11 not fit; strike-through | yes |
| 36 | PL-6 crop + PL-5 | title, question, cut, small dial | PL-6 crop spec (N-10); PL-5 re-make; title role over a plate | yes |
| 37 | MV-3 4.2-9.8 | quote line, core-filled inset | MV-3 frames; core-filled section | yes (moving) |
| 40 | PL-6 crop | four lower-third labels | PL-6 crop spec (N-10); tag 'limiting case, not a forecast' question | yes |
| 42 | PL-6 crops | panel, then picture eases | PL-6 crop spec (N-10); plate dissolve | yes |
| 43 | PL-6 | bulge outlines, Moon marker, title | T6 orbit elements | yes |
| 45 | PL-6 | Moon circles, bulges follow, timeline panel | T6 elements; timeline panel | yes |
| 46 | PL-6 | lower third, Moon advances, struck Sun | T6 elements; strike-through | no |
| 49 | PL-12 | ring at 35,786 km, satellite dot | orbit ring through the camera; a current PL-12 | yes |
| 50 | PL-12 | lap clock, struck word | lap clock; strike-through; a current PL-12 | yes |
| 53 | PL-2 | caption, question | built (maker's state) | no |
| 54 | PL-3 | glyphs slide east, arrows | glyph sprites; arrows | yes |
| 56 | PL-7 | panel title, latitude inset, year clock | T8 insets; clouds caption | yes |
| 57 | PL-6 | Moon marker, trailing bulge, spin arrow | T6 elements; curved arrow | no |
| 59 | MV-3 0.0-4.2 | credit, label, turn arrow | MV-3 frames; curved arrow | no |
| 61 | MV-3 4.2-11.4 | text, jittering marks | MV-3 frames; mark row | yes (moving) |
| 64 | MV-3 11.4-20.1 | text lines, reverse push from a 1.08 crop | MV-3 frames at 3840 | yes (1.08 crop) |

Missing elements by shots needing them: arrows with heads or curved (02, 07, 08, 23, 26, 54, 57, 59); T6 orbit elements
(43, 45, 46, 49, 50, 57); T8 year clock and latitude inset (23, 24, 26, 27, 56); strike-through (34, 46, 50); tile and
tile-to-tag (04, 05, 15); geo polylines (05, 08); and one each of a title role over a plate, plate dissolve, chart inset,
glyph sprites, mark row, star-dot dial, radius labels, core-filled section, sea-only section state, cut-away inset.

## Open questions for root

1. **What is a text line (R7)?** One baseline row; the disclosure unit counts once and the inset three. Confirm.
2. **Amendment 6 reading 10**: the unit includes the composite label and the place-only captions; root confirms.
3. **Shot 53's question** asks for 6 % type; the kit has no such role, so the label role (4.5 %) is used.
4. **Shot 18**: settled by root's ruling (see above).
5. **A cut anchored to `"t"`** is refused unless the plan row writes `[t]`.
5a. **Disc shifts** of about 70 px (31, 53) and 150 to 185 px (29) free the margin for the unit.
6. **ProRes size**: about 52 to 65 MB per 3 to 4 s shot; the full film in ProRes is large. Confirm it is wanted as the
   intermediate, or choose x264 10-bit (0.72 % pulse, 6.6 MB).
7. **Caption zone and lower-third panels** (rows 929+): panels stay above 905. Same question for 13, 34, 40, 42, 45, 46.
8. **Shot 40's tag** 'limiting case, not a forecast' is not one of the four case tags; the compositor refuses it.
9. **Hyphen spacing in the kit** (`tnum` on every run): a vector-lane fix, not changed here.
10. The vector lane's `retime.py` and `pictures.py` carry another writer's uncommitted edits; this lane only imports them.

## Tests

`tests/test_geo.py` pins `geo.py` to `earth_spec.py` and the limb to the rendered coverage passes. `tests/test_composite.py`
pins the vector-lane function signatures the compositor imports, the char-for-char plan strings, the spec refusals, frame
counts against timing-v4, the 0.25 s rule, framing on every frame of the built shots, the HOLD refusal of shot 18, plate
preservation, moves, the native limit, sequences and the 16:9 rule. `tests/test_rules.py` covers R1, R2, R5, R7, dim and
out; `tests/test_overlay.py` the leader, atmosphere band, panel growth, the 24 px clearance, the dither and the pulse.
Last run (fix pass 3): 160 passed in about 80 s; `tests/test_fix2.py` holds the fix-pass rule tests.


## Shot 18 final build (18 December 2026, 05:4x UTC)

Built on the cutaway's final inset (`rock_label=True`, no head). Inset width 440 at (0.825, 0.36) (ink inside title-safe: the 'schematic' line is the widest, 478 px, 1345 to 1823); dial at (0.825, 0.10); plate crop unchanged. New rule `inset_planet_problems` (in `--check`): the ball and the dial keep 24 px from the planet's lit disc on every frame. Clip sha256 b1d37e5c00e4c551e577b0a2c3bf75aede148bc83546671fc08a1c95c40cf28e, 288 frames; maker's state, not accepted.


## Fix pass 4 (fourth independent review, 18 December 2026; root accepted every finding)

Rules added to `--check` (each with a test that a broken spec is refused):
- `spin_problems` (18-N1): one schedule drives the dial and the inset's shape. The spin s(t) is 1.0 until the cue 'dial', then falls at one steady rate (no ease)
  to 0.18 at the cue 'together'; the drawn flattening is f0 * s^2 on every frame (passed to the kit through `schedule=`, so no kit change is needed); the dial
  shows the same s; the dial's rate of fall never increases. A cut-away with no spin schedule is refused.
- `inset_label_problems` (18-N2): an inset's label ('rock can flow', the kit's) and its caption are at least 40 px apart and of different roles.
- `kit_text_prims` + `text_clearance_problems` + `phone_problems`: labels the kit draws inside the inset are held to the clearance, night-side and contrast
  rules, and every non-unit text has a cap height of at least 6 px at 390 px wide.
- `inset_planet_problems`: measured from the inset's actual ink (outline ellipse, round ball, leader column, dial), not a circle of 0.4615 times the width.
- The limb is the VISIBLE atmosphere edge: `atmosphere_px` (the glow's thickness on the plate, to 6 levels of 255) and `visible_hit` grow the solid edge; the text,
  unit and inset rules use it. 'Night side or dark ocean' is a real test: 99th percentile of the plate's relative luminance under and within 24 px of text
  over the planet at most 0.004 (a statement over dim lit land is refused even at high contrast).
- Forced arrivals (29-L3): `cue_forced`; words the tail moved ahead of the voice arrive as whole lines in one entrance (box opens first, words fade in
  together, full by frame 64 in shot 29); `reveal_order_problems` also refuses unequal alpha inside one forced burst.
- Credits (`credits.RENDER_RECORD`): the record is keyed to the render's sha256; PL-7 and PL-8 fail closed with 'stars invented' until a starless render's
  sha256 is entered.
- Paper edits: `rules.paper_edits` reads machine-readable `PAPER-EDIT shot N: [t anchor] -> [t anchor]` lines of the amendment; only such a line lets a cue
  leave the plan row's list. Shot 18's statement cue is on the spoken word 'slowly' by that line (18-L5).
- Shot 18: ball present from frame 0 (18-L3); one alignment in the right column, centred on x 0.8125 (18-L4); the head is gone; 'rock can flow' leaves 0.35 s
  before the statement. Shot 31: plate centre 0.4725, unit at y 0.803 (visible-edge measure). Not done by this lane: 18-L6 (the 'bulge' cue tints the whole
  ball) belongs to the diagram lane's `cutaway.py`.

Fix pass 4, later finding (diagram lane V116/V117): shot 18's label 'rock can flow' is now set by this lane (note role, cap 44 px, 8.9 px at 390 px wide) with a
leader from a point inside the rock (`leader` with `inset`: a start inside the named inset's ball is a feature; a bare frame point is still refused). The kit's own
label (cap 37 px, 7.6 px at 390) is refused by `phone_problems` (statements and labels at least 8 px at 390; credit-role captions at least 6). Real gaps to the
visible atmosphere edge on the composited frames 36 to 287 (not an assumed drift): ball, outline and leader column 48 px or more, label 72 px, caption 42 px, unit 74 px.

## Shot 24 on the NASA photograph (18 December 2026)

`photo.py` (with `shots/shot-24.json`, `photo_measure.py`, `tests/test_photo.py`, `credits.PHOTO_RECORD`) builds shot 24 on NASA photograph
ISS071-E-067117 (owner approval of 18 December 2026; amendment 7 revision 2, item 2). Run it with `python -I`: the source is an untrusted
download. `photo.py 24 --check | --out DIR | --still4k DIR | --integrity`.

- The picture layer is a 16:9 window of 5120 source px (box 1568,1524 to 6688,4404, drifting right 384 px to 1952,1524 to 7072,4404 at a
  constant rate over the 88 frames of timing v5), cut and resampled with Lanczos, and nothing else. `--check` refuses any other operation
  or field on the photo, any window under 3840 px (it would enlarge a source pixel at 3840 delivery) or outside the source.
- The caption is the owner's wording, word for word, in two lines (role credit, 32 px cap, 24 px or more above the subtitle zone), on every
  frame; the corner tag is `Today`. Everything hypothetical (the mark 'schematic: a stopped Earth', the latitude bands with the plan's two
  labels, 'sets in the east' at its cue, the year clock from 'come' to 'year') is inside one inset whose lower edge keeps 24 px or more from
  the photograph's visible band on every frame. The latitude inset's own small labels are not used: the two plan labels are set in the
  credit role beside the box (interface note below).
- Credit record: keyed to the source sha256 and the crop boxes. The archive's own credit line goes in the credits and the description, not on screen.
- Integrity: before encoding, every pixel whose overlay alpha is zero equals the photograph rebuilt from the source (0 differing pixels in
  139,475,952 free pixels over 88 frames). After the ProRes 422 HQ encode: see the hand-back (`photo_measure.py`).
- Rows: by baseline there are 8 rows on screen; by the lane's convention (the inset is one bounded unit, as the cut-away inset counts three)
  the shot has 5. This convention needs the principal's ruling.
- Interface request for the diagram lane (not blocking): a `lat_inset` variant whose two plan labels are set outside the box at the credit
  role, or a width-to-height aspect other than 1.3, so the labels can be legible at 390 px inside the box.

### Shot 24 revision 2 (18 December 2026, after the independent finished-shot review S24-01 to S24-10)
The method changed, not a parameter: the shot's risk was a first-time viewer taking the real west-north-west sunset for the stopped Earth's
eastern sunset. The photograph, its 5120 px window, the drift, the owner's caption (full size, every frame), the corner tag `Today` and the
rule that nothing labels or points into the photograph are unchanged.
- The inset holds four things only: its heading 'schematic: a stopped Earth', a latitude-band glyph with no text and no leader, 'sets in the east'
  and the year clock labelled 'a year'. The labelled latitude inset (band and polar labels) leaves shot 24 for shot 26. It is smaller (600 x 284 px,
  against 1088 x 384), opaque, and sits in the dark top-right: the brightest code value of the photograph under it is 4 of 255 (it was 32 under the old box).
- Hierarchy: the tag, the caption and the heading are at full strength on frame 0; 'sets in the east' starts to fade at frame 0 and is whole at
  0.4 s (frame 10), before the word 'east' ends; 'a year' arrives with the clock at 'come'. Words on screen at the fullest: 26 (tag 1, caption 15,
  heading 4, 'sets in the east' 4, 'a year' 2); `WORD_CEILING` is 28 and `--check` refuses more.
- `--out` writes a record of all 88 frames (`shot-24.frame-records.json`: sha256 of each composite frame, of the photograph region and of the same region
  rebuilt from the source, and the differing-pixel count) so the pre-encode equality can be re-derived on every frame.
- Draft amendment 6 names shot 24 only for the stars credit, so no line of it changes.

### Shot 24 revision 3 (18 December 2026, after the re-review of revision 2 passed)
Three Low findings only; the photograph, window, drift, caption, tag, box, year clock and its cue frames are unchanged.
- S24-11: the grey band rectangle is the diagram lane's text-free globe `limbparts.lat_globe(150, tilt 24)` (imported, not copied), drawn at 2x so it is
  sharp in the 3840 still; hatched polar cap and dashed equator, no text; its tile is 154 px at (1224, 128), inside the same box.
- S24-12: the heading is set at the label's own ink (#F3EFE6); `--check` refuses a heading dimmer than 'sets in the east'.
- S24-05: 'sets in the east' is whole from frame 0 (no fade). S24-09: `--still4k DIR --frame 87` writes the 3840 x 2160 still of the fullest frame.
- Words on screen: still 26. Photograph region equals the rebuilt crop on all 88 frames (per-frame records as before).

### From review 5 (18 December 2026)
- 18-L8: the inset's gaps are to be reported for every frame of shot 18, not frames 36 to 287: frame 0 is the tightest (ball 46 px, caption 35.5 px from the
  visible atmosphere edge), still above the rule.
- Roll-out condition: record limb-shot gaps over every frame of each shot. Shot 19's lag is judged on its own.

## Shots 23 and 56 on the 4K plate PL-7 (18 December 2026, roll-out batch 1)

`limbshots.py N` (N = 23 or 56; run with `python -I`), `shots/shot-23.json`, `shots/shot-56.json`, `limb_measure.py`, `tests/test_limbshots.py`.
`limbshots.py N --check | --integrity | --still DIR --frame F | --out DIR`.
- What is plate: the 3840 x 2160 accepted PL-7 4K render (`limb-round12-4k/pl07-4k-r12.png`, sha256 6e94edf4...e5316), cut by a window and
  resampled with Lanczos to 1920 x 1080. Nothing else touches it: no finish, shadow, bloom, grain or dither (the composite lane's finish would
  break pixel equality, so these two shots do not use it). Shot 23 holds zoom 1.03 and drifts the window centre 0.512 to 0.488 (left); shot 56
  pushes zoom 1.0 to 1.1 about the plate centre. The plate is never enlarged (zoom 1.1 at 1080 delivery is a scale of 0.55).
- What is overlay (straight-alpha, drawn at 2x and reduced): the corner tag 'Case 3: no spin left', the caption 'view from a point 400 km above
  5 N, held still', the credit unit (Basis credit and "today's clouds, for place only", no 'stars invented'), the latitude inset with the plan's two
  labels, the Sun arrow, the label 'west' with its tick (highlighted at its cue), and on shot 56 the spin dial at zero and the year clock (one lap
  from 'day' to 'year'). Away from overlays every pixel equals the plate window resampled (checked on every frame, and recorded per frame in
  `shot-NN.frame-records.json`).
- Placement: no overlay ink lies on or within 24 px of the plate's visible content (visible-atmosphere edge and the Sun's glow, luminance floor
  6/255) on any sampled frame; no two texts overlap; all text is title-safe and at least the phone minima; 5 text rows by the lane convention
  (caption 1, unit 1, 'west' 1, the inset's two labels 2). The caption and the unit stand from frame 0 (no arrival); frame counts are timing v5's
  (23: 75, 56: 159). Shot 56's push is about the plate centre, not below it: with the centre moved down 0.02 the band rose to within 24 px of the inset.

### Shots 23 and 56, revision 2 (roll-out batch 1)

Revision 2 answers the independent review of revision 1 (the plate and its windows are unchanged; frame counts 75 and 159; the same ProRes 422 HQ
settings and tags). Changes, all in `limbshots.py` and the two shot specs:

- The Sun arrow starts above the Sun at the Sun's x (the leader starts at a feature) and its tail stays at least 24 px above the glow core
  (luminance 0.5 and over, grown by 24 px); nothing overlaps the disc or the core. The word 'west' stands centred over the arrow tip, and the tick
  and the brackets are gone. The arrow grows from its cue and is whole on the word 'rise' of timing v5.
- Shot 23 (3.1 s) shows only the text-free latitude glyph (`limbparts.lat_globe`, drawn at 2x) with the small marking 'schematic'; the inset with
  words is on shot 56 only. Inset strings are 35 px cap (3.24 per cent of the height, over the 3.2 per cent label floor).
- The year clock on 56 completes on the word 'year' (cue 6.125 s, word 6.3133 s); the dial and the clock have no label, as the plan names none.
- `limb_measure.py` reports pixels below legal black (Y 64, 10-bit tv) in the encoded clip.

Legal black, restated (root's ruling, 18 December 2026). The first form of the check refused every encoded pixel below Y 64, and so refused
codec ringing beside text, which the independent review graded Low and not visible. The rule is now in two parts: before encoding, any overlay pixel
below legal black is refused (`pre_encode_black_problems`, run on every frame of the build); in the encoded clip, a frame is refused when more than
1 per cent of its pixels have luma outside 20 to 984, the EBU R 103 tolerance for 10-bit video range (`legal_black_problems`). The counts below 64
(total and the per-frame maximum), the minimum luma and the worst frame's share outside 20 to 984 are still reported for every clip
(`legal_black_report`, in `limb_measure.py`). The two clips are re-encoded from the same pre-encode frames with `-bits_per_mb 8000` on prores_ks
(encoder `prores-hq-bpm8000`: same profile, pixel format and tags), which lowers the ringing beside text.

## Shot 34 on NASA's 2012 composite of satellite observations (18 December 2026)

`photo.py` (with `shots/shot-34.json`, `photo_measure.py`, `tests/test_photo.py`, `credits.PHOTO_RECORD`) builds shot 34 (S40, 156 frames of
timing v5) on NASA's composite of Suomi NPP VIIRS observations of 4 January 2012 (rights row `nasa-bm2012-west-8000`; owner approval of
18 December 2026, section N; direction-manifest-v4 amendment 8; contract v4 rows R-E8, R-E5, R-ref-R04). The source is the private media at
`production/audiovisual/earth-stops/media/shot34-composite/bluemarbleearth_npp_8000.jpg` (8000 x 8000, sha256 a2d98cb0...), or
`$SHOT34_SOURCE` on another host; its hash is checked. Run with `python -I`.
`photo.py 34 --check | --out DIR | --integrity`; `--still4k` is refused (a 3328 px window would be enlarged at 3840, amendment 8 item 8).

- Picture: crop and Lanczos reduction only. A 3328 x 1872 window at (0, 840) moves right 128 source px at a constant rate (the lane's still
  drift law); 1.7333 source px per output px on every frame. `--check` refuses any other operation or field on the photo.
- Caption: the rights row's on-screen credit, read by code, word for word, in four lines broken at spaces ('4 January 2012' and "today's
  rotating Earth." each on one line), credit role (32 px cap, 6.5 px at 390 px wide), no panel, to the right of the corner tag 'Today'.
- Inset 'textbook picture' (the textbook cell of shot 33 as a mark) under the caption, on screen from the cut: 'a picture of a planet heated
  as ours is today', highlighted on 'planet' (word 709), struck on 'not' (word 715), then 'a day that lasts a year: not that picture'
  (anchored on 'day', word 720, started 0.18 s early by the reading tail; a recorded forced move).
- Black space: the caption unit and the inset, each grown by 24 px, lie on picture code 2 or less (of 255) on every frame
  (`clearance_problems34`). Nothing is drawn over the disc or the limb glow.
- Credit record: keyed to the source sha256 and the crop boxes; both credit lines are read from the rights row, the description credit is
  not shown on screen.
- Integrity: every pixel whose overlay alpha is zero equals the picture rebuilt from the source (0 differing pixels over 156 frames). Encode:
  ProRes 422 HQ (`prores-hq`, as shot 24), BT.709, tv range; the lane's legal-range rule (no overlay pixel below Y 64 before encoding; EBU
  R 103 on the clip) is applied by the build and by `photo_measure.py`.
- Measure: `photo_measure.py CLIP --shot 34 --frames DIR --small CLIP390 --out JSON --sheet DIR --name NAME --cut33 MP4 --cut35 MP4`
  (defect boxes D1 to D5 of the matched-view review are carried through the source to the current window).

### Shot 34 revision 2 (18 December 2026, root's ruling: the caption leaves the planet)

- Revision 1 set the caption on an opaque panel over the lower-left limb. Revision 2 sets it, without a panel, on the black space at the top
  right of the corner tag; the inset moves under it (box 96,252 to 613,544).
- At revision 1's window (y 936) no layout holds the tag, the caption and the inset on black space with their margins (exhaustive search on
  a 4 px grid over both legal line breaks). The window moved 96 source px up (y 840; about 55 output px); same size, drift and reduction. The
  stills review was made on revision 1's crop. Defect boxes D3 and D4 now lie partly below the frame.
  Root accepted the move: the R04 still attributes are judged again on the finished shot by the independent reviewer, so the
  stills review of revision 1's crop is not relied on for this framing.
- Measured on all 156 frames: caption worst code 1, smallest margin still black 72 px; inset worst code 1, smallest margin still black 32 px
  (frame 147). Picture rebuilt: 0 differing pixels.
- Rows: 9 by baseline, 7 by the lane convention (each caption line counts), over the 5 allowed. Held open in the spec (`rulings`), printed by
  `--check` and written to the manifest. Root does not waive the rule: the entry stays held open and the independent reviewer of the
  finished shot judges crowding at 1920 and at 390. Words on screen: 33 (accepted by root).

### Shot 34 revision 2b (18 December 2026): the same frames, encoded with `prores-hq-bpm8000`

- `photo.py 34 --out DIR --reuse-frames REV2_FRAMES` renders every frame, requires it to equal revision 2's PNG pixel for pixel, writes
  the same frame-hash list and encodes those PNGs with ProRes 422 HQ at `-bits_per_mb 8000` (`ENCODER_PHOTO`, the entry that closed
  the encode defect beside text on shots 23 and 56). No pixel of any frame changes.
- `photo_measure.py ... --same-as REV2_HASHES --compare REV2_MOV` proves the frame-hash lists equal and measures both encodes of the
  same frames with the same code (`encode_side_by_side`: picture difference, regions, text, the black beside the caption, legal range
  and where the pixels below Y 64 lie). The manifest names the sha256 of every code file the build read (`code_read`).

### Shot 24 revision 4 (18 December 2026, after the re-review of revision 3: R24-01 and R24-02, both Low)

- R24-02: the window now runs from x 1952 to x 1568 (revision 3's windows in reverse), so the picture moves right on screen at
  1.65 px per frame, the direction of shot 23 before the cut (0.63 px per frame) and no faster than revision 3. The set of windows is
  revision 3's, so the window stays in the source and the clearances are taken over the same pictures; `--check` passes on every
  frame. The credit record's crop boxes are swapped to match.
- R24-01: encoded with `prores-hq-bpm8000`; `photo_measure.py CLIP --frames DIR --compare PLAIN_MOV` sets it beside a plain
  `prores-hq` encode of the same frames (the black beside the caption: 8 x 8 block lifts, pixel lifts, pixels below Y 64).
- Evidence that lasts: the 88 lossless PNG frames are kept with `shot-24.frames.sha256`, every frame record carries its PNG and RGB
  sha256, and the manifest names the sha256 of every code file the build read. The 390 px copy is written by the build.
- Nothing else changes: caption, 'Today', inset, labels and timing as revision 3.

### Shot 56, revision 2c (overlay-only; after the re-review of revision 2b)

The plate windows, the push, the grade and the encoder entry (`prores-hq-bpm8000`) are unchanged; only overlays change, and the frame hashes away
from them equal revision 2b's.

- One named constant, `limbshots.VISIBLE_LUMA_8BIT = 6`, is the floor of the 24 px rule (root's ruling, 18 December 2026): the 8-bit luma of the plate
  window at 6 of 255, worst frame of the shot, for every opaque panel and for the inset's glyphs and leaders. The check, the test and
  `limb_clearance.py` use it, with the exact Euclidean distance (`box_distance`). The earlier floor was 6/255 of linear luminance, which lies much
  nearer the bright limb. The caption, the credit unit and 'west' sit on the dark ground or at the Sun inside the faint glow by design and keep the
  earlier measure and the contrast check; their distances at the new floor are reported by `limb_clearance.py`. Shot 23's stored layout (revision 2b,
  taken as the clip) and shot 24's are not re-made: `limb_clearance.py 23` and `24` report their numbers for the record only.
- Shot 56's inset is now a small panel with the globe and 'schematic', and two separate statements outside it, each tied by a leader that starts on
  the part it names: 'at some longitudes, depends on how Earth stopped' from the hatched cap, and 'rises in the western half of the horizon' (the plan's
  'western half of the horizon' with 'rises in') from the band. The statements are 50 px apart in line pitch and more than 20 px apart between them.
- The credit unit is set in the 'credit' role (32 px cap, 6.5 px at 390 px wide).
- The year clock carries no label ('a year' would make six text rows, over R7's five), and 'equator' is not added for the same reason.
- Each pre-encode frame's sha256 is stored in the frame record (`pre_encode_frame_sha256`), and the manifest names the sha256 of every code file of
  the render tree that the build imported (`code_files_read_by_the_build`) and of the frame-records file.

## Package B: shots 26, 27, 46 and 57 (18 December 2026, maker's state, not accepted)

`pkgb.py N --check | --out DIR | --integrity | --report | --still DIR --frame F` (python -I); `pkgb_measure.py N CLIP`; specs `shots/shot-26.json`,
`shot-27.json`, `shot-46.json`, `shot-57.json`; tests `tests/test_pkgb.py`, `tests/test_rows.py`. Same method as shots 23 and 56: the 4K plate cut by a
window (zoom 1.05 or 1.06, never above the review's limit for the plate) and Lanczos to 1920 x 1080, nothing else; overlays on a 2x canvas, straight alpha;
encoder `prores-hq-bpm8000`; per-frame pre-encode hashes and the sha256 of every imported render-tree file in the manifest. Picture away from overlays
equals the plate's window on all 329 frames (0 differing pixels). The plates are the 4K second-host files the independent 4K review judged by file hash
(`earth-plates-4k-review-20261218.md`: PL-9 FIT WITH LIMITS, W at least 2560; PL-10 FIT TO BUILD ON, drifts only; PL-6 FIT WITH LIMITS, windows with the
pole or ice at least 3200 px wide, zoom at most 1.2); the 1080 round-8g files, which the credit record is keyed on, are named in each spec and manifest.
The 1080 PL-10 file has no independent verdict of its own (the 4K review judged it from scratch), which is why the build uses the 4K file.

What the shots show: 26 observer marker on the lit side, yellow Sun arrow, year clock whose upper half fills from the cue 'Sun' to the word 'half', label
'about half the year', the merged credit unit; 27 the night side with the same unit, the clock's lower half filling from 'down' to 'half.'; 46 the sky ring
(clipped between y 200 and the caption zone, because the globe fills the plate and a full ring leaves the frame), the Moon marker advancing from 'follows',
the tidal-bulge outline following it, 'assumes the water follows the Moon,' at 'That', 'ignores the Sun's tides' with a dashed, struck-through Sun marker at
'ignores'; 57 ring, Moon marker, a trailing bulge outline labelled 'exaggerated', a spin arrow growing from 'begin' to 'up' with its label 'direction only'
and a leader. Every credit unit stands from frame 0 at full alpha.

Declared deviations and gaps (none decided by the maker as an acceptance): (1) the labelled latitude inset (786 x 493 px at its kit size) does not fit beside
the globe of PL-9 (free sky strips 340 px wide), so shot 26 is built without it; making it smaller would set its type under the floor; the split the
amendment names (the inset gets a beat of its own) is the way, and is the principal's call. (2) The reading tail pushes a text cue to at most 2.04 s on
shot 26, so the label 'about half the year' arrives with the Sun arrow at 1.91 s (the plan's separate 'up' and 'half' arrivals would be closer than 0.4 s);
the clock fills across 'Sun' to 'half'. (3) The lower-third caption of shot 46 stands in the top band, since the globe fills the lower part of the plate; the
sky ring and the bulge outline are clipped between y 200 and 929 and so are open at the top; the bulge outline lies 3 to 5 px from the lit limb, over the
24 px rule for panels and text, and the Moon marker touches the ring by function (shapes are measured and declared, not gated). (4) The Moon, Sun and
observer markers are unlabelled because the plan names no label; shot 27's clock has no label for the same reason. (5) Shot 57's 'slow rotation drift of
the crop' is not built: a rotation is a resample other than the crop and Lanczos window; the spin arrow carries the idea. (6) The corner tag crosses the
limb on shot 26 (as it is fixed by the kit). (7) After encoding the largest difference from the pre-encode frame away from overlays is 19 to 27 code values
at the night lights and the ice edge (mean 0.23 to 0.32, p99.9 at most 9): codec behaviour at high-contrast detail, not a block pattern; block-boundary ratios in
the limb bands change by at most 0.006 at 8 px and 0.004 at 16 px.

## Rulings of 18 December 2026 after the re-check of shot 56 revision 2c

Row rule (R7, rules.py docstring, `rules.row_report`, `rules.text_rows`, `limbshots.rows()` and `pkgb.rows()` are one implementation): the limit stays five
ITEMS on screen at once. An item is one baseline of text, with exactly three exceptions: (a) the standing disclosure unit is one item; (b) one statement
wrapped over exactly two baselines with tight leading, attached to one leader or enclosed in one panel, is one item, and at most two such statements may be
on screen at once (a third is refused and its baselines count as plain baselines); (c) a one-word label naming a schematic panel ('schematic') is a tag and is
not counted. For any frame that uses exception (b) the check prints the plain baseline count and the word count at the densest frame and the manifest carries
both (`frame_records.rows`: items, baselines_plain, words, exception_b_statements); such a frame needs an independent reviewer's reading at 1920, 480 and 390
px and a person's real-time viewing. Shot 56 revision 2c: 5 items, 8 plain baselines, 50 words at the densest frame, exception (b) used for its two
statements. Package B uses plain baselines only (3 items on 26, 46, 57; 1 on 27).

Clearance rule, in the words of the ruling: 24 px at `VISIBLE_LUMA_8BIT` applies to opaque panels and to text standing in the sky beside the limb's fade. An
element that sits inside the Sun's halo or on the planet's ground is measured and DECLARED in the manifest with its contrast and its distance at floors 6, 10
and 20, and is judged by the reviewer on measured harm; the check does not pass or fail it. (Package B manifests carry `declared`: every text's worst distance
at floor 6, and the nearest approach of each drawn shape at floors 6, 10 and 20.)

Year clock on shot 56 (correction of the record): the first ink is at frame 127, not 116 (nothing is drawn before 126, alpha 0.0008 there; alpha 0.04 and a
largest 8-bit difference of 10 at frame 127; 0.13 and 30 at 128). The reviewer's frame 128 is the first frame over their 12-code threshold; the maker's
'from frame 116' was wrong (it came from the start of the fade window, 0.15 s before the cue, not from the first visible ink). The clip is not re-made.

Row rule, exception (d) (root's ruling of 18 December 2026, rules.py `caption_unit_problems`, `mark_caption_unit`, `row_report`): the standing source caption of a
photograph or composite shot counts as ONE item, as the disclosure unit does, on conditions all checked in code: it is the one sentence the contract requires for
that shot (shot 24: R-E7's string; shot 34: R-E8's string), set as one block with tight leading (a baseline gap of at most 1.3 times the font size), in one place
(one x), unchanged (text, place, role, alpha 1) from the first frame to the last. A caption that changes during the shot, or has a second sentence in the block, is
not one unit and counts per baseline; any other multi-baseline text keeps the existing exceptions only. `row_report` returns, beside the item count, the plain
baseline count and the word count, and `needs_real_time_viewing`: true whenever the caption unit has more than two baselines or exception (b) is used. Shot 34
revision 2b by this rule: 4 items (caption unit, inset heading, two wrapped statements), 9 plain baselines, 32 words, flag set (tests/test_rows.py). Only the checker
and its records change: shots 23, 24, 34 and 56 are not re-rendered or re-encoded, and photo.py and its checks are untouched.

Shot 23's panel exemption (root, 18 December 2026; limbshots.py `ACCEPTED_PANEL`, `layout_identity`, `panel_exempt`, `panel_problems`): the inset-panel clearance check is skipped
only for the accepted revision 2b identity, which is the shot number 23, the sha256 of the spec's layout-relevant content as built (`LAYOUT_KEYS`, canonical JSON:
3f9108ec...), the plate sha256 (6e94edf4...), the spec file's sha256 as stored in the revision 2b manifest (7f3e0cb1...; the file on disk still has it, so the identity
is reproduced) and the accepted clip sha256 (d2163e07...). Any other spec, or another shot number with the same layout, runs the full check and reports the real
shortfall. The stored clip is reused through its hash-bound source ruling; it is not rebuilt. Tests: tests/test_panel_exempt.py (synthetic plates, no rendering).

Shot 23 panel exemption, two corrections (root, 18 December 2026, after Codex's re-probe): (1) the layout identity now also covers the spec's `cues`
(`LAYOUT_KEYS` gained `cues`), because changing only the inset's cue from 0.5933 to 0.0 kept the exemption while the panel's alpha on frame 6 changed from 0
to 1. The recorded `layout_sha256` therefore changed (3f9108ec... to c318b744...) because the identity now covers more, not because the shot changed: the spec file
on disk is the same (its file sha256 7f3e0cb1... is unchanged), and shot 23 is not re-rendered. Test: tests/test_panel_exempt.py, a changed inset cue loses the exemption.
(2) The accepted clip sha256 (d2163e07...) in `ACCEPTED_PANEL` is metadata: `panel_exempt` does not consult it. The exemption is an input-and-layout identity (shot
number, layout including cues, plate sha256, spec-file sha256); the identity of the encoded clip rests on `assembly/source-rulings.json`.

## Moving-clip shots (59, 37, 01) - maker's state

`moving.py N --check | --out DIR | --integrity | --still DIR --frame F`, specs in `shots/shot-NN.json`, measures in `moving_measure.py`. The picture is
the rendered frames, resampled once with Lanczos (MV-3 2560x1440 to 1920x1080 at 0.75; MV-1 1920x1080 used 1:1) and cropped by a locked window of at
most 1.15; no grade, no enlargement. Input frames are checked against their tar manifest (MV-3) or hashed (MV-1); every input frame's sha256 and
file number is in the frame records, and a repeated or dropped input frame is refused. Ranges: shot 59 = MV-3 files 1-69, shot 37 = files 70-209,
shot 01 = MV-1 files 1-251 (assembly plan and timing v5 agree; the older direction-manifest text with other ranges is superseded).
MV-3 frames are provisional until the temporal condition of the second-host admission closes.

- Time-lapse label `time-lapse: about 1,400 times real speed` word for word on 01 and 59; the factor is computed from the shot file (86,164.2 s over
  60 s per turn = 1,436.07, which rounds to 1,400). Where it is up the unit also carries `cloud map held fixed: weather not animated` (one item,
  exception (a)). Shot 37 has no label and no such line.
- Shot 59's credit is the contract's `rendered from satellite data, not a photograph`; 01 and 37 carry the Basis credit.
- Shot 37 (root's ruling of 18 December 2026, contract v4 es09 must_show 1): the plain-text sentence "Earth's field comes from its fast spin together
  with a core of molten iron and nickel" is on screen whole, word for word, as one block, from the first frame to the last (no quotation marks, no
  speaker). Rules R7 exception (d) is extended to it by name: "the one plain-text sentence the contract requires for the shot" is one item on the
  same conditions as a source caption (required string passed by the caller, one block with tight leading, one x, unchanged text, place and alpha 1
  from the first frame to the last); a changed or second sentence loses the unit and counts per baseline. Every frame of the shot is flagged for an
  independent reading at 1920, 480 and 390 px and a person's real-time viewing. The block is six short lines at the credit size in the top-right.
- Shot 59's credit is the contract's literal string (credits.LITERAL_CREDIT, root's ruling of 18 December 2026, es14 must_show 0). It is a per-shot
  record so that nobody repairs it back to the Basis credit; `moving.py --check` refuses the Basis form on that shot.
- Shot 01 is built 1:1: the render's camera does not push in and the 2D push of the plan is not built (a push would enlarge 1080 material).
  The title sits in the dark left margin (text over the lit planet is refused). Root's ruling (es01 must_show 0): it shrinks and travels into the
  question bar as one continuous eased move (0.44 s, from the 'shrink' cue to the 'bar' cue): its three lines scale from a 40 px cap to the bar's 32 px
  cap and move to the bar's place; the plan's bar words are the title's words, but the bar sets them in two lines, so over the last 0.125 s of the
  move the three lines settle into the bar's two (a short cross-over at partial strength, never both whole). The bar then stays until the stop.

## Package D: shots 02, 03, 04 and 53 (pkgd.py, pkgd_measure.py)

Maker's state, not accepted. Shot 02 is MV-1 files 252 to 358, used 1:1 (no resampling). Shots 03, 04 and 53 use the still plate PL-2, which is MV-1 file 358
(the last frame of shot 02, the cloud layer frozen), cropped and Lanczos-resampled only; a window below 1.0 zoom or a shift is allowed only because the
plate's border is black (checked), and a rendered pixel is never enlarged (zoom 0.95 to 1.0).

- Credit: every shot carries the Basis credit. Shot 02 adds `cloud drift: time-lapse illustration, not a model` (four lines under the Basis lines); the three
  still shots carry the Basis credit alone.
- Shot 02 carries shot 01's last-frame standing overlays (air and sea labels, their leaders, the three sea arrows) from frame 0, read from shot 01's spec at load
  time, and fades them together over frames 0 to 10; none is drawn from frame 11.
- Shot 03 draws a dial ('turning against the stars', fixed invented star dots) and a Sun icon struck through ('not the Sun'); these are schematic marks.
- Run: `python -B pkgd.py N --check | --report | --cut | --integrity | --still DIR --frame I | --out DIR`, then `python -I pkgd_measure.py N CLIP`.
