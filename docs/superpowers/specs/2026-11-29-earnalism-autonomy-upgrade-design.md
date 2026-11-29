# Earnalism audiovisual autonomy upgrade: design

Owner, 29 Nov 2026: "Plan items 2–4 as one upgrade and execute efficiently." This upgrade also caps Modal at
US$42.50 a month (Task 0). Binding authority: `docs/superpowers/specs/2026-11-27-earnalism-cinematic-film-design.md`
(R1–R11), `AGENTS.md`, the skill's SKILL.md. Plan: `docs/superpowers/plans/2026-11-29-earnalism-autonomy-upgrade.md`.

Everything lives in `skills/earnalism-audiovisual` (package `eav`), mirrored byte-identically to
`.agents/skills/earnalism-audiovisual`. No task here runs a GPU, Colab, Modal or ElevenLabs job.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | The Modal month cap is the top-level `modal_month_cap_usd` of `production/audiovisual/rates.json` (42.5). It is never defaulted, and a value above the approved US$100 is refused. | The owner approved US$100, but Modal's Starter plan caps a workspace limit at US$42.50. The cap must match the real limit and fail closed, like `units_per_hour_cpu`. |
| D2 | The character-consistency gate (`identitygate.py`) is CPU-only. It uses YuNet (MIT) for face boxes and landmarks. Its verdicts come from **jewellery and costume colour measured relative to the face box**. SFace (Apache-2.0) cosine and the face-shape ratio are measured and drawn on the sheet, but they never decide a verdict. | A design-time measurement on scene 14 (below) found that SFace does not separate the labelled mismatch on 2-D art: the anchor scored 0.48 against the mismatch and 0.33 against the match. Earring size and torso red do separate it. |
| D3 | A shot fails a measure only when it is off against the bible anchor **and** against more than half of the character's other judged shots in the scene. When it is off against only some of them, the verdict is review. | Anchors are drawn at other moments (scene 13's mother wears larger earrings than shot 7's), so the anchor alone would fail good shots. |
| D4 | A shot is never `pass` because nothing was measured. No face, too few judged frames, or no anchor face gives `review`. Missing or mismatched model weights, or a character without `anchor_file`, give `not_run`, which fails `qc`. | Fail closed. R6 requires an anchor still for every on-screen person. |
| D5 | Cue feedback reuses the audiobook-score vocabulary (`base_plan_sha256`, `feedback`, KEEP ranges in ms, the placement field names `start_ms`, `end_ms`, `gain_db`). It is bound to the reviewed mix's sha256. KEEP spans copy the reviewed **pre-master bed** sample for sample into later mixes. | This matches the audiobook-score rule that preserves owner-liked passages. The voice is never touched, so the same bed under the same voice is the same passage. |
| D6 | `orchestrate` derives every scene's state from the record, the ledger and the files each time it runs. Its record events are a journal of what it ran. It calls only allowlisted eav commands as subprocesses, and it never calls a human-gate command. | Resumable with no second source of truth. The owner's gates cannot be skipped by construction. |
| D7 | A new `review` command records the owner's verdict on a scene film, bound to the film's sha256. | No record of the owner reviewing a scene exists yet, and the state machine needs one to resume past that gate. Claude runs it only on the owner's stated verdict, the same way `pick` works. |

## Task 0: Modal month cap US$42.50

- `rates.json` gains `"modal_month_cap_usd": 42.5` and `"modal_month_cap_usd_source": "owner, 29 Nov 2026: approved
  US$100; Modal's Starter plan allows a workspace limit of at most US$42.50"`.
- `budget.modal_month_cap(rates) -> float` raises `ValueError` when the key is missing, is a bool or a non-number, is
  not finite, is ≤ 0, or is > `MODAL_APPROVED_CEILING_USD` (100.0). `MODAL_MONTH_CAP_USD` is removed.
- `Ledger.mark_modal(job_id, month, usd_forecast, detail, *, cap)`: `cap` is required. Its message is
  `Modal month cap US$42.50 exceeded for <month>: ...` (`{cap:.2f}` everywhere).
