# Independent review: Thakurda f01s008 shot 4 reaction paper edit (PR 142 comment 7850397953)

Reviewer role: independent creative and technical review for the integration owner. Implementer: Codex (WS-B2).
Read-only review: no checkout, no edit, no commit, no paid or provider call, no network except `git fetch`.
Pictures were inspected by a model, not by a human viewer.

## 1. Files and patch verification

Branch `codex/literary-v2-20261217`, head `75b2a22694cd011a55ad19376351002956ee7e92` (base `f5e72173`); the head adds
only these two files (475 lines).

| File | sha256 (verified) |
| --- | --- |
| `production/audiovisual/thakurda/prove/shot4-reaction-paper-proposal-20261219.json` | `9435541568086892bf831ef84523587ccea99735a07b15b0ee8fad68a267521e` |
| `production/audiovisual/thakurda/prove/shot4-reaction-paper-validation-20261219.json` | `fcfccacacbacbb608f734aed5b143324b4bcfd719d1728f89959d2a380767ca4` |

Every source pin I re-read matches its recorded sha256: `f01s008.input.json` `e26300ad…`, `f01s008.json` `76fa8931…`,
`f01s008.timing.json` `4f744c29…` (identical at `ab933110` and at the head), `rows.json` `dbaee95e…`, `source.json`
`16b9e37b…`, `world-bible.json` `e9431d17…`, `contract-v1.json` `76fc5a4c…`.

Patches applied to an in-memory copy with an independent RFC 6902 implementation (test + replace). All `test` guards
pass. Full structural diff before and after:

- `f01s008.input.json`, `/shots/3` only:
  - `subject`: the over-the-shoulder two-shot → "the rightmost neighbour of the frozen group sheet, a man of about45
    with short ash-grey hair, a curled black moustache and a beige chadar with maroon border, in head-and-shoulders
    reaction close-up, grinning warmly as he attends to Kailas babu seated off screen on the established chouki side,
    in plain bright daylight"
  - `framing`: "medium shot" → "close-up"
  - `bible_refs`: ["kailas", "neighbours"] → ["neighbours"]
- `specs/v2-f01s008/rows.json`, `/shots/3` only: the same `subject` and `framing`, and `cast` ["kailas-everyday",
  "neighbours-default"] → ["neighbours-default"].
- Nothing else changes in either file: beats [5, 5], camera (drift, zoom 0.03, pan_x −0.04), motion glide,
  transition, sound, `location` kailas-room and `tod` day are unchanged; the other nine shots, the timing rows, the
  `breath_min` grant and the narration are byte-identical. This agrees with Codex's validation file.
- Not yet affected but downstream: the generated `f01s008.json` (plan `bec22920…` approval) must be regenerated and
  re-approved after an independent plan review, as the proposal itself says. Its approval does not carry over.

Record issues found:

1. **"about45"** is missing a space, and it would go straight into a prompt. **"ash-grey"** is new wording: the bible
   says "short grey hair". Use the bible's words.
2. The validation file's schema is `eav.root-literary-paper-review/1` and it carries a `verdict`, but it is the
   implementer's own self-check, not root's review. Rename it (for example `eav.implementer-paper-self-check/1`) so it
   can never be read as the reciprocal review.
3. `coverage_comparison[shot 4].source_coverage` says "Distinct middle-aged grey-haired black-moustached neighbour
   calls him Thakurddamashai". The source says no such thing (see 2.1). This is plan coverage and must be labelled as
   such. The same applies to acceptance test 3 ("specific … neighbour remains distinct") and stop rule 1 ("any of the
   three neighbour identities loses necessary source coverage"): the source requires no three identities.

## 2. Source, cast and staging

### 2.1 The text

Source paragraph `74d0f9fb-534f-4712-aed3-e2c91997af58` ends on shot 3 (10.518–15.489 s):
"সকল লোকেই তাহাতে প্রশ্রয় দিত এবং বিশেষ আমোদ বোধ করিত।"

Shot 4 (15.489–19.163 s, voice 15.489–18.989 s) carries the opening of paragraph `f276b75f-ace1-4e02-99a6-119b7bf688b7`:
"পাড়ার লোকে তাঁহাকে ঠাকুর্দ্দামশাই বলিত"

Shot 5 (from 19.163 s, voice 19.338–23.629 s): "এবং তাঁহার ওখানে সর্ব্বদা বিস্তর লোক সমাগম হইত;"

The same paragraph goes on to give the quoted invitation to "পাড়ার কেহ না কেহ" (someone or other of the
neighbourhood). The plan gives that line to the elder neighbour (shots 7 and 9).

The subject of the shot 4 clause is collective ("পাড়ার লোকে"). Its action is naming ("বলিত"). The person named is
Kailas babu ("তাঁহাকে … ঠাকুর্দ্দামশাই").

### 2.2 Is a single neighbour's close-up source-faithful?

Yes, as an illustration, but with a correction.

- It does not invent a person the production has not already drawn. The third man is a member of the frozen
  neighbours sheet (`97fe4147…`). The approved plan's history shows an earlier independent review asked for "a
  neighbour close-up on the quoted line", and the 16 December paper edit names the neighbours in shots 3, 4, 7 and 9
  by their sheet traits. One neighbour standing for "the neighbourhood's people" is ordinary synecdoche, and nothing
  in the text contradicts it.
- It does give him a weight the text does not. The scene input's own note says "the neighbours are a loose group with
  no single face", and he appears nowhere else in the film. He is a plan choice, not a source requirement (record
  issue 3).
