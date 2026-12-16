# Reference fixes: independent architectural review (15 Dec 2026)

Scope: commit `1afea299` ("eav: reference fixes - local heal for plates, masked inpaint for anchors"), its design note
`2026-12-15-eav-reference-fixes-design.md`, and the branch state at `dc29142c`. Line numbers below are of `dc29142c`
(the files as they stood before this review changed them), under `skills/earnalism-audiovisual/software/`.

How this record was made: the findings F1 to F9 were established read-only (reading the diff, tracing call paths,
reproducing the production heals, measuring the review records) before any file was changed. They were written out
here while the fixes were made. F10 was found later, by a test of the fix for F3, F11 later still, when the GPU
validation procedure was written, and F12 to F14 by the GPU run itself. Each finding says whether it is an
**observed defect** (reproduced or seen in a production file), an **inferred risk** (follows from the code, not seen
happening) or an **unverified hypothesis** (needs a measurement that was not available).

What was not available when F1 to F11 were written: a GPU. Everything in those findings about the masked-edit route is
from code, CPU tests and the notebook's helper block. Later the same day the owner authorised Colab ("Use colab for the
GPU run.") and the queued batch `edit-thakurda-reffix-20261215` ran on an NVIDIA L4; F12 to F14 come from that
run, and its measured figures are in `skills/earnalism-audiovisual/references/colab-profiles.md`, section 5.

## Evidence gathered

| What | Result |
|---|---|
| The three rejected plate heals, reproduced | `touchup.apply` on the three real source plates with the recorded ops gives outputs whose sha256 equal the manifest's `candidate_sha256`, all three. The heal is deterministic, so the rejected pictures can be studied exactly. |
| Why they failed, at full size | house-day: the fill is a smooth ramp across a soft sunlight edge. glory-night: two grainy dark rectangles across a doorway and a column. ruin-day: two soft pillars; the lamp glow is wider than the box, and shutters and steps run behind it. |
| The same fill's history | 89 recorded `retouch` fills on Thakurda film stills: 74 kept, 15 undone by the reviewer. |
| Output-side patch statistics | Sharpness and grain inside the fill against the ring, and contrast lost just inside the boundary, were measured on those 89 plus the 5 heal boxes. At the best setting they flag 22 of 74 kept fills and 8 of 15 undone ones. They do not separate accepted from rejected. |
| Input-side ground measures | Flatness and local contrast of the band just outside the selection: at the chosen limits 0 of the 15 undone and 0 of the 5 rejected boxes are eligible, 10 of the 74 kept are. A further 13 control boxes that pass those two measures were healed on the real plates: 3 wiped wood grain or planks, which a third measure (texture) refuses. |
| The check report of the heal job | `production/audiovisual/thakurda/review/check-touchup-plate-heal-20261215.json` has 6 rows for 3 candidates: the three `--mask.png` files were judged as candidates. |
| Reviewer defects against the ledger | 186 still-review records hold 554 defects; 450 (81%) left no ledger row: `off-canon` 215, `object` 108, `composition` 78, `people` 16, `style` 13, `extra-figure` 10, `faces` 5, `other` 3, `face` 1, `geometry` 1. |
| The queued GPU batch | Both `inputs.zip` exist in the exchange with the sha256 `batch.json` records; no outputs. |

## Findings

### F1. A masked fix can be frozen without its mask ever being checked (High, inferred risk)

- Where: `eav/refsheets.py` `freeze` (145 to 186), `_clean_check` (109 to 133).
- Root cause: reference candidates are frozen from the check line report alone. `mask_outside` lives in the import
  check, and only `pick` reads the import check; reference candidates never go through `pick`.
- Evidence: call trace. `freeze` -> `_recorded` -> `_clean_check` -> write. No import of `importcheck` in the module.
- Impact: an anchor whose masked edit changed pixels outside the mask (or whose check never ran) can become the frozen
  reference of a whole film. This is the guarantee the design note names as the point of the route.
- Remediation: the freeze compares the very bytes being frozen with the source from the job's `inputs.zip`, exactly;
  when the zip is not in the checkout, only a current import-check row for the same sha256 counts; otherwise no freeze.
- Regression risk: a freeze on a checkout without the zip and without a current import-check report now stops. That is
  intended; the message says how to recover.
- Validation: `tests/test_fix_safety.py` `FreezeTests` (held, leaked with a forged clean report, zip absent, old report).

### F2. A mask leak leaves no ledger row (Medium, observed defect)

- Where: `eav/importcheck.py` `check_files` (148): rows are appended for `ref_paste` and `black_bands` only.
  `eav/cli.py` `cmd_pick` (8545 to 8549): the refusal is a message.
