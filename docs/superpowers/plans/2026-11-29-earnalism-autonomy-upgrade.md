# Earnalism Audiovisual Autonomy Upgrade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the next title run with less owner time and no extra spend. This means a US$42.50 Modal month cap
read from `rates.json`, a CPU character-consistency gate that would have caught scene 14's mismatched mother, a cue
feedback loop with protected KEEP spans, and a resumable title coordinator (`orchestrate`) that stops at every human
gate.

**Architecture:** The changes stay inside `skills/earnalism-audiovisual` (package `eav`), mirrored byte-identically
to `.agents/skills/earnalism-audiovisual`. There are two new modules: `eav/identitygate.py` (OpenCV YuNet/SFace plus
colour statistics; the model backend is injectable so tests use a fake) and `eav/orchestrate.py`, which derives
state from the record, ledger and files and runs allowlisted eav commands as subprocesses. The cue feedback goes into
`eav/cue.py` and `cmd_cue`; the cap goes into `eav/budget.py` and the Modal call sites in `eav/cli.py`.

**Tech Stack:** Python 3.13, the existing `eav` CLI, pytest (unittest-style tests), numpy, ffmpeg, OpenCV
`opencv-python-headless==5.1.0.95` (already pinned, `FaceDetectorYN`/`FaceRecognizerSF`).

**Spec:** `docs/superpowers/specs/2026-11-29-earnalism-autonomy-upgrade-design.md` (decisions D1–D7, every value
below). It is bound by `docs/superpowers/specs/2026-11-27-earnalism-cinematic-film-design.md` (R1–R11) and `AGENTS.md`.

## Global Constraints

- Spend nothing in tests and use no network in tests. Model downloads and HTTP are mocked; `fetch-models` is the
  only networked code and it is never run by a test. No Colab, GPU, Modal or ElevenLabs run while implementing.
- The re-run guard and "-r1 means a fix: the first attempt has no suffix" apply unchanged. The orchestrator never
  creates an `-rN` id and never builds a finished job again.
