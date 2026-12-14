---
name: earnalism-audiovisual
description: Use when the owner names a book (English or Bengali) and wants its audiobook film, story reels or audiovisual package, says "make the audiovisual of <title>", asks for a Squint-style reel of a book, a narrated illustrated film, Earnalism Voice narration with a score, or asks to continue, import, assemble, check or publish an existing audiovisual production record for a title.
---

# Earnalism audiovisual (single entry point)

One instruction ("Make the audiovisual of বিচারক") becomes one reviewable package:
a full-length **cinematic audiobook film** (beat-locked shots, a camera that always moves, real
animation where the text names an action, Earnalism Voice (Eleven v4, or the owner-approved narration, Parler or ElevenLabs, through `scene-voice`), a cue and ambience for every
scene, captions) and **one or two Squint-grade story reels** (1080×1920,
60 s or 120 s). Claude plans, assembles and checks; each GPU job runs in the existing Colab Pro account (the
owner runs it), or on Modal through the one Modal route, `modal-request` and the `modal-jobs` workflow (narration,
stills, music, film_clips, retouch and edit; US$100 a month shared by all titles (`modal_month_cap_usd` in rates.json) and US$10 per title
(`modal_title_cap_usd`, owner, 5 Dec 2026; atithi, samapti and megh-o-roudra carry the same US$10 in `modal_title_cap_usd_overrides`); [Modal route](references/modal-route.md); reel clips run only in Colab). No other spend.

**Core principle:** this skill *conducts*; it does not replace. Every stage is owned by
an existing Earnalism skill, every gate is enforced by the `eav` CLI, and the CLI's
`Next:` line is the only next step. Read it, do it, run `status` again.

**Autonomy (owner, 5 Dec 2026, [autonomy](references/autonomy.md)):** root decides, records and carries on wherever the work
needs only judgement: plan approvals after an independent review, a scene's `breath_min` and `cut_at`, Wan beat and resolution, peaks,
review fixes, sound names, consistency edits, tooling. Spending, publishing, provider or account changes, rights, the owner's own
picks and reviews, design-baseline changes and anything hard to reverse stay the owner's: stop there, name what is needed, do the
rest. Modal jobs (workflow route) and Colab job preparation are root's within the caps. Every Colab hand-over to the owner carries a Codex prompt (`software/scripts/colab_prompt.py`, [autonomy](references/autonomy.md)). Every autonomous decision goes in `<title root>/decisions.jsonl` (`software/scripts/decide.py`); recurring review findings
become lessons ([lessons](references/lessons.md)), `shotlint` advice and entries of the machine-read [lessons registry](references/lessons-registry.json) (each names the gate that stops it; the critique report lists `lessons_owed`). The sub-agent briefs are in `references/briefs/` (paper edit, review, apply-review, drive-fetch). Stills at film scale: `software/scripts/stills_specs.py` (plans to token-checked specs) and `software/scripts/gate_summary.py --redo` (redo set); every finished round ends with a retro ([autonomy](references/autonomy.md) item 6).

Binding authority: `docs/superpowers/specs/2026-11-27-earnalism-cinematic-film-design.md` (the film,
narration and score standard; rules R1–R11), `docs/superpowers/specs/2026-11-23-earnalism-audiovisual-design.md`,
`docs/EARNALISM_AUDIOVISUAL_PIPELINE.md`, `AGENTS.md`. They win over anything here.

## Run the CLI

```sh
cd skills/earnalism-audiovisual/software
python3 -m eav.cli status --root <title root>      # prints the next owner action
```

