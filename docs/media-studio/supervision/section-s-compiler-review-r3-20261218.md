# PR 148, round 3: final adversarial re-attack of section S (compiler, importer, adopt)

Head reviewed: `ac23c9c454e9805b16f062c49dc763241110743c` on branch `codex/thakurda-section-s-20261219`. That is two commits after `04bd93ad` (`5c588b85` and `ac23c9c4`). Base: `4d172b0b`.

Method:
- The branch was fetched by name and read with `git show`, `git diff` and `git archive`.
- Base and head were each extracted into a scratch overlay holding the skill, the wan22 package, the music kit, `rates.json` and `AGENTS.md`. No worktree was made and the repository was not copied.
- Every run used the session venv with `python -B`, `-p no:cacheprovider`, `HF_HUB_OFFLINE=1` and a private `--basetemp`, one pytest process at a time.
- Nothing in the repository was edited, committed or pushed. No network was used beyond the fetch. No paid call, GPU or model download was made.
- Nothing here approves media, a dispatch or a spend.

## Verdict: INTEGRATE AFTER FIXES

At the library level, the compiler, register, importer and adopt changes hold against most of the attack list:
- second builds and other job ids;
- stale Records, two racing builders, and a crash before the Record artifact;
- a void that is malformed, non-UTC, carries a model marker or follows a start;
- two replacements, and a return after a void;
- decode, mode and size checks, receipt schemas, the notebook binding, extra or duplicate archive members, and lineage;
- adopt with a missing keyword, a cross-record root, case differences or nesting.

Ordinary paths are byte-identical at base and head.

The fail-closed state is not yet complete, because the existing CLI paths never consult the register. Fix before any section-S dispatch:

1. **R3-01 (P1).** `modal-request` and `modal-run`, for both the Modal and RunPod backends, accept any section-S packet in any state. This includes an un-voided Colab packet, the voided packet and a spent replacement.
2. **R3-02 (P2).** `eav close` and `eav supersede` never touch the register. After a close that settled CU, a void and a RunPod replacement are still accepted. A later return of a closed or superseded job never reaches `mark_section_s_return`.
3. **R3-03 (P1, operational).** `_section_s_prior_jobs` refuses when any ordinary edit job's `inputs.zip` is missing. In this checkout's real Thakurda record, 66 of 93 edit-job archives are absent, so the section-S build (and also start and void) cannot run here at all.
4. **R3-04 (P2).** The raw-folder adopt refusal keys only on `section_s` in `job.json`. Popping that one key and rehashing the folder's own manifest adopts a never-imported section-S return. The author's test `test_non_section_s_folder_and_record_behavior_is_unchanged` does exactly this and passes.
5. The two `adopt.record_source` call sites in `eav/cli.py` must pass `destination_root=rec.root` (exact text below). Until they do, every legitimate section-S adoption is held, which is safe but unusable.

Should-fix (P3): R3-05 (one-row PNG data under a 1328x1328 header decodes and imports), R3-06 (a record edit-out resets the register; the ledger is not consulted), R3-07 (void outcome schema is open; the void is self-attested and has no writer), R3-08 (an orphan reservation after a crash before the register is saved; fail-safe).

## Earlier findings, re-run at head