- Do not change the source book's transcript. Score work never changes narration words, timing or speaker.
- No signed URLs or `exchange.json` in the repo (prompts, summaries and records included).
- Commit trailers on every commit: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_018Zyit9apD5NEqK4Low8btd`.
- Mirror to `.agents`: after each task run
  `rsync -a --exclude __pycache__ skills/earnalism-audiovisual/ .agents/skills/earnalism-audiovisual/`; then
  `tests/test_skill_files.py` must pass.
- English-only interface (CLI text, sheets, summaries, prompts).
- Protect the official logo pixels: nothing here reads or writes the logo except `film`'s existing overlay.
- Caps fail closed: Modal US$42.50 a month (`modal_month_cap_usd`), Colab 100 CU a month, the title CU cap in
  `title-caps.json`; nothing is defaulted, lowered, split or retried past a cap.
- Docs describe only what the code does. Commit only by explicit path (`git add <paths>`), never `-A`; never push.

Test command (from `skills/earnalism-audiovisual/software`): `python3 -m pytest tests/<file>.py -q [-k <name>]`.
Full suite: `python3 -m pytest tests -q`.

## Review Focus

1. **An anchor with two people** (scene 13: the girl's face is larger than the mother's). The gate must take the face
   inside `face_box`, not the largest. Test: `test_anchor_face_box_selects_the_named_face` (Task 1).
2. **A take whose face turns away** in the sampled frames must come out `review` (not judged), never `pass`. Test:
   `test_take_with_one_face_frame_is_review_not_pass` (Task 1).
3. **A cap typed as a string, a bool or above US$100** in `rates.json` must be refused, not coerced. Test:
   `test_modal_month_cap_bad_values_refuse` (Task 0).
4. **An orchestrator killed during `modal-run`** must rerun the same argv once (which polls) and never resubmit or
   rebuild. Test: `test_interrupted_step_is_rerun_once_with_same_argv` (Task 3).
5. **A KEEP span after a new narration take** must be refused, not spliced over different words. Test:
   `test_keep_refused_when_voice_changed` (Task 2).

---

### Task 0: Modal month cap US$42.50 from rates.json

**Files:**
- Modify: `skills/earnalism-audiovisual/software/eav/budget.py`. Remove `MODAL_MONTH_CAP_USD` (:29). Add
  `MODAL_APPROVED_CEILING_USD = 100.0` and `modal_month_cap()`. In `Ledger.mark_modal` (:373) make `cap` a required
  keyword.
- Modify: `skills/earnalism-audiovisual/software/eav/cli.py`: `_modal_action` (:705), `cmd_job` `--via modal`
  (:1303), `_modal_forecast_line` (:1420), `_modal_submit` (:2180), `_modal_run_locked` (:2289), `cmd_modal_status`
  (:2372), `cmd_modal_reconcile` (:2406, new optional `--rates`), and the usage lines at :55–62.
- Modify: `eav/modal_route.py` and `eav/modal_app.py` docstrings.
- Modify: `production/audiovisual/rates.json` (two keys).
- Modify: `SKILL.md` (:14, :157–160), `references/modal-route.md`, `references/new-title-runbook.md`.
- Test: `tests/test_budget.py`, `tests/test_modal_route.py` (update the regex at :189), `tests/test_skill_files.py`.

**Interfaces:**
- Produces: `budget.modal_month_cap(rates: dict) -> float`;
  `Ledger.mark_modal(job_id, month, usd_forecast, detail, *, cap: float) -> None`. Task 3 uses both.

- [ ] **Step 1: Write the failing tests.**
  - `test_modal_month_cap_reads_rates`: `budget.modal_month_cap({"modal_month_cap_usd": 42.5}) == 42.5`.
  - `test_modal_month_cap_missing_refuses`: `modal_month_cap({})` raises `ValueError` matching `modal_month_cap_usd`.
  - `test_modal_month_cap_bad_values_refuse`: each of `"42.5"`, `True`, `0`, `-1`, `float("nan")`, `float("inf")`
    and `100.01` raises `ValueError`; `100.0` returns 100.0.
  - `test_mark_modal_requires_cap`: `ledger.mark_modal("a", "2026-11", 1.0, {})` raises `TypeError`.
  - `test_mark_modal_enforces_the_given_cap`: mark `a` at 40.0 with `cap=42.5`, then mark `b` at 2.50 (succeeds:
    42.50 is not above the cap). Mark `c` at 0.01 and assert it raises `BudgetExceeded` matching
    `r"US\$42\.50 exceeded"`, with `modal_spent("2026-11") == 42.5` afterwards.
  - `test_modal_run_refuses_without_cap_before_any_request`: rates without the key give exit 2, the fake HTTP opener
    records zero calls, and the ledger bytes are unchanged.
  - `test_modal_run_refuses_past_42_50`: 40.0 open forecast on another job plus a job forecast of 3.0 give exit 3,
    output contains `US$42.50`, and nothing is submitted.
  - `test_repo_rates_cap_is_42_5`: `json.load(production/audiovisual/rates.json)["modal_month_cap_usd"] == 42.5` and
    the `_source` key names "Starter".
  - `test_docs_name_the_configured_cap` (test_skill_files): SKILL.md, `modal-route.md` and `new-title-runbook.md`
    contain `US$42.50` and `modal_month_cap_usd`; none contains `refuses past US$100`, `hard cap US$100` or
    `US$100 a month)`. `grep -n MODAL_MONTH_CAP_USD eav/` finds nothing.
  - Change the existing `test_mark_refuses_past_the_month_cap_and_is_idempotent`: pass `cap=100.0` explicitly and
    keep its `US\$100` regex, so the arithmetic is unchanged.
- [ ] **Step 2: Run `python3 -m pytest tests/test_budget.py tests/test_modal_route.py tests/test_skill_files.py -q` and
  confirm the new tests fail.**
- [ ] **Step 3: Implement `modal_month_cap` in `eav/budget.py`.** It follows the validation of `cpu_rate`. The error
  text is: `rates.json has no valid modal_month_cap_usd (the owner's Modal month cap in US$, above 0 and at most the
  approved US$100; Modal's Starter plan allows US$42.50); nothing is submitted to Modal without it`.
- [ ] **Step 4: Thread the cap through `eav/cli.py`.**
  - `job --via modal` and `modal-run` call `modal_month_cap(rates)` before anything is built, reserved or requested.
    A `ValueError` becomes `Stop(..., code=2)`.
  - `_modal_submit(..., cap)` passes `cap=cap`. Its hold text is
    `Hold the job for the owner (the owner's Modal month cap is US${cap:.2f}); never submit past it`.
  - `_modal_forecast_line`, `modal-status --rates` and `modal-reconcile --rates` print `of US${cap:.2f}`. Without
    `--rates` they print `(cap: modal_month_cap_usd of rates.json)`.
  - `_modal_action` says `refused past the Modal month cap in rates.json`.
- [ ] **Step 5: Add the two keys to `production/audiovisual/rates.json`.** The values are `"modal_month_cap_usd":
  42.5` and `"modal_month_cap_usd_source": "owner, 29 Nov 2026: approved US$100; Modal's Starter plan allows a
  workspace limit of at most US$42.50"`. Leave every other key untouched.
- [ ] **Step 6: Update the docs.**
  - The approval line reads "approved US$100; capped at US$42.50, Modal's Starter limit (`modal_month_cap_usd` in
    rates.json)".
  - The owner's one-time Modal step sets the workspace limit to US$42.50.
  - Update the module docstrings to match.
- [ ] **Step 7: Run the three test files, then the full suite. Expect PASS.**
- [ ] **Step 8: Mirror, run `tests/test_skill_files.py`, and commit.**
  ```bash
  git add skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual production/audiovisual/rates.json
  git commit -m "eav: Modal month cap read from rates.json (US\$42.50, Starter limit), fail closed" \
    -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" \
    -m "Claude-Session: https://claude.ai/code/session_018Zyit9apD5NEqK4Low8btd"
  ```

### Task 1: Character-consistency gate

**Files:**
- Create: `skills/earnalism-audiovisual/software/eav/identitygate.py`, `software/models-identity.txt`,
  `references/calibration/identity-thresholds.json` (written by `calibrate`, Step 12).
- Modify: `eav/cli.py`.
  - New command `fetch-models`.
  - `_scene_face_media` (:2620) is reused unchanged.
  - New `_identity_overrides(rec) -> dict` beside `_face_overrides` (:2579).
  - The `film --shots` face block (:2890–2955) also runs the identity gate.
  - The `qc` faces block (:4085–4110) gains `identity`.
  - `SCENE_ROUTE` (:5839).
- Modify: `eav/calibrate.py`: `GATES += ("identity",)`, the identity grid, the set-based `run_item`, and `models` in
  the record.
