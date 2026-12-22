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

# Second re-check after the AK revision

Written 22 December 2026 by the same independent reviewer, who made none of the code. Synthetic titles, fake clocks, a
fake `colab`, and real local watchdog processes against a loopback server. No provider and no network were contacted,
nothing was paid, no ledger was written and nothing was fixed. Mutants were run on a scratch copy only.

**Verdict: FIX FIRST.** The revision closes most of the first re-check, and the watchdog itself is sound offline. Five
gaps remain (SRE-17 to SRE-21). Two of them break the owner's rule on uncertain runtimes. Two concern what the live
proof is worth, so they come **before the qualification job**, not only before section S. Nothing here approves media, a
dispatch or a spend.

## Bytes read

All eleven stated hashes matched before the work: `scripts/colab_section_s_allocate.py` `9bb45a78…f940`,
`eav/colab_jobs.py` `db1f1327…a2ef`, `eav/cli.py` `8d7cb00e…349f`, `eav/importer.py` `acc68b34…8f64`, the four test
files, the `28cd08c5…` fixture, `rates.json` `fde0ce85…ceab`, and the unchanged client `ba1938f9…3cb5`.
The older fixture `…-9f44b1b2.json` is **still needed**: `test_thakurda_section_s_job.py` reads it in four places (the
model file list, and the proof that the delivered, uncorrected items are refused). Keep it and commit it with the tests.

## New findings

### SRE-17 (P1, OPEN): one empty listing right after an unknown request clears "unresolved"

- **Case A.** The reader's control is on record, as it always is after a qualification. The one request times out:
  `ALLOCATION_UNKNOWN`, and a close at 0 is refused. `--reconcile` at once reads an empty listing and records a
  termination. The timed-out request then completes and the runtime appears. Close at 0 units: **accepted**, run spent.
- **Case B.** The driver is killed during `colab new`: `ALLOCATION_NOT_CLOSED`, then `--reconcile`, then a close at 0:
  accepted in the same way. The `colab new` process may still be running then.
- **Why it matters.** That late runtime has no watchdog, and the second line ends on an unknown answer. An empty listing
  seconds after a timeout shows that nothing is listed yet, not that nothing was allocated. The owner: "Do not treat an
  unknown allocation outcome, timeout … as a confirmed refusal" and "retain the financial reservation".
- **Required.** For a runtime that was never identified, accept a termination only on at least two readable empty
  listings by the controlled reader, apart from each other, the last one later than a stated bound after the request
  (no shorter than the 900 s request limit), and with the request's own process ended. A close at 0 after an unknown
  request needs that evidence. The evidence check must also refuse a reading older than the request or the
  identification; today it compares no times except with the control.

### SRE-18 (P1, OPEN): a runtime that missed its first identification can never be ended by this code

- **Case A.** After READY the connection fails. The arm command gives no receipt and the five identity readings fail.
  The listing then comes back and shows this job's own endpoint. `--stop`: "UNIDENTIFIED_RUNTIME", no stop command.
  `--reconcile`: refused. `--allocate-only`: refused. `--second-line` after the end time: no stop. The runtime stays.
- **Case B.** The driver is killed between READY and arming. The second line waits for the end time, finds no identity
  on record, and stops nothing. It never tries to identify.
- **Why it matters.** One network failure causes both misses, so this is not a rare coincidence. The runtime then has no
  enforced end and can outlive its reservation.
- **Required.** Allow a later identification **for stopping only**, by the same rule (local entry's endpoint hash among
  the listed ones), in `--stop` and in the second line. It must never reopen marking, staging or execution.

### SRE-19 (P2, OPEN; before the qualification): the live proof accepts a runtime that ended by itself

The qualification's runtime was made to vanish right after the control reading, long before the end time, with no
watchdog acting. Result: exit 0, "WATCHDOG PROVEN LIVE", proof and settlement written. The driver reads nothing between
the control and the end time. The whole gate rests on this proof. **Required:** a readable listing that still holds the
endpoint shortly before the end time (no more than about 45 s), kept in the proof and checked by the proof check.

### SRE-20 (P2, OPEN): execution does not check the runtime again

