# Independent re-check: shot 56 revision 2c, and shot 23's panel clearance

Written 2026-12-18 about 13:55 UTC by an independent visual reviewer (sub-agent; did not make the clips, the plate or the overlays).
No repository file was changed; nothing was committed. No network, no paid call. Decoding ran at nice 19 on one core. Frame dumps
deleted; the crops and the JSON measurements named below are kept in this folder. I cannot hear: sound and sync by ear are NOT
ASSESSED. I did not watch the clip in real time; motion evidence is per-frame measurement and frame sheets over time.

## Subjects (hashes re-computed)

| Clip | sha256 | Frames |
|---|---|---|
| composite-rollout1-rev2c/shot-56.mov | 2d5220ff2b20c02670b6a464846f26d22c9f3c11481936cfb82373e48f9d6a18 (matches brief and `.media.json`) | 159 |
| composite-rollout1-rev2b/shot-56.mov | f2e5863b...1970f (as in the last review) | 159 |
| composite-rollout1-rev2b/shot-23.mov | d2163e07...0a63f (matches) | 75 |

## A. Claim 1: pixels outside the two regions equal revision 2b

Method: both clips decoded as raw yuv422p10le through a pipe, frame by frame; absolute difference of every 10-bit Y, Cb and Cr
sample outside the inset region (x 80-1130, y 150-450) and the credit region (x 90-800, y 690-930), chroma columns mapped at 4:2:2.
Result: 159 frames compared; **0 differing luma samples and 0 differing chroma samples outside the regions, largest difference 0**.
The union of every differing sample over the clip is x 96-1055, y 160-903, inside the two regions. (`pass1.json`)

Verdict: claim 1 holds. The plate, limb, Sun, push, encode outside the regions and therefore my R02 attribute verdicts on shot 56
(all COMPARABLE, last review) carry over unchanged because the pixels are identical; I did not re-judge them. Arrow and 'west'
(x about 1330-1490) are outside the regions, so R56-02 and R56-03 (Low) carry over unchanged.

Inside the changed regions, encode check against my own PIL Lanczos rebuild of each recorded plate window (frames 96, 129, 158):
free plate error mean 0.24-0.36, p99.9 1.0, max 2.0 of 255; within 3 px of new ink at most 3 levels; ring around the panel,
statements, caption and unit (2-8 px from ink) mean +0.01 to +0.02, range -1.0 to +1.0. Native and 4x/6x gain crops of the
panel corner, panel bottom over the fade and the caption/unit show no ringing, halo, dark ring or block pattern
(`img/f158-panelBR-x3-g6.png`, `img/f158-panel-edge-x3-g4.png`, `img/f158-caption-g6.png`). No encode defect.

## B. R56-01: clearance from the atmosphere

