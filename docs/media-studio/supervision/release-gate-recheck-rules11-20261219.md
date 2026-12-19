# Release gate rules 11: narrow independent re-check (RC10-01, RC10-02, RC10-03)

Scope: the uncommitted rules 11 change against 07dcdc00 in four files:
- eav/publication_contract.py
- eav/releasegate.py (RULES = 11)
- tests/test_publication_contract.py
- tests/test_release_origin.py

The check was read only. Every probe ran on scratch copies of the suite's all-PASS fixture, changing one thing each time. The real title was read in memory, with no CLI and no write. Nothing here is legal advice or a clearance.

## Verdict: FIX FIRST

There is no P1 finding.
- RC11-01 (P2): a reviewer note becomes a "captured source" just by being saved under rights/pages/ or rights/licences/. The gate binds those files by folder only, not to any capture record.
- RC11-02 (P2): a hedge joined in camelCase or with digits is not read. This includes the camelCase form of the F3 shape, which an honest pipeline writes.

Both fixes are small.

## Replay of my own probes

| Probe | Rules 10 | Rules 11 | Reason given |
|---|---|---|---|
| Q1 (own memo under compliance/, quoted) | PASS | HOLD | "not a captured source" |
| Q4 (overlapping fragments) | PASS | HOLD | same |
| Q6 (memo as JSON, quoted) | PASS | HOLD | same |
| F1 "cleared valid_until counsel signs" | PASS | HOLD | the basis qualifies the verdict |
| F2 "cleared, next_due: counsel sign-off" | PASS | HOLD | same |
| F3 cited JSON `{"subject_to_counsel": true}` | PASS | HOLD | the key qualifies itself |
| F4 cited JSON `{"expected_by": …}` | PASS | HOLD | same |

## Findings

### RC11-01 (P2): a "captured source" is decided by folder only

**Probes:**
- C1: the same memo as Q1 ("Cleared, subject to counsel's confirmation."), written by the reviewer and saved as rights/pages/memo-rc.md, quoted by the ownership record: PASS.
- C2: the same memo saved as rights/licences/notes/memo.md (a nested folder): PASS.

**What happens:**
- `captured_source` checks only that the path starts with rights/licences/ or rights/pages/, is relative and plain, and is not a link.
- Nothing ties the file to a capture: no source_url, no fetched_at, no asset row whose licence_evidence names its hash.
- The same author who writes compliance/ writes rights/pages/. So the RC10-01 route survives by moving the note to another folder.
- The file is listed on person_must_read, but nothing in the decision marks it as reviewer-written.

**Smallest fix:** treat a title file as a captured source only when its sha256 is named as the page or licence evidence of an asset row in rights/assets.json that carries a source_url and a fetched or read time. Keep the folder rule as an additional condition, not the only one.

### RC11-02 (P2): hedges joined in camelCase or with digits are not read

**Probes:**

| Text tested | Where | Result |
|---|---|---|
| "cleared subjectToCounsel" | basis | PASS |
| "cleared ifApproved" | basis | PASS |
| "cleared untilSignoff" | basis | PASS |
| "cleared onceSigned" | basis | PASS |
| "cleared nextDue counsel" | basis | PASS |
| "cleared subject2counsel" | basis | PASS |
| `{"subjectToCounsel": true}` | key of a cited JSON file | PASS |
| `{"clearedIfApproved": true}` | key of a cited JSON file | PASS |
| "subject.to.counsel", "subject/to/counsel" | basis | HOLD |

**What happens:** the tokenizer splits only on characters that are not letters or digits. A camelCase run, or a word joined to a digit, becomes one token. That token matches neither a phrase nor a whole-word hedge. A word stem still catches it when the run starts with one ("awaitingX", "pendingX").

**Why it matters:** this is older than rules 11, because the tokenizer did not change. But rules 11's own aim is to read every key of a cited file as words. A camelCase key is the same honest pipeline shape as F3, which RC10-02 set out to close.

**Smallest fix:** in `_tokens`, before lower-casing, also split at a lower-to-upper case change and at a letter-digit boundary. Add the probes above as tests. Spelled-out evasions such as "s-u-b-j-e-c-t" stay a word-list residual.

### RC11-03 (P3): the owner-amendment route cannot be reached, and only a unit test covers it

**Probes:**
- O2: real owner text quoted out of context. The basis "Cleared, subject to independently verified rights and compliance." quotes that phrase from the actual amendments file, copied into the fixture repository: HOLD.
- O1: a fake OWNER_AMENDMENTS_x.md written into the repository: HOLD.
- O3 (`@repo//`) and O4 (`@REPO/`): HOLD.

**What happens:**
- O1 and O2 hold because a record may not cite @repo evidence outside production/audiovisual/compliance/ ("cites evidence @repo/docs/media-studio/…").
- So the owner-file branch of `captured_source` is never reached from a record, and the test "an owner-amendment file is a captured source" checks the function alone.
- Failing closed is correct today. But if the evidence location rule is ever widened, two things would open:
  - an owner sentence quoted out of context would exempt the reviewer's own hedge;
  - the file-name pattern `OWNER_AMENDMENTS_*.md` would also accept any new file anyone commits.

