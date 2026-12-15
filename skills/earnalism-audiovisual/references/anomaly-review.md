# Anomaly review: the strict protocol

Owner, 9 Dec 2026: "Always be very careful and strictly review the character's edge area in the video, eyes, pupils,
hands, fingers, identity etc. and all other noticeable anomalies ... make no such mistake at all." The owner's earlier
finds on Thakurda (two pupils in one eye, a mole that came and went, a gaunt mother in one take and a childlike one
in the next, fused and extra fingers, outlines that thinned and shimmered while a figure moved) are the standard:
every one of them must be caught here, before an owner sees the cut.

The rule in one line: **doubt is a defect.** Unseen is `unassessed`, probably fine is `review`, and neither ships.

## Layers, cheapest first

| Layer | Catches | Tool | Verdict it can give |
|---|---|---|---|
| 1. Prompts and refs | hands in frame, crowds, lettering, shots the model cannot do | `shotlint`, plan review | must-fix before spend |
| 2. Stills | double/missing pupils, hand attachment, identity, anachronism | `facegate`, still hand gate, identity gate | fail / review / pass |
| 3. Takes | pupils over time, eyes off the face, morphing, LED glow | `facegate` (clips), `motiongate` | fail / review / pass |
| 4. Takes (outline) | outline loss, flicker, smear, fade round a figure | `edgegate` (in `shotscore` as `edges`) | fail / review / pass |
| 5. Take score | the above plus period, sync, adherence, technical | `shotscore` (pass >= 75; unmeasured is `review`; a certain fail regenerates) | per shot |
| 6. A person at full size | everything the gates do not model: fingers and joints, gaze direction, identity, age, marks, costume | the checklist in SKILL.md "Minute anomaly review", on enlarged crop sheets | ok / review / defect |

No layer replaces the next. A pass at layer 2 says nothing about layer 3: a clean still can melt in motion.

## What "looked at" means (layer 6)

1. Open the sheet, not a thumbnail: `qc/<scene>-faces.jpg` (face crops x3), `qc/identity/<scene>-<character>.jpg`,
   `<clip>.edges.png` for every edge `review`, and the contact sheet.
2. Play the take paused at the frames that matter: the first and last frame, every blink and turn, the start and end
   of every gesture (hands melt just before and after a gesture), and every cut-in.
3. For every character on screen, tick all of: two eyes with one round pupil each; pupils the same size and gaze;
   catch-lights matching; five fingers per visible hand with a thumb on the correct side and joints; no finger merged
   into a held object, cloth or the other hand; no extra limb or floating object; the dark outline unbroken from first
   to last frame; face the same as the bible's anchor at the bible's age; moles and marks exactly as the bible says;
   costume and jewellery as in the anchor; no lettering or numerals anywhere.
4. A hand hidden behind an object or out of frame is not `ok`: write "not visible" and treat it as unassessed for
   that frame only; if the hand is visible anywhere in the take, it is judged there.

## Verdict semantics

- `ok`: every item above was seen at full size on every character in the take. Nothing else is `ok`.
- `review`: something looks slightly off, or a gate raised a finding you cannot explain from the sheet. Look again
  at the next frame; if it still looks off, it is a defect.
- `defect`: any anomaly is visible in any frame, however short. The take fails; redo it (new seed, tighter prompt,
  a cleaner start still or `touchup`/`clip-touchup`). Do not trim around a defect that sits in the middle of the shot,
  and do not cover one with a dissolve or a caption.
- `unassessed`: not looked at. Counts as `review` in `shotscore` and blocks the cut being sent.

A redo that fixes one defect is checked for all the others again: fixes often move the fault (a regenerated hand
brings a new pupil).

## How a fix is chosen

| Fault | First fix | If it recurs |
|---|---|---|
| Double or missing pupil, wandering gaze | redo the still, then the take from the fixed still | shorten the take; frame the shot wider (the face smaller) or from behind |
| Fused, extra or missing fingers | re-prompt with the hands out of frame or hidden in a pocket, cloth or behind a prop | change the shot; never rely on a lucky seed |
| Outline thinning, shimmer, halo in motion | redo the take at the same still with less motion (`breath_min` up, calmer camera) | hosted reference clip (see `hosted-clips.md`), or a sketch shot |
| Identity or age drift | add or tighten the bible reference; the identity gate's sheet shows which feature moved | split the shot so one take holds one pose |
| Mole, mark or costume drift | name the mark in the prompt and the negative space around it | `touchup` on the still, `clip-touchup` on the take |

## Autonomy and the gates

The gates are calibrated to be careful: a finding is a `review` unless the evidence is large and persistent. The
protocol is stricter than any gate: a gate pass is a necessary, never a sufficient condition. Only a person
looking can mark `hands: ok`. Overrides (`picks/gate-overrides.json`, `{"edges:<key>": "<reason>"}`) need a written
reason and are logged in the title's `decisions.jsonl`.

## Calibration

`edgegate` thresholds are uncalibrated: they were set on synthetic clips and surveyed against the Thakurda clips
(see lessons LR-009). Every owner-found defect and every false alarm should be added as a labelled clip under
`references/calibration/` and the constants at the top of `eav/edgegate.py` re-fitted against them (`calibrate` does not cover this gate yet), with a test per change.