- Modify: `references/calibration/scene14-labels.json` (identity items), `references/model-licences.md`,
  `references/free-stack.md`, SKILL.md (Models list; minute anomaly review "Faces" and "Jewellery"; commands),
  `references/film-recipe.md`.
- Modify: repo `.gitignore` (add `production/audiovisual/models/`).
- Modify: `production/audiovisual/bicharak/specs/world-bible.json` (`hem_mother.anchor_file`, Step 12).
- Test: `tests/test_identitygate.py` (new), `tests/test_calibrate.py`, `tests/test_qc.py`, `tests/test_film.py`,
  `tests/test_cli.py`.

**Interfaces:**
- Produces:
  - `identitygate.MODELS_FILE`, `load_models(path) -> dict[name, {"url", "sha256", "size", "licence"}]`, and
    `model_dir() -> Path` (`$EAV_MODEL_DIR`, else `<repo>/production/audiovisual/models`).
  - `fetch(dest: Path, opener=urllib.request.urlopen) -> list[Path]`.
  - `class Backend(Protocol)`: `detect(img) -> list[Face]` and `embed(img, face) -> np.ndarray`.
  - `Face = {"box": (x, y, w, h), "landmarks": ((x, y) * 5), "score": float}`.
  - `OpenCVBackend(model_dir)`, which raises `ModelsMissing` on an absent file or a wrong sha256.
  - `THRESHOLDS: dict`.
  - `measure(img, face, backend) -> dict`, with keys `ear_gold`, `torso_red`, `bindi_area`, `bindi_fill`,
    `torso_hue` (list of 12), `face_ratio`, `frontal`, and `embedding`.
  - `compare(a: dict, b: dict, t: dict) -> dict`, with keys `ear_ratio`, `torso_red_delta`, `identity_cos`,
    `bindi_fill_delta`, `torso_hue_dist`, `face_ratio_delta` (None unless both are frontal), and `off`
    (a list of verdict measures off).
  - `judge_scene(scene: str, shots: list[{"shot": int, "refs": [char], "media": [{"key", "kind", "path", "sha256"}]}],
    anchors: dict[char, {"path", "sha256", "face_box"}], backend, thresholds=None) -> dict`, which returns the
    `earnalism.audiovisual-identity.v1` document of the spec.
  - `gate(rec_root, scene, shots, anchors, out_dir, backend=None, reuse=True) -> dict`, which writes
    `qc/identity/<scene>.json` and the sheets, and returns the document plus `{"not_run": str | None}`.
  - `CODE_SHA256` and `VERSION = 1`.
  - CLI: `fetch-models [--dir D]`; override key `"identity:<scene>-<shot>:<character>"`.
- Task 3 consumes the `qc` gate name `identity` and the `film --shots` exit 5.

- [ ] **Step 1: Write `software/models-identity.txt`** with these two lines exactly (style of
  `requirements-touchup.txt`):
  ```
  yunet https://media.githubusercontent.com/media/opencv/opencv_zoo/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet/face_detection_yunet_2026may.onnx sha256=ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0 size=229738  # MIT (opencv_zoo models/face_detection_yunet/LICENSE); eav identity gate face boxes and landmarks
  sface https://media.githubusercontent.com/media/opencv/opencv_zoo/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface/face_recognition_sface_2021dec.onnx sha256=0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79 size=38696353  # Apache-2.0 (opencv_zoo models/face_recognition_sface/LICENSE); eav identity gate embedding (advisory) and face-to-character assignment
  ```
- [ ] **Step 2: Write the failing model tests** (`tests/test_identitygate.py`).
  - `test_models_file_pins_url_sha256_size_and_licence`: `load_models()` returns `yunet` and `sface`, each URL
    contains the commit `48b10fa5…`, the sha256 values are exactly as above, and the licences are `MIT` and
    `Apache-2.0`.
  - `test_fetch_verifies_sha256_and_renames_atomically`: a fake opener serves bytes whose sha256 matches a
    temporary models file. Assert the final file is `<name>-<sha12>.onnx` and that no `.part` file remains.
  - `test_fetch_mismatch_deletes_partial_and_raises`: wrong bytes raise `ValueError` matching `sha256`, and the
    directory is left empty.
  - `test_opencv_backend_refuses_missing_or_wrong_weights`: an empty directory raises `ModelsMissing`, and a file with
    the right name but the wrong bytes raises `ModelsMissing` matching `sha256`.
