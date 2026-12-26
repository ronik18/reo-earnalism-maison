# Independent review: Section S paper plans for Thakurda V2 f01s008 shot 4

Reviewed: branch `codex/literary-v2-20261217`, commit `734f6992723716c3ac16a4a81c550aba19ccbaca` (PR 142 comment
7852261474), base `893100c479edd2ca07096341bfeaa97fe5141387`. Authority: owner amendment section S
(`docs/media-studio/OWNER_AMENDMENTS_20261218B.md`, sha256 `0344361d…c31` on the work branch).

How it was reviewed: read-only. `git fetch`, `git show`, `git diff` and `git archive` only. Nothing in the repository
was edited, and no paid, provider or network call was made beyond the fetch. Media was not opened again for this
review; the picture observations come from the earlier paper-edit review.

A plan approval here is not media acceptance and not permission to dispatch.

## Verdicts

| Plan | File sha256 (reproduced) | Canonical shots sha256 (reproduced) | Verdict |
| --- | --- | --- | --- |
| A, the neighbour (`A_NEIGHBOUR.plan.UNAPPROVED.json`) | `614ffc87a4063c5da9e834a7de90354243eb9ef59bf7fe119f473d1edfa29401` | `b6c414d05e5710a5c49054fc9e1393f3c7a2360856d67c60a08a4b9e5b76c436` | **CORRECTIONS NEEDED** (A1–A3, plus G1) |
| B, the principal (`B_KAILAS.plan.UNAPPROVED.json`) | `99d4ea9abd7ff40f9189357286a795a2de09c33988799d18cac957ab8bc6ba7d` | `6c976866ff5eb7fe33fc8dd669161b3d79090d1f9d8e7b5d67cd0ab7693721e5` | **CORRECTIONS NEEDED** (B1–B4, plus G1) |

Every correction is a few words in the shot 4 subject, the framing or the fidelity note. Once they are applied, the
hashes change, and the corrected files need this same mechanical re-check before root approves them.

## 1. Additions only; untouched baseline

- `git diff --name-status 893100c4 734f6992`: 22 files, all `A` (added), all under
  `production/audiovisual/thakurda/proposals/section-s-20261219/`. Nothing outside that folder changes. The sheets and
  voice trees show no diff.
- At `734f6992` the baseline files hash exactly as pinned:
  - scene input `e26300ad…`
  - approved plan `76fa8931…`, whose approval binds canonical shots `bec22920…`, recomputed here
  - timing `4f744c29…`
  - rows `dbaee95e…`
  - world bible `e9431d17…`
  - source `16b9e37b…`
  - refs `862cddd8…`
  - frozen contract `76fc5a4c…`
- Structural diff of each candidate against the approved files: only `shots[3]` (shot 4) changes.
  - Input: `subject`, `framing` (medium shot → close-up) and `bible_refs` (A: `["neighbours"]`, B: `["kailas"]`).
  - Rows: `subject`, `framing` and `cast`.
  - Plan: the same three shot 4 fields, and the inherited `approved` block is removed, which is correct.
  - Unchanged: the narration (`পাড়ার লোকে তাঁহাকে ঠাকুর্দ্দামশাই বলিত`), the slot 15.489–19.163 s, beats [5, 5],
    camera, sound, `breath_min`, timing and the other nine shots.
- The guarded patches (`*.guarded-patches.json`) were re-applied here with an independent RFC 6902 implementation.
  Each reproduces its candidate input and rows exactly, and every `test` guard holds.

## 2. Reproduction (what was run)

- I extracted the planner at `734f6992` with `git archive` into a scratch area. `eav/shotplan.py` hashes `59edba15…`
  and `eav/callouts.py` `4dd72ee7…`, as pinned.
- I built the scene exactly as `cmd_plan_shots` does: `shotplan.plan({**input, "scene_id": "f01s008", "text":
  <film 1 scene f01s008 text from plan.json at 734f6992>}, input.timing, world-bible)`.
- Then I serialised the result as `shotplan.write` does: `json.dumps(indent=2, ensure_ascii=False) + "\n"`.
- Results:
  - Both plan objects equal the delivered files.
  - Both file sha256 and both `shotplan.plan_sha256` values reproduce exactly (table above).
  - `shotplan.check()` returns `[]` for both.
  - `unheard_splits` returns `[]`.
  - The CLI's `_stale_timing` (extracted from `eav/cli.py` at the same commit) returns no difference against the
    timing file for either input.
- `shotlint.lint(plan, pipeline="reference-v1", learned=<title learning/rules.json>)`, the check that `plan-shots
  --approve` refuses on: see G1.
- Not run: the full `plan-shots` CLI, which needs the title record tree and writes files, so it is outside a
  read-only review.

**G1 (both plans; blocks fresh approval and is not caused by this package).**