- `job --via modal`, `modal-run`, the forecast line, `modal-status --rates` and `modal-reconcile --rates` (a new
  optional flag) read the cap from rates. `modal-run` reads it before any request, and with no cap it stops with
  exit 2 and submits nothing. Next-step texts name "the Modal month cap in rates.json" and contain no number.
- The docs (SKILL.md, modal-route.md, new-title-runbook.md, the module docstrings) say US$42.50 and keep the history:
  US$100 was approved and US$42.50 is set because of the Starter limit. The owner's one-time step sets Modal's
  workspace limit to US$42.50.

## Task 1: Character-consistency gate (item 2)

**Models.** `software/models-identity.txt` uses the style of `requirements-touchup.txt`: one line per weight file,
with `name url sha256=<hex> size=<bytes>  # licence; use`.

| name | file (opencv_zoo commit `48b10fa505aeb51fbd127fc60a5c660040e823b7`) | sha256 | bytes | licence |
|---|---|---|---|---|
| yunet | `models/face_detection_yunet/face_detection_yunet_2026may.onnx` (dynamic input, needed by OpenCV 5.x) | `ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0` | 229738 | MIT |
| sface | `models/face_recognition_sface/face_recognition_sface_2021dec.onnx` | `0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79` | 38696353 | Apache-2.0 |

- URL: `https://media.githubusercontent.com/media/opencv/opencv_zoo/<commit>/<file>`. The sha256 values are the Git
  LFS oids. On 29 Nov both files were downloaded from these URLs and their sha256 matched.
- `eav fetch-models [--dir D]` downloads each file over HTTPS (the only networked step), checks its size and sha256,
  and renames it into place atomically. A mismatch deletes the temporary file and exits 2.
- Weights live in `$EAV_MODEL_DIR`, or else `<repo>/production/audiovisual/models/`. That folder is gitignored and
  the weights are never committed. Their file names are `<name>-<sha256[:12]>.onnx`.
- Runtime is OpenCV only (`opencv-python-headless==5.1.0.95`, already pinned), with `cv2.setNumThreads(1)` for
  determinism. The weights' licences are recorded in `references/model-licences.md`, and the Models list in SKILL.md
  adds both. SFace's training data carries its own terms; the gate uses it only as an internal measurement and never
  in published media.

**Anchor.** A world-bible character gains
`"anchor_file": {"path": "<repo-relative>", "sha256": "<hex>", "face_box": [x, y, w, h]}`. `face_box` picks the
character's face when the anchor shows several people: the gate uses the detected face with the highest IoU, which
must be at least 0.3. For বিচারক's `hem_mother` the anchor is `production/audiovisual/bicharak/film/film-01/stills/f01s013-3.png`
(`3b68cb65…d0be`), the still the bible already names, with box `[909, 87, 172, 210]` (the mother, right; the girl
on the left is the larger face).

**Media judged.** For each scene, each character in a shot's `bible_refs`, using the same media that `qc` face-gates
(`_scene_face_media`: the picked stills, picked touch-ups and the takes of picked chains):

- a still is one image;
- a take is sampled at frames 10%, 50% and 90%; the shot's measure is the median over frames with a face, and fewer
  than 2 such frames gives `review`.

**Faces.** YuNet runs with score ≥ 0.6, NMS 0.3, top 20, at the image size. When a shot has several faces, each
`bible_ref` takes the face with the highest SFace cosine to that character's anchor, assigned greedily and never
reusing a face.

**Measures**, from the face box (x, y, w, h) and the landmarks (right eye, left eye, nose, mouth corners). Here
`ey` is the eye line, `my` the mouth line, `iod` the distance between the eyes and `em` the distance from the eye
midpoint to the mouth midpoint. Colours are in OpenCV HSV (H 0–180).