- [ ] **Step 3: Write the failing measurement and verdict tests.** They use a `FakeBackend` and synthetic 640×480
  images drawn with cv2. The face is a skin rectangle at (280, 100, 80, 100) with fixed landmarks re (300, 135),
  le (340, 135), nose (320, 155), mouth (305, 175) and (335, 175). Each picture has gold ear discs of radius r beside
  the face and a torso rectangle of a given colour below it.
  - `test_ear_gold_grows_with_disc_size`: `measure` gives a larger `ear_gold` for r = 14 than for r = 3, and the
    ratio is above 4.
  - `test_torso_red_reads_blouse_colour`: red torso (BGR 30, 30, 200) → `torso_red > 0.8`; ivory torso
    (BGR 225, 240, 245) with a 6 px red border → `torso_red < 0.2`.
  - `test_ear_ratio_floor`: `compare` with `ear_gold` 0.001 against 0.002 gives `ear_ratio == 1.0` (floor 0.003).
  - `test_off_anchor_only_is_review`: three shots that agree, and an anchor with large earrings. Every shot is
    `review`, with a reason naming `ear_ratio vs anchor`.
  - `test_mismatch_against_anchor_and_majority_fails`: shots 7 and 10 have small studs and ivory blouses; shot 11 has
    large discs and a red blouse. Shot 11 is `fail`, with `off` containing `ear_ratio` and `torso_red_delta`.
    Shots 7 and 10 are `review` or `pass`, never `fail`.
  - `test_single_other_shot_needs_both`: with two shots, a shot off against the anchor but not against the other is
    `review`.
  - `test_no_face_is_review_not_pass`: the fake detector returns nothing. The verdict is `review` with the reason
    `no face found`.
  - `test_take_with_one_face_frame_is_review_not_pass`: a 24-frame mp4 written with ffmpeg; the fake finds a face only
    on the 50% frame. The verdict is `review` with the reason `fewer than 2 judged frames`, and the frames sampled
    are `[2, 12, 21]`.
  - `test_anchor_face_box_selects_the_named_face`: the anchor image has two faces, the larger on the left.
    `face_box` on the right one gives anchor measures from the right face (its distinct ear disc size).
  - `test_anchor_face_box_without_match_is_not_run`: `face_box` far from any face (IoU < 0.3) gives `not_run`
    matching `anchor`.
  - `test_missing_anchor_file_is_not_run`: a ref with no anchor gives `not_run` matching `anchor_file`.
  - `test_multi_ref_shot_assigns_faces_by_embedding`: two refs and two faces, with fake embeddings orthogonal per
    character. Each character gets its own face, and no face is used twice.
  - `test_identity_cos_and_face_ratio_never_decide`: with ear and torso equal, an `identity_cos` of 0.0 and a
    `face_ratio_delta` of 1.0 still give `pass`; both numbers are present in `vs_anchor`.
  - `test_results_are_deterministic_and_cached`: two `gate()` calls give byte-identical JSON. The second call with
    `reuse=True` does not call `backend.detect` (counter).
  - `test_sheet_written_with_borders`: `qc/identity/<scene>-<char>.jpg` exists; the pixels of a failing shot's tile
    border are red (BGR 0, 0, 255 within 30).
- [ ] **Step 4: Run `python3 -m pytest tests/test_identitygate.py -q` and confirm the tests fail** (module missing).
- [ ] **Step 5: Implement `eav/identitygate.py`.**
  - `THRESHOLDS = {"face_score": 0.6, "nms": 0.3, "top_k": 20, "anchor_min_iou": 0.3, "ear_floor": 0.003,
    "ear_ratio_fail": 4.0, "torso_red_fail": 0.06, "gold_h": [14, 32], "gold_min_s": 110, "gold_min_v": 140,
    "red_h_lo": 8, "red_h_hi": 170, "red_min_s": 110, "red_min_v": 70, "hue_min_s": 60, "hue_bins": 12,
    "frontal_max_yaw": 0.15, "frames": [0.1, 0.5, 0.9], "min_frames": 2, "sheet_tile": 240}`.
  - The regions and verdict rules are exactly the spec's tables. Frame index = `round(f * (n - 1))`.
  - `cv2.setNumThreads(1)`.
  - Round every float to 4 decimals.
  - `OpenCVBackend` uses `cv2.FaceDetectorYN.create(path, "", (w, h), score, nms, top_k)` with `setInputSize` per
    image, `cv2.FaceRecognizerSF.create(path, "")`, `alignCrop` and `feature`.
  - The cache key is media sha256 + `CODE_SHA256` + model sha256s + thresholds.
- [ ] **Step 6: Run `tests/test_identitygate.py`. Expect PASS.**
- [ ] **Step 7: Write the failing wiring tests.**
  - `test_fetch_models_command_uses_models_file` (test_cli; the opener is monkeypatched): `fetch-models --dir D`
    exits 0, and no real network is used (`socket.socket` is patched to raise).
  - `test_film_shots_refuses_identity_fail_without_override` (test_film). The backend is injected through
    `identitygate.BACKEND_FACTORY`. The run exits 5, the message names `identity:f01s014-11:hem_mother` and
    `picks/gate-overrides.json`, and no cut is written.
  - `test_identity_override_with_sha_stands_only_for_that_media`: `{"reason": "...", "sha256": <shot media sha>}`
    lets `film` through. After the media changes (a new sha), it refuses again.
  - `test_qc_identity_gate_fails_on_fail_and_not_run` (test_qc). A fail puts `identity` in `failed`. Missing weights
    (the factory raises `ModelsMissing`) give `not_run["identity"]` and a failing `qc`. A review adds an
    `advisory_only` line containing the sheet path.
- [ ] **Step 8: Implement the wiring in `eav/cli.py`.**
  - Anchors are read from the world bible (`<root>/specs/world-bible.json`), `characters.<id>.anchor_file`.
  - Paths are repo-relative and resolved against the repo root.
  - The shot list comes from the approved shot plan's `bible_refs` joined with `_scene_face_media`.
