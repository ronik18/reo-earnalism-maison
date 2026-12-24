# Production record

One title root, one record, one writer. `record.json` (schema
`earnalism.audiovisual_record.v1`) is written atomically by `eav.record.Record`.

## Title root layout

```
<root>/record.json          source binding, artifacts (path, sha256, bytes, meta), events
<root>/source.json          the exact Maison export (edition, revision, content_sha256)
<root>/plan.json            scene plan + the voice preset used
<root>/jobs/<job_id>/       inert Colab/Modal bundle: notebook, inputs zip, build-manifest.json
<root>/narration|stills|music/<job_id>/   verified Colab or Modal outputs (or sliced ElevenLabs takes)
<root>/jobs/<job_id>/take-manifest.json   import-take: takes/, scripts/ and every sha256
<root>/reel_clips/<job_id>/ verified Wan clips + import receipt
<root>/film/film-NN/        narration.wav, timing.json (+provenance), .srt, mix.wav, film-NN.mp4
<root>/reels/reel-N/        script.json, caption.txt, narration.wav, shots.json (planned from the
                            measured narration by --plan-shots), reel-N.mp4
<root>/specs/world-bible.json   the title's world bible (plan-shots --bible default)
<root>/film/film-NN/shots/  <scene>.input.json (planner input, Claude + reviewer), <scene>.json (plan with
                            approval + input sha256), AV script (two columns)
<root>/film/film-NN/voice/<scene>.wav   re-timed scene narration (retime); beside each take
                            <take-stem>.voicecheck.json, plus voicecheck-profile.json
<root>/film/film-NN/audio/<scene>.mix.wav + .mix.json   per-scene cue and mix (stems, peak, margin, fx,
                            voice/bed sha256, lineage, feedback applied, keep, steer)
<root>/film/film-NN/audio/<scene>.bed.<sha12>.wav   the mix's pre-master bed (KEEP spans are copied from it)
<root>/film/film-NN/audio/feedback/<scene>-<mix sha12>[-N].json   owner cue feedback (`cue --feedback`), immutable
<root>/film/film-NN/shots-cache/, clip-picks.json   per-shot renders keyed by hash; Wan take picks
<root>/stills/<job_id>/<key>--cN.png + gate.json    candidates with their gate results; picks/ and
                            picks/gate-overrides.json (single stills; reasons recorded)
<root>/film_clips/<job_id>/ Wan clips <key>.mp4, <key>.last.png, depth maps (*.depth.png), sfx files + licences
<root>/jobs/adopt-<scene>-<kind>-<hash>/adoption.json   an adoption (`adopt`): bindings, sha256, licences,
                            provenance; its files in stills|film_clips|music/<that id>/ (0 CU, never on the ledger)
<root>/film/film-NN/film-NN-<scene>.mp4   one scene's own cut (`film --shots --scene`; artifact scene_film)
<root>/../title-caps.json   per-title lifetime caps, pinned in record.json at init (`title_caps`; else the one
                            beside the ledger or the nearest above it; default 60 CU, printed by status)
<root>/gate-calibration.json  from approved stills; makes needs_review blocking at pick
<root>/qc/                  report.json, contact sheets
<root>/maison/              audiovisual-clearance-evidence.draft.json
<root>/orchestrate.json     the coordinator's settings (`orchestrate`): rates, title, author, logo, end_card, burn,
                            parallel, modal; <root>/specs/<scene>.<stills|film_clips|music|cue>.json its inputs
<root>/orchestrate/summary-<YYYY-MM-DD>.md   what waits on the owner and the operator, and the caps (<= 30 lines)
<root>/.orchestrate.lock    one orchestrator per title root (not committed)
<root>/../codex-prompts/owner-colab-batch-<YYYY-MM-DD>-<HHMMSS>-<slug>-<n>.md   one Colab batch for the owner's Codex
                            run: that run's jobs only, written once and never rewritten
<root>/../allowance-ledger.json   shared CU ledger (all titles)
```

## What must be in it before release

- **Source**: edition id, revision id, content_sha256, export sha256, rights at export.
- **Voice**: model repo and revision, preset key and the exact description, clause if any.
  ElevenLabs narration (`import-take`): engine, model (`eleven_v3`), voice name and id,
  credits used (on the job, never the CU ledger, which records the job at 0 CU), the tagged
  scripts and source takes with their sha256, the cut of every join and which joins were
  estimated, voice style `continuous`.
