# The Earnalism Voice

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

One recognisable narrator per language, in every film and reel: one chosen voice per title, driven by a
direction method, never a different voice per scene.

## Current standard (owner, 26 and 27 November 2026): Eleven v4, passages, redo only failures

The owner rated the first বিচারক film's narration 6/10, "mechanical/robotic texture in specific
areas ... make it fully natural human, dramatically expressive and story-telling". The narration
standard now is:

1. **Model: Eleven v4** (owner choice, 26 Nov), the title's owner-picked voice (বিচারক: "Subhajit –
   Grounded Bengali Storyteller", `j5PhP1QJv2DvlhRv3mEv`; The Selfish Giant: "Sakshi – Warm Bedtime
   Storyteller", `XdbTvfQSkW1sgZYKdZdF`). Credits only, within the 24 Nov limits below.
2. **One take per passage of 15–30 s**, split at sentence or paragraph ends, never mid-sentence, a
   tagged script and take per passage. At most **one audio tag per sentence**; carry the previous
   passage's mood tag across the join; **never open a passage on a bare `[softly]`** (start on the
   words, or on a tag that sets a mood the whole passage keeps). Tags describe delivery only, never
   action or sound.

**Built (Task 13): Eleven v4 passages, imported, checked and joined.** The v4 model id is not hard-coded:
the title keeps it in its voice settings, `<root>/voice.json` = `{"model_id": "<the Eleven v4 model id the
owner chose>"}`, and `import-take` accepts that exact id (and `eleven_v3`); any other model stops. With the
v4 id, `import-take` takes **per-passage** files instead of one take per scene:

```
python3 -m eav.cli split-passages film-01 --root <root> --out <scripts dir> [--cps 13]
# tag each <scene>-p<NN>.txt, generate one take per passage, download as <scene>-p<NN>.mp3
python3 -m eav.cli import-take film-01 --root <root> --scripts <scripts dir> --audio <takes dir> \
  --engine elevenlabs --model <model_id of voice.json> --voice-id <id> --voice-name "<name>" \
  --credits <credits used> [--cps 13] [--profile voicecheck-profile.json]
```

