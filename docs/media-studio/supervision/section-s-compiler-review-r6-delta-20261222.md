# Section S: second delta check, at cc934f3bd9f1

## Verdict: FIX FIRST

The four post-proof drift cases are closed: no drift I made after the command's proof produced a void, and the RunPod
build refuses drifted evidence. The claim that the same validator also guards the request does not hold in two cases.
Once the voided job has been closed at 0 units, or in the window between the request gate and the start mark, a RunPod
request goes forward with the void's evidence gone or contradicted (SR5E-01). That is one small fix on the dispatch
path. The other findings are low.

Neither case gives a second run or a RunPod start without a recorded void. The void was genuine when it was recorded
and when the replacement was built; what is missing is the check at the last step before dispatch.

Scope: the diff from `2df655ed` for the three source files and three test files. Read only, on synthetic temporary
titles, with no network and no paid call. Nothing here approves media, a dispatch or a spend.

## Status of the earlier items

| Item | Status | Basis |
|---|---|---|
| SR5D-01, checks only in the command | PARTLY | Closed for the locked void, the library call and the build guard. Open at request time: SR5E-01. |
| SR5D-02, wrong file or version | CLOSED | One owning distribution, by file path; whole recorded file list hashed; RECORD changes alter the identity. |
| SR5D-03, identity apart from the observer | CLOSED | The identity comes from the observer; an unequal injected one is refused. Small gap at the end of the run: SR5E-05. |
| (A) four post-proof controls | CLOSED | Refused, with no void, register or ledger change. |
| (B) list shape | CLOSED for typed models; PARTLY in general | SR5E-02 and SR5E-03. |

## Findings

### SR5E-01 (P2): the request path can pass with the void's evidence drifted

**Reproduction 1, closed at 0 units.** Honest allocation, honest void, build the RunPod replacement, then close the
voided job at 0 units (the order the close command itself advises). Then, cumulatively:

| Change before the request gate | Gate |
|---|---|
| none | accepted |
| readings file deleted | accepted |
| outcome file deleted as well | accepted |
| start event's SDK hash changed as well | accepted |
| attempt 6 changed to GPU_ALLOCATED as well | accepted |

Cause: once a close event exists, `_section_s_recheck_void` checks only the ledger row and never calls
`_section_s_void_evidence`.

**Reproduction 2, gate to mark.** Without a close: run the request gate, delete the readings file, then call
`_section_s_mark_started`. The run moves to `attempt_started`. The mark re-checks the packet and the reservation under
the title lock, but not the void. In `modal-request` the input upload, the preflight and the reservations all happen
between the gate and the mark.

**Smallest fix.**
- Give `_section_s_void_evidence` a flag that permits a close settled at exactly 0 units and still runs every other
  check. Use it in `_section_s_recheck_void` in place of the ledger-only branch.
- Call the same check inside `mark_section_s_attempt_started` for the RunPod run, under its lock, so the last step
  before the request file decides.
- Add both reproductions as tests.

### SR5E-02 (P3): a failed listing request that the client swallows is not counted

**Reproduction:** a client whose `list_assignments` tries route A, which raises, swallows the error, then gets an
explicit `[]` from route B. The observer reports `readable: true`, count 0. `checked` records only replies that return,
so the failed request leaves no trace.

Whether the pinned vendor client does this is not known here. **Smallest fix:** record `None` when the original call
raises, then re-raise; the reading is then unreadable.

### SR5E-03 (P3): an untyped schema with a default list still reads as an explicit empty listing

**Reproduction:** a dataclass, and a plain class, whose `assignments` defaults to `[]`, built from an empty object. Both
give `readable: true`, count 0. The "was this field given" test exists only for schemas with `model_fields` or
`__fields__`.

The maker describes the pinned client's models as typed, so this should not arise there. **Smallest fix:** treat a
schema that cannot say which fields were given as unreadable, and make the test stand-ins typed.

### SR5E-04 (P3): the preliminary reading's time is not bounded

