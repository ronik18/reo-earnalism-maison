# Independent visual review: shots 26 and 27, round 5 (composite-packageB-rev5)

Clips reviewed (decoded here; maker figures not relied on):
- production/audiovisual/earth-stops/media/composite-packageB-rev5/shot-26.mov sha256 15f4f8f2b84355771908671dfda39c97203cabf76b1dc9e1f24ae0361d3fb96d (hash matches)
- production/audiovisual/earth-stops/media/composite-packageB-rev5/shot-27.mov sha256 a05255c2e364dc8fdcde527d66ea5540f381e2cb3a0921ebfae44495a7547300 (hash matches)

Method as round 4: bt709/tv decode to full-range RGB with accurate rounding; frame-by-frame comparison with rev4; per-frame clearances by distance transform against visible plate content (luma >= 6, also checked at >= 1); 95th-percentile ink and WCAG-style contrast against black per frame; signalstats; framemd5; 1920 and 390-wide views. Sound, sync and real-time playback: NOT ASSESSED. A clip verdict accepts no shot, film or reference row.

## Verdicts
- Shot 26: SEND BACK (one Medium, R26-r5-01).
- Shot 27: SEND BACK (same Medium, R27-r5-01).

## 1. R26-r4-01 / R27-r4-01 (north branch reading as an inner frame)
- The bracket and north branch are gone. Nothing now runs parallel to the panel border. The original defect is CLOSED.
- At 1920: both caps carry one identical hatch: north cap rows 227..236, south cap rows 417..426, about 10 px tall, near-white strokes. The swatch is about 30 x 30 px at x 97..126, y about 466..496, with the same diagonal hatch and colour, set before the first line, which starts at x 141. The second line hangs under the text, not under the swatch. At this size the swatch reads as a legend key, and the statement reads as the label of both caps. PASS at 1920.
- At 390 wide (scale 1/4.92): the caps become ticks about 2 px tall. Hatch pitch 15 px becomes about 3 px and stroke 5 px becomes about 1 px, so no hatch is resolvable in the caps. Their downsampled peak colour (245,243,234) is the same neutral near-white as the dashed equator (229,228,224 at 1920). The swatch, about 6 x 6 px, still shows stripes. The pattern match the key relies on therefore cannot be made at phone size. Only the south cap connects to the statement (by its stub); the north cap is a pale tick indistinguishable from the equator dashes. The contract's requirement that both caps carry the label does not hold at 390. See R26-r5-01.

## 2. The swatch as key; rows
- At 1920 it reads as a key, not a bullet: same hatch as the caps, hanging indent, only one marked statement on screen.
- At 390 it reads as a small striped square. With nothing visibly matching it, it is closer to an icon there.
- It sits within the first line's row band (y about 466..496, inside the first baseline's height), so it adds no baseline. Rows are unchanged from round 4:
  - shot 26: 2 items on frames 0..29, 3 from frame 30, 5 from frame 46;
  - shot 27: 3 items throughout;
  - never above five; two R7(b) statements, each on one leader. R7(b) frames still need the person's real-time viewing.

## 3. R26-r4-02 (hierarchy)
- CLOSED.
- The stepped statement now measures exactly the credit lines' ink (173,184,199), 10.47:1, from frame 41 of 26 and on every frame of 27. The maker's 10.53:1 is the same within luminance-formula rounding.
- Statement B is 18.3:1 and the label 14.67:1, so the statement reads as secondary and no longer below the disclosure block. It stays visually separate from the credit block (gap, swatch, Sun glyph).
- Full strength on 26 is frames 0..27, 28 frames = 1.17 s. A colour transition runs frames 28..40, and the credit colour holds from frame 41. Total readable window across 26 and 27 is 132 frames = 5.5 s, enough for 8 words at about 2.5 words/s.

## 4. Nothing else moved
- rev4 -> rev5 differences are confined to x about 95..796, y about 224..568 on both shots. Plate and right side are pixel-identical to rev4.
- 26 -> 27 cut: MATCH. Tag, inset (caps and stub), swatch, statement A, statement B, clock and credit lines are pixel-identical between 26 f90 and 27 f0 (max difference 0 in each). The left-column differences are only the label and the Sun glyph with arrow, which end at the cut.
- Clearances (minimum distances):

  | Pair | Shot 26 | Shot 27 |
  |---|---|---|
  | Statement first line to plate limb | 30.2 px at f0 (29.8 px with plate floor at luma 1, faint ink included) | 74.8 px |
  | Clock to plate | 28.2 px at f0 | 64.7 px |
  | Sun glyph to statement A | 37.0 px | — |
  | Sun glyph to credit | 34.2 px | — |
  | Arrow to credit | 45.3 px | — |

  - All of these are at least 24 px. The first-line-to-limb figure is not at the 26..27 px the maker reports under this lane's floor.
  - Inside statement A's unit: swatch to text 15 px, and stub dot to text 18 px. These are spacing within one unit, not clearance breaches.
- Credits: all four PL-9/PL-10 lines are on every frame of both shots. Tag present throughout.
- Technical: ProRes 422 HQ, yuv422p10le, tv range, bt709 x3, 24 fps.
- Frames: 91 and 41, matching timing v5, with no repeated frames.
- Levels: Y 62..888 (10-bit), unchanged since rev3. Chroma 311..628 on 26 and 331..633 on 27.

## Findings
- R26-r5-01 Medium (frames 0..90) / R27-r5-01 Medium (frames 0..40): the key does not survive at 390 wide.
  - The caps' hatch is below resolution there (strokes about 1 px, caps about 2 px tall).
  - The caps are the same neutral near-white as the equator dashes.
  - The north cap cannot be identified as carrying the statement's label at phone size.
  - Smallest change, keeping the key method and geometry: give the cap hatch and the swatch one shared hue used nowhere else on screen. That rules out the near-white of the text and equator, the yellow of the Sun and label, and the blue-grey of the credits and limb. Keep the hue at least 3:1 against both the panel and the sphere, so the match carries on colour where the pattern cannot.

## Not assessed
Sound, narration sync, real-time reading comfort, and phone-size viewing by a person.
