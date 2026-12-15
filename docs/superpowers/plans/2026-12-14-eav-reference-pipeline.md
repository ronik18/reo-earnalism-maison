# eav reference pipeline (reference-v1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the `reference-v1` pipeline: model policy, Qwen-Image reference sheets and plates, composed shot stills, a bounded check-and-fix line, durable learning, reference-v1 shot rules, a bounded hosted-motion share and spend preflight. It is piloted on a new The Selfish Giant title root.

**Architecture:** There are three parallel code lanes, and each owns a disjoint set of files.
- L1: pictures and spend.
- L2: checking and learning.
- L3: motion and scheduling.

Each lane adds one CLI module (`eav/cli_refpipe.py`, `eav/cli_checkloop.py` or `eav/cli_motion.py`). The module exposes `register(add, commands)`, which the existing `LANE_MODULES` hook in `eav/cli.py` already calls. Lanes never edit `eav/cli.py`, `eav/stillreview.py`, workflows or docs. Root wires the cross-lane hooks in Task R, writes the docs (L4) and commits.

**Tech Stack:**
- Python 3 with stdlib argparse/json and pytest.
- Pillow and numpy, both already used by the gates.
- ffmpeg, already used.
- The diffusers `QwenImagePipeline` in the GPU cell template.
- Optional pytesseract. Where it is absent, the OCR detector reports `unreviewed`.

**Spec:** `docs/superpowers/specs/2026-12-14-eav-reference-pipeline-design.md` (owner-approved 14 Dec 2026). Every implementer reads it.

All paths below are relative to `skills/earnalism-audiovisual/` unless they start with `production/` or `docs/`. Run tests from `skills/earnalism-audiovisual/software` with `python3 -m pytest tests/<file> -q`.

## Global Constraints

- Policy value is exactly `"pipeline": "reference-v1"`, read from the title's `record.json` (key `pipeline`). A record without the key is the legacy pipeline (unchanged behaviour). `init` writes `reference-v1` for new titles (Task R).
- Allowed models: plates and sheets `Qwen/Qwen-Image`; shot stills and fixes `Qwen/Qwen-Image-Edit-2511`; motion `kling-4`, `veo-3.1-lite`, `seedance-2.5` (image-to-video only), plus the glide. A reference-v1 title refuses FLUX.1-schnell stills jobs and Wan `film_clips` jobs with a Stop message that contains the words `reference-v1` and `references/model-policy.json`.
- Candidates are 3 per sheet, plate and shot. `MAX_EDIT_REFS` stays 2. More than 2 characters needs two passes. Batches hold 40 to 60 shots.
- The check line allows at most 2 fix rounds per shot (`MAX_FIX_ROUNDS = 2`) and then falls back. A detector that cannot run returns `"unreviewed"`, never `"pass"`. An item is clean only with no high and no medium defect.
- Reference-v1 shot rules allow at most 3 faces and at most 2 animals. They allow no lettering, no pointed weapon, no wound and no blood. Hands rest or stay out of frame. Hosted motion shots are at most 1 in 10 per film (`count * 10 <= shots`), and each names a role allowed for its tool.
- Defect kinds (exact ids): `hands, fingers, limbs, legs, gesture, extra_figure, floating_part, identity, costume, hair_edge, face_in_object, lettering, blood_violence, edge_tear, ghosting, pronunciation, pacing, audio`.
- A learned shotlint rule is advice (code ends `?`) at 1 hit and hard (no `?`) from 2 hits. A defect kind seen twice with no gate is "owed" and holds film-score below 80.
- Never lower a gate, never add or use an `--accept*` path, and never hide AI labels. No network, no spend and no provider mutation in tests.
- Every new JSON file has a `"schema": "eav.<name>/1"` key and validates with `python3 -m json.tool`. Append-only files (`learning/defects.jsonl`) are never rewritten.
- Lanes do not commit. Each lane leaves its changes in its worktree and reports. Root merges and commits with the session trailers.

## Review Focus

