# Version 7, second pass: proof review, lane b (25 December 2026)

Reviewer: an AI model that made none of this work. Judged from the proof stills (full size and 390 px), compared where
needed with frames of the clips in the current cut, against contract v17, the second-pass direction, both audits,
LR-052 to LR-064 and the version 7 word timing. Stills only: nothing was watched in motion or heard, and label on/off
times between stills were taken from the render code. A proof verdict accepts no clip. Frames are inside the shot, at
24 frames per second.

## Verdicts

| Shot | Verdict | Reason and smallest fix |
|---|---|---|
| 21 | ACCEPT PROOF | Larger lit globe; it turns with the meridian mark; labels unchanged |
| 22 | ACCEPT PROOF | Larger globe, stays still, lit side follows the Sun marker; inset leaves in time; short labels keep their meaning |
| 23 | SEND BACK | The view caption was not shortened before being left unreadable (direction: shorten first). Use `view from 400 km above 5° N, held still`, whole from frame 0. `today's clouds, for place only` unchanged |
| 24 | ACCEPT PROOF | Caption word for word, line pitch opened; photograph outside the caption unchanged from the current clip. One HIGH timing item stays open (below) |
| 25 | ACCEPT PROOF | Larger lit globe, turning; check sum complete |
| 28 | SEND BACK | New fault: `the Moon` is up only for frames 41 to 63 (full for under 1 s); the current clip holds it much longer. Carry it beside the marker from frame 41 to 89, outside the ring, gone before `about 27 days` |
| 32 | SEND BACK | L12 made worse: `for scale only` runs 136 to 165 (1.2 s); the current clip shows its scale line from about 112. Start it on `only`, frame 113 (to 165, 2.2 s) |
| 33 | ACCEPT PROOF | Brighter. Cloudless is right here (es08: no weather picture for a world with no spin) |
| 34 | SEND BACK | H7 made worse: the last statement now starts at 118 (was 102), leaving 1.6 s. Start it on `not`, frame 92, to the end (2.7 s). The caption sits about 25 px under the inset box: move its baselines to about 540, 588, 636, 684 and check it stays off the limb |
| 35 | SEND BACK | Real-geography globe fails (below): render `--plain`. While there, `change the rotation,` on frame 126 and `pattern changes` on 162 |
| 41 | ACCEPT PROOF | Relief and limb darkening; larger note inside title-safe (about 20 px under the column lines) |
| 55 | ACCEPT PROOF | Shaded cutaway, bulges shrink, sea arrows and `schematic, not to scale` present |
| 56 | SEND BACK | Same view caption as shot 23: make the same shortening. The rest of the M5 fix is right |
| 58 | ACCEPT PROOF | Dim Earth behind; `Not a forecast` keeps the meaning while the full sentence is spoken |
| 60 | ACCEPT PROOF | Larger globe; figures, source line and `2020 to 2025` group as required |
| 62 | ACCEPT PROOF | Larger lit globe, Moon rendered from lunar data, required labels present |
| 63 | ACCEPT PROOF | Grey labels readable; bars to scale |
| 65 | ACCEPT PROOF | Two pages; every credit of the current card is present, unchanged. The contract line about rendered views, narration and endorsement is now split over the two pages (words unchanged) |
| End | ACCEPT PROOF | `Coming next` larger; longer dissolve onto the logo video's first frame |

No text enters the emblem area or leaves title-safe on any still (enlarged rings, stars and arrows only). Shot 34's
composite differs from the current clip outside the overlays only by encode noise.

## Shot 35: could the bands read as real wind positions?

**Yes.** The heading says `TODAY'S WIND BELTS`, and the dashed bands cross a recognisable Sahara, Atlantic and Europe at
particular latitudes. The small line saying the positions are not real contradicts what the picture shows (LR-053). Under
es08 that globe fails; use the featureless `--plain` globe, whose still is sound.

## Shortened labels

Shots 22, 32, 34, 35, 58 and 60 keep figure, direction, qualification and case tag. None of them is a caption fixed word
for word.

## Words ahead of the voice

Neither is a fault. Shot 34's statement belongs to the phrase that begins at `not` (frame 92), so it may stand from there,
ahead of the word `year`. Shot 58's card starts on `None`, the first word of its own sentence.

## Reading time still short

| Shot | Change (seconds in the shot) | Left after the change | Severity |
|---|---|---|---|
| 23 | Shortened view caption and cloud line, 0.00 to 3.13 | (c): 14 words need 5.7 s | medium |
| 24 | None possible: fixed caption 0.00 to 3.67, inset words required | (c): about 25 words need 9 s | **HIGH** |
| 56 | Shortened view caption and first statement 0.00 to 6.63; second statement 2.92 to 6.63 | (c): about 35 words in 6.6 s | medium |
| 34 | Last statement 3.83 to 6.50 | (c): about 22 words need 8.3 s; each block now has its own time, and the inset repeats the voice | medium |
| 60 | None: `slightly shorter` 11.17 to 12.75, on its word | (c): 1.6 s against 1.7 | low |

**Shot 24 is a HIGH (c) item and blocks a pass while open.** The caption alone needs about 6 s in 3.7 s (R-E7 fixes its
words; the shot length follows the narration). The type is legible; only the time is short. It needs the owner's
acceptance as section DE gave for shot 12, or a change of narration or frame count. The audit graded it high and nothing
in this pass lowers that.

Also (c), low: shot 22 `against fixed stars` (1.5 s against 2), shot 58 card (1.6 s against 2). On shot 28,
`about 27 days` can start at frame 88 (`about`) for 1.9 s.

## Owner-accepted exceptions (listed, not failed)

- Reading time of the end card's credits.
- The logo video's two small taglines.

## Seen, not charged to this pass (already in the current cut)

- Shot 23 shows `west`, and shot 24 `a year`, before those words are spoken.
- The stopped-Earth diagrams of shots 22, 28 and 32 carry today's clouds with no `for place only` line.
