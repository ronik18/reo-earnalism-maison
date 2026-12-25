# Clip review, Earth flagship, v20a re-made clips (25 December 2026)

Reviewer: independent model reviewer (Claude Sonnet 5.6, a subagent started only for this review). I am not the maker of these clips and did not read the makers' hand-off notes before writing these verdicts.

I judged stills and frame sheets, not real-time playback or sound.

| Shot | sha256 of the clip viewed | Verdict | Reason |
|---|---|---|---|
| 6 | cefbd7076d1f7bfa1326ba5a0b6e8898a75b710fce49c7f8378bc6b9281a53d1 | ACCEPT AS CLIP | Same words, layout and timing as the clip replaced. The grade is greyer (ground, bus, box). The slate box has less contrast than before but still reads at 390 px. |
| 7 | 8e9395e5bcf5b7278066156a43cc6db9e53d995922c8ec1a6333147311cfbcf0 | ACCEPT AS CLIP | A moving rendered Earth: the clouds drift across all 226 frames. Words and timing match the predecessor at the sampled transitions, and "1,674 km/h" arrives with the spoken figure. The rendered-not-photograph and time-lapse captions are present. The clouds are thinner and greyer than before. |
| 9 | 366b140bb55af9c5cb99000ea0cb42ad80724041f5fc65cde64ef4ffa980d6ea | ACCEPT AS CLIP | Same words and layout: "same starting speed", "east", three equal arrows. Greyer grade, consistent with shot 6. The top-right "east" stays clear of the emblem area. |
| 10 | e724f5a34d45c4836ec2066e464b091c2d7ba8d46c7e3745691cc22ef76b4d1c | ACCEPT AS CLIP | Same text and bar lengths, consistent with the narration (465 m/s, 100 m/s, more than 4x, a starting speed and not a forecast). The new globe shows Arctic ice and reads correctly. |
| 11 | 418ddfb28aa8804b021239cb49894ead4a140b2b6af59fa2fe0f6487a6db5e30 | ACCEPT AS CLIP | Same text (nothing flung into space, escape speed, 24 x). Arrows are anticlockwise in the north-pole view, which is correct. |
| 12 | 7d2f4d6a3f10014373932cfa2bc6a014feab8f251b75a69cae6c3705b553e922 | ACCEPT AS CLIP | Same text, including the zoomed 0 to 0.5 per cent scale and "about a third of a per cent". Legible and unclipped. |
| 14 | 4977b505f330f7439f5a61478aafc892e5079350710a6e9c1d8370bb61c79b47 | ACCEPT AS CLIP | Same cutaway, labels and arrows as before. "schematic, not to scale" is present. |
| 16 | c0bff2ea43b28127b2f7513e9b19e9d826fefebb552f18e76a62b0fd144e447b | ACCEPT AS CLIP | Better than before: larger inset, "6,357 km" centred on its radius, the stray underline gone. 6,378 km, 6,357 km, about 21 km and "schematic, not to scale" all read. |
| 17 | 8729fd527bb0479d8c3d1cff6b6c39c1141e703775481b8a01bdf683530d0487 | SEND BACK | PI-0225: "schematic, not to scale", "one estimate" and "continents shown as today" are about 22 per cent smaller than in the clip replaced, for as long as they are on screen (frames 0 to 277 for the continents line). "continents shown as today" is about 600 px wide at 1920, against about 770 px before. Restore the previous size. The globe, eastward turn and "about 22-hour day" are right. |
| 20 | b53a2a8bbc0ef91e4080e1024978e683e35765c3c0860daf1aeb674c6a311f1b | ACCEPT AS CLIP | Same words and layout. "schematic, not to scale" is slightly larger. The globe's soft halo still passes behind the start of that label, as in the predecessor; it stays legible. |
| 21 | 38347153c6d557678cd274f596dcbe6a85af800740df1403e15165dd968b1269 | ACCEPT AS CLIP | Same words (Today, 23 h 56 min, 24 h, angle exaggerated, not to scale). The Earth's lit side faces the Sun. |
| 22 | 8786cadb0ad061d8e6f1a1a10a3aa79e77e88f5cd86f4b2b930005c21bb41e23 | ACCEPT AS CLIP | Same words and timing. The lit side follows the Sun marker; the inset is labelled schematic. |
| 25 | 510113a09a08f515ee7fe3bef9b460f4525624b7d908c000f0275dd8336a67a6 | ACCEPT AS CLIP | Same words and layout, including both "not to scale" notes and the check mark. Legible. |
| 28 | fb0ba7c9336c101ebafbd721c4f55aa031eb4d0f50241c5cd9b82094e8de8b8e | SEND BACK | (1) New defect: the Moon marker is now about twice its former diameter and covers the tops of letters in the label "the Moon", about frames 60 to 82 (clearest at 61, 70, 73 and 82). The replaced clip keeps the label clear. (2) Frames 0 to 132: the Earth's lit half faces left while the Sun marker is at the top, unlike shot 22 where the light follows the Sun. The old clip had this too, but the much larger Earth now makes it plain. Shrink or offset the marker and light the Earth from the Sun. |
| 30 | cc5fd3582b641aa6f906d1c15d824bb48dccb7e930d07fc784145e421f9b8838 | SEND BACK | Scientific error: the Sun marker circles the Moon (about frames 140 to 228) while the Moon's lit half stays fixed on the left. About frames 152 to 216 the Sun is below, to the right of or above the disc and the light does not follow. This is inherited from the replaced clip, not a regression. Sweep the terminator with the Sun, or remove the circling marker (the contract row asks for a plain disc). Words and values are correct. |
| 32 | 822ecfc19df47ad9689c9cee74c296b91b08e0b36f2f798f3897b5d837c61eb8 | ACCEPT AS CLIP | Same words and bars (about 29.5 days, a year, about 12 x, a sense of scale only). The small closing note matches its former size. |

## What was checked

- All 16 files match the sha256 in `production/audiovisual/earth-stops/master-v20/inputs/picture-fixes.json`; every frame decodes, and frame counts match that file.
- Frame sheets of at least 12 frames per clip against the replaced version; shot 7 on all 226 frames; selected frames at 1920, 960 and 390 px.
- No text seen in the top-right emblem area. No agency is named as a speaker or owner of a statement.

## Not checked

- Real-time playback, sound, and agreement with the voice as heard. Narration agreement rests on the word times in `timing-v7.json`.
- Frames between the samples, except in shot 7.
- The clips as assembled with the emblem and transitions.
