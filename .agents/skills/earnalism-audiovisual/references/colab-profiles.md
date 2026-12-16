# Colab profiles

Colab is an **execution layer**: it runs a notebook the skill built, in the owner's own account, and hands the outputs
back. It decides nothing. The model, the steps, the candidates, the hard stop and the reservation are fixed when the
job is built (`eav job`, `eav/colab_jobs.py`); the notebook is inert until the owner sets `RUN = True`. Running a
session, and any spend past a cap, are the owner's.

This page names three **profiles**. A profile is only a name for a combination of knobs that already exist; there is no
`--profile` flag, no profile file and no code that knows these names. Mechanics are in
[Colab operations](colab-operations.md), [Colab exchange](colab-exchange.md) and [compute budget](compute-budget.md);
this page repeats none of them.

Commands below run from `skills/earnalism-audiovisual/software` as `python3 -m eav.cli ...`; `R` is the title root and
`RATES` is `production/audiovisual/rates.json`.

## 1. The knobs that exist

| Knob | Where it is set | Range and default | What it changes |
|---|---|---|---|
| Stills candidates (legacy FLUX) | `job stills --candidates {1,2,3}`, the title's `stills_candidates`, or an item's `candidates` | 1 to 3 on the command, at most 4 in a spec; the film route uses 1 | Stills per key |
| Stills size | an item's `width`, `height` | default 1024; steps are pinned at 4 | Output size |
| Edit steps | an edit item's `steps` | 8 to 50, default 40 | Sampling steps of that item |
| Edit guidance | an edit item's `true_cfg_scale` | 1.0 to 10.0, default 4.0 | True CFG of that item |
| Edit candidates | an edit item's `candidates`; `refpipe-compose --candidates N` | 1 to 4; compose default 3 | Candidates per item |
| Edit seed, refs | an edit item's `seed`, `refs` | at most 2 refs | Reproducibility; the frozen anchors used |
| Edit mask | an edit item's `mask` `{boxes, grow, feather}` | 1 to 12 boxes, at most 25% of the image; grow 0–64 (16), feather 0–48 (12) | The region repainted; everything else stays the source |
| Minimum VRAM | a spec's top-level `min_vram_gib` | 0 to 80; sheets need 70 or more | The notebook refuses a smaller GPU before any download; above 24 the job prefers an A100 |
| L4 fallback | a spec's top-level `gpu_fallback` | `"l4"` or `"none"`; none for edit and sheets by default | Whether an A100 job may run on an L4, and what the forecast reserves |
| Pilot | an edit spec's `pilot` `{job, review}` | required above 20 candidates; the pilot is at most 6 shots | The batch is refused until the pilot is imported and reviewed |
| Legs | `refpipe-batches --lo --hi` | 40 and 60 shots by default | How a shot list is cut into jobs |
| Film-wide | `job stills --film N --film-wide` | – | One spec for the whole film, split into sessions |
| Wan resolution (legacy) | a shot's `wan_res` | `1280x704` or `896x512` | Clip size; 24 steps and 121 frames are pinned |
| Narration batch | a narration spec's `batch` | 1 to 32, default 8 | Units synthesised per call |
| Redo and resume | `job --redo-units JOB:UNIT[,UNIT]`, `--replace-chunk`, `--resume JOB --from SOURCE` (film clips only), `--within-reserve SHA` | – | Rebuild part of a job inside the recorded reserve |
| Batch notebook | `scripts/batch_notebook.py R SLUG JOB_ID [...] [--budget-hours 6] [--branch B] [--exchange]` | budget 6 h by default | Several built jobs in one runtime, one GPU allocation |

**Not knobs** (fixed in code, so no profile may claim to set them):

- The model of a job kind. An edit job is Qwen-Image-Edit-2511, a sheets job is Qwen-Image; a job cannot choose.
- The edit working size: the still is worked at about 1 megapixel and returned at the source size.
- The Qwen-Image-Edit precision. The notebook reads the attached GPU's VRAM: bf16 from 70 GiB, 8-bit from 30 GiB, NF4
  below. The only way to force bf16 is `"min_vram_gib": 70`, which makes the notebook refuse a smaller card;
  `refpipe-compose` writes it into every spec it composes.
- Sheets settings: 50 steps, CFG 4.0, 3 candidates, 7 allowed sizes, bf16 on 70 GiB or more.
- The hard stop: the job's forecast seconds, written into the notebook.

There is no `eav batch` subcommand: batching is `scripts/batch_notebook.py`.

## 2. The three profiles

Each is a named combination of the knobs above, for a reference-v1 title. Model, working size and sheets settings are
the same in all three, so a Preview is the same picture quality per candidate as Production: it is fewer candidates
and fewer shots, never a weaker model. Whether fewer steps would be acceptable is not measured, and lowering a prepared
job's quality to save time is a red flag in SKILL.md; no profile does it.

