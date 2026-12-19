# Independent adversarial review: compliance records on `codex/release-compliance-20261218` (commit 60181e06)

Reviewer: independent reviewer, read only (no repository edit, no network, no test run). Written 2026-12-18T05:19Z.
Reviewed: `production/audiovisual/compliance/README.md`, `contract-v1.json`, `evidence-catalog-20261218.json`,
`retrospective-20261218.json` (the branch adds only these four files on base 5b851d85). Read against: the first review
`docs/media-studio/supervision/compliance-review-20261218.md` (CR-01 to CR-18), WS-F in `WORKSTREAMS.json`, the
working-tree `eav/releasegate.py` (RULES 2), `references/release-compliance.md`, `contracts/publication-policy.json`,
owner sections A (17 Dec), G and H (18 Dec).

**Verdict: ACCEPT AFTER CHANGES (records only).** This is not acceptance of any film, not a release decision and not
legal advice. The evidence catalogue and the retrospectives are careful, well hedged and honest about their gaps (every
title HOLD, "no worldwide clearance", no exclusive-ownership claim, no monetisation promise, social reach treated as
potentially worldwide). The obligation map (`contract-v1.json`) does not yet meet F-1 or F-4: ten of its fifteen
obligations are mapped to gates that never read the input the obligation needs, so the mapping reads as coverage that
does not exist. It must not be cited as closing F-1, F-3 or F-4 until CRR-01 and CRR-02 are fixed.

Counts: P0 2, P1 9, P2 9, P3 5.

## What is good (no finding)

- Every title is HOLD; `is_release_decision: false` at file and title level (retrospective lines 4-5, 10-11).
- No exclusive-copyright claim: `exclusive_ownership_claimed: false`, `whole_master_or_worldwide_clearance: false`
  (both literary titles); `rights_disposition_model` separates commercial authority, infringement, public domain and
  exclusivity (contract lines 269-292).
- Social reach is treated as potentially worldwide: LC-10 (contract 163-175), the control "Website six regions, public
  social delivery without proven geofence => HOLD" (328-331), README line 15, every title's `missing_or_unverified`.
  Catalogue entries 44 (`platform-yt-territory-blocking`: territory blocking only for Content Manager partners) and 47
  (`platform-yt-public-visibility`: unlisted is not geographic confinement) are the right primary pages for this.
- Evidence classes are distinguished (origin body, indexed extract, researcher notes, empty body), and pages whose body
  could not be read are marked HOLD rather than paraphrased (entries 53-55, 57, 58).
- The term arithmetic in `original_text_term_matrix` is consistent with Wilde d. 1900 and Tagore d. 1941 and with
  conservative publication+95 for the US. No territory beyond the six is claimed.
- Hashes of the repository records the retrospective cites match the blobs at its review heads: Selfish Giant
  `source.json` 1678c011…, `plan.json` bfaa3b53…, `prove/contract-v1.json` cb90c653… (at 68a3026f); Thakurda
  `source.json` 16b9e37b…, `plan.json` 192f8797…, `prove/contract-v1.json` 76fc5a4c…; Earth `rights/script-clearance.json`
  05aa7243… (blob f53fa7ce), `rights/assets.json` 6755cd8e… (blob 8a45b3f0), `rights/disclosure.json` f6193528…
  (blob 440050e1), `script-v7.5.md` 838090f1… (all at 9b89ed9e). Only exception: CRR-18.

## Findings

### P0

**CRR-01 (P0) The obligation map names gates that do not check the obligation; ten obligations can be unmet while the
gate returns PASS.** `contract-v1.json` gives each LC row `existing_gates` and a `code_responsibility` written as a
future requirement, with no gate input field, no HOLD/FAIL condition and no rule for what holds until the code exists.
The gate (`releasegate.py` `_compute`, lines 316-488) reads only `prove/`, `rights/script-clearance.json`,
`rights/assets.json`, `voice/narration-verification.json`, `rights/disclosure.json` and the policy whitelist. Therefore:

