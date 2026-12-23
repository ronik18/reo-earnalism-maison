# Earth flagship: rights records repair, 23 December 2026

By the records maker, after `rights-review-nonproducer-20261223.json`. Not a review, not a clearance, not legal advice. No row
is marked complete, no reviewer record was edited, no contract, threshold or gate rule changed, no render, no paid call.
Master checked: V9 (`21f9e4a1...`).

## Release gate (read-only; open items per gate, after the review edit -> after this repair)

| Gate | Result | Before | After |
|---|---|---|---|
| prove.verdict | HOLD | 2 | 2 |
| script.facts | HOLD | 7 | 7 |
| script.originality | HOLD | 5 | 5 |
| script.ownership | HOLD | 6 | 6 |
| assets.rights | HOLD | 330 | 271 |
| voice.licence | HOLD | 264 | 264 |
| music.licence | HOLD | 512 | 505 |
| sound.licence | HOLD | 29 | 27 |
| narration.verification | HOLD | 3 | 3 |
| regions.eligibility | HOLD | 11 | 11 |
| disclosure.attribution | HOLD | 6 | 6 |

## What changed, by row

**Title.** `producer: "earnalism-production"` added to `assets.json` (the role identifier the review records already name).
Without it no review record can bind.

**Six font rows.** `file` added: copies of the installed files in `rights/fonts/`, each re-hashed equal to its row (OFL 1.1
allows redistribution with the licence, which is in `rights/licences/`). `licence_evidence` now binds the upstream licence
file (fetched 23 December, sha256 `262481e8...`, identical to the reviewer's copy). Notes reworded. The unfilled
`rights_reviews` and `rights_scope` placeholders were **removed**; the gate does not require them for a non-model font. They
are kept word for word in `rights/superseded-font-shells-20261223.json`. **The checker should judge this removal.**

- Still on hold: the review record cites the licence file, and three of its sentences read as hedges.
- Releases it: the non-producer reviewer re-issues each of the six records with `quotations`, each `{sha256: <licence sha>, text}`,
  for (1) from `PERMISSION AND CONDITIONS` to `following conditions:`, (2) from `3) No Modified` to `presented to the users.`,
  (3) from `TERMINATION` to `not met.`; then `rights_review_evidence` takes the new hash. Tried on a temporary copy of one
  record and undone: that row then had no open item. A gate PASS also needs `rights/wording-read.json` from a non-producer.

**Blue Marble: Next Generation** (three source rows and the four maps derived from them). NASA's page (captured, see
`rights/pages/terms-recapture-20261223.md`) says: please credit "NASA Earth Observatory". `attribution` is now
"Blue Marble: Next Generation: NASA Earth Observatory." The cloud and ice rows keep the 2002 credit. The line is added to
`disclosure.json` and `release/description-youtube-v4.md`. To fit the 5,000 limit the delta-T arithmetic moved from the pasted
text to section B (not independently reviewed). `check_package_v4.py` passes.

- Still on hold: territory, non-endorsement review of the final picture and package, the other named reviews.

**Music, seven notch-filtered copies.** A record was already on file (`master-v7/records/mix-stems-stage-provenance-20261222.json`,
written after the finding). `derive_staged_stems.py` was rerun today: 7 of 7 bit-exact, 14 others unchanged
(`rights/transformations/music-stem-rederivation-20261223.json`). Each row now carries `transformations` (input and output
hashes, filter, tool; no cut or retime in that step) and `file` (the generator output, extracted from the job archive to
`media/music-originals/`, private). Placement and levels in the film are in the mix 5 record; the mix output was not re-derived.
These are the seven rows whose hashes the review could not find; they are now attested.

- Still on hold (all music): commercial use and monetisation of the model's output, territory, Content ID or similarity check
  on YouTube and Instagram, listening finding, named reviews. The music folder still holds the filtered copies under the
  original names.

**Sound (two rows).** The CC0 claim was never made by the owner and is withdrawn in `make_sfx.py`, `licences.json` and the
README: origin `script_synthesised`, `ownership_claim` `owner_authorised_use`, no dedication. The three files rebuild to the
same bytes; hashes on the rows updated; `file` points at the rebuilt private copy. `cue --fx` will now refuse these files
(it accepts only CC0 or public domain); this title mixes with `arrange_mix*.py`.

- Releases them: re-review of each row (the CC0 condition is gone), with worldwide scope including synchronisation, Content ID
  and monetisation entries for both platforms, and verification of the creation record by a non-producer.

**ISS photograph.** `eol.jsc.nasa.gov/FAQ/` recaptured: sha256 `413348e0...`, equal to the row. The bytes are now in the private
snapshot store on this host. The reviewer's `a490f89a...` is not held and not explained.

- Releases it: re-review against these bytes; territory and commercial-use decision; non-endorsement review.

**Script drafting route** (`rights/generation/script-drafting-route-20261223.json`). Anthropic, Claude Code sessions; commit
trailers name Claude Fable 5.2 on all 27 script commits, 16 to 22 December 2026; "Personal plan" is the owner's statement of
17 December. Unknown: model per sentence, any delegated models, model version, prompts, API-key use, terms at each time.
No ownership is claimed. Script row stays on hold.

**Voice plan** (`rights/voice-entitlement-check-20261223.json`). Read 23 December 05:19 UTC: plan `creator`, active. Plan at
each generation date: unknown (no take record states it). Voice and model rows stay on hold: provider terms reading, the
library voice owner's conditions, plan at generation.

## Picture and text changes

- **Picture: none needed for the Blue Marble credit.** The V9 end card (last shot) reads "Maps: NASA Visible Earth and NASA
  Earth Observatory." (frame viewed). Nothing re-rendered.
- **Text done:** the Blue Marble line in description v4 and `disclosure.json`.
- **Text open:** superseded description drafts v1 and v3 lack the new line (and v1 the estimated-cloud line) and are within 7
  characters of the limit, so they were left. `check_package_v3.py` passed before this repair and now fails.

## Tests

`release/tests/test_check_package.py::test_the_real_package_passes` checks the superseded v1 description. It failed before this
repair (1 problem: the estimated-cloud credit) and fails now with 8 (that one and the seven Blue Marble rows). The test was not
edited; it needs the owner of the release lane to point it at v4 or retire v1. The other 389 tests run (release, contract v4
and v5, sound, voice, release origin) passed.

## Independent check of this repair (23 December 2026)

A checker who made none of the changes compared the working tree with the last commit and found it safe to commit: no contract or decision line changed, filled fields match evidence on file, the maker added no PASS, the removed shells equal the earlier commit exactly, and the gate's read-only counts are as stated (all gates HOLD). Three follow-ups it found, not yet done:

1. `check_package_v2`, still named by `package-v8-prepared.json`, went from 3 to 10 problems with the description change. The prepared package record must name the version 4 check before any package relies on it.
2. `rights-evidence-20261223.json` says `assets.json` is unchanged; that sentence is stale after this repair.
3. The sentence "Font file is not distributed" in the superseded shells is no longer true: the six Inter files are now in `rights/fonts/` with the OFL text in `rights/licences/`.

The voice plan stays unknown at generation time: the account was read on 18 and 23 December only.
