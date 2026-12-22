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

## FV-1

Owner directive of 20 December 2026. Required on **each cut and each intended delivery format** across all six
[section profiles](cinematic-standards.md). Use the existing PROVE version, tests, gates, defect ledger, critique
loop and release verifier. Keep every stronger frozen obligation, including amended framing and independent
reference superiority. A draft kit is never an authorization. A working proof can only advance its own review.

### First viewing

The operator pins the export SHA-256, revision, permitted private scope, audience, language and actual presentation.
Give a fresh independent viewer just the cut and those details. Keep the references, script, maker notes, old
scores, preferred version, known defects and worksheet out of sight until after the unaided response. If already
briefed, declare it and reserve this pass for a fresh viewer. Use a complete normal-speed decoded playback with
sound, no scrubbing or pauses. Record the unaided one-sentence retelling, promise, payoff, strongest beat, first
loss of attention, comprehension or feeling, its time and effect. Preserve the original response and limitations.
An excerpt, muted test, callback count, model score or transcript cannot establish a full viewing or listening.

The private operator can use the offline MP4 player at
`production/audiovisual/compliance/fv1/player.py --help`. It uses the original constant-rate export with embedded
captions. Choose a new private HTML path outside Git. Only set `--full-export` for a complete delivery. Verify
sound physically before viewing. Rehearse with unrelated material. Leave inaccessible formats or modalities open.
Never commit responses, private media, signed URLs or private benchmark pixels.

Keep the response verbatim. When the viewer reports no issue, all three issue fields say `none` or `no issue`.
For an issue at `mm:ss`, set `first_issue_disposition` to an object with the matching `defect_id`. If investigation
finds no defect, record `start_s`, `end_s`, `reason` and `evidence` there instead. The range must overlap the
reported second. For `unknown`, locate the range during criticism without rewriting the viewer's answer.
Keep defect IDs unique. Within each cut and format, defer overlapping repairs still running or under review.
Changing a test or renaming an issue does not qualify as a new repair method.

### Permanent finding history and resubmission

Apply this step to every section and format. Keep the private history out of the blind viewing package.
On each existing production run, check the authenticated Drive delta under the worker lock. Use
[loop.py](../../../production/audiovisual/compliance/fv1/loop.py) with the existing pinned helper and live run ID.
Reconcile the review, request, acknowledgement and receipt before any new submission. The initial legacy
report remains linked to its companion. Preserve the original observations even where several point to the
same cause. Reconcile disagreements explicitly with the source and an independent disposition.

Use one private working register with separate queues per title. Record exact input hashes, finding locator,
shot and time, impact, severity, cause, corrective action, assigned owner, before and after, regression result,
independent evidence and next action. Triage factual, rights, identity, severe visual, narration, continuity and
publication failures as P0. Progress independent P1 craft work in parallel where safe. P2 is polish.
All mandatory criteria remain in force. Execute the highest eligible item on each free lane. Hold only the
affected task when authority, cast, a source or qualified review is missing.

Append OPEN → IN_PROGRESS → FIX_IMPLEMENTED → REGRESSION_PASSED → RESUBMITTED →
INDEPENDENTLY_VERIFIED → CLOSED through `loop.append`. Preserve BLOCKED and REOPENED events and the retained
version when a trial regresses. Compare both transitions and the prior best at normal speed with sound.
A repeated failed method needs a different hypothesis. Test the smallest authorized change, keeping frozen
components untouched. Never infer approval from silence, an ACK, a proxy, a sample or a favourable score.
Never ask a maker to approve a fix. Collect fresh full-duration evidence on the actual delivery master.

Test explanations across the actual graphic boundary, including caption carryover, ambiguity, dwell,
line breaks, enlarged captions and occlusion. Confirm only one subtitle presentation is visible.
Check identity across cuts, wrist-to-hand attachment, required props and acting. Reject masking or
substitutions that remove a required action or lose engagement. Apply these checks to the relevant beats
in every lane. Reuse unchanged evidence only for the parts it actually covers.