| measure | region | value | role |
|---|---|---|---|
| `ear_gold` | `[x−0.20w, x+0.12w]` and `[x+0.88w, x+1.20w]` × `[ey, my+0.35h]` | the largest gold blob (H 14–32, S ≥ 110, V ≥ 140) over both ears ÷ w² | **verdict** |
| `torso_red` | `[x−0.5w, x+1.5w]` × `[y+1.05h, y+1.7h]` | the fraction of red pixels (H ≤ 8 or ≥ 170, S ≥ 110, V ≥ 70) | **verdict** |
| `bindi` | `[re_x, le_x]` × `[ey−0.45em, ey−0.10em]` | the largest red blob's area ÷ w², and its fill (area ÷ bounding box; round ≈ 0.79, diamond ≈ 0.5) | advisory |
| `torso_hue` | the torso region, pixels with S ≥ 60 | a 12-bin hue histogram; Bhattacharyya distance | advisory |
| `face_ratio` | landmarks | em ÷ iod, compared only when both faces are frontal (\|nose_x − eye_mid_x\| ÷ iod < 0.15) | advisory |
| `identity_cos` | SFace `alignCrop` | cosine | advisory |

**Comparisons and verdict.**

- `ear_ratio(a, b) = max(a, b) / max(min(a, b), 0.003)`. It is off when ≥ `ear_ratio_fail` (4.0).
- `torso_red_delta = |a − b|`. It is off when ≥ `torso_red_fail` (0.06).
- **fail**: some verdict measure is off against the anchor and against more than half of the character's other
  judged shots in the scene. With exactly one other shot, it must be off against that shot too. With none, the
  anchor alone decides.
- **review**: a verdict measure is off against the anchor or against any other shot without failing, or the shot is
  not judged.
- **pass**: neither of the above.
- **not_run** (the whole gate): models missing or mismatched, OpenCV absent, a referenced character without
  `anchor_file`, the anchor file's sha256 changed, or no face found on the anchor inside `face_box`.

**Outputs.**

- `qc/identity/<scene>.json`, with schema `earnalism.audiovisual-identity.v1` and these fields: `scene`,
  `code_sha256`, `models` {name: sha256}, `thresholds`, `thresholds_calibrated`, and `characters` {id: {`anchor`,
  `shots`: [{`shot`, `media` [{key, kind, path, sha256, frames}], `verdict`, `measures`, `vs_anchor`, `vs_shots`
  {n: {...}}, `reasons` [...]}]}}.
- `qc/identity/<scene>-<character>.jpg` is a contact sheet: a row for the anchor, then one row per shot, each with a
  face crop, the two ear crops and the torso crop, the numbers printed under them, and a red border for fail or amber
  for review.
- Results are cached by media sha256 + `code_sha256` + model sha256s, as `facegate` caches.

**Wiring.**

- `qc` adds gate `identity`. It fails on any fail without an override or on a stale cut; `not_run` fails `qc`
  (stop table: "any gate `not_run`"). Reviews go to `advisory_only` with the sheet path.
- `film --shots` (and `--scene`) runs the gate over the scene's media and refuses (exit 5) on a fail unless
  `picks/gate-overrides.json` holds `"identity:<scene>-<shot>:<character>": "<reason>"`, or
  `{"reason", "sha256"}`, in which case it stands only for that exact media sha256. This follows the existing
  `"faces:<key>"` style.
- The minute anomaly review's Faces and Jewellery items name the sheet. The measures do not replace looking.

**Calibration** (the `references/calibration/` pattern; `calibrate --gate identity`):

- Labels: new `"gate": "identity"` items in `scene14-labels.json`. Each item is one shot within a **set**, the shots
  of one character in one scene configuration, plus the anchor.

  | set | shots | labels |
  |---|---|---|
  | A (as owner-reviewed, mismatch) | 7 `stills-f01s014-fix-r2` c3 (`22cb2914…`); 10 take `f01s014-13s` frames 10/50/90% (`d32cb44f…`); 11 `touchup-f01s014-11-noteapot` (`b52ff85c…`) | 11 **fail**; 7, 10 pass |
  | B (as accepted in v14, match) | 7; 10; 11 `touchup-f01s014-11-onepot` (`d48655b0…`) | all pass |

  The record is "owner, 29 Nov 2026: shot 11's mother had a large disc earring, a narrower face, a diamond bindi and a
  red blouse against shot 7's small studs, round face, round bindi and ivory blouse with red trim; v14 shot 11
  matched" (`pilot/v5/ACCEPTANCE.md`, scene 14 v14). Shot 12 is left out because no face is found there
  (`gate-overrides.json`).