1. **A legacy title (no `pipeline` key) must behave exactly as before.** Thakurda is mid-delivery. Every policy and lint change needs a test in which a record without the key builds and lints unchanged (Tasks 1, 7, 10).
2. **A composed shot must keep sha256 binding.** A plate or anchor that changed after freezing must refuse the build, as edit sources do today (Task 3, `test_compose_refuses_a_plate_changed_since_freeze`).
3. **A missing detector dependency (no pytesseract, no face model) must not read as clean.** `candidate_clean` returns False with reason `unreviewed:<detector>` (Task 8).
4. **A balance check that cannot reach a provider must not pass.** `spendcheck` reports `unread`, and `--require` turns that into a stop (Task 4).
5. **Shot text in Bengali or with mixed case must still trip the rules.** Matching is lower-cased word matching on the English `subject`, which is the only language shot subjects use. A test feeds `"Two Horses pull the carriage"` (Task 7).

---

## Lane L1: pictures and spend

Owns:
- `references/model-policy.json`;
- `software/eav/refpolicy.py`, `refsheets.py`, `spendcheck.py`, `cli_refpipe.py`;
- `software/eav/colab_jobs.py`, `modal_run.py`, `runpod_run.py`, `importer.py`;
- `software/eav/templates/sheets_cell.py.txt`;
- `references/rates.json`;
- their tests.

### Task 1: Model policy

**Files:**
- Create: `references/model-policy.json`, `software/eav/refpolicy.py`, `software/tests/test_refpolicy.py`
- Modify: `software/eav/colab_jobs.py` (call `refpolicy.check_job` at the start of `_plan`)

**Interfaces:**
- Produces: `refpolicy.PIPELINE = "reference-v1"`; `refpolicy.pipeline_of(root) -> str | None` (reads `record.json`); `refpolicy.load_policy() -> dict`; `refpolicy.allowed(role: str) -> tuple[str, ...]` with roles `"sheets"`, `"edit"`, `"motion"`; `refpolicy.check_job(root, kind: str, spec: dict) -> None`, which raises `refpolicy.PolicyStop(ValueError)`.
- The model-policy.json shape is `{"schema":"eav.model-policy/1","pipeline":"reference-v1","roles":{"sheets":["Qwen/Qwen-Image"],"edit":["Qwen/Qwen-Image-Edit-2511"],"motion":["kling-4","veo-3.1-lite","seedance-2.5"],"glide":["camera"]},"refused_kinds":{"stills":"FLUX.1-schnell stills","film_clips":"Wan clips"}}`.

- [ ] **Step 1: Write the failing tests.**
  - `test_legacy_title_has_no_pipeline`: a record without the key gives `pipeline_of` → None, and `check_job(root, "stills", {})` returns None.
  - `test_reference_title_refuses_flux_stills_and_wan_clips`: both kinds raise PolicyStop, and the message contains `reference-v1` and `references/model-policy.json`.
  - `test_reference_title_allows_edit_and_sheets`.
  - `test_policy_file_roles_match_spec`: asserts the exact model lists above.
- [ ] **Step 2: Run the tests and see them fail.** Run `python3 -m pytest tests/test_refpolicy.py -q`; expect a ModuleNotFoundError.
- [ ] **Step 3: Implement `refpolicy.py` and the policy file, and call `check_job` first thing in `colab_jobs._plan`.** Read the record via the existing `record.json` path helpers in colab_jobs. Verify yourself how `_plan` receives the record or root. If it has no root, check the record dict's `pipeline` key instead and say so in your report.
- [ ] **Step 4: Run the tests and see them pass.** Then run `tests/test_colab_jobs.py tests/test_edit.py -q`. Expect the same pass/fail counts as before your change: record the baseline first.

### Task 2: `sheets` GPU job kind (Qwen-Image text-to-image)

**Files:**
- Create: `software/eav/templates/sheets_cell.py.txt`, `software/tests/test_sheets_job.py`
- Modify:
  - `colab_jobs.py`: `KINDS`, `IMAGE_KINDS`, deps map, `_plan`, `derive_compute`, `job_items`;
  - `modal_run.py`: add `sheets` to `BUILD_GPU_KINDS`;
  - `runpod_run.py`: `KIND_CLASSES["sheets"] = ("A100-80GB", "H100-80GB")`, `DISK_GB["sheets"] = 150`;
  - `references/rates.json`: a `"sheets"` entry copied from `"edit"` with `"basis": "unmeasured; edit rate as forecast (14 Dec 2026)"`;
  - `importer.py`, if needed so that an imported sheets job's images are recorded like stills.

