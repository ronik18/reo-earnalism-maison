# Re-review: section-S paired native edit job, importer path (head 04bd93ad)

Read-only review of head `04bd93ad43a89f29015d53ab3c17c77f6c50c15f` (parent `9b9435a8`, base `4d172b0b`). The work was done on extracted trees, never a worktree, and nothing in the repository was edited. This review approves no media, dispatch or spend.

## A. Scope and byte-identity
- `9b9435a8..04bd93ad`: 2 files change, `eav/importer.py` (+119/-6) and `tests/test_thakurda_section_s_job.py` (+162/-2). `eav/colab_jobs.py` did not change since `9b9435a8`.
- `4d172b0b..04bd93ad`: 3 files change: `colab_jobs.py`, `importer.py` and the test file. The CLI (`cli.py`), ledger (`budget.py`), `adopt.py`, the RunPod/Modal modules, workflows, the skill's references/mirror and `production/` are untouched.
- The raw template `eav/templates/edit_cell.py.txt` is blob `96b02289…` at base, 9b9435a8 and head. It is identical at all three.
- Default compile, by my own run: two ordinary edit jobs built with base and head code under fixed inputs. inputs.zip, notebook, build manifest and ledger entries are byte-identical (inputs.zip `ea192483…`, `944831cf…`).
- Ordinary import, by my own run (`probes/ordinary_import.py`): build and import of an ordinary edit job with base and head code, in three cases.
  - Correct outputs: accepted.
  - A wrong-size candidate: held, with the same message at base and head.
  - An ordinary job that happens to return a file named `model-pin-receipt.json`: accepted as an ordinary `edit` artifact.
  - The normalised result (artifacts, metadata, import event, ledger) is identical at base and head in all three cases.
  - The existing `test_importer.py` gives 43 passed and 15 subtests at both.
  - The non-section-S import path is unchanged.

## B. Status of the first review's findings at this head
`colab_jobs.py` is unchanged since the commit first reviewed. I re-ran every compile and runtime probe at head.

| # | Finding | Status | Evidence at head |
|---|---|---|---|
| 1 | P1: a second section-S job builds under a new id | **OPEN** | `edit-section-s-r1` compiles and reserves a second forecast, both right after the first build and after the first is settled and imported. No void-exception logic exists. |
| 2 | P2: the one-attempt guard depends on the job folder; non-Colab routes accepted | **OPEN** | `build_job(route="runpod")` compiles. The route is unconstrained, and Modal is not refused. |
| 3 | P2: approval binds the spec item, not the compiled prompt; the neighbour keep clause names a plate and reference sheet it lacks | **OPEN** | Both compiled instructions still end "…colours as the plate, and every character exactly as on their reference sheet." No compiled-instruction hash is in job.json. |
| 4 | P3: receipt written before the bf16 and input checks | **OPEN** | Order unchanged: receipt (`colab_jobs.py:940`), then the bf16 check (`:949`), then the input hash loop. The marker is still claimed just before the first generation call, which part of the disposition asked for. |
| 5 | P3: `placement: "gpu"` accepted | **OPEN** | Compiles. |
| 6 | P3: malformed items refused with AttributeError | **OPEN** | Still `AttributeError`. |
| 7 | P3 note: default path refuses `variant`/`native_size` | unchanged (note only); the importer now mirrors it (`native_size` without `section_s` is held) | |
| 8 | P3: attempt file never closed; receipts as typed outputs | **PARTLY** | The importer now records the two receipts as typed non-image artifacts (`model_pin_receipt`, `generation_attempt_receipt`). The attempt file is still never closed with output hashes. The importer also *requires* the state `STARTED_OUTCOME_REQUIRES_RECONCILIATION` (`importer.py:212`), so the disposition's fix would be held by this importer: probe "attempt closed with hashes" is HELD. |

## C. The importer path

Opt-in: proven above. With no `section_s` in job.json, behaviour and results are byte-identical to base.

