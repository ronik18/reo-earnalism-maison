# PROVE and MEASURE

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

The production acceptance protocol. **PROVE** decides whether one version of a film is accepted against a contract that
was written and frozen before the film was judged. **MEASURE** records what was observed after publication against
hypotheses written before it. The code is `eav/prove.py`; the commands are in `eav/cli_prove.py`. Every file is under
`<title root>/prove/`. Nothing here calls a network or a GPU, and nothing here spends.

## When PROVE is mandatory

After a significant architectural change to the skill (a new pipeline, a new model route, a new gate or review step, a
change to how a film is assembled). The next real film made with the changed skill is proved. An ordinary film made
with an unchanged skill does not need PROVE; its own gates (the quality rubric, `qc`, the independent review) apply as before.

## The files

| File | What it holds | Rule |
|---|---|---|
| `contract-v<N>.json` | audience, promise, requirements, rejection criteria, scenes, scorecard, gates, budget | a draft until frozen; a frozen contract is not edited and is frozen once |
| `versions.json` | film versions `v1`, `v2`, ... with their sha256, the sha256 of the contract each was registered under, and the spend | `v1` is the baseline; a registered version is immutable |
| `tests.jsonl` | one row per test of a requirement | append-only; the latest row per test and version wins |
| `defects.jsonl` | defects with timestamp, modality, severity, root cause | append-only; a resolution is a new row |
| `scores.jsonl` | reviewer scorecards and what each reviewer inspected | append-only; the latest row per reviewer wins |
| `gates.jsonl` | gate records | append-only; the latest row per gate wins |
| `measure-plan.json`, `measure.jsonl` | hypotheses, then observations | the plan is written once; observations are appended |

## The order

1. **Contract.** `prove-init` writes the skeleton; fill in the audience, the promise, the requirements (each with an
   area, a kind, a threshold and a procedure), the rejection criteria, the per-scene expectations and the budget.
   `prove-check` lists every problem. A requirement of kind `hypothesis` (an unverified belief about the audience) can
   never be mandatory. A difference the owner approved in advance goes in the requirement's `approved_deviations`
   (`approved_by` must be `owner`); the list is part of the frozen hash, so a new one needs a new contract version.
2. **Freeze.** `prove-freeze` writes the sha256 of the contract into it. From then on every command that reads the
   contract recomputes the hash and refuses if the file changed. A contract is frozen once: `prove-freeze` refuses a
   contract that a film version is registered under or that a later contract was written after, and refuses any
   contract while test, score or gate rows exist and none is frozen, even with the owner's words. A change is a new
   contract version.
   It also refuses, with no override, a draft whose budget sets no spending ceiling above zero (`colab_cu_max`,
   `modal_usd_max`, `hosted_credits_max`, `wall_hours_max` all 0; `iterations_max` is a count and does not count) and a
   draft whose top-level `open_holds` or `holds` list is not empty. `prove-check` prints a warning line for either, and
   reports an attribute-mode reference row whose `procedure` or `threshold` is not the standard text, word for word.
   These rules apply when a draft is frozen, never when a frozen contract is read.
3. **Baseline v1.** `prove-version --version v1` registers the film as it stands, by its sha256
   (`--predates-contract` when the film was made before the contract was written). The entry also carries the sha256
   of the contract it was registered under; a contract frozen with another sha256 stops every command that reads it
   (an entry written before this rule has no such field and is read as not recorded). `--spend` records the run's
   cumulative spend: give every figure the budget names, 0 included.
4. **Independent review.** Reviewers who took no part in making the film inspect the whole rendered master and record
   a scorecard (`prove-score`) that states what they inspected and what they could not. Acceptance needs at least
   one scorecard from an independent reviewer who went through the full master.
5. **Tests.** `prove-test` records one row per check: expected, actual, evidence, result. PASS or FAIL without the
   actual result and evidence is refused; an evidence file must exist. The evidence of a PASS names a file that
   exists under the title root (`path` or `path#anchor`, alone or in a sentence), or is a description that starts
   with `words:`; a FAIL may be described in plain words. A requirement with no test is NOT TESTED, never
   passed. A negative test (`--negative`) gives the check a known-bad input and passes only if the check rejects it;
   negative tests alone leave a requirement NOT TESTED, since PASS needs at least one passing test of the film itself.
   A PASS that relied on approved deviations names them (`--deviations D-01,D-02`) and is printed as
   `PASS (2 approved deviations: D-01, D-02)`.
   For a reading of a fixed text, `prove-exact-text --edition source.json --spoken film.srt --from S --to S
   --requirement R-…` compares the captions with the edition letter for letter (spacing and punctuation are not
   compared). Only the requirement's approved deviations may differ, each once and each present; `--test-id` records
   the row and `--negative` removes one letter first and passes only if the check then fails. A deviation is made at
   one known place: its edition text must hold a letter or digit and occur exactly once in the edition, and two
   deviations may not overlap. One that breaks this is listed under `deviation_problems` and the result is FAIL;
   approve it again, in a new contract version, with more of the neighbouring words.
