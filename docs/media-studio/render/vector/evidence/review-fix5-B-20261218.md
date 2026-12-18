# Independent re-review, diagram fix pass 5, reviewer B: shots 55, 63, 65, 06, 20 (18 December 2026)

Clips reviewed (read only): `production/audiovisual/earth-stops/media/diagram-clips-fix5/shot-NN-finished.mp4`
(sha256 prefixes: 55 dd0a5e2b, 63 30e0c0f2, 65 818ba268, 06 54fcb908, 20 7b4b474d; equal to `.media.json`).
Method: frames pulled one at a time with ffmpeg at 1920 (every 12th frame, every cue frame, the last frame), 390 px copies
for phone legibility, pixel measurements with numpy on the extracted frames, and a whole-clip frame-difference profile
(480 px, luma mean of |frame n+1 - frame n|) for pops and still stretches. Nothing here is the maker's number.

Encoding, all five: h264, yuv420p, 1920x1080, 24 fps, tagged tv / bt709 / bt709 / bt709. Frame counts equal the specs and
timing v5: 55 = 216, 63 = 238, 65 = 192, 06 = 258, 20 = 204. No frame-to-frame pop in any clip (largest step in each
profile is a planned fade: 55 at 144, 63 at 39 and 187, 65 at 48, 06 at 210, 20 at 10). No banding or blocking seen on
the gradients at full size.

## Earlier findings

| Id | Shot | Status | My measurement |
|---|---|---|---|
| H55-1 | 55 | CLOSED | The label reads `a faster collapse` (frames 144 to 215), the spoken words; `only` is gone. Fades in from 144 (the word `faster`, 5.99 s), full by 150. |
| M55-1 | 55 | CLOSED (with two Lows below) | `rock` on the inner shape from frame 20; `sea` with a leader to the ring from 96 (`round`); two `poles` labels from 144. `the rock keeps pace` has a leader to the rock (frames 60 to about 132) and is gone by 144. The rock really does keep pace while it is up: along the vertical centre line the sea's outer edge moves from y 280 to 249 and the rock's top from 315 to 289 between frames 0 and 132 (both round out together). Water toward the poles is visible: polar sea thickness 35 px (frame 0), 40 px (132 to 171), 59 px (195), 60 px (215), while the equatorial thickness drops from 45 to 35 px; the change runs over frames 171 to 195, the words `send` to `poles`. |
| M63-1 | 63 | PARTLY CLOSED | A numeral `2` now stands at the foot of the dashed line (x 1493 to 1521, line at x 1507), and `a little under 2` sits at the end of bar A with a short tick leader from the bar's end (x 1358). But the `2` stands on the axis title's baseline, 41 px after `century` where the title's own word spaces are 27 px: it reads as part of the title (`... milliseconds per century 2`). New M63-3 below. |
| M63-2 | 63 | NOT CLOSED | Final frame: bar A ends y 489, label B ink y 518 to 721, bar B starts y 745. Label B is 29 px under bar A and 24 px above its own bar: practically equidistant (the review asked for about twice the gap above as below). `1.09` still sits one short gap under bar A. Label A, by comparison, is 30 px above bar A, so the repeated label-then-bar pattern helps, but proximity alone does not group label B with bar B. |
| L63-1 | 63 | carried | Label B fully on screen about 2.2 s (frames 185 to 237). |
| M65-1 | 65 | CLOSED | The courtesy line (frames 48 to 191, three lines) reads, word for word, the `attribution` of rights row `nasa-iss071e067117` in `production/audiovisual/earth-stops/rights/assets.json`, line breaks in place of spaces, final full stop included. The renderer's minus rule (`kit.py` `_figs`, a hyphen after a space and before a digit) does not touch the two hyphens of the photograph number, so the characters are the row's. `rights/disclosure.json` `on_screen_credits` entry 7 now names the end card and carries the same text, so card and records agree. |
| L65-3 | 65 | CLOSED | Lines start at 0, 0.6, 1.3, 2.0, 2.7 s (frames 0, 14, 31, 48, 65) and are fully up by about 6 frames later. Fully on screen to the last frame: maps line about 7.1 s, views lines about 6.3 s, courtesy line at least 5.5 s, composite line at least 5.0 s. Last change at about frame 71; still (grain and push only) about 5.0 s to the end, under 5.6 s. |
| V84 | 06 | NOT CLOSED (ruling) | Bus decelerates over frames 225 to 245 and is at rest from about 245. The passenger dot sits 45 px from the bus's window edge at 228 to 237, 49 at 240, 57 at 245, 70 at 250, 72 at 252 to 257: the forward drift runs about frames 238 to 252 and the dashed ghost ring and arrow are on screen from 240 to 257 (0.75 s). The whole passenger beat is under 1.5 s. At 390 px the ghost ring and arrow are a faint smudge about 8 px across; the last frame alone does not say anything moved. The ghost helps at full size only. The remaining gap is the plan timing (brake on the word `bus`), which is root's ruling, not a maker's fix. |
| VC1 | 06 | CLOSED | Frame 195: sea surface line at y about 541, `sea` ink y about 565 to 612; clear by about 24 px. |
| V89 | 20 | CLOSED | Frame 160: `left` ends at x about 885; the globe's glow starts at x 999 (luma above 45 on row 540), the disc at about 1025. Clear by about 115 px for the whole shot (also frames 24 to 182). |

