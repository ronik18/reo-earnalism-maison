# Independent review: fix-pass-2 diagram clips and the shot 18 inset proof

Earth flagship, "What would happen if Earth stopped rotating?". English narration, 24 fps, 1920 x 1080.
Reviewer: an independent review agent that did not make this work. Written 2026-12-18 05:50 UTC.
Clips: `production/audiovisual/earth-stops/media/diagram-clips-fix2/shot-NN-finished.mp4` for shots
10, 11, 12, 14, 17, 21, 33, 35, 39, 51 and 62. Part: `evidence/inset18-proof-20261218.jpg`.

## Read this first

- This review accepts or rejects individual clips only. It does not accept the film, a scene or a cut.
  Accepting a clip here does not mean the film passes. It is not a release decision.
- I saw pictures only. The clips have no audio track, and I heard no narration. I compared timing only
  against the word times in `timing/timing-v5.json` (timing sha256 66f22aa0...b533, as named in the
  shot specs). I made those times relative to each shot's start.
- I did not check these things:
  - sound, the voice, or how picture and voice play together in the cut;
  - colour on a calibrated display, or HDR and gamma on a real phone or TV;
  - grading against the plates, or the cuts in and out of the neighbouring live shots;
  - the reference rows (R01 and so on), attribute by attribute. That is a separate review;
  - every frame by eye. I measured every frame with scripts and looked at about one frame in twelve,
    plus each cue frame and the frames 6, 12 and 24 after it;
  - R-D1 (no still interval over 6 s). I did not compute it. On the sheets, no clip looked fully still
    for 6 s, but this is not a measurement;
  - shot 18 as a finished shot. The inset is judged only as a part for a later composite;
  - the encoder's settings, bit rate, or a re-encode by a platform;
  - facts, sources, rights or clearance. I only checked that each on-screen figure matches its row in
    the evidence ledger.

## Method

- Each clip was decoded once at `nice -n 19` into raw frames.
- Measures on every frame:
  - the caption zone is rows 929 to 1079, and any luma of 120 or more there fails;
  - title-safe is x 96 to 1824 and y 54 to 929;
  - the pop rule fails a frame-difference step greater than 3 x the local median plus 0.8;
  - an 8 x 8 block difference is also taken, and mean-luma steps are checked for flicker.
- Contact sheets, full frames and crops were looked at by eye.
- Phone size (X-C3): I scaled the last frames of 10, 17, 35, 39, 51 and 62 to 390 px wide and looked at them.

## Hashes and frame counts

Every clip was hashed again (sha256). Each hash matches its entry in `diagram-clips-fix2/.media.json`.
Every frame count equals timing v5.
All clips are h264, yuv420p, 1920 x 1080, 24 fps, with no audio stream.

| Shot | sha256 (first 8) | Matches .media.json | Frames | Timing v5 |
|---|---|---|---|---|
| 10 | 7c400c5f | yes | 234 | 234 |
| 11 | 2cafe5ea | yes | 157 | 157 |
| 12 | d322f914 | yes | 166 | 166 |
| 14 | 49577109 | yes | 283 | 283 |
| 17 | 4a801c3a | yes | 278 | 278 |
| 21 | ef0038a0 | yes | 263 | 263 |
| 33 | 6a971498 | yes | 234 | 234 |
| 35 | c79d29f5 | yes | 208 | 208 |
| 39 | e7a0fac9 | yes | 273 | 273 |
| 51 | 45c95a29 | yes | 382 | 382 |
| 62 | 2e6ed7de | yes | 140 | 140 |

The inset proof's sha256 is a3446464f6a1a7c8fd854eb336b171770b730ac20ea84706cb673f618a7b9bb8. It is a 1255 x 569 JPEG.

## Measured results for all eleven clips

- **Caption zone.** The highest luma below y 929 is 96.7 to 104.7 in every clip. That is clear.
- **Top margin.** Clear in every clip.
- **Side margins.** Clear in every clip except shot 51 (see V109).
- **Pops (R-D5).** No frame fails the pop rule in any clip.
- **Flicker (R-D5).** Mean-luma steps are tiny, so there is no flicker.
- **Large block differences** in 10 (frames 40-48), 12 (frames 8-16) and 21 are bars growing or the
  globe turning. They are not glitches.

## Verdicts

