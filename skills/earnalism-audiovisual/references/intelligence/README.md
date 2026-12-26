# Production-intelligence ledger

What the programme has learned, one idea per line, so that a later film retrieves the few entries for its stage and
profile instead of re-reading the programme (owner, 18 December 2026, section O: "Distinguish experimentally validated
knowledge from unproven hypotheses. Never promote a failed or merely proposed technique into a default.").

- `ledger.jsonl`: one entry per line; `schema.json`: the shape of one entry (JSON Schema 2020-12);
  `disposition.schema.json`: the shape of one disposition; `dispositions/`: one disposition per default.
- Code: `software/eav/intelligence.py` (`load`, `problems`, `entry_problems`, `query`); tests `software/tests/test_intelligence.py`.

## Status rules

- `validated` only when the evidence includes an independent review, an acceptance, or a measurement on real output
  (a passing check on real production data counts). A maker's word, a plan or a fixture test is `proposed`; a remedy
  not re-reviewed after the fix is `proposed`, and an entry mixing a proven diagnosis with it is split in two.
- `failed`: tried on real output and it missed its bar or was stopped. `superseded`: replaced; names `superseded_by`.
- `cheapest_adequate` is `unknown` unless the records show work of that kind done at that level and accepted.
- `automation_ref` is a repository path (optionally `path#anchor`) or `eav <command> ...` that exists.

## Paths and pointers (every evidence item, default or not)

A path (evidence, candidate, disposition, source) is checked in its normal form before any rule reads it:
repository-relative POSIX, no `./`, `..`, leading `/`, backslash or doubled separator, each component spelled exactly
as its directory listing spells it (a differently cased alias is refused on every filesystem), no symlink on the way,
resolving inside the repository. The skill-text test compares the casefolded NFC path with both the canonical
`skills/earnalism-audiovisual/references/` and the mirror `.agents/skills/earnalism-audiovisual/references/`.
A pointer must resolve: in a `.jsonl` file a row's exact `at` (where rows share it, `<at> <kind>`, then
`<at> <kind> | <text of its what>`), naming exactly one row; in any other file a string that occurs in it verbatim.
An unresolved pointer is a problem.

## Defaults: a typed disposition, never a quote

`default_eligible: true` is legal only for a `validated` entry whose `promotion` names its disposition and that file's
sha256: `dispositions/<id>.json` here, shape `disposition.schema.json` (`eav.intelligence-disposition/1`), closed keys
in this order:
- `schema`; `entry_id`; `claim_sha256`: sha256 of the entry's `statement`, a newline and its `applies_when` (UTF-8, as
  in the ledger), so any later edit of the claim voids the disposition;
- `verdict`: `ACCEPT_DEFAULT`, `HOLD` or `REJECT`; only `ACCEPT_DEFAULT` makes a default, and anything else, missing
  or unreadable makes none;
- `scope`: `applies_to` (non-empty list), `excludes` (list) and `excludes_none_stated` (true only when `excludes`
  is empty, and then required);
- `sources`: non-empty list of `record`, `row_at`, `row_kind`, `row_sha256` (sha256 of the row's line bytes, no
  newline) or `file_sha256`, and `quote` (verbatim, at least three words); each a primary record among the entry's
  evidence, not the skill's own texts, checked like a candidate (below);
- `reviewer`: `role` (`independent_reviewer` or `person`), `label` (a role, no personal name),
  `independent_of_ledger_maker` (literally true); `at` (UTC).

