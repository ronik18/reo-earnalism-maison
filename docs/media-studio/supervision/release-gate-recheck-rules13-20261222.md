# Release gate rules 13: narrow independent re-check, 22 December 2026

Reviewer: independent of the fixes (wrote none of them). Read only, no paid call, no network, nothing committed.
Object: commit c49a06d6, `eav/releasegate.py` sha256 325ff3b19954ef07…, `eav/publication_contract.py` sha256 904b26f65bf8b6d5….
Nothing here is legal advice or a clearance. A gate PASS is necessary and never sufficient.

## Verdict: PASS WITH NAMED LIMITS

The three P2 findings of the rules 12 re-check are closed and no regression was found. None of the limits below blocks
rules 13. L1 and L2 should be closed, or read by a person, before a gate PASS is relied on for a release.

## Method

- New strings ran through the corpus test's own harness: five row types (ownership, asset rights, music, originality,
  facts), each as a PASS review's basis or as a cited JSON record. "Passes" means that row's gate returned PASS.
- That harness replaces the publication-contract layer with a PASS, so a "passes" here is about the wording layer
  only. In a real decision the contract layer must pass as well.

## 1. Rules 12 findings

| Finding | Class | Probe |
|---|---|---|
| RC12-01 (P2, regression) | FIXED | "DRAFTv2", "PENDINGreview", "unConfirmed", "HoLD", "REJECTed" hold in all five row types; row notes "HoLD" hold in map, voice and score rows |
| RC12-02 (P2) | FIXED as reported | "SUBJECTtoCounsel" and "IFapproved" hold in all five, also as a JSON key; the all-capital "SUBJECTTOCOUNSEL" still passes (L4) |
| RC12-03 (P2) | FIXED as reported | a two-word quotation is refused; the same words without marks hold; the same words in the reviewer's own memo hold. A narrower form remains (L1) |
| RC12-04 (P3) | FIXED | "Licence fee due before release", "sign-off due", "Payment overdue", "due to counsel on Friday" and "becomes due in March" are read as hedges (matcher called directly; the corpus covers the gate path) |
| RC12-05 (P3) | FIXED in part | one-label host, localhost, IP address, `.local` and a read time in 2099 are refused; the repository's own host is not (L3) |
| RC12-06 (P3) | FIXED | a number, a nested list, a string, an unassigned code and a duplicate are each named, no exception |
| RC12-07 (P3) | FIXED in part | a single zero-width or Cyrillic join holds; mixed forms remain (L4) |

Regression sweep: 1,008 spellings built from 63 listed words. None that rules 12 held is missed by rules 13; 83 more are held.

## 2. Remaining items

**L1 (P2, does not block rules 13). A reviewer's own condition can be worn as a quotation.** With a bound source that
says "These terms do not apply until written permission is granted by the licensor.", the basis
`Cleared "until written permission is granted by the licensor".` passes ownership, asset rights and music. Without the
marks it holds. In the same way `Commercial use is "permitted only if you obtain prior written permission from us".`
passes ownership and asset rights; music holds it by its separate restriction check. So the exemption can hide a real
hold, but only when five or more words stand verbatim in a bound source and in plain view in the basis.
Smallest fix: print every exempted quotation in the decision as an item a person must read, or hold when the sentence
around the quotation does not attribute it to the source ("the page says", "section 2 reads").

**L2 (P2, does not block rules 13). Plain refusals outside the word list pass.** Held by nothing in the wording layer:
"licence revoked", "ownership disputed", "no licence has been granted", "rights are not held", "cannot be used
commercially", "cleared for India only", "not reviewed", "counsel: no", `{"licence_refused": true}`,
`{"commercial_use": false}` (music alone holds this one). Not in the maker's list and also passing: "waiting for counsel", "under review by counsel",
"contingent on", "dependent on", "depends on counsel", "provided that counsel agrees", "when counsel confirms",
"needs counsel sign-off", "permission required", "permission to be obtained", "licence expired in 2025",
"non-commercial use only", "editorial use only", "clearance failed", "could not confirm the licence", "TODO".
Section 3 gives the materiality.

**L3 (P3, does not block).** An owner sentence copied under `rights/pages/` or `rights/licences/` and bound to this
repository's own public address passes as a source in all three row types tried. The whole real owner file does not:
the rest of its text holds. Only a trimmed excerpt works. Smallest fix: refuse a source address that names this
repository, on both the page host and the raw-file host.