- Root cause: `mask_outside` was added as a verdict, not as a defect kind.
- Evidence: reading; the taxonomy had no kind for it.
- Impact: a repeated paste-back failure is invisible to the learning loop and to `film-score`'s owed-lessons hold.
- Remediation: one `mask_leak` gate row per leaked candidate sha256, whichever stage sees it first (import, pick,
  freeze), carrying candidate and source sha256, the mask's identity, pixel count, share, bounding box, distribution
  around the mask, stage, model configuration, reason, recovery and disposition.
- Regression risk: none for existing rows (append-only, new kind).
- Validation: `ImportCheckLeakTests`, `PickTests`, `FreezeTests` (row content and idempotency).

### F3. Review masks are judged as candidates (Medium, observed defect)

- Where: `eav/checkline.py` `check_job` (620) lists the job folder through `eav/cli.py` `_stills_files` (8370 to 8373),
  which returns every image file.
- Evidence: the production check report above (6 rows for 3 candidates).
- Impact: a mask can be reported "not clean" or, worse, reviewed and counted; reports are noisy and a mask's sha256 can
  enter the still review. `pick` was safe only because it filters by `--cN`.
- Remediation: one place lists a job folder and it never returns a review-only file: by name (`--mask`, `--overlay`,
  `--diff`, `--compare`), by the record's kind (`touchup_mask`, `retouch_mask`), hidden and temporary files.
- Regression risk: low; no caller wanted the masks (the film assembly already excluded them by other means).
- Validation: `DiscoveryTests`.

### F4. The mask check converts both pictures to RGB (Medium, inferred risk)

- Where: `eav/importcheck.py` `mask_outside` (92).
- Root cause: `convert("RGB")` on both sides before comparing.
- Impact: a change of alpha, a dropped alpha channel, a palette or bit-depth change, or a lossy re-encode that happens
  to round-trip are all invisible. The rule promised is "the source's pixels", and those are changes to them.
- Remediation: compare as decoded; a different size, mode, bit depth or a non-PNG candidate fails. The builder also
  refuses a masked item whose source is not an 8-bit RGB PNG, before any GPU time is spent.
- Regression risk: a masked edit of an RGBA source now fails where it used to pass silently. None exists.
- Validation: `FootprintTests`, `MaskOutsideTests`.

### F5. `pick` fails open when the mask row is missing (High, inferred risk)

- Where: `eav/cli.py` `cmd_pick` (8545 to 8546): blocks only on `verdict == "fail"`; `_import_check` (8619) trusts any
  report on disk.
- Root cause: the absence of a row is read as "not a masked edit".
- Reproduction: a report written before the row existed, or one whose row lacks `mask_outside`, lets a leaked
  candidate through (now a test: `PickTests.test_pick_does_not_trust_a_report_from_before_the_exact_check`).
- Remediation: the masked items are read from `inputs.zip`; a masked candidate passes only with a passing row; a report
  of an older `check_version` is run again; there is no override.
- Validation: `PickTests` (three cases).

### F6. The heal has no applicability check (High, observed defect)

- Where: `eav/touchup.py` `_heal` (308), `_heal_limits` (318 to 329); `eav/retouch.py` `fill_mask` (323).
- Root cause: a harmonic fill is determined by its boundary alone. It reproduces a flat or evenly graded ground and
  nothing else; every edge, shadow line or glow that crosses the selection is smeared into it, and the ring texture is
  single-pixel grain, which cannot draw a streak. The only limits were on size (3% of the picture per op, 6% in all),
  which admits a 39,000-pixel box on a 1328 x 1328 plate.
- Evidence: the three reproduced production heals; the calibration above.
- Impact: three owner rejections, and a route that looks free but produces unusable plates.
- Remediation: an eligibility measure on the band around the selection (flatness, boundary contrast, texture), run
  before the fill; an ineligible heal is refused with what was measured, recorded once, and routed to a masked edit.
  The check line replays recorded ops, so a heal made before the gate is flagged too.
- Regression risk: the gate is strict (8 of 74 kept speck fills would be eligible). It governs the touch-up `heal` op;
  the older `retouch` command keeps its own limits. A heal that used to be drawn may now be refused; the source stays.
- Validation: `EligibilityTests`, `HealRefusalTests`, `TouchupGateTests`; on the real plates all 5 recorded boxes are
  refused. That the check line's replay of the real job fails all 3 candidates is not in the record: the report on disk
  (`production/audiovisual/thakurda/review/check-touchup-plate-heal-20261215.json`) predates the fix (6 rows, the mask
  files judged as candidates, no `heal_ground` row) and was not written again; `TouchupGateTests` holds the behaviour.

### F7. The masked edit repaints at about one megapixel and scales back (Medium, unverified hypothesis)