- After marking and staging, the local session entry was changed to another runtime. `--execute` began and ran the job
  through the session name, so on a runtime that was not identified. The stop then refused, correctly.
- With the runtime already gone from the listing, `--execute` still began and spent the run.
- **Required:** straight before the begin record, the local entry's hash must equal the identity and one guarded reading
  must show that endpoint as the only one. Otherwise nothing begins.

### SRE-21 (P2, OPEN; before the qualification): the proof does not cover how the watchdog is started

The proof binds the watchdog's source, but not the arm cell that starts it. The arm cell was changed after the proof so
that the watchdog no longer gets its own session (that mutant dies with the kernel). Allocation, gate and mark still
passed. A receipt with `already_armed` also reports the hash of the new text, not of the process that runs. **Required:**
bind the arm cell's template (with retries and gap) into the proof and the receipt, and store the source hash in the
lock.

### Smaller findings

- **SRE-22 (P3): three tests are thinner than they look.** See the mutants below. The clock guard has no test at all.
- **SRE-23 (P3): two loops have no bound.** After "monitoring lost" the driver goes on reading every 30 s (41 failed
  readings in a row in my run), against "at most five". A second line whose driver died during `colab new` was still
  polling after 20 simulated hours. All of it is read only.
- **SRE-24 (P3): the status misleads after a stop.** After a verified stop before execution it says "attempt_started",
  whose hint is to stage and execute. After a wrong card it says "a Colab runtime may exist; reconcile", although the
  termination is on record.
- **SRE-25 (P3): "alive" is true for a dead process that was not yet collected.** I killed a watchdog and armed again:
  the receipt said alive and already armed, and nothing fired. This needs a resume after a lost arming record. A check
  of the process state closes it.
- **SRE-26 (P3): the route is compared with the proof, not with the start record.** An allocation started on one route
  was finished on the other, with a proof on record for each.
- **SRE-27 (named limit): the reservation is the worst case only when the watchdog is armed.** After an unknown answer a
  runtime may exist with no watchdog. No code here can bound it. A person must look at the account, and the owner should
  know this before the dispatch.

## Earlier findings

| Item | State | Basis |
|---|---|---|
| SRE-01 nothing ends the runtime | **FIXED offline, UNTESTED live** | real process survives the kernel's death and fires on time; SRE-18 is the remaining path |
| SRE-02 generation without confirmation | **FIXED** | none, two, another's and unreadable: no execution |
| SRE-03 counted, not identified | **FIXED** at the mark; SRE-20 at execution | endpoint hash; stop by endpoint |
| SRE-04 uncertain runtime closed at 0 | **OPEN in part** | fixed after a failed stop; reopened by SRE-17 after an unknown request |
| SRE-05 reservation | **FIXED** | see "Reservation" |
| SRE-06 void | **FIXED** | pending without the same reader's control; four other readers refused |
| SRE-07 use after a stop | **FIXED** | mark, stage and execute refuse |
| SRE-08 two executions | **FIXED** | without the lock the test fails |
| SRE-09 finished picture lost | **FIXED** | partial upload marked INCOMPLETE and held. Its 600 s timeout runs inside the job's own time |
| SRE-10 approved hashes in code | **FIXED** | both item hashes and the spec hash are constants |
| SRE-11 names compared as text | **OPEN**, P3, unchanged | |
| SRE-12 write error reads as refusal | **FIXED** | it now says that a GPU is accruing |
| SRE-13 close says "it ran" | **FIXED** | |
| SRE-14 route not recorded | **FIXED**; SRE-26 remains | |
| SRE-15 whose rulings | **FIXED** | the criteria say that root adopted them |
| SRE-16 card under 70 GiB | **named limit** | refused before the mark now, but the run is still consumed |
| SR5E-04, SR5E-07 | **OPEN**, P3 | the client is byte-frozen |

## The 14 failure-path tests, attacked

All 14 pass (53 subtests). Tests 6, 7 and 9 use real processes. The others drive the real driver and library with a fake
`colab` and a fake listing.

