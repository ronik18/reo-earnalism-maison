# Independent re-check: shot 03 revision 2 (package D), 18 December 2026

Reviewer: the same independent reviewer as the first review of package D (`review-packageD-20261218.md`). I made
none of this material and fixed nothing. This is a clip verdict only and judges the tidied shot 03. Sound, sync by ear,
pacing and real-time playback are NOT ASSESSED; every judgement below is from still frames.

## Material

- New build: `composite-packageD-r2/shot-03.mov`, sha256 eef10ab439f5e4cedbf3adb5856d7babab44458dbd614cd81c1f445b46a121fd
  (verified). ProRes 422 HQ (apch), yuv422p10le, bt709 tv, 221 frames, which matches timing v5. Its manifest gives the
  same cue frames as the first build (5, 55, 78, 110, 145, 168, 179 with 'orbit' forced to 7.4583 s) and the same
  windows ((0,0) to (-4,6)).
- First build: `composite-packageD/shot-03.mov`, sha256 c355dcbe636c2252e9be978117319738ddd838d64708d051d45c9812b33c3489.

## 1. Frame-by-frame comparison of the two builds

I decoded both clips in full (10-bit Y) and compared every pair of frames. I counted a pixel as differing when it
moved by more than 16 10-bit code values.

- Frames 0-51 and 176-220 are bit-identical: the largest difference is 0 code values on all 96 of these frames.
- Frames 52-175 differ only inside x 1408-1785, y 73-319, the dial and the struck Sun with 'not the Sun'. There is no
  differing pixel anywhere else on any frame: the caption, tag, credit unit, the three 'left alone' labels, the dial
  label and the plate are all unchanged.
- Frames 52-136: x 1640-1739, y 220-319 (the dial). These are the new arc and head. From frame 78 to 136 the
  difference is a constant 547 pixels: the static change of arc and head shape.
- Frames 137-175: x 1408-1785, y 73-163 (the Sun icon and its label). The first build still shows them there, the new
  build no longer does.

Every difference is explained by the two declared changes. Nothing else moved.

## 2. R03-01: the struck Sun leaves with the dial

The struck Sun, 'not the Sun', the dial and 'turning against the stars' fade out together over frames 137-140. I
compared each region with the empty frame 220: largest RGB difference 168, 166 and 105 on frame 139; 69, 73 and 37 on
frame 140; at most 1 on frame 141; 0 from frame 142. So all four elements are gone from frame 141.

The exit completes before the 'gravity' cue (frame 145), as the dial's exit already did in the first build; it is not
'at' frame 145. 'gravity: left alone' begins at frame 142, so the struck Sun is never on screen beside a 'left alone'
label. Nothing is left behind (residue at most 1 code value), and nothing pops (a 4-frame fade, the same as the dial's).
**R03-01 is closed.**

## 3. R03-02: the dial arc and its head

- The arc is drawn at its full counter-clockwise extent, from about 12 o'clock down the left, along the bottom and up
  the right side. It fades in as a whole over frames 52-61. Its head is at the tip from the first visible frame and
  keeps the same place and direction on every frame 52-136.
- There is no head without a shaft, no turning head and no pop.
- The head now points up, along the tangent at the tip (about 3 o'clock), so it reads counter-clockwise. In the first
  build it pointed east and briefly clockwise. **R03-02 is closed for the dial.**
- Shot 03 has no straight arrows, so the straight-arrow part of the change (no drawing until the shaft is one head
  long, the head on the chord, fading in over a head length) cannot be tested here. R02-01 stays open until the
  rebuilt shot 02 is checked.

| Id | Severity | Frames / place | What a viewer sees | Smallest fix |
|---|---|---|---|---|
| R03r2-01 | Low | 52-58 (fade in) and 137-140 (fade out); head at about x 1715-1740, y 255-285 | While the dial is translucent, the end of the arc's shaft shows through the head as a brighter tongue inside the triangle, because head and shaft are each drawn at partial alpha and overlap. About 0.3 s in all, on a 62 px icon, at 20-80 per cent strength; probably not noticed at normal playback, but visible at 1:1. | Composite the dial (ring, disc, arc, head) as one layer and fade the layer, or clip the shaft at the head's base. |

## 4. Densest frame, clearances, 390 px, hand-over to shot 04

- Frames 176-220, including the densest frame 177, are bit-identical to the first build. The item count, clearances
  and 390 px legibility judged in the first review therefore stand unchanged. At frame 177: caption (two lines,
  exception b), 'gravity', 'the Moon', 'our orbit' (entering) and the unit make 5 items, 29 words with the tag. The
  unit clears the limb by 32 px horizontally and the left labels stand in the empty margin.
- The densest stretch of the first build (frames 168-175, with the Sun label still up) now holds one item fewer.
- On frames 52-140 the dial label's clearance is unchanged: the label's pixels are identical, and the maker gives 25.7 px.
- Hand-over: frame 220 is bit-identical to the first build's last frame. That frame's plate region matched shot 04's
  first frame with 0 difference (window (-4,6) on both sides). The carried caption, tag and unit are unchanged. There
  is no jump in the drift or in any overlay at the 03 to 04 cut.

## 5. Earlier findings on shot 03

| Finding | Status |
|---|---|
| R03-01 (struck Sun beside 'left alone') | Closed (section 2). |
| R03-02 (dial head clockwise, then not on the tangent) | Closed for the dial (section 3). The straight-arrow fix (R02-01) is untested here. |
| R03-03 (dial and dots tiny at 390 px) | Stands as ruled. Not worse: the dial's size, dots and Sun are unchanged, and the Sun is now up for less time (frames 108-140). |
| R03-04 (no visible push; 9.2 s still) | Stands as ruled. Not worse: the drift window and the plate are bit-identical. |

## Verdict

**Shot 03 revision 2: ACCEPT AS A CLIP** (replaces the first build). It has one new Low (R03r2-01) and no High or
Medium. The clip verdict accepts no shot or film; R03-03 and R03-04 remain on the real-time viewing list.

## Not assessed

Real-time playback (the fades of the dial and Sun, and R03r2-01 at normal speed); sound and sync; the straight-arrow
fix, which needs the rebuilt shot 02; 480 x 270 (unchanged frames as before).
