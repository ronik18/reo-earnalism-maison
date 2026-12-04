# One-command audiovisual skill (`eav make`): design and plan

Status: APPROVED by the owner's answers on 2 Dec 2026 (section 7). The lane starts at P1 once its episodic Tasks 7 and 6 are done.
Authority: `docs/superpowers/specs/2026-11-24-earnalism-revenue-strategy-design.md` (the content flywheel: one film per title,
Bengali and English versions, reels, learning tracks), `2026-11-30-episodic-films-design.md`, the owner's 2 Dec 2026 request.
Owner of the build: the audiovisual lane (`skills/earnalism-audiovisual`, mirror `.agents/skills/earnalism-audiovisual` byte-identical).
Root integrates, reviews, releases. Nothing here publishes, posts or spends outside the existing caps.

## 1. Goal

`python3 -m eav.cli make <source> --root R --langs bn,en` takes ANY cleared source (a book, an owned text, a knowledge series
outline) to a reviewed episodic film with voiceover and a theme-matched score, mixed as one designed experience, then stops at
the owner's gates with one `Next:` line. Re-running it resumes. It never spends past a cap, never skips a gate, never publishes.

Success means: a new title of a different genre and language reaches "owner watches the first package" with no new code and
only the owner's gate actions, inside the same caps as ঠাকুর্দ্দা.

## 2. What exists and what is missing (recon, 2 Dec)

| Exists (generic already) | Missing for "ANY source in one command" |
|---|---|
| Stage CLI (`init`...`bundle-film`), `orchestrate` (per-scene state, owner waits, caps, `--run`), ledgers and caps | A single front door: `make` state machine, one whole-run quote, one resumable `Next:` |
| ElevenLabs narration route, expressive tags, voicecheck, retime, scene voice | Auto narration quality loop (ASR word check, redo within credit budget), generic across languages |
| Shot plans, film-wide stills and film_clips jobs, shot scoring, fix rounds inside the reserve (episodic Tasks 2, 3, 5) | Style packs: genre-driven visual style, voice archetypes, score palette chosen by rule, not by hand |
| ACE-Step cues per scene, `mix.py` ducking and peak silence, VCSL bed | Film-level score arc: motif continuity, episode stingers and recaps, end sting |
| Episode markers and cue list (Tasks 1, 4) | Source adapters: `init` accepts only a Maison edition export; no file, EPUB or topic path |
| Reels, bundle, qc, clearance evidence | Second language that reuses the visuals and score (voice-only extra cost) |
| Title-specific code: only `voicecheck.py` mentions ঠাকুর্দ্দা; the rest is per-title JSON | A no-spend dry-run harness (stub providers) so the whole line can be tested end to end |

## 3. Approaches

A. **Wrapper only.** `make` chains today's commands. Cheapest, but the inputs stay hand-made (voices, style, score), so "any topic"
   is not met. Rejected.
B. **Front door + source adapters + style packs (recommended).** `make` is a thin state machine over `orchestrate`; new layers
   feed it generic inputs: source adapters, style packs and auto-cast, a film-level score arc, a quality loop. Reuses every
   stage and gate already built and reviewed.
C. **Rewrite as one new pipeline.** Cleanest on paper, throws away reviewed code and the cost ledgers. Rejected.

## 4. Design (approach B)