**Interfaces:**
- The spec is `{"target": "refs", "min_vram_gib": 70, "items": [{"key": "anchor-<name>-<state>" | "plate-<location>-<tod>", "prompt": str, "negative": str, "seed": int, "candidates": 3, "width": 1328, "height": 1328}]}`.
- Outputs are `<key>--c<N>.png`.
- The model is `Qwen/Qwen-Image` with its licence `apache-2.0`.
- Produces: `colab_jobs.SHEETS_REPO = "Qwen/Qwen-Image"`; `"sheets" in colab_jobs.IMAGE_KINDS`, so an edit can read sheets outputs as refs.

- [ ] **Step 1: Write the failing tests.**
  - `test_sheets_spec_builds_a_job_with_three_candidates_per_item`.
  - `test_sheets_key_must_be_anchor_or_plate`: a key `f01s001-1` raises.
  - `test_sheets_refuses_another_model`.
  - `test_runpod_routes_sheets_to_80gb`: `runpod_run.gpu_classes("sheets", build)` starts with `A100-80GB`.
  - `test_sheets_outputs_are_edit_ref_sources`: a sheets job imported in a fixture record can be named in an edit item's `refs`.
- [ ] **Step 2: Run the tests and see them fail.**
- [ ] **Step 3: Implement.** Model the cell template on `edit_cell.py.txt` (same clock, heartbeat and resume helpers). Use `diffusers.QwenImagePipeline.from_pretrained(SHEETS_REPO, torch_dtype=torch.bfloat16)`, `true_cfg_scale=4.0` and 50 steps. A plate's prompt always ends with the fixed clause `"No people, no animals, no lettering."` Add it in the builder, not the template. Follow how `edit` threads through each map you touch, and grep for every `"edit"` literal in the four files before you finish.
- [ ] **Step 4: Run the tests and see them pass.** Re-run `test_runpod.py test_modal_run*.py test_colab_jobs.py -q` and match the baseline.

### Task 3: Freezing references and composing shot edits

**Files:**
- Create: `software/eav/refsheets.py`, `software/tests/test_refsheets.py`
- Modify: `colab_jobs._edit_items`. For a reference-v1 record only, an item may name `"source": {"ref": "<plate name>"}`, resolved through `refs/refs.json` with a sha256 check. Its key is checked against the title's shot plan instead of imported stills. Legacy items are unchanged.

**Interfaces:**
- Produces:
  - `refsheets.freeze(root, picks: dict[str, dict]) -> Path`. `picks` maps a name such as `anchor-kailas-day` or `plate-lane-dusk` to `{"job", "file"}`. It writes `refs/refs.json` as `{"schema":"eav.refs/1","anchors":{name:{job,file,sha256}},"plates":{...}}`. It refuses a name that is neither an anchor nor a plate, and refuses to overwrite a frozen name unless the new pick is passed with `replace=True`.
  - `refsheets.load(root) -> dict`.
  - `refsheets.compose(root, shots: list[dict], guards: dict | None = None, candidates: int = 3) -> dict`. The return is `{"pass1": edit_spec, "pass2": [pending items]}`. A shot dict carries `key`, `subject`, `framing`, `location`, `tod` and `cast: [names]`.
    - 0 cast: the instruction is a reframe of the plate.
    - 1 or 2 cast: refs are those anchors, in cast order.
    - 3 or more: pass 1 uses the first 2 anchors. Pass 2 holds `{"key", "after": key, "ref": anchor of cast[2], "instruction"}`, which builds once pass 1's pick exists.
    - `guards` is `{"positive": str, "negative": str}` from Lane L2. Append the positive to the instruction and merge the negative.
  - `refsheets.batches(items: list, lo: int = 40, hi: int = 60) -> list[list]`. It splits by scene, never inside a scene, and the last batch may be smaller.
  - The `eav/cli_refpipe.py` commands are `refpipe-sheets-spec`, `refpipe-freeze`, `refpipe-compose` and `refpipe-batches`, all taking `--root`.
