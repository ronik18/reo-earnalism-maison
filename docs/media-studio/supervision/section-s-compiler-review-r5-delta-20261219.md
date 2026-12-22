# Section S round 5 fixes: delta check

## Scope and method

- Head `2df655ed` against `07dcdc00`.
- Files checked: `scripts/colab_cli_job.py`, `eav/colab_jobs.py` and `eav/cli.py`, with their three test files.
- Read only. Probes ran on synthetic temporary titles built from the test fixtures, with no network and nothing against the real title or ledgers.
- The uncommitted publication and release-gate edits belong to another worker and are out of scope, as is the change to the findings file. Nothing here approves media, a dispatch or a spend.

## Verdict: FIX FIRST

The client and the void command now do what the fixes describe. The new checks for SR5-01 and SR5-02 are placed only in the command (`_section_s_void_proof`), not in the register's own void evidence. As a result:
- the register can record a void without them;
- the RunPod build guard and the request gate later re-verify the void without them (SR5D-01).

The fix is small. The live, read-only listing qualification does not depend on it and can proceed in parallel.

## Round 5 findings

### SR5-01: void resting on self-attested events — PARTLY

**What the change adds.** The client writes a readings file beside the outcome file, exclusively and before the outcome file. The command recomputes every evidence hash from it with the one shared serialisation, and requires two things:
- each recomputed hash equals both the event's and the outcome file's hash;
- each reading's time equals its event's time, and the reading is readable with zero assignments.

**What the change does not add.** Nothing binds the readings to a real client run or to the provider. A hand-written set of events, outcome file and readings file was accepted by the command, even with the readings file written after the outcome file and its keys in reverse order. The recomputation only proves the three records agree with each other.

Readings variants probed:

| Variant | Result |
|---|---|
| Reading edited after the fact (`observed_at` + 1 s) | refused |
| Same instant written in +01:00 | refused (the hash changes) |
| `readable: 1` | refused |
| Count `0.0` | refused |
| Count `False` | refused |
| Extra key in a reading | refused |
| Extra top-level key | refused |
| Seven or five attempt readings | refused |
| Readings for another start id | refused |
| A second allocation when a readings file already exists | refused before any start |
| Same readings with different indentation or escaping | accepted, correctly: the hash covers the parsed data |

The command side is done. The remaining gap is SR5D-01, plus the procedure rule that root checks the events came from the named client run.

### SR5-02: SDK identity — PARTLY

**What the change does.**
- The start event and the outcome file carry `sdk_version` and `sdk_sha256`.
- The client refuses before any request when either is missing or malformed. A module without `__file__` and a zip-imported SDK both give no identity, so the client refuses: it fails closed.
- The command requires both values, their equality and a 64-hex hash.
- The typed empty-object case is unchanged and is named as the live item (`LIVE_QUALIFICATION_MUST_SHOW`).
- The rule that `None` turned into `[]` is unreadable is intact (the client tests pass).

**What it does not do.**
- The void does not compare the identity with a qualified pair.
- The library void accepts a blank or non-hex SDK identity (SR5D-01).
- The identity itself is weak (SR5D-02) and is not tied to the client the observer used (SR5D-03).

### SR5-03: status hides an unfinished allocation — CLOSED

**HOLD cases.** Status shows HOLD with a reason in each of these cases (author tests and my probe):
- after an UNKNOWN attempt;
- after a start with no close (probed with a runner killed by an interrupt: "0 of 6 attempts recorded");
- after a non-empty close.

A complete allocation still shows "built", and the voided run shows "void".

**A status read writes nothing.** I took file hashes and a directory listing of the title and the ledger folder before and after each read. The run was built, allocated and voided in turn, each time with the ledger lock file absent and present. Nothing changed in any of the six cases, and no lock file was created.

**Limiting HOLD to the `built` state.** This hides nothing that root needs. Once the state moves, the register's own state governs:
- a void needs six confirmed attempts;
- a spent run is final;
- `attempt_started` is the legitimate case where a GPU was allocated and the run goes ahead on Colab under root.

### SR5-04: timed-out requests — CLOSED

- `TimeoutError` and a subprocess timeout now give UNKNOWN, as does any other exception.
- A killed runner (an interrupt) propagates. It leaves a start with no attempts, which status shows as HOLD.
- In every case a new allocation is refused ("already started"), the void is refused, and the RunPod build is refused for want of a void. The author test covers the timeout to RunPod path; my probe covered the killed runner.

### SR5-05: RunPod dollars without the authority tag — CLOSED as an interim