| # | Finding | Status | Evidence at head |
|---|---|---|---|
| 1 | Second build compiles under a new id | **CLOSED** (build level) | Compile probe "second build ... new job id": `already has a built run`. Author tests cover a settled first job, an alternate output folder, a stale Record, a deleted zip folder and two racing threads (one winner, one ledger row). Dispatch-level gap: R3-01. |
| 2 | Guard only as durable as the folder; RunPod/Modal routes accepted | **PARTLY** | Durable: the register lives in `record.json` with audit events and survives folder deletion, settle and import. Build guard: `route runpod` needs the void, and `modal` and unknown routes are refused. Run commands: open (R3-01). |
| 3 | Approval binds the spec, not the compiled prompt; keep clause names a plate the neighbour lacks | **CLOSED** | `keep_clause` is `""`, `instruction_sha256` is the hash of the approved text, and the build manifest carries `section_s.instructions`. The compiled instruction equals the approved text for both variants. |
| 4 | Receipt written before the bf16/input checks | **CLOSED** | The pin receipt and the attempt claim are written immediately before the first `pipe()` call (`colab_jobs.py` ~1038). The bf16 refusal comes earlier (~988). The author's full-cell runtime test (fakes, real generated cells) shows no receipt, no marker and a `section_s_no_generation` row on a bf16 refusal. My round-1 runtime harness could not slice the new `try:`-wrapped cell (IndentationError in the harness, not in the PR), so this rests on that test and on reading the cell. |
| 5 | `placement gpu` accepted | **CLOSED** | Refused before any reservation (compile probe; author test). |
| 6 | AttributeError on malformed items | **CLOSED** | `items` must be exactly two dicts: ValueError, no ledger row. |
| 8 | Attempt file never closed; receipts are outputs | **CLOSED** | `close_section_s_attempt` writes `COMPLETE` with raw and RGB hash maps. The importer requires that shape. Receipts are imported as `model_pin_receipt` and `generation_attempt_receipt`, never as candidates. |
| R2-01 | Adopt `folder_source` bypass | **PARTLY** | A folder whose `job.json` has `section_s` is refused, including `section_s: null`. Laundering by popping the key remains (R3-04). |
| R2-02 | Header-only size check | **PARTLY** | Full decode: truncated, P, RGBA, LA, I;16, JPEG-named-.png and 1328x1327 are all HELD. One-row IDAT data under a 1328x1328 header is ACCEPTED (R3-05). |
| R2-03 | No lineage recheck; `job.json` bound only to the mutable build manifest | **CLOSED** | The archive is bound to `INPUT_ZIP_SHA256` in the recorded notebook artifact (hash-checked). The neighbour's six-key lineage is recomputed from the frozen parent crop, and the plate and anchor are byte-compared with the frozen refs. A rewritten zip and build manifest, a tampered notebook, a tampered notebook with the artifact hash rewritten, and an extra or duplicate archive member are all HELD. |
| R2-04 | One-image return held without marking the run spent | **CLOSED** | `mark_section_s_return` runs at importer entry. Partial, incomplete, missing-folder, missing-build-manifest and bad-units returns are spent before the hold, with no settlement. |
| R2-05 | Receipt extra keys | **CLOSED** | Exact key sets for the pin receipt, its file rows and the attempt receipt. |
| R2-06 | Importer pins the STARTED state | **CLOSED** | The importer requires `COMPLETE` with both exact hash maps. |

## New findings

### R3-01 (P1): the run commands ignore the register; one packet can be run on another route, or again

`cli._modal_job` is the gate for `eav modal-request` (both `--backend modal` and `--backend runpod`) and for `eav modal-run --request`. It checks import and closed status, the ledger, the exchange events and the input hashes. It never reads `section_s_run` or the build route, and nothing in the CLI calls `mark_section_s_attempt_started`.

Reproducer (synthetic fixture, `probes/r3_probes.py::p_modal_job`):

```
first = build("section-s-first")                     # Colab route, register: built
cli._modal_job(Record.load(root), first["job_id"], ledger)   -> accepted (expected: refused)
record_section_s_void(...); second = build(..., route="runpod"); mark_section_s_return(rec, second)
cli._modal_job(..., second["job_id"], ...)           -> accepted although the replacement is spent
cli._modal_job(..., first["job_id"], ...)            -> accepted although the first run is void
```

The Colab attempt marker lives in the Drive job folder, and a Modal volume or RunPod pod has its own folder. So the in-notebook re-entry guard does not stop a second route.

**Fix (cli.py, `_modal_job`):**
- If the job's `job.json` or build manifest carries `section_s`, refuse unless the backend is `runpod`, the register's run for this job id has route `runpod` and state `built`, and its packet verifies.
- Refuse `modal` outright.
- Call `colab_jobs.mark_section_s_attempt_started(rec, job_id, <dispatcher>)` before the request or ledger row is written.
- On the Colab side, the exchange-stage path or the owner's manual session should equally record the start before a GPU is used. Today no code writes the `section_s_dispatch` event that the void requires (see R3-07).

