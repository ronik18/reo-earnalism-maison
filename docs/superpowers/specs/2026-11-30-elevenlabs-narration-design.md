# ElevenLabs narration for the 16 live titles: design

Status: **draft for the owner**, 30 Nov 2026. Plan: `docs/superpowers/plans/2026-11-30-elevenlabs-narration.md`.

## 1. Owner decisions (binding, quoted)

| Date | Source | Decision |
|---|---|---|
| 30 Nov 2026 | `docs/OWNER_TASKS.md:65` | "I approve the below voices for playback voiceover as the owner of Earnalism: 1. bicharak-elevenlabs-v4-passages-1-4 2. selfish-giant-elevenlabs-v4-passages-1-3 but with a little more tempo. Basically, the ElevenLabs voices seem to be much more premium and natural. As audio and video are the primary component for our revenue making, my decision would be to go with these two voices." |
| 30 Nov 2026 | `docs/OWNER_TASKS.md:66-69` | **Bengali voice:** "Subhajit – Grounded Bengali Storyteller", `j5PhP1QJv2DvlhRv3mEv`, model `eleven_v3`. **English voice:** "Sakshi – Warm Bedtime Storyteller", `XdbTvfQSkW1sgZYKdZdF`, `eleven_v3`, "with a slightly faster pace". "The owner's sample names say "v4"; the take manifests record `eleven_v3`." "This supersedes the Parler narration as the playback voice, and the films' "C: Cinematic + Parler" choice for the narration engine." |
| 30 Nov 2026 | `docs/OWNER_TASKS.md:71` | **"Withdraw them"**: "the 7 Parler narration-only Listen items on the Monday page are withdrawn and not published. Each story gets ElevenLabs narration and comes to the owner once." |
| 30 Nov 2026 | `docs/OWNER_TASKS.md:72` | **"Monthly allowance only"**: "narrate within the plan's monthly credits, then continue after the reset. No overage." |
| 30 Nov 2026 | `docs/OWNER_TASKS.md:73` | **"Subhajit plus character voices"**: "Subhajit narrates, and dialogue uses other ElevenLabs Bengali voices, auditioned for the owner first." |
| 30 Nov 2026 | `docs/OWNER_TASKS.md:74` | "ElevenLabs Creator plan, 363,000 credits a month, 41,401 used on 30 Nov, resets about 23 Dec. বিচারক used 14,956 credits for 21 minutes." |
| 30 Nov 2026 | `docs/OWNER_TASKS.md:64` | **One "Play story" button**: "Film when the title has an approved film, Audio only otherwise". Spec `docs/superpowers/specs/2026-11-30-play-story-design.md` (approved). |
| 29 Nov 2026 | `docs/OWNER_TASKS.md:51` | **Films for every live Read/Listen title**: 15 titles plus বিচারক done; Modal "Live titles first", "Ask per title". |
| 29 Nov 2026 | `docs/OWNER_TASKS.md:49-50` | **Recast narrations approved** ("Approve all", 13 Parler take sets) and **Listen now, narration only** ("Go with second"). Both are superseded as the playback voice by the 30 Nov decision; the records stay. |
| 29 Nov 2026 | `docs/OWNER_TASKS.md:55` | **Later music:** "Add replace later — ship narration-only now, then design a safe way to swap in a music version later, for your approval then." |
| 24 Nov 2026 | `references/earnalism-voice.md:456-469` | ElevenLabs approved: "Credits only, never money"; "Words are the book's, exactly"; tags are performance direction only. |
| Earlier wish | "full audiobook" | Dramatic, emotion-rich narration, theme-matched background score and instrumental music, punctuation-aware pauses, natural breathing. |

Not covered by any decision, so not done: paid overage or top-ups, English character voices, replacing বিচারক's live audio without a reviewed replace path, a voice clone, and any voice not auditioned by the owner.

## 2. What exists (facts this design relies on)

### 2.1 The two approved samples

- **বিচারক**, job `production/audiovisual/bicharak/jobs/narration-elevenlabs-0bca7520/take-manifest.json`:
  - `engine "elevenlabs"`, `model "eleven_v3"`, `voice_id "j5PhP1QJv2DvlhRv3mEv"`, `credits 14956.0`, `method "eav.take.slice_take"`, `voice_style {"continuous": true}`, `estimated_boundaries []`.
  - It holds 19 scene takes, one per scene, 1,279.4 s (21.3 min), sliced into 108 units. The 19 MP3s are on disk in `takes/` (20 MB).
  - **It is the whole story, not passages 1–4.** No v4 passage job, `passages_checked` event or `voice/passages` folder exists for বিচারক on this line or on `origin/claude/great-gates-tpoz8n` (878b6ca). The name "bicharak-elevenlabs-v4-passages-1-4" appears only in the owner's quote. The plan's Task 0 confirms which audio the owner heard (the first four scene takes of this job, or a sample not on file).
- **The Selfish Giant**, job `origin/claude/great-gates-tpoz8n:production/audiovisual/the-selfish-giant/jobs/narration-elevenlabs-db5b38b5/take-manifest.json`: Sakshi, `eleven_v3`, `credits 9550.0`. It has 15 scene takes, 893 s (14.9 min), the whole story.
- **Who called ElevenLabs:** the integration (root) session, through the ElevenLabs connector, on 24 Nov. The directed scripts were committed in `e73665e`, with the generation session ids in `production/audiovisual/<slug>/takes/sessions.json`. The import with credits is in `32f2998`. Settings: one generation per scene, `generations_count` 1, the whole tagged scene script in one call, default voice settings. No speed setting was recorded, because import-take has no field for it.
- **Passage size:** one take per scene. Scenes average 67 s (বিচারক) and 60 s (Selfish Giant).
- **Tags** (counted from the scripts):
  - বিচারক, 137 tags in 13,759 characters: `[softly]` 28, `[pause]` 21, `[sad]` 17, `[slowly]` 12, `[long pause]` 11, `[warmly]` 9, `[trembling voice]` 8, `[sarcastic]` 6, `[crying]` 5, `[serious]` 5, `[chuckles]` 4, `[breathless]` 3, and others once or twice.
  - Selfish Giant, 104 tags: `[softly]` 24, `[pause]` 23, `[warmly]` 10, `[sad]` 8, `[deep voice]` 7, and others.
  - Each scene script opens on a mood tag. Paragraph breaks are kept as blank lines.

