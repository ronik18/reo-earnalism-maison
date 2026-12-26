# Earth version 8, lane C picture fixes (master folder "v23"): maker's proof

State: the maker's build. Nothing here is accepted; an independent reviewer who did not make these clips decides.

Findings worked: `docs/media-studio/direction/earth/full-master-review-43fc7d23608c-20261225.md`. Code is in
`master-v23c/scripts/` (copied from master-v22c; no `master-v22*` file was edited). Clips are in
`media/composite-master-v23c/`, each with the frame count, size, frame rate, pixel format and colour tags of the clip it
replaces. Narration, sound, captions, timing and frame counts are unchanged. Nothing was paid for, downloaded or run on
a GPU. Hashes are in `inputs/picture-fixes.json`.

## Per shot

| Shot | Finding | What changed |
|---|---|---|
| 19 | V22-12 | The inset sphere is the mantle rock of the film's own cut-away (the material shot 18 shows just before), same colours and grain, with its variation softened. No bump relief, no dark patches, no night side. No coastline and no map of land and water (es04). Redone after the first try was sent back (`docs/media-studio/direction/earth/v8c-clips-review-20261225.md`: it read as a cratered Moon, Mercury or Venus). |
| 26 | V22-06 | The half-year dial is labelled "a year", from the moment the dial appears (the narrator has already said "a year" in shot 24, about ten seconds earlier). |
| 27 | V22-06 | **Outside my assigned list.** The finding's span (3:40 to 3:44) and the dial both run on into shot 27. Without the label there, it would vanish at the cut while the dial stays. The only change is the label. |
| 38 | V22-07 | "electric currents", the arrow, "magnetic field" and the current ring stay with the sentence until both leave at 2.0 to 2.3 s. "liquid iron" holds its place over the cut; its leader cross-fades to the new point, so it never crosses the solid inner core. |
| 46 | V22-08 | "ignores the Sun's tides" comes in as one phrase and is whole from frame 69 instead of 82 (0.54 s earlier). |
| 49 | V22-11 | Globe radius 330 to 405 px and ring 720 to 790 px; a heavier ring lit from the film's sun; satellite 1.25 times larger. The first frame still matches the end of shot 48. The large white title "The satellites" is now the film's small spaced heading, "THE SATELLITES". |
| 50 | V22-11 | The same large globe and ring. The satellite and its trail pass behind the Earth. Over about the last 2.3 s the view eases back to the earlier framing, so the cut into shot 51 (not re-rendered) is as before. |

## Not re-rendered

- **Shot 37** (V22-07): no change was needed. With the new code its render is byte-identical to the accepted clip
  (sha256 `a5ac94c9806c...`), so the accepted clip stays.
- **Shot 47** (V22-08): the line in the finding is in shot 46.

## Case 3 subject headings

Of my shots only 49 opens a new subject (satellites), and it now has the small heading. The magnetic field opens at
shot 36 and the tides at shot 43; neither is one of my shots, so they are as they were.

## What I could not fix, or left as it was

- The other changes of subject in case 3 still have no matching heading (above).
- Shot 19: a plain brown ball has no landmark that says "inside the Earth" by itself; it relies on matching the cut-away
  it dissolves from and on the words. A reviewer should judge it again.
- Shots 49 and 50: the globe and ring are larger but still held for about 25 s; on the last 2.3 s of shot 50 they
  return to the earlier, smaller size for the cut.
- The maker's checks cannot judge how any of this looks or reads at speed on a phone.

## Maker's checks (not acceptance)

- `rev2_v23c.py --check`: title-safe area, emblem watermark area and moving bodies against lettering, every 4th frame
  of each shot: no breach.
- Before editing, the copied code reproduced the accepted clips of my shots to within codec noise.
- Stills viewed at 1920x1080 and at 390 px wide.
- `rev2_v23c.py` was edited after some renders (shot 27 added to its module list; the manifest's `replaces.path` written
  repo-relative, and the existing manifests rewritten the same way). No drawing code changed after a clip was rendered.
- Clips checked after encoding: 1920x1080, 24 fps, H.264 High, yuv420p, tv range, bt709, frame counts 279, 91, 41,
  131, 115, 234, 362; each decodes without error; no audio stream.
- Planet-size rule (`measure_rd4.py --clips`, stride 1): shot 19 radius 559 px, overlay cover at most 0.39; shots 26
  and 27 radius 492 px, cover at most 0.01; shot 46 measures the same as the accepted clip. Shot 38 is not a row the
  tool measures (its globe was not changed), and shots 49 and 50 are excluded by the tool as orbit diagrams.
- Shot 19's second render: lettering check, format, frame count, full decode and planet-size rule repeated (radius 559 px,
  cover at most 0.39).
