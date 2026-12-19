# Release gate re-attack 10 (CR10): rules 9

**Target:** `skills/earnalism-audiovisual/software/eav/releasegate.py` (RULES = 9) and `eav/publication_contract.py`, at commit f7eb3712. The two gate modules are unchanged at 681555aa.

**Method:** read-only on the repository. Probes ran on temporary copies of the suite's fixture, and dry decisions ran on a records-only copy of the real title. No network, no paid call, and nothing was written into the repository or the title.

**Probes, by file name:**
- probe8.py, probe8d.py, probe9.py, probe9b.py, probe9c.py and fuzz8.py: replayed.
- probe10.py: `same_asset_as` and the new rules 9 surface.
- fuzz10c.py: contract layer, field by field.
- knock10.py: CR9 tests with one check removed at a time.
- cli10.py: the decision-writing command.
- dry10.py and move9.py: real title.
- hedge10.py: the false-hold sample.

Nothing here is legal advice or a clearance.

## Verdict

**No P1. The limits on a gate PASS stay, with one narrowed.**

- Every PASS reached on negative, conditional or self-attested material still needed a registered `eav.release-review/1` record saying PASS for that exact item, subject, title, reviewer and declared producer.
- `decide()` raised on none of 2192 gate-layer mutations.
- The contract layer raised on none of 8737 mutations. All 121 exceptions were in the test fixture's own rebinding helper.

**Can be dropped:** nothing outright.

**Can be narrowed:**
- A person no longer needs to hunt for negative status words in path-like fields, the disclosure document or the narration record. The scan now covers them, except negative words that are shaped as paths or URLs (CR10-03).
- A manifest entry is now trusted only for bytes that are held and hash to it.

**Stay:**

1. **The one-author limit.** It is unchanged. On the real title one author still needs 8 files to move the three script gates (move9.py), and about 300 to move all gates. Records, producer and attestation are all declarations by whoever writes the commit.
2. **The word lists cannot close.** A basis or cited file that says "licence revoked", "ownership disputed", "cleared for India only", "noch ausstehend", "0 of 3 checks passed" or "| US | no |" still passes (CR10-02). The fix is structural, not another word list.
3. **The clause route is a pattern match.** A restriction in a separate cited file, split by markup, or worded outside the list passes (CR10-04).
4. **`same_asset_as` lets one review serve assets of different kinds** (CR10-01).

**What a person must still read before relying on a PASS:**
- every record in `records_relied_on`, with its basis and every file it cites;
- for each row in the decision's attestation list, that the attested bytes are the asset the film uses;
- every row that declares `same_asset_as`, checking that it is truly the same asset;
- for each row on the clause route, the whole licence page and every other licence or model-card file the row's reviews cite.

## Step 1: CR9 findings replayed

| id | status | evidence |
|---|---|---|
| CR9-01 | CLOSED | Hedged cited prose and cited JSON now hold under a registered PASS (d2 to d5). The CR9 tests notice removal of the hedge check (knock10 K2: 4 tests). |
| CR9-02 | CLOSED for the reported phrasings | All 22 previously missed phrasings now hold, including "awaits", "unconfirmed", "presumed", "once", "until", "TBA" and "WIP". The class of the problem remains (CR10-02). Words split by a soft hyphen or a hyphen still pass. |
| CR9-03 | PARTLY | Text with spaces under path-like keys is scanned (c1 to c7 hold). A negative statement shaped like a path or URL is still skipped (p1 to p6, CR10-03). |
| CR9-04 | CLOSED for scan and presence | disclosure.json and the narration record are scanned (f1, f4, f5 hold). A required label needs a page file (f2, f3 hold). The page's content is never read (CR10-05). |
| CR9-05 | PARTLY | Held, matching bytes are now required: e1b, e1c, e1d, m3 and m4 hold, and a store entry without local bytes is hash-only and holds (m1). One sha256 claimed by different assets holds (s1). The departure reopens this across asset kinds (s2), and a duplicated row id passes (s8): CR10-01. |
| CR9-06 | PARTLY | The four round-9 phrasings now hold. Still open: other wording, other files, markup and a restriction continuing the grant sentence pass (CR10-04). The real Apache-2.0 licence text now always holds (CR10-06). |
| CR9-07 | CLOSED | A Content ID record for another master holds (probe9b), and a dedicated test now covers it. |
| CR9-08 | CLOSED | Wrong types in `on_screen_credits`, `used_in`, `source_url` and `attribution` hold. A gate-layer fuzz PASS now arises only for benign values. |

