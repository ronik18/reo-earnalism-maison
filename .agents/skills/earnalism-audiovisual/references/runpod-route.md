# The RunPod route (a second GPU backend beside Modal)

Owner, 13 Dec 2026: "Yes, add RunPod and build the route". It was added after Modal refused four runs in a row at its
workspace spend limit, and because RunPod Secure Cloud GPUs cost less than Modal's. The owner also asked, the same day,
for it to be "so capable that the parallel work on the thakurda, kabuliwala and Bharat - Chapter s can run in parallel".

RunPod is a second *backend* of the one GPU route. It is not a new route. Everything in modal-route.md holds except
the run step:

| | Modal | RunPod |
|---|---|---|
| request | `eav modal-request <job> --root R --colab-units 0` | the same, plus `--backend runpod` |
| request file | production/audiovisual/modal-requests/<job>.json | the same; `"backend": "runpod"` |
| caps and ledger | modal_month_cap_usd, modal_title_cap_usd (+ overrides); pending worst-case row | the same caps and rows; the row carries `"backend": "runpod"` |
| workflow | modal-jobs (skips runpod requests) | runpod-jobs (runs only runpod requests) |
| inputs and outputs | R2 media store in, R2 gpu-jobs/<title>/<job>/run-N/ out | the same |
| after the run | `modal-fetch`, `import`, `modal-settle` | the same commands |
| parallel legs | 3 | 8 |
| GPUs | A100 40/80 GB, L40S, L4 | A100 80 GB, L40S, L4 (Secure Cloud only) |

## How a run works (eav/runpod_run.py)

1. `modal-run --request` reads the request's backend and calls `runpod_run.run_runpod`.
2. It reads the GPU catalog (GET /v2/catalog/gpus) and lists the account's pods. It refuses with `NotStarted` before
   any pod exists when:
   - a pod named for this run already exists (a run is never started twice), or
   - no GPU of the job's classes has a live Secure Cloud price at or below its ceiling in rates.json
     `runpod_usd_per_hour`.

   In both cases the workflow refuses the request and releases its pending row, and nothing is spent.
3. `on_contact` writes `modal_contacted_at` (same field as Modal, so `--abandon` works unchanged). Then POST /v2/pods
   creates one pod with:
   - image `runpod/pytorch:3.1.0-cu1281-torch291-ubuntu2404`;
   - CUDA 12.8 or later;
   - port 8000/http and no SSH.

   Its start command decodes `eav/runpod_boot.py` from the EAV_BOOT variable and runs it. If a GPU has no stock, the
   next one in the list is tried.
4. The relay (runpod_boot.py, stdlib only) answers at `https://<pod>-8000.proxy.runpod.net` and requires the run's
   random bearer token. The runner then:
   - uploads payload.tar in 32 MB parts: cells.json, job.json, inputs.zip and eav/{__init__, modal_run, runpod_worker}.py;
   - starts the worker, sending HF_TOKEN only in that call and only to the worker's environment;
   - polls every 20 s.
5. The worker (runpod_worker.py):
   - installs ffmpeg, git and libsndfile1, then the same pip layers as the Modal image
     (GPU_IMAGE_PACKAGES + image_extras, image_layers);
   - runs the cells with `modal_run.run_cells` in /eav/jobs/<job_id>/, the Colab folder layout.

   When the worker exits for any reason, the relay packs that folder into result.tar.
6. At the time limit (the Modal limit: a built job's watchdog, else DEADLINE + 900 s) the runner calls /stop. The
   folder is still returned, and the run is recorded as failed.
7. The runner downloads result.tar (checking its sha256), terminates the pod (DELETE) in every case, and extracts into
   the download folder exactly as Modal's download does. r2-upload then sends it to R2.
8. Recorded estimate: measured seconds from create to terminate, priced at the higher of the pod's own `cost` and the
   catalog price, plus the disk. The pending worst case caps it. Settle it from the RunPod console bill with
   `eav modal-settle <job> --root R --usd <billed> --run <run_id>`. A Modal bill (`modal-reconcile`) never covers a
   RunPod row.

## Quality is never traded for price

A100 jobs take an A100 80 GB. The notebooks pick their precision from the VRAM they find, so the edit and stills cells
run bf16 there; Modal's A100 40 GB ran 8-bit. Stills take an L40S (48 GB, bf16) or an A100 80 GB. Narration and music
take an L4, or an L40S. The deadlines and hard stops are the build's own and are never relaxed.

## Safety

- **No credentials on the pod.** No R2, GitHub or RunPod credential ever reaches it. The per-run token guards the relay;
  the pod's environment never holds HF_TOKEN.
- **Secure Cloud only.** The owner's unreleased media never goes to community hosts.
- **Run once.** The concurrency group allows one runpod-jobs run at a time. A run's pod name carries a hash of the run
  id, and a second pod for the same run is refused. The relay's `started` marker stops a restarted container from
  running the job again (status "restarted").
- **Pod cleanup, in three layers:**
  1. run_runpod's `finally` terminates its own pod;
  2. each leg's always() step runs `python3 -S -m eav.runpod_run sweep --run <run_id>`;
  3. every workflow run's sweep job terminates any `eav-` pod past the deadline written into its name (start + limit
     + 1500 s + 1800 s).

  The relay also stops the worker at that deadline.
- **Hard backstop.** The RunPod account's prepaid balance, funded by the owner with auto top-up off, is the backstop,
  as the Modal workspace limit is for Modal.

## The owner's part (provider and account actions stay with the owner)

1. Create a RunPod API key and add it as the GitHub Actions secret `RUNPOD_API_KEY` on this repository.
2. Fund the RunPod account with a balance you are comfortable losing at most. Keep auto top-up off.
3. Approve the first test run: one small job on `--backend runpod`. Its worst case is printed by modal-request
   before anything is pushed.

## Root's part

- Request with `--backend runpod` once the secret exists and the test run passed. Log every request in the title's
  decisions.jsonl, as for Modal.
- Spread the titles' waves across both backends when Modal has headroom.
- Lower a ceiling in rates.json when RunPod's price falls. Raising a ceiling above a published price is the owner's.
- After each run, settle from the RunPod console bill.

## What was verified, and what was not

Verified:
- The API paths and body fields come from the runpod Python SDK 2.5.0 source (`runpod/api/ctl_commands.py`,
  `rest.py`, `_hosts.py`), read on 13 Dec 2026. docs.runpod.io was not reachable from the session.
- The image tag comes from Docker Hub, 13 Dec 2026.
- tests/test_runpod.py runs the real relay and worker against a fake API.

Not verified:
- How RunPod parses the `args` string (the bash -c start command).
- Whether `allowedCudaVersions` accepts these values.
- The proxy's limits on 32 MB parts.

The first paid test run is what checks these. If it fails on one of them, the fix is a constant in runpod_run.py.
