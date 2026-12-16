# Plan review request: scene f01s008, Version 2 (paper edits, nothing approved)

Reviewer: independent of the author. Read-only. Do not approve; report findings to the principal.
Files: film/film-01/shots/f01s008.input.json (edited), f01s008.json (re-planned, unapproved), specs/world-bible.json,
specs/v2-f01s008/ (rows.json, compose.json, edit-spec.json), specs/replan-reference-v1/final-replan.md and .json.
Use `git diff` on the first and third files for before and after.

1. Shot 1 (before: medium shot, "one hand lifted in a grand sweeping gesture"; after: close-up, "chin raised,
   eyebrows high as he speaks grandly"). Check: the learned rule L102 (the word hand) no longer fires; the beat of the
   line (a proud boast) still reads; the close-up keeps the face on the frozen kurta sheet.
2. Shot 5 (before: "two men standing against the wall"; after: "two men from behind standing against the wall").
   Check: V2 (more than 3 faces) clears; the small white-haired figure on the chouki still counts as one face.
3. Shot 7 (before: Wan 1280x704 with two gesture actions, bundle "held at chest height"; after: glide, drift 0.03 /
   -0.04, bundle "tucked under his arm", actions removed). Compare with the final replan, which rejected the shot and
   split it at 34.524 s. It is deliberately NOT split. Reason: the cut rests on word positions estimated at an even rate
   and no listener has heard it. Check this reasoning, and the consequence: plan-shots now reports R1, shot 7 holds 6.5 s
   (29.18 to 35.70 s) with no legal cut and no Wan beat, a hard rule. Decide: split (listen first), or another remedy.
4. Neighbours. The frozen sheet is three men; the bible text now names them by what shows: the young neighbour (black
   hair, brown waist cloth, no chadar), the elder neighbour (grey-white moustache, cream chadar, holds the packet), the
   black-moustached neighbour (about 45, curled black moustache, beige chadar with maroon border). Check shot 3 (young
   plus elder), shots 4 and 8 ("about forty" = the black-moustached man, the nearest in age on the sheet) and shot 7
   (the elder, who holds the packet on the sheet). Check the text does not promise three chadars.
5. Hookah (shot 9). The plate shows a lit candle on the hookah and a dark window. Shot 9 now asks, in positive words,
   for a small clay tobacco bowl on top and plain bright daylight at the window. "No candle, no flame" is not written:
   a rows file has no negative field and naming the object risks drawing it. No other shot has a documented place for the
   correction; check whether shots 5 and 7 can show the hookah or the window and what then follows.
6. Bible. kailas everyday text now describes the kurta (formal text untouched). A `costume_states` list was added
   for kailas only (everyday: f01s008; formal: f01s020 to f01s023), because lint S7 refuses the edit spec without it.
   Check those scene lists and words.
7. Timing is unchanged in every shot (starts and ends); confirm in f01s008.json against f01s008.timing.json.
8. Unheard splits: none listed. Advice lines (P?, L12?, L103?) are not refusals; say whether any matters.
Also read: compose guards dropped for length (compose.json guards), and the 900-character instruction on shot 7.
