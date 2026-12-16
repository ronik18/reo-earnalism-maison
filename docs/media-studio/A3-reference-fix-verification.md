# A3: re-verification of the five reference-fix deficiencies (mandate U3)

Date: 16 December 2026. Method: read the code, ran the named test files on the checkout (HEAD `be507032`), read the
GPU records. Nothing was edited except this file; no GPU job, paid call or full suite was run. Test commands were run
from `skills/earnalism-audiovisual/software` with `-p no:cacheprovider`. Paths below are relative to
`skills/earnalism-audiovisual/` unless they start with `production/` or `docs/`.

The five items, quoted from `docs/media-studio/MASTER_MANDATE.md` section U3 (line 31): "Specifically verify resolution of
the original reference-correction deficiencies: 1. Healing limitations and visible blurred or grainy rectangular patches.
2. Automatic patch detection and exclusion of mask files from candidate discovery. 3. Actual GPU execution of the
masked-edit path. 4. Structured defect logging for out-of-mask changes. 5. Learning mappings for reviewer defect kinds,
including off-canon, people and object defects."

## Summary

| # | Item | Status | Evidence | Gap |
|---|---|---|---|---|
| 1 | Healing limits and blurred/grainy patches | PARTIALLY VERIFIED | Heal is refused before drawing on ground a harmonic fill cannot reproduce (`patchgate.heal_eligibility`); 53 tests in `test_fix_safety.py` pass; calibrated on the 3 rejected plate heals plus 89 recorded uses. The masked-edit route that replaces it ran on a GPU, but its pictures are not patch-free (bf16 run: 2 of 18 clean; grey rectangles where a box cannot cover spilled light) | The rule avoids bad heals; it does not make patches invisible. No GPU or owner-reviewed result shows an eligible heal or a masked fix free of visible patches on a fresh title. Closes with: a second batch on another title and the proposed mask that follows the object and its light |
| 2 | Automatic patch detection; mask files out of candidate discovery | Discovery exclusion: TESTED. Patch detection: PARTIALLY VERIFIED | `DiscoveryTests` (one test, passes); check-line detectors `heal_ground` and `fix_outside` (`checkline.py`) are tested | Detection covers recorded heal ops by replay and exact out-of-mask equality. No detector looks at the pixels inside a repainted region for a blur or grain patch (a statistics detector was tried and rejected: flagged kept and rejected fills alike). Closes with: a detector that separates bad from good patches on labelled samples, or accept human review as the control |
| 3 | Actual GPU execution of the masked-edit path | VERIFIED (execution); quality LOW | Real runs 15 Dec (L4 NF4, 18 candidates; RTX PRO 6000 Blackwell bf16, 18 candidates) and 16 Dec resume run (6 candidates); `references/colab-profiles.md` sections 5 and 7; `production/.../thakurda/review/import-check-*.json`; `decisions.jsonl` rows 555, 590 | Not run on an A100 80 GB. The stopped-run memory release is TESTED on CPU only; the GPU job that would prove it (`edit-thakurda-reffix-release-20261216`) is queued, not run. Placement job failed once with out of memory and is re-queued. All of this is A4's work (U3.6) |
| 4 | Structured defect logging for out-of-mask changes | TESTED | `importcheck.leak_row` / `record_leak` write one `mask_leak` row per candidate sha256 from any stage; 53 + 13 tests pass; no real leak has ever occurred, so the ledger holds no real `mask_leak` row | Logging path never exercised by a real leak (0 `mask_leak` rows in `production/audiovisual/thakurda/learning/defects.jsonl`; the real runs all showed 0 pixels outside). Closes with: a deliberate leak fixture through the real `import` command, if the owner wants more than unit tests |
| 5 | Learning mappings for reviewer defect kinds (off-canon, people, object) | VERIFIED on real data, TESTED in code | `references/defect-map.json` v4 (12 rules) plus taxonomy exact match; 20 + 13 + 30 + 12 tests pass; the Thakurda ledger holds real rows mapped by rule | Some reviewer kinds (`other`, `people` that is not an extra figure, `face` where faces are allowed) are kept as unclassified by design, not learned. 109 of 376 ledger rows carry no map rule (see item 5) |

## Item 1. Healing limits and visible blurred or grainy patches

Implemented:
- `software/eav/patchgate.py`: `heal_eligibility` (line 155), thresholds `PLANE_MAX` 8, `JUMP_MAX` 14, `TEXTURE_MAX` 0.75
  (lines 61-68), `footprint` (201), `outside` (221). Calibration record `references/calibration/heal-eligibility.json`.
