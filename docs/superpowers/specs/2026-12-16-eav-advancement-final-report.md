# Earnalism Audiovisual: final report on the advancement exercise (16 Dec 2026)

Branch `claude/wonderful-bardeen-s9k90x`, draft pull request ronik18/reo-earnalism-maison#136. Nothing was merged,
published, deployed or bought. The ₹9,00,000 a month figure is a planning target throughout, never a forecast or a
promise.

## 1. Status of tasks 1 to 12, by evidence

The validated matrix is `production/audiovisual/thakurda/prove/traceability-20261216.json` (29 rows; `prove-trace`:
no problem). Each status is one of the seven allowed words.

| Area | Status | What the evidence shows |
|---|---|---|
| A. Architectural review | Done | 14 findings recorded; an independent audit re-checked the figures (14 of 19 spot checks exact, 5 wording faults corrected) |
| B1. No pixel changes outside a mask | PARTIALLY VERIFIED | Exact on 24 of 24 real Colab outputs. No masked edit has yet been picked or frozen on a real title |
| B2. Heal only on flat ground | VERIFIED IN REAL PRODUCTION | The gate refused the real plates it should refuse; calibrated on one title |
| B3a. Reference fixes at full precision only | PARTIALLY VERIFIED | Build and freeze refuse a quantized run (tests); one real bf16 run |
| B3b. Mask preview before a paid run | IMPLEMENTED — VALIDATION PENDING | The preview is written; nothing yet requires that someone looked |
| B4. Check line before every pick | PARTIALLY VERIFIED | Run on 13 real jobs: 1 clean of 138 candidates |
| B4. Freeze | IMPLEMENTED — VALIDATION PENDING | No title has a frozen reference. The owner's bar is implemented; 51 of 138 candidates qualify; 18 picks await sign-off |
| B5. Reviewer findings feed learning | PARTIALLY VERIFIED | Ledgers and rules exist for three titles; no later round has yet shown fewer defects because of them |
| C. Audience evidence | IMPLEMENTED — VALIDATION PENDING | A document; no experiment has a result |
| D. Viewer experience | VERIFIED THROUGH SEPARATE TESTING | Rubric and coverage command tested; coverage is not a viewer score |
| E. Adaptive pipeline | IMPLEMENTED — VALIDATION PENDING | Specified; no routed fix compared with an unrouted one |
| F. Speed, cost and resume | PARTIALLY VERIFIED | Edit resume verified on a GPU on 16 Dec. Placement speed not measured |
| G. Colab execution layer | PARTIALLY VERIFIED | Real runs on 15 and 16 Dec; only diffusers is pinned |
| H. Revenue model | IMPLEMENTED — VALIDATION PENDING | The arithmetic reproduces; every input is an assumption until films are published |
| I. Continuous improvement | PARTIALLY VERIFIED | Lessons registry and ledgers work; reach is recorded, not enforced |
| J. Tests and validation | See section 9 | |

## 2. Opportunities that had been left unattended

- No acceptance verdict stood above the film score. Thakurda scored 94.5 and was delivered with 23 critical defects.
- Nobody had compared the manuscript with its published source by machine.
- The freeze had no reachable bar: 0 clean of 294 candidates across titles, so the reference pipeline could not finish.
- No reading of yield: how many accepted pictures a compute unit buys, and whether a second candidate helps.
- An unseen kind of title (an original-script explainer) had never been tried cold.
- A stopped Colab run left its model on the card. Found only by a real GPU run.

## 3. Criticisms of the foundation

- **The score measured the wrong thing.** It rewarded technical delivery (loudness, format, sync) and never looked at the pictures frame by frame.
- **The pipeline spends before it knows.** Reference sheets were made in rounds of three seeds of one brief; when the first candidate has a high defect a later one is free of it in only 12 of 92 pairs.
- **Review is sampled.** Reviewers saw one frame every 4 to 8 seconds and 48 seconds of motion. Nobody listened to the film.
- **Rules outnumber proofs.** Much of the skill was documented and tested with stand-ins but not exercised in production.
- **The pipeline assumes a book.** A script written for the channel has no draft route.

## 4. Competitive and failure lessons

Recorded in `docs/superpowers/specs/2026-12-16-competitor-failure-intelligence.md`. Public figures only; no private
analytics were available and none were invented. Correlation in public channel data is not proof of cause.

- Channels that hold long audiobook-style watch time open on the story, not on a greeting. Version 1 opens on a greeting.
- The common failure of generated story films is the one Version 1 shows: a lead who is a different person from shot to shot.
- Long films earn mainly from watch time in higher-paying countries; Shorts and Instagram are reach, not revenue lines.

## 5. Alternatives and adversarial findings

- An independent audit, a red-team reviewer and a final-acceptance reviewer each argued against the draft work.
- The final review found 15 defects in the acceptance protocol itself; 14 are closed (section 7). One stands: the
  tools cannot tell the owner's words from words typed as the owner's. The decision log is the audit.
- The revenue model was reviewed adversarially (`2026-12-16-revenue-model-adversarial-review.md`): the base case was
  too kind, and it now uses the median peer and a cost line.

## 6. Decision record

`skills/earnalism-audiovisual/references/advancement-register.json`: 35 proposals, each with its reason, evidence,
test and status.