- [ ] **Step 9: Run test_film, test_qc and test_cli. Expect PASS.**
- [ ] **Step 10: Write the failing calibration tests** (`tests/test_calibrate.py`).
  - `test_identity_labels_validate_sets`: an identity item needs `character`, `set`, `shot`, `anchor` {path, sha256,
    face_box} and `members` (each {shot, path, sha256, frames?}); a missing field raises `CalibrationRefused`.
  - `test_identity_review_on_labelled_pass_is_not_fp`: with the fake backend, a labelled pass predicted review gives
    `fp == 0` and `reviews == 1`.
  - `test_identity_record_pins_models_and_code`: `record("identity", ...)` writes `models` {yunet, sface sha256}
    and `code_sha256 == sha256(identitygate.py)`. `status()` turns false when either changes.
  - `test_identity_grid_never_accepts_a_miss`: a grid point that misses the labelled fail is refused even with zero
    false alarms.
- [ ] **Step 11: Extend `eav/calibrate.py`.**
  - `GRIDS["identity"] = {"ear_ratio_fail": [3.0, 4.0, 5.0], "torso_red_fail": [0.05, 0.06, 0.07]}`.
  - `run_item` judges an identity item by calling `judge_scene` on its set's `members` plus the anchor, and predicts
    that item's shot.
  - The record adds `"models"`.
  - Run the tests. Expect PASS.
- [ ] **Step 12: Add the labels and the anchor, then calibrate on the real evidence.** This is the operator's local
  run; it needs the weights.
  - Add six identity items to `scene14-labels.json`: set A has shot 11 **fail**, shot 7 pass and shot 10 pass; set B
    has shots 7, 10 and 11 pass. The character is `hem_mother`. The anchor is
    `production/audiovisual/bicharak/film/film-01/stills/f01s013-3.png`, sha256
    `3b68cb6573a778429225cbfe3b3291fa780ad09fefd95ef07016e27f10a0d0be`, `face_box` `[909, 87, 172, 210]`.
  - The members are:
    - shot 7: `production/audiovisual/bicharak/pilot/v5/root/stills/stills-f01s014-fix-r2/f01s014-7--c3.png`
      (`22cb2914140caee91781ec40eadc012d90b63916736bccca55214bf061ea00b5`);
    - shot 10: `production/audiovisual/bicharak/pilot/v5/root/film_clips/clips-f01s014-door-r3/clips/f01s014-13s.mp4`
      (`d32cb44fc93899b0403b9816c745d93f0f93831b8c3a1fdc3b69ea24e189639d`);
    - old shot 11: `production/audiovisual/bicharak/pilot/v5/root/touchup/touchup-f01s014-11-noteapot/f01s014-11--c1.png`
      (`b52ff85c0952066aba5890530c36662937146603c8aed4a2b93ace460b25cebe`);
    - new shot 11: `production/audiovisual/bicharak/pilot/v5/root/touchup/touchup-f01s014-11-onepot/f01s014-11--c1.png`
      (`d48655b04b8bd248a9fde9de080748dca90abba6fcbd733e76b446fd51a30fd9`).
  - The `record` text is the owner's 29 Nov finding quoted in the spec.
  - Add `anchor_file` (the same path, sha256 and box) to `hem_mother` in the title's `specs/world-bible.json`. Note:
    the bible's appearance line still says "red blouse" while the owner-accepted shots wear an ivory blouse with red
    trim; change that text only on the owner's word (see the hand-off).
  - Run `python3 -m eav.cli fetch-models`, then `python3 -m eav.cli calibrate --gate identity --labels
    ../references/calibration/scene14-labels.json`.
  - Expected: tp 1, fn 0, fp 0, with a record written. If it is refused, keep the defaults, report the numbers and
    write no record. Never loosen a threshold past the labelled fail.
- [ ] **Step 13: Update the docs.**
  - SKILL.md Models list: "YuNet (MIT) and SFace (Apache-2.0), CPU, the identity gate".
  - The minute anomaly review names `qc/identity/<scene>-<character>.jpg`. The "Identity is not measured" sentence
    becomes "earrings and blouse colour are measured; identity, age and marks are judged on the sheets".
  - `model-licences.md` gets both rows, with the URL, sha256 and licence file.
  - `film-recipe.md` gets the override key.
  - `.gitignore` gets `production/audiovisual/models/`.
- [ ] **Step 14: Run the full suite, mirror, run `tests/test_skill_files.py`, and commit.**
  ```bash
  git add .gitignore skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual
  git commit -m "eav: CPU character-consistency gate (YuNet/SFace + jewellery and costume colour), calibrated on scene 14" \
    -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" \
    -m "Claude-Session: https://claude.ai/code/session_018Zyit9apD5NEqK4Low8btd"
  ```
  The world-bible edit is a production file. Commit it by its explicit path in the same commit only if it is
  tracked; never commit media.

### Task 2: Score feedback loop for `cue`

**Files:**
- Modify: `skills/earnalism-audiovisual/software/eav/cue.py`.
  - `scene_mix` (:159) gains `steer` and writes the bed.
  - `music_bus` (:124) applies the stem offsets and silences.
  - `pick_stems` (:320) gains `exclude`.
  - New: `Steer`, `load_feedback`, `validate_feedback`, `steer_from`, `splice_keep`.
- Modify: `eav/cli.py`: `cmd_cue` (:4818) gains `--feedback`, and the cue parser (:5757).
- Modify: `references/film-recipe.md` (Score), SKILL.md (stage 5 row), `references/production-record.md` (event
  `cue/feedback_recorded`).
- Modify: repo `.gitignore` (add `production/audiovisual/*/film/*/audio/*.wav`).
- Test: `tests/test_cue.py`, `tests/test_cli.py`.

