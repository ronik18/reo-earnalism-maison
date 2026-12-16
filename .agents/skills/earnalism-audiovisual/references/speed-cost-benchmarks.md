# Speed and cost benchmarks

What each GPU stage is known to take and cost, where each number comes from, and how a faster or cheaper method is
tested before it may replace the present one. **No speed-up on this page has been measured.** Every candidate is
labelled BENCHMARK-FIRST (not measured), and every "after" figure is `not measured`.

Speed is never judged alone. A method that makes a candidate faster and a reviewer reject more of them costs more, not
less. The unit is **cost per accepted candidate**:

```
cost per accepted candidate = (seconds per candidate x hourly rate / 3600 + amortised load) / pass rate
```

Read with [GPU cost routing](gpu-cost-routing.md) (which host), [compute budget](compute-budget.md) (forecast and
reservation), [Colab operations](colab-operations.md), [efficiency playbook](efficiency-playbook.md) and
[model licences](model-licences.md). This page changes no rate, no cap and no default.

## 1. What the stages take today

"Repo-recorded" means the figure is written in the repository with its own source line; it was **not** measured again
for this page. `rates.json` is `production/audiovisual/rates.json`.

| Stage | Figure | Source | Status |
|---|---|---|---|
| Qwen-Image-Edit candidate, 40 steps, A100 80GB on RunPod | about 185 s each (145–227 s); about 200 s model load per job; about US$0.12 per candidate with load and pod start | `rates.json` `runpod_measured.edit` (14 Dec 2026 batch); [reference pipeline](reference-pipeline.md) section 3 | repo-recorded |
| The same stage, a second figure | about 130 s per candidate after a model load of about 10 minutes per pod | [GPU cost routing](gpu-cost-routing.md) (runs 13b, 13f, 13n) | repo-recorded; it disagrees with the row above and the difference is not explained in the repository |
| Qwen-Image-Edit, 40 steps, L4 with NF4 and offload | about 400 s per image | `rates.json` `edit` (26 Nov 2026); the forecast reserves 10 s a step | repo-recorded |
| Qwen-Image-Edit on a Colab A100 80GB | not measured | – | not measured |
| Qwen-Image-Edit masked edit, 40 steps, bf16 with offload, Colab G4 (RTX PRO 6000 Blackwell, 95.6 GiB) | mean 68.8 s and 70.1 s per image over 12 and 6 images (max 78.6 s); 1024 s for the first job with install and download, 427 s for the second on the same VM; 4.12 CU for 18 candidates | thakurda `decisions.jsonl` and `record.json`, 15 Dec 2026; [Colab profiles](colab-profiles.md) section 5 | measured, one batch |
| Qwen-Image-Edit peak VRAM | 39.16 GiB at bf16 with model CPU offload on the G4 (18 of 18 candidates) | the same run's outputs manifests | measured, one batch; no other GPU or setting has recorded it |
| Qwen-Image sheets and plates (50 steps, bf16), Colab G4 | mean 49.6 s per image over 12 images (max 50.8 s); 795 s for the job; 3.28 CU with allocation and Drive mount | thakurda job `sheets-thakurda-redo-20261215-l3of4`, 15 Dec 2026 | measured, one job; `rates.json` `sheets` is still the FORECAST and is not changed here |
| FLUX stills (legacy) | about 3.0 s a step, 11.9 s a still, on a Modal L40S; set-up about 300 s of a session | `rates.json` `stills` (27 Nov 2026); [Colab operations](colab-operations.md) | repo-recorded; the gate seconds are an estimate |
| A stills chunk on Modal | about US$0.19 and 5 minutes actual; about US$2.87 reserved until it settles | [efficiency playbook](efficiency-playbook.md) | repo-recorded |
| Narration | about 8.2 s a unit on a Modal L4 | `rates.json` `narration` (26 Nov 2026) | repo-recorded |
| Wan film clip, 1280x704 (legacy) | 900 s on an L4; 215 s on an A100 | `rates.json` `film_clips` (26–27 Nov 2026 pilots) | repo-recorded; decode and export are estimates |
| Wan film clip, 896x512 | 435 s on an L4; A100 not measured | `rates.json` `film_clips` | repo-recorded / not measured |
| Reel clip | about 500 s | `rates.json` `reel_clips` | repo-recorded |
| Music, retouch (SDXL inpaint, legacy) | estimates | `rates.json` `music`, `retouch` (ESTIMATE) | not measured |
| Colab L4 burn rate | 3.2 compute units an hour | `rates.json` `units_per_hour` (the owner, 6 Dec 2026) | repo-recorded |
| Colab A100, G4, H100 burn rate | other users' figures only | [GPU cost routing](gpu-cost-routing.md) | not measured here |
| RunPod A100 80GB price | about US$2.11 an hour (median of 21 runs) | GPU cost routing; `rates.json` `runpod_measured.edit` | repo-recorded |
| Modal A100-80GB price | about US$6.20 an hour (median of 8 runs) | GPU cost routing | repo-recorded |
| Gate pass rate and reviewer acceptance of masked edits | not measured (the first masked batch has not run) | – | not measured |

