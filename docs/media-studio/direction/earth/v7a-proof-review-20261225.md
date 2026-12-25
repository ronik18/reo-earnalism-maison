# Earth flagship, version 7, lane A ("ground"): review of the proof stills

Reviewer: an independent AI model sub-agent (Claude Sonnet 5.6) that made none of these stills or their code. It saw
stills only: the maker's proofs, a few extra frames it rendered from the maker's code (shots 6, 7, 9, 17, 20), and one
frame each of neighbouring clips (shots 8, 16, 18). No moving picture, sound or caption timing was judged. Not the
owner, not a lawyer, not an audience. Written 25 December 2026.

Judged against the version 7 direction, the v21 whole-film review, contract v15 (es01, es03, es04, es05), narration
v7.6 timing and lessons LR-052 to LR-061. Pictures were looked at before the maker's note was opened.

| Shot | Verdict | Finding | Exact smallest change |
|---|---|---|---|
| 2 | PASS | The solid figure with its trail reads at 390 px far better than the thin outline (W06). `schematic`, arrow, labels and ground bar are present. The figure moves east between f72 and f99 | none |
| 6 | **FIX** | Icons are off the planet and the strip is clearly better than the old frame. But at f150 the `air` arrow and label cross the `Case 1: the ground stops` tag, and the bus's `east` label is printed over `Newton's first law` (text on text) | In `shots_close.py` `shot06`: bus `x0` 900 to 1120; start the air arrow and sea arrow 10 degrees further east (`lon0` -44 to -34, -49 to -39). Show stills f145, f150, f160, f230 and f250: nothing touches either card and the bus stays inside the strip |
| 7 | PASS | All speed lines stand on black beside the globe (W02 fixed); large, readable at 390 px; f20 clean during the glide; the time-lapse note is present | none |
| 9 | PASS | Car, boulder and person stand in the strip on one ground bar, equal arrows, `same starting speed`; nothing overlaps at f56, f130, f184; glyphs stay inside the strip | none |
| 17 | PASS | The top spin arrow is whole (F03); no detached dash at f92. `about 22-hour day` is present at f262 | none |
| 20 | **FIX** | The east arrows are gone and the flow is still, but the replacement bands read as motion marks: on the core a cyan arc like an arrow with its head cut off, with notched edges; on sea and air two bright glowing streaks, still lit as `spin: none` arrives (f155). Under "no spin left" this keeps the G06 reading | In `shot20.py` add no `bands`: keep only the removal of the `arrow-` items and the zero flow. The leader lines and the labels already name core, sea and air (es05 asks for no more) |

## Notes

- **One film or pasted panels (6, 9):** the bordered strip reads as a diagram layer under the film's own globe, as the
  direction asks. It does read as a panel, by design. The globe is cut by the top edge; it still fills well over half
  the height. Black sky and lighting match the close-globe passage.
- **es04 and shot 17:** the frozen row says "Plates in this scene with no cloud layer". Shot 17 is a vector-lane globe,
  not a plate (the edit list gives it none), so on its words the row does not reach it. It does look different from the
  cloudless, unstarred plates of shots 16 and 18 beside it. That is unchanged from the clip in use and is not counted
  against this proof.
- **Emblem:** no text lies in the top-right corner in any still seen. The emblem itself is not on the stills.
- **Small type:** `schematic` in the strips is about 8 px at 390 px wide. Raising it from about 40 px to 52 px is worth
  doing with the shot 6 change; it is not a condition.
- **Shot 2, optional:** the thin cream rim line down the figure's torso can read as a stray outline.
- **Not judged:** the globe moves, the glyph slides, the trail, fades between the frames seen, and cloud drift. Each
  rendered clip still needs its own review. Frames not listed above were not seen.
