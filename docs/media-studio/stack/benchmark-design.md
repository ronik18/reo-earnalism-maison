# Staged benchmark design (DRAFT for principal review, not to be run)

Status: draft. Nothing here is authorised spending. Prices are from evidence.md checked on 2026-12-16 (Runway credit = US$0.01) and must be re-read on the live pages before any run. Rows marked UNVERIFIED in evidence.md are not allowed into a stage until a person has confirmed them on the vendor page.

## 1. Budget caps (from mandate U4)

| Pool | Cap |
|---|---|
| Runway API credits | US$50 |
| Gemini API | US$10 |
| Managed GPU (Modal or Runpod, only through the existing job workflow) | US$15 |
| All pools | US$75 |

ElevenLabs audio runs on the existing subscription credits, not on these pools. Buying Runway credits, enabling Gemini billing or any GPU job needs the owner's explicit authorisation first; this document authorises none of it.

Runway note: cumulative purchases of $50 move the project to Tier 2 on Runway's own rule. Below that, Tier 1 allows 1 to 2 concurrent generations and 50 to 200 a day per model, so stage 1 may need two or three days of wall time.

## 2. Fixtures: 32 in total

Eight categories, four fixtures each: three development fixtures (D) and one held-out fixture (H). Held-out fixtures are written and sealed now, prompts frozen, and not looked at until stage 3.

| Code | Category | Pillar | What a fixture tests |
|---|---|---|---|
| P | Planetary scenes | Science of Everything | exact geometry, scale, lighting on a body; no invented features |
| M | Microscopic science | Science of Everything | cell, molecule, crystal; scientific plausibility |
| H | Hypothetical environments | What If? | an invented world that obeys stated physics |
| R | Historical reconstruction | Forgotten Worlds | source-grounded architecture and dress; no anachronism |
| L | Literary characters | Stories That Stay | face, costume and emotion held across shots |
| X | Complex motion | all | crowds, water, hands, camera moves, fast action |
| E | Reference editing | all | keep a canonical reference identical while changing one thing (image edit and video edit) |
| A | Audio | all | narration (English and Bengali), music cue, sound effect |

Each video fixture is a frozen record: prompt, reference image (if any), duration (5 s), aspect ratio, a one-line factual or visual checklist, and the reason it exists. Reuse existing validated references from the repository where they exist so Stage 4 can test real assets. Keep rejected outputs and a set of negative fixtures (prompts built to trigger known failures: extra fingers, text, wrong planet colours, anachronisms) in the archive.

## 3. Candidates

Video: `gen4.5`, `gen4_turbo` (older control), `veo3.1_fast`, `veo3.1`, `seedance2_5`, `kling_4`, `kling_4_5`, `wan3`, `happywan`, `hailuo3` (MiniMax H3), `gemini_omni_flash_1.2`; pixverse_v7 only after its 720p rate is confirmed. MAGI-2 is excluded (not on Runway; the open preview needs 8 Hopper GPUs; the flagship has no public licence).
Open weights on the GPU pool: Wan2.2 TI2V-5B (already in the toolkit, control), Wan2.2 I2V-A14B (needs 80 GB; speed unmeasured). MiniMax H3 weights are excluded unless the owner confirms the licence permits the compute location and use: the licence excludes the EU, UK, Korea and the USA, and requires a UI credit.
Image and edit: `gen4_image`, Nano Banana 2.1 and 3, GPT Image 2.6 (once confirmed), FLUX.2 klein 4B, Qwen-Image-Edit-2511 (existing), `aleph2` for video edit.
Audio: ElevenLabs Eleven v3, Eleven Music, Sound Effects; Qwen3-TTS 1.7B; ACE-Step v1.
Reviewers: Gemini 4 Hydrogen and Gemini 4 Neon.
No winner is named here.

## 4. What is measured (mandate U14)

Per clip, recorded in one table:
- Judged: cinematic quality; factual and visual accuracy against the fixture checklist; reference fidelity; motion naturalness; temporal coherence; character consistency; emotional effectiveness; prompt adherence. Each scored 1 to 5 by each rater on a written rubric.
- Preference: forced choice A or B or "no preference", from humans and, separately, from Gemini. Human and model-assisted results are reported in separate columns and never pooled.
- Defects: critical-defect count (a defect that makes the clip unusable) and first-pass acceptance (yes or no).
- Operations: generation latency; peak VRAM (open weights); GPU seconds consumed; billed generation spend (Runway credits from the API response, Gemini tokens from usage metadata, GPU dollars from the job record); manual interventions (minutes and count); failures and recovery (retries, timeouts, throttling).
- Cost per accepted second = (all generation spend + all correction spend: re-rolls, upscales, healing and masked edits, any extra GPU) divided by accepted usable seconds. Accepted usable seconds are seconds that pass the critical-defect gate and the pillar checklist after trimming. Reviewer spend (Gemini) is reported separately as measurement cost, not production cost. Cost per accepted scene is computed the same way. Manual minutes are reported alongside, not converted to dollars.

