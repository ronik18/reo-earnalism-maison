# FV-1 integration review (Codex head de80c6dc over base 2df655ed)

**Verdict: FIX FIRST.** The release-side gate is sound and fails closed. The change does not implement the "no expansion from a
held proof" step, its finding rules cannot be satisfied honestly across revisions or delivery cuts, and it breaks two tests.
Nothing was applied to the repository.

## 1. What the change does and where it is enforced

1. `eav/packaging.py` gains the FV-1 worksheet, assessment, finding register, replay, closure and transport checks.
2. `fv1_subject` binds film hash, version, contract hash, section, destination, metadata and package role hashes; the record's
   file name is the hash of that subject.
3. `fv1_assess` checks a blind, full, sound-on viewing, diagnosis fields, defects, an independent panel and reference attributes.
4. `fv1_closure` requires a final external READY review plus separate human viewing, listening and compliance records
   (and a native listener for Bengali).
5. `fv1_replay` requires OPEN, IN_PROGRESS, FIX_IMPLEMENTED, REGRESSION_PASSED, RESUBMITTED, INDEPENDENTLY_VERIFIED, CLOSED.
6. `integration.patch` calls `fv1_contribution` from `releasegate.py` and folds the result into the existing `prove.verdict` gate.
7. `social.manual_export` separately refuses a verified decision that has no bound FV-1 entry.
8. `compliance/fv1/loop.py` imports external reviews, stages requests and acknowledgements; `player.py` and `review.py` are tools.
9. The only mandatory enforcement is therefore at the release decision, its verification and manual export.
10. Nothing in rendering, job dispatch or proof expansion reads an FV-1 result. The earlier half of the sequence is prose.

## 2. Attacks run (patched scratch copy, synthetic fixtures)

| Attack | Succeeds? | Result observed |
|---|---|---|
| No FV-1 record, or no register (real gate) | No | HOLD, file does not exist |
| Record for different bytes; new master with old review (real gate) | No | HOLD |
| Record says "not applicable" (real gate) | No | HOLD |
| Contract without a section (real gate) | No | HOLD |
| Maker under own name, case or outer spaces changed | No | HELD, maker on review panel |
| Maker with zero-width character, Cyrillic letter, or space for hyphen | **Yes** | READY, history accepted |
| External READY treated as acceptance (no human closure) | No | history refused |
| Held proof moves to expansion | **Yes (no check exists)** | no job or film module refers to FV-1 (search) |
| Drop an unfavourable local review and its finding, re-sign | **Yes** | READY, history accepted |
| Keep the review bytes, index it with zero findings | **Yes** | READY, history accepted |
| Unknown finding class | No | refused |
| Owner's classes FIXED, REGRESSED, UNTESTED | n/a | all three refused, only OPEN exists |
| Missing coverage statement | No | HELD |
| Subject without contract hash | No | HELD |
| Record without source provenance | **Yes** | READY; no such field is asked for |
| Same issue fails twice, same cause and action, new opaque method digest | **Yes** | CLOSED |
| Traversal in a proof digest; register symlink leaving the title | No | refused |
| Register symlink staying inside the title | Yes, harmless | accepted, bytes still hashed |
| Baseline digest that matches no file | **Yes** | READY |

Reproductions, on the shipped `fv1_fixture()` and `install_fv1_history(..., repaired=True)`: for the dropped review, remove the
`kind: local` row, clear `findings`, delete its archive file and call `_fv_write`; for the alias, set viewer, critic, panel and closure
names to `fixture-wri<U+200B>ter`. Then `fv1_run` returns READY and `_fv_error` returns None.

No existing threshold is lowered: the 90 total and 80 per cent floors are kept as minima and stricter frozen floors win. The gate
status is only ever worsened. Every title's release is affected, by design.

## 3. Findings

**FV1R-01, P1. The proof stage of the sequence is not enforced.** A HELD or REVISE proof blocks nothing before release.
*Fix:* one fail-closed function that takes proof hash and contract hash and returns the expansion permission, called by the dispatch
path, with a named exception for bounded corrections. Until then the text must not claim the full sequence is enforced.

**FV1R-02, P1. Closed findings cannot be carried to a later master or second cut.** `fv1_closure` needs every finding's last event to
name the current film and the final request. A finding closed on cut 1 gives "stale closure" for cut 2. Reopening it to carry the same
good fix forward gives "unchanged repair or repeated failed method"; only an invented new method digest passes. One register per
title also cannot satisfy two delivery cuts at once.
*Fix:* add a retest event for a new media hash that needs no new repair, and store closure per film hash.

**FV1R-03, P1. Some honest findings can never close.** (a) A finding raised on cut N and first fixed from cut N+1 gives "wrong before
cut". (b) A finding row on the final READY review also gives "wrong before cut". (c) A false positive has no path to CLOSED
without a changed file. This rewards omission.
*Fix:* allow a recorded cut lineage and an independent NO_DEFECT disposition with evidence.

