# Release gate rules 14: narrow independent re-check, 22 December 2026

Reviewer: independent of the fixes (wrote none of them). Read only, no paid call, no network, nothing committed.
Object: uncommitted working tree over HEAD adc4e5aa (whose gate is rules 13). `eav/releasegate.py` sha256 c2d193b7…4375,
`eav/publication_contract.py` 8a71bcb6…12da, and the five test files with the hashes given by the maker; all seven matched.
Nothing here is legal advice or a clearance. A gate PASS is necessary and never sufficient.

## Verdict: FIX FIRST

The wording layer and the monotone design are sound, apart from one small regression (RC14-03). The new structural step is
what needs work, because it is now the declared backstop for everything a word list cannot catch:

- it asks for a read that nobody can honestly do or keep valid (RC14-01), and
- it does not tell the reader about cited files it could not decode (RC14-02).

Both err on the holding side against rules 13, so neither creates a new false PASS. RC14-01, -02 and -03 should be fixed
before rules 14 is committed as final. The others are limits.

## 1. Findings

### RC14-01 (P1, practicality; blocks). The list is what the gate opened, not what a PASS relies on

Real title, records-only copy: 7,055 entries, 1,569 distinct strings, about 265,000 characters. (One entry is this review's
own placeholder film, so the maker's 7,054 is right.) A further 23 entries are only "text file, sha256 …"; the reader has
to open those files, about 1.86 MB. The publication-contract layer's evidence is not in yet, so the list will grow.

| In the list | Entries | Changes routinely? (commits since 18 December) |
|---|---|---|
| `rights/assets.json` | 2,933 | yes (17) |
| `prove/contract-v1.json` to `contract-v4.json` | 2,391 | no; superseded, listed because the gate opens every contract version |
| `prove/contract-v5.json` | 626 | yes until frozen (4) |
| `rights/script-clearance.json`; the superseded v7.5 record | 122; 132 | yes (3); no |
| `rights/disclosure.json`, `voice/narration-verification.json` | 43; 74 | yes (8; 3) |
| `voice/takes-20261217/takes-v5.json`, 18 `rights/generation/*.json`, `sound/sfx/licences.json`, `rights/script-commission.json` | 130; 27 each; 24; 8 | no |
| `references/voices-elevenlabs.json` of the skill (shared by all titles) | 62 | rarely |
| the title's `decisions.jsonl`, one sha256 line, 719 KB | 1 | **every working hour (228)** |
| the flagship documents' `decisions.jsonl` | 1 | not since 17 December |
| owner amendments of 17, 18 and 22 December | 3 | the 22 December file on any owner message (11) |
| `docs/media-studio/render/README.md`, `render/vector/README.md` | 2 | yes (6; 11) |
| flagship `sources.md`, script v7.2, v7.4, v7.5, v7.7, a direction-manifest amendment, the v6 review | 7 | `sources.md` yes (3) |
| four old script-clearance notes, disclosure notes, tool licences, the model card, one compliance snapshot, `sound/sfx/make_sfx.py` | 9 | no |

The heartbeat is not in the list, and an uncited new file does not void a read. A cited log does: one appended line changed
the list and voided the record (probe). The title's `decisions.jsonl` is cited by the clearance (editorial approval and
ownership), and standing rules require every job and autonomous decision to be logged there. Writing the decision file
itself does not change the list (probe: still PASS). **Logging the release decision, or the read, in `decisions.jsonl`
does.** Rules 13 already made such a decision stale, but deciding again was automatic; now it costs an independent re-read
of the whole list. The likely outcome is a reader who copies the new hash without reading, which is worse than no step
because the record then says the wording was read.

Minimal sound scope:

1. the rows, blocks and review records that a PASS uses, the contract in force and the clearance in force;
2. every file those cite as evidence for the PASS, and nothing opened only for history (older contracts, superseded clearances);
3. an append-only log or a multi-section document cited by line or section, with the sha256 of that excerpt; only the
   excerpt enters the list and the evidence hashes. A citation of a whole `.jsonl` holds with that instruction;