## 5. Blinding, randomisation, pairing

1. A script strips container metadata and watermarks, renames each clip to a random id, and normalises to the same resolution, frame rate and codec. Audio is removed for visual scoring; audio quality is scored in a separate pass on audio-only files.
2. A seeded random generator fixes the order of fixtures and the left or right position of A and B. The seed and the key are stored sealed by someone who does not rate.
3. Comparisons are paired: both candidates get the identical prompt, reference and duration on the same fixture. Seeds are fixed where an API allows it; where it does not, one take is generated per cell and the unseeded variance is noted.
4. Raters: the principal and, if available, one more person. Gemini scores each pair twice with A and B swapped to expose position bias; a pair where the two answers disagree counts as "no preference" for Gemini.
5. If a clip reveals its source (burned-in logo, text style), record it as a blinding break and score it anyway.

## 6. Stages, prices and what each can afford

Per 5-second clip at 720p, from evidence.md (price = credits x $0.01): `wan3` $0.50, `happywan` $0.50, `hailuo3` (768p) $0.50, `gemini_omni_flash` $0.51, `gen4.5` $0.60, `kling_4` $0.785, `veo3.1_fast` with audio $0.75, `seedance2_5` $1.50, `veo3.1` with audio $2.00, `kling_4_5` at 1080p $1.23, `gen4_turbo` $0.25. Minimums apply: `seedance2_5` at least $0.80, `aleph2` at least $0.56.

Stage budget split of the US$50 Runway pool: stage 1 $17, stage 2 $15, stage 3 $11, stage 4 $5, reserve $2.

### Stage 1: cheap screening (Runway $17, Gemini about $0.5, GPU none)

- Inputs: one development fixture each from P, M, H, R, L, X (6 video fixtures), plus E (reference editing) and A (audio) development fixtures.
- Clips are 3 s at the cheapest tier: `gen4.5` $0.36, `kling_4_5` 480p draft $0.20, `seedance2_5` 480p $0.80 (its minimum), `wan3` 480p $0.15, `happywan` 480p $0.15, `hailuo3` 768p $0.30, `veo3.1_fast` without audio $0.30, `gemini_omni_flash_1.2` 360p $0.06. Total $2.26 for the first seven plus $0.06 = about $2.32 per fixture.
- Affordable: 6 fixtures x 8 candidates = 48 clips for about $13.9. The reference-editing arm (4 image candidates on 4 fixtures at $0.05 to $0.19 each, plus one `aleph2` 3 s edit at $0.56) is about $2.0. Stage total about $15.9, leaving about $1.1 hold-back inside the $17 cap. No retries.
- Gemini reviews each clip once (Hydrogen only): 48 clips x about $0.007 = about $0.35 (see section 8).
- Purpose: remove candidates that fail critical defects on 3 of their 6 clips, or that cannot follow reference or duration. This stage makes no statistical claims; 6 fixtures cannot support one.
- Output: at most 3 survivors per video use plus the cheapest candidate that did not fail, as a cost control. Rule for survivor choice is set before looking: rank by first-pass acceptance, break ties by lower price. The principal reviews the survivor list before stage 2.

### Stage 2: head-to-head on survivors (Runway $15, Gemini about $2, GPU up to $9)

- Inputs: the remaining development fixtures (two more of each of P, M, H, R, L, X, and E). Clips are 5 s at 720p, three survivors per fixture.
- Affordable video clips = floor($14 / price per 5 s clip): $0.50 gives 28 clips; $0.60 gives 23; $0.785 gives 17; $1.50 gives 9; $2.00 gives 7. Fixtures = floor(clips / survivors). Minimum 8 fixtures; if the survivors are too expensive to reach 8, run only two survivors.
- GPU arm: Wan2.2 TI2V-5B on A100 80 GB, two batches of 12 clips. Using the toolkit's measured 215 s per clip plus 900 s decode and 600 s start overhead, and Modal's $2.69 an hour, each batch is about (600 + 900 + 12 x 215) / 3600 x 2.69 = $3.05, about $6.1 for 24 clips. Wan2.2 I2V-A14B (80 GB, unmeasured) gets one pilot of 4 clips capped at $3. Text-to-image and edit models (FLUX.2 klein 4B, Qwen-Image-Edit-2511 at about $0.12 a candidate as measured) are capped inside the pool.
- Scoring: full rubric, human pairwise preference, Gemini both orders. Paired comparisons by fixture.
- Output: up to 2 finalists per use.

### Stage 3: confirmation on held-out fixtures (Runway $11, Gemini about $1, GPU about $1)