For final review project one title to `prove/fv1/register.json` with schema `eav.fv1-register/1`, the actual
rights title ID, exchange task ID, all review rows and findings, and no pending responses. Preserve original
review bytes in `prove/fv1/reviews/<sha256>`. Keep original request, ACK and receipt bytes, plus event and
reviewer records, in `prove/fv1/evidence/<sha256>`. A proof uses `eav.fv1-proof/1`, the event state or role as
`kind`, the finding ID where applicable, the exact record without its proof hash and independently checkable
attachment digests. Each final reviewer binds the inventory, current request, final registered version,
destination, media, caption and metadata hashes. Require independent human viewing, qualified listening,
native Bengali listening where applicable, compliance and all higher existing standards. A missing source,
unsupported claim or unresolved issue holds the entire destination. No FV-1 action grants publication rights.

### Proof dispatch and carried corrections

Keep the entire title's `prove/fv1/` tree private. Stage only with coverage, explicit limitations and
source provenance. For final review require full export coverage and no limitations. Store the
`eav.fv1-sources/1` manifest at `prove/fv1/sources/<film sha256>.json` and in the evidence store under
its own SHA-256. Bind the film and contract and supply each source's role, origin and digest. Preserve
the actual source, reference and baseline evidence for readback. A digest alone cannot prove a comparison.

Archive each replaced register in `history/<sha256>` and carry its `previous_register_sha256`, review
rows, original findings and event prefixes forward. Require a finding count and source locations on
non-exchange reviews. Never infer a disposition from silence. Record cut lineage, independent no-defect
dispositions, or an explicit RETEST for a previously verified fix on a descendant. Derive FIXED, OPEN,
REGRESSED and UNTESTED for each cut. A second failed approach requires a new diagnosis and a written
method change. Never change historical evidence to make a later record pass.

Before committing resources, run the production gate against the latest proof and governing contract.
An independent reviewer must bind the exact action and payload with `fv1_action_sha256` in
`prove/fv1/dispatch/<action sha256>.json`. A bounded correction may address only the recorded defect.
Expansion requires the independent review and complete history. Both routes retain all existing cost,
ownership, scientific, legal and human gates. Neither a dispatch record nor a receipt permits release.

### Criticism and comparison

After the response, read the frozen title contract, source and rights evidence, owner amendments, the private
FV-1 protocol and companion board. Their byte pins are in `eav.packaging`. Use `sections.references_for` and
`fv1_criteria` for the union of board and mandatory title attributes. Use the cited source and legitimate moving
and sounding comparisons. A board still can only establish visual properties. Never copy protected expression.
An inaccessible reference stays INSUFFICIENT EVIDENCE. Each asset still needs its own rights check.

| Section | Observable test after first viewing |
|---|---|
| Earth flagship R01–R06 | Track a fixed coast under physically motivated clouds. Inspect scale, rim, light, occlusion, layers, shadows, and constructed night composites. |
| Science S01–S02 plus R01–R06 | Follow the mechanism muted across a scale change. Restore sound and check the cause, direction, units and effect. |
| What If W01–W02 plus R01–R06 | Match the baseline to the changed assumption. Trace consequences and mark simulation and uncertainty. |
| Forgotten Worlds H01–H03 | Follow a route through period materials, inscriptions and scale. Separate surviving evidence from reconstruction. |
| Stories That Stay L01–L02 | Watch gaze, hands, breathing, distance and relationship before narration. Listen for dramatic silence. Check the exact edition, language, period and cast. |
| Mythology M01–M04 | Match staging and symbols to the named tradition. Separate variants, belief, interpretation and historical evidence. Obtain applicable specialist review. |

Test the opening picture and spoken thought together, each turn, new evidence, emotional payoff, and consistency
with title and thumbnail. Protect meaningful pauses. Bind facts, labels, maps, dates, units, source text and
pronunciations to timecodes. For each planned 3D beat test muted geometry, scale, action, camera motivation,
occlusion, contact shadows and material detail. A still zoom cannot qualify. Watch every join in context and
inspect adjacent frames for gaze, speed, light, direction, seams, registration, exposure and cadence. Record
actual phone, laptop, desktop and large-display checks separately from simulations, including enlarged captions,
crops and overlays. Listen audio-only, on headphones and a small speaker where available. Check diction, timing,
breath, score, Foley, noise, clipping, drift, speaker changes and reading time. Compare isolated speech to mix
where available. Identify every uninspected portion.