### 4.1 Source adapters -> one normalized `src.json`
`make` accepts: (a) a Maison edition export (today's path); (b) `--text file.md|.txt|.epub` with `--rights evidence.json`
(public-domain or owned work, evidence required, otherwise refused); (c) `--series outline.md` for a knowledge series: Claude
writes each episode script from the outline with a citation per factual claim, a fact-check pass, and the owner's sign-off on
the script, so the result is an original Earnalism work (rights: owned). A URL is never a source. Every adapter emits the existing
`src.json` shape (`_validate_export`), so everything downstream is unchanged.

### 4.2 Treatment and style packs
A treatment step classifies the work (genre, period, setting, tone, audience level) and picks a **style pack**: a versioned JSON
(`references/style-packs/<id>.json`) holding the visual-style anchors, prompt prefix, pacing and pause rules, voice archetypes
(narrator and character roles by language), and the score palette (instrumentation, tempo, mode per emotion). First packs: fable,
classic literature, history, science explainer, interview prep. A new genre = a new pack file, not code. The first run of each pack
or language needs the owner's listen (gate G3).

### 4.3 Cast and narration (generic)
Auto-cast from the roster by speaker gender, age and role. The narration loop becomes automatic: generate passage takes, ASR-check
each against the text (the real-ASR route proven on ঠাকুর্দ্দা), redo only the failing passages inside the credit budget, stop with
the list when the budget is out. Pauses follow punctuation and the pack's pacing rules; breaths stay in place.

### 4.4 Visuals
`plan-shots` proposals come from the pack; film-wide stills and film_clips jobs, scoring, and reserve-bound fix rounds are the
episodic Tasks 2, 3, 5 (landed). Claude's adherence review writes positive-only notes (FLUX has no negative prompt).

### 4.5 Score: theme-matched and one designed arc
Per-scene ACE-Step cues from the pack's palette and the scene's emotion tag (exists). New: a film-level **score arc**: a motif
seed and prompt anchor reused across scenes for continuity, a recap bed and a cliffhanger sting at episode edges (from the episode
cue list), an end sting, loudness -16 LUFS and true peak under -1.5 dBTP (exists in `mix.py`). The VCSL bed stays the fallback.

### 4.6 Languages
`--langs bn,en`: the second language reuses the shot plan, stills, clips and score. Only voice, captions and timing are redone,
so the extra language costs ElevenLabs credits, not compute. English is the AI translation, labelled as such (standing rule).

### 4.7 Whole-run quote, gates and caps
`make --quote` prints ElevenLabs credits, Colab CU, Modal US$, and wall time for the whole run before anything runs, as the
single figure the owner approves (extends `film-estimate`). Caps unchanged: Modal US$42.50/month and US$6 per title (US$7 for
atithi, samapti, megh-o-roudra), Colab 100 CU/month and 60 per title unless raised, ElevenLabs the plan's monthly credits.

Owner gates (only the owner acts; `make` waits and says exactly what to run):
G1 source and rights cleared; G2 the quote; G3 voice sample listen (first run per pack and language); G4 shot plan approval;
G5 watch the first package; G6 publish. A standing approval for G4 inside an approved quote is an owner decision (section 7).

### 4.8 Quality bar ("unforgettable") as a checkable rubric
Before the owner watches, Claude runs a review against a written rubric and attaches it: shots at 75 or more, narration at 80 or
more with ASR word errors listed, loudness and peak gates, caption accuracy, episode hook and recap present, no unlabeled AI
content, period and fact checks. The rubric lives in `references/quality-rubric.md`; a failing item blocks G5 and names the fix.

### 4.9 Dry-run harness
Stub providers (fake ElevenLabs, fake Colab/Modal, tiny deterministic media) let the whole `make` run end to end in CI at no
cost. Two golden titles: ঠাকুর্দ্দা (Bengali) and The Selfish Giant (English). A third non-book golden (a 3-episode science
explainer) proves "any".

## 5. Plan (lane-sized tasks; each follows the lane's TDD, mutation-checked tests and the mirror rule)

| Phase | Tasks | Done when |
|---|---|---|
| P0 | Finish episodic Tasks 7, 6, 8, 17 (in flight) | `episodes --score/--approve`, the docs and the gates land |
| P1 | `make` skeleton: state machine over `orchestrate`, one `Next:`, resume, `--quote`; dry-run harness and stubs | the Selfish Giant runs to "waiting on owner" in CI with stubs |
| P2 | Source adapters (file/EPUB/MD, series outline with citations); schema checks; de-title-specific cleanup of `voicecheck.py` | the same dry run starts from `--text` and `--series` |
| P3 | Style packs, auto-cast, score palette and arc | two packs produce different visual, voice and score plans for the same stub text |
| P4 | Automatic narration quality loop (ASR, budgeted redo); shared visuals across `--langs` | a bn+en dry run shows one visual set and two voice sets |
| P5 | Quality rubric review, trailer, reel and thumbnail derivation, Play-story bundle | the rubric report blocks a deliberately weak fixture |
| P6 | Real pilots, owner-gated: ঠাকুর্দ্দা via `make` (bn, then en), then one non-book series. First a dry offline rehearsal (no provider calls); real-provider pilots are separate and need the owner's spend approval. | measured credits, CU, hours per finished minute recorded; fixes folded back |

Sizing: P1 to P3 are about the size of the episodic Tasks 2 to 5 combined; P4 to P5 about half again; P6 depends on owner gates.
Parallel work: P2 and P3 do not share files and can run as two builders; P1 first, because both depend on its state shape.

## 6. Risks and controls

- **Scope.** "Any" is bounded by the pack set and adapters; a new genre is a pack file. Control: P6 proves a non-book series before we claim "any".
- **Rights.** Copyrighted sources: refused without evidence. Series scripts are original with citations and a human sign-off.
- **Quality drift.** FLUX and ACE-Step limits show up as low shot scores; the reserve-bound fix rounds and the rubric catch it. Cost ceiling stays the cap.
- **Moderation and ASR limits.** ElevenLabs can block violent lines; the loop re-records on a neutral line and logs it, as on ঠাকুর্দ্দা.
- **Cost surprise.** One quote before anything runs; every step reserves against the ledgers before it starts.
- **Voices.** Roster only; no cloning of real people without written consent.

## 7. Owner decisions (2 Dec 2026, the owner's answers)

1. **First sources:** books and owned or public-domain texts first, then knowledge-series scripts (series after the P2 adapters).
2. **Languages per run:** `bn` and `en` together, with shared visuals and score; English stays labelled as AI translation.
3. **Standing approval:** the owner may pre-approve G4 (shot plan) inside an approved quote and a style pack the owner has listened to.
   A run then stops only at G3 (voice listen), G5 (watch the first package) and G6 (publish). The owner still approves the money (G2),
   every release and every first listen per pack and language; the lane never writes an approval the owner did not give.

## 8. Non-goals

Auto-publish or auto-post; any spend beyond the caps; new paid services or wrappers; cloning real voices; child-directed content; replacing
the reviewed stage commands.
