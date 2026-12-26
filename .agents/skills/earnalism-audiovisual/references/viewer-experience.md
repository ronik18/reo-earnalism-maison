# Viewer experience (the viewer rubric)

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

What a viewer of an Earnalism film, fable, history episode or Short should get, in five dimensions, and what enforces each
point **today**. This is the readable form of [`viewer-rubric.json`](viewer-rubric.json) (schema `eav.viewer-rubric/1`,
version 1). It adds no measurement, no threshold and no score: every row names a check that already exists in the code, a
named human sitting, or says that nothing enforces it.

**Automated scores are not human satisfaction.** A passing gate or score permits an independent review; it never replaces one.
No score here predicts retention, reach or revenue. A film can pass every check in this file and still bore the person
watching it; the only evidence of satisfaction the skill holds is a person's own words after watching (the owner's G5
watch) and, after publication, the owner's YouTube Studio export (`analytics`, advice only).

## How to read it

- **Kind.** `hard_gate`: a fail, or a check that did not run, rejects the piece or holds the step; it is enforced by a
  command that refuses, or by a named person's sitting. `scored`: a number or an advice line that informs a decision and
  blocks nothing by itself (a quality-rubric item named in the last column still blocks G5 where its own rules say so).
- **Enforced by.** A command with the module and name it rests on (`tests/test_viewer_rubric.py` checks that each
  command is in the `eav.cli` parser and each name is in its module); or `human:` with the sitting (table below); or
  `none: PROPOSED (not implemented)`. A hard gate is never `none`.
- **Counts.** 57 criteria: 41 hard gates and 16 scored; 41 enforced by a check, 11 by a human
  sitting, 5 by nothing.
- A threshold is never repeated here. Read it where it lives: the named module, [quality rubric](quality-rubric.md),
  [film recipe](film-recipe.md) section 4 (R1–R12), [reference pipeline](reference-pipeline.md),
  [gate triage](gate-triage.md).

## Relationship to the quality rubric

[`quality-rubric.json`](quality-rubric.json) (schema `eav.quality-rubric/1`) is the **production** rubric: a P5-aware
`make` evaluates its 23 items on one finished film and reports `ready_for_owner` or `blocked` before G5. This file is the
**viewer** view of the same toolkit and it differs in three ways:

1. **It is not evaluated by any command.** It is a map. There is no viewer score, no viewer verdict and no report file.
   A command that computed one would be a new measurement: PROPOSED (not implemented), see the last section.
2. **It is wider.** It also covers what the quality rubric leaves to other stages: the paper edit, the reference-v1 check
   line, the import check, the still review, the reel checks, rights, the sittings.