- [ ] **Step 1: Write the failing tests.**
  - `test_freeze_records_sha_and_refuses_overwrite`.
  - `test_compose_one_and_two_cast_use_anchors_as_refs`.
  - `test_compose_three_cast_makes_a_second_pass`.
  - `test_compose_no_cast_is_a_plate_reframe`.
  - `test_compose_refuses_a_plate_changed_since_freeze`.
  - `test_guards_are_appended`.
  - `test_batches_never_split_a_scene`.
  - `test_legacy_edit_items_unchanged`: an existing edit spec fixture builds byte-identically.
  - `test_cli_refpipe_registers_commands`: call `_parser()` and parse `refpipe-compose --root x`.
- [ ] **Step 2: Run the tests and see them fail.**
- [ ] **Step 3: Implement.** The importer and pick must accept an edit output whose key has no earlier stills job. Verify this yourself with a fixture import. If it needs changes outside `importer.py` or `colab_jobs.py`, STOP and report which function refuses, rather than editing another file.
- [ ] **Step 4: Run the tests and see them pass,** plus `test_edit.py test_importer.py test_adopt.py -q` against the baseline.

### Task 4: `preflight-spend`

**Files:**
- Create: `software/eav/spendcheck.py`, `software/tests/test_spendcheck.py`
- Modify: `cli_refpipe.py` (command `preflight-spend`)

**Interfaces:**
- Produces: `spendcheck.check(need: dict, fetchers: dict) -> dict`.
  - `need` is `{"runpod_usd": float, "elevenlabs_credits": int, "vidiq_credits": int}`.
  - `fetchers` maps each provider to a callable that returns a number or raises.
  - The result is `{"ok": bool, "providers": {name: {"status": "ok"|"low"|"unread", "have": x, "need": y}}, "problems": [str]}`.
- `ok` is False on any `low`, and on `unread` for a provider listed in `require`.
- The real fetchers are:
  - RunPod: GraphQL `POST https://api.runpod.io/graphql` with `{ myself { clientBalance } }` and the key from env `RUNPOD_API_KEY`.
  - ElevenLabs: `GET https://api.elevenlabs.io/v1/user/subscription`, have = `character_limit - character_count`.
  - vidIQ: a number passed with `--vidiq-credits`, because vidIQ is reachable only through MCP.
- CLI: `preflight-spend --root R --runpod-usd X --elevenlabs-credits N --vidiq-credits N [--require runpod,elevenlabs]`, with exit 0 when ok and 1 otherwise.
- [ ] **Step 1: Write the failing tests** with injected fake fetchers only (no network).
  - `test_low_balance_stops_with_the_shortfall`: the message names the provider, the have and the need.
  - `test_unread_required_provider_stops`.
  - `test_unread_optional_provider_warns`.
  - `test_all_ok`.
- [ ] **Step 2: Run the tests and see them fail.**
- [ ] **Step 3: Implement.** Use urllib with a 20 s timeout. Never print a key.
- [ ] **Step 4: Run the tests and see them pass.**

---

## Lane L2: checking and learning

Owns:
- `references/defect-kinds.json`, `references/fix-recipes.json`, `references/spoken-forms-bn.json`, `references/spoken-forms-en.json`;
- `software/eav/defects.py`, `learnrules.py`, `checkline.py`, `shotlint.py`, `spoken.py`, `cli_checkloop.py`;
- their tests.

### Task 5: Defect taxonomy and ledger

**Files:**
- Create: `references/defect-kinds.json`, `software/eav/defects.py`, `software/tests/test_defects.py`

**Interfaces:**
- The defect-kinds.json shape is `{"schema":"eav.defect-kinds/1","kinds":{"hands":{"aliases":["hand","palm"],"gate":"handgate"},...}}`, holding the 18 ids in Global Constraints. `gate` names the existing gate that catches the kind, or is null.
- Produces:
  - `defects.KINDS: tuple`.
  - `defects.normalize(text: str) -> str | None`: alias match, lower-cased, whole word. `stillreview.HIGH_KINDS` names such as `anatomy` and `text` map to `limbs` and `lettering`.
  - `defects.features(shot: dict) -> dict`, returning `{"framing", "cast_count", "action_words": [..], "hands_visible": bool}`.
  - `defects.append(root, row: dict) -> bool`. It appends to `<root>/learning/defects.jsonl`. The row needs `kind, key, source ("review"|"owner"|"gate"), at, features`. An exact duplicate returns False.
  - `defects.read(root) -> list`.
  - `defects.owed(root, registry: dict) -> list[str]`: kinds with ≥2 rows whose kind has no gate and no `lessons-registry` entry with `"defect_kind": kind`.
