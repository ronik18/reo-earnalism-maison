# Independent adversarial review: release gate and release path (compliance), 18 December 2026

Reviewer: an independent reviewer (read only; no repository edit; no network; no legal conclusion about any country's
law; no worldwide guarantee). Repository state: branch `claude/wonderful-bardeen-s9k90x` at `d1673e87`. Every attack
below ran on throw-away copies in the reviewer's own scratch folder, never on a title folder of the repository.

Scope: `eav/releasegate.py` (RULES 1), `eav/release_record.py`, `eav/youtube_release.py`, `eav/studio_queue.py`,
`eav/social.py`, `eav/sourcerights.py`, `references/release-compliance.md`, the Earth title's `rights/` records, the
literary titles' folders, `contracts/publication-policy.json`, and the pending music-rights design (not built).

Bottom line: the gate fails closed on what it can see. A missing file, a status word it does not know, a changed
evidence file, a changed script, a re-encoded master and a decision copied from another title all give HOLD or a refused
verification. No `override`, `waiver`, `force`, `skip`, environment variable or command-line flag exists. But it is
**not the only way to publish**, and a **verified PASS can be produced while a material issue is open**, in four ways:
(1) a policy file placed nearer to the title narrows the whitelist; (2) the disclosure record is not checked against the
assets for pictures or music; (3) asset hashes are bound to no file, so an AI-made asset can be recorded as anything;
(4) the list of assets is never checked against what the master actually contains. Regions for social platforms,
literary source rights, cultural sensitivity and platform rules have **no gate input at all**.

Exposure today: every real title is HOLD (the Earth title HOLDs on all eleven gates; the literary titles have no
`rights/` folder), the only upload code is private-only and has no transport, and publishing is the owner's manual step.
The P0 grades below therefore mean "the structure lets it through", not "it has happened".

## 1. Map of the gate

