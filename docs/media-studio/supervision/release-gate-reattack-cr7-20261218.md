# Release gate at rules 6: adversarial review 7 (CR6 fixes, uncommitted working tree on HEAD 2325c60b)

Scope: `eav/releasegate.py`, `eav/publication_contract.py` and their three test files, as diffed against HEAD 2325c60b.
This is read-only. No repository file was edited, no network call was made, and nothing was paid for. All probes ran on scratch copies.
Nothing here is legal advice, and nothing here is a clearance.

## Method

1. **Differential probes from a PASS.** The test suite's own fixture (`tests/test_releasegate.py`, class `Title`) gives PASS on all eleven gates. Every round-7 probe changes exactly one thing in that fixture and records the verdict. Two consequences:
   - A probe that stays PASS really does launder.
   - A HOLD is attributed to the rule that produced it.
   The contract layer is patched in that fixture, as the test suite does. Contract-layer findings come from reading the code, cited by file and line.
2. **Regression.** The probe scripts of reviews 5 and 6 were run unchanged against a records-only copy of the title (rights/, prove/, small JSON, voice/narration-verification.json and the compliance records; no media).
3. **Tests.** The three test files were run once: **176 passed, 205 subtests passed**.
4. **Dry decision.** `decide(write=False)` on the records-only copy gave **HOLD on all eleven gates**. Of those gates, `music.licence` has 271 open items. The `unchecked_evidence` list has 15 entries.

## Verdict per CR6 finding

| id | verdict | evidence |
|---|---|---|
| CR6-01 | **PARTLY** | **Closed:**<br>- For music rows, the three reviews now need a registered record that says PASS. The real unregistered records (self-check, Instagram, provenance, Suomi) no longer carry a music row.<br>- Originality, legal release and contract scope now need the same.<br>**Open:**<br>- Sound rows, ownership, factual verification and editorial approval still pass on prose or on unregistered JSON (CR7-03).<br>- The registered support itself can be written by anyone, anywhere (CR7-04). |
| CR6-02 | **PARTLY** | **Closed for registered decisions:** every round-6 schema evasion holds, because rule (b) needs a registered PASS.<br>**Open for every other decision:**<br>- Prose, `.yaml`, `.json5`, UTF-16 `.txt`, a `.txt` with a text line before the JSON, an unparseable `.txt`, and a `.txt` over 8 MiB are all treated as prose and never scanned.<br>- Rule (a) itself is evadable (CR7-01, CR7-02). |
| CR6-03 | **CLOSED** | `_record_refusals` refuses `PASS_WITH_HOLDS`, `PASS (pending)`, lower-case `pass` and a zero-width space on either side. `"PASS "` with a trailing space is accepted, which is harmless.<br>The contract layer compares the status exactly. |
| CR6-04 | **CLOSED** | A script record with no top-level `script_sha256` is refused, and so is one with a different hash nested two levels down. |
| CR6-05 | **CLOSED** | A regional record for another title is refused. Note: `title_id` defaults to the title folder's name, and binding by `master_sha256` alone is accepted. Both are adequate. |
| CR6-06 | **PARTLY** | **The mechanics hold:**<br>- 8 words at word boundaries.<br>- NBSP equivalence.<br>- `clause_sha256` over the same normalisation (a hash of the raw clause with a double space is refused).<br>**The content is not judged:** a verbatim *restriction*, an explicit *non-commercial* term, or a ruler line of eight hyphens all pass (CR7-06). |
| CR6-07 | **CLOSED** | Each platform is checked separately:<br>- `"YouTube "` and `"yt"` are refused.<br>- Two YouTube entries with no Instagram entry are refused.<br>- A `not_applicable` entry that cites a record listing only the other platform is refused.<br>Residual items: CR7-05 and CR7-09. |
| CR6-08 | **PARTLY** | A `not_requested` or `not_eligible` note on a platform where monetisation is requested is refused (`publication_contract.py:1501-1506`). A row with **no** note skips the check (`isinstance(note, dict)`). Voice and visual rows carry no note and are never asked for one (CR7-08). |
| CR6-09 | **CLOSED** | The top-level `unchecked_evidence` field is present on PASS: the baseline PASS lists `rights/review.md`. Residual hash-only material is not listed (CR7-10). |