### 2.2 Credit cost per character (measured, not assumed)

- বিচারক: the 19 tagged scripts total **14,956 characters** (Python code points, tags and newlines included), and the job recorded **14,956 credits**. That is exactly **1.000 credit per billed character**.
- Selfish Giant: the scripts total 9,550 characters, and the job recorded 9,550 credits.
- Tag overhead over the source text:
  - বিচারক: 14,956 / 13,581 source characters = **1.101**.
  - Selfish Giant: 9,550 / 8,532 = **1.119**.
- Speaking rate, including the take's own pauses:
  - Subhajit: 13,581 / 1,279 s = **10.6 source characters per second**.
  - Sakshi at default speed: 8,532 / 893 s = **9.6 characters per second**.
  - `passages.CPS_BN = 13.0` (`eav/passages.py:29`) is a documented guess. The measured 10.6 replaces it for ElevenLabs.
- The credit accounting does not add up. 41,401 used on 30 Nov, minus the 24,506 credits of the two 24 Nov jobs, leaves **16,895 credits used this cycle that nothing in the repository explains** (likely the owner's v4 samples). The design keeps a floor of 15,000 credits that is never spent, and it reads the account before every batch (§6).

### 2.3 The tooling

- **`import-take`** (`eav/cli.py:3513` `cmd_import_take`):
  - With `--model eleven_v3`, it files a narration job: one continuous take per scene, sliced per voice unit by `take.slice_take` (`eav/take.py:180`).
  - It records **one** `voice_id` per call (`cli.py:3582`).
  - It never retimes or voicechecks a v3 take (`cli.py:3534-3536`, "the one-take route slices the take, it never retimes it").
  - The per-passage route `_import_passages` (`cli.py:3704`) runs only for the v4 id in `voice.json`.
  - `TAKE_ENGINES = {"elevenlabs": ("eleven_v3",)}` (`cli.py:318`).
- **`split-passages`** (`cli.py:3952`, `eav/passages.py:76`) cuts scenes into passages of 15–30 s at sentence ends, estimated at `--cps`. Its seam rules (`passages.seam_lengths`, `join_passages`; `references/earnalism-voice.md:62-69`) join takes on the take's own room tone:
  - `।` or `?`: 0.8–1.0 s; `!`: 1.4–1.6 s; before a heading: 2.5–3.0 s.
  - The 40 ms equal-power crossfades leave no digital zero.
- **`voicecheck`** (`cli.py:7852`, `eav/voicecheck.py:1-60`) checks each take: duration against the run's median rate, pitch, monotone, no_breath, tail, brightness, jumps, clicks, digital_zero, join, true_peak, and the Whisper `words` check.
  - The absolute limits only warn until they are calibrated.
  - `words` is NOT RUN without a transcript, and then the take's `pass` is `None`.
- **`score`** (`cli.py:1463`, `eav/quality.py`) scores 0–100 with the gate `QUALITY_MIN = 80` (`quality.py:22`).
  - It covers the job only when the job is "expressive" (`_expressive`, `cli.py:1250`).
  - That reads the cast summary from each chunk's `inputs.zip` `job.json` (`_job_units`, `cli.py:653-668`). **An imported ElevenLabs take has no `inputs.zip`**, so `_job_units` returns `({}, None)`, `_quality_state` returns `None` (`cli.py:1320-1324`), and `_score_job` stops with "job.json rows … cannot be read".
  - Its truncation test also flags any line of 29 s or more as "at Parler's ~30 s cut-off" (`quality.py:44`, `179-180`). বিচারক unit `f01s001-005` runs 37.6 s.
  - `DROPOUT_S = 1.6`, `LEAD_S = 0.8` and `TRAIL_S = 1.5` (`quality.py:50-53`) would flag every `[long pause]` and every silence-midpoint slice edge.
  - **Today an ElevenLabs job has no score and cannot pass any gate that needs one.**
- **`scene-voice`** (#91, `origin/claude/great-gates-tpoz8n` `cli.py` `cmd_scene_voice`, gate `_approved_take_set` and `_owner_approval`) cuts the film scene voices from an approved, scored job. It requires all of these:
  - the job is the film's current narration, expressive, and freshly scored at ≥ 80 on the actual takes;
  - `quality/<job>.json` names the same `takes_set_sha256`;
  - an owner-record line names the job id and `digest[:12]`;
  - when `maison/narration-only-approval.json` exists, it names this job with the full digest.

  **A narration-only-approval.json that still names a Parler job makes every ElevenLabs job of that title fail the gate** (`ok = line_ok and (not file_ or digests == [digest])`).
- **`bundle-audio`** (`cli.py:7037`):
  - `--profile audiobook` is the default. It needs `--frame-dir` with `title.wav`, `author.wav` and `closing.wav` (`FRAME_UNITS`, `cli.py:310`).
  - `mix.master_audiobook` (`eav/mix.py:218-233`, `334`) produces mono 64 kbps at −18 LUFS ±1, ≤ −2 dBTP, LRA 4–8 LU, measured on the encoded file.
  - **The score bed plays only at the opening, part changes and closing, 24 LU under the voice and ducked 6 dB** (`references/publishing.md:26-28`).
  - `--profile film` mixes a full-length bed under the speech (`mix.duck_and_master`, −16 LUFS, 96 kbps stereo).
  - Plain `bundle-audio` needs films and a passing qc. `--narration-only` (`eav/narration_bundle.py`) skips that, but refuses any score bed.
- **`attach_audiovisual_audio`** (`operations/management/commands/attach_audiovisual_audio.py:14-50`):
  - It accepts the 64 kbps mono audiobook rendition with `chapters`/`sentences`.
  - It needs an owner-approved evidence record with `music` (unless `dry_narration`).
  - **It refuses to replace live audio** (`:554`, `:643`). বিচারক's live audio is the Parler `narration-film-01-r4` with the ACE-Step `music-film-01-r4` bed (`docs/evidence/audiovisual-clearance-bicharak-20261128.json`).
- **Cast annotations:** `production/audiovisual/<slug>/specs/cast.json` (`eav.cast/1`) exists for the 13 recast titles.
  - Its keys are `narrator`, `characters {name: {gender, note}}`, `units {unit_key: [{text, role: narrator|character, speaker, emotion}]}`, `tone` and `narration_moods`.
  - The segments of each unit join back to its text exactly (`eav/cast.py:1-17`).
  - বিচারক and the two English titles have none.
- **Parler voice rosters:** `references/voices.json` and `voices-en.json` are Indic Parler rosters (`eav.voices/1`). ElevenLabs voices go in a new file and do not overload these.
- **Score routes:** VCSL editorial beds are CC0, local CPU, no cost. ACE-Step runs as a Modal/Colab GPU job. Imported scores exist for বিচারক (`music-film-01-r4`) and ক্ষুধিত পাষাণ (`music-kshudhita-film-01-r2`, "Music approved" 28 Nov).

## 3. Scope: the 16 live titles

These are the 14 Bengali titles (বিচারক and the 13 recast stories) plus **The Hungry Stone** (`kshudhita-pashan-en`, from `library/intake/kshudhita-pashan-en/source.json`, no production root yet) and **The Selfish Giant**.

The character counts were measured on 30 Nov as the sum of `paragraphs[].text` lengths in `source.json`.

- **Credit estimate** = ⌈source characters × 1.12⌉ + 60 (spoken title, author and closing). The 1.12 is the measured tag overhead, 1.10–1.12, plus about 1% for the mood tags that open each character take.
- **Reserve** = 10% of that, for voicecheck redos. It is only spent on recorded failures.

| # | Title | slug | lang | source chars | dialogue lines (cast.json) | estimate | reserve | est.+res. | cumulative | ≈ min |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | The Selfish Giant | `the-selfish-giant` | en | 8,532 | – | 9,616 | 962 | 10,578 | 10,578 | 14 |
| 2 | ঠাকুর্দ্দা | `thakurda` | bn | 17,889 | 24 | 20,096 | 2,010 | 22,106 | 32,684 | 28 |
| 3 | শাস্তি | `shasti` | bn | 18,558 | 74 | 20,845 | 2,085 | 22,930 | 55,614 | 29 |
| 4 | দিদি | `didi` | bn | 19,180 | 40 | 21,542 | 2,155 | 23,697 | 79,311 | 30 |
| 5 | মানভঞ্জন | `manbhanjan` | bn | 19,182 | 20 | 21,544 | 2,155 | 23,699 | 103,010 | 30 |
| 6 | আপদ | `apad` | bn | 19,998 | 28 | 22,458 | 2,246 | 24,704 | 127,714 | 31 |
| 7 | ক্ষুধিত পাষাণ | `kshudhita-pashan` | bn | 24,601 | 19 | 27,614 | 2,762 | 30,376 | 158,090 | 39 |
| 8 | নিশীথে | `nishithe` | bn | 22,274 | 65 | 25,007 | 2,501 | 27,508 | 185,598 | 35 |
| 9 | মধ্যবর্ত্তিনী | `madhyabartini` | bn | 22,670 | 44 | 25,451 | 2,546 | 27,997 | 213,595 | 36 |
| 10 | প্রায়শ্চিত্ত | `prayashchitta` | bn | 24,629 | 29 | 27,645 | 2,765 | 30,410 | 244,005 | 39 |
| 11 | সমাপ্তি | `samapti` | bn | 36,181 | 100 | 40,583 | 4,059 | 44,642 | 288,647 | 57 |
| — | *reset ≈ 23 Dec* | | | | | | | | | |
| 12 | প্রতিহিংসা | `pratihingsa` | bn | 26,230 | 48 | 29,438 | 2,944 | 32,382 | 32,382 | 41 |
| 13 | অতিথি | `atithi` | bn | 32,971 | 49 | 36,988 | 3,699 | 40,687 | 73,069 | 52 |
| 14 | The Hungry Stone | `kshudhita-pashan-en` | en | 28,590 | – | 32,081 | 3,209 | 35,290 | 108,359 | 46 |
| 15 | মেঘ ও রৌদ্র | `megh-o-roudra` | bn | 48,886 | 59 | 54,813 | 5,482 | 60,295 | 168,654 | 77 |
| 16 | বিচারক | `bicharak` | bn | 13,581 | (no cast) | **0** (reuse `0bca7520`) | – | 0 | – | 21 |

**This cycle:**
- 363,000 − 41,401 = **321,599** available.
- Minus the audition and A/B (about 1,900, §5 and §7) and the 15,000 floor, that leaves **304,699** spendable.
- Titles 1–11 need 288,647 with reserves, which leaves a 16,052 margin above the floor.
- প্রতিহিংসা (32,382) would break the floor, so it waits. It moves up only if `account_get_usage` after সমাপ্তি shows its estimate + reserve + 15,000 still free.

**Next cycle:** titles 12–15 need 168,654 of the 363,000. বিচারক costs nothing unless the owner chooses character voices for it (open question Q2: about 1,500 credits for its dialogue lines once a cast is annotated).

**How the order was chosen:**
1. **Cheapest playable first:** fewer credits mean more finished titles per credit, and an earlier first owner review.
2. **Popularity**, as a tie-breaker. No first-party per-title traffic exists in this checkout (the funnel analytics of 29 Nov have no title export on file). So the proxy is prominence:
   - ক্ষুধিত পাষাণ (filmed 1960) and সমাপ্তি (*Teen Kanya*, 1961) move ahead of titles of similar length.
   - শাস্তি keeps its place: it is short and widely anthologised.
   - অতিথি (filmed 1965) is the first title after the reset.
3. **Risk first, on a cheap title:** The Selfish Giant pilots the English tempo. ঠাকুর্দ্দা pilots character voices, with 24 dialogue lines and 5 speakers (4 male, 1 female). It also has the film lane's existing pilot specs.

The owner can reorder at any checkpoint.

**First title (answer to the film lane): ঠাকুর্দ্দা (`thakurda`).** The film lane runs its no-spend film plan on it once its ElevenLabs job is scored and approved.

## 4. Architecture: one ElevenLabs narration per title, serving Listen and the film

```
source.json + specs/cast.json ──eav split-takes──► takes-plan.json + one tagged script per take
        │                                            (narrator runs 20–45 s, each dialogue line its own take)
        ▼
root session: ledger reserve ─► connector creative_generate_speech (estimate_only, then generations_count 1)
        │                       ─► download <take_id>.mp3 ─► ledger settle (account usage before/after)
        ▼
eav import-take --manifest (take-manifest v2: several voices, per-unit voice map)
        │  slice + seam-join per unit · voicecheck every take · per-unit WAVs
        ▼
eav score <job>  (engine-aware gate, quality/<job>.json + takes_set_sha256)
        ▼
owner full listen (Monday page) ─► maison/narration-only-approval.json v2 + OWNER_TASKS line
        ▼                                     ▼
bundle-audio --narration-only --score-dir … --frame-dir …     eav scene-voice <job> --film 1   (#91, engine-neutral)
 (audiobook profile, score bed, spoken title/author/closing)   film scene voices, 0 new credits
        ▼
evidence record ─► Monday page approval ─► attach_audiovisual_audio stage ─► browser report ─► publish
        ▼
Play story: Audio only now; Film | Audio only when the film is approved
```

- **One job per title** feeds Listen and the film. It is cut once for the film by `scene-voice`, so no voice is paid for twice.
- **The integration (root) session alone calls ElevenLabs** (`docs/COORDINATION.md` on the audiovisual line: "ElevenLabs. Only the integration line, for narration."). Lanes never generate.
- **No new service.** Everything is `eav` commands, the existing connector, and the existing Maison staging path.

## 5. Voices

### 5.1 Narrator voices and English tempo

- **Bengali narrator:** Subhajit, `j5PhP1QJv2DvlhRv3mEv`, `eleven_v3`, default voice settings (as the approved sample). He narrates every Bengali title, including the seven whose `cast.json` names a female narrator. Those are all third-person tellings (rationales checked 30 Nov), so a male storyteller voice does not misgender a first-person speaker.
- **English narrator:** Sakshi, `XdbTvfQSkW1sgZYKdZdF`, `eleven_v3`, at the owner's chosen tempo **1.08 applied as `atempo` after recording** (owner, 1 Dec 2026; the connector exposes no `speed` setting for eleven_v3 or eleven_v4). The roster records it as `en.narrator.post.atempo = 1.08`. The "speed" reasoning below is superseded by this decision; `speed` is not used.
  - **Why speed and not atempo:**
    - `speed` re-synthesises the speech at the faster pace and keeps timbre, breaths and the model's own pauses natural.
    - `atempo` time-stretches the finished take, including its pauses and breaths, and can smear consonants.
    - The v3 route never retimes, so the pauses stay where the model put them either way.
  - **The number:** 1.00 gives 9.6 chars/s (893 s for 8,532 characters). 1.08 gives about 10.4 chars/s, so The Selfish Giant takes about 13.8 min instead of 14.9. That is "a little more tempo" while staying inside ElevenLabs' natural range (0.7–1.2).
  - **Fallback:** the connector's `creative_generate_speech` has no voice-settings argument (schema read 30 Nov: `prompt`, `model_id`, `voice_id`, `generations_count`, `estimate_only`, `flow_id`). The plan's Task 0 reads the `eleven_v3` node schema (`creative_get_model_schema`, read-only, no credits) for a `speed` field that it can set through `creative_update_node` before running.
    - If no such field exists, the fallback is **`atempo=1.08`** applied once at import.
    - The manifest then records `post: {"atempo": 1.08, "source_audio_sha256": …}`.
    - The owner hears that option in the A/B.
  - Either way the setting is recorded per take in the take manifest (`generation.speed`, or `post.atempo`).
  - **30-second A/B for the owner:** about 330 credits. The passage is the opening of Selfish Giant scene `f01s001`, cut at a sentence end at about 30 s.
    - A: the approved take at 1.00 (cut from `db5b38b5`, 0 credits).
    - B: a new generation at `speed 1.08` (about 330 credits, `generations_count 1`).
    - C: the approved take with `atempo 1.08` (0 credits).

    The owner picks B or C, or asks for a different number. No other English title is generated before that pick.

### 5.2 Character voices (Bengali only)

- **Count:** four ElevenLabs Bengali library voices: `male` [primary, secondary] and `female` [primary, secondary]. Each must be clearly distinct from Subhajit and from each other. They are recorded in a new roster file `skills/earnalism-audiovisual/references/voices-elevenlabs.json`:

  ```json
  {"schema": "eav.voices/2", "engine": "elevenlabs", "model": "eleven_v3", "status": "chosen",
   "chosen_by": "owner (Earnalism)", "chosen_at": "<date>", "audition": {"flow_id": "...", "credits": 0, "record": "production/audiovisual/elevenlabs-audition-<id>.json"},
   "bn": {"narrator": {"voice_id": "j5PhP1QJv2DvlhRv3mEv", "voice_name": "Subhajit – Grounded Bengali Storyteller", "settings": {}},
          "male":   [{"voice_id": "...", "voice_name": "...", "settings": {}}, {"voice_id": "...", "voice_name": "...", "settings": {}}],
          "female": [{"voice_id": "...", "voice_name": "...", "settings": {}}, {"voice_id": "...", "voice_name": "...", "settings": {}}]},
   "en": {"narrator": {"voice_id": "XdbTvfQSkW1sgZYKdZdF", "voice_name": "Sakshi – Warm Bedtime Storyteller", "settings": {}, "post": {"atempo": 1.08}},
          "male": [], "female": []}}
  ```

- **Candidates:** only from the ElevenLabs voice library through the connector, run by the root session.
  - Listing is free: `creative_list_voices(languages=["bn"], use_cases=["characters_animation"])`, then `["narrative_story"]`, `gender` male/female, `age` young/middle_aged/old.
  - Shortlist **six**: three male (an older man, an adult, a young man) and three female (a girl or young woman, an adult woman, an older woman).
  - Exclude `voice_category: "famous"`, any voice described as imitating a real person, and Subhajit.
- **Audition script** (Claude's ruling; the owner can swap lines): about 150 characters per candidate, made of real dialogue lines from `cast.json` for that role, with one emotion tag each.
  - Older male: কৈলাস বাবু's greetings (`thakurda` `f01s005-008..010`: "ভাল ত?", "শশি ভাল আছে?", "আমাদের বড় বাবু ভাল আছেন?") plus a রামলোচন line (`shasti`).
  - Adult or young male: অপূর্ব্ব (`samapti`).
  - Young female: মৃন্ময়ী (`samapti`).
  - Adult female: চন্দরা (`shasti`).
  - Older female: অপূর্ব্বর মা (`samapti`).

  Each candidate also speaks the same lines placed between two Subhajit narration sentences from the same unit, so the owner hears the hand-over. The Subhajit pieces come from one generation, reused for every candidate.
- **Cost:** check with `estimate_only` first. The estimate is 6 × 150 plus 2 × 150 of Subhajit context = **about 1,200 credits**, all with `generations_count 1`.
- **Owner pick:** the owner hears the six clips on the Monday page (one review item, audio files bound by sha256) and picks two male and two female, primary first.
- **Voice mapping** (deterministic, from the existing annotations, no new annotation pass):
  - A segment with `role: "narrator"` goes to Subhajit.
  - A segment with `role: "character"` goes to its `speaker`'s gender (`characters[speaker].gender`).
  - In each gender, the speaker with the most dialogue characters in the story takes the primary voice and the second takes the secondary. The rest alternate in order of first appearance. A speaker whose previous line in the same scene is by a different speaker of the same gender takes the other voice.
  - The assignment is written once per title to `specs/cast-voices.json` (`eav.cast-voices/1`: `{"speakers": {<speaker>: "male-1"|"male-2"|"female-1"|"female-2"}, "cast_sha256": …, "roster_sha256": …}`; a voice is assigned by the "previous line in the same scene" neighbour rule). Every take re-reads it, so a speaker never changes voice mid-story.
  - Unit-level `narration_moods` and segment `emotion` become the opening tag of the take (`happy`→`[happy]`, `sad`→`[sad]`, `anger`→`[angry]`, `fear`→`[nervous]`, `tender`→`[softly]`; the full table goes in `references/earnalism-voice.md`).
- **Edge cases:**
  - English titles: Sakshi only. The owner's character-voice answer names Bengali voices (open question Q3).
  - বিচারক has no `cast.json`; its approved take stays Subhajit-only unless the owner chooses otherwise (Q2).
  - মেঘ ও রৌদ্র has 13 male speakers. Two male voices with the alternation rule is the same compromise the Parler recast used (two voices per gender).

## 6. Credits: one ledger, never spent twice

- **Ledger:** `production/audiovisual/elevenlabs-ledger.json` (`eav.eleven-ledger/1`), owned by the root session. One row per generation, with these fields:
  - `key` = sha256 of (model, voice_id, settings, exact tagged script);
  - `title`, `job_draft`, `take_id`;
  - `chars`, `estimate` (from `estimate_only`), `credits` (settled);
  - `flow_id`, `session_id`, `generation_id`, `at`;
  - `reason` (`first` | `redo:<voicecheck codes>` | `redo:owner:<note>`);
  - `round` (1–3).
- **Reserve before, settle after:**
  - `eav eleven reserve` refuses when either holds:
    - the key already has a generated row and the request is not a recorded redo;
    - a take would reach round 4 (`references/earnalism-voice.md:52-58`: at most three takes, then the owner).
  - It also refuses when the batch's estimate plus open reservations exceeds `account remaining − 15,000`. The remaining figure is read by the root session with `account_get_usage` just before the batch and passed as `--remaining`.
  - After the batch, `eav eleven settle` records each take's credits and the account usage after it. A difference over 2% stops the next batch until it is explained.
- **Rules:**
  - `generations_count` is always 1, and a failed or slow call is never "retried".
  - A generation whose status is unknown is polled with `creative_get_flow_run_status` until it resolves, never re-issued.
  - Usage-based billing must be off on the account. Task 0 checks `account_get_usage` "current overage" and stops if overage is possible.
- **Skill amendment:** the 24 Nov "at most 60,000 credits in a calendar month without asking again" (`references/earnalism-voice.md:462`) becomes the 30 Nov rule: within the plan's monthly credits, no overage, 15,000 floor.

## 7. Takes: size, tags, pauses, breathing

- **Narrator runs:** passages of **20–45 s**, about 210–480 Bengali characters at the measured 10.6 chars/s, and 210–470 English characters at 10.4. They are cut at sentence ends (`eav.text.sentences`) and never across a speaker change.
  - The approved samples used whole scenes (about 60–67 s). 20–45 s keeps that continuity, while making a redo cost at most about 500 credits instead of 1,000 or more.
  - A run shorter than 20 s between two dialogue lines stays one take.
- **Dialogue:** each contiguous run of one speaker's segments is one take, in that speaker's voice.
  - A run under 20 characters (for example "ভাল ত?") is still its own take; v3 handles short lines. voicecheck judges its duration against that voice's own median rate.
  - The words are never padded.
- **Tags** (the existing rules, `references/earnalism-voice.md:16-20`, `:479-487`):
  - delivery only; at most one per sentence;
  - each take opens on its mood tag, carried across seams, and never on a bare `[softly]`;
  - `[pause]`/`[long pause]` only where the text turns (scene break, before a পরিচ্ছেদ heading);
  - breathing tags (`[sighs]`, `[exhales]`, `[breathless]`) only where the text has a sigh or a breathless line.

  The words are the book's exactly; `check_passage_scripts` (`passages.py:117`) and import's exact-text check refuse otherwise.
- **Density:** 1 tag per about 100 characters, matching the approved samples (137 tags in 13,759 characters; 104 in 8,584).
- **Pauses:** the model's own pauses inside a take, which the v3 route keeps (never retimed). Seams between takes are punctuation-sized room tone (`passages.seam_lengths`): comma inside a unit 0.40–0.55 s; `।`/`?` 0.8–1.0 s; `!` 1.4–1.6 s; heading 2.5–3.0 s. Each is varied ±15% by a seed from the take id. The joins are 40 ms equal-power crossfades on the take's own room tone, never digital zero. Between scenes, 1,200 ms (CONTINUOUS).
- **Breathing:** from the model (v3 breathes on its own). Room tone keeps breaths at the seams. Nothing is synthesised or added.

## 8. The take manifest v2 (exact shape the lane implements)

`jobs/<job_id>/take-manifest.json`:

```json
{
  "schema": "earnalism.audiovisual-take-import.v2",
  "job_id": "narration-elevenlabs-<8 hex>",
  "kind": "narration",
  "target": "film-01",
  "engine": "elevenlabs",
  "model": "eleven_v3",
  "method": "eav.take.slice_take+eav.passages.join_passages",
  "voice_style": {"continuous": true},
  "voices": {
    "narrator": {"voice_id": "j5PhP1QJv2DvlhRv3mEv", "voice_name": "Subhajit – Grounded Bengali Storyteller", "settings": {}},
    "male-1":   {"voice_id": "<id>", "voice_name": "<name>", "settings": {}},
    "female-1": {"voice_id": "<id>", "voice_name": "<name>", "settings": {}}
  },
  "roster_sha256": "<sha256 of references/voices-elevenlabs.json>",
  "cast_sha256": "<sha256 of specs/cast.json, or null>",
  "cast_voices_sha256": "<sha256 of specs/cast-voices.json, or null>",
  "takes_plan_sha256": "<sha256 of takes-plan.json>",
  "credits": 20114,
  "takes": [
    {"take_id": "f01s005-t03", "scene": "f01s005", "voice": "male-1", "role": "character", "speaker": "কৈলাস বাবু",
     "script": "jobs/<job_id>/scripts/f01s005-t03.txt", "script_sha256": "<sha256>",
     "audio": "jobs/<job_id>/takes/f01s005-t03.mp3", "audio_sha256": "<sha256 as downloaded>",
     "chars_billed": 37, "credits": 37,
     "generation": {"flow_id": "<id>", "session_id": "<id>", "generation_id": "<id>", "model_id": "eleven_v3",
                    "voice_id": "<id>", "speed": 1.0, "generations_count": 1, "ledger_key": "<sha256>", "round": 1, "reason": "first"},
     "post": null,
     "spans": [{"unit_key": "f01s005-008", "segment": 1}, {"unit_key": "f01s005-009", "segment": 0}],
     "rate": 44100, "channels": 1, "samples": 0,
     "boundaries": [{"after": "f01s005-008#1", "before": "f01s005-009#0", "at_s": 0.0, "method": "silence", "silence_s": [0.0, 0.0]}],
     "estimated": [],
     "voicecheck": {"path": "jobs/<job_id>/voicecheck/f01s005-t03.voicecheck.json", "pass": true, "warnings": []}}
  ],
  "units": [
    {"unit_key": "f01s005-008", "text": "<exact unit text>", "voice": "narrator",
     "segments": [{"text": "<…>", "role": "narrator", "voice": "narrator", "take_id": "f01s005-t02"},
                  {"text": "ভাল ত?", "role": "character", "speaker": "কৈলাস বাবু", "emotion": "happy", "voice": "male-1", "take_id": "f01s005-t03"}],
     "segment_gaps_ms": [460],
     "wav": "narration/<job_id>/f01s005-008.wav", "wav_sha256": "<sha256>"}
  ],
  "cast": {"schema": "eav.cast/1", "gated": true, "tone": {"…": "from cast.json"}, "narrator_voice": "narrator"},
  "estimated_boundaries": []
}
```

The lane implements these rules:
- **Several voices:** a job holds several voices as **one take per contiguous same-voice run** plus a **per-unit voice map** (`units[].segments[].voice`, `take_id`). Each take records its own voice id, speed and generation.
- **Slicing:** a take spanning several units is cut at silences with `take.slice_take` over its `spans`. A unit holding pieces of several takes is joined with `passages.join_passages` and the seams of §7. `segment_gaps_ms` records each seam as built.
- **Score input:** `_job_units` reads `units` from this manifest when a job has no `inputs.zip`, and `cast` is its summary. `units[].voice`/`segments` give `_voices` the per-voice view the score measures with.
- **Gated jobs:** `cast.gated: true` marks every ElevenLabs v2 job as gated, even without a `cast.json` (single-voice English).
- **v1 stays valid:** `import-take --model eleven_v3` without `--manifest` keeps the v1 behaviour (bicharak `0bca7520`). A v1 job is scored by a v1 adapter: one voice, `units` from `scenes[].units`, `gated: true`.
- **Redos:** a redo is a NEW job id, `<job>-uN`, as in the recast. It goes through `_replacements`/`_redo_history`/`unit_replaced`, so the 3-round cap applies. Import is all-or-nothing. A take is never rebuilt in place.
- **No `expressive` key in v2.** `expressive` stays Parler's dict. v2 gating is `cast.gated: true` only (lane check, 30 Nov).
- **Narrator segments carry `"speaker": null`.**
- **Records:** a v2 job carries the full `_jobs` record set (artifacts, a `job_target` event with voice, voice_id and credits, and `import/accepted`). A take with several segments names its pieces `<unit_key>#<segment>`.
- **Room tone:** the summary may give `room_tone` as a seconds span or a file. Otherwise eav uses its default.

## 9. Quality gate for ElevenLabs takes

ElevenLabs takes have no Parler score, so the gate is defined here. A title passes only when all of the following hold on the current takes:

1. **Per-take voicecheck:**
   - `voicecheck` against the title's profile, measured on the first run and reused on every redo, once per voice.
   - Signal checks (`digital_zero`, `true_peak`, `clicks`, the profile-relative `duration`, `join`, `pitch_median`, `brightness`, `jumps`) must pass, or carry an owner `--accept` after listening (at most 3 takes, then the owner).
   - Absolute uncalibrated limits warn only (`voicecheck.py:22-29`).
   - The `words` check (Whisper CER) runs where a free transcript route is available (the Colab cell `templates/words_cell.py.txt`). Otherwise it is recorded NOT RUN, and the owner's full listen covers words.
2. **No truncation, no silence faults:**
   - `abrupt_end` (last frame ≤ −28 dBFS) and `no speech`;
   - rate ≥ 1.6× that voice's median in the story (words likely missing);
   - an inner silence over **2.5 s** where the script has no `[pause]`/`[long pause]`/heading, or over **4.0 s** anywhere;
   - unit edges with lead ≤ 1.2 s and trail ≤ 2.0 s (slices fall at silence midpoints).
3. **Score ≥ 80** on `eav score <job>` (`quality.QUALITY_MIN`), written to `quality/<job>.json` with `takes_set_sha256`. It uses the same categories and weights (`quality.py:26-30`) with **engine-aware thresholds** for `engine == "elevenlabs"`:
   - `TRUNCATION_CAP_S` (Parler's 30 s cut-off) is not applied.
   - `DROPOUT_S` is 2.5 s (4.0 s at a tagged pause).
   - `LEAD_S`/`TRAIL_S` are 1.2/2.0.
   - Lines are measured raw (no Parler tidy).

   The `quality/scored` event is unchanged, so `_quality_state`, `bundle-audio` and `scene-voice` read it as they do today.
4. **Loudness:** the bundle master gate (`mix.master_audiobook`: −18 LUFS ±1, ≤ −2 dBTP, LRA 4–8 LU, measured on the encoded file). A miss stops the bundle.
5. **Exact words:** the existing exact-text checks: tagged scripts against the book in `import-take`, and `_write_audio_bundle` reproducing every paragraph.
6. **Owner listen, in full:** the owner hears the whole title mix (narration + score + frames) on the Monday page. Flagged lines are listed with timestamps first. The approval records `listened_in_full: true`. **No line ships unheard:** Claude has no ears, so the owner's full listen is the only human hearing, and no title is approved from a partial listen.

## 10. Approval, bundle, publish, film

- **Approval record:** `maison/narration-only-approval.json`, schema **`earnalism.narration-only-approval.v2`**. It is a superset of v1 (`narration_bundle.py:23-25`), with these additions:
  - `engine`, `voices`;
  - `score_bed: {"route": "vcsl"|"ace-step:<job>", "score_sha256": {...}}` or `null`;
  - `frames: {title, author, closing sha256}`;
  - `owner_listen: {listened_in_full: true, review_item: "<Monday item ref>", file_sha256: "<mix sha256>"}`.

  It comes with an `docs/OWNER_TASKS.md` line naming the job id and the 12-hex takes prefix. The gates (`_owner_approval`, `narration_bundle`) accept v1 or v2.
- **The Parler approval files move aside per title, only when that title's ElevenLabs approval exists.** At that point the v1 file is moved with `git mv` to `maison/archive/narration-only-approval.parler-20261129.json`, in the same commit as the v2 approval. Nothing is deleted.
  - If all the files were moved up front, `_owner_approval` would fall back to OWNER_TASKS and accept withdrawn Parler jobs.
  - For the 7 Monday-withdrawn titles, `docs/OWNER_TASKS.md` carries one line per job, `withdrawn: <job_id>`, which `_owner_approval` honours (lane check, 30 Nov).
- **Bundle:** `bundle-audio --narration-only` gains the owner-approved score bed when the v2 approval names one: `--score-dir/--score-route` plus `--frame-dir` with `--profile audiobook`. It still needs no films.
  - "Narration-only" here means "before the film". The name stays because `scene-voice` and the bundle gate already read this file.
  - The audiobook master as built plays the bed **only at the opening, part changes and closing** (`publishing.md:26-28`). The owner's "full audiobook" wish asks for a bed "mixed under the narration". Q1 asks the owner to choose:
    - **(a)** keep the approved audiobook profile;
    - **(b)** add a continuous under-voice bed to `mix.master_audiobook`: 24 LU under the voice, ducked a further 6 dB under speech with the existing attack/hold/release (`mix.py:224-226`), and kept out of the spoken title/author.

    (b) is a design change to the approved audiobook profile and needs the owner's word.
- **Score per title:**
  - বিচারক reuses ACE-Step `music-film-01-r4`, and ক্ষুধিত পাষাণ reuses `music-kshudhita-film-01-r2` (both approved), re-cut to the new narration clock.
  - Every other title uses the **VCSL editorial route** (CC0, local CPU, US$0), matched to `cast.json` `tone.atmosphere` and `narration_moods`.
  - ACE-Step only where the owner asks, inside the Modal caps.
- **Frames:** `title.wav`, `author.wav` and `closing.wav` (e.g. "ঠাকুর্দ্দা।", "রবীন্দ্রনাথ ঠাকুর।", "সমাপ্ত।"; "The Selfish Giant.", "Oscar Wilde.", "The End.") are three narrator takes per title, generated with the body and counted in the +60.
- **Evidence:** the existing schema `earnalism.audiovisual-clearance-evidence.v1` (`docs/evidence/audiovisual-clearance-<slug>-<date>.json`), with these fields:
  - `dry_narration: false`;
  - `music {route, licence, source_and_licence}`;
  - `audio_sha256`, `source_content_sha256`;
  - territories IN, US, GB, SG, PH, TH; formats `["reader","audio"]`;
  - a `narration` block `{engine, model, job_id, takes_set_sha256, voices, credits, approval_sha256}`.

  The owner approves it on the Monday page, bound to the file hash, as on 29 Nov.
- **Publish:**
  1. `attach_audiovisual_audio stage` (Render one-off job);
  2. a local replica browser report on the exact staged `content_sha256` (`checks.audio_playback`, seek, Read handoff, sentences);
  3. `publish`.

  Play story then shows **Audio only** for the title, and **Film | Audio only** once its film is approved.
- **বিচারক** already carries live audio, and stage refuses to replace it (`attach_audiovisual_audio.py:554`). Its ElevenLabs audio ships only after a reviewed **replace** path (the 29 Nov "Add replace later" answer) is designed in `operations/` and approved by the owner. Until then the live Parler audio stays.
- **Films:** after #91 merges, the audiovisual lane makes `scene-voice` engine-neutral. It accepts a gated ElevenLabs job that has `quality/<job>.json`, a fresh pass and the approval above, and cuts `film/film-NN/voice/<scene>.wav` from the same takes. **No ElevenLabs credit is spent for films.**

## 11. Reused and retired from the Parler work

**Reused:**
- `narration_bundle.py` (the before-film bundle, extended), `_write_audio_bundle`, `mix.master_audiobook`, `attach_audiovisual_audio` stage/publish, the Monday-page review path;
- the score gate machinery (`quality.py`, `_quality_state`, `quality/scored`), `voicecheck`, `passages.join_passages`/`seam_lengths`, `take.slice_take`, `cast.json` annotations (speakers, emotions, moods, tone);
- the two approved scores (বিচারক, ক্ষুধিত পাষাণ), the export/edition checks of the 29 Nov plan's Task 3.

**Retired, not deleted:**
- the 13 Parler narration jobs and their `quality/*.json`. They stay on record; the ElevenLabs import becomes the newer narration job, so they are no longer current.
- the 13 `maison/narration-only-approval.json` v1 files: moved with `git mv` to `maison/archive/`.
- the 7 withdrawn clearance drafts (`docs/evidence/audiovisual-clearance-{apad,madhyabartini,manbhanjan,megh-o-roudra,prayashchitta,samapti,thakurda}-20261130.json`): status set to `WITHDRAWN_BY_OWNER_2026-11-30_ELEVENLABS`, never staged.
- the Parler roster files (`voices.json`, `voices-en.json`): unchanged and still read by Parler fallback jobs.
- `eav scene-voice` on Parler jobs: a fallback only (`docs/COORDINATION.md` on the audiovisual line).

## 12. Risks

- **Many connector calls:** about 900 narrator takes and 600 dialogue runs over 15 titles, roughly 100 per title. Mitigation: batches per scene, the ledger, and a resume-safe `takes-plan.json`.
- **Short dialogue takes may vary in level or tone.** Mitigation: per-voice medians in the score, voicecheck per voice, and the owner's listen.
- **The 16,895 unexplained credits this cycle.** Mitigation: the 15,000 floor and a usage read before every batch.
- **v3 may ignore `speed`.** Mitigation: the Task 0 schema read, with the atempo fallback heard in the A/B.
- **The Hungry Stone's clearance is in draft in its manifest** (`rights_note`: "owner approval of this edition's clearance record are pending"). Task 3 confirms it is live before any credit is spent on it.

## 13. Open questions for the owner (at most 4)

- **Q1. Score under the narration.**
  - (a) Keep the approved audiobook profile, with music only at the opening, part changes and closing.
  - (b) Approve a continuous bed 24 LU under the voice, ducked under speech, as "full audiobook" asks.

  Either way the source is VCSL (free) except for বিচারক and ক্ষুধিত পাষাণ, which keep their approved ACE-Step scores.
- **Q2. বিচারক.**
  - (a) Ship the approved Subhajit-only take as it is (0 credits).
  - (b) Annotate its dialogue and re-voice only those lines with the character voices (about 1,500 credits).

  Either way it replaces the live Parler audio only after you approve a replace step.
- **Q3. English character voices.** Sakshi alone for The Selfish Giant and The Hungry Stone (proposed), or also audition English character voices (about 1,000 credits, next cycle)?
- **Q4. Order.** The order is cheapest first, with prominence as the tie-breaker (§3): The Selfish Giant and ঠাকুর্দ্দা first, then সমাপ্তি last this cycle; অতিথি, প্রতিহিংসা, The Hungry Stone and মেঘ ও রৌদ্র after the 23 Dec reset. Keep it, or name titles to move up?

## Owner answers (30 Nov 2026)

- **Q1:** "Quiet bed throughout". A continuous instrumental bed sits about 24 LU under the voice and is ducked under speech, in addition to the music at the opening, part changes and closing. This amends the audiobook profile for the ElevenLabs titles.
- **Q2:** "Re-voice dialogue". বিচারক keeps the approved Subhajit narration, and only its dialogue lines are re-voiced with the auditioned character voices (about 1,500 credits). It replaces the live Parler audio only after the owner approves a replace step.
- **Q3:** "Sakshi alone". Sakshi voices both English titles at the agreed faster tempo, with no English character voices.
- **Q4:** "Keep the order", as in §3.

## Rulings from the audiovisual lane's Task 1 (30 Nov 2026, root)

- **Take length:** 45 s is the hard maximum. A shorter take is allowed when no sentence end keeps both parts within 20–45 s. The floor is 8 s: a shorter remainder joins its neighbour, which may then run up to 50 s.
- **Spoken frames:** no invented defaults. `--closing` is always required, and `--author` is required when the source lacks it. The wording comes from the title's approved Parler bundle, or the owner approves it at that title's approval.
- **`[softly]` opening a take:** allowed for `role: character` takes, which are separate generations with no carry-over. The no-`[softly]`-opening rule still applies to narrator takes.

## Rulings from the audiovisual lane's Task 2 (30 Nov 2026, root)

- **Voicecheck:** `takes[].voicecheck.pass` may be `null` when the Whisper words check did not run. A take passes when no check failed. `voicecheck.ran` lists the checks that ran.
- **Frames:** the spoken title, author and closing go in the same v2 manifest, in a top-level `frames` array (`kind`, `take_id`, `voice: "narrator"`, script and audio with their sha256, credits, generation, voicecheck), not as units.
  - They count in `takes_set_sha256`.
  - The audiobook bundle uses them; scene-voice ignores them.
- **Gating:** gating applies to v1 ElevenLabs jobs as well, for example বিচারক `0bca7520`.
- **Ledger flag:** the CLI flag for the ElevenLabs credit ledger is `--eleven-ledger`.