Floor and method (stated exactly): plate rebuilt per frame from the 4K plate with the recorded window (PIL Lanczos with box, to
1920x1080, 8-bit RGB). Visible content = 8-bit luma rint(0.2126 R' + 0.7152 G' + 0.0722 B') of the encoded values >= floor;
floors 6, 10, 20 of 255, and for reference linear (sRGB-decoded) relative luminance >= 6/255. Overlay ink = decoded frame differs
from the rebuilt plate by more than 12 10-bit codes in Y or in Cb/Cr (so it includes anti-aliasing, outlines and any shadow).
Distance = exact Euclidean distance (two-pass distance transform, truncated at 120 px) from every ink pixel of the element to the
nearest visible pixel; worst (least) per element. Floor 6 on every second frame plus frames 0, 88-90, 96, 120, 129, 140, 151,
155-158; all four floors on the listed frames. Same as the last review? Partly: the last review also measured at "6, 10 and 20 of
255" of the rebuilt plate, but its exact element masks were not kept, and its shot 23 figure is not reproduced today (see E). The
present figures are the ones to use. (`pass2-56.json`, `pass2-56-sel.json`)

| Element (shot 56 rev2c) | worst at L8>=6 | at >=10 | at >=20 | linear 6/255 | plate L8 under ink, max |
|---|---|---|---|---|---|
| inset panel (x 96-372, y 164-400), frames 88-158 | 26.0 px (f155-158, at x 350-355, y 400) | 38 | 54 | 76.5 | 1 |
| statement A ink | 103 px | | | | 2 |
| statement B ink | 37.0 px (f154-158, 'horizon' descender area x 678-711, y 380) | 48 | 66 | 89 | 1 |
| leader B outside panel | 90.0 px | 102 | 118 | >120 | 0 |
| leader A outside panel | >120 px | | | | 0 |
| spin dial | 94.8 px (f158) | >120 | | | 2 |
| year clock (from f128) | 2.2 px (f157-158) | 46.7 | 107 | >120 | 5 |
| 'west' word | 0 (sits inside the halo; plate 21-32 under it) | 0 | 0 | | 32 |
| caption 'view from a point...' | 0 (its right end; plate up to 12 under it) | 0 | 67.5 | 79 | 12 |
| credit unit | 49 px (f8; 100-109 px from f88) | 119+ | | | 4 |

Per required frame, panel at L8>=6: f88 31.8, f120 29.0, f140 28.0, f156 26.0, f158 26.0. Agrees with the maker's 26.0 at 156.
By eye at 4x gain the blue fade now begins well below the panel and 'of the horizon' with black between them; in revision 2b the
panel bottom lay on the fade (`img/f158-panel-edge-x3-g4.png` against `img/b158-panel-edge-x3-g4.png`).

Verdict: **R56-01 CLOSED.** No new defect at the limb fade.

## C. S56-03: the statements, read cold

At 1920, 480x270 and 390 px wide (`img/f158-inset-native.png`, `img/sheet480.png`, `img/f158-390-x2.png`): the two statements read
as two. Line gap inside a statement 16 px (baseline 213 to next ink top 229); between statements 31 px (263 to 294); each has its
own leader with a dot. Leader A lands on the hatched polar cap; leader B lands on the globe's right edge at the equatorial band just
above the dashed equator. Both correct. At 390 px the leaders are thin but visible and the pairing reads.
Wording: 'at some longitudes, depends on how Earth stopped' is the contract's polar-cap label word for word (contract v1-v4); 'rises
in the western half of the horizon' is the plan's 'western half of the horizon' with 'rises in', true for the band and matching the
narration on screen at that moment ("the Sun would rise in the west almost everywhere"). The hedge is kept; the panel says
'schematic'; nothing presents a model as observation. Minor note, not a defect: leader B's landing at the equator could be read as
"at the equator" rather than the whole band within 66.56 degrees; narrower than the truth, not false.
Cap heights (ascender of the lowercase text, measured on ink), at 1920 and at 390 px wide: tag 44 (8.9); 'schematic' 36 (7.3);
statements 35-36 (7.1-7.3); 'west' 46 (9.3); caption 33 (6.7); credit unit 33 ascender / 32 cap (6.7 / 6.5). All at or over the
6 px floor. **R56-05 CLOSED.**
Cue timing (timing v5, shot start 468.667 s): dial from f10 ('nothing' f11.4); 'west' from f56, highlight as before ('Sun' f58.4,
'west' f80.5); arrow whole by f68 ('rise' f69.9); panel and both statements fade f88 to f96 ('almost' f90.1); clock first ink f128,
whole f129 ('day' f129.4), lap complete f151 ('year' f151.5). I find no clock ink before f128 (maker's claim 5 says "from frame
116"; at my 12-code threshold nothing is drawn there). All cues on their words.
Rows: words at the densest frame 50 (tag 5, 'schematic' 1, A 8, B 8, 'west' 1, caption 11, unit 16): claim holds. Baselines on
screen (tag excluded): 'schematic', A1, A2, B1, B2, 'west', caption, plus the unit as one item = **8 (7 without 'schematic')**.
The maker's "5" comes from `limbshots.rows()`, which counts each two-line statement as one row and leaves out 'schematic'. R7 as
written (rules.py, README) says a row is one baseline and grants the one-item exception only to the disclosure unit. By R7's text
the frame has 7 or 8 rows, not 5 (finding R56-06). Perceptually the frame is less crowded than revision 2b (11 baselines then), and
the statements are short and paired with leaders; crowding S56-02 stays Low.
**S56-03 CLOSED.**

## D. Declared items

Where the floor reaches: at frame 158 the L8>=6 contour rises over the Sun to about y 190 (about 330 px above the limb top) and
runs down the ground glare to the frame bottom (`img/f158-floors-overlay.png`, magenta 6, green 10, blue 20). Black sky and ground
away from it are L8 0-1.

- Caption block: right end ('held still') stands on the glare column's faint edge, plate L8 up to 12 under it, clear of L8>=20 by
  67 px. Ink about 239 on about 4: contrast about 18:1. No ring (-1 to +1 levels at 2-8 px), no panel, no outline; at 6x gain the
  ground streaks run under it untouched. Harm: none. Severity: none.
- 'west' and arrow: the word sits in the Sun's halo at plate 21-32; ink 239, contrast about 16:1; no shadow or ring (-1.2 to +2.6
  levels); it is a label on the Sun by function and adds no outline to the glow. Severity for clearance: none. The earlier Lows
  R56-02 (compass reading) and R56-03 (arrow aura and tail shadow, ring mean -0.7, down to -2.9 levels) carry over, pixels unchanged.
- Year clock: 2.2 px from L8>=6, 47 px from L8>=10; plate under its ink at most 5. The halo there is invisible at 1x and only a
  faint brown at 6x gain (`img/f158-clock-x3-g6.png`); the clock's disc edge cuts nothing a viewer can see. Severity: none.
- Credit unit: 49 px at worst (frame 8), 100+ px later; plate under it at most 4. Severity: none.

Is the 24 px rule at this floor needed for these four? For an opaque panel or text beside the limb's blue fade, yes: the fade is
visible at L8 10-20 in a 3x crop and floor 6 gives a sensible margin there (it is what closed R56-01). For the Sun's halo, no: floor
6 reaches about 330 px above the limb and down the whole glare column into values (6-12) that are black on a normal display, and it
catches the clock and the caption, which do no harm by any measure I took. My judgement: keep the rule at floor 6 for panels and
text near the limb fade; judge elements in or beside the Sun's halo by measured harm (ring, outline, contrast, coverage of glow at
L8 >= 20), not by floor-6 distance.
Unlabelled year clock: it appears on 'day' and completes its lap on 'year', so with the narration an attentive viewer gets "a day
lasts a year"; without it, it is a timer of unknown meaning. Not a distraction (small, top right, appears late). Severity Low
(carried S56-06 labels part; shot 24 uses 'a year').