Derived, not measured: at 185 s and US$2.11 an hour a candidate is about US$0.11 of GPU time before load; the
repository's own all-in figure is US$0.12. Neither is a cost per **accepted** candidate, because no pass rate for
masked edits exists yet.

## 2. The baseline being benchmarked

The masked-edit route as the code runs it today (`eav/colab_jobs.py`, `eav/templates/edit_cell.py.txt`):

- Qwen-Image-Edit-2511 on the pinned `diffusers==0.37.0`; 40 steps at true CFG 4.0 by default (two transformer passes a
  step); one item at a time.
- The whole still is resized to about 1 megapixel, inpainted, scaled back to the source size (LANCZOS) and only the
  feathered mask boxes are pasted over the source, so every pixel outside the mask is the source's own.
- Precision is chosen from the attached GPU's VRAM: bf16 on a large card, 8-bit or NF4 below it.
  `enable_model_cpu_offload()` is used at every size.
- Not present in the code: a distilled or few-step adapter, `torch.compile`, step caching, batched candidates, a crop at
  native resolution.

## 3. Benchmark protocol

**Fixed input set.** The queued Thakurda reference-fix items, unchanged: 9 masked items, 2 candidates each, 18
candidates, 40 steps, CFG 4.0, seeds 1501–1509.

| Leg | Job | Items | Spec |
|---|---|---|---|
| 1 | `edit-thakurda-reffix-20261215-l1of2` | 6 near-miss anchors, 12 candidates | `production/audiovisual/thakurda/specs/sheet-fixes-20261215-in.json` |
| 2 | `edit-thakurda-reffix-20261215-l2of2` | 3 plates whose heal was refused, 6 candidates | `production/audiovisual/thakurda/specs/sheet-fixes-20261215-plates-in.json` |

The baseline run of this set is the GPU validation in [Colab profiles](colab-profiles.md). A candidate method is run on
the **same** items, seeds, GPU model and library versions, with one thing changed.

**Metrics, all of them, per run.**

