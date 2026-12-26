# Re-check of compliance review 5 record findings at 75b20331

Scope: commit `75b20331` on `codex/release-evidence-20261219` against the previous head `9ae8d691`, read through git
objects only, nothing checked out or edited, no evidence collected. One commit, six paths: four records updated, the
self-validation file removed and replaced by `ws-f-self-check-20261219.json`. Not legal advice and not a clearance.

## Findings CR5-05 to CR5-12

| id | result | what closes it, or what remains |
|---|---|---|
| CR5-05 | CLOSED | Music record `verdict` is now `HOLD_OUTPUT_CLEARANCE_AND_MONETISATION; SCOPED_RECORD_CONSISTENCY_AND_TERMS_FINDINGS_ONLY`. Every `PASS_SCOPED...` status is renamed: `SOURCE_BYTES_CONSISTENT_NOT_CLEARANCE`, `TERMS_READ_NO_ADDITIONAL_OUTPUT_RESTRICTION_IDENTIFIED_NOT_CLEARANCE`, `LICENCE_SCOPE_DISTINCTION_RECORDED_NOT_OUTPUT_RIGHTS`, `DUTIES_RECORDED_WITH_SCOPE_LIMITS`, `METADATA_REVIEW_RECORDED_NOT_AUDIO_OR_CLEARANCE`; per stem `CONSISTENT`, `TERMS_READ_SHARED_SCOPED_FINDINGS_NOT_CLEARANCE`, `NO_EXCLUSIVE_CLAIM_RECORDED`. The only remaining "PASS" in the record is the negative phrase "not final commercial PASS" in `concrete_handoff`. |
| CR5-06 | CLOSED | The Meta music-guidelines pin now carries `body_status: NOT_CAPTURED`, `response_hash_scope: HTTP_RESPONSE_ONLY_NOT_VERIFIED_POLICY_BODY` and a limitation that HTTP 200, hash and bytes do not establish policy text; the self-check repeats `NOT_CAPTURED` for it. |
| CR5-07 | CLOSED | New `first_party_bytes.weights_repository_licence_file`: the exact-revision weights LICENSE request returned 404 (15 bytes, hash and the title's fetch record pinned; both reproduce), the weights licence read is the card declaration plus generic Apache text, and sufficiency "is left explicitly to the named non-producer commercial reviewer". `commercial_basis.limit` repeats it and adds `declaration_only_weights_basis: WEIGHTS_LICENSE_HTTP404; CARD_DECLARATION_ONLY; NON_PRODUCER_SUFFICIENCY_REVIEW_HOLD`. |
| CR5-08 | CLOSED | `limits[0]`: "Four named treatments; three accessible and compared as visible extracts; Esri inaccessible and not compared." |
| CR5-09 | CLOSED | Each accessible article now has `extraction_completeness: UNKNOWN`, `comparison_scope: PARTIAL_VISIBLE_EXTRACT_ONLY_NOT_VERIFIED_FULL_ARTICLE`, `full_article_end_marker_verified: false` and a limit that a short run may reflect missing text; Esri has `NO_BODY_CAPTURED_NOT_COMPARED`; a new limits line says these are partial measurements, not a structural originality assessment. This takes the "mark it partial" option; completeness itself is still unestablished, which the record now says. |
| CR5-10 | CLOSED | `completion` is `PARTIAL_FRESH_2_OF_6_REGION_BODIES_CAPTURED; PRIOR_US_BODY_PINS_REFERENCED; NO_LEGAL_CLEARANCE`. US and GB records added, each pinned to the evidence catalogue by blob `dce42339` at `9ae8d691` (blob reproduces, unchanged at `75b20331`): US two prior body pins, not recaptured; GB two empty responses, "Empty-body hashes are not statute text or a PASS". `coverage_counts` names all six regions. |
| CR5-11 | CLOSED | `independent-evidence-validation-20261219.json` is removed and nothing on the branch still cites that name. `ws-f-self-check-20261219.json` (sha256 `cc586bb1...d405`, reproduces) has `status: SELF_CHECK_PENDING_INDEPENDENT_REVIEW`, "this manifest is not that review" and `independent_peer_root_review: PENDING_SEPARATE_RECORD_NOT_PROVIDED_BY_AUTHOR`. It lists the 18 raw-response pins; every one equals a hash in the music, originality or Instagram record, and each is marked not reproducible from the public repository. |
| CR5-12 | CLOSED | The local temporary path is gone from `reused_source_discovery`; no local path appears in any of the five records. |

## Other checks

- **No new overstatement.** No record says or implies a clearance, a rights PASS, worldwide or six-region eligibility, or an independent validation that did not happen. All six regions keep `title_clearance` and `worldwide_social_distribution_clearance` `NOT_ESTABLISHED`; the self-check records `all6_regions_title_and_worldwide_clearance_not_established`.
- **Every earlier HOLD still holds.** Music, all 18 stems: commercial authorization HOLD, third-party risk HOLD, Content ID `checked:false`, `result:null`, `NOT_SCANNED`, YouTube and Instagram monetisation HOLD; third-party and training `HOLD_OUTPUT_RISK_REVIEW`; copyrightability `NOT_ESTABLISHED; NOT_CLAIMED`; Instagram music `HOLD_POLICY_BODY_AND_ACCOUNT_ASSESSMENT`. Originality: both decisions and the whole-record status unchanged HOLD. Regional: IN and SG unchanged HOLD, PH and TH unchanged. Instagram: status unchanged.
- **Hash manifest.** All five files listed in the self-check match on sha256 and byte count at `75b20331` (music `a3fad906...`, Instagram `06abd0e3...`, regional `9a688623...`, originality `b6b9c7bc...`, WS-E index `b8549cfa...` unchanged).
- **Newly introduced items.** No old file name is still cited. Every commit pinned (`9ae8d691`, `97a45654`, `85919cdd`, `182e3d27`) exists. No new local path, personal name or private figure. Two small residues, neither a blocker: the self-check's section of earlier checks still carries the key `PH_TH_statutory_captures_only_IN_SG_HOLD`, explicitly labelled "as recorded, not reperformed", which predates the six-region correction (P3: a reader should take the six-region `coverage_counts` instead); and the regional record's `request_url` still contains the repository owner's account handle as part of the public repository URL, unchanged from the previous head and not introduced here.

## Gate findings not in this delivery

Nothing here touches CR5-01 to CR5-04 or CR5-15 (gate, skill), or CR5-13 (the WS-E Suomi record, whose index is
unchanged). Two facts relevant to them stay as they were: the music record still names the gate's basis token in
`commercial_basis.existing_basis_value`, and the per-stem `monetisation` values are still the word `HOLD`, which the
gate currently accepts as a monetisation note (CR5-02). The rows should keep their current null monetisation fields
until the gate is fixed.
