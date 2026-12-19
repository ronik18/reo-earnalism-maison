# Section S one-run register: combined re-check, round 5

## What was checked

The canonical branch at head `07dcdc00`, read only:

- the allocation client (`scripts/colab_cli_job.py`: `allocate_section_s`, `observe_existing_client`, `--allocate-only`);
- the register (`eav/colab_jobs.py`);
- the ledger authority tag (`eav/budget.py`);
- the void command and the status line (`eav/cli.py`);
- the section S refusal in `eav/adopt.py`.

Probes ran on synthetic temporary titles built from the test fixtures. Nothing was run against the real title, the real allowance ledger or the provider ledger. There was no network, provider call, dispatch or spend.

The working tree shows changes by other writers to release-gate, publication-contract and decision files. None of them is in scope, and no command run here wrote to the repository. Nothing here approves media, a dispatch or a spend.

## Verdict: READY FOR A LIVE QUALIFICATION AND DISPATCH PREPARATION

No probe reached a second run, a RunPod start without a recorded void, a void the code could detect as bad, an unreadable listing counted as empty, or a reservation outside the pinned ledger or without its tag.

The findings below are P3 and none blocks the read-only listing qualification. Two of them must be settled before an actual dispatch:
- SR5-01: a recorded void is only as trustworthy as the process that wrote its events.
- SR5-02: the real SDK's empty-body behaviour must be shown.

Tests passing is not readiness. What a live qualification still has to show is listed at the end.

## Findings

### SR5-01 (P3, register and procedure): the void rests on self-attested events

