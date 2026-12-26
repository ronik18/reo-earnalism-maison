# Section S one-run register: re-attack 4

## What was reviewed

- **Commit:** `e8828824` on the work branch.
- **Library files:** `colab_jobs.py`, `importer.py` and `adopt.py` equal pull request 148 at `0bc4aadc` byte for byte, and so does their mirror under `.agents/`.
- **Command-line files:** root's bindings in `cli.py` and the lock change in `budget.py`. Their mirror is also identical.

**How it was run:**
- The tree came from `git archive` of that commit into a scratch folder. No worktree was made.
- Tests and probes used the session venv with `python -B`, `-p no:cacheprovider` and a private basetemp. Model downloads were blocked (`HF_HUB_OFFLINE=1`).

**Limits:** no repository edits, no network, no paid call, no dispatch. The real title record was read only, through a copy. Nothing here approves media, a dispatch or a spend.

## Verdict: INTEGRATE AFTER FIXES

The run gate, close, supersede, late return, void ledger checks, PNG scanline proof and the real-record fix all hold. Four P2 gaps remain on the paths around them.

| Id | Sev. | Fix side | Problem |
|---|---|---|---|
| R4-01 | P2 | command line (`_end_job`) | Closing the voided Colab job before the RunPod replacement is built loses the fallback for good. |
| R4-02 | P2 | command line (`_end_job`) | Closing the voided job with CU above 0 does not spend the replacement, and the replacement still passes the request gate. |
| R4-03 | P2 | command line (`_refuse_section_s_folder`), with `adopt.folder_source` | A never-imported return can still be adopted through the folder route after a fuller relabel. |
| R4-04 | P2 | register side (`adopt._section_s_destination_evidence`), plus root's commit procedure | A register reconciliation state, such as an authority file that was not committed, makes every adoption from the title refuse, ordinary jobs included. |

P3 items (optional, listed below): R4-05 to R4-08, plus the residuals of R3-06, R3-07 and R3-08, and the hard-link note on the ledger lock.

## R3-01 to R3-08, re-run by probe

| Id | Status | Evidence |
|---|---|---|
| R3-01 | **CLOSED** | `_modal_job` now reads the register (all four results below). A residual is R4-08. |
| R3-02 | **CLOSED** | See the four results below. The void-run orderings are new findings R4-01 and R4-02. |
| R3-03 | **CLOSED** | Read-only copy of the real title record: 93 edit jobs, 66 of them with no `inputs.zip`. `_section_s_prior_jobs` no longer raises, the register reads as none, the Colab build guard passes, the RunPod guard refuses without a void, and ordinary edit jobs are not classed as section S. See the note after this table on what could not be run. |
| R3-04 | **PARTLY** | Refused now: the popped key, item markers, the registered job id, and packet or return hashes. A never-imported return relabelled further is adopted (R4-03). |
| R3-05 | **CLOSED** | `_section_s_png_complete` holds the one-row-data PNG (header says 1328x1328). Every other case of my round-3 import set is unchanged (16 of 16 as intended). |
| R3-06 | **PARTLY** | Editing the evidence out of the record while the authority file stays is held ("independent authority differs from Record"). Deleting the authority file as well accepts a second build, leaving two ledger reservations. Fix on the register side: compare against the pinned ledger's entries for this title, or record the authority in the reservation's meta. P3. |
| R3-07 | **PARTLY** | See the bullets after this table. P3. |
| R3-08 | **PARTLY**, fail-safe | See the bullets after this table. P3. |

R3-01 results:
- An un-voided Colab packet is refused on RunPod and on Modal.
- The voided packet is refused.
- A spent replacement is refused.
- The run stage requires the started mark.

R3-02 results:
- Close spends the run.
- A void after a close is refused.
- Supersede is refused.
- A late return of a closed or superseded job is still marked spent (author test; re-run).

R3-03 note: build, start and void could not be run end to end on the real record. The title holds no section-S spec or approved prove plans, so there is nothing to compile. On the real record only the gates were run.

R3-07:
- Extra keys in the outcome file and in an attempt row are now refused.
- The command line still has no caller of `record_section_s_void`.
- No code writes the `section_s_dispatch` event the void needs.
- The start of a Colab session is never recorded.
- So the void stays a library-only attestation by the dispatcher, made outside the command line.

R3-08:
- A crash between the reservation and the authority write still leaves an orphan reservation. The next build is allowed, and no run can have happened.
- A crash after the authority write but before the Record save is held as "reconciliation required". No tool reports or repairs that state.

## The whole path, by the "exactly one run" rule