**L4 (P3, does not block).** Spellings that still pass in all five row types: zero-width marks inside a word and
between words together ("sub·ject·to"), "sub-" + line break + "ject to", an en dash or underscore inside a word,
"SUBJECTTOCOUNSEL", "subjecttocounsel", "NOTCLEARED", "notyet cleared", "subject22counsel", Cyrillic "ѕ" and "ј",
Armenian "հ", squared letters, "H0LD", "p3nding", "H O L D", "H.O.L.D.", "T.B.C.", "T.B.D.", "W.I.P.", and words
broken by HTML tags, asterisks or character codes. The hyphen at a line break and the dotted abbreviations can come
from honest text (a wrapped capture, a hurried note); the others need intent or damage.

**L5 (P3, does not block; older than rules 13).** Some asset-row fields are not read for hedges or open items. "Cleared,
subject to counsel's confirmation." in `notes`, `restrictions` or `attribution_reason` passes in map, voice and score
rows, and in `licence` for map and voice. A non-empty `open` list on a row, or in its `generation` block, passes too.
Thirteen real rows carry a non-empty `generation.open` (plan in force and entitlement not recorded). The contract layer
separately requires the plan, version and entitlement decision for generated rows, so the known cases are caught there.
Smallest fix: hold when a row's `open` or `generation.open` is not empty.

**L6 (P3, does not block).** `test_the_corpus_only_grows` checks counts, not contents: a string can be swapped for an
easier one without a failure. Smallest fix: pin the sha256 of the sorted list.

## 3. The declared residual list (a)

- A release could pass wrongly only if a reviewer records PASS with an empty open list and writes a refusal in the
  basis or in a cited record. That is contradictory, but it is what this layer exists to catch.
- Material enough to add now, as add-only words: revoked, refused, declined, disputed, expired, "not reviewed",
  "not held", "no licence has been", "waiting for", "under review", "contingent", "dependent on", "permission
  required", and record keys ending in `_refused`, `_revoked` or `_disputed` with a true value.
- "partially cleared" and "cleared for India only" matter less: territories and commercial use are separate fields.
  `commercial_use` set to "partial", "unverified", false or "yes, India only" holds, and "no" is a FAIL.
- A bare "no" and "0 of 3 checks passed" can stay residual.
- On the real title: 102 texts in its three rights records use refusal-type wording without a listed word (91 in the
  asset rows, 7 in the script clearance, 4 in the disclosure). The ones sampled were honest descriptions or items
  already in an open list; not all 102 were read one by one. No false PASS is reachable today: all eleven gates hold
  on other grounds.

## 4. Judgement on (b) and (c)

- (b) Not refusing the repository as a source host is acceptable for now, as L3 says: a cheap gap, not a blocker.
- (c) The changed older tests are not weaker in a way that matters. Marks and longer quotations follow the stricter
  rule. The read times had to move because the fixture clock is 17 December and later times now hold. One overlap
  assertion became stricter (from "no overlap message" to PASS).

## 5. False holds

The 15 controls cover the ordinary cases thinly. Of 30 further honest sentences, 19 pass and 11 hold in all five row types:
"partial eclipse", "unknown to NASA", "As expected", "Asked if the page lists the image", "generated once", "open until
17:00", "The draft was replaced", "No conditional clauses", "If-None-Match", and two made by the capital split: a video
id "x2If9Qa" and "ExIF". All fail safe and can be reworded. Worth adding as known costs, so nobody loosens the rule
later to admit them.

## 6. Integrity and runs

- Mirror: the five named files are byte-identical in both skill trees, and so is `test_releasegate.py`.
- In the software folder c49a06d6 changed those five files only. The full code difference from 2f4d5682 was read; nothing
  outside the described changes was seen.
- Tests: corpus, contract and release-origin 229 passed with 802 subtests; `test_releasegate.py` 65 passed. The
  title-literals and title release tests were not re-run here.
- Mutation run: 2,192 altered records, 0 exceptions. It returned PASS for 97 of them; the fields listed were read, not each case.
- Real title, records-only copy, in memory: HOLD on 11 of 11 gates, 0 records relied on.

## Not covered

The contract layer's own rules, any legal question, languages other than English, and records that the real title does
not hold yet.
