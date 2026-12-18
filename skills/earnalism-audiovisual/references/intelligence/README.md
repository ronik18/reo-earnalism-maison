# Production-intelligence ledger

What the programme has learned, one idea per line, so that a later film retrieves the few entries for its stage and
profile instead of re-reading the programme (owner, 18 December 2026, section O: "Distinguish experimentally validated
knowledge from unproven hypotheses. Never promote a failed or merely proposed technique into a default.").

- `ledger.jsonl`: one entry per line; `schema.json`: the shape of one entry (JSON Schema 2020-12).
- Code: `software/eav/intelligence.py` (`load`, `problems`, `query`); tests `software/tests/test_intelligence.py`.

## Status and default rules

- `validated` only when the evidence includes an independent review, an acceptance, or a measurement on real rendered
  or recorded output (a passing check on real production data counts as a measurement). A maker's word, a plan, a
  unit test on fixtures or "it seemed to work" is `proposed`.
- `failed`: tried on real output and it missed its bar or was stopped; `superseded_by` names what replaced it, if anything.
- `superseded`: an entry whose status or wording a later entry replaced; it must name `superseded_by`.
- `default_eligible` may be true only for a `validated` entry with at least one evidence item of kind
  `independent_review` or `acceptance`. It is never true for `failed`, `proposed` or `superseded`. It may be false for a
  validated entry whose result is narrower than a default (the entry's `notes` say why).
- `cheapest_adequate` is `unknown` unless the records show work of that kind done at that level and accepted.
- `automation_ref` is a repository path (optionally `path#anchor`) or `eav <command> ...`; the checker confirms the path
  or the command exists. `profiles` are the section ids of `references/section-profiles.json`, or `["all"]`.

## Adding or changing an entry

1. Append a line with the next id (`PI-` and four digits); ids only go up and are never reused.
2. Every evidence path must exist in the repository; point at the exact row (a decisions.jsonl `at` and `kind`), a
   heading or a finding id. Never cite a reference pack's files or describe its pictures (name the reference by id).
3. A change of status or meaning is a new line that `supersedes` the old one. The old line stays; the only edit it
   gets is `status: superseded` (or it stays `failed`) and `superseded_by` set to the new id. Links must be mutual.
4. No personal names, account ids, balances, private paths, or model brand and version names in the text.
5. Run `python3 -m eav.cli intelligence-check` (exit 1 lists every problem) before committing.

## Querying

    python3 -m eav.cli intelligence-query --stage narration --profile earth-flagship --defaults-only
    python3 -m eav.cli intelligence-query --stage picture_render --status failed

One compact JSON line per entry: `id`, `statement`, `applies_when`, `status`, `automation_ref`. A superseded entry is
shown only when `--status superseded` asks for it. Read the failed entries of a stage before planning it.

## What it is not

- Not a contract: a film's frozen PROVE contract and its acceptance thresholds decide acceptance.
- Not an authority: spending, publishing, rights and the owner's picks stay where `AGENTS.md` puts them. An entry that
  restates an owner rule does not widen or replace it.
- Not a substitute for a film's own acceptance: a default is a starting method, and every film is still judged by an
  independent reviewer on its own output.
- Not a clearance: rights and release are decided by `eav release-gate` and the owner's release decision.

## First capture (18 December 2026)

Captured from this checkout: the Earth flagship's decisions log and reviews, the skill's lessons, autonomy, reference
comparison, release compliance, model review and Colab references, the supervision findings, and what this checkout
holds of the two literary films (Thakurda's Version 1 review and Version 2 scene trial; The Selfish Giant's draft
contract review). Those films' Version 2 work on other branches is not captured yet.