- [ ] **Step 1: Write the failing tests.**
  - `test_all_18_kinds_present`.
  - `test_aliases_and_stillreview_kinds_normalize`.
  - `test_append_is_append_only_and_dedupes`: the file's earlier bytes are unchanged.
  - `test_owed_needs_two_hits_and_no_gate`.
  - `test_unknown_kind_refused`.
- [ ] **Step 2: Run the tests and see them fail.**
- [ ] **Step 3: Implement.** Follow `learn_ledger._append` for the append and fsync pattern.
- [ ] **Step 4: Run the tests and see them pass.**

### Task 6: `learn` — durable rules from defects

**Files:**
- Create: `software/eav/learnrules.py`, `software/tests/test_learnrules.py`
- Modify: `cli_checkloop.py` (command `learn --root R [--global-root DIR]` writes `<root>/learning/rules.json`)

**Interfaces:**
- Produces: `learnrules.derive(rows: list) -> dict`, returning `{"schema":"eav.learned-rules/1","guards":{kind:{"positive":str,"negative":str}},"lint":[{"kind","words":[..],"hits":int,"level":"advice"|"hard"}],"review_lines":[str],"calibrate":[{"gate","proposal"}],"registry":[{"id":null,"title","defect_kind","gate"}]}`.
  - Guard text comes from a fixed table per kind. Examples:
    - hands: positive "each hand has five fingers and joins its arm at the wrist", negative "extra fingers, fused fingers, missing hand".
    - face_in_object: "no faces or figures on coins, windows or fabric".
    - blood_violence: negative "blood, red stain, wound".
  - Lint words come from the rows' `features.action_words`.
  - `level` is `hard` when hits ≥ 2.
  - A calibrate proposal may only tighten a threshold, never loosen one.
- Produces: `learnrules.guards_for(rules: dict, kinds: list | None = None) -> {"positive": str, "negative": str}`. This is the shape `refsheets.compose` takes.
- Produces: `learnrules.write(root, rules) -> Path`.
- [ ] **Step 1: Write the failing tests.**
  - `test_one_hit_is_advice_two_hits_hard`.
  - `test_guards_for_hands_and_blood`.
  - `test_calibrate_never_loosens`: a row asking to lower a threshold yields no proposal.
  - `test_global_and_title_rows_merge`.
  - `test_learn_cli_writes_rules_json`.
- [ ] **Step 2: Run the tests and see them fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the tests and see them pass.**

### Task 7: Reference-v1 shot rules in shotlint

**Files:**
- Modify: `software/eav/shotlint.py`
- Test: `software/tests/test_shotlint_reference.py`

**Interfaces:**
- Produces: `shotlint.lint(sp, names=(), pipeline=None, learned=())`. Its signature is backward compatible, and it emits extra codes only when `pipeline == "reference-v1"`:
  - `R1?`: hands named in action without "close" framing.
  - `R2`: more than 3 faces (count people words and numerals in the subject, plus `len(bible_refs)`).
  - `R3`: an animal group larger than 2 ("two horses" passes; "three horses", "flock" and "herd" fail).
  - `R4`: lettering, a weapon pointed, a wound, blood, or a blood-coloured stain on a body or floor ("red stain", "dark damp patch").
  - `R5?`: a horse and carriage without "side view" and a stated horse count.
  - `L<n>` / `L<n>?` for each `learned` rule (the `lint` list from Task 6), matched by its words. `level` hard means no `?`.
- [ ] **Step 1: Write the failing tests.**
  - `test_legacy_lint_output_unchanged`: same output as before for a fixture plan with `pipeline=None`.
  - `test_r2_four_faces_hard`.
  - `test_r3_case_insensitive_animals` ("Two Horses pull the carriage" passes R3 but trips R5?).
  - `test_r4_dark_damp_patch_on_floor`.
  - `test_learned_rule_hard_after_two_hits`.
