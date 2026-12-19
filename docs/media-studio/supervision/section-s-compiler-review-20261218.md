# Independent adversarial review: section-S paired native edit job (second host's patch)

## Scope and commits
- Branch `origin/codex/thakurda-section-s-20261219`, head `9b9435a8f326d54748be73dd5838f87f32742c52`, base `4d172b0b74c0fe9f61c5856a31b82e6a69dc657a` (one commit).
- Read: the full diff of `skills/earnalism-audiovisual/software/eav/colab_jobs.py`, the whole new test file, the edit cell template, and the cells it runs beside (`_VERIFY`, `_RERUN`, `_CLOCK`, `_LICENCE`, `_MANIFEST`), plus `build_job`, `_chunk_plan`/`_replacement_plan`, `cli._refuse_done` and the RunPod/Modal cell runners where they bear on the one-run guard.
- Nothing in the repository working tree was edited, committed or pushed. Scratch only under this folder.

## Changed-file and template checks
- `git diff --stat 4d172b0b 9b9435a8`: exactly 2 files (`colab_jobs.py` +400/-11, new `tests/test_thakurda_section_s_job.py` 476 lines). CONFIRMED.
- `eav/templates/edit_cell.py.txt` blob is `96b02289d26c3bfc4f0bacddd481f2d5bc77e0e4` at both commits. CONFIRMED byte-identical.
- The rest of `skills/earnalism-audiovisual` (outside `software/`), `skills/earnalism-video` and `production/audiovisual/rates.json` are unchanged between the commits.
- AST comparison of top-level nodes of `colab_jobs.py`: nothing removed; changed = exactly `_cell_source`, `_notebook`, `_edit_items`, `_plan`, `_write_notebook_bundle` (the five declared); added = `_SECTION_S_CELL_EDITS`, `_section_s_cell`, `_section_s_contract`, `section_s_item_sha256`, `_section_s_film_dir`, `_SECTION_S_RULING`, `_SECTION_S_FIDELITY_APPEND`, `_section_s_fidelity`, `_section_s_plans`. No CLI, mirror, ledger, workflow, provider or budget module changed. CONFIRMED.

## Test counts (exact)
Run from extracted `software/` at each commit, with the skill's `references/`, `skills/earnalism-video/software/wan22`, the music manifest and `production/audiovisual/rates.json` also extracted (those are read by existing tests; without them 21 tests fail identically at both commits).

| Suite | Base | Head |
|---|---|---|
| `tests/test_thakurda_section_s_job.py` (new) | n/a | **20 passed, 35 subtests passed** |
| Related existing: `test_colab_jobs, test_edit, test_edit_resume, test_colab_cli_job, test_importer, test_release_check_in_job, test_reference_fixes, test_fix_safety, test_refpolicy, test_reference_gates` | 415 passed, 8 failed, 1 skipped, 200 subtests passed | 415 passed, 8 failed, 1 skipped, 200 subtests passed |

- The 8 failures are the same 8 at base and head (6 `test_edit.py::EditCli::*`, 2 `test_reference_gates.py::CliTests::*`); all fail in `run("plan", ...)` returning exit 2 inside the CLI fixture chain (`test_cli.init_and_plan`), i.e. a fixture outside the extracted tree, consistent with the claimed absent external voice-roster fixture. The claim said 6; I see 8 because I also ran `test_reference_gates.py`. Not caused by the patch.
- `test_modal_kinds.py` cannot be collected outside a full checkout (it looks for `AGENTS.md` above the test file); identical at both commits; excluded.
- I could not reproduce the exact "108 tests and 83 subtests" figure because the claim does not name the file set; the counts above are what I measured.

## Default compile, byte-identity (reproduced)
Script `probes/default_compile.py` builds two ordinary (non-section-S) edit jobs through `build_job` with fixed inputs (synthetic reference-v1 record, frozen plate/anchors, approved ten-shot plan, fixed job ids, month, `built_from` patched to None) under base and head:

| Job | inputs.zip | notebook | build-manifest |
|---|---|---|---|
| compose, 2 candidates, bf16 | `ea192483…40cc` | `85829d6c…a1e1` | `899e93b8…2b32` |
| compose, default GPU, 2 items (3+1 candidates) | `944831cf…a231` | `398d6022…8fa4` | `34087b62…b911` |

Base and head outputs are identical (ledger entries and forecasts too); base run twice is identical to itself. Also confirmed at both commits: default edit cell sha `c3769cbc…a375` and the default `_notebook(...)` sha `7d53986f…2a77` that the new test pins. CONFIRMED.

