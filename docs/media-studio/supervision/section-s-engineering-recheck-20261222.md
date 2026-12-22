# Section S engineering: independent re-check (Thakurda f01s008 shot 4, one run, two candidates, 1344×768)

Written 22 December 2026 by the independent code reviewer of the section S register (rounds 1 to 6), who made none of
the code. It covers the uncommitted working tree on top of `3cc32da6`, and it judges item 3 against the owner's
decision of the same day (`docs/media-studio/OWNER_AMENDMENTS_20261222.md`, section AK), not against root's earlier
provisional ruling. All probes used synthetic titles, fake clocks and a fake `colab`. No provider was contacted, no
paid call was made and nothing was fixed. Two public sources were read: the model repository's file list, and the
source of the vendor's packages.

**Verdict: FIX FIRST.** The size, the pin, the importer, the six attempts and the one-build rule are sound. The run
must not be built or dispatched yet. On this route nothing on the runtime side ends the runtime, generation goes on
when the runtime is not identified, an uncertain runtime can be closed at 0 units, and the reservation is not the
worst case. The build is the reservation and cannot be repeated, so SRE-01 to SRE-08 come before the build.
Nothing here approves media, a dispatch or a spend.

## Bytes read

| File (under `skills/earnalism-audiovisual/software/`) | sha256 |
|---|---|
| `tests/test_section_s_cli.py` | `c963182e13fa34bf9de76a5da6d20e87cac34707f1a8a1d542aa047484db4f61` |
| `tests/test_thakurda_section_s_job.py` | `bea730f104c38bdc1d95d052619b199d3221add392531a2f4b535a6f5d6a79b5` |
| `tests/test_colab_section_s_allocate.py` | `b1f6ad5e58a9bb7bdea4723a7b2970a227f1429f493256d6f8f688661b4108d1` |
| `tests/test_section_s_adopt_sources.py` | `f59d960d85ea35c6664d8c40c68a012db880dd9ff19b7a4a3ad2c5e6257e450d` |
| `eav/colab_jobs.py` | `a1887e31d38b4edff94a2fff8c6ef5494288d043b0a5ab335c4665b9f8b8e5be` |
| `eav/importer.py` | `303482eb593e762bada3900f1c2129cd11b01879115fca4d8d143609752b2b59` |
| `eav/cli.py` | `341066a58db906ae412062adfb9d86ee375eed3b71f98c8b03f0e5b2a1c66477` |
| `scripts/colab_section_s_allocate.py` | `b0965a320b0eee53b3e97234e2857692cbe152f4a1e94ad0479ccd030a59b82c` |
| `scripts/colab_cli_job.py` (unchanged since the last review) | `ba1938f90c8a4a2f3b0764115ab1cfdf82ae131b0de417fe4f1acd4137333cb5` |

The hashes were the same before and after the probes. The mirror under `.agents/` still holds the older files; the
integration owner has to bring it level.

## Findings that must be fixed

### SRE-01 (P1, OPEN): nothing on the runtime side ends the runtime

- **What happens.** The notebook's hard stop calls `runtime.unassign()`. On the command-line route
  `scripts/colab_cli_job.py` replaces `google.colab` with its own stand-in, whose `unassign()` "does not delete the
  VM". It only ends the cells. Only the driver on the owner's computer runs `colab stop`.
- **Failing input.** The driver is killed while the cells run (computer asleep, power, a kill). Probe: `exec` and `stop`
  both interrupted, so no stop was made and no stop event was written. The runtime keeps accruing until Colab itself
  ends it, and no such limit is recorded or guaranteed.
- **Against section AK.** "An enforceable maximum execution lifetime" and "a tested automatic termination mechanism
  independent of the primary production worker" are both missing.
- **The driver's own limit is not a cap.** It gives up on `colab exec` after the job's deadline + 60 + 1,800 s. That is
  an application timeout, which the owner says proves nothing about the runtime.

