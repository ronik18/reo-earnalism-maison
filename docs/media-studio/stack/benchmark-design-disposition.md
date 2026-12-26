# Dispositions of the benchmark-design review

Reviewed file: `benchmark-design-review.md` (32 findings by an AI reviewer, Claude Opus 5.5, on version 1 of the design).
Decided by the principal on 16 December 2026. The supervisor's six findings on the same draft are C-025 to C-030 in
`../supervision/CODEX_FINDINGS.md`. Each finding was checked against the cited file before it was accepted. "v2" is
`benchmark-design.md` version 2; "plan" is `benchmark-plan.json`; "check" is `eav bench-plan check`.

| Id | Sev | Disposition | What was done, or why not |
|---|---|---|---|
| R-01 | P0 | ACCEPTED | v2 section 5: three rater arms, never pooled; the principal is never "human"; only the owner's ratings are human preference. The verdict function labels every result by arm |
| R-02 | P0 | ACCEPTED, with a stated limit | v2 section 5: generator, anonymiser script, seeded order and rater are separate; key and held-out text stay out of this public repository, only hashes are committed. One session still directs it all, so the claim is "blinded where feasible", and v2 says so |
| R-03 | P0 | ACCEPTED | v2 section 8: one primary endpoint, one primary test per arm; every other metric descriptive; Holm for any tested secondary comparison (function and tests in the toolkit). The 82 percent figure assumes independent tests; the direction of the finding does not depend on that |
| R-04 | P1 | ACCEPTED | v2 section 9: reviewer arm OFF; no rule depends on it; if ever authorised, the one verified model through the existing adapter, defect flags only |
| R-05 | P1 | ACCEPTED, not yet done | Confirmed in the policy file: five planned ids are missing. Listed as a gate in v2 sections 4 and 13. The policy is changed when the plan is frozen, not before, so the ledger does not open models nobody has decided to run |
| R-06 | P1 | ACCEPTED | Stage 1 re-planned at its worst case under the 85 percent line (17.22 against 17.85); `aleph2` at 84 credits. The check refuses a stage over its line (rule E4) |
| R-07 | P1 | ACCEPTED | Stage 2 is a paired arm in the plan: a cell is funded whole or not at all, sets are admitted by price, and the fall-back order is fixed. Only screened candidates are eligible |
| R-08 | P1 | ACCEPTED | One rule for a clear difference; 12 held-out video fixtures; the check refuses a confirmation stage with fewer than 8 (rule E6) and lists pairs that fund fewer than 8 as direction only (gate G4) |
| R-09 | P1 | ACCEPTED | Stage 4 is a paired arm with one candidate and a re-roll: 3 or 4 shots under the line; gated on the owner's approval of the title's references; no Gemini film review |
| R-10 | P1 | ACCEPTED, partly open | Every offer in the plan carries `supported: yes or unknown` from first-hand evidence only; most are unknown and the check reports them (gate G2). Update 16 Dec, 15:14 UTC: the API reference was read first-hand for the eight video candidates (`runway-durations-firsthand.md`). Two assumed offers do not exist (`hailuo3` at 3 s, `veo3.1_fast` at 5 s); the plan now compares at 6 s and was recomputed. Gate G2 falls from 19 offers to 4 (the `aleph2` edit, the `gpt_image_2_6_flare` tier and the two GPU figures). Still open: image tiers and the edit model's input limits. `kling_4_5` is left out for having no 720p tier |
| R-11 | P2 | ACCEPTED | Prices recomputed from the first-hand file with rounding up and one reference or start frame; `gemini_omni_flash_1.2` at its own rate; `kling_4` at 79 credits |
| R-12 | P1 | ACCEPTED | No-audio rates for every visual arm. Native audio is not tested in this plan |
| R-13 | P1 | ACCEPTED | Version 1's section 8 is withdrawn (v2 section 9) |
| R-14 | P1 | ACCEPTED, partly open | GPU route is Runpod only and is gated on its key; the plan's GPU figures are marked draft and unknown and use the review's upper figure. No Runpod price has been read. Colab is noted as the owner's possible route, not assumed |
| R-15 | P1 | ACCEPTED | v2 section 1 gives the power table and section 8 says what "no clear difference" leads to. Candidates were cut from 11 to 8 and held-out fixtures raised from 6 to 12 |
| R-16 | P1 | ACCEPTED | One screening rule; same resolution tier as the comparison, shorter clip; the judge is named; v2 says a survivor list is a cost control, not a finding. One point not taken as written: the review says stage 2 estimates are unbiased because the fixtures are new. Finalists are chosen on stage 2, so stage 2 is treated as exploratory and only held-out pairs confirm |
| R-17 | P1 | ACCEPTED, partly open | No equivalence is claimed; margin frozen with section 8; permutation test named for scores. The scoring code does not exist yet, so the permutation test is not implemented |
| R-18 | P2 | ACCEPTED | v2 section 6: one outcome per fixture, per comparison, per arm |
| R-19 | P2 | ACCEPTED | The 70 percent agreement rule is dropped with the reviewer arm. If two arms ever rate the same pairs, agreement is reported with an interval as agreement between those arms, not as calibration |
| R-20 | P2 | ACCEPTED | v2 section 6; the cost function returns no figure when nothing is accepted |
| R-21 | P2 | ACCEPTED | v2 section 6: take 1 decides; re-rolls count for cost only. Take-to-take variance is not measured in this budget, and v2 does not claim it |
| R-22 | P1 | ACCEPTED, open | Editing arm specified for the hosted candidates; GPU-based editing waits for the GPU route. The audio arm is an outline and is listed as a gate |
| R-23 | P2 | ACCEPTED | v2 section 3: deterministic control on the P and M fixtures. Quality per GPU hour is reported for the open-weight arm when it runs |
| R-24 | P1 | ACCEPTED, open | No fixture is written. Listed as a gate; the next no-spend step of this package |
| R-25 | P1 | ACCEPTED | v2 section 13 is written from the current state |
| R-26 | P1 | ACCEPTED, open | v2 section 12 lists the open terms and makes stage 4 and any published use wait for them. Nothing is cleared |
| R-27 | P2 | ACCEPTED | v2 section 2 rule 6: escalation goes to the owner |
| R-28 | P3 | ACCEPTED | v2 section 11 rule 3 handles both answers; wall time is planned from the account's own reading when a stage is scheduled |
| R-29 | P3 | ACCEPTED | Held-out marker is HO; the hypothetical category is Y; duration is per stage |
| R-30 | P3 | ACCEPTED | v2 section 2 rule 7 |
| R-31 | P2 | ACCEPTED | v2 section 9 |
| R-32 | P2 | ACCEPTED | Every price cites the first-hand file and its line in the plan |

Rejected: none. Not taken as written: one sentence of R-16, as noted. Open after this milestone: R-05, R-10, R-14, R-17,
R-22, R-24, R-26 (each is a gate in v2 section 13, none can be closed by spending).