| Mutant asked for | Killed by |
|---|---|
| arming removed: the cell starts nothing | 6, 7, 9 |
| arming removed: the step is skipped | 3, 6, 9, 10, 11, 12 |
| two runtimes accepted | 4 |
| unreadable listing read as empty | 3, 13 |
| 502 counted as a refusal | 1 |
| stop of a different endpoint | 11 |
| stop of an unidentified runtime | 5, 11 |
| stop by name | 3, 4, 6, 9, 12 |
| reservation shortened; its check removed | 14; 14 |
| second execution; begin without the lock | 6, 12; 12 |

Also killed: exit code taken as termination (3, 4, 6, 9, 10, 12), no stop after execution (3, 6), end time counted from
now (3, 6, 10, 11, 12), own session removed (7), signals not ignored (7), no retry bound (9), void without control (13),
stop not blocking (12), unknown not unresolved (1, 2, 3), unconfirmed stop not unresolved (3, 10).

**Survivors of the 14:**

- Killed by another test in the same file: no second line, no exclusive lock, end time unchecked, clock difference
  unchecked, proof dropped from the gate, gate ignores arming, termination without a control.
- **Survived the whole file:** the clock guard removed. Direct check: with the clock set back one hour the shipped
  watchdog fired at its time, and the mutant had not fired four seconds after it.
- Also survived, but each is covered by a second check: the gate ignores a missing address (then nothing is alive
  either), and the guarded reading ignores "readable" (then the count is missing).

**My own cases:**

| Case | Result |
|---|---|
| receipt with a later end time, a stale one, a dead process, no process id, or a clock too far off | no generation, verified stop |
| the right endpoint listed twice | unreadable, no generation, nothing stopped |
| driver's clock two hours forward | execution refused |
| driver's clock two hours back | execution goes on; the watchdog's end time does not move, and the termination stays unproven |
| restart between arming and marking | resumes without a request, end time unchanged |
| partial upload refused or cut off | the job goes on |

## Independence of the watchdog

- **From the driver: yes.** Once started it needs nothing from the driver's computer.
- **From the worker: yes against failure, no against intent.** It has its own process and session, survives the kernel
  and the usual signals, and its end time cannot be moved by arming again. The worker has the same rights on the
  machine, so code that set out to kill it could. The job's code does not touch it.
- **The second line is worth nothing when the runtime was not identified** (SRE-18). When it was identified, the second
  line stops it 60 s after the end time, if the computer is awake and connected. A restart of the computer ends it, and
  a resumed driver does not start a new one.

**Only a live run can show:** the address variable is set in a session made by `colab new`; the call is accepted; the
runtime leaves the listing and units stop; the local entry and the listing hold the same endpoint text; `colab stop`
matches an endpoint; a detached process outlives a finished `colab exec`; an 80 GB card is offered, and at what rate.
The CPU qualification shows the first three, except that units stop, plus the endpoint text and the detached process.
It does not show `colab stop`, because it passes only when no stop is used.

## The maker's choices

| Choice | Ruling |
|---|---|
| unresolved derived from events | **confirmed**: a killed driver leaves the right answer. SRE-17 is about the evidence that clears it |
| watchdog armed before the identity check | **confirmed**: the call can end only the machine it runs on |
| qualification as an ordinary ledger row plus event | **confirmed**: it keeps section S's authority tag closed |
| settled at the full reservation | **confirmed** |
| a failed mark write resumes, a gate refusal stops | **confirmed** |
| `already_armed` accepted at the enforced end time | **confirmed with SRE-21 and SRE-25** |
| no cancel path for an unused qualification | **confirmed as a small limit**: 0.015167 CU stays reserved |
| a refused qualification stays unresolved | **confirmed**: that reader has no control yet |

## Reservation

900 + 2,783 + 120 + 300 = 4,103 s; at 9 CU an hour that is 10.2575 CU. Recomputed with the shipped function on the real
`rates.json`. A figure of 10.257 was refused. The 4.5 key is unchanged. The build applies the title's limit
through the ledger, and the budget tests pass. **Against HEAD the file also carries the uncommitted size and model pin
entries** in the `edit` block, which I read in the first re-check; nothing else changed. No code in scope writes an account
balance.

## The stop before generation