## New findings

Severity scale:
- **P1:** a PASS can rest on evidence that says the item is not cleared, or on evidence nobody independent produced.
- **P2:** the binding is incomplete, or the gate fails other than by a clean HOLD.
- **P3:** design or reporting.

### CR7-01 (P1; P2 once CR7-03 is fixed): rule (a) is a prefix blacklist and is easy to evade
- **Where:** `publication_contract.py:154` (`NEGATIVE_PREFIXES`) and `:176-187` (`_negative_values`).
- **Input:** an unregistered JSON cited for `ownership`. Each of the following gives an overall **PASS**:
  - A zero-width space before HOLD.
  - `'HOLD'` in quotes, `(HOLD)`, or `- HOLD`.
  - `NOT CLEARANCE` with a space, or `not-cleared`.
  - Fullwidth `ＨＯＬＤ`, or Cyrillic look-alike letters.
  - `status: hold` with the word in mid-string.
  - The synonyms BLOCKED, REJECTED, DENIED, OPEN, TBD, DRAFT, NO, WITHHELD, CONDITIONAL, PARTIAL, INCOMPLETE, UNRESOLVED, UNVERIFIED, NOT_REVIEWED, NOT_ASSESSED and REFUSED.
  - The negative word as a key: `{"HOLD": "x"}`.
  - `{"cleared": false}`, `{"passed": 0}` or `{"status": null}`.
  - The word split into a character list: `["H","O","L","D"]`.
  - The real self-check status `SELF_CHECK_PENDING_INDEPENDENT_REVIEW`, and the real provenance verdict `CURRENT_RECORD_CONSISTENCY_VERIFIED; commercial_and_media_acceptance_pending`.
- **Smallest fix:** stop relying on detecting negatives (CR7-03). As defence in depth:
  - NFKC-normalise each string and drop format characters (Unicode category Cf).
  - Split on non-alphanumerics and refuse if any token or token pair appears anywhere in the string, from an extended set (the current ten plus the synonyms above and `NOT CLEAR*`).
  - Refuse `false`, `0` and `null` under keys named status, verdict, decision, result, clearance or cleared.
  - Scan keys as well as values.

### CR7-02 (P1; P2 once CR7-03 is fixed): files read as prose are never scanned
- **Where:** `publication_contract.py:190-210` (`_parse_evidence`).
- **Input:** cited for `ownership`, each of the following gives **PASS**:
  - `.md`: "Status: HOLD - ownership NOT_ESTABLISHED, FAIL".
  - `.yaml`: `status: HOLD`.
  - `.json5`.
  - A `.txt` starting with `{` that has a trailing comma (unparseable, so read as prose).
  - A latin-1 or UTF-16 `.txt`.
  - A `.txt` whose first line is text and second line is the JSON.
  - A `.txt` over 8 MiB starting with `{`.

  Also, for a registered decision, a HOLD in prose cited *beside* the registered PASS (originality plus a `.md` "HOLD: originality NOT_ESTABLISHED") is ignored: **PASS**.
- **Smallest fix:** run the same token scan line by line over every readable text file, whatever its extension. Refuse a file that starts with `{` or `[` but does not parse, and refuse a file too large to scan, instead of treating it as prose. `.json` and `.jsonl` already behave this way.

### CR7-03 (P1): five kinds of decision still pass on any file
- **Where:**
  - `releasegate.py:767` and `publication_contract.py:1131`: `registered` only for originality and legal_release.
  - `releasegate.py:440` and `publication_contract.py:1394`: `registered` only when `kind == "music"`.
- **Input:**
  - `ownership`, `factual_verification` or `editorial_approval` with status PASS that cites one `.md` reading "Reviewed." gives **PASS**.
  - A model-made **sound** row whose three reviews cite prose reading "HOLD pending, rights NOT cleared" gives **PASS**.
  - The same sound row with reviews citing only the registered music record also gives **PASS**: the record's stem entry is never consulted, because the subject is not registered.

  Today these decisions rest on:
  - `by`, `at` and `open: []`.
  - The evidence file existing.
  - Rule (a), which is evadable (CR7-01, CR7-02).