- `software/eav/touchup.py`: `apply` (404) refuses an ineligible heal before drawing (`HealRefused`, line 333; check at 346).
  `software/eav/retouch.py`: `fill_mask` (323). `software/eav/cli.py` line ~8958 writes one `heal_patch` gate row per refusal.
- The route for ineligible grounds is a masked edit (`colab_jobs.py` masked edit constants, lines 141-151;
  `templates/edit_cell.py.txt` `masked_paste` line 199).

Tests (all run, all pass):
- `tests/test_fix_safety.py`: 53 passed, 39 subtests. Relevant: `EligibilityTests` (line 80: `test_an_object_on_a_plain_grainy_wall_is_eligible_whatever_the_grain`, `test_the_three_rejected_plate_heals_in_small_are_refused_with_their_reason`, `test_the_calibration_record_agrees_with_the_constants_and_admits_no_rejected_sample`), `HealRefusalTests` (135), `TouchupGateTests` (216: `test_an_ineligible_heal_is_refused_recorded_once_and_writes_nothing`, `test_a_heal_made_before_the_gate_fails_the_check_line_and_cannot_be_frozen`).
- `tests/test_reference_fixes.py`: 15 passed, 16 subtests (`FillMaskTests`, `HealOpTests`, `TouchupRefsTests`).

Real-run evidence:
- The original fault: `decisions.jsonl` row 554 (15 Dec 08:35 UTC) records all three local plate heals rejected at full
  size (blurred rectangle across a sunlight edge, two grainy dark rectangles, two soft pillars).
- The masked-edit replacement on a GPU (`colab-profiles.md` section 5, bf16 result): "Removing a small object from a plain or
  repeating ground works" (two people removed with no trace; one frame removed cleanly, one with a faint streak), but "a box
  cannot remove light that spills outside it" (the redrawn boxes read as grey rectangles), new cloth or hair "stops at the
  box" in a flat blurred line, and the independent review found 2 of 18 clean. The document itself says no document may call
  the route's picture quality validated.

Remaining: the gate prevents a known-bad heal; it does not prove the fixes are patch-free. The calibration rests on one
title. I found no record of an eligible heal after the gate that an independent review or the owner accepted at full size.

## Item 2. Automatic patch detection and exclusion of mask files from candidate discovery

Discovery exclusion (TESTED):
- `software/eav/cli.py` `_candidate_files` (8471), `_stills_files`, `_job_review_media`; candidate suffix regex
  `colab_jobs.CANDIDATE_SUFFIX` (line 217); `--mask` keys and `--mask.png` names refused at cli.py 8844, 8862, 8911 and
  `colab_jobs.py` 1386, 1464, 1691; the importer files masks as `retouch_mask` artifacts (`importer.py` 424).
- Test: `tests/test_fix_safety.py::DiscoveryTests::test_review_only_and_temporary_files_are_never_candidates` (line 312). It plants
  `--overlay`, `--diff`, dot-prefixed, `.tmp`, `--compare`, `~`-prefixed files and a directory named like a candidate, plus a
  file renamed `--c7.png` but recorded as a `touchup_mask` artifact, and requires only `--c1` to be listed. Passes (file: 53 passed).
- GPU: not applicable (a local file-listing rule).

Automatic patch detection (PARTIALLY VERIFIED):
- `software/eav/checkline.py`: `FIX_DETECTORS = ("heal_ground", "fix_outside")` (line 81), mapped to defect kinds `heal_patch` and
  `mask_leak` (line 84). `heal_ground` replays a touch-up's recorded heal ops on their source and applies the eligibility rule
  (lines ~680-692); `fix_outside` compares the candidate with its source outside the mask exactly (lines ~694-703, 710-747).
- Tests: `tests/test_fix_safety.py::TouchupGateTests` (a pre-gate heal fails the check line and cannot be frozen; a touch-up changed
  outside its mask or without its source is never clean) and `tests/test_checkline.py` was not run.
- Gap: `patchgate.py` module doc records that statistics of the filled pixels (sharpness and grain inside the fill against the ring) flagged kept and rejected fills alike (22 of 74 kept against 8 of 15 undone), so there is no
  detector that judges the inside of a repainted region. `measures` reports them for the reviewer only. On the check line, the two reviewed-clean plates of the bf16 run still carried `unreviewed` hands/faces rows (colab-profiles.md section 5).

