# Release compliance: the records a film needs and the release decision (PASS, HOLD or FAIL)

Owner rule, 17 December 2026: the pipeline keeps, for every film, records of script originality and facts, asset
provenance and commercial-use rights, region eligibility, voice, music, sound and picture licences, attribution and
synthetic-content disclosure, and narration verification, and it writes an evidence-backed release decision. "Fail
closed on material unresolved rights or accuracy issues." "Never substitute my approval for checks that the system
itself is capable of performing."

This page documents the existing eleven-gate `eav/releasegate.py` system. Rules version 4 adds a bound,
independently reviewed open-weights commercial-use assessment and validates actual generation hashes. Earlier
release decisions are stale. Offline tests establish behavior; actual title clearance requires current, exact-master
evidence and must not be inferred from test results.
Command: `eav release-gate --title-root <title root> --film <master>` writes the decision and exits 0 only for PASS;
with `--verify` it checks the decision on file for that exact master.

A PASS means "every mandatory record exists, is current for this exact master, and has no open material item". It is
not a publication: publishing still needs the owner's release decision and, for automated publishing, the owner's
standing authorisation. It is not a legal opinion or a worldwide guarantee. Website eligibility uses the active
regions of `contracts/publication-policy.json`; social destinations separately require rights covering their actual
reach. Treat social publication as worldwide unless a supported restriction is set and independently verified.

## 1. The decision document, schema `eav.release-decision/1`

One JSON file per master, at `<title root>/release/decision-<first 12 hex of the film sha256>.json`:

```json
{
 "schema": "eav.release-decision/1",
 "title": "earth-stops",
 "film": {"path": "film/film-01/master.mp4", "sha256": "<64 hex>", "bytes": 123},
 "decided_at": "2026-12-17T12:00Z",
 "verdict": "HOLD",
 "regions": {"IN": "ELIGIBLE", "US": "ELIGIBLE", "GB": "HELD", "SG": "ELIGIBLE", "PH": "ELIGIBLE", "TH": "ELIGIBLE"},
 "gates": [
  {"id": "prove.verdict", "status": "PASS", "evidence": ["prove/verdict-v1.json"], "open": []},
  {"id": "assets.rights", "status": "HOLD", "evidence": ["rights/assets.json"],
   "open": ["voice: commercial use not confirmed for the narration voice"]}
 ],
 "disclosure": {"synthetic_voice": true, "synthetic_or_altered_picture": "rendered, not photographed", "platform_label": "required"},
 "attribution": ["Earth imagery rendered by Earnalism from NASA Blue Marble data."],
 "evidence_sha256": {"prove/verdict-v1.json": "<64 hex>", "rights/assets.json": "<64 hex>"},
 "tool": {"module": "eav.releasegate", "rules": 4},
 "decision_sha256": "<64 hex>"
}
```

- Paths are relative to the title root. `evidence_sha256` holds every file any gate read, including the policy file
  (recorded as `@repo/contracts/publication-policy.json`).
- `decision_sha256` is the SHA-256 of the document without that field, serialised as
  `json.dumps(doc, sort_keys=True, ensure_ascii=False, separators=(",", ":"))` in UTF-8.
- `regions` has exactly the active regions of the publication policy at decision time. Values: `ELIGIBLE`, `HELD`,
  `BLOCKED`. A region outside the policy's active list never appears and is never eligible.

### Mandatory gates (all eleven must be present; ids are fixed)