- **The edit as written drops the action.** The old row had him "mouth open mid-greeting"; the new row has him
  "grinning warmly as he attends to Kailas babu". A silent listener shows neither the named person (Kailas is off
  screen) nor the naming. Contract R-VIS-04 is mandatory: "Each picture shows what its narration says at that
  moment: the named person, action, object and place." As written, the shot is at best "merely generic" for this
  clause. Restore the address: he is speaking to Kailas babu off screen.

### 2.3 Eyeline and cutting with shots 3 and 5

From the existing candidates, the scene's geography is consistent. The neighbours look screen-right toward the
chouki: in shot 3 (`0e202be7`) both men face right with the chouki edge at the right; in shot 7 (`85995263`) the elder
stands at left in profile facing right, with Kailas seated at right; in shot 9 (`81b12c89`) the elder looks up and to
screen-right.

The paper edit only says "the established chouki-side eyeline". Write it out: looking screen-right and slightly
upward (Kailas sits higher, on the chouki).

Pose risk: the identity crop shows this man in three-quarter view facing screen-left, at night. The generation must
turn him and relight him while keeping his identity, which is exactly where earlier rounds lost him.

Cut 3→4 (neighbours looking right → one neighbour looking right) is a same-direction cut. It keeps the geography but
gives no reverse. Cut 4→5 goes to the wide shot from the doorway (`669dbc9d`), where Kailas is small, seated and
facing the camera. Kailas's face is then off screen from 4.45 s (end of shot 1) to 29.18 s (shot 7), over a clause
that names him.

### 2.4 Head to head with M1 (Kailas babu's reaction, from my earlier assessment)

