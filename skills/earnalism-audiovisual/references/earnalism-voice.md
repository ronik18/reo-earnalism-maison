# The Earnalism Voice

One recognisable narrator per language, in every film and reel. It is a **fixed preset
plus a direction method**, not a new voice.

## Identity

| Language | Profile | Preset (byte-for-byte from the roster) |
|---|---|---|
| English stories | `en_tisha` | `en_tisha::story` |
| Bengali stories | `bn_arnav` | `bn_arnav::story` |

The roster is `skills/earnalism-audiobook-go-live/references/final-voice-roster.json`
(Indic Parler-TTS `ai4bharat/indic-parler-tts` at revision
`7b527af5ee8ed1f9a28d80b19703ed9bb8ba10ca`). `eav.cli plan` copies the preset
description into `plan.json`; `job narration` sends it unchanged, together with the preset's pinned generation
settings (e.g. `temperature: 0.91` for both story presets), which reach Parler's
`generate` call and are recorded in the job's build manifest and output model info. Explicit owner routes
(e.g. `en_raghav` for an English male narrator) still apply; ask, never substitute.

## Multi-voice casting (owner decision, 28 Nov 2026)

A title with `specs/cast.json` (schema `eav.cast/1`: narrator gender and rationale, the
characters and their genders, and for every unit with speech its text cut into narrator /
character segments) is narrated by several voices. A title without one (e.g. বিচারক) is
single-voice exactly as above: its `job.json` is byte-for-byte what it was, and
`references/voices.json` is never read.

- **Model.** Still `ai4bharat/indic-parler-tts` at the pinned revision, with the plan preset's
  generation settings for every voice. Its Bengali speakers: male Arjun, Tapan, Arnav; female
  Aditi, Rashmi, Riya.
- **Voices.** `references/voices.json` names the owner's pick, `male` / `female` =
  `[primary, secondary]`, each with its full description: the `bn_arnav::story` wording with the
  speaker's name substituted (`description_template`). Until the owner picks it holds the
  placeholder, and `job narration` refuses every cast title: "voices not chosen yet — run the
  audition".
- **Rules.** The narrator takes its gender's primary (`narrator_voice: "secondary"` in
  cast.json makes a story use the other one, so stories can alternate). A character never shares
  the narrator's voice: a character of the narrator's gender takes the other voice of that
  gender; a character of the opposite gender takes that gender's primary.
- **Stale casts are refused.** At job build the cast is checked against the CURRENT source and
  voice units: title, `source_revision` and `source_sha256` of the current source, every unit key
  a current unit, segments joined equal to the unit text exactly, known speakers, no empty or
  letterless segment, no adjacent segments of one voice, no narrator-only unit. After a
  rebase-source the cast is re-annotated before any multi-voice job is built.
- **Job rows.** Every unit carries the narrator's description and `voice`; a cast unit also
  carries `segments: [{text, description, role, speaker, voice}]` and `job.json` a `cast`
  summary (cast sha256, narrator voice, character -> voice). The forecast counts one item per
  Parler generation (one per segment), and chunks end on unit boundaries.
- **Runner.** The narration cell generates each segment separately with its own description
  (segments are batched like units) and joins a unit's segments into the one `<unit_key>.wav`
  with `eav.narration_join.join_segments` (embedded in the notebook): 150 ms of silence between
  segments and 5 ms fades on the touching edges only (no click); the unit's own start and end
  stay dry. So unit keys, measured timing and the Maison reader sync are unchanged. Each joined
  unit's per-segment seconds go to `progress.jsonl` and the output `manifest.json`
  (`segment_seconds`), which `import` checks and records.