## Probe table
Scripts: `probes/compile_probes.py` (63 compile probes through `_plan`/`build_job`), `probes/runtime_probes.py` (30 probes executing the actual assembled section-S cell helpers and pin block with fake hub objects), `probes/chunk.py`, `probes/hosts.py`. Raw output: `compile-probes.txt`, `runtime-probes.txt`.

Compile-time (rule 2, 3, 5, 8):

| Probe | Result | Rule verdict |
|---|---|---|
| unmodified section-S fixture | compiles 2 items `f01s008-4--v-neighbour--c1`, `--v-kailas--c1` | PASS |
| duplicate variant id (two `neighbour`) | REFUSED (variants set) | PASS |
| three variants / one variant | REFUSED (exactly two) | PASS |
| `native_size` without `section_s`; `variant` without `section_s` | REFUSED | PASS |
| `section_s` present, items without variant; `section_s` `{}` / `False` / missing key / extra key | REFUSED | PASS |
| revision `main`, upper-case hex | REFUSED | PASS |
| model file names `../x`, `/abs`, `a//b`; hash upper-case / non-string; empty file map | REFUSED | PASS |
| rates bind another revision; rates without `native_size` | REFUSED before reservation | PASS |
| native size `1328.0`, `"1328"`, `True`, extra key, `1344` | REFUSED | PASS |
| candidates `True`, `1.0`, `2`, missing | REFUSED | PASS |
| mask / canvas on an item | REFUSED (`mask: null` compiles, harmless) | PASS |
| other shot key; neighbour with a ref; kailas with another anchor | REFUSED | PASS |
| lineage: parent hash of another file; another parent ref; extra key; box floats/bools/outside parent | REFUSED | PASS |
| lineage path `../x.png`, absolute path, symlink to identical bytes outside the title | REFUSED | PASS |
| child file is the whole parent (not the crop); child is a JPEG of the crop | REFUSED (decoded-pixel/format check) | PASS |
| frozen parent file replaced on disk after freezing | REFUSED (record sha) | PASS |
| `plan_approvals` extra variant; `film_dir` `../..`; absolute `film_dir` | REFUSED | PASS |
| `gpu_fallback` absent; `min_vram_gib` 40; title not thakurda; target `refs` | REFUSED | PASS |
| `items` a dict; an item a string | REFUSED (AttributeError, before any reservation) | PASS (fail closed, untidy error type) |
| seed `True` / missing | REFUSED | PASS |
| chunked build of the section-S job | REFUSED ("edit jobs are never chunked") | PASS |
| `placement: "gpu"` | compiles | NOTE (finding 5) |
| **second `build_job` of the same approved spec under a new job id (`…-r1`)** | **compiles, second reservation made** | **FAIL rule 3 (finding 1)** |
| **rebuild after the first job was settled and imported** | **compiles** | **FAIL rule 3 (finding 1)** |
| **build with `route="runpod"`** | **compiles** | **NOTE rule 3 (finding 2)** |

Runtime (rules 3, 4, 6, 7, 8), executing the real assembled cell code:

| Probe | Result | Verdict |
|---|---|---|
| clean folder | pin block runs, receipt written | PASS |
| attempt marker present / pin receipt present / expected PNG present / any PNG present | REFUSED before any hub call; no receipt written | PASS |
| only bookkeeping files present | runs | PASS |
| repo lists a file the pin map omits | REFUSED after lookup, before download | PASS |
| lookup resolves another sha | REFUSED before download | PASS |
| job.json revision differs from notebook | REFUSED before lookup | PASS |
| one pinned hash wrong; extra unlisted file in snapshot; shard index names an unpinned shard | REFUSED after download, before receipt and before any model load | PASS |
| runtime items: candidate 2, third item, variant `../x`, mask present, native `1328.0` | REFUSED before lookup | PASS |
| receipt content | keys `files` (sha256+bytes per file), `resolved_revision`, `repo`, `input_zip_sha256`; a fake token in the environment does not appear | PASS |
| download call | pinned revision, `allow_patterns` = the pinned file list | PASS |
| decoded 1328x1328 RGBA | converted to RGB, no resize | PASS |
| decoded 1328x1327, 1024x1024, 2656x2656 | REFUSED, no resize | PASS |
| second attempt claim | `FileExistsError` | PASS |
| snapshot symlink when the folder is not named after the pin | REFUSED | PASS |
| order in the assembled cell | outcome check < pinned lookup < download < verify < receipt < local-only load < attempt claim < generation | PASS |
| plain branch output | `section_s_output(out, (width, height))`, no `fit_back` | PASS |
| unpinned `model_info(MODEL_REPO)` left in the cell | none; licence cell also pinned | PASS |
| new URLs in the section-S notebook vs default | none; no new `print`; `resolved-at-run-time` absent | PASS |

