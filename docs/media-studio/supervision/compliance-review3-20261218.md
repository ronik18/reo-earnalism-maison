# Third independent adversarial review: release gate implementation `d176d0a3` (compliance)

Written 2026-12-18 around 08:15 UTC. Reviewer: independent, read only. Code under review: commit `d176d0a3`
("Enforce exact-package rights and compliance through the eleven release gates") in a detached read-only worktree,
base `2f53f78d`. Nothing in any repository checkout or worktree was edited, committed or pushed; no network call and no
paid call was made. Every probe ran on synthetic fixtures or on copies in temporary folders. This is not legal advice,
not a release decision and not acceptance of any film.

**Verdict: ACCEPT AFTER CHANGES (for integration).** The structure the first two reviews asked for is now real: one
canonical verifier binds the exact master, the six final package roles, the actual platform payload and the account;
the policy file is pinned to the module's own repository; injected verifiers and caller-supplied PASS dictionaries are
refused; a stale, forged or HOLD decision never verifies; social destinations are treated as worldwide unless a proved,
applied geoblock exists, and rights scope must cover that reach; literary adaptation routes need an exact edition, term
and first-publication evidence; the Earth title's real records still load and give HOLD. No P0 remains. Three P1
findings remain where a material issue the owner named (literary adaptation, cultural review, synthetic-content
disclosure) can reach a verified PASS through a record that the code could cheaply refuse. Fix those three before or
at integration; none needs new architecture.

Open P0: none. Open P1: CR3-01, CR3-02, CR3-03. P2: 8. P3: 5.

## 1. Status of earlier findings

Evidence names: `P..`/`Q..` are probes in `/tmp/claude-0/s/225564268549/scratchpad/compliance-review3/probes/`
(`probes1.py` -> `probes1.out`, `probes2.py` -> `probes2.out`, `earth.py` -> `earth.out`). Line numbers are of the
worktree files `skills/earnalism-audiovisual/software/eav/*.py`.