4. each distinct string once, with all its places, and cited prose included as text or named with its size.

Items 1 and 2 without old contracts and the superseded clearance leave about 4,400 entries (1,380 distinct) here. Most of
those are fixed identifiers and repeated row fields, so showing the reader only sentences and open fields first would
help further. A per-file read record, or a record that lists what changed since the last read, would keep small edits cheap.

### RC14-02 (P2; blocks). Cited files that do not decode as UTF-8 pass, and the list omits them

`_wording_list` skips a file on a decode error with no entry. On the ownership row, each of these gave PASS with **no list
entry**: "Cleared, subject to counsel." saved as UTF-16; "Refusé; the licensor's agreement was withdrawn." in Latin-1; a
PDF; a PNG. The UTF-8 form of the first holds. Changing a UTF-16 evidence file after the read left the record valid (PASS).
The PASS itself is older than rules 13; what is new is a record saying the exact wording was read when it was not. PDFs and
screenshots are ordinary licence evidence. A text file over 8 MB is skipped too, but the gate holds it when a review cites it.

Smallest fix: list every file seen, with "not readable as text; open it" and its sha256, and hold UTF-16 or Latin-1 text.

### RC14-03 (P3, regression; one line; blocks as a regression). A bare carriage return after a hyphen

`"sub-\rject to counsel"`, `"bl-\rocked"` and `"de-\rnied"` held in all five row types under rules 13 and pass in all five
now. `_fold` keeps `\r`, but `_WRAP_JOIN` accepts only `\r?\n`. Fix: `(?:\r\n?|\n)`. The `\r\n` form is newly held.

### RC14-04 (P2, does not block). JSON keys and bare values are missing from the list

A key is listed only when it has three words or more and its value is not a string, list or object. So
`{"commercial_use": false}`, `{"clear": false}`, `{"licensor agreement": false}` and
`{"no_permission_from_licensor": ["estate"]}` pass the wording layer, and the reader sees nothing for the first three and
only "estate" for the fourth (key visible in its pointer). Fix: list every key with a false or true value, whatever its length.

### RC14-05 (P2, does not block). The expiry words hold the ordinary public-domain sentence

"The author died in 1900; the copyright term has expired in all six regions.", "The copyright expired in 1970." and a row
note "Copyright has expired" now hold, and "has expired" is a refusal, so not even a quotation of an official page may say
it. The two literary titles rest on exactly that fact. My rules 13 list proposed "expired" without this caution. Fix:
refuse "licence", "license", "permission", "rights" or "term of the licence" expired, not the bare word. This narrows a
reading, so the corpus strings must still hold.

### RC14-06 (P3, does not block). The record accepts loose identity and duplicate keys

- Reader "role_producer", "role-producer." and "role-producer-2" pass against producer "role-producer"; `reader_role`
  "producer" passes. This is the declared one-author limit, but separators can be ignored cheaply, and `reader_role` can
  be refused when it equals the producer or the word "producer".
- A duplicate key is accepted and the last wins: a record whose first `verdict` is "conditions found", or whose first
  `reader` is the producer, passes. Other cited JSON refuses duplicates.

### RC14-07 (P3, does not block). The attribution form does not check meaning

- Words not in the bound source hold, and so do words not listed as a quotation. A reviewer's sentence with anything
  before or after the attribution holds. This part works.
- Still PASS: `The licence says "the work may be used once credited as described here".` where the source says "It is false
  that the work may be used once credited as described here."; `Cleared; the licence says "until written permission is
  granted by the licensor".`; and the same followed by "That has not happened yet."
- The quotation is emitted, but neither it nor the list shows the source sentence around it.
- Smallest fix: emit the whole source sentence or paragraph beside each exempted quotation.

## 2. The rules 13 limits

