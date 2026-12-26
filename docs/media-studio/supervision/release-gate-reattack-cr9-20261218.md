# Release gate re-attack 9 (CR9): rules 8

**Target:** `skills/earnalism-audiovisual/software/eav/releasegate.py` (RULES = 8) and `eav/publication_contract.py`, at commit ccab5e7b.
**Checked again:** the five target files are unchanged at 31957884.
**Method:** read-only on the repository. Probes ran on temporary copies of the suite's all-PASS fixture, and on a records-only copy of the real title. No network, no paid call, and nothing written into the repository or the title.
**Probe files:** probe8.py, probe8c.py and probe8d.py (round 8, replayed unchanged); probe9.py, probe9b.py and probe9c.py (new); fuzz8.py; knock9.py, knock9b.py and knock9c.py (knock-out runs); dry9.py and move9.py (real title).

Nothing here is legal advice or a clearance.

## Verdict

**The interim control may be lifted, with the limits named below.**

- No probe found a P1. Every PASS reached on negative, hedged or self-attested material still needed a registered `eav.release-review/1` record that says PASS for that exact item, subject, title, reviewer and producer.
- Every one of the 2192 fuzz mutations returned a decision. None raised.

**Limits that must stay in force until CR9-01 to CR9-06 are fixed:**

- **A HOLD or FAIL can be relied on.**
- **A PASS is necessary but not sufficient.** A release decision may rest on a gate PASS only together with a human read of each record in `records_relied_on`, and of the evidence those records cite.
- **The one-author limit (CR8-04) is unchanged.** Records are self-declared, not signed. One author who writes the producer line, the records and a manifest in one commit moves every gate.
- **The free-text and hedge scan is a best-effort net:** CR9-01 to CR9-04.
- **Hash attestation is declarative:** CR9-05.
- **The clause route's restriction check is a word list:** CR9-06.

## Step 1: CR8 findings retried on rules 8

| id | status | evidence |
|---|---|---|
| CR8-01 | CLOSED | The contract fixture has 59 PASS blocks; none now rests on a generic master or script record (probe8c C1). Making `label_item` return one constant is caught by 2 tests (K12). |
| CR8-02 | CLOSED | A legacy script or regional record cited alone gives HOLD ("no registered, hash-bound review record"; probe8 1c, 1d). |
| CR8-03 | PARTLY | Fixed: a registered PASS citing a HOLD note gives HOLD (4x, d6), and the listed hedge words in the basis give HOLD. Still open: hedges inside cited prose or unregistered JSON pass (d2 to d4), and the hedge list misses common phrasings. See CR9-01 and CR9-02. |
| CR8-04 | CLOSED as a check; the limit remains | The record's reviewer must equal the decision's `by` (1a, 1b HOLD). Without a declared producer every record holds (b1 HOLD). Declaring a producer in the same commit and rewriting every record to it gives PASS (b2). On the real title, one author needs 8 files to move the three script gates (round 8: 7). The added file is the producer line in rights/assets.json. |
| CR8-05 | PARTLY | A declared hash with nothing behind it now holds (2b, e1a). But the attestation can be written by the same author (e1b, e1c, e2), and one manifest entry attests three different assets (e3). See CR9-05. |
| CR8-06 | CLOSED | An empty script holds every script gate (2e). |
| CR8-07 | CLOSED | 0 exceptions in 2192 mutations (round 8: 17). Deep JSON and NaN give HOLD (3j, 3k). |
| CR8-08 | PARTLY | Fixed: the round-8 phrasing ("non-commercial research purposes only") gives HOLD (7a). Still open: four other ordinary restriction phrasings on the same page pass (probe9c). See CR9-06. |
| CR8-09 | PARTLY | Fixed: notes as a list, extra row keys, the licence field and a decision block's note all give HOLD (9a to 9e). Still open: text under path-like keys is never scanned (c1 to c7), and disclosure.json plus the top level of the narration record are not scanned (f1, f4, f5). See CR9-03 and CR9-04. |
| CR8-10 | CLOSED | A one-line `.jsonl` record gives HOLD (3a). |
| CR8-11 | CLOSED | Combining marks, small capitals, Cherokee look-alikes, mathematical bold and a zero-width space all give HOLD. A soft hyphen joins two words into one token (`subject­to` passes); this is cosmetic. |
| CR8-12 | CLOSED | Year 0001, +23 h, a +14:00 offset and a time with no zone all give HOLD. |
| CR8-13 | CLOSED | The same upload identity on both platforms gives HOLD (6a). |
| CR8-14 | CLOSED for records and evidence | `media/`, symlinked directories and hard links all give HOLD (3b to 3d). Manifests, however, are still read under `media/` (CR9-05). |
| CR8-15 | PARTLY | The gate-layer fuzz (contract layer stubbed) still accepts any type for `disclosure.on_screen_credits`, `used_in` and `source_url`. It also treats `attribution` set to `{}`, `[]` or `0` as "no credit" (CR9-08). |