| Metric | How it is read | Recorded by code today |
|---|---|---|
| Seconds per candidate | `manifest.json` `model.seconds_per_image`, per key | yes |
| Model load time | edit and retouch notebooks built from 15 Dec 2026: `manifest.json` `model.model_load_s` (this session's load, with any download of the weights). Measured once, 16 Dec 2026, edit bf16 on an RTX PRO 6000 Blackwell: 175.2 s in a fresh session with the download (first pass, from the log), 1.2 s in the second pass on the same VM (`edit-thakurda-reffix-resume-20261216`). Other kinds and older notebooks: wall time from the model cell's start to the first item, read by hand from the cell output | edit and retouch only |
| Peak VRAM | `manifest.json` `model.peak_vram_gib`, per key (`torch.cuda.max_memory_allocated`, so torch's own allocations only) | only by an edit notebook built from the current template; the queued batch's notebooks were built before that and do not (section 3, note) |
| GPU, precision, library versions | `manifest.json` `gpu`, `model.transformer_precision`, `model.diffusers`, `packages` | yes |
| Out-of-mask equality | `review/import-check-<job>.json`, `mask_outside` must pass for every candidate (added 15 Dec 2026) | yes |
| Gate pass rate | clean candidates over all candidates in `review/check-<job>.json` (`check-candidates`) | yes |
| Reviewer acceptance | candidates without a high or medium defect in the independent still review, over all candidates | yes (`still-review record`) |
| Cost per accepted candidate | the formula above, from the session's units or dollars and the two rates | computed by hand |

**Note on the queued notebooks.** `grep -c peak_vram_gib` on
`production/audiovisual/thakurda/jobs/edit-thakurda-reffix-20261215-l1of2/edit.ipynb` prints 0: the two queued jobs were
built before the edit cell recorded peak VRAM. For that batch as queued, read peak VRAM by hand (Colab's resources panel,
or `nvidia-smi`), or build the jobs again from the current skill under new job ids, which gives new notebook hashes and
a new batch to stage. Say in the record which was done.

**Rules.** One change per run. The reviewer does not know which method made a candidate. A run that fails
`mask_outside` on any candidate is a fail whatever its speed. Nothing is deleted between runs: each run is its own job
id, so its inputs hash, notebook hash and outputs stay on record.

**Where it is recorded.** One row per run in the title's `decisions.jsonl` (`scripts/decide.py`, kind `compute`): job
id, method, GPU, the metrics above, and the files they were read from. A figure enters `rates.json` only with its own
`source` line, as every figure there has.

## 4. Candidate optimisations

All **BENCHMARK-FIRST (not measured)**. Mechanisms, risks and licences are as reported by this session's research pass;
nothing in that report was independently measured, and each licence must be read again on its primary page before
anything is adopted. No expected gain is stated because none was measured on this workload.

| # | Candidate | Mechanism | Quality risk | Licence | Approval needed first | Status |
|---|---|---|---|---|---|---|
| 1 | Crop-and-stitch for masked items | Edit a crop around the mask at native resolution instead of the whole still at about 1 MP, then paste it back | Less scene context for the model; a seam at the crop edge | Existing model (Apache-2.0); no new dependency | root, after the benchmark | BENCHMARK-FIRST (not measured) |
| 2 | Full GPU placement on a large card | `pipe.to("cuda")` instead of CPU offload when VRAM is 70 GiB or more (the sheets cell already does this) | Out-of-memory with two references and the float32 decode | None | root, after the benchmark | BENCHMARK-FIRST (not measured). The knob exists since 16 Dec 2026: an edit spec's `"placement": "gpu"` (default `offload`, unchanged); benchmark job `edit-thakurda-reffix-gpu-20261216` is built on the fixed plates leg and waits for a card First GPU attempt, 16 Dec 2026 (`edit-thakurda-reffix-gpu-20261216`): out of memory on a 95 GiB card, made nothing, 1.03 CU. It ran in a session that still held 38.55 GiB from a stopped run (colab-profiles.md section 7), so it measures nothing about placement; queued again in a clean session. |
| 3 | A few-step Lightning adapter for Qwen-Image-Edit-2511 | A distilled LoRA at about 8 steps and CFG 1.0 | CFG 1.0 ignores negative prompts, which the learned guards use; its authors report blurred hair and weak small text; loading on the pinned diffusers is not verified | Apache-2.0 as reported | owner (a new model artefact; the design allows it as a trial only) | BENCHMARK-FIRST (not measured) |
| 4 | A mask-aware heal-artefact gate | CPU measures of the patch against its surrounding ring (sharpness ratio, noise ratio, boundary step) to reject a bad patch before a person sees it | Thresholds are uncalibrated; a wrong threshold rejects good patches or passes bad ones | Uses existing dependencies; one measure would need scikit-image (BSD-3 as reported) | root; calibrate on labelled candidates first | BENCHMARK-FIRST (not measured) |
| 5 | `torch.compile`, then step caching | Compile the transformer; reuse block outputs between steps | Recompiles when the edit size changes; caching changes pixels; only meaningful after candidate 2 | None | root, after candidates 1 and 2 | BENCHMARK-FIRST (not measured) |
| 6 | A small CPU inpainter for plain grounds | A LaMa ONNX model for object removal where the harmonic fill is refused | Fixed 512 input; trained on photographs, not on this painted style | Apache-2.0 as reported | owner (a new model in the stack and in `model-policy.json`) | BENCHMARK-FIRST (not measured) |
| 7 | FLUX.2 klein 4B as an editor | A smaller edit model | A different model changes the look; not in `model-policy.json` | Apache-2.0 as reported | owner (model policy and approved design) | BENCHMARK-FIRST (not measured) |
| 8 | A no-reference quality score for triage | A classical image-quality score to order candidates for review | It does not measure appeal or canon; low priority | Apache-2.0 as reported | root | BENCHMARK-FIRST (not measured) |

Candidate 4 is a check of a patch after it is drawn. It is distinct from the heal eligibility gate added on 15 Dec 2026
(`eav/patchgate.py`), which judges the ground before any fill and whose limits are calibrated on labelled samples
([`calibration/heal-eligibility.json`](calibration/heal-eligibility.json)).

Order of work, if any is authorised: 1 and 2 first (no new model, no new licence), then 4, then the rest.

## 5. Rejected options

Rejected on licence or on a standing rule, without a benchmark. "As reported" means the research pass's reading; a
rejected option is reopened only by reading the licence text itself.

| Option | Reason |
|---|---|
| Qwen-Image-2.1 and its Turbo variant | Qwen Research License: non-commercial, as reported |
| Qwen-Image-Layered | Low working resolution (a 640 bucket), as reported |
| FLUX.1 Fill dev, FLUX.1 Kontext dev | FLUX.1 [dev] Non-Commercial License |
| FLUX.2 dev, FLUX.2 klein 9B | Non-commercial, as reported from the klein model card; the dev licence text was not read |
| FLUX 3 Klein | Licence not verified |
| MAT inpainting | CC BY-NC 4.0 |
| BrushNet, PowerPaint | SD 1.5 or SDXL bases; `model-policy.json` refuses SDXL inpainting on reference-v1 |
| int4, GGUF or fp8 quantised Qwen builds | Break the bf16 quality rule in [GPU cost routing](gpu-cost-routing.md) |
| Wan 2.2 Lightning and similar Wan speed-ups | Wan is refused on reference-v1 |
| LTX-2.5 | A community licence, not Apache or MIT, as reported |
| MiniMax H3 open weights | The licence excludes the US, the UK, the EU and Korea, as reported; US and GB are active regions |
| MAGI-2 preview, Wan 2.2 Animate 2 | Do not fit a single Colab A100, as reported |
| TruFor, Noiseprint | Non-profit use only |
| pyiqa | PolyForm Noncommercial |
| ManTra-Net, IML-ViT | Licence not verified |

The research pass found no openly licensed, commercially usable image-to-video model newer than the policy's list that
fits a single Colab A100. That is a reported finding, not a measurement.

## 6. Acceptance rule

A candidate replaces the present method only when **all** of these hold, on the fixed set, measured:

1. `mask_outside` passes on every candidate (for a masked method).
2. Gate pass rate is not worse than the baseline's.
3. Reviewer acceptance is not worse than the baseline's.
4. Cost per accepted candidate is lower.
5. Its licence has been read on the primary page and recorded in [model licences](model-licences.md), and any approval
   in its row above has been given.
6. The result is recorded in the title's `decisions.jsonl`, with the two job ids compared.

Faster with a lower pass rate is a rejection. A tie on quality with no cost gain is a rejection (no change for its own
sake). With 18 candidates one candidate is 5.6 points of pass rate, so a small difference in either direction is not
evidence; say so in the record instead of rounding it into a result. An adopted method is promoted and can be retired
as [improvement loop](improvement-loop.md) describes.

## 7. Before and after

| Measure (fixed set, A100 80GB) | Before (present method) | After (any candidate) |
|---|---|---|
| Seconds per candidate | about 185 s on RunPod (repo-recorded, a different batch); on the fixed set: not measured | not measured |
| Model load time | about 200 s per job on RunPod (repo-recorded); on Colab: not measured | not measured |
| Peak VRAM | not measured | not measured |
| Out-of-mask equality | on an A100: not measured. On an L4 at NF4 and on a G4 at bf16 (tables below): 18 of 18 exact each | not measured |
| Gate pass rate | not measured | not measured |
| Reviewer acceptance | not measured | not measured |
| Cost per accepted candidate | not measured | not measured |

The "before" column is filled by a bf16 GPU validation run on an A100 80GB; the "after" column only by a benchmark run
under section 3. No A100 was available on 15 Dec 2026, so the bf16 baseline below is on another 80 GB-class card and
the A100 column stays as it is.

Measured, the fixed set on an NVIDIA RTX PRO 6000 Blackwell at bf16 (Colab G4, 15 Dec 2026, one batch, the present
method; source: the title's `decisions.jsonl` rows and [Colab profiles](colab-profiles.md) section 5):

| Measure (fixed set, G4 95.6 GiB, bf16) | Measured |
|---|---|
| Seconds per candidate | mean 68.8 (12 anchors' candidates), mean 70.1 (6 plates' candidates); max 78.6 |
| Model load time | not recorded as its own figure; the first job took 1024 s for about 826 s of image time |
| Peak VRAM | 39.16 GiB (model CPU offload) |
| Out-of-mask equality | 18 of 18 exact (0 pixels, tolerance 0) |
| Gate pass rate (clean on the check line) | 0 of 18 (detectors that need OpenCV or OCR were unreviewed where the check ran) |
| Reviewer acceptance (independent still review) | 2 of 18 (0 of 12 anchors, 2 of 6 plates) |
| Compute units | 4.12 for the batch (3.09 and 1.03, from the balance) |
| Cost per accepted candidate | 2.06 CU on these 2; one batch, not a rate |

Measured, the fixed set on an NVIDIA L4 at NF4 (15 Dec 2026, one batch, the present method; source: the title's
`decisions.jsonl` compute rows and [Colab profiles](colab-profiles.md) section 5). This is not the A100 baseline and is
not a precision a reference fix may use:

| Measure (fixed set, L4 22 GiB, NF4) | Measured |
|---|---|
| Seconds per candidate | mean 362.6 (12 anchors' candidates), mean 370.6 (6 plates' candidates); max 410.0 |
| Model load time, peak VRAM | not recorded |
| Out-of-mask equality | 18 of 18 exact (0 pixels, tolerance 0) |
| Gate pass rate (clean on the check line) | 0 of 18 (review not run; several detectors unreviewed) |
| Usable at full size (root's look) | 0 of 18 |
| Compute units | about 5.7 for the batch (3.91 measured for the first leg, 1.78 computed for the second) |
| Cost per accepted candidate | undefined: none accepted |