| Limit | Class | Note |
|---|---|---|
| L1 own condition as a quotation | FIXED as reported | both cases hold in all three row types; the meaning limit is RC14-07 |
| L2 plain refusals | FIXED as reported | all named strings hold; a word list stays open-ended (section 4) |
| L3 this repository as a source | FIXED as reported | also upper case, percent-encoded twice, and inside an archive address; a triple encoding, a shortener, a gist, a pages host or a numeric repository address still passes (P3) |
| L4 spellings | FIXED, with one regression | RC14-03 |
| L5 open lists | FIXED for open lists | row hedges in `notes` are still not refused, but they are now in the list |
| L6 corpus pin | FIXED | count and sha256 of the contents; the pin sits in the same file, so a deliberate edit is visible, not impossible |

## 3. Regression, forgery and monotonicity

- 7,308 spellings of 94 listed words and the corpus strings: every loss contains a bare carriage return; 2,278 more hold.
  60,000 random strings: one loss, of the same kind.
- The reworded quotation tests are not weaker: only the lead sentence changed to the stricter form, and the negative cases
  around them are kept. Most suites now mock the read step; the five tests of `WordingReadTests` exercise it.
- Held as they should be: producer in capitals, stale hash, hash in capitals, another title, verdict with other case or
  spacing, an array of two records, a link leading outside the title, a string changed or a cited file added after the
  read. A link inside the title passes, which is harmless.
- An empty list skips the step, but it cannot arise with a PASS: the gate has always read the rights records by then.
- Only adds holds: the code path can only raise a status. In 60 mixed titles (660 gate results) an unread list never lowered
  a status, and a valid record returned exactly the status without the step.

## 4. The six residuals

"cleared for India only", "noch ausstehend", "0 of 3 checks passed", "| US | no |", "no" and "1/3 regions cleared" pass
in all five row types. The first, fourth and sixth touch territory, which the scope fields check separately. None is
alarming alone, but the same is true of ordinary refusals: "The licensor withdrew the licence", "The licence was
terminated", "Licence cancelled", "Commercial use is forbidden", "Personal use only", "Do not publish", "We have no right
to use this", "No permission was obtained", `{"licence_withdrawn": true}`, `{"counsel": "no"}`, and Hindi, Bengali, French and
Spanish refusals. In a basis or a row they are in the list, so an honest read catches them. In a cited prose file the reader
sees only a hash and must open the file; in a file that does not decode the reader sees nothing (RC14-02). The step is
therefore the right idea, and its scope and completeness decide whether it is a real one. "withdrew", "withdrawn",
"terminated", "cancelled", "forbidden", "prohibited", "do not publish" and "personal use only" are worth adding.

## 5. False holds

Of 24 further honest sentences 11 hold, among them "The licensor has not revoked the licence.", "The colour of the map
depends on the season.", "The page is not disputed by any other source." and "The refused request was repeated and the page
opened." Fail safe, and acceptable except RC14-05. No licence or page text held in the audiovisual folder becomes negative that was not
already (14 readable texts).

## 6. Real title and runs

- Real title, records-only copy, in memory: HOLD on 11 of 11 gates, 0 records relied on, 0 exempted quotations.
- The 15 open-list holds are all `generation.open`: `model-elevenlabs-v4`, the twelve passage takes p01 to p12, and the
  pickups `p08-s44-t01` and `p12-s71-t02`. On the rows read in the rules 13 re-check they say that the model version, the
  plan in force and the entitlement decision (for some also the generation time) are not recorded. They are true holds.
- Tests, file by file: corpus 7 (238 subtests), releasegate 70 (19), release-origin 143 (441), release-integration 6,
  publication-contract 82 (220); all passed.
- Fuzz: 2,192 altered title records and 103 altered wording-read records, 0 exceptions; no altered read record gave a PASS.
- The mirror is still rules 13, as expected for uncommitted work; it has to follow at commit.

## Not covered

The contract layer's own rules, any legal question, the list with a complete publication contract in place, and whether a
real reader would in fact read what the record says was read.