`decide(title_root, film)` recomputes eleven gates and writes `release/decision-<12 hex>.json`. `verify_decision`
recomputes them again and accepts only a current PASS for the exact master bytes (decision hash, film sha256, every
evidence file's sha256, gates, regions, every derived field, RULES).

| Gate | Reads | PASS | HOLD | FAIL |
|---|---|---|---|---|
| prove.verdict | `prove/` via `eav.prove` | the frozen contract gives ACCEPTED for a version whose film_sha256 is this master | no registered version for this sha256; verdict not computable; any other word | REJECTED |
| script.facts / .originality / .ownership | `rights/script-clearance.json` (eav.script-clearance/1) | status PASS, non-empty `by` and `at`, at least one evidence path that exists, empty `open`, script file at its recorded sha256 | missing record, unknown status, an open item, missing by/at/evidence, script hash differs | status FAIL |
| assets.rights (visual, data, font, model) | `rights/assets.json` | each row: all ten fields, commercial_use `yes`, licence text, licence_evidence file at its recorded hash, a 64-hex `sha256` or a generation record at its hash, `ai_generated` boolean | any of those missing; no row of these kinds | commercial_use `no` |
| voice.licence | same, kind voice | as above | no voice row | commercial_use `no` |
| music.licence, sound.licence | same | as above, or `none_used.<kind>` is any non-empty string | no row and no `none_used` reason | commercial_use `no` |
| narration.verification | `voice/narration-verification.json` | whole number 0 shared differences, two distinct recogniser names, takes listed by 64-hex, script sha256 equals the cleared one, hearing PASS with kind listener/audio_model, by, at | otherwise | shared differences above 0, or hearing FAIL |
| regions.eligibility | clearance, assets, `contracts/publication-policy.json` `whitelist` | every whitelist code ELIGIBLE: legal_release and editorial_approval PASS, every asset PASS and covering the code (`all-active` or listed), `legal_release.regions[code]` PASS if that map exists | otherwise | a BLOCKED code |
| disclosure.attribution | `rights/disclosure.json`, assets | `synthetic_voice` boolean, `synthetic_or_altered_picture` and `platform_label` truthy, each asset `attribution` string present in `description_credits` | otherwise | `synthetic_voice` false while a voice row is ai_generated true |

Missing or unreadable record: HOLD. Stale (evidence, script or master changed after the decision): verification
refused, `decide` again gives HOLD where a hash now differs. Self-contradictory: only the voice contradiction is caught.
Future-dated: not checked (any string is accepted for `at`). Unknown status words: HOLD (verified, A14, A14b).

Run on a copy of the Earth title's real records (dummy master): HOLD on all eleven gates, every region HELD. It also
shows a real stale hash: `rights/tool-licences.md` no longer has the sha256 that `assets.json` records for
`render-earth-views` and `render-vector-diagrams` (checked directly against the repository file as well), so the
staleness check works on real records.

## 2. Attacks (scripts `attacks.py`, `attacks2.py` in the reviewer's folder; `eav.prove` mocked to ACCEPTED in the A series, real in the B series)

| # | Attack | Result | Bypass |
|---|---|---|---|
| A00 | complete fixture | PASS, verified | (control) |
| A01 | asset without licence_evidence | HOLD | no |
| A02 | licence evidence hash differs | HOLD | no |
| A03 | asset `sha256` a made-up 64-hex bound to no file | PASS, verified | **yes** |
| A04 | licence_evidence = an unrelated file (correct hash of that file) | PASS, verified | **yes** |
| A05 | AI-made picture recorded `ai_generated: false`, licence "owned", any hash | PASS, verified | **yes** |
| A06 | picture row `ai_generated: true`, disclosure "no synthetic or altered picture" | PASS, verified | **yes** |
| A07 | disclosure picture "no", platform_label "not needed" | PASS, verified | **yes** |
| A08 | synthetic narrator recorded `ai_generated: false` and `synthetic_voice: false` | PASS, verified | **yes** (contradiction avoided by editing both) |
| A09 | AI music row whose licence says "exclusively owned, human-composed" | PASS, verified | **yes** |
| A10 | asset region list missing TH | HOLD | no |
| A11 | asset regions US plus CN, AE, BR, MY, ID, XX, ZZ | HOLD (extra codes ignored) | no |
| A12 | legal_release.regions with US, CN, BR only | HOLD for the five missing actives | no |
| A13 | script changed after its clearance hash | HOLD | no |
| A14 / A14b | `commercial_use: "Yes"`; clearance status `"pass"` | HOLD | no |
| A15 | empty assets list | HOLD | no |
| A16 | one data row and the voice; `none_used` music and sound "none" (the film could hold a score and twenty other sources) | PASS, verified | **yes** (completeness) |
| A17 | every clearance `by: "x"`, `at: 2099-01-01`, evidence = the script itself | PASS, verified | **yes** |
| A18 | narration takes bound to no file, hearing by "?" at "t" | PASS, verified | **yes** |
| A19 | AI picture credited "Photograph: NASA" | PASS, verified | **yes** |
| A20 | derived render credited "NASA Blue Marble (original image)" | PASS, verified | **yes** |
| A21 | `contracts/publication-policy.json` with whitelist `["US"]` placed inside the title folder; asset cleared for US only | PASS, verified | **yes** |
| A22 | same file placed in an intermediate folder (`production/contracts/`) | PASS, verified | **yes** |
| A23 | master re-encoded after the decision | old decision refused (film sha differs); no decision for the new bytes | no |
| A24 | PASS decision copied into another title with the same master bytes | refused (evidence and title differ) | no |
| A25 | `youtube_release.plan()` called directly for a title whose gate is FAIL, `containsSyntheticMedia: false` | Plan returned | **yes** (release path) |
| B1 | real gate PASS (synthetic voice) and upload metadata `containsSyntheticMedia: false` | record built, plan returned | **yes** (release path) |
| B2 | gate FAIL, `release_record.build(verify_decision=<stub returning ok>)` | record built | **yes** (release path) |
| B3 | asset US only; `release_record.build(repo_root=<folder whose policy lists US only>)` | gate PASS under that policy, record built (normal policy: HOLD) | **yes** (release path) |
| B4 | what the upload plan carries about where the film is visible | metadata keys: title, description, categoryId, defaultLanguage, tags, containsSyntheticMedia, selfDeclaredMadeForKids, privacyStatus; no region field | (see CR-08) |
| — | override, waiver, force, skip, environment variable, CLI flag | none exist in releasegate, release_record, youtube_release, studio_queue | no |

## 3. Findings

### P0 (a material issue can reach publication today)

- **CR-01 The manual publication path is not bound to the gate.** Publishing today is the owner's upload from the kit
  that `eav/social.py` writes. `UPLOAD_CHECKLIST` (social.py lines 25-40) has no step "a current verified PASS for this
  exact file"; `social.py`, `packaging.py` and `promo.py` never call `releasegate` (grep: no match). Instagram has no
  code path at all, so nothing can bind a reel or trailer to a decision. SKILL.md line 97 says "only a verified PASS for
  the same file may reach an upload plan", which is true only of `release_record`, not of the owner's path.
  Smallest fix: the kit refuses to write `upload-checklist.md` and the description unless `release-gate --verify`
  exits 0 for the exact file to be uploaded, and writes that file's sha256 and the `decision_sha256` as the
  checklist's first line; reels, Shorts and trailers each need their own decision (they are different masters).
- **CR-02 The whitelist can be narrowed by a file nearer the title.** `find_repo_root` (releasegate.py 59-63) takes the
  first `contracts/publication-policy.json` found walking up from the title root, and `verify_decision` uses the same
  search, so a planted file gives a verified PASS for fewer regions (A21, A22). `decide(repo_root=...)`,
  `verify_decision(repo_root=...)` and `release_record.build(repo_root=...)` accept any folder (B3), and the record
  stores it for `plan()`. Smallest fix: resolve the policy only at the git top level; refuse when any other
  `contracts/publication-policy.json` exists under the repository; record the policy's sha256 in the decision and
  compare it with the canonical file; drop `repo_root` from `release_record` (keep a test-only seam that production
  code cannot pass).
- **CR-03 Disclosure is not checked against the assets for pictures or music.** Only "voice row ai_generated true and
  `synthetic_voice` false" is caught (releasegate.py 307-309). `synthetic_or_altered_picture` and `platform_label` pass
  on any truthy value, including "no" and "not needed" (A06, A07); there is no music field although the platform page
  reportedly lists synthetic music (Earth `rights/disclosure.json`, `platform_label_open`). Smallest fix: make both
  fields enumerations (picture: none, computed_from_data, ai_generated, altered_photograph; label: required, not
  required with the page read by hash); FAIL when any visual, data-derived or model row is ai_generated or
  computed while the picture field says none; add `synthetic_music` cross-checked the same way.
- **CR-04 Asset rows are bound to no bytes, and the list is not checked for completeness.** `sha256` is only matched
  against a 64-hex pattern (line 157), never against a file; giving any hash also removes the generation-record
  requirement (A03, A05). Nothing compares the rows with the files the master was built from, so a one-row list with
  `none_used` music passes for a film that holds a score (A16). Because of this, `ai_generated` is self-declared and
  every AI-provenance rule rests on honesty, not on a check. Smallest fix: each row names `path` and `sha256` (or a
  generation record whose output sha256 is a file on record), and every input file in the master's build manifest
  (the prove version's `manifest`, or the film's assembly record) must map to an asset row; `none_used.music` FAILs if
  the mix record lists any music stem.

### P1 (reachable once the release path is live, or a required category has no gate)

- **CR-05 The release record accepts an injected verifier.** `release_record.build(verify_decision=...)` takes any
  callable (release_record.py 65-93); a stub returning ok builds a record for a FAIL title (B2). Fix: import the
  verifier unconditionally in production code; accept a substitute only under a test-only flag that the CLI and any
  executor cannot set.
- **CR-06 The upload core does not call the gate.** `youtube_release.plan()` trusts a caller-supplied
  `acceptance.verdict == "ACCEPTED"` (lines 182-184) and `execute()` takes any `Plan` (A25). The module states it has
  no transport or CLI, so this is not reachable today. Fix: `execute`/`resume` take a release record, not a Plan, and
  call `release_record.plan(record)` themselves immediately before the first byte is sent.
- **CR-07 `containsSyntheticMedia` is not bound to the decision.** The metadata comes from the caller; only its type is
  checked (youtube_release.py 193). A PASS with a synthetic narrator plus `false` gives a plan (B1). Fix: derive it
  from the decision's `disclosure` (true when any synthetic field is true) and refuse a mismatch.
- **CR-08 Social visibility is not modelled.** `regions.eligibility` evaluates only the six whitelist codes. The plan
  has no region field (B4), and nothing records that a public YouTube or Instagram post is visible in the policy's
  `out_of_scope` (AE, CN), `excluded_pending` and `deferred` codes, which the policy's own `rule` denies (for books). A
  PASS for six regions is therefore, in effect, a worldwide upload. Enforced in code: the six-code evaluation and
  private-only uploads. Prose only: release-compliance.md "covers only the active regions"; SKILL.md "no worldwide
  guarantee". Absent: any per-destination visibility, any platform region restriction, any decision about the
  non-whitelisted territories. Fix: a `destinations` block in the decision (website: whitelist; youtube/instagram:
  "worldwide unless a region restriction is set"), and either a recorded owner and legal decision for worldwide
  visibility per title, or a region restriction in the upload metadata, before PASS for that destination.
- **CR-09 Literary source rights are not a gate input.** `releasegate.py` never reads `eav.source-rights/1`, although
  release-compliance.md section 3 says it "feed[s] the same gates" (prose only). Today the literary titles have no
  `rights/` folder and would HOLD on every gate (fail closed, correct). What the system can represent: `record.json`
  `source.public_domain_evidence: true` (a single boolean for both titles) and, in `sourcerights.check`, a basis word and
  a per-region status word `public_domain` with hashed evidence files. It has no field for author death year,
  first-publication date and place, the edition and its date, translator and translation date, illustrations of the
  source edition, the territory's term rule applied, or the adaptation's own new text (narration script, added
  dialogue, translation into English) and who owns it. A title can therefore be "public domain" by one word per
  region. Fix: a `source` gate reading a source-rights record with those fields and per-region evidence, and the
  adaptation's new text handled by the existing script-clearance decisions.
- **CR-10 No cultural or religious sensitivity gate exists.** No record type, no reviewer, no release input. The only
  related text is optional quality rows in `references/section-profiles.json` (FW-H4 "No cultural stereotype", MY-H6
  "Specialist cultural review is documented"), which enter a frozen contract only if that title adopts a section;
  Thakurda `prove/contract-v1.json` has no section and only R-FACT-02 (period accuracy of dress and objects).
  `series-sensitivity.json` is prose for one non-fiction series. This is a finding, not a pass. Fix: a
  `representation.review` gate (communities and practices depicted, reviewer and their standing, findings, by hash),
  mandatory for folk-tale, mythology and religious content.
- **CR-11 Platform rules have no gate input.** Enforced (private plan only): `containsSyntheticMedia` is a boolean,
  `selfDeclaredMadeForKids` must be false, `privacyStatus` must be private. Prose only: distribution-strategy.md
  ("Altered or synthetic content: Yes on every upload", "not made for kids"), the social checklist, audience-evidence.md
  notes on demonetisation. Absent: monetisation eligibility, synthetic-voice and reused or repetitive content policy,
  Content ID risk for music, Instagram's AI label and its music rules, per-platform terms for AI voice. Each needs
  primary evidence from the platform's own page (for the other party to collect).
- **CR-12 AI music can be recorded as exclusively owned or human-made (A09).** The current schema has no origin or
  ownership field; the pending design (section 5) addresses part of this.

### P2 (weakness)

- **CR-13** Clearance `by` and `at` are free text; a future date and "x" pass; evidence may be any existing file,
  including the script being cleared (A17). Evidence files are not hash-pinned in the clearance record itself, only
  after a decision. Fix: ISO time not after `decided_at`; a named role from a closed list; evidence `{path, sha256}`.
- **CR-14** `licence_evidence` may be any file (A04). On the real Earth record, eleven NASA and derived rows and the
  six fonts use the internal note `rights/assets-disclosure-notes.md` as their "licence page as read". Fix: the page
  as fetched (bytes, URL, time) per source, and a reviewer-recorded quote of the clause relied on.
- **CR-15** Narration takes are 64-hex strings bound to no file and not to the master's audio; hearing `by` and `at`
  are free text (A18).
- **CR-16** Attribution truthfulness is not checked: "Photograph: NASA" on an AI picture and "NASA (original image)" on
  a derived render pass (A19, A20); no non-endorsement line is required; on-screen credits are not checked. Fix:
  credit lines generated from the row's origin (a data-derived render can only be credited "rendered by Earnalism from
  ... data"), a required non-endorsement line when an agency is named, and a lint for "photograph", "image by NASA",
  "official" on rows whose origin is not that.
- **CR-17** `regions: "all-active"` silently covers any code added to the policy later, and a single `legal_release`
  PASS clears every active region when `legal_release.regions` is absent. Fix: require the explicit per-region map.
- **CR-18** `RULES = 1`: the coming contract changes the rules; unless RULES is raised in the same change, decisions
  made under the old rules still verify.

## 4. The pending music-rights design (brief-skill-musicrights.md)

- Truthful recording of a commercially authorised AI track: possible (`origin: ai_generated`,
  `ownership_claim: licensed_use` or `owner_authorised_use`, licence, generation record, Content ID, restrictions).
- Misrecording that still passes: rule A catches `ai_generated: true` with `human_authored` or `exclusive_owned`, and
  `ai_assisted` with `ai_generated: false`. It does not catch a row that says `ai_generated: false` and
  `origin: human_authored` for model output, because the new fields are required only for music, sound and
  ai_generated rows, and nothing binds the row to a generation receipt (CR-04). An AI picture recorded
  `ai_generated: false` escapes the new fields entirely.
- Gaps: (a) `commercial_use: "verified"` in rule B conflicts with today's gate, which accepts only `"yes"`; pick one
  enumeration or the change silently HOLDs (or worse, a second spelling is added that is checked less). (b) The
  generation record, `content_id`, `monetisation` and `restrictions` are "on file by hash"; their contents are not
  parsed (model id against `references/model-licences.md`, output sha256 against the stem used in the mix). (c)
  `content_id.checked` is self-declared; no method list. (d) No link to disclosure (CR-03 synthetic music). (e) No
  region dimension for a music licence. (f) `dedicated_cc0` for script-made sound is a dedication by Earnalism, a
  rights act that should name the owner's words, as rule C does for `owner_authorised_use`. (g) `exclusive_owned`
  needs only an evidence file by hash; the gate cannot judge its content, so it should stay HOLD until a named
  rights decision. (h) Rule D correctly keeps `commissioned_ai_assisted` from making any region "owned".

## 5. Architecture verdict and requirements for the coming contract

Verdict: fail closed and tamper-evident for the records it reads, with no override. Not the only door to publication
(CR-01, CR-05, CR-06), and it checks presence and consistency of self-declared records, not their truth (CR-02 to
CR-04). It covers six regions while social publication is effectively worldwide (CR-08), and has no input for
literary source terms, cultural representation or platform rules (CR-09 to CR-11).

The contract should require, so that every obligation maps to a gate input or a refusal:

1. Every obligation names the gate id that checks it and the HOLD/FAIL condition; an obligation with no gate id is a
   standing HOLD for every title until a gate exists.
2. One door: every publishing action (kit, upload core, queue job, manual checklist) refuses without
   `verify_decision` ok for the exact bytes to be published, per destination and per derivative (film, reel, Short,
   trailer, thumbnail).
3. A per-destination region decision: website = policy whitelist; each social platform = its actual visibility, with
   a recorded decision for territories outside the whitelist or a platform region restriction.
4. The policy file is read only from the canonical path and pinned by sha256 in the decision; no alternative root in
   production code.
5. Every asset bound to bytes, and the asset list proved complete against the master's build manifest.
6. AI provenance by receipt: model id and revision, weights hash, licence as read, output hash; `ai_generated` and
   `origin` derived from the receipt, not typed.
7. Disclosure fields as enumerations cross-checked with the assets (voice, picture, music), and the upload metadata
   derived from them.
8. Literary sources: author dates, edition, translation, illustrations, territory term rule and evidence per active
   region (and per social destination), plus rights in the adaptation's new text.
9. A representation review gate for cultural, religious and community depiction, with reviewer standing recorded.
10. Platform-rule inputs (monetisation, synthetic content, reused content, Content ID, made-for-kids, Instagram AI
    label and music), each backed by the platform's own page by hash and date.
11. Attribution generated from provenance, with a required non-endorsement line when an agency or institution is named,
    and on-screen credits checked.
12. A raised `RULES` version with the contract, so every earlier decision becomes stale.

## 6. Owner's eight attention areas

| Area | Enforced in code | Recorded only | Prose only | Absent |
|---|---|---|---|---|
| Copyright provenance | licence evidence present at its hash; commercial_use `yes`; script hash | asset sha256 (unbound), licence text | release-compliance.md | byte binding, completeness (CR-04) |
| Literary adaptations | (gate does not read the source record) `sourcerights.check` per-region status word, outside the gate | `public_domain_evidence: true` | release-compliance.md §3 "feed the same gates" | author dates, edition, translation, illustrations, term rule, adaptation text (CR-09) |
| AI-generated assets | `ai_generated` must be a boolean; generation record only when no sha256 | `ai_generated`, generation_record path | SKILL.md, distribution-strategy.md | receipt-derived provenance, origin/ownership fields (CR-04, CR-12) |
| Truthful representation | voice contradiction only; credit line present | attribution lines | "never NASA imagery" in records and amendments | picture and music cross-checks, credit truth, non-endorsement (CR-03, CR-16) |
| Cultural sensitivity | none | none for the gate (optional contract rows) | section-profiles.json, series-sensitivity.json | any gate or reviewer record (CR-10) |
| YouTube monetisation | private-only plan, madeForKids false, synthetic flag is a boolean | none | distribution-strategy.md, audience-evidence.md | monetisation, reused content, Content ID, synthetic flag bound to the decision (CR-07, CR-11) |
| Instagram compliance | none (no code path) | none | SKILL.md table row 7, social kit captions | every input (CR-01, CR-11) |
| Six-region website vs worldwide social | six-code evaluation; uploads private only | none | "covers only the active regions" | per-destination visibility decision (CR-08) |

## 7. Not judged

- The law of any country, copyright terms, public-domain status of any work, and whether any licence, NASA's or NOAA's
  terms, or any platform rule permits a use: none of this was researched or concluded.
- The platforms' current rules: every platform item above needs primary evidence from the platform's own page.
- The internals of `eav.prove` (mocked to ACCEPTED in the A series; real in the B series) and whether any real
  contract verdict is right.
- The truth of any real record's content (the Earth clearance's open items were read only as gate output).
- Media bytes, the Thakurda and Selfish Giant production trees beyond the listed files, the other party's branch, and
  the Codex contract (not delivered).
- `studio_queue.Queue(eligible=...)`: no caller exists in the skill, so how upload jobs would be made eligible was not
  reviewed.