## Findings

1. **P1 (rule 3). The one-run limit holds per job folder only; the compiler builds a second paid section-S job under a new id.**
   `colab_jobs.py:1859` (`_section_s_contract`) and `:2778` (`_plan`). The fresh plan approvals, item hashes and timing binding stay valid indefinitely, and nothing records that the exception has been used. Probe: after `build_job(..., job_id="edit-section-s")`, a second `build_job(..., job_id="edit-section-s-r1")` with the same spec compiles and reserves a second forecast. The same holds after the first job is settled and imported. `cli._refuse_done` only refuses a reused id, and `_require_fix_base` expressly allows `-r1` once a base exists. Scenario: the first run ends with an unknown outcome (Drive dropped, or a pod was lost). An operator or agent "fixes" it with `job edit … --job-id …-r1`, and the owner's single authorised run becomes two, with new seeds possible only by editing the spec (which the binding would catch), but the same seed re-rolled is a re-roll all the same.
   Smallest fix: in `_section_s_contract`, refuse when the record already holds any `job built` event or `colab_job` artifact of an edit job whose `inputs.zip` `job.json` carries `section_s` (or write a dedicated `section_s` "built" event at build time and refuse when one exists), and refuse when the ledger has any entry for such a job. Add a test that a second build (new id, and after settle/import) is refused before any reservation.

2. **P2 (rule 3). The in-notebook guard is only as durable as the job folder, and the RunPod/Modal routes accept the job.**
   `colab_jobs.py:923` (pre-check), `:940` (receipt), `:977` (marker). On Colab the folder is Drive through FUSE. `os.fsync` there does not prove the file reached Drive before a VM loss, so a crash shortly after the receipt or marker can leave a folder with neither. `build_job(..., route="runpod")` compiles (probe), and edit is a RunPod/Modal route kind (`ROUTE_LEG_KINDS`). There the cells run in a pod-local or volume folder (`runpod_worker`, `modal_run.run_cells`), so a fresh dispatch after an unknown outcome sees an empty folder. `runpod_run` blocks only a live pod of the same `run_id`, and a local `run_id` is random per invocation. The standing GPU rule (Colab six attempts, then RunPod) makes this route realistic.
   Smallest fix: refuse `route` other than the Colab default for a section-S build, or make the RunPod/Modal request path refuse a second dispatch of any job whose `job.json` carries `section_s` whatever the first outcome. Document that before any re-run the job owner reconciles from the Drive folder and the ledger, never from the absence of a marker.