- [ ] **Step 2: Run the tests and see them fail.**
- [ ] **Step 3: Implement.** Use separate word lists at the top of the module, beside the existing `LETTERED` and `CROWDS`. Do not change any existing code's behaviour.
- [ ] **Step 4: Run the tests and see them pass,** plus `tests/test_shotlint*.py -q` against the baseline.

### Task 8: Detectors, clean verdict and fix recipes

**Files:**
- Create: `references/fix-recipes.json`, `software/eav/checkline.py`, `software/tests/test_checkline.py`
- Modify: `cli_checkloop.py` (commands `check-candidates --root R --job J` and `fix-next --root R --key K --kind KIND`)

**Interfaces:**
- The fix-recipes.json shape is `{"schema":"eav.fix-recipes/1","max_rounds":2,"recipes":{"hands":["remove_or_hide_edit","recompose_from_anchors","reframe_crop","swap_shot"],"fingers":same,"limbs":same,"extra_figure":same,"identity":["recompose_anchor_first"],"lettering":["local_touchup"],"blood_violence":["recolour_or_remove","recompose_from_anchors"],"edge_tear":["camera_flat"]},"fallback":"swap_shot"}`.
- Produces: `checkline.DETECTORS = ("hands", "faces", "identity", "extra_figure", "lettering", "edges", "blood_red", "black_bands")`.
- Produces: `checkline.run(image: Path, shot: dict, anchors: list[Path] = ()) -> dict[str, {"verdict": "pass"|"fail"|"unreviewed", "detail": str}]`.
  - Hands and faces read the existing `.gate.json` beside the image; a missing file gives `unreviewed`.
  - Identity reuses `identitygate`, and edges reuses `edgegate`.
  - Lettering uses pytesseract when it imports (fail when it finds ≥3 alphabetic characters), and `unreviewed` otherwise.
  - `blood_red` fails on an HSV region with hue ≤10 or ≥170, S ≥ 0.5, V in 0.15 to 0.7, covering ≥0.4% of the frame as one connected blob.
  - `black_bands` fails on a uniform row or column band ≥2% at any edge with luma ≤ 16.
- Produces: `checkline.clean(detections: dict, review_defects: list) -> tuple[bool, list[str]]`. It is False on any detector `fail` or `unreviewed` (reason `unreviewed:<name>`), and on any review defect of severity high or medium.
- Produces: `checkline.next_fix(kind: str, round_no: int) -> str`. It returns the recipe action for rounds 1 and 2 and `fallback` after that. An unknown kind gives `fallback`.
- [ ] **Step 1: Write the failing tests.** Use synthetic numpy images saved to tmp.
  - `test_missing_gate_file_is_unreviewed_not_pass`.
  - `test_no_tesseract_is_unreviewed` (monkeypatch the import to fail).
  - `test_blood_red_blob_fails_and_saffron_passes`: a saffron cloth patch (hue about 25) passes.
  - `test_black_band_detected`.
  - `test_clean_requires_no_high_or_medium`.
  - `test_next_fix_two_rounds_then_fallback`.
- [ ] **Step 2: Run the tests and see them fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the tests and see them pass.**

### Task 9: Global spoken forms (pronunciation learning)

**Files:**
- Create: `references/spoken-forms-bn.json`, `references/spoken-forms-en.json`, `software/tests/test_spoken_global.py`
- Modify: `software/eav/spoken.py`

**Interfaces:**
- The global file shape is `{"schema":"eav.spoken-forms-global/1","lang":"bn","forms":[{"book":str,"spoken":str,"source":str,"date":"YYYY-MM-DD"}]}`.
- Seed bn with the owner-corrected Thakurda forms already in `production/audiovisual/thakurda/specs/spoken-forms.json`, where `source` says the owner corrected it. Copy only rows whose take the owner approved, as the narration-approval file records. If you cannot tell, leave the list empty and say so.
- Produces:
  - `spoken.GLOBAL_SCHEMA`.
  - `spoken.load_global(lang) -> list`.
  - `spoken.with_global(forms: list, lang: str) -> list`: title forms win and globals fill in the rest.
  - `spoken.scan(script: str, lang: str) -> list[str]`: book words in the script that have a global form.
  - `spoken.promote(lang, book, spoken, source) -> bool`: appends once and refuses a conflicting spoken form for the same book.
