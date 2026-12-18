# Independent re-review: finished shots 23 and 56 (revision 2b) and shot 24 (revision 3)

Written 2026-12-18 (clock read about 12:10 UTC). Reviewer: independent visual reviewer (sub-agent; did not make the clips, the
plate or the composite). Nothing in the repository was changed. I cannot hear: sound, sync by ear and emotional pacing are NOT
ASSESSED. I did not watch the clips run at 24 fps; temporal evidence is per-frame measurement, slit-scans and contact sheets.
This review accepts no film; a person's watch with sound is still owed.

## Subjects (hashes re-computed, all match)

| Clip | sha256 | Frames | Format |
|---|---|---|---|
| composite-rollout1-rev2b/shot-23.mov | d2163e07…0a63f | 75 | ProRes 422 HQ apch, yuv422p10le, 1920x1080, 24 fps, tv / bt709 x3, progressive, no audio |
| composite-rollout1-rev2b/shot-56.mov | f2e5863b…1970f | 159 | same |
| composite-shot24-photo-rev3/shot-24.mov | ca95c441…ed954 (equals `.media.json`) | 88 | same; encoder `prores-hq` (not the bits_per_mb 8000 setting) |

Plate PL-7 4K (6e94edf4…e5316) and source ISS071-E-067117 (cd0151a9…a9dd) re-hashed, match. References R02 and R03 looked at
and used at attribute level only.

## Method

- Every frame decoded as raw 10-bit Y'CbCr through a pipe (no frame dumps), converted with my own bt709 limited matrix.
- Independent rebuild of every frame: PIL Lanczos with box from the 4K plate (windows from the frame records) or from the source
  photograph (x0 = 1568 + 384 i / 87, y 1524 to 4404), to 1920x1080. Overlay masks from the union of differences over 12
  10-bit codes, dilated about 20 px.
- Per frame: free-area error, block-boundary ratios in the band (decoded, rebuilt and of the error), legal range counts, dark sky
  and ground statistics, codec churn. Slit-scans (column 1700, row 575) with temporal high-pass, band detail per frame, year
  clock progress per frame, glyph heights, overlay clearance from the plate's visible edge at 6, 10 and 20 of 255.
- By eye: first, middle, last and every cue frame at 1920 and 390 px, contact sheets over time, native 2x to 6x crops of the
  Sun, limb, band, text edges, and 4x to 12x gain crops of dark sky, dark ground and caption surroundings.

## Shot 23 (revision 2b)

### Earlier findings

| Id | Status | Evidence |
|---|---|---|
| S23-01 'west' and arrow not attached | REPLACED (by R23-01, Low) | The arrow now starts just above the Sun's disc at the Sun's x and is whole at frame 51 ('rise' 2.113 s = frame 50.7); it is attached to a feature, so the finding's core is closed. Declared deviation: 'west' stands over the arrow tip in the sky (x about 1330 to 1480, y 272 to 318), not on the ground under the Sun as suggested. Judged: the label-at-the-tip arrangement still invites the compass reading ('up is west') for some viewers; much weaker than before because the arrow now visibly rises out of the Sun. |
| S23-02 too much to read | CLOSED | Inset is now the text-free globe with 'schematic'. Words at the fullest: tag 5, 'schematic' 1, 'west' 1, caption 11, credit 16 = 34 (was 46); 7 baselines plus tag. |
| S23-03 latitude inset unintelligible | CLOSED for shot 23 (residual Low, R23-03) | No labels left to misread; the globe with a hatched cap and dashed equator reads as "a schematic Earth" but tells a first-time viewer nothing specific in 3.1 s. |
| S23-04 no 'schematic' marking | CLOSED | 'schematic' heading in the box from its fade-in (frames 12 to 18). |
| S23-05 type at or under floor | PARTLY CLOSED | Inset heading now above the label floor. Credit unit unchanged: ascender height 27 px, x-height 20 px at 1920, about 5.4 px cap at 390 px, under the 6 px phone floor (R23-04 = open part, Low). Caption cap 32 px (6.5 px at 390). |
| S23-06 arrow rises before 'rise' | CLOSED | 'west' fades in from frame 33 (1.375 s); arrow grows from about frame 40 and is whole at frame 51, on 'rise'. |
| S23-07 ringing beside overlay ink | CLOSED | After the bits_per_mb 8000 re-encode: off-ink error within 3 px of text at most 1 level (p99 0.4); no light halo or dark ring at 8x gain; 521 to 654 pixels per frame below 64, minimum luma 62, none outside 20 to 984. |