- Where: `eav/templates/edit_cell.py.txt` (366 to 367, 390): the whole source is resized to `edit_size`, inpainted,
  resized back, and pasted inside the mask.
- Concern: on a 1328 x 1328 sheet the repainted region is scaled up by about 1.3 and may read softer than the source
  around it; a small box gets few latent tokens.
- Status: not measured. A crop-and-stitch at native resolution is the candidate; it must be benchmarked on the queued
  items before it replaces anything (`references/speed-cost-benchmarks.md`).

### F8. The import check rebuilds the mask with today's helpers (Low, inferred risk)

- Where: `eav/importcheck.py` `mask_outside` (93 to 94) executes the helper block of the current template.
- Assessment: sound in the safe direction. If the notebook that ran used other helpers and changed more than today's
  mask allows, the check fails. The risk is a false fail, never a false pass.
- Remediation: the row records the sha256 of the helper block and of the rebuilt mask, so a drift is visible.

### F9. Most reviewer defects are not learned (High for the learning loop, observed defect)

- Where: `eav/cli.py` `_learn_review` (2512 to 2530): `make_row(..., strict=False)` returns `None` for a kind the
  taxonomy does not hold and the kind is only printed.
- Evidence: 450 of 554 recorded reviewer defects (81%) have no ledger row. `extra-figure` with a hyphen is not matched
  by the alias "extra figure".
- Remediation: taxonomy version 2 with a versioned reviewer-vocabulary map, separator-insensitive exact matching, a
  retained and surfaced store for unclassified kinds, and an explicit field for a verified cause.

### F10. `still-review --job` crashes on a touch-up job (Medium, observed defect; found during implementation)

- Where: `eav/cli.py` `_job_review_media` (2497): `rec.root / job["inputs_zip"]` with `None` for a touch-up, a
  `TypeError` outside the caught exceptions.
- Impact: a healed plate can only be clean after a person's review record, and the command that takes that review
  stopped with a traceback for exactly this kind of job.
- Remediation: a touch-up's review words come from its manifest (source and op notes). Test: `DiscoveryTests`.

### F11. `exchange-collect` imports an edit job without the import check (High, inferred risk; found during implementation)

- Where: `eav/cli.py` `cmd_exchange_collect` (5736 at `dc29142c`): it calls `importer.import_job` and returns; only
  `cmd_import` and `pick` ran the import check, and no command runs it alone.
- Root cause: the check was added to `import` and never to the second import route.
- Evidence: read from the code; not seen happening, because the queued masked batch has not run.
- Impact: the queued reference-fix batch is an exchange batch with target `refs`, which skips `pick`. Its candidates
  would have reached the check line with no `mask_outside` row. Before this review that meant an unchecked mask could
  be frozen (F1); after the fixes for F1 and F5 it would have meant every candidate reads unreviewed and none can be
  frozen.
- Remediation: `exchange-collect` runs and prints the import check as `import` does, and `check-candidates` runs it
  itself for an edit job with no report or one from before the exact check. One ledger row per leak whichever stage
  finds it first. Tests: `FreezeTests.test_the_check_line_runs_the_import_check_a_collect_did_not_leave`,
  `test_exchange_collect_runs_the_import_check_as_import_does`.
- Regression risk: low; the check only reads files.

### F12. A reference fix could be built for, and frozen from, a quantized run (High, observed defect; found by the GPU run)

- Where: `eav/colab_jobs.py` `_edit_items` (a refs edit built with `"min_vram_gib": 0` and `"gpu": "l4"`);
  `eav/refsheets.py` `freeze` (no check of the precision the job ran at).
- Root cause: `job sheets` refuses a GPU below 70 GiB (bf16 only), but `job edit --refs` had no such floor, and
  nothing downstream read `transformer_precision`. The batch `edit-thakurda-reffix-20261215` was built that way.
- Evidence: the GPU run of 15 Dec 2026 (below). On an NVIDIA L4 the notebook loaded the transformer 4-bit NF4. All 18
  candidates kept every pixel outside their masks (`mask_outside` pass, 0 pixels, tolerance 0), and all 18 came out
  mottled and grainy inside them, with broken line art and smeared faces, seen at full size against the source. This
  agrees with two earlier notes in the repository (compute-budget.md: the NF4 edit "came out grainy", owner, 26 Nov;
  gpu-cost-routing.md: editing runs bf16, "never 8-bit or NF4", owner, 14 Dec). Whether the grain is the 4-bit
  transformer alone, or the inpaint pipeline with 2511 weights adds to it, is an **unverified hypothesis**: no bf16
  masked run exists yet to compare.
- Impact: about 5.7 compute units spent on candidates none of which can be used; without the fix, a grainy candidate that
  passed the mask check and a lenient review could have been frozen as canon.