- Counting: tp = a labelled fail predicted fail; fn = a labelled fail not failed; fp = a labelled pass predicted
  **fail**. A labelled pass predicted review is counted as `reviews` and listed, but is not an fp, because review is
  the designed outcome of an off-anchor-only measure.
- Grid: `ear_ratio_fail` [3.0, 4.0, 5.0] and `torso_red_fail` [0.05, 0.06, 0.07]. The record needs fn = 0 and fp = 0,
  every file at its sha256, and both model files at their pinned sha256. It writes
  `identity-thresholds.json` with `calibrated_on`, `code_sha256` (of `identitygate.py`) and `models`.
  `thresholds_calibrated` is true only while all four match. If calibration is refused, the defaults stay enforced
  and are reported uncalibrated.
- Design-time measurement on 29 Nov 2026 (scratch only; this is **not** a calibration; anchor = the scene 13 mother):

  | shot | ear_gold ×10⁻³ | torso_red | em/iod | SFace cos vs anchor |
  |---|---|---|---|---|
  | anchor f01s013-3 | 17.5 | 0.097 | 1.09 | 1 |
  | 7 | 2.6 | 0.168 | 1.09 | 0.475 |
  | 10 (13s @0/60/110) | 3.2 / 4.5 / 2.7 | 0.179 / 0.139 / 0.142 | 1.66–2.09 (three-quarter view) | 0.39 (@40) |
  | 11 old (mismatch) | **105.4** | **0.231** | 1.16 | 0.477 |
  | 11 new (match) | 8.6 | 0.145 | 0.98 | 0.327 |

  At 4.0 and 0.06, set A fails old shot 11 on both measures (ear ratio 6.0 against the anchor, 35 against shot 7,
  > 20 against shot 10; torso delta 0.134, 0.063 and 0.078). Shot 7 and shot 10 are off only against the anchor or
  the old shot 11, which gives review, not fail. Set B passes.

**Limits.** The gate measures earrings and blouse colour. It does not measure a mole, eye colour or age. Bindi shape
and face shape are advisory because they did not separate the scene 14 evidence. The gate covers only the labelled
evidence; looking at the sheet remains part of the minute anomaly review.

## Task 2: Score feedback loop (item 3)

**Record.** `film/<t>/audio/feedback/<scene>-<candidate sha256[:12]>[-N].json`, written by
`cue --root R --film N --scene S --feedback F.json`. The file is immutable once written, and the event is
`cue/feedback_recorded`.

```json
{"schema": "earnalism.audiovisual-cue-feedback.v1",
 "scene": "f01s014",
 "candidate_sha256": "<sha256 of film/film-01/audio/f01s014.mix.wav as reviewed>",
 "base_plan_sha256": "<sha256 of its f01s014.mix.json>",
 "reviewed_media_sha256": "<optional: the scene film mp4 the owner watched>",
 "reviewer": "owner", "method": "listening", "reviewed_at": "2026-11-29T10:00:00Z",
 "feedback": "Actual timestamped feedback and the intended fix/preserve scope",
 "keep":  [{"start_ms": 2000, "end_ms": 9500, "note": "the opening drone"}],
 "notes": [{"start_ms": 41000, "end_ms": 47000, "target": "solo", "ask": "replace_stem", "text": "too bright"}]}
```

- `target`: `drone`, `solo`, `phrase`, `music`, `ambience` or `foley`. A target `voice` or `narration` is refused
  ("score feedback never changes narration; narration goes through import-take").
- `ask`: `quieter`, `louder`, `replace_stem`, `no_music` or `other`.

**Validation** (exit 2, nothing written):

- `candidate_sha256` is the current mix, and `base_plan_sha256` is its mix.json;
- spans are inside the scene, start < end, in whole ms;
- KEEP spans do not overlap each other or any note span;
- `replace_stem` targets a stem role.

