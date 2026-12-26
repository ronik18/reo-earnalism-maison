# Thakurda repair clips, batch g9: scene 23 shot 3, the laughing man's teeth over the whole shot (23 December 2026)

Status: PROPOSED. Made without a generator, GPU or paid call. The maker does not accept this clip.

Answers finding R-1 of `revised-context-review-20261223.md` for the whole shot, after the timeline owner's note that the shot starts at 32235 and not at 32289. Batch g8's clip is kept as it is.

1920x1080, 24 fps, silent, in the private store (index `production/audiovisual/thakurda/media/repair-assets-20261223g9/.media.json`, pushed and read back), with the painted still. Frames are cut-j film frames, both ends included; 12 handle frames at each end.

| Clip | sha256 | Bytes | Frames (slot) | Film time and frames | Replaces |
|---|---|---|---|---|---|
| `THK-S23-3-laugh-teeth-v2` | `8aade2d5f840904ade30408d4b1a912d693ef6f1831f335a3b6d3a2920198923` | 2092477 | 114 (90) | 22:23.125-22:26.875, 32235-32324 | THK-S23-3-laugh-teeth-v1 bb844c9c of batch g8, which covers 32289 to 32324 only and is kept; in the cut, scene 23 shot 3, film frames 32235 to 32324 |

## What is matched and what is extrapolated

- MATCHED AGAINST REAL CUT FRAMES: film frames 32289 to 32324 (36 frames), each compared with the cut's own frame.
- NOT SEEN, EXTRAPOLATED: film frames 32235 to 32288 (54 frames). No file returned to this workstream shows a frame before 32289: of the five files in the receipt folder the scene 23 pictures start at 32289, 32300, 32500, 32599 (six single frames) and 32715; the rest is scene 20. The cut at 32235 is the timeline owner's statement (pull request 136); it was not seen here.
- What the 54 frames rest on: (1) the film's own renderer and the shot's approved camera (a flat glide, zoom 0.03, ease both), which make the push a known curve with one unknown, when it runs; (2) the 36 real frames, on which that curve was fitted: at 32289 the push is 0.7074 of the way through by measurement (the model has 0.7058), and the model lies within 0.115 still px of all 36 fitted widths, which puts the start of the ease 54 frames before 32289, at 32235; (3) the timeline owner's cut at that same frame; (4) the approved scene plan, where shot 3 runs 7.690 to 11.465 s, which is 3.775 s or 90.6 frames. Eases of 90 to 92 frames fit the 36 frames about as well; they would move the unseen frames by at most 0.474 px at the frame's edge.

## Findings

| Finding | Disposition | What |
|---|---|---|
| R-1 | FIXED by maker over 32235 to 32324; UNTESTED by review | The same repaint as batch g8 over the whole shot. 32289 to 32324 is matched against real cut frames; 32235 to 32288 is extrapolated and was not seen. |

## Lay, conditions and what remains

- Source: `production/audiovisual/thakurda/stills/stills-42efe319-c2of2/f01s023-3--c3.png` (`372f4bbf460b8be453c4ea84227983b34acfd18b3d593070ae9f25b111f6fdea`); the picked still with the two long corner teeth painted out (still f01s023-3-teeth-even, the same as batch g8's). Measured on: the revised scene 23 context returned by the timeline owner (private; member sha256 begins c4a678e7532ed47c; film frames 32289 to 33260).
- Burned in: Nothing is burned in: no logo, no caption. The timeline lays both over this clip, as over batch g8's.
- Handles: 12 head frames (32223 to 32234) hold the shot's first picture: the ease starts from rest there, and those frames belong to the shot before in the film. 12 tail frames hold the last picture. Neither is in the cut.
- Caption seen in the cut on 32289 to 32320 (earlier frames not seen): এবং সেখানে হাসির উচ্ছ্বাস উন্মুক্ত করিয়া দিয়া
- Lay: Trim 12 head, 12 tail. Hard cut in at 32235 and out to shot 4 at 32325. Do not retime, scale or move: the clip already carries the shot's push and its end hold. Lay the logo and the caption over it. If the shot's first frame in the timeline is not 32235, do not slip the clip: say so, and the timing is fitted again.
- Not seen laid in the cut, with sound or captions, or in real time: UNTESTED there. The frame before the cut (32234) and the first 54 frames of the shot as the cut has them were not seen.
- Remains:
  - The paint is batch g8's, unchanged (same painted still, d4eacf82): only the two long corner teeth are painted out; 2123 pixels of the still change by more than 2 of 255, all inside the mouth box. Every one of the 114 frames was built twice, from the still and from its repaint, and the two differ only round the mouth (at most 7080 pixels a frame); the builder refuses to write otherwise.
  - Seen frames: where the long teeth were, the cut has 1928 to 1976 light pixels a frame and the clip none. Outside the mouth, logo and caption the clip differs from the cut by 1.543 to 1.673 of 255 a frame (mean); the cut is 0.591 to 0.956 lower; 196 to 838 pixels a frame differ by more than 24, on thin ink lines.
  - Unseen frames and handles: no light pixel is left where the long teeth were in any of the 66 frames before 32289 (against the same frames built from the unpainted still, since there is no cut frame to compare).
  - The still is now resampled as the film's renderer does it (covered with Lanczos, then scaled about the centre, cubic), not in one step as batch g8 did. Edge width 2.07 px at 32324 against the cut's 2.16.
  - Motion: step between neighbouring frames at 32289, 32306 and 32323: cut [0.64, 0.332, 0.014], clip [0.629, 0.323, 0.014]. The largest step in the clip is 0.738, at 32276, in the unseen part: the push is at its fastest about the middle of the shot.
  - No level change is applied, as in batch g8. The teeth remain a plain band; no single tooth is drawn. The young man's changing face across the scene (J4G-8) is not answered here.

## Measured

The decoded clip against the cut's 36 frames, frame by frame; the unseen frames against the same frames built from the unpainted still; the timing against the affine fits of the still to the 36 cut frames made for batch g8.

- Decoded 114 frames, as declared; largest luma step between frames 0.097.
- Other timings that fit the seen frames, and how far each would move the picture at the frame's edge (px): ease of 90 frames, 54 before 32289: unseen 0.331, seen 0.33; ease of 90 frames, 55 before 32289: unseen 0.334, seen 0.206; ease of 91 frames, 55 before 32289: unseen 0.173, seen 0.169; ease of 92 frames, 56 before 32289: unseen 0.474, seen 0.096.

## Derived still (private store, same index; rebuilt by `make.py stills`)

| File | sha256 |
|---|---|
| `media/repair-assets-20261223g9/f01s023-3-teeth-even.png` | `d4eacf825a1a0427d29b8b093c52bcafa9291e5001ef1755e96f4f0927f41ea7` |

## Method

Builder repair-assets-20261223g9/make.py: batch g8's painter (imported, unchanged) and the film's renderer functions (eav/glide.py: cover, overscan, warp_maps, the ease). It stops before writing if the paint changes anything outside the mouth box or if any frame differs from its unpainted twin outside the mouth; its check stops on a wrong clip digest or frame count. Offline tests of these refusals: test_make.py, 15 passed. 1920x1080, 24 fps, libx264 crf 15, silent. The cut's frames were read only to measure and compare.

## Open

- The timeline owner to confirm the cut at 32235 against the timeline, or return frames 32235 to 32288 so the unseen part can be matched.
- Independent retest of the clip, and of the shot laid in the cut in real time.
- J4G-8 is not answered here.