3. **It references, never duplicates.** Where a criterion is the viewer's side of a quality-rubric item, the last column
   names that item's id, and the item keeps its own status rules (`not_run` is never a pass; label items are never
   waivable). Each quality-rubric id appears at most once. One item has no row here: `motion.shot_span` (the style
   pack's pace hint, advice); the viewer's side of pacing is `narrative.paper_edit` and `narrative.new_information`.

When the two disagree, the code decides and both files are corrected to it; neither file can waive, lower or pass a gate.

## The content the skill really makes

| Category | Name | What it is | Recipe | Style packs |
|---|---|---|---|---|
| `literary_film` | Literary long-form film | The cinematic audiobook film of a cleared Bengali or English literary text, narrated word for word | [film-recipe.md](film-recipe.md) | `classic-literature` |
| `fable` | Fable | A fable or folk tale film on the same film route (Aesop's fables in English, The Selfish Giant) | [film-recipe.md](film-recipe.md) | `fable` |
| `history_episode` | Indian-history episode | One chapter film of a series built from a manuscript, with a claims ledger and a fact check | [series-build.md](series-build.md) | `history`, `political-history-documentary` |
| `short_reel` | Short or Reel cut | A 60 s or 120 s 1080x1920 story reel for YouTube Shorts and Instagram Reels, its own 9:16 composition | [reel-recipe.md](reel-recipe.md) | – |

The style packs `science-explainer` and `interview-prep` ship in `references/style-packs/`, but no title in
`production/audiovisual/` uses either, so they have no category rubric here. A category rubric is the rows of the tables
below whose "Applies to" names it ("all" is every category). What differs by category:

- **Literary film and fable:** the full film route. Exact text, paper edit, check line or stills gate, still review,
  sound gates, episodes, the owner's G5 watch.
- **History episode:** the film route plus the claims ledger and fact check, the Reconstruction label and the faceless
  gate; the identity row does not apply (no face is shown).
- **Short or Reel:** its own script rules, hook onset and loop close, and the reel review. A row whose "Applies to" does
  not name Short is not claimed for a reel here. A reel is never a crop of the film.

## Hard rejection gates

A piece is rejected, or a step refuses, on any one of these, whatever any score says. This list is the `hard_gate` rows
below, grouped by what the viewer would have met.

1. **The wrong words.** Narration that differs from the cleared text (`narrative.exact_text`), a cut-off unit
   (`audio.truncation`), a reel that invents or misstates the book (`narrative.reel_truth`).
2. **A broken picture.** A certain-fail still on the legacy route (`visual.still_gate`), a candidate that is not clean
   on reference-v1 (`visual.check_line`), a pasted reference, a dark band or a masked edit that changed a pixel outside
   its mask (`visual.import_check`), a heal drawn on ground a harmonic fill cannot reproduce
   (`visual.heal_eligibility`), a pupil defect (`visual.faces`), a failed motion gate (`visual.motion_gate`), bars,
   hitches or flashes (`visual.frame_safety`), an unreviewed still or an open high defect (`visual.canon_review`).
3. **A dead stretch.** No new information for longer than R1 allows, a reused still, an unapproved paper edit
   (`narrative.new_information`, `narrative.paper_edit`), an episode below its gate (`narrative.episode_structure`).
4. **Sound that fails the listener.** Loudness or true peak out of range, the voice not over the music, music over the
   dramatic peak, digital zero, a sound off its picture, an unheard mid-phrase cut (the `audio.*` hard gates).
5. **A wrong or unsupported fact.** A period-wrong object (`educational.period_accuracy`), an unsupported claim in a
   history script (`educational.claims_supported`), an unlabelled reconstruction (`educational.reconstruction_label`),
   broken captions, a missing translation label.
6. **Not cleared, not labelled, not for this audience.** No rights evidence, a missing licence record, no AI disclosure
   in the metadata, a shot design the reference pipeline refuses, a face in a political-history film, no owner
   clearance, an upload whose audience class is not recorded for that video (the `audience_fit.*` hard gates).
7. **Nobody looked.** The anomaly review, the reference picks, the first-package listening review and the finished-cut review
   are hard gates that no command passes without an independent review (`visual.anomaly_review`, `visual.reference_picks`, `audio.owner_listen`,
   `audience_fit.owner_watch`). A gate that did not run, and anything nobody saw or heard, is unassessed, never a pass.

Existing overrides stay what they are (a recorded reason on `pick`, the owner's `--accept-film-score`, a period
override with the owner's reason): each is a named person's recorded decision, not a way round a gate.

## The criteria

### Narrative

Does the story arrive whole, in order, and keep giving the viewer something new?

| Criterion | Kind | Applies to | What is judged | Enforced by | Quality rubric |
|---|---|---|---|---|---|
| `narrative.exact_text` | hard_gate | film, fable, history | The film narration speaks the cleared text exactly, every unit once; a tagged script whose words differ is refused. | `import-take` (`eav.take.check_script`: exact-text check) | – |
| `narrative.paper_edit` | hard_gate | film, fable, history | Each scene's shot plan meets R1 to R3 (new information within 6 s, shot density, one motivated peak) and is approved before anything is generated. | `plan-shots` (`eav.shotplan.check`: R1-R3, R11, R12) | – |
| `narrative.plan_fidelity` | scored | film, fable, history | No frame contradicts the text (R7) and each scene reuses an earlier motif, changed (R8); the code only flags a missing note or motif. | human: `plan_review` | – |
| `narrative.new_information` | hard_gate | film, fable, history | The finished cut has no stretch over 6 s without new information and reuses no still inside a scene without a beat between. | `qc` (`eav.qc.new_info_gaps`: new_info, holds) | – |
| `narrative.episode_structure` | hard_gate | film, fable, history | Every episode part opens on a hook, carries a recap after the first, and the episode score reaches its gate. | `episodes` (`eav.episodes.GATE`: episodes --score (E1-E4)) | `story.episodes`, `story.hook_recap` |
| `narrative.retention_plan` | scored | film, fable, history | Cold open inside 30 s, a new beat before any 180 s stretch, chapter cards on a long film, an end line naming the next episode. Advice only. | `retention` (`eav.retention.REHOOK_MAX_S`: retention plan (advisory)) | `story.rehook_spacing`, `story.chapter_cards` |
| `narrative.delivery_fit` | scored | film, fable, history | Expressiveness, mood fit and smooth transitions: judged items that files cannot answer; not_run until root reviews them. | human: `critique_review` | `story.critique_expectations` |
| `narrative.reel_script` | hard_gate | Short | A reel script has a hook of 1 to 8 words, the word budget of its length, and its measured narration fits the length within 3 s. | `reel` (`eav.reel.validate_script`: reel script rules) | – |
| `narrative.reel_hook_loop` | hard_gate | Short | The voice starts on the first frame and the last image leads back into the first (hook onset and loop close). | `qc` (`eav.qc.loop_score`: hook_onset, loop_close) | – |
| `narrative.reel_truth` | hard_gate | Short | A reel may condense, but every claim is true to the book and no scene is invented. | human: `owner_script_approval` | – |
| `narrative.story_satisfaction` | scored | all | Whether a viewer new to the story follows it, cares and wants the next part. No check measures this before release. | none: PROPOSED (not implemented) | – |

### Visual

Is every picture free of the defects a viewer notices, and true to the world the bible fixed?

| Criterion | Kind | Applies to | What is judged | Enforced by | Quality rubric |
|---|---|---|---|---|---|
| `visual.still_gate` | hard_gate | all | A FLUX still with an anachronism, a wrong eye count or a detached hand is a certain fail and is not picked; a gate that did not run is never a pass. Legacy route: the Qwen-Image-Edit cell writes no gate file. | `import`, `pick`, `film` (`eav.colab_jobs.GATE_ANCHOR_PASS`: stills gate (<stem>.gate.json)) | – |
| `visual.check_line` | hard_gate | film, fable, history | On reference-v1 a candidate is clean only when no detector fails or is unreviewed and its review record holds no high or medium defect; a reference is frozen only from a clean candidate. | `check-candidates`, `refpipe-freeze` (`eav.checkline.clean`: check line) | – |
| `visual.import_check` | hard_gate | all | An edit candidate that pasted its reference, carries a dark band, or (a masked edit) changed a pixel outside its mask is flagged at import and held at the pick. | `import`, `pick` (`eav.importcheck.check_files`: import check (ref_paste, black_bands, mask_outside)) | – |
| `visual.heal_eligibility` | hard_gate | film, fable, history | A local harmonic fill is allowed only for an object on flat, evenly lit, low-texture ground; an ineligible heal is refused before any pixel is drawn and routed to a masked edit (added 15 Dec 2026). | `touchup` (`eav.patchgate.heal_eligibility`: heal eligibility) | – |
| `visual.canon_review` | hard_gate | film, fable, history | Every still and clip of the cut has the independent reviewer's record of its sha256 against the bible canon, with no open high defect; otherwise the film score is held below its gate. | `still-review`, `film-score` (`eav.stillreview.evaluate`: still review) | – |
| `visual.faces` | hard_gate | film, fable, history | No double or missing pupil on a still or held over a take; a shot whose face was not judged is listed, never passed. | `qc`, `facegate` (`eav.facegate.VERSION`: faces) | – |
| `visual.identity` | hard_gate | film, fable | Legacy route: each character's earring size and torso colour match the bible anchor and the scene's other shots. On reference-v1 this gate does not run; likeness, age and costume are caught by the still review. | `qc`, `film` (`eav.identitygate.VERSION`: identity) | – |
| `visual.motion_gate` | hard_gate | film, fable, history | No Wan take with a failed or not-run motion gate is used; a review verdict is looked at by a person. | `import`, `motiongate` (`eav.motiongate.check_clip`: motion gate) | `motion.clips_gate` |
| `visual.edges` | scored | film, fable, history | Outline loss, flicker, smear and fade in a take. Uncalibrated: a finding is a review, never an automatic redo. | `edgegate`, `shot-score` (`eav.edgegate.THRESHOLDS`: edges (review only)) | – |
| `visual.shot_score` | scored | film, fable, history | Each picked shot's score against its plan line reaches the shot-score threshold; the quality rubric blocks G5 below it. | `shot-score` (`eav.shotscore.THRESHOLD`: shot-score) | `picture.shot_scores` |
| `visual.film_score` | hard_gate | film, fable, history | The film score of the exact cut reaches its gate; qc and social refuse a cut below it or scored on another cut. | `film-score`, `qc`, `social` (`eav.film_quality.FILM_QUALITY_MIN`: film-score) | `picture.film_score` |
| `visual.frame_safety` | hard_gate | film, fable, history | No black bars, no single-frame hitch inside a dissolve, at most 3 flashes a second and no unplanned luminance jump. | `qc` (`eav.qc.black_bars`: black_bars, hitches, flashes) | – |
| `visual.anomaly_review` | hard_gate | all | Eyes, pupils, hands, fingers, outline, faces, costume, background and objects seen at full size, shot by shot; doubt is a defect and anything not seen is unassessed. | human: `anomaly_review` | – |
| `visual.reference_picks` | hard_gate | film, fable, history | On reference-v1 the character sheets and plates every shot is composed from are frozen on an independent review of each exact picture (or the owner's own words for picks the owner made). | human: `owner_sitting` | – |
| `visual.reel_composition` | hard_gate | Short | A reel is its own 9:16 composition, never a crop of the film, with a clean frame: no subtitles, stickers or logos burned in. | human: `reel_review` | – |
| `visual.appeal` | scored | all | Whether a viewer finds the pictures beautiful and the world coherent. No check measures appeal. | none: PROPOSED (not implemented) | – |

### Audio

Is the voice clear, complete and above the music, and does the sound belong to the picture?

| Criterion | Kind | Applies to | What is judged | Enforced by | Quality rubric |
|---|---|---|---|---|---|
| `audio.narration_quality` | hard_gate | film, fable, history | The narration score of the current takes reaches its gate and no take has an unaccepted failed voicecheck. The score is signal-level: it cannot hear a wrong word. | `score`, `bundle-audio`, `film`, `preview` (`eav.quality.QUALITY_MIN`: narration score) | `sound.narration` |
| `audio.truncation` | hard_gate | all | No narration unit that looks cut off is assembled until a validated audio check (or the owner) has accepted it, or it is regenerated. | `import`, `film`, `reel`, `bundle-audio` (`eav.qc.truncation_suspects`: suspect_truncated) | – |
| `audio.word_check` | scored | film, fable, history | The spoken words match the text by transcript. Its absolute limits are uncalibrated and only warn; a word check that did not run is advisory in the quality rubric. | `voicecheck` (`eav.voicecheck.check`: words (warning until calibrated)) | – |
| `audio.loudness_peak` | hard_gate | all | Integrated loudness inside the delivery tolerance and true peak at or under the limit. | `film`, `qc` (`eav.film.SHOT_TP_MAX`: loudness, true_peak) | `sound.loudness`, `sound.true_peak` |
| `audio.voice_margin` | hard_gate | film, fable, history | The voice stays over the music inside the margin range in every scene, and over everything that is not voice. | `qc` (`eav.qc.MARGIN_RANGE`: margin) | `sound.voice_margin` |
| `audio.peak_and_silence` | hard_gate | film, fable, history | The music bus is silent over the dramatic peak and the delivered film has no run of digital zero. | `qc` (`eav.qc.PEAK_SILENCE_DB`: peak_silence, digital_zero) | – |
| `audio.sound_on_picture` | hard_gate | film, fable, history | Every sound a shot lists is placed over that shot (R4). Day and night match and the J or L cut are reviewer only. | `qc` (`eav.qc.sound_on_picture`: sound_on_picture) | – |
| `audio.heard_splits` | hard_gate | film, fable, history | A cut that falls between words with less than breath_min of silence is listened to and marked heard, or moved. | `heard`, `qc` (`eav.shotplan.unheard_splits`: heard_splits) | – |
| `audio.score_arc` | scored | film, fable, history | Every edge cue of the confirmed score arc is in its scene's music spec; nothing is checked without a confirmed arc. | `make` (`eav.rubric.SCHEMA`: quality rubric item) | `story.score_arc` |
| `audio.owner_listen` | hard_gate | all | Automated audio checks are advisory: an independent review of the first narration package, hearing only through a validated audio check, is the listening assessment; what nobody heard stays unassessed. | human: `owner_listen` | – |
| `audio.listening_pleasure` | scored | all | Whether a listener finds the voice warm and the score fitting over a whole film. No check measures it. | none: PROPOSED (not implemented) | – |

### Educational

Is what the film shows and says accurate for its period and its sources, and can it be read along?

| Criterion | Kind | Applies to | What is judged | Enforced by | Quality rubric |
|---|---|---|---|---|---|
| `educational.period_accuracy` | hard_gate | film, fable, history | No period-wrong object or term in the world bible or the prompts, or the owner's recorded reason for one. | `lookbook-check`, `make` (`eav.periodcheck.check`: period check) | `label.period` |
| `educational.claims_supported` | hard_gate | history | Every date, number, quotation and label in a series script is on the claims ledger with its source, and the reviewer's fact check is bound to the current scripts. | `claims`, `make` (`eav.claims.check`: claims ledger and fact check) | `label.factcheck` |
| `educational.reconstruction_label` | hard_gate | history | A picture that stages something not photographed or filmed is labelled Reconstruction on that shot. | human: `plan_review` | – |
| `educational.captions` | hard_gate | film, fable, history | Captions are clean, each cue on its unit, within the language's characters per second. | `qc`, `make` (`eav.qc.check_captions`: captions) | `captions.accuracy`, `captions.cps` |
| `educational.translation_label` | hard_gate | film, fable, history | A derived-language film carries the AI translation label on its cards; never waivable. | `make` (`eav.rubric.NOT_WAIVABLE_DIMENSIONS`: quality rubric item) | `label.ai_translation` |
| `educational.learning_outcome` | scored | all | Whether a viewer understands and remembers the story, its language or the history afterwards. No check measures learning. | none: PROPOSED (not implemented) | – |

### Audience fit

Is the piece cleared, labelled and designed for the adult audience and the active regions it is made for?

| Criterion | Kind | Applies to | What is judged | Enforced by | Quality rubric |
|---|---|---|---|---|---|
| `audience_fit.rights` | hard_gate | all | The source carries cleared rights evidence for its basis; a title without it is refused at the start. | `init`, `rebase-source` (`eav.sourcerights.check`: source rights) | – |
| `audience_fit.licences` | hard_gate | all | Every stem, sound and still has a verified licence record; never waivable. | `make` (`eav.rubric.NOT_WAIVABLE_DIMENSIONS`: quality rubric item) | `label.licences` |
| `audience_fit.ai_disclosure` | hard_gate | all | The AI disclosure is in the media file's metadata and none is shown on screen; never waivable. | `make` (`eav.rubric.NOT_WAIVABLE_DIMENSIONS`: quality rubric item) | `label.disclosure` |
| `audience_fit.shot_design` | hard_gate | film, fable, history | On reference-v1 a shot plan with more than 3 faces, an animal group over 2, lettering, a pointed weapon, a wound or a blood-coloured stain is refused at approval (V2, V3, V4). | `plan-shots` (`eav.shotlint.lint`: V2, V3, V4) | – |
| `audience_fit.faceless_history` | hard_gate | history | A political-history film shows no face: the faceless gate and the shot-plan lint hold the release pack. | `facegate`, `series-pack` (`eav.seriespack.SCHEMA`: faceless gate, L12) | – |
| `audience_fit.clearance` | hard_gate | all | The per-title clearance (audio, video, series sensitivity) and the active-region publication scope are the owner's records; nothing is staged or published without them. | human: `owner_clearance` | – |
| `audience_fit.adults_only_upload` | hard_gate | all | Every upload carries the audience class recorded for that video with its reason (the adults-only rule is about website accounts, not a video's audience); a video classed as made for kids is held for the owner's audience-policy decision. The AI toggle is on and the specific how-it-was-made line is present. social writes the draft checklist; the upload is the owner's. | human: `owner_upload` | – |
| `audience_fit.packaging` | scored | film, fable, history | Title length, one subject, legibility at small size, Bengali conjuncts, no logo. Advice only; the pick is the owner's. | `packaging` (`eav.packaging.SCHEMA`: packaging checks (advisory)) | `picture.packaging` |
| `audience_fit.reference_benchmark` | scored | film, fable, history | The observed targets of the owner's reference videos: observed, not proven to cause retention. Advice only. | `benchmark` (`eav.benchmark.SCHEMA`: reference benchmark (advisory)) | `story.benchmark` |
| `audience_fit.shorts_plan` | scored | Short | Two native vertical Shorts per episode on the reel route, each ending on an open loop or the next episode. A plan only. | `season` (`eav.season.SCHEMA`: season plan (advisory)) | – |
| `audience_fit.owner_watch` | hard_gate | all | An independent reviewer that did not make the finished piece accepts that exact cut (`episodes --approve --independent-review`); the owner's one step is the publish press. | human: `owner_watch` | – |
| `audience_fit.published_performance` | scored | all | After publication only: the owner's YouTube Studio export read into one keep, repackage or stop advice a week. Under 10 videos every difference is noise. | `analytics` (`eav.analytics.SMALL_SAMPLE`: weekly analytics (advisory, after release)) | – |
| `audience_fit.satisfaction_forecast` | scored | all | A forecast, before release, of how satisfied the intended adult audience will be. None exists, and no existing score is one. | none: PROPOSED (not implemented) | – |

## The human sittings

| Sitting | What it is |
|---|---|
| `plan_review` | The independent reviewer's read of a scene's paper edit before plan-shots --approve (references/briefs/review.md) |
| `anomaly_review` | The minute anomaly review of every cut before it is sent (SKILL.md, references/anomaly-review.md) |
| `critique_review` | Root's answers to the critique's judged items (make/critique, critique-review-NN.json) |
| `reel_review` | The reel review before a reel is sent (references/reel-recipe.md, Review the reel) |
| `owner_sitting` | The reference-v1 sitting: sheet picks, voice and pronunciation list by independent review (refpipe-freeze --independent-review); the quote stays the owner's (owner-sitting) |
| `owner_script_approval` | The independent review of a reel script before its narration (references/reel-recipe.md, Order of work) |
| `owner_listen` | The independent review of the first narration package and of every listen line (no person listens) |
| `owner_watch` | The independent review of the finished film at G5 (episodes --approve --independent-review, or review for older films) |
| `owner_clearance` | The owner's per-title clearance records (audio, video, series sensitivity, publication scope) |
| `owner_upload` | The owner's own upload, from the checklist that social writes |

Who may hold a sitting is fixed elsewhere: the reviewer is independent of the author ([autonomy](autonomy.md)); the
owner's money, rights and publishing decisions are the owner's alone and are recorded with the owner's words; creative
reviews and picks are independent reviews recorded as themselves.

## Added 15 Dec 2026

Two rows rest on code added on 15 Dec 2026 (`eav/patchgate.py`):

- **Heal eligibility** (`visual.heal_eligibility`): a local harmonic fill is allowed only for an object on flat, evenly
  lit, low-texture ground; this is measured on the band around the selection; an ineligible heal is refused before any
  pixel is drawn and routed to a masked edit.
- **Exact out-of-mask pixel equality** for masked edits, checked at import, pick and reference freeze (the
  `mask_outside` part of `visual.import_check`).

GPU validation of masked editing ran twice that day on the same 18 candidates. On an L4 at NF4 the out-of-mask
guarantee held on 18 of 18 and none was usable. On an RTX PRO 6000 Blackwell at bf16 the guarantee held on 18 of 18 and
an independent review accepted 2 of 18 (a plate with two small figures removed; no character anchor). The pixel
guarantee is validated on a GPU; the route's picture quality is not ([Colab profiles](colab-profiles.md), section 5).

## PROPOSED (not implemented)

Each of these is a `scored` row with `enforced_by: none`. None exists in the code, none is measured, and none may be
quoted as a result.

| Criterion | What would be needed before it could be built |
|---|---|
| `narrative.story_satisfaction` | A defined panel or the owner's own structured notes after G5, recorded per film; several films before any pattern is read. |
| `visual.appeal` | The same human record. No image-quality metric in the code measures appeal; one would be a new dependency and a new claim. |
| `audio.listening_pleasure` | A listening record per film beyond the first-package listen; no check hears warmth or fit. |
| `educational.learning_outcome` | A way to ask viewers what they understood (outside the toolkit), and the owner's decision that it is in scope. |
| `audience_fit.satisfaction_forecast` | Published-performance history across at least the 10 videos `analytics` needs before it reads a difference as more than noise, and even then a comparison, not a forecast. |

## Coverage for one title

`python3 -m eav.cli viewer-coverage --root <title root> [--category literary_film|fable|history_episode|short_reel]
[--json]` reads `viewer-rubric.json` and the title's `record.json` and prints, for each row, one of:

| Status | Meaning |
|---|---|
| evidence | The command or sitting that enforces the row left a record for this title (which, how many, the last day) |
| no evidence | Every command of the row is one the report can see, and none left a record: the row is unassessed |
| not tracked | The report has no probe for the row's command or sitting, so it cannot say. Never read it as missing |
| proposed | The rubric says nothing enforces the row yet |
| not applicable | The row is not for the category asked for |

It reports coverage only. Evidence means a record exists, not that the check passed (seventeen failed `qc` runs are
evidence), and no row is a viewer score. It writes nothing. The probes are in `eav/viewer_coverage.py`. Seven sittings have
none yet (`owner_clearance`, `owner_upload`, `owner_watch`, `owner_script_approval`, `plan_review`, `anomaly_review`,
`reel_review`) and twelve commands (`analytics`, `benchmark`, `claims`, `edgegate`, `facegate`, `heard`,
`lookbook-check`, `packaging`, `retention`, `score`, `season`, `series-pack`): a row enforced only by those is
`not tracked`.

## Changing this file

Edit `viewer-rubric.json` and the matching row here together, raise `version`, and run
`python3 -m pytest -q tests/test_viewer_rubric.py` from `software/`. A new `hard_gate` needs a real command or a named
sitting first; an idea with neither is a `scored` row with `none: PROPOSED (not implemented)`. Evidence about audiences
(what public data shows, with its limits) is kept in [audience evidence](audience-evidence.md), not here.
