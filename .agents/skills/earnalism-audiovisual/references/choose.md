# choose: the pick judge

`choose` picks one candidate for the owner when the evidence is strong, and hands the owner a one-page comparison when it is not.
It judges the candidates of an imported stills job (`<key>--cN.png`) and the takes of one Wan shot. It calls no model, no provider
and no network: it writes a blind request, root's read-only reviewers answer it with files, and `--apply` rules on those files.
Code: `software/eav/choose_run.py` (command), `choose_request.py` (blind request), `choose_decide.py` (review schema and rule),
`choose_apply.py` (record, log, revert), `choose_backtest.py` (the backtest), `choose_policy.py` (policy loader). The weights and
thresholds are data: `references/choose-policy.json` (version-stamped). The reviewer brief is `references/briefs/choose.md`.

Owner handover: `references/autonomy.md` (6 Dec 2026). It covers `pick` for stills and clip takes only.

## Commands

    python3 -m eav.cli choose --root R --job JOB                    request for a stills job (one sub-request per still key)
    python3 -m eav.cli choose --root R --film N --shot SCENE/N      request for one Wan shot's takes
    ... --apply                                                      read the reviews, rule, write report.json, record the winner
    ... --revert KEY                                                 undo root's pick of KEY (a still key, or SCENE/N for a clip shot)
    python3 -m eav.cli choose --root R --backtest                    the judge against the owner's own historical picks

A scope is exactly one of `--job` or `--film` with `--shot`; `--apply` and `--revert` are two actions, never together.

## Files, under `<title root>/choose/`

| Path | What |
| --- | --- |
| `stills-<job>/<key>/` or `film-<NN>-<scene>-<n>/` | one folder per still key (a key with two or more eligible candidates) or per clip shot |
| `request.json` | schema `eav.choose-request/1`: labels A, B, C (shuffled), rubric, scale, `evidence_below`, sheets, the shot's words-only context, and `bindings_sha256`, an opaque digest of the label-to-file-hash map and of `labels.private.json`. No gate level, motion note, candidate key, file name or file hash |
| `sheets/<label>.png` | one sheet per label: a still, or per-segment frame strips plus the frames around each join, first and last frame |
| `labels.private.json`, `hashes.private.json` | label to candidate key, the ineligible candidates, the file hashes. Reviewers never read them |
| `choose-review-NN-<reviewer>.json` | one review per reviewer, schema `eav.choose-review/1` (the brief gives the exact fields) |
| `report.json` | every score, the evidence, the rule outcome and what was recorded; a stills job also has an index `choose/stills-<job>/report.json` (schema `eav.choose-report-index/1`: status, winner and recorded flag per key) |
| `choose-state.json` | written by `--backtest`: `stills_apply_enabled`, `backtest_rate`, `n`, `policy_version` |
| `backtest/` | the backtest's blind requests (`<job>/<key>/`) and its `report.json` |

A request is written again only when a candidate file, the label map, the ineligible list or the context changed (all of them are inside
`request_sha256` through `bindings_sha256`, so a candidate replaced under the same name changes the request); reviews written for an older
request are renamed `.stale` and never read. `--apply` re-hashes every candidate and the private files first: a changed file, a hand-edited
label map or a changed request refuses the whole apply and nothing is written, recorded or logged.
A request file written before `bindings_sha256` existed binds no candidate file: it is refused with that message and is written again.

Limit of the blindness: `bindings_sha256` and `request_sha256` are integrity digests, not secrets. They carry no per-request salt
on purpose: a salt would have to be stored where the apply can read it, and `labels.private.json` (the label-to-key map in clear)
sits beside `request.json`, so any reader who could use a salt could simply read that file. Blindness rests on the reviewers
reading only `request.json` and `sheets/` (the brief says so; `--apply` does not stop a reviewer from opening the private files), not on
the digest. Reviewer names are the only identity check; a reviewer who opens the private files is an owner-level breach, not a code error.

## Eligibility and statuses

Machine evidence decides who may be picked, read from three places and the worst level wins: the still gate or the clip's motion gate
(`<stem>.gate.json`, `<stem>.motion.json`), the face and eye gate (`<stem>.face.json` beside the file, and the verdicts the film `qc` and touched-stills runs write to
`qc/faces/<scene>/<key>.face.json`, matched by the file's sha256 recorded in each; one that is unreadable or records no sha256 is not
attributed to any file) and the identity
gate (`qc/identity/<scene>.json`, found by the file's sha256 in a shot's media rows; the gate runs on the assembled cut, so most candidates are
not covered). A candidate with a certain fail (gate `fail`, motion `pass: false`, red face, identity `fail`) is ineligible and can never win. A
candidate that needs review (gate review, motion `needs_review`, amber face, identity `review`, or any sidecar that is unreadable, not a
verdict, or recorded for another file by its sha256) stays eligible: if it wins a comparison, the pick needs a reviewer's written evidence
about it (below) and is recorded with `--override KEY=reason`, the reason carrying the gate's note and what the reviewers cited. A face or
identity gate that never ran says nothing. A lone eligible candidate that needs review is not recorded: it goes to the owner (`needs_owner`),
because nobody compared it with anything. `--override-fail` is never used.

