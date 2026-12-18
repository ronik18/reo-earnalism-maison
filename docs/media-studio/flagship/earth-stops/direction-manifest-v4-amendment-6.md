# Shot plan v4, amendment 6: readings for composited plate shots (root, 17 December 2026; revision 3, 18 December 2026)

Status: DRAFT, revision 3, prepared for root to adopt. Not adopted. Revision 3 applies root's rulings on the third independent
review (`docs/media-studio/render/composite/evidence/review3-fix2-20261218.md`); its changes are marked [rev 3]. Revision 2 answers the independent re-review of the
fix-pass-1 proofs (`docs/media-studio/render/composite/evidence/review2-fix1-20261218.md`) and root's dispositions of
18 December 2026 in `production/audiovisual/earth-stops/decisions.jsonl`. Plan v4 (`direction-manifest-v4.md`) and amendments
1 to 5 are unchanged. No picture is accepted by this file.

Marks: **[kept]** the reading stands as in revision 1; **[changed]** rewritten or extended in revision 2 (what changed is said
in the line that follows it).

## Why

The first three composited plate shots (18, 29, 31) were built and reviewed independently
(`evidence/review-proofs-20261217.md`: 31 and 29 fit after fixes, 18 not fit, roll-out "go with changes"). Fix pass 1 rebuilt
31 and 29 and built 53; the re-review (`evidence/review2-fix1-20261218.md`) found 31, 29 and 53 fit after fixes and the
roll-out "go with changes". This amendment records the readings as they stand after both reviews, so the other plate shots are
built to one reading.

## Readings

1. **Plate credit.** [kept] Every plate shot carries the Basis string 'rendered from satellite data, not a live view or a
   photograph', also where a row's content column gives the shorter form (rows 31 and 59). One credit, one wording. It is set
   in two lines broken after 'satellite data,' (the break is the same on every plate shot).