| id | PASS needs | record it reads |
|---|---|---|
| `prove.verdict` | the title's frozen contract gives ACCEPTED for this exact film sha256 | `prove/` (existing `eav.prove`) |
| `script.facts` | every factual sentence tied to an opened source; no open factual item | `rights/script-clearance.json` |
| `script.originality` | a recorded comparison against the opened sources: no copied passage, no close paraphrase left | same |
| `script.ownership` | who wrote it, with what tools, under which terms; open questions listed | same |
| `assets.rights` | every picture, data set, font, model and tool output in the film has source, hash, licence and commercial-use status `yes` | `rights/assets.json` |
| `voice.licence` | the narration voice's terms allow this commercial use, read first-hand | `rights/assets.json` (kind `voice`) |
| `music.licence` | each cue's origin, model or licence and its originality check | `rights/assets.json` (kind `music`) |
| `sound.licence` | each effect's origin and licence | `rights/assets.json` (kind `sound`) |
| `narration.verification` | the selected takes verified against the script (two recognisers, no difference heard by both) AND a recorded hearing by a listener or an authorised audio model | `voice/` verification record |
| `regions.eligibility` | every active region `ELIGIBLE`: no asset or script item restricted or unverified there | computed from the two records and the policy |
| `disclosure.attribution` | the disclosure block and every required credit line exist and match the assets record | `rights/disclosure.json` |

Gate status: `PASS`, `HOLD` (something is missing, unverified or stale) or `FAIL` (a record shows a violation: copied
text, a licence that forbids the use, a failed contract gate, a factual error).

### Verdict rule