Still PASS and benign: a `./` path prefix (3f), an `@repo` compliance record (3h), a UTF-8 BOM (3m), a record named `.txt` (3n), and a record whose only evidence is the master (5x).

## Step 2: fuzz8 replay

- **Runs:** 2192 single-field mutations of assets, clearance, disclosure and narration, with the contract layer stubbed to PASS. Exceptions: 0.
- **Mutations that still reach PASS:** 180 (round 8: 283).
  - Most are no-op rewrites (status set to "PASS", open set to `[]`), a disclosure flag set to true, or junk in fields the gate does not read.
  - Substantive survivors:
    - `platform_label.page` set to `None`, `""`, `0` or `True` while `required` is true (CR9-04).
    - `disclosure.on_screen_credits`, `used_in` and `source_url` of any type (CR9-08).
    - `synthetic_or_altered_picture` set to any non-empty text, including a negative one (CR9-04).

## Step 3: real title `production/audiovisual/earth-stops`, dry decision in memory

**Setup:**

- The decision ran on a records-only copy: 1275 files, without `media/`, media files or the music exchange file, plus a placeholder master.
- Manifest hashes were read in place from the real title, read only: 347 hashes.
- No file was written into the title, and `git status` of the title is clean before and after.

**Result:** HOLD on all 11 gates. `records_relied_on` 0, `unchecked_evidence` 16, `hash_only_evidence` 34.

| gate | open (rules 7 → 8) | main reasons |
|---|---|---|
| prove.verdict | 2 → 2 | the placeholder master is not a registered film version; no rights/publication-contract.json |
| script.facts | 5 → 5 | open caveats recorded by the researchers; evidence not machine-checked; no contract |
| script.originality | 4 → 4 | sources that could not be opened; v7.5 note; no contract |
| script.ownership | 5 → 5 | provider terms and machine-drafted-text questions; no contract |
| assets.rights | 64 → 186 | 116 row strings saying HOLD; 24 rows without a registered asset_rights record; 18 rows not attested; 8 with commercial use unverified |
| voice.licence | 112 → 113 | commercial use unverified on 25 takes; 13 rows without a record; the take notes |
| music.licence | 307 → 397 | 108 row strings saying HOLD; 18 rows without a record; 18 unverified |
| sound.licence | 5 → 17 | HOLD statuses in rights_reviews; 2 rows not attested |
| narration.verification | 3 → 3 | selected takes not listed by sha256; no recorded hearing |
| regions.eligibility | 9 → 9 | NOAA seal wording; the NASA "SI product" question; no contract |
| disclosure.attribution | 2 → 2 | the platform label is not stated; no contract |

**The HOLD is honest:**

- The title declares no producer, so no registered record could bind even if one existed.
- There is no publication contract.
- The rows themselves still record HOLD and unverified statuses.
- No hearing is recorded.

The growth in assets, music and sound comes from rules 8 scanning every row string and requiring attestation. Some row notes now trip on history wording ("nothing is cleared"). That is a usability note only, because those rows are open anyway.

**Forgery economics:**

- Moving the three script gates on the real title takes 8 files from one author: one note, five records, the clearance edit and the producer line. After that each script gate has one open item left, the missing publication contract (move9.py).
- Moving every gate: about 300 files. This is the round-8 estimate of 260 to 270, plus one record per contract decision that formerly shared the generic record, plus the producer line and one manifest.
- This is the declared one-author limit. Nothing in rules 8 binds the producer or reviewer roles to anything outside the commit.

## Step 4: attacks on the surface rules 8 introduced

**(a) The worker's two departures.**

- **`content_id_not_applicable_*` carries only the master hash, with no upload identity.** This is sound: there is no upload on a platform that is not used. The record is still bound to the asset sha, the master and the platform-specific item. The contract layer refuses N/A on a platform that is a destination (probe8c C2). The gate layer alone does not check destinations; that is acceptable, because the gate layer never runs without the contract layer.
- **Fixture records generated at evaluation time: no vacuous test found.** Each check was knocked out in turn and the 23 CR8 tests re-run:

  | check removed | CR8 tests that fail |
  |---|---|
  | record check | 12 |
  | evidence check | 15 |
  | hedge list | 1 |
  | attestation | 1 |
  | producer binding | 2 |
  | reviewer = by | 1 |
  | location | 1 |
  | status scan | 1 |
  | restriction words | 1 |
  | row scan | 1 |
  | date bounds | 1 |
  | one label per item | 2 |

  The one gap: removing the master binding of release-review Content ID records is noticed by none of the 180 tests in the three files (K13, CR9-07). The check itself works (probe9b gives HOLD).

**(b) The producer binding.**

- It holds as a check: an absent producer gives HOLD (b1), and a declared producer that equals the reviewer gives HOLD (b3).
- It does not resist a single author: declaring `producer` in rights/assets.json in the same commit as the records gives PASS (b2).
- Declared limit, stated plainly: reviewer and producer are role strings that the same author can write. The gate proves consistency, not independence.

**(c) Path-like key exclusion.**