- **QC.** The truncation check measures a joined unit per segment (from that report, when it
  matches the WAV's length within 0.25 s), each against its voice's median (the job median for
  a voice heard in fewer than 5 rows), so a segment cut off inside a joined unit is caught; the
  owner accepts or redoes the unit (`--accept-qc` / `--redo-units` name the unit once).
  `--redo-units` copies the rows, segments and descriptions unchanged.
- **Provenance.** Film `timing.json`, the film artifact and bundle-audio `timing.json` record
  the cast and, per unit, the voice of every segment (`unit_voices`). `status` shows the cast in
  use: narrator voice, character voice map, segmented units.
- **Audition.** `audition --root <dir> --rates <rates.json> [--from <title>]` builds narration
  job `audition-<hash>` (target `audition`; forecast, caps, ledger and modal-request like any
  job) in which all six speakers read the same three short passages of that title's story: its
  first narration-only sentence of 60-160 characters and its first male and female line of
  dialogue of 20-160 characters. It never narrates a title. After import the takes are copied to
  `audition/<job_id>/<Speaker>/<passage>.wav` with `listening-set.json`, and per-speaker
  seconds, rates and truncation suspects are printed. The owner listens and records the choice.
- **English voices (Aesop's fables, spec 2026-11-29 §7).** An English root with `specs/cast.json`
  reads `references/voices-en.json` instead (`eav.cast.voices_path(language)`; the plan language
  picks the file, `cast.LANGUAGES = ("bn", "en")`); Bengali roots read `references/voices.json`
  exactly as before, and their tables, job rows and job ids are unchanged. Its speakers are the
  model's English ones: male Thoma, Raghav, Kabir; female Mary, Tisha, Priya (the model card states
  no genders: assumed, risk R4, confirmed by listening). `description_template` is the
  `en_tisha::story` wording with the speaker's name substituted. It starts as `status:
  "placeholder"` with `measured_wpm: null`; Claude picks the English cast from the English
  audition (owner decision 28 Nov 2026: Claude picks; the owner hears the result) and records
  `chosen_by`, `audition_job_id`, `male` / `female` as [primary, secondary] and `measured_wpm`
  (the median words per minute of the chosen voices' takes, for `plan --wpm`). A Bengali speaker
  in the English file, or an English one in the Bengali file, is refused. `eav audition` runs in
  any root whose language is `bn` or `en` (any other is refused), with that language's six
  speakers, and `--from` must name a title of the same language. English cast files carry
  `tone`, so the expressive layer and the quality score gate (≥ 80) apply to them.

## Expressive layer (owner request, 28 Nov 2026)

"Special attention to the pause and punctuation and overall breathing and naturalness ... clarity,
expressive texture, emotion-aware and intelligently themed as per the content." It applies only to
a title whose `specs/cast.json` carries the optional `tone`; a cast without it, and every title
without a cast (e.g. বিচারক), is narrated exactly as above (job.json byte for byte). The schema
stays `eav.cast/1`. All wording and numbers are data in `references/expressive.json`
(`eav.expressive`), reviewable and deterministic. English titles use `references/expressive-en.json`
(`eav.expressive.load(language="en")`): the same quality clause, tone values, moods, emotions,
pauses, segment gaps and room tone, with the templates "with a natural Indian English accent" in
place of "in fluent, natural standard Bengali" (English punctuation is the same set: `?!`, a
trailing `...` `…` `—` `–`, closers including `"`).

- **cast.json fields.** `tone: {pace: slow|moderate, expressivity: "slightly expressive" |
  "expressive", atmosphere: 2-6 English words, rationale}`; `narration_moods: {unit_key: happy |
  sad | anger | fear | surprise | disgust}` for narration lines that clearly depart from calm (at
  most 40% of the lines; calm is the default and never listed); `emotion` on every character
  segment: conversation | happy | sad | anger | fear | surprise | disgust | command | neutral (the
  model's Bengali emotion prompts plus `conversation`). Narrator segments take their unit's mood,
  never an `emotion`. Moods or emotions without `tone` are refused, like any stale cast.
- **Descriptions.** Composed per line from the voice, the tone, the role and the mood/emotion:
  narrator `"{speaker} narrates a {atmosphere} story in fluent, natural standard Bengali, in a warm,
  clear voice with a moderate pitch and {expressivity} intonation, {mood phrase}, at a {pace} pace."`;
  character `"{speaker} speaks in fluent, natural standard Bengali in a {emotion phrase}
  conversational tone, with a moderate pitch and {expressivity} intonation, at a {pace} pace."`;
  both end with the approved quality clause unchanged ("very clear audio", "very close up", "no
  background noise"). A mood or emotion entry may raise expressivity or set the pace (e.g. sad
  speech is slow). Every job row records its description and its `mood` / `emotion`.
- **Pauses.** Each unit's pause is chosen at job build and recorded in its row (`pause_after_ms`,
  `pause_rule`): clause split 150 ms; sentence end `।`/`.` 450, `?`/`!` 550, a trailing `—` `–` `…`
  `...` 650 (closing quotes set aside); paragraph end 900; scene end 1300; heading 1400 (the
  largest that applies); +150 ms where the voice changes across the unit boundary (into, out of or
  between speech); then a deterministic ±8% jitter seeded by the unit key. Inside a joined unit the
  gap between segments is 220 ms, or 120 ms when neither side of the boundary is punctuation
  (`segment_gaps_ms`). Film and bundle-audio take the pauses from the job rows, so the edit and the
  record agree.
- **Room tone.** Every pause of such a title is a soft room-tone bed instead of digital silence:
  deterministic splitmix64 noise smoothed by a 0.5 ms Hann kernel, -62 dBFS RMS, 10 ms raised-cosine
  fades (`eav.narration_join.room_tone`), seeded per gap from the unit key: between segments in the
  runner, between units in `film.narration_track` (film and bundle-audio chapters). Loudness and
  true-peak gates (`eav.mix`) and preview cut points (`voice_unit_pauses_ms`, measured timing) are
  unchanged; silencedetect still finds the pauses (room tone is far below -35 dB).
- **Tidy and levelling (mix only; takes on disk are never changed).** Parler pads each take with up
  to ~1.6 s of near-silence at both ends and sometimes stalls 2-5 s inside a line, which turned the
  table's pauses into 2-4 s of dead air. `film.narration_track` (expressive titles) cuts each end to
  60 ms of the take's own quiet and shortens any quiet run inside a take to 600 ms
  (`narration_join.tidy`, frames below -50 dBFS), then moves each line's speech level (each voice
  segment of a joined unit on its own, `narration_join.segment_spans`) toward the story's median,
  leaving 2 dB of its own difference, lifting at most 12 dB and cutting at most 24 dB (Riya came out
  ~20 dB hotter than Aditi), peak never above -1 dBFS (`narration_join.level_gain_db`). Both are recorded in `timing.json` `expressive.tidy` and
  `expressive.levelling`. Titles without `tone` (বিচারক) are mixed exactly as before.