`FAIL` if any gate is `FAIL`; otherwise `HOLD` if any gate is `HOLD`, any mandatory gate is absent, or any region is
not `ELIGIBLE`; otherwise `PASS`. An unknown, an "unverified" and a missing file are HOLD, never PASS. An owner
approval recorded in a file is evidence for the gate it belongs to (for example the script's editorial approval); it
never turns another gate to PASS.

## 2. The verifier other code calls

```python
from eav.releasegate import verify_decision

result = verify_decision(decision_path, film_path, repo_root=None)
# {"ok": bool, "verdict": "PASS"|"HOLD"|"FAIL"|None, "film_sha256": "<64 hex>"|None, "reasons": [str, ...]}
```

Pure: it reads files and returns; no network, no clock dependence, no write, and it does not raise on bad content
(a malformed or missing file gives `ok` False with a reason). `ok` is True only when ALL of these hold:

1. the document's schema is `eav.release-decision/1` and `decision_sha256` matches the recomputed value;
2. the SHA-256 of the file at `film_path` equals `film.sha256` (the exact master, not its name);
3. every path in `evidence_sha256` exists under the title root (or the repository for `@repo/` paths) and still has the
   recorded hash: evidence that changed after the decision makes it stale;
4. all eleven mandatory gates are present, the gates and regions equal what the records give when they are recomputed
   now, as does every other derived field (title, film, disclosure, attribution, tool), and the verdict recomputed
   from them equals `verdict` (a decision written or edited by hand, even with a
   correct `decision_sha256`, is refused: only the records can produce a PASS);
5. the regions listed equal the publication policy's active regions as they are now;
6. `verdict` is `PASS`.

Callers (the release record and the queue of workstream WS-D) treat anything but `ok` True as "do not release", store
`decision_sha256` with what they do, and never write or amend a decision. The decision is written only by
`eav.releasegate.decide(title_root, film_path)` (command `eav release-gate`), which recomputes every gate from the
records and never takes a status from its caller.

## 3. The records `decide` reads (kept by the pipeline per title, under `rights/`)

- `script-clearance.json`, schema `eav.script-clearance/1`: `script` (path, sha256), and five separate decisions,
  `editorial_approval`, `factual_verification`, `originality`, `ownership`, `legal_release`, each
  `{"status": "PASS"|"HOLD"|"FAIL", "by": ..., "at": ..., "evidence": [paths], "open": [text]}`. The owner's approval of
  the wording is `editorial_approval` only. A PASS counts only with who, when, at least one evidence file that
  exists, and an empty `open` list. `legal_release` may carry `regions` ({code: PASS|HOLD|FAIL}) for a region-by-region
  result; `legal_release` and `editorial_approval` feed `regions.eligibility`.
- `assets.json`, schema `eav.asset-rights/1`: `assets`, one row per thing seen or heard in the film (and `none_used`,
  {kind: reason}, which is the only way a film without music or without sound effects passes that gate): `id`, `kind` (`visual`,
  `data`, `font`, `model`, `voice`, `music`, `sound`), `used_in`, `source_url`, `sha256` (or the generation record for
  made material), `licence`, `licence_evidence` (path and hash of the page as read), `commercial_use` (`yes`, `no`,
  `unverified`), `regions` (`all-active` or a list), `attribution` (the credit line, or null), `ai_generated`
  (true or false), `notes`; for `music`, `sound` and model-made rows also `origin` and `ownership_claim` (below); made material carries `generation_record` (`{"path", "sha256"}` of the generation receipt, a file that exists and still has that hash) in place of `sha256`. A render made from a data set is "rendered by Earnalism from ... data", never the source's
  own image.
- `disclosure.json`, schema `eav.disclosure/1`: `synthetic_voice`, `synthetic_or_altered_picture`, `platform_label`
  (what the platform's rules ask for this film, with the page read), `description_credits` (the lines for the
  description), `on_screen_credits`.
- `voice/narration-verification.json`, schema `eav.narration-verification/1`: `script` (path, sha256: the cleared
  script), `recognisers` (at least two), `differences_heard_by_both` (a number; above zero is FAIL), `takes` (each with
  its sha256), and `hearing` (`status`, `kind` `listener` or `audio_model`, `by`, `at`). Recognisers cannot hear tone or
  feeling: without a recorded hearing the gate is HOLD.
- The existing source record (`eav.source-rights/1`) and fact check stay as they are for literary titles and feed the
  same gates.

### Origin and ownership of music, sound and any model-made row (rules version 2, 18 December 2026)

Owner, 18 December 2026: pipeline music and sound are authorised "within existing approved budgets", and "Do not falsely
classify AI-assisted music as exclusively human-authored or exclusively owned." Two more fields say what a row is and what
ownership it claims; they are **required** on every `music` and `sound` row and on every row with `ai_generated` true
(any other row may carry them, and an unknown value is HOLD):

- `origin`: `human_authored`, `ai_generated`, `ai_assisted`, `script_synthesised` (deterministic code, no model),
  `third_party_licensed`, `public_domain`.
- `ownership_claim`: `none_asserted`, `owner_authorised_use`, `licensed_use`, `dedicated_cc0`, `exclusive_owned`.

FAIL: `ai_generated` true with origin `human_authored` or with claim `exclusive_owned`; origin `ai_generated` or
`ai_assisted` with `ai_generated` false; `ai_generated` true with origin `script_synthesised`; a recorded Content ID
match; music or sound recorded as model-made while `disclosure.json` says `synthetic_music_or_sound` is false.
HOLD: a required field missing; `ai_generated` true with origin `public_domain`; `exclusive_owned` without
`ownership_evidence` (`{"path", "sha256"}`, a file that exists with that hash); `dedicated_cc0` by Earnalism itself
(origin `human_authored`, `script_synthesised` or model-made) without `owner_words` (`quote` and `at`, the owner's own
words and the date), because dedicating Earnalism's work to the public domain is the owner's decision; a third party's
dedication, with its evidence, is not affected. Pictures are not covered by the disclosure link here.

A **model-made** (`ai_generated` or `ai_assisted`) `music` or `sound` row passes only with every part on file, none
inferred from a licence label: the model licence as read (`licence_evidence`, hash); `generation_record` (`{"path",
"sha256"}`) whose JSON holds `model` (or `repo`), `revision`, `weight_sha256` (file: sha256), `seed`, `prompt`,
`steps` and `output_sha256`; `commercial_use` `yes`, the one passing word, with the clause relied on quoted in
`commercial_use_clause`; `content_id` `{checked: true, method, result: no_match|match|inconclusive, at}` (unchecked or
inconclusive is HOLD); `monetisation` with a note for `youtube` and for `instagram`; `attribution` text, or null with
`attribution_reason`; `restrictions` (redistribution and synchronisation limits, or "none stated in the licence as
read"). `disclosure.json` carries `synthetic_music_or_sound` true.

A `script_synthesised` `music` or `sound` row passes with `generating_script` (`{"path", "sha256"}`), `ownership_claim`
`dedicated_cc0` or `owner_authorised_use`, and `owner_words` (`quote`, `at`, and `record`, a file on record with the
owner's words kept).

### The commissioned basis for an original script

`eav.source-rights/1` accepts a basis `commissioned_ai_assisted` through `sourcerights.check_commissioned` only; it is not
in `BASES`, so `check`, `init` and `make` never read it as a clearance. It carries the owner's authorising words
(`by`, `quote`, `at`, `record` with its hash), `ownership_claim` `none_asserted`, `exclusive` false,
`third_party_source_text` false, the script's `input_sha256`, and no `regions`. It is authorisation to proceed, not a
declaration of ownership and not clearance: no region is "owned" or "cleared" by it, and region eligibility stays this
gate's decision. `owned_original` is unchanged and still needs the owner's ownership sign-off.
`eav init-original --root R --slug S --script script.md --rights rights.json` writes a `record.json` for such a title
(no book text, no plan), after which `eav job music --root R --film 1 --rates rates.json --spec stems.json` builds the
scene-less stems job from a spec with no `"scene"` (budget, ledger, forbidden-model and weight-hash rules unchanged; the
authorisation and the script's hash are re-checked at every build). Any other job of such a title still needs a plan and
is refused. The score model's Hub id is `ACE-Music/ACE-Step-v1-3.5B` (moved from the `ACE-Step/` namespace); reading
`model-licences.md` for it is required before a score made with it is released.

## 4. What a HOLD is worth

A HOLD names its open items in plain words and the smallest step that closes each (a page to read, a file to hash, a
listener, an owner or legal confirmation). The pipeline keeps working on everything that does not depend on the open
item. Nothing with a HOLD or FAIL is published.

## Permanent exact-candidate publication contract (rules 3)

The owner's fifteen requirements are preserved in
`production/audiovisual/compliance/owner-requirements-20261218.md` and mapped as PC-01–PC-15 in `contract-v1.json`.
These extend the eleven gates above. `publication_contract.evaluate` contributes to those same gates; it cannot
issue a separate release verdict. Every new mandatory input missing, stale or unsupported holds the candidate.
An evidenced incompatible licence, false AI/human claim, prohibited commercial use or known distribution mismatch fails it.

The authoritative title inputs remain `rights/script-clearance.json`, `rights/assets.json`, `rights/disclosure.json`,
the narration record and the frozen PROVE contract. `rights/publication-contract.json` binds those records to the
exact final video, master-derived audio, captions, thumbnail, title and description, an exhaustive dependency inventory,
per-destination actual upload payload/account/reach, source and policy evidence, category/editorial/context assessments,
independent complete-media review and current monitoring receipts. See the helper's module schema and the expressly
synthetic disk-backed tests for field examples. No test fixture is production evidence.

**Who may review (owner sections CC and CT).** A person, or a model validated for video, audio, image and text with full
input, as before. Also `kind: ai_review_panel`, only for the context reviews, the inventory completeness review and the
final package review, never for an asset rights decision, a creation verification or the original-fiction review, and
never when the acceptance contract carries any `human_only` mark. It needs:

- a `by` that is not the producer, `owner_direction: "CC+CT"` and a non-empty `not_judged`;
- `model_checks`, each `{result, build}` hash-bound: `eav gemini-review` results that are `ok`, hold under
  `gemini-review check`, match the result hash recorded in `gemini-review-identities.jsonl` beside the spend ledger,
  come from a model the spend policy validates for that modality and ask all its relied-on checks;
- every question of those results listed in `ai-review-rubric.json` with that exact wording and answered favourably
  (some are inverted; the voice, music and captions mark must be 8 or more), with no medium or higher finding, and the
  same for every other finished review of this film on the ledger, listed or not;
- reviewed spans that cover the whole film in both picture and sound: the `*.gemini-review-build/1` record names
  `master_sha256`, `master_duration_s` and each packet's `span_s`, and the file must be long enough for its span;
- `measurements`: an `eav.master-measurements/1` record `{film_sha256, result: "PASS", checks: [{id, result}],
  sources: [{path, sha256}]}` with every check `PASS` and the measuring reports bound.

A panel final review records audio as `full_audio_analysis` and video as `sampled_analysis` with `sampling` and
`uninspected`, never playback, and its `credit_observations` do not count, so on-screen and end-card credits still need
an all-frames observer. **The validated Gemini checks cover picture defects and narration only.** Ethics, privacy,
likeness, culture, religion and geography are judged by the independent reviewer in its own record, or by nobody, and
are listed in `not_judged` when so. The gate cannot re-derive a clip from the master: that rests on the build record.
Both spend ledgers are hash-bound in the verdict, so any later spend row makes it stale: seal it after the last review.

Commercial permission, third-party infringement risk, public-domain status and exclusive ownership are separate
asset reviews. Review decisions bind actual asset/licence/scope hashes. Model output requires the actual provider,
model/version, generation date, applicable terms revision, generation-time plan entitlement and a matching generation
receipt. Current plan status does not retrospectively license Free output; cancellation need not extinguish previously
valid continuing permission. A model licence does not itself warrant training-data rights or exclusive output copyright.
Original scripts require actual authorship/generation/commission provenance and benchmark/no-copy assessment. Literature/mythology or any used book/translation requires the exact adaptation route, or `original_fiction` with an independent no-prior-source review bound to script/source hashes. Context PASS and N/A decisions bind the actual film/package and record meaningful findings, competence, communities/practices and disposition; cultural/religion reviews cannot be waived for the applicable genres, and child applicability is typed. Known synthetic voice/music or AI provenance cannot export a false disclosure selection; the standing YouTube house setting is Yes on every payload. A commission must explicitly type `ai_assisted` as a boolean; commission alone is not evidence of human authorship. Generation or known AI assistance binds the exact script hash to an AI inventory row and its existing model/version/plan/date, licence, entitlement and matching output receipt checks. Missing chains HOLD; falsely human or public-domain labels FAIL.
Adaptations require exact edition/language/translation, author/translator term evidence, added-matter dispositions and
territorially scoped audiovisual rights. A proven public-domain source does not need an invented estate permission.

`origin: third_party_published_conditions` supports NASA-like published use conditions without pretending that a
government agency signs licences. `ownership_claim: none_asserted` makes no ownership claim. Retain actual source
terms, source- and output-hash evidence and known limitations. `attribution` remains the legacy description credit;
optional `required_credits: [{text, placement: description|on_screen|end_card}]` separates description, shot-caption
and end-card obligations. Both visual placements require exact-master independent `credit_observations` of all required
frames, matching the exact text, asset hash, final film hash and use locations. An end-card observation must explicitly
carry `placement: end_card`; it cannot satisfy a separate shot-caption obligation, and a shot-caption observation cannot
satisfy an end-card obligation. Existing untagged observations retain their `on_screen` meaning. The observations belong
to the independently reviewed final package; a credit string or a production intermediate is not a substitute for
inspecting its actual placement in the final film. NASA rows also require a package-bound
non-endorsement/representation review and its line in the actual description. Agency provenance is not AI-image provenance.
No blanket ownership notice or Content ID registration follows from non-exclusive permission or uncertain AI copyright.

Each category has an explicit editorial representation: science distinguishes facts and uncertainty; hypothetical
films identify counterfactual assumptions; history labels reconstruction; literature identifies fictional adaptation;
philosophy attributes arguments/interpretations; mythology identifies the tradition/retelling. Source citations and
viewer-facing signposting evidence are mandatory, with privacy, likeness, culture, religion, geography, child-safety
and ethical reviews. Named qualified reviewers decide semantic/legal questions; code validates their recorded scope,
hashes, dates and disposition, not whether an anonymous assertion is true.

Website regions IN/US/GB/SG/PH/TH are not a social geofence. Public/unlisted YouTube and public Instagram are assessed
as potentially worldwide unless actual account capability and an applied per-video restriction are verified.
Six-country-only evidence holds a worldwide release; an express incompatible territorial licence fails it. A normal
YouTube channel or Instagram country-based minimum age is not proof of geographical exclusion.
Each destination needs copyright/originality/reused-content, AI disclosure, audience with rationale, age restriction,
advertiser and relevant monetization decisions. Made-for-kids is a per-video decision, distinct from website account ages
and 18+ restrictions. Child-directed delivery remains held for the owner's house-audience decision. Program admission is
required when monetization is requested; an unmonetized first upload does not require YPP admission.

Independent final review covers complete actual video and audio plus the exact captions, thumbnail, title and
description. Sampling, transcript agreement and technical tests cannot impersonate full inspection. Model reviewers
need their exact version and known-answer controls approved in the existing provider capability policy for every required
modality; a title-local self-declaration is insufficient. Existing human-only frozen requirements still bind.

### One final boundary, including manual delivery

Existing social, packaging and promo operations produce drafts. Their `manual_export` functions call
`releasegate.verify_publication`, as do the release record and private upload adapter. Naked PASS dictionaries,
custom acceptance callbacks, altered metadata, account substitutions and unreviewed attachments refuse. Uploads recheck
after the journal lock and use a cheap operation-local evidence/expiry guard around transfers; they do not rehash a movie
for each chunk. Existing quota, idempotency, uncertain-result and media-descriptor protections remain.

The already registered CLI command provides the final path without another controller:

```
python3 -m eav.cli release-gate --title-root TITLE --film MASTER
python3 -m eav.cli release-gate --title-root TITLE --film MASTER --verify \
  --metadata ACTUAL_PLATFORM_PAYLOAD.json --account-id ACCOUNT --platform youtube --export-package
```

The second command writes a content-addressed `release/package-<hash>.json` only for the actual reviewed destination.
It performs no upload and grants no owner release consent. Instagram has no new transport. The existing private-only
YouTube transport still has no public publication authority. A derivative/Short/promo needs its own exact candidate review.

### Evidence integrity and ongoing changes

`decide` seals documentary snapshots under ignored private `.local/release-evidence/`, with an immutable-by-content
manifest and exact decision. Large media remain in the existing hash-addressed private media store; the seal records
their hashes instead of duplicating every render. Verification checks documentary bytes, original evidence and current
rules, not merely a previously written PASS. Files are read-only and tamper-evident, not a claim of provider WORM
storage or protection against an administrator deleting/rolling back every copy. Preserve the head/receipts through the
existing canonical checkpoint and private store. Output paths use scoped no-follow directory descriptors.

Actual first-party licence/policy bodies live under the private snapshot convention in the compliance catalogue;
a sanitized catalogue, search extract, empty response or researcher note must not impersonate the underlying licence.
Cross-host restoration must verify each snapshot hash before the gate can use it. Missing private evidence on a new
host holds the affected release; it does not mean implementation or account provisioning never existed.

`release-gate --title-root TITLE --film MASTER --revalidate-sources` re-fetches each pinned public URL once, with
bounded response/timeout and no retries or credentials. Changed or unavailable pages open HOLD events; no automatic
retroactivity/infringement conclusion is inferred. An unchanged body is an observation, not a new legal opinion.
`--record-event EVENT.json` records supported claims, takedowns, material corrections or policy changes without platform
action. `rights/publication-events.jsonl` is hash-chained and serialized; lawful resolution is a new evidence-backed
event. Appending an event invalidates the old monitor receipt and decision. No automatic dispute/counter-notice exists.

Publication requires a current receipt that binds the actual accounts/payloads/event log and an evidenced armed
recurring mechanism using existing operational scheduling. The receipt records actual observation methods, limitations,
cadence and next due time. Merely declaring a scheduler or showing a mock test cannot establish live monitoring. No
published title exists yet; actual per-title activation remains a release prerequisite, not a claimed running service.

All copyright, private-reference, owner-release, scientific, frozen-quality and shared-spending rules remain. The
contract permits no payment, recharge, budget increase or speculative generation. It does not alter the single shared
Gemini US$8 soft / US$10 hard budget or the US$2 final-review reserve.


## Bound commercial-use assessments and joined narration (rules 4)

A quoted, applicable commercial-use clause remains supported. When the exact open-weights terms contain no
additional output-specific commercial-use restriction, a reviewer may instead record
`commercial_use_basis: "open_weights_no_extra_output_commercial_restriction_identified"`. This is a bounded
assessment of those terms, not a statement that Apache licensing clears all outputs, guarantees non-infringement,
or creates exclusive copyright. Reuse `rights_reviews.commercial_authorization`, `third_party_risk` and
`exclusive_claims`, with their current asset, licence and rights-scope bindings. The commercial decision additionally
binds this basis, `generation_record_sha256` and the exact licence URL, issuer, fetched date and version. Full-text
licence evidence, similarity findings, attribution, restrictions, disclosures and independent review remain required.
Do not assert exclusive output rights on this route.

Model-made music and sound receipts must identify the model, retained revision, nonempty filename-to-SHA-256
weight map, integer seed, positive steps, prompt and exact output hash. Empty/zero sentinel hashes and floating
revision placeholders are refused; retained repository revisions require a 40-hex commit. This checks recorded
consistency, not whether the weights actually ran. API voice receipts keep their provider/version/output evidence;
private hosted-model weights are not invented.

For the reviewed open-weight alternative only, the hash-bound generation receipt additionally records the actual
`operator`, `execution_mode: "self_hosted_open_weights"`, and the existing `run_manifest` file reference. Its
COMPLETE run manifest must agree on repository, revision, weights and named output hash. The commercial review
records the same execution mode and must be by someone other than both producer and actual generation operator.
`licence` and `licence_evidence.spdx_id` must agree on an expressly supported permissive identifier (Apache-2.0,
MIT, BSD-2-Clause, BSD-3-Clause or ISC); the body URL must point to the same immutable Hugging Face repository
revision. Later retrieval is allowed at that retained revision; a mutable later card is insufficient. Other licences
or hosted services need applicable evidence through the existing grant route, or remain HOLD. These fields and
hashes do not authenticate an author or establish licence truth: independent primary-source review is still required.
The recovered Earth run metadata at 85919cdd supersedes the earlier missing-pin finding; it does not clear commercial
use, hearing, originality or the remaining publication records.

A deterministic join of selected model-generated narration takes is an assembly, not one API generation. Each
concrete selected take keeps its actual generation, entitlement, effective terms and single-output receipt. The join
uses `origin: "script_synthesised"`, `ai_generated: false`, and a truthful `creation` record; omit inapplicable
`generation` and `generation_record` fields. This describes the assembly operation, not the origin of its inputs:
known AI ancestry still requires truthful provenance and synthetic-content disclosure. Deterministic original sounds
may use the existing `owner_authorised_use` route with the exact owner authority; do not invent a CC0 dedication.

Every heard take in the fixed narration verification must have a typed generator and exactly one matching used
voice row inside the final audio role's dependency closure. Model provenance requires the corresponding generated
voice evidence and disclosure; human or deterministic declarations cannot erase known model provenance. More than
one take, or a final audio root different from the sole take, requires `master_assembly`, even if optional adapter
fields are removed. All named asset-rights reviews and creation verifications require the existing independent
reviewer rules; producer-signed, missing or unvalidated reviewers HOLD at the applicable gate. Existing model
capability and explicit human-only requirements remain in force.

For the current selected-takes adapter, `creation.receipt` pins the existing narration-master record;
`creation.narration` pins selection, timing and the fixed narration verification record. That fixed verification's
`master_assembly: {path, sha256}` pins the same existing master receipt and its actual output, independent of asset
kind labels or optional adapter fields. Its independent creation verification binds all those references and the
assembly receipt through `narration_sha256`. Selection order, actual
take bytes, model, sample placement, output bytes and the exact inventory dependency graph must agree. A bare
hash list, relabelled asset kind, intermediate bridge or an unchanged approval over modified records cannot replace
this chain. This metadata validation does not prove listening quality or final audiovisual acceptance.


The deterministic-sound check requires a bound nonempty generating script and the existing owner authority,
creation and independent verification records. It does not execute arbitrary scripts or prove deterministic
reproduction from a hash alone. Record actual reproduction evidence where available and keep any unresolved
source-to-output truth limitation visible in the title's clearance; these metadata tests are not listening or legal
acceptance. Likewise, a syntactically valid reviewer identity or run manifest is not authentication of its author.
