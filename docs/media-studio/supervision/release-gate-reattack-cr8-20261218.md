# Release gate at rules 7, the allowlist: adversarial review 8

**State reviewed:** the uncommitted working tree on HEAD ad8769cf, specifically `eav/releasegate.py` and `eav/publication_contract.py` with their three test files. `RULES = 7`.

**Constraints observed:** read-only. No repository file was edited. No network call, no installation, no paid call. All probes ran on scratch copies.

Nothing here is legal advice or a clearance.

## Method

Every probe is a one-change differential from a PASS, so a probe that stays PASS really does reach a PASS.

- **Gate layer.** Probes start from the suite's all-PASS title fixture (`tests/test_releasegate.py`, class `Title`). In that fixture the contract layer is patched to PASS, exactly as the suite does.
- **Contract layer.** Probes start from the suite's all-PASS publication fixture (`tests/test_publication_contract.py`, `build()` and `result()`), which runs on the real reader and real files.
- **Fuzzing.** 2,184 single-field mutations of the four title records (assets, script clearance, disclosure, narration). Each mutation replaced one field with one of `None`, `""`, `[]`, `{}`, `"PASS"`, `0`, `True` or `"x"`.
- **Real title.** A records-only copy of the Earth title: every non-media file under 1 MB, no `media/`, and a placeholder master file. About 7 MB in total.
- **Tests.** The three test files pass: **201 passed, 295 subtests passed**.

## Verdict

**Yes: unresolved material rights or compliance issues still have paths to a PASS at rules 7.**

Some paths need no forgery:
- **CR8-01:** one generic record about the master supports 24 unrelated contract decisions.
- **CR8-02:** the three legacy schemas need no reviewer at all.
- **CR8-03:** a registered PASS may cite evidence that says HOLD, and its basis may say "awaiting counsel".

The rest follow from the declared limit:
- **CR8-04:** every gate of the real title can be moved by files written by one author. No check requires a second party or an external fact.

## Findings

Each finding gives the reproducer that was run, what was expected and what was observed.

### P1: a PASS, or a non-HOLD, resting on forged, empty or negative evidence

**CR8-01: one generic record answers for decisions it never looked at.**
- **Where:** `publication_contract.py:610` and `:694` (the default item `publication_review`); `:1292` (`script_review`).
- **Reproducer:** in the all-PASS publication fixture, 59 PASS blocks are evaluated. **24 of them rest only on the one `publication_review` record about the master.** They include:
  - all seven context reviews, including child safety;
  - the science and hypothetical editorial decisions;
  - the platform policy review;
  - the **independent whole-film review**;
  - `ai_disclosure`, `audience`, `made_for_kids`, `age_restriction`, `advertiser_suitability`, `originality` and `copyright_claims`;
  - the inventory completeness review;
  - the video creation verification;
  - the voice entitlement;
  - the audio-extraction verification;
  - both monitoring reviews.

  I rewrote that one record's basis to "Checked the thumbnail crop only; nothing else was reviewed." and rebound it.
- **Expected:** HOLD on the decisions it did not cover.
- **Observed:** PASS on every gate.
- **Smallest fix:** as ruled, give each decision its own item: the decision's label path, e.g. `metadata.youtube.made_for_kids`. Keep `ITEM_KIND` for the subject kind only, and refuse a record whose `item` is not that exact label.

**CR8-02: the legacy registered schemas bypass reviewer, producer and date altogether.**
- **Where:** `publication_contract.py:445-461`. The non-`release-review` branch runs only the title check and `_record_refusals`.
- **Reproducer:**
  - Originality citing only a legacy script record (`eav.script-originality-evidence-handoff/1`) with `title_id`, the top-level `script_sha256` and `whole_originality_or_legal_clearance: "PASS"`. The record has no reviewer, no producer and no `reviewed_at`.
  - Legal release citing only a legacy regional record of the same kind.
- **Expected:** HOLD, because the record names no independent reviewer.
- **Observed:** **PASS** in both cases.
- **Scope:** the same route carries the music rows' three reviews, Content ID, monetisation and contract scope through `eav.ws-f-music-evidence/1` and the regional schema.
- **Smallest fix:** a legacy record supports nothing on its own. It may only be nested evidence of an `eav.release-review/1` record for the same item; nested legacy records are already checked for PASS.