# Re-check of the rules 14 revision (22 December 2026)

Same reviewer role as above, author of none of the fixes. Object: the uncommitted revision of `eav/releasegate.py` (sha256
70ea15b3…) and `eav/publication_contract.py` (969062d0…) with their six test files, against the committed rules 13 gate at
c49a06d6. Everything below was run by the reviewer; the maker's figures are named as such. Nothing here is legal advice or
a clearance.

## Verdict: FIX FIRST

"Rules 14 never turns a rules 13 HOLD into a PASS" is **false**. Two loosenings were reproduced through the whole gate, with
a valid wording-read record signed (RC14-08, RC14-09). Both are small, local repairs. The rest of the revision is sound.
In both cases the string does appear in the wording list, so the reader is the remaining guard; that is no substitute for a
hold that rules 13 gave without a reader.

## 1. The earlier findings

| Finding | Class | Reviewer's reproduction |
|---|---|---|
| RC14-01 list and live logs | FIXED in the gate; the size remains (section 4) | a cited `decisions.jsonl` holds; an uncited log that grows does not void a read; distinct strings once; cited superseded records hold |
| RC14-02 undecodable files | FIXED | UTF-16 and Latin-1 evidence holds; a cited PDF, PNG, MP4, WAV or DOCX is in `opened_required`; leaving it out of `opened` holds; changing its bytes voids the record |
| RC14-03 bare carriage return | reported inputs FIXED; the change REGRESSED others (RC14-08) | `"sub-\rject to counsel"`, `"bl-\rocked"`, `"de-\rnied"`, `'n bA\rtbC_'` hold |
| RC14-04 keys and bare values | FIXED, with the declared limits | `clear: false`, `film: false`, `licensor agreement: false`, `no_permission_from_licensor` reach the list; `commercial_use: false` or `"No"` on a row holds |
| RC14-05 expiry | FIXED | the two public-domain sentences and "Copyright has expired" pass; "The licence expired.", "The copyright licence expired in 2020.", "The agreement on copyright has expired" hold. Still passing: "The copyright expired; so did the licence." (rules 13 passed it too) |
| RC14-06 identity, duplicate keys | FIXED as reported; see RC14-11 | `role-producer-2`, a trailing line break, `Owner`, `owner ` and `producer` as role, and a repeated key all hold |
| RC14-07 quotations | FIXED as reported; the change opened RC14-09 | fragments and "It is false that …" hold |

## 2. New findings

### RC14-08 (HIGH, loosening; blocks). A carriage return beside another invisible character hides a hold word

A review basis with each of these strings is HOLD on `script.ownership` under rules 13 and PASS under the revision:

- `"Cleared\u200bif\rcounsel agrees"`
- `"Cleared\x0bonce\rcounsel signs"`
- `"Cleared; valid\x00until\rcounsel signs"`
- `"The licence is\u00addue to\rbe signed"`
- `"SUB-\rJECT TO-\nCOUNSEL"`

Negative words are lost too: `"Cleared\x0bhold\rcounsel"` and `"Cleared\u200bnot cleared\rcounsel"`.

Cause: `_fold` now keeps `\r`, and `_tokens` later deletes it. Rules 13 had a reading in which every invisible character,
`\r` included, was a space, and one in which all were removed. The revision has neither: `_fold(text, " ")` keeps the `\r`,
and `bare.replace("\r", " ")` has already glued the others. Repair: keep the rules 13 readings as well as the new ones. In a
scratch trial, adding `_fold(text, " ").replace("\r", " ")`, `_fold(text, " ")` and `bare` with `\r` removed, and the hyphen
join of the last, took 29 losses in 20,000 generated strings to 0. Add the seven strings to the permanent corpus. The general
guard is a test that runs the rules 13 readings beside the new ones and requires them to be a subset.

### RC14-09 (HIGH, loosening; blocks). A condition that runs out of a quotation into the next sentence