- **Every generator output**: job id, model and revision (resolved at run time for FLUX and
  ACE-Step), seeds and prompts (inside the inputs zip), output hashes, forecast and actual CU (for a Modal run, the ledger's `modal_spend` rows: usd, seconds, status).
- **Score**: route (VCSL editorial or ACE-Step cues), licence, cue hashes. Owner cue feedback: the event
  `cue/feedback_recorded` (scene, candidate and base plan sha256, record path and sha256, KEEP and note counts)
  per record, and each later `mix.json`'s `lineage`, `feedback`, `keep` and `steer`. KEEPs the owner voided after
  new narration: `mix.json` `voided_keep` and the event `cue/keeps_voided` (scene, by, reason, old and new voice
  sha256, spans).
- **Measured timing**: `timing.json` with `provenance` = {method `eav.film.narration_track`,
  measured_with `ffprobe`, WAV sha256s, narration job id}; for a chunked narration job the
  id is the group id plus `narration_chunk_job_ids` (every chunk, in order).
- **Chunks**: a chunk's `colab_job` artifact, `job/built` and `cli/job_target` events, `job.json`
  and build manifest carry `chunk: {index, of, group}`.
- **Retouches**: a `still_retouch` artifact (`stills/retouch/<key>-<n>.png`) and a
  `retouch/applied` event per retouch, holding target, key, source path, sha256 and job id, the
  source retouch when chained, regions, method, output sha256 and reason; `retouch/undone`
  retires one. The film artifact's `stills_by_key` names each retouched key's retouch.
- **Renditions**: film and reel hashes, durations, loudness, true peak, loop score.
- **Review**: QC report, independent review result, everything not reviewed marked `unassessed`.
- **Paper edit (R11)**: for every scene, the approved shot plan: approver, independent reviewer, time and
  the sha256 of the planner input the approval is bound to (an edit afterwards voids it).
- **Gates**: each candidate's `gate.json` (models and resolved revisions, licences read, scores), every
  `pick` with its overrides and reasons, and the calibration file once present.
- **Voice (cinematic)**: model (the Eleven v4 id of `voice.json`, or `eleven_v3`), voice id, tagged scripts and takes (per passage for v4: `film/film-NN/voice/<scene>.passages.json`),
  credits, `voicecheck` profile and per-take results, which takes were redone and why.
- **Sound**: per sound file its Commons page, licence and categories checked, or the CC0 dedication of
  synthesis (`sfx/README.md`).
- **Licences**: Apache-2.0 (Parler, FLUX.1-schnell, Wan 2.2 TI2V-5B, ACE-Step, CLIPSeg, Depth Anything V2 Small, MediaPipe, OWLv2, DINOv2-small), MIT (Whisper), CC0 (VCSL, CC0 sfx), CreativeML Open RAIL++-M (SDXL inpainting, for retouched stills; `model-licences.md`), ElevenLabs Creator plan commercial licence (narration).

Job endings are events too: `import/accepted`, `job/superseded` (never ran, 0 CU), `job/retired` (`retire`: replaced by
a newer build, kept on record and never used as current),
`job/closed` (ran, not imported, actual CU; for a job that ran on Modal its Colab CU and its Modal `usd`) and their
pending forms `job/superseding`, `job/closing` while one is under way. A rebuilt chunk (`--replace-chunk`) is a new
job `<chunk id>-r<k>` with its own `job/built` event; the closed chunk stays in the record. Reel planning adds
`reel/scripted`, `reel/narration_misfit` and `reel/shots_planned`. The R2 exchange
(`references/colab-exchange.md`) adds `job/exchange_uploaded`, `job/exchange_staged` and
`job/exchange_collected`: object keys, hashes and expiry only, never a signed URL.

The owner's scene review (`review`) is `review/scene_reviewed` {target, scene, film, film_sha256, mix_sha256,
verdict accept|changes, by, notes}: bound to the scene film's sha256, so a re-filmed scene waits on a new review; a
`changes` verdict waits on the operator until cue feedback recorded on that mix (`cue/feedback_recorded`) is re-mixed
and the scene filmed again. A scene film's artifact carries the `mix_sha256` it was cut from.

`orchestrate --run` journals what it ran: `orchestrate/run_started` {run_id, parallel, config_sha256},
`orchestrate/step_started` {run_id, scene, state, argv[, rerun_of]}, `orchestrate/step_finished` {run_id, scene,
state, argv, exit, month}, `orchestrate/colab_queued` {run_id, job_id, day, batch, prompt} (journalled before the batch's
prompt file is written; the job is in that one file only and never moves to Modal after it; a missing file is written
again under that name with that batch's jobs only) and `orchestrate/run_finished` {run_id, ran, cap}. A step (its scene
and argv) whose `step_started` has no `step_finished` is rerun at most once in total, by a later run whose scan still
yields that step (`rerun_of` names the run it repeats); interrupted again, it becomes an `error` for the owner;
a `job` build that exited 3 is held for the owner for the rest of that UTC month. Nothing else is stored: every
scene's state is derived again from the record, the ledger and the files.

## Correcting a published text

An owner-approved correction of the edition's text is a new revision of the same edition, so it
stays on this root (one record per edition; `init` refuses a second one):
`rebase-source <corrected export.json> --root <dir> --reason "<owner approval>"`.