**Fix:**
- Either remove the owner branch, or pin the owner files by name and committed hash.
- Require that a quotation from an owner file is the record's whole basis, never a fragment inside the reviewer's own sentence.
- Add an end-to-end test of whichever behaviour is chosen.

### RC11-04 (P3): "due" holds ordinary honest wording

**Probes:** each of these is held by `_hedged`:
- "Cleared after due diligence of the licence page."
- "No fee is due under the licence."
- "The page was read with due care."
- "Royalties due: none."
- "Cleared; the credit is due to NASA as the page requires."

**Why it matters:** the last two are the plainest way to state a credit or fee duty. Authors will reword to "payable" or "owed". That is not evasive in itself, but it teaches that the list is a vocabulary to work around.

**Smallest fix:** drop the bare token and add phrases that are clearly future steps: "next due", "due by", "due on", "due date", "falls due", "is due to be". F2 ("next_due: counsel sign-off") still holds, because "next due" is matched as a phrase.

### RC11-05 (P3): restricted destination territories are not checked against ISO

**Probe:** `note_distribution` with a destination restricted to `["XK"]` gives needed territories `["XK"]`.

**What happens:**
- No scope can then satisfy it, because the scope rule refuses XK. So it fails closed: an honest restricted release to that territory can never pass.
- `["IN","IN"]` is de-duplicated to `["IN"]`.

**Fix:** refuse a non-ISO destination territory with a named reason at the point where the distribution is noted, rather than as an unsatisfiable scope.

### RC11-06 (P3): two test names no longer describe their tests

1. **`test_cr10_08b_a_field_name_is_a_key_of_a_known_schema_only_and_never_prose`.** It checks the "never prose" half. Its PASS control ("Checked the entitlement record, which carries a licence page.") no longer contains a field name, so the "key of a known schema" half is not tested here. It is tested in `test_rc10_02_a_registered_field_name_as_a_key_of_the_record_itself_is_accepted`.
2. **`test_cr10_08a` helper `quoted()`.** It now saves "owner-words" under rights/licences/. The test still checks what its name says ("exempt from the hedge list only", and a negative quotation still holds). But its fixture stores the owner's words as a licence page, which is exactly the misfiling RC11-01 describes.

**Also cosmetic:** `test_cr10_02_the_word_lists_are_unchanged` now asserts 25 hedges.

**Fix:** rename the first test, or add a positive known-schema case to it. Point the second at a capture-bound page once RC11-01 is fixed.

## What held

**Captured-source paths.** All of these hold:

| Probe | Path or record tested |
|---|---|
| C3 | "Rights/pages/" (case) |
| C4 | "rights/pages./" (trailing dot) |
| C5 | Cyrillic look-alike letter in the folder name |
| C6 | "rights//pages/" |
| C7 | "./rights/pages/" |
| C8 | a registered review record stored under rights/pages/ and quoted by another record (its own scan still holds it) |

Symbolic links, hard links, "..", absolute paths and backslashes are refused (suite tests, and the same rule as `_located`).

**Known-schema keys.**
- A cited file that declares each known schema only so that next_due and valid_until become exempt keys: HOLD for every schema, as malformed, unknown key or carried status.
- Keys of unknown files are read as words (F3, F4).

**Regions.** All of these are refused with the ISO reason:
- "in" (lower case), "XK", "UK" next to "GB";
- a list that mixes a code with "worldwide";
- a list with a duplicate.

"worldwide" and `["IN","US"]` are accepted.

**Every CR10 fix still holds.** The rules 10 probe set and the earlier sets were replayed:
- same_asset_as (s1–s8): HOLD.
- Path-shaped negatives (p1–p5, p7): HOLD.
- Label page (l1, l3, l4): HOLD.
- Store manifests (m1, m3, m4): HOLD.

The only PASSes are the ones already declared at rules 10:
- free-text negation without a listed word (the n and k probes);
- p6 ("refused" is not a listed word);
- l2 and l5;
- m2, b2, e2 and e3 (the one-author limit);
- "sub-ject to" and the soft-hyphen basis;
- the benign probe 8 controls.

**Regression.**
- Gate-layer mutation fuzz: 2192 runs, 0 exceptions.
- Focused tests on the three files: 279 passed, 596 subtests.

**Real title, dry and in memory.** All 11 gates HOLD, with records_relied_on 0.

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

## What I could not assess

- Whether any capture record exists that the RC11-01 fix could bind to for every licence and page file of the real title. Its pages are cited from asset rows. I did not inventory them.
- Whether a platform would accept a restriction to a user-assigned code such as XK. That is a matter of platform behaviour and was not tested; no network was used.
- The one-author limit is declared and is not a finding: one author who writes every title file can still reach a PASS. A gate PASS is necessary and never sufficient.
