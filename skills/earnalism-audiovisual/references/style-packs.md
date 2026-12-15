# Style packs, auto-cast and the score arc

`eav make` proposes the creative inputs a title needs: a style pack (the treatment), a cast of roster voices and a
score arc. **A proposal is never a decision**: the owner confirms each one with `make-confirm`, and nothing that depends
on it runs or is priced until then. This page covers the packs, the classifier, auto-cast, the arc and the owner's
command. The files are `eav/stylepacks.py`, `treatment.py`, `autocast.py`, `scorearc.py`, `compose.py` and
`makeinputs.py`; the state and waits are in [make](make.md).

## The pack file

A style pack is a data file `references/style-packs/<id>.json` (schema `eav.style-pack/1`, the id is the file stem).
**A new genre is a new pack file, never code**: nothing branches on a pack id (an AST test), and no pack names a title
(`test_title_literals.py` scans the packs). Shipped: `fable`, `classic-literature`, `history`, `science-explainer`,
`interview-prep`, `political-history-documentary` (series sources only; [series build](series-build.md)). Top-level keys: `schema`, `id`, `version`, `label`, `classifier`, `visual`, `pacing`, `voices`,
`score`.

| Block | Holds |
|---|---|
| `classifier` | `source_kinds`, `cues` per language (`bn`, `en`) and the `features` weights the classifier scores |
| `visual` | `prompt_prefix` and `anchors` (`palette`, `light`, `framing`, `texture`) |
| `pacing` | `shot_seconds_hint` `[lo, hi]`, `transitions`, `pauses` (`sentence`, `comma`, `paragraph`, seconds) |
| `voices` | `narrator` archetype words per language and `roles` (`protagonist`, `elder`, `child`, `antagonist`) |
| `score` | `palette` (one entry per mood: `instrumentation`, `tempo_bpm`, `mode`, `tonic`), `anchor`, `edges` (`recap_bed_s`, `cliffhanger_sting_s`, `end_sting_s`) and `route` (`vcsl` or `ace-step`) |

Rules `stylepacks.validate` enforces:

- **The one house look.** A pack sits inside `references/visual-style.md`: the prefix is added before `HOUSE_STYLE`, so
  it must leave the stills prompt under the T5 token limit (`CONTENT_MIN_TOKENS` of content stay free), and it may not
  contradict a `STYLE_CONFLICTS` word.
- **Positive wording only.** A pack never carries a negative word (`colab_jobs.negative_words`); say what the picture
  is, not what it is not.
- **No priced key anywhere in a pack**: `candidates`, `max_wan_shots_per_scene`, `wan_res`, `takes`, `reserve`,
  `steps`, `cap`, `usd`, `cu`, `credits`. What a pack changes is look, voices and score, never what a run costs; the
  caps stay in `rates.json`, `title-caps.json` and the ElevenLabs ledger.
- The score palette covers every narration mood (`calm` plus `expressive.NARRATION_MOODS`); modes are the church modes
  and tempo is 40 to 160 bpm; `recap_bed_s` fits the episode recap length.
- `pacing.shot_seconds_hint` is advice for `plan-shots` (below). `pacing.pauses` are recorded for the narration loop
  (P4); P3 applies none.

## The classifier

