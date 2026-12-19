# Compliance review 6: re-attack of the release gate at rules 5 (commit 710ab339)

Scope: `git diff 875a7b1b 710ab339 -- skills/earnalism-audiovisual/software` (releasegate, publication_contract and
three test files). Probes ran on scratch copies of the Earth title's `rights/`, `prove/`, the music run manifest and the
narration record, with a placeholder master, against the work-branch code; the WS-F records are the `75b20331` versions,
the two WS-E records those at `182e3d27`. No repository file was edited. The canonical gate files and their mirror are
byte-identical. Nothing here is legal advice or a clearance.

Tests: `tests/test_releasegate.py`, `tests/test_release_origin.py`, `tests/test_publication_contract.py`: 158 passed,
205 subtests passed. The scratch baseline decision is HOLD, with 235 open items in `music.licence`.

## Original findings

| id | verdict | evidence |
|---|---|---|
| CR5-01 | NOT CLOSED | Closed for the three registered schemas when the record itself is cited as a `.json` file. Probe F: a PASS citing the music record is refused with "says 'HOLD' for commercial_authorization". Probe G: originality is refused on "whole_originality_or_legal_clearance is 'HOLD; ...'". Probes H and H2: scope is refused because the music record "has no status" for scope and the regional record says NOT_ESTABLISHED. But a PASS citing any other real record that says HOLD or "not clearance" still stands (CR6-01). So do PASSes citing renamed, re-versioned, wrapped or prose copies of the registered records (CR6-02). Both reach a music row PASS. |
| CR5-02 | CLOSED as stated, with residuals | Probe C: `{"youtube":"HOLD","instagram":"HOLD"}` is refused with "monetisation for youtube must be one of eligible_assessed, not_requested, not_eligible". `eligible_assessed` citing the music record is refused. Residuals: `eligible_assessed` with evidence of an unregistered schema is accepted (CR6-01), and `not_requested` needs no evidence and is never compared with what the destination asks for (CR6-08). |
| CR5-03 | CLOSED, with residuals | Probe D2: free-text method refused ("must be one of platform_checks, limited_corpus_scan"). Also refused: a list as method, whitespace upload identity, an earlier master hash, and platform evidence that is the music record (NOT_SCANNED). A limited corpus scan always leaves an open item, even with `tool`, `version` and `corpus`. Residuals: one YouTube check satisfies the row for Instagram distribution too (CR6-07), and platform evidence of an unregistered schema is accepted (CR6-01). |
| CR5-04 | PARTLY | Three reviews are now required on every route, bound to the asset and the licence; probe "review bound to another asset" is refused. The record's finding pasted as a clause is refused as not verbatim; a Cyrillic look-alike, an empty clause and a whitespace-only clause are refused. But the verbatim test accepts a single word or a single letter of the licence text (CR6-06), so the clause adds almost nothing beyond the reviews. |

## New findings

