# Earth, version 7 second pass, lane c: clip review of twelve rendered clips (25 December 2026)

Reviewer: an AI model working as a separate reviewer agent. I made none of these clips. Nothing was watched in real
time and nothing was heard. This is a clip check, not acceptance of a scene or of the film.

Clips: `production/audiovisual/earth-stops/media/composite-master-v22c/`. Frame numbers are local to the shot, 24 fps,
first frame 0.

| Shot | sha256 | Verdict |
|---|---|---|
| 15 | 295d084836adab016b3a52fbb4c0a599892ff702a941d993492766c1392b954f | ACCEPT AS CLIP |
| 16 | 0a4bb7d0b75cc90817cd49527cce965c26c60ff1508e31c32057af313c25192c | ACCEPT AS CLIP |
| 18 | 90a1a173505a697f71bb9711526983060e91080f2c2a29bf8883cabcad030084 | ACCEPT AS CLIP |
| 19 | e0ff54581160f59bd70c9c893f955f892b725487c6e07871297252391bf44fa5 | SEND BACK |
| 26 | b278f05b2a92897d59a4cc2b3ffcfadb40266491717270b425155c74cae09a57 | ACCEPT AS CLIP |
| 27 | 79ae725f32714e5584648360707e4fbc2d8e47f6e73182c70d43306987f4724a | SEND BACK |
| 29 | a9e79c73f42e19995a4b631b578f458498e329cd381a932037cc9e8f7a275cb7 | SEND BACK |
| 36 | d2e53f735fbf22bb102d324852ad89ad96182d08611fc85f04347d6517ea68a2 | ACCEPT AS CLIP |
| 37 | a5ac94c9806c07d55b119ca2d61c176a70185859b8b8bab7e5418132b85bfc0b | ACCEPT AS CLIP |
| 38 | 0c15448dad816ad0de0ce46a3ccce40937d7712a72a9992f654b49fe3a071dd7 | ACCEPT AS CLIP |
| 42 | f422f3d7444e46b028d9419c061d8620e3add4cafe8e3d5913b37c764980d7f9 | ACCEPT AS CLIP |
| 43 | 3f71f5250ec56ab9e5c165e4b74ee5338fc95254bc8c650b9bcf27aca7e7e29a | ACCEPT AS CLIP |

## Sent back

### Shots 27 and 29: night comes from the wrong side (high)

In 27 (about frames 6 to 20) and 29 (about frames 40 to 93) night spreads from the east edge of the globe westward.
That is today's rotating Earth. With no spin left, the day side drifts east, so night must come from the west: the Sun
rises in the west and sets in the east. The picture contradicts the case tag, the narration's subject and the scene's
own point (es06; LR-055). The cause is in `master-v22c/scripts/s_night.py`: the sun goes from front-left to back-left
(azimuth about -50 to -138 degrees).

Smallest fix: in `earth()`, turn the sun eastward, azimuth -50 + 180u degrees (through the front to back-right),
instead of blending to `LNIGHT`. The first frame and shot 26 do not change. Labels and timing do not change. Render 27
and 29 again.

### Shot 19: a map of land and sea stays up after the sea has moved (high)

The inset globe carries today's coastlines, unchanged, while the sea ring moves poleward (arrows from about frame 180,
"relative to the land" from 217 to the end). es04 must not show "A map of land and sea after the water moves poleward".
The solid is also drawn round, so the end state is an even shell of sea on a round rock, which reads like the slow case
(LR-058). The audit's fix for P06 asked for Earth maps here; the frozen row governs.

Smallest fix: draw the inset solid as shaded, lit rock with no coastlines, slightly wider than tall (the bulge it keeps,
exaggerated), so the sea ends deeper toward the poles. Ring, arrows, labels, timing and background globe do not change.

## Accepted, with notes

| Shot | Notes (none needs a re-render) |
|---|---|
| 15 | Cloud caption from frame 0; tag shrinks to the corner; dial without numbers; the globe turns east and slows. |
| 16 | Radii, "about 21 km" and "schematic, not to scale" present. "6,378 km" crosses the inset's rim and, late, the amber fill; it stays readable (low). "about 21 km" holds about 1.6 s (low). |
| 18 | "rock can flow" and "slowly enough / for the rock / to keep pace" arrive with their words; both outlines round a little; lightening credit present. |
| 26 | Case 3 tag, composite and lights notes, then one rule at a time. "rises in the western sky" was accepted at proof stage. |
| 36 | Title, question, "spin: none" and cloud caption; globe held still. |
| 37 | Flow, then currents, then field; no field lines. "and those currents" sits close to the globe's edge without touching it (low). |
| 38 | Core still liquid and moving across the cut; eastward spin arrow, axis and columns; 37's sentence clears by about 2.3 s. |
| 42 | "Not answered: a core with no spin" on a still pole view. |
| 43 | Leaders do not cross. The Moon moves prograde and the bulges point at it within a few degrees. "far side" starts at frame 166, ahead of the word "far" but at the start of its own phrase, as the proof review ruled. |

## Checks and limits

- All twelve: hash matches; full decode with no error; 169, 362, 288, 279, 91, 41, 101, 159, 191, 131, 146 and 211
  frames, equal to `master-v22/edl/edl-v22-master.json`; 1920x1080, 24 fps; each manifest's code and input hashes match
  the files.
- The emblem box is dark sky on every frame. No unexplained frame-to-frame jump or flicker was found.
- Pictures were judged from sampled frames (mostly one third size, some crops at full size), including label arrivals.
  Title-safe and text overlap were judged on those frames, not on every frame. Smoothness of motion was not judged.
- Reading-time items already ruled open (26 and 27, among others) are not counted again here.
