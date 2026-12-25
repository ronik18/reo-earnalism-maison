# Earth revision 4: clip review d (shots 2, 17, 22, 32, 38, 47, 48, 54, 55, 60; rebuilds after send-back)

Reviewer: independent model reviewer (clip review d)

| Shot | Full sha256 | Verdict | Reason |
|---|---|---|---|
| 2 | 85dad3aa628a4a3382f5c945317d6fde69980f54ccf8dc53077a2be407e7074f | ACCEPT AS CLIP | "(arrows: schematic)" clears the "air and sea" leader again and is brighter. The larger "rendered from satellite data" note is clean and clear of the globe and the emblem. |
| 17 | 74df070bb37658e774dadfcc5ec93fe5d1915b68f887375613c32bb230e93d77 | ACCEPT AS CLIP | "continents shown as today" is lower and clear of "about 22-hour day". No patch, step or ghost at the old place (checked at 40x luma boost, frames 60, 184, 277). |
| 22 | b5acd0409056dc268581e55abcada1aeb1ad339ce22ff0c8ac2f3eb08397bd2c | ACCEPT AS CLIP | "sped up, not to scale" is larger and clear of the schematic box. No dark patch seen beside it, boosted or not. |
| 32 | e3d97f74f0164c540854419112ce1106ef9e6cf9a5fdd93eb9f114003d8ff827 | ACCEPT AS CLIP | The dark bar and line beside "a sense of scale only" are gone. Larger and clean. |
| 38 | fd303a418158cbc1ddeda393af6db7cdd22b7a274ac0ada27dc578e7a614e29b | ACCEPT AS CLIP | The dark rectangle is gone. Note is larger and clean. One faint background star inside the old note box is carried about 23 px with the lettering; not noticeable. |
| 47 | 6719a1e98898882765a3f235398ac274ae36f3c5f0bee0e60468e6b3c771aeb0 | ACCEPT AS CLIP | The bright line above the Moon is gone (frames 106, 131, 155 viewed). "not to scale" is larger and clean. |
| 48 | af0cb78e169d6fa8154f141e62d03a76525f771fd43a8dae499a1c57d7558ca4 | ACCEPT AS CLIP | Larger note, no dark rectangle. I could not see the declared 5x9 px, 4-level mark near frame 16 at 1x or 2x, and a viewer would not. |
| 54 | e13bc978a92ca81ce169564795e985e61175570658f33c4f9c6797257c6c2707 | ACCEPT AS CLIP | The side-border stubs are gone. The panel foot only grows (measured on every frame) and is in place before "1,674 km/h" and the air/sea/core lines arrive. |
| 55 | d40d7a64676f1e607c95b009f4a494618859e20e337c3183752f02a89d3a1102 | ACCEPT AS CLIP | The note now grows leftward. Its gap to the lower "poles" is no smaller than before and nothing else is crowded. |
| 60 | 1d693e58e3950c7e33859218946d677d98f81b1f7277a93f8ec6e14db9354278 | SEND BACK | The minus sign and dot are gone, but the widened erase box also eats the y-axis foot tick. The chart drifts left, and from about frame 122 the box (to x=698) cuts into the horizontal stub at the foot of the axis. By about frame 280 to the last frame the whole stub (about x 686-698, y 684-690) is erased; the old clip has it. A chart mark visibly shrinks away mid-shot, which the hand-off does not mention. Fix: make the OPS[60] erase box depend on the frame: (634,676,698,702) on frames 0-100, (634,676,684,702) on frames 101-305 (minus right end at most 682 there, stub left end at least 686); then compare x 684-712, y 670-700 with the source on every frame. |

## Checked
- All ten pairs decoded in full with `-xerror`; frame counts equal the old clips; sha256 of old and new files match the rows.
- Luma and chroma differenced on every frame; changed note areas viewed old against new; one still per shot at 390 px wide.
- Label onset and duration in the changed boxes match the old clips; no blink or double fade measured.
- Nothing changed in the emblem box beyond coding noise. Wording and figures look unchanged in the frames viewed.

## Not inspected
- Nothing was watched in real time and nothing was heard; motion and pacing are judged by nobody here.
- Not every frame was viewed by eye; frames between the viewed stills were checked by pixel measurements only.
- Low-level differences away from the notes (lossy re-encode) were not examined frame by frame by eye.
- Contract v11 was not re-read scene by scene; the judgement rests on the content being unchanged apart from the listed fixes.
- The assembled master, joins to neighbouring shots and the emblem composite.

## Re-check of rebuilt shot 60 (25 December)

| Shot | Full sha256 | Verdict | Reason |
|---|---|---|---|
| 60 | 4f5024b80c877a522b0731a23d4fddcf0067347346935ba3c25db00b8cd92b15 | ACCEPT AS CLIP | All 306 frames decode. The axis foot tick matches the v18 clip on every frame, including 122 to the end. No minus sign or dot remains on any frame. The changes against v18 are those already passed. A very faint soft oval, about 3 to 5 levels of 255, is left where the minus sign's glow was: not seen at 1x, visible only when brightened (I did not note it in the first pass). |

Re-check limits: pixel differences on every frame and selected stills only; not watched in real time or heard.
