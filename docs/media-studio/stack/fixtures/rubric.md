# Rating rubric, version 1 (DRAFT, frozen with the fixture set)

The machine-readable form is `rubric.json` (`eav.benchmark-rubric/1`). Where the two differ, the JSON file is the rule and
this page is corrected.

## What a rater is given

A review packet and nothing else: the fixture's prompt and checklist, the reference where the fixture has one, the
critical-defect list (`critical-defects.md`), this rubric, and review copies named by random ids. No model name, price,
provider, request id, file date or generation order. A rater who recognises a maker from a mark or a habit of the output
sets `blinding_break` to true, says in one line what gave it away, and still rates the take.

## Order of work on one take

1. Watch or listen to the whole take twice at full size before writing anything.
2. Checklist: answer every item `yes`, `no` or `unclear`, from the output alone.
3. Critical defects: mark each defect that applies to the task `present`, `absent` or `unclear`. `unclear` is never
   counted as present.
   Video and video edit: CD-01 to CD-11. Image edit: the same without CD-07. Audio: CD-10, CD-11 and CD-12.
4. Scores: one whole number from 1 to 5 on every dimension that applies, `na` on the others. Whether a dimension applies
   is set by the rule in the table, not by the rater's taste.
5. One note of at most 200 characters, optional.

## Dimensions

A score of 2 lies between the anchors for 1 and 3, a score of 4 between those for 3 and 5.

| Id | Dimension | Applies to | 1 | 3 | 5 |
|---|---|---|---|---|---|
| Q1 | Cinematic quality | video, video edit, image edit | Flat or ugly: muddy light, no clear subject, the look of a failed render | Competent: clear subject, acceptable light and framing, nothing memorable | Film-ready: deliberate composition, light and depth that a viewer would take for directed photography or finished animation |
| Q2 | Accuracy against the checklist | video, video edit, image edit | Fewer than half of the checklist items are answered yes | Most items are yes; at most one is no and it is not of kind `factual` | Every checklist item is answered yes |
| Q3 | Reference fidelity | only when the fixture has a reference | The supplied frame, image or clip is not recognisable in the result | Recognisable, with visible drift in shape, colour or layout | The result keeps the reference exactly where it should and changes only what was asked |
| Q4 | Motion naturalness | video, video edit | Motion is absent, jerky, floating or mechanically wrong | Motion is plausible with one or two stiff or sliding moments | Weight, speed and follow-through look like the real thing or like deliberate animation |
| Q5 | Temporal coherence | video, video edit | Objects flicker, morph or swap; the take does not hold together | Stable overall, with small shimmer or a brief wobble in detail | Every object, texture and light source stays itself from the first frame to the last |
| Q6 | Character consistency | only when the prompt names a person or an animal as a subject | The person or animal changes face, age, build or clothing inside the take | The same character throughout, with small drift in a detail | The same character in every frame, and the same as the reference where one was supplied |
| Q7 | Emotional effect | video, video edit | The take carries no feeling, or the wrong one for the prompt | The intended mood is readable but thin | The intended mood is plain and would hold a viewer |
| Q8 | Prompt adherence | video, video edit, image edit | The named subject or action is missing or replaced | Subject and action are right; setting, camera or style departs from the prompt | Subject, action, setting, camera and style all follow the prompt |
| A1 | Intelligibility and pronunciation | narration only | Words are lost, wrong or mispronounced so that a listener stumbles | Every word is understood; one or two sound odd | Every word is clear and said as a native speaker would say it |
| A2 | Naturalness | audio | Robotic, flat or plainly synthetic | Natural for most of the take, with a synthetic moment | Indistinguishable from a good human recording or a real sound |
| A3 | Fidelity to the request | audio | The words, language or sound are not what was asked | What was asked, with a wrong pace, tone or small extra sound | Exactly the words or the sound asked for, at the asked length and tone |
| A4 | Technical cleanliness | audio | Clipping, dropouts, hiss or artefacts that a listener notices at once | Clean on a laptop speaker; a flaw is audible on headphones | Clean on headphones from start to end |

## Pairs

For a pair the rater sees two takes of one fixture, placed left and right by the order seed, and answers one question:
"Which take would you put in the film?" The answer is `left`, `right` or `none` (no preference). A reason of at most 200
characters is optional. Each take of the pair is also rated alone by the steps above; the pair answer is given after both.

## What is derived, never judged

- First-pass acceptance of a take, computed by script from the sheet:
  - video, video edit, image edit: no critical defect marked `present`, and Q1 at least 3, and Q8 at least 3;
  - audio: no critical defect marked `present`, and A3 at least 3, and A4 at least 3.
- Mean score: the mean of the scores on the applicable dimensions; `na` is left out.
- A rater never writes "accepted", "better" or a rank. Those words come from the counts.

## What each arm may rate

| Arm | May rate | Limit that goes into every table of its results |
|---|---|---|
| Owner | every task | one person; a result is that person's preference |
| AI-blind | video, video edit, image edit | it reads sampled frames, not playback: Q4, Q5 and CD-07 are judged from frame strips and labelled "from sampled frames". It does not rate audio at all: it cannot hear. Its results are AI-assessed, never human preference |

The Bengali line (`D-A-2`) is rated on A1 and CD-12 only by a Bengali speaker. Without one, those two cells are left
empty and the report says so.

## State, 16 December 2026

Written by the principal, not yet used: no take exists, so no anchor has been tried on a real clip. The wording is a
draft until the fixture set is frozen. The anchors may be corrected after the dry run on synthetic clips and before any
paid stage, never after a paid take has been rated.