**Steering**, applied by the next `cue` of that scene, deterministic and accumulated over the lineage:

| ask | target | effect |
|---|---|---|
| `replace_stem` | drone/solo/phrase | that stem key is excluded from the next `cue --pick` (`pick_stems(..., exclude=)`). A family left empty stops with "build a fix music job (owner approves the -rN id)". |
| `quieter` / `louder` | a stem | that stem's `STEM_DB` offset changes by −2 / +2 dB, kept within ±6 dB |
| `quieter` / `louder` | `music` | the margin target changes by +1 / −1 dB, kept within the spec's 16–18 dB |
| `no_music` | `music` | the music bus is zeroed over the span with 300 ms fades outside it |
| `other`, or any ask on ambience/foley | — | not applied. `cue` prints it, and `orchestrate` lists it for the operator (edit `fx.json`). |

**KEEP.**

- Every mix now writes its pre-master bed (the ducked music bus + ducked ambience/foley, float32 stereo 48 kHz) as
  `audio/<scene>.bed.<sha12>.wav` (gitignored like the mix). Its mix.json gains `voice_sha256`, `bed_sha256`,
  `lineage` (the candidate sha256s it descends from), `feedback` (the record sha256s applied), `keep`
  ([{start_ms, end_ms, bed_sha256}]) and `steer` ({stem_gain_db, margin_db, exclude, silences}).
- A later mix builds its new bed, then copies every KEEP span's samples from the kept bed exactly. The joins are
  50 ms raised-cosine crossfades placed just **outside** the span, so the span's samples are equal.
- The scene master is still one linear gain. The margin (16–18 dB), the peak silence and the true peak are measured
  on the result as they are today.
- `cue` refuses to apply a KEEP when the voice sha256 or the scene length differs from the kept mix's
  ("narration changed: earlier KEEP spans are void; review the new mix").

**Invariants.** `cue` never writes, retimes or resamples the voice file, and a test checks its bytes. Notes never
change words, timing or speaker. Listening stays `unassessed` until the owner reviews.

## Task 3: Title coordinator (item 4)

**CLI.**

- `orchestrate --root R` (status mode) prints one line per scene (state, waiting on, next action) and the caps, and
  writes the daily summary.
- `orchestrate --root R --run [--parallel N]` advances every scene until each waits on someone or is done.

Exit codes: 0, or 3 when a cap stopped a build or submit, or 2 when another `orchestrate` holds the root.

**Config.** `<root>/orchestrate.json`:

```json
{"rates": "../rates.json", "title": "বিচারক", "author": "রবীন্দ্রনাথ ঠাকুর", "logo": "<approved lockup>",
 "end_card": "<approved END>", "burn": false, "parallel": 2}
```

`parallel` is 1–4 (default 2), and `--parallel` overrides it. Missing film fields make `scene_film` an operator step.

**Operator inputs by convention.** The orchestrator never writes creative input:

- `specs/<scene>.<kind>.json` for `stills`, `film_clips` and `music`;
- `specs/<scene>.cue.json` `{"tonic": "D", "fx": "specs/<scene>.fx.json"}`.

**Scene states** come from `cli.scene_state(rec, root, i, sid) -> (state, text)`, which extends today's
`_scene_next` (whose text is unchanged) with the post-mix states:

| state | waiting on | what `--run` does |
|---|---|---|
| `voice` | operator (ElevenLabs takes, `import-take`) | nothing |
| `timing` | — | `scene-timing` |
| `paper_edit` | operator | nothing |
| `plan_review` | reviewer: Claude + an independent reviewer approve | `plan-shots` without `--approve` (prints R1–R3) |
| `stills_build` / `clips_build` / `music_build` | operator when the spec is missing; otherwise — | `job <kind> --spec specs/<scene>.<kind>.json --job-id <kind>-<scene>` on the chosen route |
| `stills_run` / `clips_run` / `music_run` | compute | Modal: `modal-run`. Colab: added to the batch prompt; owner runs; then the operator imports with the CU shown |
| `stills_pick` | **owner** picks (contact sheets) | nothing; it never calls `pick` |
| `cue` | operator if `specs/<scene>.cue.json` is missing | `cue --pick --tonic`, then `cue --fx` (applies recorded feedback) |
| `scene_film` | — | `film --shots --scene` |
| `qc` | — | `qc` |
| `qc_fix` | operator | nothing (fix only the failing items) |
| `owner_review` | **owner** watches the scene | nothing; `review` is run only on the owner's word |
| `owner_changes` | operator (notes and cue feedback) | the cue re-mix and the re-film follow from the feedback |
| `accepted` | — | — |