Confirmed in code and by two runs. After a verified stop before any begin record (wrong card, or a stop by hand):

- the register still says `built` (gate refused before the mark) or `attempt_started` (stopped after it), and the
  reservation is open;
- another allocation, a second build and the RunPod build are refused, and nothing is voided;
- a close at 0 is refused; a close at real units is accepted and marks the one run **spent**.

I propose no void for this case. The question is the owner's.

## The qualification job

One `colab new` with no accelerator, the arm cell, and listings. It downloads nothing, generates nothing and touches no
approved item. Its purposes are the reader's control and the watchdog proof. 780 s at 0.07 CU an hour is 0.015167 CU.
The real run is refused without a proof on record for the same client, SDK, route and watchdog source. Two points for
root: **it is a Colab allocation**, so root must name the authority it runs under, since section AK says "Do not start
additional Colab allocation attempts"; and nothing limits how many differently named qualifications can be made.

## Regression

One file per run in the live tree. Passed, in the maker's order: 93, 129, 122, 26, 73, 43, 148, 69, 52, 18, 28, 65, 23,
171, 15. **All fifteen equal the maker's counts, with no failure.** `test_cli` ran with six workers.
I read the changes to the tests that existed before. Each changed assertion now demands what section AK requires or the new
size, and none is weaker. The six refusals must now first be shown pending, and only then accepted. The driver's test
file is not in git, so I compared it with my notes of the earlier version and not line by line.

## Order of work

1. SRE-19 and SRE-21, then the qualification under a named authority.
2. SRE-17, SRE-18 and SRE-20, each with a test that fails on today's code; also a test for the clock guard.
3. The P3 items when convenient.
4. A short re-check of the changed bytes. A change to the watchdog or the arm cell after the qualification needs a new
   proof.

# Third re-check (SRE-17 to SRE-21)

22 December 2026. Same independent reviewer, same rules: nothing fixed, nothing committed, no network, no Colab call,
synthetic titles only. Nothing here approves media, a dispatch or a spend.

**Verdict: FIX FIRST.** SRE-19, SRE-20 and SRE-21 are fixed. SRE-17 is fixed for an unknown answer and open for a
confirmed allocation that was never identified. SRE-18 is fixed for the cases I named, but the later identification can
stop a runtime this job did not start (new finding SRE-28, a blocker).

**The CPU-only qualification may be prepared on these bytes.** It never uses the later identification, and it refuses a
local entry that existed before it. Root must still name the authority for it, because it is a Colab allocation.
The proof stays valid through the changes asked for below only while the watchdog text, the arm cell, the client, the
SDK and the route stay the same.

All six stated hashes matched: driver `d03ef33e…`, library `25bec179…`, driver tests `b7da600b…`, job tests
`5dc25b47…`, CLI tests `b7a4e31b…`, client `ba1938f9…` (unchanged).

| Finding | Class | Evidence |
|---|---|---|
| SRE-17 | **OPEN in part** | After a timeout or a driver killed in `colab new`, no empty listing closes anything, at once or later. After a READY answer with no identification, one empty listing still does (below). |
| SRE-18 | **FIXED as named; the fix opens SRE-28** | `--stop` and the second line now end a runtime that missed its first identification. It never opens mark, stage or execute. |
| SRE-19 | **FIXED** | A runtime gone before the end time gives no proof. The check needs it listed at most 45 s before the end. |
| SRE-20 | **FIXED** | A changed or missing local entry, a missing runtime, a second runtime, an unreadable or stale listing: nothing is begun. |
| SRE-21 | **FIXED** | The proof binds the arm cell. The lock and the receipt give the hashes of what runs. |

## SRE-28 (P1, new, blocker): the later identification can stop another session and then record a termination

It trusts whatever endpoint the local entry holds at that moment. It checks neither that the entry came from this job's
request nor that it agrees with what is already on record. Four probes ran the real driver against the fake provider.
In each, the stop command named the other session's endpoint, a termination was recorded, "unresolved" was cleared and
a settlement at 1 CU was accepted.

1. **It contradicts the record.** READY; the first identity record stores this job's own endpoint hash, unmatched
   because the listing was unreadable. Later the local entry names another runtime and both are listed. `--stop` ended
   the other one. This job's own runtime was still listed when its termination was recorded.