- Remediation: `job edit` with target `refs` refuses a spec whose `min_vram_gib` is below 70 (the notebook then stops
  on a smaller GPU before any download), and `refpipe-freeze` refuses a candidate of an edit job whose manifest records
  a `transformer_precision` other than bf16. A manifest that records no precision is not judged (older jobs).
  Tests: `FreezeTests.test_a_reference_fix_is_built_for_bf16_only`,
  `FreezeTests.test_a_quantized_run_is_never_frozen_though_its_mask_held`.
- Regression risk: a reference fix can no longer be run on an L4 or an A100 40 GB at all. That is the intent.

### F13. A hand-written mask can sit beside the thing it is meant to change (Medium, observed defect; found by the GPU run)

- Where: the spec of `edit-thakurda-reffix-20261215-l1of2`, item `anchor-suppliants-default`: its one box
  `[188, 282, 402, 372]` lies on the wall to the left of the man's head; the stubble it was written for is at about
  x 400 to 560, y 430 to 500.
- Root cause: mask boxes are typed as pixel coordinates and nothing showed them on the picture before the run.
- Evidence: both candidates repainted a patch of wall and left the stubble; the box drawn on the source shows it.
- Impact: two candidates (about 12 GPU minutes) that could not have fixed the fault at any precision.
- Remediation: `mask-preview <job> --root <title>` writes each masked source with the region the model may repaint
  left bright and outlined and the rest dimmed (`review/mask-preview-<job>/`), from the built `inputs.zip`, using the
  same mask geometry as the import check. The procedure now opens these before `exchange-stage`.
  Tests: `MaskPreviewTests`. PROPOSED (not implemented): refusing `exchange-stage` of a masked job until a recorded
  look at the preview exists.

### F14. The batch runner leaves a job's heartbeat thread behind (Low, observed defect; found by the GPU run)

- Where: the batch notebook run through `eav_cli_batch.py`: after leg 1 finished and leg 2's cells redefined the
  namespace, leg 1's `_heartbeat` thread raised `NameError: name 'HEARTBEAT_STOP' is not defined`.
- Impact: a traceback in the log beside a healthy run; it can be mistaken for a job failure. No output was affected
  (leg 2's manifest is COMPLETE and its hashes verify).
- Remediation: fixed later the same day in `scripts/batch_notebook.py`: when a job ends, the driver sets that job's
  `HEARTBEAT_STOP` and waits (at most 10 s) for its `_heartbeat` thread before it clears the job's namespace.
  `tests/test_batch_notebook.py` runs a job with a heartbeat; on the old driver it fails with the same
  `NameError: name 'HEARTBEAT_STOP' is not defined` the GPU run showed. Limit: only batch notebooks built from now on
  carry the fix. The batches already built and queued on 15 Dec are pinned by their code hash and keep the old
  driver, so the same harmless traceback can still appear in their logs. Not yet seen on a GPU run.

### Observations that are not defects of this change

- The edit cell recorded seconds per image but no peak VRAM (332). Added, with torch and CUDA versions.
- `enable_model_cpu_offload()` is used on every card size (265, 274). On an 80 GB card that is avoidable overhead:
  a benchmark-first candidate, not changed here.
- `AGENTS.md` records the Modal month cap as lifted (8 Dec 2026, code ceiling US$100) while an earlier paragraph still
  states US$42.50. The later amendment governs; the file is the owner's and was not edited.

## The twelve aspects, in brief

| Aspect | Verdict |
|---|---|
| Correctness of the two routes | Heal: wrong tool for all three recorded uses (F6). Masked edit: paste-back is correct by construction on CPU; unproven on GPU. |
| Pixel preservation | The composite copies source pixels where the ramp is 0. The checks around it were incomplete (F1, F4, F5). |
| Freeze rules | Sound for sheets; a gap for edit fixes (F1). |
| Masks, coordinates, compositing | Box convention (x1, y1 exclusive), grow and feather agree between builder, cell and import check. No defect found. |
| Candidate discovery | F3. |
| QA | The check line had no notion of a local fix. Two detectors added (`heal_ground`, `fix_outside`). |
| Defect recording | F2, F9. |
| Reproducibility | Heal deterministic and reproduced. Masked edit: seeded, pinned diffusers, but unrun. |
| Tests | The 357-line test file covers the happy paths; nothing tested a leak past `pick`, a stale report, a freeze of a leak, or an unsuitable ground. |
| Security and operations | No new network or secret handling. `inputs.zip` is not in git, which is why the freeze needs the import-check fallback. |
| Compatibility | Legacy edit jobs build byte-identical `job.json` and `inputs.zip`; only the notebook text changed (pinned hash updated). |
| Documentation | The design note stated the outside-the-mask rule more strongly than the code enforced it. |