### SRE-02 (P1, OPEN): generation goes on when the runtime is not confirmed

Each case below allocated with exit 0, wrote the start mark, and then ran `--execute` to exit 0:

| Listing after READY | Control | Generation |
|---|---|---|
| no runtime listed | not observed | **ran** |
| two runtimes listed | not observed | **ran** |
| HTTP 200 with an empty body (unreadable) | not observed | **ran** |

`positive_control` returns a verdict that no caller uses, and `section_s_colab_ready` does not look at it. The owner
did not approve this path. Required: no staging and no execution without a confirmed identity (SRE-03).

### SRE-03 (P1, OPEN): the runtime is counted, not identified

- One runtime that is somebody else's satisfies the control. Probe: the listing held only another runtime, and
  `observed` was recorded as true.
- The record holds the job name and a hash of the "READY" text, but not which runtime was assigned. `colab stop -s NAME`
  resolves the name through the vendor's local session file.
- A unique identity exists. The vendor's reply to an assignment, its local session entry and every listed assignment
  carry the same `endpoint`, and `colab stop -s` also accepts an endpoint.

### SRE-04 (P1, OPEN): an uncertain runtime can be closed at 0 units

`eav close JOB --units 0` returned 0, marked the run `spent` and settled the reservation at 0 in both of these cases:

- the only attempt was UNKNOWN (the request timed out), so a runtime may exist;
- `colab stop` had failed and the listing after it still counted a runtime.

Section AK: "retain the financial reservation and classify the runtime state as unresolved". There is no unresolved
state in the register or the status line. A failed stop is only printed and written as an exit code.

### SRE-05 (P1, OPEN): the reservation is not the worst case