## Item 3. Actual GPU execution of the masked-edit path

Implemented: `colab_jobs.py` masked edit (`_edit_mask` 1536, constants 141-151), cell `templates/edit_cell.py.txt` (`masked_paste` 199,
used 441), per-item resume and journal (`colab_jobs.py` `record_item` 615, `journal_facts` 632), stopped-run release (`_RELEASE`, line 392).

Tests: `tests/test_edit_resume.py` 18 passed (the doc in colab-profiles.md section 7 says 13; the file now holds 18), `tests/test_reference_fixes.py::EditRefsTests`
and `MaskedPasteTests` (15 passed in the file), `tests/test_stopped_run_release.py` 7 passed. These run the cells against stand-ins; they are not GPU evidence.

Real GPU evidence (recorded in `references/colab-profiles.md` sections 5 and 7, `production/audiovisual/thakurda/decisions.jsonl` rows 555, 590-592, and
`production/audiovisual/thakurda/review/import-check-edit-thakurda-reffix-*.json`):
- 15 Dec, NVIDIA L4, NF4: 18 candidates, every one exactly the source outside its mask (0 pixels, tolerance 0); none usable inside; 3.91 + 1.78 CU.
- 15 Dec, RTX PRO 6000 Blackwell 95 GiB, bf16: 18 candidates, 0 pixels outside the mask in the notebook, at import and on the check line; 68.8 and 70.1 s per image; peak 39.16 GiB; 3.09 + 1.03 CU; independent review 2 of 18 clean; none picked or frozen.
- 16 Dec, same card, edit resume after an interrupt (`edit-thakurda-reffix-resume-20261216`): six pictures byte-identical (same sha256) to the uninterrupted run, 0 pixels outside the mask, 1.87 CU. I saw the table in `colab-profiles.md` section 7 and the compute row 590; I did not re-hash the six files.
- 16 Dec, placement "gpu" job `edit-thakurda-reffix-gpu-20261216`: CUDA out of memory, nothing made (row 591). Stated cause (a stopped run's traceback kept the model on the card) is the one the section 7 text gives. Re-queued, not run.
- 16 Dec, 10:54 to 11:03 UTC, placement "gpu" job `edit-thakurda-reffix-gpu-20261216`, rerun in a clean session on the same card type, whole pipeline on the GPU: six candidates, mean 54.2 s per image (15 Dec: 68.8 and 70.1), 0 pixels outside the mask at import, and all six files have the same sha256 as the six of the resume job. The placement changes the time, not the picture. 1.03 CU for this run, 2.06 CU for the job with its failed first attempt (decisions row 598). Checked by the principal: the import-check file and the twelve hashes (decisions row 597).
- 16 Dec, 11:03 UTC, release-check job `edit-thakurda-reffix-release-20261216`: FAILED in the release step in both passes (dead weak reference), card still holding 53.83 GiB. The job was built before the 16 Dec fix, so this is the old fault seen on a GPU, not a test of the fix. Closed at 1.04 CU.
- Stopped-run release fix (commit 26a0e2a9): tested on CPU only. Section 7 states "IMPLEMENTED — VALIDATION PENDING" on a GPU; job `edit-thakurda-reffix-release-20261216` is queued. CI full suite on 26a0e2a9: 5,340 passed, 16 skipped, 0 failed (`docs/media-studio/VALIDATION_EVIDENCE.md` row of 16 Dec; I did not re-run the suite).

Remaining: an A100 80 GB run has not happened (the card that came was the RTX PRO 6000 Blackwell again). Placement is measured. The release fix still needs a GPU run of a job rebuilt after the fix (A4). Picture acceptance stays LOW.

## Item 4. Structured defect logging for out-of-mask changes

Implemented:
- `software/eav/importcheck.py`: `mask_outside` (116), `leak_row` (139, kind `mask_leak`, source `gate`, with candidate and source sha256, mask identity, pixel count, share, max difference, bbox, stage, model, reason, recovery, disposition), `record_leak` (157, once per candidate sha256), `check_files` (194).
- Enforced at import, pick, check line and reference freeze: `cli.py` ~8645 and 8734; `refsheets.py` `_mask_holds` (211, writes a `freeze`-stage row on a leak); `checkline.py` `fix_detectors`. Taxonomy kind `mask_leak` in `references/defect-kinds.json`, gate `importcheck` / `mask-outside` (asserted in `tests/test_defect_taxonomy_v2.py` lines 115-118).

Tests (all pass):
- `tests/test_fix_safety.py::ImportCheckLeakTests::test_a_leak_is_one_structured_ledger_row_however_often_it_is_seen` (475), `PickTests` (524: refuses a leak and records it once; writes the row itself when no earlier stage did), `FreezeTests` (658: `test_a_leak_is_never_frozen_even_with_a_clean_check_report`), `MaskOutsideTests` (389: exact on decoded files; a conversion counts as a change). 53 passed.
- `tests/test_defect_taxonomy_v2.py`: 13 passed. `tests/test_defectmap.py::test_gate_kinds_name_their_gate_and_stay_out_of_owed` (387). 20 passed.

GPU evidence: the exact out-of-mask comparison was run on real candidates (36 candidates over three GPU runs, all 0 differing pixels), so the check ran on real files. No real leak occurred, so no real `mask_leak` row exists: `grep -c mask_leak production/audiovisual/thakurda/learning/defects.jsonl` returned 0.

Remaining: the logging path has only been exercised by test fixtures.

## Item 5. Learning mappings for reviewer defect kinds (off-canon, people, object)

Implemented:
- `software/eav/defectmap.py`: `classify` (115), `learn` (214), `backfill` (277), `report` (324); map `references/defect-map.json` version 4 with 12 ordered rules: `object` to `prop_object`; `people` to `extra_figure` on a plate (`people-on-plate`) and elsewhere when extra (`people-extra`), else no kind (`people-other`); `face`/`faces` to `face_in_object` or `off_canon` by wording and scope; `seam` to `edge_tear`; `instruction` to `off_canon`. `off-canon` maps through the taxonomy's exact match (`taxonomy-exact`, test lines 147-148). `software/eav/learnrules.py` carries the rules and checks for `off_canon` (85, 108), `prop_object` (87, 110), `extra_figure` (95), `mask_leak` (114), `heal_patch` (115).
- Unmapped kinds are kept in `learning/unclassified.jsonl`, never dropped, and resolved when a rule is added.

Tests (all pass): `tests/test_defectmap.py` 20 passed (`test_real_reviewer_vocabulary_is_learned_or_kept` 156, `test_learn_writes_auditable_symptom_rows` 179, `test_unknown_kinds_are_kept_surfaced_and_resolved_when_a_rule_is_added` 216, `test_every_new_kind_maps_to_constraint_prompt_reference_routing_gate_recipe_and_fixture` 409); `tests/test_defect_taxonomy_v2.py` 13 passed; `tests/test_learn_ledger.py` 30 passed; `tests/test_learnrules.py` 12 passed.

Real-data evidence: `production/audiovisual/thakurda/learning/defects.jsonl` holds 376 rows. By `map_rule`: `taxonomy-exact` 134, `object` 98, `edit-seam` 15, `edit-instruction-missed` 10, `people-on-plate` 5, `departs-from-brief` 4, `face-in-object-by-wording` 1, and 109 rows with no `map_rule` (older rows or rows written directly by a gate or by a person). By `reviewer_kind` (rows that carry one): `object` 98, `off-canon` 67, `composition` 17, `people` 5, `style` 3. The defectmap module doc records the before state: 450 of 554 reviewer defects (81%) never reached learning on 15 Dec.

Remaining: `people` that is not an extra figure and `face` where faces are allowed are deliberately unclassified (kept, not learned). I did not check whether `unclassified.jsonl` still holds open entries (command `learn-report`, not run).

## Not checked

- I did not run the full suite, `test_checkline.py`, `test_colab_jobs.py`, `test_refsheets.py` or any CLI command against the Thakurda record (`learn-report`, `check-candidates`).
- I did not re-hash the six resume-run pictures or open the `import-check-*.json` files; GPU figures are taken from `colab-profiles.md` and `decisions.jsonl`, which cite those files.
- I did not confirm the CI result of 5,340 passed on 26a0e2a9 beyond `VALIDATION_EVIDENCE.md` (A1 owns it).
- I did not look at the pictures, so "grey rectangles" and the 2 of 18 clean count are the reviewer's, as recorded.
- Whether the release-check or placement jobs have run since the last records (A4 is RUNNING, waiting on a large-memory Colab card per `TASK_LEDGER.json`).
- Whether `learning/unclassified.jsonl` has open entries, and why 109 of 376 ledger rows carry no map rule.
- Whether a heal that passed the gate has been accepted by a reviewer or the owner on any title.
- U3.9 (exact decoded-pixel preservation "wherever required") beyond masked edits: not assessed for other pipelines.
