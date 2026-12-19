# Independent review: package C, group B (shots 08, 49, 50, 54)

Reviewer B, 18 December 2026. Clip verdicts only: no shot, film or rights acceptance. Maker's numbers were treated as claims and
tested. Nothing was edited in the repository. No private reference was used for this group (no reference row is assigned to these
shots).

## Inputs verified

| Clip | sha256 (verified) | Frames (timing v5) | Format |
|---|---|---|---|
| shot 08 (PL-3) | c945554364e8a753dcefa4f23a94c9897cf65e44eb37b20ca6cdc90cec128b22 | 234 (234) | ProRes HQ 1920x1080 24 fps, yuv422p10le, tv, bt709 x3 |
| shot 49 (PL-12) | 13d013cef86043191e4745ba2f0972244bc252e6b8b4645b0c33adf6ecc2c88e | 234 (234) | same |
| shot 50 (PL-12) | 79bc92700de398e23e235ddbdada486a92e8b614f75394ed5a0447eb8e5ddc30 | 362 (362) | same |
| shot 54 (PL-3) | 67843d3958addad7fcaa0a21e7ad6a7c5374fffd913ac59e6cddf6d17c2c7acc | 358 (358) | same |

Neighbours used for cuts (hashes verified against `assembly/review-state.json` and `source-rulings.json`): 09 (ef9c187e...), 48
(1866cfe3...), 51 (45c95a29...), 53 (6b98e2df...), 55 (dd0a5e2b...); 14 (495771...) looked at for the arrow assets. Shot 07 has no
accepted clip: the cut 07 to 08 is NOT ASSESSED.

## Verdicts

| Shot | Verdict | Open High / Medium / Low |
|---|---|---|
| 08 | FIX NEEDED | 0 / 1 / 2 |
| 49 | FIX NEEDED | 0 / 2 / 3 |
| 50 | FIX NEEDED | 1 / 3 / 4 |
| 54 | FIX NEEDED | 0 / 3 / 3 |

## Integrity and encode (all four)

- Plate windows rebuilt from the 4K plates with the manifests' per-frame windows and Lanczos (black pad as the code builds it) and
  differenced against the decoded frames away from overlays: 08 frames 0/120/233, 49 frames 0/233, 50 frame 300, 54 frames 0/200/357.
  Mean 0.03 to 0.47 code values (8-bit RGB), p99 at most 5, p99.9 at most 11, max 24 to 38 (fine coast/snow detail, 4:2:2 chroma);
  mean signed error 0.00 to 0.03 per channel: no level, colour or geometry shift. Consistent with the maker's claims.
- Drift and push: 08 drifts 27.0 px down, linear (13.2 px at mid-shot), per-frame step steady (std 0.004 px); 54 push smooth (std
  0.003 px); 49 push measured on the ring edge 0.125 px/frame, std 0.037, monotone. No jitter or breathing.
- PL-3 limits (W at least 1920 on land, no push past about 1.5x over sea): 08 W 3840, 54 W 3840 to 3693: inside. Open sea shows the
  plate's known 8-bit contour steps only under extreme gain (one 8-bit level per step), static with the plate: not visible at 1x,
  nothing added by the compositor. PL-12 (W 7680 to 7247): inside its limit.
- Legal range: 1 to 2 code undershoot (Y 62 to 63) only on overlay edges (encoder ringing); no clipping. Tags bt709 limited.

## Question 1 (49, 50: the continued black, the globe's size)

- The black is continued without a seam or level step: on every sampled frame (49 every 26th, 50 every 40th) every pixel more than 20
  px from any drawn element is exactly Y 64, Cb/Cr 512, on both sides of the plate's edge (the plate's own space is also exactly 64);
  strips just inside and outside each plate edge are identical. Nothing visible at any gain.
