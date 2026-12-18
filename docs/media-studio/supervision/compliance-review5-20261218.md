# Compliance review 5: WS-F evidence records of 19 December 2026 and the four WS-E records they index

Reviewer: independent adversarial reviewer (did not write the records). Read only; nothing in the repository was
changed, no network call was made beyond reading already-fetched git objects, no paid call. This is not legal advice
and not a clearance of anything.

Reviewed:

- commit `9ae8d691` on `codex/release-evidence-20261219` (base `f3ec59a0`), six files under
  `production/audiovisual/compliance/`;
- on `codex/earth-support-20261217` at `182e3d27`, under `production/audiovisual/earth-stops-second-host/`:
  `primary-science-evidence-20261218.json`, `script-v75-source-binding-20261218.json`,
  `nasa-suomi2012-whole-disc-conditions-20261218.json`, `music-run-provenance-recovered-20261218.json`;
- against `production/audiovisual/earth-stops/rights/assets.json`, the 18 music generation receipts,
  `jobs/music-4285f52d/run-manifest.json` and `build-manifest.json` (the job's exchange file was not opened),
  `docs/media-studio/flagship/earth-stops/script-v7.5.md`, `eav/releasegate.py`, `eav/publication_contract.py` and
  `references/release-compliance.md`.

## Verdict

**ACCEPT AFTER CHANGES**, as evidence attached to rows that stay HOLD. None of the records claims a clearance, a
PASS of a rights decision, worldwide legal clearance, exclusive ownership or human authorship of model output; each
keeps the HOLD it should keep, and the hard facts they rely on reproduce (below). The changes asked of the other
implementer are labelling and completeness fixes (P2/P3). The more serious findings are about the gate, not the
records: if these records were linked carelessly, two layers of the gate would let a row or decision reach PASS on
evidence that itself says HOLD (CR5-01 to CR5-04, root).

## What reproduces

| check | result |
|---|---|
| sha256 and byte counts of the five files listed in `independent-evidence-validation-20261219.json` | all five match |
| blobs, sha256 and bytes of the four WS-E files listed in `ws-e-existing-source-index-20261219.json` | all four match (primary-science `8016d6b1...e136`, blob `4b279960`) |
| script hash `838090f1...6b50` | equals `script-v7.5.md` on the work branch and at the base `f3ec59a0` |
| 77 sentences | 77 tagged sentences in the narration body (HOOK to THE ANSWER); the checker block says the same |
| bound sentences of `script-v75-source-binding` | all four are verbatim in `script-v7.5.md`; reading copy hash `60e0a610...` matches |
| `rights_assets_sha256` `847b2e41...` in the music record | equals `assets.json` at the record's `canonical_head` `97a45654` and at the base; `assets.json` has changed since (now `7d5bdbbd...`) |
| 18 per-stem pins (asset sha256, receipt path and sha256, rights-scope sha256, generation time) | all 18 match the current `assets.json` and receipts |
| run manifest `8531e5ef...`, blob `46890eb4`, COMPLETE, 42 outputs | matches; revision `82cd0d7b...` and the four weight hashes equal every receipt and the record's `runtime` |
| licence pins: model card `b5674b0c...`, Apache text `cfc7749b...` | match the stored files under `rights/licences/` |
| the 6-word run "so what would happen if earth" | comes from the meta sentence "So, what would happen if Earth stopped rotating?" (the title question) |

Not reproducible from the public repository, by design: the article, policy and statute bodies are private and only
their hashes are public, so the run lengths (3/4/6, S43 2), the "18 snapshots rehashed" count and the statute
contents cannot be re-derived here. They are the implementer's measurements, not independently confirmed ones.

## Per record: what it establishes, what it does not

**earth-music-terms-methods-20261219.json.** Establishes: the 18 used stems are bound consistently to one COMPLETE
run, one model revision, four weight hashes and their receipts; the model card at that revision declares Apache-2.0;
the code repository at the run's code commit carries Apache-2.0 text; none of the documents read adds an
output-specific commercial prohibition, and none grants output rights or ownership either; prompts are generic and
instrumental by metadata; YouTube's Content ID reference rules make these stems unsuitable as exclusive references.
Does not establish: anything about the audio itself (no listening, no similarity scan), training-data rights, Content
ID or Checks results, monetisation eligibility of any account or video, Instagram music policy (that capture failed),
or regional scope. It keeps `checked:false`, `result:null`, and HOLD for commercial authorization, third-party risk,
YouTube and Instagram monetisation on all 18 stems. Overstatement risks: the top-level `verdict` string begins
`SCOPED_RECORD_AND_TERMS_METHOD_PASS`, and several statuses are `PASS_SCOPED...` (CR5-05); the Meta music-guidelines
pin carries HTTP 200 and a hash although the record itself says the body was not obtained (CR5-06); the record does
not say that the weights repository has no LICENSE file at the revision, so the weights' licence rests on the card's
declaration only (CR5-07).

**earth-script-originality-comparison-20261219.json.** Establishes: against the visible text of three named articles
(Smithsonian, BBC Science Focus, Live Science) the 77 sentences share no run of 8 words or more, the longest being 3,
4 and 6 words; S43 shares at most 2 words with its three cited NOAA pages, recomputed directly (which correctly
withdraws root's earlier "one added word can only break a run" argument). Does not establish: originality in any
broader sense. The Esri article, the best-known prior treatment of this exact question, returned 403 twice and was
not compared; no video, transcript, on-screen text, description or structure was compared. It keeps
`HOLD_PENDING_INDEPENDENT_CONTEXT_AND_UNINSPECTED_CORPUS` and makes no legal claim. Defects: its `limits` say "Four
named accessible popular treatments" where only three were accessible (CR5-08); the extracted bodies of two articles
are small (392 tokens from a 1.1 MB page) and completeness of extraction is not stated (CR5-09).

**instagram-synthetic-policy-20261219.json.** Establishes: three official Meta bodies (one help page, two newsroom
posts) were captured with raw and body hashes, and their scoped content: realistic AI audio, including AI songs, is
among content that may need a label on Facebook and Instagram, with recommendation limits when a required label is
missing. Does not establish: the Instagram-native help body or the transparency-center body (both inaccessible), any
account control, upload field, selected setting, published label, music-use or monetisation rule, or any copyright
matter. Its status says exactly this. One public-hygiene issue: it names a local temporary host path (CR5-12).

**regional-copyright-captures-20261219.json.** Establishes: an English text of the Philippine IP Code (2015 edition,
via WIPO HTML, plaintext-derived) and the English translation of the Thai Copyright Act published by the Thai IP
department (26 pages, which itself says the translation has no legal force) were captured with hashes; the Indian and
Singapore bodies were not. Every region keeps `title_clearance: NOT_ESTABLISHED` and
`worldwide_social_distribution_clearance: NOT_ESTABLISHED`, and it says the six website countries do not define
worldwide social distribution. Does not establish: any legal position, the authoritative Thai text, currentness of
either statute, or anything for the United States and the United Kingdom, which are active regions but absent from
the record; its completion figure `PARTIAL_2_OF_4` uses four regions as the denominator (CR5-10).

**independent-evidence-validation-20261219.json.** Establishes: a hash manifest of five of the six files, and a
self-check by the same implementer that wrote them. Despite its name and the key `actual_validation`, it is not an
independent validation (CR5-11); it correctly states `actual_media_listening_or_watch: false` and
`copyright_platform_territorial_master_release_acceptance: false`.

**ws-e-existing-source-index-20261219.json.** Establishes: exact pins of the four WS-E files. All four reproduce.

**WS-E files.** `primary-science-evidence`: the S64 denominator (592.22 EJ, 2024 total energy supply) read from the
Energy Institute 2025 report in a copy hosted on its co-author's official domain (the Institute's own host returned
403; byte identity with it is not asserted), with root's recomputation (about 361 million years). Factual evidence
only. `script-v75-source-binding`: binds the four changed or disputed sentences to the v7.5 hash; reproduces.
`nasa-suomi2012-whole-disc-conditions`: an assessment of NASA and NOAA published conditions for the 2012 whole-disc
composite; the media bytes were not downloaded, and its assessment string begins
`SUPPORTS_CONDITIONAL_WORLDWIDE_COMMERCIAL_EDITORIAL_USE` (CR5-13). `music-run-provenance-recovered`: record
consistency of the 18 stems at `85919cdd`; archive membership remains principal-reported; its "generation time
missing" and "version not equal" counts describe the ledger as it was then and are superseded by the current
`assets.json` (times from archive member mtimes, as the new music record correctly qualifies).

## The path into the gate

The probes ran `eav.releasegate.decide(..., write=False)` and `_asset_problems` on scratch copies of the title's
`rights/`, `prove/`, the run manifest and the narration record, with a placeholder master file, never the originals.

| probe | change made in the scratch copy | result |
|---|---|---|
| A | none | verdict HOLD; `music.licence` HOLD, 55 open; a music row holds on commercial use, Content ID and monetisation |
| B | cite the music record as evidence on the three reviews, statuses left HOLD | unchanged: HOLD |
| C | copy the record's per-stem `monetisation` object (`{"youtube":"HOLD","instagram":"HOLD"}`) into each row | the monetisation open item disappears: the gate accepts the word HOLD as a monetisation note (CR5-02) |
| D1 | copy the per-stem `content_id` verbatim | still HOLD (checked false): correct |
| D2 | `checked:true`, the record's own "no database scan" method text, `result:"no_match"` | the Content ID item disappears: any method text is accepted (CR5-03) |
| E | D2 plus `commercial_use:"yes"` with the record's finding pasted as `commercial_use_clause`, no basis, `regions:"all-active"` | the row is PASS in the baseline layer; `music.licence` falls from 55 open items to one: "publication contract missing or malformed" (CR5-04) |
| F | the reviewed open-weight basis with three PASS reviews whose only evidence is the music record (which says HOLD) | row HOLD on: operator not recorded, execution mode not evidenced, `licence` is prose rather than the SPDX id: the open-weight route holds, for structural reasons |
| F2 | F plus operator and execution mode written into the receipts | still HOLD on the SPDX mismatch only; the three PASS reviews citing a HOLD record raised no objection (CR5-01) |
| G | `originality` PASS, by/at set, evidence = the comparison record (which says HOLD) | `_decision` returns PASS with no open items; `script.originality` falls to the one contract item (CR5-01) |
| H | contract layer `scope()`: `WORLDWIDE`, no territories, review PASS citing the music record, worldwide YouTube and Instagram destinations | `regions.eligibility` contribution PASS, no open items (CR5-01) |

Result: no probe reached a PASS verdict. What stopped every attempt was absent evidence of other kinds (no
publication contract, no registered film version with a prove verdict, legal_release HOLD in all six regions,
narration hearing), not anything in these records. But both layers decide PASS from the presence of by, at, an
existing hash-bound evidence file and an empty open list; neither reads what the evidence says. A PASS citing a
record whose own per-row status is HOLD is accepted. So these records, linked as they stand, cannot move a gate by
themselves; a single mislabelled decision citing them can.

## Is n-gram overlap a sound basis?

Only for the narrow statement it measures: "against the visible text extracted from these three named article
bodies (hashes given), none of the 77 narration sentences of the script with hash 838090f1... shares a run of 8 or
more consecutive words; the longest shared runs are 3, 4 and 6 words, the last being the title question; S43 shares
at most 2 words with its three cited NOAA pages." It says nothing about close paraphrase, borrowed structure,
selection and arrangement, or the sequence of ideas, which is where a derivative explainer would resemble a source;
nothing about the uncompared Esri article, video treatments or on-screen text; and the extraction may be partial.
The record already avoids a broader claim. It must not be turned into `copied_content: false`, a
`benchmark_comparison` PASS or an `originality` PASS. A sound next step is a structural comparison (topic order,
the three-case framing, distinctive examples) against the Esri article and the most-viewed video treatments, made by
a non-producer reader, plus an n-gram pass on the Esri body when a host can reach it.

## Linking advice

| record | link to | status after linking | what would let a non-producer reviewer decide |
|---|---|---|---|
| music terms | each music row: evidence of `commercial_authorization`, `third_party_risk`, `exclusive_claims`; `public_domain_status` may become N/A with its reason (no public-domain claim is made) | commercial authorization and third-party risk HOLD (no listening, no similarity evidence, training-data risk unassessed); `commercial_use` stays `unverified`; `content_id` stays `checked:false`; do not copy the per-stem `monetisation` object until CR5-02 is fixed; `exclusive_claims` may be recorded PASS with result `not_claimed` by a named non-producer, since it records only that no exclusive claim is made | system: a full listening review of the 18 used stems by a qualified listener or a capability-validated audio reviewer; a named fingerprint or similarity scan against a stated corpus, recorded as limited; YouTube Checks on the exact master after a private upload, which itself needs the owner's authorisation; per-account monetisation reads, which need the owner's account access. Owner or counsel: whether an Apache-2.0 declaration in a card, with no licence file in the weights repository and no output clause, is a sufficient commercial basis, and whether the residual training-data risk is acceptable |
| script originality | `rights/script-clearance.json` `originality.evidence` (with sha256); replace the open item that says a word can only break a run; move the evidence from v7.4 to v7.5 | HOLD: Esri and video treatments not compared, no structural comparison | system: the Esri body from a reachable host, transcripts of the leading video treatments, a structural comparison by a non-producer reader |
| Instagram policy | the publication contract's policy receipts, Instagram, topic `synthetic` only, with fresh revalidation inside 30 days | `disclosure.attribution` stays HOLD: no account control, no saved payload, no published label; the copyright, ads, audience, originality, distribution and monetisation topics are not covered by it | system: the Instagram-native help body; the account's actual label control and saved setting (needs the owner's account); the music and monetisation bodies |
| regional captures | `legal_release.evidence`; update its open item (PH and TH bodies now captured, IN and SG not; US and GB from the earlier evidence catalogue, GB still without a body) | all six regions HOLD; asset `regions` unchanged | system: IN, SG and GB bodies and currentness checks. Counsel: any legal position in any region; whether the Thai English translation is adequate |
| independent validation | cite only as a hash manifest | not a review | an actual non-producer review |
| WS-E index and files | science files to `factual_verification` evidence (S64, S43); the Suomi conditions to the shot 34 row's scope review evidence; music provenance to the music rows' notes | S64 may move from PARTLY on root's reading of the co-author-hosted full report; the shot 34 scope review stays HOLD until the exact image bytes are hash-bound to the conditions and the R04 movement verdict exists | as stated in each record |

The compliance records live outside the title root; the gate can cite them only as `@repo/` paths once they are on
the work branch, byte for byte.

## Findings

| id | sev | owner | file and field | finding | smallest correction |
|---|---|---|---|---|---|
| CR5-01 | P1 | root | `releasegate._decision`; `publication_contract._Check.decision`, `independent`, `scope` | PASS needs only by, at, an existing hash-bound evidence file and `open:[]`; the content of the evidence is never read. Probes F2, G and H: PASS decisions whose only evidence is a record that says HOLD for the same item are accepted | for evidence records with a known schema (these three at least), refuse a PASS when the cited record's own status for the same asset or decision is HOLD, FAIL or NOT_SCANNED; add a test for each |
| CR5-02 | P1 | root | `releasegate._origin_problems`, monetisation check | any non-empty text counts as a monetisation note; `"HOLD"` and `"unknown"` pass (probe C) | require a value from a closed set (for example `eligible_assessed`, `not_requested`, `not_eligible`), with an evidence reference; anything else holds |
| CR5-03 | P2 | root | `releasegate._origin_problems`, `content_id` | `checked:true` with any method text and `no_match` satisfies the check (probe D2); an offline corpus scan is not a platform Checks result | type the method (`platform_checks` with the exact master and upload identity, or `limited_corpus_scan` with tool, version and corpus) and evidence; treat a limited scan as a risk note, never as `no_match` for the gate |
| CR5-04 | P1 | root | `releasegate._origin_problems`, clause route | with `commercial_use:"yes"` and any non-empty `commercial_use_clause`, the reviewed-basis checks are skipped and the baseline row can PASS (probe E); the clause is not checked against the licence body | require the clause to be a verbatim substring of the hash-bound licence evidence, and require the three rights reviews PASS in the baseline layer for every model-made sound row whatever the route |
| CR5-05 | P2 | other implementer | music record `verdict`, `scoped_licence_dispositions.*.status`, `per_stem[].record_consistency`, `terms_method`, `exclusive_claims.status` | status strings beginning `PASS` (`SCOPED_RECORD_AND_TERMS_METHOD_PASS; ...`, `PASS_SCOPED`) next to rights decisions that are HOLD; a reader or script matching on PASS can take them as clearance | use non-PASS words for scoped findings (for example `CONSISTENT`, `TERMS_READ_NO_EXTRA_RESTRICTION_FOUND`), and put the HOLD first in `verdict` |
| CR5-06 | P2 | other implementer | music record `official_source_pins[id=meta_music_guidelines]` | carries HTTP 200, bytes and sha256 like a captured body, while `instagram_disposition.limitation` says only the word "Facebook" was parsed | add `body_status: NOT_CAPTURED` to that pin, or move it to a failed-attempts list |
| CR5-07 | P2 | other implementer | music record `scoped_licence_dispositions.first_party_bytes`, `commercial_basis` | does not state that the weights repository has no LICENSE file at the revision (HTTP 404 in the title's own fetch record), so the weights' licence rests on the card's `license: apache-2.0` declaration plus the generic Apache text, and the code repository's LICENSE covers the code | state it, and leave the sufficiency of a declaration-only licence to the non-producer commercial reviewer |
| CR5-08 | P3 | other implementer | originality record `popular_treatments.limits[0]` | says "Four named accessible popular treatments"; four were named, three were accessible | "Four named treatments; three accessible and compared; Esri inaccessible" |
| CR5-09 | P2 | other implementer | originality record `records[].body_tokens`, `extraction` | 392 tokens from a 1.1 MB page and 282 from another; completeness of the article extraction is not asserted, so a short run may reflect a partial body | record whether the full article text was present (for example, last paragraph found), or mark the comparison as partial for that source |
| CR5-10 | P2 | other implementer | regional record `completion`, `records` | the six active regions are IN, US, GB, SG, PH and TH; US and GB are absent and the figure `PARTIAL_2_OF_4` hides them | name all six, with US and GB pointing to the earlier catalogue entries (GB without a body), and give the figure out of six |
| CR5-11 | P2 | other implementer | `independent-evidence-validation-20261219.json` (file name, `schema`, `actual_validation`) | a self-check by the records' author is named independent validation; the "18 snapshots" count cannot be reconciled from the public records | rename to a self-check manifest (for example `ws-f-self-check-20261219.json`, status `SELF_CHECK_PENDING_INDEPENDENT_REVIEW`) and list the 18 hashes it means |
| CR5-12 | P3 | other implementer | Instagram record `reused_source_discovery` | names a local temporary host path in a public file | describe it without the path |
| CR5-13 | P2 | other implementer (WS-E) | Suomi conditions record `bounded_territory_assessment.assessment` | the value begins `SUPPORTS_CONDITIONAL_WORLDWIDE_COMMERCIAL_EDITORIAL_USE`; the media bytes were not downloaded, and the scope limit sits in a separate field | prefix it with the condition (for example `CONDITIONS_READ_NO_TERRITORIAL_LIMIT_STATED; NOT_A_CLEARANCE`) and bind the exact image hash before it is cited for a scope review |
| CR5-14 | P2 | root | `rights/script-clearance.json` `originality.open[1]`, `originality.evidence`; `legal_release.open` | the originality item still argues that one added word can only break a run (the new record recomputes it instead) and cites v7.4; the legal-release item says IN, SG, PH and TH sources could not be opened, which is now partly out of date | update both on linking; statuses stay HOLD |
| CR5-15 | P3 | root | `references/release-compliance.md`, rules 4 | the rule lets "a reviewer" record `open_weights_no_extra_output_commercial_restriction_identified` but does not say that a weights repository without its own licence file is a case for the reviewer to decide explicitly | add one sentence naming the declaration-only case |

No P0: nothing in these records, linked as they stand with the statuses they carry, moves any gate or region from
HOLD to PASS. The records hold their HOLDs, separate creative approval from legal clearance, make no exclusive or
human-authorship claim about the music, and keep the six-country website whitelist distinct from worldwide social
distribution.