| Status | Meaning | Recorded |
| --- | --- | --- |
| `only_eligible` | one eligible candidate with a clean or absent gate verdict, no review needed | yes (stills: only if enabled) |
| `no_pick_redo` | every candidate is a certain fail; redo the shot (`lessons.md`) | no, no report |
| `pick` | the decision rule holds | yes (stills: only if enabled) |
| `needs_owner` | any condition below failed; the reason is printed with the comparison sheets | no |

## The decision rule (policy version in every report)

A pick needs all of: at least `min_reviewers` (2) reviews with role `critic` (a devil's advocate never counts); all critics name
the same winner; that winner is the weighted-score leader of the critics' mean scores and eligible; no critic and no advocate
scored it under `min_dimension` (2) on any dimension, with evidence; the lead over the runner-up is at least `margin` (0.4); at least one
review has role `devils_advocate` (without one, `--apply` waits for it); and when the winner's gate says review, a critic or the advocate
wrote evidence about the winner (the request is blind, so the reviewers do not see the gate's note: the recorded reason joins it to
what they wrote). Weights:
composition 0.20, anatomy 0.25, period 0.20, identity 0.15, motion 0.10, story 0.10 (stills drop `motion` and the rest are
renormalised). Scores are whole numbers 0 to 4 and any score under 3 needs evidence. Evidence is `{label: {dimension: text}}` only: a key that is not a judged dimension of the request (a still has no `motion`) or a value that is not text makes the review invalid, and only text under a judged dimension of the winner's label counts as a written look at it. Reviewer names must differ; reviews must all
answer one request. A key with no reviews yet is reported as waiting and left alone.

Policy changes (`eav evolve`, which is the only command that tunes, or by hand) are version-stamped. `references/choose-policy.json` exists in two trees, `skills/earnalism-audiovisual/references/`
and `.agents/skills/earnalism-audiovisual/references/`: mirror it to both and commit both in the same commit (`test_mirror_identical` checks), then rerun
`choose --backtest`, because `choose-state.json` names the policy version it was written for and stills apply stays off until it matches.

## First-use protocol

1. Request: run `choose` for the scope. It prints a `Next:` line naming the folder. Root hands each reviewer
   `references/briefs/choose.md` and the request folder only; at least two critics and one devil's advocate write
   `choose-review-NN-<reviewer>.json` there (a pick without an advocate waits for one).
2. `--apply`. **Clips** are recorded from the start (into `<root>/film/film-NN/clip-picks.json` as `"<scene>/<n>": "<take key>"`, with
   provenance in `clip-picks.provenance.json`). **Stills** are a recommendation only: `choose` stills apply stays disabled until
   `choose --backtest` writes `choose/choose-state.json` with `stills_apply_enabled: true`. That needs the judge to agree with
   the owner's own earlier picks (jobs with three or more candidates per key, root's own picks excluded) at a rate of at least 0.70 over at
   least 5 sets, under the current policy version. Absent file, an unreadable one, another policy version or a lower rate keeps it
   disabled and the comparison is printed; record it by hand with `pick --choices` or run the backtest. A judge that names no
   winner counts as a disagreement. Run `--backtest` once to write the backtest requests, have them reviewed, run it again to
   compare; any earlier report and state are renamed `.stale` while sets still lack reviews, and also when the run refuses after the quorum (a review that no longer matches its request).
3. Spot audit (the first film only, `--film 1`, i.e. `film-01`; any other film prints no reminder; the design spec's default, no gate): one in four of that film's autonomous clip picks goes to the owner
   as a one-line glance (winner, margin, sheet path). Clip `--apply` prints a reminder with the running count and says when the fourth is due;
   root sends it and carries on, nothing is held. The rate is reviewed after the film's retro and drops to none when the overrule rate is low.
4. Every autonomous pick is logged in `<title root>/decisions.jsonl` (kind `pick`, `decided_by: root-autonomous`, with the scope,
   status, winner, margin, scores, reviewers, policy version and report path). The stills pick file and the clip provenance carry the same
   author.

## Revert

`choose --revert KEY` restores the state before root's pick (a new pick file for stills, the previous `clip-picks.json` entry
for a clip), logs an `outcome` row and touches nothing else. It only reverts a pick that root made and the owner has not changed since;
otherwise it refuses and nothing changes. The next assembly re-renders only that shot.