**FV1R-04, P1. Findings can be dropped without a disposition.** Local reviews are not parsed against their index and no register names
its predecessor, so removed rows are invisible.
*Fix:* add `previous_register_sha256`, keep the prior registers, and require each earlier review and finding id to persist. Require an
explicit finding count for non-exchange reviews.

**FV1R-05, P2. The owner's finding classes are absent.** *Fix:* a derived `class` of FIXED, OPEN, REGRESSED or UNTESTED on every
finding per revision, with one tested mapping from the lifecycle states.

**FV1R-06, P2. Maker identity is easy to alias.** *Fix:* strip format characters, fold confusables (the contract module already has a
table) and punctuation, and preferably compare registered reviewer ids. This still cannot authenticate a person.

**FV1R-07, P2. Per-revision fields are incomplete.** Source provenance is not required anywhere in FV-1, and `loop.stage` does not
require coverage or limitations for a proof. *Fix:* require both in the subject record and the staging admission.

**FV1R-08, P2. "Fails twice" is only a digest comparison.** *Fix:* on a second attempt require a changed `cause` and a written method
difference, bound into the event proof.

**FV1R-09, P2. Private review records sit in a public tree.** `prove/fv1/` under a title is not ignored by git (checked for three title
folders), while it holds viewer identities, verbatim responses and exchange records. *Fix:* ignore `production/audiovisual/*/prove/fv1/`
before first use and add a test. The patch and `checkpoint.json` contain hashes of private cuts, a private protocol and a private board,
but my search found no home path, drive link or owner name in the added lines. The exchange claim link is a public pull-request link.

**FV1R-10, P2. The patch breaks two tests that pass on the base.** `test_promo.py::ManualExportTests::test_exact_payload_account_and_candidate_reach_canonical_verifier`
(its fixture lacks the FV-1 block added to the social and packaging twins), and
`test_make_pilot.py::test_pilot_doc_is_linked_and_skill_md_unchanged_in_length` (SKILL.md goes from 254 to 259 lines).
*Fix:* add the same fixture block to `test_promo.py`; bring SKILL.md back to 254 lines or change that assertion on purpose.
`test_mirror_identical` also fails until the integration owner refreshes the mirror, which the hand-off states.

**FV1R-11, P3. Comparison references are unverified digests.** *Fix:* resolve baseline and reference digests to stored evidence.

**FV1R-12, P3. Rules number.** The gate gains a requirement without its own `RULES` change. Old decisions are still refused, because
verification recomputes them. *Fix:* take the next free number at integration.

**FV1R-13, P3. Checkpoint block.** The patch adds 193 lines of dated per-cut detail to the canonical checkpoint. *Fix:* add a short
pointer and status only, after checking it against live state.

## 4. Tests

Requested seven files, patched copy, one run: **428 passed, 24 failed, 616 subtests passed**. That export lacked the fonts and
production records many tests read. After adding those inputs and rerunning:

| File | Base | Patched |
|---|---|---|
| test_packaging | 14 passed | 112 passed |
| test_title_literals | 15 passed | 15 passed |
| test_social | 15 passed, 2 failed | 15 passed, same 2 failed |
| test_promo | not completed with full inputs | selection of 14: 13 passed, **1 failed (FV1R-10)** |
| test_release_origin, the 2 that failed | not a full comparison | pass with inputs present |
| test_releasegate | not run | 65 passed |
| test_publication_contract | not run | no failure in the seven-file run |

The promo failure is absent from the base run made without fonts, so it comes from the patch. The other 8 promo failures of the
seven-file run were font errors; the ones selected in the rerun passed. The cause of the two social failures was not traced; they fail
identically on the base. Neighbours on the patched copy: test_release_record 15 passed, test_release_integration 7 passed.

Patched copy combined with the current uncommitted edits (publication contract, release record, release integration): 103 passed,
1 failed, 215 subtests passed. That failure was a missing temporary file which this review's own disk clean-up deleted mid-run;
the test passed when rerun alone (1 passed, 6 subtests).

## 5. Conflicts

* The patch does **not** apply to 2df655ed alone: its `test_packaging.py` hunk at line 315 needs Codex's branch first. On top of
  Codex's nine files it applies cleanly.
* The other eight files pass `git apply --check` on the real working tree.
* Files in both the patch and the uncommitted edits: `eav/releasegate.py` (patch near line 1453; local edits at 33, 119 and 1237) and
  `tests/test_publication_contract.py` (patch near 673, 860 and 1030; local addition at 1976). No hunk overlaps.
* `eav/cli.py`, `eav/colab_jobs.py`, `eav/publication_contract.py` and `scripts/colab_cli_job.py` are not in the patch.
* The nine files: SKILL.md, releasegate.py, social.py, CHECKPOINT.json, and tests release_record, publication_contract,
  release_integration, social, packaging.

## 6. Limits of this review

One reviewer, synthetic fixtures. Not tested: real private registers, the pinned exchange helper, the relay, `player.py` in a browser,
real films, listening, or whether any named reviewer is a real independent person. `loop.py` was read, and exercised only by its
shipped tests. The whole test folder was not run.