Test vacuity (knock10): removing each rules 9 check is noticed by at least one CR9 test. Hedge stems: 4 tests. Path-like keys: 2. Other-sentence restriction: 1. Manifest attestation: 2. Store hash-only: 1.

## Step 2: the `same_asset_as` departure

| probe | case | result |
|---|---|---|
| s1 | the voice row takes the map's sha256, no declaration | HOLD |
| s2 | the same, plus the voice row declares `same_asset_as: day-map` (kind voice vs data) | **PASS** |
| s3 | the named row does not exist | HOLD |
| s4 | cycle (map ↔ voice) | HOLD |
| s5 | chain (score → narrator → day-map) | HOLD |
| s6 | the named row is not used (`used_in` empty) | HOLD (type error) |
| s7 | a row names itself | HOLD |
| s8 | a row duplicated under the same id, the copy naming the original | **PASS** |

The checks hold for:
- the named row must exist;
- it must carry the same sha256;
- a cycle or a chain produces two owners and holds;
- an unused twin holds, through the `used_in` type check.

Both rows are attested by the one real file that hashes to the value. That is honest when the two rows truly are one file used twice, which is the departure's case.

**Not checked by the departure:**
- that the two rows are the same kind of asset;
- that they have the same source and licence evidence;
- that row ids are unique.

So one asset_rights review, bound to one sha256, again serves a data row and a voice row. That is exactly what CR9-05 closed.

**Inside the declared limit:** the declaration itself; one author can write a false one. **New hole, P2:** the gate accepts a declaration that its own data contradicts (different kind, source or licence). Smallest fix:
- a twin must have the same kind, `source_url` and `licence_evidence`;
- a twin must not itself declare `same_asset_as`;
- row ids must be unique.

## Step 3: new surface from rules 9

- **Hedge stems (n, k probes).**
  - 33 of 35 negative or conditional bases still pass, including: "rights are not held", "no licence has been granted", "licence revoked", "ownership disputed", "cannot be used commercially", "will be confirmed later", "not reviewed", "partially cleared", "cleared for India only".
  - Other languages also pass: French, Spanish, German, Hindi and Thai.
  - So do numerals ("0 of 3 checks passed", "1/3 regions cleared"), table cells ("| US | no |"), "counsel: no" and a bare "no".
  - Meaning carried by a key name passes: `regions_without_clearance`, `open_issues`, `licence_refused: true`, `cleared_regions` covering 1 of 6 regions, `risk: high`.
  - Only "we have not cleared it" and `approved: "no"` hold.
- **Skipped keys.** These still pass because each value is shaped like a path or URL:
  - `path: rights/NOT_CLEARED/do-not-publish`
  - `file: HOLD.txt`
  - `url: https://licensor.example/terms?status=FAIL-non-commercial`
  - `source_url: https://hold.example/not-cleared`
  - `key: rights-pending/counsel`
  - a nested `file: do-not-publish/licence-refused.md`
- **Clause route.** These pass:
  - r1: a restriction in a second cited file (a model card saying the weights are CC BY-NC and outputs may not be used commercially);
  - r2: a restriction split by markup ("com<b></b>mercial … pro<b></b>hibited");
  - r3: HTML character references;
  - r4: a soft hyphen;
  - r5: unlisted wording ("only for study and teaching; any sale of outputs is barred");
  - r6: a restriction continuing the grant's own sentence ("… distribute the Work except that monetised use is barred").
  - Images are out of reach of any text check: declared limit.