| LC | Mapped to | What the gate actually reads | Unmet while PASS? |
|---|---|---|---|
| LC-02 complete inventory | assets.rights etc. | self-declared rows; no manifest (CR-04) | yes |
| LC-03 terms revision, generation date, plan entitlement | voice/music/sound/assets | voice rows: no generation date, no plan; music/sound: model, revision, weights, seed, prompt, steps, output only (`GENERATION_KEYS` line 45) | yes (an ElevenLabs Free-period take recorded `commercial_use: yes` passes) |
| LC-04 four dispositions | script.*, assets.rights, regions | `commercial_use` yes/no; `ownership_claim` only for music, sound and ai rows | partly |
| LC-05 benchmark vs production input | script.originality, assets.rights, prove | one originality decision; nothing about references | yes |
| LC-06 editorial category, claim classes | script.facts | one PASS decision | partly (human decision only) |
| LC-07 edition, translation, territory basis | script.facts/ownership, assets.rights, regions | never reads `eav.source-rights/1` or `source.json` (CR-09) | yes |
| LC-08 cultural/personal risk | script.facts, prove.verdict, disclosure.attribution | none reads a review; Thakurda's frozen contract has no such row (CR-10) | yes |
| LC-09 platform rules | prove, script.originality, assets, regions, disclosure | disclosure fields truthy (line 428) | yes |
| LC-10 social reach | regions.eligibility | loop over `active` whitelist only (lines 458-476) | yes |
| LC-12 post-publication | all eleven | nothing | yes (lifecycle, not a gate; needs a named record) |
| LC-15 packaging review (captions, thumbnail, title, description) | prove, narration, script, assets, disclosure | film sha256 only; no packaging hash | yes |

LC-01, LC-11 and LC-14 are partly enforced (staleness, hashes, tests). LC-13 is an action rule, rightly not a gate.
The phrase "Extend the existing eleven release gates only" (contract line 7) also forecloses the `source`,
`representation.review` and per-destination inputs the first review asked for (CR-08 to CR-10, section 5 items 3, 8,
9) without saying which existing gate will read them.
Smallest change: add to every LC row `gate_input` (gate id + record path + field), `hold_if`, `fail_if`, and
`until_implemented: "standing HOLD for every title"` (first review section 5 item 1). For LC-07, LC-08, LC-10 and LC-15
either name a new input of an existing gate (for example `regions.eligibility` reading a `destinations` block) or name
a new gate id; do not leave them mapped to gates that cannot see them.

**CRR-02 (P0) The records close none of the bypasses the first review found; the owner's "verify that no unresolved
material rights or compliance issue can bypass the release gate" is still unanswered.** No LC row covers: CR-01 (the
owner's manual kit path, `eav/social.py`, never calls the gate; checked again: no `releasegate`/`verify_publication` in
`social.py`, `packaging.py`, `promo.py`), CR-02 (policy file nearer the title narrows the whitelist; LC-01 says
"applicable policy revisions" without pinning), CR-05 to CR-07 (injected verifier, `plan()` without the gate,
`containsSyntheticMedia` not derived from the decision), CR-17 (`all-active`). WS-F says Codex implemented verifier
boundaries "on its branch" (status, 04:43Z); they are not on 60181e06. Smallest change: add one obligation "one door"
(every publishing action, manual checklist included, refuses without `verify_decision` ok for the exact bytes, per
destination and per derivative) and one "canonical policy pinned by sha256", each with its gate input, and state in
the README which CR findings remain open and in which commit they are to be closed.

### P1

**CRR-03 (P1) The owner's fifteen obligations are not on record.** README line 3 and contract `authority` (line 6)
say the fifteen LC items are "paraphrases, not verbatim owner quotations" of an "Owner permanent compliance
extension". No such owner text is in `OWNER_AMENDMENTS_20261217.md` or `_20261218.md` (grep "permanent compliance":
only section A's heading and section H's contract name). A reviewer cannot check paraphrase fidelity, and a paraphrase
can narrow an obligation silently. The authority line also says "mapped by Root Integration", while WS-F names Codex as
writer. Smallest change: save the owner's message word for word (house pattern: a section of the amendments file),
bind each LC to its sentence(s), and state who mapped it.

