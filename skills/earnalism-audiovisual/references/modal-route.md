# Modal route (one route: the `modal-jobs` workflow)

> 13 Dec 2026: the same route has a second backend, RunPod (`eav modal-request <job> --backend runpod`, the
> runpod-jobs workflow): same requests, caps, ledger rows, R2 exchange, fetch, import and settle; see
> [runpod-route.md](runpod-route.md). modal-jobs skips requests whose backend is runpod.

Owner decision, 29 November 2026 (`docs/COORDINATION.md`; `docs/OWNER_TASKS.md` on the integration line): Modal is
reached through **one route only**, the integration line's GitHub Actions workflow
`.github/workflows/modal-jobs.yml`, which runs `eav modal-run --request` (`software/eav/modal_run.py`,
`software/eav/modal_requests.py`). Spending authority (`docs/PENDING_VALIDATIONS.md`): the caps in rates.json, which since the owner's 9 Dec 2026 "Consider no cap on modal." (rates.json `modal_month_cap_usd_source`) are the
code ceiling, no cap in practice: **US$100000.00 a month** (`modal_month_cap_usd`), **shared by every
Modal job of every title and session**, and **US$100000 per title** (`modal_title_cap_usd`); atithi, samapti, megh-o-roudra and thakurda carry the same US$100000 in `modal_title_cap_usd_overrides`, because an override below the title cap refuses every request. Modal's own workspace spend limit (Starter plan, US$42.50) is a provider setting only the owner can raise. Every job still goes through the modal-jobs workflow and is logged. Nothing else is newly
authorized.

Kinds (`modal_run.RUNNABLE_KINDS`): `narration` and `music` on an L4 and `stills` on an L40S (`GPU_FOR_KIND`, time
limit DEADLINE_SECONDS + 900 s); `film_clips`, `retouch` and `edit` (`BUILD_GPU_KINDS`, ported from the retired HTTPS
route) on the GPU their build manifest prefers: an A100 (A100-40GB, or A100-80GB above 40 GiB) first with Modal's L4
fallback where the build has one, else an L4 (`gpu_choice`), with 4 CPU cores and 48 GiB of memory. Their time
limit is the longer of the notebook's own hard stops (preferred and L4) + 900 s (`watchdog_seconds`); a job past
the 3-hour `FUNCTION_TIMEOUT_S` is refused (split it or run it on Colab), and a notebook whose hard stops differ from
its build manifest is refused. That limit plus image build and queue normally fits inside the workflow's 300-minute
job timeout; the A100 queue and the first build of the larger image are not bounded, and if the job times out first
the request stays `running` with `modal_contacted_at` (no abandon), its pending row at the worst case, until it is
settled from the bill. Their dollar worst case is the HTTPS route's formula, (time limit + start overhead) x (the dearer GPU + 4
cores + 48 GiB) x 1.25 from `modal_usd_per_hour` of rates.json (`usd_forecast`); a finished run is estimated the same
way at the dearer GPU (`usd_estimate`) until `modal-settle` records the bill. `reel_clips` keep the Wan batch route
and `sfx` is a CPU Colab job.

## How a run goes

The session cannot reach Modal (its proxy carries no gRPC), so a run is a request file the workflow picks up:

1. **Request** (session): `eav modal-request <job_id> --root R --colab-units <CU, 0 if none>` runs every check below,
   moves the job to Modal (its Colab CU stay on the CU caps, the rest of its CU reservation is released) and appends a
   `pending` row at the worst case (narration, stills, music: (DEADLINE_SECONDS + 900) x the GPU's per-second rate x
   1.25; film_clips, retouch, edit: `usd_forecast` of the build manifest), all under the ledger
   lock; then it writes `production/audiovisual/modal-requests/<job_id>.json`. Root commits it with the ledger and
   pushes the integration branch.