Probe table (`probes/import_probes.py`, using the author's own fixture class; output in `probes/import-probes.txt`):

| Probe | Result | Ledger after | Verdict |
|---|---|---|---|
| valid two PNGs + both receipts | accepted; kinds edit, edit, generation_attempt_receipt, model_pin_receipt | settled | PASS |
| third image | held | reserved, unchanged | PASS |
| one image only, COMPLETE manifest | held ("needs exactly two…") | reserved | PASS on refusal; see R2-04 |
| one image only, INCOMPLETE manifest | held, generic "close the job" | reserved | PASS on refusal; see R2-04 |
| swapped variant contents | accepted | settled | expected: content identity is not checkable here |
| **PNG whose IHDR says 1328x1328 but holds one row of data** | **accepted** | settled | **FAIL (R2-02)** |
| **1328x1328 greyscale (L) PNG / RGBA PNG** | **accepted** | settled | **FAIL (R2-02)** |
| symlinked output member | held | reserved | PASS |
| `../x.png` in manifest outputs | held | reserved | PASS |
| duplicate output key in manifest JSON | last value wins; the folder cannot hold duplicates | settled | no effect |
| **pin receipt with extra keys** | **accepted** | settled | **FAIL (R2-05)** |
| receipt wrong revision / extra file in map; manifest precision nf4 / int8 | held | reserved | PASS |
| attempt file closed with hashes (disposition 8 shape) | held | reserved | conflict (finding 8) |
| **job.json rewritten without `source_derivative` (inputs.zip and local build manifest rewritten together)** | **accepted** | settled | **FAIL (R2-03)** |
| job.json edited, build manifest untouched | held (zip sha) | reserved | PASS |
| `section_s` borrowed for another shot (`f01s008-5`) | held | reserved | PASS |
| `native_size` without `section_s` | held | reserved | PASS |
| section-S job.json with another title | held | reserved | PASS |
| replay under another job id (manifest job_id rewritten) | held | reserved | PASS |
| **adopt from a never-imported section-S folder with a wrong-revision receipt and nf4 precision** | **accepted as an adoptable source; 1328x1328 file, licence recorded** | reserved | **FAIL (R2-01)** |

On every refusal the held import left the ledger reservation exactly as it was: not released, not settled, not double-counted.

The size exemption cannot be borrowed for another shot, title, job id or variant name through the importer. It is bounded to `thakurda`/`film-01`/`f01s008-4` with the two named variants and both receipts. It can be reached outside the importer through adopt (R2-01).

## D. Adopt route for the chosen variant
By reading `cmd_adopt` → `_adopt_sources` → `_adopt_stills` (`cli.py:12725`, `:12806`) and `adopt.record_source` (`adopt.py:153`), the author's point holds for an **imported** section-S job. An explicit adopt spec such as `{"scene": "f01s008", "stills": {"f01s008-4": {"job": "<edit job id>", "file": "f01s008-4--v-kailas--c1.png"}}}` binds the chosen variant file to shot 4 without renaming the source media; the bound copy is written as `f01s008-4--c1.png` under the adoption job. The checks on that route:
- the scene's approved shot plan;
- the shot's motion is still-type (glide/static/hosted start still);
- the source job is an imported, not superseded, not closed, not adopted job of the record;
- the file's sha256 is re-verified against the import record;
- the licence comes from the recorded model repo (`edit` is in `PICK_KINDS`);
- the pick gate runs (a missing gate verdict is "unrun" and needs an explicit `override` text).

Not checked on that route:
- the section-S receipts are not re-verified (the route relies on the import having done so);
- nothing ties the chosen file's name to the still key;
- the 1328x1328 square still is not compared with the film's frame size or aspect. Whether the film assembly crops or scales a square still correctly was not checked.
- The same adopt command can name a `{"folder": …}` source, which bypasses the importer entirely (R2-01).

I did not run a dry adopt through the CLI: its fixtures fail outside a full checkout, and `test_adopt.py` gives 23 failed at both base and head. The folder-source bypass was shown directly on `adopt.folder_source`.

## E. Test counts
The five modules were not named to me, so I ran the new file and the same related set as before plus `test_adopt.py`, one pytest process at a time.

| File | Base | Head |
|---|---|---|
| test_thakurda_section_s_job.py | absent | 27 passed, 55 subtests |
| test_colab_jobs.py | 148 passed, 69 subtests | same |
| test_edit.py | 46 passed, 6 failed, 41 subtests | same |
| test_edit_resume.py | 18 passed, 2 subtests | same |
| test_colab_cli_job.py | 34 passed, 2 subtests | same |
| test_importer.py | 43 passed, 15 subtests | same |
| test_release_check_in_job.py | 24 passed, 5 subtests | same |
| test_reference_fixes.py | 15 passed, 16 subtests | same |
| test_fix_safety.py | 53 passed, 39 subtests | same |
| test_refpolicy.py | 12 passed | same |
| test_reference_gates.py | 22 passed, 2 failed, 1 skipped, 11 subtests | same |
| test_adopt.py | 23 failed | same |

All failures are identical at base and head. They come from the CLI `plan` fixture chain (exit 2), which needs files outside the extracted tree.

## Findings (R2)

- **R2-01, P1. Native section-S candidates can be adopted without the importer's section-S checks or ledger settlement.**
  - Where: `adopt.py:181` (`folder_source`), reached from `cli.py:12725` (`_adopt_sources`, `{"folder": …}`).
  - Input: a returned section-S folder (COMPLETE manifest plus inputs.zip) whose pin receipt has the wrong revision and whose manifest says nf4. `folder_source` accepts it and serves `f01s008-4--v-kailas--c1.png` (1328x1328) with an Apache-2.0 licence record. The job stays reserved on the ledger and its receipts are never checked.
  - Smallest fix: `folder_source` (and `record_source` for another record's root) refuse any job whose job.json carries `section_s`, unless it was imported into this record through `import_job`.
- **R2-02, P2. The 1328x1328 check reads only the PNG header.**
  - Where: `importer.py:257` (`Image.open(...).size`).
  - Input: a PNG whose IHDR says 1328x1328 RGB but whose data is one row; also greyscale and RGBA PNGs at 1328x1328. All three are accepted and settled.
  - Smallest fix: on the section-S path, `im.load()` (full decode, which fails on truncated data) and require `im.mode == "RGB"` and format PNG, held otherwise.
- **R2-03, P2. Lineage is not re-checked at import, and job.json is bound only to the local, mutable build manifest.**
  - Where: `importer.py:153` (`_section_s_receipts`) and `:479`.
  - Input: remove `items[0].source_derivative` from job.json and rewrite inputs.zip and the build manifest's `inputs_sha256` together (exactly what the new test helper `rewrite_job` does). The import is accepted.
  - Smallest fix:
    - require the neighbour item's `source_derivative` with all six keys;
    - require that the source member it names in inputs.zip hashes to `source_sha256` and decodes to `rgb_sha256`;
    - require the kailas item's `source_ref`/`refs` to be exactly the frozen plate and anchor;
    - bind inputs.zip to the record by checking `INPUT_ZIP_SHA256` in the recorded `colab_job` notebook artifact, whose sha256 the record holds.
- **R2-04, P2. A one-image or otherwise partial section-S return is held like any ordinary mismatch, and nothing marks the exception as spent.**
  - Where: `importer.py:186`, `:427`.
  - Input: a COMPLETE manifest with one PNG and both receipts, or an INCOMPLETE manifest. Both are held, the ledger stays reserved, and the operator's only route is the generic close. Combined with finding 1 (still open), the next step a tool or operator takes can be a new build.
  - Smallest fix: on the section-S path, a held import records a `section_s` "attempt spent, outcome requires reconciliation" event. The compiler guard from finding 1 refuses any further build while that event exists, and the job is closed with its actual units, never retried.
- **R2-05, P3. Receipt schemas are not exact.**
  - Where: `importer.py:196` onward.
  - Input: a pin receipt with extra keys is accepted.
  - Smallest fix: require `set(pin) == {"files", "resolved_revision", "repo", "input_zip_sha256"}`, and the attempt file's exact key set (whatever it becomes after finding 8).
- **R2-06, P2. The importer pins the attempt state that the root disposition of finding 8 replaces.**
  - Where: `importer.py:212`.
  - Input: an attempt file closed with output hashes is held.
  - Smallest fix: settle the attempt-file schema once, with the closed state and the output hashes. Have the importer require that the hashes equal `manifest.outputs` for the two PNGs.
- Findings 1, 2, 3, 5 and 6 of the first review remain open as listed in B. Finding 4 is open in its receipt-ordering part.

## Not checked
- Real GPU, Colab, Drive, RunPod or Modal runs, and a real model download.
- The exchange-tar extraction path (`exchange-collect`), where member-name and symlink handling in a tar would apply. This patch does not change it, and the import probes here use the Drive-folder form.
- How the film assembly treats a square 1328x1328 still in a widescreen film.
- A CLI-level dry adopt.
- Content identity of the two variants (the swapped-contents probe is undetectable by design).

## Verdict
**INTEGRATE AFTER FIXES.**
- Before integration: R2-01 and finding 1.
- Before dispatch: findings 2 and 3, R2-02, R2-03, R2-04 and R2-06.
- Optional: findings 4, 5 and 6, and R2-05.

The default compile and ordinary import are byte-identical to base, and the importer's section-S path is strictly opt-in and otherwise refuses correctly without touching the ledger.