| | Codex paper edit (neighbour close-up), as modified | M1 (principal's reaction) |
| --- | --- | --- |
| Fidelity / R-VIS-04 | Shows the subject and, once restored, the action; the named person is off screen | Shows the named person; the action and the collective subject are carried by the cut from shot 3 |
| Invention | A plan choice, not a source need; no new person | None |
| Anchor | Pixel-exact crop of the sheet: decoded RGB `aff4898d…` reproduced locally from `97fe4147` with box [865,295,1130,615]. Only 265×320, at night, facing the other way | Full-size individual anchor `0b7f0e29` and room plate `a48d434b` |
| Convergence evidence | The persistent HIGH in rounds 4a and 5 was this man's identity: black hair instead of grey. In `49e06eab` he already dominates the frame and still has jet-black hair. A single subject removes the two-body defects but not that cause. What is new is conditioning on one man rather than the three-man sheet, which plausibly attacks the hybrid; it is untested | Single-Kailas stills already exist with no HIGH (`a74ed6cf`, `ba407fad`); the identity risk is lower |
| Continuity / redundancy | Shot 9 is already an elder-neighbour close-up speaking: two neighbour close-ups in one scene, acceptable since they are different men. Three shots running without Kailas's face | Kailas already has a single close-up (shot 1) and a single medium whose beat is "breaking into a pleased smile" (shot 8). M1's pleased reaction would pre-empt shot 8's beat and make three Kailas singles: a real weakness I under-weighted before |
| Geography | Same-direction cut; no reverse | Shot and reverse across 3→4; sets up the address |

**Verdict on M1: it does not fall, and it is no longer clearly better.** Both are acceptable with conditions. M1 is
lower risk on identity and stronger on "the named person". The paper edit is stronger on the action, avoids
duplicating shot 8 and follows the earlier independent review's own fix. I now rank them as equal alternatives.

Do not settle the choice by argument. Put one candidate of each into the single bounded leg the proposal already
foresees: two candidates, the same cost as the one leg I proposed before. Judge both against the criteria in
section 4, and keep the one that passes. If both pass, prefer the neighbour close-up, because it keeps shot 8's beat
for shot 8.

What would change my view:

- toward the paper edit alone: a free test showing that conditioning on the crop alone keeps grey hair (for example, an
  existing still conditioned only on the crop, if one exists);
- toward M1 alone: the 3→4→5 contact-strip reviewer cannot tell who is being addressed in the neighbour close-up, or
  the shot 8 beat is reworded so the duplication goes away;
- against both: a sequence reviewer finds that cutting away from the gathering on this clause breaks it.

## 3. The named stills and references

From the proposal (`existing_candidate_inspection_inputs`, `frozen_reference_bindings`, `identity_derivative`). All
were opened from files already in this checkout, with hashes matched. None was pulled from the private store.

| Item | sha256 | Opened | Observation (model viewing) |
| --- | --- | --- | --- |
| shot 1 c1 (round2a) | `ba407fad49f3…` | yes | Kailas standing in front of the chouki, not seated; good face; only usable as identity evidence |
| shot 1 c2 (round2a) | `a74ed6cfe2f7…` | yes | Kailas seated, gentle smile; the chouki is slatted, unlike the carved chouki of shots 3, 5 and 7, and the chadar stripes read peach, not grey (two continuity defects) |
| shot 3 c1 (round3d) | `0e202be74821…` | yes | young and elder neighbours on the mat, both looking screen-right; chouki edge at the right; sets the eyeline |
| shot 5 c1 (round4b) | `669dbc9d28de…` | yes | doorway wide: five men from behind, every head white or bald, so the young black-haired neighbour cannot be among them (continuity medium); Kailas small, seated, chadar with grey stripes |
| shot 7 c1 (round4a) | `85995263faed…` | yes | elder at left facing right, Kailas seated at right on a carved chouki facing left; confirms the screen geography |
| shot 9 c1 (round3b) | `81b12c89cbe0…` | yes | elder neighbour close-up looking up and screen-right, mouth open: the template for a neighbour close-up in this scene |
| anchor-kailas-everyday | `0b7f0e29b716…` | yes (earlier) | full-size individual anchor |
| anchor-neighbours-default | `97fe41471f64…` | yes | three men, night street, candles |
| plate-kailas-room-day | `a48d434b007c…` | yes (earlier) | textured room plate; night window and candle on the hookah (carried defects) |
| identity crop | `014e6dd906502fb5…` | file not present; content reproduced | decoded RGB `aff4898d…` matches the record exactly when cut from `97fe4147`. Ash-grey hair, black moustache, beige chadar on the left shoulder, three-quarter view to screen-left, dark night background |

Nothing named in the proposal remains unopened. Root does not need to fetch anything for this paper review. The PNG
bytes of `014e6dd9` were not checked; only its decoded pixels were.

Measured on the crop (CIE L*, 0–100): hair median about 53, moustache median about 17, frame mean about 40, which is
night. The daylight scene stills measure a frame mean L* of 67–78 (shots 1, 3, 5, 7, 9).

## 4. Rejection criteria for the first visual proof

Common to either method (any failure rejects the candidate):

1. Independent canon review: 0 HIGH. Every MEDIUM is listed, and none may be about identity, the chouki or light.
2. Daylight: frame mean L* ≥ 65, matching the 67–78 of the scene's daylight stills; no flame, candle or night window.
3. Style: line and palette match the room plate and the chosen neighbouring shots; a blind reviewer does not flag it
   off-style (R-VIS-03).
4. Delivery: native generation at the scene's still size (1328×1328). The candidate is not an upscaled or pasted crop,
   checked by SSIM ≤ 0.85 against the crop resized to the same box.
5. Exactly one visible face. No hand, limb or mouth artefact.
6. A 3→4→5 contact-strip review with the timing, by an independent reviewer: the address is readable and no cut breaks
   the geography.
7. A clean still is only still evidence. Motion, narration, captions, sound, the scene and the film each still need
   their own acceptance.

Neighbour close-up (the paper edit, modified):

- Hair: median L* of the scalp hair ≥ 45 and at least 20 L* lighter than the moustache. The crop measures 53 against
  17; the failed `49e06eab` has jet-black hair and would fail this test.
- Curled black moustache, beige chadar with maroon border on his left shoulder, collared white shirt. An independent
  reviewer judges him the same man as the crop.
- Looking screen-right and slightly up; mouth open as if speaking.
- Head-and-shoulders: face height 35–60 % of the frame height.

Kailas reaction (M1):

- Bald crown, a white tuft above each ear, white curled moustache, standing-collar kurta, chadar with two grey stripes
  on the left shoulder (anchor `0b7f0e29`).
- Seated on the carved chouki of shots 5 and 7, not the slatted one.
- Looking screen-left and slightly down.
- The expression and framing are visibly distinct from shot 1 (close-up, proud) and shot 8 (medium, drawing himself
  up, pleased).

Stop rule: if both candidates fail, the scene stays on HOLD and goes back to the owner with the measurements. There is
no third method in the same leg, no composite and no rewording-only retry.

Authority (unchanged): the paid leg needs the owner's own words, because the contract's `iterations_max` 3 is spent
and the record says "No further round without the owner's words". The regenerated plan needs an independent plan
review and new approval hashes. No reference is re-frozen.

## 5. Disposition of the paper edit as written: MODIFY

Required before it is accepted as a paper edit:

1. Restore the action for R-VIS-04: he speaks to Kailas babu off screen (mouth open on the address), not "attends".
2. State the eyeline: screen-right and slightly up, matching shots 3, 7 and 9.
3. Use the bible's wording ("short grey hair") and fix "about45".
4. Relabel the shot 4 `source_coverage`, acceptance test 3 and stop rule 1 as plan choices, not source requirements.
5. Rename the validation file's schema so it is not mistaken for root's review.
6. Name M1 (Kailas babu's reaction, conditioned on `0b7f0e29` and `a48d434b`) as the paired alternative in the same
   single leg, with the criteria of section 4 fixed before generation.