## Retro: what became of root's picks (`eav retro --root R --film N`)

Code: `software/eav/learn_ledger.py`. `--film` is required. It reads only what already exists: the film's `decided_by: root-autonomous`
`pick` and `only_eligible` rows of `<title root>/decisions.jsonl`, each pick's `report.json` (the prediction), the record's later events
(`quality/film_scored`, `qc`, `critique/round`, `film/scene_assembled`), `qc/report.json`, the critique rounds' `findings.json`, the
stills pick files and `film/film-NN/clip-picks.json`. It calls no model, provider or network. A finding is linked to a pick only when it
names the shot (the still key, or `<scene>-<n>` for a clip) as a whole token in its fix, key, detail or evidence.

It appends one row per pick to `<title root>/learning/ledger.jsonl` (append-only; running it twice adds nothing). Row keys: `scope`, `key`,
`decided_at`, `overruled`, `rework`, `scores` (the winner's mean score per dimension over the critics: the prediction), plus `winner`,
`policy_version`, `overall`, `status`, `defects`, `superseded`, `observed_at`.

- `overruled`: the pick or clip-pick in place is not root's winner and the latest change to it was the owner's, or unknown (an old pick
  file has no author). Root's own later pick, root's revert, or the owner choosing root's winner again is not an overrule; an unreadable
  `clip-picks.json` is not one either.
- `rework`: something later named the shot and asked for work: a gate, qc, film-score or critique finding, a re-render of its scene, or a revert.
- `status`: `pending` (nothing later checked, named or changed it; pending is not good) or `observed`. `superseded`: root decided the same
  scope again, so the old row is history and is not judged.
- The ledger refuses a row that rewrites the prediction (winner, policy version, scores), a row observed earlier than the decision's latest
  row, and any write while a line is damaged; the refusal is printed and the other rows are still appended.

It prints the overrule and rework rates, a per-dimension predictiveness (P(defect | score under 3) minus P(defect | score 3 or more), positive
means a low score predicted trouble) and a lesson candidate for every pattern seen in two or more picks. Root decides whether a candidate
becomes a `lessons.md` line or a `shotlint` advice code.

## Bounded tuning (`software/eav/policy_tune.py`, run only by `evolve`)

There is no tune command. `propose` reads the ledger and the policy; `accept` returns the next policy. Hard limits in code, which the
policy file's own `bounds` can only narrow (`choose_policy` also refuses a file that widens them or sets `min_reviewers` under 2): `margin` 0.2 to 1.0, `min_dimension` 2 to 3, each weight 0.05 to 0.40, `min_reviewers` at
least 2 (a policy below that is refused, not tuned around). Tuning only tightens: it never lowers `margin` or `min_dimension`.

| Evidence (judged rows only) | Change, one step |
| --- | --- |
| one or more owner overrules | `margin` + 0.1 |
| two or more owner overrules | `min_dimension` + 1 |
| at least 5 judged rows and a rework rate of 0.4 or more | `margin` + 0.1 |
| at least 5 judged rows and a predictiveness gap of 0.25 or more between the most and least predictive dimension | 0.05 of weight moves from the least to the most predictive; the sum stays 1 |

Judged rows are the newest line of each decision, minus superseded and pending rows and rows decided under any other policy version than the
one being tuned, so one old overrule cannot keep raising a threshold after each accepted version. `accept` refuses a stale change (`old` is
not the policy's value), more than one step, a value outside the bounds, any other field, and a backtest that got worse or is not a number.

`evolve` takes at most one change a round: it runs the backtest on the current policy and on the candidate (the judge's agreement with the
owner's recorded stills picks, with the reviews already on disk), accepts only when the candidate is not worse, writes `references/choose-policy.json`
with `version` + 1 and appends a `kind: tooling` row to `decisions.jsonl` (authority: standing delegation, owner, 5 Dec 2026). A backtest
that cannot run (fewer than the needed sets, a set without its reviews, stale data) accepts nothing and says why in the state notes.

Nothing reverts a tuning automatically. To undo one, write the earlier values into `choose-policy.json` as a new, higher `version`, mirror it,
rerun `choose --backtest`, and log the reason with `scripts/decide.py --kind outcome`.

## Evolve (`eav evolve --root R --film N [--max-rounds 3]`)

Code: `software/eav/evolve.py`. A round runs `orchestrate --run`, `critique-loop --film N --max-rounds 2` and `retro --film N`, reads the
result from disk (`make/critique/report.json` and the film's latest film-score event), and may accept one tuning change. It does not run
`choose`: the judge's reviewers are root's, so picks happen outside the loop and `retro` learns from them on the next round. It never
calls a provider and spends nothing of its own; modal filing within the caps is orchestrate's existing route.

It stops with exactly one of these, printed with a `Next:` line. Exit code 0 only for `met`, otherwise 2.

| Stop | Meaning | Who acts |
| --- | --- | --- |
| `met` | the critique verdict is met, no open blocker or major finding, and the film score is at or above 80 (`FILM_QUALITY_MIN`) | an independent reviewer accepts the film (G5); `met` approves nothing |
| `round_limit` | `--max-rounds` judged rounds done, counted across restarts | root reviews the rounds; a higher `--max-rounds` continues |
| `no_progress` | two judged rounds in a row without gain (fewer open blocker and major findings; the film score breaks a tie) | root reads the critique report: the fix route is not working |
| `over_reserve_or_cap` | orchestrate exited 3, or the critique stopped on a cap | the owner decides the spend; nothing was built |
| `needs_owner` | a Colab batch was handed over, or the critique stopped needing the owner | the owner runs the Colab prompt and imports it |
| `needs_root` | a Modal request was filed and waits, a pick waits (a stills pick the owner has not made, or a clip shot with several takes and no pick), orchestrate failed, or critique-loop failed or wrote no new critique round | root pushes the Modal request, runs the `choose` scopes the note names, or reads the notes |

Rounds that only waited (a handover, a filed Modal request, a failed critique) are not counted as judged rounds and are not flat. A critique-loop
exit of 0, 2 or 3 is a normal stop; any other exit, or a critique-loop that wrote no new critique round and left its report unchanged, is `needs_root` and is never scored
(a rerun that changes nothing but did run a round is scored, and is flat). A pick that waits is never critiqued unpicked: evolve stops `needs_root`, names each pending
`choose --root R --job JOB` or `choose --root R --film N --shot SCENE/n` in the notes and the `Next:` line, and root runs it (reviews, then `--apply`) before running `evolve` again.

State is `<title root>/evolve/state.json` (schema `eav.evolve-state/2`), one entry per film under `films`; other films' entries are kept. It is
written at the start and after every round and survives restarts (if a crash lost the write after a policy was saved, the next start sees the policy file at a newer
version than the state's `policy_seen` and restores the mirror reminder; the tooling row is logged before the policy is saved): run `evolve` again after the owner's Colab run or root's Modal push and it resumes with the
rounds, flat count and Colab prompt it had. A damaged, old-shape or invalid entry starts fresh and says so in its notes.

Only three argv shapes are ever issued by evolve itself: `orchestrate --root R --run`, `critique-loop --root R --film N --max-rounds 2`, `retro --root R --film N`.
The check is an exact shape match on those three, so an owner-only command or flag (`--override-fail`, `--approve`, `packaging-pick`, `review`,
`make-quote`, `make-confirm`, a spend or provider command) cannot be issued by evolve. It does not widen or narrow what `orchestrate` and
`critique-loop` run inside their own steps: each keeps its own allow-list (orchestrate's step table, critique's `CRITIQUE_ALLOWED`).

Mirror rule: when a policy change is accepted, `evolve` has already rewritten `skills/earnalism-audiovisual/references/choose-policy.json`. Nothing
copies it. Copy it by hand to `.agents/skills/earnalism-audiovisual/references/choose-policy.json`, commit both together, then rerun
`choose --backtest`: `choose-state.json` names the policy version and stills apply stays off until it matches. `evolve` prints this as its
`Next:` line and in the state notes.

## What stays with the owner

A certain gate fail and `--override-fail`; deputy-spectacles; `review`, `episodes --approve`, `make-quote`,
`make-confirm`; and any pick the owner already made (`packaging-pick` is delegated since 23 December 2026): apply never overwrites it (a pick with no author, as in older pick files,
counts as the owner's). A `needs_owner` result is the owner's to decide from the sheets. Spend, publishing, rights and clearance are
unchanged by this command.

## Honesty about independence

Only Claude sub-agents exist here, so reviewers differ by tier and role (critics plus a devil's advocate), not by model family.
That is weaker than independent judges; the backtest, the blind request and the owner's overrule are the checks. Clip motion is
judged from the frame strips alone: the reviewers may not read the `.motion.json` sidecar. The motion gate acts only as
eligibility (`pass: false` makes a take ineligible, `needs_review` means a winner needs an override), never as a score. Local fixture agreement
certifies nothing about rights or release.
