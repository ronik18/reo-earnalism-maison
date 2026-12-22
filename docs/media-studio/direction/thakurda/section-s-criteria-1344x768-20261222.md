# Thakurda V2, f01s008 shot 4: the rejection criteria restated for 1344×768

Written 22 December 2026 by root's direction lane, as the maker of this restatement. Nothing here accepts a
picture, and no picture exists yet. It is item (e) of `section-s-runbook-20261222.md` (section 4.1) made into its own
file, with one correction to that section's table, named at the end.

Review: a reviewer who did not write it re-read the first version of this file (sha256
`ed967c2de13ba03fd9f67f7423d18bf07e8cf55454973540cc791a2d77d3ab14`) against the quoted text and accepted it:
`docs/media-studio/supervision/section-s-plan-read-20261222.md`, section 4 and section 5 (commit `475662d4`). That
read also ruled on three points this file had left open. This version carries those three rulings (marked "Ruling"
below) and changes no number and no other sentence of section 2; its sha256 therefore differs from the one the read
names, and the reader of this version checks only that the marked passages say what the read says.

Whose rulings they are: the three passages marked "Ruling (independent read, ...)" are the independent plan read's
rulings, and root, as the integration owner, has adopted them as written. They are not the owner's words and widen
no authority of sections S and T; they bind the judging of the two candidates because root adopted them here.