**CRR-04 (P1) A legal reading of Anthropic's terms is filed as a verified fact, and against the contract's own LC-03.**
Retrospective `earth-stops.verified_subfacts[0]`: "Both current Anthropic consumer and API terms support compliant
ordinary output reuse; mode ambiguity alone need not block the script." README line 13: "Ordinary Anthropic
consumer/API output-use rights converge under their actual conditions, so mode alone needs no new owner attestation."
The supporting paraphrase (entry 1) rests partly on silence ("Ordinary consumer use is not stated to be non-commercial
only"), and the snapshots are of 18 December, whereas LC-03 requires the "provider terms revision" at generation date.
Smallest change: move it to an `assessment` field with a named reviewer, state the generation dates of the script and
which terms revision applied then, and keep it out of `verified_subfacts`.

**CRR-05 (P1) Author identity and death year, the facts every life-plus term rests on, are not stated or linked.**
The term matrix gives end dates only. Neither 1900 nor 1941 appears in any record (grep). The entries that would
support them, `literary-followup-wilde-death-archives` (UK National Archives) and `literary-followup-tagore-nobel-facts`,
have empty `short_paraphrase` and are absent from both titles' `evidence_ids`. Thakurda's authorship rests on the
Wikisource page title and a Commons file name (`গল্প-দশক_-_রবীন্দ্রনাথ_ঠাকুর.pdf`), community metadata, and the
title-page summary (`exact_original_edition`) lists city, printer and publisher but not the author; "catalogued as 1895"
names no catalogue. Smallest change: per title, fields `author`, `author_death_year`, `first_publication` (date, place,
periodical or book), each with an evidence id whose paraphrase quotes the line relied on; link the two death entries.

**CRR-06 (P1) The publication evidence of the catalogue is private, but the gate verifies evidence by a file on disk;
the integration path is undefined and invites CR-14 again.** All 68 entries are `PRIVATE_RESEARCH_SNAPSHOT_NOT_FOR_GIT`,
and the four research receipts are private. The gate's `licence_evidence` must be `{path, sha256}` of a file under the
title root or `@repo/` (`_asset_problems` lines 160-164). Either the gate HOLDs in every checkout without the private
store, or rows will point at the sanitised catalogue JSON, an internal note, which is exactly CR-14. Smallest change:
name the private evidence store and its path convention, and define that `licence_evidence` points at the snapshot
there with the catalogue's `snapshot_sha256`; the catalogue itself must never be accepted as licence evidence.

**CRR-07 (P1) No source for NASA usage terms or non-endorsement, and no obligation about it.** Owner section A: "Do
not ... misrepresent AI-generated imagery as NASA imagery, imply NASA endorsement". The word NASA occurs in none of the
four files; the owner-named page (nasa.gov brand center, images and media) is not in the catalogue; CR-16 (credit
truth, non-endorsement line) is not mapped. LC-06 covers fiction-as-fact only. Smallest change: an obligation for
agency/institution attribution and non-endorsement, mapped to `disclosure.attribution` with a required non-endorsement
line and credit wording derived from the row's origin; a catalogue entry for NASA's media usage page.

**CRR-08 (P1) No model licence evidence for the AI pictures and video of the two literary titles.** The catalogue has
only Anthropic (3) and ElevenLabs (11) provider entries. The Thakurda decisions log names qwen-image-edit-2511,
qwen-image, flux.1-schnell, wan2.2-ti2v-5b, sdxl and runway (grep of `thakurda/decisions.jsonl`). F-2 asks for
"provider and model licence, generation record, disclosure" for AI-generated assets. Smallest change: catalogue entries
for each model's licence as published by its rights holder (model card / licence file at a pinned revision) and for
Runway's terms, or a pointer by hash to `references/model-licences.md` rows that already hold them.

**CRR-09 (P1) Cultural sensitivity is a statement, not a procedure.** LC-08 names "a named domain/ethical reviewer"
but no role, no standing criterion, no record schema or path, no trigger list, and maps to three gates that read no
review (CRR-01). The retrospective only identifies topics (Selfish Giant: "Children, nail-wound imagery, religious
ending and death"); Thakurda has no sensitivity item at all although it depicts a Bengali zamindar family and period
social customs. The catalogue holds no evidence for this area. Smallest change: a `representation-review` record per
candidate (communities and practices depicted, reviewer and why qualified, findings, disposition, candidate hash),
mandatory for literary, folk, mythology and religious content, read by a named gate input.

**CRR-10 (P1) The made-for-kids rule the records cite conflicts with code and skill text they do not flag.** LC-09 says
correctly "not-made-for-kids is not an 18+ restriction" and entry 39 says each video is classified by its intended and
actual audience. But `eav/social.py` line 31 writes "Audience: **No, it's not made for kids** (adults-only house
policy)", `references/distribution-strategy.md` line 61 says "Audience is always ... not made for kids", the hard gate
`audience_fit.adults_only_upload` (`references/viewer-experience.md` line 179) requires it, and
`youtube_release.py` line 193 refuses anything but `selfDeclaredMadeForKids: False`. For an animated fairy tale about
children (The Selfish Giant) the classification is a real per-video question, not a house policy. Smallest change: an
LC-09 record field `audience_classification` per video with rationale against the platform factors, and a finding to
the integration owner to remove the "always" wording and the forced `False` (they are the integration owner's files).

**CRR-11 (P1) Social reach has no decision record.** The records correctly say reach is potentially worldwide and that
ordinary channels cannot geo-block (entry 44), but give the owner only "chooses any necessary concrete restricted
distribution" (LC-10). If no containment exists the real choice is to accept worldwide visibility for each layer or not
to publish; and the policy's `rule` denies `out_of_scope` (AE, CN) and pending jurisdictions (written for books). No
record says whether that rule applies to a public social film. The term matrix covers six territories only.
Smallest change: a per-title, per-destination `social_reach` record (destination, visibility, containment verified or
none, layers assessed beyond the six and how, the owner's decision on worldwide visibility with quote and date), and
`regions.eligibility` HOLD for a social destination without it.

### P2

**CRR-12 (P2) Evidence entries whose status overstates the source type.** Entry 48 `platform-meta-ai-labels`
(about.fb.com newsroom post of 2024, said to carry a "2 December 2026 update") and entry 56
`platform-meta-monetization-lesson` (a Meta business learning lesson) are `ORIGIN_POLICY_TEXT_VERIFIED`; they are an
announcement and a training page, not the policy text. Entry 68 is the Energy Institute report from KPMG's host, not
the publisher's own page. Entries 49-52 and 59 carry substantive paraphrases ("Official rendered Help text excludes …")
under `HOLD_ORIGIN_BODY_UNAVAILABLE`, sourced from indexed extracts 61-67 that are "may be cached". Fix: a status for
"platform announcement/training page", and each HOLD paraphrase names the extract id it rests on.

**CRR-13 (P2) 21 of 68 entries have an empty `short_paraphrase`,** including every statute and literary source the
term matrix relies on (entries 15-35: PG902, India chapters III and V, US title 17 chapters 1 and 3, Circular 38B, PH IP
Code, TH Act 2025, Wilde death, Tagore Nobel). It is impossible to check whether a source supports the claim more
weakly than the record states. Fix: quote or paraphrase the provision relied on per entry.

**CRR-14 (P2) GB and SG term rows rest on researcher notes, not on the law's text.** Entries 24 and 30 (UK s.12) are
0-byte bodies (sha256 e3b0c442…, the empty string); 25 and 31 (SG) have no hash and no time; the only support is
entry 36, a 1,356-byte researcher note (`OFFICIAL_TEXT_READ_RESEARCH_NOTES_NOT_RAW_ORIGIN`), whose SG URL
(`ProvIds=P13-`) differs from entry 25 (`ProvIds=pr114-`). The matrix still labels GB and SG
`PASS_ORIGINAL_TEXT_ECONOMIC_TERM_EXPIRED_ONLY` in the same words as the four territories with origin bodies. Fix: mark
the basis class per row (origin text / notes) and keep GB and SG at an assessment status until the text is on file.

**CRR-15 (P2) Catalogue integrity defects.** Duplicate id `literary-followup-gb-cdpa-section12` (entries 24 and 30), so
an evidence reference by id is ambiguous. Entries 25, 27 and 31 have `snapshot_at_utc: null` and `snapshot_sha256:
null` but `timestamp_kind: "recorded_request_or_capture_utc"`. Fix: unique ids; a `none` timestamp kind.

**CRR-16 (P2) Vocabulary that does not match the gate.** The contract's `commercial_use_authority` is
`permitted/forbidden/unverified`; the gate accepts only `"yes"`/`"no"` (lines 153-157). The matrix status words begin
with `PASS_`, the gate's own PASS word, and are territory-scoped; copied into `legal_release.regions` by hand they
would read as a whole-film legal PASS. Fix: one enumeration shared with the gate; matrix statuses that do not start
with PASS (for example `TERM_EXPIRED_ORIGINAL_TEXT`).

**CRR-17 (P2) Moral rights and "faithful adaptation" claims are excluded from scope with no obligation behind them.**
Every matrix row says "not ... moral-rights", and no LC row, record or evidence entry covers integrity or attribution
rights of the authors, nor wording that calls the films faithful or complete adaptations of abridged texts (32 retained
paragraphs for The Selfish Giant). The fetched Indian chapters are III and V; the author's special rights provision is
not among them. Not a legal conclusion: the records should say who decides this and on what evidence. Fix: an LC-07
sub-item "attribution and integrity of the source author; marketing wording about fidelity", with a named decision.

**CRR-18 (P2) A record checkable from the cited commit is wrong.** Earth `record_bindings` marks
`prove/contract-v1.json` `OBSERVED_LOCAL_ABSENT_CANONICAL_NOT_CHECKED`, but it is tracked at the retrospective's own
`review_head` 9b89ed9e (blob 49fd68e5, sha256 31f3ef14…). `contract-v3.json` is genuinely absent from git (it is
untracked in the integration working tree). Fix: check `git ls-tree` at the review head before writing "absent".

**CRR-19 (P2) Undetermined AI exclusivity needs an explicit consequence for credits and Content ID.** The contract
lets exclusivity stay `undetermined` without blocking (line 291, control 317-318), which is right, but does not say
that it then forbids "© Earnalism, all rights reserved" style credits, Content ID reference registration, and claims
against others (LC-13 covers disputes only). Fix: one sentence in LC-04/LC-13 with a check on description credits.

**CRR-20 (P2) Implementation ownership contradicts WS-F.** The contract says "Root Integration implements only after
the shared-file ownership claim" (line 22) and `implementation_status` "Root owns implementation"; WS-F (status
04:24Z and 04:43Z) grants Codex, in principle, `releasegate.py`, its tests, `publication_contract.py`, the
release-compliance reference and the social/packaging/promo boundary. One writer per file set needs one statement.
Fix: align with WS-F.

### P3

**CRR-21 (P3)** `LC-01`…`LC-07` already name Codex's literary-contract findings in `supervision/CODEX_FINDINGS.md`
lines 706-712 (a different meaning). Use another prefix (for example `PC-`).

**CRR-22 (P3)** Earth `LC-07` is `NOT_APPLICABLE_TO_BOOK_TRANSLATION_LAYER` by self-assignment with no decider; the film
quotes and cites researchers (passage 8). The redirect to LC-02/06 is right; name who decided the N/A.

**CRR-23 (P3)** Source-layer added matter is not treated: PG902 carries Project Gutenberg's licence and trademark
header; the Wikisource transcription and the Commons scan are community copies whose own terms and scan provenance are
not recorded; entry 23 is a 1920 px thumbnail with tracking parameters, not the scan file. Record the pinned file used,
that PG/Wikisource branding is not used, and the scan's origin.

**CRR-24 (P3)** The control "Valid library voice permission => do not invent an additional voice-actor permission"
(contract 325-326) relies on the sharer's warranty (entry 6). Fine as policy; record per voice the library listing
and terms at generation date, since sharing can be withdrawn for future use.

**CRR-25 (P3)** Platform rules missing from the catalogue: YouTube Community Guidelines (spam, deceptive practices and
misleading metadata or thumbnails; misinformation, relevant to a science film), YouTube Terms of Service, Shorts
remix defaults (licensed music in remixable Shorts), and paid-promotion/branded-content rules if a film ever carries
third-party sponsorship. Self-promotion of Earnalism's own site does not need a paid-promotion flag; say so in LC-09.

## First-review findings: how the records respond

| CR | Response in the records |
|---|---|
| CR-01 one door | ignored (CRR-02) |
| CR-02 policy pinning | ignored (CRR-02) |
| CR-03 disclosure enumerations | partly (synthetic disclosure named in LC-09; picture field still any truthy value, gate line 428) |
| CR-04 byte binding, completeness | answered in prose (LC-02, LC-11); no manifest or field named |
| CR-05 to CR-07 release path | ignored (CRR-02) |
| CR-08 social visibility | answered in principle (LC-10, control); no gate input (CRR-11) |
| CR-09 literary source | partly (edition, term matrix); no death years, no gate input (CRR-01, CRR-05) |
| CR-10 cultural review | contradicted in effect: mapped to gates that do not read it (CRR-09) |
| CR-11 platform rules | partly (good YouTube evidence; Instagram mostly HOLD, acknowledged) |
| CR-12 AI music ownership | consistent with the integration owner's RULES 2 change |
| CR-13 by/at free text | partly ("named reviewer records who, when"); no closed role list or time check |
| CR-14 licence evidence | direction answered for policy pages; integration path undefined (CRR-06) |
| CR-15 narration takes | ignored |
| CR-16 credit truth, non-endorsement | ignored (CRR-07) |
| CR-17 `all-active` | ignored |
| CR-18 RULES | not mentioned; integrating any new check needs RULES 3 |

## Not checked

- Any live page: no network. Whether the 68 public URLs say what the paraphrases say, and whether any page changed.
- The private snapshots and the four private research receipts: not in the branch, so no hash could be recomputed;
  only their internal consistency (bytes, hash format, empty-body hash) was checked.
- The truth of the edition claims (1910 seventh impression; Galpa-Dashak 1302 B.S.; the 32-paragraph match).
- The law of any territory: the term arithmetic was checked only for internal consistency with the death and
  publication years stated above; no legal conclusion is given here.
- Codex's code on other branches (verifier boundaries reported in WS-F) and the integration owner's uncommitted gate
  changes beyond reading `releasegate.py` as it stands in the working tree.
- Media bytes of any title.
