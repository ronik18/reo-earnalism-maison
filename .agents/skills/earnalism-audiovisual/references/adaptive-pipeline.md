# Adaptive pipeline: what the route decides from the content

Where the toolkit already chooses a route, a model setting or a fix from a property of the content or the hardware, who
makes that choice, and where it lives. Everything in the first table is in the code today. Extensions are listed apart,
each labelled **PROPOSED (not implemented)** with the evidence it would need. This page repeats no threshold's reasoning;
follow the link in each row.

**Who decides.** `code`: a command decides and refuses or routes by itself. `root`: root decides and logs it in the
title's `decisions.jsonl`, inside the scope of [autonomy](autonomy.md). `owner`: the owner's own decision; no command
and no agent makes it. There is **no model that learns a route**: every row is a fixed rule, a table in a JSON file, or
a person's judgement.

## Content-aware routing as implemented

| # | Signal | Decision | Where implemented | Who decides |
|---|---|---|---|---|
| 1 | The title's `pipeline` in `record.json` | Which models a job may load. reference-v1: Qwen-Image sheets and plates, Qwen-Image-Edit stills and fixes; FLUX stills, SDXL inpainting and Wan `film_clips` are refused | `refpolicy.check_job`, [`model-policy.json`](model-policy.json); [reference pipeline](reference-pipeline.md) section 1 | owner chose the pipeline; code enforces it |
| 2 | The source text's features (years, quoted speech, cue words) | A proposed style pack, only when the best score and its margin over the next reach the pack rules' minimums | `treatment.classify` (`MIN_SCORE`, `MIN_MARGIN` from `treatment-rules.json`), run by `make`; [style packs](style-packs.md) | code proposes; owner confirms (`make-confirm`) |
| 3 | A shot's words in the paper edit (faces, animal groups, lettering, weapons, wounds) | reference-v1 refuses approval on V2, V3, V4; V1?, V3?, V4?, V5? are advice | `shotlint.lint`, `plan-shots --approve` | code (hard codes); root (advice) |
| 4 | A shot's motion: glide, Wan beat, hosted clip | Legacy: at most the Wan limit per scene (R12), resolution `1280x704` or `896x512` per shot. reference-v1: no Wan; a hosted clip for at most 1 shot in 10 per film | `shotplan.check` (`max_wan_shots_per_scene`), shot `wan_res`; `motionplan.check`, [`tool-routing.json`](tool-routing.json) `reference_v1.max_motion_share` | root picks the beat and resolution; code caps; owner allows more (`--allow-wan-over`) |
| 5 | The shot kind of a hosted-motion shot | Which hosted tool is tried first, and the fallbacks | `orchestra.kind_of`, `orchestra.route`, `tool-routing.json` `shot_kinds`; [orchestrator](orchestrator.md), [hosted clips](hosted-clips.md) | code proposes; root records; spend is the owner's |
| 6 | A shot's `layer` (which narrative layer it belongs to) | The colour grade applied to it in the cut | `film.layer_grades`, [`layer-grades.json`](layer-grades.json) | root sets the layer in the plan; code applies |
| 7 | The defect to fix, and its size | CPU `touchup` (at most 3% of the image an op, 6% an item) or a GPU Qwen-Image-Edit item | `retouch.MAX_REGION_FRAC`, `MAX_TOTAL_FRAC`; reference pipeline sections 10 and 12 | root; code refuses an oversize region |
| 8 | The ground around an object to remove (added 15 Dec 2026) | A local harmonic fill is allowed only for an object on flat, evenly lit, low-texture ground, measured on the band around the selection; otherwise it is refused before any pixel is drawn and routed to a masked edit | `patchgate.heal_eligibility`, called by `touchup` (`touchup.py`); thresholds in `references/calibration/heal-eligibility.json` | code |
| 9 | A masked edit's boxes | The edit is confined to the boxes (at most 12, at most 25% of the image); pixels outside the mask must be exactly equal at import, pick and reference freeze (added 15 Dec 2026) | `colab_jobs.EDIT_MASK_MAX_SHARE`, `importcheck.check_files` (`mask_outside`), `pick`, `refpipe-freeze` | code |
| 10 | A defect kind found on a candidate | The next fix action from the kind's recipe; at most 2 rounds a shot, then the fallback `swap_shot` | `fix-next --key --kind`, `checkline.next_fix`, [`fix-recipes.json`](fix-recipes.json) | code names the action; root runs it and logs the round |
| 11 | Defect kinds this title has recorded | Guard clauses added to each composed shot, only for the kinds that shot can show | `learn` (`learning/rules.json`), `refpipe-compose --guards` | code |
| 12 | The number of candidates in an edit batch | Above 20, a pilot of at most 6 shots must be imported and reviewed first | `pilot.check` (`PILOT_OVER`, `PILOT_MAX`, `PASS_RATE`), `job edit` | code |
| 13 | A job's forecast seconds | Narration and stills split into chunks of at most 3600 s; film clips into sessions; an edit or sheets job over the route limit is refused with the number of legs to build | `colab_jobs.MAX_CHUNK_SECONDS`, `split_film_spec`, `route_legs`, `refpipe-batches`; [compute budget](compute-budget.md) | code |
| 14 | The GPU's total VRAM, read when the notebook runs | Qwen-Image-Edit transformer precision: bf16 from the bf16 floor, 8-bit below it, 4-bit NF4 below that | `precision_for` in `templates/edit_cell.py.txt` | code, at run time |
| 15 | A spec's `min_vram_gib` | Preferred GPU (A100 when above 24 GiB, else L4) and whether an L4 fallback is reserved; the notebook refuses a smaller GPU | `colab_jobs.gpu_plan`, `gpu_fallback` | root writes the spec; code reserves and refuses |
| 16 | Where a GPU job runs | Modal, RunPod or the owner's Colab. `modal-request --backend` defaults to `modal`; nothing in the code chooses the host | `modal-request --backend {modal,runpod}`; [GPU cost routing](gpu-cost-routing.md) is guidance | root proposes; any spend past a cap, and any new provider, is the owner's |
| 17 | Candidates of one still, or takes of one Wan shot | The pick. Root picks a clean candidate; the blind judge may pick stills only after its backtest enables it | `pick`, `choose --apply`, `choose --backtest`, `choose --revert`; [choose](choose.md) | root within autonomy; the owner's own picks (sheets, the sitting) stay the owner's |
| 18 | How many stills candidates a title wants | 1 by default on the film route; a title may set `stills_candidates`; `--candidates {1,2,3}` | `job stills`, `colab_jobs.MAX_CANDIDATES` | root |
| 19 | A film's score, episode score and lessons owed | Whether the cut may go on to `qc` and `social`, or is held | `film-score`, `episodes --score`, `defects.owed`; [gate triage](gate-triage.md) | code holds; the owner alone accepts a held score |

