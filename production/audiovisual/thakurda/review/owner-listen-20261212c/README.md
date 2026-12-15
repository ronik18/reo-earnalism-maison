# Owner listen, 12 Dec 2026 (c): narration fixes 6 and 8a-8e

These takes are staged, not imported. The film and live cut still carry the approved take set (148e3eb40c96).
Each clip plays the line as it is in the film (original take), then 1.2 s of silence, then the fixed take.
The words are the edition's, apart from the spoken forms the owner asked for. Captions follow what is spoken (8a and 8e).

| file | fix | original take, then fixed take |
|---|---|---|
| 8a-f01s001-t01-jamidarera.original-then-new.mp3 | 8a "জমিদারের" -> "জমিদারেরা" (0:33) | f01s001-t01 round 1, then round 2 (generation JoRyDXn9EZGgTrVHeCah) |
| 8b-f01s002-t01-t02-tailo.original-then-new.mp3 | 8b "তৈল" said "তৈলো" (both places) | f01s002-t01 r1 then r2 (UnNAcenQKkxtnjzOVUTK); 2 s; f01s002-t02 r1 then r2 (j4rPP6d3lxQBzOS6a4Fr) |
| 8c-f01s004-t02-boliya-pause.original-then-new.mp3 | 8c small pause after "বলিয়া" before "যে কম" | f01s004-t02 round 3 as approved, then the same take with +0.30 s of its own room tone (no new generation, no credits) |
| item6-8d-f01s005-t03-shunechhilum.original-then-new.mp3 | 6 / 8d "শুনে ছিলুম" -> "শুনেছিলুম" + small pause (5:50) | f01s005-t03 round 1, then round 3 (R859E4AEShoWMJ5I1m9m) |
| 8e-f01s005-t03-hoyni-to.original-then-new.mp3 | 8e "হয় নি?" -> "হয়নি তো?" | f01s005-t03 round 1, then round 3 (the same take as 8d) |

Measured from the waveform (silence below -38 dBFS) and the take alignments:

- 8a: before, জমিদারের 2.96-3.52 s, then a 0.46 s gap before এককালে. After, জমিদারেরা 3.20-3.84 s, then a 0.15 s gap before এককালে (4.32 s).
- 8b: t01 before, তৈল 11.20-11.44 s; after, তৈলো 10.80-11.12 s. t02 before, তৈল 2.84-2.96 s; after, তৈলো 2.72-2.96 s.
- 8c: before, 0.15 s of silence between বলিয়া and the breath before যে. After, 0.45 s, filled with room tone at -68.4 dBFS (the take's floor is -67.4 dBFS). No clicks and no digital silence.
- 6/8d: before, a 0.49 s silence inside "শুনে | ছিলুম" (7.90-8.39 s) and no pause before সে. After, "শুনেছিলুম" is one word with no gap, then a 0.68 s pause before সে (7.89-8.57 s).
- 8e: before, "হয় নি?" ends at 15.76 s. After, "হয়নি তো?" is হয়নি 14.80-15.04 s and তো? 15.07-15.28 s.

Using these takes needs four steps:
1. Import them as redo -u3.
2. Score them.
3. The owner listens to the whole new take set and approves it (v2 approval).
4. Rebuild scene-voice.
