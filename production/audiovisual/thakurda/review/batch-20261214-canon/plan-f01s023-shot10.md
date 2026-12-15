# Plan review: f01s023 shot 10 withdrawn from Wan, beats 12-13 and the peak moved to shot 11

Reviewer: independent read-only plan reviewer (Claude), 14 Dec 2026. I edited nothing except this file and ran no jobs.
Inputs: `film/film-01/shots/f01s023.input.json` (working tree compared with HEAD), `f01s023.json`, `f01s023.av.md`,
`clip-sources/f01s023-10-r2.png` (sha cd61f22a, 1344x768), the shot 11 still `stills/adopt-f01s023-stills-bfc148277a/f01s023-11--c1.png`
(sha 8df70b27, the same file as edit r2-06 c1), the neighbours (shot 8 `stills-ed96d9b7` c1, shot 9 adopt-bfc148277a c1, shot 12 `stills-ed96d9b7` c1),
`specs/world-bible.json`, `eav/shotplan.py`, `eav/glide.py` and `eav/film.py`.

## What changed
Shot 10 changes from a Wan shot (32.42-39.57 s, beats 11-13) to a glide (push_in, zoom 0.04, ease both) over beat 11 only (32.42-36.06 s, 3.65 s).
Shot 11, Kailas, now holds beats 12-14 (36.06-41.66 s, 5.59 s), carries the peak at 38.3 s, and has the plants [7, 9].
The generated `.json` and `.av.md` match the input. The plan is marked NOT APPROVED.

## (a) Plan rules: PASS
- I ran `shotplan.check(sp)` and `validate(sp)` in memory. Both return []. There are 0 Wan shots, so R12 holds.
- R1: the longest non-Wan shot is shot 14 (5.74 s); shot 11 is 5.59 s and shot 10 is 3.65 s. No gap is longer than 6 s.
- R3: 38.3 / 53.724 = 71.3 %, inside 70-85 %. The peak falls inside shot 11 (36.065-41.656), and that shot is 5.59 s, at least 4 s.
  Plants 7 and 9 both come earlier.
- Cuts: 36.065 s is the middle of the pause 35.77-36.36 after "কহিল—", which is a legal punctuated cut.
  Kailas appears 0.3 s before "আমার দাদামশায়".
- The only legal arrangement that keeps a glide at or under 6 s is the one used: the cut at 39.08 s would make shot 10 6.67 s long.

## (b) The picture follows the narration: FAIL for shot 10; PASS for shot 11
- Shot 10 plays under beat 11, "সুতীক্ষ্ণ বিদ্যুৎ বর্ষণ করিয়া কহিল—" (her eyes rained sharp lightning on me, she said).
  The still shows the opposite emotion: raised, knitted grieving brows, a closed downturned mouth and a meek, pleading face.
  Shot 9, just before it, shows angry lowered brows with a glint in the eye. So the cut 9 -> 10 flips her from fury to meekness exactly on "sharp lightning".
- The staging contradicts "আমার মুখের উপর" (onto my face). The narrator stands in the doorway behind her, and she faces the camera with her back to him.
  The plan's own subject text ("tear-filled eyes fixed on the narrator, fists clenched") is not in the still: she looks at the lens and neither hand shows (both are cut off by the frame).
  The tears do fit "সজল".
- Shot 11 (Kailas, smiling with worried brows, hands joined) under "আমার দাদামশায় তোমাদের কি করেছেন— কেন তোমরা তাঁকে ঠকাতে এসেচ—" is a faithful cutaway to the man she defends, and it carries the irony that he knows nothing.
  However, the shot 11 `subject` and `framing` do not describe its still. The text says a wide view from the bright lane, a three-quarter face, a bow toward a carriage, and dust.
  The still is a medium front view in an arched doorway with lit wall lanterns, hands clasped at the chest, and no lane or carriage.
  The lit lanterns are a weak cue against the bible's midday.
- The fidelity note still contains stale statements written for the Wan version: "the narrator ... drawn from behind in the Wan shot" (he faces us in the still) and "the Wan peak shot holds the turn of her eyes ... 5.9 s into a 7.15 s Wan shot".
  The amendment appended at the end is correct, but the earlier sentences now contradict it.

## (c) Stills on canon and free of faults: PASS with notes (I checked shot 10 at full size and 3x crops)
- Kusum's face: one clean face with no ghosting or doubling. The eyes are symmetric, with catchlights, wet lower lids and three tear streams (stylised light blue, non-blocking).
  The small black bindi is centred, the single long black plait comes forward over her right shoulder, and the oval face is plain. This matches the bible.
- Costume: the faded teal-blue sari has its end over the left shoulder. She wears one studded bangle where the bible has thin glass bangles, and the sari's narrow white border is not visible (white trim on the sleeve only). Both are minor and non-blocking.
  Shot 9 shows a drop earring and shot 10 none (a minor continuity point, inherited).
