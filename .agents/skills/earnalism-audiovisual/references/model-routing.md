# Model routing: cheapest adequate worker, same bar

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

Owner mandate, 22 December 2026 (`docs/media-studio/OWNER_AMENDMENTS_20261222.md`, section AP). It changes who does
the work, not what passes. No quality, accuracy, rights, review or release requirement moves, and no threshold is
lowered to save usage. Allocation: `docs/media-studio/MODEL_ALLOCATION.yaml`. Benchmark seed:
[calibration](calibration/regression-benchmark-seed-20261222.json).

## The order

1. A script or an existing tool (file checks, hashes, media processing, encoding, tests, monitoring).
2. The cheapest **qualified** model for the task category.
3. A premium model only for: original cinematic direction; difficult storytelling decisions; scientific ambiguity;
   hard visual reconstruction; persistent defects; complex architectural failures; independent high-stakes creative
   criticism.

Try medium reasoning effort before higher, and higher before the maximum.

## By task category

"Not qualified" means: a cheaper model may do the work, and its output is checked as before. No category has a blind
comparison on record yet. Review rows also need a reviewer that can see or hear the media, or the row stays on hold.

| Task category | Default route | Qualification | Checked by | Escalate to |
|---|---|---|---|---|
| File verification, hashing | script | not a model task | the script's exit code | sonnet, if the script cannot say |
| Caption alignment | script (caption tools, checker) | not a model task | checker, then as before | sonnet |
| Media processing, encoding, rendering | script | not a model task | meters, gates, hashes | sonnet for a failing tool |
| Monitoring, job collection | script; else haiku | not qualified | the job registry | sonnet |
| Regression tests | script | not a model task | the test result | sonnet |
| File discovery, inventory, extraction | haiku | not qualified | the requester | sonnet |
| Ledger and evidence collection | sonnet | not qualified | integration owner | opus |
| Rights rows | sonnet drafts from records | not qualified | release gate and an independent read | principal; the owner for rights |
| Code implementation | sonnet | not qualified | tests, then code review | opus |
| Code review | sonnet, never the author | not qualified | integration owner | opus |
| Clip review of picture | a reviewer that did not make it and can see it | not qualified | as before | opus |
| Audio review | a model with a passing audio control for that language | not qualified | meters; else **nobody** | **nobody** in the publish verdict |
| Whole-film review | opus or stronger, independent | not qualified | as before (FV-1) | principal; **nobody** for what none can judge |
| Script fact reads | sonnet against primary sources | not qualified | a reader who is not the author | principal on ambiguity |
| Creative direction | principal | reserved | independent review | principal |
| Shot design | sonnet from validated specs and presets | not qualified | plan review, as before | principal |
| Defect diagnosis after two failed attempts | principal | reserved | independent review | owner, for money or scope |
| Architecture, hard integration | principal or opus | reserved | independent review | owner, for a design deviation |

The maker of a thing never approves it, whatever model made it.

## Real mechanisms and their limits

- A new worker's model is set when it is started: the agent tool's model name (`sonnet`, `opus`, `haiku`, or the
  principal's own if none is named).
- A running worker keeps its model. To change it, start a new worker with a compact hand-off.
- The principal session cannot switch its own model. The owner can, with the `/model` command (the model picker).
  That is the whole manual instruction.
- Reasoning effort can be set per new worker where the session's tool offers it; try medium first.
- The other workstream chooses its own models; nothing here changes them.
- Never record a switch that did not happen. Each hand-back states the model the worker ran on; record that, or
  "unknown". A mismatch is logged and the package re-routed.
- Workers share one allowance: parallel workers are not extra capacity.

## Qualifying a cheaper route

1. Use the benchmark seed. The candidate gets each item's `blind_input` only, never the finding.
2. Compare its findings with the validated finding, per category, and separately per title.
3. A category qualifies only with zero material misses; a failed category goes to a stronger model.
4. Use existing evidence; no paid generation for these comparisons at first.
5. Record the result, the model and the items in the intelligence ledger. A passing comparison is evidence for a
   disposition by an independent reviewer; it does not make a default by itself.

## Using less for the same accepted output

- Give each worker a short task with the file paths it needs, not a repository tour.
- Do not re-read an unchanged checkpoint, re-run a passed test on unchanged inputs, assign a task twice, or
  regenerate an accepted asset.
- Hand off with hashes, paths and a short evidence list; raw logs stay on disk.
- Read the failed entries of the intelligence ledger before planning a stage, and use validated specs, presets and
  recipes before asking a premium model to decide again.
- No premium worker waits on a render or a job; schedule a check or use a script.

## When the premium allowance is short

Carry on with qualified work and scripts. Set aside only the task that truly needs premium judgement; do not hold a
film or another workstream for it. Enable no paid overage, buy no credits, move to no billable interface and raise no
limit.

## What is measured

Only what can be observed. The session's money or allowance figure is never written to the repository.

| Measure | Source |
|---|---|
| Workers started, and the model of each | task notices and hand-backs |
| Tool calls and elapsed time per worker | task notices |
| Accepted shots and accepted minutes | the title's review state |
| Cost per accepted shot / minute | workers, tool calls and elapsed time divided by accepted shots / minutes |
| First-pass acceptance | review state: accepted on the first review / reviewed |
| Rework rounds | review state and the title's `decisions.jsonl` |
| Defect escape (found after an acceptance) | later reviews and whole-film review findings |
| Compute and provider spend | the existing ledgers, under their own rules |

A figure that is not observed is written as not measured.
