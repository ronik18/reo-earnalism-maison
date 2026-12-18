# Finished shots 23 and 56 against R-ref-R02 (finished-shot condition included)

**Reviewer.** Independent visual reviewer (sub-agent). I did not make the clips or the plate. Written 2026-12-18, about
09:45 UTC.

**Subject.** Both hashes verified before any work:
- `composite/clips-rollout1/shot-23.mov` sha256 `453312b6…c38c`, 75 frames.
- `composite/clips-rollout1/shot-56.mov` sha256 `570414cd…5bb`, 159 frames.
- Both are ProRes 422 HQ (`apch`), yuv422p10le, 1920x1080, 24 fps, tagged tv / bt709 / bt709 / bt709, progressive.
- Plate PL-7 4K sha256 `6e94edf4…8e5316`, verified.

**Scope.** This review judges the two clips as cut and encoded. It accepts no film. I cannot hear, so sound, listening and
emotional pacing are NOT ASSESSED. I did not play the clips at 24 fps. A person's watch with sound is still owed.

## Verdict

**R-ref-R02 on the finished shots: COMPARABLE on all eight attributes. Row COMPARABLE (passes).**

The checker's line, run with `--root` set to the clip folder, which re-hashes both clips:

`ref-compare: record sound; verdict COMPARABLE (passes)`

The record is `record-r02-shots-23-56.json`, in this folder.

| Attribute | Verdict | Evidence on the finished shots |
|---|---|---|
| realistic sunrise | COMPARABLE | The Sun is the plate's own, with a half-maximum core of about 53 x 19 px at 1920. At 2x native it is a smooth white ellipse with a cream halo and no ringing. The core decodes to Y 941. Nothing overlaps the disc or the glow. |
| atmospheric layering | COMPARABLE | The difference in band luma from my rebuild of each window is 0.19 of an 8-bit level rms, at most 2.9 on 23 and 3.3 on 56. There are no new flat runs. The layers read at 1920 and at 390 px. |
| physically accurate light scattering | COMPARABLE | The mean RGB shift is +0.04, +0.01 and +0.06 of a level. The air reddens toward the horizon and brightens toward the Sun, as on the plate. |
| limb thickness | COMPARABLE | The edge is carried exactly. At most 2.5 levels of error, on the plate's own hairline. At 4x native the decode and the rebuild cannot be told apart. The push of 56 is a lens change, so the physical thickness does not change. |
| sunrise edge-on at the limb | COMPARABLE | On every frame of both moves the disc sits about 0.3 degrees above the hard horizon and straddles the band. |
| light direction agrees with the view | COMPARABLE | The band is brightest at the Sun on every frame, and the glow column is centred on the Sun. |
| limb scale agrees with the view | COMPARABLE | The 4K plate is reduced by 1.82x to 2.0x, so no frame upsamples. Scale and curvature agree with the captioned viewpoint. |
| finished shots 23 and 56 as cut and encoded keep the sunrise, layering, scattering and limb of the plate, with no banding, ringing or block artefact at the limb | COMPARABLE | Measured on every frame and checked by eye. The detail is in the next section. Real-time playback by a person was not done. |

The overlay findings are separate from the R02 verdict. There is no High defect. There are four Medium defects (S23-01
to S23-03 and S56-01), and they belong to the overlays, not to the picture.

## Method

- **Decode.** I decoded every frame of both clips at full size as raw 10-bit Y'CbCr. I converted it with my own bt709
  limited-range matrix.
- **Rebuild.** I rebuilt every frame's plate window myself from the manifest boxes in `shot-NN.frame-records.json`:
  PIL Lanczos from the 8-bit 4K plate to 1920x1080. That is 234 rebuilds.
- **Compare.** I compared decode and rebuild away from generous overlay masks: tag, inset, 'west' and arrow, caption
  and credit, dial and clock.
- **Look.**
  - First, middle and last frames of each shot at 1920.
  - Native crops of the limb band, the Sun, the left limb, the dark sky at 12x gain and the dark ground at 10x gain,
    each beside the rebuild.
  - 2x and 4x enlargements.
  - Contact sheets of every 3rd frame (23) and every 7th frame (56).
  - A dial and clock strip.
  - Slit-scans across time: column 1700, rows 430 to 680, and row 575, x 1200 to 1900, with a temporal high-pass.
