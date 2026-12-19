# Independent visual review: shots 26 and 27, round 6 (composite-packageB-rev6)

Clips (decoded here; maker figures tested, not relied on):
- production/audiovisual/earth-stops/media/composite-packageB-rev6/shot-26.mov sha256 a6abef7bcbfb8b5fdd41f198a71cc26c2abe0b8d550a3cc6b4e1ef030b252812 (hash matches, 91 frames)
- production/audiovisual/earth-stops/media/composite-packageB-rev6/shot-27.mov sha256 c994938092fad829af0c5e662cc8783755cf862f35c6fe36502aeed27ec287ee (hash matches, 41 frames)

Method:
- Decode: bt709/tv to full-range RGB with accurate rounding.
- Comparison: frame by frame against rev5, with exact and dilated difference extents.
- Colour: pixel colours at 1920 and at a 390-wide Lanczos downscale; WCAG-style contrast.
- Colour vision: protan and deutan simulation (Machado 2009, severity 1.0, linear RGB) with CIE76 differences.
- Technical: signalstats and framemd5.
- Cuts: decoded frames at 25->26, 26->27 and 27->28.

A clip verdict accepts no shot, film or reference row.

## Verdicts
- Shot 26: ACCEPT AS CLIP.
- Shot 27: ACCEPT AS CLIP.

## 1. R26-r5-01 / R27-r5-01 (north cap not identifiable at 390): CLOSED

**Colour at 1920.** The caps and swatch are solid mint, with interior median (40,214,160) in all three. The swatch is 24 x 30 px at x 100..123, y 467..496 and has a grey keyline. The caps are 76 x 9 px at x 195..270, y 227..235 and y 418..426.

**Contrast at 1920.**

| Cap colour against | Contrast |
|---|---|
| Panel (23,30,41) | 8.94:1 |
| Sphere fill beside the caps (about 70,84,100) | 4.13 and 4.21:1 |

The maker's 3.5:1 against the sphere is conservative; I measure 4.1–4.2:1.

**Colour at 390 wide.** These are mean colours of the mint pixels in each region.

| Element | Colour at 390 |
|---|---|
| North cap | (56,186,148) |
| South cap | (46,183,143) |
| Swatch | (50,206,161) |
| Equator dashes | (188,190,190) |
| Sphere edge (peak) | (110,122,141) |

**CIE76 differences at 390, normal vision.** Cap to swatch is 9.2. Cap to equator is 45.5 and 47.1. Cap to sphere edge is 51.9.

**Looking at it at 390:** both caps show as two mint bars, plainly the same colour as the mint swatch and unlike the white dashes and grey rim. The statement reads as the label of both caps. On a phone, the contract's "both caps carry the label" holds at the 390-wide view.

## 2. Reading of the swatch; attention

**It reads as a key.**
- At 1920 it is a keyline-bounded colour block at the head of the first line, with a hanging indent. It matches the caps exactly, so it reads as a legend key, not a bullet.
- At 390 it is a small mint block. Because the caps visibly match it, the key reading wins over a status-light reading.

**It adds no row.** It sits inside the first line's band. Row counts are as in round 5 and never exceed five.

**Attention and colour clash.**
- The mint is saturated but small in area, about 1,400 px at 1920 across the three marks. The yellow label and the Sun glyph remain the stronger accents.
- No mint pixel occurs right of x 900. The plate's vegetation is muted olive and brown, far from the mint, and the marks stay in the left column. I see no clash.

## 3. Anything else changed

**Against rev5.** The only differences are three regions, on every frame of both shots:

| Region | Exact difference extent |
|---|---|
| North cap | x 189..286, y 224..239 |
| South cap | x 189..285, y 416..431 |
| Swatch | x 96..127, y 464..503 |

Overall extent is x 96..286, y 224..503, with 2,598–2,620 px differing per frame. The extents are a few pixels wider than the maker's stated boxes; that is edge anti-aliasing and 4:2:2 chroma spill around the same marks, not another element. Everything else is pixel-identical to rev5. Statement ink, rows, clearances, credits and tag are therefore unchanged from round 5:
- Statement first line to plate limb: 30.2 px at 26 f0.
- All four credit lines present on every frame.

**26 -> 27 cut: MATCH.** These elements are pixel-identical between 26 f90 and 27 f0, max difference 0 in each: tag, inset with caps and stub, swatch, statement A, statement B, clock, credits.

**25 -> 26 cut** (25 from diagram-clips-fix1/shot-25-finished.mp4, last frame). This is a designed scene change: the "Today" diagram gives way to the "Case 3" composite. There is no continuing element to match.

**27 -> 28 cut** (28 from diagram-clips-rollout2/shot-28-finished.mp4, first frame). The tag text keeps its position: ink starts at (139,85) in both. The tag panel's fill shifts with the background: 27 is black (0,0,0) and 28 is navy (6,12,22), giving a max difference of 50 and a mean of 3.9 in the tag box. This is the already-ruled navy-to-black step, no worse, so I do not re-raise it. Statements, inset, clock and credits end at that cut by design.

**Technical.**
- Format: ProRes 422 HQ, yuv422p10le, tv range, bt709 x3, 24 fps.
- Frames: 91 and 41, matching timing v5, with no repeated frames.
- Levels: Y 62..888, unchanged since rev3. Chroma now spans 214..633; the lower minimum comes from the mint and is inside legal range.

## 4. Colour-vision simulation at 390 (my own; CIE76)

| Pair | Protan | Deutan |
|---|---|---|
| North cap to swatch | 7.4 | 6.5 |
| South cap to swatch | 8.2 | 7.6 |
| North cap to equator | 16.7 | 12.4 |
| South cap to equator | 18.1 | 13.9 |
| Swatch to equator | 18.5 | 9.2 |
| North cap to sphere edge | 32.9 | 24.1 |

Under both simulations the cap-to-swatch match stays the closest pair and cap-to-equator stays distinct, so the ordering holds. The separations at 390 are narrower than the maker's 20-or-more figure, which was measured on solid colours. Caps and equator also differ in shape and place (solid bars at the poles against a dashed line across the middle), which carries the distinction. See R26-r6-01.

## Findings
- **R26-r6-01 / R27-r6-01, Low, all frames.** Under a deutan simulation at 390 wide, cap-to-equator colour separation is 12–14 CIE76 and swatch-to-equator is 9.2. The match still works, carried by shape and position as well as colour. Recorded for the person's phone-size viewing list; not a send-back.

## Not assessed
- Sound, narration sync and real-time playback.
- Phone-size viewing by a person, including viewers with real colour-vision deficiency (simulation is not a substitute).
- Colour tagging and decoding of the neighbouring diagram clips: their H.264 files carry untagged colour and are outside this order; I decoded them as bt709/tv only to view the cuts.
