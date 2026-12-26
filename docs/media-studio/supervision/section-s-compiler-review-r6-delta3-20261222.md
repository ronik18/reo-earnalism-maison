# Section S: third delta check, at 41a1d4c6

## Verdict: CLOSED

SR5E-01 is closed in both forms. Every earlier probe now refuses at the request gate and at the start mark, and I found
no way through the new `allow_zero_close` path. Three low items stay open (SR5E-04, SR5E-07 and the new SR5F-01). None of
them allows a second run or an unvoided start, and none needs to hold this change.

Scope: the diff from `cc934f3bd9f1` for the three source files and two test files. The tests and probes ran on one
scratch copy of the commit, on synthetic temporary titles, with no provider call and no paid call. No repository file
was changed. Nothing here approves media, a dispatch or a spend.

## State of each finding

| Finding | State | Basis |
|---|---|---|
| SR5E-01 (P2), evidence at the request gate and start mark | CLOSED | Both reproductions refuse; details below |
| SR5E-02 (P3), failed request swallowed by the client | CLOSED | An error, a timeout or an interrupt, followed by `[]`, is unreadable |
| SR5E-03 (P3), untyped schema with a default list | CLOSED | Dataclass, plain and slotted classes are unreadable; a typed explicit `[]` still reads as 0 |
| SR5E-04 (P3), time of the preliminary reading | OPEN, declined by the maker | See below |
| SR5E-05 (P3), SDK identity after request 6 | CLOSED | A change after request 6 refuses, with no close event and no outcome file |
| SR5E-06 (P3), duplicate keys and deep nesting | CLOSED | Four probes give a clean refusal with nothing changed, including a duplicate key hidden by an escape |
| SR5E-07 (P3), same distribution seen twice | OPEN, not claimed | Code unchanged; it refuses to start, which is the safe direction |

## SR5E-01 probes

**Evidence drift.** Nine changes were each tried with the voided job closed at 0 units and with it not closed: readings
deleted, outcome deleted, SDK hash changed, attempt 6 set to GPU_ALLOCATED, closing reading set to 1, void event removed,
void event doubled, a runtime-started event added, an import event added. In all 18 cases the gate refused, the start
mark refused when called directly, and the run stayed `built`.

**Whole request command, outside steps faked.** The readings were deleted straight after the gate's check passed. The
start mark refused, the run stayed `built`, no request file was left and the envelope reservation was undone. With the
evidence restored, the same command succeeded once; a repeat was refused.

## Attacks on `allow_zero_close`

| Attack | Result |
|---|---|
| Close units of 1.5 in both events, or in either one alone | refused |
| Units of null, false, "0", NaN, -1 or 1e-9 | refused |
| Close events at 0 with the ledger settled at 1.5 | refused |
| Ledger row removed, doubled or in an unknown state | refused |
| A superseding or superseded event, or a second close at 2, beside the zero close | refused |
| The close command run on the voided job with 0.01, 5, -1 or NaN units | refused, files byte-identical |
| Recording a void for a job already closed at 0 | refused (the flag is not used there) |
| Building the replacement after a zero close came first | refused |
| A third build after a zero close, on either route, and again after the start | refused |
| Marking the replacement twice, or marking the voided run | refused |
| First run in state built, started or spent, or missing, or with another dispatcher | refused |

**A `closing` event without `closed` is accepted, correctly.** It is an interrupted close at 0. The run can go on,
finishing the close at 1 unit is refused, and finishing it at 0 works.

**Two inconsistent shapes are also accepted:** `closed` without `closing`, and `closed` at 0 while the ledger row is
still reserved. The close command cannot write either in its normal order. Both still say 0 units and every other check
runs, so I do not raise a finding.

**Locking.** A settlement started from another thread during the start mark waited until the mark had finished, and
there was no deadlock. The first Colab run's own mark does not need a void and still works.

## Open low items

- **SR5F-01 (P3, new to this review, older code): the zero close says the voided job ran.** The close event carries
  `ran: true` and the command prints "it ran but is not imported". For a voided run that is false and contradicts the
  void. No check reads it as evidence. Smallest fix: write `ran: false` and a matching message when the run is void.
- **SR5E-04:** I accept that no maximum age is frozen. The order alone needs no such figure: the preliminary reading
  should not be later than the start. That half could be added without inventing a bound.
- **Working note, not a defect:** the void is bound to the exact bytes of the allocation client, and that check now also
  runs after a zero close and at the start mark. Any edit to the client between the void and the request will refuse the
  request, so leave that file alone in that window.

## Tests

| Set | Result |
|---|---|
| Section S: `test_section_s_cli`, `test_thakurda_section_s_job`, `test_colab_cli_job`, `test_section_s_adopt_sources`, `test_budget` | 350 passed, 308 subtests |
| Ordinary path: `test_colab_jobs`, `test_importer`, `test_adopt`, `test_edit` | 266 passed, 125 subtests |
| Mirror of the five changed files | identical |

**No earlier test was weakened.** The test diff removes two lines, both constructors of the stand-ins that became typed.
No assertion was removed or changed. Typing them keeps those cases testing what they tested before.

My first runs failed on an incomplete scratch copy: missing reference files, sibling skill files and the root marker
file. The figures above are full runs after those were added. The ordinary-path figure replaces the unconfirmed one.

## Not assessed

- The vendor client and its typed-model library: not used here; the observer probes use stand-in classes.
- A real listing, allocation, upload or provider call; the real title and the real ledgers.
- Two separate processes racing; the lock probe used two threads.
- A fully consistent hand-written set of evidence is still accepted. That stays a procedure rule.
