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
