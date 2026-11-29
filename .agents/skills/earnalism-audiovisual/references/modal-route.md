# Modal route (a built job runs and is collected with no Colab step)

Owner approval, 29 November 2026 (`docs/PENDING_VALIDATIONS.md`): Modal serverless GPU, pay per second, approved **US$100**; capped at **US$42.50**, Modal's Starter limit (`modal_month_cap_usd` in rates.json), set as Modal's own
workspace spending limit; Starter plan, no monthly fee. The cap is read from rates.json on every `job --via modal`, `modal-https-run`, `modal-status --rates` and `modal-reconcile --rates`; without a valid value (above 0, at most US$100) they refuse and nothing is submitted. Nothing else is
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
| `POST /jobs/<job_id>` | submit: an uncompressed tar of `submit.json`, the job's `inputs.zip` and its built notebook (`job.ipynb`). 401 before the body is read without the key; 413 over 1 GiB; 400 for a bad submission; 202 queued; **409 if the job id was ever claimed**; 503 `{"nothing_ran": true}` if the GPU function could not be spawned |
| `GET /jobs/<job_id>` | status: `claimed` (taken, being stored), `queued`, `running`, `finished`, `failed`, `hard_stop`, `watchdog` or `restarted`; the GPU it got; usage (in-container seconds, CPU cores, memory); the manifest status and the sha256 and size of `outputs.tar`. 404 only when the id was never claimed |
| `GET /jobs/<job_id>/outputs` | `outputs.tar` once finished |

Every request carries exactly one credential header, `Authorization: Bearer <key>`. The code sends the value of
`$EAV_MODAL_KEY`, which may be a placeholder: the egress proxy injects the real key for the endpoint host. The web
endpoint compares it in constant time with `EAV_ENDPOINT_KEY` in the Modal Secret `earnalism-av-endpoint`, mounted on
the web endpoint only; an unset key never passes. The GPU functions mount only the Secret `earnalism-av-hf`
(`HF_TOKEN`), drop `EAV_ENDPOINT_KEY` from their environment before any cell runs, and the `userdata` shim serves
`HF_TOKEN` and nothing else. No key is ever in the code, the tests, `record.json`, the ledger or a commit.

## What runs on Modal

The job's own notebook is the code that runs, cell for cell, in one namespace, as Colab's Run all does:

- `RUN = False` becomes `RUN = True` (the owner's Colab step); the config cell's `DRIVE_JOB_DIR`
  (`/content/drive/MyDrive/earnalism-audiovisual/<title>/<job_id>`) is a local folder holding `inputs.zip`.
- The `google.colab` calls are served by a local shim: `drive.mount` does nothing, `userdata.get` returns `HF_TOKEN`
  from `earnalism-av-hf` (any other name is "not found"), and `runtime.unassign`, the notebook's hard stop, ends the
  container (state `hard_stop`).
- The cells run unchanged: the GPU cell (its `MIN_VRAM_GIB`, the L4 fallback at 22 GiB and the fallback's own hard
  stop, `gpu chosen: ...`), model access, licences, pinned-package preflights, the clock, the sha256 check of
  `inputs.zip`, the job's template cells and the manifest cell. The notebook's Drive re-run cell also runs, but on
  Modal it guards nothing: each container's `/content/drive` is fresh disk, so it never finds a COMPLETE manifest.
  On Modal the re-run guards are the atomic claims below, our ledger and record, and the 409. With no
  `exchange.json` the manifest cell uploads nothing; the app tars `manifest.json` and every output it lists into
  `outputs.tar`, the same flat tar the Colab exchange uploads.
- GPU: the build manifest's preference. A job that prefers an A100 (`min_vram_gib` above 24) gets an A100-40GB, or an
  A100-80GB when it asks for more than 40 GiB; with the build's L4 fallback (`gpu_fallback` `"l4"`) Modal's GPU
  fallback list is `["A100-40GB", "L4"]` (or `["A100-80GB", "L4"]`) and the GPU cell switches to the L4 settings. A
  job without a fallback (`edit` by default) only runs on its A100. Every other job runs on an L4. Each GPU function
  requests 4 CPU cores and 48 GiB of memory.
- Run once, atomically: the web endpoint claims the job id in the `modal.Dict` `earnalism-av-claims`
  (`put(..., skip_if_exists=True)`) before anything is stored or spawned, so two API containers can never both spawn
  it; the GPU function claims `<job_id>:run` with its own call id before it runs anything, so a duplicate call never
  runs or writes, and only a restart of the same call records `restarted` (it is never run twice).
- Container guards: `retries=0`; `max_inputs=1`; a 3-hour function timeout (a longer job is refused before submit);
  a watchdog at the longer of the notebook's hard stops plus 900 s of set-up ends the container (state `watchdog`);
  a heartbeat writes the usage every 60 s. Job folders, states and `outputs.tar` live on the Modal Volume
  `earnalism-av-jobs` (never cleaned up automatically).

## Money and the guards

`production/audiovisual/rates.json` `"modal_usd_per_hour"`: L4 0.80, A100-40GB 2.10, A100-80GB 2.50, `cpu_core` 0.047,
each with the source "modal.com/pricing per third-party summaries Nov 2026; confirm on modal.com"; and two labelled
conservative ESTIMATES: `memory_gib_hour` 0.012 (US$ per GiB-hour) and `start_overhead` 600 seconds (container start
and image load, billed before the function's own clock). A missing or unsourced row stops `job --via modal` and
`modal-https-run`; it is never defaulted.

Every Modal dollar figure this skill records is an **estimate (container clock + overhead + margin)**, never Modal's
bill: (seconds + start overhead) / 3600 x (GPU rate + 4 cores x CPU rate + 48 GiB x memory rate) x **1.25**.

- **Reserve before running.** `job <kind> --via modal` builds exactly as now and reserves the CU forecast on the
  ledger (entry `"route": "modal"`). It prints the dollar forecast and the month's recorded Modal spend.
- **CU (controller ruling, 29 Nov 2026).** A Modal job counts against the title's lifetime CU cap, the US$ cap and
  `cost-report`; it does not count against the 100 CU Colab month cap (entries with `"route": "modal"` are left out
  of that check, at `job` and at settle).
- **Dollar forecast** = the estimate above over the watchdog seconds (the longer hard stop + 900 s) at the dearer GPU of
  the job (preferred or fallback).
- **US$42.50 a month (`modal_month_cap_usd`).** Before submitting, `modal-https-run` records the forecast on the job's open ledger entry
  (`"modal": {"month", "usd_forecast", "gpu_function", "watchdog_seconds"}`) under a ledger lock, refused (exit 3,
  nothing submitted) when the month's recorded Modal spend plus the forecast would exceed the cap. Recorded spend =
  the owner's latest bill recorded with `modal-reconcile` **plus** the `usd_estimate` of every Modal job settled after
  that bill's `recorded_at` **plus** the `usd_forecast` of every Modal job still open (submitted, not settled),
  whenever it was marked: a job in flight at reconcile time costs more after the snapshot. With no bill, every settled
  estimate plus every open forecast. Each job counts once (open at its forecast, settled at its estimate). A missing bills
  file means no bill; a bills file that exists but cannot be read or has the wrong shape stops every submit and every
  `modal-reconcile` (it is never overwritten) until it is repaired.
- **Fail closed on the submit.** Only HTTP 400, 401 or 413, or the app's own 503 `{"nothing_ran": true}` (Modal
  definitely refused the spawn: an invalid or unknown function), release the forecast. Any other spawn error is
  answered 500 `{"unconfirmed": true}` with the claim and the job folder kept. Every other reply (any other 5xx, a
  2xx that is not the app's JSON, a timeout, a reset, a reply cut off mid-read) is a
  lost reply: the forecast and the CU reservation stay, `job/modal_submitted` is recorded with `confirmed: false`,
  and the operator runs `modal-status`.
- **Settle.** On import the ledger entry settles its CU `units` at the run's hours at the job kind's CU rate for that
  GPU class and records `"usd_estimate"`, `"usd_basis": "estimate (container clock + overhead + margin)"` and
  `"usage"` beside it.
- **Reconcile.** `modal-reconcile --root R --usd <US$ Modal's usage page shows> --month YYYY-MM` records the real bill
  in `<ledger>.modal-bills.json` with its `recorded_at` (the latest figure counts; each one is kept in its history). Run it at least weekly
  and before any large job.
- **Re-run guard.** `modal-https-run` refuses a job the ledger holds settled or `record.json` shows imported or collected
  (`collected from Modal` included), before any request, naming the next fix id; only one `modal-https-run` per job at a
  time (an exclusive lock on `jobs/<job_id>/.modal-run.lock`); the endpoint's atomic claim refuses a second submit
  (409); `exchange-stage` refuses a job submitted to Modal, and `modal-https-run` refuses a job whose inputs were uploaded
  for the Colab exchange. "-r1 means a fix: the first attempt has no suffix" is checked at `job`, as on Colab.

## Operator (Claude) steps

```sh
cd skills/earnalism-audiovisual/software
export EAV_MODAL_URL=https://<workspace>--earnalism-av-api.modal.run   # printed by the deploy workflow
export EAV_MODAL_KEY=placeholder                                      # the egress proxy injects the real key
python3 -m eav.cli job <kind> --root R --rates ../../../production/audiovisual/rates.json ... --via modal
python3 -m eav.cli modal-https-run <job_id> --root R --rates ../../../production/audiovisual/rates.json
python3 -m eav.cli modal-status <job_id> --root R [--rates <rates.json>]
python3 -m eav.cli modal-reconcile --root R --usd <US$ from Modal's usage page> --month YYYY-MM
```

1. `modal-https-run` takes the job's lock, then checks, in order: not done (ledger and record), not on the Colab exchange,
   the endpoint and key variables, the open reservation (exit 4 naming the ledger it read), `inputs.zip` and the
   notebook against the build manifest, the watchdog against the function timeout, then the month cap (`modal_month_cap_usd`, US$42.50). It submits
   once and records `job/modal_submitted` (GPU function, dollar forecast, month, submit time, call id; never a URL or
   key).
2. It polls every `--poll-seconds` (30) for `--wait-minutes` (default: the watchdog plus 15 minutes). Still
   running then: it says so and exits 0; rerun `modal-https-run` to keep polling. It never resubmits on its own.
3. After a lost reply (`confirmed: false`) the next `modal-https-run` asks Modal first. Any status, `claimed` included,
   confirms the submit and polling continues. A 404 stops: nothing is resubmitted. Resubmitting needs the operator's
   `--resubmit` **and** at least 15 minutes since the lost submit **and** a 404 again; the endpoint's claim still
   refuses a duplicate.
4. Finished: it downloads `outputs.tar` into a temporary folder in the title root, checks its sha256 against the one
   Modal reported, extracts it with the exchange's `safe_extract` (flat regular files only) and hands it to the normal
   importer (every manifest, sha256, `COMPLETE` and item check). Success records `import/accepted` and
   `job/modal_collected` and prints the CU and the dollar estimate settled and the month's Modal spend. The temporary
   folder is removed on success and failure.
5. Held (exit 4): an `INCOMPLETE` manifest, a mismatch, or a run that ended `failed`, `hard_stop`, `watchdog` or
   `restarted`. The message prints the exact `close <job_id> --root R --units <CU> --usd <US$> --reason "..."` from
   the estimate; a `failed` that only the function call's status reports (`failed_by`) is first confirmed on the
   Modal dashboard. `close` requires `--usd` for a job submitted to Modal and records it; `supersede` refuses such a
   job (it may have run). A re-run is a new job id the owner approves.
6. A `film_clips` job cut short on Modal is closed: the Modal route has no `--resume` (its finished clips are not kept
   in a Drive folder); build a fix job for the clips left, or resume on Colab.

Modal's own US$42.50 workspace limit is the hard stop on real spend; the estimates and `modal-reconcile` keep this side
from submitting a job the month cannot afford.

## Owner (one time)

1. **In Modal** (modal.com, Starter plan): set the workspace spending limit to **US$42.50 a month** (`modal_month_cap_usd`). Create two Secrets:
   `earnalism-av-endpoint` with `EAV_ENDPOINT_KEY` = a long random value you generate, and `earnalism-av-hf` with
   `HF_TOKEN` (a Hugging Face read token; any placeholder value if no job's model is gated). Create an API token (it
   shows a token id and a token secret).
2. **In GitHub** (repository Settings, Secrets and variables, Actions): add the two repository secrets
   `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` from that token.
3. **Run the deploy workflow** from `main` or `claude/great-gates-tpoz8n` (it skips any other branch): Actions,
   "Deploy the Earnalism audiovisual Modal app" (`.github/workflows/modal-deploy.yml`, `workflow_dispatch` only, an
   exact `modal==` pin), Run workflow. It runs `modal deploy skills/earnalism-audiovisual/software/eav/modal_app.py`;
   the log prints the endpoint URL `https://<workspace>--earnalism-av-api.modal.run`. Tell Claude that URL (it is
   not a secret).
4. **Save the endpoint key** (the `EAV_ENDPOINT_KEY` value) through Claude's secure credential form for that endpoint
   host, as a bearer token. Never paste it into the chat, a file or an issue. Claude's environment must allow the
   host (`*.modal.run`; the form saves it for the exact host).
5. **Each week**, tell Claude the month-to-date figure on Modal's usage page, for `modal-reconcile`.

After that, each job is `job ... --via modal` then `modal-https-run`: no Colab, no click. Nothing here deploys, creates a
Modal resource or spends from this environment; only the owner's workflow run deploys.