2. **The same, unattended.** The second line did it by itself at the end time.
3. **Stale entry.** An entry of this name existed before the allocation. `--allocate-only` did not refuse it (the
   qualification does). The request timed out, the old endpoint was live again in another session, and `--stop` ended it.
4. **Entry replaced after an unknown answer.** Another session under the same name was stopped, while the late runtime of
   the real request stayed listed.

Each needs an unusual event: an edited or replaced entry, or a reused endpoint. The owner's rule has no such exception:
"Never terminate an unrelated or unidentified session." Attacks that failed: two runtimes with no local entry; a runtime
gone between identification and stop (no stop command ran); an entry edited after the stop identity was recorded
(refused as STOP_TARGET_MISMATCH).

## SRE-17, the open part (P1)

The driver was killed just after READY, or arming failed and the listing lagged through the five identity readings. One
`--reconcile` with an empty listing then recorded a termination, and a settlement at 1 CU was accepted. When the runtime
was listed afterwards, `--stop` and the second line both answered "already on record", ran no stop and exited 0. In
these runs no watchdog was armed, so nothing bounded the runtime. My earlier requirement covered every never-identified
runtime. The maker's own rule ("nothing is listed yet, not that nothing was allocated") applies here too.
Whether the provider's listing really lags after READY is not known offline.

## The three choices

- **(a) No code path for a person's check; the second line exits 0 after an unknown answer: accepted.** The second line is
  started detached with its output discarded and its exit code read by nobody. No other caller exists. The record was
  byte for byte the same after that exit, and the state stayed ALLOCATION_UNKNOWN.
- **(b) Wider later identification: rejected** (SRE-28).
- **(c) A start with no answered attempt counts as unknown: accepted.** It can hold the reservation for ever: three
  days later every step still refused and no code path led out. That is what "retain the financial reservation" asks. It
  can also happen when no request left. The way out is the owner's decision, and the runbook should say so.

## Regression, mutants, old schemas

- One file per run in the live tree, no failure: driver tests **102**, job tests **129**, CLI tests **122**,
  `test_colab_cli_job` **73**, `test_colab_jobs` **148**, `test_title_literals` **15**.
- The 14 AK failure-path tests pass (scratch copy of the same bytes).
- 23 single changes on a scratch copy: 20 were caught, among them at least one for each of the five fixes. **The clock-guard
  test fails without the guard.** Three survived the whole driver test file: the driver's own listing check before a stop
  identity (harmless, the library refuses it too) and the two schema checks.
- A /1 proof, with the old body or the new one, was refused. A /1 receipt was read as no receipt: no mark, no
  generation, and the identified runtime was stopped. The code is right, but **no test covers either refusal** (P3).

## The right course

Keep the plain stop-and-reconcile rule for every runtime without a matched **first** identification, and drop the automatic
path there. Do not try to repair the later identification a second time. This is mostly removal:

1. Remove the later identification from `--stop` and the second line. With no first identity: no stop command, state
   unresolved, reservation open, and a person ends the runtime in the account.
2. Never record a termination for a runtime that was never identified, whatever the answer to the request was.
3. Refuse `--allocate-only` when a local entry of this job's name already exists, as the qualification does.
4. Turn probes 1 to 4 and the two SRE-17 runs into tests. Add the two /1 refusal tests.

The automatic path for an identified runtime (watchdog, second line, stop by endpoint, verification) held in every probe and
should stay. The cost is a named limit: a runtime that was never identified is bounded by its watchdog if that was armed,
otherwise only by a person. The changed bytes need one short check of these four points. Until then the real run is not
dispatched.

# Fourth check (removal of the later identification)

22 December 2026. Same reviewer, same rules. **Verdict: FIX FIRST.** One blocker is left, on one path: the resume.
Bytes: library `7b83b285…`, driver `b233b2f2…`, driver tests `4e670b61…`, client `ba1938f9…` unchanged. The watchdog text
`44609f51…d669` and the arm cell `356b9f46…8d26` did not change.