- **Platform-label page.** These pass:
  - l1, l2: a page that says the label was NOT applied;
  - l3: an empty page;
  - l4: the master film named as the page.
  - The rule checks only that a file exists.
  - l5: `required: false` with a synthetic voice also passes. That may be correct under platform rules, but nothing records why.
- **Store manifest under media/.**
  - A hand-written file with the store schema and a correctly formed key is accepted as a store manifest.
  - An entry without local bytes always holds as hash-only (m1).
  - An entry whose named file has other bytes holds (m4).
  - With bytes held beside it, it attests (m2). That is the same as a row's own `file` (e2): real bytes, but nothing shows they are the asset the film uses. Declared limit.

## Step 4: parts not checked last time

- **Contract layer fuzz (fuzz10c.py).**
  - 8737 single-field mutations of the publication fixture; 0 exceptions inside the contract layer.
  - 1863 mutations reach all-PASS. Most are fixture artefacts: the fixture's `refresh`, `bind_reviews` and autobinding rewrite every reference, evidence list, producer, title and review-evidence field before each evaluation. Those fields cannot be fuzzed through this fixture.
  - Others belong to the gate layer (disclosure, narration, row licence and regions), which this evaluation did not run.
  - Contract-specific survivors:
    - `kind` on many decision blocks accepts any value, including null: editorial, policies, monitoring, destination checks and rights_scope reviews. These are reviewer kinds the contract apparently does not use.
    - `independent_review.metadata_sha256` accepts any non-null value.
    - The free-text fields `findings`, `reason`, `method` and `limitations` accept anything. That is expected.
  - See CR10-07.
- **Master bindings with a real file.**
  - A small real audio file from the title (an audition take under voice/, 426 kB) was copied into the records-only copy as a stand-in master.
  - The decision is identical to the placeholder run. `prove.verdict` holds because the master is not a registered film version, and nothing relies on a master-bound record because the title declares no producer.
  - Master binding is exercised for real only by the fixture (probe9b, cli10 step 6).
- **CLI, run only on a scratch copy of the suite's fixture title (cli10.py).**
  1. `release-gate` wrote `release/decision-<hash>.json` with mode 0600; exit 0, PASS.
  2. `--verify`: "current PASS".
  3. Deciding again: PASS.
  4. After a relied-on record changed: `--verify` says "NOT a current PASS", with "evidence changed since the decision (stale)"; exit 1.
  5. Deciding again: HOLD.
  6. A different film: "decision file missing"; exit 1.

  The CLI behaves as designed.

## Step 5: real title, dry decision in memory (rules 8 → 9)

The verdict is HOLD on all 11 gates, for honest reasons:
- no producer is declared, so no registered record can bind;
- there is no `rights/publication-contract.json`;
- the rows still record HOLD and "unverified" statuses;
- no hearing is recorded.

`records_relied_on` is 0.

| gate | open items, rules 8 → 9 |
|---|---|
| prove.verdict | 2 → 2 |
| script.facts | 5 → 5 |
| script.originality | 4 → 4 |
| script.ownership | 5 → 5 |
| assets.rights | 186 → 196 |
| voice.licence | 113 → 127 |
| music.licence | 397 → 415 |
| sound.licence | 17 → 19 |
| narration.verification | 3 → 3 |
| regions.eligibility | 9 → 9 |
| disclosure.attribution | 2 → 4 |

The increases come from four sources:
- **Hash-only holds** for store-listed bytes not held in the review copy: hash-only rises from 34 to 67. The review copy has no `media/`, so part of this is an artefact of the copy.
- **Type errors:** a synthesised sound's `source_url` is null.
- **The disclosure scan:** a "Draft." note and `drafted_by: "independent reader (first draft)"`.
- **New manifest wording:** the not-attested messages for the same rows are reworded, so they count as new items.

**False-hold sample (hedge10.py).**
- The real title's six main records hold 4042 strings. 313 trip the negative words; 111 trip only the hedge list.
- Today, because no registered record exists, the hedge scan of cited evidence never runs on the title. These 111 are what will hold once real records cite these files or quote this text.
- A random sample of 30 of the 111:

