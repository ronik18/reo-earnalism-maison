# Release gate rules 10: narrow independent re-check

Scope: rules 10 as committed at 86c6853c. The gate and contract code and their three test files are unchanged at the later head 740ec287. Baseline: re-attack 10 (CR10-01 to CR10-08). The re-check was read only. Every probe ran on scratch fixture copies; the real title was read in memory, with no CLI and no write. Nothing here is legal advice or a clearance.

## Verdict: FIX FIRST

There is no P1. Two P2 findings each give a route to a PASS over a hedged record. Both come from the new exemptions, and both fixes are small. Every CR10 fix that was claimed holds.

## 1. The CR10 fixes

| Item | Status | Probe |
|---|---|---|
| CR10-01 same_asset_as | CLOSED | s1–s8 HOLD. s8 is refused with "the id is used by more than one asset row". |
| CR10-03 path-shaped negatives | CLOSED | p1–p5 and p7 HOLD. p6 ("licence-refused") PASSes only because "refused" is not a listed negative word. That is a word-list matter, not a skipped path. |
| CR10-04 clause route | CLOSED for markup, entities and soft hyphens | With a whole-sentence clause: R2, R3 and R4 HOLD, and R6 HOLD. R5 (unlisted wording "only for study and teaching; any sale of outputs is barred") PASSes. That is the declared residual, and it is listed in person_must_read (below). |
| CR10-05 label page | CLOSED except the declared residual | l1, l3 and l4 HOLD. l2 ("The AI label was not applied on this upload.") PASSes and is listed as platform_label_page. |
| CR10-06 Apache false hold | FIXED | See the table below. |
| CR10-07 contract kinds and metadata hash | CLOSED | See the list below. |

CR10-06 probes:

| Probe | Result | Note |
|---|---|---|
| Canonical LICENSE page | PASS | |
| Canonical text with a prohibition appended (A1) | HOLD | |
| Canonical text with a prohibition inserted mid-text (A2) | HOLD | |
| Look-alike, one heading word changed (A3) | HOLD | The canonical window does not match, so the whole page is scanned. |
| Canonical text plus "Outputs: study and teaching only, no sale." (A4) | PASS | Same class as the r5 residual. |

CR10-07 probes:
- `kind` values " person", "person" followed by U+200B, "PERSON", "multimodal_model " and `true`: all HOLD on both ownership and originality.
- A foreign metadata_sha256, upper-case or padded: HOLD.
- null: PASS, as specified.

## 2. CR10-02 structure

**`conditions`:** a non-empty list, `""`, `None`, `[{}]` and `{}` all HOLD.

**`scope`:**
- These all HOLD as malformed: "Worldwide", "WORLDWIDE", `["worldwide"]` and " worldwide".
- These all HOLD as well:
  - uses that are unsorted, duplicated or "Commercial";
  - an extra scope key;
  - a missing scope;
  - an unknown record key.
- Too narrow, all HOLD: `["IN","US"]` and the six website regions ("missing worldwide"), asset_rights without redistribution, and music commercial_authorization without synchronisation.
- Ownership with uses `["commercial"]` PASSes. That is correct, because ownership needs only commercial use.

**Needed territories:**
- Destinations unread, empty or mixed: worldwide.
- All restricted with an empty territory list: worldwide.
- All restricted IN+US: `["IN","US"]`.
- Lower case or a "worldwide" entry inside a restricted list: never satisfiable, so HOLD.
- The six-region website list never satisfies a social publication.

The "all restricted" narrowing rests on the destination records, which the title's author writes. Publication verification compares the applied territories with the reviewed ones. This is a one-author limit, not a gate bypass.

## 3. Findings

### RC10-01 (P2): a quotation can exempt the reviewer's own hedge

A quotation is removed from the hedge scan of both the basis and its own source file. The source file can be a note the same reviewer wrote under compliance/, so a reviewer can quote their own memo to clear their own hedge. Three probes, each on one record:

| Probe | Basis and memo | Quotation | Result |
|---|---|---|---|
| Q1 | "Cleared, subject to counsel's confirmation.", with a memo under compliance/ that says the same | "subject to counsel's confirmation" | PASS (control without the quotation: HOLD) |
| Q4 | Same | Two overlapping fragments, "subject to coun" and "to counsel's confirmation" | PASS |
| Q6 | The memo as cited JSON `{"note": hedge}` | The hedge | PASS |