**The real source text first (owner, 16 Dec 2026).** A manuscript is corrected only after it is compared with the real
source text, so that a correction neither departs from the cleared printing nor puts a wrong word in front of the
viewer. A word that sounds wrong to a reviewer or a model is not evidence. Save the page or text of the printed or
scan-backed source to a file and run
`source-compare --root <dir> --against <saved source> --against-name "<which printing: title, year, where read>"`:
it compares letters, marks and digits (not spacing or punctuation), finds the work inside a page that carries more,
lists every differing reading and keeps the record in `review/source-comparison-<revision>.json` (exit 0 agrees, 1
differs or not found). A revision that changes a word then needs
`rebase-source ... --against <saved source> --against-name "<which printing>"`: every changed reading, with six
letters on each side, must stand in that text, or nothing is changed; the comparison is kept with the rebase. A
revision that changes no word needs neither. The comparison is about the words; rights and clearance stay with book
production and the owner, and a later edition's reading is taken only from a later edition that was itself compared.

- It validates the export as `init` does and refuses (start a new root instead) a different
  edition, language, unit count or paragraph count per unit, or a paragraph that changed kind.
  It also refuses while film narration built from the old text ran on Modal without being
  imported (import or `close` it first), and a correction that changes the sentence count of a
  paragraph split across scenes.
- `source.json` becomes the new export; the old one stays as `source-<old revision id>.json`
  (artifact `source_previous`). The record's source fields take the new revision, content sha,
  state, rights and export sha.
- `plan.json`: every anchor and unit id is mapped by position (unit, paragraph); block, scene
  and voice text is refreshed from the new source. Scene ids, structure, keyframes and flags
  stay, so still keys, imported stills, retouches and music stay valid.
- `rebases/<old revision>-to-<new revision>.json` (artifact `source_rebase`) and the
  `rebase_source/ok` event hold the old and new revision ids and content shas, the changed
  paragraphs (ordinal, unit, position, old and new anchor and text), the full anchor mapping by
  unit and paragraph position, the scenes and voice units whose text changed, and the narration
  jobs superseded or made stale.
- Film narration built before a text-changing rebase is stale: a never-run job is superseded
  (`source rebased to <new revision>`, 0 CU), an imported one is never current again (`film`,
  `bundle-audio` and `preview` refuse it; `status` marks it STALE), and a stale chunk group is
  never `--replace-chunk`ed. Reel narration speaks the reel script and is unaffected.
- `status` and `Next:` then point to `job narration`, built as usual from the refreshed plan.

Events are append-only. Failed and held attempts stay in the record; never delete or
rewrite them to make the history look clean.

## Media store: private R2 by sha256

Owner decision, 12 Dec 2026 ("Yes, move all new media to R2"; and the same day, "Also move the old media in git to
R2"). A title's media (audio, video, images, archives, arrays and weights: `mediastore.MEDIA_EXT`) lives in the private
bucket `reo-earnalism-maison-private` once per content, at `media/sha256/<first 2 hex>/<sha256><ext>`. Git keeps a
`.media.json` per folder (schema `eav.media-manifest/1`: `{"schema", "files": {name: {"sha256", "bytes", "key"}}}`,
sorted, no clock, so the same files give the same bytes). JSON, text, notebooks and subtitles stay in git.

- `eav media-push --root R [PATH ...]` uploads each media file in scope whose key R2 does not already list, reads it
  back and compares sha256 (or `--verify etag`: R2's MD5 etag of a single-part PUT), then records it in the folder's
  manifest. Idempotent; never deletes or untracks a local file. `--tracked` also takes git-tracked media (the
  migration of the media already in git; `software/scripts/migrate_tracked_media.py` drives it folder by folder,
  resumably, with a progress log, and writes the paths root untracks in one commit).
  A file over 256 MiB is stored as 128 MiB part objects (`<key>.part-0001-of-000N`; the REST path refuses one very
  large PUT) and its manifest entry gains `parts`; a push that stops midway records nothing and resumes, and
  `media-pull` verifies each part and the whole file.
- `eav media-pull --root R [PATH ...]` restores every manifest entry missing locally or with another sha256,
  verified, written to a hidden sibling and renamed into place; a matching local file is never rewritten. A fresh
  checkout runs it before any tool that reads a title's media.
- `eav media-check --root R` (before every commit) exits 1 listing an untracked media file with no manifest entry, a
  recorded file whose size differs (`--sha`: sha256), or an entry R2 does not list (list calls only).

Which files: git decides. In scope is an untracked media file that is not ignored, or is ignored only by the
"eav media store" block of `.gitignore` (`production/**/*.<ext>`); the older rules after that block (downloads,
derived render caches, qc/faces, voice takes) keep their files out of the store. Files that code or tests open
straight from the checkout are never moved (`mediastore.READ_FROM_GIT`, negated in the block: the scene 14
calibration evidence, the voicecheck reference take and the local Maison seed's preview). A tool that rewrites an
already-tracked media file in place still produces a git change; push it and let root untrack it rather than commit
the bytes. A Modal job's `inputs.zip` goes in at `modal-request` ([Modal route](modal-route.md#how-a-run-goes)).