| Shot | Verdict | Why |
|---|---|---|
| 10 | ACCEPT AFTER FIXES | V64: the unit `m/s` runs into the `0` tick and reads `m/s0` |
| 11 | ACCEPT AS A CLIP | Only lows: V09, V114 |
| 12 | ACCEPT AS A CLIP | Only lows: V111, V17, V70 (a ruling) |
| 14 | ACCEPT AS A CLIP | V60 is closed. Only lows: V17, V50 |
| 17 | ACCEPT AFTER FIXES | V105 (a ruling or a label), V106, then the lows |
| 21 | ACCEPT AS A CLIP | No new defects. V42 low is carried |
| 33 | ACCEPT AS A CLIP | V97 is closed. Only lows: V113, V99 partly |
| 35 | ACCEPT AFTER FIXES | V107: `schematic` sits on top of the amber takeaway line |
| 39 | ACCEPT AS A CLIP | V90 and V91 are closed. Amendment 4 is met. Only lows: V96, V17, V114 |
| 51 | ACCEPT AS A CLIP | Only lows: V104, V109, V110, V114. The README's margin claim is wrong (V109) |
| 62 | ACCEPT AFTER FIXES | V108: the title sits on the globe's top limb |

Inset 18 proof: **not usable as evidence for the part as it will be used.** The part may be usable after
the maker sends a new proof. Reasons:

1. The proof shows the configuration that root's ruling removed (V115). Panels 3 and 4 show `slow spin-down`,
   which amendment 6 rev 3 drops. Panel 4 still shows `rock can flow`, which the ruling has leave 0.35 s
   before the cue `pace`.
2. The ball touches or overlaps the PL-5 limb in panels 1 and 2 (V116, the open 18-L3).
3. The proof does not show the phone size it claims (V117). The thumbnails in the JPEG are about
   195 px wide, not the 390 px the README names. The panels also carry no time stamps.

What the proof does show well:

- Panel 4's ball is round, about 226 x 228 px.
- The dashed outline of today's shape stays, and the round ball pokes above it, which is consistent with
  equal volume.
- Rock and sea round off together.
- `schematic, not to scale` is present, as es04 and amendment 6 ask.
- The text sizes look consistent with the label and credit floors.
- The dial has no string, which is what the plan gives it.

## Defects

Grades: **High** means wrong, misleading, or would fail a contract row. **Medium** means a viewer would
notice. **Low** is polish.

Frame numbers count from 0 within each clip. Pixel positions are in the 1920 x 1080 frame.

### New

