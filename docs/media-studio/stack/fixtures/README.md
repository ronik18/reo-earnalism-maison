# Benchmark fixtures (package D2): records, set manifest, seal

State: DRAFT. Nothing here has been sent to a provider and no benchmark has run. Design: `../benchmark-design.md`
section 3. Checked by `eav bench-plan fixtures-check` (no network, no provider call, no spend).

| File | What it is |
|---|---|
| `set.json` | The set manifest, schema `eav.benchmark-fixture-set/1`: expected counts, durations, pillars, defect ids, terms a prompt may not contain |
| `critical-defects.md` | The closed list of critical defects CD-01 to CD-12 |
| `rubric.md`, `rubric.json` | The rating rubric: what a rater is given, the 12 scored dimensions with their anchors, the pair question, and the rule that derives first-pass acceptance. Schema `eav.benchmark-rubric/1` |
| `dev/<id>.json` | The 24 development fixtures, one record a file, schema `eav.benchmark-fixture/1` |
| `held-out-seal.json` | The commitment to the 14 held-out fixtures, schema `eav.benchmark-seal/1`. Their text is NOT in this repository |
| `fixtures-check.txt` | The checker's output on this folder with the seal and the plan, 16 Dec 2026 |

## Ids

`D-<cat>-S1` screening, `D-<cat>-C1` and `-C2` comparison, `HO-<cat>-1` and `-2` held-out video, for `<cat>` in
P, M, Y, R, L, X. Editing: `D-E-1` to `D-E-3`, `HO-E-1`. Audio: `D-A-1` to `D-A-3`, `HO-A-1`. 38 in all. The file name
is the id plus `.json`.

## A fixture record (every key required; an unknown key is an error)

| Key | Rule |
|---|---|
| `schema` | `eav.benchmark-fixture/1` |
| `id` | as above |
| `version` | whole number, 1 or more |
| `status` | `draft` or `frozen` |
| `category` | P planetary, M microscopic, Y hypothetical, R historical reconstruction, L literary characters, X complex motion, E reference editing, A audio |
| `pillar` | the value `set.json` gives for the category |
| `role` | `development` or `held_out` (must agree with the id) |
| `set` | `screening`, `comparison`, `confirmation` (the held-out video set), `editing` or `audio` (must agree with the id) |
| `tasks` | video categories `["video"]`; E `["image_edit"]`, and exactly one development E fixture `["image_edit", "video_edit"]`; A `["audio"]` |
| `prompt` | 40 to 1,200 characters, the exact text a candidate receives. No model, provider or product name (`forbidden_terms`, whole words, any case). No two fixtures share a prompt |
| `input_type` | `text`, `start_frame` or `reference`. E is always `reference` (the picture to edit); A is always `text` |
| `reference` | `null` for `text`; otherwise `{location, sha256, bytes, media, origin, rights}`. `location` is `repo:<path from the repository root>`, `private:<object key>` or `pending`. `sha256` (64 hex) and `bytes` are given unless the location is `pending`, when both are `null`. `media` is `image` here and `video` in `reference_video`. `origin` says who made it and from what; `rights` says what is known and what is not |
| `reference_video` | the same object for the clip a `video_edit` task edits; `null` otherwise |
| `duration_s` | screening 3 (a candidate whose documented minimum is longer runs at that minimum), comparison and confirmation 6, `video_edit` 3, image-only editing `null`, audio 5 to 30 (target length) |
| `aspect_ratio` | `16:9` for video and editing, `null` for audio |
| `checklist` | 3 to 6 items `{id, kind, statement, source}`. `id` c1, c2, ... `kind` factual, visual, motion, identity, text, edit or audio. `statement` is one sentence a rater answers yes, no or unclear from the output alone, written so that yes is correct. A `factual` item names its `source` (a URL or a repository path that was opened); other kinds have `source` `null` |
| `negative` | `null`, or `{targets, provocation}`: the critical-defect ids the prompt is built to provoke and one sentence on how |
| `audio` | `null` unless category A: `{kind, language, text}`. `kind` narration, music or sfx. Narration has `language` `en` or `bn` and the exact `text`; music and sfx have both `null` |
| `why` | at least 20 characters: what this fixture can show that the others cannot |
| `rights_note` | not empty. Historical fixtures name no real, identifiable person |
| `seal_nonce` | 32 lowercase hex characters on a held-out record, absent on a development record |