Other quotation probes:
- A quotation that is not in the memo HOLDs.
- A quotation naming a file the record does not cite HOLDs.
- A negative word inside a quotation is still caught.
- Citing the record itself is impossible, because it would be a hash fixpoint.

Smallest fix:
- Exempt quoted text only when the cited file is a captured third-party or owner source: rights/licences/, rights/pages/, or the repository's owner-amendment files.
- Never remove a quotation from the scan of a title note under compliance/, or of the review record's own directory.
- Reject overlapping quotations, or merge their spans before removing them.

### RC10-02 (P2): the field-name exemption hides hedges

Field names are removed before hedge matching, both the known names and every key of a cited JSON file. A hedge written as, or beside, an identifier therefore passes. Four probes, each PASS:

| Probe | Text |
|---|---|
| F1 | basis "cleared valid_until counsel signs" |
| F2 | basis "cleared, next_due: counsel sign-off" |
| F3 | cited JSON `{"subject_to_counsel": true}` |
| F4 | cited JSON `{"expected_by": "counsel", "note": "cleared expected_by counsel"}` |

F5, an invented identifier in the basis ("once_counsel_signs"), HOLDs. The exemption is therefore the cause.

F3 is the likely honest shape: a pipeline writes a boolean condition flag.

Fix:
- Exempt only the exact registered field names, and only in key position of a known schema.
- Do not strip identifiers out of prose.
- Treat the keys of a cited JSON file as text to be scanned, split on "_" and read as words.

### RC10-03 (P3): any two capital letters pass as a region

REGION is `^[A-Z]{2}$`, so "UK" and "ZZ" pass as territories in destinations and scopes. This comes from reading the code; I did not run a probe for it. It cannot turn a worldwide need into a narrow one: that still takes every destination being RESTRICTED. Fix: validate against an ISO 3166-1 alpha-2 list.

### RC10-04 (P3, by design, note only): verbatim third-party conditional wording passes

A basis can adopt third-party conditional wording verbatim, for example MIT's "subject to the following conditions" (Q5, PASS). That is the purpose of the exemption. It belongs in the person's read, and the cited page is listed there.

### Pipeline-made rows

The probe re-declared the NASA map row as `ai_generated` with a null source_url and a generation record:
- D1 HOLD (ai_generated was false).
- D1b HOLD (ownership_claim not stated).
- D2 and D3 HOLD.

Completing every declaration (ownership_claim, generation record, disclosure) remains a one-author limit. It also forces the synthetic-picture disclosure.

## 4. person_must_read

**Contents.** The base fixture lists:
- 19 review_record entries, equal to the 19 relied records, each with its cited files. The nested legacy evidence is included.
- 3 attested_row entries.
- 1 clause_route_row with its licence page (the R5 page is listed there).
- 1 platform_label_page (the l2 page is listed there).

**Derived, not trusted.** On a written decision on a scratch copy, three edits were tried: dropping one entry, emptying the list, and changing one file name. Each fails verification with "differs from what the records give now in: person_must_read". It also fails after re-hashing the decision, because the sealed package no longer matches.

**Residuals listed.** The declared residuals r5 and l1/l2 are on the list.

## 5. Regression

- Gate-layer mutation fuzz: 2192 runs, 0 exceptions. The PASS set is the same benign class as rules 9: notes, used_in, attribution reasons, already-PASS statuses, and a source_url of null on a row that is legitimately pipeline-made.
- Contract layer: none of the probes above raised an exception.
- Focused tests (three files): 267 passed, 527 subtests.

## 6. Real title, dry and in memory

All 11 gates HOLD, with records_relied_on 0:

| Gate | Open items |
|---|---|
| prove.verdict | 2 |
| script.facts | 5 |
| script.originality | 4 |
| script.ownership | 5 |
| assets.rights | 196 |
| voice.licence | 127 |
| music.licence | 415 |
| sound.licence | 17 |
| narration.verification | 3 |
| regions.eligibility | 9 |
| disclosure.attribution | 4 |

No producer is declared.

## Residuals by design, and the one-author limit

Residuals by design:
- Unlisted restriction wording on a licence page (r5, A4).
- A label page whose prose says the label was not applied (l2).
- Free-text negation that uses no listed word.
- Adopted third-party conditional wording (Q5).

All of these rest on the person's read, and the files are on person_must_read.

**One-author limit:** correctly declared and unchanged. One author who writes every title file, including an untrue "all restricted" distribution or a complete pipeline-made declaration, can still reach a PASS. The gate is necessary and never sufficient.
