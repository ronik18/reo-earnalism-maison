# Earth version 9, lane A picture fixes (master folder "v24a"): maker's proof

State: the maker's build. Nothing here is accepted; an independent reviewer who did not make these clips decides.

Rows worked: lane A of `docs/media-studio/direction/earth/v9-fix-list-20261226.md`. Code is in `master-v24a/` (copies of
the builds of the clips in use, or wrappers that import them read only; no earlier `master-v*` or `media/*-v*` folder was
edited). Clips are in `media/composite-master-v24a/` and `media/diagram-master-v24a/`, each with the frame count,
1920x1080, 24 fps, codec, pixel format and bt709 tags of the clip it replaces. Narration, sound, captions and frame
counts are unchanged; no new fact or figure. Free local CPU work only. Hashes are in `inputs/picture-fixes.json`.

## Per shot

| Shot | Row | What changed | Build |
|---|---|---|---|
| 01 | first view | The title is whole from frame 0 (it faded in over frames 0 to 5). Only the title box changes. | `shot01.py` |
| 05 | W8-03 | "only the ground" is white on a solid pill, 60 px font. | `shot05.py` |
| 10 | W8-12 | The two source lines are 62 px font, about 45 px cap (were about 40 px). The second bar and its label come in with "more than 4x" (2.9 s; was 3.7 s), so the ratio does not stand without what it compares. | `diag.py` |
| 11 | W8-04 | The label "speed of the ground at the equator" and its mark are there from frame 0, with the glowing square. | `diag.py` |
| 12 | W8-14, V22-04 | Over the last 28 frames the globe grows and dims to shot 13's opening size, place and level (centre 640, 39; radius 653; 40 per cent). All text stays to the last frame. The person's dot and the ground label's leader leave as the globe passes them. Shot 13 is not changed. | `diag.py` |
| 17 | W8-05 | One label, "centrifugal force" (the narration's words), over the right arrow with a short leader. "600 million years ago" and its dot now come in with the timeline (were 1 s later, under an unnamed line). | `shot17_v24.py` |
| 19 | W8-07, W8-15 | "faster than rock can flow", "less to hold it there" and "relative to the land" each come in whole. The inset's solid is the film's own cut-away seen face on (mantle, outer core, inner core, in the colours of shot 18), not a plain brown ball. No surface and no map. | `scripts/rev2_v24a.py`, `scripts/s_case2.py` |

## Maker's checks (not acceptance)

- Every new clip: probed (size, rate, frame count, codec, pixel format, colour tags) against the clip it replaces, and
  decoded in full without errors. No audio stream.
- R-D4 (`master-v23/measure_rd4.py --clips --only`): shot 01, 251 of 251 frames count (fill at least 0.369, cover at
  most 0.008); shot 05, 103 of 103 (fill at least 0.349, cover at most 0.136); shot 19, 279 of 279 (radius 559 px, fill at
  least 0.468, cover at most 0.390). Shots 10, 11, 12 and 17 are not rows the rule counts. Shot 13 was not rebuilt.
- Looked at: full-size stills, frames at 390 px wide and the reveal frames. Nobody watched them in real time.
- Private storage: the seven clips are recorded in the two folders' `.media.json` and `media-check` reads them as present.
- Shots 10 to 12: the layout check lists the same kinds of warning as for the clips in use (no new kind); shot 17: none.

## Not fixed, or to be judged

- **Shot 12 into 13 (V22-04):** the sizes, places and levels now meet, but it is still a cut from a pole-on globe to the
  plate's view. While it grows, the globe passes behind the weight bar.
- **Shot 12's zoom box** still shows its heading and an empty ruler from about 3.0 s until "weight rises" at about 4.3 s
  (as in the clip in use; not one of the named places).
- **Shot 11's label** reaches below y 929, where viewers' captions can sit, as in the clip in use; it is now there for
  the whole shot.
- **Shot 10's source line** was already about 40 px cap in the clip in use; it is larger now, not newly added.
- **Shot 19:** the outer core is drawn still, as it stands when shot 18 ends.
- The maker's layout check still lists bars, arrows and labels below the caption line and ring arrows up to 1 px past
  the left title-safe edge on shot 10, of the kinds the clips in use also give.
