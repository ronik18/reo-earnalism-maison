# Independent retest: batch g9, the laughing man's teeth over the whole shot (23 December 2026)

Reviewer did not make the clip. Decoded still frames and measurements only; **real time UNTESTED**, sound UNTESTED, the clip was not laid in a cut with its logo and caption.

Clip `THK-S23-3-laugh-teeth-v2`, sha256 `8aade2d5f840904ade30408d4b1a912d693ef6f1831f335a3b6d3a2920198923` (matches record), 2092477 bytes. H.264 High, yuv420p, 1920x1080, 24 fps, 114 decoded frames, 4.75 s, silent (colour range and space are not tagged, as recorded by ffprobe). Film frames 32235-32324 plus 12 head and 12 tail handles. Compared with the returned scene 23 context (sha256 begins `c4a678e7532ed47c`), film frames 32289-32324, and with batch g8's clip `bb844c9c`.

**Verdict: CURE WITH CONDITIONS** (finding R-1). It supersedes g8 once condition 1 is met.

| Check | Result |
|---|---|
| Teeth, 1080p | Mouth crop of all 114 frames viewed: one even, shaded off-grey upper band with the small notches of the drawing; no long corner tooth, no patch edge, no flicker seen. |
| Teeth, 390 px | Frames 32235, 32248, 32262, 32276, 32288, 32289, 32306, 32324: a natural open laugh; no fang reading. |
| Matched part, 32289-32324 | Same quality as g8. Mean difference from the cut outside logo and caption: g9 1.78-1.91 of 255 a frame, g8 1.75-1.91 (this reviewer's decode). Affine offset from the cut at 32289, 32297, 32306, 32315, 32324: at most 0.25 px at the frame's corners, 0.10 px at the face. g9 and g8 differ by 0.80-0.90; g9 is slightly crisper (the resampling the record describes), not visibly different. |
| Join, 32288 to 32289 | No jump. The fitted push per frame (at the half-width) is 0.582, 0.569, 0.561, 0.551 px on 32287-32290; neighbour-frame differences run on evenly. |
| Extrapolated part, 32235-32288 | One smooth ease: still at 32235, fastest near 32280 (0.62 px a frame), still again by 32324; no step in it. Largest change of mean luma between neighbouring frames in the clip 0.13. Full frames show nothing wrong. |
| Total push | 1.031 (the approved camera's zoom is 0.03). |

## Conditions

1. **Before laying, the receiver checks frames 32235-32288 against the real cut**: that the shot does begin at 32235, and that framing, push position and everything outside the mouth agree frame for frame (for example at 32235, 32248, 32262, 32276 and 32288). If the shot starts elsewhere or differs, do not slip or scale the clip: return the frames.
2. Lay the logo and the caption over it (nothing is burned in); trim 12 head and 12 tail.
3. The shot laid in the cut is then watched in real time, with sound.

## Cannot be verified here

- Frames 32235-32288 as the real cut has them: the context used starts at 32289 and no frame before it was compared. That they are smooth says nothing about whether they match.
- The cut point at 32235 (the timeline owner's statement; the fitted ease agrees with it but does not prove it).
- Real-time motion, sound, caption timing, and the joins to the neighbouring shots as laid.

Not part of this repair: the man's face across scene 23 (J4G-8). Asset-level verdict only; it accepts no cut.
