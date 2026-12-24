# Improvement loop

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

How the skill learns from its own work without repeating a mistake and without turning one bad day into a rule. This
page is the map of the loop as it is implemented: each step names the command or file that does it. It adds no
mechanism. Scope of decisions is in [autonomy](autonomy.md); the prose lessons people read are in
[lessons](lessons.md); the lessons the code reads are in [`lessons-registry.json`](lessons-registry.json).

```
evidence -> hypothesis -> experiment with a stop rule -> verification -> promotion -> retirement
```

A step may only be entered from the one before it. In particular: **an unverified hypothesis is never promoted to a
blocking rule, and a single incident never generalises.**

## 1. Evidence

| Source | What it is | Where it lives | Written by |
|---|---|---|---|
| Gate reports | What a machine check found on a candidate or a cut | `review/check-<job>.json` (`check-candidates`), `review/import-check-<job>.json`, `<stem>.gate.json`, `qc` and `film-score` reports, `quality/film-NN.json` | code |
| Still reviews | The independent reviewer's record of each still and clip against the canon | `still-review sheet` and `record`; flags with `still-review flag` | a reviewer; root records |
| Owner sittings | The owner's picks and words: sheets, voice, the watch, a flag | `owner-sitting --quote`, `refpipe-freeze --quote`, `still-review flag --source owner`, `episodes --approve` | the owner's words; root records |
| Defect ledger | One row per recorded defect, typed by kind, with its source (gate, review or owner) | `<title root>/learning/defects.jsonl` (`eav/defects.py`), append-only | code, from the three sources above |
| Unclassified store | A reviewer's defect whose wording maps to no kind yet; kept, never dropped | `<title root>/learning/unclassified.jsonl` | code |
| Lessons registry | Every lesson with the gate that enforces it, or `open` with what is owed | `references/lessons-registry.json` (`eav/lessons_registry.py`) | root |
| Decisions log | Every autonomous decision, its evidence and, later, its outcome | `<title root>/decisions.jsonl` (`scripts/decide.py`, `--kind outcome` for what came of it) | root |
| Pick outcomes | What happened later to each pick root made | `<title root>/learning/ledger.jsonl` (`retro --root R --film N`) | code |
| Critique reports | Machine checks plus the judged items root answers | `make/critique/report.json` (`critique`, `critique-loop`) | code and root |
| Published performance | The owner's YouTube Studio export, when the owner supplies it | `analytics --root R --csv FILE [--week W --record]` | the owner supplies; code reads |

Rules of evidence, as the code holds them:

- **A ledger row is a symptom**: what was seen, and by whom. It is not a cause. A cause is recorded only by a named
  person with an evidence file (`learn-cause`), and it changes no count, rule or hold.
- **An incident is not a row.** The candidates of one still, and its review and gate rows, are one incident
  (`defects.incident`). Counts are of incidents.
- **Authority is ordered**: gate, then review, then owner. A lower source never overrides or retires a higher one's row.
- **Reviewer wording is mapped, not guessed.** What a reviewer calls a defect is mapped to a taxonomy kind through a
  versioned map ([`defect-map.json`](defect-map.json), added 15 Dec 2026); an unknown kind is kept in the unclassified
  store and surfaced (`learn-report`), never matched by loose substring and never discarded.
- **Published performance is advice.** `analytics` writes one keep, repackage or stop line a week and labels any
  comparison under 10 videos as noise. It feeds no gate and no route. Nothing here predicts reach or revenue.
- **Anything nobody looked at is unassessed**, not passed.

## 2. Hypothesis

A hypothesis is a statement that could be wrong: "this kind of shot produces this defect", "this limit is too loose",
"this instruction wording prevents it". It is written down before anything is changed.

| Where a hypothesis is written | By |
|---|---|
| A registry proposal: `learn` proposes one lessons-registry entry per kind, always `open`, with its incident count and its basis (`symptom` or `verified_cause`) | code proposes (`learning/rules.json`, `registry`); root adopts it |
| An open lesson (`status: "open"`, `gate: null`) that says what is owed | root |
| A threshold proposal: `learn` proposes only a known threshold moved in its stricter direction | code proposes (`calibrate` block); `calibrate` decides |
| A decisions row before a trial | root (`scripts/decide.py`) |
| A line in `lessons.md`, once a finding has recurred twice | root ([autonomy](autonomy.md), self-learning loop) |

A proposal is never a gate. `learn` writes proposals and advice; it blocks nothing on one incident.

## 3. Experiment, with a stop rule

Every loop that changes something is bounded, and its stop is named before it starts.