2. **Workflow**: lists only `requested` requests; per request, at most three at once (owner, 7 Dec 2026; it was one at
   a time): check, mark `running` (with
   `running_at`) and push, probe R2, `modal-run --request` (the caps re-checked now, from the checkout's rates.json;
   `modal_contacted_at` written immediately before Modal is contacted), upload to the private R2 bucket, push back.
   Anything that fails before Modal was contacted ends the request `refused` (row released, reservation restored).
   Since 12 Dec 2026 `modal-request` first stores the job's `inputs.zip` in the private R2 media store
   (`media/sha256/<2 hex>/<sha256>.zip`, read back and compared before anything is reserved; a failure writes no
   request and no row) and records `inputs: {key, sha256, bytes}` in the request and in the job folder's
   `.media.json`; `inputs.zip` itself is gitignored ([production record](production-record.md#media-store-private-r2-by-sha256)).
   The workflow's **Fetch the job inputs from R2** step (`eav modal-inputs <job_id> --root R`, with only the
   CLOUDFLARE_R2_TOKEN secret, after the probe and before `modal-run`) puts it at the job's `inputs.zip` path and
   verifies its sha256; a failure refuses the request before Modal is contacted (row released, reservation restored).
   A request written before 12 Dec 2026 has no `inputs` record and runs on the checkout's file, as before.
3. **Fetch and import** (session): `eav modal-fetch <job_id> --root R`, then `eav import` as usual.
4. **Settle and reconcile**: `eav modal-settle <job_id> --root R --usd <billed> [--run <run_id>]` replaces a run's
   estimate with what Modal billed; `eav modal-reconcile --root R --usd <month to date> --month YYYY-MM` records the
   month's real bill (at least weekly, and before any large job).

## The guards and where they live

| Guard | Where |
|---|---|
| **Month cap**, US$100000.00 (owner, 9 Dec 2026; US$100 from 8 Dec), `modal_month_cap_usd` of rates.json, shared by all titles; missing or invalid (not a number, ≤ 0, over the code ceiling US$100000, `budget.MODAL_APPROVED_CEILING_USD`) refuses | `budget.modal_month_cap` / `modal_caps`, `Ledger.check_modal_month`; `cli._modal_caps` reads `--rates` or the rates.json beside the pinned ledger |
| **Title cap**, US$100000 over the title's whole life (keyed by edition; US$10 from 5 Dec 2026 until the owner's 9 Dec 2026 "Consider no cap on modal."), `modal_title_cap_usd` of rates.json, or the title slug's entry in `modal_title_cap_usd_overrides` (atithi, samapti, megh-o-roudra and thakurda: US$100000, equal to the title cap); missing, invalid or above the month cap refuses; an overrides value that is not a mapping, names an unknown slug (no `production/audiovisual/<slug>` folder with a record.json) or holds a bool, non-number, ≤ 0 or below `modal_title_cap_usd` refuses every request | `budget.modal_title_cap`, `Ledger.check_modal_title` / `modal_title_usd` |
| **Fail-closed spend**: a month = the owner's latest bill (`modal-reconcile`) + every estimate or billed amount settled after its `recorded_at` (rows carry `settled_at`) + every open forecast (a `pending` row at its worst case, whatever the bill covers); a row without `settled_at` always counts; an unreadable bills file refuses every request and run | `Ledger.modal_spent` / `_modal_month`, `_bills`, `record_modal_bill` |
| **Run-time re-check**: the request's own row excluded, the current month, the next month too when the run may spill into it; a cap passed, missing caps or an unreadable bills file refuse the request before Modal is contacted | `cli._requested_run`, `_check_spill` |
| **Ledger lock** around every reserve, settle and mark: reserve, settle, move to Modal and its undo, every row write (record, finish, move, release, bill, replay), the bills file, and the request's whole check-and-reserve | `budget._locked`, `Ledger.locked`; `cli._reserve_modal`, `_requested_run` |
| **Run once**: a `done` request is fetched and imported, never run again; a `requested` or `running` request is never requested again; the workflow lists only `requested`, marks `running` before the probe, runs one workflow at a time across all branches (`concurrency: modal-jobs`), at most three requests at once (`max-parallel: 3`, owner decision of 7 Dec 2026; it was 1) with `fail-fast: false` and no job-level concurrency group (GitHub cancels an older pending job of a group), and only on the integration branch (`if: github.ref == ...`); each leg checks out the branch head when it starts and pushes its request and ledger only through `.github/scripts/modal-publish.sh` (fetch, rebase, or on a conflict this job's own replay, `budget.Ledger.replay_job`; never forced), so parallel legs never overwrite each other's rows, and each leg's run-time re-check still counts the other open requests' pending worst-case rows; the notebook folder's `COMPLETE` manifest stops a re-run on the volume | `cli._modal_job`, `cmd_modal_request`, `modal_requests.check`, `modal-jobs.yml`, `modal_run.run_cells` |
| **A lost status never resubmits blindly**: `modal-request --abandon` refuses a request with `modal_contacted_at`, and any request marked running less than `ABANDON_AFTER_S` (the job's 300-minute timeout + 30 minutes) ago; an abandoned request's `pending` row is kept at its worst case, and no new request of the job is accepted (no second pending row is ever written for a job) until the owner settles that row from the bill (`modal-settle --run`, 0 if nothing was billed) | `cli._abandon_request`, `modal_requests.ABANDON_AFTER_S`, `budget.Ledger.record_modal_spend` |
| **A Modal restart never runs a job twice**: before the first cell the run writes a marker holding its run token (`RUN_MARKER_DIR/<job_id>.json` on the job volume, committed at once; beside the job folder, so the manifest and import never see it); Modal starting the same input again finds it, runs no cell, and the run ends `restarted` (its request `failed`). Its estimate is recorded unclipped (above the worst case if the wall clock says so), so the caps never undercount it. Every function sets `retries=0` | `modal_run.execute_remote`, `run_modal`, `budget.finish_modal_spend` |
| **Re-run guard**: a job id settled on the ledger, or imported or collected in that title's record.json, is refused before anything is written, naming the next fix id | `cli._modal_job` → `_refuse_done` / `_already_done` |
| **One runner at a time**: a job staged or uploaded for the Colab exchange is never requested on Modal, and `exchange-stage` refuses a job with a request file, a move to Modal or a Modal run; `supersede` refuses a job with an open request | `cli._modal_job`, `cmd_exchange_stage`, `_end_job` |
| **Built bundle unchanged**: `inputs.zip` (and, for film_clips/retouch/edit, the notebook) must match the build manifest | `cli._modal_job`, `modal_run.plan` |
| **Inputs from the store, verified**: the request's `inputs` sha256 equals the build manifest's at request time; the workflow fetches that object and checks sha256 and size before `modal-run`, whose own built-bundle check then runs on the fetched file | `cli.cmd_modal_request`, `cli.cmd_modal_inputs`, `mediastore.push_inputs` / `fetch_inputs`, `modal-jobs.yml` (step `inputs`) |
| **"-r1 means a fix"**: a request id carrying `-rN` needs its earlier job on the ledger or in record.json | `cli._modal_job` → `_require_fix_base`, `budget.earlier_attempt` |
| **Archived records** (`<id>~archived-colab-20261126`) count toward the caps and are never jobs or fixes | `budget.archived`, `modal_title_usd`, `cost_summary` |

Every Modal figure on the ledger is an estimate (wall seconds x the GPU rate x `MODAL_OVERHEAD_FACTOR` 1.25) until
`modal-settle` replaces it with the billed amount. The hard backstop on real spend is Modal's own workspace spend
limit, which the owner sets to the month cap or less (Modal's own Starter workspace limit of US$42.50 is a provider setting only the owner can raise). Full step-by-step rules: [compute-budget.md](compute-budget.md#modal-runs-eav-modal-run).

## The retired HTTPS route (deleted 29 Nov 2026)

The audiovisual lane's separate HTTPS route was never deployed. Owner decision: one Modal route, nothing lost. What
it alone could do (`film_clips`, `retouch` and `edit` on an A100 with an L4 fallback, CPU- and memory-priced
forecasts, its time limits) now lives in `modal_run.py` (`BUILD_GPU_KINDS`, `gpu_choice`, `gpu_list`,
`watchdog_seconds`, `usd_rates`, `usd_forecast`, `usd_estimate`, `FUNCTION_TIMEOUT_S`, `SETUP_S`, `CPU_CORES`,
`MEMORY_GIB`, `GPU_IMAGE_PACKAGES`, moved unchanged); its guards are in the table above. Deleted: `eav/modal_app.py`
(the web endpoint, its bearer check and the Modal Dict run-once claims: the claim per job id is replaced by the request
status, the workflow's concurrency and the notebook's COMPLETE guard; the claim per run, which recorded a restarted
container as `restarted` and never ran it twice, by the run marker and `retries=0` above), `eav/modal_route.py` (its HTTP client), `job --via modal` (a job is
built for Colab and moved to Modal by `modal-request`), `modal-https-run`, `modal-status` (the request file and `eav
status` show the state), `close --usd` (a Modal run settles from its rows) and `.github/workflows/modal-deploy.yml`.
A ledger entry an HTTPS submit could have left (`"modal"` on the entry) is still read, counted in both caps and
closed at its recorded forecast. `modal-reconcile` stays: it records the owner's bill on the shared ledger's
`<ledger>.modal-bills.json`, read by every cap check.

## Interface changes for the integration line

- **rates.json needs `modal_title_cap_usd`** (100000) beside `modal_month_cap_usd` (100000) in
  `production/audiovisual/rates.json` (and carries `modal_title_cap_usd_overrides`, `{"atithi": 100000, "samapti": 100000,
  "megh-o-roudra": 100000, "thakurda": 100000}`, each equal to the title cap since 9 Dec 2026), and the `modal_usd_per_hour` table for film_clips, retouch and edit. Without a
  valid cap every `modal-request` and every workflow run refuses (fail closed); the old code constants are gone.
- **`modal-request --abandon` is stricter**: refused until 330 minutes (`ABANDON_AFTER_S`: the 300-minute job timeout
  + 30) after the request was marked running, and the abandoned request's pending row is **kept** at its worst case
  (the job stays moved to Modal) until `modal-settle <job_id> --usd <billed, 0 if none> --run <run_id>`. A request the
  workflow refuses before contact still releases its row.
- **The workflow only acts on the integration branch**: its `list` job has `if: github.ref ==
  'refs/heads/claude/wonderful-bardeen-s9k90x'`, so a copy of the file pushed on any other branch does nothing (the
  shared `modal-jobs` concurrency group is unchanged; `max-parallel` is 3 since the owner's decision of 7 Dec 2026).
- **New request field `running_at`**: the mark-running step writes the UTC time with `status: running`; `--abandon`
  waits on it (older requests fall back to `requested_at`). Ledger rows also gain `settled_at`, which the bill rule
  reads (a row without it always counts).
- **A job with an unsettled pending row cannot be requested** (an abandoned request, or a local run that died): the
  request is refused, naming `modal-settle <job_id> --usd <billed, 0 if none> --run <run_id>`.
- **New run status `restarted`** (ledger rows and `request.run.status`; the request itself ends `failed`), and the
  run marker `.eav-runs/<job_id>.json` on the `earnalism-eav-jobs` volume.
- **Narration, stills and music jobs staged or uploaded for the Colab exchange** are no longer requestable on Modal
  (the ported one-runner guard), a change from main for those kinds.
- **New request kinds**: `film_clips`, `retouch` and `edit` requests carry `"gpu"` as the Modal function name
  (`A100-40GB+L4`, `A100-80GB`, `L4`, ...) and the larger worst case; `modal-run --request` passes the job's build
  manifest and rates.json to `modal_run.run_modal`.

## Known limits

- `usd_estimate` prices a film_clips, retouch or edit run at the dearer GPU of its list (the client cannot see which
  one Modal gave): a run that landed on the L4 reads high until `modal-settle` records the bill.
- A Colab-built `film_clips` job that already has `resume_reserved` sessions can still be requested on Modal; its
  original notebook then runs in a fresh volume folder with no `done.json` and re-renders the clips Colab finished,
  and the resume reservation stays open. Finish such a job on Colab (`job film_clips --resume`) instead.
- `--rates` on `modal-request` can name another rates.json; the workflow's run-time re-check
  always uses the checkout's `production/audiovisual/rates.json`, so requests stay inside the owner's caps.
  `modal-run` refuses (exit 3) unless it has `--request` and `GITHUB_ACTIONS=true`: it runs only inside the workflow.
  The month figure is per ledger: it is shared by every
  title that pins `production/audiovisual/allowance-ledger.json`.
