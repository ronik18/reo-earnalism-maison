# Thakurda repair clips, batch g7: shot 6's wide, the far arm joined (23 December 2026)

Status: PROPOSED. Made without a generator, GPU or paid call. The maker does not accept this clip.

Answers the retest of batch g6 (`repair-clip-review-g6-20261223.md`, P-01). The clip was not seen laid in a cut, with sound, with captions or in real time. The maker looked at decoded frames only.

1920x1080, 24 fps, silent, in the private store (index `production/audiovisual/thakurda/media/repair-assets-20261223g7/.media.json`, pushed and read back), with two derived stills. Frames are cut-j film frames, both ends included; 12 handle frames at each end.

| Clip | sha256 | Bytes | Frames (slot) | Film time and frames | Replaces |
|---|---|---|---|---|---|
| `THK-F5-S6-kusum-wide-v3` | `e32a1ef694eb7123f44a576e233dc6e14dca26490a24eff271194adbf9bf68e4` | 1401922 | 112 (88) | 22:34.625-22:38.292, 32511-32598 | THK-F5-S6-kusum-wide-v2 a9b419f0 (rejected, withdrawn); in the cut, scene 23 shot 6, film frames 32511 to 32598 |

Lay as one set: S4-wide-v2 (ae509bc1) and S5a-wide-v2 (7b5c0dfd) of batch g6, S5b-detail-v2 (fd1684da) of batch g5, S6-wide-v3, then S7-v5 and the rest as batch g5's record says. S6-wide-v2 (a9b419f0) is withdrawn.

## Findings

| Finding | Disposition | What |
|---|---|---|
| P-01 | FIXED by maker, UNTESTED by review | Elbow and upper arm drawn; the forearm stays joined through the whole rise and the tail handle. |
| P-02, P-03, P-04 | OPEN, left as they were (not safe in one clip of three) | Plain body, short near arm and mitten hand, feet. |
| N-04, N-06 | OPEN, not in this batch | The detail's wall and bangle; the day window. |

## Lay, conditions and what remains

- Source: `stills/stills-ed96d9b7-c4of4/f01s023-4--c1.png` (`50a77cd4b4157393c5af3038645f6fabb43b27c1b759bc7d875e7779691eac0f`); batch g6's drawing with the far upper arm added; stills f01s023-6-face-down-covered-arm-joined-rising-half and -rising
- Words: আমাকে হঠাৎ ঘরে প্রবেশ করিয়া হাসিতে দেখিয়া সে
- Lay: Trim 12 head, 12 tail. Hard cut in from S5b-detail-v2 at 32511; hard cut out to S7-v5 at 32599. Do not retime or slip: it is the same shot as the other two wides.
- Conditions: Lay as one set: S4-wide-v2 (ae509bc1) and S5a-wide-v2 (7b5c0dfd) of batch g6, S5b-detail-v2 (fd1684da) of batch g5, S6-wide-v3, then S7-v5 and the rest as batch g5's record says. S6-wide-v2 (a9b419f0) is withdrawn. P-02, P-03 and P-04 of the retest stand as conditions on all three wides. Not seen laid in the cut, with sound or captions, or in real time: UNTESTED there.
- Remains:
  - One thing is added to batch g6's drawing: her far arm's upper arm, from the elbow on the mat to her far shoulder. While her face lies on that arm it is wholly under her head and neck: the pictures given to the encoder before the rise (film frames up to 32573) are batch g6's own, checked at four states of the sob with no pixel different. In the decoded clip 61 of those 75 frames are identical to S6-wide-v2 and the rest, from clip frame 61, differ only through the encoder (largest mean difference 0.1493 of 255).
  - During the rise (film frames 32574 to 32598, and the tail handle to 32610) the forearm, the elbow and the upper arm are one arm running up under her head into her shoulder. Along the upper arm's path, 12 samples a frame: S6-wide-v2 showed bed cloth there in frames 32589 to 32610 (up to 12 of 12 samples); S6-wide-v3 shows none in any of the 37 frames, and skin in all 12 samples at 32598. The maker also looked at every one of those 37 frames, enlarged.
  - At the last slot frame 1203 pixels differ from S6-wide-v2 by more than 12 of 255, 1187 of them in the far arm's part of the picture.
  - The elbow keeps the forearm's rounded corner below the upper arm, as a small knob. The upper arm is short (the shoulder is under her neck) and bare: the sleeve would lie where the hair covers it. The arm reads as lying flat and bending up into the head's shadow; it has no modelling beyond one shade.
  - Not changed, because the three wides are one drawing and only shot 6 was to be made again: the near arm's length and its hand's fingers (P-03), the plain body (P-02), the feet (P-04). Changing them here alone would break the match with S4-wide-v2 and S5a-wide-v2. They stay conditions on all three wides; curing them means building the three again from one drawing.
  - Cover, level back, face down and the sob are batch g6's, unchanged; the rise itself is unchanged (7 degrees by frame 32602). Step of mean luma: -0.9 from the detail, -8.8 into S7-v5. Edge width 1.84 to 1.91 px.

## Measured

Decoded from the clips, against S6-wide-v2 frame by frame; samples along the upper arm's path are taken from the builder's own geometry and classed by colour as skin, bed cloth or covered.

- Decoded 112 frames, no repeated frame; largest luma step between frames 0.068.
- Bed cloth along the upper arm's path: S6-wide-v2 in film frames 32589 to 32610; S6-wide-v3 in none of 32574 to 32610.

## Derived stills (private store, same index; rebuilt by `make.py stills`)

| File | sha256 |
|---|---|
| `media/repair-assets-20261223g7/f01s023-6-face-down-covered-arm-joined-rising-half.png` | `58a399ae09c98329606d4cde41594e9a8eafa83ef62da180549005b50296a963` |
| `media/repair-assets-20261223g7/f01s023-6-face-down-covered-arm-joined-rising.png` | `7dc063c159c0dd5544ba9f41b8defa6387e98e2e85c71ee2aca08918b37826a7` |

## Method

Builder repair-assets-20261223g7/make.py on top of batch g6's, which is not changed: batch g6's figure is drawn with a pen that puts the upper arm in under the forearm and takes the forearm's ink out where the two overlap. Room, camera, sob clock, rise and grade are batch g5's and g6's. 1920x1080, 24 fps, libx264 crf 15, silent.

## Open

- Independent retest of S6-wide-v3, every frame from 32574 to 32610, and of the set in real time.
- P-02 to P-04, N-04, N-06.
- Shot 4's frames in the cut are still unseen.
