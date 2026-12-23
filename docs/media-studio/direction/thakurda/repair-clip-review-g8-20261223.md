# Independent retest: batch g8, the laughing man's teeth (23 December 2026)

Reviewer did not make the clip. Still frames and measurements only; **real time UNTESTED**, sound UNTESTED, the clip was not laid in a cut with its logo and caption.

Clip `THK-S23-3-laugh-teeth-v1`, sha256 `bb844c9c925ff04b189e8fc0b7c95399c03b81a6a35bdadcbba4a640a98c5f90` (matches record and index). H.264 High, yuv420p, 1920x1080, 24 fps, 60 frames, 2.5 s, silent. Compared with the returned scene 23 context (sha256 begins `c4a678e7532ed47c`), film frames 32289-32324 against clip frames 13-48.

**Verdict: CURE** (finding R-1).

| Check | Result |
|---|---|
| Teeth, 1080p (32289, 32305, 32324) | Both long pointed corner teeth gone. The upper teeth are one even, shaded off-grey band with the cut's own small notches; reads as ordinary teeth in this flat style, not a white bar. No patch edge seen, also with the mouth's darks brightened 7x (32301). |
| Teeth, 390 px (32305) | Natural open laugh; no fang reading. |
| Outside the mouth | Masking logo glow, caption and mouth box: mean difference 1.50-1.65 of 255 a frame; 19-90 pixels a frame (of about 1.6 million) differ by more than 24, none forming a 3x3 block. Face, hair, shirt and wall unchanged to the eye. |
| Level | Clip minus cut about +0.2 to +1.0 of 255 by channel outside the mouth; not visible in stills. |
| Alignment | Estimated offset at door frame, ear and hair: at most 0.34 px. No push applied by the reviewer. |
| Motion | Neighbour-frame step, clip against cut: 0.52/0.57 at 32289, 0.32/0.29 at 32305, 0.04/0.02 at 32319, 0.01/0.01 at 32323. Same push and hold. No jump found. |
| Ends | Against the cut frame: 1.52 of 255 at 32289, 1.65 at 32324 (masked as above). Both ends are hard cuts in the film; 32325 (shot 4) is seen, 32288 is not in the context (UNTESTED). |
| Head handles | Frames 1-12 continue the push backwards smoothly (steps 0.51-0.73); stills show nothing wrong. They are extrapolated and lie outside the slot. |

Remaining, not part of this repair: the man's face across scene 23 (J4G-8). Logo and caption must be laid by the timeline. Asset-level verdict only; it accepts no cut.
