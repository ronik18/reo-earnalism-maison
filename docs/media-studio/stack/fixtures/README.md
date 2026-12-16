# Benchmark fixtures (package D2): records, set manifest, seal

State: DRAFT. Nothing here has been sent to a provider and no benchmark has run. Design: `../benchmark-design.md`
section 3. Checked by `eav bench-plan fixtures-check` (no network, no provider call, no spend).

| File | What it is |
|---|---|
| `set.json` | The set manifest, schema `eav.benchmark-fixture-set/1`: expected counts, durations, pillars, defect ids, terms a prompt may not contain |
| `critical-defects.md` | The closed list of critical defects CD-01 to CD-12 |
| `dev/<id>.json` | The 24 development fixtures, one record a file, schema `eav.benchmark-fixture/1` |
| `held-out-seal.json` | The commitment to the 14 held-out fixtures, schema `eav.benchmark-seal/1`. Their text is NOT in this repository |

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
