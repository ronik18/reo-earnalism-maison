# Thakurda repair clips, batch g8: scene 23 shot 3, the laughing man's teeth (23 December 2026)

Status: PROPOSED. Made without a generator, GPU or paid call. The maker does not accept this clip.

Answers the review of the revised contexts (`revised-context-review-20261223.md`, R-1). The clip was not seen laid in a cut, with sound, with captions or in real time. The maker looked at decoded frames only.

1920x1080, 24 fps, silent, in the private store (index `production/audiovisual/thakurda/media/repair-assets-20261223g8/.media.json`, pushed and read back), with the painted still. Frames are cut-j film frames, both ends included; 12 handle frames at each end.

| Clip | sha256 | Bytes | Frames (slot) | Film time and frames | Replaces |
|---|---|---|---|---|---|
| `THK-S23-3-laugh-teeth-v1` | `bb844c9c925ff04b189e8fc0b7c95399c03b81a6a35bdadcbba4a640a98c5f90` | 1304152 | 60 (36) | 22:25.375-22:26.875, 32289-32324 | in the cut, scene 23 shot 3, film frames 32289 to 32324 (an original picture, not an earlier repair) |

## Findings

| Finding | Disposition | What |
|---|---|---|
| R-1 | FIXED by maker, UNTESTED by review | The two long pointed corner teeth are painted out; the upper teeth are an even band. Nothing else in the picture changes. |

## Lay, conditions and what remains

- Source: `production/audiovisual/thakurda/stills/stills-42efe319-c2of2/f01s023-3--c3.png` (`372f4bbf460b8be453c4ea84227983b34acfd18b3d593070ae9f25b111f6fdea`); the picked still with the two long corner teeth painted out (still f01s023-3-teeth-even). Motion and comparison: the revised scene 23 context returned by the timeline owner (private; member sha256 begins c4a678e7532ed47c; film frames 32289 to 33260).
- Burned in: Nothing is burned in: no logo, no caption. The cut's own frames carry the small logo with the flag (with a soft glow behind it) and, on 32289 to 32320, a caption; the timeline lays both over this clip.
- Handles: The cut excerpt has no handle frames for this shot: it begins on 32289, and 32325 is already shot 4. The clip's 12 head and 12 tail frames are built from the still: the head runs the measured push on backwards (extrapolated, never seen in the cut), the tail holds the last picture.
- Caption seen in the cut on 32289 to 32320: এবং সেখানে হাসির উচ্ছ্বাস উন্মুক্ত করিয়া দিয়া
- Lay: Trim 12 head, 12 tail. Hard cut in at 32289 and out to shot 4 at 32325, as now. Do not retime, scale or move: the clip already carries the shot's push. Lay the logo and the caption over it.
- Not seen laid in the cut, with sound or captions, or in real time: UNTESTED there. The frames before 32289 are outside the excerpt and were not seen.
- Remains:
  - Only the two long corner teeth are painted out, with the dark of his open mouth: 2139 pixels of the still change by more than 2 of 255, all inside the mouth box (x 540 to 745, y 330 to 425); none outside it. The upper teeth are now one even band that tapers to the corners of the mouth. They are a plain band, as they were: no single tooth is drawn.
  - Where the long teeth were, the cut has 2959 to 3009 light pixels a frame; the clip has none in any of the 36 slot frames.
  - The motion is the shot's own, measured on the cut's 36 frames and rebuilt: a push about a fixed centre that eases out and holds from about 32320. The rebuilt frames lie within 0.08 px of the fitted ones at the still's corners.
  - Against the cut, outside the mouth, the logo and the caption: mean difference 1.516 to 1.669 of 255 a frame; the cut is 0.575 to 0.919 lower. A clip already laid in this cut (S7-v5) came out 0.3 lower than its file, so after laying a difference of about half a level from the old shot may remain. Up to 1042 pixels a frame differ by more than 24, on the thin ink lines of hair and face: the clip's lines are a little crisper (edge width 2.1 px against the cut's 2.16).
  - No level change is applied. The cut shows the still about 3 of 255 lower (B, G, R: 2.6, 2.7, 3.1); most of that is the loss of the encoding step this clip also goes through (this clip, decoded, is 2.4, 1.4 and 2.3 lower than the frames given to the encoder).
  - Everything else the review says of this shot and of the man's changing face (J4G-8) is untouched.

## Measured

The picked still was fitted to each of the cut's 36 frames (an affine fit, logo and caption masked) to get the motion; the decoded clip was then compared with the cut frame by frame, and the still with its painted copy.

- Decoded 60 frames; largest luma step between frames 0.113.
- Still seen, in still pixels (x0, y0, x1, y1): first handle frame [27.49, 20.68, 1315.45, 745.73], at 32289 [32.92, 23.74, 1310.02, 742.67], at 32324 and after [38.42, 26.84, 1304.53, 739.58].
- Step between neighbouring frames, left of the logo: cut [0.64, 0.332, 0.014] and clip [0.599, 0.274, 0.011] at the first, middle and last slot frames.

## Derived still (private store, same index; rebuilt by `make.py stills`)

| File | sha256 |
|---|---|
| `media/repair-assets-20261223g8/f01s023-3-teeth-even.png` | `d4eacf825a1a0427d29b8b093c52bcafa9291e5001ef1755e96f4f0927f41ea7` |

## Method

Builder repair-assets-20261223g8/make.py, on its own: it reads the picked still, paints the mouth's dark over two hand-set shapes round the long teeth (antialiased, the still's own edge softness), and resamples the painted still frame by frame with the measured push. 1920x1080, 24 fps, libx264 crf 15, silent. The cut's frames were read only to measure and compare; none of their pixels is in the clip.

## Open

- Independent retest of the clip, and of the shot laid in the cut in real time.
- The logo and caption over this shot are the timeline's.
- J4G-8 (one face for the young man) is not answered here.