**(a) A second paid run**
- The Colab packet cannot reach RunPod or Modal.
- The replacement needs a void that the build guard re-verifies against the pinned ledger, under the ledger lock.
- Two requests race on the mark, which is taken under the title lock: one wins, and the loser releases its row and envelope (author test).
- Remaining:
  - **R4-02:** a closed void run with CU above 0 is a contradiction the gate ignores.
  - **R4-08:** the register does not advance at contact. A second `modal-run --request` on a request still marked `running` would pass the register. Today it is prevented only by the workflow listing `requested` requests alone and pushing `running` before the run.
  - Outside the code's reach: the dispatcher's own void attestation, and a second Colab session started from a copy of the notebook.

**(b) A return adopted without the import checks**
- The record route needs the same record and an accepted import with both receipts.
- The folder route: **R4-03**.

**(c) The one run used up with nothing sent**
- **R4-01:** a close in the wrong order.
- **R4-05:** the request-file write fails after the mark. The register says `attempt_started`, no request file exists, and the envelope and pending rows are kept. The CLI prints a line, but there is no status or report command for this state.
- A crash after the authority write leaves the title in reconciliation (R3-08).

**(d) A reservation no record explains**
- R3-08's orphan, which is fail-safe.
- A crash between `_reserve_modal` and the mark leaves a pending row and an envelope row with no request file. Ordinary jobs share this pre-existing behaviour.

### R4-01 (P2, command-line side): closing the void run first loses the fallback

Reproducer: void the Colab job, then `eav close <colab job> --units 0`, then build the RunPod replacement. The result is `ValueError: section_s closed/superseded job cannot be voided`, raised from the guard's re-verification of the void.

Closing at 0 CU is the natural way to settle the voided job's reservation, but in this order it ends the exception with nothing generated. The opposite order works (author test).

**Smallest fix:** `_end_job` refuses `close` of a section-S run in state `void` while the register has no replacement entry ("build the RunPod replacement first"). The alternative is for the build guard to accept a closed event settled at exactly 0 CU on the void job.

### R4-02 (P2, command-line side): a void run closed with CU above 0 leaves the replacement dispatchable

Reproducer: void, build the replacement, then `eav close <colab job> --units 2`. The register stays `void, built`, and `cli._modal_job(<replacement>, "runpod", "request")` is accepted.

Colab CU spent on the voided job contradicts the six no-GPU attempts.

**Smallest fix:** in `_end_job`, when a void run is closed with units above 0, call `colab_jobs.mark_section_s_return`. It already spends the replacement as well, exactly as a late return does. The alternative is to refuse such a close.

### R4-03 (P2, command-line side, with `adopt.folder_source`): fuller relabel of a never-imported return

Reproducer: a return that was never imported, with its true PNG bytes and file names `f01s008-4--v-{neighbour,kailas}--c1.png` kept, and both `model-pin-receipt.json` and `section-s-attempt.json` kept in the folder. Only the following is changed:
- the job id is renamed;
- `variant`, `native_size` and `source_derivative` are stripped from the items;
- the item keys are renamed;
- `inputs.zip` and the manifest are rehashed.

`cli._adopt_sources` with `{"folder": ...}` accepts it while the register says `built`. The PNG hashes of a never-imported return appear nowhere in the record, so the destination evidence cannot match them.

**Smallest fix:** in `_refuse_section_s_folder` (and in `folder_source` when a destination is given), also refuse a folder that holds `section-s-attempt.json` or `model-pin-receipt.json`, or any output name containing `--v-`. Also refuse one whose receipts name a register packet's `input_zip_sha256`.

A folder stripped of all of these, with renamed files, is indistinguishable from any hand-made pilot folder. That limit belongs to the self-attested folder route and should be recorded as a residual.

### R4-04 (P2, register side): a section S reconciliation state blocks all adoption from the title

`adopt.record_source` now calls `_section_s_destination_evidence` for every job. That function raises `Refused` whenever `_section_s_register` raises.

Reproducer: an ordinary edit job imported into the section-S fixture title adopts normally. After deleting `.section-s-authority.json`, or giving it other content, the same ordinary adoption is refused with "section_s destination authority requires reconciliation".

The authority file is a new untracked file in the title root, and it is not ignored. If `record.json` is committed without it, every other checkout is in this state. Section-S transitions are held there (correct), and every adoption from that title fails, including `{"root": ...}` sources used by other titles.

**Smallest fix:**
- When the register cannot be read, fall back to the raw Record evidence (register ids, authority-marked events and artifacts) for jobs that are not section-S marked, instead of refusing.
- Add the authority file to root's commit procedure together with `record.json`.

### R4-05 to R4-08 (P3)

