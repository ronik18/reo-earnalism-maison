# Version 9, lane B picture fixes: maker's record

Maker's build. Nothing here is accepted: the rows in `inputs/picture-fixes.json` are pending, with no verdict.
Rows are lane B of `docs/media-studio/direction/earth/v9-fix-list-20261226.md`.

Eight shots are rebuilt, 1920x1080 at 24 fps, each with the frame count, codec, pixel format and colour tags of the
clip in use. Narration, sound, captions, timing and frame counts are not touched. Earlier folders are not edited; the
code here imports them and changes values in memory. Clips are in `media/composite-master-v24b/` and
`media/diagram-master-v24b/` (shot 30), and in private storage.

| Shot | Built by | Change |
|---|---|---|
| 23 | `s23.py` | W8-12: the viewpoint note and `today's clouds, for place only` at cap 40 px (were about 30), moved from below the limb to the black sky under the case tag. At that size they do not fit between the limb glow and the caption zone. The version 8 note-enlarging pass is not run. |
| 24 | `s24.py` | W8-12: the inset's three lines at cap 38 px (were 32); the inset is wider and reaches higher. Photograph, drift and required caption unchanged. |
| 25 | `diag.py 25` | W8-06: the long bar and `today's spin` are drawn with the Sun's drift from the cut. `not to scale` at cap 40 px (was 35), 10 px lower. |
| 29 | `s29.py` | W8-07: the box arrives with all its words. The source note at 50 px size (was 44). |
| 30 | `s30.py` | v8b: the data credit in three lines at the right, clear of `almost no air`; the temperature block 40 px higher. |
| 32 | `diag.py 32` | P21: Earth radius 270 to 312 px, Moon 85 px (0.272 of Earth), bars still in true proportion; the cloud note's two lines a little further apart. |
| 34 | `s34.py` | W8-12: composite note and inset at cap 36 px (were 32), note beside the corner tag, inset under it, the highlighted words on two lines. |
| 35 | `s35.py` | W8-08: bands dim to 55 per cent after frame 126. W8-09: streaks dropped. W8-17: second line from frame 132 (was 162). The film's own Earth under the bands, tagged `schematic, band positions are not real` (contract v19, es08). |

## For the reviewer to judge

- Shot 35, required by es08: could a first-time viewer take the bands as showing where today's winds blow over
  particular places? A "yes" fails the film-Earth globe; then use
  `media/composite-master-v24b/featureless/shot-35-finished.mp4` (built with `s35.py --plain`: the version 8
  featureless globe, no streaks, the same dim and timing, tag `schematic`). The fallback has no pending row.
- Shot 23: the notes now head the frame.
- Shot 34: the note stands 40 px from the corner tag.
- Shot 25: `today's spin` stands for a moment before the bar, still drawing, reaches it.

## Not fixed in full

- Shot 34: cap 36, not the 40 px asked for. The black beyond the limb glow does not hold the note and inset at 40
  with their margins, and the picture is not moved (R-ref-R04).
- Shot 32: Earth and Moon are only about 15 per cent larger; the case tag, the closing push and the title-safe edge
  leave no more room.

## Checked by the maker

- Frame count, codec, pixel format and colour tags against the clips in use; every clip decodes without errors.
- Layout checks of each shot's chain: 23, 24, 25, 29 (every 4th frame), 30, 32, 34, 35. Shot 32's generic check
  prints "cloudsnote0/1 stacked" lines, about the note's own two lines, 9 px apart.
- R-D4 (`master-v22/measure_rd4.py --clips --only`): shot 23, 75 of 75 frames count, fill at least 0.506, cover 0;
  shot 29, 101 of 101, fill at least 0.366, cover at most 0.01.
- Pixels against the clips in use: shot 34 identical outside x < 900, y < 720 (frames 0, 80, 155); shot 24 within 2
  codes of 1023 outside the inset (frames 0, 44, 87); shot 23 differs outside the notes only as encoding does.
- No lettering in the emblem area.
- Selected reveal frames at full size and halved, and one frame per shot at 390 px wide.

Not checked: no independent review, and no clip was watched in real time.
