# eav reference-v1: fixing a near-miss sheet or plate (design note)

Date: 15 December 2026. Status: owner-approved route ("Yes, local fill for plates, masked inpaint for anchors"), 15 Dec 2026.
Extends: `2026-12-14-eav-reference-pipeline-design.md` section 3.1 ("shot stills and fixes: Qwen/Qwen-Image-Edit-2511") and
section 3.2 (reference sheets, owner's one sitting). It changes no gate, cap or owner step.

## Why

The Thakurda sheets redo of 15 Dec returned 1 clean candidate of 30. Most failures carried one localized fault: a thick
moustache, a modern pen, a missing chadar, an empty picture frame on a wall, two figures in a courtyard, a lit lantern.
Re-rolling a whole sheet gives new faults as often as it removes old ones. A local fix keeps everything the review passed.

Before this change no fix route reached a sheet candidate on reference-v1:

- `retouch` (local CPU fill) and `job edit` (Qwen-Image-Edit) accepted only film-still keys (planned shots on reference-v1).
- The GPU retouch job (SDXL inpainting) is refused by `references/model-policy.json`.
- `refpipe-freeze` froze candidates of `sheets` jobs only.

## Design

Two routes, chosen by what the fault is.

| Fault | Route | Cost | Changes |
|---|---|---|---|
| An object to remove on a plain ground (a frame, a lamp, a figure in a plate) | `touchup --refs` with `heal` boxes: retouch's harmonic + ring-texture fill on the CPU | $0, deterministic | Only the boxes, feathered; at most 3% a mask, 6% an item |
| A face, facial hair, a prop or clothing on an anchor | `job edit --refs`, items with `"mask"` boxes: QwenImageEditInpaintPipeline (the 2511 components already loaded for canvas outpaint) repaints only the boxes; the source is pasted back outside them | Same as an edit candidate (about 185 s on an A100) | Only the grown boxes, feathered; union at most 25% |

Both produce `<name>--cN.png` candidates in a job whose target is `refs`. They then go through the same steps as a sheets
candidate: `check-candidates --job`, an independent canon review (`still-review sheet` and `record`), the owner's sitting, and
`refpipe-freeze`, which now also accepts a clean candidate of a refs touchup or edit job.

### Rules

- The 3%/6% heal limits are retouch's small-defect limits. Identity, pose and composition are never healed.
- A masked edit may change a face only on an unfrozen candidate. The owner sees it at the sitting, labelled as a fix of a
  named source candidate. A frozen anchor is never edited; a new pick replaces it through `refpipe-freeze --replace`.
- The source canon pass (lesson 19, S10) applies: every recorded fault of the source is folded into the instruction
  (`source_faults`) or carried (`source_faults_later`).
- The import check verifies that pixels outside a masked item's grown and feathered mask equal the source.
- Masked edits also work for film stills on any pipeline (a narrower repaint than a whole-image edit).

## Alternatives considered

- **Whole-image Qwen-Image-Edit on the sheet.** Works, but may drift costume, background or the other characters.
- **SDXL inpainting (GPU retouch job).** Refused by the model policy; reopening it would change the approved baseline.
- **Re-roll with stronger prompts.** Already tried (the redo itself); the faults moved rather than vanished.
- **OpenCV `inpaint` (telea/ns) for plates.** Smears on larger textured areas; the retouch fill keeps the wall's grain.

## Review pointers

- Code: `eav/retouch.py` (`fill_mask`), `eav/touchup.py` (`heal`), `eav/cli.py` (`touchup --refs`, `job edit --refs`),
  `eav/colab_jobs.py` (`_edit_items` refs mode, `mask`), `eav/templates/edit_cell.py.txt` (`masked_paste`, mask path),
  `eav/importcheck.py`, `eav/refsheets.py` (`freeze`).
- Tests: `tests/test_reference_fixes.py`.
- Docs: `SKILL.md` (Reference fixes), `references/reference-pipeline.md` (Fixing a near-miss sheet or plate),
  `references/visual-style.md` (Edit mask, Touch-up heal), `references/lessons.md` (15 Dec 2026).
- First use: `production/audiovisual/thakurda/specs/sheet-fixes-20261215-in.json` (to be split into the plate heal spec and
  the anchor masked-edit spec).