- The globe is 134 px across at 1920 (12 per cent of the height; the plan's PL-12 row assumed 24 per cent). It reads as Earth at
  1920 (Africa, Europe, Arabia, winter snow, a clean limb and terminator) and at 390 px wide (about 27 px: a lit disc with Africa's
  tan shape; it reads as Earth by shape and context, no detail).
- Larger is possible, but only with a text re-layout: at zoom 0.53 the ring already passes about 30 px from 'Kepler's third law'
  (R50-07) and about 90 to 120 px from 'The satellites' and the credit. With the corner texts moved, the ring could grow about 15 to
  20 per cent (zoom about 0.6, globe about 160 px) inside title-safe and above the caption zone; not more without crowding.
- Composition: acceptable as a diagram, not good as a picture. Three quarters of the frame are black, the globe sits high (y about
  345) and off the ring's centre, and the lower quarter is empty. Not a defect on its own (R49-04, Low); the reading problem is
  question 2.

## Question 2 (the perspective ring)

The geometry is right: my own projection of the 35,786 km ring from PL-12's camera (11.76 Earth radii out, 35 degrees above the
equatorial plane, 38 degree lens, zoom 0.5) puts the ring 173 px above the globe's centre, 468 px below and 441 px either side at the
globe's height; the frame shows 185 / 475 / about 445 px (the end of the push). But a first-time viewer will read it wrongly: a flat,
uniform ellipse (1,026 x 662 px) with the globe 44 per cent of the semi-minor axis above its centre reads as an off-centre orbit, the
satellite nearer Earth on the far side; nothing on screen says 'near side at the bottom' (the line has one width and one brightness
all round, the dot keeps one size all round, the ring never passes behind the globe). In shot 50 the text 'Kepler's third law' sits
on this picture, which invites the textbook ellipse with Earth at a focus. R49-01 / R50-03, Medium. Smallest truthful fix: depth
cues that the true perspective already implies: the far half of the ring thinner and dimmer than the near half (graded with
distance), and the satellite dot scaled with its distance (in true perspective it is about 2.7 times smaller on the far side). A
stronger option, for the principal: a much longer lens (camera far out), which centres the globe; that needs a ruling because the
plate's camera is fixed.

## Question 3 (49 and 50: the narration's point)

