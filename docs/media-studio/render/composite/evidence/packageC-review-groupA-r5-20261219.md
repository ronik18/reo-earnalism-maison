# Independent re-check: package C round 5, group A (shot 16 in full, shot 19 as a delta)

Reviewer A, 19 December 2026. I made every measurement below on decoded frames of the stored clips, and treated the maker's proofs and figures as claims. A clip verdict does not accept the shot or the film, and it is not a rights clearance.

## Verdicts

| shot | clip | verdict |
|---|---|---|
| 16 | f5375317...7ca1, 362 frames | **ACCEPT AS CLIP**, with one Low (R5-16-01) |
| 19 | b3b5b5f8...cc3e, 279 frames | **ACCEPT THE DELTA** (R4-19-01 resolved) |

**Inputs:**
- Both clip hashes match their manifests. The specs on disk match the manifests' spec hashes: shot-16 18c17076..., shot-19 8cd9d6a3....
- **R5-REC-01 (Low, records):** both manifests record the build code `pkgc.py` as 9d94b244..., but the working-tree file now hashes ffa3c702.... The code that built these two clips is not the file on disk, so keep or commit that revision with the ruling.
- **Shot 18:** the accepted build used for the 18 to 19 comparison is composite-proofs-fix4/shot-18.mov a20e87c7...836e. It is named in the shot board (READY-ACCEPTED, colour tagged in the file), not in `source-rulings.json`, which has no entry for shot 18.

**Both clips, all frames:**
- **Format:** ProRes 422 HQ, 1920x1080, 10-bit 4:2:2, tv range, bt709, 24 fps.
- **Repeated frames:** none.
- **Levels:**
  - shot 16: Y 62 to 888, C 371 to 636
  - shot 19: Y 62 to 900, C 304 to 705
  - nothing outside 20 to 984
- **Pops:** no isolated one-frame pop. In shot 19 the only frames flagged are 170 to 172, where the arrows grow: smooth motion, unchanged from round 4.

## Shot 16

### The question: does the caption now belong to the inset, not the credit?

**Yes.** I judged it on frames 30, 36, 100, 210, 319, 320, 326 and 361, at 1920 and in a 390 px preview.

Measured rows (ink):

| item | y | x |
|---|---|---|
| inset outline | 124 to 502 | 1366 to 1805 |
| 'about 21 km' (frames 320 to 361) | 526 to 562 | 1520 to 1800 |
| caption | 602 to 642 | 1347 to 1820 |
| rule (2 px, peak luma 90) | 689 to 690 | 1487 to 1820 |
| credit | 708 to 903 | 1490 to 1818 |

| gap | size |
|---|---|
| inset to caption (frames 30 to 319) | 100 px |
| 'about 21 km' to caption | 40 px |
| caption to rule | 47 px |
| rule to credit | 18 px |
| caption to credit | 66 px (round 4: 36) |

**What separates them:**
- **The rule.** It sits 18 px above the credit and 47 px below the caption, so it belongs to the credit. It is as wide as the credit's longest line, not the caption, so it closes the credit as its own block. The caption and credit can no longer be read as one continuous paragraph, at 1920 or at 390 px, where the rule is faint but visible.
- **The caption's shape.** It is centred on the inset's axis and nearly the inset's own width: 1347 to 1820 against the outline's 1366 to 1805. Under a centred ellipse this reads as the ellipse's caption. The credit below is a narrower right-aligned block behind its rule.
- **The right edges** (1820 against 1818) still line up, but the rule breaks that alignment.

**Before 'about 21 km' (frames 30 to 319):** the 100 px empty stretch is the weakest moment. The caption floats a little low under the inset. But with the rule between it and the credit, it no longer reads as the credit's header. A header would sit nearer its rule than 47 px, and would be no wider than its block.

**From frame 320:** 'about 21 km' fills the space, and caption and inset read as one group.

The coordinator's "twice the gap" target is not met for frames 30 to 319 (66 px against 100 px). On the picture, the rule does that separating work.

- **R5-16-01 (Low, frames 30 to 319): the caption sits 100 px under the inset with nothing between.**
  - Optional single change: keep the caption's place for the whole shot, but put it 24 to 30 px under the inset's outline (ink top about 530).
  - Then 'about 21 km' would sit beside the bulge, left of the leader, inside the inset's lower right, instead of under it.
  - Not required for acceptance.
