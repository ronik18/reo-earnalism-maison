# Staged model benchmark: design, version 2 (NOT frozen, NOT run)

Status, 16 December 2026: corrected design after two independent reviews. Nothing in it has been run and nothing in it is
permission to spend. Version 1 (sha256 `1bc93b01…6076c74`, in git at `a5bfcd21`) is replaced: it planned stages over their
own caps, could not fund its paired comparisons, called an AI rater "human", and relied on a reviewer that cannot run.

- Reviews: `benchmark-design-review.md` (32 findings, R-01 to R-32, an AI review) and the supervisor's six findings
  (`../supervision/CODEX_FINDINGS.md` C-025 to C-030). Each finding's disposition is in `benchmark-design-disposition.md`.
- The money arithmetic is no longer done by hand. The plan is `benchmark-plan.json`; `eav bench-plan check` recomputes it
  and refuses a plan that breaks a rule (`skills/earnalism-audiovisual/references/bench-plan.md`). Every figure in
  sections 2, 4 and 7 is that check's output, not typed here from memory.
- Prices are credits x US$0.01 from `runway-prices-firsthand.md` (the provider's documentation page, read 16 Dec 2026), at
  the worst case for the stated input. They were not read from the account's billing page. `evidence.md` is not used for
  any price (AD-13).
- Durations and output sizes of the eight video candidates were read first-hand from the provider's API reference on
  16 Dec 2026, 15:14 UTC (`runway-durations-firsthand.md`). Two offers this plan first assumed are not offered
  (`hailuo3` at 3 s, `veo3.1_fast` at 5 s). The comparison length is now 6 s for every candidate and the stage figures
  below are recomputed. "Documented" is what the page says; nothing was generated to test it.

## 1. What this benchmark can and cannot establish

It can remove candidates that fail, measure first-pass acceptance and cost on our own fixtures, and say for one pair of
finalists whether a preference is a clear difference. With this budget it will usually say "no clear difference". That
is an honest result, not a failed benchmark (U14.9).

Chance of reaching a clear difference when one model truly wins the stated share of non-tied pairs (exact binomial):

| Non-tied pairs | Wins needed | True share 70% | 80% | 90% |
|---|---|---|---|---|
| 8 | 8 | 0.06 | 0.17 | 0.43 |
| 10 | 9 | 0.15 | 0.38 | 0.74 |
| 12 | 10 | 0.25 | 0.56 | 0.89 |

It cannot establish: human audience preference (unless the owner rates, see 5), equivalence of two models (the samples
are too small to claim two models are the same), anything about a candidate it could not afford to compare, or
commercial effect. A model that is never compared is reported INSUFFICIENT EVIDENCE, never ranked.

## 2. Money

| Pool (owner's envelope, AGENTS.md 16 Dec 2026) | Cap | Allocated to stages | State |
|---|---|---|---|
| Runway API credits | US$50 | 22 + 9.90 + 13 + 5.10 = 50 | authorised; funded balance read 16 Dec and covers the cap (figure not kept) |
| Gemini API | US$10 | 0 | reviewer arm OFF: the owner has said no additional paid Gemini calls (section 9) |
| Managed GPU (Runpod) | US$15 | 9 + 2 = 11 | authorised; no key stored, so the balance is unread and nothing can run |
| All | US$75 | | |

Rules, enforced by the plan check:
1. A stage is planned at its worst case, and the worst case must fit under 85 percent of the stage's cap in each pool
   (the line at which no new job starts). The other 15 percent is the hold-back; there is no separate reserve.
2. At 95 percent of a stage cap everything in that pool stops.
3. A paired cell is one fixture rendered by every compared candidate. It is funded whole or not at all.
4. A set of candidates enters a paired stage only if the stage can fund its minimum number of paired cells for that set.
5. No single unit may be quoted above US$2.50. If a billed amount differs from the planned unit by more than 10 percent,
   that candidate stops and the difference is reported.
6. No pool borrows from another. Every hosted call is reserved first in the shared provider ledger (AD-17); the ledger's
   own caps stand whatever this plan says. Escalation goes to the owner, in `LIVE_STATUS.md`, and the pool waits.
7. The Gemini figure is US$10 for the whole benchmark, whatever calendar month a call falls in.

ElevenLabs audio would run on the existing subscription's credits, outside these pools; its balance is read first and
nothing is bought.

## 3. Fixtures: 38 (24 development records written, 14 held-out records sealed; draft, not frozen)

| Code | Category | Pillar | Screening (D) | Comparison (D) | Held out (HO) |
|---|---|---|---|---|---|
| P | Planetary scenes | Science of Everything | 1 | 2 | 2 |
| M | Microscopic science | Science of Everything | 1 | 2 | 2 |
| Y | Hypothetical environments | What If? | 1 | 2 | 2 |
| R | Historical reconstruction | Forgotten Worlds | 1 | 2 | 2 |
| L | Literary characters | Stories That Stay | 1 | 2 | 2 |
| X | Complex motion | all | 1 | 2 | 2 |
| E | Reference editing | all | 3 in all | | 1 |
| A | Audio | all | 3 in all | | 1 |

30 video fixtures (6 screening, 12 comparison, 12 held out), 4 editing, 4 audio: 38, inside "approximately 24-40"
(U14.2). D is a development fixture, HO a held-out one.

- Records, set manifest, critical-defect list and seal: `fixtures/` (its README is the contract and gives the state);
  checked by `eav bench-plan fixtures-check`. The one video edit of stage 1 is `D-E-1`'s clip form, so editing stays at
  three development fixtures. `HO-E-1` and `HO-A-1` are sealed but no stage uses them yet, and there is no audio arm.
- A fixture is a frozen record: id, category, pillar, role, prompt, input type (text, one start frame, one reference),
  reference path and sha256, duration, aspect ratio, a short factual or visual checklist, and why it exists. Existing
  validated references are reused where the repository has them.
- Held-out fixtures are written before stage 1 and sealed: the plain text lives outside this public repository (the
  private bucket), and only a sha256 commitment is committed. They are opened at a recorded stage 3 start, not before.
- Negative fixtures (prompts built to provoke a known failure: extra fingers, burned-in text, a wrong planet colour, an
  anachronism) are listed with the failure each targets. Rejected outputs are kept, in the private bucket, never here.
- A deterministic control (the Blender and Manim lane, package D4) renders the P and M fixtures at local compute cost,
  so the benchmark can say something about the U13 split between generated and deterministic footage.

## 4. Candidates

Screened (8), each at its 720p-class tier, no audio where a no-audio rate exists, at most one start frame or reference:
`gen4.5`, `gen4_turbo` (older control), `kling_4`, `wan3`, `happywan`, `hailuo3` (768p), `veo3.1_fast`,
`gemini_omni_flash_1.2`. Unit prices and their source lines are in the plan file. Documented clip lengths differ:
`hailuo3` starts at 5 s and `veo3.1_fast` offers 4, 6 or 8 s only, so the one whole-second length all eight share below
8 s is 6 s. Paired comparisons use 6 s for every candidate, because unequal lengths would break the blinding and the
fairness of a forced choice. Screening uses 3 s, or the candidate's documented minimum where that is longer.

Left out, and why:

| Candidate | Why it is not in the plan | Reported as |
|---|---|---|
| `seedance2_5` | US$1.80 for 6 s at 720p; its shortest clip is 4 s. Screening it adds US$7.20, which stage 1 cannot carry beside the eight. A pair with even the cheapest screened partner (US$2.10 a cell) funds 4 cells in stage 2 (6 are the minimum) and 5 in stage 3 (8 are needed for a clear difference) | INSUFFICIENT EVIDENCE at this budget |
| `veo3.1` | US$1.20 for 6 s without audio. Screening it (4 s clips) adds US$4.80, which stage 1 cannot carry beside the eight. In stage 3 its cheapest pair (US$1.50 a cell) funds 7 held-out cells, one short of a clear difference. `veo3.1_fast` is screened; it is a different model and says nothing about this one | INSUFFICIENT EVIDENCE at this budget |
| `kling_4_5` | No 720p tier (480p draft or 1080p at US$1.48 for 6 s), so it cannot join a same-tier comparison | INSUFFICIENT EVIDENCE at this budget |
| `pixverse_v7` and the other priced Runway models | Not in the reviewed candidate list. Adding one is a design change, made before the freeze or not at all | not assessed |
| MiniMax H3 downloadable weights | Rejected by AD-10 (licence excludes the USA, UK, EU and Korea). The hosted `hailuo3` stays a candidate; whether the hosted route carries any of that licence is not established | rejected |
| MAGI-2 | Not hosted on Runway; no public licence for the flagship | not assessed |

A larger comparison of a dear model needs a larger authorised budget. That is the owner's decision; it is not requested here.

Open weights (GPU pool): Wan2.2 TI2V-5B (one batch of 12 clips) and a four-clip pilot of Wan2.2 I2V-A14B, both Apache-2.0.
Their costs in the plan are a draft figure per clip and a cap, not prices: no Runpod price has been read.
Reference editing: `gen4_image`, `nano_banana_2.1`, `nano_banana_3`, `gpt_image_2_6_flare` (tier not chosen: planned at the
top of its stated range), `aleph2` for one video edit (84 credits for 3 s, not 56). Qwen-Image-Edit-2511 and FLUX.2 klein
need the GPU route and are not planned until it is open.
Audio (A): outline only. Narration in English and Bengali, a music cue and a sound effect on the existing ElevenLabs
subscription; open-weight voices need the GPU route. Bengali pronunciation can be judged only by a Bengali speaker (the
owner). The A arm's candidates, cost line, rater and metric are written before the freeze; until then it is not runnable.

Before any stage: five candidate ids (`hailuo3`, `gemini_omni_flash_1.2`, `nano_banana_2.1`, `nano_banana_3`,
`gpt_image_2_6_flare`) are not in the provider ledger's policy, which refuses a model it does not name. Root adds them
with each model's worst-case credit rule, or they do not run.

## 5. Raters and blinding

Three rater arms, never pooled, each labelled in every table:

| Arm | Who | What its result may be called |
|---|---|---|
| Owner | The owner, if they choose to rate. The only human available | human preference |
| AI-blind | A fresh sub-agent that receives only review copies, random ids and the rubric. Not the session that generated the clips | AI-assessed preference (not human preference) |
| Gemini | OFF (section 9) | model-assisted defect flags only |

The principal is an AI model. Its judgements are never "human" (U32). With no owner ratings the report says so and every
preference result is AI-assessed.

Roles are kept apart:
1. Generator: submits jobs through the ledger and stores each original untouched, with its sha256, request id and
   provenance, in the private bucket.
2. Anonymiser: a script, no model. It makes review copies at one resolution, frame rate and codec, renames them to random
   ids, splits audio for a separate audio pass, and writes the key outside the repository. Review copies are never
   published. No visible mark or provenance signal is removed, cropped or covered. A clip that reveals its maker is
   recorded as a blinding break and still scored.
3. Order: a seeded generator fixes fixture order and left or right position; the seed is committed only as a hash.
4. Rater: sees review copies and the rubric only.

Limit, stated plainly: one session directs all of this, so the separation is procedural. It holds only as far as the
rater agent is given nothing but the review packet. "Blinded where feasible" (U14.6) is the most that can be claimed.

Two more limits of the AI-blind arm: it reads sampled frames, not playback, so its motion and coherence scores are
labelled "from sampled frames"; and it cannot hear, so audio is rated by the owner only or not at all.

## 6. What is measured

- Unit of analysis: one outcome per fixture, per comparison, per rater arm. Repeats inside an arm are reduced to one
  outcome (the majority) before any test.
- Take 1 decides preference and first-pass acceptance. A re-roll counts only for cost and for stage 4's production figure.
- Judged on a written 1 to 5 rubric: cinematic quality, factual and visual accuracy against the fixture's checklist,
  reference fidelity, motion naturalness, temporal coherence, character consistency, emotional effectiveness, prompt adherence.
- Counted: critical defects (a written list, `fixtures/critical-defects.md`; a critical defect makes the clip unusable),
  first-pass acceptance. Acceptance is derived by script, never judged: no critical defect marked present, and at least 3
  on cinematic quality and on prompt adherence (audio: on fidelity to the request and on technical cleanliness). The
  wording and anchors are in `fixtures/rubric.md`.
- Operations: latency, peak VRAM and GPU seconds (open weights), billed amount from the provider's response, manual
  minutes and interventions, failures and recovery.
- Cost per accepted second = (generation spend + correction spend) / accepted usable seconds. In stages 1 to 3 there is
  no correction step, so the figure is labelled generation-only. With no accepted seconds it is reported as "no accepted
  seconds" with the spend, never as zero. Stage 4 gives one measured figure with no interval.

## 7. Stages (figures from `eav bench-plan check` on the plan file)

| Stage | Purpose | Runway cap | 85% line | Planned worst case | What it may claim |
|---|---|---|---|---|---|
| 1 | screening | 22 | 18.70 | 18.42 | nothing statistical |
| 2 | selection | 9.90 | 8.415 | 6 to 11 paired cells, by the survivors' prices | exploratory only |
| 3 | confirmation, held-out fixtures | 13 | 11.05 | 6 to 12 paired cells for the two finalists | the one confirming test |
| 4 | one real scene | 5.10 | 4.335 | 3 or 4 shots with one re-roll each | integration, not preference |

Stage 1. Six screening fixtures x 8 candidates at 3 s (5 s for `hailuo3` and 4 s for `veo3.1_fast`, their documented
minimums): US$16.38. Three editing fixtures x 4 image candidates: US$1.20. One `aleph2` edit: US$0.84. Total US$18.42
against a line of US$18.70. No re-rolls: a failed first take is the measurement. One rule removes a
candidate: critical defects in 3 or more of its 6 clips, or it cannot take the fixture's reference or duration. At most
three survive, ranked by first-pass acceptance, ties to the cheaper. The AI-blind arm judges against the written
critical-defect list; the owner may overrule. Six clips cannot rank models reliably (a candidate with 60 percent true
acceptance is ranked above one with 40 percent only about two times in three), so a survivor list is a cost control, not a finding.
Screening clips are not all the same length, so they are judged one by one against the defect list and never side by side.

Stage 2. The 12 comparison fixtures, 6 s. Up to three survivors, paired by fixture. Of the 56 possible sets of three, only
4 fund at least 6 cells (each is `gen4_turbo` and `gemini_omni_flash_1.2` with one of `wan3`, `happywan`, `veo3.1_fast` or
`hailuo3`); of the 28 pairs, 23 do. The five pairs that do
not are `kling_4` with `gen4.5`, `hailuo3`, `happywan`, `veo3.1_fast` or `wan3`. If the three survivors cannot fund 6
cells, the dearest is dropped by rule; if the remaining pair cannot either, the stage reports INSUFFICIENT EVIDENCE for
that pair and does not rank it. Fixtures are taken in a seeded order balanced across the six categories. GPU pool: 12 Wan2.2 TI2V clips and a
four-clip pilot, US$7.20 against a line of US$7.65, when the GPU route is open. Output: two finalists. Everything from this stage
is exploratory, because the finalists are chosen on it.

Stage 3. The 12 held-out fixtures, two finalists, 6 s. 23 of the 28 possible pairs fund at least 8 cells. `kling_4` with
`gen4.5` funds 6, and `kling_4` with `hailuo3`, `happywan`, `veo3.1_fast` or `wan3` funds 7: for those five pairs the
stage can state a direction only, never a clear difference. The conclusions of stage 2 and the analysis below are
written down before the held-out set is opened and are not changed afterwards.

Stage 4. One real scene of a title, 3 or 4 key shots of 6 s, one finalist, one re-roll allowed per shot. `kling_4` cannot
fund three shots with re-rolls inside this stage. It starts only after the owner has approved that title's references,
and its clips enter a published film only after that film's own rights, clearance and acceptance gates. It records real
manual minutes, failures and the cost per accepted second.

## 8. Decision rules (frozen before stage 2)

- One primary endpoint: forced-choice preference (A, B or no preference) between the two finalists on held-out fixtures.
  One primary test per rater arm. Every other metric is descriptive, reported with an interval and the words "not tested".
- CLEAR DIFFERENCE needs all of: held-out fixtures; at least 8 non-tied pairs; exact two-sided sign test below 0.05
  (8 of 8, 8 of 9, 9 of 10, 10 of 12); and, where two arms exist, no arm pointing the other way. Otherwise NO CLEAR
  DIFFERENCE. Six of six gives p = 0.031 but is under 8 pairs and does not count.
- If exactly two candidates survive stage 1, stage 2 selects nothing; its pairs and stage 3's are then both untouched by
  selection and the confirming test may use both sets. This is decided when stage 1 ends, before stage 2 is scored.
- Secondary comparisons that are tested at all are Holm-adjusted together. Scores, when the scoring code exists, use a
  paired sign-flip permutation test (exact up to 16 fixtures); the 0.3-point margin is frozen with this section.
- No equivalence is claimed. NO CLEAR DIFFERENCE means the benchmark could not tell, not that the models are the same.
- What NO CLEAR DIFFERENCE leads to: the routing choice goes to the candidate with no more critical defects and the lower
  cost per accepted second, or stays with what already works. The report calls that a cost-based choice. It never says
  "better" (U14.9). External leaderboards only propose candidates (U14.10).

## 9. Model-assisted reviewer: OFF

The owner has said no additional paid Gemini calls. The benchmark stands without this arm, and no rule above depends on it.
If the owner later authorises it in their own words:
- Only `gemini-3.1-flash-lite` through `eav gemini-review` and the shared ledger. That adapter reviews one clip against a
  yes, no or unclear checklist. It has no pairwise and no 1 to 5 mode, so it flags defects and does not state preference.
- Two different figures, never confused. Estimated usage: unmeasured for our clips (one small smoke clip is the only
  first-hand count). Worst case held: each audio or video review reserves US$0.530432 until it settles, and an unknown
  outcome keeps that amount counted. About 15 such reservations fit under the US$8 soft threshold and 18 under the US$10
  maximum, so reviews run one at a time and an unknown is reconciled before the next.
- Version 1's prices for two other Gemini models, its token heuristic and its repeats are withdrawn: those models are
  refused by the ledger, and a repeated identical packet returns the first answer without a new call.

## 10. GPU route

The pilot's managed-GPU part is Runpod. No key is stored, so no balance is read and no job can start. Modal is not part
of this pilot's ledger. Colab units the owner already holds could run the open-weight arm in an attended session; that
is the owner's choice of route and is not assumed. The plan's GPU figures are placeholders until a Runpod price is read.

## 11. Stop rules

1. The 85 and 95 percent lines of section 2, per stage and per pool.
2. A candidate whose first three clips of a stage all have critical defects is dropped for that stage.
3. Queued or THROTTLED answers above the account's concurrency are waited out. Work is never spread across extra projects
   or keys to avoid a limit.
4. An API that returns a model or a price different from the plan stops that candidate. No silent substitution.
5. A blinding or leak failure that cannot be repaired, or a licence blocker, stops the benchmark.

## 12. Rights and terms, open

Third-party terms through Runway (Veo, Kling, Wan, HappyWan, MiniMax) are unverified. Runway's terms on training with
pay-as-you-go inputs are unresolved, so no title reference is sent until that is read. Historical fixtures avoid real,
identifiable people. Realistic generated scenes need the platform's synthetic-content disclosure when published. None of
this is cleared here: clearance is the owner's.

## 13. Gates before any paid stage (state on 16 December 2026)

| Gate | State |
|---|---|
| Plan arithmetic | checked by `eav bench-plan check`: no errors |
| Plan frozen | NO: draft |
| Prices first-hand | Runway yes (documentation page, not the billing page); GPU no |
| Durations and resolutions per candidate | READ first-hand for the eight video candidates (`runway-durations-firsthand.md`); two assumed offers were not offered and are replaced. NOT read: image tiers, the input-length limits of `aleph2`, whether audio changes the price of `wan3` and `happywan`. Documented is not tested |
| Candidate ids in the ledger policy | NO for five ids (section 4) |
| Fixtures written, held-out set sealed, critical-defect list and rubric written | PARTLY: 24 development records written and checked, 14 held-out records sealed (16 Dec), critical-defect list and rubric written; all DRAFT, one reference pending (`D-E-3`), the Bengali line unread by a Bengali speaker, the rubric untried on a real take |
| Anonymiser, order seed, rating packet, statistics on ratings | BUILT AND TESTED on synthetic clips (16 Dec): `eav bench-plan order-seed`, `order`, `anonymise`, `ratings-check`, `ratings-summary`; 36 tests; dry run in `fixtures/dry-run/`. Not used on a real take. The owner's rating form and the AI-blind rater's instructions are not written Since 16 Dec (supervisor finding BR-001): the packet's identity is checked (rules P1 to P4) and a held-out summary is made only when bound to the opened seal, the frozen plan's confirmation stage, the matching order file and the sealed records (B0 to B6); an `HO-` id alone proves nothing. |
| Editing and audio arms fully specified | NO |
| Owner's go-ahead for the first paid stage | NOT GIVEN and not requested here |
| Runpod key and funded balance | NO |
| Gemini reviewer | OFF by the owner |
| Third-party terms read | NO |

## 14. Built now, without spend

- `benchmark-plan.json` and `eav bench-plan check` (rules E1 to E7, gates G1 to G4), with exact sign test, minimum wins,
  Wilson interval, Holm and cost-per-accepted-second functions and their tests.
- `fixtures/`: the fixture records, `eav bench-plan fixtures-check` and `fixtures-seal` (rules F1 to F10, gates H1 to H4)
  and the held-out seal.
- `eav bench-plan order-seed`, `order`, `anonymise`, `ratings-check`, `ratings-summary` (rules R1 to R11), with a dry run
  on synthetic clips in `fixtures/dry-run/`.
- Still to build without spend: the owner's rating form, the AI-blind rater's instructions, and the editing and audio
  arms.
