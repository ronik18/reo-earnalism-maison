# Version 9, lane D (maker): shots 52, 60, 62, 63, 64, 65 and end sequence v13

Maker's state: every row in `inputs/picture-fixes.json` is pending. Nothing here accepts a clip.
Narration, sound, captions, timing and frame counts are unchanged. Free local CPU work only.

## Changes

| Shot (frames) | Finding | Change | Script |
|---|---|---|---|
| 52 (238) | W8-11 | A schematic builds under the sentence with its words: a small Earth with today's spin (`planet`), a dashed place `outside Earth` (`outside`), the spin leaving the Earth for it (`take that spin away`), a `?` there at `claim`. Tagged `schematic`. The second sentence stands lower to make room. After review, the spin arrow is a flattened arc round the axis, near side left to right. | `s24d.py`, `s52_v24d.py` |
| 60 (306) | W8-12, W8-16 | The source line was already at cap 40 px; it is now cap 44 px. The 2020 mark keeps true scale (0.84 px); an arrow with `2020` points at it, with the bars. | `diag24d.py` |
| 62 (140) | W8-10 | Keys `tides`, `spin`, `brake`, each in its arrow's colour. The spin and brake arrows stand further out, so the spin arrow no longer runs into a tide arrow of the same colour. | `diag24d.py` |
| 63 (238) | first view | Each row's figure and caption are full strength from the figure's first visible frame. `a little under 2` stands on the 1.78 row, over the end of its bar. | `diag24d.py` |
| 64 (196) | W8-11 | A small schematic, `not to scale`: an Earth keeping one face to its Moon while both still go round (day = month, not stopped). In with `when a day`; gone by frame 184. | `s24d.py` |
| 65 (192) | W8-13 | The tiled wall of Earth discs and the panel are gone. One dim, slowly turning Earth stands where shot 64 leaves its Earth. Every credit line, size, place and page time is unchanged. | `shot65_v24d.py` |
| end v13 (456) | W8-13 | End sequence v12 with its held card taken from the new shot 65. | `end_v13.py` |

Diagram and composite clips are all in `media/composite-master-v24d/`; no `diagram-master-v24d/` was needed.

## Judgement calls for the reviewer

- New on-screen strings: `schematic`, `spin`, `outside Earth`, `?` (52); `2020` (60, a year already in `2020 to 2025`);
  `tides`, `spin`, `brake` (62); `schematic, not to scale` (64). No new figure.
- Shot 52: the spin arrow is in the schematic only; the large held globe has none (the earlier G06 ruling).

## Shot 52 after review (`v9d-clips-review-20261226.md`: SEND BACK)

- Fault: the spin arrow was a circle in the screen plane round an equator-on globe with north up, so Earth turned like a
  wheel (against R-B1 and shot 51's arrow).
- Fix: on the small Earth and on the copy that travels to `outside Earth` it is now a flattened arc round the axis, its
  near side moving left to right. No word or timing changed. `s52_v24d.py` imports `s24d.py`, which is not edited, so
  the manifests of shots 64 and 65 still name the code that built them.
- Checked: `--check 52` no breach; 238 frames, 1920x1080, 24 fps, yuv420p, tv, bt709; full decode with no errors;
  reveal frames at 390 px and one full-size still. Not watched in real time. Not yet re-reviewed.
- Not done: the review's optional note on the lower sentence standing near the bottom edge.
- Shot 62 (accepted) was not touched.
- Shot 64: the inset shows what `a day matches a lengthened month` means (the same face to the Moon). Please rule on
  whether that reads as a new claim, or as an end-state picture under es15. It leaves before the shot ends, so the last
  picture is today's turning Earth with the words.
- Shot 63: before its cue the second row still shows its caption in grey without a figure, as version 9's direction
  built it. Not changed.

## Checks

- Each of the six clips: 1920x1080, 24 fps, its old frame count, yuv420p, tv range, bt709; full decode with no errors.
- `diag24d.py N --check` (60, 62, 63): ok, and the added or moved lines are clear of other text, marks, title-safe edges
  and the emblem area on every frame. `s24d.py --check 52 64`: no breach (every 4th frame).
  `shot65_v24d.py --check`: ok, cap 45.5 px, worst contrast 9.90.
- R-D4, shot 64 (`measure_rd4.py --clips --only 64 --clip 64=...`): 196 of 196 count, r 498.1 to 535.9, fill >= 0.376,
  cover 0.0. No other shot of this lane counts.
- Frames where nothing should change match the clips replaced (mean difference 0.33 or less at 480x270).
- Cuts, measured with `joins.py`'s `differ` without writing the register: 64 to 65 is 3.63 (version 8: 4.11); 51 to 52
  unchanged; the other cuts at these shots are hard cuts. The end sequence's first frame matches shot 65 frame 179
  (difference 0.54).
- End sequence v13 against v12: sound decodes identically (`5aa57be1...`), same steps and logo-off frames. Frames 0 to
  47 differ (the card). Frames 304, 305 and 308 to 455 also differ by decode: faint render/encode noise in the Like and
  Subscribe animation (largest mean difference of a frame 0.016; no visible change at 2x). v8 against v12 differs on the
  same frames. Frames 48 to 303, 306 and 307 are identical.
- Looked at: full-size stills, 390 px wide frames and the reveal frames of each shot. Not watched in real time.

## Still open (not this lane)

The end sequence needs an independent acceptance, a rights row for its bytes and a new pin before a build. The clips need
review, and the version 9 take-rows and join register.

## Rebuild

Python with numpy, Pillow and cv2 (`$PY -B`), from this folder:

    diag24d.py 60|62|63 --out ../media/composite-master-v24d
    s52_v24d.py 52 --out ../media/composite-master-v24d
    s24d.py 64 --out ../media/composite-master-v24d
    shot65_v24d.py --out ../media/composite-master-v24d
    end_v13.py ../media/end-sequence-v13          (refuses to overwrite; needs node with playwright)

Both new media folders are in private storage (`eav media-push`, 7 files; `eav media-check` ok).