- **Rule timing (no finding):** the rule fades in with the caption, frame 30 faint, full by frame 36. So frames 0 to 29 show the credit without its rule. That is invisible as an event, and it keeps the 15 to 16 hand-over exact.

### Re-verifications

- **Frame 0:** identical to round 4 over the whole frame (difference 0 at every pixel).
- **Hand-over from shot 15:** against the accepted variant's last frame (composite-packageC-r4, frame 168):
  - The credit is identical: difference 0 over x 1450 to 1840, y 690 to 920.
  - The globe differs by at most 4 (8-bit), which is dither.
  - Only shot 15's own dial and 'depends on how slowly' leave (x 1393 to 1727, y 213 to 554).
- **Credit:** text, size, colour and place unchanged. Bottom ink at y 903, inside the 905 title-safe limit.
- **Clearance to the visible planet** (text's own glow excluded), at luma 6 / 10 / 20 (8-bit):

  | frame | luma 6 | luma 10 | luma 20 |
  |---|---|---|---|
  | 30 | 32 px | 44 px | 80 px |
  | 36 | 34 px | | |
  | 100 | 48 px | | |
  | 361 | 106 px | | |

  The worst point is the caption's left end. Text to text is 40 px or more. Nothing is under 24 px.
- **Rows:** 5 at most ('6,357 km', '6,378 km', 'about 21 km', the caption, the credit). The rule is not a text row.
- **R16-03: fixed.** At frame 361:
  - The equatorial line is rows 314 to 317 at x 1700.
  - The leader's column (x 1783 to 1787) is bright from row 311 down, so the leader's dot is on the line, inside the bulge band.
- **Inset labels after the 7 per cent shrink:** label sizes are unchanged against round 4.
  - '6,357 km': ink 211 x 44 px in both rounds.
  - 'about 21 km': 280 x 36 px in both rounds.
  - '6,378 km': still clear inside the ellipse.
  - Only the ellipse got smaller. The labels read at 390 px (digits about 7 px).
- **Contrast** on black: credit and caption grey 10.1:1, white labels about 16.8:1.
- **Cues:** unchanged from round 4, on their words in timing v5 ('perfect' 1.247 s to 'twenty-one' 13.33 s).

## Shot 19 (delta)

- **Nothing outside the dial moved.** I compared all 279 frames of rounds 5 and 4 on the raw Y, U and V planes. Outside x 1470 to 1650, y 30 to 160 the difference is 0 at every sample of every frame. Inside the box, the largest per-frame difference is 170 to 172.
- **Lit-arc colour at the cut** (lit-arc pixels selected the same way in each frame):

  | frame | lit arc mean |
  |---|---|
  | shot 18, last frame (287) | (138, 243, 250) |
  | round 5, frames 0 to 13 | (130, 236, 243) |
  | round 5, frames 40 to 278 | (131, 236, 243) |
  | round 4, frame 0 (for comparison) | (96, 184, 238) |

  Round 5 is within about 7 levels of shot 18, against about 59 levels on red in round 4. On shot 18's own arc pixels: round 5 (123, 226, 233), round 4 (90, 176, 228). The cyan-to-blue step is gone.
- **Smaller differences left in the dial (no finding):**
  - The grey track is 1 px lower and 1 px further left than in shot 18 (top of the track rows 58 to 62 against 57 to 61).
  - The needle is a little warmer and dimmer: (238, 240, 232) against 18's (247, 247, 246), hub (243, 239, 231) against (255, 255, 255).
  - The glow's shape differs slightly.

  These keep 1,181 pixels above 20 in the dial box at the cut, about as many as round 4 (1,154), but they are edge and tint differences. At playback speed they do not read as a step, at 1920 or at 390 px.
- **Needle readings:** unchanged from round 4: 0.18 at frame 0, full at 'faster', 0.156 from frame 40.

## Not assessed

- sound
- narration sync by ear
- pacing
- real-time viewing by a person (motion judged from frame sequences, stills and per-frame statistics)
- the platform encode (R15-01 stays open at Low)
- a calibrated display
- the plates' flattening
- shot 16 to 17 (unchanged: X-01, X-02)
- the maker's encode figures (not re-derived)
- rights

None of this accepts a shot or the film.