- **SRE-17: FIXED.** After READY without identification, no listing is a termination. Both open runs now stay without one,
  and settlement at 0 and at 1 CU is refused.
- **SRE-28: OPEN.** The four earlier probes are closed: no stop command, no termination, and a stale entry refuses the
  allocation. `identify_for_stop` and `record_section_s_stop_identity` are gone. But `--allocate-only`, run again after a
  driver was killed between READY and its identity record, makes the first identification late and by the same means.

Probes of the resume (killed after READY, local entry then replaced by another session's):

| Listed at the resume | Result |
|---|---|
| Only the other session | Exit 0. The arm cell ran on it, it was recorded as this run's sole runtime, and the start mark was written. `--execute` then ran the job on it and stopped it; a termination was recorded and 1 CU accepted. |
| Both | It was identified, then **stopped**. A termination was recorded while this job's own runtime was still listed. |
| Only the other, killed after arming | The watchdog record was this job's runtime's, the identity was the other's. Marked, executed, stopped. |
| Only the other, with `--reconcile` run before | The same as the first row: that reading does not block the resume. |

If `--stop` ran first, the resume refused, because RUNTIME_NEVER_IDENTIFIED was on record. The stale-entry check does not
help here, since the entry is replaced after the request. The resume can also put a watchdog on the other session, which
would end it at the end time.

**The safe rule.** A resume may finish only what a matched first identity already on record allows, that is, the start mark.
Without one it runs no arm cell, writes no identity, records RUNTIME_NEVER_IDENTIFIED and exits 2; a person ends the
runtime in the account. The library should enforce it too: an identity record is accepted only from the driver run
that made the request. The message "Run --allocate-only again at once" must change with it, and the probes above
become tests. A kill after the matched identity is safe today: the entry was replaced, the resume kept the recorded
identity, and `--stop` then refused.

**Other points.** The stop takes the endpoint text only when its sha256 is the recorded one, otherwise STOP_TARGET_MISMATCH
with no stop command. An equal hash can name another session only if the provider reuses an endpoint. That is a named
limit, not a code fault. After a request killed before any answer, the second line only polls the record: 501 polls over
three weeks of fake time gave no command, no listing request, no change to the record and no exit.

**Tests**, one file per run, no failure: driver 108, job 129, CLI 122, `test_colab_cli_job` 73, `test_colab_jobs` 148,
`test_title_literals` 15. That the new ThirdRecheckTests fail on the previous bytes: **UNTESTED** (those bytes are no
longer at hand; my probes of the same cases did show the faults on them).

The change is strictly safer than the previous bytes, so it may be mirrored and committed as work in progress, marked not
ready for dispatch. The CPU-only qualification may be prepared: it has no resume, and the fix need not touch the watchdog
or the arm cell. Root must name its authority. Nothing here approves media, a dispatch or a spend.

# Fifth check (resume route)

22 December 2026. Same reviewer, same rules. **SRE-28: FIXED. Verdict: ACCEPT AFTER FIXES** (one small fix, SRE-29, before
the real run). Bytes: library `fe8fa4d1…`, driver `10028477…`, driver tests `c2dd6b82…`, job tests `8b7bfa9e…`, client
`ba1938f9…` unchanged. Watchdog `44609f51…d669` and arm cell `356b9f46…8d26` unchanged.

**The resume.** Eight runs: killed before or after arming; only the other session listed or both; with and without
`--reconcile` first. After each, the resume, `--execute`, `--stop` and the second line all exited 2. Nothing was armed,
marked, executed on or stopped, no termination was recorded, and the reservation stayed open.

**A second process.** The recorded token hash, a guess and no token were refused, and so was a replayed token record after
the start. A second driver racing before the start record: one request in total; the second driver identified its own
runtime and the first one refused. A foreign token left before the start: the requesting run could no longer identify its
own runtime, so nothing was generated or stopped (it fails closed).

**SRE-29 (P2, new): the entry is read too late inside the requesting run.** The driver reads the local entry after the arm
command, up to about three minutes after READY. In a probe the entry was replaced in that gap with both sessions listed:
the other session was identified, the gate refused because it was not alone, and the clean-up **stopped the other
session** and recorded a termination, with 1 CU accepted. No path of this tool can replace the entry then; it takes a
person or another program using the same session name in those minutes. That is why I do not grade it a blocker for these
bytes. It still breaks "Never terminate an unrelated or unidentified session", and the fix is small: read the entry's
endpoint hash as soon as `colab new` returns READY, use only that hash for the identity, and treat a later difference as
not identified. Add this probe as a test.

**The maker's stated limits.**

- *Forging the record file directly*: a **named limit**. The tool must hold through its normal operation and its failure
  paths. Whoever can write the record could also run the vendor's stop command.
- *Killed before arming*: confirmed. The reservation stays open and settlement at 0 and 1 CU is refused. The status message
  says HOLD and not identified. The runtime state reads "live" with no named cause until a later command, or the second
  line at the end time, records RUNTIME_NEVER_IDENTIFIED. It should say so at once (P3). Only a person can end it.

**Changed tests.** All three tighten or match the rule: AK test 06 now demands exit 2, no call and no identity in two
sub-cases; the third re-check test now demands the library's refusal and still checks a forged later identity; the
fixture appends the token record because its allocation records come first. The other 13 AK tests are unchanged, and all
14 pass. On the previous bytes the three failing-first tests fail, as do the two changed AK 06 sub-cases. Removing the
resume guard, the token check or the late-token refusal makes the new tests fail.

**Tests**, one file per run, no failure: driver 112, job 129, CLI 122, `test_colab_cli_job` 73, `test_colab_jobs` 148,
`test_title_literals` 15.

It may be mirrored and committed. The CPU-only qualification may be prepared. Before the real run: SRE-29 fixed and its
test shown; the live proof on record from the qualification, under an authority root names; and the approvals, forecast
and reservation the owner's sections S, T and AK require. Nothing here approves media, a dispatch or a spend.

# Sixth check (SRE-29 and the state label)

22 December 2026. Same reviewer, same rules. **Verdict: ACCEPT.** SRE-29 **FIXED**; the P3 on the state label **FIXED**.
Bytes: library `5d2611e8…`, driver `7cccc80e…`, driver tests `3351dffc…`; job tests `8b7bfa9e…` and client `ba1938f9…`
unchanged; watchdog `44609f51…` and arm cell `356b9f46…` unchanged.

**Probes.** The local entry was replaced after arming (one or both sessions listed) and during the identity listing. Each
time: exit 2, no identity, no mark, no stop, no termination, RUNTIME_NEVER_IDENTIFIED, and settlement at 0 and 1 CU
refused. A requesting run that died now reads as never identified at once, with nothing written.

**Limit 1: the arm command names the session by job name. It does not block a real run.** The vendor's `exec` takes only a
session name, so the driver cannot close this. I forced a swap between the driver's check and the vendor's read:

- Swap left in place: the watchdog went to the other session and would end it at the end time. This run identified
  nothing, marked nothing and stopped nothing.
- Swap undone straight afterwards: this run went on to the start mark with its watchdog on the other session. Only the
  second line would then bound its own runtime.

Both need another program to take this exact job name within that moment, the second one twice. The tool never does it.
The vendor's `new` shows no check for an existing name, so the runbook must say: **from the request until the verified
stop, nobody and nothing else uses this session name in that account or on that computer.** The job's own `exec` has the
same limit after its re-check.

**Limit 2: liveness by process id. Acceptable.** A reused id only delays the label; every settlement and gate refuses
either way. A live run wrongly read as dead gives "unresolved", which is the safe side, and the requesting run always
recognises its own id.

**Tests**, no failure: driver 114 (scratch copy of these bytes, with a faster package lookup), job 129, CLI 122,
`test_colab_cli_job` 73, `test_colab_jobs` 148, `test_title_literals` 15. Both FifthCheckTests fail on the previous bytes.

It may be mirrored and committed. No engineering finding now blocks the real run. What remains: the CPU-only
qualification's live proof under an authority root names, the runbook line above, and the approvals, forecast and
reservation of the owner's sections S, T and AK. Nothing here was tried against the provider, and nothing here approves
media, a dispatch or a spend.