| id | sev | file:line | input that produces it | smallest fix |
|---|---|---|---|---|
| CR6-01 | P1 | `publication_contract.py:257-260` (`evidence_refusals`, `else: unchecked.append`) | A music row with `commercial_use:"yes"`, clause `"apache-2.0"`, three PASS reviews whose only evidence is one real record of an unregistered schema, plus typed Content ID and monetisation. Four real records were tried: `ws-f-self-check-20261219.json` (`SELF_CHECK_PENDING_INDEPENDENT_REVIEW`), `instagram-synthetic-policy-20261219.json` (`...NO_PUBLICATION_CLEARANCE`), `music-run-provenance-recovered-20261218.json` (`commercial_and_media_acceptance_pending`), and the Suomi conditions record. Each gives row PASS with 0 open items, and the full gate's `music.licence` drops to the single item "publication contract missing or malformed". In the contract layer, a scope review PASS citing the Suomi or the Instagram record gives `regions.eligibility` PASS with nothing open. | Fail closed on JSON evidence. Scan every parseable JSON document, of any schema and any top-level shape, for status-like values that say HOLD, FAIL, NOT_SCANNED, NOT_CHECKED, UNKNOWN, NOT_ESTABLISHED, PENDING, NOT_CLEARANCE or NOT_CAPTURED, and refuse the PASS when one is found. Register the other WS-F and WS-E schemas. Better: require a PASS to cite at least one record of a registered decision schema that itself says PASS for the subject. |
| CR6-02 | P2 | `publication_contract.py:253-260` | The same HOLD music record cited as: schema removed; schema `/2`; wrapped in `{"schema":"x","record":...}`; a top-level list; JSON with a second `"schema"` key; a `.md`, `.txt` or `.jsonl` copy; or a separate JSON note `{"status":"PASS","see":<record>}`. Each gives row PASS. Refused, correctly: a renamed `.json` with the same content, a BOM-prefixed copy, and an upper-case `.JSON`. None of the real records is in an evasive form; reaching PASS needs a new file someone writes. | Same root cause as CR6-01. Do not treat evidence of an unknown kind as support for a PASS. Accept a PASS only when a registered decision record supports it, and resolve links that one record makes to another. |
| CR6-03 | P2 | `publication_contract.py:150, 155` (`_NOT_PASS` lookahead, `_says_pass` prefix) | A registered-schema music record whose per-stem `commercial_authorization` and `third_party_risk` are `"PASS_WITH_HOLDS"`, `"PASS (pending)"`, `"pass_pending_review"`, `"PASS_NOT_CLEARANCE"` or `"PASS; HOLDING"`. Each is accepted and the row passes. | `_says_pass`: accept only `value.strip() == "PASS"` (and `not_claimed` only where it is defined). |
| CR6-04 | P2 | `publication_contract.py:209-213` | A script-evidence record `{"schema":"eav.script-originality-evidence-handoff/1","whole_originality_or_legal_clearance":"PASS"}` with no script hash, or with a different script's hash nested two levels down. Either supports an originality PASS for the Earth script. | Require a top-level `script_sha256` equal to the cleared script's hash, and refuse when it is absent. |
| CR6-05 | P2 | `publication_contract.py:216-232` | A regional-capture record for "another title, another edition", with all six regions at `title_clearance` and worldwide PASS. It supports a `legal_release` PASS for Earth; the record carries no title binding the gate reads. | Require title, script or master hash fields in the record that equal the subject's, and refuse otherwise. |
| CR6-06 | P2 | `releasegate.py:500` (`_clause_problems`) | `commercial_use_clause` `"apache-2.0"`, `"e"`, or `"license:\u00a0apache-2.0"` (non-breaking space). All accepted as a "verbatim passage". | Match on word boundaries with a minimum length (for example ten words), and require `commercial_authorization` to bind the clause's hash, so the reviewer attests the exact passage. |
| CR6-07 | P2 | `releasegate.py:530` | `platform_checks` with `platform:"youtube"` for a row whose distribution includes Instagram. The row passes the Content ID item. | Require one check, or an evidenced not-applicable, per distribution platform, taken from the publication destinations. |
| CR6-08 | P2 | `releasegate.py:556-557`; `publication_contract.py:723-734` | `monetisation: {"youtube":"not_requested","instagram":"not_requested"}` with no evidence passes, even when a destination says `monetization_requested: true`. | In the contract layer, refuse when a destination requests monetisation on a platform for which any used row says `not_requested` or `not_eligible`. |
| CR6-09 | P3 | `releasegate._decision` (`if status != "PASS" and unchecked`); `publication_contract._Check.decision` (`if unchecked and not good`) | A PASS resting only on evidence that was not machine-checked leaves no trace in the decision document. | Always list unchecked evidence in the decision's evidence notes, PASS or not, so whoever reads the decision can see it. |

## Regression and reachability

- No regression found. Everything that was HOLD before is still HOLD. The remaining music-row PASSes come from the
  holes above, not from relaxed rules.
- Still unreachable: a full PASS verdict. The publication contract, a registered film version with a passing prove
  verdict, legal release in all six regions and the narration hearing are all absent; that is unchanged.
- The gate is passable by a legitimate music row. What one row needs, concretely:
  - `commercial_use:"yes"`, plus either a clause quoted from the licence text, or the reviewed basis (`licence` set
    to the SPDX id `Apache-2.0`, not prose; `operator` and `execution_mode` in the generation receipt).
  - Three PASS reviews by a named reviewer, bound to the asset, licence and scope, citing evidence that does not
    itself say HOLD.
  - `content_id`: `platform_checks` on the exact master with platform, upload identity and evidence. This needs a
    private upload, and an upload needs the owner's authorisation.
  - Both monetisation values from the closed set, plus `attribution_reason` and `restrictions`.
  - In the contract layer: independence from the producer, a scope review, and the destination's monetisation admission.
  - The current rows fail only because the evidence does not exist yet. That is correct behaviour, not a defect.

## Not checked

- The contract layer with a complete constructed publication contract (package, metadata, inventory, monitoring,
  capability records). The contract-layer probes covered `scope()` and decision refusals only.
- A dry decision on the real title root itself. It has no master file inside it, and the scratch copy was used instead.
- Gates other than music, script originality, legal release and scope.
- Whether the probes' fabricated records could arise in practice. The CR6-01 cases use the real records unchanged.