The checker loads and verifies the disposition on every check and every query. Metadata cannot authenticate who the
reviewer was: a disposition is a typed statement by whoever wrote it, and independence rests on the process (the
ledger's maker never writes one; an independent reviewer or a qualification run does), not on the file. The machine
cannot judge meaning either: whether the sources truly support the claim is the reviewer's judgement.

`candidate_evidence` (optional list) keeps hash-bound material for a later disposition: `record`, the row or file
binding as above, `verdict_quote` and `scope` (one sentence). It is verified like any source and never makes a
default. A quote, in a candidate or a source, is refused when its sentence holds a word of non-acceptance (FIX NEEDED,
AFTER FIXES, WITH CHANGES, NOT accepted, BELOW, INSUFFICIENT, FAIL, HOLD, sent back, self-report, provisional,
pending, PARTLY, PARTIAL, NOT ASSESSED, NOT judged, conditional, rejected, not been validated, unapproved, no
acceptance, cannot recommend, not recommend; any case, as a word start). These words only refuse: their absence
accepts nothing. Bind to a static record; a file appended daily breaks its hash each time.

The catalogue has zero defaults: no disposition has been written (18 December 2026, re-attack C742), because a quoted
verdict is not an acceptance and the proof of a default is the paired qualification of Phase 2 (owner mandate O).
Fifteen entries keep their candidate evidence.

Row kinds that may be a source or a candidate (`INDEPENDENT_ROW_KINDS`; every row of each, read on 18 December 2026,
is by its own text an independent reviewer's verdict):
- `independent_review`: rows written from an independent attack or review (start of the list, by root's ruling).
- `review_result`: an independent reviewer's verdict recorded by root ("auth: independent reviewer").
- `reference_review`: independent reviews of finished shots or candidates against a reference row.
- `attr_review_round11`, `attr_review_round12_pl7_1080`, `attr_review_round12_pl7_4k`, `attr_review_round13_photo`:
  independent attribute reviews of the limb plates and the photograph proof.
- `diagram_review_fix2`, `diagram_review_fix3`: independent reviews of the diagram fix passes.
- `composite_review4`, `composite_review5`: the fourth and fifth independent composite reviews.
- `shot24_finished_review`, `shot24_rev2_review`: independent finished-shot reviews of shot 24.
- `plates_4k_reviewed`: the independent review of the second host's 4K plates.
- `r04_matched_review_and_method_change`: the independent matched-view review of reference row R04.
- `contract_review`: the independent adversarial read of a contract draft.
Out, because some of their rows are not a reviewer's verdict: `review` (a maker's hand-back, model listening rounds),
`review_disposition` (a fix of a finding), `review_fix`, `model_review`, `alternative_evaluation`, `second_host_admission`
and every maker, owner, root or rights kind (`maker_handback`, `autonomous_decision`, `rights_record_fix`, ...).
A new kind is added here, in the module and in the schema together, after reading every row of it.

## Adding or changing an entry

1. Append a line with the next id (`PI-` and four digits); ids only go up and are never reused.
2. Never cite a reference pack's files or describe its pictures (name the reference by id).
3. A change of status or meaning is a new line that `supersedes` the old one; links must be mutual.
4. No personal names, account ids, balances, private paths, or model brand and version names in the text.
5. Run `python3 -m eav.cli intelligence-check` (exit 1 lists every problem) before committing.

## Querying

    python3 -m eav.cli intelligence-query --stage composite --profile earth-flagship --defaults-only
    python3 -m eav.cli intelligence-query --stage picture_render --status failed

One compact JSON line per entry: `id`, `statement`, `applies_when`, `status`, `default_eligible` (re-verified now),
`automation_ref`, and for a default its accepted `scope` (`applies_to`, `excludes`) and `provenance` (disposition path
and sha256, each source's record and hash); otherwise those two are null. With `--defaults-only` and no default, one
line on stderr says why and the exit is 0. A superseded entry is shown only when `--status superseded` asks for it.
Read the failed entries of a stage before planning it.

## What it is not

Not a contract (a film's frozen PROVE contract decides acceptance), not an authority (spending, publishing, rights and
the owner's picks stay where `AGENTS.md` puts them), not a film's acceptance (a default is a starting method inside the
scope its disposition states), and not a clearance (`eav release-gate` and the owner's release decision).

## Captured so far

18 December 2026: the Earth flagship's decisions and reviews, the skill's lessons and references, the supervision
findings, and what this checkout holds of Thakurda and The Selfish Giant. Same day, correction pass (findings WSG-01 to
WSG-03): pointers resolved, defaults re-derived from the records (61 to 17, 15 after root's read). Re-attack C742:
defaults need a typed disposition; none exists, so 0, and six statements were narrowed to their evidence.