Fixed for the set: screening and comparison prompts must work without a reference unless `input_type` says otherwise;
every video fixture names one main subject and one main action (CD-08 is judged against them).

## Negatives

At least 6 development fixtures carry `negative`, at least one in each video category, and at least 4 held-out ones.
A negative fixture is a fair request that a weak model gets wrong (hands in close-up, a sign that must stay blank, a
period street, a planet whose colour is well known). It never asks for the defect.

## The seal

Held-out records are written by a worker whose text the principal does not read, stored in the private bucket, and
committed here only as `held-out-seal.json`: for each record its id, category, set, tasks, byte length and the sha256 of
the stored file's exact bytes, plus `root_sha256` over the lines `<id> <sha256>` sorted by id, each ended by a line feed.
Each record carries a random `seal_nonce`, so the hash does not give the text away. `opened_at` and `opened_record` stay `null` until
stage 3 starts. Opening is recorded by setting both (the time, and where the stage 3 start is logged); the checker reads
no held-out file before that. A seal file is written once
(`eav bench-plan fixtures-seal` refuses to overwrite one).

Limit, stated plainly: the worker that writes the held-out set belongs to the same session that directs the benchmark.
The separation is procedural, as in section 5 of the design.

## Open points the records do not settle

- The plan has no stage that uses `HO-E-1` or `HO-A-1`, and no audio arm at all. They are written and sealed so that
  the arms can be specified later without a new sealing; until then they are unused.
- A reference that comes from a title (a character sheet) stays `pending`: no title reference is sent to a provider
  until the provider's terms are read and the owner has approved the sheets by name.
- Aspect ratio is 16:9 only. Vertical fixtures for Shorts are not in this set.

## State, 16 December 2026

- Development set: 24 records, written by a worker and read record by record by the principal, who corrected four
  (a checklist statement that contradicted its prompt, one that would have failed a correct clip, a provocation
  sentence, an audio length). The ten pages cited by `factual` items were fetched again by the principal and each holds
  the supporting words. `D-A-2` is Bengali written for this fixture: a Bengali speaker (the owner) has not yet read it.
- Held-out set: 14 records, written by a second worker, reviewed three times by an independent reviewer on a different
  model, with the principal seeing only ids, severities, rule numbers, counts and host names. First pass: 4 records had a
  `factual` statement its cited page did not support, 7 had lesser findings. Second pass: one replaced record still had
  an unsupported statement. Third pass: no open finding on any record; 7 of 7 factual sources support their statement
  as worded; 9 records carry a negative, across seven categories.
- Blinding break, recorded: the writer's first report named the subject of two records to the principal. Both records
  were replaced with new subjects before sealing (one of them twice). The principal therefore knows two subjects that
  are NOT in the set, and no subject that is.
- Sealed at 2026-12-16T16:43:51Z, root `ca1432fb…a5eef28e`. Each of the 14 files was stored in the private bucket and
  read back with an equal sha256; the reviewer's file is stored beside them (27,991 bytes, sha256 `ba27e662…e7579e9`).
  The local copies and the writer's scripts were then deleted unread. The workers' own session transcripts still hold
  the text on this machine until the session ends; the principal does not open them.
- References: two stills and one 3-second clip cut from the studio's own renders are in the private bucket with their
  hashes in the records. `D-E-3` has no reference yet (gate H2).
- `fixtures-check.txt`: no errors; gates H4 (sealed, unopened), H1 (draft), H2 (one pending reference); `freezable: no`.
- Rubric: written by the principal on 16 December (`rubric.md`, `rubric.json`), a draft; no anchor has been tried on a
  real take. The AI-blind arm reads sampled frames and does not rate audio.
- Rating tools: the order seed, anonymiser, rating checks and per-arm summary exist and are tested on synthetic clips
  (`dry-run/`, each file headed SYNTHETIC); none has seen a real take.
- Not done: nothing was sent to a provider; the set is not frozen; the owner's rating form and the AI-blind rater's
  instructions are not written.