- **Overlong check.** Import also lists `suspect_overlong` units (advisory): speech (padding cut)
  slower than 0.55 x the voice's median chars/s, or an unsegmented line with a 1.6 s silence inside
  it (`qc.overlong_suspects`): repeated, babbled or stalled takes. Redo them with `--redo-units`.
- **Quality score.** Every expressive narration is scored and looped to ≥ 80 before it is used:
  see "Quality score (gate ≥ 80)" below.
- **Provenance.** `job.json` `cast.expressive` (table sha256, tone, mood count, room-tone settings);
  film and bundle `timing.json` `expressive` (tone, room tone, per-unit pause rule and segment gaps)
  and `unit_voices` with each segment's description and mood/emotion.
- **Style audition.** `audition --style-audition [--from <title>]` renders four of the story's own
  lines in the chosen voices with their composed descriptions (calm narration, a sad/fear
  narration line, two character lines with different emotions) as job `style-audition-<hash>`
  (target `audition`, same forecast, caps, ledger and modal-request flow), so the owner hears the
  layer before the full run.

## The performance we want

Warm, intimate storyteller. Unhurried (about 115–130 wpm). Quiet wonder. Drops pitch and
slows slightly for reveals. A brief held breath before a turn. Dialogue coloured by small
shifts of pace and intensity, never by character impersonation.