**Probe:** the events (dispatch, start, six attempts, close) and a matching outcome file were written with plain `record.event` calls. The allocation client never ran (this is the fixture's own `outcome()` helper).

**What happened:** `eav section-s-void` accepted it and recorded the void.

Each `evidence_sha256` is the sha256 of a small JSON reading: schema, observed time, readable flag and count. The readings themselves are not kept, so no hash can be recomputed. Anyone who can append to `record.json` can produce a void the code cannot tell from a real one. The code side is otherwise complete.

**Smallest fix:**
- Store the eight listing readings verbatim beside the outcome file. The void would then recompute each hash and require each reading's `observed_at` to equal the event's `at`.
- Rule in the dispatch procedure that root records a void only after checking that the events were appended by the allocation client run named in the start event (the commit and the session log).

This cannot be closed in code without signed provider evidence.

### SR5-02 (P3, allocation client; live-qualification item): what counts as a readable empty listing depends on the SDK

**Probe:** two fake clients.

| Fake client | Result |
|---|---|
| `_issue_request` returns `None` and the SDK turns it into `[]` | correctly unreadable |
| `_issue_request` builds `schema()`, a typed empty object, from an empty body | counted readable, `assignment_count: 0` |

Neither the start event nor the client hash binds the SDK version, so an SDK upgrade could change this behaviour silently.

**Smallest fix:**
- Record the installed SDK's distribution version and file hash in the start event, and require them to equal the qualified pair before a void.
- Make the live qualification show that an HTTP 200 with an empty body yields `readable: false` on that exact SDK.

### SR5-03 (P3, register `section_s_status`): status hides an unfinished or UNKNOWN allocation

**Probe:** an allocation whose first request raised a non-timeout error was recorded as UNKNOWN.

**What happened:** `section_s_status` still reports "Section S: built". It does the same for a start with no close event, and for six attempts with no void.

Root is not shown that the run is held on Colab and needs reconciliation. The code does fail closed: a new allocation is refused ("already started") and the void is refused.

**Smallest fix:** `section_s_status` derives HOLD for each of these:
- a start event without a close event;
- any UNKNOWN or GPU_ALLOCATED attempt;
- a close event with `assignments_empty` false.

It prints a "ready for void" line only when the six attempts and an empty close are present.

### SR5-04 (P3, allocation client): a timed-out request is classed by the listing alone

**Probe:** the runner raised `TimeoutError` on all six requests while every listing was empty.

**What happened:** the client recorded NO_GPU_CONFIRMED six times, and the void was then accepted. A tested design choice (`test_timed_out_requests_with_empty_postlist_can_confirm_six_then_close`) covers this. Any other runner exception gives UNKNOWN and stops.

The rule is not broken, because confirmation comes from the account-wide listing taken 30 s after the request ended. A later listing would catch an assignment created after a killed request: the next attempt's listing, or the closing listing for attempt 6.

What remains open: an assignment created and released between two listings would leave no trace, though units could accrue.

**Smallest fix:** none in code. The live qualification should show whether the CLI's timeout cancels the server-side request. If it does not, a timeout should become UNKNOWN.

### SR5-05 (P3, command line): the RunPod dollars carry no authority tag

The authority tag exists only on the title CU ledger. The pilot-envelope row that `modal-request --backend runpod` reserves on the shared provider ledger carries no section S tag, and no register check reads that row.

The reservation is still made before the request file, and the workflow refuses a run without it, so nothing can be spent unreserved. But "reserved with the authority tag" holds for the CU reservation only.

**Smallest fix:** for a section S job, pass the authority hash and contract hash into `provider_spend.reserve`, for example in the request block. Have `_section_s_recheck_void` require exactly one open envelope row for the replacement. Otherwise, record in the rulings that the tag is on the title ledger only.

### SR5-06 (P3, housekeeping): status and the void command can create files

**Probe:** `section_s_status` was called with the ledger's `.lock` file absent. It recreated the empty lock file; this was the only file that changed, and record, ledger and authority-file bytes were identical before and after. In the repository the lock file already exists and is tracked, so nothing changes there.

Every section S command, a refused void included, takes the title lock. That creates `.section-s-build.lock`, which is neither ignored nor tracked and would appear as an untracked file in the title.

**Smallest fix:** add `production/audiovisual/**/.section-s-build.lock` to `.gitignore`.

## Attacks that held (counts are probe runs)

**(a) A second run, or RunPod without a recorded void (4 probes)**

All refused:
- A second allocation after an UNKNOWN attempt.
- A second allocation after a completed allocation.
- A competing allocator, using a second Record instance as a second process, that finished while the first was in its pre-start listing: the first was refused "already started". The record held exactly one start event and six attempts.
- The modal-request gate's recheck of the void (author tests, re-run).

**(b) Recording a void (15 probes)**

The register's own check runs under the title lock, which merges and refreshes the Record from disk, and under the pinned ledger's lock. That covers these interleavings:
- A seventh, GPU_ALLOCATED attempt appended after the command's proof and before the register lock: refused, "needs exactly six".
- A `closed` event appended in the same window: refused.

Also refused:

| Case | Refusal |
|---|---|
| An exact duplicate attempt event | "found 7" |
| A second close event | refused |
| `gpu_allocated: 0` in place of `false` | refused |
| An uppercase evidence hash | refused |
| The same instant written as +05:30 in the outcome file | "not a UTC time" |
| A changed client hash | refused |
| `--ledger` naming a copy of the ledger | refused |
| `EAV_LEDGER` naming a copy | refused |
| The authority tag stripped from the ledger row | refused |

Accepted, correctly: consistent `Z` / `+00:00` spellings of the same instants.

The author's suite covers the following, and it passes:
- a missing or second start;
- out-of-order attempts;
- a 209 s gap;
- a 29 s listing delay;
- a 59 s closing listing;
- request-end ordering;
- outcome-file disagreement field by field;
- a wrong dispatcher or input hash;
- runtime, return or close evidence.

Every refusal left record, ledger and authority file byte-identical. The one weakness is SR5-01.

**(c) An unreadable listing as empty (5 probes)**

All are unreadable or stop the run:

| Reading | Result |
|---|---|
| `readable: false` before the start | refused, nothing started |
| `readable: false` with count 0 at attempt 2 | UNKNOWN, stays on Colab, void refused |
| count `False` | refused |
| `None` turned into `[]` by the SDK | unreadable |
| typed empty object | readable; see SR5-02 |

**(d) Ledger (5 probes)**
- A build on a record with no pinned ledger, into a stray ledger: refused.
- A void with another ledger (argument or environment): refused.
- An untagged row: refused.

The author tests cover:
- one tagged row per run, compared under the ledger lock;
- a crash between the reservation and the register save, which is held for reconciliation and never reserved twice;
- the tag's closed shape.

**(e) Read paths writing (4 states)**

`section_s_status` was run with the run built, after allocation, voided, and with the authority file missing (HOLD). Record, ledger and authority file were unchanged in every state; only the lock file of SR5-06 was created.

**Round 4 items:**
- R4-01, R4-02, R4-05 and R4-08 are covered by root's tests and passed.
- R4-03 and R4-04 now refuse, or no longer over-refuse; the adopt tests pass.
- R4-06 is fixed: the authority temporary file now has a unique name and is removed in `finally`.

## Tests run

| Tests | Result |
|---|---|
| Focused: `test_section_s_cli`, `test_thakurda_section_s_job`, `test_colab_cli_job`, `test_section_s_adopt_sources`, `test_budget` | 303 passed, 230 subtests |
| Ordinary path: `test_colab_jobs`, `test_importer`, `test_adopt`, `test_edit` | 266 passed, 125 subtests |
| Round-5 probes | 25 runs, as described above |

On the ordinary path, the non-section-S build reserves through an unchanged call. The client's default `main` path changed only by refusing `--dispatcher` without `--allocate-only`.

The mirror is byte-identical (`cmp`) for every file named in the task: `eav/colab_jobs.py`, `eav/cli.py`, `eav/budget.py`, `eav/adopt.py`, `eav/importer.py`, `scripts/colab_cli_job.py`, and the five test files.

## Not assessable here

- The live account-wide listing, a real allocation, the real `colab` command's behaviour with `COLAB_CLI_ASSIGN_RETRIES=0`, any provider call, and the real ledger.
- `cmd_status` end to end on the fixture, which lacks fields that the status command needs; the register's status function was run directly.
- A race between two real OS processes; it was approximated with two Record instances.

There is no production wiring yet. `--allocate-only` refuses unless an allocation runner and a listing observer are injected, so the live sequence cannot start from the command line. That is correct until qualified.

## What a live read-only listing qualification still has to show

1. On the exact installed SDK version (record its version and hash), `observe_existing_client` on an existing, authenticated client with `settings_store = None` returns:
   - `readable: true` with the true count when the account has no runtime and when it has one;
   - `readable: false` for an HTTP 200 with an empty body, an auth failure and a network failure.

   Show that the observer writes nothing to the settings, history or auth state, and that nothing identifying leaves the call.
2. The positive control: a runtime that is known to exist is counted (nonempty), so the empty reading is not a constant.
3. The listing is account-wide: it covers runtimes started outside this client, for example from the browser.
4. What the `colab` command does on a timeout or a kill: whether the server-side request can still assign a GPU after the client returns (SR5-04), and how long an assignment persists without use.
5. A runner that turns the `colab` command's result into `{returned_assignment, evidence_sha256}`, qualified on a real "no GPU" answer without consuming the run.
6. Before dispatch, SR5-01 and SR5-02 settled as procedure or code; the ledger reservation read and its cap confirmed.
