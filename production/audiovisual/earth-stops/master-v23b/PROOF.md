# Version 8 (master v23), lane b picture fixes: maker's record

Maker's build. Nothing here is accepted: the rows in `inputs/picture-fixes.json` are pending, with no verdict.
Findings are those of `docs/media-studio/direction/earth/full-master-review-43fc7d23608c-20261225.md`.

Nine shots are re-rendered, 1920x1080 at 24 fps, each with the frame count, codec, pixel format and colour tags of
the clip in use. Narration, sound, captions, timing and frame counts are not touched. Earlier folders are not edited.
The code here imports them and changes values in memory.

| Shot | Built by | Change |
|---|---|---|
| 22 | `diag.py 22` | V22-15: `today's clouds, for place only` on every frame, under the case tag. |
| 23 | `s23.py` | V22-05: the inset that said only `schematic` is left out (shots 26 and 56 show the labelled globe). |
| 24 | `s24.py` | V22-09: photograph caption at cap 40 px (was 32), baselines 716 and 784. Words unchanged. |
| 28 | `diag.py 28` | V22-15: the same note in two lines, right side, clear of the ring and the moving Moon. |
| 30 | `s30.py` | V22-10: navy ground made black; the stars stay. |
| 32 | `diag.py 32` | V22-15: the note, lower middle. Moon marker radius 73 to 100 px (Earth unchanged). |
| 35 | `s35.py` | V22-01 and V22-02, below. |
| 39 | `s39.py` | V22-10: navy ground made black. |
| 60 | `diag.py 60` | V22-09 and V22-14, below. |

## Shot 35

- V22-01: the globe is still featureless (no land, sea or cloud), now shaded like the film's other globes: soft
  day-night line, faint night side, blue air toward the limb, thin rim light and halo, one muted ocean tone. The
  belts are faint pale marks with less contrast. Centre, radius, turn, words and cue frames are unchanged. After the
  last line the belts dim to 60 per cent (before: 45 per cent).
- V22-02: `schematic` stands from frame 0 (it rises with the shot's own 8-frame fade-up).

## Shot 60

- The source line is at cap 40 px (was about 35), baselines 842 and 910. Words unchanged.
- V22-14: the 2020 value is 0.8 px at this axis and was not drawn. It is now a 5 px sliver from the zero row, so
  it is drawn larger than true scale. The axis and the other five bars are unchanged.
- The upright line that sets the 2020 to 2025 group apart moved 28 px left, so it does not cross the sliver.

## For the reviewer to judge

- Shot 32: the Moon marker is now 0.37 of the Earth's width on screen; the real ratio is about 0.27. It is a marker,
  not a size drawing. The shot's existing `for scale only` belongs to the time bars and sits on the same row as the
  new cloud note.
- Shot 23: before encoding, frames 0, 37 and 74 differ from the rebuild with the inset only inside its box. After
  encoding, a few hundred pixels elsewhere also differ from the clip in use (the encoder).
- Shot 22: the note stands between the case tag and `stop the turning`, and could be read with that line.
- Shot 39: its builder file had changed since the clip in use was made. Stills from the present code matched that
  clip (median difference 1 level) before the ground was changed.

## Not fixed

- Shot 34 (V22-09): not re-rendered. The caption already fills the black beyond the limb. At cap 40 the line
  `today's rotating Earth.` does not fit without covering the glow, the inset or the tag, and it must stay on one
  line.
- Shot 55: not changed. It already uses shot 14's cut-away artwork; what differs is the shape of the cut, which
  carries the case's own point, so bringing the two closer is a redraw.
- No heading was added for a change of subject: none of these shots opens a new subject that lacks one.
- Small notes elsewhere in these shots (for example the `not a photograph` note on shot 30) keep their size.

## Checked by the maker

- Frame counts, codec, pixel format and colour tags against the clips in use; every clip decodes.
- Every frame of the nine clips has nothing bright in the emblem area (x from 1700, y to 210).
- Layout checks: shots 22, 28, 32 and 60 (every frame: title-safe, emblem area, and the note or source line against
  the drawn marks), 24, 30, 35 and 39 (their own checks).
- Shot 24: on frames 0, 44 and 87 the luma outside the caption box is identical to the clip in use.
- Shot 23, planet size: all 75 frames pass `measure_rd4.py`'s fill and cover tests; the radius has not dropped. The
  globes of the other shots keep their size.
- Frames seen at full size and at 390 px wide.

Not checked: no independent review, and no clip was watched in real time.