## E. Shot 23's panel

Same method on shot 23 revision 2b (every second frame plus 0, 18, 37, 73, 74; panel from frame 12): panel ink at L8>=6 **0.0 to
2.0 px** (worst 0.0 at frame 14, x 362, y 434; first f18 1.0, middle f37 1.0, last f74 1.0), L8>=10 11-12.6 px, L8>=20 26.7-28 px,
linear 6/255 47-49 px; plate under the panel's ink at most 6. The maker's 0.0-1.0 is right by my measure. My last review's
"3 to 16 px" is not reproduced and is withdrawn as a figure. By eye (`img/s23-f014-panelB-x3-g4.png`, `img/s23-f074-panelB-x3.png`):
at 1x a thin black gap separates the panel from the visible fade; at 4x gain the fade's darkest navy reaches the panel bottom.
Nothing visible is covered and no edge cuts the gradient. Consistent with R56-01: that was Medium because the panel's corner cut
visible fade and halo (plate up to 21 under the box); here it covers only values up to 6. **R23-05 stays Low** (figure corrected).
It is under the lane's 24 px rule at floor 6, so it is a recorded rule shortfall, not a picture defect. Shot 23 can stay as the clip.

## F. Cuts

55 to 56: judged in the last review (R56-04, Low, dial position; level step). Revision 2c's frame 0 differs from 2b's only in the
credit region, so that judgement carries over; not re-assessed. 56 to 57: no shot 57 clip in any media folder; NOT ASSESSED.

## Findings

| Id | Shot | Severity | What | Where | Evidence |
|---|---|---|---|---|---|
| R56-01 | 56 | CLOSED (was Medium) | panel now 26.0 px from L8>=6 at worst | f155-158, x 350-355, y 400 | pass2-56*.json, img/f158-panel-edge-x3-g4.png |
| S56-03 | 56 | CLOSED (was Medium) | two statements, two leaders, correct targets, hedge kept | f88-158, x 96-1060, y 164-392 | img/f158-inset-native.png, sheet480.png |
| R56-05 | 56 | CLOSED (was Low) | unit 6.5 px cap at 390 | all frames, x 110-750, y 740-895 | caps measurement (C) |
| R56-06 | 56 | Medium (record) / Low (picture) | R7 rows: 7-8 by R7's text, maker's 5 by a convention R7 does not grant | f96-158 | C; rules.py R7, limbshots.rows() |
| S56-02 | 56 | Low (open, improved) | 50 words, 8 baselines | f129-158 | sheet480.png |
| S56-06 | 56 | Low (open) | year clock and dial unlabelled | f128-158, x 1700-1800, y 100-330 | f158-clock-x3.png |
| R56-02, R56-03, R56-04 | 56 | Low (carried, pixels unchanged) | 'west' at tip; arrow aura; dial jump at 55/56 | as last review | pass1.json |
| D-cap, D-west, D-clock, D-unit | 56 | none | inside the floor-6 halo or near it with no measured harm | D | f158-floors-overlay.png, crops |
| R23-05 | 23 | Low (kept; figure corrected to 0.0-2.0 px) | panel at the top of the fade, covers nothing visible | f12-74, x 96-372, y 434 | pass2-23.json, img/s23-*.png |

Shot 56 revision 2c: **can be taken as the clip: yes on the picture**, with one item for root: rule on R56-06 (if R7's written text
binds, the two statements must count as four rows and the frame exceeds five; then a statement or the caption has to go or R7 must
say otherwise). No pixel change is needed for R56-01, S56-03 or R56-05.
Shot 23 revision 2b: **stays as the clip: yes** (R23-05 Low, recorded rule shortfall).
A clip verdict is not a shot or film acceptance: sound, sync, real-time playback by a person and the delivery encode (8-bit 4:2:0)
are outside this review.

## Not assessed

Sound, narration, sync by ear; real-time 24 fps viewing by a person; the delivery encode; pre-encode identity (frame hashes in the
records were not re-derived); cut 56 to 57 (no clip); the R02 attributes themselves (carried over on pixel identity); rights rows.
