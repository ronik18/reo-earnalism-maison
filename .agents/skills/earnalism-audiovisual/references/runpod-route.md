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
   - no CUDA filter, and NVIDIA_DISABLE_REQUIRE=1 (see "No CUDA filter" below);
   - port 8000/http and no SSH.

   Its start command decodes `eav/runpod_boot.py` from the EAV_BOOT variable and runs it. If a GPU is refused outright
   (a 4xx such as no stock), the next one in the list is tried. If a create's outcome is unknown (no answer, a 5xx, a
   body that is not JSON or carries no pod id), no other GPU is tried: a second pod could exist beside one the run
   never heard of. The runner then looks for the pod by its name and terminates every pod of that name at the end.
4. The relay (runpod_boot.py, stdlib only) answers at `https://<pod>-8000.proxy.runpod.net` and requires the run's
   random bearer token. The runner then:
   - uploads payload.tar in 32 MB parts: cells.json, job.json, inputs.zip and eav/{__init__, modal_run, runpod_worker}.py;
   - starts the worker, sending HF_TOKEN (when the secret is set, as on Modal) only in that call and only to the worker's
     environment. The start answers at once; the relay joins, verifies and unpacks the payload in the background, so
     no call waits on a large payload through the proxy, and a retried start of the same payload is answered, never
     run twice;
   - polls every 20 s. It never waits past the pod's end (start + 1500 s + the limit + 600 s), whatever phase the
     relay reports; a relay found "waiting" again after the start is a restarted container that lost its disk, and the
     run is recorded "restarted", never run twice.