Rows 14 and 15 interact: precision is chosen from the GPU that is actually attached, so a spec with `min_vram_gib: 0`
runs on whatever GPU it gets and takes the precision that VRAM allows. To force bf16, the spec must say
`"min_vram_gib": 70`. `refpipe-compose` writes that into every spec it composes; a spec written by hand (a reference
fix) carries it only if its author adds it. See [Colab profiles](colab-profiles.md).

## What is not adaptive today

Stated so that nobody assumes it:

- **Steps, guidance and working size are constants per job kind**, not chosen from the content. An edit item may set its
  own `steps` and `true_cfg_scale` inside the allowed range, but nothing sets them for it.
- **The model is fixed per job kind.** No job chooses between models by content.
- **Nothing reads a picture to decide its route** except the heal-eligibility measure (row 8) and the gates that judge a
  finished candidate.
- **No published-performance signal feeds any route.** `analytics` writes one weekly advice line for the owner and
  changes nothing.

## Extensions: PROPOSED (not implemented)

None of these exists. Each would be built only after the evidence in its row exists and, where it changes spend, a
model or the approved design, after the owner's approval. A proposal that touches speed or cost is also
BENCHMARK-FIRST (not measured): see [speed and cost benchmarks](speed-cost-benchmarks.md).

| Proposal | What it would decide | Evidence needed first | Approval |
|---|---|---|---|
| Per-item step count from the defect kind. PROPOSED (not implemented) | Fewer or more edit steps for kinds that tolerate it | Gate pass rate and reviewer acceptance per kind at each step count, on the fixed benchmark set | root, after the benchmark; the pinned defaults stay until then |
| Crop-and-stitch for masked edits at native resolution. PROPOSED (not implemented) | Edit only the region around a mask instead of the whole still at about 1 MP | The same measures, plus exact out-of-mask equality and a seam check on every item | root after the benchmark; no new model |
| Automatic host choice per job. PROPOSED (not implemented) | Colab, RunPod or Modal from price, queue and VRAM | Measured cost per accepted candidate on each host for the same items; Colab compute-unit rates are not measured | owner (it moves spend between providers) |
| Candidate count from a shot's difficulty. PROPOSED (not implemented) | More candidates for shots with hands, groups or two references | Pass rate by shot feature from the defect ledger across more than one title | root |
| Route from published performance. PROPOSED (not implemented) | Format or pacing defaults from the owner's analytics exports | At least the 10 videos `analytics` needs before a difference is more than noise, and a comparison the owner accepts | owner |
| A viewer-coverage report. PROPOSED (not implemented) | Which rows of the [viewer rubric](viewer-experience.md) have evidence for a title | Nothing to measure; it reads existing reports | root |

A proposal becomes a row of the first table only when the code exists, a test names it and, for a learned rule, the
[improvement loop](improvement-loop.md) promoted it.