- Inputs: the 8 held-out fixtures (one per category; E and A use their own candidates). 6 video fixtures x 2 finalists = 12 clips; a finalist at $0.60 gives about $7.2, one at $1.50 gives about $9 for 6 clips.
- Affordable: floor($11 / price) clips: $0.60 gives 18; $0.785 gives 14; $1.50 gives 7. With 6 fixtures, a clean sweep (6 of 6, two-sided exact p = 0.031) is the only result that clears 5 percent; 5 of 6 is not enough. Therefore this stage confirms or contradicts stage 2; it does not stand alone.
- Rule: stage 2 conclusions and the margin that counts as important are written down before this stage and not changed after seeing the held-out scores.

### Stage 4: one real production integration (Runway $5, Gemini about $0.5, GPU about $2)

- One real title chosen by the principal; a scene with 3 to 4 key-beat shots, each at most 5 s. About 8 clips at $0.60 = $4.8 including one re-take per shot.
- Run the whole path: reference sheets, generation through the routing layer, correction, assembly, audio, Gemini film review, human review. Record real manual minutes and failures. Cost per accepted second and per accepted scene are computed on real accepted footage.
- This stage tests integration, not preference. A model that wins on fixtures but fails integration is reported as such.

## 7. Stop rules

1. Each stage has its own cap with a 10 percent hold-back. When spent plus in-flight reaches 85 percent of a stage cap, no new jobs start except to finish a paired cell already begun. At 95 percent, stop everything in that pool.
2. Pool caps are hard: Runway $50, Gemini $10, GPU $15, total $75. When any pool is at 90 percent, report to the principal before further spend. No pool borrows from another.
3. No single clip may be quoted above $2.50 before it runs. Check the price from the live pricing page, then from the first task response; if the billed credits differ from the quote by more than 10 percent, stop that model and report.
4. One re-roll per cell, counted in cost per accepted second. No silent retries.
5. Futility: a candidate with critical defects in its first 3 clips of a stage is dropped for the rest of that stage.
6. Throttling: Runway returns 429 above the daily cap and THROTTLED when above concurrency. Do not spread work across extra projects or keys to avoid it.
7. Any API that returns a model or price that differs from the manifest stops that candidate (no silent substitution).
8. Stop the whole benchmark if a reviewer finds a blinding or data-leak failure that cannot be repaired, or if a licence blocker appears (see section 9).

## 8. Gemini reviewer cost, worked

Assume 295 tokens a second for video with audio (263 + 32; the docs conflict, evidence.md section b) and double it for safety. A 5 s clip is about 1,475 input tokens. Hydrogen: $1.50 per 1M input and $7.50 per 1M output; with 600 output tokens a review is about $0.0022 + $0.0045 = $0.007. Neon at $3 and $15 is about $0.013. A 60 s film is about 17,700 input tokens: about $0.04 on Hydrogen and $0.08 on Neon. Planned load: stage 1 about 56 reviews, stage 2 about 40 clips x 3 repeats x both models, stage 3 about 14 clips x 3 x both, stage 4 3 films x 3 x both: about $4 at the central estimate and about $8 with the 2x safety margin. That fits $10. Cost is not the binding limit; the human-agreement check is.

Calibration: before trusting Gemini, compare its preferences with the principal's on the stage 2 pairs. Report the agreement rate. If it is below 70 percent, Gemini is used only for defect flagging, not preference.

## 9. What counts as "no clear difference"

Pair outcomes are counted with ties excluded and reported with the number of ties.
- Preference: "clear difference" only if the two-sided exact sign test p < 0.05 with at least 8 non-tied pairs (needs 8 of 8, 8 of 9, 9 of 10, 10 of 12, or 13 of 16) and the human and Gemini results do not point in opposite directions. Otherwise "no clear difference", reported with a 90 percent interval for the win share.
- Scores: paired mean difference on the 5-point scale with a 95 percent bootstrap interval over fixtures. "No clear difference" if the interval includes 0 or if both ends are within plus or minus 0.3 (the practical margin, to be confirmed by the principal).
- Acceptance and defects: difference in first-pass acceptance with an exact or Wilson interval. If it includes 0, no clear difference.
- Cost: cost per accepted second with a bootstrap interval; two candidates differ in cost only if the intervals do not overlap.
- When quality shows no clear difference and cost differs clearly, the report states both facts and leaves the routing choice to the principal. The report never says "better" for a pair that falls under "no clear difference". With 6 to 12 fixtures per stage, most pairs will fall under "no clear difference"; that is an expected and honest result, not a failure of the benchmark.
- External leaderboards are used only to propose candidates.

## 10. Blockers to clear before any run

1. Owner authorisation and funded balances for Runway, Gemini billing and the GPU pool (mandate U4). None exists in this repository.
2. Confirm on the live pages the UNVERIFIED rows that a stage depends on: Veo and Seedance third-party terms through Runway; the 720p and 1080p rates of `gemini_omni_flash_1.2` and `pixverse_v7`; Gemini video token cost; GPT Image 2.6 price.
3. Decide MiniMax H3 weights: the licence excludes the USA, UK, EU and Korea and needs a UI credit.
4. Confirm whether Runway pay-as-you-go content may be used for training and whether that matters for this content.
5. Freeze fixtures and the sealed randomisation key.