**Interfaces:**
- Produces:
  - `FEEDBACK_SCHEMA = "earnalism.audiovisual-cue-feedback.v1"`.
  - `validate_feedback(doc: dict, mix_json: dict, mix_sha: str, plan_sha: str, total_s: float) -> dict`, which
    raises `ValueError`.
  - `@dataclass Steer(stem_gain_db: dict[str, float], margin_db: float, silences: list[tuple[float, float]],
    keep: list[dict], exclude: list[str])`.
  - `steer_from(feedbacks: list[dict], lineage_keeps: list[dict]) -> Steer`.
  - `scene_mix(voice, cuts, peak_at, stems, ambience, foley, out, total, steer: Steer | None = None) -> dict`. The
    result adds `bed`, `bed_sha256` and `voice_sha256`.
  - `splice_keep(new_bed: np.ndarray, kept: list[tuple[int, int, np.ndarray]], xfade: int) -> np.ndarray`.
  - `pick_stems(stems_dir, tonic, roles=None, exclude=()) -> dict`.
  - CLI: `cue ... --feedback F.json` (records only, writes no mix).
- Task 3 consumes `cue` re-run with no extra flags (feedback is applied automatically) and the event
  `cue/feedback_recorded`.

- [ ] **Step 1: Write the failing tests** (`tests/test_cue.py`; synthetic tones and noise stems as in the existing
  cue tests).
  - `test_feedback_schema_reuses_audiobook_score_fields`: a valid document has keys `schema`, `candidate_sha256`,
    `base_plan_sha256`, `feedback`, `keep[].start_ms/end_ms` and `notes[].start_ms/end_ms/target/ask/text`.
    Removing `feedback` raises `ValueError` matching `feedback`.
  - `test_feedback_bound_to_current_mix`: a `candidate_sha256` different from the current mix wav raises, matching
    `not the current mix`.
  - `test_narration_target_refused`: `target: "voice"` raises, matching `never changes narration`.
  - `test_keep_overlapping_note_refused`, and `test_span_outside_scene_refused`.
  - `test_replace_stem_note_excludes_key_from_next_pick`: after a `replace_stem` on the picked solo, `pick_stems(...,
    exclude=[old])` picks a different solo. When the family has no other stem, it raises, matching `fix music job`.
  - `test_quieter_note_lowers_stem_2db_bounded_6`: one note gives −2.0; four notes give −6.0.
  - `test_music_quieter_moves_margin_within_16_18`: three `quieter` notes on `music` give `margin_db == 18.0`.
  - `test_no_music_note_zeroes_span_with_fades`: the bed's RMS over the span is −200 dB (exact zeros), and it is
    nonzero 400 ms outside.
  - `test_keep_span_bed_is_sample_identical_after_remix`: mix 1, then feedback with keep [2000, 5000] and
    `replace_stem` on the solo, then mix 2. `bed2[96000:240000] == bed1[96000:240000]` exactly, the samples
    outside differ, and `mix.json` `keep[0].bed_sha256 == bed1 sha`.
  - `test_keep_carries_through_a_second_remix`: a mix 3 with no new feedback keeps the same samples from bed 1.
  - `test_keep_refused_when_voice_changed`: replace the voice wav (a different sha) and remix. This raises, matching
    `narration changed`, and no mix is written.
  - `test_cue_never_writes_voice`: the voice file's sha256 is identical before and after `cue` with feedback, and
    `mix.json.voice_sha256` equals it.
  - `test_gates_still_enforced_after_splice`: a KEEP taken from a bed with margin 16.2 under a steer of 18 still
    measures inside 16–18. A forced violation (kept bed scaled +6 dB) raises, matching `voice over music`.
  - `test_cue_feedback_command_records_immutably` (test_cli): `cue --feedback F` writes
    `audio/feedback/<scene>-<sha12>.json` and the event `cue/feedback_recorded`. A second feedback on the same
    candidate is written as `-2`. Neither run writes a mix.
- [ ] **Step 2: Run `python3 -m pytest tests/test_cue.py tests/test_cli.py -q -k "feedback or keep or steer or
  exclude or narration or voice"`. Confirm the tests fail.**
- [ ] **Step 3: Implement it in `eav/cue.py`.**
  - The bed is `ducked + amb * (0.5 + 0.5 * g)`, before the master. It is written as a float32 WAV with ffmpeg
    `-c:a pcm_f32le` next to the mix as `<scene>.bed.<sha12>.wav`.
  - KEEP spans are copied from the kept bed after the margin scaling. The crossfade is 50 ms (2400 samples), a raised
    cosine, placed outside each span.
  - The mix.json fields are those of the spec.
  - The defaults with no feedback reproduce today's mix exactly: the existing tests stay green unchanged.
- [ ] **Step 4: Implement `--feedback` in `cmd_cue`.**
  - The lineage is read from mix.json `lineage`.
  - Every recorded feedback whose `candidate_sha256` is in the lineage applies.
  - Unapplied `other` notes and ambience/foley notes are printed as `Operator: ...` lines.
- [ ] **Step 5: Run `tests/test_cue.py`, `tests/test_cli.py` and the full suite. Expect PASS.**
- [ ] **Step 6: Update the docs.**
  - film-recipe Score gets a "Feedback and KEEP" paragraph with the schema and the steering table from the spec.
  - The SKILL.md stage 5 row adds `cue --feedback`.
  - `.gitignore` gets the audio wav line.