| | Preview | Production | Flagship |
|---|---|---|---|
| What it is for | The pilot: a truthful look at a few shots before a batch is built | The default route of a film | A film, or its peak shots, where the owner wants the widest choice |
| Shots | at most 6, one of each instruction kind in the batch | every shot, in legs | the shots root names (peaks, covers, hands, groups) |
| Edit candidates | 1 | 3 (the compose default) | 4 (the maximum) |
| Steps, CFG | 40, 4.0 (defaults) | 40, 4.0 (defaults) | 40, 4.0 (defaults) |
| `min_vram_gib` | 70 | 70 | 70 |
| `gpu_fallback` | none | none | none |
| Sheets | not built | 3 candidates per anchor or plate (pinned) | the same (pinned) |
| Hosted motion | none | at most 1 shot in 10 per film | the same cap; it is a rule, not a knob |
| Run as | one job | legs in one batch notebook | its own job, after Production's picks |
| Review | the pilot canon review, which the batch spec names | check line, canon review, pick | the same |

**Preview.**

```sh
python3 -m eav.cli refpipe-compose --root R --shots specs/pilot-shots.json --candidates 1 --out specs/pilot-compose.json
# specs/pilot-edit.json = the "pass1" object of pilot-compose.json (it already carries "min_vram_gib": 70)
python3 -m eav.cli job edit --root R --rates RATES --spec specs/pilot-edit.json --job-id edit-<title>-pilot
```

**Production.**

```sh
python3 -m eav.cli refpipe-sheets-spec --root R --input specs/sheets-in.json --out specs/sheets.json
python3 -m eav.cli job sheets --root R --rates RATES --spec specs/sheets.json
python3 -m eav.cli refpipe-compose --root R --shots specs/shots.json --out specs/compose.json
python3 -m eav.cli refpipe-batches --root R --items specs/compose.json --out specs/legs.json
# one spec per batch of legs.json: {"target", "min_vram_gib": 70, "items", "pilot": {"job", "review"}}
python3 -m eav.cli job edit --root R --rates RATES --spec specs/<leg>.json --job-id edit-<title>-<leg>
python3 scripts/batch_notebook.py R <slug> edit-<title>-<leg1> edit-<title>-<leg2> --exchange
```

**Flagship.**

```sh
python3 -m eav.cli refpipe-compose --root R --shots specs/flagship-shots.json --candidates 4 --out specs/flagship-compose.json
# specs/flagship-edit.json = its "pass1" object
python3 -m eav.cli job edit --root R --rates RATES --spec specs/flagship-edit.json --job-id edit-<title>-flagship
```

`refpipe-compose` writes `{schema, pass1: {target, min_vram_gib, items}, pass2, guards}`; the spec `job edit` reads is
the `pass1` object, saved as its own file, and it already carries `"min_vram_gib": 70`. Shots that wait for a second
pass are composed later with `refpipe-compose --pending <compose output> --after-job <the picked pass-1 job>`. No
command writes the per-leg spec files: root cuts them from the `refpipe-batches` output and keeps `min_vram_gib` in
each.

In every profile the spec that `job edit` reads carries `"min_vram_gib": 70` at its top level, and a batch of more than
20 candidates carries its `pilot` block. A spec written by hand does not get the VRAM floor unless it says so: the
queued reference-fix specs do not, and their jobs were built with `min_vram_gib` 0 (section 5).
`job edit` refuses a job over the route limit and names the number of legs; it reserves the forecast before it writes
anything. A fix of a frozen reference uses `job edit --refs --spec ...` with a `mask` on each item.

What the profiles cost is whatever each job's forecast reserves; no per-profile figure exists. Seconds per candidate
on a Colab A100 are not measured ([speed and cost benchmarks](speed-cost-benchmarks.md)).

On the legacy route the same three names map to: Preview, `job stills --film N --film-wide --candidates 1` and
`wan_res` `896x512`; Production, 1 stills candidate, `wan_res` by shot, 2 takes per Wan shot as the film recipe says;
Flagship, `--candidates 3` on the named keys and `1280x704`. reference-v1 refuses FLUX stills and Wan clips.

## 3. Resume and caching, as implemented

- **Re-run guard.** Every notebook refuses a Drive folder that already holds a COMPLETE `manifest.json` of the same job
  id.
- **The clock.** A session writes `sessions.jsonl`; a later session's hard stop is shortened by the seconds earlier
  sessions used, and an item starts only if the time left covers the last item's duration (`may_start`). A job never
  runs past its reserved seconds, across any number of sessions.
- **Per-item resume exists for:** narration, stills, music, sheets, edit and retouch (`progress.jsonl`: a finished item
  whose file is present with its logged sha256 is skipped) and film clips (`done.json`).