### New defects

- **R23-01, Low: 'west' at the arrow tip can read as a compass label.** Frames 33 to 74 (1.375 to 3.125 s), x 1330 to 1480,
  y 272 to 318 (label), arrow x about 1395 to 1410, y about 345 to 447. A first-time viewer sees an upward arrow from the Sun with
  'west' at its head; the intended reading ("the Sun rises, in the west") is the likely one, the compass reading ('up = west') is
  possible. Smallest fix: set 'west' beside or below the arrow's tail at the horizon (left of the Sun on the dark ground), or
  'rises in the west' as a phrase.
- **R23-02, Low: the arrow alters the Sun's glow around itself.** The arrow stands in the glow column above the disc with its own
  yellow aura (up to +48 of 255 around the head, +20 to +30 along the shaft) and a faint dark ring around the tail (down to -7 on
  a glow of about 100 to 120), frames 40 to 74, x 1370 to 1440, y 330 to 460. Not noticed at 1x; the aura reads as part of the
  graphic. Disc and core untouched. Smallest fix: drop the dark ring (shadow) where the arrow sits on the glow.
- **R23-03, Low: the text-free globe on 23 carries no specific meaning** (see S23-03). Smallest fix: none needed, or drop it.
- **R23-04, Low (open part of S23-05): credit unit about 5.4 px cap at 390 px**, x 110 to 620, y 743 to 883, every frame.
  Smallest fix: credit role at the 6 px floor (cap about 30 px at 1920).
- **R23-05, Low: inset box close to the top of the atmosphere.** Box bottom y 434; the plate's faint upper-atmosphere edge
  (6/255) is 3 to 16 px below it (median 8 to 10), 11 to 24 px at 10/255, across x 96 to 372, every frame. Under the lane's own
  24 px rule at the 6/255 floor as I measure it. Not covering any glow (plate under the box at most 4.8 of 255). Smallest fix:
  move the box up about 20 px.

### Overlays, cues, truthfulness

- Cue timing (timing v5): inset fades in frames 12 to 18 ('almost' 0.593 s); 'west' from frame 33; arrow whole at frame 51
  ('rise' 2.113 s); 'west' highlight at frames 62 to 66 ('west,' 2.593 s).