**CR8-03: a registered PASS may cite evidence that says HOLD, and its basis may qualify it away.**
- **Where:** `publication_contract.py:427-443`, where unregistered nested evidence is read but never scanned, and the tripwire vocabulary at `:205-208`.
- **Reproducer:**
  - An ownership `release-review` record with verdict PASS whose only evidence is `{"status": "HOLD", "why": "ownership NOT_ESTABLISHED"}`.
  - Basis texts "awaiting counsel", "not yet reviewed", "subject to licence confirmation" and "provisional".
- **Expected:** HOLD.
- **Observed:** **PASS** in each case.
- **Smallest fix:**
  - Apply the tripwire to every JSON or text file a registered record cites; the record vouches for them.
  - Add `awaiting`, `provisional`, `not yet`, `subject to`, `conditional on`, `until` and `unless` to the vocabulary.
  - Better still: require `basis` to be one sentence with no qualifier tokens, and put qualifiers in a separate `open` list that must be empty.

**CR8-04 (the declared limit, measured): one author can move every gate. `reviewer != producer` is two strings.**
- **Where:** `publication_contract.py:404-410` (roles); `:761` (an `independent()` review of kind `person` skips every capability control); `releasegate.py:808` (the title id is read from the producer-edited `rights/assets.json`).
- **Reproducer 1, the fixture:** the suite's own fixture reaches PASS on all eleven gates from 26 files, 15 of them registered records. All are written by one function; the contract fixture's `bind_reviews` is about 35 lines.
- **Reproducer 2, the real title:** on the records-only copy, I wrote five `release-review` records, one note, and an edit to `rights/script-clearance.json` that sets status PASS and `open: []`. That is **7 files from one author**, with reviewer `role-b` and producer `role-a`.
  - The three script gates fell from 5 open items (facts), 4 (originality) and 5 (ownership) to the single item "publication contract missing".
  - The real recorded doubts were erased by the same author. One example: copyright in largely machine-drafted text is unsettled in GB and US.
- **More one-author passes:**
  - Every script decision `by` set to "the producer" while the records name another role: **PASS**.
  - Reviewer `me-1`, producer `me-2`: **PASS**.
- **Cost for the whole real title:** one loop.
  - The title has 57 rows with 54 distinct hashes. That means about 54 `asset_rights` records, about 160 row-review records and about 40 Content ID records.
  - Add the script, disclosure, none-used, narration, scope and master records, plus edits to about 8 title records.
  - In all, **about 260 to 270 generated files**, every one writable by the producer.
- **Which checks need a second party or an external fact? None.**
  - The master hash is the producer's own render.
  - `upload_identity` is a string; nothing reads it from a platform.
  - On the clause route the licence page is a file the producer supplies (CR8-08).
  - The repository policy file sets only the regions.
  - The canonical reviewer-capability policy binds only model reviewers, and a reviewer of kind `person` skips it.
  - The title id is self-declared.
- **Proposed binding, for root to rule on, not implemented:** **signed records**.
  - Each reviewer role has an Ed25519 public key in a registry under the integration owner's single-writer path, e.g. `skills/earnalism-audiovisual/references/reviewer-keys.json`.
  - An `eav.release-review/1` record carries a detached signature over its canonical JSON.
  - The gate refuses a record whose reviewer key is missing from the registry, whose signature fails, or whose key is also registered for the producer role named in the record.
  - The private keys of different roles must be held in different environments (the second worker's machine, the owner's device). Without that, signing is still self-issue, only labelled differently.
- **Cheaper partial bindings, both decidable today:**
  - The record's `reviewer` must equal the decision block's `by`; reproducer 1a shows they are not compared.
  - The record's `producer` must equal the producer the title itself declares for that subject: the contract's `producer`, the generation operator, or the script commission.

### P2: a weakness that needs a second condition

