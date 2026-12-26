# Version 8, lane A: shots 10 to 13 (maker's proof, not an acceptance)

These are the maker's own checks. Nothing here is accepted: every row in `inputs/picture-fixes.json` is pending until
a reviewer who did not build it has judged the clip.

Narration, sound, captions, timing and frame counts are unchanged. No words or figures changed. Built locally, with no
paid call, GPU job or download.

## What changed

| Shot (frames) | Finding | Change | Built by |
|---|---|---|---|
| 10 (234) | V22-09 | The two "Earth Fact Sheet" source lines are at 40 px cap (were 35 px). To fit them above the caption zone, both bars and their labels sit 105 px higher and the closing card 40 px higher. Differs from frame 13 on. | `diag.py` |
| 11 (157) | V22-09 | The grey heading "NOTHING WOULD BE FLUNG INTO SPACE" is at 40 px cap (was 35 px). The globe and the items tied to it sit 8 px higher, so the last label line ends inside title-safe. | `diag.py` |
| 12 (166) | V22-03 | "weight at the equator" fades in with its bar from 0.25 s (was 2.85 s). Differs on frames 9 to 71 only. | `diag.py` |
| 13 (142) | V22-04 | The opening push starts smaller and left of centre (radius 650 px, centre x 640), lifts from 40 per cent brightness over 10 frames and reaches the plain plate at frame 36. It is unchanged from frame 36 on. | `comp13.py` |

## Checks run

- Format: each clip has the frame count, 1920x1080, 24 fps, codec, pixel format and bt709 tags of the clip in use,
  and decodes in full without errors.
- Title-safe and emblem: `safe.guard_vector` stopped no painted lettering in shots 10 to 12. The layout warnings left
  are of kinds the clips in use also give: bars, arrows, frames and labels below y 929 (the caption zone), and the
  globe's ring arrows up to 3 px past the left title-safe edge.
- R-D4 on shot 13 (`master-v22/measure_rd4.py --clips --only 13`): 142 of 142 frames count; radius 650 to 1061 px;
  fill at least 0.345; overlay cover at most 0.091. The tool gives no film verdict for a single shot.
- Looked at: full-size stills, decoded frames at 390 px wide, and contact sheets through each clip. Nobody has
  watched them in real time.
- Private storage: the four clips are recorded in the two folders' `.media.json` and `media-check` reads them as
  present.

## Not fixed, or to be judged

- **V22-04 is softened, not removed.** Shot 12's globe has a radius of 280 px and shot 13 still opens at 650 px (the
  clip in use: about 669 px). The plate's planet is cut by the top of the frame, so a much smaller start would cover
  under a third of the frame and those frames would not count for R-D4. What is new is the slide from the left, the
  short lift from dim and the longer push.
- **Shot 12's name is now ahead of its spoken word.** This follows V22-03 and departs from the habit of bringing a
  label in on its word (LR-064).
- **Globes on shots 10 to 12 are the same size** (radius 272 to 280 px). The review names no flat mark in these
  shots, and the layouts leave little room.
- **Shot 13's "Not modelled" label is unchanged** (about 34 px cap). V22-09 does not name it, and a larger panel would
  cross the planet's limb.
- **V22-09's other times** (3:28, 4:30, 8:09) are not in these shots.