- **Smallest fix:** agree with root's lean.
  - Register one generic, hash-bound review schema, e.g. `eav.decision-review/1`, with these fields:
    - `schema`, `decision`, `status` (exactly `PASS`), `reviewer`, `producer`, `reviewed_at`.
    - `subject`: `title_id` plus `script_sha256`, or `asset_id` plus `asset_sha256`, or `master_sha256`.
    - `items`: a list of `{id, status}`, each item exactly PASS.
  - Set `registered=True` for all five `CLEARANCE_DECISIONS` and for the three reviews of every `SOUND_KINDS` row.
  - In `_record_refusals`, require:
    - `decision` equal to the subject's decision.
    - The subject hash equal to the decision's hash.
    - `reviewer` equal (casefold) to the decision block's `by`.
    - `reviewer` different from `producer`.
    - `reviewed_at` no later than the decision time.
  - Editorial approval stays the owner's. Its registered record should still be the owner's recorded words, bound to the script hash. It must never support another gate, which the existing test already guards.

### CR7-04 (P1): a "registered" record is a JSON file containing a schema string; nothing establishes who wrote it
- **Where:**
  - `publication_contract.py:316-324`: registration is `schema in KNOWN_EVIDENCE`.
  - `releasegate.py:249-253`: plain-string evidence references are accepted without a hash.
- **Input:** each of the following gives **PASS** for originality:
  - A record with schema `eav.script-originality-evidence-handoff/1`, `whole_originality_or_legal_clearance: "PASS"` and the right `script_sha256`, placed in an arbitrary folder (`anywhere/forged.json`).
  - The same record with `authored_by` and `reviewed_by` equal to the producer and dated 2099.
  - The same record cited by bare path with no `sha256`.

  A legal-release record bound by `master_sha256` alone, with `title_id` set to the folder name, also passes. Every value the record must match (title folder name, script hash, asset hash, master hash) is readable by whoever writes it.
- **Smallest fix:** no machine check proves authorship. The aim is to turn forgery into an explicit act instead of an accident:
  1. **Hash-bound refs.** Registered support counts only when cited as `{path, sha256}`; refuse plain strings for registered decisions.
  2. **Location.** The record must live under the WS-F claimed compliance path, `@repo/production/audiovisual/compliance/` (single writer per `WORKSTREAMS.json`), or a declared title `compliance/` folder. It must never sit under `rights/` beside the decision it supports.
  3. **Named reviewer.** The record carries `reviewer`, `producer` and `reviewed_at`, with the independence rule of CR7-03.
  4. **Audit trail.** The decision document records, for each registered record relied on, its path, hash, schema and reviewer.

### CR7-05 (P2): Content ID and monetisation records are not bound to the master or the upload
- **Where:**
  - `publication_contract.py:232-237`: content_id reads only `checked` and `platform_checks[platform]`.
  - `publication_contract.py:238-241`: monetisation accepts `eligible_assessed` **or `PASS`**.
- **Input:** each of the following gives **PASS**:
  - A registered music record whose stem `content_id` names a *different* `master_sha256`.
  - One that names a different `upload_identity`.
  - One whose monetisation is `{"youtube": "PASS", "instagram": "PASS"}`.

  The row entry is bound to the master (`releasegate.py:570`), but the record supporting it is not. A platform check run on an earlier master can therefore support a new one.
- **Smallest fix:**
  - Pass `master_sha256` and `upload_identity` in the content_id subject. Require the record's stem `content_id.master_sha256` and per-platform `upload_identity` to equal them.
  - Accept only `eligible_assessed` for monetisation.

### CR7-06 (P2): the clause route checks that the clause is quoted verbatim, not that it grants commercial use
- **Where:** `releasegate.py:498-520` (`_clause_problems`), `:513` and `:516`.
- **Input:** all of the following give **PASS**:
  - The clause "you may not use this file except in compliance with the License." (a restriction from the standard header).
  - The clause "Licensee may not use the Software for any commercial purpose whatsoever." quoted from the licence text.
  - The clause "- - - - - - - -" (a ruler line).

  In each case `clause_sha256` was carried correctly.
