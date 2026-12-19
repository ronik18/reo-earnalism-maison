# Round-5 delta re-check: shots 54 and 08 (package C, group B)

Reviewer B, 19 December 2026. Both shots were already accepted as clips in round 4. This check decides only whether the round-5 build replaces the round-4 build. The maker's figures were treated as claims; every number below comes from my own decode of both builds. No threshold was lowered. A clip verdict accepts no shot and no film.

## Verdicts

| Shot | Round 5 clip | Verdict |
|---|---|---|
| 54 | `composite-packageC-r5/shot-54.mov`, sha256 f6bbf56b998c8557f59afeda46623e0f71cf31e1861723dd605a655d6f825beb, 358 frames | **ACCEPT THE DELTA** (round 5 replaces round 4) |
| 08 | `composite-packageC-r5/shot-08.mov`, sha256 c3a7673eed0e01062749383dd64a3264b958b1bdabf0a7b71b78e6d68ed9c8ca, 234 frames | **ACCEPT THE DELTA** (round 5 replaces round 4) |

- Both hashes match.
- Both streams are ProRes 422 HQ, yuv422p10le, tv range, bt709 primaries, transfer and matrix, 24/1 fps; frame counts are 358 and 234.

## Method

- I decoded every frame of both builds of each shot side by side as 10-bit YUV and compared them frame by frame, without writing frames to disk.
- A sample counts as differing if Y, U or V changes by more than 1 code value.
- For each frame I recorded the box around the differing pixels, and the largest difference outside the maker's declared region.
- I then measured, through time on the round-5 clip:
  - in shot 54, the three layer arrows' shaft thickness, the card's bottom edge and the credit's top;
  - in shot 08, the label's place and fade.

## Shot 54

- **D54-1 (delta confined): VERIFIED, with one small correction to the maker's claim.**
  - 337 of 358 frames differ. All of them start at or after frame 21, when the card enters.
  - The union of the differing boxes is x 1229 to 1812, y 672 to 745. This is inside the declared x 1225 to 1815, y 675 to 760, except 3 rows at y 672 to 674 (the round-4 card bottom fading in at about y 700, measured on frame 21 onward). The rows are inside the card's own column, and I treat this as within the claim's intent.
  - Outside the declared region the largest difference is 2 code values, not the claimed 1. That is encoder noise and invisible.
  - Frames 0 to 20 are identical.
- **D54-2 (R54-07 core arrow): FIXED. The timing is checked on the clip, against the word frames of timing v5:**
  - Around the first 'would' (word frame 85, 3.54 s) the layer arrows are not on screen. Frames 80 to 100 match round 4, and nothing in the arrows region changes there.
  - The arrows arrive on 'spin' as in round 4.
  - The stress order is unchanged from round 4:

    | Arrow | Starts thickening | Full 15 px | Spoken word |
    |---|---|---|---|
    | air | frame 269 | frame 274 | 'air' at frame 270 |
    | sea | frame 284 | frame 290 | 'sea' at frame 286 |
    | core | frame 296 | frame 301 | 'core' at frame 297 |

  - The core holds 15 px through frame 311.
  - It eases back over frames 312 to 318 (14, 13, 12, 11, 11, 10, 9 px), on the second 'would' (word frame 313, 13.04 s).
  - From frame 318 all three arrows are 9 px.
  - The white return arrow and 'back to the rock' arrive on frames 317 to 322, so the panel no longer reads as 'the core gives spin back'.
  - Behaviour through time is correct: no step, no early ease, no one-frame pop in the region.
- **D54-3 (R54-08 card and credit): FIXED.**
  - The card's bottom border is now at y 729 to 730 on every frame from 21 onward. It fades in with the card over frames 21 to 29, as before.
  - The credit's ink top is y 755 on every frame, so the clearance is 25 px (at least 24). It was 10 px.
  - The layer arrows end at y 704, so they keep 25 px of padding inside the card.
  - At 390 wide the card and the credit now read as separate. The credit no longer reads as the card's caption.
- **R54-06 and R54-09:** unchanged, as ruled.

## Shot 08

- **D08-1 (delta confined): VERIFIED.**
  - 194 frames differ, from frame 40 (the label's fade-in) to the end.
  - The union of the differing boxes is x 1326 to 1712, y 675 to 727, inside the declared x 1320 to 1730, y 660 to 740.
  - Outside that region the largest difference is 0.
  - The label's fade is identical in time in both builds, measured as peak luma in its own box:

    | Frame | 40 | 42 | 44 | 46 | 48 | 50 |
    |---|---|---|---|---|---|---|
    | Peak luma | 2 | 37 | 102 | 175 | 229 | 240 |

  - Only its place changed.
- **D08-2 (R08-04 clearance): FIXED.**
  - 'cosine of latitude' ink spans y 688 to 723 (baseline about 724).
  - It is 26 px below the 'equator … pole 0' row (ink bottom y 662; the maker says 27) and 32 px above the credit's ink top (y 755; the maker says 31). Both are at least 24.
  - Rows are unchanged, at most five.
- **D08-3 (R08-04 reading): PARTLY FIXED, Low, open, optional.**
  - At its new place, at both 1920 and 390, the label still sits centred under the axis row. It still reads as the x axis's name, though the axis is latitude and the cosine is the curve.
  - The larger gap makes it read slightly more as a separate caption than in round 4, but the reading is not removed.
  - I agree that the string does not fit on one row inside the plot: the free area above and right of the curve is about 130 px wide, and the label is about 383 px.
  - If the principal wants the reading removed, the smallest option without a string change is to set it as the chart's title above the plot. One possible placement: right-aligned at x 1800 with baseline about y 165. Its ink would end about 30 px above '1,674 km/h' (ink top y 195), and rows stay at five. That needs its own clearance check against the tag and the globe.
  - Accepting the delta is still right: it fixes the clearance and changes nothing else.

## Not assessed

- Sound, narration and music.
- Sync against the mixed audio: cue timing was checked only against the timing v5 word table.
- Real-time viewing by a person, on a display or a phone.
- Platform overlays.
- Anything outside the delta, which was accepted in round 4 and is unchanged here (outside differences at most 2 code values in 54 and 0 in 08).
- The maker's proof images, which I did not need: I compared the clips directly.

Neither verdict accepts a shot or the film.