**Reproduction:** move the preliminary reading, with all its hashes and times consistent, to one hour after the start,
and separately to 30 days before it. Both pass every check and reach the void transition. The client itself takes the
reading just before the start, so this needs hand-edited evidence.

**Smallest fix:** require `precondition_at <= started_at` and a stated maximum age.

### SR5E-05 (P3): the SDK identity is not re-read after the last request

**Reproduction:** the identity changes after request 6 and before its listing and the closing listing. The run still
ends NO_GPU_CONFIRMED. **Smallest fix:** read it again after the closing listing and before the outcome file is written.

### SR5E-06 (P3): two parsing details of the readings file

- A file with a duplicate key, `"assignment_count": 1, "assignment_count": 0`, is accepted: the parser keeps the last
  value, while a person reading the file sees both. Fix: refuse duplicate keys.
- Extremely deep nesting raises `RecursionError`, not a clean refusal. Nothing is recorded. Fix: catch it with the other
  read errors.

### SR5E-07 (P3, availability only): the same distribution seen twice gives no identity

**Reproduction:** the install folder on the import path twice, or once directly and once through a symlink. The one
distribution is counted as two owners, so the client refuses to start. This is the safe direction. **Smallest fix:**
de-duplicate owners by the resolved metadata folder.

## What held

- **Drift between the proof and the locked core, 21 cases, no void in any:** readings with a closing count of 1, an
  unreadable attempt, a boolean count, attempts swapped or repeated, another start or job id; the file emptied, not
  UTF-8, too deeply nested, replaced by a folder, by a symlink outside the title, by a symlink to an identical copy
  inside it, or by a dangling link; the outcome file edited, re-serialised or deleted; the start event's preliminary
  time or hash, an attempt hash and the close hash changed. In 19 of them the command refused and the record, ledger
  and authority file were byte-identical. The other two stopped on a raw file or recursion error, with the register
  still `built`; I did not compare bytes for those two.
- **Build guard:** edited readings, symlinked readings and a changed start SDK hash all refuse; the ledger was compared
  for the edited readings and did not change.
- **SDK identity:** a second distribution owning the module (through a relative path), a RECORD that lists an absent
  `.py` file, and no RECORD at all each give no identity. An absent non-`.py` file is skipped, by design.
- **Observer, unreadable as required:** field not given, null, tuple, object, both list fields on one schema, older
  typed models filled by default, a raw dictionary, a bare list, a schema passed by position, a second page without its
  list, an error after a good reply, and no request at all. An explicit `[]` reads as 0 and one entry as 1.
- **Honest path:** allocation, void, RunPod build, request gate and start mark all pass.
- **Ordinary Colab path:** no line of it is in the diff, and its tests pass.
- **Earlier tests:** none was weakened. The identity tests were replaced by stricter ones, and the fixtures now write
  real readings.

## Tests

| Set | Result |
|---|---|
| Section S: `test_section_s_cli`, `test_thakurda_section_s_job`, `test_colab_cli_job`, `test_section_s_adopt_sources`, `test_budget` | 343 passed, 302 subtests |
| Ordinary path: `test_colab_jobs`, `test_importer`, `test_adopt`, `test_edit` | 266 passed, 125 subtests |
| Mirror of the six files | byte-identical |

The first ordinary-path run was cut off before it reported; the figure is from a complete second run. The branch moved
on during the review; the three source files still equalled the reviewed commit at the end.

## Not assessed

- The vendor client: it is not installed here, and neither is the typed-model library it is said to use. My observer
  probes use stand-in classes, as the maker's do. SR5E-02 and SR5E-03 should be checked against the real client's code
  in the live qualification.
- A real listing, allocation or provider call; the real title and the real ledgers.
- `modal-request` from end to end: its gate and its start mark were run directly.
- Two real processes racing. A swap in the instant between the symlink check and the read was not reproduced.
- As before, a fully consistent hand-written set of events, outcome and readings is accepted. That stays a procedure
  rule.
