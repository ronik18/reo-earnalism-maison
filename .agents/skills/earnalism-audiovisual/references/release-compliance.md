# Release compliance: the records a film needs and the release decision (PASS, HOLD or FAIL)

Owner rule, 17 December 2026: the pipeline keeps, for every film, records of script originality and facts, asset
provenance and commercial-use rights, region eligibility, voice, music, sound and picture licences, attribution and
synthetic-content disclosure, and narration verification, and it writes an evidence-backed release decision. "Fail
closed on material unresolved rights or accuracy issues." "Never substitute my approval for checks that the system
itself is capable of performing."

This page is the contract of `eav/releasegate.py` (workstream WS-A3). Status of the code: **built and tested offline
(17 December 2026, `tests/test_releasegate.py`; rules version 2 on 18 December adds origin and ownership, `tests/test_release_origin.py`, and makes every earlier decision stale); no real title has a decision yet**, so nothing has produced a PASS.
Command: `eav release-gate --title-root <title root> --film <master>` writes the decision and exits 0 only for PASS;
with `--verify` it checks the decision on file for that exact master.

A PASS means "every mandatory record exists, is current for this exact master, and has no open material item". It is
not a publication: publishing still needs the owner's release decision and, for automated publishing, the owner's
standing authorisation. It is not a legal opinion and gives no worldwide guarantee; it covers only the active regions
of `contracts/publication-policy.json`.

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
 "tool": {"module": "eav.releasegate", "rules": 1},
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
