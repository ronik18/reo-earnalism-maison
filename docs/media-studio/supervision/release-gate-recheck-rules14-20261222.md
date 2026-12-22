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