`split-passages` cuts each scene at sentence (`eav.text.sentences`) or paragraph ends into passages of about
15–30 s (never mid-sentence; a sentence over 30 s stays whole; a paragraph or heading boundary stays a blank
line; passages joined give the scene text back exactly) and refuses to overwrite a file. The length is
estimated at `--cps` characters per second: the default 13 is a **documented estimate** (about 120 words/min,
the plan's default rate, at ~6.5 characters per Bengali word), not a measurement, because no real v4 take is
on record yet. `import-take` imports every scene whose `<scene>-p01.txt` is present, or only `--scene ID`;
a scene wav placed by hand blocks only that scene (it is skipped, or refused with `--scene`; never
overwritten). Per passage it checks the tagged script (words exactly the book's in order; at most one audio
tag per sentence; no passage but the last ending mid-sentence; a passage opening on `[softly]` only when
that is the mood carried from the passage before; a passage after one that ended in a mood tag must open
on a mood tag, the carried one or a deliberate new one; `[pause]` tags set no mood), runs `retime` (pauses
matched to the script's punctuation by position; an unpunctuated breath keeps its place and length), then
`voicecheck` against the film's profile
(`film/film-NN/voice/passages/voicecheck-profile.json`, measured on the first run and reused on every redo,
or `--profile`; the join check compares each passage with the one before it). The expected duration of a
passage is its characters divided by **the run's own median measured rate** (characters per second of the
run's retimed passages), so only a passage out of pace with its run (truncated, runaway) misses `duration`;
a run of fewer than 3 passages has no such rate: it uses `--cps` and reports `duration` as a warning, not a
failure (a uniformly mis-paced scene is then not caught on length; the other gates still apply). **A scene
with a failed passage is not joined**, with the passages and failure codes listed (the other scenes of the call
still are): regenerate only those passages from the same tagged script, download over the old
`<passage id>.mp3` and rerun the same call. **At most 3 different takes of a passage**: after a third failed
take the tool stops asking for regeneration and holds the passage for an independent review, which reads its
`voicecheck.json` values (and listens through a validated audio check where one exists) and either rewrites its tagged script or has it joined with
`--accept <passage id>="<reason>"` (recorded in the passage manifest and the `passages_checked` event; an
accepted passage is joined but never counted as a pass). **Credits:** every run, passing or failing, records a
`passages_checked` event with its `--credits`, so on a redo give the credits of that regeneration only (the
account sums the events; the plan's included credits are the limit, owner 17 Dec 2026). When a scene passes it is joined to
`film/film-NN/voice/<scene>.wav` (the file `cue` reads; `film --shots` and `cue` need no narration job): the
seam between passages is the take's own room tone (`eav.retime.room_tone`, −62 to −68 dBFS) sized by the
punctuation that ends the passage (`।` or `?` 0.8–1.0 s, `!` 1.4–1.6 s, before a heading 2.5–3.0 s, each
varied ±15% by a draw seeded with the passage id, as `retime` does), joined by 40 ms equal-power crossfades
(the binding 30–50 ms), the take edges beside it cut back to 80 ms of speech with room tone under them, so no
digital zero is left. The scene opens on room tone with its first word 0.85 s in (R9's 0.5–1 s breath) and
ends with 2 s of room tone after its last word (the room for R4's J/L-cut); the manifest records each
passage's offset on the scene, which `scene-timing` uses to place the measured clauses for `plan-shots`. Beside each wav
`<scene>.passages.json` records the model, the sha256 of `voice.json`, voice, credits and the sha256 of every
script, take and retimed passage; the record gets `passages_checked` and `passages_joined` events and
`scene_voice` and `passage_manifest` artifacts. `voice.json` may not name `eleven_v3` (that model is the
one-take route and never needs the file), and a malformed `voice.json` does not block that route. Passages
serve film scenes, not reels (a reel stays one `eleven_v3` take). **An already-retimed take** (an
owner-endorsed take such as বিচারক scene 14's v4 take) is imported with `--no-retime`: its pauses are kept as
they are, and the flag is recorded (`"retime"` in the passage manifest and the `passages_checked` event,
`retimed_by_import: false` per passage); retiming a retimed take again would move its pauses. The bound
Eleven v4 model id is `eleven_v4` (owner, 27 Nov): `voice.json` is `{"model_id": "eleven_v4"}`.
**One-take-per-scene `eleven_v3` import is unchanged** (the 24 Nov route below). Not certified: the judgement that a passage sounds natural stays
with `voicecheck` and an independent review (a validated audio check where one exists).

3. **One take, redo only the failures** (owner choice, 26 Nov; best-of-three costs 45k credits per film
   and was rejected). Budget about 15,000–20,000 credits per 20-minute film (v4 costs about one
   credit per character: a 47 s Bengali scene take is about 656). A failed passage is regenerated from
   the same tagged script (or a corrected one) as a new generation within the plan's included credits
   (a plan resets on the 23rd), never "retried" blindly.
4. **Pauses are re-timed by punctuation (`retime`)** and filled with real room tone.
5. **The redo gate (`voicecheck`)** decides which takes are redone; an independent review of the film decides the rest.

### `retime`: pauses by punctuation, room tone, no digital zero

```
python3 -m eav.cli retime <take.wav> <out.wav> --text <script.txt> [--seed N] [--cuts t1,t2,...]
```

Finds the take's own pauses (silencedetect) and matches them **by position, never by order alone**, to
the punctuation of the script text (`eav.retime.match_pauses`: a monotonic alignment proposes pairs from each
mark's character offset over the take's speech time, a long pause being likelier punctuation than a breath; each
pair is then accepted only within 10 characters at the local speaking rate between its neighbours, 0.3–0.6 s, or
1.5× that for a pause already as long as its punctuation pause; a mark with no pause in its window stays unmatched
and is reported, never filled from a breath; audio tags are ignored; a run of marks counts once, as its
strongest). A pause no mark explains is an **unpunctuated breath: it keeps its place and length** (in-order
mapping once gave the breath after "তাহা" the 1.6 s pause of "নাই!" in scene 14). Each matched pause is set to
a seeded target: comma `,` `;` `—` 0.40–0.55 s; `।` or `?` 0.8–1.0 s; an emotional `!` before a turn
1.4–1.6 s; scene break 2.0 s; a পরিচ্ছেদ heading 2.5–3.0 s before and 1.5 s after. Each length is
varied ±15%. Each pause keeps 40 ms of the original at both sides, the middle is the take's **own room
tone** (level-matched −62 to −68 dBFS; a synthetic −65 dBFS floor if the take has none), joins are
40 ms equal-power crossfades. **Digital zero is never allowed.** `--cuts` maps old-timeline cut
times (e.g. unit boundaries) into the new timeline. The measured, re-timed timing then feeds
`plan-shots` and captions.

### `voicecheck`: the automatic redo gate

```
python3 -m eav.cli voicecheck take1.wav take2.wav ... --expected 47.2,52.0 [--profile voicecheck-profile.json] [--prev-tail prev.wav] [--out DIR]
```

Without `--profile` it measures the book's running medians from the given takes and **saves
`voicecheck-profile.json`**; **every redo run must pass `--profile`** (otherwise the redone takes
would redefine "normal"). It writes `<take-stem>.voicecheck.json` beside each take (or in `--out`)
and prints PASS or `REDO <codes>` per take (the saved profile is measured from all the takes given, failing takes included, and same-named takes from different folders share one result file under `--out`); **it exits 1 if any take fails**, and the `Next:` line says
to regenerate only those and rerun with the profile. Checks (codes in brackets):

| Check | Limit |
|---|---|
| duration | within ±12% of expected (`duration`) |
| median pitch | within ±1.5 semitones of the book median (`pitch_median`) |
| pitch spread | 10th–90th percentile at least 3.0 semitones (`pitch_spread`; uncalibrated: warning) |
| monotone | no more than 20% of 2 s windows with spread under 1.5 semitones (`monotone`; uncalibrated: warning) |
| breath | no stretch over 9 s without a pause of 0.15 s or more (`no_breath`; uncalibrated: warning) |
| tail | last 50 ms no louder than −50 dBFS (`tail`; uncalibrated: warning) |
| brightness | within ±2 dB of the book median (`brightness`) |
| spectral jumps | within 1.5× the profile, floored at 0.1 per speech second (`jumps`) |
| clicks | no more than 0.2 per second (`clicks`; uncalibrated: warning) |
| digital zero | no run over 50 ms (`digital_zero`) |
| join | with `--prev-tail`: within ±1.5 LU and ±1.5 semitones (`join`) |
| true peak | below −0.1 dBFS (`true_peak`) |

**Uncalibrated absolute limits are warnings (owner ruling, 27 Nov final review).** pitch spread, monotone, breath,
tail and clicks are fixed numbers that no accepted v4 take has calibrated: the owner-endorsed scene 14 v4 take
runs 9.012 s without a pause in a clause the book prints without one. Until the profile carries a calibrated
limit for a code (`"calibrated_limits": {"no_breath": 9.5, ...}` in `voicecheck-profile.json`, written only after
the owner has listened to accepted v4 takes), exceeding it is a WARNING printed with the measured value and the
limit (`warnings` and `warning_values` in the result), never a redo and never a credit-spending regeneration,
exactly like the words check's provisional ceiling. The profile-relative checks, duration, join, digital zero and
true peak stay redos.

**ElevenLabs takes use their own limits (owner ruling 2 Dec 2026, `voicecheck.check(..., engine="elevenlabs")`, which
`import-take --manifest` applies to every take and spoken frame).** The limits above are Parler's; v3 emotion tags move
pitch and brightness on purpose (the 74 thakurda takes: median pitch deviation 1.0 st, max 4.45; brightness up to 7 dB). Only
what no listener forgives blocks: a wrong voice (`pitch_median`: the take's median more than 8 st from its voice's profile),
`clipping` (more than 8 full-scale samples), a dropout (`digital_zero`), truncation or a runaway (`duration`: over 2x the
expected seconds + 4 s, or under 0.55x and at least 1 s short), `silent` and `corrupt` audio (`voicecheck.ELEVEN_LIMITS`). Pitch (1.5 st), brightness
(2 dB), join and jumps beyond the Parler numbers are recorded as `takes[].voicecheck.flags` `[{code, t_s, value}]`
(t_s: seconds into the take) and listed in `bundle-audio --review`'s `review.json` (`voicecheck_flags`, with
`unit_key` and `start_s` in the mix) for the independent review of the whole mix, which is the gate; the mix normalises loudness.

One narration feeds both the film and the audiobook, so the stricter audiobook limits (joins 1.5 LU
and ±1.5 semitones, 30–50 ms crossfades) apply to both. Measurement is not listening: a PASS means
"not flagged", and the independent review is the listening assessment (see Never).

**Word check (built, Task 14; failure code `words`).** A Whisper (MIT) transcript of each take is compared with
the book's untagged source text, to catch dropped, added or misread words that tags and punctuation hide.
`import-take` still refuses a script whose words differ from the book; this checks the *audio* against it.

- *Transcript.* Run `software/eav/templates/words_cell.py.txt` in a free Colab runtime over the downloaded takes
  (not the retimed ones). It is a stand-alone cell, not a job kind (no ledger units, no forecast), and reads
  the model card's licence at run time (`mit` or `apache-2.0` only). It writes `transcripts.json`: per take stem,
  the sha256 of the take file and the text, plus the model repo, revision and licence.
- *Compare.* One take per scene: `eav voicecheck <take...> --expected S --transcripts transcripts.json
  --sources <folder of <take-stem>.txt, the untagged book text>`. Passages (`import-take --transcripts
  transcripts.json`, keyed by passage id; the source is the untagged passage text). Both write the result
  into `<stem>.voicecheck.json` (`metrics.words`: cer, threshold, provisional, model).
- *Measure.* Character error rate (Levenshtein distance / source length) after normalising both texts: Unicode
  NFC, lower case, Bengali digits to ASCII, ZWNJ/ZWJ and all punctuation (`।`, `॥`, quotes, dashes) removed,
  whitespace collapsed.
- *Threshold.* `words` fails (REDO) when the CER exceeds the median CER of the book's accepted takes plus
  0.05 (`voicecheck-profile.json`: `words_cer_median`, `words_cer_n`, `words_cers` by take). Accepted means a
  take that passed every check with its words checked and within the limit: failing, warned and not-run takes
  never enter the median, and a redo's newly accepted take replaces its own entry. Until three accepted takes
  carry a transcript, the absolute ceiling 0.15 is uncalibrated, so exceeding it is only a WARNING (`warnings:
  ["words"]`, `provisional`, printed with the CER): listen to that take, it is not a redo. Both numbers are
  estimates; re-tune after the first real takes.
- *Not run is not a pass.* A take with no transcript, no source text, or a transcript made for different file
  bytes is recorded as `metrics.words.run: false` and `"not_run": ["words"]`, `pass` is `null` (never `true`),
  and the CLI prints that the word check was not run. It is not a REDO either. Do not claim a word check for a
  take that has no `words` result with `run: true`.
- *Which file.* The sha256 is of the file bytes the cell read. Transcribe exactly the files you later pass to
  `voicecheck` (or put in `import-take --audio`): the ElevenLabs mp3 as downloaded, with no conversion or
  re-export. A transcript of other bytes is not applied and the CLI warns "made for different file bytes". The
  standalone `--sources` text may carry audio tags: they are stripped before the CER.
- *Limit.* Whisper's Bengali is imperfect: a `words` failure is a prompt to listen to that take, a clean
  result does not replace the independent review.

## Scene voice from the approved narration (decision C, 30 Nov 2026; Parler or ElevenLabs)

The owner chose "C: Full films, approved Parler voice" (spec `docs/superpowers/specs/2026-11-30-parler-scene-voice-design.md`).
For a title with an approved narration, the film's voice is cut from that narration, not voiced again on Eleven v4. The narration may be Parler's expressive layer or ElevenLabs takes (the one narration of the title that also serves Listen, spec `docs/superpowers/specs/2026-11-30-elevenlabs-narration-design.md`); no ElevenLabs credit is spent for the film:
- `eav scene-voice <narration job> --root R --film N [--rates rates.json]` renders the film track once with the same
  function Listen uses (tidy, levelling, room tone), slices each scene from its first to its last unit, and adds the
  0.85 s lead-in and 2 s tail as room tone. It writes `film/film-NN/voice/<scene>.wav`, `<scene>.scene-voice.json`
  and `shots/<scene>.timing.json`.
- It refuses unless the job is the film's current narration, gated (Parler expressive, or an ElevenLabs job: `cast.gated`, a take manifest v1 or v2), scored fresh and at least 80 (and no ElevenLabs take whose voicecheck failed, unless the owner accepted it after listening; loudness is the audiobook master's gate, not this one), and the owner's
  record (`docs/OWNER_TASKS.md`) names the job id (the whole id) and the first 12 hex of the take-set digest, and,
  when `maison/narration-only-approval.json` exists, it names the job with the full digest. `status`, the cinematic
  flow and orchestrate use the same check (an owner line alone, with no approval file, counts). A job the owner's
  record names in a `- withdrawn: <job_id> (<slug>)` line (the owner's "Withdraw them", 30 Nov 2026; whole id) is never
  approved, whatever the approval file or an owner line says: scene-voice refuses it and no flow offers it. Listen's truncation
  gates apply too (exit 5): a line the score flags `truncation` or a suspect_truncated unit passes only when a validated
  audio check (or the owner) has accepted it (`--accept-qc k1,k2`, or recorded for these takes by `bundle-audio --narration-only`). A redo or retire changes
  the digest: every scene voice is then stale and `status` says to rebuild it. Unchanged takes rewrite nothing.
- Inside a unit, a clause mark is a timing boundary only where it matches a measured pause; a breath of 0.15 s or more is
  a boundary recorded `"split": "position"` (plan review checks the vo column). `scene-timing` re-derives from the manifest.
- Eleven v4 (`split-passages`, `import-take`) stays for titles without an approved narration.

## Parler route (legacy; kept for audition and Parler-only titles)

Everything from here to the owner decision is the Indic Parler-TTS route of 24 Nov. It is not the
production narration of a cinematic film.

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
The model stays Indic Parler-TTS at that revision: another model needs the owner's approval
and a licence review.

## What changed on 24 November 2026, and why

The owner heard the narration as "mechanical and robotic, lacking natural human expressive
story-telling". Three causes, all from how we drove Parler (model card
`ai4bharat/indic-parler-tts`):

1. **We asked for flat delivery.** Both story presets say "slightly expressive intonation,
   in a relaxed, even manner ... calm". Parler obeys its description.
2. **Every sentence reset.** One generation per sentence, each with the same description,
   so every sentence started from a neutral contour.
3. **We ignored the controls Parler has.** Emotion words (Command, Anger, Narration,
   Conversation, Disgust, Fear, Happy, Neutral, News, Sad, Surprise; documented for Bengali,
   unverified for English until auditioned), the recommended speakers (Bengali Arjun,
   Aditi; English Thoma, Mary), "very clear audio", and punctuation, which carries prosody.

The fix is the **storyteller style** plus **storyteller presets chosen by audition**.

## Storyteller presets (candidates until an audition picks)

`references/storyteller-voices.json` (skill-local; the go-live roster is not edited):
Bengali `arjun::storyteller`, `aditi::storyteller`, `arnav::storyteller`; English
`thoma::storyteller`, `mary::storyteller`, `tisha::storyteller`. Each asks for an
expressive, captivating storyteller: highly expressive, animated intonation with natural
rises and falls, a varied pace that slows for tender or tense moments, warm and intimate,
very clear audio, close up, no background noise. Same `temperature: 0.91` as the story presets,
so an audition compares descriptions only.

Every entry is `"status": "CANDIDATE — owner audition required"`. `job narration --voice
<preset_key>` accepts an entry whose status is `OWNER_SELECTED`, or one that an independent review in the title
root accepts from an audition (`review/independent/*.json`, subject `voice_preset` with the digest the refusal
prints; a validated audio check where one exists, else "nobody"). No person is asked to listen; production keeps
the story preset until a preset is selected.

## Audition: the required step before any voice change

This amends the old "never re-audition" rule (owner, 24 Nov 2026). A voice change is always:
audition → independent review (validated audio check where one exists) → selection → the entry is marked `OWNER_SELECTED` (the status keeps its old name; the record says who selected).

```
python3 -m eav.cli job narration --root <title root> --rates <rates.json> --audition audition.json
```

`audition.json` (passages ≤ 80 words each, supplied by the operator, e.g. from the book):

```json
{"passages": {"narration": "...", "dialogue": "...", "emotional": "..."},
 "candidates": ["arjun::storyteller", "aditi::storyteller"],
 "directions": {"emotional-001": {"emotion": "Sad", "clause": "slower, close to tears"}}}
```

`candidates` defaults to every storyteller preset of the title language; `directions` is
optional (keys are passage unit keys, `<passage>-NNN`). One Colab narration job renders the
three passages in every candidate (storyteller style) plus `control` (the current story preset,
rendered exactly as production does today). Files are `<variant>__<unit_key>.wav`, e.g.
`mary-storyteller__dialogue-001.wav`. It runs, exchanges (`exchange-stage` / `exchange-collect`)
and imports like any narration job, under target `audition`: it is never film or reel narration,
and film narration is still a separate job. An independent review hears the imported files by variant through a
validated audio check; a waveform or ASR score alone does not decide.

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
  speaker's name substituted (`description_template`). Until one is selected it holds the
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
  review accepts or redoes the unit (`--accept-qc` / `--redo-units` name the unit once).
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
  seconds, rates and truncation suspects are printed. An independent review records the choice.
- **English voices (Aesop's fables, spec 2026-11-29 §7).** An English root with `specs/cast.json`
  reads `references/voices-en.json` instead (`eav.cast.voices_path(language)`; the plan language
  picks the file, `cast.LANGUAGES = ("bn", "en")`); Bengali roots read `references/voices.json`
  exactly as before, and their tables, job rows and job ids are unchanged. Its speakers are the
  model's English ones: male Thoma, Raghav, Kabir; female Mary, Tisha, Priya (the model card states
  no genders: assumed, risk R4, confirmed by listening). `description_template` is the
  `en_tisha::story` wording with the speaker's name substituted. It starts as `status:
  "placeholder"` with `measured_wpm: null`; Claude picks the English cast from the English
  audition (owner decision 28 Nov 2026: Claude picks; since 24 December 2026 no person is asked to listen) and records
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
  (target `audition`, same forecast, caps, ledger and modal-request flow), so the reviewer checks the
  layer before the full run.

## The performance we want

Warm, intimate storyteller. Unhurried (about 115–130 wpm) but alive: the pitch rises and
falls with meaning, the pace slows for tender or tense moments and moves on in action. Quiet
wonder. Drops pitch and slows slightly for reveals. A brief held breath before a turn.
Dialogue coloured by small shifts of pace and intensity, never by character impersonation.

## How we get it (only controls Parler really has)

1. **Description.** The preset, plus at most one appended clause of ≤ 12 words
   (`--clause`), and only where the preset's qualification allows it. Example clause:
   "slightly slower, hushed, for the reveal". The CLI rejects longer clauses.
2. **Sentence units.** One voice unit per sentence (`eav.voice.voice_units`); the
   scene plan keeps paragraphs and turns together. Indic Parler-TTS stops every
   `generate()` at about 30 s (measured 30.2 s; the story voice speaks about 11–12
   Bengali characters a second), so no unit is longer than `MAX_UNIT_CHARS = 200`
   characters (about 18 s), in every language and either style. A longer sentence becomes several
   ordinary units. It is split only at clause punctuation (`;` `:` `,` `—` `–`, a danda
   or double danda inside it), after the whole punctuation run (e.g. `;—`), whether or
   not a space follows, at the point closest to the middle that leaves both parts within
   the limit, else the one closest to the middle, recursing on each part. A space is used
   only inside a stretch with no clause mark that is itself longer than the limit (again
   closest to the middle). Never inside a word or a number; every part keeps its exact
   characters, and the parts with their original separators (a space, or nothing after
   unspaced punctuation) rebuild the sentence byte for byte. Unit keys stay
   `<scene_id>-NNN` in order. An imported ElevenLabs take (the continuous style) keeps whole
   sentences: they are never split.
3. **Storyteller style** (`job narration --expressive`; opt-in, recorded in `job.json`
   `voice_style` and the record's job event; jobs without it behave exactly as before):
   - **Grouping.** Consecutive short whole sentences of one paragraph and one speaker turn are one
     voice unit (≤ 28 words, ≤ 18 s estimated), so Parler carries one contour across them.
     Never across paragraphs, headings, reel lines or a narration/quoted-speech turn, and the
     parts of a sentence split to fit the limit (2.) are never grouped. Unit texts joined with
     their separators are exactly the book's text (tested); unit keys stay `<scene_id>-NNN`, and
     film timing, subtitles and Maison audio follow the job's own units.
   - **Direction.** Each unit's description is the preset, then
     `<Speaker> speaks in a <emotion> tone.`, then one clause. Default emotion: `conversation`
     for quoted speech, `narration` otherwise. A title may carry directions written from the
     context map (`--directions <root>/directions/film-01.json`):
     `{"<unit_key>": {"emotion": "Fear", "clause": "hushed, trembling, slower"}}`. Unknown unit
     keys, emotions outside the model's list, clauses over 12 words and any other field are
     refused. Get the keys first with `job narration --expressive --list-units` (builds
     nothing). Direct sparingly: the context, not a single word, decides.
   - **Pauses** (below).
4. **Pauses in the edit, once.** Colab writes dry per-unit WAVs with no added silence (inside a
   multi-voice unit only the fixed 150 ms between its segments, below);
   `eav.film.narration_track` is the only place pauses are inserted, so measured unit ends
   are speech ends. In either style, 150 ms after each part of a split sentence
   (`CLAUSE_PAUSE_MS`; its last part keeps the sentence's own pause). Default style: 400 ms
   between sentences, 800 ms at a paragraph end, 1200 ms after a heading. Storyteller style,
   within paragraphs: 400 ms between units, 550 ms after `?`/`!`, 600 ms at a dialogue turn,
   700 ms after an ellipsis or dash (the held breath), 800 ms at a paragraph end, 1500 ms at a
   scene end; the longest applicable wins. In a reel, 400 ms between lines in either style
   (Squint pacing). Silence is never added anywhere else, and a held breath is never written as
   spoken text.
5. **Context.** Read the whole work first and keep the context map from
   `earnalism-audiobook-go-live/references/narrative-performance.md`: who speaks, what
   turns, where the reveal lands, how it ends. A suspenseful word does not make a calm
   paragraph frightening.

## Owner decision, 24 November 2026: ElevenLabs narration

The owner approved ElevenLabs (Eleven v3, his Creator plan, whose paid tier carries the
commercial licence for generated audio) as the narration engine for these and future books,
after the free Parler storyteller audition fell short of a natural, dramatic storytelling voice.

- **Credits only, never money.** Use only the plan's included credits; no top-ups, no overage, no
  usage-based billing. Owner, 17 December 2026: "Allow narration credits, consider no monthly cap but
  spend judiciously." That replaces the 24 November figure of at most 60,000 credits in a calendar
  month without asking again: there is no monthly figure now, inside the plan's included credits.
  Judicious means: read the account's usage before a batch, one generation per take, a short risky
  passage first, a title's own ceiling (its contract's `hosted_credits_max`) still binds, and every
  take's credits are logged.
- **Words are the book's, exactly.** Eleven v3 audio tags (`[softly]`, `[sad]`, `[whispers]`,
  `[trembling voice]`, `[pause]` …) are inserted between the words as performance direction;
  no word is added, dropped, changed or reordered, and tags are stripped before any text check.
- **Voice by audition.** Library storyteller voices are auditioned on the same passages; an independent review
  (a validated audio check where one exists) picks one per language. The pick is recorded here before narration.
- **Audio is fetched from `elevenlabsusercontent.com`** (allowed in this environment) and imported
  with its sha256 like every other output.
- **Owner picks (24 Nov 2026).** বিচারক: "Subhajit – Grounded Bengali Storyteller"
  (`j5PhP1QJv2DvlhRv3mEv`). The Selfish Giant: "Sakshi – Warm Bedtime Storyteller"
  (`XdbTvfQSkW1sgZYKdZdF`). Another title or voice needs a new audition and pick.

### The ElevenLabs route, end to end

1. **Units first.** `job narration --root <root> --rates <rates.json> --film N --list-units`
   (builds nothing) prints the plan's sentence units; a scene's text is its units joined by
   one space. A reel's text is its script lines (`reels/reel-N/script.json`).
2. **One tagged script per scene**, `<scene_id>.txt` (a reel: one script `reel-N.txt` for the
   whole reel). It is the scene's exact text with Eleven v3 audio tags between the words.
   Direction rules: a tag describes *delivery* (`[softly]`, `[sad]`, `[warmly]`,
   `[trembling voice]`, `[whispers]`, `[pause]`, `[long pause]`), never action, sound effects
   or stage directions (`[the giant walks in]` is forbidden); tag only where the delivery
   changes, from the context map, not on every sentence; tags never replace punctuation and
   never touch the words. Put a tag between spaces or against punctuation
   (`garden [pause].`, `“[whispers] Who`), never inside a word. Square brackets that are part
   of the book text stay exactly where they are.
3. **Generate one take per scene** with the owner-picked voice, `model eleven_v3`,
   generations 1 (never a second generation as a "retry": each one spends credits), the whole
   tagged script in one call. Read the account's usage first: the month must stay within the plan's included credits.
4. **Download** each take as `<scene_id>.mp3` (a reel: `reel-N.mp3`) into one folder, and
   note the credits the generations used (account usage before and after).
5. **Import:**

   ```
   python3 -m eav.cli import-take film-01 --root <root> --scripts <scripts dir> \
     --audio <takes dir> --engine elevenlabs --model eleven_v3 \
     --voice-id <voice id> --voice-name "<voice name>" --credits <credits used>
   ```

   (`reel-N` instead of `film-NN` for a reel.) It refuses a missing script or take, a script
   whose words differ from the book in any character once tags are removed, an unknown
   target, a target whose Colab narration job is still open (supersede or close it first) and a
   reel whose shots are already planned. It slices each take at its own silences into
   `narration/<job_id>/<unit_key>.wav` (`eav.take.slice_take`: for each join the silence
   nearest the character-proportional time, monotonic, one cut per silence, at its midpoint;
   joined, the WAVs are the decoded take sample for sample). A join with no usable silence is
   cut at the quietest 20 ms within ±400 ms and listed as **estimated** (listen there first).
   It keeps the takes and scripts in `jobs/<job_id>/` with `take-manifest.json` (sha256 of
   every WAV, take and script) and files a narration job: engine, model, voice, voice id,
   credits, estimated joins, imported, 0 Colab CU on the ledger.
6. **Then as usual:** `film --film N ...` or `reel N --plan-shots` picks it as the latest
   narration of the target. Its voice style is `continuous`: the takes carry their own
   pauses, so no pause is added inside a scene or between reel lines, and only 1200 ms
   between two scenes of a film. Timing and subtitles stay per sentence.

A take that sounds wrong is regenerated from the same tagged script and imported again as a
new job (the newer import wins); never edit or trim a take by hand.

**27 Nov 2026 amendment (cinematic standard).** The decision above stays; the owner's standard is
now Eleven v4, passages of 15–30 s, and `voicecheck` with only failures regenerated. The v4 and
passage import is built (Task 13, see "Current standard"); the route above stays as written for
`eleven_v3`, one take per scene. In either case a take's own pauses are re-set by `retime`.

**12 Dec 2026: spoken forms and retimed takes (owner narration fixes).** Use the spoken form only when the owner
asks for a word to be said differently from the edition. Record it in `specs/spoken-forms.json` (`eav.spoken-forms/1`).
Each entry is `{scene, take_id, book, spoken, caption?, why}`; `why` cites the owner's words.

`eleven reserve --spoken-forms specs/spoken-forms.json` sends the spoken text. The ledger row records the change:
`spoken.forms`, `forms_sha256`, `sent_script_sha256` and `sent_chars`. The row's `script_sha256` stays that of the
tagged book script. `eleven spoken --take <id>` prints the text that is sent.

A form with `caption` changes the film captions only once the take in use was generated with that form. Until then
the captions keep the edition's words. The edition itself and the take scripts are never edited.

A pause the owner asks for, with no change to the words, can be added to the approved take for free:
1. Render the take in use with `eav.retime.retime`.
2. Write `<take_id>.wav` and `<take_id>.retime.json` (`eav.take-retime/1`: take_id, source_audio_sha256, plan
   `[[start_s, end_s, target_s]]`, why) next to the other redo audio.
3. Run `import-take --manifest ... --redo-of <job>`. It re-renders the take, compares it sample for sample, and files
   it as a redo of the same generation with 0 credits and a `derived` record.

A take can also be cut at recorded points (root's cut_at decision, $0), for example when the slicer had exactly as
many silences as boundaries and had to use all of them. The take audio does not change.
1. Put `<take_id>.cuts.json` (`eav.take-cuts/1`) next to the take. It holds take_id, the audio_sha256 of that file,
   cuts `[{after: "<unit_key>#<segment>", at_s}]` and why.
2. Each cut must fall in a quiet frame by the slicer's own rule. Measure the pause first; never cut inside a word.
3. Run `import-take --manifest ... --redo-of <job>`. With the take in use's own file it re-slices that take: the same
   generation, 0 credits, `derived` method `eav.take.slice_take`, and boundary method `override`.

Every route above changes the take set digest. scene-voice then waits for a new independent review of the new takes.

## Never

- Add, drop, repeat or reorder words. Stage directions are never spoken.
- Change voice without an audition and a recorded selection, or reopen speaker search outside
  an owner-ordered audition (the multi-voice cast audition above is one, among the model's own
  named speakers); clone or retrain voices; use a candidate preset for production narration.
- Claim a listening result from a waveform, ASR score or a successful run. A validated audio check
  of the first package (or of an audition) is the listening assessment where one exists for the language;
  otherwise hearing is **nobody**, and other dimensions stay `unassessed`.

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
from narration holding one until a validated audio check (or the owner) has accepted it and names it with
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

- **ElevenLabs jobs** (design §9) are scored raw with their own limits (`quality.ENGINE_LIMITS`): no ~30 s cut-off; a silence inside a line is a dropout over 2.5 s (4.0 s where its take script has a `[pause]`, `[short pause]` or `[long pause]` inside the line's words, or the line opens a heading); edges over 1.2 s lead or 2.0 s trail. Weights and the 80 gate are Parler's. `score` also lists the takes' voicecheck (`takes[].voicecheck`: a take passes with no failed check, or an owner `--accept`; `pass: null` with no failure passes). A job needs no `--rates`: its redo is a take (`eleven reserve --redo <take_id>=<codes>`, then `import-take --manifest <takes-plan.json> --redo-of <job>`), printed with the flagged lines; `score --redo` (Parler's `--redo-units` builder) refuses it. A take manifest v1 (one take per scene, no per-take voicecheck) is gated and scored too but has no redo route: its flagged lines go to the owner's listen. A v1 job whose rows have no text is not scored.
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
  word, the wrong emotion or a voice mix-up. It finds lines worth redoing; the independent review of the
  first package stays the final approval, and every other dimension stays `unassessed`.

## Pause edits inside an ElevenLabs take (14 Dec 2026)

Inside a take the units abut sample for sample, so a sentence end that the voice ran on keeps its short pause
in the track. Take manifests are hash-pinned and are never edited; the fix is
`narration/pause-edits.json` (`{"schema": "eav.pause-edits/1", "edits": {"<unit>": {"add_ms": N, "reason":
"..."}}}`), which the take track (`jobunits.take_track`, through `cli._measured_track`) reads on every build.
Each edit adds `add_ms` (40–1500) of room tone after the unit, at the level of the quiet frames round the cut
(`jobunits.edit_floor_db`: the 5th percentile of 10 ms frames over 0.3 s either side, clamped −80 to −45 dBFS;
a plain RMS of the cut reads the speech decay, and a higher percentile reads a breath in the pause), so the pause grows
without a change of floor. It is refused unless the unit's gap is
`take` and its text ends a sentence (`।?!॥.` after closing quotes); a run that does not end a sentence is
never split. A bad edit stops the build, and a pause-edits file on a non-take job stops it too. Provenance
records the file's sha256 and the edits used under `take_track.pause_edits`.

Find candidates with a pause audit of the review mix (Kabuliwala `quality/pause-audit-20261214`): list every
sentence end, check the cut lands on the real sentence end by speech time, and skip any whose cut is uncertain
(more than about 0.3 s off) or that the owner already accepted. Aim for about 0.6 s after `।`, less inside a
quotation that runs on. The independent review is the approval.
