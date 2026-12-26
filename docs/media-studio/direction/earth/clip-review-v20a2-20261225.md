# Clip re-review, Earth flagship, rebuilt shots 17, 28 and 30 (25 December 2026)

Reviewer: independent model reviewer (Claude Sonnet 5.6, a subagent). I am not the maker of these clips and did not read the makers' hand-off notes. I wrote the first review that sent these three back (`clip-review-v20a-20261225.md`).

I judged stills and frame sheets, not real-time playback or sound.

| Shot | sha256 of the clip viewed | Verdict | Reason |
|---|---|---|---|
| 17 | 24e54fb5d7798e56a60692f5d29fce204ee198621d2de08a14fded3eaf271f44 | ACCEPT AS CLIP | Fixed: "schematic, not to scale", "one estimate" and "continents shown as today" are back to their former size. All words, timing, the eastward turn and "about 22-hour day" read correctly, at 390 px too. Minor note, not blocking: "continents shown as today" now sits higher than before, 17 px under the figure's line at 1920 (was 67 px). It does not touch or overlap. |
| 28 | a9d11de4e8757c8a885006c138a476f4183a537af0f59153e4622ccf3bec229d | ACCEPT AS CLIP | Both faults fixed. The Moon marker is back to its former size and "the Moon" stays clear (every second frame from 40 to 108). The Earth is now lit from the Sun's side and the light follows the Sun marker, from top to upper left. The Earth does not turn. Tag, "about 27 days" and timing are as before. |
| 30 | 96057a742a265c004ea300f697d6cb0240df94c81bc66dc62959e49e3d2a5edd | ACCEPT AS CLIP | Fixed: the circling Sun marker and its dashed ring are gone (no marker colour in any of the 381 frames). Meets the contract row: a plain Moon disc (fixed day and night shading), "about 29.5 Earth days", "−178 °C" to "+117 °C" marked "at the Moon's equator", "almost no air", tag "Case 3: no spin left". No temperature map or colour scale and no forecast. Words arrive as in the replaced clip and read at 390 px. |

## What was checked

- Each file's sha256 matches the value above and the pending row in `picture-fixes.json`; every frame decodes; frame counts are 278, 133 and 381.
- A 12-frame sheet of each clip against the accepted clip it replaces, plus close crops at 1920 and frames at 390 px.
- Contract v14 rows for the three shots' scenes. No pixels bright enough to be text in the top-right emblem area in any frame.

## Not checked

- Real-time playback, sound, and agreement with the voice as heard.
- Every frame by eye; the clips as assembled with the emblem and transitions.
