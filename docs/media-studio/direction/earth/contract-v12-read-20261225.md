# Independent read of Earth contract version 12 before freeze, 25 December 2026

Reader: an agent (Claude Sonnet 5.6) that did not write contract-v12.json or make_contract_v12.py.

## Compared
- `production/audiovisual/earth-stops/prove/contract-v11.json` (frozen; file sha256 `b3d613cd48cf…55ac6e`) with
  `contract-v12.json` (draft; file sha256 `15f345249e78…2aa36f`), by my own recursive field-by-field script
  (`python3 -I`), covering every key, list item, type and key order. The generator's assertions were not relied on.
- v11's canonical hash, recomputed: `0acfaee391e0910788cb827eef4c566889cbb8159ad15f459b23aec55354decd`.
- The wording against `OWNER_AMENDMENTS_20261223.md` section CM.
- `skills/earnalism-audiovisual/software/eav/prove.py`, run read-only in memory: validation, freeze holds,
  supersession and the budget check.

## Differences found (all of them)
1. `budget.iterations_max`: 3 to 5.
2. `requirements[41]` (R-G1) `threshold`: only "at most three revisions after v1 (iterations_max 3)" became
   "at most five revisions after v1 (iterations_max 5)".
3. `version`: 11 to 12.
4. `supersedes`: version 10 to 11, with its sha256, reason and time.
5. `notes`: one note appended; the 20 earlier notes are unchanged.
6. `frozen`: v11's block is absent, as it must be in a draft.

## Findings
- `supersedes.sha256` equals v11's recorded `frozen.sha256` and my recomputation. v11 passes `check_frozen`.
- The note quotes the question and the answer of section CM exactly. Its figures and the supersedes reason are accurate.
- `prove.py` has no fixed limit of three. It reads the cap from the contract. Under v11, v5 is over budget. Under v12,
  v5 and v6 pass the iteration check and v7 is over. That is two more revisions after v4, as section CM says.
- `validate_contract`, `freeze_holds` and `method_problems` return nothing.
- `validate_supersession` names two relaxations: the R-G1 threshold and the budget raise. The freeze therefore needs
  `owner_quote` "Approve five revisions". Both relaxations are what the owner approved.
- Low, not blocking: R-G1's `text` still says "The next Earth master registered under this version is kept immutable as
  the baseline (v1)", carried from v11. Read literally under v12, "this version" could point at the next master. The new
  note says the baseline stays v1, and `register_version` will not re-register v1. Rewording it would go beyond "changing
  nothing else".
- Low, not blocking: older notes still say "iterations_max 3" and "up to three further" revisions. They are history of
  earlier versions, and the new note supersedes them. No row or budget field still holds the film to three.

## Limits
Nothing was frozen. The would-be canonical hash of the draft as read is
`2b2201b3b9085f58c189607abe103b5335ac323f176ad1602024d4d82c85ecec`; any later edit voids this read. This is not
acceptance of the film, a rights clearance or permission to publish.

FREEZE: the draft differs from frozen v11 only in the approved cap (budget and R-G1), the version number, the supersedes
record and one accurate note.