### R3-02 (P2): close and supersede bypass the register; a void after a close is accepted

`eav close` ("ran but cannot be imported", settles the actual CU) and `eav supersede` do not change the register. `record_section_s_void` checks import events, artifacts, the local folder and progress rows. It does not check `closing` or `closed` events, or a ledger settlement with units above 0.

`cmd_import` also refuses an ended job before calling `import_job`, so a late return of a closed or superseded section-S job is never marked spent.

Reproducer (`p_close_then_void`, `p_supersede_then_import`):

```
build colab run; eav close <job> --units 1.5 --reason "ran on Colab, output folder lost"   -> exit 0
register state after close: built                                     (expected spent)
record_section_s_void(<six no-GPU attempts>)                          -> accepted
build(..., route="runpod")                                            -> accepted; ledger: first settled 1.5 CU, fallback reserved
eav supersede <job>; eav import <job> --from <folder>                 -> exit 2 before import_job; register stays built
```

**Fix:**
- `_end_job("close")` on a section-S job should spend the register, for example by calling `mark_section_s_return`, or through a dedicated `closed_spent` transition.
- `record_section_s_void` should refuse when there is any `closing` or `closed` event for the job, or any ledger entry for it settled above 0.
- For `supersede`, either refuse it for section-S jobs or make it the void's only route. In either case, a later return of a superseded section-S job must still reach `mark_section_s_return` (call it in `cmd_import` before the ended or imported refusal).

### R3-03 (P1, operational): any missing ordinary edit archive blocks section S

For every `colab_job` artifact of kind edit, `_section_s_prior_jobs` reads the `inputs.zip` to decide whether it is section S, and raises `section_s ambiguous prior edit inputs missing` when the archive is absent, even for ordinary jobs. That helper backs the build guard, `_section_s_packet` (start and void) and the void.

In this checkout's real Thakurda record (read-only count), 66 of the 93 edit `colab_job` artifacts have no `inputs.zip` on disk. The authorised build therefore cannot run here. Whether the owner's computer holds those archives was not checked.

Reproducer (`probes/r3_missing_old.py`): add one ordinary edit `colab_job` artifact whose zip is absent, then build. Result: `ValueError: section_s ambiguous prior edit inputs missing`, with no ledger row.

**Fix:** decide section-S membership from durable record evidence first. That evidence is: the artifact meta `section_s_authority`; a `built` event carrying the authority; the register's job ids. Require the archive only for those jobs. An unmarked older artifact cannot be a section-S build, because only this code produces section-S builds and it always marks them. Removing a marker is already caught by the built-event and register cross-checks.

### R3-04 (P2): a never-imported section-S return can be adopted by deleting one key

`adopt.folder_source` refuses only `"section_s" in job`. The folder's `manifest.json` is self-attested, so popping `section_s` from `job.json` and rehashing `input_zip_sha256` makes it an "ordinary pilot folder".

The items keep `variant: neighbour/kailas`, `native_size` and the keys `f01s008-4--v-neighbour--c1` and `f01s008-4--v-kailas--c1`. The job id is the registered section-S job, still in state `built`.

Reproducer: `p_folder_launder`, or the author's own `test_non_section_s_folder_and_record_behavior_is_unchanged`, which asserts that this adoption succeeds.

**Fix**, in `folder_source` or in the cli folder branch of `_adopt_sources`, which knows the destination record. Refuse when any of these holds:
- the job id appears in the destination's `section_s_run` register or in any section-S authority event;
- any item carries `variant`, `native_size` or `source_derivative`;
- an item key contains `--v-`;
- an output hash equals a hash in the register's packet or return.

### R3-05 (P3): a short IDAT stream passes the "full decode"

