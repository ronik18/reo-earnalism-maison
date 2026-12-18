# Model independence: registry, router, task packets, metering, qualification

Status: SPECIFIED, nothing built, no route qualified. Source: owner mandate, section O
(`../OWNER_AMENDMENTS_20261218B.md`). Packages: M1, M2, M3, M4, K2 in `../TASK_LEDGER.json` (Phase 2).
Architecture and rules here are the principal's; implementation and tests are assigned to Codex once each
package is registered in `../WORKSTREAMS.json`. Phase 1 (the three films) is never delayed for this.

## 1. Aim, and what this is not

A later film is run by the cheapest route that has been shown, on blind paired evidence, to do a given kind of
task as well as the route used today. The premium model is kept for one-time system improvement, hard creative
calls and true exceptions. This does not lower any threshold, change any spending cap, or move any decision the
owner keeps (spending past a cap, publishing, rights, the owner's own approvals, a contract relaxation). A token
saving is a target; it is never a reason to accept worse work.

## 2. Task types

One list, kept in the registry. First version (extend only with a recorded reason):

| Group | Task types |
|---|---|
| Deterministic | `script_run` (render, encode, hash, lint, meter, test, store) |
| Collection | `inventory`, `evidence_collection`, `source_fetch_and_hash`, `rights_row_fill` |
| Authoring | `brief_writing`, `shot_spec_authoring`, `diagram_build`, `composite_build`, `mix_arrangement`, `script_drafting`, `caption_and_metadata` |
| Checking | `maker_self_check`, `fact_verification`, `source_comparison`, `independent_still_review`, `independent_motion_review`, `independent_audio_review`, `adversarial_code_review`, `rights_adversarial_review` |
| Judgement | `plan_approval`, `contract_drafting`, `contract_freeze_read`, `whole_film_review`, `defect_diagnosis`, `architecture_decision` |
| Never routed | anything the owner keeps; final acceptance of a film; a release decision |

## 3. Capability registry (M1)

File: `capability-registry.json` beside this spec, checked by a command that fails closed. One entry per
(task type, route):

- `route`: tier (`script`, `cheap_model`, `mid_model`, `premium_model`), provider, model family, effort, tools allowed.
- `status`: `incumbent` (the route in use today under `../MODEL_ALLOCATION.yaml`; it is the comparison arm, not a
  proven optimum), `qualified`, `escalate_only` (may assist, may not own the task), `unqualified`, `disqualified`.
- `profiles`: the section profiles the status holds for (the six of `references/section-profiles.json`).
- `evidence`: the qualification run that earned the status, by path and hash. No evidence, no `qualified`.
- `served_model`: the model identity the evidence was produced on, as the harness reported it. A status does not
  carry over to another model version: the entry falls back to `unqualified` until re-run.
- `demoted_by`: a production failure traced to the route sets `escalate_only` at once, with the defect's id.

Start state: every route is `incumbent` or `unqualified`. Nothing is `qualified` by declaration, by a model's
reputation, or because it "has worked so far".

## 4. Task packet (M1, K2)

The unit of work handed to any route. JSON, bounded, self-contained:

`id`, `task_type`, `profile`, `title`; `inputs` (path and sha256 each; nothing "see the repository");
`intelligence` (ids of ledger entries from `references/intelligence/` that apply: only entries that are
validated and default-eligible may be given as instructions; failed entries may be given only as "do not");
`acceptance` (the script, or the independent checking task type, that decides the output);
`output_schema` (bounded fields; a maximum size); `budget` (attempts, tokens, wall time);
`forbidden` (paths, actions, spends); `dedupe_key` (sha256 of the canonical packet).

A packet whose `dedupe_key` has an accepted result is answered from the stored result, not run again. A packet
is compiled by software from contracts, shot specs and ledger entries; a model does not re-read the programme to
write one.

## 5. Router (M2)

Input: a packet. Output: a route, or HOLD.

1. Candidates: registry routes for the packet's task type and profile with status `qualified`; if none, the
   `incumbent`. Never `unqualified`, `disqualified`, or `escalate_only` as owner of the task.
2. Order by expected cost (measured by M3, not guessed); pick the cheapest that is available.
3. Before a paid route: the provider ledger's cap check. A route that would pass a cap is not a candidate.
4. Record the served model. If it is not the route's model, the result is not used and the packet is re-routed.
5. Escalate one tier when: two attempts by a route fail the packet's acceptance; two checkers disagree; no
   validated ledger entry applies and the task type is in the Judgement group; the packet is marked novel.
6. Fail closed: no candidate, an unreadable registry, an unknown task type, or a "never routed" kind gives HOLD
   with the reason. HOLD is a correct outcome. The router never substitutes a model to keep work moving.

## 6. Metering (M3)

Per packet: route, served model, attempts, tokens in and out as the harness reports them (else `unavailable`,
never estimated as measured), elapsed time, outcome (accepted, rejected, escalated, held). Per title: compute
cost from the one provider ledger, accepted seconds of media, elapsed production time, count of premium
interventions and what each was for. Token counts only: no account balance and no session cost figure is stored
(owner, 16 December). First use: the Earth flagship as the baseline of the incumbent routes, from records that
already exist; what the records cannot show is written `unavailable`.

## 7. Qualification (M4)

Paired and blind, reusing the benchmark tooling (`benchfixtures`, `benchrate`, `benchplan`):

- The same packets go to the incumbent and to the candidate route. Outputs are stripped of route marks and
  shuffled; acceptance scripts run first; an independent reviewer who does not know the route rates the rest.
- Fixtures per task type: a representative set (may be used to tune prompts and recipes) and a held-out set
  (sealed, never shown to the routes' prompts, the recipes or the intelligence ledger before the run). Verdicts
  come from the held-out set only. Accepted positives come only from productions that were actually accepted;
  rejected candidates are kept and labelled as negatives. Today no film is accepted, so no positive exists yet.
- A candidate is `qualified` for a task type and profile only if, on the held-out set, all of these hold:
  no hard quality, accuracy, rights or legal gate is violated by the candidate at all (zero, not "no more than the
  incumbent"); on every mandatory dimension (quality, scientific accuracy or literary fidelity, temporal
  continuity, rights handling, perceptual result, as the task type has them) non-inferiority is SHOWN, not merely
  not refuted; and its checker-caught defect rate is not higher.
- Non-inferiority is declared before the run and frozen with the fixture set: the margin per dimension (the
  largest shortfall that would still be called equal), a one-sided confidence level, and the number of packets
  that gives the test power to pass a truly equal route. The candidate passes a dimension only when the
  one-sided bound on its shortfall lies inside the margin. Failing to show that it is worse proves nothing: a
  small or noisy sample returns INSUFFICIENT EVIDENCE. (Corrected on Codex's review, 18 December: an earlier
  wording accepted a route when a sign test did not show it worse.)
- Anything short of that is INSUFFICIENT EVIDENCE and the route stays `unqualified`. A difficult case that only
  the premium route solves makes the task type, or that kind of packet, escalate; it is not averaged away.
- Bharat at the Crossroads and Bicharak are Phase 3 tests of the whole system. They are not qualification
  fixtures and nothing is tuned on them; package T1 states what was and was not seen before them.

## 8. Build order

M3 (measure the baseline) → M1 (registry, packet schema, checker) → K2 (packets compiled from validated ledger
entries) → M2 (router, with a failure drill in H1) → M4 (first qualification runs: Collection and Authoring
types first, where a wrong answer is caught by a script or an independent check). Checking and Judgement types
are qualified last and one at a time. Each package is done only on its acceptance line in the task ledger, with
a reciprocal review; tests alone do not close one.