`The licence says "All of these works are subject". To counsel.` with the quotation verified as a whole source sentence
("All of these works are subject.") is HOLD under rules 13 and PASS under the revision. The revision removed the rules 13
check for a hedge that straddles the quotation mark; the new attribution form looks only at the quotation's own sentence.
The input is contrived, but it is exactly the case that check was written for. Repair: put the straddle check back beside the
new form. The honest `The licence says "All of these works are subject".` passes under both.

### RC14-10 (MEDIUM; does not block; condition before any title relies on one). An excerpt is not bound to its source

`rights/excerpts/letter.txt` holding "The estate clears the text for commercial use." passes with a signed read, while the
letter goes on "This is subject to payment of the fee." Neither the decision nor the list names a source, its hash or the
lines left out. The list does show the excerpt's text, and `list_sha256` covers its bytes, so a later change voids the read.
- *Is it a hole that rules 13 did not have?* No. Rules 13 also passed a trimmed file cited as evidence, and a quotation
  checked against a trimmed capture. The reader is not a remedy, though: the reader sees only what the excerpt kept.
- What is new is that the gate now **tells** the maker to make excerpts, and the maker of the excerpt is the producer.
- Repair: an excerpt is a small record: source path, source sha256, first and last line, text. The gate checks that the text is
  those lines of a source with that hash (for an append-only log, that the lines are still there). The list shows "excerpt of X,
  lines a to b of n", and the read covers whether the omitted part changes it.
- A log or old record copied whole under another name (`rights/excerpts/decisions-copy.txt`, `decisions.log`,
  `rights/old-clearance-v3.md`) passes. The rule goes by file name. It is listed in full, so it is a practical limit only.

### RC14-11 (LOW). Who read it is stated, not shown

- With producer `role-producer`, the readers `producer`, `the-producer`, `x-role-producer`, `producer-role`, `role-pr0ducer`
  and `root` are accepted. The comparison sees only a shared beginning. At least refuse an identity that contains the
  producer's, or is contained in it.
- `reader_role: "owner"` is accepted with nothing that shows the owner read anything.
- `read_at` may be earlier than the master and every review it covers (1 January 2026 passes). Require it to be no earlier
  than the newest dated review the list relies on.
- *What the gate can know:* that a record exists, names this exact list and these binaries, uses an allowed role, and does not
  name the declared producer in the forms it compares. *What it cannot know:* who wrote the file, whether that role read the
  list, or whether it opened the binaries. Anyone who can write the title folder can write the record, the producer included.
- The owner's rule is that a maker never approves their own output and that no human verdict is fabricated. The gate cannot
  enforce either, so the procedure must: a record with role `owner` needs the owner's own words cited (path and sha256, as
  `owner_words` does for sounds), and an independent reader's record should be filed by that reader, not by root.

### RC14-12 (LOW). Things the list does not show

- A JSON key over an empty container (`{"declined": []}`) is in no entry. A one- or two-word key over an object
  (`{"refused_by": {…}}`) shows only in the place pointer.
- A PDF whose bytes happen to be valid UTF-8 is listed as text and is **not** in `opened_required`, so its encoded streams
  would be "read" as code. A file that starts as a PDF should always have to be opened.
- An uncited binary, or an uncited file that does not decode, is not named in the list or in `opened`; only its hash is
  covered. No binary that was *cited* escaped `opened`, except the PDF case above.
- A nested `{"commercial_use": {"film": false}}` on a row passes and is listed (declared by the maker).

## 3. The differential

Own generators and seeds, against rules 13:

- 28,000 mutated hold strings, 28,000 character-soup strings: 11 lost, all RC14-08 (minimised to the forms above).
- 18,000 bases with quotations: 20 lost, all RC14-09.
- 18,000 nested JSON objects, each scanned twice: 0 lost, about 4,500 more holds.
- 220 mixed titles through both gates (encodings, line ends, duplicate keys, role and status spellings, logs, quotations), with
  a valid read signed: 0 looser, 132 pass both. This generator did not hit RC14-08 or -09; the direct cases above did.