- **Edit and retouch resume (15 Dec 2026). Edit: VERIFIED on a GPU (16 Dec 2026); retouch: IMPLEMENTED — VALIDATION
  PENDING on a GPU.** A notebook built from that date journals every finished candidate; a second "Run all" makes
  only the rest (section 7, with the GPU result). Retouch is proven only by running the built cells against stand-ins
  for the model (`tests/test_edit_resume.py`).
  **Notebooks built earlier have no resume**: they start again at the first item, and their introduction says so only
  if they were built on 15 Dec (older ones wrongly say "finished items are kept"). A Drive-less run keeps its journal
  on the VM's own disk, so its resume helps only while that VM lives.
- **Weights.** A Colab notebook sets no cache directory: weights download to the VM's own disk and are gone when the
  runtime ends. A batch notebook keeps one runtime, so a model downloaded for its first job is on disk for the next,
  but each job loads it again in a fresh namespace. Nothing is cached in Drive. (Modal and RunPod keep a volume cache;
  see [Modal route](modal-route.md), [RunPod route](runpod-route.md).)
- **Outputs.** Through the R2 exchange (`exchange-stage`, `exchange-collect`) or, by hand, `import <job> --root R --from
  <folder>`.

## 4. A notebook is built from the canonical skill at a recorded hash

1. A notebook is only ever written by `eav job` from `skills/earnalism-audiovisual/software` (the canonical skill, not
   the `.agents/` mirror and not a hand edit). Its code cells are the skill's templates.
2. `jobs/<job>/build-manifest.json` (schema `earnalism.audiovisual-build.v1`) records `notebook_sha256` and
   `inputs_sha256`, with the model repo, the diffusers pin, the licences, the hard stop and the GPU plan. Because the
   notebook embeds the template code, `notebook_sha256` is the recorded code hash of what will run.
3. It is checked again before anything runs or returns: `scripts/batch_notebook.py` refuses a job whose notebook or
   inputs differ from the build; the batch driver reads each job's notebook from Drive and compares its sha256;
   `scripts/colab_cli_job.py --check` does the same; the importer compares the outputs' record with the build.
4. A batch notebook is identified by the hash of its code cells with `RUN` normalised
   (`python3 scripts/colab_cli_batch/eav_cli_batch.py --hash colab_batch.ipynb`), because opening it in Colab rewrites
   the file. The decisions row that queues a batch names that hash.
5. **Commit first.** SKILL.md: a Colab job is not started with skill edits uncommitted; the record must name the code.
   The build manifest does not record a git commit: the tie to a commit is the committed job folder and the branch the
   prompt links to. A template changed after a job was built does not change that job; to run new template code, build
   a new job under a new id.

## 5. GPU validation procedure for masked edits