- **ADOPT (11):** PROVE; MEASURE; sheet brief lint; yield report; revised revenue model; originality and provenance record; verdict above the score; local hands-and-faces gate (advice only); fail-closed audit fixes; command-line fixes; honest naming of the manuscript check; source comparison before a manuscript change. The freeze bar was moved here by the owner's decision.
- **EXPERIMENT (9):** three briefs instead of three seeds; fix chosen by defect kind; one-scene ablations; a period check for the 1890s; demand-aware title choice; spoken forms before the first take; deterministic cut and caption checks; and two more in the register.
- **DEFER (10):** media out of git; fewer motion clips; an Instagram sample; devotional clearance; learned rules in the sheets builder; calibrated reservations; a distinctness check; a draft route for original scripts; where full films go; a one-scene walking skeleton.
- **REJECT (5):** dropping the score or the identity gate; counting Shorts or Instagram as revenue; promising revenue or tuning to a predicted score; moving GPU work to another paid provider; deleting modules called unused.

## 7. Permanent changes (all in the skill, all with tests)

- `eav/prove.py`, `references/prove.md`: the acceptance protocol, hardened after review.
- `eav/sourcecompare.py`, `source-compare`, `rebase-source --against`: the owner's rule on manuscripts.
- `refpipe-freeze --signoff`: the owner's freeze bar.
- Check line and freeze: fail-closed on missing inputs, stale reports, unjudged sheets and masked rows without a comparison.
- Every GPU notebook releases a stopped run's model before loading.
- `sheet-lint`, `yield-report`, `gate-candidates`, `viewer-coverage`; defect map version 4.
- Edit and retouch notebooks resume per item and record the model load time.

Each is reversible: the register names the commit and the test of every adopted item, and contracts, ledgers and
decision logs are append-only.

## 8. Before and after

| Measure | Before | After |
|---|---|---|
| Thakurda Version 1 | score 94.5, delivered | REJECTED, 41 reasons, 137 defects with root causes |
| Manuscript against its source | never compared | 14,841 letters, 0 differences |
| Sheets that can be frozen (Thakurda) | 0 of 138 | 51 of 138 qualify for the owner's sign-off, 18 of 20 subjects |
| Edit resume on a GPU | stand-ins only | verified: six files byte-identical to the uninterrupted run |
| Memory after a stopped run | 77.67 GiB at the peak (39.16 uninterrupted) | released before loading; GPU check pending |
| Full-GPU placement speed | not measured | still not measured |
| Compute spent today | | 2.90 Colab units; no Modal, no hosted credits |

## 9. Validation

- Test files touched by the changes: 627 passed.
- Full regression suite on the pushed head: on `deae4fef` the local run gave 15 failed, 5,330 passed, 9 skipped and CI gave 18 failed, 5,320 passed, 16 skipped. Every failure came from one cause, the stopped-run release step added that day (it woke lazy objects and assumed a complete GPU library). It was fixed in `26a0e2a9` with two regression tests; the affected files then passed (429 tests). The CI full run on the fixed commit had not finished when this report was committed, so no clean full run is claimed
- GPU: one real run on 16 Dec (resume verified; placement failed for a recorded cause and is queued again).
- Not validated on a GPU: retouch resume, placement speed, the stopped-run remedy.

## 10. Contribution to the ₹9 lakh objective

Indirect, and unproven until films are published. The work removes two ways of losing money: publishing a film that
viewers leave (the verdict now blocks it) and paying for sheet rounds that cannot end in a freeze (the bar is now
reachable). It adds no revenue by itself. The model says the target needs a catalogue of accepted long films with
viewers in higher-paying countries; the first accepted film does not exist yet.

## 11. Uncertainties and blockers

- No reference is frozen; the owner's sign-off by name is the next step.
- Whether one remade scene will pass review is unknown. The plan stops after a 6-shot pilot if it does not.
- A whole-film remake does not fit the contract's 60 units (forecast 111 to 2,551).
- Colab grants a large card unpredictably (two grants in about six hours today).
- Every audience and revenue input is an assumption.

## 12. Commits and push

Five commits on top of `a09adebe`, pushed and verified by `git ls-remote`: `2fe7426c` (owner rules and check-line
guards), `0a550a03` (protocol holes), `f5a1b671` (stopped-run release, GPU result), `4d034d4c` (register),
`deae4fef` (Thakurda records). `2fe7426c`, `0a550a03`, `f5a1b671`, `4d034d4c`, `deae4fef`, then `26a0e2a9` (release-step fix); media-studio governance commits `3bc6b61d` to `901d396d` are separate from this report

## 13. Production-readiness verdict

**Not ready to produce a publishable film unattended.** Ready to refuse a bad one, which it could not do before.
The reference pipeline has never completed on a real title, and the one film judged under the contract was rejected.

## 14. Minimal invocation

```
Use the earnalism-audiovisual skill in PROVE mode for <title>: freeze the contract, make the film, review it blind,
and report the verdict. Stop for my approval before any spend past the contract, any freeze, and any publication.
```

## Critical assessment

The exercise produced more control than output. That was the right order: the delivered film was not good enough
and the system could not say so. The risk now is the opposite one, a pipeline that rejects well and makes nothing.
The next proof has to be a picture, not a rule: one scene, remade from frozen references, that an independent
reviewer accepts.