- **R4-05 (command line):** the mark is the last step before the request-file write. A failed write consumes the attempt with nothing sent (reproduced: order `upload, learn, plan, preflight, envelope, reserve, mark, write`; state `attempt_started`; envelope and pending rows kept). Nothing leaves the machine until root pushes, so writing the request file first and marking last would be safe. On a mark failure, the file would then be deleted and the rows undone as today. At minimum, give `eav status` a line for "started, no request file".
- **R4-06 (register side):** the authority write opens a fixed name `.section-s-authority.json.tmp` with mode `x`. A crash between creating it and the replace makes every later transition fail with `FileExistsError` until the file is removed by hand. This fails closed, and `cli.main` reports it as a STOP. **Fix:** use a unique temporary name.
- **R4-07 (register side, documentation):**
  - `mark_section_s_closed` is an alias of the return marker, and its docstring says "Close/supersede caller".
  - The only caller in the tree (and its mirror) is the CLI close branch, which skips void runs and never runs for supersede. So nothing spends wrongly today.
  - A library caller following the docstring on a void run would spend it: a lone void run ends spent with no fallback, and with a replacement both are spent.
  - **Fix:** drop "supersede" from the docstring and refuse state `void` inside it.
- **R4-08 (command line):** the `run` stage accepts `attempt_started` as many times as it is called, and `_requested_run` accepts a `running` request. Single execution therefore rests on the workflow. **Fix:** for section S, refuse `modal-run --request` when the request already carries `modal_contacted_at`, or advance the register at contact.

## Points from the second reader

- **`mark_section_s_closed`:** no caller other than the CLI close branch. See R4-07.
- **Destination evidence over-refusing:**
  - The frozen plate and anchor hashes are not in the evidence set (probed: none flagged), so the jobs that made the references stay adoptable.
  - Identical bytes of an imported section-S candidate are refused, as intended.
  - An unrelated ordinary folder collides only on identical bytes.
  - Using this to block ordinary work needs a write to `record.json`, except through the reconciliation state in R4-04.
- **The void:** only a library caller can void, through `colab_jobs.record_section_s_void(..., ledger=<the pinned ledger>)`.
  - Checked at void time: the outcome file (exact keys, six attempts, 210 s apart, UTC, no GPU or model flags), the dispatch event, the empty local folder and progress, the ledger entry (reserved, or settled at 0), and no close or supersede events.
  - It is checked again before the fallback build, under the ledger lock.
  - It is not re-checked at the request gate, which is how R4-02 arises.

## Ledger lock (`budget.Ledger.locked`)

| Case | Result |
|---|---|
| Two threads of one process | The second waits (author tests, re-run). |
| A forked child of the holder | Does not enter the held lock. |
| The same ledger through a symlink, or through a relative path | Same lock name; the second thread waits. |
| A hard link to the ledger | A different lock name, so both threads held the lock at once (probe). |

On the hard link: a ledger write replaces the file, so the two names stop sharing data after the first write. Reaching the pinned ledger through a hard link would be a deliberate act, and the void insists on the pinned path. P3, information only.

Case variants could not be tested on a case-insensitive filesystem. By reading: a differently-cased path there would give a different lock name for the same lock file, so the same thread would block rather than hold twice.

## Ordinary work

| Check | Result |
|---|---|
| `test_colab_jobs`, `test_edit`, `test_edit_resume`, `test_colab_cli_job`, `test_importer`, `test_adopt` | 318 passed, 129 subtests |
| Ordinary edit compile and ordinary build-plus-import | Byte-identical to the base digests of round 3 |
| Author tests for ordinary close, ended import and pilot folder | Pass: no register write, no lock, still adopted |

## Tests run

| Suite | Result |
|---|---|
| `test_section_s_cli.py`, `test_thakurda_section_s_job.py`, `test_section_s_adopt_sources.py`, `test_budget.py` | 178 passed, 128 subtests |
| The six ordinary files above | 318 passed, 129 subtests |
| Round-3 import probes against this tree | 16 of 16 as intended |
| Round-4 probes | 47 checks. Failures are the findings above: R4-01, R4-02, R4-03 (R3-04 residual), R3-06 residual, R4-04 (two), and the hard-link lock note. The N4 harness error is the expected `FileExistsError` of R4-06. |

## Not checked

- No real Colab, RunPod or Modal session, workflow run, R2 transfer or provider call.
- `cmd_modal_request` was run only under the author's harness, with the outside steps patched.
- Build, start and void were not run on the real title records, because no section-S spec or approved plans exist there. Only the gates were run on a read-only copy.
- No race between two OS processes on `modal-request`. The mark's atomicity rests on the title flock and the author's tests.
- No case-insensitive filesystem was available for the lock-name case.
- Whether the authority file is committed alongside `record.json` in root's procedure was not checked.
