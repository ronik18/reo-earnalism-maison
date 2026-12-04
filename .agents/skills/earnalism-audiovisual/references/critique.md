# Critique loop: `eav critique`, `eav critique-loop`

Owner, 4 Dec 2026: build the critique step for iterative evaluation of the outcome, and keep going until the critique's expectations are
met. The loop is bounded (see Stops). It is a pure, deterministic evaluator: no provider call of its own, no posting, no clock in its
findings, and it never touches `production/audiovisual/**`. The design is in `docs/superpowers/specs/2026-12-04-eav-critique-contract.md`;
where this page says "per the contract", the command or behaviour is specified there and lives in `eav/critique*.py` and `eav/cli.py`,
which other workers own: read `eav critique --help` for the final flags.

## What the commands do

```
eav critique      --root R --film N [--round K] [--judge]      # one round (per the contract; flags per the CLI)
eav critique-loop --root R --film N [--max-rounds 3]           # rounds until a stop (per the contract; default 3 rounds)
```

A **round** runs the machine checks over what the pipeline already wrote (shot plans, `qc/report.json`, the retention plan, WebVTT, cue
mixes, the rubric report) and compares each result with the expectations in `references/critique-expectations.json`. Expectations cover
nine dimensions: voice, score, transitions, picture, retention, packaging, continuity, captions, labels. Each expectation is either

- **machine**: answered by named checks (shot length band, loop reuse, voice over music margin, transition gaps, caption speed, the hook in
  the first 30 s, the ending line, and thin wrappers over the rubric, retention and benchmark checks). A check is `pass`, `fail`,
  `not_run` or `advisory`; `not_run` is never a pass.
- **judged**: a person-level call (expressiveness, mood fit, smooth transitions) that files cannot answer. With `--judge` eav writes
  `make/critique/round-NN/request.json` (contact sheets, transcript excerpts, the checklist). **Only root answers it**, by writing
  `critique-review-NN.json`; critique reads that file. A judged item with no review is `not_run`.

Each open expectation becomes a **finding**: id, expectation, check, severity (blocker, major, minor), evidence paths and a **fix** with a
kind:

| Fix kind | Meaning |
|---|---|
| `auto` | an allowlisted fix eav may apply itself or print as an exact command |
| `owner` | only the owner can decide it (a pick, a licence, a waiver) |
| `operator` | needs a provider or device run an operator performs |
| `root` | root edits or re-reviews it |

Label, licence and rights findings are never `auto` and never waivable.

## Allowlisted fixes and caps

Only these are applied automatically: regenerate named shots through the existing automatic-fix route while `budget.reserve_used` stays
inside the 25% reserve; re-mix; re-cut or re-time; re-run a deterministic stage. If a subprocess cannot be wired safely the loop prints the
exact command list and says so. It never edits creative inputs, never approves or waives anything, and never exceeds the Modal US$10 per
title and US$42.50 per month caps, the Colab caps or the ElevenLabs caps. Spending still goes through the integration line's modal-jobs
workflow and the existing quote/ledger path.

## The five stops

`eav critique-loop` writes `make/critique/report.json` (`eav.critique-report/1`: the verdict `met` or `open`, the stop reason, the
findings of every round) and stops with one named reason:

1. `met`: every expectation passes or is owner-accepted, and no judged item is `not_run`.
2. `round_limit`: `--max-rounds` rounds ran (default 3).
3. `no_progress`: the same set of finding ids twice in a row.
4. `over_reserve_or_cap`: the next fix would pass the 25% reserve or a spending cap.
5. `needs_owner`, `needs_root` or `needs_operator`: what remains is not eav's to do; the finding names whose.

## What `met` means

`met` is a **proposal for the owner's G5 watch, never an approval**. It does not publish, post, stage or waive anything, and it does not
replace the rubric's blocking items, the clearance, or the owner's own watch. The loop never runs inside `make`: `make.MAKE_ALLOWED` is
unchanged and `make` does not call `critique` or `critique-loop`.

## The rubric item

`story.critique_expectations` (`"when": "critique"`, listed only when `make/critique` exists) reads `make/critique/report.json`. It passes
only when the final verdict is `met` with no judged item `not_run`; anything else shows as `advisory`. It is advisory and waivable, never
blocking, and changes no other item; a style pack may only tighten it ([quality rubric](quality-rubric.md)). The contract named it
`critique.expectations`, but the rubric's validator requires `<dimension>.<name>` and has no `critique` dimension (adding one would change
every report's dimension rows), so it is filed under `story`.

## Honest limits

- Expressiveness, mood fit and smooth transitions cannot be measured from files. They stay `not_run` until root reviews them, so a loop
  can stop at `needs_root` with the machine checks all green.
- The benchmark targets are observed in reference videos, not proven to cause retention ([growth engine](growth-engine.md)). Meeting
  them is evidence, not a result.
- A machine check measures the rule it names (for example captions per second), not whether the film is good. Listening and watching
  remain the owner's G5 review.