- [ ] **Step 7: Mirror, run `tests/test_skill_files.py`, and commit.**
  ```bash
  git add .gitignore skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual
  git commit -m "eav: cue feedback bound to the reviewed mix, KEEP spans kept sample-exact, notes steer pick and mix" \
    -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" \
    -m "Claude-Session: https://claude.ai/code/session_018Zyit9apD5NEqK4Low8btd"
  ```

### Task 3: Title coordinator `orchestrate` (and the owner's `review`)

**Files:**
- Create: `skills/earnalism-audiovisual/software/eav/orchestrate.py`.
- Modify: `eav/cli.py`.
  - `_scene_next` (:769) becomes a wrapper over the new `scene_state`, with its text unchanged.
  - New commands `orchestrate` and `review`.
  - `_scene_route` (:851) reads the `review` events.
- Modify: `eav/colab_jobs.py`: extract `gpu_manifest(kind, compute, rates) -> dict` from `build_job` (:1541), with
  the build manifest unchanged.
- Modify: `eav/modal_route.py`: `usd_forecast_of(kind, compute, rates) -> float` (it uses `gpu_manifest`).
- Modify: SKILL.md (commands; the stage order mentions `orchestrate`), `references/new-title-runbook.md`
  (an "Autonomous run" section), `references/production-record.md` (the `orchestrate/*` and `review/*` events).
- Modify: repo `.gitignore` (add `production/audiovisual/*/.orchestrate.lock`).
- Test: `tests/test_orchestrate.py` (new), `tests/test_cli.py`, `tests/test_colab_jobs.py`.

**Interfaces:**
- Consumes: `budget.modal_month_cap(rates)` and `Ledger.mark_modal(..., cap=)` (Task 0); the `qc` gate `identity`
  (Task 1); `cue` feedback auto-apply (Task 2); `budget.Ledger.spent(..., colab_only=True)`, `title_cap`, and
  `modal_route.MODAL_KINDS` (existing).
- Produces:
  - `cli.scene_state(rec, root, i, sid) -> tuple[str, str]`, with the state names of the spec's table.
  - `orchestrate.ALLOWED = ("scene-timing", "plan-shots", "job", "modal-run", "cue", "film", "qc")`.
  - `@dataclass Step(scene: str | None, state: str, waiting_on: str, text: str, argv: list[str] | None,
    job_id: str | None)`.
  - `scan(root: Path, config: dict) -> list[Step]` (pure).
  - `choose_route(kind, compute, rates, ledger, env, month) -> tuple[str, str]`.
  - `run(root, config, parallel, runner=subprocess_runner, now=utcnow) -> dict`, which returns
    `{"ran": [...], "waiting": [...], "cap": bool}`.
  - `write_colab_prompt(ledger_dir, slug, jobs, day) -> Path`.
  - `write_summary(root, steps, caps, day) -> Path`.
  - CLI: `orchestrate --root R [--run] [--parallel N] [--config F]`, and
    `review --root R --film N --scene S --verdict accept|changes --by owner --notes "..."`.

- [ ] **Step 1: Write the failing state tests** (`tests/test_orchestrate.py`, roots built with the existing test_cli
  helpers).
  - `test_scene_next_text_unchanged`: for each fixture stage, `_scene_next` equals `scene_state(...)[1]`.
  - `test_states_follow_the_flow`: fixtures yield in order `timing`, `paper_edit`, `plan_review`, `stills_build`
    (operator when `specs/<sid>.stills.json` is absent), `stills_run`, `stills_pick` (owner), `clips_build`, `cue`,
    `scene_film`, `qc`, `owner_review` (owner), and after `review --verdict accept`, `accepted`.
  - `test_review_binds_film_sha`: `review` records `review/scene_reviewed` with the scene film's sha256. After
    re-filming, the state is `owner_review` again.
  - `test_changes_verdict_routes_to_operator`: `--verdict changes` gives `owner_changes`, with the notes in its text.
  - `test_title_rights_gate`: once every scene is accepted, the title step is `bundle` (operator) and then, with the
    evidence draft present, `rights_clearance` (owner).
- [ ] **Step 2: Write the failing gate and allowlist tests.**
  - `test_run_never_calls_a_gate_command`: run `run()` over a fixture with each owner state. The fake runner's argv
    list contains no `pick`, `review`, `--approve`, `--accept`, `--override-fail`, `close`, `supersede`,
    `bundle-audio`, `exchange-stage` or `import`.
  - `test_runner_refuses_non_allowlisted_command`: `orchestrate._call(["pick", ...])` raises `ValueError` before any
    process is started.
  - `test_plan_shots_without_approve_only`: the plan_review step's argv contains `plan-shots` and not `--approve`.
