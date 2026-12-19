# Independent review: package C round 4, group A (shots 15, 16, 19)

Reviewer A, 19 December 2026. I measured every number below on decoded frames, unless I mark it as the maker's. I treated the maker's figures as claims to test. A clip verdict does not accept a shot or the film, and it is not a rights clearance.

## Verdicts

| shot | clip (sha256) | verdict |
|---|---|---|
| 15 (variant) | 2a04553e...0627, 169 frames | **ACCEPT AS CLIP** (R15-01 stays open at Low) |
| 16 | 6f0b5436...022e, 362 frames | **SEND BACK** (R4-16-01, Medium) |
| 19 | 869c07b8...bcfd, 279 frames | **ACCEPT AS CLIP** (one new Low, R4-19-01) |

The specs checked out against commit f7eb3712: shot-15 a6421781..., shot-16 1fd83435..., shot-19 c2f4ed73.... Each matches the hash in the maker's manifest, and all three manifests point to timing v5 (66f22aa0...).

## Checks common to all three

- **Format:** ProRes 422 HQ, 1920x1080, yuv422p10le, tv range, bt709, 24 fps. Each clip has the frame count timing v5 gives it.
- **Repeated frames:** I hashed every decoded frame. No frame repeats in any clip.
- **Levels** (raw 10-bit planes, every frame): no sample lies outside 20 to 984 in any clip.

  | shot | Y range | C range |
  |---|---|---|
  | 15 | 62 to 888/900 | 330 to 657 |
  | 16 | 62 to 888 | 371 to 636 |
  | 19 | 62 to 900 | 317 to 705 |

  The few samples at 62 to 63 sit where black meets the limb, which comes from the encode. Legal black is clean.
- **Flicker and one-frame pops:**
  - I looked for frames that differ from both neighbours more than the neighbours differ from each other.
  - No isolated pop in any clip.
  - The only runs flagged are smooth movement:
    - 15, frames 32 to 43: the tile shrinking into the corner tag.
    - 19, frames 170 to 172: the poleward arrows growing.
  - The largest change between consecutive frames is during those moves (15 at frame 38, 19 at frame 22 in the dissolve).

## Shot 15 (variant)

**Hand-over to shot 16** (15 frame 168 against 16 frame 0):
- **Credit:** identical pixel for pixel. The difference is 0 over x 1450 to 1840, y 690 to 920. Same four lines, same right edge (x 1816 to 1818), same ink rows (708 to 742, 759 to 799, 810 to 843, 862 to 903), same colour (172, 181, 194).
- **Globe:** mean difference 0.7, maximum 4 (8-bit) over x 150 to 1300, y 150 to 1000, which is the two clips' independent one-level dither. The limb and grade do not jump.
- **What changes at the cut:** only shot 15's own dial and 'depends on how slowly' (x 1393 to 1727, y 217 to 554) leave. Shot 16's caption arrives later, on its cue at frame 30. This is the R3-02 fix as ordered.

**Earlier findings:**

| id | status |
|---|---|
| R15-01 (dither, Low since the last round) | **Unchanged.** The variant carries the same declared ±1-level dither. The maker's figures: within one level, no pixel more than one level off, encode maximum 22. Nothing new was measured: a platform encode test is still owed. My local 3 Mbit/s 8-bit proxy of shot 16 showed that this dither does not survive a low bit rate, and that no band shows at 1x. |
| R15-02 (credit break) | **Fixed.** The break now falls after 'satellite data,', and the credit is shot 16's. |
| R15-03 (dial small at 390 px) | **Fixed.** The dial is now the film's open-arc design, radius about 61 px. It reads as a gauge at 390 px wide. |
| R15-04 (tile edge tangent to the limb) | **Fixed.** At frame 0 the tile's left border is at x 420 to 422 and the limb's glow ring at x 348 to 350, about 70 px apart, clearly inside the disc. |

