# Plan review request: scene f01s008, Version 2, ten shots (paper edits, nothing approved)

Reviewer: independent of the author. Read-only. Do not approve; report to the principal.
Files: film/film-01/shots/f01s008.input.json and f01s008.json (re-planned, unapproved), specs/world-bible.json,
specs/v2-f01s008/ (rows.json, compose.json, edit-spec.json, baseline.json), specs/replan-reference-v1/final-replan.md/.json.
`git diff` shows before and after. plan-shots (no --approve): no hard code; only advice lines (P?, L12?, L103?, L104?, L106?).

1. Shot 1 (was medium shot, "one hand lifted in a grand sweeping gesture"; now close-up, "chin raised, eyebrows high as he
   speaks grandly"). Check learned rule L102 stays clear and the boast still reads.
2. Shot 5 (was "two men standing against the wall"; now "two men from behind standing against the wall"). Check V2 clears.
3. Shots 7 and 8, against the final replan (lines 32 and 113): old shot 7 (Wan) is now a glide, drift 0.03 / -0.04, bundle
   "tucked under his arm" (shot 7, to 34.52 s) plus a new shot 8, Kailas babu drawing himself up and smiling (34.52 to 35.70 s,
   push_in 0.04), words from the replan. Peak stays in shot 7 (33.2 s). Check the beats [8,8] and [9,9] and the embedded
   11 timing rows with the 0.15 s breath_min grant (cut inside the measured pause 34.4195-34.6289 s).
   OPEN before any film cut: the cut falls between estimated word positions ("গিয়া / তাঁহাকে"), no listener has heard it
   (`heard` not recorded, `qc` heard_splits would fail). Accepted for the stills of this proof only.
4. Neighbours, named by the bible's traits every time: the young neighbour with short black hair, a thick black moustache and a
   brown cloth tied round his waist; the elder neighbour with the grey-white moustache and cream chadar; the grey-haired
   neighbour with the curled black moustache and beige chadar ("about forty" dropped). Shot 3 = young + elder; shot 4 = grey-haired;
   shots 7 and 9 = the elder (the man who brings the tobacco is the one who speaks). The bible's neighbours "anchor" sentence now
   says the group sheet anchor-neighbours-default anchors the three men together and no single face is anchored alone.
5. Hookah (shot 10, was 9). The frozen plate shows a lit candle on the hookah and a dark window in a day plate (medium
   recorded defect). Shot 10 now asks for a small open clay tobacco bowl on top and bright white daylight at the barred window.
   The no-cast template was changed by hand to "lit by plain bright daylight" (see review fixes). OPEN: whether the candle and
   dark window return in shot 10 and in any wide shot (5, 7) that sees them.
6. Bible: kailas everyday text is the kurta (formal text untouched). `costume_states` was added for kailas only
   (everyday f01s008; formal f01s020-f01s024), both marked partial; lint S7 needs the list to exist, and checks only listed scenes.
7. Timing: every shot start and end unchanged except the split at 34.524 s; confirm in f01s008.json.
8. Compose: 10 items, 2 candidates, 20 images, 900-character limit reached on shot 7; guards dropped for length (compose.json guards).

## Review fixes applied (independent plan review, 16 Dec 2026; principal's decisions A to I)
- A Light: every subject ends "in plain bright daylight" (input and rows.json); no "warm daylight" remains.
- B Portrait (shot 2): "hung high on the plain wall beside the window"; hand edit: guard "add no living people, animals or
  lettering", clause "no faces or figures on coins, windows or fabric" and negative "figures in fabric" dropped for this item only.
  The negative still lists "faces on coins, faces in windows" and "extra people"; left as composed, flagged for the reviewer.
- C, D, E, F Shots 3, 4, 5, 6, 7, 9 reworded as decided (traits, five men from behind, "a little dry brown tobacco").
- G Motifs: the marigold garland on the portrait removed (the fidelity note rules out garlands); the packet is under his arm.
- H Hand edits in specs/v2-f01s008/hand-edits.json (13 rows): "Keep the place exactly as in the plate, lit by plain bright
  daylight" on items 2, 6, 10; "lit candle, flame, lamp, electric wire, sofa, cushion" appended to every negative; item 2 guard.
  Longest instruction 892 of 900 characters (item 5); nothing shortened. Still 10 items, 20 images; plan-shots has no hard code.