| class | count |
|---|---|
| genuine qualifier ("unverified") | 12 |
| genuine conditional ("N/A is the honest answer once a named reviewer records it") | 9 |
| genuine open items, tripped by the identifier `valid_until` ("until"): right result, wrong reason | 5 |
| **false holds on honest text** | **4 (about 13 %)** |

- The three most common honest phrasings that trip:
  1. "subject to" inside the owner's quoted authorization ("subject to independently verified rights and compliance"), twice.
  2. "if" stating a licence's own condition (NASA's "use without explicit permission if factual and not implying endorsement").
  3. "once" meaning "one time" ("heard once, whole").
- Every token match also fires on snake_case identifiers such as `valid_until`.
- Separately, the real Apache-2.0 LICENSE file in the title trips the clause route's restriction words on its own standard text: "commercial damages", "editorial revisions" and "you may not use this file except in compliance". So the clause route can never pass for an Apache-licensed asset (CR10-06).
- **Conclusion:** a quoting mechanism (verbatim quotations bound to their source hash are exempt), identifier exclusion, and an exemption for canonical licence text are needed before real records are written. Without them, honest owner quotations and licence terms will hold.

## Findings

| id | sev | finding | smallest fix |
|---|---|---|---|
| CR10-01 | P2 | `same_asset_as` lets rows of different kinds, sources or licences share one sha256 and one asset_rights review (s2). A duplicated row id also passes (s8). | Require the twin to have the same kind, `source_url` and `licence_evidence`, and not to be a twin itself; refuse duplicate ids. |
| CR10-02 | P2 | Negative and conditional meaning without a listed word passes in a basis or cited file: negation, scope limits, other languages, numerals, table cells, key names. The list approach cannot close this. | Stop extending lists. Add structured `conditions` (must be empty) and `scope` (must equal the decision's scope) fields to `eav.release-review/1`, and keep the person's read as the control. |
| CR10-03 | P3 | Negative words shaped as a path or URL are never scanned (p1 to p6). | Scan path-like values for the negative words, excluding only "draft". |
| CR10-04 | P2 | Clause route: a restriction in another cited file, split by markup, entities or a soft hyphen, worded outside the list, or continuing the grant's own sentence still passes (r1 to r6). | Run the restriction check on every text file the row's reviews cite; strip tags, unescape entities and drop format characters first; require the quoted clause to end at a sentence end of the page. |
| CR10-05 | P3 | The platform-label page is never read: a page saying the label was not applied, an empty page, or the master film satisfies the rule (l1 to l4). | Require a non-empty text page, scan it with the tripwire, and refuse the master and `media/` files. |
| CR10-06 | P3, usability with high impact | The canonical Apache-2.0 licence text trips the restriction words on its own standard clauses, so the clause route can never pass on a genuine Apache page. | Exempt text that matches the canonical licence (verified by hash or exact text) and search only what lies outside it. |
| CR10-07 | P3 | The contract fixture rewrites references and evidence at evaluation, so those fields cannot be fuzzed through it. `kind` on decision blocks and `independent_review.metadata_sha256` accept any value. | Add a fixture mode without rebinding for fuzzing; check `kind` against an allowed set where the contract depends on it, or drop the field. |
| CR10-08 | P3, usability | Honest text holds: an owner's quotation ("subject to …"), a licence's own condition ("if factual …"), "heard once", identifiers such as `valid_until`, "first draft" in `drafted_by`, and a null `source_url` for a synthesised sound (about 13 % of the hedge-only sample). | Exempt verbatim quotations bound to a source hash, skip snake_case identifiers in token matching, and allow a null `source_url` for model-made rows. |

## Not checked

- No real master exists. Master bindings ran on the fixture and on a small real audio stand-in only. No large media was read.
- The music exchange file was not opened.
- Attestation on the real title was measured on a copy without `media/`, so hash-only counts are pessimistic.
- Contract-layer fields that the fixture rewrites before each evaluation could not be fuzzed.
- The full test folder was not run. The three focused files passed: 240 passed, 446 subtests.
- No legal question was assessed.