- Truthful: tag names the hypothetical case; credit true of a render ('rendered from satellite data, not a live view or a
  photograph', "today's clouds, for place only"); nothing presents the render as observation.
- Legibility at 480x270 and 390 px: tag, caption, 'west' and 'schematic' read; credit unit marginal at 390 (R23-04).

## Shot 56 (revision 2b)

### Earlier findings

| Id | Status | Evidence |
|---|---|---|
| S56-01 'west' and arrow not attached | REPLACED (by R56-02, Low) | As S23-01: arrow starts at the Sun, whole at frame 70 ('rise' 2.913 s = frame 69.9); 'west' over the tip. |
| S56-02 crowding | OPEN, Low | Words at the fullest 47 (tag 5, inset 14, 'west' 1, caption 11, credit 16) on 11 baselines plus dial and clock; the inset's 14 words arrive at frames 88 to 96 and stay 2.6 s under continuous narration. At 390 px the inset is a dense 5-line block. |
| S56-03 latitude inset unintelligible | OPEN, Medium (changed form) | The globe now carries the text, but the bracket and tick are gone: the two labels 'at some longitudes, depends on how Earth stopped' and 'western half of the horizon' stand as four lines at the same size, indent and spacing beside the globe with no leader, so they read as one run-on sentence ("…depends on how Earth stopped western half of the horizon"); nothing ties the first to the polar cap or the second to the band; still no verb ('rises in…') and no latitude or equator word. Smallest fix: 'rises in the western half of the horizon' on its own line with a gap, 'near the poles: depends on how Earth stopped' with a short leader to the hatched cap; or the same two lines as separate, spaced items. |
| S56-04 no 'schematic' marking | CLOSED | 'schematic' heading in the box. |
| S56-05 type sizes | PARTLY CLOSED | Inset strings now 35 px cap (7.1 px at 390). Credit unit unchanged, about 5.4 px cap at 390 (R56-05, Low). |
| S56-06 clock early, glyphs unlabelled | Timing CLOSED; labels OPEN, Low (declared deviation) | The clock's ring grows from frame 132 and is complete at frame 151 (6.29 s); 'year' starts 6.313 s (frame 151.5): on the word. Dial and clock carry no word; the plan names none (declared). At 390 px each is about 19 px across. Judged: the deviation is acceptable for truth (nothing false), but on shot 24 the same clock carries 'a year' and here it does not, and the spin dial at zero reads as a gauge only to a viewer who notices the needle at its arc start (at 1x the bright hub end makes the needle look as if it points up-right). Smallest fix: 'a year' beside the clock as on shot 24; 'spin' beside the dial. |
| S56-07 ringing beside overlay ink | CLOSED | 402 to 1015 pixels per frame below 64, minimum 62, none outside 20 to 984; off-ink error beside text at most 1 level. |

### New defects

- **R56-01, Medium: the inset box sits on the top of the atmosphere and over the Sun's outer glow.** Frames 88 to 158
  (3.67 to 6.63 s), box x 96 to 1040, y 189 to 434. On the plate under and below the box: luminance up to 21.4 of 255 under the
  box (5.4 per cent of the box area at 6/255 or more, frame 158); the faint edge at 6/255 lies above the box bottom by up to 61 px
  at x 1040 and within 24 px of it along the whole width (7 px at x 100 by frame 158); at 10/255 it is up to 30 px above the box
  bottom at the right end. What a viewer sees: the hard lower-right corner of an opaque panel cutting the soft upper-atmosphere
  fade and the Sun's outer halo; faint at 1x, plain in a 3x crop. It contradicts the lane's stated 24 px clearance and grows with
  the push (the band rises toward the box). Smallest fix: shorten the box (narrower text block, see S56-03) or move it up about
  40 px, and keep the push from raising the band into it; re-measure on every frame.
- **R56-02, Low:** as R23-01, frames 58 to 158.
- **R56-03, Low:** as R23-02, the arrow's aura and tail shadow in the glow, frames 60 to 158.
- **R56-04, Low: the spin dial jumps across the cut from 55.** Shot 55 ends with a dial at the lower left (about x 150, y 990);
  shot 56 shows a similar dial top right (about x 1750, y 150) from frame 9. A recurring glyph changing place at a cut. Smallest
  fix: keep the dial's position across 55 to 56, or accept as a new layout.
- **R56-05, Low:** credit unit about 5.4 px cap at 390 px, as R23-04.

### Overlays, cues, truthfulness

- Cues: dial fades in from about frame 9 ('nothing' 0.473 s); at 'left' nothing changes, as planned; 'west' fades from frame 58
  ('Sun' 2.433 s); arrow whole at frame 70 ('rise'); inset fades in about frames 88 to 96 ('almost' 3.753 s); clock lap from
  frame 132 ('day' 5.393 s = frame 129) to frame 151 ('year').
- Truthfulness as shot 23; the inset is marked 'schematic'. No statement is false; the risk is in how the inset text reads (S56-03).

## Shots 23 and 56: encode, measured

| | Shot 23 | Shot 56 |
|---|---|---|
| Free-area error, mean / p99.9 / max (8-bit levels) | 0.37 / 1.31 / 2.83 (frame 2, (1312,575)) | 0.39 / 1.33 / 2.83 (frame 97, (1344,575)) |
| Mean RGB shift | +0.04 / +0.01 / +0.08 | +0.04 / +0.01 / +0.08 |
| Band block ratio x, decoded / rebuilt / of the error | 1.15 to 1.17 / 1.00 / 0.94 to 0.96 | 1.14 to 1.18 / 0.98 to 1.03 / 0.93 to 0.96 |
| Band block ratio y, decoded / rebuilt / error | 1.01 / 0.96 / 0.97 to 0.99 | 0.99 to 1.05 / 0.94 to 1.00 / 0.96 to 0.99 |
| Codec churn in band (10-bit codes per frame) | 0.55 | 0.48 |
| Pixels below 64 per frame / minimum / outside 20 to 984 | 521 to 654 / 62 / 0 | 402 to 1015 / 62 / 0 |
| Dark sky mean, decode vs rebuild (10-bit) | 72.04 vs 71.93 | 72.81 vs 72.71 |
| Dark ground mean / std, decode vs rebuild | 83.40 / 19.15 vs 83.33 / 19.18 | 84.51 / 20.18 vs 84.43 / 20.20 |

Block pattern (the maker's 1.12): my ratio, in the band minus overlays, is 1.15 to 1.18 because it is measured on a different
region; the cause is the same as in the first review: the boundary gradient rises about 0.1 of a 10-bit code while the in-block
gradient falls about 6 per cent from grain smoothing; the error itself has no block period. Not visible at 1x, 2x or 4x; slit-scan
temporal high-pass is uniform grain with no crawl. Breathing: band detail on 56 rises steadily with the push, no oscillation.

Legal black ruling (encoded clips refused only above 1 per cent outside 20 to 984; counts below 64 reported): on 23 and 56 it hides
nothing a viewer can see. The pixels below 64 are codec noise of one or two codes on plate black (minimum 62) and a few beside
text; dark sky and ground are neither lifted nor crushed (means within 0.1 of a code, equal noise), and 8x to 12x gain crops show
no ringing. The rule's blind spot is lifts above black beside text, which it does not count; on 23 and 56 there are none (off-ink
error at most 1 level). On shot 24 there are (R24-01).

Pre-encode pixel identity (frame records: 0 differing pixels on every frame): NOT re-derivable here; the lossless frames are not
kept. Consistent with it: my rebuild differs from the encode by codec error only (above).

## Shot 24 (revision 3)

### Earlier findings

| Id | Status | Evidence |
|---|---|---|
| S24-01 High (photo taken for stopped Earth) | CLOSED on the picture; NOT ASSESSED with sound | Layout of revision 2 kept, heading now at full strength (see S24-12). Read from the picture alone: 'Today' (top left) and the caption are the first and the largest true statements; everything about the stopped Earth is in one opaque panel headed 'schematic: a stopped Earth', clear of the photograph. A first-time viewer most likely does not take the photograph for a stopped Earth. |
| S24-02 Medium inset labels | CLOSED (as in review 2) | Only 'sets in the east' and 'a year' remain. |
| S24-03 Medium paler upper blue | OPEN, accepted as the photograph's own | Unchanged; no lawful fix. |
| S24-04 Low glow under box | CLOSED | Brightest photograph value under the box 4 of 255; box bottom 50 px above the first 6/255 pixel, 75 px above 10/255. |
| S24-05 Low label fade | CLOSED | 'sets in the east' at full strength (p99.5 luma 237) on frame 0, equal on every later frame. |
| S24-06 Low clock unlabelled | CLOSED | 'a year' fades in from frame 35 ('come' 1.468 s), whole by frame 44; ring complete by frame 74 ('year' 3.068 s). |
| S24-07 Low caption 6.5 px at 390 | OPEN, no action | Caption cap 32 px, 6.5 px at 390. |
| S24-08 Low cut 24 to 25 level | OPEN (shot 25's lane) | Unchanged; see cuts. |
| S24-09 Low 3840 still | CLOSED as far as seen | `shot-24-f0087-3840.png` exists (hash matches `.media.json`); I did not inspect it at 4K. |
| S24-10 Low integrity on three frames | CLOSED in review 2; not re-derived here | See integrity below. |
| S24-11 Low grey rectangle | CLOSED | Now a small tilted globe (154 px tile) with a hatched cap and dashed equator; reads as Earth at 390 px (about 31 px). |
| S24-12 Low heading dimmer than claim | CLOSED | Heading p99.5 luma 238 against 'sets in the east' 237. |

### New defect

- **R24-01, Low: encode lifts and undershoot beside the caption.** Shot 24 was not re-encoded with the bits_per_mb 8000 setting
  of 23 and 56. Beside the caption glyphs (x 100 to 1090, y 800 to 905, every frame) on the photograph's black ground: 8x8 block
  means lifted up to 7.6 of 255 (31 blocks over 2.5 on frame 44), single pixels up to 17.5, faint blue mosquito specks inside
  letter counters; undershoot to luma 13, 11,263 to 11,544 pixels per frame below 64 (0.55 per cent), 1 to 4 pixels outside
  20 to 984. Invisible at 1x on a normal display; visible only at 4x to 8x gain; a dark-room OLED viewer might just see faint
  smudges around the caption. The legal-black rule passes it (under 1 per cent) and does not look at lifts above black. Not in
  the limb or glow. Smallest fix: re-encode shot 24 with the same prores_ks bits_per_mb 8000 setting (pre-encode frames
  unchanged).

### Encode, measured (photograph region against my rebuild)

- Free area: mean 0.18 of an 8-bit level, p99.9 2.82 to 2.93, max 15.0 (frame 0, (992,561), saturated red band, 4:2:2 chroma).
  Mean RGB shift +0.01 / -0.01 / -0.01.
- Band (y 440 to 660): decoded block ratio x 1.06 to 1.09, y 1.12 to 1.15, against 0.98 to 1.04 rebuilt; the error has no block
  period (0.84 to 0.87 in x, 0.92 to 0.94 in y). In-block gradient about 20 per cent lower after encode: ProRes smooths the
  photograph's fine grain. At 4x native the band's decode and rebuild cannot be told apart. The maker's 1.20 is a different
  region measure of the same effect. X-EF-H3: no block churn, banding or ringing visible in the photograph region.
- Temporal: churn 1.58 10-bit codes per frame in the band; frame-to-frame change after encode 3.7 against 4.6 before (smoothing,
  not shimmer). Drift 384 source px over 87 frames, 1.65 output px per frame, steady.
- Dark sky at 12x gain: the photograph's own quantisation steps, identical in decode and rebuild; nothing added. Dark ground means
  equal within 0.01 of a code; noise std 0.38 against 0.51 (codec flattening near black, not visible). No lifted or crushed black.
- Integrity on lossless frames (R-E7): NOT re-derivable here. The lossless frames are not kept, and the `photo.py` now on disk
  (sha256 4d7d7864…3a12) differs from the revision 3 manifest's (56f79d14…e560), as do `pictures.py`, `finish.py` and `grounds.py`,
  so the frames cannot be regenerated at revision 3 to check the recorded hashes. The records claim 0 differing pixels on all 88
  frames; my rebuild matches the encode within codec error. What would allow it: the 88 lossless frames, or the revision 3 code.

### R-E7 clause by clause (picture only)

| Clause | Result | Evidence |
|---|---|---|
| Caption word for word on every frame | PASS | "NASA photograph from the ISS, 8 May 2024 — an orbital sunset on today’s rotating Earth." on frames 0 to 87, p99.5 luma 241 on every sampled frame, same position |
| Size at least 'Source and credit', readable at 480x270 and 390, cap at least 6 px | PASS (marginal) | cap 32 px, 6.5 px at 390; read in the 390 px views |
| Never covered | PASS | nothing overlaps rows 815 to 900 |
| Stopped-Earth labels inside the marked schematic inset | PASS | heading, globe, 'sets in the east', clock and 'a year' inside box x 1200 to 1824, y 56 to 340 |
| Corner tag 'Today' | PASS | every frame |
| Nothing on or pointing into the photograph | PASS | no leader, arrow or compass outside the box, tag and caption |
| Lossless photograph region equals the rebuild | NOT ASSESSED here | see integrity |
| Encode: no block churn, banding or ringing (X-EF-H3) | PASS in the photograph region; R24-01 (Low) beside the caption | above |
| Cut 23 to 24 | Judged, PASS with R24-02 (Low) | below |
| Cut 24 to 25 | Judged, Low open (S24-08) | below |
| Narration: no pointing words, conditional | PASS (text only) | words under the shot: "set in the east, and come back round only once a year." |
| 'sets in the east' visible from 0.0 s while 'set in the east' is heard | PASS (picture side) | full strength from frame 0; hearing NOT ASSESSED |
| First-time viewer could take the photograph for a stopped Earth | Picture alone: no (most likely); with sound NOT ASSESSED | S24-01 above |
| No NASA insignia or endorsement | PASS | none in frame |
| 'rendered from satellite data, not a photograph' absent | PASS | absent |
| Rights ledger, end card, description, regions and platforms | NOT ASSESSED in this review | not re-read; review 2 recorded description PASS, end card not built, regions HOLD |
| Watched with sound | NOT ASSESSED | cannot hear |

## Cuts

All neighbour hashes verified against their `.media.json`. Neighbours are H.264 yuv420p with colour range and matrix untagged;
I decoded them as bt709 limited, so their levels depend on that guess.

| Cut | Level and colour | Motion | Verdict |
|---|---|---|---|
| 22 (diagram-clips-rollout2, frame 301) to 23 (frame 0) | space navy, dark median RGB (3,7,16), mean luma 16.7, to plate black (1,0,0), mean 25.9; tag 'Case 3: no spin left' same text and place | 22 ends moving (mean frame change 3.5 levels), 23 starts almost still (0.14; drift 0.63 px per frame) | Low (R23-06): black-level and motion step together with a full change of picture; not an error to a viewer. Fix on 22's side: space at code 0 and tagged range. |
| 23 (frame 74) to 24 (frame 0) | black to black (1,0,0) to (0,0,0), mean luma 28.1 to 23.4, no range step; tag changes to 'Today', inset moves left to right (by design) | the horizon drift reverses: on 23 the picture moves right at 0.63 px per frame, on 24 it moves left at 1.65 px per frame; the limb sits at a similar height, so the cut reads almost as a match cut | R24-02, Low: the reversal of a slow horizontal drift across a near-match cut may be seen as a hitch. Fix: drift 24's window left, or hold 23 still. |
| 24 (frame 87) to 25 (diagram-clips-fix1, frame 0) | photograph black (0,0,0) to navy (3,6,15), mean luma 23.5 to 10.0 | 24 slow drift 0.3 level change per frame, 25 starts moving (4.2) | S24-08 OPEN, Low (shot 25's lane, unchanged) |
| 55 (diagram-clips-rollout2, frame 215) to 56 (frame 0) | navy (3,7,16), mean 18.0, to plate black (1,0,0), mean 25.0; tag 'Case 2: a slow fade' to 'Case 3: no spin left' | 55 ends moving (3.6), 56 starts still (0.12) | Low (R56-04 dial position; level step as 22 to 23) |
| 56 to 57 | NOT ASSESSED | no shot 57 clip exists | |

## Verdicts

### R-ref-R02 on shots 23 and 56 (revision 2b): COMPARABLE on all eight attributes, row COMPARABLE (passes)

| Attribute | Verdict | Key evidence |
|---|---|---|
| realistic sunrise | COMPARABLE | disc, core and glow are the plate's; error max 2.83 levels; arrow sits in the glow (R23-02 / R56-03 Low, overlay) |
| atmospheric layering | COMPARABLE | band means within 0.05 code; slit-scans smooth; R56-01 covers only the faint top of the fade and outer halo |
| physically accurate light scattering | COMPARABLE | RGB shift +0.04 / +0.01 / +0.08; tags right |
| limb thickness | COMPARABLE | identical at 4x; physical thickness unchanged by drift and push |
| sunrise edge-on at the limb | COMPARABLE | every frame |
| light direction agrees with the view | COMPARABLE | band brightest at the Sun; arrow vertical from the Sun |
| limb scale agrees with the view | COMPARABLE | reduction 1.82x to 2.0x, no upsampling |
| finished shots as cut and encoded, no banding, ringing or block artefact at the limb | COMPARABLE | block ratio 1.15 to 1.18 explained, not visible; no banding, no ringing; churn 0.5 code; levels clean; real-time watch still owed |

Checker (`--root` the media folder, both clip hashes re-checked): `ref-compare: record sound; verdict COMPARABLE (passes)`.
Record: `record-r02-shots-23-56-rev2b.json`.

### R-ref-R03 on shot 24 (revision 3): COMPARABLE on all seven attributes, row COMPARABLE (passes)

| Attribute | Verdict | Key evidence |
|---|---|---|
| sophisticated twilight gradients | COMPARABLE | photograph's own, crop and Lanczos only; upper blue paler than the benchmark (S24-03) |
| natural atmospheric glow | COMPARABLE | ungraded, no bloom |
| restrained, realistic limb without artificial outlines | COMPARABLE | no line, no overlay on the limb |
| physically thin limb | COMPARABLE | about 4.27 px per km |
| no neon halo | COMPARABLE | none at 4x |
| no hard outline | COMPARABLE | monotonic edge, no sharpening |
| finished shot as cut and encoded | COMPARABLE | photograph region clean; R24-01 (Low) beside the caption, not visible at 1x |

Checker (`--root` the media folder, clip hash re-checked): `ref-compare: record sound; verdict COMPARABLE (passes)`.
Record: `record-r03-shot-24-rev3.json`.

### R-E7 on shot 24: no clause fails on the picture; sound, lossless integrity, rights rows NOT ASSESSED here; regions still HOLD by the ledger (review 2).

## Open and new defects (severity)

- Medium: S56-03 (inset labels read as one run-on sentence, nothing attaches them), R56-01 (inset box on the top of the atmosphere
  and the Sun's outer halo, under the 24 px rule).
- Medium, accepted: S24-03 (photograph's own paler upper blue).
- Low: R23-01 / R56-02 ('west' at the arrow tip), R23-02 / R56-03 (arrow aura and tail shadow in the glow), R23-03 (meaningless
  globe on 23), R23-04 / R56-05 (credit unit 5.4 px at 390), R23-05 (inset 3 to 16 px from the atmosphere on 23), S56-02 (crowding
  on 56), S56-06 labels part (dial and clock unlabelled, 'a year' used on 24 but not 56), R56-04 (dial jumps across 55 to 56),
  R23-06 (22 to 23 level and motion step), R24-01 (encode beside the caption), R24-02 (drift reversal at 23 to 24), S24-07, S24-08.

## Not assessed

- Sound, narration, sync by ear, emotional pacing; R-E7's watch with sound and the first-time-viewer question with sound.
- Real-time playback at 24 fps by a person on a calibrated display.
- Pre-encode pixel identity on lossless frames for all three shots (frames not kept; shot 24's revision 3 code not on disk).
- Cut 56 to 57 (no shot 57 clip). The neighbours' true levels (untagged H.264).
- The 3840 still of shot 24 at 4K, the delivery encode (8-bit 4:2:0) of the master, phone and TV playback.
- Rights ledger, end card, description, regions and platforms rows of R-E7 (not re-read).

## Doubts, most important first

1. The finished-shot attributes need motion. My COMPARABLE rests on per-frame measurement, slit-scans and stills, not on watching
   the clips run. If the record must rest on a real-time viewing, those attributes are INSUFFICIENT EVIDENCE until a person watches.
2. R56-01's severity depends on the threshold for "visible content": at 6/255 the box breaches the 24 px rule along its whole
   width; at 20/255 it clears by 15 to 36 px except the last few columns. The maker's check evidently measures differently; the two
   measures should be reconciled before the rule is trusted on other shots.
3. S56-03 and R23-01 are judgements of how a first-time viewer reads the frame; a blind reading by people who have not seen the
   plan would settle them.
4. My rebuild uses PIL Lanczos; the maker's resampler may differ slightly. The low mean error suggests the windows are the
   declared ones.
5. Glow contouring at delivery (first review's doubt 2) still applies: the ProRes masters keep most of the grain; a low-rate 8-bit
   delivery encode should be checked in the Sun's glow and in shot 24's sky.