- **Reference.** I looked at R02, which is private and outside the repository, and compared at attribute level only.
- **Scripts.** `analyse.py`, `focus.py` and `slit.py` in this folder. Outputs: `measure-23-reviewer.json` and
  `measure-56-reviewer.json`.

## The finished-shot condition, measured

### Integrity against the declared windows (free area, 8-bit levels)

| | Shot 23 | Shot 56 |
|---|---|---|
| Mean of the per-frame mean | 0.385 | 0.39 (per frame 0.37 to 0.41) |
| p99.9 per frame | 1.36 to 1.39 | 1.34 to 1.43 |
| Max over the shot | 5.0 at frame 32, (254, 583) | 4.8 at frame 89, (128, 588) |

- The largest differences sit in short horizontal dashes on the plate's 1 to 2 row cloud-shell hairline, at the left
  limb: x 100 to 600, y 575 to 590.
- They are not at the Sun or in the sky.
- This agrees with the maker's mean (0.31) and per-frame p99.9 (2.0). The maker's max of 15 to 16 is not reproduced in
  my free area, so it presumably lies beside the overlay ink, which I masked out.

### Banding

- **Band.** Column profiles through the band (rows 440 to 660, every 40 px from x 1210 to 1900, 10-bit codes) show no
  equal-code run that the rebuild lacks. The longest runs, 41 to 47 rows, are the clipped Sun core, in the rebuild too.
- **Glow at gain.** At 12x gain the glow above the Sun shows faint concentric contour rings, slightly stronger in the
  decode than in the rebuild. Measured along rows in an 8-bit quantisation: run length mean 5.0 vs 4.4 px, p99 45 vs
  36 px.
- **Cause.** ProRes keeps about 82 per cent of the plate's fine grain (high-pass std 0.75 vs 0.91 of a 10-bit code).
- **Seen.** Nothing at 1x, 2x or 4x. Not a defect of these clips.
- **Delivery risk.** It is the mechanism by which a lower-rate delivery encode could show contouring in the glow, so
  check it on the master's delivery encode (see doubts).

### Ringing

- **At the limb.** Codec error peaks at ±2.5 levels on the hairline, for example frame 158 of 56 at x 128 to 250,
  y 584 to 589. It is not visible at 1x, 2x or 4x native (`cmp-s56-f158-limbleft-x4-dec-reb-err20.png`). There is no
  overshoot beside the hard horizon.
- **At the Sun.** The 2x crop is smooth, with no rings.
- **Around overlay ink.**
  - ProRes undershoot below black sits beside the white text and borders: about 3,800 to 4,000 px per frame, down to
    Y 14 (shot 23) and Y 19 (shot 56), almost all in tiles x 128 to 576, y 704 to 896, the caption and credit unit.
  - Displays clip it to black.
  - No light halo shows at 6x gain.
  - Near-text error in the plate away from the glyphs is mean 0.0 to 0.1, at most 2 levels.

### Block artefact (the maker's ratio of about 1.18)

- **Confirmed.** On the decoded image, the ratio of block-boundary to in-block horizontal gradient in the band is:

  | | Decoded | Rebuild |
  |---|---|---|
  | Band right, x 1200 to 1900 | 1.18 to 1.21 | 1.00 to 1.02 |
  | Band left, x 0 to 1000 | 1.21 to 1.28 | |
  | Mean of the per-frame values (whole band) | 1.22 | 1.00 |

  The last row is the whole band minus the overlays.
- **Absolute amounts (10-bit codes).**
  - The boundary gradient rises from 1.48–1.59 to 1.67–1.77: +0.15 to +0.20 of a code, which is 0.04 to 0.05 of an
    8-bit level.
  - The in-block gradient falls about 5 per cent, from 1.49–1.56 to 1.42–1.46. That is the codec smoothing the
    plate's grain.
- **The error itself has no block period.** In the codec error (decode minus rebuild), the boundary/in-block gradient
  ratio is 0.97 to 0.99 in x and 1.00 to 1.02 in y.
- **The 16 px ratio** behaves the same way.
- **Where.** The whole band, x 0 to 1919, y 440 to 660, every frame. It is strongest at the left, where the band is
  smoothest.
