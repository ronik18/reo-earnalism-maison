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
| `request.json` | schema `eav.choose-request/1`: labels A, B, C (shuffled), rubric, scale, `evidence_below`, sheets, the shot's words-only context. No gate level, motion note, candidate key, file name or hash |
| `sheets/<label>.png` | one sheet per label: a still, or per-segment frame strips plus the frames around each join, first and last frame |
| `labels.private.json`, `hashes.private.json` | label to candidate key, the ineligible candidates, the file hashes. Reviewers never read them |
| `choose-review-NN-<reviewer>.json` | one review per reviewer, schema `eav.choose-review/1` (the brief gives the exact fields) |
| `report.json` | every score, the evidence, the rule outcome and what was recorded; a stills job also has an index `choose/stills-<job>/report.json` (schema `eav.choose-report-index/1`: status, winner and recorded flag per key) |
| `choose-state.json` | written by `--backtest`: `stills_apply_enabled`, `backtest_rate`, `n`, `policy_version` |
| `backtest/` | the backtest's blind requests (`<job>/<key>/`) and its `report.json` |

A request is written again only when a candidate file or the context changed; reviews written for an older request are renamed
`.stale` and never read. `--apply` re-hashes every candidate first: a changed file or request refuses the whole apply and
nothing is written, recorded or logged.

## Eligibility and statuses

Machine evidence decides who may be picked. A candidate with a certain fail (gate `fail`, motion gate `pass: false`, red
`facegate` or `identitygate`) is ineligible and can never win. A candidate that needs review (gate review, motion `needs_review`,
amber face or identity) stays eligible: if it wins, the pick is recorded with `--override KEY=reason`, the reason carrying the gate's note and what
the reviewers cited about it. `--override-fail` is never used.

| Status | Meaning | Recorded |
| --- | --- | --- |
| `only_eligible` | one eligible candidate, no review needed | yes (stills: only if enabled) |
| `no_pick_redo` | every candidate is a certain fail; redo the shot (`lessons.md`) | no, no report |
| `pick` | the decision rule holds | yes (stills: only if enabled) |
| `needs_owner` | any condition below failed; the reason is printed with the comparison sheets | no |

## The decision rule (policy version in every report)

A pick needs all of: at least `min_reviewers` (2) reviews with role `critic` (a devil's advocate never counts); all critics name
the same winner; that winner is the weighted-score leader of the critics' mean scores and eligible; no critic and no advocate
scored it under `min_dimension` (2) on any dimension, with evidence; the lead over the runner-up is at least `margin` (0.4). Weights:
composition 0.20, anatomy 0.25, period 0.20, identity 0.15, motion 0.10, story 0.10 (stills drop `motion` and the rest are
renormalised). Scores are whole numbers 0 to 4 and any score under 3 needs evidence. Reviewer names must differ; reviews must all
answer one request. A key with no reviews yet is reported as waiting and left alone.

Policy changes (`eav evolve` or by hand) are version-stamped. `references/choose-policy.json` exists in two trees, `skills/earnalism-audiovisual/references/`
and `.agents/skills/earnalism-audiovisual/references/`: mirror it to both and commit both in the same commit (`test_mirror_identical` checks), then rerun
`choose --backtest`, because `choose-state.json` names the policy version it was written for and stills apply stays off until it matches.

## First-use protocol

1. Request: run `choose` for the scope. It prints a `Next:` line naming the folder. Root hands each reviewer
   `references/briefs/choose.md` and the request folder only; at least two critics and one devil's advocate write
   `choose-review-NN-<reviewer>.json` there.
2. `--apply`. **Clips** are recorded from the start (into `<root>/film/film-NN/clip-picks.json` as `"<scene>/<n>": "<take key>"`, with
   provenance in `clip-picks.provenance.json`). **Stills** are a recommendation only: `choose` stills apply stays disabled until
   `choose --backtest` writes `choose/choose-state.json` with `stills_apply_enabled: true`. That needs the judge to agree with
   the owner's own earlier picks (jobs with three or more candidates per key, root's own picks excluded) at a rate of at least 0.70 over at
   least 5 sets, under the current policy version. Absent file, an unreadable one, another policy version or a lower rate keeps it
   disabled and the comparison is printed; record it by hand with `pick --choices` or run the backtest. A judge that names no
   winner counts as a disagreement. Run `--backtest` once to write the backtest requests, have them reviewed, run it again to
   compare; any earlier report and state are renamed `.stale` while sets still lack reviews.
3. Every autonomous pick is logged in `<title root>/decisions.jsonl` (kind `pick`, `decided_by: root-autonomous`, with the scope,
   status, winner, margin, scores, reviewers, policy version and report path). The stills pick file and the clip provenance carry the same
   author.

## Revert

`choose --revert KEY` restores the state before root's pick (a new pick file for stills, the previous `clip-picks.json` entry
for a clip), logs an `outcome` row and touches nothing else. It only reverts a pick that root made and the owner has not changed since;
otherwise it refuses and nothing changes. The next assembly re-renders only that shot.

## What stays with the owner

A certain gate fail and `--override-fail`; deputy-spectacles; `packaging-pick`, `review`, `episodes --approve`, `make-quote`,
`make-confirm`; and any pick the owner already made: apply never overwrites it (a pick with no author, as in older pick files,
counts as the owner's). A `needs_owner` result is the owner's to decide from the sheets. Spend, publishing, rights and clearance are
unchanged by this command.

## Honesty about independence

Only Claude sub-agents exist here, so reviewers differ by tier and role (critics plus a devil's advocate), not by model family.
That is weaker than independent judges; the backtest, the blind request and the owner's overrule are the checks. Clip motion is
judged from the frame strips alone: the reviewers may not read the `.motion.json` sidecar. The motion gate acts only as
eligibility (`pass: false` makes a take ineligible, `needs_review` means a winner needs an override), never as a score. Local fixture agreement
certifies nothing about rights or release.