6. **Defects with root cause.** `prove-defect` records each defect with its place in the master, one root cause from
   the fixed list (prompt construction, model configuration, assembly, quality gate, ...) and whether it is systemic.
7. **Selective correction.** Fix only what the defects and failed tests name, within the contract's budget.
8. **v2.** Register the corrected master as `v2`. `prove-resolve --status fixed` needs the version, the evidence (a
   file under the root, or `words:` and what was inspected) and a regression check. Leaving a critical or high defect
   as `accepted` or `wontfix` needs the owner's own words; the one exception is `wontfix` with `duplicate_of` naming
   an open defect that is at least as severe and was found no later. Tests do not carry over: `v2` is tested again.
9. **Compare.** `prove-compare --a v1 --b v2` reports dimension changes, defects fixed, new defects and regressed
   tests. `v2` is "superior" only with no regression and at least one improvement.
10. **Verdict.** `prove-verdict` prints ACCEPTED, ACCEPTANCE PENDING or REJECTED with every reason.
11. **Report.** `prove-report` writes all of it as one page, ending with what was not inspected.
12. **Measure plan.** `measure-plan` fixes the hypotheses before publication (see MEASURE below).

## The verdict

ACCEPTED only when all of these hold: the contract is frozen, unchanged and the one the film versions were registered
under; every gate is satisfied; no mandatory requirement is FAIL or NOT TESTED; every rejection criterion has a PASS
test (someone checked, and the film is free of it) and none a FAIL test; no critical or high defect stands against the version; every scorecard dimension has a score from a reviewer
who inspected it and the weighted total of the dimension medians is at least the threshold; at least one scorecard is
from an independent reviewer who inspected the whole master; nothing is left that no reviewer inspected (each such
item is a reason); the version is within the iterations the budget allows; every other budget figure has a recorded
spend within it. REJECTED when a mandatory requirement fails, a rejection criterion is met or a critical defect is
open. Otherwise ACCEPTANCE PENDING. **A high score never overrides a failed gate, a failed test or an open defect.**

Iterations are counted, not declared: `v3` is two versions after the baseline, and a higher figure recorded in the
spend is taken instead. A budget figure with no recorded spend is "not recorded", which is neither over nor within
the budget and holds the verdict at ACCEPTANCE PENDING.

The default threshold of 90 is **uncalibrated**: it is a starting value, no set of films has been scored against it,
and it does not predict audience performance.

## Changing a contract

`prove-new-version` copies the frozen contract to the next version as a draft. A draft that lowers the threshold,
removes a mandatory requirement or makes it optional, removes a rejection criterion or a gate, or raises a budget
figure is a relaxation. So is every other change to a standard that was frozen: a mandatory requirement's area, kind,
text, threshold or procedure; an approved deviation added, changed or removed; a rejection criterion changed; a scene
removed or changed; a scorecard dimension removed, added or changed (its weight included); a gate renamed or changed
in whether it is the owner's. `prove-freeze` refuses a relaxation unless `--owner-quote` carries the owner's own
words, and then records the words with the list of what was changed. An AI never relaxes a contract on its own. A
higher threshold, a lower budget figure and a new requirement, rejection criterion, scene or gate need no quote.

## A dimension floor and a section seed

A scorecard may carry `dimension_floor_pct` (a number from 0 to 100). When it does, acceptance also needs the median of
every dimension, as the verdict already aggregates it, to be at least that percentage of 10: a total over the threshold
does not make up for one weak dimension, and the reason names the dimension. A contract without the key is judged
exactly as before. Removing or lowering the floor in a new contract version is a relaxation, refused without
`--owner-quote` like a lower threshold; adding or raising it needs no quote.