Commands: `sound-cues` (a scene's word times and the licensed sound library to the `fx.json` that `cue --fx` takes: foley on the word's onset, ambience, the peak rest; [sound cues](references/sound-cues.md)), `init`, `plan`, `scene-timing`, `plan-shots` (`--approve --by --reviewer`; `--rates`; R12 caps `motion: "wan"` shots per scene at `rates.json` `film_max_wan_shots_per_scene`, default 1 (the title's `max_wan_shots_per_scene` may only lower it), and prints the scene's US$ estimate; only the owner overrides, with `--allow-wan-over N --reason` (N = the plan's Wan count; never by `orchestrate`)), `job` (kinds incl. `stills`, `film_clips` with `--resume`,
`music`), `exchange-stage`, `exchange-collect`, `modal-reconcile` (the owner's monthly Modal bill on the shared ledger), `import`, `import-take` (`--accept PID=reason`, `--no-retime` for an
already-retimed take), `split-passages`, `pick`, `adopt` (already-imported media bound to a scene's approved shots,
verified by sha256, 0 CU), `supersede` (never ran), `close` (ran, not imported: settles the actual CU; a Modal job's Modal rows are settled in USD by `modal-settle`), `glide`, `retime`, `voicecheck`,
`motiongate`, `facegate`, `edgegate` (`<clip|folder>`: outline loss, flicker, smear, fade; uncalibrated, a finding is a review), `calibrate` (gate thresholds on labelled evidence, `references/calibration/`), `fetch-models` (the identity gate's pinned YuNet and SFace weights, sha256-verified; its only networked step), `lookbook-check`, `cost-report` (`--ledger L --title T [--scenes N]`: settled CU per job kind and scene, and an estimate), `cue`, `film`, `reel`, `qc`, `status` (`--scene <ID>`: one scene's route; `film --shots --scene`),
`bundle-audio` (`--profile audiobook|film`; `--narration-only`: the owner-approved Listen path without films, qc or score; see Narration-only release), `bundle-film`, plus the older `hold`, `touchup`, `clip-touchup`
Coordinator: `make` (the front door for any source: a Maison export, a text file or folder, or `--series` outline, with the owner's rights evidence ([sources](references/sources.md)); init, plan, the whole-run quote, then film stages to the next wait, drives each language's narration loop to the owner's listen and reuses the pictures across `--langs` ([languages](references/languages.md)); one `Next:`, resumes, `--quote` prices only; the owner's `make-quote --record` decides the quote; proposes the style pack, cast and score arc for the owner's `make-confirm` ([style packs](references/style-packs.md)); attaches a quality rubric report before the owner's watch ([rubric](references/quality-rubric.md)) and drafts a trailer, reel and thumbnail for the owner's review ([promo](references/promo.md)); never approves, spends past a cap or publishes: [make](references/make.md)) and `orchestrate` (`--root R`: each scene's state, who it waits on, and the caps; `--run [--parallel N]`: advances every scene until it waits on someone; [runbook](references/new-title-runbook.md), Autonomous run); the owner's `review` (`--film N --scene S --verdict accept|changes --by <owner> --notes "..."`) is bound to the film sha256 and run only on the owner's stated verdict, as `pick` is.
Also: `rebase-source` (a corrected revision of the same edition), `job` (`--replace-chunk`, `--redo-units`), `audition`, `modal-run`, `modal-request`, `modal-fetch`, `modal-settle`, `modal-replay`, `r2-probe`, `modal-inputs`, `r2-upload` (the workflow Modal route), `media-push` / `media-pull` / `media-check` (media lives in private R2 by sha256, git keeps `.media.json` manifests: [production record](references/production-record.md#media-store-private-r2-by-sha256)), `supersede` (a chunk only with `--group`), `retire` (a job or chunk group a newer build replaced: kept on record, never used as current), `retouch` / `retouch-undo` (small local defects, $0), `film` (scores itself; `--shots` cuts run `film-score`), `film-score` (film quality score, gate ≥ 80; held below the gate until `still-review` has every still and clip of the cut reviewed against the bible canon with no open high defect: `still-review sheet|record|flag|status`), `episodes` (`--plan`, `--score` E1-E4 gate 80; the owner's one approval per title is `--approve --by <owner> --quote "..."`, withdrawn only by `--supersede`; never run by `orchestrate`), `score` (narration quality score, gate ≥ 80), `preview` (public ≤120 s preview clip of chapter 1),
`social` (posting kit; see [publishing](references/publishing.md)). The workflow route above is the only Modal route (the HTTPS route was retired and deleted: [Modal route](references/modal-route.md)).
(usage in `eav/cli.py`; `--help`). Exit codes: 0 ok, 1 a check ran and found failures to fix (`voicecheck` with REDO takes: regenerate them and rerun with `--profile`; `plan-shots` on a hard rule R1-R3 or R12), 2 stop, 3 budget exceeded, 4 import held, 5 QC failure. A non-zero exit is a decision, not a glitch: never re-run it with edited inputs to get past it.

## Stage order and who owns each stage

**Reference pipeline (reference-v1, the default of `init` from 14 Dec 2026; `--pipeline legacy` keeps the route below; [reference pipeline](references/reference-pipeline.md)):** Qwen-Image sheets and plates, the owner's one sitting and `refpipe-freeze`, shot stills composed as Qwen-Image-Edit items, the check line before every pick (import check, detectors, canon review), pilot first past 20 candidates, hosted motion at most 1 shot in 10, `preflight-spend` before any request; FLUX stills and Wan clips are refused. Its operator guide carries the measured RunPod rates and the 15 lessons of the 14 Dec batch.

**Cinematic film flow (the standard, [film recipe](references/film-recipe.md)), per scene as `Next:` walks it:** voice (v4 passages, retime, voicecheck, inside `import-take`; for a title with an owner-approved narration: `scene-voice <job> --root R --film N`, once per film, bound to the approved take set, 0 CU) → scene-timing on every scene (reads the scene-voice manifest) → `episodes --plan` → plan-shots (approved; R12: at most `max_wan_shots_per_scene` Wan shots, else the owner's `--allow-wan-over N --reason`) → `lookbook-check` → `film-estimate` (first pass + 25 % reserve; the owner's one `--record` per title) → film-wide stills (1 candidate) + gates → review hand-off, `shot-score` (pass 75), automatic still fixes inside the reserve → pick (owner) → film_clips (2 takes per Wan shot, glide depth maps), same review, score and takes fix → music → cue → `film --shots` (also writes `timing.json`, `film.episodes.json`) → qc → `film-score` → `episodes --score` (gate 80) → owner review as the owner's one approval of the title (`episodes --approve`; older films keep a per-scene `review`). `orchestrate --run` walks this order and stops at each gate that is not its own: the reviewer's plan approval, the owner's picks, the title approval, cap holds, fix ids outside the reserve, Colab runs, the push of Modal request files and rights clearance. Details: [film recipe](references/film-recipe.md) sections 1, 5, 9, 10.
Parler films run R1 at Parler pace (tail cut, deterministic R1 minimum, shots under 4 s allowed; owner, 30 Nov 2026) and default `stills_candidates` to 1; `film-estimate --root R --film N --rates rates.json` prints the figure first, priced as orchestrate builds the jobs (one per scene and kind, each with its own set-up). For every title orchestrate builds no stills, film_clips or music job until the film is priced: an untimed scene or an estimate error is an operator wait (`estimate_hold`, exit 0); a figure past the Modal cap left, net of the film's own spend, holds for the owner (`cap`, exit 3) until `film-estimate --record --by` (never run by orchestrate). Each scene's paper edit is approved (Claude plus an independent reviewer) before any generation. Media the owner
already picked is adopted, not regenerated (`adopt`, [film recipe](references/film-recipe.md), Adoption). A film with a
shot plan is never assembled without `--shots`; the `eleven_v3` one-take route is for reels and older films.
The table below lists the stages by who owns them.

| # | Stage | CLI | Delegated skill (read it for the stage) |
|---|---|---|---|
| 1 | Resolve exact edition and cleared text | server: `python manage.py export_audiovisual_source <slug> --out src.json`; then `init src.json --root <dir> --slug <slug>` | `earnalism-book-production` |
| 2 | Read the whole work; context map (speakers, turns, reveals, ending) | `plan` (30–90 s scenes, a chapter heading opens one; every title then gets episodes: `episodes --plan`) | `earnalism-audiobook-go-live` (`references/narrative-performance.md`) |
| 3 | Earnalism Voice narration (frozen before timing) | ElevenLabs (owner decisions 24 and 26 Nov 2026): Eleven v4 in 15–30 s passages: `split-passages film-NN` → tagged passage takes → `import-take film-NN` (model id from the title's `voice.json`; retimes and voicechecks each passage, a failed passage blocks its scene's join, at most 3 takes of a passage before the owner decides, `--accept PID=reason` records an override; uncalibrated absolute limits only warn; the scene wav, with its 0.85 s lead-in and 2 s tail, lands at `film/film-NN/voice/<scene>.wav`) → `scene-timing` (measured clauses for the paper edit). Reels and older films: one `eleven_v3` tagged take → `import-take film-NN\|reel-N` → `retime` → `voicecheck`, or a pre-retimed scene wav placed by hand. Parler: `job narration` → owner runs Colab → `import` → owner approves the takes → `scene-voice` (the film's scene wavs, 0 CU) | `earnalism-audiobook-go-live`, `references/earnalism-voice.md` |
| 4 | World bible, anchor stills, shot stills with gates (FLUX.1-schnell; MediaPipe, OWLv2, DINOv2-small gates) | `plan-shots` (approve) → `job stills --spec` (3 candidates per shot, T5 limit enforced) → Colab → `import` → `pick` | `earnalism-video`, `earnalism-covers` (cover/thumbnail) |
| 4b | Animated beats and depth maps (Wan 2.2 TI2V-5B, depth Small only) and CC0 sound | `job film_clips --spec` (items bound to the plan's Wan shots, each chain covering its shot; the picked glide stills' depth maps filled in; one 70-minute session per job, split if longer; a job that prefers an A100 carries an L4 fallback (`"gpu_fallback"`, default `"l4"` for every notebook kind but edit) and reserves the dearer run in CU, `references/compute-budget.md`; `--resume` reserves a cut-short job's rest first) → Colab → `import` (motion gate) | `earnalism-video`, `earnalism-covers` (cover/thumbnail) |
| 5 | Score: one ACE-Step cue per scene (film); VCSL editorial bed for the older route | `job music` (spec `"scene"`, stem `"role"`) → Colab → `import` → `cue --scene --pick` (within each stem family), or `cue --scene --stems <bank job> --bank <mood> --drone K --solo K --phrase K --window S E [--bed]` (a shared mood-bank job; guarded by the arc's key, variation, coverage and the objective stem checks, [lessons](references/lessons.md)), `cue --scene --fx` (every sound with its licence record); the owner's notes on a mix: `cue --scene --feedback F.json` (bound to the mix's sha256; the next `cue` keeps KEEP spans sample-exact and steers the pick and the levels, never the narration; after new narration only the owner voids old KEEPs: `cue --void-keeps --by --reason`); sounds on their own: `job sfx --spec` (CPU-only Colab, no GPU; needs `units_per_hour_cpu` in `rates.json`; import refuses a sound without a CC0 or author-released public-domain record and flags one whose title and description miss its query) | `earnalism-audiobook-score` |
| 6 | Film assembly (24 fps, measured timing, scene mixes, glides and clips, captions, title card, a credits card naming the author only (no narrator, no AI line on screen; the AI disclosure is in the mp4 metadata), logo, END) | `film --shots --title T --author A` (`--narrator` accepted, never rendered; picked stills only; prints and records every Wan take the motion gate wants reviewed); `film` only for older films without shot plans | `earnalism-video` |
| 7 | Reels: script, narration (measured), shot plan, keyframes, Wan clips in batches of ≤ 5, assembly (nothing burned in; the AI disclosure goes on the post as the platform's AI label or the caption's last line, and in the file metadata) | `reel N --script`, `job narration --reel N`, `reel N --plan-shots`, `job stills --reel N`, `job reel_clips --reel N` per batch, `reel N` | `earnalism-video` (Wan22 route) |
| 8 | Review: automated checks, contact sheets, face close-up sheets, the minute anomaly review (below), owner review | `qc` (incl. the `faces` gate, `qc/<scene>-faces.jpg`); owner watches the first package | `earnalism-book-audiovisual` |
| 3 (Parler) | Earnalism Voice narration (dry, frozen before timing), then the quality loop until ≥ 80 | `job narration` → Colab (owner) or `modal-run` → `import` (scores it) → `score <job> --redo --rates <rates.json>` → run/import the redo jobs → `score` again → owner approves the takes → `scene-voice` (film) | `earnalism-audiobook-go-live` |
| 4 (pre-cinematic) | World bible, anchor stills, film keyframes (FLUX.1-schnell) | `job stills --spec` → Colab or `modal-run` → `import` (per key the newest imported still is used: a small new job replaces only its keys); small defects only: `retouch <key> --film N --region x,y,w,h[:ellipse|rect|ink|text] --reason "..."` ($0, local, recorded) | `earnalism-video`, `earnalism-covers` (cover/thumbnail) |
| 5 (pre-cinematic) | Score: VCSL editorial route by default, ACE-Step cues for colour | score bed or `job music` → Colab or `modal-run` → `import` | `earnalism-audiobook-score` |
| 6 (pre-cinematic) | Film assembly (measured timing, ducked mix, motion, logo, END), then the film score until ≥ 80 | `film` (prints its film score, advisory) → fix the findings (`regenerate_still:<key>` stills job, remix, retime, rerender) → `film` again; `film-score <film_id>` rescores | `earnalism-video` |
| 9 | Publish, only when told and only where told | `bundle-audio` (or `bundle-audio --narration-only` on a named owner instruction) → Maison `attach_audiovisual_audio stage|publish`; social private staging | `earnalism-book-audiovisual`, `earnalism-book-production` |

Redone stills ([visual style](references/visual-style.md), Candidates): positive-only prompts (the builder refuses
`no`, `not`, `without`, …) with `"candidates": 3` per item → `<key>--c1..c3.png` → `import` → a reviewer checks every
candidate at full size → `pick --job <stills job> --choices <{"<key>": N} json>` → `film` uses only the picked files
(as `<key>.png`) over the base set; an unpicked candidates job adds nothing. Patches of a chosen still, each
`import` (or local) → `pick --job <job>` → `film` patches the pick; masks never enter the film:
- **Retouch job** (a small forbidden detail: bindi, ear studs, beard, wires): `job retouch --film N --spec retouch.json`,
  open-licence SDXL inpainting of text-masked regions (CLIPSeg; the notebook refuses a card licence outside
  `openrail++`/`apache-2.0`/`mit`); positive-only region prompts, `find` texts are mask queries; returns
  `<key>--cN.png` plus `<key>--mask.png` (visual style, Retouch).
- **Touch-up** (a defect a mask query keeps missing): `touchup --film N --spec touchup.json --job-id ID` repaints
  hand-placed boxes locally with OpenCV (inpaint, recolor, fill, clone; no model, no Colab) → `<key>--c1.png` +
  `<key>--mask.png`, opened at full size; with spec `"scene"` the pick is that scene's shot still (licence inherited
  only from a verified source; `film --shots` needs its reason in `picks/gate-overrides.json` and face-gates it). A
  scene-bound item's source may be frame N of a recorded take (`{"job", "file": "<take>.mp4", "frame": N}`) (visual style, Touch-up).
- **Edit** (drawn wrong beyond a mask: a child widow given a bindi or looking too young, a bearded judge, the Giant at
  the wrong scale, snow indoors, out-of-season fruit): `job edit --film N --spec edit.json`, Qwen-Image-Edit-2511
  (Apache-2.0 only; pinned diffusers) with 0–2 reference images, a plain instruction and a real negative prompt (the
  positive-only rule does not apply) → `<key>--cN.png` at the source size; a picked edit releases that key's hold (visual style, Edit).

Clip touch-up (a small fixed defect in an imported Wan take, e.g. an LED-like glow between slats):
`clip-touchup --film N --spec clip-touchup.json --job-id ID` repaints one recorded mask in every frame
with OpenCV (fill along a direction, or inpaint; no model, 0 CU) into a NEW clip; the record keeps the
reason and the sha256 of source and output, and the motion gate runs on the touched clip → look at
`<key>.before/after/mask.png` → `adopt` with `"clips": {"<n>": {"job": "<ID>", "takes": ["<key>"]}}`.

Recipes: [film](references/film-recipe.md) ([hosted clips: the vidIQ image-library route, tiers, the clip review, measured gate overrides](references/hosted-clips.md#producing-the-clips-hosting-a-start-still-tiers-the-review-bharat-ch1-10-dec-2026), [orchestrator: best tool per shot, one uniform film](references/orchestrator.md), [sketch shots](references/film-recipe.md#sketch-shots)), [bookends: hook, welcome, title and credits over a moving collage (never a plain black card), subscribe card, official logo top-right, Canva templates, the welcome's music bed, live-timed caption sidecars](references/bookends.md), [sound cues: foley and ambience on the narrated word, `sound-cues`](references/sound-cues.md), [score on the ace-step route: scene-bound waves, measured key adherence, `cue --bank/--window/--bed`, changing a confirmed pack](references/style-packs.md#producing-the-score-on-the-ace-step-route-and-what-was-measured-bharat-ch1-10-dec-2026), [strict anomaly review: eyes, pupils, hands, fingers, outline, identity; doubt is a defect](references/anomaly-review.md), [house visual style](references/visual-style.md), [reels](references/reel-recipe.md), [voice](references/earnalism-voice.md), [free stack](references/free-stack.md), [budget](references/compute-budget.md), [record](references/production-record.md), [publishing](references/publishing.md), [Colab R2 exchange](references/colab-exchange.md), [Colab operations playbook (bottlenecks of the manual run, A100 first, group builds, hand-over checklist)](references/colab-operations.md), [Modal route](references/modal-route.md), [RunPod route: the second GPU backend, `--backend runpod`, runpod-jobs, eight legs at once](references/runpod-route.md), [GPU cost routing: RunPod first (US$2.11/h vs Modal US$6.20/h measured on the same 80 GB GPU), Colab only on paid-up units, Modal as fallback](references/gpu-cost-routing.md), [new-title runbook](references/new-title-runbook.md), [pick judge `choose`](references/choose.md), [efficiency playbook](references/efficiency-playbook.md) (pilot one scene, parallel work, preflight `python3 -m eav.preflight --root R`), [gate triage](references/gate-triage.md) (a failed gate to its usual cause). Pressure scenarios this skill must pass: [references/pressure-tests.md](references/pressure-tests.md).

## Growth engine (plans and checks only; [growth engine](references/growth-engine.md))

Read [distribution strategy](references/distribution-strategy.md) before `packaging`, `season`, `social` or `reel`: quality before cadence (one film every two weeks, weekly only with two qualified films queued; launch with three), exactly two distinct Shorts per film, the AI toggle on for every upload with the specific `HOW_MADE` line, never "made for kids", and the measured decision rules after 6 and 10 films. `eav social` writes each film's `youtube-film-NN-checklist.md`. `packaging` (3 titles and 3 thumbnails with reasons; checks: title length, one subject, ≤ 4 words, legible at 168 px, Bengali conjuncts and no tofu, no logo; `make/packaging/<film>/options.json`) and `packaging-pick` (OWNER ONLY, bound to the options sha256; `make` never picks), `retention` (cold open ≤ 30 s, a re-hook before any 180 s stretch, chapter cards every 3-6 min, the loop-reuse limit, an end line naming the next episode; `make/retention/<film>.json`), `benchmark` (the design's observed reference targets, `references/reference-benchmark.json`, each `proven: false`: pass, fail or not_run),
`season` (numbered episodes, a playlist and a weekly slot per language, two native vertical Shorts per episode on the `reel` route ending on an open loop or the next episode; `make/season/season.json`) and `analytics` (a YouTube Studio CSV into the weekly report: vanity fingerprints, the under-10-videos noise caution, one keep / repackage / stop decision). None posts, schedules, spends or calls a provider; their rubric items are advisory and owner-approved (4 Dec 2026), kept advisory, none blocking.
Critique ([critique](references/critique.md)): `critique` (one round) and `critique-loop` (rounds to a named stop: met, round_limit, no_progress, over_reserve_or_cap, needs_owner/root/operator; `make/critique/report.json`). Machine checks plus judged items only root answers (`critique-review-NN.json`); fixes only from an allowlist inside the 25% reserve and the Modal/Colab/ElevenLabs caps. `met` is a proposal for the owner's G5 watch, never an approval; it never runs inside `make`; the rubric item `story.critique_expectations` is advisory.

## Minute anomaly review (before any cut is sent)

Full protocol, layers, verdict meanings and fix table: [references/anomaly-review.md](references/anomaly-review.md).

The owner found two pupils in one eye at 0:51 of scene 14 v7 (take f01s014-9p, and already in its start still);
earlier, a mole that came and went on Hem, the mother's face gaunt in one take and childlike in another, and a cyan
LED-like glow. Gates catch some of these; a person looking catches the rest. Before sending any cut to the owner,
run `qc` and go through every item below on the face sheet `qc/<scene>-faces.jpg` (face crops ×3, red = flagged;
`film --shots` prints its path), the identity sheets `qc/identity/<scene>-<character>.jpg` (the bible anchor, then
every shot of that character: face, both ears, torso, the numbers; red = fail, amber = review), the `qc/` contact
sheet and the cut itself at full size, paused, shot by shot:

- [ ] **Eyes**: two per face, one round pupil each, none missing, no extra eyeball; left and right match in size
  and shape; no eye off the face or melting between frames. `faces` fails a double or missing pupil (on a still,
  or held over a take); a shot with a character where no face was judged is listed NOT JUDGED: look at it yourself.
- [ ] **Pupils and gaze**: pupils centred in the iris, the same size and direction in both eyes (no one-eyed squint
  unless the plan asks), a catch-light in the same place in both; step the take frame by frame through every blink,
  turn and speech. `faces` measures count and size, never direction: look.
- [ ] **Hands and fingers**: five fingers, a thumb on the right side, every finger with its joints, attached to an arm,
  none fused, doubled, bent backwards or merged into a held object, a cloth or the other hand; the same hands in every
  frame of the take (frames just before and after a gesture are where they melt). The still gate checks attachment only;
  takes have no hand model, so the review's `hands` entry covers this whole item and `ok` means every finger was seen.
- [ ] **Edges and outline**: the dark outline stays unbroken round every figure, hand, face and prop from the first
  frame to the last: no thinning, doubling, halo, colour bleed into the background, or shimmer while the figure moves.
  `edges` (eav/edgegate.py; part of the take's anatomy score) measures outline loss, flicker, smear and fade and writes
  `<clip>.edges.png` (reference frame beside the weakest, the lost cell boxed in red): open it for every `review`.
- [ ] **Faces**: the same person in every shot at the bible's age (not gaunt here and childlike there); moles and
  marks exactly as the bible says (Hem has none); no face change inside a take. Look at
  `qc/identity/<scene>-<character>.jpg`: earrings and blouse colour are measured; identity, age and marks are judged
  on the sheets.
- [ ] **Jewellery and costume**: earrings, bangles, bindi or bare forehead, sari border colour as the bible says, the
  same in every shot. The `identity` gate (in `qc` and before `film --shots` renders) fails a shot whose earring size
  or torso red is off against the bible anchor and most of the character's other shots in the scene; its sheet
  `qc/identity/<scene>-<character>.jpg` shows each shot's ears and torso; `identity-film` flags whole-scene drift.
- [ ] **Background**: no glows or LEDs (`faces` lists cyan glows), no text, numbers or letters, no wires, no modern
  objects.
- [ ] **Objects**: nothing duplicated (two pots, a second hand), nothing melting or morphing.

**Strict rule (owner, 9 Dec 2026): doubt is a defect.** A shot whose eyes, pupils, hands, fingers, edges or identity were
not seen at full size is `unassessed`, never `ok`; a shot that is probably fine is `review`, and a `review` is looked
at again or redone, never shipped as clean. A defect seen anywhere in a take fails the take, however short; a redo
that fixes one defect is checked for all the others again.

Fix the cause (redo the still or take, `touchup`, `clip-touchup`, `edit`); a fail stands only with the owner's
reason in `picks/gate-overrides.json` as `"faces:<key>"` (an identity fail: `"identity:<scene>-<shot>:<character>"`). Say in the hand-off which items you checked; anything
not checked is `unassessed`. `facegate <clip|still|folder>` runs the gate on any media without a record.

## Correcting a published text

An owner-approved correction (a new live revision of the **same** edition) never gets a second root: re-export it and
run `rebase-source <corrected export.json> --root <dir> --reason "<owner approval>"` (same edition, language and unit
and paragraph counts, else a new root; anchors mapped by position; never-run film narration from the old text
superseded, imported film narration marked stale; stills and music kept), then `job narration`
([record](references/production-record.md), Correcting a published text).

## Stop conditions (exact behaviour)

| Condition | What you do | What you never do |
|---|---|---|
| **No cleared source** (no export, missing text/hash, title not imported) | Stop. Say which edition is missing what. Route to `earnalism-book-production`. | Fetch or type the text yourself, pick another edition, "start with the reels". |
| **Non-public-domain title** (`public_domain_evidence` false) | `init` refuses. Hold the title; it is out of scope. | Draft clearance for it, or produce social reels of it anyway. |
| **Audio format not cleared on Maison** (only Reader read/preview) | Keep producing: film, reels and review need no Maison grant. `bundle-audio` drafts the per-title evidence; the owner completes and approves it; only then `stage`. After a `--narration-only` bundle the CLI's `Next:` line still points to the film pipeline: ignore it; the next Maison step is the per-title audio clearance record, then `attach_audiovisual_audio stage`. | Write `publication_clearance` or rights rows by hand, call the draft "cleared", or publish audio before stage + fresh browser report. |
| **Budget exceeded** (exit 3: an orchestrate film figure past the Modal cap left without the owner's `film-estimate --record`; forecast, or actual units settled at import or close, over the title's lifetime cap (keyed by edition; 60 CU by default, set per title in `title-caps.json` beside the ledger, 100 for বিচারক) (the Colab, Modal/RunPod and vidIQ month caps are lifted to code ceilings: owner, 14 Dec 2026, "Remove all per month cap on the resource usage"); for `modal-request` / `modal-run`, a worst case over the per-title (lifetime) Modal cap of rates.json, or caps or a bills file that cannot be read) | Stop. Hold for the owner with the forecast, the remaining allowance and the CLI's fit (for `reel_clips`: how many of the batch's shots still fit). Nothing was reserved or run. | Write or edit a spec `compute` block (it is derived and refused if it differs), lower steps/resolution of a prepared job, split a job to slip under the cap (the CLI's own per-session split reserves every part), shrink measured rates, edit, reset or swap the ledger pinned at `init`, init a second root for the edition, use another Colab account, raise or work around a Modal cap (month or title), or spend other money. |
| **Job already done** (exit 2: `job <kind>` (also `--resume`) or `exchange-stage` names a job our own records show finished: a settled entry for that job id on the pinned ledger, or `record.json` showing it imported or collected; or a new `-rN` id with no earlier job of its base) | Stop. Collect or import what that job produced. A re-run needs the owner first and a new fix id (the one exception: a film-level `-rN` stills/film_clips fix inside the film's recorded reserve is built by `orchestrate`; every other fix id still needs the owner): a first attempt carries no suffix, `-r1` is the first fix, `-r2` the second ("-r1 means a fix: the first attempt has no suffix"). A reserved, unsettled entry does not block staging the job it reserved. Historical ids keep their names. | Clear the Drive folder, edit the ledger or the record, reuse a finished id, or start a first attempt at `-r1`. |
| **Import held** (exit 4: missing, extra or mismatched file, or an `INCOMPLETE` manifest) | Re-download the complete output of that exact job and re-run `import`. A job that is `INCOMPLETE` but only stopped short (hard stop, disconnect) is resumed within its reserved time: a `film_clips` job with `job film_clips --resume <job_id> --from <partial download>` (reserves the rest first; import with the CU of all its sessions); narration, stills and music by re-running it (Colab, or on Modal: from this session `modal-request <job_id> --root <dir> --colab-units <CU Colab already showed, 0 if none>` again, which resumes from the Modal volume; `modal-run` itself runs only inside the `modal-jobs` workflow). A switch of runner is never free: Colab CU already used stay on the CU caps (`modal-run --colab-units`) and Colab work after the move is settled with `--units`. A job that ran but can never be imported (crash, lost download): `close <job_id> --reason "..."` (Colab: `--units <CU Colab shows>`; a job that ran on Modal settles its Modal rows in USD plus its Colab CU: `--units` only for Colab work after the move), then hold for the owner; for a chunk, rebuild only that chunk with `job --replace-chunk <closed chunk id>`. | Rebuild/rerun the whole GPU job or group, copy files in by hand, edit `manifest.json`, or `supersede` a job that ran (supersede is for never-run jobs only; the CLI refuses a job, or a group, with a Modal run). |
| **QC failure** (exit 5: loudness, true peak, loop close, size, hook onset, reel narration that does not fit its length ± 3 s; film: R1/R4/R5/R10 gates, per-scene margin, silence at peaks, digital zero on the delivered film, any gate `not_run`; `film`/`bundle-audio`/`reel` assembly on `suspect_truncated` narration: a unit ≥ 29.0 s or > 1.6 x the job's median chars/s, Parler's ~30 s cut-off) | Fix only the failing item (one shot, one still, one scene's cue or mix), re-assemble (the shot cache re-renders only what changed), re-run `qc`. Reel narration that does not fit: rewrite the script's words, `reel N --script`, new reel narration. Suspect_truncated: the owner listens to each unit; complete ones are named with `--accept-qc <unit_key,...>` (only keys on the current suspect list are accepted), cut-off ones are regenerated. | Lower a gate, trim narration, `--accept-qc` a unit nobody heard, or call unheard audio "reviewed". |
| **Plan not approved / gate fails** (a spec with `"scene"` or `cue` on an unapproved plan; `plan-shots` exit 1 on R1–R3 or R12, the Wan limit; a certain-fail still or motion gate; a failed passage in `import-take`) | Fix the cause: split the shot, add a continuation, regenerate the still or take, get the independent reviewer's approval. After 3 failed takes of one passage, stop regenerating and ask the owner (`--accept PID=reason` only on the owner's word). | Edit the plan after approval, use `hold`, borrow a neighbouring still or cue, `--override-fail` or `--accept` for schedule, or lower a limit. |
| **Maison film held** (integration line, 29 Nov 2026: live main has no film player, no private-R2 film grant, no `attach_audiovisual_film` and no `VIDEO_PROVIDER`; this branch adds the R2 film path; owner decision 2026-11-24: full films from private R2, see `references/publishing.md`) | Until that path is merged, deployed and the title's video clearance is owner-approved: run `film-score` and `qc`, send the owner a private review copy, and stage nothing on Maison. After that: the per-title video clearance, then stage, then publish on the owner's instruction (owner, 29 Nov 2026: "Yes, on Watch"). Social destinations the owner names get reels, Shorts and trailers only. | Upload to Cloudflare Stream, post a full film to a social platform, make a film object public, or hand out an unsigned or long-lived R2 URL. |
| **Modal run died, failed or hard-stopped** (Ctrl-C, kill, error after the paid run: the ledger row stays `pending` at the worst case; `import` and `close` refuse while it is pending) | Read the billed amount from the Modal dashboard and run `modal-settle <job_id> --root <dir> --usd <billed>`; then `import` the output, or re-run to resume, or `close` as above. A `running` request whose result never came back (no `modal_contacted_at`): wait until 330 minutes after it was marked running, then `modal-request <job_id> --root <dir> --abandon --reason "..."`; its pending row stays counted until `modal-settle --run <run_id> --usd <billed, 0 if none>` from the Modal dashboard. A request that `failed` after a finished Modal run (upload error) is simply requested again: it resumes from the volume and uploads under a new prefix. A group or job replaced by a newer build: `retire` it so nothing uses it as current. | Delete or edit the pending row, edit a request file, or assume the run was free. |
| **Narration quality below 80** (expressive Parler titles and ElevenLabs jobs: `film`, `bundle-audio`, `preview`, `scene-voice` exit 5 on a current `score` below 80 or an unaccepted failed take voicecheck, exit 2 on a missing or stale one) | Run the loop yourself, without waiting to be asked: `score <job_id> --root <dir> --rates <rates.json> --redo` builds one `--redo-units` job per chunk for the `redo` lines (cut-off, rushed/dragging, dropout, abrupt end); run and import them; `score` again. An ElevenLabs job has no `--rates`: `score` prints `eleven reserve --redo <take_id>=<codes>` for the takes holding the `redo` lines (root generates; `import-take --manifest ... --redo-of <job>` files them). A unit is redone at most 3 times, then it is a `listen` line. When only `listen` lines keep it below 80, the owner listens to them and may name the exact current score with `--accept-score <score>` (recorded). | Lower the gate, edit `quality/<job>.json`, pass `--accept-score` for lines nobody heard, or redo a unit a 4th time. The score is signal-level: it cannot hear a wrong word; the owner's listen stays the final approval. |
| **Film quality below 80** (`qc` and `social` exit 5 on a film (`film-score` covers `--shots` cuts) whose current `film-score` is below 80, exit 2 on a missing one or one of another cut: mp4 sha256) | Fix the findings in `quality/film-NN.json` yourself, without waiting to be asked: a new stills job for each `regenerate_still:<key>`, remix, retime or rerender; `film` again (it scores the new cut). `listen` findings are advisory. When the owner has reviewed the remaining findings and accepts the film, they name its exact current score with `--accept-film-score <score>` on `qc`/`social` (recorded). | Lower the gate, edit `quality/film-NN.json`, pass `--accept-film-score` for a film nobody watched, or rescore a different cut than the one shipped. |

## Narration-only release

`bundle-audio --narration-only` exists only on an owner instruction that names it (29 Nov 2026: "Go with second"); never choose it yourself to get past a missing film or score. Only the film/qc precondition is waived, and only when the owner approved the exact take set in `<root>/maison/narration-only-approval.json` (any re-take voids it; Claude never writes this file). The score gate still applies, always (a fresh `score` of at least 80 on the current takes), as do the suspect-truncation gate, `--accept-qc` and the exact-text check. After the bundle the CLI's `Next:` line still points to the film pipeline: ignore it; the next Maison step is the per-title audio clearance record, then `attach_audiovisual_audio stage`. Full rules and consequences: [narration-only release](references/narration-only-release.md).

## Non-negotiables

- **Words.** Film narration speaks the book's exact text, every unit once. Reels may condense, but every claim is true to the book; prefer the book's own sentences.
- **Voice** ([voice](references/earnalism-voice.md)). `en_tisha::story` for English, `bn_arnav::story` for Bengali,
  description byte-for-byte from the roster plus at most one clause of ≤ 12 words. Flat, robotic delivery: audition
  first (`job narration --audition audition.json`; candidates in `references/storyteller-voices.json`), the owner picks
  (`OWNER_SELECTED`), then `--voice <pick> --expressive` (grouping, emotion direction, varied pauses; exact text kept).
  Candidates never voice production. No impersonation, no spoken stage directions. ElevenLabs: the title's
  owner-picked voice, Eleven v4 passage takes (`split-passages`, `import-take`; model id in `voice.json`) or one
  tagged-script `eleven_v3` take per scene; `import-take` refuses any script whose words differ from the book. A title
  with `specs/cast.json` is multi-voice (owner decision 28 Nov 2026: narrator + character voices from the audition pick
  in `references/voices.json`, English in `references/voices-en.json` with `references/expressive-en.json`; `eav audition`).
- **Models.** Only Indic Parler-TTS, FLUX.1-schnell, Wan 2.x (film: 2.2 TI2V-5B), ACE-Step (Apache-2.0), Depth Anything V2 **Small**, the gate models MediaPipe, OWLv2 and DINOv2-small (Apache-2.0), SDXL inpainting 0.1 + CLIPSeg (retouch), Qwen-Image-Edit-2511 (edit, Apache-2.0), OpenCV (touch-up and the face gate, no model), YuNet (MIT) and SFace (Apache-2.0), CPU, the identity gate, Whisper (MIT) and
  VCSL samples (CC0), the same pinned models, voices and licences on either runner. MusicGen (CC-BY-NC weights), FLUX.1-dev (non-commercial), Depth Anything V2 Base and Large (non-commercial) and CLIP (card puts deployed use out of scope) are
  forbidden even if the owner names them; offer the licensed equivalent instead.
  No paid generator or credit-spending connector (Kling, Suno, Runway, Adobe/Canva
  credits): not for "just one test" either. The one exception is ElevenLabs narration (the owner chose Eleven v4 on 26 Nov; the CLI imports it with the model id of the title's `voice.json`, and `eleven_v3`) within the plan's included credits (owner decision 24 Nov 2026,
  `references/earnalism-voice.md`). Otherwise the only money Claude may spend is Modal GPU time, inside the caps below.
- **Modal (`modal-request` / `modal-run`, the only route).** Paid compute (owner approval 29 Nov 2026, approved
  US$100; capped at US$100 a month, Modal's own workspace limit and maximum, and US$10 a title): narration, stills, music, and film_clips, retouch and edit on the
  GPU their build manifest prefers (A100 first, its L4 fallback; refused past 3 hours), on the same built notebook. `modal-run` itself runs only inside the `modal-jobs` workflow (`--request` and `GITHUB_ACTIONS=true`, else it exits 3
  before anything is read or contacted); always `modal-request <job_id> --root <dir> --colab-units <CU>` (the checks; writes
  `production/audiovisual/modal-requests/<job_id>.json`; root commits and pushes it) → the `modal-jobs` GitHub Actions
  workflow re-checks the caps, runs `modal-run --request` and uploads to the private R2 bucket → `modal-fetch <job_id>
  --root <dir>` (sha256 verified) → `import`. Capped in dollars only, both read from rates.json and never defaulted:
  **US$100 per UTC month** (`modal_month_cap_usd`), shared by every Modal job of every title, and **US$10 per title
  over its whole life** (`modal_title_cap_usd`), with the same US$10 for atithi, samapti and megh-o-roudra
  (`modal_title_cap_usd_overrides`; US$7 by the owner on 29 Nov 2026, raised to the title cap on 4 Dec 2026; keyed by title slug; an override that is not a mapping, names a slug with no
  `production/audiovisual/<slug>` folder, or holds a bool, a non-number, ≤ 0 or less than the title cap refuses every request). A month's spend is the owner's latest bill (`modal-reconcile`) plus
  every estimate settled after it plus every open forecast; an unreadable bills file refuses. The worst case is checked
  against both caps (again at run time) and recorded as a `pending` ledger row under the ledger lock before Modal is
  contacted, then replaced by an estimate, and settled from the Modal usage page with
  `modal-settle <job_id> --usd <billed> [--run <run_id>]` (also for a run that died). A job id settled, imported or
  collected is refused, and `-r1` means a fix. **The owner keeps the Modal workspace spend limit at the month cap or
  less** (Modal's own Starter workspace limit of US$42.50 is a provider setting only the owner can raise). `--colab-units` (required: the CU Colab already showed, 0 if none) stay on the CU
  caps, which count Colab work only; `import`/`close` settle the Modal rows in USD plus those CU and `--units` for any
  Colab run after the move. The gated narration model needs the GitHub secret `HF_TOKEN` (without it `modal-run`
  exits 3). Never raise, split around or skip a cap or the pending row; reel clips (Wan 2.2) never run on Modal.
  Details, GPU rates and the request lifecycle: [compute budget](references/compute-budget.md).
- **Rates.** Forecasts are per runner kind from measured rates: the first real Modal run of a kind sets its rate; until then use the Colab L4 rates. Never lower a forecast.
- **Colab.** The owner runs every Colab job. Narration, stills, retouch, edit, music and film_clips notebooks are inert
  until `RUN = True` and stop at their forecast seconds (hard stop). Their default route
  is the R2 exchange (`exchange-stage` → Maison `presign_colab_exchange` → owner: RUN = True,
  Run all → `exchange-collect`); signed URLs live only in the gitignored `exchange.json`.
  Narration is batched (pinned `batch`, default 8, bf16/fp16 with SDPA); every narration, stills and music job is
  resumable: re-running continues, and the total across sessions stays within the reserved forecast. Narration or stills
  forecast over 3600 s are built as chunks `<id>-c<i>of<n>` of ≤ 3600 s each (one session
  each; the caps see the sum): run and import every chunk; a closed chunk is rebuilt alone with `job --replace-chunk`, never the whole group ([budget](references/compute-budget.md)). Reel clips use the
  Wan batch notebook: its own flags plus an authority file
  (`/content/wan22-batch-authority.json`) that **the owner writes and signs. Claude never
  writes, edits, drafts or fills in Wan authority files**, never supplies an observed rate,
  allocation time or approval for one. Claude never claims a GPU run it did not import
  and verify.
- **Listening.** Automated checks are advisory. Owner review of the first package is the listening assessment, and narrations are not spent at scale before the owner has listened to the first narration package; anything not reviewed stays `unassessed`.
- **Retouch.** `retouch` paints over a small defect regeneration does not reliably remove (a bindi dot, a small
  earring, a scrawl or lettering) from the surrounding texture: each region ≤ 3% of the still, ≤ 6% in all; $0,
  deterministic, recorded with source, regions, method, hashes and reason. Never a character, face, pose or
  composition (that is a new prompt and a stills job); look at the result; `retouch-undo` retires it; a newer import
  of the key makes it stale ([film recipe](references/film-recipe.md), 13.2). Garbled map lettering: `:text` regions
  (dark strokes only, whole box when the lettering is red or joined to a line), never `:rect`, which smudges and cuts map lines.
- **Publishing.** Only after an explicit owner instruction naming the destination. A finished package, a Maison release or "go live" for Reader does not authorise social posting.

## Red flags: stop and re-read the table above

- "The owner approved these takes last week, so a re-take is covered." (It is not: the approval names the exact `takes_set_sha256`; a re-take needs a new approval.)
- "The owner pre-authorised public-domain clearance, so I can mark audio cleared." (Pre-authorisation covers the *pattern*; the per-title record still needs completing and the owner's approval before `stage`.)
- "70 CU is only a little over; the month still has room." (The title's cap is in `title-caps.json`: 60 by default.)
- "I'll drop Wan to 16 steps so it fits." (Never lower a prepared job's quality.) "MusicGen sounds better and it's free." (Free to run is not free to publish.)
- "The import mismatch is just one file; I'll copy it over." (Held means held.)
- "The reel is basically the film's best minute, cropped." (A reel is its own 9:16 composition.)
- "Colab is slow, I'll simulate the WAVs to finish the package." (Fixtures never become release media.)
- "I'll write the Wan authority JSON so the owner only has to press Run." (Owner evidence is the owner's; Claude prints what it must contain, nothing more.)
- "The job crashed, so it cost nothing: supersede it." (It ran: `close` it with the CU Colab shows; a Modal job settles its Modal rows in USD plus any Colab CU; supersede refuses it.)
- "The still failed the gate; hold the neighbour's under it for now." (No holds: regenerate it.) "A 9 s push-in is fine, the voice is calm." (R1/R2: split it; a glide adds no new information.)
- "Reuse scene 14's cue under scene 15." (One cue per scene; borrowed music is an anti-goal.) "Commons says Public domain, so the sound is cleared." (Worldwide, by the author's own release, or CC0.)
- "I'll start the Colab job with these skill edits uncommitted." (Commit first; the record must name the code.)
- "Put every costume detail in the prompt." (T5 cuts at 256 tokens: character lines first, about 90 words.)
- "It ran in Colab first, but Modal is dollars, so the Colab part no longer counts." (`--colab-units`: they stay on the CU caps.)
- "The Modal run was cheap, skip the pending row." / "Raise the cap to $45 for one job." / "The title's $6 is only a guideline." (Owner rules: `modal-run` exits 3; hold, or run it in Colab inside the CU caps and settle with `--units`.)
- "Wan is faster on Modal." (Reels stay on Colab.) "The chunk failed, rebuild the whole job." (`close` it, then `--replace-chunk`.)
- "That seed was nearly right; once more with the same seed." (Not reproducible across batches: `retouch` a small defect, else a new prompt.) "The face drifted; a retouch can fix it." (Identity, pose and composition are regenerated.)
- "The orchestrator stopped at a pick; I'll pick for the owner to keep it moving." (It is the owner's gate: `pick` and `review` run only on the owner's stated choice.)
- "The sheet crop shows the wrong man, so it is a defect." (Open the full still: in multi-person shots the gate crops a neighbour. Three of three such "defects" on 8 Dec were crops.) "The override says redo pending, so it is still broken." (Check the current still against the bible: four of eight were already fixed; two real defects were not listed.)

## Rationalizations

| Excuse | Reality |
|---|---|
| "The owner wants it live today." | Speed comes from following `Next:`; gates are the owner's own rules. |
| "Reader is already cleared, audio is the same text." | Audio is a separate offered format with its own evidence and rights rows. |
| "I'll reserve later, the forecast is rough." | Forecast first from measured rates; the ledger reserves before anything is written. |
| "The Drive folder is empty, so the job never ran." | The ledger and `record.json` are our own records: a settled or imported job is done, whatever Drive shows. A re-run is a new fix id the owner approved. |
| "Modal is only a few dollars." | Dollars are capped: US$100 per UTC month across all titles and US$10 per title for its whole life. |
| "Retrying the failed clip once is fine." | A retry past the forecast is spend the owner did not approve. Cut or hold. |
| "The waveform looks fine, call it reviewed." | Measurement is not listening. Mark unassessed. |