**Other checks:**
- **Rows:** 3 at most (the maker says 3). That is the tag plus 'depends on / how slowly' and the credit.
- **Clearance:** the worst gap between any text or the dial and the visible planet (luma 6, 8-bit, text's own glow excluded) is 65 px, at frame 168 ('depends on'). Elsewhere it is 200 px or more.
- **Cues on their words in timing v5:** 'Case' 0.208 s, 'Spin' 1.288 s, 'slowly' 2.848 s, 'answer' 4.688 s.
- **Labels and narration:** 'depends on how slowly' is spoken ("the answer depends on how slowly").
- **Legibility:** contrast is 10.1:1 for the credit grey and about 16.8:1 for the white text. The text reads at 390 px wide.

## Shot 16

### R4-16-01, Medium, frames 30 to 361: the caption and the credit still read as one paragraph

Round 4 measurements (frames 210 and 361):

| item | ink y | ink x | colour |
|---|---|---|---|
| inset outline | 124 to 530 | n/a | n/a |
| 'about 21 km' (from frame 320) | 556 to 592 | 1536 to 1816 | white |
| caption 'schematic, not to scale' | 632 to 672 | 1347 to 1820 | (172, 181, 194) |
| credit (four lines) | first line from 708 | right edge 1816 to 1818 | (172, 181, 194) |

- **Gaps:**
  - caption to credit: 36 px (round 3: 28)
  - between the credit's own lines: 16, 11 and 19 px
  - baseline to baseline: 70 px from caption to credit, 51 px inside the credit
- **Why centring did not help:** the caption is centred at x 1584, but it is 473 px wide, as wide as the space allows. Its right edge (1820) lands within 2 to 4 px of the credit's right edge, so it still looks right-aligned with the credit.
- **Size and colour:** the caption's ink is 40 px tall against 34 to 41 px for the credit lines, and the colour is identical.
- **Distance from the inset:** from frame 30 to frame 319 nothing stands between the inset and the caption. The caption is 102 px below the inset's outline and 36 px above the credit.

At 1920 and in a 390 px preview, at reading speed, the right margin reads as one grey paragraph from frame 30 to frame 319: "schematic, not to scale / rendered from / satellite data, / not a live view / or a photograph". From frame 320 the white 'about 21 km' sits 40 px above it, but the caption still hangs with the credit, not the inset. The gap of 36 px reads as a paragraph break inside one block, not as two separate items. A viewer can still take "schematic, not to scale" as part of the disclosure about the globe, which is drawn to scale.

**Departure ruling:** I accept the maker's reason for not lowering the credit 60 px. The credit's last line already ends at y 903, against the title-safe limit of 905. A lower-left credit on this plate would sit over the lit globe. But the 36 px gap with nothing else changed does not separate the two.

**Smallest changes within title-safe that would separate them** (no rule lowered; the maker picks one, or 1 together with 4):

1. **A thin rule above the credit.** A hairline (1 px at 1080, credit grey at about 50 per cent) about 18 px above the credit's first line, as wide as its longest line. This closes the credit as its own block. It costs no row and moves nothing.
2. **A smaller inset.** Shrink the inset about 7 per cent (a 232 to about 216, b 199.4 to about 185; the digits stay at their size). Lift the inset group by the gain, about 28 px, so 'about 21 km' and the caption move up with it. That gives the caption-to-credit gap of about 60 px that was ordered. The '6,357 km' label stays above title-safe (y 54).
3. **A different colour for the caption.** Use one clearly different from the credit grey (not the bulge tint (165, 192, 213), which is too close), for example the inset's light-blue outline tone. This needs root's word, because root asked for caption grey against 'about 21 km' (R16-01).
4. **Parentheses, as in shot 19.** Write the caption "(schematic, not to scale)". This marks it as a remark about the drawing and matches shot 19's caption, with the words unchanged. It helps, but is not enough on its own.

Moving the caption beside the inset is not possible: the inset's right edge is at x 1826, and the planet lies to its left. Shortening the credit to three lines fails clearance (shown last round).

### Earlier findings

| id | status |
|---|---|
| R16-01 | fixed as asked: 'about 21 km' to caption is 40 px, white against grey |
| R16-02 | fixed: the hand-over from shot 15 is identical (see shot 15) |
| R3-01 (caption read with the credit) | **not resolved:** R4-16-01 |
| R3-02 (credit reflow at 15 to 16) | fixed by the shot 15 variant |
| R16-03 Low (leader dot inside the bulge band) | unchanged, optional |
| R15-01 Low | as for shot 15 |

### Other checks

- **Clearance from any text or the inset to the visible planet:**

  | frame | luma 6 | luma 10 | luma 20 |
  |---|---|---|---|
  | 30 | 37 px | 46 px | 68 px |
  | 100 | 53 px | | |
  | 210 | 77 px | | |
  | 361 | 110 px | | |

  'about 21 km' to the caption is 40 px. Nothing is under 24 px.
- **Rows:** 5 at most (frames 320 to 361: '6,357 km', '6,378 km', 'about 21 km', the caption, the credit).
- **Cues on their words:**
  - 'perfect' 1.247 s
  - 'equatorial' 2.687 s
  - '6,378' 4.127 s
  - 'polar' 7.567 s
  - '6,357' 8.607 s
  - 'bulges' 12.127 s
  - 'twenty-one' 13.407 s (shown 0.07 s early, unchanged)
- **Labels and narration:** the numbers are spoken.
- **Legibility:** contrast 10.1:1 (grey) and 16.8:1 (white). The credit's ascender-to-baseline height is 34 px, about 6.9 px at 390 wide. Everything reads in the 390 px preview.
- **Cut 16 to 17:** unchanged (earlier X-01 and X-02).

## Shot 19

**Earlier findings:**

| id | status |
|---|---|
| R3-01 High (dial against inset) | **Fixed.** Needle readings decoded from frames: 18's last frame 0.186; 19 frames 0 and 10: 0.183; frame 19: 0.62; frame 24 ('faster'): 0.99; frame 30: 0.44; frames 40 to 278: 0.156. The needle comes back to full with the bulged section during the dissolve, drops fast on 'faster', and stays low but not zero. |
| R3-02 Medium (leader on the rock) | **Fixed.** The leader starts at x 1745 on the tinted sea. |
| R3-03 Medium (caption far from the inset) | **Fixed.** The caption is centred under the inset in caption grey (172, 181, 194), ink y 704 to 847. It sits 49 px below the 'less' and 'land' labels (ink 619 to 655; root asked for at least 40) and about 600 px from the lower-left credit. The two can no longer be read as one block. |
| R3-04 Low (dashed circle clipped) | **Fixed.** 18's last frame against 19's first, ring 195 to 245 px: maximum difference 17, none above 20. Inside the ball: mean 2.5, maximum 17. |
| R3-05 Low (dial glow lost) | **Fixed** (glow present), but see R4-19-01. |
| R3-06 Low (spec notes) | Fixed: the notes describe this build. |

**New finding:**
- **R4-19-01, Low, the 18 to 19 cut: the dial's fill and needle change colour.**
  - The geometry and the reading match: needle angle 165.5 degrees against 166.0.
  - The lit arc changes from 18's bright cyan, mean (157, 239, 246), to 19's deeper blue (117, 188, 231). The needle goes from (235, 236, 236) to (220, 231, 233), and the glow is a little weaker.
  - In the dial box 1,154 pixels differ by more than 20, up to 169.
  - It is a small step at 1920 and not visible at 390 px wide.
  - Fix: use 18's dial colours.

**Other checks:**
- **Plate at the cut:** the limb is on the same pixels at rows 200, 540 and 900 (x 1076, 1205, 1056). Outside the text the plate differs by a mean of 0.9.
- **Text at the cut (ruled departure):** 18's caption and its centred credit leave. The lower-left credit (already ruled) and the new caption (fading in from frame 0) arrive.
- **Lower-left credit (ruled departure):** clearance to any planet pixel at luma 6 or more (8-bit) is 90 px at frame 0, falling to 50 px at frame 278. At luma 20 it is 180 px or more. The background under the text is p99 10, maximum 16 (8-bit). The credit sits over the unlit part of the disc and reads as plain dark sky; at 4x gain the night side is a smooth terminator with no seam.
- **Right side:** text to the planet is at least 123 px; arrows to labels are 38 px.
- **Rows:** 5 at most (caption 3 plus a label plus the credit).
- **Cues on their words:** 'faster' 0.98 s, 'rock' 1.62 s, 'heaped' 3.62 s, 'less' 5.14 s, 'then' 6.66 s, 'tend' 7.34 s, 'poles' 8.50 s, 'land' 9.86 s.
- **Labels and narration:** 'faster than rock can flow', 'less to hold it there' and 'relative to the land' are each spoken in the shot's sentence. "(schematic, not to scale, not a prediction)" is a disclaimer about the drawing.
- **Legibility:** contrast 10.1:1 (grey) and about 16.8:1 (white). Everything reads in the 390 px preview.

## Not checked

- sound
- narration sync by ear
- pacing
- real-time viewing by a person (motion judged from frame sequences, stills and per-frame statistics)
- the actual platform encode (R15-01)
- a calibrated display
- the plates' flattening
- shot 14 to 15 and shot 19 to 20 in detail (only the opening frames were looked at)
- the maker's encode figures (I did not re-derive them)
- rights

None of this accepts a shot or the film.