## How we get it (only controls Parler really has)

1. **Description.** The preset, plus at most one appended clause of ≤ 12 words
   (`--clause`), and only where the preset's qualification allows it. Example clause:
   "slightly slower, hushed, for the reveal". The CLI rejects longer clauses.
2. **Sentence grouping.** One voice unit per sentence (`eav.voice.voice_units`); the
   scene plan keeps paragraphs and turns together. Indic Parler-TTS stops every
   `generate()` at about 30 s (measured 30.2 s; the story voice speaks about 11–12
   Bengali characters a second), so no unit is longer than `MAX_UNIT_CHARS = 200`
   characters (about 18 s), in every language. A longer sentence becomes several
   ordinary units. It is split only at clause punctuation (`;` `:` `,` `—` `–`, a danda
   or double danda inside it), after the whole punctuation run (e.g. `;—`), whether or
   not a space follows, at the point closest to the middle that leaves both parts within
   the limit, else the one closest to the middle, recursing on each part. A space is used
   only inside a stretch with no clause mark that is itself longer than the limit (again
   closest to the middle). Never inside a word or a number; every part keeps its exact
   characters, and the parts with their original separators (a space, or nothing after
   unspaced punctuation) rebuild the sentence byte for byte. Unit keys stay
   `<scene_id>-NNN` in order.