- **Visible at 1x: no. At 2x: no.** At 4x native the decode and rebuild crops cannot be told apart.
- **In motion.** I did not play the clips back. The frame-to-frame change of the codec error in the band is 0.14 to
  0.17 of a level on average. The temporal high-pass of the slit-scans is uniform grain of ±0.6 of a 10-bit code with no
  block or crawl pattern. I would not expect it to be seen in motion.

### Temporal behaviour

- **Shot 23 drift.** The window moves 1.23 plate px per frame (0.63 output px per frame).
  - The band mean is smooth: largest second difference 0.002 of a level.
  - High-frequency detail is constant to 0.2 per cent.
  - No shimmer, crawl or beat pattern.
- **Shot 56 push.**
  - The band mean rises smoothly from 90.5 to 99.0 as the push frames more of the band.
  - Detail sharpness breathes by ±5 per cent with a period of about 10 to 12 frames. The pre-encode rebuild breathes
    the same way (0.44 to 0.52 vs 0.36 to 0.41), so the cause is Lanczos resampling of a 0.4-level grain, not the
    codec.
  - Its amplitude is about 0.02 of a level. It is invisible.
  - The slit-scan at column 1700 shows smooth, unbroken layers across all 159 frames.

### Colour and level

- **Tags.** tv range, bt709 matrix, transfer and primaries on both clips, as the manifest records.
- **Black.** Plate black decodes to Y 64 exactly: the top-right sky has a minimum of 64 and a mean of 66.
- **Sun core.** Y 941, one code over nominal white, on 8 to 14 px.
- **Dark regions.** The means of the dark sky and ground are within 0.15 of a 10-bit code of the rebuild, and their
  noise std is the same (for example 4.41 vs 4.50). Nothing is lifted, crushed or added.
- **Chroma.** In the black, Cb and Cr are 512 and 512.
- **Overall shift.** The mean RGB shift over the free area is +0.04, +0.01 and +0.06 of a level.

## Overlays and truthfulness: findings

Severity: High means it is wrong or misleading for a first-time viewer. Medium means it is clearly worse than the plan or
the look spec, or likely to be misread. Low means a minor polish item or a risk only.

- **S23-01 / S56-01, Medium: 'west' and the Sun arrow are not attached to anything in the picture.**
  - *Where.* x 1030 to 1180, y 250 to 430 at 1920. Shot 23 frames 33 to 74 (1.375 to 3.125 s). Shot 56 frames 56 to
    158 (2.33 to 6.63 s).
  - *What a viewer sees.*
    - The word, a short tick and a glowing upward arrow form one glyph, 'west' over an arrow.
    - It floats in empty sky about 300 px left of the Sun and 120 to 230 px above the limb.
    - It reads like a compass needle ('west is up') or a pointer to the word, not as 'the Sun rises here'.
  - *Against the plan.* Amendment 7 item 3 says "the label 'west' on the horizon under the rising Sun". The plan rows
    say "Sun direction arrow rising on the west side". The look spec says a label is attached to its object by
    position or a leader. Rule R6 says a leader starts at a feature, never at a frame point.
  - *The maker's question.* The tick does not point into the picture: it ends at the arrow head, about 115 px above the
    limb. That is the problem. It is a leader from the label to a free-floating arrow, which is a frame point.
  - *Smallest fix.*
    - Put the arrow's tail just above the Sun's disc, at the Sun's x (about 1360 to 1400 over the shot).
    - Set 'west' on the dark ground under the Sun, about y 650, with no tick.
    - Or keep 'west' where it is, with a leader that starts at the limb.