The tag is the same closed JSON as on the title ledger, carried as the last part of `model_version`. The check at the run stage (`_envelope_runner_refusal`, called by `modal-run` before any provider contact) refuses all of these (author tests, re-run):
- no tag;
- the tag twice;
- another contract hash;
- text after the tag;
- an empty value.

An ordinary job's `model_version` is byte-identical to before (author test). An ordinary job's row is never checked for the tag. A section S-looking suffix on an ordinary job is reachable only by editing the ledger by hand, and it is harmless to the run.

As an interim this answers my finding: a section S RunPod run cannot start without a reservation carrying its exact tag. What it leaves open:
- the provider ledger itself does not know or validate the tag;
- any audit or sum by authority has to parse free text;
- the check runs at the run stage, not when the request file is written. The maker's note says "before the RunPod request is built"; it is before the run.

A field of its own (the maker's Phase 2 item) is the proper form.

## New findings

### SR5D-01 (P2, register side): the readings and SDK checks are not in the register's void evidence

**Probes.**
- `record_section_s_void` was called with the fixture outcome, which has no readings file. The register recorded the void.
- The RunPod replacement then built, and the modal-request gate accepted it.
- The same library void also accepted `sdk_version: " "` and a non-hex `sdk_sha256` that differs from the start event's.
- After an honest command void, I deleted the readings file. The replacement build and the request gate still accepted it, because neither re-checks the readings.

The repository's own `EnvelopeTagTests` reach their RunPod replacement through this library void without a readings file. So a void that `section-s-void` would refuse can be recorded, and is later reported as valid by status, the build guard and the request gate.

This is not a second run and not a RunPod start without a recorded void, so it is not P1.

**Smallest fix.** Move `_void_check_sdk` and `_void_check_readings` (or their equivalents) into `colab_jobs._section_s_void_evidence`. That one function serves the recorded void, the build guard and the request gate, so it will then check all of it. Update the fixture's `outcome()` to write a readings file.

### SR5D-02 (P3, client): `sdk_identity_of` can name the wrong file or the wrong version

| Probe | Result |
|---|---|
| Client class in `client.py`, its methods in a base class in `base.py`; then `base.py` changed on disk | identity unchanged, because only `client.py` is hashed |
| Top-level namespace package with no `__version__`, mapped to two distributions | version taken from the first, unrelated one (`9.9` instead of `1.2`) |
| C extension | by reading, its `.so` is hashed; I did not probe it |

**Smallest fix.**
- Find the distribution that owns the module's file, by the file path rather than the top-level name.
- Refuse when there is not exactly one.
- Take the version from that distribution and hash its whole file list (its `RECORD`), or at least every module the client class's `__mro__` comes from.

### SR5D-03 (P3, client): the SDK identity is not tied to the observed client

`allocate_section_s` takes `sdk_identity` as a separate injected callable. Any `{version, 64-hex}` is accepted; a fake `{"fake", zeros}` passed the client check. Nothing ties it to the client the listing observer used.

**Smallest fix.** Have the observer return the identity of the client it was given (`sdk_identity_of(client)` inside `observe_existing_client`). The client then requires every reading's identity to equal the start event's.

## Regressions

| Check | Result |
|---|---|
| Focused set: `test_section_s_cli`, `test_thakurda_section_s_job`, `test_colab_cli_job`, `test_section_s_adopt_sources`, `test_budget` | 327 passed, 271 subtests |
| Ordinary path: `test_colab_jobs`, `test_importer`, `test_adopt`, `test_edit` | 266 passed, 125 subtests |
| Delta probes | 9 runs, as above |
| Mirror under `.agents/`, all six files named | byte-identical (`cmp`) |

The R4 and round 5 refusals remain covered by the suite and pass: close of a void run, request order, contacted request, interleaving, duplicates, booleans, offsets, ledger pin and tag. The ordinary build and envelope calls are unchanged.

## Not assessable here

- The live account-wide listing, the real SDK and its empty-body behaviour, a real allocation, the real `colab` command's timeout behaviour, any provider call, and the real ledgers.
- `--allocate-only` still refuses without an injected runner, observer and SDK identity; there is no production wiring.
- A race between two real OS processes.

What the live read-only qualification still has to show is unchanged from round 5:
- on the exact recorded SDK, the true count with and without a runtime, and `readable: false` for an HTTP 200 with an empty body, an auth failure and a network failure;
- that the observer writes nothing;
- a positive control: a runtime known to exist is counted;
- that the listing is account-wide;
- what a timeout does on the provider's side.

SR5D-02 and SR5D-03 should be settled before that qualification is recorded as binding.