- Lint returns two hard codes, `L104` and `L108` ("shot 8: learned rule (hands/limbs, 2 hits): lift in the subject;
  the paper edit must reframe").
- The currently approved plan fails the same way. The learned rule post-dates its approval and matches "eyebrows
  lifted" in shot 8.
- Under the reference-v1 pipeline, `plan-shots --approve` stops on any hard code. So neither plan, nor the current
  one, can be freshly approved through the existing route as things stand.
- Tested here: changing shot 8's "eyebrows lifted" to "eyebrows raised" clears both hard codes and leaves only the
  advisory `L106?`.
- That change touches shot 8 and so falls outside "shot 4 only". It is root's own paper edit, to record as a separate
  numbered change with this reason; it alters both canonical hashes.
- The other lint results are advisories ending in `?`, including `L12?` on face shots, and they do not block.

## 3. The six corrections of the paper-edit review

| # | Correction | A | B |
| --- | --- | --- | --- |
| 1 | The neighbour speaks; he does not just "attend" | Applied: "mouth open mid-speech as he addresses Kailas babu seated off screen". But the subject still calls it a "reaction close-up" (A2) | Not applicable |
| 2 | Eyeline stated | Applied: "screen-right and slightly up toward the established chouki side" | Applied: "screen-left and slightly down" |
| 3 | Bible wording, "about 45" | Applied: "short grey hair", "about 45" | Not applicable |
| 4 | Claimed source requirements relabelled as plan choices | Applied in `PAIRED_PAPER_PROPOSAL.json` (`plan_choice_not_source_fact`, `identity_count`). Not carried into the plan's own fidelity note (A3) | Same gap, plus a now-false sentence (B4) |
| 5 | Self-check not labelled as root's review | Applied: `PREPARATION_VALIDATION.json` and `PLANNER_EXECUTION_CHECKS.json` use `eav.implementer-paper-self-check/1`; the peer record is labelled a peer mechanical check | Same |
| 6 | The principal's reaction named as the paired alternative, criteria fixed before generation | Applied: both candidates in one package, the criteria file is fixed, the selection rule is "tie → neighbour" | Applied |

## 4. Section 4 copied verbatim

`FIXED_SECTION4_CRITERIA.md` has sha256 `9aba910a66b6567b4faffda48041c21cd904794351688e97d20ba3fb1f1cfa9a`. I took the
text from the "## 4." heading up to the "## 5." heading in the repository review
`docs/media-studio/supervision/literary-paper-edit-review-20261218.md` (sha256 `488a03ee…`, work branch). It is
byte-identical: 2,464 characters, the same sha256.

## 5. Source fidelity

The source paragraph `f276b75f-…` gives a collective subject ("পাড়ার লোকে"), the act of naming ("বলিত") and the
person named ("তাঁহাকে … ঠাকুর্দ্দামশাই"). It names no individual neighbour. Shot 3 carries the end of paragraph
`74d0f9fb-…` ("সকল লোকেই তাহাতে প্রশ্রয় দিত এবং বিশেষ আমোদ বোধ করিত।"). Shot 5 continues "এবং তাঁহার ওখানে সর্ব্বদা
বিস্তর লোক সমাগম হইত;".

- **A** shows one neighbour performing the naming. That is legitimate shorthand, and it is a plan choice. The plan's
  own fidelity note does not yet say so.
- **B** shows the person named, receiving the address. Its subject says "toward the neighbour speaking off screen", a
  single speaker the text does not give. It should be the neighbours.
- `PAIRED_PAPER_PROPOSAL.json` says neither alternative "deletes the required visit/greeting context". The source has
  a gathering and a naming, not a greeting. This record-only wording does not change the plans.
- Neither plan adds dialogue, a caption or a text change.

## 6. Continuity on paper (shots 3, 4, 5)

- **Axis.** In the existing candidates the neighbours look screen-right toward the chouki (shot 3 `0e202be7`, shot 7
  `85995263`, shot 9 `81b12c89`), and the principal, seated at right, looks screen-left (shot 7).
  - A (screen-right, slightly up): the same direction as shot 3's men, from a man lower than the chouki. Correct.
  - B (screen-left, slightly down): the reverse of shot 3. Correct, and consistent with shot 7.
- **Light.** Both say plain bright daylight, as every subject in the scene does.
- **Posture.** A does not state a posture; "slightly up" implies he sits lower than the chouki, which fits shots 3
  and 5. B is seated, which fits shots 1, 5, 7 and 8.
  - B's framing ("close-up … with his seat relationship visible") contradicts itself. A close-up cannot show the
    chouki that criterion "seated on the carved chouki of shots 5 and 7" must judge.
  - B's framing is also the same class as shot 1's close-up, while the criteria require visibly distinct framing.
    See B1.
- **Spacing and screen direction across 4→5.** Shot 5 is the doorway wide (the men's backs, the principal small and
  seated), so either candidate cuts to a new axis.
  - One record error, not a plan error: `FREE_REUSE_CONTINUITY_MATRIX.json` says shot 5 `669dbc9d` has the principal
    "small/right". In that still he sits centre-left, against the back wall.
- **Timing.**
  - The slot 15.489–19.163 s and the voice 15.489–18.989 s are unchanged.
  - The out-cut falls in the measured pause 18.989–19.338 s.
  - The 3→4 boundary at 15.489 s sits on a row the timing file marks `position` (an even-rate estimate, up to about
    1 s off). It is inherited from the approved plan and must be heard in the timed 3→4→5 review.

## 7. Conditioning stays inside the frozen references

- **A** conditions only on the derivative `014e6dd9…`, a pixel-exact crop of frozen `97fe4147…` with box
  [865,295,1130,615]. Its decoded RGB `aff4898d…` was reproduced in the earlier review. Nothing re-freezes it
  ("No crop is frozen as new canon").
  - The route change it needs (`EXISTING_ROUTE_OWNERSHIP_REQUEST.json`, gap 3) must admit it as conditioning bound to
    its parent hash and box, and must not add it to `refs/refs.json`.
- **B** conditions on the frozen anchor `0b7f0e29…` and the room plate `a48d434b…` only.
- Neither replaces a sheet, and `conditioning_must_not_expand` is set on both.
- Risk, not a correction: all three conditioning images carry night cues (night street, night window, candle). Both
  negatives exclude candle, flame and night window, and section 4's daylight test (frame mean L* ≥ 65) will catch a
  failure.

## 8. No path to a second run, a re-roll or a third candidate

- Each candidate is `"images": 1` with one seed.
- The proposal, the forecast hold, the README and the criteria all say: one run, two named alternatives, no reroll,
  no third method, no rewording retry, unknown outcomes reconcile without resubmission.
- There is no reservation and no job packet, and the forecast is `UNKNOWN`.
- Two gaps for root to close in the job packet. These are not plan corrections:
  - (a) The fallback line ("Colab first; established fallback workflow only after its existing allocation
    conditions") should add that failover is allowed only if no GPU was allocated and no model was loaded. A run that
    started, or produced one image, is never re-dispatched on another host.
  - (b) If only one of the two images is produced, the exception is still spent. The missing alternative is not
    generated later.
- The route changes requested (pinned model revision, native 1328×1328, crop admission, paired variants) are not
  implemented. They are the principal's to review. Until then the package is not dispatchable, as it says itself.

## Corrections (smallest change)

**A (the neighbour)**

- **A1.** Subject: replace "the rightmost neighbour of the frozen group sheet, a man of about 45" with "the
  black-moustached neighbour, a man of about 45". This is the bible's own name for him and keeps production terms out
  of the picture description.
- **A2.** Subject: replace "head-and-shoulders reaction close-up" with "head-and-shoulders close-up". He speaks; he is
  not reacting.
- **A3.** Fidelity note: add one sentence. Section S paper edit: shot 4 shows one neighbour naming him as a plan
  choice that stands for "পাড়ার লোকে"; the source names no individual.

**B (the principal)**

- **B1.** Framing: "close-up" → "medium close-up". Subject: replace "in a three-quarter seated reaction close-up with
  his seat relationship visible" with "seen waist-up in three-quarter view, the carved chouki's edge in frame". Then
  the chouki criterion can be judged, and the framing differs from shot 1's close-up.
- **B2.** Subject: "toward the neighbour speaking off screen" → "toward the neighbours off screen".
- **B3.** Subject: replace "his expression tender and engaged rather than the proud chin-raised shot 1 or pleased shot
  8" with "a quiet, touched half-smile, chin level". The generator cannot see other shots; the distinctness check
  belongs to the reviewer, under section 4.
- **B4.** Fidelity note: change "neighbours in shots 3, 4, 7 and 9" to "3, 7 and 9", and add the Section S sentence:
  shot 4 shows the person named, receiving the neighbourhood's address, as a plan choice. The 16 December
  "neighbour close-up on the quoted line" is superseded for this alternative.

**Both**

- **G1.** Before fresh approval, root disposes of the hard lint on shot 8 (section 2). The recommended fix is "eyebrows
  lifted" → "eyebrows raised", as a separate recorded paper edit.

Before dispatch only, in the candidate files, not the plans:

- Drop the non-visual sentences from both prompts:
  - "No standing substitution, pasted face, forced rotation or hidden continuity repair."
  - "Maintain the source speaking/listening relationship across shots 3 to 4 to 5."
  - "The still must satisfy the fixed section 4 criteria; no present acceptance is implied."
- They are governance text the model's text encoder would read as picture content. Keep the visual sentences ("Exactly
  one visible face; preserve the reference illustration line, palette and identity cues.").
