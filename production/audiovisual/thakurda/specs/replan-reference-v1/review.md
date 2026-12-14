# Review of replan.json (film-01, 94 entries), 14 Dec 2026

Read-only review. I checked the plans against reference-pipeline.md, `shotlint.reference`, `shotplan.check`, `motionplan.check`, the world bible and lexical-hazards.json. It includes the owner's contract update of 14 Dec 2026: minimax-h3 is now in reference_v1.tools (roles insert_object and environment_wide), the six f01s001 clips stay, and all 23 Wan shots become glides with no hosted promotion. Full verdicts are in review.json.

**Verdicts:** 51 approve, 25 approve_with_changes, 18 reject. One further item is a missed hazard that is not among the 94.

## 1. Eighteen Wan-to-glide changes break hard rules R1 and R2 (rejected)
`shotplan.check` refuses any shot that is not Wan and runs longer than 6.0 s (R1). Past 8.0 s it also fails R2. I re-ran it on the modified plans. These 18 shots fail R1, and 10 of them also fail R2:

f01s001#12, f01s005#11, f01s007#1, f01s008#7, f01s010#13, f01s011#16, f01s012#11, f01s014#9, f01s015#5, f01s017#8, f01s018#15, f01s020#12, f01s022#11, f01s024#5, f01s025#8, f01s026#10, f01s027#14, f01s028#5

`plan-shots --approve` would refuse every one of them. A hosted shot does not get around this, because R1 counts every shot that is not Wan.

**What to do instead:** split each shot into two glides at a `cut_at` inside the window given in review.json.
- The outer start and end stay the same, and each part is at most 6 s.
- Where a shot is the scene's peak, the part that holds `peak.at` must be at least 4 s long and keep the plants.
- A cut with no measured breath is an unheard split. A listener must mark it `heard`. Only f01s012#11 has a measured breath to cut on, at 39.38–39.95 s.
- Each second part needs a new still. That is GPU spend, which falls under the per-title cap.

The other 5 Wan shots are 6 s or shorter and are approved.

## 2. Linter dodges (approve_with_changes)
Some fixes delete the trigger word but keep the same picture:
- f01s021#4: the paper is still held at chest height.
- f01s021#7 and f01s022#6: the sprinkler and box are "carried against his chest".
- f01s010#6: he is still fanning himself.
- f01s016#5: the tray is "carried on her forearm".
- f01s010#3, f01s011#11 and f01s020#8: an arm is still reaching, swept or lifted in a medium shot.

The corrected text in review.json uses resting or folded hands, a tray resting on the hands, or drops the gesture. Every replacement re-lints clean.

## 3. Bible and coherence
- **Neighbour counts:** f01s005#10, f01s011#5 and f01s011#11 cut the neighbours to two. That contradicts the bible, where the `neighbours` ref means the three men together. The corrected text keeps three, seen from behind, which leaves one face.
- **Close-ups that cannot hold the composition:** f01s005#10 and f01s009#1 were made close-ups but still describe a doorway, garlands, a lowered hand and a packet. They stay medium shots, with the hands at rest.
- **Contradictory carriage:** f01s024#2 asks for "side view" while the carriage is "rolling away", which is a rear view.
- **Laughter, not breathlessness:** in f01s023#1 and #2 the beat is uncontrollable laughter, not being "winded".
- **Broken text:** f01s010#2 is missing a comma, and f01s028#6 reads "standing with in".
- **Cannons:** in f01s012#4 the cannons are now in side view in front of the breached wall, so they are not drawn muzzle-on.
- **Shot 5 vs shot 6:** f01s006#5 nearly repeats shot 6 (L7?) and makes three push_ins in a row (L4?). Kailas stays in the picture and the camera becomes a pull_out.

## 4. Hosted shots (after the owner update)
The cap holds: 6 hosted shots against a limit of floor(0.1 x 405) = 40. Each plan shot needs `motion_tool: minimax-h3` and a `motion_role`, which none has today:

| Shot | Role |
|---|---|
| 2 | insert_object |
| 7 | insert_object |
| 10 | insert_object (weak fit: the subject is a live kitten) |
| 13 | environment_wide |
| 14 | insert_object |
| 15 | environment_wide |

`motionplan.check` reports M1–M4 clean, and the adoption record holds each clip's start still. The artifact's optional Wan-to-hosted promotions are dropped.

## 5. Missed failures
- **Lint failures:** none. Running `shotlint.reference` over all 405 shots gives 69 findings on 66 shots, and the entries cover all of them.
- **Lexical hazard:** f01s018#4 says "a bald crown", which is the listed hazard and is not in the artifact. Use the bible's words instead: "a bald head, the top smooth bare skin". The same text is in f01s018.input.json. No other listed hazard word appears in any subject.
- **Pre-existing, not a fix issue:** f01s005#11 shows a young lad and an old man under the `neighbours` ref, which does not match that group's bible text (men of 30 to 60).