**CR8-05: an asset row's `sha256` is a declared string.**
- **Where:** `releasegate.py:310-319`.
- **Reproducer:**
  - The suite's fixture gives three different rows (an Earth map, a voice and a music score) the same declared hash. One record per item serves all three.
  - Setting the map and voice rows to `c*64`, which no file has, with records bound to `c*64`, gives **PASS** at the gate layer.
- **Second condition:** the contract layer's inventory binds the packaged roles' files, but not every row.
- **Fix:** bind each row to a file the gate actually hashes (a path in the row or the inventory), and refuse different rows with equal hashes unless they declare that they are the same bytes.

**CR8-06: an empty script clears.**
- **Reproducer:** write `script.md` as zero bytes, point the clearance and narration at `sha256(b"")`, and bind every record to it. Result: **PASS** on all eleven gates.
- **Fix:** refuse an empty script and an empty master. (The empty master already holds through the prove gate.)

**CR8-07: `decide()` raises.**
- **Reproducer:** 17 of the 2,184 single-field mutations raised instead of holding:
  - a `TypeError` near `releasegate.py:315` (a row `id` of `True`);
  - a `TypeError` at `publication_contract.py:489` (a Content ID `platform` that is a list or object);
  - an `AttributeError` near `releasegate.py:889` (narration `script` given as a string);
  - an `AttributeError` near `releasegate.py:946` (`legal_release` null, empty or a list).
- **Impact:** none of these produced a PASS, but each breaks the "never raises" contract.
- **Fix:** in `decide()`, turn any unexpected exception from `_compute` into HOLD on every gate with a named reason, and type-check those four places.

**CR8-08: the clause route checks the form of the grant, not its effect.**
- **Where:** `releasegate.py:530-534`.
- **Reproducer:** the clause is the Apache-2.0 grant passage followed by ", for non-commercial research purposes only and never for monetised publication.", quoted from a licence page the producer wrote, with `spdx_id` Apache-2.0 and the clause hash carried. Result: **PASS**.
- **Second condition:** the commercial-authorisation review must also be forged or mistaken.
- **Fix:**
  - On the clause route, require the licence body pinned to its first-party URL and revision, as the reviewed-basis route already does.
  - Require the clause to equal the canonical grant sentence exactly, after squashing. Refuse any trailing qualifier.

**CR8-09: the free-text tripwire on rows is easy to step around.**
- **Where:** `releasegate.py:294-296`. Only string values of `notes`, `restrictions` and `attribution_reason` are scanned.
- **Reproducer:** each of these gives **PASS**:
  - `notes` as a list: `["HOLD: voice licence not checked"]`;
  - an extra row key `rights_status: "HOLD pending"`;
  - `licence: "HOLD - licence NOT_ESTABLISHED"`;
  - an extra key `note: "HOLD: ownership NOT_ESTABLISHED"` inside a script decision block.

  The control, `notes: "HOLD"` as a string, gives HOLD.
- **Fix:**
  - Give rows and decision blocks a closed key set, so an unknown key refuses.
  - Scan every string value of a row, including strings inside lists.

### P3: hygiene

**CR8-10: a one-line `.jsonl` is accepted as a registered record**, contrary to the maker's statement.
- **Where:** `publication_contract.py:574`.
- **Reproducer:** gives PASS.
- **Fix:** registered records are `.json` only.