5. The worker (runpod_worker.py):
   - installs ffmpeg, git and libsndfile1, then the same pip layers as the Modal image
     (GPU_IMAGE_PACKAGES + image_extras, image_layers);
   - runs the cells with `modal_run.run_cells` in /eav/jobs/<job_id>/, the Colab folder layout.

   When the worker exits for any reason, the relay packs the folder's regular files into result.tar and hashes it once
   (symlinks, devices and empty folders stay behind, as Modal's download copies files only).
6. At the time limit (the Modal limit: a built job's watchdog, else DEADLINE + 900 s) the runner calls /stop. The
   folder is still returned, and the run is recorded as failed.
7. The runner downloads result.tar (checking its sha256), terminates the pod (DELETE) in every case, and extracts into
   the download folder exactly as Modal's download does. r2-upload then sends it to R2.
8. Recorded estimate: measured seconds from create to terminate, priced at the higher of the pod's own `cost` and the
   catalog price, plus the disk. The pending worst case caps it. Settle it from the RunPod console bill with
   `eav modal-settle <job> --root R --usd <billed> --run <run_id>`. A Modal bill (`modal-reconcile`) never covers a
   RunPod row.

## When a GPU has no stock (13 Dec 2026)

The first RunPod test found no A100 80 GB host. Since then:
- A100 jobs may also take an H100 80 GB (HBM3, PCIe or NVL) or an H200, in that order, at a US$3.00 an hour ceiling
  (owner, 13 Dec 2026: "Yes, I need results ASAP"). Stills may also take an H100 80 GB.
- A film_clips pod asks for 150 GB of disk (it was 200 GB).
- When every GPU is refused outright (no stock), the runner tries them all again each minute for up to 20 minutes.
  No pod exists meanwhile, so nothing is billed; a pod found later gets its own end time and name.

## No CUDA filter (13 Dec 2026)

Runs #6 and #7 got no pod in 20 minutes. Two probes (`python3 -m eav.runpod_run probe`, run by the runpod-probe
workflow when `.github/runpod-probe.txt` changes) found why:
- RunPod listed the A100 SXM4, H100 80 GB HBM3 and H200 in High stock, the A100 PCIe and L4 Low, the L40S Medium.
- POST /v2/pods answered "no longer any instances available" to every `allowedCudaVersions` form (12.8 alone,
  12.8-12.9, 12.4-12.9, 12.4-13.0) and made the same pod without it, which the probe terminated at once.

So the pod body carries no CUDA filter. The image's own `cuda>=12.8` start check is lifted with
NVIDIA_DISABLE_REQUIRE=1: PyTorch's CUDA 12 wheels bundle their runtime and carry compiled kernels for these GPUs, so
they run on any CUDA 12 driver. The relay reads `nvidia-smi` at boot and records the host's GPU, driver and CUDA
version in its status. The runner prints them to the workflow log, and the relay refuses a run (start_failed) on a
driver older than CUDA 12. The H100 HBM3 (US$4.39 an hour) and H200 (US$5.29) were listed above the owner's US$3.00
ceiling, so A100 jobs take an A100 80 GB at today's prices (US$2.09 PCIe, US$2.19 SXM4, ceiling US$2.20).

## First successful run (13 Dec 2026)

Run #9 of film-clips-thakurda-ownerfix-20261213-1 finished ok: an A100 80 GB PCIe (driver 595.112.07, CUDA 13.2), 1577 s
of pod time, US$0.92, 30 files back through R2. Run #8 before it got a pod but no relay call through: Cloudflare, in
front of RunPod's proxy, answers "403 error code: 1010" to Python's default User-Agent, so every call now sends
`eav-runpod/1.0` (USER_AGENT), and a relay refused for RELAY_BLOCKED_S (5 min) ends the run instead of the full wait.
This run verified the start command (`args`), the relay through the proxy, the 32 MB parts, the async start, the
result download and the pod's termination.

## Quality is never traded for price

A100 jobs take an A100 80 GB. The notebooks pick their precision from the VRAM they find, so the edit and stills cells
run bf16 there; Modal's A100 40 GB ran 8-bit. Stills take an L40S (48 GB, bf16) or an A100 80 GB. Narration and music
take an L4, or an L40S. The deadlines and hard stops are the build's own and are never relaxed.

## Safety

- **No credentials on the pod.** No R2, GitHub or owner RunPod credential ever reaches it. The per-run token guards the
  relay; the pod's environment never holds HF_TOKEN. The worker's environment never holds the relay token, the boot
  source or any RunPod key the pod was given. Accepted: the worker runs our notebook code and its pip packages, which
  could read the relay's token from /proc/1/environ; the token only reaches this one pod's relay.
- **Secure Cloud only.** The owner's unreleased media never goes to community hosts.
- **Run once.** The concurrency group allows one runpod-jobs run at a time. A run's pod name carries a hash of the run
  id, and a second pod for the same run is refused. The relay's `started` marker stops a restarted container from
  running the job again (status "restarted").
- **Pod cleanup, in three layers:**
  1. run_runpod's `finally` terminates its own pod;
  2. each leg's always() step runs `python3 -S -m eav.runpod_run sweep --run <run_id>`;
  3. the sweep, as a job in every runpod-jobs run and every 15 minutes from its own workflow (`runpod-sweep.yml`),
     terminates any `eav-` pod 300 s past the end written into its name (start + 1500 s + limit + 600 s). Since
     16 Dec 2026 the schedule has its own workflow and its own concurrency group: while it shared the `runpod-jobs`
     group, a scheduled sweep could not start during a job run (up to 300 minutes a leg) and a newly queued sweep
     could displace a waiting job run. A schedule runs only from the repository's default branch, so the separate
     workflow takes effect when it is merged there; until then the default branch's older copy of runpod-jobs.yml
     still carries the schedule, with that weakness;
  4. the relay ends the worker 300 s before that end and, at the end, asks RunPod to terminate its own pod with the
     pod's `RUNPOD_API_KEY` and `RUNPOD_POD_ID`, where RunPod gives a pod them (best effort, unverified).

  The pending worst case covers the pod's whole life: (limit + 1500 s start allowance + 600 s + 1200 s for the sweep)
  at the dearest ceiling plus the disk, times 1.10. A run whose creates were all refused outright costs nothing and is
  recorded at US$0.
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
- tests/test_runpod.py runs the real relay and worker against a fake API, plus the failure cases an independent review
  raised on 13 Dec 2026: an unknown create outcome, a phase that never ends, a container back without its disk, a
  symlink in the job folder, a retried start, and a sweep past a pod that will not terminate.

Not verified:
- How RunPod parses the `args` string (the bash -c start command).
- Whether RunPod sets `RUNPOD_API_KEY` and `RUNPOD_POD_ID` in a pod, so the pod can end itself.
- The pod's `cost` field name (if it differs, the estimate uses the catalog price) and whether a container restart
  keeps the container disk (either way the run is never run twice).
- That the CUDA 12.8 image runs on every CUDA 12 driver RunPod hands out (the relay logs the driver of each run).
- The proxy's limits on 32 MB parts.

The first paid test run is what checks these. If it fails on one of them, the fix is a constant in runpod_run.py.

## The stopped-run release check on this route (16 Dec 2026)

**Run once on a GPU, 16 Dec 2026** (result below). The Colab check relied on an outside runner to interrupt a
notebook. A pod runs the notebook once and nobody can interrupt its kernel, so an edit job can carry the check inside
itself: it stops itself with its own step hook, runs the release step, reads the memory, and makes every candidate in
a second pass (colab-profiles.md section 7, "The release check built into the job").

- Spec: an edit spec with `"release_check": {"stop_after_steps": 10}` and `"min_vram_gib": 70`, built with
  `python3 -m eav.cli job edit --root R --rates RATES --spec specs/<check>.json --job-id edit-<title>-release-check`
  like any edit job (a reference fix also takes `--refs`). Nothing else changes on the route.
- Request: `eav modal-request <job> --root R --colab-units 0 --backend runpod`, as for any job. The pass-one image
  is added to the forecast.
- **GPU classes cannot be limited to 80 GB.** An edit build that prefers an A100 may take the A100 80 GB, then the
  H100 80 GB, then the H200 (141 GB), in `runpod_run.BIG_CLASSES`, whatever is in stock and under its price ceiling.
  `min_vram_gib` sets a floor only. Nothing in the request, the build manifest or the spec sets a ceiling. A pod with an
  H200 would hold the whole model with room to spare, so its memory result is not comparable with the 80 GB cards.
  The manifest records the card (`model.gpu`, `model.vram_gib`); read it before using the result.
- The result is in `manifest.json` under `model.release_check_in_job` after `modal-fetch` and `import`.

## The pod list is never assumed empty (16 Dec 2026)

`Api.pods()` accepts one shape only, the one read from the live API on 16 Dec 2026 (an unbilled read):
`{"pods": [...], "pagination": {"hasNextPage": false, ...}}`. An error body, another shape, an empty body, a missing
paging field or a second page raises `RunPodError`. Before this, any 2xx answer without a `pods` list was read as "no
pods", which would have told the duplicate check, the clean-up after an unknown create and the sweep that nothing
exists. A second page is refused, not followed: the paging parameter has not been verified, and an account with more
than one page of pods is outside what this route is for. Found by an independent read-only review of this route
against nine failure modes; the two it rated as needing a fix before the next job are this one and the sweep's own
workflow. Its lower-priority notes, not yet done: terminate before the cost read in the clean-up, keep the worst-case
row when an unknown create is never confirmed terminated, handle SIGTERM in the runner, and give the result download
loop an end check.

## First job of the media-studio programme (16 Dec 2026)

Job `edit-thakurda-reffix-release-injob-20261216` (the release check built into the job), on the owner's words "Run
RunPod check" and "Allow 6.50 reserve". Worst-case reservation US$6.45; recorded estimate US$0.31 for 520 s from
create to terminate on an NVIDIA A100 80GB PCIe; the pod was terminated and the account listed no pod afterwards.
Result: measured on a GPU once, 16 Dec 2026: job `edit-thakurda-reffix-release-injob-20261216` on the RunPod route, NVIDIA A100 80GB PCIe (79.3 GiB), bf16. Stopped after 10 of 40 steps with 38.326 GiB allocated (nvidia-smi 41,207 MiB); after the release step 0.009 GiB allocated (nvidia-smi 543 MiB): `released: true`. The second pass made the candidate in full and peaked at 39.138 GiB allocated (39.736 reserved), against 39.16 GiB for an uninterrupted run and 77.46 to 77.67 GiB in the two failed Colab checks. 0 pixels changed outside the mask.

What this run exercised of the 16 Dec route changes: the strict pod list (the duplicate check before the create, the
workflow's sweep job) answered by the live service in the one accepted shape. The separate scheduled workflow
`runpod-sweep.yml` was not exercised (it runs from the default branch only). The pilot envelope was counted by hand
for this one job: a reserve row in `docs/media-studio/spend/provider-ledger.jsonl` before the request, settled at the
recorded estimate afterwards. The estimate is not the bill: the RunPod console bill is the owner's to read, and the
provider ledger row stays unreconciled until it is entered.

## The request counts the pilot envelope itself (16 Dec 2026)

`eav modal-request <job> --backend runpod` now reserves the job's worst case on the shared provider ledger
(`docs/media-studio/spend/provider-ledger.jsonl`, provider `runpod`, project `earnalism`) before it touches the title
ledger or writes the request file. Request id is the job id; the attempt is the next one for that job (the policy
allows two). The amount is the worst case rounded up to the cent, under the GPU class whose ceiling prices it. The
request file records the row as `provider_key`. A refusal (no balance receipt, no billing baseline, the US$15 hard
limit, attempts used up, an earlier attempt still open) stops the command with the ledger's reasons and writes nothing:
no request file, no title row, no provider row. If the title ledger or the request file fails afterwards, the
reservation is released with a reason. Backend `modal` does not touch this ledger. Commit the provider ledger and its `.anchor` file with the request.

Other ledger or policy files: `EAV_PROVIDER_LEDGER` and `EAV_PROVIDER_POLICY` (empty means the default) are refused
unless the code runs under pytest or `EAV_PROVIDER_LEDGER_DRILL=1` is set; a drill prints `DRILL: provider ledger
<path>, not the programme's ledger` on every command that uses it.

The runner checks too, read-only: before `modal_contacted_at` is set, `eav modal-run --request` on a RunPod request
refuses it (the request ends `refused`, never contacted, its title row released) unless it carries `provider_key`,
that key is an open reservation in the provider ledger of the checkout (so the ledger must be committed with the
request), the row is this job's own (provider runpod, project earnalism, request id = the job id, and the hashes
of the notebook and of the built inputs as they are on the runner; an open reservation of another job, or a build
changed after the request, carries nothing) and the run's worst case, rounded up to the cent, is not above the
reserved amount (a ceiling raised between request and run needs a new request). A request whose key names another
job's row releases, settles and bills nothing on the provider ledger either; each such command says so in one line. A request made before this change that is still `requested` is
refused the same way and must be requested again; none exists today (every RunPod request on the branch is done,
failed or refused).

Limits to know: a released attempt still counts toward `max_attempts` (two refusals before any pod and the job id can
no longer be requested: supersede it and rebuild under a new id; changing that is a policy decision of the owner). A
refusal writes no request file, title row or reservation, but an earlier refused request's reservation is released
first, and `inputs.zip` is already stored in R2 (content-addressed) before the reserve. The tests rely on an autouse
pytest fixture, so run the suite with pytest, not plain `python -m unittest`.

Who settles it, and when:

| step | command | provider ledger row |
|---|---|---|
| job finished ok, outputs imported | `eav import` | settled `ok`, usage = the title ledger's estimate rounded up to the cent, not reconciled |
| console bill read | `eav modal-settle --usd <billed>` | `billed_usd` recorded (the bill replaces the estimate) |
| request refused before any pod could exist (no `modal_contacted_at`, not abandoned) | the next `eav modal-fetch`, `eav supersede` or `eav modal-request` of that job | released |
| failed run, unknown outcome, abandoned or contacted request, `eav close` | nothing | stays counted at its worst case until the bill is recorded |

The workflow never writes the provider ledger: `eav modal-run --request` on the runner records the estimate on the
title ledger only, and the refusals inside the workflow (R2 probe, inputs fetch, gated model) release the title row
only; the provider row is then settled or released by the local commands above. A request made before this change has
no `provider_key`; `import` and `modal-settle` skip the provider ledger for it and say so in one line.