| Finding | State | Evidence |
|---|---|---|
| CRR-01 obligations mapped to gates that do not read them | PARTLY (mostly closed) | `contract-v1.json` now gives every PC row `gate_input` (gate id, record, field), `hold_if`, `fail_if` and `until_implemented`. Script check: of the literal diagnostic fragments, all but one appear verbatim in `releasegate.py`/`publication_contract.py`; PC-09 `"audience classification not stated"` does not (code says "per-video audience classification and rationale not stated", publication_contract.py:510). Rows that remain partly prose: PC-08 (the record admits "helper checks context decision/evidence wrapper, not the semantic record schema or reviewer qualifications"; see CR3-02), PC-14 (a test receipt, not a gate input), PC-05/PC-06 (the reviewed decision is the only check). The input fields named are really read (verified by reading `_Check.run`, `script`, `inventory`, `destinations`, `payload`, `monitoring`, `policies`). |
| CRR-02 records closed none of the routes | PARTLY (route by route below) | |
| CR-01 manual kit path not bound to the gate | PARTLY | New one door: `social.manual_export` (social.py:240-265), also via `packaging.manual_export` and `promo.manual_export`, calls `releasegate.verify_publication` and refuses otherwise; CLI `release-gate --verify --metadata --account-id --export-package` (releasegate.py:1096-1123) writes a content-addressed package only after verification. P00: shipped fixture exports READY; P07, P08, P09, P10, P19: HOLD, stale, changed metadata, other platform, unreviewed account all refused. Still open: `eav social` (cli.py:13510-13580, integration owner's file, unchanged) still writes descriptions, the YouTube checklist and Instagram/Facebook reel posts with no gate call; only the checklist carries a "DRAFT, no publication clearance" first line (P21: reel post has no banner); the draft description still states "Text: <author>, public domain in our publishing regions." (see CR3-04). The owner's own upload from the export cannot be bound by code; the export gives the hashes to check against. |
| CR-02 policy narrowed by a nearer file; `repo_root` swap | CLOSED (one caveat) | `find_repo_root` ignores its argument and uses `_TRUSTED_REPO = Path(__file__).parents[4]` (releasegate.py:51-75); any other `repo_root` raises Refused (415-416). P01: a one-region policy planted in the title root is ignored (regions stay six; US-only asset HELD in five); `decide(repo_root=title)` refused. The policy's bytes are in `evidence_sha256`, so a change makes a decision stale. Caveat CR3-09: the trusted root is a path computation, so the mirror copy trusts `.agents/contracts/` (Q12). |
| CR-03 disclosure not checked against assets for pictures or music | PARTLY | Music/sound added: FAIL when a model-made music or sound row meets `synthetic_music_or_sound: false` (releasegate.py:535-541). Destination check `ai_disclosure.uses_ai` must equal "any used asset is AI" (FAIL when false, Q06). Picture field and platform label still pass on any truthy value: P03, `synthetic_or_altered_picture: "no"` and `platform_label: "not needed"` give PASS (releasegate.py:529-531). See CR3-05. |
| CR-04 rows bound to no bytes; list not complete | PARTLY | Each used asset in the inventory must be a file whose sha256 equals its ledger row (publication_contract.py:876-878); six package roles must each have a ledger root with the exact final bytes; dependency graph must be closed and acyclic; an independent completeness review distinct from the producer binds the list (847-850). AI rows need a generation block and a receipt whose model, revision and output hash match (934-969). Remaining: whether a row is AI-made, and whether the list is complete (e.g. a score present while `none_used.music` says none, P14), still rests on self-declared fields plus the completeness reviewer; an AI picture recorded `ai_generated: false, origin: human_authored` with no generation block passes (fixture row `video-asset`, P04/P04b). See CR3-06. |
| CR-05 injected verifier | CLOSED | `release_record.build(verify_decision=...)` refuses any caller verifier (release_record.py:68-69). Q01: refused for a HOLD title. |
| CR-06 upload core does not call the gate | CLOSED | `youtube_release._plan` recomputes `publication_binding` through `releasegate.verify_publication` (youtube_release.py:95-137, 314); `execute`, `resume`, `verify` and attachments re-verify and arm `publication_guard`, checked before and after each transport call. Q02: `plan()` directly, with no or a forged publication block, refused. Q03: `execute()` with a back-dated caller clock refused by the real-clock guard, zero inserts. |
| CR-07 `containsSyntheticMedia` not bound to the decision | PARTLY | The payload flag must equal the reviewed `ai_disclosure.selected` (publication_contract.py:560-563), and `selected` must be true when the reviewer records `required: true` (505-506). It is not derived from the decision's own `disclosure.synthetic_voice` or from the assets: P02, a synthetic narrator (`synthetic_voice: true`, voice row `ai_generated: true`) with the review recording `required: false, selected: false` and payload `containsSyntheticMedia: false` gives PASS and exports READY. See CR3-03. |
| CR-08 social visibility not modelled | CLOSED in code (decision record open, CR3-07) | Each destination has `distribution`: WORLDWIDE, or RESTRICTED only with a proved account geoblock capability and an applied restriction bound to the exact film, payload and territories (publication_contract.py:477-494); unknown is treated as worldwide. Every asset's and the script's `rights_scope` must cover the actual scope and platform (231-253). P06: asset rights LIMITED to US with the six website regions all cleared and a worldwide YouTube destination gives HOLD; P06b: same with `basis: licence_limit` gives FAIL. The six-region website check is kept separately (releasegate.py:554-582). |
| CR-09 literary source rights not a gate input | PARTLY | `copyright_basis` adaptation routes require `eav.adaptation-source/1`: exact edition bytes and identity, first publication date and territory, author term basis with facts, translation identity and term when one applies, new-matter and illustrations dispositions, audiovisual basis and a PD review or adaptation grant bound to the exact source record (publication_contract.py:775-833). Q05b: no author term gives HOLD. But a literary title can choose `copyright_basis: original` and skip all of it (Q04). See CR3-01. |
| CR-10 no cultural sensitivity gate | PARTLY | `context.{ethics,privacy,likeness,cultural,religion,geography,child_safety}` decisions feed `prove.verdict` (publication_contract.py:438-440). Each may be N/A with a reason, decided by anyone, for any category (Q04, P15). See CR3-02. |
| CR-11 platform rules have no gate input | PARTLY | Per destination: payload-bound checks for AI disclosure, audience, made-for-kids, age restriction, advertiser suitability, originality, copyright claims and monetisation (admission required when requested, Q08); fresh policy receipts from platform hosts covering six topics (693-731). Q07: child-directed audience with madeForKids false FAILs. Instagram: the payload is a caption only; the AI label choice is reviewed but bound to nothing in the payload or the export (P18: Instagram exports READY). See CR3-08. |
| CR-12 AI music recorded as exclusively owned or human-made | CLOSED | FAIL for model output recorded human-authored, exclusively owned, script-made, or `origin` AI with `ai_generated: false` (releasegate.py:331-340; publication_contract.py:932-938). Exclusive claim must have a supported review or FAILs (905-911). |
| CR-13 clearance `by`/`at` free text, future dates | PARTLY | The five script decisions are re-read by `_Check.decision`: UTC time not in the future, hash-bound evidence, empty open list, bound to script and source record hashes (180-209, 836-840). `by` is still free text and evidence may be any file, including the script (P05) or an approval quote (P17). See CR3-10. |
| CR-14 licence evidence may be any file | PARTLY | Licence evidence must carry an https URL, issuer, version, `full_text_verified: true`, fetch date, and the commercial authorisation must bind them (884-904). These are declarations; the file is any hashed file. P2, no change asked beyond CR3-10. |
| CR-15 narration takes bound to no file | CLOSED | Takes must be files at their recorded hashes (releasegate.py:505-508); final review needs full listen coverage of the package audio, and the audio must be a verified extraction of the master (592-618). |
| CR-16 attribution truth, non-endorsement | PARTLY | NASA rows (agency field or a `*.nasa.gov` source host) need a reviewed non-endorsement line present in the exact final description (401-408); required on-screen credits need an all-required-frames observation in the final review. Q09: `nasa.gov` hosts HOLD without the line. Gaps: credit presence is a substring test (P04b), credit wording is never checked against origin ("Photograph: NASA" on a non-photograph passes if present in the description), NOAA and other agencies have no rule (Q10), and a NASA picture taken from a mirror host with `agency` unset is not caught. See CR3-11. |
| CR-17 `all-active`; single legal PASS covers every region | OPEN (P2) | releasegate.py:571 still accepts `regions: "all-active"`, and `legal_release.regions` is still optional (557-568). Raising RULES makes old decisions stale, but a later policy edit that adds a region is covered silently. Social reach is now judged by `rights_scope`, which reduces the exposure. |
| CR-18 RULES not raised | CLOSED | `RULES = 3` (releasegate.py:31); verify refuses other rules (655-656). |

## 2. New findings

### P1

**CR3-01 (P1) A literary adaptation passes with no source edition or term evidence by declaring its script
`original`.** `_Check.script` only demands the edition, first publication, author term, translation and grant when
`copyright_basis` is one of the adaptation routes (publication_contract.py:775); nothing links the `literature` or
`mythology` editorial category (representation `fictional_adaptation`, `identified_tradition_or_retelling`) to those
routes. Reproduction: Q04 (`probes2.py`): shipped fixture, `categories: ["literature"]`, editorial representation
`fictional_adaptation`, script basis left `original` with its benchmark comparison: verdict PASS, no open item. The
owner named "literary adaptations" first among the review areas. Smallest fix: when `categories` contains
`literature` or `mythology`, or any used asset has kind `book` or `translation`, require `copyright_basis` in
(`public_domain_adaptation`, `licensed_adaptation`, `licensed_translation`) or an explicit `original_fiction` basis whose
independent review (by not equal to producer) records "no pre-existing source text, tale or translation was adapted";
otherwise HOLD on `script.ownership`. Add the negative test.

**CR3-02 (P1) The cultural, religious and child-safety reviews can be waived by the producer for any film.** All seven
`context` topics accept `N/A` with any reason (publication_contract.py:439-440, `na=True`), the decider may be the
producer, and no category triggers a mandatory review, although the contract's own named procedure lists
"literary/folk/mythological/religious representation", "historical class/caste/customs" and "children, injury, death"
as triggers. Reproduction: Q04 and P15: `cultural`, `religion`, `child_safety` (and `ethics`) set
`status: "N/A", reason: "n/a", by: "fixture-producer"` on a `literature` film: PASS. Smallest fix: N/A forbidden for
`cultural` and `religion` when categories include literature, mythology, history or philosophy, and for `child_safety`
when the audience is not `adult` or the film depicts children (a typed flag in the review); `by` of a context PASS must
differ from `producer` (reuse `independent`'s comparison); the review record must carry the fields the named procedure
lists (communities and practices, reviewer competence, findings, disposition) or HOLD.

**CR3-03 (P1) A film with a synthetic narrator can be exported with `containsSyntheticMedia: false`.** The payload
flag follows only the reviewer's `ai_disclosure.required/selected`; the gate's own `disclosure.synthetic_voice` and
the house rule ("Altered or synthetic content: Yes, on every upload", `references/distribution-strategy.md`, repeated
in the kit's checklist) are not enforced. Reproduction: P02 (`probes1.py`): voice row `ai_generated: true`, disclosure
`synthetic_voice: true`, destination `ai_disclosure: {uses_ai: true, required: false, selected: false}`, payload
`containsSyntheticMedia: false`: decision PASS, `verify_publication` ok, `manual_export` READY_FOR_OWNER_RELEASE. This is
the platform-disclosure route the first review called CR-07 and the owner's "truthful representation". Smallest fix: in
`publication_contract.payload` (YouTube) and the export, FAIL when `uses_ai` is true and `selected` is false while the
house rule stands (or, if the owner ever relaxes the rule, only with a recorded owner decision for that film and a
reason that the content is not realistic); and FAIL when the decision's `disclosure.synthetic_voice` or
`synthetic_music_or_sound` is true and the payload flag is false.

### P2

**CR3-04 (P2) Draft texts still carry rights and audience claims with no gate.** `eav social` writes reel posts for
Instagram and Facebook with no DRAFT banner (P21), and every film description it writes says "Text: <author>, public
domain in our publishing regions." and "Visuals: AI-generated illustrations." whatever the records say (cli.py
13537-13541). These are the files the owner would paste. Fix (integration owner's file): a DRAFT first line on every
kit file, no rights wording that is not generated from a current PASS, and the description of the final export taken
from the package's own `description` role.

**CR3-05 (P2) Picture disclosure and platform label are any truthy value.** P03. Fix as CR-03 asked: enumerations
(`none`, `computed_from_data`, `ai_generated`, `altered_photograph`; label `required`/`not_required` with the policy
receipt id), FAIL when a used visual row is AI-made or computed and the picture field says `none`.

**CR3-06 (P2) AI provenance and completeness are still declarations checked only by a reviewer.** An AI picture with
`ai_generated: false, origin: human_authored` and no `generation` block passes (fixture row `video-asset`; P04b); a
score omitted from the ledger with `none_used.music` passes (P14). The inventory and the independent completeness
review are the control. Fix: require a creation receipt (tool, version, upstream hashes) for every `visual`, `image`,
`footage`, `music` and `sound` row whose origin is `human_authored`, and HOLD `music.licence` when the audio role's
mix record lists any stem not in the ledger.

**CR3-07 (P2) Worldwide social reach needs no recorded decision about the policy's excluded territories.** A WORLDWIDE
destination passes when every rights scope is a reviewed `WORLDWIDE` `assessment_coverage` (P05, reviewer "x",
evidence the script itself). The publication policy keeps AE and CN `out_of_scope` and BR, MY, ID deferred (written for
books and the website); no record says whether a public film may be visible there. The owner's 16 December decision
("Full films on YouTube") is the authority to cite. Fix: a per-title, per-destination field citing that owner decision
(quote, date, record by hash) and naming the territories assessed; HOLD without it.

**CR3-08 (P2) Instagram's AI label and music rules are reviewed but bound to nothing.** P18: an Instagram destination
exports READY with a caption-only payload; `ai_disclosure.selected` has no counterpart in the payload or the export.
Fix: the export for Instagram lists the reviewed selections (AI label on, audience, no licensed-music remix) as
explicit owner steps with their payload hash, and `manual_export` refuses `uses_ai: true` with `selected: false`.

**CR3-09 (P2) The trusted repository is a path computation.** `_TRUSTED_REPO = parents[4]` of the module file
(releasegate.py:51-52). From the mirror `.agents/skills/earnalism-audiovisual/software/eav/`, the trusted root becomes
`<repo>/.agents`: the gate refuses (no policy), which is fail-closed, but a file placed at
`<repo>/.agents/contracts/publication-policy.json` becomes the trusted policy for that copy (Q12). Fix: resolve the git
top level (or walk up to the directory that holds both `skills/` and `contracts/`), and record the policy's sha256 in
the decision and compare it with the file at the canonical path.

**CR3-10 (P2) Who decided is unauthenticated, and the owner can stand in for a system check.** Every decision's `by`
is free text; independence is a case-insensitive string comparison with the producer (P16: "fixture-producer (second
hat)" passes); `legal_release`, `ownership`, `originality` and `factual_verification` decided "by the owner" with only
an approval quote as evidence pass (P17), contrary to "Never substitute my approval for checks that the system itself
is capable of performing." Fix: a closed `role` list per decision (independent_reviewer, rights_researcher, editor,
owner), owner role refused for the four check decisions, and a registry of reviewer ids in the canonical repository
that `by` must match.

**CR3-11 (P2) Credit and non-endorsement checks are presence tests.** Credit presence is `line in description`
(substring; P04b passes a credit "Fixture" because the description contains it); credit wording is not derived from the
row's origin; NOAA, ESA and other agencies have no non-endorsement rule (Q10); a NASA image from a non-NASA host with
`agency` unset is not treated as NASA (Q09 look-alike passes, by design of the field). Fix: credit lines generated from
the row (origin, source, transformation), whole-line match, an `agency` field required when `source_url` is a known
mirror of an agency image, and the same non-endorsement rule for every government agency row.

### P3

**CR3-12 (P3)** `release_record.build/plan`, `youtube_release.plan` and `verify_publication/verify_decision` accept a
caller `now`; P13 builds a record and plan for evidence that has expired in real time. The transport's guard uses the
real clock and refuses (Q03), and the manual export takes no `now`, so this is a test seam reachable from production
callers, not a bypass. Fix: accept `now` only from a module-private test hook.

**CR3-13 (P3)** The manual export is a JSON of hashes; nothing re-hashes the files at the owner's upload. Add to the
package the exact `sha256sum` commands (or a `release-gate --check-upload FILE` that compares a file to the package)
for the owner to run immediately before uploading.

**CR3-14 (P3)** PC-09's literal `hold_if` fragment "audience classification not stated" is not a substring of the code's
message; correct the record or the message so a fragment search proves the mapping.

**CR3-15 (P3)** `regions: "all-active"` and the optional `legal_release.regions` (CR-17) remain.

**CR3-16 (P3)** The replaced origin test (below) no longer reads any real record; add a separate test that the live
Earth records load and give HOLD without an exception.

## 3. Test counts

Focused suites as shipped (nine files listed in the brief), venv Python, `-B -p no:cacheprovider`:
**218 passed, 60 subtests passed, 0 failed**, 2 Pillow deprecation warnings, 158.85 s.

`test_release_origin.py::OriginTests::test_the_earth_titles_present_assets_file_still_loads_and_its_visual_rows_are_unchanged`
is now `test_stable_fixture_rows_preserve_legacy_visual_handling_and_require_ai_origin`. The old form read the Earth
title's live `rights/assets.json` and asserted that its non-AI visual rows raise no origin item and that its AI rows
say "origin is not stated". Re-running the old body (probe `oldorigin.py`): it passes on the worktree's own copy of the
record (21 rows) and fails on the canonical working tree's record (22 rows) only because the integration owner has
since added `origin` to `voice-magellan` and `model-elevenlabs-v4`. So the old assertion required a live record to stay
incomplete; replacing it was justified and is not a weakening of the rule (the new test still asserts that a non-AI
row gets no origin item and an AI row needs one). What was lost is the check that the real record loads at all; the
probe `earth.py` covers it here and CR3-16 asks for a permanent test.

Neighbouring suites (integration check): `tests/test_skill_files.py::test_mirror_identical` fails in the worktree
because the mirror is not synced (expected: the integration owner syncs it at merge); 13 other tests in that file pass.
The remaining neighbouring suites that exercise the kit (`test_make_golden`, `test_p5_characterization`,
`test_film_score_cli`, `test_make_review_flow`, `test_evolve`) were started at 07:59Z but ran through the window
(about 08:16Z to 08:21Z) when the container's disk was full, and were stopped by their timeout with no usable result;
they are not counted either way and were not re-run (the coordinator asked not to re-run the golden suite; none of the
findings depends on them). Timing: the focused 218-test run (07:51Z to about 07:54Z), all probes (before 08:10Z) and the
mirror-test run (07:59Z) finished before the disk-full window.

## 4. Integration

- Merge: `git merge-tree --write-tree HEAD d176d0a3` in the canonical checkout (HEAD `dcb581ce`) reports no conflict.
  The canonical branch has not changed any of the 25 files since `2f53f78d`.
- Files outside WS-F's claimed paths that the commit changes: `eav/youtube_release.py` and `tests/test_youtube_release.py`
  (claimed by no workstream, so the integration owner's), `eav/release_record.py` and `tests/test_release_record.py`
  (WS-D, already integrated at 223ec184 and returned to the integration owner), and `tests/test_release_integration.py`.
  WS-F's 04:43Z status records the WS-D verifier boundaries as Codex's work "on its branch", so this is expected work,
  but it is outside the registered claim: the integration owner should record the extension of the claim (or take the
  files as a hand-back) before merging. `eav/cli.py` is untouched, as WS-F requires.
- Mirror: `.agents/skills/earnalism-audiovisual/` is not updated by the commit; the mirror test fails until it is
  synced. After the sync, note CR3-09 (the mirror's trusted root).
- Earth title (copies with a dummy master; `earth.py`, `earth.out`): both the worktree's committed records and the
  canonical working tree's current records load (`assets.json`, `disclosure.json`, `script-clearance.json`,
  `narration-verification.json`; no `publication-contract.json` yet) and give **HOLD** on all eleven gates, every region
  HELD, no exception; the written decision does not verify ("the verdict is HOLD, not PASS"). Main open items:
  unregistered master, publication contract missing, unverified commercial use of several rows, takes not listed by
  sha256, no recorded hearing, the script's open factual, originality and ownership items, the NOAA seal question.

## 5. What I did not check

- The law of any country, any licence, NASA's, NOAA's or any platform's terms, and whether any record's content is
  true. The evidence catalogue's sources were not fetched (no network).
- `eav.prove` internals beyond what the shipped fixture exercises; real film bytes; any real reviewer's competence.
- `revalidate_sources` against live hosts (only its code was read; the shipped tests use an injected fetcher), and
  `record_compliance_event` beyond reading it.
- The full skill test suite, and the five kit suites named in section 3 (no usable result: disk-full window).
- `studio_queue` and any scheduler that might call the upload core; there is still no production transport.
- Concurrency attacks beyond reading the `_Reader` stat/hash re-checks and the guard's checkpoint design.