- **S23-02, Medium: too much to read in 3.1 s.**
  - *Where.* All of shot 23. The inset is on from 0.6 s.
  - *What a viewer sees.* 46 words on screen at the end of a 3.125 s shot:
    - tag 5;
    - inset 13;
    - 'west' 1;
    - caption 11;
    - credit 16.
  - *Rows.* That is 12 text baselines plus the tag. The rule R7 count of five is right only by its own counting: the
    disclosure unit counts as one row, and the inset's seven lines are evidently not counted. By eye the frame is not
    five rows.
  - *At 390 px wide.* The top-left inset is a dense block of 7 lines at a 4 to 5 px x-height. The bottom-left caption
    and credit are another 4 lines. The frame reads crowded.
  - *Why it matters.* The inset's 13 words arrive 0.6 s into the shot and are gone 2.5 s later, under continuous
    narration. Shot 22 is a slate in the current assembly, so all 46 words are new at the cut.
  - *Smallest fix.* Show only the band label ('western half of the horizon') on shot 23 and keep the full inset for
    shot 56, where it stays 2.9 s. Or let shot 23 show the inset glyph only.

- **S56-02, Low: the same crowding on shot 56.**
  - The inset is on for 2.9 s of a 6.6 s shot, and the dial and clock add two glyphs.
  - Readable with effort at 1920. Dense at 390 px.
  - Fix: as S23-02, if S23-02 is fixed by trimming the inset text, carry the same text here.

- **S23-03 / S56-03, Medium: the latitude inset is not intelligible to a first-time viewer.**
  - *Where.* x 96 to 980, y 189 to 416.
  - *What a viewer sees.*
    - A grey gradient bar, with a bracket on its left labelled 'at some longitudes, depends on how Earth stopped' and a
      tick on its right labelled 'western half of the horizon'.
    - Nothing says latitude, poles or equator. There is no verb ('rises in…').
    - The hatched polar strips are 2 to 3 px at 1920 and invisible at 390 px.
    - The bracket's top and bottom arms do point at the two caps, but that cannot be seen at phone size.
  - *Earlier finding.* This is the failure the shot 24 reviews recorded for the band glyph ('a grey rectangle'), which
    revision 6 fixed with the small tilted globe.
  - *Smallest fix.* Draw the band on the same small globe (`lat_globe`) used on shot 24 revision 3, keeping the two
    labels and placing them clear of the bar.

- **S23-04 / S56-04, Low: the inset carries no 'schematic' marking.**
  - Plan v4's risk note says the latitude-band inset (shots 23, 24, 56) is "labelled schematic".
  - Amendment 1 rule 2 is the rule for marking a drawing of the hypothetical as a drawing.
  - The corner tag 'Case 3: no spin left' does frame the whole picture as a hypothetical, so I do not rate this higher.
  - Fix: add the 'schematic' heading used on shots 24 and 26.

- **S23-05 / S56-05, Low: type sizes at the look spec's floor or under it.**
  - *Inset strings.* The 'E' of 'Earth' is 32 px, which is 2.96 per cent of frame height. If these strings are Labels,
    that is under the look spec's Label minimum of 3.2 per cent (34.6 px).
  - *Credit unit.* x-height 19 to 20 px, cap about 26 px (2.4 per cent): exactly at the 'Source and credit' floor. It is
    readable at 480x270 (cap about 6.5 px) but not reliably at 390 px wide (cap about 5.3 px, x-height about 4 px).
  - *Caption.* Cap 32 px (3.0 per cent).
  - *'west'.* x-height about 50 px.
  - *Tag.* Cap about 42 px.
  - *Contrast.* High everywhere: warm off-white or grey-blue ink on black. No text sits over the glow.
  - Fix: raise the inset strings to the Label size, or confirm they are set at the credit role.

- **S23-06, Low: the Sun arrow rises well before 'rise'.**
  - 'west' and the arrow start at 1.375 s (frame 33), and the arrow is fully grown by about 1.88 s (frame 45).
  - The word 'rise' is spoken at 2.113 to 2.353 s, so the motion lands under "everywhere it would".
  - The reading-tail rule forces the label early, but not the arrow's growth.
  - Fix: let the label arrive at 1.375 s and grow the arrow on 'rise'.

- **S56-06, Low: the year clock is early and neither glyph is labelled.**
  - The clock completes its lap at frame 147 (6.125 s). 'year' begins at 6.313 s, so the lap ends 0.19 s early, during
    the word 'a'. The plan says it completes at [year]. Visually close to synchronous.
  - The spin dial and the year clock carry no text. At 390 px each is a glyph about 20 px across. The dial reads as a
    gauge at rest only from the needle sitting at the start of its arc.
  - At [left] (1.313 s) nothing changes, which is what the plan asks ("dial stays at zero").
  - Fix: end the lap at frame 152. Optionally give the clock a small 'a year' tick label.