- **Smallest fix:**
  - Count only alphabetic words toward `CLAUSE_MIN_WORDS`.
  - Keep a per-SPDX allowlist of grant passages, e.g. the Apache-2.0 section 2 grant sentence, normalised. The clause must contain one of them, matched against the row's `licence_evidence.spdx_id`.
  - Anything outside the allowlist goes to the reviewed-basis route.

  A negation filter alone would wrongly reject the Apache grant itself, whose text includes "non-exclusive".

### CR7-07 (P2): deeply nested evidence crashes the decision instead of holding it
- **Where:**
  - `publication_contract.py:173-174` (`_strict_json`) and `:199-203`: `json.loads` raises `RecursionError`, which is not a `ValueError`.
  - `:176-187`: `_negative_values` is recursive with no depth bound.
- **Input:** a cited `.json` nested 5,000 or 100,000 levels deep makes `decide()` **raise RecursionError**.
- **Effect:** no PASS is written, so the gate fails closed by crashing. But this breaks the "bad input never raises" contract (`test_bad_input_never_raises_and_nothing_is_written`), and one planted file can break the CLI or CI run.
- **Smallest fix:**
  - Catch `RecursionError` in `_parse_evidence` and return a refusal.
  - Make the walk iterative, with a depth cap (e.g. 64) that refuses beyond it.

### CR7-08 (P2): the CR6-08 cross-check and the review requirements skip rows that state nothing
- **Where:**
  - `publication_contract.py:1501-1506`: a row with no `monetisation` dict is skipped.
  - `releasegate.py:609` onward: voice and visual rows need no rights reviews and no monetisation note.
- **Input:** the fixture's AI **voice** row with `notes: "HOLD: voice licence not checked"`, no reviews and no monetisation note gives **PASS**. Free-text fields inside `rights/assets.json` are never scanned by rule (a).
- **Smallest fix:**
  - When any destination requests monetisation, every used row must carry a closed-set monetisation note. Missing means HOLD.
  - AI-generated voice and visual rows get the same commercial-authorisation review, registered per CR7-03.
  - Run the rule (a) token scan over the rights rows' own free-text fields (`notes`, `restrictions`, `licence`).

### CR7-09 (P3): `not_applicable` Content ID is not checked against the destinations
- **Where:** `releasegate.py:549-558`. No counterpart exists in `publication_contract.py`.
- **Input:** a `not_applicable` entry for Instagram whose registered record says `not_applicable.instagram: "PASS"` gives **PASS** while Instagram is a destination.
- **Smallest fix:** a closed set of reason codes (e.g. `platform_has_no_matching_system`, `not_a_destination`). For `not_a_destination`, refuse when the platform is a destination in the publication contract.

### CR7-10 (P3): `unchecked_evidence` omits material that is only hash-checked or has no evidence at all
- **Where:** `releasegate.py:811-832` (narration hearing) and `:916`.
- **Input:** a narration `hearing` with status PASS, `by` equal to the producer and no evidence field gives **PASS**, and nothing in `unchecked_evidence` mentions it.

  The following are hash-checked but not listed either:
  - Licence evidence bodies.
  - Disclosure platform pages.
  - `owner_words` records.
  - Generation records beyond their keys.
  - The evidence of contract `N/A` decisions, which is scanned only on PASS.
- **Smallest fix:** add a second list, `hash_only_evidence`, for these files, and a named entry for any PASS that has no evidence (the hearing).

### CR7-11 (P3): rule (a) scans the whole cited file, so an honest record with a history of failed attempts can never support a PASS
- **Where:** `publication_contract.py:313-315`.
- **Effect:** the real regional and originality records log earlier attempts (`HOLD_BODY_UNAVAILABLE`, `HOLD_BODY_NOT_CAPTURED`). Under rule (a), a future clean record must leave that history out. The risk is that producers strip history from the file they cite.
- **Smallest fix:** do not exempt a `history` key, which would create a hiding place. Instead, state in the skill that history is kept in a separate, uncited record, and that the cited record is a current-state record which references the history by hash.