- `_scan_view` drops the keys `path`, `url`, `source_url`, `sha256`, `key` and `file` by name, at any depth, whatever their value. Negative text under those keys passes:
  - `notes: {"key": "HOLD: rights not cleared"}`
  - `file` or `url` set to a sentence saying FAIL or NOT_ESTABLISHED
  - `source_url` set to "HOLD - licensor has not replied"
  - `key` or `path` on a script decision block
  - `restrictions: {"sha256": "NOT CLEARED"}`
- See CR9-03.

**(d) The hedging-phrase list.**

- Bases that pass:
  - "once counsel confirms"
  - "until counsel signs off"
  - "on condition that …"
  - "expected to clear"
  - "likely cleared"
  - "tentatively cleared"
  - "preliminary view"
  - "interim view"
  - "in progress"
  - "outstanding: …"
  - "to follow"
  - "if the licensor agrees"
  - "unconfirmed"
  - "not confirmed"
  - "uncleared"
  - "awaits counsel" ("awaiting" is caught; the tokens match whole words only)
  - "requested, no reply"
  - "applied for"
  - "presumed public domain"
  - "believed cleared"
  - "should be fine"
  - "TBA"
  - "WIP"
- The hedge list is not applied to cited prose or unregistered JSON at all (d2 to d4).
- See CR9-01 and CR9-02.

**(e) The hash-attestation rule.**

- Any `.media.json` anywhere under the title attests any sha256 it lists. This includes manifests under `media/`, where records are refused. The entry is never compared with the file it names.
- A row's own `file` attests whatever bytes the author put there.
- One manifest entry attests several different assets.
- This is inside the declared one-author limit, but it means rules 8 turns "a declared string" into "a declared string written twice". It is not an independent attestation (CR9-05).

## Findings

| id | sev | finding | smallest fix |
|---|---|---|---|
| CR9-01 | P2 | Hedges are checked only in a record's basis. Cited prose and unregistered JSON are scanned for negative words only, so "Awaiting counsel sign-off; subject to licence confirmation" under a registered PASS passes (d2 to d4). | Use `_hedged` instead of `_negative_in` on cited plain text and on string values of cited unregistered JSON. |
| CR9-02 | P2 | The hedge list misses about 20 ordinary qualifiers and their inflections ("awaits", "unconfirmed", "tentatively", "once", "until", "if", "expected", "presumed", "in progress", "TBA" and others). | Match word stems, not whole tokens, and add conditional openers (once, until, unless, if, on condition, expected, likely, presum, believ, tentativ, prelim, interim, unconfirm, outstanding, in progress, to follow, tba, wip). |
| CR9-03 | P2 | The path-like key exclusion is by key name at any depth, so negative text under `key`, `file`, `url`, `path`, `source_url` or `sha256` is never scanned (c1 to c7). | Skip such a key only when its value is a string that is a plain relative path, an https URL or 64 hex characters; scan it otherwise. |
| CR9-04 | P2 | disclosure.json and the narration record outside `hearing` are not free-text scanned (f1, f4, f5). A required platform label with no page, or a page "NOT_ESTABLISHED", passes (f2, f3). | Run `tripwire(_scan_view(doc))` on both documents, and require `platform_label.page` to be a file on record when `required` is true. |
| CR9-05 | P2 | Hash attestation can be written by the same author: any `.media.json` (including under `media/`) or the row's own `file`. Manifest entries are not compared with the named bytes, and one entry attests several assets (e1b, e1c, e2, e3). | Accept a manifest entry only when the file it names, beside the manifest, exists and hashes to the entry (otherwise count it as hash-only and HOLD). Refuse two rows with one sha256 unless they declare the same asset. |
| CR9-06 | P2 | The clause route's restriction words miss common phrasings. A page with the Apache grant plus "Commercial use of the model outputs is prohibited", "may not be used commercially", "CC BY-NC 4.0 applies to the model weights" or "Editorial use only" passes (probe9c). | Refuse the clause route when the page has any sentence outside the grant passage that contains commercial, prohibit, may not, NC, editorial use or resale. Better: accept only pages byte-equal to a canonical licence text. |
| CR9-07 | P3 | No test in the three files notices removal of the master binding of release-review Content ID records (K13). | Add one test: a `content_id_youtube` record naming another master gives HOLD. |
| CR9-08 | P3 | The residual gate-layer type gaps of CR8-15: `on_screen_credits`, `used_in` and `source_url` accept any type, and an `attribution` of `{}`, `[]` or `0` is read as "no credit". | Type-check each field (a list of strings, a URL string, a string or null). |

## Not checked

- The contract layer was not fuzzed field by field. Only probe8c's targeted contract probes ran there.
- The CLI that writes a decision was not run.
- The real master and `media/` bytes were not read. The dry decision used a placeholder master, so `prove.verdict` and every master binding are untested on the real title.
- The music exchange file was not opened, so if any record cites it, it counted as missing in the dry run.
- The full test folder was not run. The three focused files passed: 224 passed, 312 subtests.
- No legal question was assessed.