- **S23-07 / S56-07, Low: ringing beside overlay ink (risk only, not visible).**
  - This is the sub-black undershoot described under Ringing.
  - No fix is needed for these clips. Re-check on the delivery encode.

**Truthfulness otherwise passes.**
- The tag 'Case 3: no spin left' names the hypothetical case.
- The credit unit ('rendered from satellite data, not a live view or a photograph' and 'today's clouds, for place only')
  is true of this plate.
- The plate has no star points (checked at 12x gain), so 'stars invented' is rightly absent.
- 'west' is true of a view looking west.
- Nothing on screen presents the rendered picture as an observation.

Cue timing against timing v5 (all within a frame or two of their words unless listed above):

| Shot | Cue | On screen | Word |
|---|---|---|---|
| 23 | inset | frames 12 to 18 | 'almost' 0.593 s |
| 23 | 'west' highlight | frames 62 to 66 | 'west,' 2.593 s |
| 56 | dial | frames 9 to 17 | 'nothing' 0.473 s |
| 56 | arrow and 'west' | frames 56 to 71 | 'Sun' 2.433 s |
| 56 | 'west' highlight | frame 82 | 'west' 3.353 s |
| 56 | inset | frames 88 to 96 | 'almost' 3.753 s |
| 56 | clock | from frame 127 | 'day' 5.393 s |

## Continuity

- **23 against 56.**
  - Same plate, strings, positions and type.
  - 56 adds the dial and clock and starts unzoomed (1.0 against 1.03), so its first-frame Sun sits about 11 px further
    right.
  - Nothing differs that a viewer would take as an error.
- **Cut 23 to 24: assessed against shot 24 revision 2 only.** Revision 3 has no built clip in the scratch folders.
  - Both clips are ProRes, tv range, bt709, with black at Y 64.
  - Chroma in the black is 512 / 512 on shot 24. On shot 23 the comparable dark ground carries the warm glow (508 /
    517).
  - No range or level step.
  - By design the tag changes to 'Today' and the inset moves from top left to top right.
  - Re-check this cut on revision 3 and in the master.
- **Cuts 22 to 23, 55 to 56 and 56 to 57: NOT ASSESSED.** The only neighbouring clips are untagged 540p H.264 proxies in
  the assembly: shots 22 and 55 are slates and shot 57 is a placeholder still. No finished neighbour exists.

## Not assessed

- Sound, listening, emotional pacing and narration delivery: I cannot hear.
- Real-time playback at 24 fps by a person. My temporal evidence is numerical, plus slit-scans and contact sheets.
- Cuts 22 to 23, 55 to 56 and 56 to 57, and cut 23 to 24 against shot 24 revision 3.
- The delivery encode: YouTube or any 8-bit 4:2:0 transcode of the master.
- Any reference row other than R-ref-R02.

## Doubts, most important first

1. The finished-shot attribute needs motion. My COMPARABLE for it rests on measuring every frame, on frame-to-frame and
   slit-scan analysis, and on stills at gain. It does not rest on watching the clips run. If the record must rest on a
   real-time viewing, that attribute is INSUFFICIENT EVIDENCE until a person watches both clips at full size on a
   calibrated display.
2. Glow contouring at delivery. The ProRes master keeps most of the plate's grain, and the faint contour rings are
   sub-level. A lower-rate 8-bit delivery encode could strip the remaining grain and make the rings visible in the
   Sun's glow. Check the delivery encode of the master at 1x in a dark room.
3. My rebuild used PIL Lanczos. The maker's resampler may differ slightly: my free-area max of 5 levels sits on the
   hairline, where resampler differences and codec error add. The mean of 0.39 suggests the windows are the ones
   declared.
4. 'held still' in the caption describes the viewpoint. The 2D drift of 23 (about 45 px over 3.1 s) and the push of 56
   are framing moves. I do not think a viewer will read them as the viewpoint moving, but a first-time reader could.
5. The overlay findings S23-01 and S23-03 are judgements of how a first-time viewer reads the frame. A blind reading by
   people who have not seen the plan, as was done for shot 24, would settle them.