The title state after every scene is `accepted`:

- `bundle` (operator, `bundle-audio`), then `rights_clearance` (**owner** completes and approves the evidence);
- it never stages or publishes.

**Route.** `choose_route(kind, compute, rates, ledger, env, month) -> Route("modal"|"colab", why)`:

- Modal only when the kind is a Modal kind, `EAV_MODAL_URL` and `EAV_MODAL_KEY` are set, rates has
  `modal_usd_per_hour` and `modal_month_cap_usd`, the bills file is readable, and spent + this job's dollar forecast
  ≤ the cap;
- otherwise Colab, with the reason.

The dollar forecast comes from the same build fields as `job` (`colab_jobs.gpu_manifest(kind, compute, rates)`,
shared with `build_job`). Caps:

- `job` already refuses past the title CU cap and the 100 CU Colab month (exit 3 becomes the scene state `cap`,
  waiting on the owner);
- `modal-run`'s `mark_modal` refuses past US$42.50 under the ledger lock;
- the orchestrator never lowers, splits or retries past a cap.

A first build uses the bare id (`stills-f01s014`). When an id is already used, the state becomes `held` ("a fix id
needs the owner"); the orchestrator never invents `-rN`.

**Colab batch.** One Codex prompt file per day for the owner:

- path: `<ledger dir>/codex-prompts/owner-colab-batch-<YYYY-MM-DD>.md`;
- each title rewrites only its own `## <slug>` section, under a file lock;
- the format is `owner-batch-2026-11-29.md`'s: ground rules, then per job its Drive folder, runtime (A100 else L4,
  from the build manifest), `RUN = True`, Run all once, balance before and after, the last 30 lines on error;
- it contains no signed URL and never the contents of `exchange.json`.

**Parallelism and safety.**

- Up to N `modal-run` subprocesses at once. Local steps (cue, film, qc) run one at a time per title.
- `<root>/.orchestrate.lock` (flock, non-blocking) allows one orchestrator per root.
- Titles share the pinned ledger through its existing lock. Concurrent titles are safe because `mark_modal` counts
  every open forecast under the lock.
- The allowlist the runner can call is `scene-timing`, `plan-shots` (refused with `--approve`), `job`, `modal-run`,
  `cue`, `film` and `qc`. Anything else raises before a process starts.

**Journal (resumable).**

- Record events `orchestrate/run_started` {run_id, parallel, config_sha256}, `orchestrate/step_started`
  {run_id, scene, state, argv}, `orchestrate/step_finished` {…, exit}, and `orchestrate/run_finished`.
- When a run starts after a crash, any `step_started` without its `step_finished` is rerun once with the same argv
  (every allowlisted command is safe to rerun; `modal-run` polls and never resubmits). Then the states are rescanned.

**Daily summary.** `<root>/orchestrate/summary-<YYYY-MM-DD>.md`, at most 30 lines, rewritten on each status or run:

- waiting on the owner (picks with their contact sheet paths, scene reviews with their film paths, the Colab batch
  prompt path, rights clearance, held fix ids, cap holds);
- waiting on the operator;
- caps: Colab CU this month of 100, the title's CU of its cap, Modal US$ this month of the cap.

## Out of scope

New services, wrappers or schedulers, automatic owner approvals, `-rN` fix ids, Modal `--resume`, and Wan reel
batches (`reel_clips`) in the orchestrator. Identity measures for moles, eye colour and age are also out of scope.