### CR7-12 (P3): references inside a registered record are not followed
- **Where:** `publication_contract.py:213-280`.
- **Input:** a registered originality record that says PASS and carries `see_also: {"path": "compliance/held.json"}`, pointing at a file that says HOLD, gives **PASS**.
- **Smallest fix:** resolve any `{path, sha256}` object inside a registered record through the same reader and apply rule (a) to it. Alternatively, forbid path references in registered records.

## Regression

- **Review 5 probes:** every headline is HOLD or FAIL.
- **Review 6 probes:** every headline is HOLD.
  - Many round-6 music-row probes are now held first by the 8-word clause rule, which masks the rule they were written for. The round-7 differential probes above test rules (a) and (b) independently of that rule.
- **Tests:** the three test files pass: 176 passed, 205 subtests passed.
- **Dry decision** on a records-only copy of the Earth title: **HOLD** on all eleven gates. The placeholder master holds the prove gate. Every rights gate holds on its own records.

## Is the gate still legitimately passable?

**Yes.** The suite's fixture reaches PASS on all eleven gates using registered records that say PASS and are bound to the exact script, asset and master. For the real title, these are the minimum requirements as the code stands at rules 6; CR7-03 to CR7-05 would add reviewer and binding fields.

### Each music row
- **Commercial-use route.** One of:
  - **Clause route:** a `commercial_use_clause` of at least 8 words, quoted verbatim from the hash-bound licence text. The commercial-authorisation review carries its `clause_sha256`. Because the weights repository's licence file is not served, the licence text must be another first-party page pinned at the same revision.
  - **Reviewed open-weight basis route:** SPDX licence evidence pinned to the first-party model repository at the immutable 40-hex revision; the run manifest COMPLETE and binding the output digest; the generation operator recorded and different from the commercial reviewer; and each review carrying `rights_scope_sha256`.
- **Three reviews** (commercial authorisation, third-party risk, exclusive claims):
  - Each is PASS by a non-producer, binding the asset and licence hashes.
  - Each cites a registered music record (`eav.ws-f-music-evidence/1`).
  - That record's `per_stem` entry for this id and `asset_sha256` says exactly `PASS` for commercial_authorization and third_party_risk, and `exclusive_claims.result: "not_claimed"`.
  - The **whole file** holds no negative value, so the current record (`HOLD_*`, `NOT_SCANNED`) must be replaced by a new current-state record, not edited in place.
- **Content ID:** one entry per platform:
  - YouTube: `platform_checks` on the exact master sha256, with the upload identity. This needs a private upload of the exact master, which is a platform action that is the owner's to authorise.
  - Instagram: `platform_checks`, or an evidenced `not_applicable`.
  - Each entry is backed by a registered record with `content_id.checked: true` and that platform PASS.
- **Monetisation:** a closed-set note for both platforms, consistent with what the destinations request; `eligible_assessed` backed by a registered record.
- **Other fields:** an attribution reason, restrictions, region coverage, and a contract scope review backed by a registered regional record whose worldwide social distribution is PASS.

### Script
- `rights/script-clearance.json` names the exact final script by path and sha256 (v7.5, sha256 `838090f1…6b50`).
- All five decisions are PASS, each with `by`, `at`, `open: []` and evidence on file.
- **Originality** cites a registered script record with:
  - top-level `script_sha256` equal to that hash;
  - `whole_originality_or_legal_clearance` exactly `PASS`;
  - no negative value anywhere in the file. The current record's `HOLD_BODY_UNAVAILABLE`, `UNKNOWN` and `HOLD_PENDING_…` items must be actually resolved, not omitted.
- **Legal release** cites the regional record below.

### Regional record
- Schema `eav.official-regional-copyright-captures/2`.
- Top-level `title_id` equal to the title folder name, and a top-level `script_sha256` or `master_sha256` equal to the decision's.
- A record for each of IN, US, GB, SG, PH and TH, each with `title_clearance` exactly PASS. Where it supports social scope, `worldwide_social_distribution_clearance` is also PASS.
- No negative value anywhere in the file (see CR7-11).

Publication still needs the owner's release decision and the versioned standing authorisation. A PASS from this gate is not a legal clearance.