- **Rate.** 3.48 CU rests on 4.5 CU an hour, measured in the November film pilots. The job needs 70 GiB, so it needs the
  80 GB A100. The only figure the repository holds for that card is about 7 to 9 CU an hour (`decisions.jsonl` of the
  title, line 471, other users' measurements). `colab-operations.md` line 97 calls the ordinary Colab A100 a 40 GB
  card. No rate of our own exists for the 80 GB card.
- **Time.** 2,783 s starts at the clock cell. The provider's wait, the start mark, the control reading, staging, the
  upload and the stop are outside it, and SRE-01 means that even the 2,783 s does not end the runtime.
- **Effect.** 2,783 s at 9 CU an hour is 6.96 CU, twice the reservation. With 900 s before generation and 420 s for
  upload and confirmed termination (4,103 s) it is 10.3 CU.
- **Settling.** A close at 6.0 CU over a smaller reservation was accepted, because only the title cap is checked.

Required: reserve the enforced lifetime (SRE-01) times a rate stated for the 80 GB card, with its source. The code
already refuses a larger area and a missing size, revision, file count or manifest digest; all five probes refused.

### SRE-06 (P1, OPEN): the void is closed even after six conclusive refusals, and open without a control

- **Too strict.** With `--positive-control first-allocation` the provision event refuses a void for good. That
  contradicts "preserve the existing evidence-backed void procedure".
- **Too loose.** Without the provision the same six refusals void the run although no positive control was ever read.
  The test `test_the_same_evidence_voids_a_run_that_carries_no_provision` fixes that behaviour in place.
- **What a conclusive refusal needs**, all four:
  1. exit 1 with the one HTTP 503 line, with the vendor's retries off. This alone is not enough: the vendor's own code
     treats 502, 503, 504 and a read timeout as uncertain and re-reads the assignment before asking again;
  2. a readable empty listing at least 30 s later;
  3. a readable empty closing listing;
  4. proof that this reader (same client hash, same SDK version and hash, same API route) counts a runtime that exists.
- **When no control has been read.** The six refusals are complete but not yet conclusive. The run holds with its
  reservation, and the void is **pending**, not impossible. A control read later from any runtime that is authorised for
  its own reason, on the same reader, completes the evidence. A fresh empty listing is then read before the void.

After a void the code waits. It starts no RunPod job by itself, which is what the owner asked for.

### SRE-07 (P2, OPEN): a stopped session can be marked, staged and executed

- `--stop`, then `--execute`: exit 0, order `new, stop, exec, stop`. `section_s_colab_ready` still said ready.
- A refused start mark stops the session. The same `--allocate-only` command run again then wrote the start mark for
  the stopped session and advised staging and execution. `--execute` followed with exit 0.

The vendor's `exec` ends with "not found" when its session is gone, so no second runtime is expected. The one run would
still be consumed with nothing made. Required: any stop event closes the mark, staging and execution for good.

### SRE-08 (P2, OPEN): two executions can begin at once

Two `--execute` calls with different `--out` folders both passed the check and both ran `colab exec`. The
check and the begin event are not under the title lock. The attempt file on the runtime should stop a second
generation, but the first call's stop would end the session under the other. Required: check and write the begin event
in one locked step.

### SRE-09 (P2, OPEN): a finished picture is lost when the job is cut off

The upload is one PUT after both pictures. A hard stop reports "nothing was uploaded", and the picture already made goes
with the runtime. Section AK asks to preserve completed work where safe. Required: upload after each picture, marked
INCOMPLETE. The importer must keep holding such a set; it does today for a missing picture.

## Findings that need not stop the build

- **SRE-10 (P2, named limit): the code does not know which item hashes were approved.** The approval command took the
  delivered, uncorrected words for both variants when the request stated their hashes. The two approved hashes stand
  only in a test and in the plan read. Before the build, root must compute both item hashes of the exact spec and
  compare them with `89f43c78…52f6` and `375f1451…837e`. I computed them for the literary branch's current
  `edit.UNAPPROVED.json` (sha256 `28cd08c5…afc5`): both match. A constant in the code would be better.
- **SRE-11 (P3): makers and approvers are compared by name.** Same or contained names are refused in any case. "codex" as
  maker and "chatgpt" as approver passed. The code says that it cannot know who is at the keyboard.
- **SRE-12 (P3): a write error after an allocation reads as a refusal.** When the control event could not be written
  the driver printed "Refused: OSError" with exit 2, although a GPU was allocated and accruing. The message must say so.
- **SRE-13 (P3): `eav close` says that a refused run ran.** After six refusals the close at 0 prints "it ran but is not
  imported". This is the sibling of SR5F-01 for a run that was held rather than void.
- **SRE-14 (P3): the API route is not recorded.** `--public-api` reads another listing service. The route used must be
  in the start, control and closing records, and equal in all of them.
- **SRE-15 (P3, wording): whose rulings.** The three marked passages in the criteria say "Ruling (independent read)".
  They are not presented as the owner's, but the file does not say that root adopted them. One sentence settles it.
- **SRE-16 (named limit): memory.** A card under 70 GiB is refused after the start mark, before any download. That
  consumes the run. The record holds one 80 GB answer to this request; a 40 GB answer is possible.

## Answers to the ten questions

1. **Size: holds.** Ten wrong, malformed or missing sizes were refused at build with nothing reserved. The importer and the
   notebook refuse the square, the turned and the rounded sizes. An ordinary edit job still refuses a native size.
2. **One run: holds for builds and requests.** After six refusals, after UNKNOWN and after a close, no second request was
   made; after six refusals and after a close, no second build passed on either route. A build without both approvals, or
   with one, is refused with an empty ledger. The gaps are SRE-07 and SRE-08.
3. **No-void and continue: both depart from the owner's text.** See SRE-01 to SRE-06. Attempts never exceeded six. In my
   run each request began 440 s after the one before, and the client enforces at least 210 s after each confirmation.
4. **Listing: holds.** An empty HTTP 200 at each of the eight readings gave exit 2, no outcome file and no further
   request. Nine malformed readings all read UNREADABLE.
5. **Pin before the start mark: no safe check on the runtime.** Any command there is already an execution on a paid
   runtime. The free check is from outside, and I made it: at revision `6f3ccc0b…2cb9` the public repository
   holds exactly the 35 pinned files (57.7 GB). The 11 large files match by the hub's recorded sha256, and the 24 small
   files match by download and hash. Repeat the metadata check on the day. A corrupted download would still consume the
   run; one bounded re-download of a mismatching file before the claim is recommended.
6. **Importer: holds.** A third picture, a missing picture and a changed picture were held. A good import wrote nothing
   under `film/`, and a second import was refused.
7. **Money: does not hold.** See SRE-05.
8. **Privacy: clean.** The new driver, tests and fixture hold no private path, key, signed link or store name. The
   strings that look like them are invented and are there to prove that they do not leak.
9. **Criteria: holds.** The quoted section 4 is identical to its source, character for character. The picture size is the
   only number replaced, and the three passages say what the plan read says (file sha256 `2f6009ea…0b5f`). See SRE-15.
10. **Tests: none weaker.** One test was renamed for the new size with its checks kept. Assertion counts rose in two of
    the changed files and are equal in the third. Results are below.

## Register items

| Item | State |
|---|---|
| SR5F-01 (the zero close of the void run said it ran) | **FIXED**; three tests cover it. SRE-13 is the remaining sibling |
| SR5E-04 (time of the preliminary reading) | OPEN, P3, client unchanged |
| SR5E-07 (same distribution seen twice) | OPEN, P3, client unchanged; it refuses, which is the safe direction |

## Can the runtime end itself?

**Yes, by a supported function, but it is unproven on this route.** The vendor's public `google.colab.runtime.unassign()`
sends one local HTTP POST to the address in the runtime's `TBE_RUNTIME_ADDR` and then tells the browser to disconnect.
The POST needs no notebook and no sign-in. A separate process on the runtime can therefore make it after a fixed time,
whatever the notebook kernel or the owner's computer does.

- **Offline tests can show** that the process outlives the kernel, fires at an absolute time, sends exactly one kind of
  request to that address, retries within a bound, and cannot be moved later by the worker.
- **Only a live run can show** that the variable is set in a session made by `colab new`, that the POST is accepted
  there, that the assignment then leaves the listing, and that units stop.

The live proof does not need section S. Another Colab job that is already authorised for its own reason can carry the
same watchdog and give the listing's positive control as well. A session started only for this test is a new
allocation, which root must first find inside an existing authority. **Until that proof is on record the stop-and-reconcile
rule stands, and section S is not dispatched.**

## Required changes

1. **Identity.** After READY, read the session's `endpoint` from the vendor's local entry for this job name. Record only
   its sha256. Then read the listing with the guarded reader and require exactly one runtime with that same endpoint.
   Every stop first proves that match and stops by endpoint.
2. **Gate.** Staging and execution need, in the record: a confirmed identity, an armed watchdog, an open reservation that
   covers the enforced lifetime, no stop event and no begin event. A missing one means no generation.
3. **Watchdog.** A separate, detached process on the runtime, started by its own first command before any download. It
   takes an absolute end time counted from the allocation request, POSTs to the vendor's address, and answers with a
   receipt (process id, end time, address present). No receipt, or no address: stop and reconcile. The order of limits is
   the notebook's stop, then the watchdog, then the driver's timeout.
4. **Second line.** A separate process on the driver's computer that stops the identified endpoint at the same end time
   if no confirmed stop is on record. It adds to the watchdog and never replaces it.
5. **Monitoring recovery.** A failed reading is repeated read-only, at most five times, 30 s apart, and never past the end
   time. It may not allocate, execute, stage or restart. If it still fails before generation: no generation, stop if
   identified. If it fails during generation: let the watchdog's end time stand, keep uploaded work, then stop and verify.
6. **Termination.** Confirmed only when a readable listing from a reader with a positive control no longer holds the
   endpoint. An exit code or a timeout is not enough.
7. **Unresolved state.** An UNKNOWN allocation or an unconfirmed termination sets `unresolved` in the register. Close,
   void, fallback, build, staging and execution then refuse, and the reservation stays open. Only a recorded
   reconciliation with its evidence leaves that state.
8. **Void.** Replace "never" with "pending until a positive control of the same reader is on record", and require that
   control for every void (SRE-06).
9. **Reservation, stop, begin, partial upload.** As in SRE-05, SRE-07, SRE-08 and SRE-09.

## Offline failure-path tests I want to see, and will then run and attack

| # | Path | Must hold |
|---|---|---|
| 1 | Allocation answer unknown (502, 504, 412, traceback, READY beside an error) | `unresolved`, reservation open; close, void and fallback refuse |
| 2 | Allocation request times out | the same, and no second request |
| 3 | Listing unreadable: before the start, after each refusal, at the close, at the identity check, during generation, after the stop | each ends in its own named state; none reads as empty |
| 4 | Two runtimes listed after READY | no generation; only the matching endpoint is stopped, the other is untouched |
| 5 | No runtime, or only another's, listed after READY | no generation, nothing stopped, `unresolved` |
| 6 | Driver killed before arming, after arming, mid-generation, and between `exec` and `stop` | after arming, the watchdog still fires at its time in a real separate process |
| 7 | Kernel killed mid-generation | the watchdog survives and fires |
| 8 | Watchdog fires with one picture done | that picture is in the store, marked INCOMPLETE, and is held by the importer |
| 9 | Watchdog's POST refused or its address missing | bounded retries; at arming time a missing address means no generation |
| 10 | Stop refused, stop times out, stop exits 0 with the endpoint still listed | `unresolved`, reservation open |
| 11 | Stop asked for an unidentified or different endpoint | refused, and no stop command is run |
| 12 | Duplicate start, two executions at once, execute after stop, mark after stop | one start and one begin event; everything else refuses |
| 13 | Six refusals with no control; then a control from the same reader; then one from another SDK, client or route | void pending; then accepted; then refused |
| 14 | Reservation below lifetime × rate, or a rate with no source for the 80 GB card | the build refuses and nothing is written |

## Tests run

One file at a time, in the live tree, without cache files:

| Section S set (seven files) | Passed | Subtests |
|---|---|---|
| test_thakurda_section_s_job | 111 | 257 |
| test_section_s_cli | 116 | 120 |
| test_section_s_adopt_sources | 26 | 23 |
| test_colab_section_s_allocate (new) | 52 | 40 |
| test_colab_cli_job | 73 | 56 |
| test_budget | 69 | 0 |
| test_importer | 43 | 15 |
| **Total** | **490** | **511** |

| Ordinary paths | Passed | Subtests |
|---|---|---|
| test_cli | 171 | 10 |
| test_colab_jobs | 148 | 69 |
| test_edit | 52 | 41 |
| test_edit_resume | 18 | 2 |
| test_exchange | 28 | 0 |
| test_modal_run | 65 | 5 |
| test_adopt | 23 | 0 |
| **Total** | **505** | **127** |

No failure. The first run of `test_cli` was slow in its film renders and I stopped it; the count is from a complete
second run with six workers. The gate files, which another worker was editing, were not run.
These tests pass on code that has the faults above, because several of them assert the behaviour that section AK
does not approve. They have to change with the code.

## Not established

- Anything live: the listing on the real account, the watchdog, the 80 GB card's rate, and whether such a card is given.
- The neighbour crop (sha256 `014e6dd9…6aeb7`) is not in this checkout and not on the literary branch. The build needs it.
- The two approved plans and their binding do not exist yet, so no real build was tried.