Compare the strongest approved baseline and legitimate references on an ordinary passage and a hero passage.
Match duration, scale, level, device and framing under the frozen [comparison method](reference-comparison.md).
Use a known negative control when available. A reviewer missing that failure cannot clear the attribute.
Record BELOW, COMPARABLE, EXCEEDS or INSUFFICIENT EVIDENCE per named attribute and retain evidence. Require at
least COMPARABLE on each and EXCEEDS with specific independently confirmed original execution on motion, clarity,
composition control, sound and continuity. No regression against the strongest comparable approved baseline.

### Correct and repeat

1. Log each issue via PROVE with defect ID, revision, exact hash, format, severity, time range, consequence,
   evidence, smallest corrective hypothesis and falsifiable retest. Reconcile conflicting human notes against
   source and playback. Preserve strong beats. Use `fv1_next_fix` with the actual remaining rounds and prior
   dispositions. A selected action is work for the authorized operator, never permission to generate or spend.
2. Apply the smallest allowed reversible edit autonomously on a private copy in the owned lane. Use the existing
   [critique loop](critique.md), locks and shared reservation controls. Prefer staging, timing, framing, light,
   labels or mix. Regenerate nothing accepted. Preserve words, frozen references, approved audio and unrelated
   frames. For lossless local repair enforce exact mode, dimensions and every outside-mask pixel including alpha.
   Exclude diagnostic masks, visible patches and rejected candidates. Heal only small isolated objects on flat,
   evenly lit low-texture ground. Log rejections and inspect the encoded result separately.
3. Rebuild affected dependencies only. Compare unlabeled versions at 1× with sound and both neighbors. Record
   the new hash and independent retest. Revert regressions. On repeated failure change method. Never reset
   the attempt cap across sessions. Isolate blocked work and advance the next eligible change.
4. Recheck the full final export, soundtrack and every platform version. Reuse only unchanged observations with
   matching input, rubric, model, comparison and export pins. No paid retry or new cash. After a separately
   authorized release compare actual retention dips, replays and misunderstandings to the predicted timecodes.
   Change one thing at a time. Scores establish neither causation nor expected income.

### Exact package evidence

Use `fv1_subject` with the registered version, current frozen contract, section, reviewed destination and
package role hashes. After first viewing, `fv1_review_form` opens an **unscored** worksheet. Keep signed-off
private evidence at the title-relative `fv1_path(subject)` for review by the verifier. For each defect record
`id, start_s, end_s, severity, consequence, evidence, fix, retest, status`. Corrections require both hashes,
result, verification and verifier identity. Record the complete independent panel and raw dimension scores.
The renderer, registrant and all makers are ineligible. Review identities and assertions require independent
checking. A locally editable statement alone cannot authenticate a person.

`fv1_assess` returns HELD, REVISE or READY FOR INDEPENDENT REVIEW. Aim for **95+/100**. Use independent medians
per 0–10 dimension, weighted 25/20/20/15/10/10 for source, visuals, motion, story, sound and platform. Minimum
90 total and 8 in each dimension, or stricter frozen floors. Preserve the existing PROVE verdict, seven common
gates, section gates and all eleven release gates. An open high or critical defect, missing mandatory observation,
unresolved rights or failed owner gate always stops release. No self-approval. The independent reviewer and
owner retain their separate decisions.

**Current cuts.** Earth 06–08 requires the actual E+ and both joins over all 718 frames. Check stationary
ground, moving air and the latitude transition, outgoing line, scale and brightness. Up to 1,674 km/h is former
equatorial ground speed. About 1,400× is illustration time compression. Neither predicts wind. Keep source
and time-lapse disclosures and at least 36 consecutive fully visible frames per ground and air label at 24 fps.
Thakurda requires native Bengali listening, all 518 cues unchanged for any mix test, and the three quiet intervals
of scene 24 compared with surrounding phrases, historical narration, any available isolated voice and actual
mix. Local music reduction needs demonstrated masking and authority. The shot 4 generation limit is separate.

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