| Id | Grade | Clip | Frames | Defect | Smallest fix |
|---|---|---|---|---|---|
| V105 | High (unless root rules otherwise) | 17 | 0-277 | The cloudy, realistic globe is drawn oblate, with an axis ratio of about 0.90 (the earlier review measured 0.92). R-B1 requires WGS 84 flattening unless the exaggeration is labelled with its factor. The clip carries `schematic, not to scale` but gives no factor. es04 puts an exaggerated outline only inside the inset captioned `schematic, not to scale` and asks for plates with no cloud layer. | Root rules whether `schematic, not to scale` (amendment 1) meets R-B1's label for this diagram. If it does not, either draw the globe at true flattening and keep the bulge in the arrows, or add the factor to the string. |
| V106 | Medium | 17 | 172-277 | The right centrifugal arrow's head ends at about x 995, y 540, and points straight into `one estimate`, which starts at about x 1015 on the same row. It reads as "-> one estimate". It is also visible at 390 px. | Move `one estimate` at least 40 px down, or start it at x 1060 or more, or end the arrow 40 px shorter. |
| V107 | Medium | 35 | 155-207 | `schematic` (x 355-655, baseline about y 825) sits about 20 px above the amber line `change the rotation and the pattern changes` (cap top about y 848, x 118-1443). The two read as one two-line block, so `schematic` seems to qualify the takeaway. It is also visible at 390 px. | Keep `schematic` tight under the disc and drop the takeaway at least 60 px, or move the takeaway into the right-hand column. |
| V108 | Medium | 62 | 84-139 | The title `TIDES: THE MAIN BRAKE` has its baseline at about y 232, about 5-10 px above the globe's top limb. The letters `AKE` (x 760-845) stand over the limb's span (crop of frame 139). The title looks set on the planet. | Raise the title 30-40 px, or end it left of x 700. |
| V109 | Low | 51 | 0-381 | The planet's lit, cloudy left limb reaches x about 44 on every frame. Luma is 120 or more at x 84-95 on all 382 frames, so the planet crosses the 96 px title-safe margin for the whole shot. It is picture, not text. The README says "one pixel at x 59, y 560 ... in frames 348 to 381". That is inaccurate: a crop of frame 348 shows a normal limb, not an isolated pixel. | Correct the README statement. Optionally move the planet 55 px right. |
| V110 | Low | 51 | 0-381 | The globe turns about 20 degrees per second: Africa at frame 0, the Americas at 98, the Pacific at 234, Australia from 296. The direction is right (east). The other shots turn at about 6-9 degrees per second, so this one looks hurried. | Turn it at 9 degrees per second or less. |
| V111 | Low | 12 | 120-165 | The amber rise bar's glow comes within about 10 px of the `p` descenders of the label beside it (glow edge about y 752, descenders about y 765). | Move the label 15 px away from the bar. |
| V112 | Low | 35 | 94-207 | The leader from `the planet's turning` runs from (835,590) to (635,270) and touches the right limb near (729,420). The top of the dashed axis (about y 238) is about 6 px under the eyebrow `TODAY'S WIND BELTS` (bottom about y 232). The spin arrow is about 25 px under the eyebrow. The top of the shot is crowded. | Move the disc and the axis 30 px down, and end the leader at the limb. |
| V113 | Low | 33 | 151-233 | The Hadley-type loop is drawn about 70-80 px tall, which is roughly 100 times the real height of the cell. The shot has no `schematic` or `not to scale` string, unlike 14, 17 and 39. | Root decides. Amendment 1 allows `schematic, not to scale` by the globe. |
| V114 | Low | 11, 39, 51, 62 | 11: 104-156; 39: 220-272; 51: 300-381; 62: 84-139 | Labels arrive before their words because of the rule that a fact stays fully visible for 1.5 s. 11: `speed of the ground at the equator` fades in at frame 104 (4.33 s), before `speed` (4.75 s) and `ground` (5.23 s). 39: `30,000 years` fades in at frames 220-226 (9.17-9.42 s), before `30,000` at 9.64 s. 51: `of the world's total energy supply` is full at frame 320 (13.33 s), before `supply` (13.56 s), and `at the 2024 rate` starts at frame 329 (13.71 s), before its words (14.12-15.39 s). 62: the title starts at frame 84 (3.50 s), about 1.5 s before `tides` (5.15 s). | None in the clips. Root should confirm that the 1.5 s rule outranks sync at a shot's end. |
| V115 | Medium | inset 18 | panels 3-4 | The proof shows `slow spin-down`, which amendment 6 rev 3 removes (the README's default is now head=False). It also shows `rock can flow` in the last panel, but the ruling has it leave 0.35 s before `pace`. The proof is not of the part that will be used. | Re-proof with head=False and the ruled exit time for `rock can flow`. |
| V116 | Medium | inset 18 | panels 1-2 | The ball overlaps or touches the PL-5 limb (18-L3 is open). | Leave a gap of at least 24 px at the placement the compositor will use, and show it in the re-proof. |
| V117 | Low | inset 18 | all | The phone-width thumbnails in the proof are about 195 px wide, not 390 px, so legibility at 390 px cannot be confirmed from this file. The panels carry no time stamps, and the README names three times for four panels. | Export the phone check at a true 390 px and stamp each panel with its time. |

### Earlier findings still open (carried)

| Id | Grade | Clip | Frames | Defect now | Smallest fix |
|---|---|---|---|---|---|
| V64 | Medium (raised from low) | 10 | about 12-233 | The unit `m/s` runs into the tick label `0` at x 280-430, y about 595, and reads `m/s0`. It is clear at 390 px. The bars themselves are true: the equator bar is 1277 px and the wind bar 275 px, a ratio of 4.64 against 465.1 / 100. | Put `m/s` at the top of the rule, or a gap of at least 20 px after `0`. |
| V99 | Medium (partly open) | 17, 33, 35 | last frames | The planet is still small. Approximate R is 17: 283 px, 33: 277 px, 35: 250 px, against the 320-340 px asked. Shot 51 (R about 310) is close enough to call closed. | As in V99. |
| V103 | Low (partly open) | 17 | 225-277 | `22` and `-hour` are still set with a visible gap, and the hyphen reads like a minus. | Kern the hyphen to the figure. |
| V104 | Low | 51 | 98-260 | Word fades still trail the voice. `Earth's` is still fading at frame 98 (4.08 s), after its word ends at 4.04 s. `roughly 360 million years` is still fading at frame 234 (9.75 s) and full by 252 (10.50 s), while `roughly` is spoken at 9.15-9.63 s. Two hero-size figures remain: white 2.14 and amber 360. | As in V104. |
| V09 | Low | 11 | 0-156 | The upper right of the frame is empty. | As in v6. |
| V17 | Low | 12, 14, 39 | 12: 42-165; 14: from 60; 39: 95-272 | Leaders cross the globe. 12: from `ground held still` across the night side, x 410-590, y 480-700. 14: the right end of `spin cannot vanish` (x about 712) is about 30 px from the globe's halo. 39: the leader crosses the cut-away. | Route the leaders around the limb. |
| V50 | Low | 14 | 0-282 | `ground` is grey while the other three labels are white. | One ink for all four labels. |
| V67 | Low | 62 | 0-139 | The lower right is empty. | As in V67. |
| V102 | Low | 17 | 110-277 | The timeline's right end has no `today` label. | Accepted in the earlier review as no fix without a new string. |
| V96 | Low | 39 | 191-272 | The fill bar blooms near-white and sits apart from the globe. Middle left is empty. | As in V96. |
| V42 | Low | 21 | as in v6 | Carried unchanged. | As in v6. |
| V70 | Low (a ruling) | 12 | 99-165 | `per cent` and `percent` are spelled two ways in one panel. | Root decides on the plan strings. |

### Counts

| Grade | New | Carried open | Total |
|---|---|---|---|
| High | 1 | 0 | 1 |
| Medium | 5 | 2 | 7 |
| Low | 7 | 10 | 17 |

## Observations per clip

Times are frame / 24 s. Word times are from timing v5.

### 10

- `more than 4x` appears at frame 72, against the word `four` at 2.91 s.
- The wind label appears at frames 96-108, against `fastest` at 3.94 s.
- The amber card arrives at frame 168, against `That` at 6.67 s. The underline arrives at frame 216, against `forecast` at 8.75 s. The bracket is removed when the card arrives, which the plan asks for.
- The amber reads as amber on both the card and the underline (V54 closed). That is one takeaway.
- The planet is small (R about 180) at the upper left, and the lower third of the frame is empty. Both are noted but not graded beyond V99's pattern.

### 11

- The escape arrow grows from frame 60.
- `24 x` fades in at frames 88-90, against `twenty-four` at 3.59-4.03 s.
- The ring arrows turn counter-clockwise, which is correct.

### 12

- `ground held still` appears at frames 42-48, against `stopped` at 1.73 s.
- The weight label appears at frame 68, against `weight` at 2.85 s.
- The zoom panel opens at frame 99, against `rise` at 4.13 s.
- The amber bar reaches 527/790 = 0.667 of the ruler. The true value for 0.347 % on a 0-0.5 % ruler is 0.694. The drawing matches the spoken "a third" and is within 4 %.
- The leader ends at the dot (V65 closed).

### 14

- `stopped` cross-fades out at frames 210-218, and the new leader appears only after it has gone (V60 and V47 closed).
- `spin is conserved` (amber) appears from frame 230 and is full by 240.
- The arrows point east (R-B4).

### 17

- `schematic, not to scale` appears from about frame 24.
- The spin arc reads as the near half moving east, which is correct.
- `600 million years ago` appears at frame 132.
- `one estimate` appears at frames 172-180, against `estimate` at 7.20 s.
- `about 22-hour day` appears at frames 225-240, against `twenty-two` at 9.36 s.
- The marker dot is no longer amber (V103 partly closed).

### 21

- `23 h 56 min` appears at frames 121-127, against `23` at 4.78 s. That is after the mark meets the star line at frame 115.
- `24 h` appears at frames 207-215, against `24` at 8.62 s.
- The mark is at about 24.6 degrees and the Sun line at about 23.5 degrees. The orbit runs counter-clockwise. V48 stays closed.

### 33

- `no rotation` turns amber at frame 98, against `without` at 4.08 s.
- The loop is one closed loop with two heads: poleward aloft and equatorward near the surface (V97 closed).
- `back and forth` is about full at frame 172 (7.17 s), against `forth` at 7.16 s. The label part of V98 is closed by eye. The ring part of V98 cannot be told.
- The globe does not turn, which is consistent with Case 3.

### 35

- The bands lie over the lit Earth (V100 closed).
- `schematic` sits under the disc (V101 closed in its own terms), but that placement now causes V107.
- I did not measure the dimming of the bands from frame 126.

### 39

- The source line appears at frame 45 (`lecture` is at 1.88 s) and stays to the last frame, which is 9.5 s on screen.
- Its cap height is about 33 px, which is caption size or larger. It is never covered and it is the only credit. Amendment 4 is met.
- It names the authors of lecture notes, not an agency (R-E5).
- Motion measured by region: the core moves 2.37 over frames 0-90, 1.44 over 100-170 and 1.30 over 200-272. Rock, sea and sky stay flat at 1.4-1.8. Only the core moves, and it settles (V91 closed). `schematic, not to scale` is present (V90 closed for 39).

### 51

- All figures match the ledger: 2.14 x 10^29 J, with the exponent set raised, and 360 million years.
- The globe turns east.

### 62

- `not to scale` is under the Moon from frame 6. It has faded in by 0.25 s and stays for the whole shot (V58 closed).
- The tide arrows grow from frame 24, against `oceans` at 1.15 s. They converge on the Earth-Moon line on both sides. The amber brake arrow is visible from frame 54 (2.25 s), against `main` at 1.99 s.
- The brake arrow opposes the blue spin arrow. Its core reads amber, not lemon (V54 closed).
- `biggest influence` fades in at frames 78-84, against `moon` at 3.23 s.

## Contract rows that apply

- **R-A2.** Every on-screen number matches its ledger row: F-04.3, A2.1/A2.10, A2.2, F-07.2, F-10.7/F-10.8, F-02.2, F-27/A2.8 and F-19.2/F-19.3.
- **R-B1.** At issue in 17 (V105). The inset is fine.
- **R-B3.** Charts in 10, 12 and 39 have units and zero-based scales. The zoom in 12 is labelled. The unit collision is V64.
- **R-B4.** East motion is right in 11, 14, 17, 51 and 62.
- **R-D1.** Not measured.
- **R-D5.** Passes in all eleven clips.
- **R-E5.** Passes.
- **X-C3.** Checked at 390 px for 10, 17, 35, 39, 51 and 62. The defects that are visible at phone size are V64, V106 and V107. The credits are small but legible.
- **Scenes.** es03 (10, 11, 12, 14), es04 (17, 18), es06 (21), es08 (33, 35), es09 (39), es12 (51), es14 (62).
- **Amendments.** Amendment 1 (scale strings), amendment 2 (no agency named; rows for 33 and 35), amendment 4 (the source line in 39) and amendment 6 rev 3 (the inset in 18).

## Earlier findings for these shots

| Finding | Shot(s) | Status |
|---|---|---|
| V54 | 10, 12, 62 | Closed (the amber reads amber) |
| V58 | 62 | Closed |
| V60 / V47 | 14 | Closed |
| V64 | 10 | Open (`m/s0`), raised to medium |
| V65 | 12 | Closed |
| V67 | 62 | Open |
| V70 | 12 | Open (a ruling) |
| V48 | 21 | Closed |
| V90 | 39 | Closed for 39. Shot 20 was not reviewed here |
| V91 | 39 | Closed |
| V96 | 39 | Open |
| V97 | 33 | Closed |
| V98 | 33 | Label closed by eye. The ring timing cannot be told |
| V99 | 17, 33, 35, 51 | Partly open: closed for 51, open for 17, 33 and 35 |
| V100 | 35 | Closed |
| V101 | 35 | Closed, but see V107 |
| V102 | 17 | Open (accepted as no fix) |
| V103 | 17 | Partly open (the hyphen) |
| V104 | 51 | Open |
| V09 | 11 | Open |
| V17 | 12, 14, 39 | Open |
| V18, V24 | these shots | Cannot be told from this pass |
| V39 | 14 | Cannot be told from this pass |
| V42 | 21 | Open (carried) |
| V50 | 14 | Open |
| V89 | 20 | Not in this set |
| 18-L3 | inset | Open (V116) |