**CR8-11: the tripwire misses some look-alikes and blocks ordinary words.**
- **Misses (each gives PASS in a record's basis):** H followed by a combining acute and then OLD; small capitals `ʜᴏʟᴅ`; Cherokee `ᎻᎾᏞᎠ`.
- **Blocks (each gives HOLD):** "fail-safe archive", "a partial excerpt was compared", "draft v3 superseded by v7.5".
- **On the real title:** 48 rows' text fields trip it ("draft" 28 times, "hold" 27, "not established" 19, "insufficient" once). Producers will be pushed to rewrite or delete honest notes.
- **Fix:** none needed beyond CR8-03 and CR8-09. Keep the tripwire as a secondary check, and keep history in separate records cited by hash.

**CR8-12: `reviewed_at` is weakly bounded.**
- **Where:** `publication_contract.py:411-413`.
- **Reproducer:** the year 0001, a time 23 hours in the future, and an offset of +14:00 are all accepted.
- **Fix:** require `reviewed_at` to be no later than the decision clock, and no earlier than when the subject was recorded (the script's recording, the generation time, the master's registration).

**CR8-13: YouTube and Instagram may share one upload identity.**
- **Reproducer:** gives PASS.
- **Fix:** require a distinct identity per platform.

**CR8-14: location gives no assurance against the producer.**
- **Where:** `publication_contract.py:332-352`.
- **Reproducer:**
  - A record anywhere under the title root, including `media/deep/`: **PASS**.
  - A record hard-linked from outside the title root: **PASS**.
  - A `./` prefix: PASS.

  Symlinks, `..`, `@repo/docs` and other paths outside the compliance folder are correctly refused.
- **Fix:** allow only `compliance/` under the title root, and refuse `st_nlink > 1`.

**CR8-15: mechanical gate-layer fields accept junk.**
- **Context:** found by the fuzz, with the contract layer patched to PASS; part of this may be covered there.
- **Each of these gives PASS:**
  - decision `by` or `at` set to `true`;
  - review `by` set to `true`;
  - `licence: true`;
  - Content ID `at: "x"`;
  - `disclosure.platform_label.required` null;
  - narration `recognisers: "PASS"`, a string rather than a list of two;
  - narration `script.path` null.
- **Fix:** type and format checks (non-empty text, an ISO date, a list of at least two distinct entries, a boolean).

## What held

Each of the following was correctly refused:
- a symlinked directory, `..`, `@repo` outside the compliance folder;
- files over 8 MiB, 200,000-deep nesting, NaN, UTF-16, a directory as a file, a bare path for a registered record, a hash that belongs to another file;
- verdict `pass` and `PASS ` with a trailing space;
- an empty evidence list, bare-string evidence, an extra key in a record or in its subject;
- reviewer equal to producer after case-folding, a reviewer written as a personal name;
- a record for another item, a nested registered record for another item;
- a changed title id;
- whitespace as an upload identity;
- an SPDX relabel (MIT on an Apache clause);
- in the contract layer, `not_a_destination` on a platform that is a destination;
- monetisation requested while its check is left N/A.

The bold-mathematical HOLD and `on hold` trip the tripwire as intended.

## The real title

`decide(write=False)` on the records-only copy with a placeholder master returns **HOLD on all eleven gates**. Open items per gate: prove 2, facts 5, originality 4, ownership 5, assets 64, voice 112, music 307, sound 5, narration 3, regions 9, disclosure 2. The `unchecked_evidence` list has 16 entries and `hash_only_evidence` has 34.

**What moves each gate, and whether one author can do it:**

| Gate | Smallest edit set | One author? |
|---|---|---|
| Three script gates | 5 review records + 1 note + the clearance edit | **Yes, measured above.** |
| `assets.rights`, `voice`, `music`, `sound` | Per distinct hash: an `asset_rights` record and three review records. For music and sound: two Content ID records with upload identities and a monetisation note. Notes rewritten clear of the tripwire. | Yes, by the fixture's construction. |
| Narration | Take hashes listed, plus a `narration_hearing` record | Yes |
| Disclosure | Three fields and a `disclosure` record | Yes |
| Regions | Follows the asset rows and the legal-release record | Yes |
| Prove and the contract | `publication-contract.json` and its eight or so sub-records, each resting on the generic master record (CR8-01) | Yes, as the contract fixture shows |

No gate needs a file that the producer cannot write.

## May a release decision rest on the gate?

At rules 7 the gate is a sound check of the form, binding and consistency of records, and it fails closed on the real title today.

It is **not** evidence that any independent review took place. A single author can make every gate PASS. Without any forgery, CR8-01 to CR8-03 still let records that are narrow, unattributed or self-contradicting carry a PASS.

A release decision may therefore rest on the gate only with this limit stated: **a PASS means the records are complete and consistent, not that their authors are who they say**. And it may rest on it only after CR8-01 to CR8-03 are fixed.

Authorship needs one of two things, until root rules on the signed-record binding of CR8-04 (or an equivalent):
- verification outside the gate;
- the owner's own release decision, which remains required in any case.