A PNG with IHDR 1328x1328 RGB and one row of pixel data (valid CRCs, IEND present) opens, and `tobytes()` returns 5,290,752 bytes padded with zeros under Pillow 13.0.0, with no error. Given self-consistent raw and RGB maps, the import is ACCEPTED (`r3_import.py`, "IHDR 1328x1328, one row of data").

Practical impact is low. A transfer corruption would break the runtime-written raw hash, so only a forged folder gets through. But the "full decode" claim does not hold.

**Fix:** decompress the concatenated IDAT data and require exactly `1328 * (1 + 1328*3)` bytes with valid filter bytes. Alternatively, re-encode the decoded image and compare dimensions and pixel count against what the stream actually yielded.

### R3-06 (P3): an edited `record.json` resets the exception; the ledger is not consulted

Removing `section_s_run`, its `section_s_run` audit events, the job's built event and its `colab_job` artifacts leaves no evidence the guard reads. A second build is then accepted, and the ledger holds two reservations for two job ids (`p_record_reset`). `record.json` is tracked, so the edit would show in review.

**Hardening:** the guard can also refuse when the pinned ledger holds any entry for an edit job of this title whose job id is not explained by a non-section-S artifact. Alternatively, record the authority in the ledger entry's meta at reserve time.

### R3-07 (P3): the void is a self-attested, open-schema statement that no code writes

`_section_s_void_evidence` accepts unknown extra keys in the outcome file (`p_void_variants`, "extra unknown top-level outcome key": accepted).

The `section_s_dispatch` event it requires, and the `section_s_runtime_started` and `section_s_generation_started` events it checks against, are written by no code in the skill. No CLI command exposes `mark_section_s_attempt_started` or `record_section_s_void`.

The checks that the local folder is empty cannot see a Colab session's Drive folder. The void therefore rests on the dispatcher's statement.

Recommendations:
- Close the outcome schema with an exact key set.
- Add a small CLI pair (`section-s-dispatch` and `section-s-void`) that writes the dispatch event and the outcome together.
- Record in the title's decisions that a void is an attestation, not a measurement.

### R3-08 (P3, informational): a crash between reserve and register save leaves an orphan reservation

If the process dies after `ledger.reserve` and before the `build_intent` register save, the result is:
- one reservation, no bundle and no register;
- the next build is allowed (correct, since no run can have happened);
- the orphan stays counted (`p_crash_after_reserve`: two reserved rows).

This is fail-safe for spend. Root may want `eav supersede` or a reconcile note for such a row.

## Exactly what the two `adopt.record_source` calls in `eav/cli.py` `_adopt_sources` must pass

```python
# same-record job (no "sources" entry), ~line 12743
src = adopt.record_source(rec.root, row, rec.data["artifacts"], _job_json(row), "this record",
                          destination_root=rec.root)
# {"root": ...} source, ~line 12754
src = adopt.record_source(other.root, row, other.data["artifacts"], _job_json(row), _relpath(root, rec.root),
                          destination_root=rec.root)
```

Both pass the destination, `rec.root`, by keyword. The parameter is keyword-only: a sixth positional argument raises TypeError.

With these:
- **Same record works.** I verified an absolute path, a path through a symlink, a path relative to the working directory, and a `str`. All are accepted.
- **A `{"root": ...}` source works only when it resolves to the same record.** `{"root": "."}` is accepted. Any other record is HELD, including one nested inside the source, the source nested inside the destination, and the same path in a different case on this case-sensitive filesystem.
- **Ordinary jobs are unaffected.** The new block runs only when the zip's or the supplied `job.json` has `section_s`. `test_adopt.py` gives 23 passed at both base and head.
- **The unchanged CLI holds every section-S adoption.** I checked both `_adopt_sources` branches.

**Other changes needed in cli.py** for the fail-closed state to hold:
- `_modal_job`: R3-01.
- `_end_job` and `cmd_import` ordering: R3-02.
- The folder branch of `_adopt_sources` (or `folder_source`): R3-04.

Nothing else in cli.py is needed for a legitimate same-record adoption. `_adopt_stills` and the pick paths read only imported artifacts, so the importer remains their gate. I found no CLI path that writes an `edit` artifact for a section-S job other than `import_job` and the adopt folder branch.