2. **Cues and the reading tail.** [kept] A cue sits on its anchor word. It moves earlier only as far as the look spec's rule
   needs: a statement is fully visible for 1.5 s. For a composited label the entrance is 0.25 s, so the latest cue is 1.75 s
   before the shot ends (the diagram kit's 2.2 s belongs to its 0.7 s entrance and is not used here). Each forced move is
   written in the shot's notes.

3. **Shot 29.** [kept] The cut to the night side and 'how cold' land on the second "how"; 'that world would get' arrives with
   'how cold' (one event), because its own word falls inside the reading tail. Nothing of the night side appears while the
   voice says "hot". The panel grows with its words: no empty box waits on screen. [changed, additions only] Every word of the
   panel lies inside the panel box on every frame: the box leads, and each group of words wipes in behind the box edge, so no
   box edge cuts a word.

4. **Credit additions.** [changed: rewritten from the compositor's plate record, `credits.PLATE_RECORD`, which decides per
   plate and not per shot list. Revision 1 mixed two different credits and left out shot 36.]
   - 'night side lightened' is added for every shot that shows a plate whose night side the render lifts: PL-5, PL-9 and
     PL-10. In the record these are the shots 18, 19 (PL-5), 26 (PL-9), 27 (PL-10), 29 (PL-9 then PL-10) and 36 after its cut
     (PL-5).
   - 'stars invented' is added for a shot that shows a plate with invented star points. PL-7 and PL-8 are being re-authored
     with no stars (draft amendment 7 item 4), so the credit no longer applies to shots 23, 24 and 56. The only plate left in
     the record that carries invented stars is PL-11, so the credit applies to shot 34 alone. It is not a dead rule yet, but it
     ends if PL-11 is also re-made without stars; the entry is then removed from the record.
   - [rev 3] The record is keyed to the plate render used (its sha256), not to the plate id: until a starless PL-7 or PL-8 render
     is accepted and used, 'stars invented' stays on the shots that show the starred render (23, 24, 56).
   - Revision 1's list "18, 19, 23, 24, 27, 34, 56 plus 26 and 29" is withdrawn: 23, 24, 34 and 56 used plates with invented
     stars, not a lightened night side.
   - The place-only captions follow the record too: 'today's lights, for place only' with PL-9 and PL-10 (shots 26, 27, 29);
     'today's clouds, for place only' on shots 23 and 56 (shot 36 drops it, reading 11).

5. **Panels and the caption zone.** [kept] A panel the plan puts 'across the bottom fifth' is held above the viewer-caption zone
   (rows 929 to 1079), with at least 24 px clear above the zone. Applies to 13, 29, 34, 40, 42, 45, 46.

6. **Shot 40.** [kept; one addition] 'limiting case, not a forecast' is a label on the picture, not a case tag; the corner tag
   stays 'Case 3: no spin left'. Added: it sits in the top margin in the label role, and the four lower-third labels dim or
   leave as the next arrives, so that with the standing disclosure unit the shot never shows more than five rows (reading 10).

7. **Inset captions.** [kept; one addition] 'slow spin-down (schematic, not to scale)' is the inset's caption and sits with the
   inset: 'schematic, not to scale' from the first frame, 'slow spin-down' added above it at its cue [rev 3: in shot 18 the head is removed, see the paper edit of row 18]. The same placing holds for
   the inset captions of 16, 19 ('faster than rock can flow (schematic, not to scale, not a prediction)') and 37.

8. **Inset picture.** [kept] An inset cross-section follows look spec 11.3 like every other sectional picture: a shaded,
   curved cut-away with motion in the material, large enough to read at phone size. The flat disc of the first proof is not
   rolled out. The bulge is drawn only from its cue and its change is visible at phone size.

9. **Checks before building.** [changed] The compositor checks, before a shot is built: one new element in any 0.4 s (look
   spec 7); a cut on its own anchor word; and, new in revision 2,
   - every cue's anchor and plan time are those of the plan row's own cue list, read from plan v4 and not from the spec's
     copy of the row, so a spec cannot move a cut or a label to another word; an anchor written '[t]' is a time only where the
     plan row itself writes '[t]' (at 0.0, or inside a measured pause of timing-v4), never as a way to free a cue the plan ties
     to a word;
   - a cue is never later than its word, and a cue that shows text starts at least 1.75 s before the end of the shot;
   - arrivals on one frame count as one event only when they are one picture change (a plate cut with the words that come
     with it, or the pieces of one statement), and what a cue brings in is the text the plan row gives that cue (so a whole
     statement cannot be moved onto its first cue). A leader arrives with its label.

10. **Text on screen.** [changed] At most five rows of statement text at once: a row is one baseline, the case tag is not
    counted. The standing disclosure of a plate shot, that is the Basis credit, its additions (reading 4), and the plan's
    composite label and place-only captions, is ONE unit: one block in one place, at the credit floor (the look spec's 2.4
    per cent, 26 px cap; the kit's `credit` role is larger and is not used for it), on every frame of every plate, at full
    alpha. It counts as one item in the row count. It is never split across corners; [rev 3] the unit never repeats a phrase of
    four or more words, anywhere in it: where one unit covers a plate with the composite label (shots 26, 27, 29) the Basis
    credit and the composite label merge into ONE credit that keeps every element of both, 'rendered and composited from
    satellite data, / not a live view or a photograph' (root's decision of 18 December 2026, nothing is narrowed); the other
    lines ('today's lights, for place only', 'night side lightened') stay. The unit stands at least 24 px below the case tag. It lies in
    empty sky or beyond the limb, at least 24 px clear of the planet at every frame, so never over the lit face, the city
    lights, the crescent or the limb, and its contrast against what lies under it is at least 4.5. The check measures what
    lies under the unit on every frame, which covers every plate of the shot. Earlier statements dim or leave.
    [rev 3] For all other text: no glyph of any statement, label or caption lies on the limb or within 24 px of it on any frame;
    text the plan sets over the planet lies wholly on the night side or dark ocean, more than 24 px from the limb, at contrast
    4.5 or more; the check measures it on every frame like the unit (the words of a panel are held to it too: an opaque box does
    not hide the limb, and a rule that passes because a panel hides the limb is refused, root 18 December 2026). Ink boxes are per glyph.

11. **PL-13 is not used.** [changed: the reason, and what replaces the dissolve] Root dropped PL-13 on 17 December 2026 because
    its two proofs (a January Arctic with sea ice, the only ice data in the lane having no texture) were not fit; it was not
    dropped for render time, which is the condition decision N-10 names, so N-10's fallback applies as the plan states it.
    - Shots 36, 40 and 42 use crops of PL-6. They lose the "cloud layer at low opacity" of rows 36 and 40: PL-6 has none.
    - Shot 36 drops the caption 'today's clouds, for place only', and the compositor's list of shots that need it no longer
      holds 36. Shot 36 still carries 'night side lightened' after its cut, because it shows PL-5.
    - Shot 42's "ease to the cloud-free pole-on plate" becomes PL-6 to PL-6: a slow drift on one crop of PL-6, then, in the
      pause, a dissolve of 1.0 s between two different crops of PL-6 (a different centre and zoom, the second the crop the next
      section opens on). The dissolve is a plate-to-plate cross-fade of the two crops, nothing else moving at the same time.
    - N-10's "crop and camera path differ at every reuse" holds for 40, 42, 43, 45, 46 and 57.

No on-screen string is added, removed or reworded by this amendment except the credit form in reading 1, the merged credit of reading 10,
'rock and sea round out together' removed from shot 18 by the paper edit below, the added credit line
in reading 4 (a string the Basis already contains), the caption dropped from shot 36 by reading 11, and the stars credit
withdrawn from 23, 24 and 56 by draft amendment 7. No shot length changes; readings 2 and 3 move cues inside their shots.

## Revision 2, paper edit of plan row 18 (root's ruling, 18 Dec 2026) [changed]

Shot 18's last cue (`[sea]`, plan 14.8) keeps its action (both bulges round out together, drawn in the inset) and loses its
on-screen text 'rock and sea round out together': the narration says those words at that moment and the picture shows them, and
two statements cannot both be read for 1.5 s in the 12.0 s shot under the five-row rule. 'slowly enough for the rock to keep
pace' is no longer retired early and holds to the end of the shot. No shot length changes.

[rev 3] Further, in the same paper edit: the amber takeaway colour leaves shot 18 with the string (the shot has no amber).
The inset carries the takeaway without words: both layers are drawn bulged from the first frame, and the rock body and its
cut faces round out together with the sea, visibly at phone size (the cut-away's drawing is the vector lane's; shot 18 is
rebuilt only after it lands).

[rev 3, root's ruling of 18 December 2026, five-row rule stands] Shot 18 loses the head 'slow spin-down' (the statement 'slowly enough for the
rock to keep pace' and the dial tied to the inset carry it). It keeps 'rock can flow', 'schematic, not to scale', the statement and the
disclosure unit. Rows are met by sequencing, not by shortening: 'rock can flow' leaves 0.35 s before the statement's last line arrives
(cue 'pace'), after about 8 s of reading time, so no frame shows more than five baselines (statement 3, 'schematic', the unit; at 'rock can
flow' the statement is not yet there). The statement stays three lines at the look spec's note size: the two-line form is about
790 px wide and at most 485 px of night side lie clear of the limb (about 420 px of sky at the left); fitting it in the sky would take
about 910 px at the left and leave no margin for the inset. Three short lines also read better at 390 px.