Named limits of the dispatch, written here so that they are known before it. They change no criterion below and
no authority. First: the tool stops a runtime, records its termination and lets the run settle only when that
runtime was identified at its allocation (its endpoint, from the entry the allocation request wrote, among the
listed ones). A runtime that was never identified (a request with no known answer, a request that was cut off, a
start with no answered attempt even if no request left, a driver that stopped before the identification, a listing
that never showed the job's endpoint) is never stopped by the tool, never identified afterwards, and no listing,
empty or not, is taken as its termination. It is bounded by its watchdog if that was armed, and otherwise by
nothing in the code. The state is then unresolved: the reservation stays open, and nothing is settled, voided,
replaced or requested again. The only way out of an unresolved state is the owner's decision after a person has
checked the account's sessions and usage and ended there any runtime of the job; no code path leads out, and the
second line simply ends after an unknown answer. Second: the allocation is refused while the local store of
sessions already holds an entry of the job's name, or cannot be read; the tool deletes nothing there. Third: the
proof of the CPU-only qualification stands only while the watchdog's text, the arm cell, the allocation client,
the SDK and the route are the ones it was made with; a change to any of them needs a new qualification before the
dispatch. Fourth: when the card that was allocated has less memory than the job needs, nothing is generated and
the runtime is stopped and shown gone, but the one authorised run is still consumed: no void exists for that case
in the code, and any further run is the owner's to authorise (section S). Fifth: a runtime is identified only by
the driver run that made its allocation request, so a later run of the allocation step requests, arms and
identifies nothing, writes the start mark only for a matched identity already on record, and otherwise leaves the
state unresolved as described under the first limit.

What it is for: the owner authorised one run of two candidates (section S) and then a picture size of 1344×768 in
place of 1328×1328 (section T). The criteria both candidates are judged by were written for a square picture. Three
of their sentences cannot be applied to a 16:9 picture as written. This file says how each is applied, so that the
rule is fixed before generation and not chosen after the pictures are seen.

## 1. The original text, quoted

Source: `docs/media-studio/supervision/literary-paper-edit-review-20261218.md`, section 4, lines 157 to 197 (file
sha256 `488a03eea792e906d51861a688603c61a2def79060ad7843917d5babc6a077d1`). The literary workstream holds the same
section as `FIXED_SECTION4_CRITERIA.md` in its section S proposal folder (sha256
`9aba910a66b6567b4faffda48041c21cd904794351688e97d20ba3fb1f1cfa9a`). Neither file is edited by this restatement.

> ## 4. Rejection criteria for the first visual proof
>
> Common to either method (any failure rejects the candidate):
>
> 1. Independent canon review: 0 HIGH. Every MEDIUM is listed, and none may be about identity, the chouki or light.
> 2. Daylight: frame mean L* ≥ 65, matching the 67–78 of the scene's daylight stills; no flame, candle or night window.
> 3. Style: line and palette match the room plate and the chosen neighbouring shots; a blind reviewer does not flag it
>    off-style (R-VIS-03).
> 4. Delivery: native generation at the scene's still size (1328×1328). The candidate is not an upscaled or pasted crop,
>    checked by SSIM ≤ 0.85 against the crop resized to the same box.
> 5. Exactly one visible face. No hand, limb or mouth artefact.
> 6. A 3→4→5 contact-strip review with the timing, by an independent reviewer: the address is readable and no cut breaks
>    the geography.
> 7. A clean still is only still evidence. Motion, narration, captions, sound, the scene and the film each still need
>    their own acceptance.
>
> Neighbour close-up (the paper edit, modified):
>
> - Hair: median L* of the scalp hair ≥ 45 and at least 20 L* lighter than the moustache. The crop measures 53 against
>   17; the failed `49e06eab` has jet-black hair and would fail this test.
> - Curled black moustache, beige chadar with maroon border on his left shoulder, collared white shirt. An independent
>   reviewer judges him the same man as the crop.
> - Looking screen-right and slightly up; mouth open as if speaking.
> - Head-and-shoulders: face height 35–60 % of the frame height.
>
> Kailas reaction (M1):
>
> - Bald crown, a white tuft above each ear, white curled moustache, standing-collar kurta, chadar with two grey stripes
>   on the left shoulder (anchor `0b7f0e29`).
> - Seated on the carved chouki of shots 5 and 7, not the slatted one.
> - Looking screen-left and slightly down.
> - The expression and framing are visibly distinct from shot 1 (close-up, proud) and shot 8 (medium, drawing himself
>   up, pleased).
>
> Stop rule: if both candidates fail, the scene stays on HOLD and goes back to the owner with the measurements. There is
> no third method in the same leg, no composite and no rewording-only retry.
>
> Authority (unchanged): the paid leg needs the owner's own words, because the contract's `iterations_max` 3 is spent
> and the record says "No further round without the owner's words". The regenerated plan needs an independent plan
> review and new approval hashes. No reference is re-frozen.

The owner's words that change the size (`docs/media-studio/OWNER_AMENDMENTS_20261222.md`, section T). Asked "Should
Thakurda shot 4's two candidates be generated at 1344×768 instead of the 1328×1328 named in the criteria?", the
owner answered:

> Approve 1344 by 768

## 2. The restated text

Everything in section 1 stands word for word except the sentences below. Where a sentence could be read two ways
at 16:9, the candidate must pass **both** readings.

**Criterion 4, size.** For "native generation at the scene's still size (1328×1328)" read: native generation at
exactly 1344×768 (width × height), the size the owner approved for these two candidates. No other size is accepted:
not 1328×1328, not 768×1344, not a rounded or resized picture. The job, the notebook and the importer hold this as
one constant and refuse anything else (a returned picture of another size is held, not imported). The other
pictures of the scene stay 1328×1328; this criterion no longer says the candidate has the scene's still size, and
what follows from that for the look of the cut is judged under criteria 3 and 6, which are unchanged.

**Criterion 4, paste test.** "SSIM ≤ 0.85 against the crop resized to the same box" has one placement at a square
size. At 1344×768 the test is the **highest** SSIM found over all of these, and that highest value must be ≤ 0.85:

1. the comparison picture resized to the whole 1344×768 box (the sentence as written);
2. the comparison picture scaled, keeping its proportions, to the candidate's height (768 rows) and compared at
   every horizontal position across the candidate's width, in steps of at most 8 columns;
3. the same, scaled to the candidate's width where that placement exists.

The comparison picture is the neighbours crop for the neighbour candidate (the crop the spec derives from the frozen
neighbours sheet). For the principal's candidate, which the original sentence did not cover because no crop is
involved, the same test is run against the principal's frozen sheet (the anchor) and against the room plate the
candidate is built on.

Ruling (independent read, section 4): the 0.85 limit **binds** for the principal's sheet and is **reported only**
for the room plate. The candidate is built on that plate, so the room is meant to be recognisable in it and a high
similarity to the plate does not show a paste. The plate figure is still measured and written down, and the reviewer
must still look at the figure and the seat for a pasted or untouched region; that look can reject the candidate
under criterion 5 even when every number passes.

**Neighbour close-up, face height.** "Face height 35–60 % of the frame height" is applied to every frame the
sentence can mean, and the candidate passes only if it holds for all three:

1. the native picture: face height between 35 and 60 % of 768 rows, that is 269 to 460 rows;
2. the first delivered frame of the shot (1920×1080, after the title's own cover fit and the shot's planned move);
3. the last delivered frame of the shot, the tightest moment of the move.

With the move as planned (drift, zoom 0.03, pan −0.04) the delivered frame shows about 734 of the native rows at the
start and about 708 at the end, so readings 2 and 3 together allow about 257 to 425 native rows. All three together
allow about 269 to 425 rows, which is 35.0 to about 55.3 % of the native height. The figures for readings 2 and 3
are estimates from the plan: the measurement on the two rendered frames decides, and if the move is changed the
frames are measured again.

**Criterion 2, daylight.** "Frame mean L* ≥ 65" is measured on the native 1344×768 picture, as the 67–78 benchmark
of the scene's stills was measured on native stills. The value on the first and last delivered frames is also
reported; a delivered frame below 65 is a finding for the continuity review (criterion 6), not a pass.

**Criterion 5, one face.** "Exactly one visible face" is judged on the native picture, so a second face that the
delivered frame would crop away still rejects the candidate. The artefact clause is judged on the native picture at
100 % and again on the delivered frames.

**Kailas reaction, framing.** "Visibly distinct from shot 1 … and shot 8" is judged on delivered frames, where the
three shots are seen at the same size: shots 1 and 8 through their own planned moves from 1328×1328 stills, the
candidate from 1344×768.

**Choosing between two passes.** Ruling (independent read, section 5): if both candidates pass every criterion,
the superior cinematic treatment is chosen, as the owner's authorisation says; if they are equal, the neighbour
treatment is chosen, because the principal's reaction sits close to the pleased beat of shot 8. This fixes the
tie-break before the pictures exist. It changes no criterion and passes nothing: a candidate that fails is not
chosen because the other one failed too.

**Measuring before the run.** Ruling (independent read, section 4): the script that measures the paste test, the
face height and the daylight value is tried on one existing still of the scene before the run, which costs nothing,
and its readings on that still are kept with the script's sha256. The same script, unchanged, then measures both
candidates, so that no reading is chosen after the pictures are seen.

Not restated, because size does not enter them: criteria 1, 3, 6 and 7; the hair, costume, eyeline and mouth lines
of the neighbour; the identity, chouki and eyeline lines of the principal; the stop rule; the authority paragraph.

## 3. Why this is a restatement of size and not a relaxation

Strictly, as the independent read puts it, this is the size change plus tighter readings, not the size change
alone: the only number replaced is the picture size, and every other change makes a sentence harder to pass.

| Sentence | What changed | Why nothing is loosened |
|---|---|---|
| Criterion 4, size | 1328×1328 becomes 1344×768 | The owner's own words name the new size. The requirement itself (native generation, exactly one size, no upscale) is kept, and is enforced by code rather than by inspection. |
| Criterion 4, paste test | one placement becomes the highest of several | The original placement is one of the set, and the limit is the same 0.85. A candidate that passes here passes the sentence as written; the reverse is not true. The principal's candidate gains a test it did not have. |
| Face height | one frame becomes three | Both possible meanings of "frame" are required, at the same 35 and 60 %. The allowed band is the intersection, about 269 to 425 native rows, narrower than either reading alone (269 to 460, or about 257 to 425). |
| Daylight | measured where the benchmark was measured | Same number, same kind of picture; one more reading is reported. |
| One face | judged on the larger picture | A face outside the delivered frame is counted, which the delivered frame alone would miss. |
| Principal's framing | judged where the viewer sees it | Same sentence; the comparison is made at equal size. |

No number in the criteria is changed except the picture size. No criterion is removed, made optional or turned into
advice. The stop rule and the authority paragraph are untouched: if both candidates fail, the scene stays on HOLD
with the measurements and there is no further paid attempt. Section T is a size decision only: it is not media
acceptance, not a waiver of the frozen contract and not permission to publish, and the frozen contract file is not
edited.

What the size change does make harder, and is left to the unchanged criteria to catch: a 16:9 picture between two
square ones may be drawn with a different line weight or texture (criterion 3, blind style read against shots 3
and 5 at the same magnification), and it fills the delivered frame differently from its neighbours (criterion 6,
the timed 3→4→5 strip). A candidate does not pass those because it is the approved size.

## 4. Correction to the runbook's table

`section-s-runbook-20261222.md`, section 4.1, gives the face-height line as holding on the first and last delivered
frames only ("about 33.5 to 55.4 % of the native height"), and the paste test as aspect-preserving placements only.
Read strictly, the first would admit a face of 257 to 268 native rows that the sentence as written (35 % of the
picture) rejects, and the second leaves out the placement the sentence names. This file adds the native-picture
reading to the first and the whole-box placement to the second.

One line here is weaker than the runbook's table, and the independent read has now decided it: the table asks
SSIM ≤ 0.85 for the principal's candidate against the anchor **and** the plate; this file binds the limit for the
anchor and reports the plate comparison, with the reviewer's look at the figure and seat. The original sentence
covers neither (it speaks of "the crop", which only the neighbour's method has), so both are additions. The read's
ruling is the one in section 2. Where the two files differ, this one stands.

## 5. What is still owed before the pictures are judged

- Done: the independent re-read of the first version against section 1 (see "Review" at the top). Owed for this
  version: a check that the three marked rulings are carried as the read gives them, recorded with this file's
  sha256.
- The measurement script for the paste test, the face height and the daylight value, written and tried on one
  existing still of the scene before the run (free), its readings kept with the script's sha256, and then used
  unchanged on both candidates.
- The numbers in section 2 that depend on the planned move, re-derived from the rendered frames.