## Ledger (fixtures only; the real ledger was not opened for writing)

| Event | Ledger effect |
|---|---|
| Budget denial | No reservation, no register, no bundle (author test). |
| Contract drift on the fallback | Ledger bytes unchanged (author test). |
| Held section-S import | Register spent, reservation left reserved, never settled. The reservation stays counted in full. |
| Successful import | Settled once. |
| Double reservation | Only after R3-08 (crash, fail-safe), R3-06 (record tampering) or R3-02 (close, then void, then replacement). |
| Release of a reservation while a run may have happened | None found: settle happens only on a successful import or an explicit close. |

## Ordinary paths, base vs head

| Check | Result |
|---|---|
| Ordinary edit compile (two specs; inputs.zip, notebook, build manifest, forecast, ledger rows) | **Byte-identical**; same digests as rounds 1 and 2. |
| Ordinary build plus import (ok, wrong-size, extra-file) | **Byte-identical** normalised results. |
| Template blob | Unchanged (`96b02289…`; content hash `c3769cbc…` asserted in code). |
| Files changed `04bd93ad..ac23c9c4` and `4d172b0b..ac23c9c4` | Exactly the five claimed files. No CLI, mirror, workflow, ledger or asset change. |

## Test counts (this overlay)

| Suite | Base | Head |
|---|---|---|
| `test_thakurda_section_s_job.py` + `test_section_s_adopt_sources.py` | n/a | **65 passed, 95 subtests** |
| Ten related files (colab_jobs, edit, edit_resume, colab_cli_job, importer, release_check_in_job, reference_fixes, fix_safety, refpolicy, reference_gates) | 423 passed, 1 skipped, 200 subtests | 423 passed, 1 skipped, 200 subtests |
| `test_adopt.py` | 23 passed | 23 passed |

On a first run without `AGENTS.md`, the audiobook roster and the music kit in the overlay, the same failures appeared at both base and head:
- the ten related files: 8 failed (`plan` exit 2 on a missing roster file);
- `test_adopt.py`: 23 failed (the same missing roster file, at setup), then 6 (a missing `AGENTS.md` and missing kit samples) after the roster file was added.

All of these were environment gaps in my overlay, not the PR. The previously known ffmpeg-flag failure did **not** appear in this environment at base or at head.

## Probe tallies (head)

| Probe set | Result |
|---|---|
| Compile | 63/63 as expected: second build, RunPod without void, Modal, placement gpu, and malformed, one, three or dict items all refused. |
| Importer, R2 set | All guarded cases held, apart from the replay of the round-2 expectations that are now intentionally inverted (a closed attempt is required; swapped files are bound by the receipt). |
| Importer, R3 set (consistent receipts) | 16 cases: 15 as expected, 1 FAIL (R3-05). The notebook-tamper cases hold after a probe-side quoting fix. |
| Register and CLI set | 37 checks. Failures: R3-01 (3), R3-02 (5), R3-06 (2), R3-07 (1), R3-04 (1). All stale-Record, return-after-void, void-variant (non-UTC, model marker) and adopt-root cases behave as intended. |
| Missing ordinary archive | R3-03 confirmed. |

## What I could not run

- No real Colab, RunPod or Modal session, GPU, model download or provider call. The runtime cells were exercised only by the author's fake-module test. My own round-1 runtime harness no longer slices the new `try:`-wrapped cell.
- No `modal-request` or `modal-run` end to end. R3-01 is shown at `_modal_job`, the shared gate of both commands; the request, plan and workflow steps after it were not executed.
- No test of two separate OS processes racing on the flock. The author's thread race and subprocess crash tests were run. The flock is per open file description, so the thread test is representative, but a true two-process race was not run.
- The real shared ledger and the real Thakurda record were only read (the archive count for R3-03). Nothing was written to them.
- Whether the 66 missing archives exist on the owner's computer, and Pillow versions other than 13.0.0 (R3-05), were not checked.