| Experiment | Command | Stop rule |
|---|---|---|
| A fix for one shot | `fix-next --root R --key K --kind KIND` | at most 2 rounds a shot ([`fix-recipes.json`](fix-recipes.json) `max_rounds`), then the fallback `swap_shot`; every round logged |
| A pilot before a batch | an edit job of at most 6 shots, named in the batch spec's `pilot` | the batch is refused unless the pilot is imported, its canon review covers every pilot shot and at least the pass rate of them have a passing candidate (`eav/pilot.py`) |
| A critique loop on a film | `critique-loop --root R --film N [--max-rounds 3]` | a named stop: met, round_limit, no_progress, over_reserve_or_cap, needs_owner, needs_root, needs_operator |
| A build, critique, retro, tune cycle | `evolve --root R --film N [--max-rounds 3]` | the same family of stops; two rounds without gain end it; at most one bounded policy change a round, and only when the backtest does not get worse |
| The pick judge | `choose --backtest` over the owner's own past picks | the judge picks stills only after the backtest enables it; otherwise it recommends |
| A gate threshold | `calibrate --gate {face,motion,identity} --labels FILE [--propose] [--record]` | decided on labelled files; `learn` never proposes a looser limit |
| A speed or cost method | the protocol in [speed and cost benchmarks](speed-cost-benchmarks.md) | adopted only if gate pass rate and reviewer acceptance are not worse on the fixed set |

The loops that spend run inside the caps and the recorded reserve, and all of them stop for the owner at spend past a
cap, rights and publishing.

## 4. Verification

A hypothesis is verified when the evidence that would have shown it wrong was looked for and not found:

- **Recurrence.** Two distinct incidents or more of the same kind (`learnrules.HARD_AT`, `defects.OWED_AT`). One
  incident is advice.
- **A verified cause**, where the rule depends on *why*: `learn-cause --root R --row HASH --cause ID --verified-by WHO
  --evidence FILE`. A gate cannot write one, and the evidence file must exist.
- **A test that fails without the rule.** A gated lesson names a gate that resolves: a machine check, a lint code, a
  critique expectation, a test (`path::test_name`) or a policy constant. `lessons_registry.problems()` is empty only
  when every gated lesson's gate exists; the test suite asserts it.
- **A measured comparison** for a method or a threshold: the backtest, the calibration labels, the benchmark set.
- **An outcome**: `decide.py --kind outcome` records what came of a decision; `retro` records whether a pick was later
  overruled or reworked. A reversed or regretted decision is a lesson.

## 5. Promotion

The ladder. Each rung needs the one below it, and nothing skips a rung.

| Rung | What it is | Blocks? | Needs | Where |
|---|---|---|---|---|
| 0 | A recorded incident | no | a ledger row from a gate, a review or the owner | `learning/defects.jsonl` |
| 1 | Advice: a guard clause for the editing model, a review line for the still reviewer, a lint advice code (`?`) | no | one incident of the kind | `learn` writes `learning/rules.json` (`guards`, `review_lines`, `lint`); `refpipe-compose --guards`; `shotlint.lint(learned=...)` |
| 2 | A hard learned lint rule (L101 and on) for this title | yes, at plan approval | two distinct incidents of the kind with a relevant action word | the same `rules.json`, `level` hard from `HARD_AT` |
| 3 | An owed lesson: the film score is held below its gate | yes | a kind seen in two incidents that no enforced gate catches and no gated lesson names | `defects.owed`, `film-score` ("lessons owed") |
| 4 | A gated lesson in the registry | yes, through its gate | a real gate (check, lint, expectation, test or policy) that resolves, written by root from recurring incidents | `lessons-registry.json`, `status: "gated"` |
| 5 | A fix recipe or playbook entry for the kind | routes the fix | recorded incidents to write it from, and its regression fixture | `fix-recipes.json` (`recipes`, `playbook`) |
| 6 | A tightened gate threshold | yes | calibration on labelled files | `calibrate --record`, `references/calibration/` |
| 7 | A rule of the skill for every title: a shotlint code with a test, a brief line, a SKILL.md gate | yes | recurrence across the evidence, a test, and, where it changes the approved design, spend or rights, the owner | `eav/shotlint.py`, `references/briefs/`, `lessons.md`, SKILL.md |

Every promotion carries four things, or it is not made. This is root's procedure: the code records the fields named
below, and it does not refuse a promotion that lacks one (section 8 lists the registry's optional fields, section 9 what
does not exist yet).

- **Scope.** Title, series or global, stated. `learn --root R` learns from one title's ledger;
  `learn --root R --global-root G` merges a shared ledger. A kind seen only on reference sheets has not been seen in a
  film still: the rules' `basis` records the scopes (anchor, plate, still, clip) its incidents came from, and a rule is
  not evidence about the others. A series-wide or global rule needs incidents from more than one title, or the owner's
  instruction.