- [ ] **Step 1: Write the failing tests.**
  - `test_global_fills_missing_title_form`.
  - `test_title_form_wins`.
  - `test_scan_finds_bengali_words_with_word_boundaries` (uses `_LETTER`).
  - `test_promote_refuses_conflict`.
  - `test_existing_spoken_tests_unchanged`.
- [ ] **Step 2: Run the tests and see them fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the tests and see them pass,** plus `tests/test_spoken*.py tests/test_eleven*.py -q` against the baseline.

---

## Lane L3: motion and scheduling

Owns:
- `references/tool-routing.json`;
- `software/eav/motionplan.py`, `motionsample.py`, `schedule.py`, `cli_motion.py`, `hosted.py`;
- their tests.

### Task 10: Hosted roles and the 1-in-10 cap

**Files:**
- Create: `software/eav/motionplan.py`, `software/tests/test_motionplan.py`
- Modify:
  - `references/tool-routing.json`: add `"roles": {"kling-4": ["hands_prop", "two_character"], "veo-3.1-lite": ["acting_face"], "seedance-2.5": ["environment_wide"]}` and `"reference_v1": {"max_motion_share": 0.1, "tools": ["kling-4", "veo-3.1-lite", "seedance-2.5"]}`;
  - `software/eav/hosted.py`: before building a hosted clip request for a reference-v1 title, call `motionplan.check_request`.

**Interfaces:**
- Produces: `motionplan.check(shots: list[dict], routing: dict) -> list[tuple[str, str]]`. Each shot dict has `n` and optional `motion_tool` and `motion_role`.
  - `M1`: motion count × 10 > shot count.
  - `M2`: a tool outside `reference_v1.tools`.
  - `M3`: a role not in `roles[tool]`.
  - `M4`: a hosted shot with no start still (`start_still` missing), because text-to-video is refused.
- Produces: `motionplan.check_request(root, request: dict) -> None`, which raises ValueError on the same rules for one request against the title's shot plan. It does nothing for a legacy title (use `record.json` key `pipeline`; do not import L1's refpolicy).
- [ ] **Step 1: Write the failing tests.**
  - `test_three_motion_shots_in_25_fails_two_passes`.
  - `test_role_must_match_tool`.
  - `test_text_to_video_refused`.
  - `test_legacy_title_request_unchanged`: the existing `test_hosted.py` passes untouched.
- [ ] **Step 2: Run the tests and see them fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the tests and see them pass,** plus `tests/test_hosted.py tests/test_tool_routing*.py -q` against the baseline.

### Task 11: Frame samples for glides and hosted clips

**Files:**
- Create: `software/eav/motionsample.py`, `software/tests/test_motionsample.py`
- Modify: `cli_motion.py` (command `motion-samples --root R --video V [--peaks t1,t2] --out DIR`)

**Interfaces:**
- Produces: `motionsample.times(duration: float, peaks=(), fps: float = 24.0) -> list[float]`. It returns `[0.0, duration/2, duration - 1/fps] + peaks`, clamped to `[0, duration - 1/fps]`, deduped within 1/fps and sorted.
- Produces: `motionsample.extract(video: Path, times: list, out_dir: Path) -> list[dict]`. Each entry is `{"t", "file", "sha256"}`, made with `ffmpeg -ss t -i video -frames:v 1`.
- Produces: `motionsample.review_rows(samples, key, camera) -> list[dict]`. Rows are ready for still-review, with `camera_sha256 = stillreview.camera_sha(camera)` (import it; do not modify stillreview).
- [ ] **Step 1: Write the failing tests.**
  - `test_times_include_ends_middle_and_peaks`.
  - `test_times_clamp_and_dedupe`.
  - `test_extract_makes_pngs` (make a 2 s test video with `ffmpeg -f lavfi -i testsrc`; skip if there is no ffmpeg).
  - `test_rows_bind_camera_sha`.