`eav/treatment.py` counts features of the spoken text (dialogue share, year mentions, question share, citations and
each pack's own cue hits), scores every pack the same way against the pack's `classifier.features` weights, and ranks
them. The thresholds are data in `references/treatment-rules.json`: `MIN_SCORE` (0.3, a weak top score proposes no
pack) and `MIN_MARGIN` (0.1, a top pack that does not lead the next by this much proposes no pack). It is
deterministic: no clock, no randomness, no model, no network. The treatment proposal (`eav.treatment/1`) holds the
ranked scores, the reasons, `genre`, `period`, `setting`, `tone` and `audience` (`unstated` when the text does not say),
and `proposed.pack` is the pack id or **`null`**. A null proposal means the owner chooses (`--choose <pack id>`). Even a
full-confidence proposal waits for the owner. The style-pack proposal (`eav.style-pack-choice/1`) is the chosen pack
file's path, sha256 and a full copy of it.

## Roster fields read by auto-cast (all optional)

## Roster fields read by auto-cast (all optional)

Each narrator and each gender slot (`male`, `female`) of a language may carry:

```json
{"traits": {"age": "young|adult|elder", "register": "text"},
 "archetypes": ["word", "..."],
 "rights": {"basis": "text", "licence": "text", "consent": "text", "recorded_by": "text"}}
```

- `eleven._roster` checks the types when a field is present and accepts a roster without them.
- There is no `child` voice: a child character (`age: child` in `specs/cast.json`) takes a `young` voice.
- `rights` is a fact the owner or root records for each voice (the licence and consent basis under the ElevenLabs
  plan). **A voice without a complete `rights` note is never proposed.** A character voice also needs `traits.age`.
  The lane never invents these values.
- `archetypes` are matched, word by word, with the style pack's `voices.narrator.<lang>` and `voices.roles.<role>`.
- If no roster voice qualifies for a speaker, the proposal says `no qualifying voice: <what is missing>` for that
  speaker, is `complete: false`, and the cast step waits.

## Characters in `specs/cast.json`

A character may carry `age` (`child|young|adult|elder`, default `adult`) and `role` (a key of the pack's
`voices.roles`). Both are read as data; `cast.validate` ignores extra keys.

## The proposal

`eav/autocast.py` writes nothing. `propose(root, langs, pack)` returns an `eav.cast-proposal/1` document, status
`proposal`, decision `null`, bound to the roster, cast, style pack and plan sha256. The owner confirms it (one
`make-confirm`); only then does `eleven.assign_voices(root, confirmed=...)` write `specs/cast-voices.json`, once.

## Auto-cast's rules

- Voices come only from the roster `references/voices-elevenlabs.json`; the proposal records the roster's sha256, and a
  changed roster reopens the cast wait. It never reads `cast.SPEAKERS` and names no voice in code.
- Speakers, gender, age and role come from the title's `specs/cast.json`. The pack's `voices.narrator.<lang>` and
  `voices.roles.<role>` words are matched with each voice's `archetypes`; a gender slot and a `traits.age` must fit.
- A voice without a complete `rights` note is never proposed (the R5 rule above). Two speakers who speak next to each
  other never share a voice, and a narrator's voice is not reused for a character.
- An existing `specs/cast-voices.json` is proposed unchanged (`source: existing`): hand-made casting is never replaced.
- English is the **AI translation** (standing rule): the label stays on every English row of the proposal and the quote.
- Credits are priced per voice by one function (`autocast.credits_by_voice`), once the cast is confirmed.
- Auto-cast writes no ledger row and calls no provider. ElevenLabs generation stays with the integration line.

R5: the owner or root supplies the real roster `traits` and `rights` values (the licence and consent basis under the
ElevenLabs plan). Until they are in `voices-elevenlabs.json`, a real run waits at the cast step and names what is
missing; tests use a fixture roster.

## The score arc

`eav/scorearc.py` proposes one arc (`eav.score-arc/1`) from the confirmed pack's `score` block, the plan's scene
moods and a deterministic seed (`sha256` of edition, pack id and pack version):

- `route`: `vcsl` (default, local), `ace-step` (priced) or `existing` when every scene is already scored.
- `motif`: `seed`, `tonic`, `mode`, `tempo_bpm` and `degrees`, shared by the whole film; `prompt_anchor`: the pack's
  anchor, added to every scene's music prompt so the scenes sound like one piece.
- `scenes`: each scene's `mood` and the matching palette entry.
- `edges`: a recap bed and a cliffhanger sting at the episode edges (from `episodes.plan.json`) and an end sting,
  each as long as the pack says.
- `skip_scenes`: a scene that already has a score (an imported music job or a `specs/<sid>.cue.json`) is listed here
  and is never touched: no music spec, no edge cue.

**The local VCSL route** composes the arc on the CPU from the CC0 Versilian piano and harp samples, at 0 CU and 0 US$
(`eav/compose.py`). `job music --local` builds a `music` job with `route: "local"`; the operator imports it through the
normal `import` (an operator step in `make`), and `cue` takes its stems as it takes any imported music job. The samples
are read in place from `skills/earnalism-video`; each sample's sha256 is checked against the kit manifest and the
CC0-1.0 licence. R6: a locally composed cue's licence record is
`{"licence": "Earnalism original composition", "basis": {"rule": "owned-composition", "samples": [{file, sha256,
licence: "CC0-1.0"}], "source": {collection, licence}}}`, and `cue.licence_ok` accepts the `owned-composition` rule
only for a locally composed music job (`local_music=True`) and only when the record carries the sample set, the CC0 source
and every sample's sha256. sfx import, ambience and foley refuse it; `cue` re-verifies the samples against the kit and its
manifest, and a composed job's stem with no record in licences.json is refused.

**The `ace-step` route** is the owner's alternative (`make-confirm --choose ace-step`). It is a Modal music job priced
from the `rates.json` `music` rate (an ESTIMATE until measured) through `scorearc.music_jobs`, the one function the
quote and the build both call, inside the Modal caps. The quote's `inputs.score` block shows the jobs and the cost.

`score-arc --root R --film N [--write-specs] [--rates ...]` prints the confirmed arc's plan per scene and the
skipped scenes; `--write-specs` writes `specs/<sid>.music.json`, `.cue.json` and `.fx.json` only where absent. It
refuses (exit 2) without a confirmed arc. `plan-shots` also prints soft `P?:` lines for any shot outside the
confirmed pack's `shot_seconds_hint`: advice only, never a refusal, never part of `found` or the exit code.

## Producing the score on the `ace-step` route, and what was measured (Bharat Ch1, 10 Dec 2026)

- **Scene-bound jobs in waves.** One `job music` per scene (three stems: drone, solo, phrase; seeds `3522400010 + 10k`; prompts "key of D <mode>"), built with the plan's measured seconds (re-read the plan durations first and rewrite `duration_s` where it moved), requested through `modal-request` and pushed; the workflow runs three at a time. 26 jobs, four waves, about US$0.05 to 0.08 a job. A shared mood bank (`music-<hash>` with `mood_bank: true`) can serve a scene with `cue --bank` ([lessons](lessons.md), 10 Dec): scene-bound stems first, banks for scenes whose own stems miss the key.
- **ACE-Step does not hold a key.** The objective check (`cue.stem_features`: the tonic in the chroma top two) passed for 27 of 78 stems, 35 % against a chance of about 17 %. A tag-style prompt ("D minor, bpm") gave 1 of 6 stems: no gain. Do not redo for the key; pick the stem that passes, cue a scene whose three stems all miss with `--bed` (no tonal claim) or from a bank, and leave the rest to the owner's listen. Stems run 0.03 to 0.08 s shorter than the plan seconds.
- **Disk.** A scene's three stems are 20 to 40 MB of wav. When free disk is under about 500 MB, commit the metadata only (the request, the build manifest, the import record) and leave the wavs untracked; the outputs also sit in the request's private R2 prefix.

## Changing a confirmed pack (cascade)

Editing `references/style-packs/<id>.json` changes the pack's sha. The title's `treatment+style_pack` must be re-confirmed (`make-confirm --slot treatment+style_pack --record --sha <the proposal's sha> --by owner --quote "<the owner's words>" --choose <id>`), and that puts `cast` and `score_arc` back to `proposal`: the owner re-confirms both (`make-confirm --slot cast|score_arc`) before any `cue` or cast-priced step. So: finish and import every job that needs a confirmed arc first, then change the pack. Update the pack's sha in `tests/fixtures/stylepacks/proposals/*.golden.json` (all six name it) and in the `.agents` mirror; do not touch `tests/fixtures/p5/frozen.json` (pinned by `test_frozen_file_is_unchanged`; its quote tests pass with a changed pack). A pack prefix that asks for "maps" and "papers" draws lettered maps whatever "blank unlettered" says; adding words to the prefix is not a cure for pseudo-text (LR-007): reject a still with legible gibberish, keep the earlier pick, or route the shot to a hosted clip or a retouch.

## make-confirm: the owner's command

`make` proposes (event `make/input_proposed`, one per new proposal file under `<root>/make/inputs/`). The owner
confirms with `make-confirm`, in three steps and in this order; each is refused until the earlier one is confirmed:

1. `eav make-confirm --root R --slot treatment+style_pack [--record --sha S --by OWNER --quote "words" [--choose PACK]]`
   One approval binds both the treatment and the style pack hashes. `--slot treatment` and `--slot style_pack` are
   aliases of it. `--choose <pack id>` is required when the treatment proposed none, and may override.
2. `--slot cast [--record ...] [--choose "<speaker>=<roster label>,..."]`. `--choose` only fills speakers of an
   incomplete cast, and every missing one; a voice outside the roster is refused.
3. `--slot score_arc [--record ...] [--choose vcsl|ace-step]`.

Without `--record` it only prints the proposal and the exact command with its sha256 (read-only). `--record` is
owner-only: it writes the event `make/input_confirmed` bound to that sha256 (with `by`, `quote` and the optional
`chosen`). Consumers read the confirmed input through `makeinputs.resolved()` / `resolved_doc()`, never the proposal
file or the state file; `makeinputs.require` refuses an unconfirmed proposal naming the exact command. A proposal
edited after the owner confirmed it, a changed roster, plan, pack or upstream input reopens the wait. **`make` never
runs `make-confirm` or passes `--choose`**; a proposal is never a decision.