3. **P2 (binding). The approval binds the spec item, not the prompt actually sent.**
   `colab_jobs.py:1909` (`section_s_item_sha256`, docstring "Exact prompt … reviewed") against `_edit_items`, where `instruction + " " + keep` appends `EDIT_COMPOSE_KEEP`. For the neighbour variant that clause says "colours as the plate, and every character exactly as on their reference sheet", but this variant has no plate and no ref sheet input (`refs == []`; its source is a crop of the anchor sheet). The reviewers approve a prompt that differs from what the model receives, and for one variant the appended text names inputs that do not exist.
   Smallest fix: either bind the compiled job item (hash of the emitted item with its final `instruction`, `negative`, refs' member hashes) in the approval, or choose the keep clause explicitly for section S (for example `EDIT_KEEP`-style wording for the neighbour derivative). Have the review packet show the compiled prompt.

4. **P3 (rule 3 cost). The pin receipt is written before the GPU-precision check and before the inputs' sha check.**
   `colab_jobs.py:940` (receipt) runs before `gpu = …`, the `PRECISION != "bf16"` refusal (`:949`) and the `IMAGES` sha loop. A refusal there (a wrong GPU that slipped past the memory floor, or a corrupt inputs.zip member) leaves a receipt, so the single attempt is spent with nothing generated. This fails closed, which is correct, but it burns the one authorised run on a preventable condition.
   Fix (optional): move the bf16 and input-hash checks ahead of the receipt write, or use a distinct "pinned, not dispatched" state that reconciliation can tell apart.

5. **P3 (binding).** Spec-level execution switches outside the item hash are not pinned. `placement: "gpu"` compiles on the section-S path (`:2786`). It should not change the picture materially, but it is an unreviewed knob on a one-shot run. Fix: refuse `placement` in `_section_s_contract`.

6. **P3 (fail-closed style).** Malformed `items` (a dict, or a string element) are refused with `AttributeError` from pre-existing code, not a `ValueError` from the contract. They are still refused before any reservation. Cosmetic.

7. **P3 (default path, rule 1).** Any ordinary edit spec whose item happens to carry a `variant` or `native_size` key is now refused (`:1863`). This is intended and safe; no existing test or default compile is affected. It is noted only because it is a behaviour change on the default path.

8. **P3 (marker semantics).** `section-s-attempt.json` stays `STARTED_OUTCOME_REQUIRES_RECONCILIATION` even after a COMPLETE run, and `_MANIFEST` lists it and `model-pin-receipt.json` as outputs. This is fine if the importer expects it; see the list below.

No finding on rules 4, 5, 6, 7 or 8 beyond the above. No resize touches native output on the section-S path, and canvas/mask are refused at compile and run time. Lineage is verified by frozen-record sha, parent sha, crop box, decoded-pixel sha, file sha, PNG/RGB and exact pixels, and no frozen file is written. The revision is honoured exactly with no run-time resolution left. Every repository file is read back by sha before a `local_files_only` load. The receipt is hashed and bound into `MODEL_INFO`. No secret, token, URL or account data is written, and no new host is added. Tests exercise real refusals using the actual assembled cell code and do not touch existing tests. Their weak spots: the generation-loop wiring (marker claim, `section_s_output`, end-of-run cardinality check) is asserted only by source order, not executed, and there is no test for a second build.

## What the importer change will need (not a finding against this patch)
Known open gap, outside this patch: `eav/importer.py` still expects source-sized outputs and does not validate the receipt. For the two to meet:
- Output names: `f01s008-4--v-<variant>--c1.png` for `variant` in {`neighbour`, `kailas`}. `base` is `f01s008-4` and `candidate` is 1. The importer's `--cN` and base-key parsing must accept the `--v-<variant>` infix and must not treat the two as one still's candidates 1 and 1.
- Declared size and variant ids live per item in `inputs.zip` → `job.json` → `items[].native_size` (`{"width":1328,"height":1328}`) and `items[].variant`. The contract lives in `job.json.section_s` = `{revision, model_files_sha256, plan_approvals:{neighbour|kailas:{film_dir, plan_file_sha256}}}`. The neighbour lineage is in `items[0].source_derivative` (`parent_ref, parent_sha256, box, rgb_sha256, path, sha256`).
- The output `manifest.json` → `model` carries `pin_receipt_sha256`, `native_size`, `output_size: "native1328; no resizing"` and `revision`. `progress.jsonl` facts `made_with` include `pin_receipt_sha256`.
- Receipt file: `model-pin-receipt.json` in the outputs (listed in `manifest.outputs`), JSON with `files{name:{sha256,bytes}}`, `resolved_revision`, `repo`, `input_zip_sha256`. The importer should check: sha(receipt) == `manifest.model.pin_receipt_sha256`; `resolved_revision` == `job.section_s.revision` == build manifest `model.revision`; receipt `files` keys and hashes == `job.section_s.model_files_sha256`; `input_zip_sha256` == the manifest's.
- `section-s-attempt.json` is also in `manifest.outputs` (state `STARTED_OUTCOME_REQUIRES_RECONCILIATION`, `outputs` = the two names). The importer must accept, not reject, these two non-PNG outputs. It should require exactly the two PNGs at exactly 1328x1328 (no source-size comparison, no `fit_back` expectation), and refuse an INCOMPLETE manifest as today.
- The build manifest has no `section_s` block. The importer must read section S from `job.json`.

## What I did NOT check
- No real GPU, model download, Colab, Drive, RunPod or Modal run. The generation loop was not executed end to end; its wiring was checked by reading and by string order.
- Whether diffusers at the pinned version honours `local_files_only` with a local path for every sub-component (text encoder, processor) without any network fallback.
- The real model repository's file list against any `model_files_sha256` the owner will supply.
- The RunPod/Modal request/dispatch layer in depth (only enough to establish finding 2).
- The CLI's `job edit` path end to end (its CLI tests need a fixture absent from the extract).
- Creative, literary-fidelity or rights aspects of the two treatments, and whether the hard-coded fidelity/row-8 ruling strings match the ruling's text.
- Disclosure: one runtime probe, in its first version, rebound the real hub download function and made unauthenticated, read-only requests to the public model hub (no credential, no paid call). The small cache folder it created under the home cache was deleted immediately. The probe was corrected to use fakes only.

## Verdict
**INTEGRATE AFTER FIXES**: finding 1 (P1) before integration; findings 2 and 3 (P2) before dispatch. Findings 4 to 8 are optional or notes. The default path is demonstrably unchanged, and the opt-in path is otherwise strict and fails closed.