- Hands: neither hand is in frame. The right forearm runs out of the bottom edge, and the left wrist with its bangle is cut by the frame. There is no anatomy fault, but there are no fists either.
- Narrator in the doorway: a small figure facing us (the review legs-r2-03-05 marked this as an inherited, non-blocking difference from the spec).
  He has short black hair, a thin black moustache and no beard, a cream panjabi with the shawl stripe, and a white dhoti. The face is plain and neutral, with no distortion.
- Glyphs: the looped glyph in the right-hand wall frame was removed cleanly (the panel is plain at 3x). The left wall frame holds a pencil sketch of a face, with no letters in it.
  The top-left corner has a faint dark loop-and-line from a cropped wall sheet (x 0-27, y 0-75, about 7 levels above the wall). The glide's 1.03 base overscan crops x<20, and the push removes the rest, so it is non-blocking.
- Edges: there are no black bands. Edge rows and columns have a mean luma of 20-30, the top and bottom rows are textured (standard deviation 4-10), and the right edge is the flat dark wall (luma 23, not black). The r2-05 strips were cropped away.
- Setting (inherited, non-blocking under root's pick rule): the bed is a Western bedstead with turned finials and a quilt, not the bible's takhtaposh with a thin mat. There is a candle instead of the brass lamp, no shuttered window or bar of light, and dark wood walls instead of whitewash.
  This does match the bed already in shot 8, so continuity within the scene holds.
- Shot 11 still: the white pagri, the white side fringe at ear level, the white brows, the full white moustache and the clean chin are all on canon. The bald crown is under the pagri, which is correct for formal dress.
  The interlaced fingers are plausible, with nothing extra or fused that I can see at 3x. The jamajora has a non-canon green inner collar (minor).

## (d) Edit rhythm: FAIL (fixable)
- The peak lands on a pull-out. Shot 11 is `pull_out`, zoom -0.05, zoom0 1.17. In `glide.py` the near layer runs at scale 1.03 x 1.17 = 1.205, falling to 1.133.
  That cuts about 50 px off the top of the pagri at the start (about 32 px at the end) and the bottom of the clasped hands. The frame also opens up just as the accusation lands at 2.2 s into the shot, which deflates the peak.
  The zoom0 of 1.17 was meant to continue a tighter frame, but shot 11 enters on a cut, so nothing needs to be matched.
- The moves alternate at every cut from 9 to 12: pull, push, pull, push. That is mild but restless.
- There is no jump cut between subjects of the same kind: ECU eyes, then the two-shot medium, then Kailas medium, then the narrator's back view.
- Side note: `pan_x` and `pan_y` are pixels at 1080p in `glide.py`, so values such as 0.05 are effectively no pan anywhere in this plan.
## Integration conditions (not rule failures)
1. `_film_stills` takes key f01s023-10 from the latest pick, which is edit r2-05 c2 (sha 8dc44a0d) with the glyph and the 15-row strips.
   It does not take `clip-sources/f01s023-10-r2.png`, which is only the Wan start image.
   Adopt the cleaned file as the film still for f01s023-10 (an adopt job, as with adopt-f01s023-stills-*) and bind its depth map: `film_clips/film-clips-thakurda-f01s023-10-t4/depth/f01s023-10-r2.depth.png` exists. Otherwise set `flat: true`.
2. Remove the stale `"f01s023/10": "f01s023-10-t3-c1"` from `film/film-01/clip-picks.json`. It points at the rejected Wan take.

## Required changes
A. Shot 10 picture (b). Choose one.
   - A1 (preferred; it needs the applicable spending authority for one edit leg): edit f01s023-10-r2 c-only.
     Kusum's brows drawn down and together, eyes narrowed in a fierce glare, jaw set, lips parted in a cry. If the edit can do it, turn her head and eyes toward screen right and back over her shoulder toward the doorway; otherwise keep the head as it is.
     Keep the tears, bindi, plait, sari and narrator. Change nothing else.
     Plan: keep beats [11, 11], set the camera to `{"move": "pull_out", "zoom": -0.03, "zoom0": 1.06, "pan_x": 0.0, "ease": "both"}`, which opens to the narrator.
     The pull-back check gives 1.06 x (1 - 0.036) = 1.022, which is at least 1, so it passes.
     Rewrite the subject as "... turned toward the narrator in the doorway, glaring through her tears".
   - A2 (zero spend): swap the pictures of shots 9 and 10 and keep the timings.
     Shot 9 becomes beat 10 (29.71-32.42 s, "সজল বিপুল কৃষ্ণচক্ষের"), the two-shot still: medium shot, `{"move": "push_in", "zoom": 0.03, "pan_x": 0.0, "ease": "both"}`.
     Shot 10 becomes beat 11 (32.42-36.06 s, "সুতীক্ষ্ণ বিদ্যুৎ বর্ষণ"), the angry ECU with the eye glint: close-up, `{"move": "push_in", "zoom": 0.04, "pan_x": 0.0, "ease": "both", "flat": true}`.
     Peak plants become [7, 10]. The cost is that shot 8 (Kusum medium, crying out) cuts to Kusum medium grieving, which is a softer expression jump between two medium framings. A1 is better.
B. Shot 11 camera (d): `{"move": "push_in", "zoom": 0.03, "pan_x": 0.0, "ease": "both"}`, with zoom0 removed (the default is 1.0).
   The frame then tightens on his innocent face as the accusation lands; the pagri apex is cut by no more than about 15 px and the hands stay in.
   Keep peak `{"shot": 11, "at": 38.3}` and plants [7, 9] (or [7, 10] under A2).
C. Shot 11 text (b): `framing` "medium shot". Rewrite the subject to match the still: "Kailas babu in his white jamajora and white pagri, framed front-on in the arched doorway, smiling with anxious brows, hands joined at his chest, wall lanterns either side".
   Drop the carriage, lane and dust, or replace the still.
D. Fidelity note: delete or correct the stale Wan sentences (the narrator "from behind in the Wan shot", the "Wan peak shot ... 7.15 s").
E. Complete integration conditions 1 and 2 before the master build. After the build, check frames 0, 1.8 and 3.6 s of shot 10 and 2.2 s of shot 11 (the peak) in the master.
## Verdict
The new structure (shot 10 a glide, beats 12-14 and the peak on Kailas) is sound and passes R1-R3. As submitted, shot 10's picture contradicts its words: she shows meek grief, faces away from the narrator, and has no fists.
In addition, the peak lands on a pull-out that crops the pagri, and shot 11's text does not describe its still.

VERDICT: APPROVE WITH CHANGES. Required: A (A1, or A2 if no edit is authorised), B, C and D, plus integration conditions 1 and 2. I do not approve it as is.
## Re-review (scoped, 14 Dec 2026)
Scope: the coordinator's applied changes A2, B, C and D, root's L4 camera changes to shots 9 and 12, and the integration plan.
I compared the input with HEAD and regenerated `f01s023.json`. `shotplan.check()` returns []. The peak is shot 11 at 38.3 s (71.3 %), plants [7, 10].
- A2 applied correctly. Shot 9 (29.71-32.42 s, "আমার মুখের উপর সজল বিপুল কৃষ্ণচক্ষের") is the two-shot, medium shot, bible_refs kusum and narrator.
  Its tear-filled large eyes now sit on the words for tear-filled large black eyes.
  Shot 10 (32.42-36.06 s, "সুতীক্ষ্ণ বিদ্যুৎ বর্ষণ করিয়া কহিল—") is the angry eye close-up, push_in 0.04, flat. The glint in the eye lands on "lightning".
  The glare then cuts to the grandfather on the accusation. (b) now passes.
- B applied. Shot 11 is push_in 0.03 from base 1.03, with no zoom0. The pagri apex is trimmed by no more than about 15 px and the hands stay in frame, so the frame tightens as the peak lands. Passes.
- C applied. Shot 11 is a medium shot, and its subject (lantern-lit arched doorway, facing us, palms joined at the chest) matches the still. Passes.
- Root's camera changes:
  - Shot 9 is pull_out -0.03, zoom0 1.06, with depth. The pull-back check gives 1.06 x (1 - 0.036) = 1.022, which is at least 1, so it passes.
  - Shot 12 is pull_out -0.04, zoom0 1.06, flat. The check gives 1.06 x (1 - 0.048) = 1.009, which is at least 1, so it passes. The edge has little spare margin but no band.
  - The moves from shot 8 to 12 run push, pull, push, push, pull. No move is reversed against an identical subject, and none appears three times running. (d) passes.
- Accepted cost of A2: shot 8 (Kusum medium, crying out, fists) cuts to shot 9 (Kusum waist-up on the left third, grieving, a different background and the narrator added).
  The composition and scale change enough that this is not a jump cut. The softer expression is covered by "সজল". Acceptable.
- Integration plan: adopt cd61f22a as key f01s023-9 with the f01s023-10-r2 depth map, and 64e2de60 as key f01s023-10, then remove "f01s023/10" from clip-picks. This is correct.
  Confirm that the depth map was computed from cd61f22a, which is the Wan t4 start image of the same bytes.
  I did not review the adoption of f01s023-5 c2 from r3-03; it is outside this scope.
Non-blocking notes (text and zero-spend retouch only):
1. The fidelity note keeps three stale sentences:
   - "bowing to the carriage that is a speck down the lane": shot 11 no longer shows a carriage.
   - "peak plants the spring (shot 7) and the eyes (shot 9)": the eyes are now shot 10.
   - The old "Review fixes applied" shot numbers, "shot 11 a back view of the narrator", "13 ...", "14 ...", which are now shots 12, 14 and 15. These predate this change.
   Correct them when convenient. They do not change any picture.
2. Shot 9's subject says "one bar of light", and shot 10's says "a single bar of light across them". Neither still has one: one has candle light and the other a warm background. These are text-only mismatches.
3. The eye close-up still (64e2de60) has no bindi and has a drop earring. Both were already in the film (they were listed as inherited in legs-r2-03-05) and this change does not add them.
   The cut from the two-shot (bindi visible) to the close-up (none) was also next to each other before the swap.
   A zero-spend CPU retouch that paints a small black bindi between the brows is recommended but not required.

RE-REVIEW VERDICT: APPROVE. Nothing blocks. The notes above are optional.