- **Date.** The registry entry's `date`; the ledger row's `at`; the decisions row's `at`.
- **Attribution.** Who saw it (`source`: gate, review, owner), who verified it (`verified_by`), who promoted it (the
  decisions row and its authority). The owner's words are quoted, never paraphrased into a rule.
- **Reversibility.** How it is undone, written with it: section 6.

**What is never done.** An unverified hypothesis is never promoted to a blocking rule. A single incident never
generalises: it is advice for that title until it recurs. A gate is never loosened by this loop (`learn` proposes only
stricter thresholds; a looser one is the owner's decision with a recorded reason). A rule is never promoted from
published-performance data alone. A cause is never inferred from a symptom. A lesson is never marked gated by naming a
gate that does not exist.

## 6. Retirement

A rule that is wrong, superseded or no longer needed is retired on the record, never erased.

| What is retired | How | Limits |
|---|---|---|
| A ledger row | `defects.retire`: a new row that names the old row's hash in `supersedes`; `live` leaves both out | only the row's own source or a higher one retires it; an owner row only by an owner row with the owner's recorded resolution |
| A misclassified row | `learn-backfill --root R --reclassify [--apply]`: the old row is retired with the reason and the new one written | never an owner's row |
| A learned rule (guard, lint, review line) | it is derived: run `learn` again after its rows are retired, and `rules.json` is rewritten whole without it | nothing to hand-edit |
| A gated lesson | root sets it back to `open`, or replaces its gate, in `lessons-registry.json`, with a decisions row; the registry test must still pass | an open lesson with recurring incidents holds the film score again |
| A threshold | `calibrate` again on labelled files, recorded | a looser limit is the owner's |
| A pick root made | `choose --revert KEY` | – |
| A touch-up | `retouch-undo KEY --root R --reason "..."` | – |
| A pick-judge policy change made by `evolve` | each accepted change is one `tooling` row in `decisions.jsonl` naming the field, its old and new value and the backtest before and after (`eav/policy_tune.py`); it is undone by a later bounded change, logged the same way | one step a round; never when the backtest gets worse |
| A job or its outputs | `retire JOB --root R --reason "..."`, `supersede`, `close` | finished paid outputs are given up only by the owner (`--discard-finished`) |
| A method adopted under the benchmark rule | a decisions row that names the measurement that reversed it, and the code change that restores the earlier method | procedure, not code |

## 7. The loop on one page

1. Import, check, review: the evidence lands in the reports and the ledger.
2. `learn --root R` derives guards, review lines, lint advice and proposals; `learn-report --root R` shows counts,
   what each kind maps to, and what is unclassified.
3. Root reads what recurred, writes the hypothesis (an open registry entry, a decisions row).
4. A bounded experiment runs: a fix round, a pilot, a critique loop, a calibration, a benchmark.
5. Root verifies: recurrence, a verified cause where the rule needs one, a test that fails without the rule.
6. Root promotes one rung, with scope, date, attribution and the way back; the registry and its test are updated in the
   same commit as the gate.
7. `decide.py --kind outcome` and `retro` record what came of it. A rule that stops paying its way is retired on the
   record.

## 8. Reach, attribution and retirement of a registry entry

A lessons-registry entry may carry these fields (`eav/lessons_registry.py`, 15 Dec 2026). All are optional and are
checked when given; the 29 entries written before them carry none, and nobody's name was filled in afterwards.

| Field | Meaning | Rule |
|---|---|---|
| `scope` | Where the lesson holds: `title`, `series` or `global` | An entry without one is read as `global` (the registry ships with the skill). `title` and `series` name which one in `scope_ref`; `global` names none |
| `reviewed_by` | Who reviewed the evidence | A name, never empty |
| `promoted_by` | Who made it a lesson | A name, never empty |
| `status: "retired"` with `retired: {date, reason, by}` | The lesson is withdrawn | The entry stays in the file as the record. A retired lesson covers no critique expectation and pays no hold. `retired` on a lesson that is not retired is a fault; the day is `YYYY-MM-DD` and not before the lesson's own date |

Reach is recorded, not yet enforced: no check reads `scope` to skip a title-only lesson on another title. PROPOSED (not
implemented).

## 9. PROPOSED (not implemented)

| Proposal | What is missing |
|---|---|
| A promotion from published performance. PROPOSED (not implemented) | No route reads `analytics`; it would need many more videos than exist and the owner's decision |
| A series-level or global ledger that is written automatically. PROPOSED (not implemented) | `--global-root` reads one if root maintains it; nothing fills it |
