# Lessons from the independent reviews (film 1 "Thakurda", f01s001-f01s028)

What the independent reviewers raised again and again. Read this before a paper edit; the measurable ones are `shotlint`
advice (L1-L11) and print when `plan-shots` runs.

## Pictures (FLUX stills, 180-token prompt)
- Positive-only: "no horses" draws horses. Say what is there ("slack traces on the floor"), never what is not (L8).
- Concrete and drawable: "hidden sorrow", "sceptical eyebrow", "as if the house still lived" cannot be drawn. Use
  "eyes glistening, a closed-lip smile, gaze lowered".
- At most 2-3 people. A bible group line ("three men with a tobacco packet") draws three men: give a one-person shot its own
  bible entry or use a close-up of one face.
- Hands to faces, reflections, mirrors, glints garble (L10). "Hands resting on his knees" is safe; arms-only framings
  ("chest and forearms") avoid the face.
- A tilted balance is drawn level: show the heavy pan as the content (coins low, sheet high) and check the still.
- Lettered things (ledger, plate, sign, coin) are "plain", "blank-faced", "unlettered" (L3).
- A person word needs `bible_refs` (L6); a shadow-only shot needs none, or the builder draws the man.
- Motion words ("swinging", "flying", "crumbles") are not still pictures: describe the held moment.

## Wan shots (5B model)
- One filmable gesture per action; every figure already in frame; nothing enters, nothing touches, no hands to faces.
- Faces, hands or a climax: 1280x704 (about double the cost of 896x512). Beats with no face or hands may stay at 896x512.
- The action that carries the story must land in the first clip (a clip is about 5 s; the second starts near 5 s).
- Put the Wan on the beat that cannot be cut (an unpunctuated clause over 6 s) when it is also the right beat.

## Sound, light, layers
- A bed (lane ambience, room tone, rain, birdsong) runs under a whole run of shots or not at all (L9); sfx only for visible sources;
  a visible flame needs flame sound and the reverse (L5); no crowd murmur on a lone figure.
- One light family per run (L11); end a scene in the light the next one opens in; no dusk-morning-dusk flipping.
- A dissolve only between layers; present = story time, memory and imagined only where the text says so (L1, L2).

## Story and continuity
- The picture says what the words say (R7): "none was my equal" is not a level balance; "I never greeted him" is not a bow.
- The father is never drawn (objects stand for him); no named persons the book does not name; no lettering or numerals.
- Props follow the text: no invented ancestors, boys, garlands, crowds; a prop held in one scene is held in the next.
- A repeated motif must change (R8); neighbouring shots and scenes must not repeat a composition (L7).
- Match neighbours: the same window open or shut, the same carriage far or near, the same dress (formal dress without the shawl
  when the text puts it elsewhere).

## Timing
- Cut only in a measured pause. A pause shorter than 0.15 s at -38 dB is cut only under a recorded `breath_min` (0.05-0.15,
  `grant_breath.py`); where a pause is long enough but its middle leaves a shot a few milliseconds over 6 s, set `cut_at`.
- Split rows put their words at an even rate: pictures may sit about 1 s off their words; the fidelity note says so.
- The peak sits at 70-85 % of the scene on a word or a measured pause (so the music silence falls on it), is at least 4 s long,
  and is planted by an earlier shot. When the real turn lies outside the window, keep the best in-window beat and note it.

## Process
- Draft in parallel, review independently, apply fixes, re-plan, approve: about 6 sonnet agents per 20 scenes covers a film.
- Re-planning an approved scene drops its approval: never re-run plan-shots on an approved scene without meaning to.
- Keep briefs and scripts in the skill (`references/briefs/`, `software/scripts/`), not in a scratch folder.

- Swapping a negative for another word that cannot be drawn ("silent", "dark blue", "no horses" -> still names horses) fails
  the same way: say what is visible ("closed-lip smiles", "a deep blue square of dusk sky", the pole resting on the floor).
  A crop is stated by what fills the frame ("the frame ending at his ankles"), not by what is absent.
- Do not re-plan a scene whose stills are already generated for a lint nicety: the stills bind to the shot's words.

## From the first stills round (film 1, 5 Dec 2026: 68 stills, gate fails measured by software/scripts/gate_summary.py)

- Of 44 scene stills, 5 hard-failed (an `anachronism:` note, not `possible anachronism:`): exterior street and house views drew
  electric cables, lamp "threads" read as cables, a brass bowl on its side read as a gas cylinder. Name the period object
  exactly and give the sky and walls: "bare lime-plastered walls, open clear sky above the roof edges, an iron oil street lamp
  on a bracket"; "short curled pieces of silver zari thread"; "a wide shallow brass lamp dish with a ring of wick-cups".
- `possible anachronism:` notes (spotlight on a lamp, plastic) are advice for the pick, not a redo. Redo only a hard fail.
- A hard `modern eyeglasses` note on a character whose bible entry lists spectacles is a false positive: leave the bible
  alone and tell the owner at the pick (a gate override is the owner's).
- Anchors: run `software/scripts/anchor_check.py` before the owner picks. A candidate with no detected face makes the identity
  gate `not_run`; frame anchors facing the viewer, chest-up, hands out of frame (hand-detached notes came from hands on canes).
- A redo is a new stills job per scene (a film-wide job reads one spec per scene), 3 candidates, new seeds, same bible lines;
  a spec in `specs/stills-<scene>-redo*.json`; ask for 3 candidates with `job stills --candidates 3` (an item's own `candidates` key is ignored, and a one-candidate redo that fails again wastes the round). Never edit a shot's words for it when its stills exist: the stills bind to the plan.
- Redo round 1 (5 Dec 2026) failed again for f01s003 shots 2, 5, 6: I had added "an iron oil street lamp on a bracket", and the still drew
  wires across the sky and a modern streetlamp. A street lamp or bracket invites wires: leave lamps out of exterior street views, and
  describe the roofline ("straight roof edges against a clear empty sky"). Look at a failed redo before the next round (one image).
- Settle a batch's observed CU pro rata to the reservations when Colab shows only the total balance drop; say so in the report.
- Redo round 2 worked once the lamp was gone and 3 candidates were drawn: of 9 stills, 4 had no hard anachronism (every shot had one).
  Three candidates per redo shot is the default for a hard-fail redo; one candidate is a coin toss the gate loses about half the time.