- [ ] **Step 2: Run the tests and see them fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the tests and see them pass.**

### Task 12: Parallel job scheduling

**Files:**
- Create: `software/eav/schedule.py`, `software/tests/test_schedule.py`
- Modify: `cli_motion.py` (command `schedule --root R`, which prints the ready actions as JSON)

**Interfaces:**
- Produces: `schedule.ready(state: dict, max_parallel: int = 8) -> list[dict]`. It is a pure function. `state` is `{"owner_sitting_done": bool, "narration": status, "sheets": status, "music": status, "scenes": {scene: {"plan_approved": bool, "stills": status, "render": status}}, "running": int}`, where a status is one of `"todo"`, `"running"` and `"done"`.
  - Narration, sheets and music start together once `owner_sitting_done` is true.
  - A scene's shot batch starts when its plan is approved and sheets is `done`.
  - A scene renders when its stills are `done`.
  - The result never exceeds `max_parallel - running`, in scene order.
  - Actions are `{"action": "narration"|"sheets"|"music"|"stills"|"render", "scene": str | None}`.
- Produces: `schedule.state_of(root) -> dict`, read from the title root's files. Document which files you read, and return `"todo"` where a file is missing.
- [ ] **Step 1: Write the failing tests.**
  - `test_nothing_before_owner_sitting`.
  - `test_three_jobs_start_together`.
  - `test_scene_batch_waits_for_sheets_and_plan`.
  - `test_render_after_stills`.
  - `test_respects_max_parallel`.
- [ ] **Step 2: Run the tests and see them fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the tests and see them pass.**

---

## Task R (root): integrate, wire, document, pilot

**Files:** `software/eav/cli.py`, `software/eav/stillreview.py`, `.github/workflows/runpod-jobs.yml`, `SKILL.md`, `references/reference-pipeline.md` (new), `references/lessons.md`, `references/lessons-registry.json`, the `.agents/skills/earnalism-audiovisual` mirror, `production/audiovisual/selfish-giant-ref/`.

- [ ] Merge each lane's worktree diff after reading the full diff and re-running the lane's tests.
- [ ] Wire the hooks in `cli.py`:
  - `cmd_init` writes `"pipeline": "reference-v1"`;
  - still-review `record`/`flag` and owner flags call `defects.append`;
  - film-score holds below 80 while `defects.owed` is non-empty;
  - plan-shots lint passes `pipeline=` and the learned rules, and appends `motionplan.check`;
  - generation job requests run `learnrules` first, and `preflight-spend` when the backend is runpod.
- [ ] In the runpod-jobs workflow, run `preflight-spend --require runpod` before the legs.
- [ ] Docs:
  - `references/reference-pipeline.md` as the operator guide;
  - a SKILL.md link;
  - a lessons-registry entry per new gate, with `defect_kind`;
  - a mirror copy only where the mirror equalled HEAD.
- [ ] Run the full suite and compare it with the 14 Dec baseline (about 137 pre-existing failures): no new failures.
- [ ] Pilot: `init` `selfish-giant-ref`, then plan, sheets spec, `preflight-spend`. Stop before any spend that needs RunPod funds or the owner's sitting.

## Self-review

- **Spec coverage:**
  - 3.1 → Task 1.
  - 3.2 → Tasks 2 and 3 (freeze).
  - 3.3 → Task 3; the Lightning trial and the 0.8 pass-rate drop are root decisions logged during the pilot (Task R).
  - 3.4 → Task 8 and Task 11 (frame samples).
  - 3.5 → Tasks 5, 6 and 9, plus Task R (registry, film-score hold).
  - 3.6 → Tasks 7 and 10.
  - 3.7 → Task 12, Task 4 and Task R (make wiring, one-step delivery reuses the existing delivery commands).
  - 5 → Task R.
- **Names across lanes:**
  - `guards_for` returns `{"positive", "negative"}`, which `refsheets.compose(guards=)` consumes.
  - `pipeline_of` (L1) and `motionplan` (L3) both read `record.json["pipeline"]` independently, so L3 has no import dependency on L1.
  - `defects.owed` takes the registry dict, as `lessons_registry.load` returns it.