## Points the maker flagged

Shot 55 (narration S67: "If the spin faded slowly enough for the rock to keep pace, it would round out along with the sea,
and a faster collapse would send water toward the poles."):
- `rock`: true (the inner shape), needed (M55-1), legible (cap height about 9 px at 390).
- `sea`: true, needed, legible; attached by a leader.
- `poles`: true (narration's word; the polar sea is where the water thickens), needed, legible. The top one has no leader
  and sits about 175 px right of the top pole (L55-3).
- `a faster collapse`: the spoken words, true, needed; floats at the right of the ring, attached to nothing (L55-4).
- R-B1: the section carries `schematic, not to scale` on every frame; under amendment 6 (rev 4) a captioned schematic
  cut-away is not a globe shot, so no factor is owed here (as L55-2 of the earlier review; still subject to the open
  contract re-read).

Shot 63 (narration S74: "... the day has grown longer by a little under two thousandths of a second a century, though a
shorter modern record gives less."):
- `2`: true. Measured: zero to dashed line 1344 px, bar A 1195 px, bar B 731 px; 1344/1195 = 1.125 (2/1.78 = 1.124),
  1195/731 = 1.635 (1.78/1.09 = 1.633). Needed (M63-1). Legible, but grouped with the axis title (M63-3).
- `a little under 2`: the narration's phrase, true for 1.78, needed, legible.
- R-B1: nothing is exaggerated; the chart is to scale from zero, so no factor is owed.

Shot 65: courtesy line equals row `nasa-iss071e067117` `attribution` (see M65-1). The end card does carry a credit for the
2012 satellite composite: the fifth line, from frame 65 to 191, equals the `attribution` of row `nasa-bm2012-west-8000`
and `on_screen_credits` entry 6. As a fact for root: that row's `required_credits` still place the agency credit with
placement `description` only, while the card shows it (L65-1 of the earlier review, unchanged).

Shot 06: the block (not the bus) slides in from the left edge over frames 0 to about 40; at frame 0 only a sliver of it is
in the frame. It is a body moving at constant speed, which is the shot's point, so I do not count it against the "base
complete at frame 0" rule. The bus is on screen from about frame 204, already near the left edge (x about 20 to 460).
No look shift in 06 or 20: confirmed, the push is a plain scale.

## New defects

| Id | Grade | Shot | Frames | Defect | Suggested fix |
|---|---|---|---|---|---|
| M63-3 | Medium | 63 | 81 to 237 | The axis numeral `2` stands on the axis title's baseline, 41 px after `century` (title word spaces 27 px; about 8 px at 390). It reads as the end of the title, `milliseconds per century 2`, so the one numeral that carries M63-1 can be missed as a tick value. | Put the title on its own line under the numerals (or left-aligned below a numeral row), or add `0` at the origin and set both numerals clearly apart from the title. |
| L63-2 | Low | 63 | 124 to 237 | `a little under 2` shares a row with label B's first line and ends 38 px from the dashed line; its leader is a 30 px tick from bar A's end. | Set it at bar A's right end on bar A's own row (or right of the bar end). |
| L55-3 | Low | 55 | 144 to 215 | Top `poles` has no leader and sits right of the pole (x 1120 to 1300 against a pole at x 945), next to the spin arrow's head. | A leader to the top of the sea ring, as the bottom one has. |
| L55-4 | Low | 55 | 144 to 215 | `a faster collapse` floats at the right, between `poles` and `sea`, about 1000 px from the dial that shows the collapse; it reads as a third object label. | Set it by the dial, or attach it to the dial with a leader. |
| L55-5 | Low | 55 | 144 to 215 | The bottom `poles` leader runs about 37 px above `schematic, not to scale`; crowded. | Move the caption down or the label right. |
| L65-4 | Low | 65 | 0 to 6 | `Earnalism` fades in from about half opacity at frame 0, against the pass's own "complete at frame 0" rule; harmless after a cut. | Full at frame 0, or keep as is by ruling. |
| L65-5 | Low | 65 | 48 to 191 | `Photograph` ends line 2 and its number begins line 3; the credit blocks run together with almost the same leading. Tabular figures widen the hyphens of the photograph number. | Break before `Photograph`; a little more space between credits. |
| L06-1 | Low | 06 | 204 to 216 | The bus with its `east` arrow arrives while `air` and `sea` are still fading: two labelled groups at once for about 0.5 s; the bus's left end is outside title-safe (x about 20). | Bring the bus in after the fade, inside the safe box. |
| L20-1 | Low | 20 | 160 to 203 | The globe's glow reaches x about 1825 at the end of the push (title-safe edge); `schematic, not to scale` sits on the lower-right glow. Legible. | None needed; note only. |

Carried Lows not re-measured in depth: L55-1 (spin arrow full after the dial collapses: still so at 215), V93 (20: card
dissolves while the tag fades in, frames 176 to 197: still so).

## Verdicts

| Shot | Verdict | High | Medium | First-time viewer |
|---|---|---|---|---|
| 55 | ACCEPT AS A CLIP | - | - | "If the spin fades slowly the rock and the sea round out together; if it collapses fast, the sea goes round first and stands thicker at the poles." |
| 63 | FIX NEEDED | - | M63-2, M63-3 | "The day grows by 1.78 ms a century by the long record, a little under 2, and 1.09 by a shorter one" - if the reader groups label B with bar B and reads the `2` as the line's value. |
| 65 | ACCEPT AS A CLIP | - | - | "Made by Earnalism; maps and the two photographs are NASA's, credited; the views are rendered and the voice synthetic; no endorsement." |
| 06 | FIX NEEDED (unless root rules V84 a plan-timing limit; then Lows only) | - | V84 | "A moving thing keeps moving unless a force stops it: air and sea carry on east over stopped ground, like a passenger when a bus brakes" - the passenger part only at full size. |
| 20 | ACCEPT AS A CLIP | - | - | "In Case 3 the whole planet, core, sea and air, has no spin." |

Accepted as clips only, not as part of the film.

## Not judged

Sound, and the narration's actual sync on playback (cue times taken from timing v5 and the spec); cuts to the
neighbouring shots; motion at playback speed (judged on stepped frames and the difference profile, not watched); a real
phone or television (390 px copies judged on stills); 06 frames between 196 and 204 (where the bus first appears) were
not extracted; whether the `Today` tag belongs on the end card (root's question, as before).