The maker's 0 lost is explained by the shapes tried, not by a fault in the counting: the two losses need a carriage return
together with another invisible character, or a hedge cut by a closing quotation mark.

## 4. Is the list an honest reading task?

Reviewer's measurement on a records-only copy of the real title with every gate forced to PASS: 1,626 distinct strings and
972,854 characters, about 125,000 words; the maker's figures for both are confirmed. The maker's 76 files were not
reproduced: 38 files are in the reviewer's list, which leaves out the held logs and old records.

It is still RC14-01 in a smaller coat **for this title**. Eight strings carry 742,000 of the characters: one stored web page
(319,000) and whole working documents, among them two render notes (213,000 and 132,000). That is more than eight hours of
reading, most of it not about rights. No one should sign it. The gate is not the cause; the citations are. It becomes honest when:
1. whole working documents are cited as bound excerpts (RC14-10), and the web page as its captured terms text;
2. the list is shown in order of consequence: rights rows, clearance and disclosure first, then sources, then scripts and code;
3. the title sets a size it will ask a person to read, and `wording_read_list` states characters as well as strings.

With the eight long strings replaced by excerpts, about 231,000 characters remain, less if the asset rows' repeated wording is
shortened. That is one long working session, and can be split by gate.

## 5. The CI flake fix (tests only)

- No gate behaviour is loosened: a title id that reads as a hold word is still refused at `/title_id`.
- In `test_publication_contract.py` the pin works: with the random folder name put back, `FixtureTitleTests` fails every time.
- In `test_release_record.py` it does not (LOW, RC14-13): with the folder named `abc_tbd_9` that file's 15 tests still pass, and
  only `FullPublicationIntegrationTests` in the other file fails. A revert to a random name there would bring the flake back
  unseen. Pin that name as well.
- No other gate-set test takes a title id from a random name. The releasegate and integration fixtures declare "demo"; the
  origin tests that use temporary folders do not use the name as a title id, or accept HOLD or FAIL.

## 6. Runs

- One file per run, all passed: wording corpus 10 (552 subtests), publication-contract 84 (222), release-origin 145 (453),
  release-integration 6, releasegate 82 (38), release-record 15, title-literals 15; the real title's release tests 77.
- Outside this review: the title's draft contract v5 tests gave 3 failures and 16 passes while another worker was editing that
  contract. They do not touch the gate.
- Real title, in memory on a records-only copy: HOLD on 11 of 11, nothing relied on, empty wording list, no quotation exempted.
- The 11 known false holds are unchanged (each holds under rules 13 and under the revision).
- Fuzz: 2,192 altered title records, 0 exceptions.

## 7. The proposed sentence for the compliance reference

Not quite true of the code. Three corrections:
- "each non-text file" should be "each **cited** file that is recognised as binary"; uncited binaries are covered by hash only,
  and a PDF that decodes as text is not in `opened`.
- `reader_role` is a closed set (owner, independent-reviewer, rights-reviewer, legal-counsel) and `list_sha256` voids on any
  change to a relied-on file; both are worth saying.
- "cited only as excerpt files" is true by file name only, and nothing checks an excerpt against its source.

Suggested: "Rules 14: a PASS also needs rights/wording-read.json (eav.wording-read/1: title_id, list_sha256 of the decision's
wording_read_list, opened = sha256 of each cited file recognised as binary, reader, reader_role (owner, independent-reviewer,
rights-reviewer or legal-counsel), producer, read_at, verdict 'no unresolved condition found'); any change to a relied-on file
voids it; the gate checks the record, not that the reading took place; live logs and superseded records, known by file name,
hold when cited whole and are cited as excerpt files, which the gate does not compare with their source; a quotation is exempt
only as whole source sentences, merely attributed."

## Not covered in this round

The other workers' uncommitted files, the mirror (still rules 13), any legal question, and whether a real reader reads.