3. **Pauses in the edit, once.** Colab writes dry per-unit WAVs with no added silence (inside a multi-voice unit only the fixed 150 ms between its segments, below);
   `eav.film.narration_track` is the only place pauses are inserted, so measured unit ends
   are speech ends. 150 ms after each part of a split sentence (`CLAUSE_PAUSE_MS`; its
   last part keeps the sentence's own pause), 400 ms between sentences, 800 ms at a
   paragraph end, 1200 ms after a heading; in a reel, 400 ms between lines (Squint
   pacing). Silence is never added anywhere else, and a held breath is never written as
   spoken text.
4. **Context.** Read the whole work first and keep the context map from
   `earnalism-audiobook-go-live/references/narrative-performance.md`: who speaks, what
   turns, where the reveal lands, how it ends. A suspenseful word does not make a calm
   paragraph frightening.

## Never

- Add, drop, repeat or reorder words. Stage directions are never spoken.
- Re-audition, clone or retrain voices; reopen speaker search (the one exception: the
  owner-ordered multi-voice audition above, among the model's own named speakers).
- Claim a listening result from a waveform, ASR score or a successful run. Owner review
  of the first package is the title's listening assessment; other dimensions stay
  `unassessed`.

## Dry first, then measure

Narration is generated dry, imported (hash-verified), frozen, and only then measured
(`film.narration_track`, ffprobe durations). Score and pictures follow measured timing;
they never move a word.

## Cut-off narration (suspect_truncated)

A unit WAV is `suspect_truncated` when it lasts at least 29.0 s (`eav.qc.TRUNCATION_CAP_S`)
or its characters per second exceed 1.6 x the job's median (`eav.qc.CPS_RATIO`): Parler
stopped and text was probably lost. The ratio test (and the median) leaves out units under 40
characters (`eav.qc.MIN_RATIO_CHARS`: their rate is mostly breath); a unit with no audio is always
suspect. `import` lists them (advisory: the import stands), `qc` lists them in
`qc/report.json`, and `film`, `bundle-audio` and the reel assembly (`reel N`) refuse to build
from narration holding one until the owner has listened and names it with
`--accept-qc <unit_key,...>` (recorded with the film / bundle / reel). Only keys on the current
suspect list are accepted, so an acceptance never covers a later regeneration. Otherwise
voice just those units again, never accept unheard:
`job narration --root <dir> --rates <rates.json> --redo-units <job_id>:<unit_key>[,<unit_key>...]`
(`<job_id>` is the imported film narration job, or the chunk that holds the units; the refusal
prints the exact command). It builds `<job_id>-u<k>` with only those units and the source job's
own text, voice description, generation settings, batch and model, forecast, cap-checked and
reserved like any job (Colab, or `modal-request <id> --colab-units 0`). Its `import` measures each
new take against the source job's median: a take that passes supplies that unit to film,
bundle-audio and preview in place of the old one (record event `narration/unit_replaced`; the
source job stays the current narration, the old take stays on disk, and films or bundles built
before are no longer current); a take still suspect is recorded (`narration/unit_redo_suspect`)
and the unit keeps its take and its flag. `status` lists both. `retire <redo job>` reverts the
unit to the take used before it.

## Quality score (gate ≥ 80)

Owner goal (28 Nov 2026): at least 80.0/100 for every title before it goes live, reached
proactively. `eav score <job_id> --root <dir>` (`eav.quality`) scores the current takes of a film
narration job or chunk group (redone takes included, exactly as film and bundle-audio use them),
each line measured as its mix plays it: for an expressive title after the tidy and levelling above,
otherwise raw. Seven categories, 100 points: truncation 30 (no speech, at the ~30 s cut-off, or speech
faster than 1.6 x the voice's median chars/s), pacing 15 (rushed > 1.3 x, dragging or an extra sound
< 0.6 x), level 15 (6 dB off the voice's typical level, or an 8 dB jump from the previous line),
clipping 10, dropout 15 (a silence over 1.6 s inside the line), abrupt end 10 (the take's last frame
above -28 dB) and edges 5 (over 0.8 s lead or 1.5 s trail). Each category loses its weight linearly as
the share of its flagged lines goes from 0 to 4 % (1 % costs a quarter). Medians are per voice, from
single-voice lines of at least 40 characters; the rate tests judge lines of at least 25.

- **Output.** `quality/<job_id>.json` (`eav.quality/1`: score, categories, lines, minutes, voice
  medians, flagged lines with their reasons and the sha256 of every take scored) and a record event
  `quality/scored` (score, categories, json sha256, the takes' set sha256). It prints the lines
  grouped by action: `redo` (truncation, pacing, dropout, abrupt end: a new take fixes them) and
  `listen` (level, clipping, edges: the mix handles them).
- **The loop.** `import` scores an expressive job as soon as its whole group is imported (and again
  after each redo import; advisory, the import stands). Below 80 the `Next:` line names one
  `job narration --redo-units <chunk>:<keys>` per chunk; `score <job_id> --redo --rates <rates.json>`
  builds them itself. Run and import them (Colab, or `modal-request <id> --colab-units 0`), then
  `score` again, until ≥ 80. A unit already in a pending redo job (built, not imported or ended) is
  never built again; a unit gets at most 3 redo rounds (imported redos plus pending ones), then it
  is a `listen` line ("redone 3 times").
- **The gate.** `film`, `bundle-audio` and `preview` refuse an expressive title whose latest score
  of the job is missing, stale (scored against other takes: the set of take sha256 differs) or below
  80; the Stop names `score <job_id> --redo`. Owner override: `--accept-score <score>` naming the
  exact current score (recorded as `quality/accepted`, and in the film artifact, bundle event and
  preview record), only after listening to the flagged lines. Titles without `tone` (বিচারক) are
  never gated and behave exactly as before. `status` shows each job's latest score.
- **What it is not.** The score is signal-level: it cannot hear a mispronounced, wrong or repeated
  word, the wrong emotion or a voice mix-up. It finds lines worth redoing; the owner's listen of the
  first package stays the final approval, and every other dimension stays `unassessed`.