- Shot 49: nothing on screen is false (in the ground's frame the satellite does hover), but nothing shows that the view turns with
  the ground, which contract es11 must_show 1 names ('the frame turning with the ground'). The picture is entirely still under
  'Today', which invites the common wrong idea that a geostationary satellite stands still in space, and then shot 50 can read as
  'stop the ground and the satellite starts moving'. Only the spoken 'would still circle' in shot 50 corrects it. R49-02, Medium,
  needs the principal's ruling on what the clause requires; text-free option: matching curved arrows, one on the globe's equator and
  one along the ring, same colour and direction (both turn together); a text option would exceed the five-item limit unless a
  label is retired.
- Shot 50, the label: '23 h 56 min' is a static label, top right, from 8.53 s; there is no lap clock. Read with the narration it is
  understood as the orbit's period, but nothing on screen separates it from screen time while the dot laps in about 5 s, and the plan
  and contract name a 'lap clock'. R50-02, Medium, needs a ruling: a small dial that sweeps once with the lap, labelled
  '23 h 56 min', or the principal accepts the label (a wording such as 'one lap: 23 h 56 min' would also be a string change).
- Shot 50, 'hovering': struck out clearly; the word stands unstruck at full strength for about 4 frames (13.58 to 13.73 s) before the
  stroke draws (to 14.23 s). Not readable as a claim on its own (R50-08, Low). BUT the picture under it contradicts it: see R50-01.

## Question 4 (54 arrows and glyphs; 08 chart)

- Shot 54 glyphs: they slide east (to the right, which is east on this view) at a constant 12 px/s with no scale, no clock and no
  'to scale' claim; the readout '1,674 km/h' is the narration's number. Nothing claims an on-screen speed. Acceptable.
- Shot 54 layer arrows: equal length claims no number, but equal arrows are conventionally read as equal amounts; read as 'equal
  spin held', that is not true (the core holds far more than the air); read as 'the same eastward motion as before', it is fair.
  R54-06, Low, principal's choice. The bigger problem is identity: the three arrows are unlabelled and nothing tells air, sea and
  core apart (R54-02, Medium).
- Shot 08 chart: values correct: 1,674 x cos 45 degrees = 1,183.7, shown 1,184; 2 pi x 6,378.137 km / 23.934 h = 1,674.4; the curve
  is cosine on a linear latitude axis (the 45 degree marker measured at 0.707 of the axis height, y 359 against 359.6 computed); y
  axis from zero (base line, the curve meets it at the '0'); arrows on the globe 190 and 134 px (ratio 0.705). Readable at 1920 and
  390 (inset text cap 35 px, 7 px at 390). Weak points: the x axis has no meaning on screen (no 'equator' / 'pole'), the '0' at the
  right end reads as the pole's value, not as an axis zero (R08-03, Low); the 45 degree arrow is hidden by the highlight (R08-01).

## Findings

### Shot 08

- **R08-01 Medium.** From the 'forty-five' cue (6.76 s, frame 162) to the last frame (233), the amber 45 degree highlight is drawn on
  top of the 45 degree east arrow: shaft and tail dot are covered (x 660 to 790, y about 327), only the arrowhead shows. The short
  arrow against the long equator arrow (the cosine on the globe) is lost while 'forty-five degrees and nothing at the poles' is
  spoken; at 390 px the arrow is invisible. Fix: draw the highlight beneath the arrow (z order), arrow with its dark halo on top.
- **R08-02 Low.** The pole marker (from 8.0 s, frame 192) sits on the top of the limb at about x 660, y 52 to 66, 2 px from the
  corner tag's pill and near the frame edge; a 24 px hollow ring, about 5 px at 390, unlabelled. Fix: give it clearance from the
  pill (the marker lies on the limb by geometry, so a small change of the drift's end or none and accept, the chart's '0' carries
  the point).
- **R08-03 Low.** Chart x axis unlabelled: add 'equator' at the left end and 'pole' beside the '0' on the '0' baseline (one item,
  the row count stays 5).

### Shot 49

- **R49-01 Medium.** Perspective ring reads as an off-centre orbit (question 2). Frames 41 to 233.
- **R49-02 Medium (ruling).** 'The frame turning with the ground' is not visible; the still picture under 'Today' invites 'it stands
  still in space' (question 3). Frames 0 to 233.
- **R49-03 Low.** The credit 'rendered from satellite data, not a live view or a photograph' sits about 40 px below the satellite dot
  (dot at about x 1336, y 716 from frame 168; credit from y 755): the credit can be read as the dot's label. Same in shot 50 at rest.
  Fix: put the spot and the satellite at a longitude that projects to the bottom centre (about 0 to 10 E), or move the credit.
- **R49-04 Low.** Composition: three quarters black, globe high and small, empty lower quarter; about 15 to 20 per cent more size is
  available with a text re-layout (question 1).
- **R49-05 Low.** Cut 48 to 49 (frame 305 to frame 0): background steps from the vector lane's navy (about 7 to 9 full-range codes)
  to black; lane-wide, small, seen as the scene changes.

### Shot 50

- **R50-01 High.** The satellite completes its lap at frame 295 (12.30 s) and then STOPS: it stands still at x 1327.5, y 711.6 over
  its old marked spot from frame 296 to 361 (2.75 s), under 'ground: not turning', while 'instead of hovering' is spoken and
  'hovering' is struck out. The stop is also abrupt (about 40 px per frame to 0 in one frame). This is the picture contract es11
  must_not_show 1 forbids ('The satellite hovering over a stopped Earth') and is physically wrong (an orbiting satellite does not
  stop). Cause: `sat_lon` clamps the lap fraction to 1. Fix: let the dot keep circling at the same rate to the last frame (it passes
  the spot and goes on), or slow the lap so it runs to the end.
- **R50-02 Medium (ruling).** No lap clock; static '23 h 56 min' label (question 3). Frames 205 to 361.
- **R50-03 Medium.** As R49-01, with 'Kepler's third law' on the off-centre ellipse (frames 0 to 120).
- **R50-04 Medium.** Cut 49 to 50 on an otherwise identical view: shot 49 ends at zoom 0.53, shot 50 starts at 0.52: the ring jumps
  6 px at top and bottom and 10 px at the sides inward, the globe shifts, against a push of 0.12 px per frame. A visible pop on a
  matched view. Fix: start shot 50 at shot 49's last window (zoom 0.53, centre y 0.84404) and hold.
- **R50-05 Low.** 'Sweeping past the places' is weakly legible: three 13 px dots on a 134 px globe (about 3 px at 390), lit in sync
  with the dot (frames about 265, 275, 285; verified in code and frames), but no line ties the moving dot to the places it passes;
  the dot passing lon 0 is 480 px below the place it lights. Fix: the dashed tether of shot 49, its foot now sweeping round the
  globe and lighting each place as it touches.
- **R50-06 Low.** Motion: the dot starts from rest at full speed (31 px at frame 177, no ease) and steps up to 43 px per frame on the
  near side (frames 279 to 295), about twice its 22 px diameter: it strobes. The R50-01 fix (motion to the end) or a short trail
  helps.
- **R50-07 Low.** 'Kepler's third law' ends about 30 px from the ring (frames 0 to about 120; about 6 px at 390): crowded.
- **R50-08 Low.** 'hovering' unstruck at full strength for about 4 frames before the stroke; could arrive already struck.
- Cut 50 to 51: black to navy (about +9 full-range codes), cloud-free small globe to a large cloudy globe and 'Today'; a scene
  change; Low, lane-wide (as R49-05).

### Shot 54

- **R54-01 Medium.** From 13.17 s (frame 316) to the end, 'back to the rock' (centred, baseline 478) sits directly above
  '1,674 km/h' (centred, baseline 560): the two read as one block, 'back to the rock 1,674 km/h', i.e. the rock regains its full
  speed, which is false (some spin passes back). Fix: set 'back to the rock' on its arrow's row beside the arrow, or retire the
  readout at 'spin'.
- **R54-02 Medium.** The air, sea and core arrows (from 9.75 s, frame 234) carry no names and no colour key exists in the film (shot
  14 uses labelled white arrows); only the top arrow is stressed, at 'air'. A viewer cannot tell which is the sea or the core. Fix
  without new text: stress each arrow on its own word ('air' 11.27 s, 'sea' about 11.92 s, 'core' about 12.37 s; gaps over 0.4 s).
- **R54-03 Medium.** An empty dark card stands in the right margin from the cut (frame 0) to 0.99 s (frame 23): right after shot 53
  it reads as a missing graphic. Fix: bring the card in with 'ground: stopped'.
- **R54-04 Low.** 'ground: stopped' ascenders about 3 to 4 px under the card's top border (y about 153 against 150): cramped. Fix:
  baseline down about 15 px or the card top up.
- **R54-05 Low.** The return arrow is the air arrow's sky blue: it says the air alone gives spin back; the narration says air, sea and
  core. Fix: neutral ink.
- **R54-06 Low (ruling).** Equal-length layer arrows may be read as equal amounts of spin (question 4).
- Cuts 53 to 54 (cloudy globe right, 'Today', to cloud-free globe left, case 1 tag) and 54 to 55 (to the case 2 cross-section on
  navy): scene changes as planned; black corners match at 53 to 54; 54 to 55 navy step as R49-05.

### Shot 08 cuts

- 08 to 09: plate on black to the vector horizon gradient; the corner tag is identical in place and text; background step as
  R49-05. Acceptable. 07 to 08: NOT ASSESSED (no accepted shot 07).

## Declared items (README section) and judgment

| Declared item | Judgment |
|---|---|
| Window may reach past the plate's edge onto the plate's own black (08, 49, 50, 54) | Acceptable as built: verified flat Y 64 / 512 on both sides, no seam, no added content |
| 08: lat lines and pole marker from the plate's camera; arrows 190 and 134 px on the 20 E meridian; chart y from zero; '1,184' = 1,674 x cos 45; drift north 27 px | Acceptable (values, geometry and drift verified); defects R08-01 (z order), R08-02, R08-03 |
| 54: panel card in the right margin, the corner tag as its title | Needs the principal's ruling against es13 ('The panel 'Case 1: the ground stops''); as built it leaves the card empty at the cut (R54-03) |
| 54: kit glyphs at 0.62, sliding east at 12 px/s constant | Acceptable: no speed or scale claimed |
| 54: three unlabelled layer arrows of equal length, air stressed | Defect: identity R54-02 (Medium); magnitude reading R54-06 (Low, ruling) |
| 54: arrow on the ground bar and 'back to the rock' | Defects R54-01 (Medium, stacking with the readout), R54-05 (Low, colour) |
| 49/50: ring at 1 + 35,786 / 6,378.137 radii from PL-12's camera, true perspective, not centred | Geometry acceptable (independently verified); reading defect R49-01 / R50-03 (Medium) |
| 49/50: zoom 0.50 to 0.53 onto the black, fill exempt | Acceptable (the plan says these shots do not count); composition Low (R49-04); cut pop R50-04 |
| 50: the dot circles once uniformly from 'circle', front edge at 'sweeping', places lit in turn | Lit-in-turn timing acceptable (verified); the stop after the lap is High (R50-01); legibility R50-05; strobing R50-06 |
| 50: 'hovering' struck after its cue | Acceptable (R50-08 Low) |

## Contract v4 clauses judged

| Clause | Carried by | Verdict |
|---|---|---|
| es03 must_show 3: cosine curve, y axis from zero, km/h, markers 1,674, 1,184 at 45 degrees, 0 at the pole | 08 | MET as built (45 degrees shown by the dashed guide tied to the amber 45 degree line; R08-03 Low) |
| es03 must_show 12: corner tag 'Case 1: the ground stops' | 08 | MET |
| es03 must_not_show (west arrows; chart not from zero; faces; agency strings; generative) | 08 | none seen |
| es11 must_show 1: title, ring at 35,786 km, dot fixed over a marked spot, the frame turning with the ground | 49 | title, ring, dot, spot MET; 'frame turning with the ground' NOT VISIBLE (R49-02, ruling) |
| es11 must_show 2: 'ground: not turning', circling once with the lap clock '23 h 56 min', sweeping past the marked places, 'hovering' struck | 50 | label, one lap, places, strike MET (places weak, R50-05); lap clock only as a static label (R50-02, ruling) |
| es11 must_show 3: tags 'Today' (49), 'Case 3: no spin left' (50) | 49, 50 | MET |
| es11 must_not_show 1: the satellite hovering over a stopped Earth | 50 | FAILS on frames 296 to 361 (R50-01) |
| es11 must_not_show 2 to 5 (branding, other period or altitude, generative, wrong tag) | 49, 50 | none seen |
| es13 must_show 2: panel 'Case 1: the ground stops', glyphs east at '1,674 km/h', arrows for air, sea and core, arrow returning spin | 54 | glyphs, readout, return arrow MET; arrows present but not identifiable (R54-02); panel title only as the corner tag (ruling) |
| es13 must_show 6: tag 'Case 1: the ground stops' on 54 | 54 | MET |
| es13 must_not_show (mixed cases, end state, forecast, generative, wrong tag) | 54 | none seen (R54-01 is a misleading juxtaposition, not a case mix) |
| R-A2: every on-screen number has a row | all | MET: 1,674 km/h, 1,184 km/h, 0 (A2.1, F-03); 35,786 km (F-33, F-25.2, A2.5); 23 h 56 min (F-02.2, A2.4); Case 1, Case 3 (names) |
| R-D4 per-shot conditions | 08, 54 count (disc at least 0.399 of the frame, overlays at most 7 per cent of the planet); 49, 50 do not count, as planned | consistent with the plan |
| X-C3 / X-EF-H3 (seams, jitter, encode) | all | no seam, no encode defect, smooth drifts; strobing dot R50-06; cut pop R50-04 |

On-screen strings against the plan: all four shots use the plan's strings word for word ('hovers over one spot' and 'ground: not
turning' wrapped over two lines). No string differs.

Row rule (five items) at the densest frames: 08 frame 190: 5 (1,674 / 1,184 / 0 / cosine of latitude / credit unit); 49 frame
190: 5; 50 frame 113: 5; 54 frame 314: 4. Maker's counts confirmed.

## NOT ASSESSED

- Sound, narration sync by ear, pacing and emotional delivery (cannot hear); cue frames were checked against timing v5 word times
  only.
- Real-time viewing at speed by a person (owed whatever is found here); my motion judgments are from frame sequences and
  measurements.
- The cut 07 to 08 (no accepted shot 07).
- Phone viewing on a real device (390 px judged by downscaling only).
- Any reference row (none is assigned to these shots); rights; the master.