**Status (15 Dec 2026): VALIDATED ON A GPU AT bf16 for execution and out-of-mask preservation; picture acceptance
is LOW and the route is not yet a dependable fix.** Two batches of the same 18 candidates ran on real GPUs. On an
NVIDIA L4 at 4-bit NF4 every candidate was exactly the source outside its mask and none was usable inside it. On an
NVIDIA RTX PRO 6000 Blackwell (Colab's G4, 95.0 GiB) at bf16, the only precision a reference fix may be built for or
frozen from, all 18 were again exactly the source outside their masks (0 differing pixels, tolerance 0, in the notebook,
at import and on the check line), the pictures are coherent and in style, and an independent still review accepted 2 of
18 as clean (0 of 12 character anchors, 2 of 6 location plates). No candidate was picked or frozen. One batch per
precision on one title: these are counts, not rates. No document may call the route's picture quality validated.
The measured results are under the two "Result of the run" headings below. Added on 15 Dec 2026 and exercised by
this procedure: exact out-of-mask pixel equality checks for masked edits at import, pick and reference freeze; heal
eligibility, which routed three plates to this batch; candidate discovery that no longer treats `--mask.png`, overlays
or temp files as candidates.

The queued batch is `edit-thakurda-reffix-20261215` (title root `T` = `production/audiovisual/thakurda`): leg
`edit-thakurda-reffix-20261215-l1of2` (6 anchors, 12 candidates) and `edit-thakurda-reffix-20261215-l2of2` (3 plates,
6 candidates), 9 masked items at 40 steps, CFG 4.0, seeds 1501–1509.

**Before the session (root).**

1. Confirm the build: for each leg, `sha256sum T/jobs/<job>/edit.ipynb` equals `notebook_sha256` in its
   `build-manifest.json`; `python3 scripts/colab_cli_batch/eav_cli_batch.py --hash
   T/batches/edit-thakurda-reffix-20261215/colab_batch.ipynb` equals the hash in the queueing row of
   `T/decisions.jsonl`.
2. Check the exchange has not expired (the queueing row gives the expiry). If it has, sign again and run
   `python3 -m eav.cli exchange-stage <job> --root T --signed <file>` for each leg, as
   [Colab exchange](colab-exchange.md) describes. Never print or open `exchange.json`.
3. Look at every mask before any GPU time: `python3 -m eav.cli mask-preview <job> --root T` writes each masked source
   with the region the model may repaint left bright and outlined (`T/review/mask-preview-<job>/`). The bright region
   must cover the whole thing the instruction changes. In the run of 15 Dec one box lay on a wall beside the chin it
   was written for. Build again if a box is wrong.
4. Know what the queued notebooks do and do not do. (From 15 Dec 2026 `job edit` refuses a reference fix whose spec
   has `min_vram_gib` below 70, so a new build cannot repeat what follows.) Both legs were built with `min_vram_gib` 0 and prefer an L4, so
   they will **not** refuse a small GPU: on an A100 80 GB they run bf16, on an A100 40 GB 8-bit, on an L4 NF4. They
   were also built before the edit cell recorded peak VRAM, the torch and CUDA versions and the in-notebook
   out-of-mask count (`grep -c peak_vram_gib T/jobs/<job>/edit.ipynb` prints 0). Either run them as queued and read
   those by hand, or build the two jobs again from the current skill under new ids with `"min_vram_gib": 70` and stage
   a new batch. Record which.

**The session (the owner, in the owner's Colab).** Follow the batch prompt
`production/audiovisual/codex-prompts/owner-colab-batch-2026-12-15-083437-edit-thakurda-reffix-20261215-1.md`: verify
staging in Drive, choose the A100 before connecting, write down the compute-unit balance, set `RUN = True` in the
first cell, Run all once, wait for `batch finished`, write down the balance after. For a bf16 validation the GPU must
have at least 70 GiB (on Colab: an A100 with 80 GB, an H100 or a G4); a run on a smaller card is still recorded, as a
run at that precision.

**While it runs, write down** the GPU model Colab shows, the time the model cell starts and the time the first item
starts (load time), and the highest GPU memory in Runtime → View resources (peak VRAM, when the notebook does not
record it).

**After the session (root), per leg.**

```sh
python3 -m eav.cli import <job> --root T --from <the job's downloaded Drive folder> --units <CU Colab shows>
python3 -m eav.cli check-candidates --root T --job <job>
python3 -m eav.cli still-review sheet --root T --job <job>
python3 -m eav.cli still-review record --root T --job <job> --results <the reviewer's file> --reviewer <name>
```

- **Import and import check.** `import` verifies the outputs against the build, imports them and, for an edit job, runs
  and prints the import check. It writes `T/review/import-check-<job>.json`; the `mask_outside` verdict must be `pass`
  for every candidate (zero differing pixels outside the mask). A `fail` or an `unreviewed` verdict is not a pass: it
  fails the validation, and `pick` and `refpipe-freeze` refuse that candidate.
- **If the outputs come back through the exchange instead**
  (`python3 -m eav.cli exchange-collect <job> --root T --units <CU>`): from 15 Dec 2026 `exchange-collect` runs and
  prints the same import check after it imports, and `check-candidates` runs it itself when an edit job has no report
  or one from before the exact mask check. (Before that change a collected edit job was left without the report.)
  Confirm that `T/review/import-check-<job>.json` exists before reading the check line.
- **Check line.** `check-candidates` writes `T/review/check-<job>.json` and exits 5 when no candidate is clean.
- **Review.** The independent reviewer opens every candidate at full size against its source and its mask, and records
  each.
- **Freeze.** These are reference fixes (target `refs`), so the pick is the owner's and is recorded by the freeze, only
  from a clean candidate; the freeze compares the mask once more on the bytes being frozen:
  `python3 -m eav.cli refpipe-freeze --root T --picks <picks file> --by <owner> --quote "<the owner's words>"`.

**What to record.** One row per leg in `T/decisions.jsonl`:

```sh
python3 scripts/decide.py --root T --kind compute --what "<the result, below>" --evidence "<the files read>"
```

| Record | Read from |
|---|---|
| The commands run, in order | the shell history of the steps above |
| Job id, `notebook_sha256`, `inputs_sha256`, the batch code hash | `build-manifest.json`, `--hash` |
| Library versions | outputs `manifest.json` `packages` and `model.diffusers` (and `model.torch`, `model.cuda` from a notebook built after 15 Dec 2026) |
| GPU model and VRAM | `manifest.json` `model.gpu`, `model.vram_gib`; the name Colab showed |
| Precision actually used | `manifest.json` `model.transformer_precision` |
| Seconds per image, per key | `manifest.json` `model.seconds_per_image` |
| Model load time | noted by hand |
| Peak VRAM | `manifest.json` `model.peak_vram_gib` when present; otherwise noted by hand, and say so |
| Mask footprint | `manifest.json` `model.mask_items` (`changed_share` per key) |
| Compute units before and after, elapsed seconds, sessions | the owner's report; `manifest.json` `elapsed_seconds`, `sessions` |
| Results | `mask_outside` pass count, clean candidates over all (`check-<job>.json`), the reviewer's accepted count, the candidates picked or that none was |

Then, and only then: update this section's status, put the measured figures in
[speed and cost benchmarks](speed-cost-benchmarks.md) section 7 with their source, and add a `source` line to
`rates.json` if a rate is to be used. A result on 18 candidates is one batch; record it as that.

### Result of the run of 15 Dec 2026 (one batch, 18 candidates, NVIDIA L4, NF4)

Run as queued (old template, `min_vram_gib` 0) through the Colab CLI on the owner's Mac, session `rfx-l4`; A100 80 GB,
H100 and A100 40 GB all returned no capacity. Source of every figure: the two `compute` rows of 15 Dec in
`T/decisions.jsonl`, the outputs manifests copied into `T/record.json`, and `T/review/import-check-<job>.json`.

| Measure | Leg l1of2 (6 anchors, 12 candidates) | Leg l2of2 (3 plates, 6 candidates) |
|---|---|---|
| GPU, VRAM | NVIDIA L4, 22.0 GiB | the same session |
| Precision | transformer NF4 (five modules kept bf16), text encoder bf16, VAE decode float32, CPU offload | the same |
| Libraries | diffusers 0.37.0, torch 2.14.1+cu130, transformers 5.24.1, bitsandbytes 0.51.0 | the same |
| Seconds per image | mean 362.6, max 371.2 | mean 370.6, max 410.0 |
| Job seconds | 4662.8 | about 2360 |
| Compute units | 3.91 (balance before and after, allocation and Drive mount included) | 1.78 (L4 rate times minutes; the balance was shared with another session by then) |
| Model load time, peak VRAM | not recorded | not recorded |
| `mask_outside` (import check v2) | pass 12 of 12, 0 pixels, tolerance 0 | pass 6 of 6, 0 pixels, tolerance 0 |
| `fix_outside` (check line) | pass 12 of 12 | pass 6 of 6 |
| Clean candidates | 0 of 12 (canon review not run) | 0 of 6 (review not run) |
| Usable at full size (root's look, not an independent review) | 0 of 12 | 0 of 6 |
| Picked | none | none |

What was seen: every repainted region is mottled and grainy, with broken line art and smeared faces on the anchors.
On the plates the frame, the two people, the candle and the lantern were removed, but the patch shows; the lamps' glow
outside the boxes stayed with no lamp. One anchor's box was on the wall, not the chin. This matches the repository's
earlier notes that an NF4 edit is grainy. It is one batch at one precision: it says nothing about bf16.

### Result of the bf16 run of 15 Dec 2026 (one batch, 18 candidates, RTX PRO 6000 Blackwell, bf16)

Jobs `edit-thakurda-reffix-bf16-20261215-l1of2` and `-l2of2` (`min_vram_gib` 70, the corrected box for
`anchor-suppliants-default`, the first leg's masks looked at with `mask-preview`), run without Drive as two `colab exec` files
(`scripts/colab_cli_job.py`) on one Colab session, `rfxd-g`, on the owner's Mac. The A100 80 GB and H100 returned no
capacity on every request that day; the G4 was granted at 19:53 UTC after seven rounds. Source of every figure: the
`compute` and `review` rows of 15 Dec in `T/decisions.jsonl`, the outputs manifests in `T/record.json`,
`T/review/import-check-<job>.json`, `T/review/check-<job>.json` and `T/review/still-review.json`.

| Measure | Leg l1of2 (6 anchors, 12 candidates) | Leg l2of2 (3 plates, 6 candidates) |
|---|---|---|
| GPU, VRAM | NVIDIA RTX PRO 6000 Blackwell Server Edition, 95.0 GiB (the run manifest's `vram_gib`; 176 GB RAM) | the same session |
| Precision | transformer bf16, text encoder bf16, VAE decode float32, CPU offload | the same |
| Libraries | diffusers 0.37.0, torch 2.14.1+cu130, CUDA 13.0, transformers 5.24.1, accelerate 1.16.0 | the same |
| Seconds per image (40 steps, true CFG 4.0, 1328 px out) | mean 68.8, max 75.2 | mean 70.1, max 78.6 |
| Job seconds (install, download, load, images, upload) | 1024 | 427 (model files already on the VM) |
| Peak VRAM | 39.16 GiB on every candidate | 39.16 to 39.17 GiB |
| Model load time | not recorded as its own figure (the job took 1024 s for about 826 s of image time) | not recorded (427 s for about 421 s of image time) |
| Compute units | 3.09 (balance 776.90 to 773.81, allocation included) | 1.03 (773.81 to 772.78) |
| Out-of-mask count in the notebook | 0 on 12 of 12 | 0 on 6 of 6 |
| `mask_outside` (import check) | pass 12 of 12, 0 pixels, tolerance 0 | pass 6 of 6 |
| `fix_outside` (check line, against the source on disk) | pass 12 of 12, max difference 0 | pass 6 of 6, max difference 0 |
| Independent still review: clean | 0 of 12 | 2 of 6 (`plate-nayanjor-glory-night`, both candidates) |
| Clean on the check line | 0 of 12 | 0 of 6: the two reviewed-clean plates still carry `unreviewed` detector rows (their hands and faces rows waited for a `<stem>.gate.json`, which only the stills notebook wrote at this run; OpenCV and OCR were also not installed where the check ran, and installing them would not have cleared those two rows) |
| Picked or frozen | none | none |

What the reviewer saw (one independent sub-agent per leg, every candidate opened beside its source; root's own look
agrees on the kind of fault and was more lenient on four candidates, so the reviewer's count is the one recorded):

- **Removing a small object from a plain or repeating ground works.** Two people between columns were removed with no
  trace on both candidates. A picture frame was removed cleanly on one candidate and left a faint streak on the other;
  that plate is still not clean because of a lit candle the edit was never asked to remove.
- **A box cannot remove light that spills outside it.** With the lamp and lantern gone from the ruin plate, their warm
  glow outside the boxes is frozen and has no source, and the redrawn boxes read as grey rectangles in it. The mask
  would have to cover the whole light pool.
- **Edits on a face redraw the face.** Where a box covered most of a face (narrator, father, deputy, one babu), the
  person no longer reads as the same character, and removing one feature took others with it (a moustache that was
  to be kept, a mouth, a nose).
- **New cloth or hair stops at the box.** Whiskers and draped chadars end in a flat, blurred line at the box edge.
- **Clothing instructions were mostly ignored** (sleeves still rolled, a buttoned waistcoat unchanged), and small
  skin regions came back a different tone or as a smear.

**What remains.** The route is safe (it cannot change a pixel outside its mask) and runs at full precision in about
70 s a candidate, but on this evidence it is a tool for removing a small object from a simple ground, not for changing
a character's features. A character fix is better regenerated from a corrected brief. Open, each PROPOSED (not
implemented): a mask that follows the thing being changed and its light or shadow instead of boxes; a second batch on
other titles before any pass rate is stated; something that judges a reference candidate's hands and faces on the check
line, whose two rows waited at this run for a `<stem>.gate.json` that only the stills notebook wrote, so that no sheet,
edit or touch-up candidate could become clean there and installing the detectors (OpenCV, OCR) where `check-candidates`
runs would not have cleared them (open at this run); and a run on an A100 80 GB, which this is not.

## 6. The toolkit commit in the build manifest

Each `build-manifest.json` written from 15 Dec 2026 carries `built_from`: `{"commit": <git commit of the toolkit
checkout>, "dirty": <true when a file under `software/` differs from that commit>}` (`colab_jobs.built_from`). It names
the builder's code only; a title's own files change with every build. It is left out, and the build goes on, where there
is no git checkout. A build from changed code is recorded as `dirty`, not refused: production builds often run from a
tree with uncommitted work, and a refusal would stop them. The notebook does not carry the field, so its hash is the same
whatever the commit. Jobs built before that date have no `built_from`.

## 7. Edit and retouch: per-item resume and the model load seconds (15 Dec 2026)

**Status: edit VERIFIED on a GPU (16 Dec 2026, below); retouch IMPLEMENTED — VALIDATION PENDING on a GPU.** The built
cells also run end to end against stand-ins for torch, diffusers and transformers (`tests/test_edit_resume.py`: 13
tests).

### Result of the interrupted run of 16 Dec 2026 (edit, 6 candidates, RTX PRO 6000 Blackwell 95 GiB, bf16)

Job `edit-thakurda-reffix-resume-20261216` (three masked plates, two candidates each, 40 steps, true CFG 4.0, model
CPU offload; the same items and seeds as `edit-thakurda-reffix-bf16-20261215-l2of2`), run without Drive as a `colab
exec` file. A watcher interrupted the cells 25 s after the first candidate was journaled, as the Stop button does;
the plain job file was then run again in the same session.

| What | Measured |
|---|---|
| First pass | model loaded in 175.2 s (with the download); 1 candidate in 74.8 s; interrupted in the second |
| Second pass | "1 candidates already done; 5 to make"; `model.resumed_items` names the kept one; 67.8–72.7 s per image; manifest COMPLETE, 2 sessions; upload HTTP 200 |
| The six pictures | byte for byte the same files as the uninterrupted run of 15 Dec (same sha256, all six) |
| Outside the mask | 0 pixels changed on all six (`mask_items.outside_px` and the import check) |
| `model_load_s` | 1.2 in the second pass (the weights were on the VM's disk and in its page cache) |
| Cost | 1.87 CU for both passes (Colab balance 744.19 to 742.32) |

**What the run also showed: a stopped run kept its model on the card.** The second pass peaked at 77.67 GiB where an
uninterrupted run takes 39.16, and the session still held 38.55 GiB after the job had finished. A whole-pipeline job
run next in that session (`edit-thakurda-reffix-gpu-20261216`, placement "gpu") ran out of memory on the 95 GiB card
and made nothing (1.03 CU). Cause: the kernel keeps the traceback of the interrupt (IPython's last execution result
and its saved traceback; clearing `sys.last_*` and collecting does not free it), and the frames in that traceback
hold the pipeline. On a 40 or 48 GB card the second "Run all" after a Stop would itself have run out of memory.

**The remedy (16 Dec 2026): every GPU notebook lets go of a stopped run before anything loads.** The GPU cell runs
two steps and then prints `GPU memory this session still holds from an earlier run: N GiB` (with a line of advice at
1 GiB or more).

1. It empties the frames of every saved traceback and collects. This frees a model that only frames' locals hold.
2. If 1 GiB or more is still on the card, it empties every tensor that is on the card and prints `An earlier run in
   this session was stopped with N GiB on the card; emptied K of its tensors`. Nothing of the new run is loaded at
   that point, so a tensor on the card belongs to a stopped run. The emptied objects stay with whoever holds them.

**Step 1 alone did not work on a GPU (second check, 16 Dec 2026, job `edit-thakurda-reffix-release2-20261216`).**
One plate, interrupted 25 s into its second candidate and run again in the same session on the 95 GiB card: the
release ran without an error, printed that 38.33 GiB was still held, and the second pass peaked at 77.46 GiB
against 39.16 GiB for the first candidate. Resume itself worked (one candidate kept, one made, both files identical
to the earlier runs' by sha256). Why step 1 fails: the pipeline is a plain name in the cell's namespace, a cell's
frame keeps its globals whatever is cleared, and the kernel keeps the traceback in places a notebook cannot clear.
The earlier test held the model only through a frame's local, which is why it passed.

Status of step 2: VERIFIED THROUGH SEPARATE TESTING only. `tests/test_stopped_run_release.py` reproduces the real
holder (a pipeline named in an exec'd cell namespace survives step 1) and requires step 2 to take its tensors off
the card, with a stand-in torch; three of those four tests fail against the step-1-only release. On a GPU it is
IMPLEMENTED, VALIDATION PENDING: whether `tensor.data = torch.empty(0)` frees a real CUDA tensor held this way has
not been run. Until a GPU check passes, and for notebooks built before this change, the working remedy after a Stop
is Runtime → Restart session, then Run all (the finished pictures are kept).

- **The journal.** Each finished candidate gets one `progress.jsonl` line: its file's sha256, the inputs' sha256, its
  seconds, and `facts` (how it was made and what the manifest says of it). `record_item(..., facts=...)` writes the line
  and `journal_facts` reads it back; both are in the clock cell every notebook shares.
- **What a resumed session keeps.** A candidate whose file still has its logged sha256 AND was made with this session's
  model revision and, for an edit, transformer precision. Anything else is deleted and made again. One manifest names
  one revision and one precision, and `refpipe-freeze` reads the precision and refuses a reference edit whose manifest
  does not record a bf16 run (import and `exchange-collect` take such a job with a warning line and refuse nothing), so a
  session on a smaller card never slips a quantized candidate into a bf16 manifest (or the reverse).
- **Retouch masks.** A mask is journaled like a candidate and kept when its file and mask revision match; the mask model
  is not loaded when every mask is kept. A mask that has to be made again takes its candidates with it, because a
  candidate is its source outside its own mask.
- **The manifest stays whole.** A kept candidate's seconds, peak memory and mask or canvas facts come back from its
  journal line. `model.resumed_items` names each kept candidate with the GPU that made it: its seconds and peak memory
  are that session's, which may be another card than `model.gpu`.
- **No needless load.** With nothing left to make, the model is not loaded and the manifest is written from the journal.
- **`model.model_load_s`.** The seconds from the first `from_pretrained` to the pipelines being ready, in the session
  that wrote the manifest. It includes any download of the weights in that session, so a first session on a fresh VM
  reads much higher than a later one on the same VM. `null` when that session loaded nothing. Edit and retouch only:
  sheets, stills, narration, music and film clips do not record it.
- **A masked edit that leaked** (pixels changed outside its mask) is still never written, so it is never journaled and
  a resumed session tries it again.

### The release check built into the job (16 Dec 2026)

**Status: Measured on a GPU once, 16 Dec 2026: job `edit-thakurda-reffix-release-injob-20261216` on the RunPod route, NVIDIA A100 80GB PCIe (79.3 GiB), bf16. Stopped after 10 of 40 steps with 38.326 GiB allocated (nvidia-smi 41,207 MiB); after the release step 0.009 GiB allocated (nvidia-smi 543 MiB): `released: true`. The second pass made the candidate in full and peaked at 39.138 GiB allocated (39.736 reserved), against 39.16 GiB for an uninterrupted run and 77.46 to 77.67 GiB in the two failed Colab checks. 0 pixels changed outside the mask.** One run, one card, one plate. It shows the release for a stop made inside the job between two denoising steps; the Colab case (an outside interrupt at an arbitrary point, the stopped run held by the kernel's saved error) was not run again with this release step.

The Colab check needed an outside runner to interrupt the notebook and start it again. A RunPod pod cannot be
interrupted from outside (one start per pod), so an edit job can now do both inside itself. Ask for it with a
top-level spec key: `"release_check": {"stop_after_steps": N}` (N from 1 to one less than the fewest steps of any
item; default 10). It needs `"min_vram_gib": 70` or more and no L4 fallback.

What the job does:

1. Pass one runs the ordinary edit cell for the first candidate with the pipeline's own per-step hook
   (`callback_on_step_end`) set. After N denoising steps the hook raises `_ReleaseCheckStop`, a class private to the
   job that inherits from `BaseException` (not `Exception`, `KeyboardInterrupt` or `SystemExit`).
2. The job catches that class in one place. Any other exception fails the job as it does today.
3. It reads `torch.cuda.memory_allocated()`, `torch.cuda.memory_reserved()` and the `nvidia-smi` used memory, runs the
   GPU cell's release step unchanged, and reads the three again.
4. It resets the peak counters and runs the ordinary edit cell again in full, without the hook. It keeps the largest
   `max_memory_allocated` and `max_memory_reserved` seen over the whole second pass, even though the edit cell resets
   the counters before each candidate.
5. The readings go into `manifest.json` under `model.release_check_in_job` and into `progress.jsonl` as they are
   taken, so a second pass that fails still leaves them. The block says `interrupt_made_inside_job: true`.

The rule is the release step's own: memory still allocated after the release of 1 GiB or more means the stopped run
was not let go (`released: false`). The second pass's peak is recorded, not judged by code. The earlier wording
("peak near 39 GiB, not 77.67") has no number to test, so a person compares `peak_vram_gib` and the recorded peak
with an uninterrupted run of the same candidate.

The step hook was read in the diffusers 0.37.0 wheel on 16 Dec 2026 (the pinned version): both
`QwenImageEditPlusPipeline` and `QwenImageEditInpaintPipeline` call `callback_on_step_end(self, i, t, callback_kwargs)`
at the end of each denoising step and read `latents` and `prompt_embeds` back from what it returns, which is the
shape the job's hook has. That is a reading of the source, not a run.

Not known until a GPU run: whether the release step frees a real card, and whether the second model load fits the
job's hard stop. The forecast reserves one extra image for pass one and no second model load.

Three ways the job refuses to report a result it did not earn (from an independent review, 16 Dec 2026):
- a pass one that reaches a second candidate without the stop ends there ("nothing was tested"), so a hook that is
  never called costs one candidate, not all of them;
- a card with less than 1 GiB allocated at the stop fails the job before the second pass, so "released" is never
  reported for a card that held nothing;
- `ran_in_full_through_the_edit_cell` is false when the second pass stopped early for time.

What this check is not: the Colab runs were interrupted from outside at an arbitrary point and the stopped run was
held by the notebook kernel's own records of the error. Here the stop always lands between two denoising steps and
the stopped run is held by one name of the cell and the cell's globals. It exercises the same release step on a
narrower case; the part of the step that clears the kernel's saved error is not exercised.

Test file: `tests/test_release_check_in_job.py`.

## 8. PROPOSED (not implemented)

| Proposal | Why it is not there | What it needs |
|---|---|---|
| Model load seconds for sheets, stills, narration, music and film clips. PROPOSED (not implemented) | Only the edit and retouch cells time the load | The same two lines in each cell, and a stand-in run of that cell |
| A profile flag or profile file. PROPOSED (not implemented) | Profiles are names in this page only | An owner decision that the three names are worth fixing in code |
| A Drive weight cache for Colab. PROPOSED (not implemented) | Weights are downloaded every runtime | A measured saving against Drive read speed; BENCHMARK-FIRST (not measured) |
| A reduced-step preview. PROPOSED (not implemented) | `steps` can be lowered to 8, but its effect on gate pass rate is not measured | The benchmark in speed and cost benchmarks; BENCHMARK-FIRST (not measured) |
