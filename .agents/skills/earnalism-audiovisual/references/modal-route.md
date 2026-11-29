# Modal route (a built job runs and is collected with no Colab step)

Owner approval, 29 November 2026 (`docs/PENDING_VALIDATIONS.md`): Modal serverless GPU, pay per second, at a hard
cap of **US$100 a month**, set as Modal's own workspace spending limit; Starter plan, no monthly fee. Nothing else is
newly authorized.

Kinds: `narration`, `stills`, `music`, `retouch`, `edit`, `film_clips` (the notebook GPU kinds of the Colab
exchange). `reel_clips` keep the Wan batch route and `sfx` stays a CPU Colab job; `job <kind> --via modal` refuses
them before anything is built or reserved.

## Why HTTPS endpoints

This environment's egress proxy cannot carry gRPC or HTTP/2-only traffic. The Modal Python SDK and CLI talk gRPC to
`api.modal.com`, so they never run here. The app (`software/eav/modal_app.py`) is deployed from GitHub Actions and
exposes plain HTTPS web endpoints, which this side calls with `urllib` over HTTP/1.1 (`software/eav/modal_route.py`).
One host serves all three: `https://<workspace>--earnalism-av-api.modal.run` (host pattern `*.modal.run`).

| Request | What it does |
|---|---|
| `POST /jobs/<job_id>` | submit: an uncompressed tar of `submit.json`, the job's `inputs.zip` and its built notebook (`job.ipynb`). 202 queued; **409 if the job id was ever submitted** (it never runs twice) |
| `GET /jobs/<job_id>` | status: `queued`, `running`, `finished`, `failed`, `hard_stop`, `watchdog` or `restarted`; the GPU it got; usage (in-container seconds, CPU cores); the manifest status and the sha256 and size of `outputs.tar` |
| `GET /jobs/<job_id>/outputs` | `outputs.tar` once finished |

Every request carries exactly one credential header, `Authorization: Bearer <key>`. The code sends the value of
`$EAV_MODAL_KEY`, which may be a placeholder: the egress proxy injects the real key for the endpoint host. The
endpoint compares it in constant time with `EAV_ENDPOINT_KEY` in the Modal Secret `earnalism-av`; an unset key never
passes. No key is ever in the code, the tests, `record.json`, the ledger or a commit.

## What runs on Modal

The job's own notebook is the code that runs, cell for cell, in one namespace, as Colab's Run all does:

- `RUN = False` becomes `RUN = True` (the owner's Colab step); the config cell's `DRIVE_JOB_DIR`
  (`/content/drive/MyDrive/earnalism-audiovisual/<title>/<job_id>`) is a local folder holding `inputs.zip`.
- The `google.colab` calls are served by a local shim: `drive.mount` does nothing, `userdata.get` reads the Modal
  Secret's environment (put `HF_TOKEN` in the `earnalism-av` Secret for a gated model, as on Colab), and
  `runtime.unassign`, the notebook's hard stop, ends the container (state `hard_stop`).
- Every guard cell runs unchanged: the re-run check, the GPU cell (its `MIN_VRAM_GIB`, the L4 fallback at 22 GiB and
  the fallback's own hard stop, `gpu chosen: ...`), model access, licences, pinned-package preflights, the clock,
  the sha256 check of `inputs.zip`, the job's template cells and the manifest cell. With no `exchange.json` the
  manifest cell uploads nothing; the app tars `manifest.json` and every output it lists into `outputs.tar`, the
  same flat tar the Colab exchange uploads.
- GPU: the build manifest's preference. A job that prefers an A100 (`min_vram_gib` above 24) gets an A100-40GB, or an
  A100-80GB when it asks for more than 40 GiB; with the build's L4 fallback (`gpu_fallback` `"l4"`) Modal's GPU
  fallback list is `["A100-40GB", "L4"]` (or `["A100-80GB", "L4"]`) and the GPU cell switches to the L4 settings. A
  job without a fallback (`edit` by default) only runs on its A100. Every other job runs on an L4. Each GPU function
  requests 4 CPU cores.
- Container guards: `retries=0`; a 3-hour function timeout (a longer job is refused before submit); a watchdog at the
  longer of the notebook's hard stops plus 900 s of set-up ends the container (state `watchdog`); a container that
  restarts after its job started never runs it again (state `restarted`); a heartbeat writes the usage every 60 s.
  Job folders, states and `outputs.tar` live on the Modal Volume `earnalism-av-jobs`.

## Money and the guards

`production/audiovisual/rates.json` `"modal_usd_per_hour"`: L4 0.80, A100-40GB 2.10, A100-80GB 2.50, `cpu_core` 0.047,
each with the source "modal.com/pricing per third-party summaries Nov 2026; confirm on modal.com". A missing or
unsourced row stops `job --via modal` and `modal-run`; it is never defaulted.

- **Reserve before running.** `job <kind> --via modal` builds exactly as now and reserves the CU forecast on the
  ledger. It prints the dollar forecast and the month's recorded Modal spend.
- **Dollar forecast** = the watchdog seconds (the longer hard stop + 900 s) at the dearer GPU of the job (preferred or
  fallback) plus 4 CPU cores.
- **US$100 a month.** Before submitting, `modal-run` records the forecast on the job's open ledger entry
  (`"modal": {"month", "usd_forecast", "gpu_function", "watchdog_seconds"}`), refused (exit 3, nothing submitted)
  when the month's recorded Modal spend plus the forecast would exceed US$100. Recorded spend = settled Modal jobs at
  their reported dollars + submitted, unsettled jobs at their forecast. A submit Modal refuses (HTTP 4xx/5xx) releases
  the forecast; a lost reply keeps it.
- **Settle from Modal's reported usage.** On import the ledger entry settles its CU `units` at the run's hours at the
  job kind's CU rate for that GPU class (as the forecast was reserved, so the title's lifetime CU cap and
  `cost-report` keep counting it) and records `"usd"` (the usage at the table's rates) and `"usage"` beside it.
- **Re-run guard.** `modal-run` refuses a job the ledger holds settled or `record.json` shows imported or collected
  (`collected from Modal` included), before any request, naming the next fix id; the endpoint refuses a second
  submit of a job id (409); `exchange-stage` refuses a job submitted to Modal, and `modal-run` refuses a job whose
  inputs were uploaded for the Colab exchange. "-r1 means a fix: the first attempt has no suffix" is checked at
  `job`, as on Colab.

## Operator (Claude) steps

```sh
cd skills/earnalism-audiovisual/software
export EAV_MODAL_URL=https://<workspace>--earnalism-av-api.modal.run   # printed by the deploy workflow
export EAV_MODAL_KEY=placeholder                                      # the egress proxy injects the real key
python3 -m eav.cli job <kind> --root R --rates ../../../production/audiovisual/rates.json ... --via modal
python3 -m eav.cli modal-run <job_id> --root R --rates ../../../production/audiovisual/rates.json
python3 -m eav.cli modal-status <job_id> --root R [--rates <rates.json>]
```

1. `modal-run` checks, in order: not done (ledger and record), not on the Colab exchange, the endpoint and key
   variables, the open reservation (exit 4 naming the ledger it read), `inputs.zip` and the notebook against the
   build manifest, the watchdog against the function timeout, then the US$100 cap. It submits once and records
   `job/modal_submitted` (GPU function, dollar forecast, month, call id; never a URL or key).
2. It polls every `--poll-seconds` (30) for `--wait-minutes` (default: the watchdog plus 15 minutes). Still
   running then: it says so and exits 0; rerun `modal-run` to keep polling. It never resubmits; after a lost reply
   it asks Modal first and resubmits only if Modal answers 404.
3. Finished: it downloads `outputs.tar` into a temporary folder in the title root, checks its sha256 against the one
   Modal reported, extracts it with the exchange's `safe_extract` (flat regular files only) and hands it to the normal
   importer (every manifest, sha256, `COMPLETE` and item check). Success records `import/accepted` and
   `job/modal_collected` and prints the CU and dollars settled and the month's Modal spend. The temporary folder is
   removed on success and failure.
4. Held (exit 4): an `INCOMPLETE` manifest, a mismatch, or a run that ended `failed`, `hard_stop`, `watchdog` or
   `restarted`. The message prints the exact `close <job_id> --root R --units <CU> --usd <US$> --reason "..."`
   from Modal's usage. `close` requires `--usd` for a job submitted to Modal and records it; `supersede` refuses
   such a job (it may have run). A re-run is a new job id the owner approves.
5. A `film_clips` job cut short on Modal is closed: the Modal route has no `--resume` (its finished clips are not kept
   in a Drive folder); build a fix job for the clips left, or resume on Colab.

The usage is measured inside the container, from the GPU function's start to its end. Modal also bills the
container's start before that (image load) and memory, which the table above does not price: reconcile each month
with the Modal usage page. Modal's own US$100 workspace limit is the hard stop on real spend.

## Owner (one time)

1. **In Modal** (modal.com, Starter plan): set the workspace spending limit to **US$100 a month**. Create the Secret
   `earnalism-av` with `EAV_ENDPOINT_KEY` = a long random value you generate (and, only if a job's model is gated,
   `HF_TOKEN`). Create an API token (it shows a token id and a token secret).
2. **In GitHub** (repository Settings, Secrets and variables, Actions): add the two repository secrets
   `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` from that token.
3. **Run the deploy workflow**: Actions, "Deploy the Earnalism audiovisual Modal app"
   (`.github/workflows/modal-deploy.yml`, `workflow_dispatch` only), Run workflow. It runs
   `modal deploy skills/earnalism-audiovisual/software/eav/modal_app.py`; the log prints the endpoint URL
   `https://<workspace>--earnalism-av-api.modal.run`. Tell Claude that URL (it is not a secret).
4. **Save the endpoint key** (the `EAV_ENDPOINT_KEY` value) through Claude's secure credential form for that endpoint
   host, as a bearer token. Never paste it into the chat, a file or an issue. Claude's environment must allow the
   host (`*.modal.run`; the form saves it for the exact host).

After that, each job is `job ... --via modal` then `modal-run`: no Colab, no click. Nothing here deploys, creates a
Modal resource or spends from this environment; only the owner's workflow run deploys.
