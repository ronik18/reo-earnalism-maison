# Earth version 9, lane C picture fixes (master folder "v24"): maker's proof

State: the maker's build. Nothing here is accepted; an independent reviewer who did not make these clips decides.

Rows worked: lane C of `docs/media-studio/direction/earth/v9-fix-list-20261226.md`. Code is in `master-v24c/scripts/`
(copied from master-v23c, master-v23d and master-v22c; no `master-v2[0-3]*` file was edited). All eight clips are in
`media/composite-master-v24c/`, each with the frame count, size, frame rate, pixel format and colour tags of the clip it
replaces. `media/diagram-master-v24c/` was not needed. Narration, sound, captions and frame counts are unchanged.
Nothing was paid for, downloaded or run on a GPU. Hashes are in `inputs/picture-fixes.json`, every row pending.

## Per shot

| Shot | Row | What changed |
|---|---|---|
| 36 | P16, M1 | Pole framing was already the one below. "schematic" and "today's clouds, for place only" at 40 px capital height (55 px type). |
| 41 | M1 | "drawings, not photographs · sizes not to scale" 52 to 55 px (40 px capitals). Both columns of lettering 4 px and both globes 3 px higher, same size, to keep the clearance. |
| 42 | P16, W8-07 | Globe moved from x 1150 to the framing of shots 36 and 46 (centre 1286, 548; radius 492). The push-in 1.00 to 1.025 is now a pull-out 1.025 to 1.00, so it ends exactly on shot 43's opening (before: a 2.5 per cent jump). The "Not answered" box grows only when its second line's letters start. |
| 43 | P16, W8-07, M1 | Same framing. "The sea" box grows with "and the Moon". "not to scale" and "exaggerated" at 55 px. "near side" and "far side" one size, 56 px (were 60), so "far side" clears the sea's outline; no dash of the Moon's ring is drawn behind it. |
| 45 | P16, W8-07, M1 | "schematic" at 55 px. The "stopped Earth" box widens only when "13.7 days" starts. Framing unchanged (see below). |
| 46 | W8-07, M1 | "assumes the water" comes as one phrase; the box deepens when "follows the Moon," starts. "schematic" at 55 px. The move from shot 45's framing to the large one is as before. |
| 47 | W8-10, M1 | Keys "spin" (blue) and "brake" (amber) beside the two arrows; "brake" comes with its arrow. "not to scale" at 55 px. |
| 51 | M11 | "of world total energy supply" is whole from frame 249 (was 285) and "at 2024 rate" from 297 (was 333): each 1.5 s earlier and in one piece. "roughly 360 million years" 58 px and "360" 142 px (were 62 and 150) so the line clears the globe. |

## Declined, or left as it was

- **P16, painted look.** The flat pale sea ice is one fill from the recorded map. Texture would be invented, so it needs
  a new plate or new data. Not done.
- **P16, cloud.** Row es09 allows cloud on shot 36 only, with its caption. Shots 42, 43 and 45 stay cloudless.
- **P16, shot 45's size.** It stays at radius 390, centre (1240, 545): the Moon's whole ring has to fit in frame, and it
  follows shot 44. Shot 46 eases from it to the large framing. It did not count for R-D4 before and does not now.
  Orientation was already the same on all of these shots.
- **Shot 51, LR-064.** The two lines now come ahead of their spoken words, as the fix-list row asks.
- **Smaller lettering left.** Text in the bordered boxes and some secondary lines (for example "turns once in" on
  shot 41) are still under 40 px capitals; no row names them.
- The keys on shot 47 sit low (baselines 924 and 940). Shot 62's keys are another lane's: the two should use the same
  words.

## For the assembler

- **R-D4 needs `master-v24c/measure_rd4_v24c.py`.** `master-v23/measure_rd4.py` holds the old globe centre of shots 42
  and 43 in its code and reports 0 counted frames for them. The new file changes only those two coded discs.
- `master-v23/take_rows.py` accepts `composite-master-v23*` folders only; version 9 needs its own.
- Joins, by `joins.py`'s measure and against the version 8 neighbours: none of the cuts 35/36, 36/37, 40/41 to 47/48,
  50/51 and 51/52 is worse than its limit; 42 to 43 improved (mean difference 7.99 to 3.74). Check again with the other
  lanes' clips.

## Maker's checks (not acceptance)

- Format: each clip 1920x1080, 24 fps, H.264 High, yuv420p, tv range, bt709, one video stream; frame counts 159, 295,
  146, 211, 267, 115, 156, 382; each decodes without error.
- Layout checks of the render scripts (title-safe area, emblem area, moving bodies against lettering): no breach
  (every 4th frame for 36, 42, 43, 45, 46, 47; every frame for 51; the script's own check for 41).
- Frames viewed: reveal and settled frames of each shot, 390 px wide frames of 36, 41, 47 and 51, and full-size frames
  or crops where lettering sits near a line or a globe.
- Before editing, the copied code reproduced the clips in use of shots 36, 42, 43, 45, 46 and 47 to within codec noise.
- R-D4 (`measure_rd4_v24c.py --clips`, stride 1): 36 159 of 159, 42 146 of 146, 43 211 of 211, 46 93 of 115, 45 0 of 267:
  each as the clip it replaces (old clips measured with the version 8 tool). Shots 41, 47 and 51 are not rows the tool
  measures; the globes of 47 and 51 are not changed in size.
- Private storage: the eight clips are recorded in `composite-master-v24c/.media.json`; `media-check` reads them as
  present.
- Not judged: motion at normal speed, sound, and how any of it reads on a real phone.