- [ ] **Step 3: Write the failing route and cap tests.**
  - `test_route_modal_when_configured_and_under_cap`: with env URL and KEY set, cap 42.5, spent 10.0 and a forecast
    of 5.0, the route is `("modal", ...)`.
  - `test_route_colab_when_unconfigured_or_over_cap`: no env gives colab `Modal not configured`; spent 40 with a
    forecast of 3 gives colab `Modal month cap US$42.50`; a missing `modal_month_cap_usd` gives colab with the reason;
    an unreadable bills file gives colab.
  - `test_usd_forecast_of_matches_built_job`: `modal_route.usd_forecast_of(kind, compute, rates)` equals
    `usd_forecast(build-manifest.json)` of the job `job --via modal` builds from the same spec.
  - `test_job_exit_3_becomes_cap_state`: the fake runner returns 3 for `job`. The scene state is `cap`, waiting on the
    owner, the run returns `cap: True`, and orchestrate exits 3.
  - `test_used_job_id_is_held_never_rN`: `stills-f01s014` is already on the ledger. The state is `held`, no argv
    contains `-r`, and the text says `a fix id needs the owner`.
  - `test_two_titles_share_ledger_under_cap`: two roots on one ledger, run in two threads with the real `mark_modal`
    through a fake `modal-run` that calls it. Each forecast is 30.0 against cap 42.5. Exactly one is marked. The
    other title's summary lists it under `cap`. The ledger is valid JSON and the sum of marked forecasts is ≤ 42.5.
- [ ] **Step 4: Write the failing parallel, journal and output tests.**
  - `test_parallel_limit`: with five pending Modal jobs and `--parallel 2`, the fake runner's peak concurrent
    `modal-run` count is 2. `parallel` outside 1–4 exits 2.
  - `test_second_orchestrator_on_same_root_refused`: holding `.orchestrate.lock` makes a second `orchestrate --run`
    exit 2 with the message `another orchestrate holds`.
  - `test_interrupted_step_is_rerun_once_with_same_argv`: the record has `step_started` (modal-run X) without
    `step_finished`. The next run's first argv equals it, it appears once, and no `job` argv for X follows.
  - `test_journal_events`: a run writes `run_started`, a `step_started`/`step_finished` pair per argv with its exit
    code, and `run_finished`.
  - `test_colab_batch_prompt_one_file_per_day`: two titles each write their own `## <slug>` section into
    `codex-prompts/owner-colab-batch-2026-11-29.md`. A rerun replaces only that title's section. The file contains
    `RUN = True` and each job id, and does not contain `exchange.json` contents, `X-Amz-`, `Signature=` or `https://`
    other than colab.research.google.com.
  - `test_daily_summary_lists_owner_waits_and_caps`: `orchestrate/summary-2026-11-29.md` has at most 30 lines and
    contains `Waiting on the owner`, the stills contact sheet path, the scene film path, `Colab CU this month: x of
    100`, `title CU: y of <cap>` and `Modal US$: z of 42.50`.
  - `test_status_mode_runs_nothing`: `orchestrate --root R` (no `--run`) makes zero runner calls, prints one line per
    scene and writes the summary.
- [ ] **Step 5: Run `python3 -m pytest tests/test_orchestrate.py -q` and confirm the tests fail.**
- [ ] **Step 6: Implement `gpu_manifest` and `usd_forecast_of`.**
  - `build_job` calls `gpu_manifest`, so the build manifest stays byte-identical. Pin this with
    `test_build_manifest_unchanged_by_gpu_manifest_extraction` in `tests/test_colab_jobs.py` against a saved fixture
    manifest.
  - Run `tests/test_colab_jobs.py` and `tests/test_modal_route.py`. Expect PASS.
- [ ] **Step 7: Implement `scene_state`, `review` and `eav/orchestrate.py`** as specified.
  - Subprocesses run `python3 -m eav.cli <argv>` with `cwd` set to the software directory.
  - The orchestrate lock is `fcntl.flock(LOCK_EX | LOCK_NB)`.
  - The prompt file lock is an flock on `<file>.lock`.
  - The day is the UTC date of `now()`.
  - The Colab prompt's per-job runtime comes from the build manifest's `gpu.preferred` and `gpu.fallback`.
- [ ] **Step 8: Run `tests/test_orchestrate.py`, `tests/test_cli.py` and the full suite. Expect PASS.**
- [ ] **Step 9: Update the docs.**
  - The runbook gets an "Autonomous run" section: `orchestrate.json`, the spec file conventions, status and run, the
    summary and prompt paths, and the gates it stops at.
  - SKILL.md: the commands list adds `orchestrate`, `review` and `fetch-models`, and adds the red flag "The
    orchestrator stopped at a pick; I'll pick for the owner to keep it moving." (it is the owner's gate).
  - `production-record.md` documents the events.
  - `.gitignore` gets the lock line.
- [ ] **Step 10: Mirror, run `tests/test_skill_files.py`, and commit.**
  ```bash
  git add .gitignore skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual
  git commit -m "eav: orchestrate a title (resumable, Modal-or-Colab routing within every cap, stops at owner gates) and record scene reviews" \
    -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" \
    -m "Claude-Session: https://claude.ai/code/session_018Zyit9apD5NEqK4Low8btd"
  ```

## Self-review (done while writing)

- **Spec coverage.**
  - Task 0 covers D1.
  - Task 1 covers D2–D4: the models, the anchor, the measures, the verdict, the outputs, `qc`, the `film` refusal
    and override, and calibration.
  - Task 2 covers D5: the schema reuse, steering, KEEP and the invariants.
  - Task 3 covers D6 and D7: the states, routing, caps, parallelism, locks, the journal, the summary, the Colab
    prompt, multiple titles and `review`.
- **Type consistency.** `mark_modal(..., cap=)`, `modal_month_cap`, `scene_state`, `Steer` and `usd_forecast_of`
  are named identically everywhere they are used.
- **Review Focus.** Each of its five lines has its test in the task that owns the code.