`prove-init --section <id>` seeds the draft from a section profile (`earth-flagship`, `science-of-everything`,
`what-if`, `forgotten-worlds`, `stories-that-stay`, `mythology`): the rubric with threshold 90 and floor 80, the seven
common gates added to the default ones, a rejection criterion per hard gate, a mandatory `reference` requirement per
reference, and the contract's `section` and `section_profiles` (the profiles file's version and sha256). The profiles
and what is and is not built are in [cinematic standards](cinematic-standards.md).

## Two separate outcomes

- **Product acceptance**: one film version is accepted against its contract (`prove-verdict`).
- **Pipeline acceptance**: the changed skill is accepted. `prove-trace` validates a traceability file in which each
  enhancement has its implementation paths, its evidence and one status: `VERIFIED IN REAL PRODUCTION` (needs evidence
  under `production/`), `VERIFIED THROUGH SEPARATE TESTING` (needs a `tests/` file), `IMPLEMENTED — VALIDATION
  PENDING`, `PARTIALLY VERIFIED`, `FAILED`, `NOT EXERCISED`, `BLOCKED`.

One accepted film never proves the pipeline. A film can be accepted while enhancements stay NOT EXERCISED, and an
enhancement can be verified by tests while the film is rejected.

## What an AI reviewer can and cannot satisfy

- An AI reviewer can read frames, compare text, run checks and record tests, defects and scores, each with evidence.
- A reviewer scores a dimension it could not inspect as `null` and lists it under `not_inspected`. Audio that no
  reviewer could hear stays listed as not inspected, the dimension has no score, and the verdict cannot be ACCEPTED
  until someone who heard it scores it. A number given for a dimension the reviewer did not inspect (listed under
  `not_inspected`, audio not heard, no frame read) is not counted, and whatever no reviewer inspected is a reason
  against ACCEPTED.
- The gate "Factual and source verification" is about the world, not about the script. Captions that equal the
  edition, or a script that equals its own manuscript, show fidelity, not truth: record them as text tests. The gate
  is satisfied only by sources that someone other than the author opened, and for a reading of a fixed text by a
  comparison of the edition with a second printed or public-domain text. An edition can be wrong, and a faithful
  reading then passes every text check.
- The gate "human" of a new contract is "Owner's publish decision", recorded only with the owner's own words
  (`prove-gate --owner-quote`). The same holds for accepting or leaving a critical or high defect and for relaxing a
  contract.
- A contract frozen earlier with the gate "Human viewer acceptance" needs no person: `prove-gate` records it as satisfied
  on an independent review accepting that version's `film_sha256` (subject `film_master`), citing the review and no
  words. Its next version records the change.
- A reviewer's score is an opinion on record. It is not evidence of how viewers will respond.

## Three kinds of success

- **Engineering**: the tests pass, the gates hold, the run stayed within budget (tests, gates, `prove-trace`).
- **Creative**: independent reviewers accept the film (scores, gates); the owner decides publication.
- **Commercial**: published numbers over time (MEASURE).

They are separate. Engineering and creative acceptance say nothing about commercial results.

## MEASURE

`measure-plan` writes, before publication, the hypotheses: each names a production decision, one metric, a direction
(`up` or `down`) and what it is compared with (optionally a comparison value). Windows are fixed: 24h, 72h, 7d, 28d,
90d. `measure-record` appends the owner's numbers for a window with their source (for example the YouTube Studio
export file). `measure-verdict` returns **PENDING** until a 28d observation exists and at least 10 videos are published,
and says what is missing. After that it returns **EVIDENCE AVAILABLE** with the observed number per hypothesis. It
never reports a commercial result as achieved: one film's numbers are an observation, not proof of cause. The
commercial verdict stays PENDING until real publication data exists.

## Minimal invocation

`PROVE <production requirement>` maps to these commands, each run as `python3 -m eav.cli <command> --root <title root>`:

1. `prove-init --prompt "<production requirement>"`, write the contract, `prove-check`, `prove-freeze --by NAME`
2. `prove-version --version v1 --film-sha256 H --by NAME`
3. `prove-score`, `prove-test`, `prove-defect`, `prove-gate` for v1; `prove-verdict --version v1`
4. correct, then `prove-version --version v2 ...`, `prove-resolve`, the tests again, `prove-compare --a v1 --b v2`
5. `prove-verdict --version v2`, `prove-report --version v2 --out FILE`, `measure-plan --version v2 --hypotheses FILE`

Exit codes: 0 done (`prove-verdict`: ACCEPTED only; `prove-compare`: superior only), 1 the check found problems, 2 refused.
