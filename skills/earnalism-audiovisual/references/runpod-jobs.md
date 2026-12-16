# Runpod jobs (`eav runpod-job`)

Status: built and tested offline; live dispatch blocked. Nothing here has run on a GPU, and no field below has been
exercised against the live Runpod API.

A job is one pod that runs one command and is then terminated. The code is `software/eav/runpod_jobs.py`; the tests
are `software/tests/test_runpod_jobs.py`. Money goes through the shared ledger (`provider_spend.py`, provider
`runpod`, US$15 in total, the owner's US$75 pilot envelope across providers). The module contacts nothing while
`LIVE_ENABLED` is `False`, and it stays `False` in this package.

## Commands

- `eav runpod-job plan --spec job.json` prints the plan and its worst case. Nothing else happens.
- `eav runpod-job run --spec job.json [--authorisation auth.json] [--readiness receipt.json] [--done-file f]`
  is dry by default: it checks the plan, the readiness receipt and the authorisation, then says so and stops. It
  sends, reserves and writes nothing.
- `eav runpod-job run ... --live` needs the module switch as well. While `LIVE_ENABLED` is `False` it prints
  `live dispatch is blocked in this build` and exits 1.
- `eav runpod-job status --job-id ID` prints the state file summary and the ledger's Runpod line. No network.

Exit codes: 0 finished as done; 1 refused, rejected, or the job ended on its deadline or an error (the pod was still
terminated and settled); 2 stopped with something a person must look at (ambiguous create, pod not confirmed gone,
settle with an unknown cost).

## Job spec (`eav.runpod-job-spec/1`)

`job_id` (a-z, 0-9, `-`), `title`, `gpu_type_id`, `policy_model` (one of the Runpod models in
`provider-spend-policy.json`, used as the ledger model), `gpu_count`, `image`, `command`, `env` (names to strings),
`container_disk_gb`, `volume_gb`, `max_minutes`, `cap_usd` (the per-job cap, a decimal string), `project` (default
`earnalism`) and `price`: `usd_per_hour`, `storage_usd_per_gb_month`, `read_at`, `source` (where and when the price
was read). Amounts are decimal strings; a float is refused. The pod name is `eav-job-<job_id>` and is the key for
adoption.

Worst case = `usd_per_hour` x `gpu_count` x (`max_minutes` + 10 minute teardown margin) / 60, plus
(`container_disk_gb` + `volume_gb`) x `storage_usd_per_gb_month` for that time (720 hours to the month), rounded up
to the cent. Storage is assumed to be billed only while the pod exists; that assumption is not checked.

## Authorisation record (`eav.runpod-job-authorisation/1`)

`job_id`, `cap_usd`, `owner_words` (the owner's quoted words) and `date`. No such record exists today, which is
intended: the first job's go-ahead stays with the owner.

## Life cycle

Each step is written to `<state-dir>/<job_id>.state.json` (atomic write, fsync) before the next begins. The state
dir defaults to `docs/media-studio/runpod/jobs`. One run holds a non-blocking file lock on the job for its whole
length; a second process gets `another run holds this job's lock` and sends nothing.

1. PLANNED: plan checked, readiness receipt (`provider_spend.ready("runpod", ...)`) and authorisation checked.
2. Balance read through the transport. Only `balance_read_at` and `covers_worst_case` are kept. The figure is
   compared and dropped: it is not in the state file, the ledger, a log line or an exception message.
3. Idle check: any pod on the account that this job's state file does not own refuses the run.
4. RESERVING then RESERVED: `provider_spend.reserve` for the worst case, request id = job id, attempt 1.
5. CREATE_DISPATCHED is written, then the create call is made once. It is never retried. A timeout, an HTTP 5xx or
   any transport error gives CREATE_AMBIGUOUS: the reservation stays and the run stops (exit 2). A later run, a
   restart after a crash, or a process that finds CREATE_DISPATCHED without a pod id lists pods by name and adopts
   the one it finds. None or several: the reservation stays and the run stops for a person to decide in the Runpod
   console. A reply that held an error and no pod, with no pod of that name in the list, releases the reservation.
6. POD_CREATED, then POLLING with bounded waits (`--poll-seconds`, default 30) until the job is done, the pod has
   exited or vanished, the poll fails three times running, or `max_minutes` from create dispatch passes. "Done" is
   the injected `is_done(job)` callable (the CLI's is "the `--done-file` exists") or the pod's own EXITED state. An
   error in `is_done` ends the wait.
7. TERMINATING: terminate, then list to confirm the pod is gone, up to 3 attempts. If it cannot be confirmed the
   state is TERMINATE_UNCONFIRMED, the reservation is kept, and the message names the pod id and says a person must
   remove it in the Runpod console now (exit 2).
8. TERMINATED, then settle: cost = hourly price x GPUs x billed minutes + storage for that time, where billed
   minutes are wall clock from create dispatch to confirmed termination, rounded up to the minute (the pod's own
   uptime field is not used because it is unverified). State SETTLED, ledger outcome `ok`, `billed_usd` null,
   `reconciled` false until someone reads the bill. If any cost input is missing the ledger row is outcome `unknown`
   (the full reservation stays counted) and the state is SETTLED_UNKNOWN. A cost above the reservation is counted as
   it is.

## Refusals and their messages

| When | Message (start) |
| --- | --- |
| plan | `price: the price was read more than 24 h ago; read it again` |
| plan | `the worst case US$x is above the per-job cap US$y` |
| plan | `max_minutes is missing` / `max_minutes N is above the hard ceiling 180` |
| plan | `command matches a secret pattern` / `env matches a secret pattern` |
| plan | `the name ... looks like a key or token; secrets are never passed to a job` |
| plan | `... must be a decimal string` (a float price or cap) |
| run | `live dispatch is blocked in this build` |
| run | `readiness: balance read not recorded` |
| run | `no job authorisation record given`, `the authorisation record is for another job id`, `the authorised cap is smaller than the job's worst case` |
| run | `the account balance does not cover the worst case plus the margin` (margin US$0.50) |
| run | `the account already has a pod this job does not own; not starting` |
| run | `the ledger refused the reservation: ...` |
| run | `another run holds this job's lock` |
| run | `STOP: ... outcome is unknown ... nothing is created again` |
| run | `STOP: N pods are named eav-job-... after an unconfirmed create` |
| run | `STOP: pod ID could not be confirmed gone ... remove it in the Runpod console NOW` |

Transport error text is passed through the ledger's secret scrubber before it is stored or printed.

## What stays with the owner

The go-ahead for the first job (an authorisation record in the owner's words), the account balance and any top-up,
the choice of GPU and the per-job cap, reading the bill to reconcile a job, and removing any pod the adapter could
not confirm gone. Every job is logged in the title's `decisions.jsonl` with its cap.

## What is not proven

Everything live. The balance read, the pod list, create, terminate, every field name and the response shapes are
unverified against Runpod. The transport class is written but never run. Billing behaviour (storage while stopped,
rounding, minimum charges) is not known. Local tests prove the control flow against a scripted fake, nothing more.

## API table

All operations go to `https://api.runpod.io/graphql` (schema introspection is disabled there). They live in one
place in the code, the `_QUERIES` mapping and `_create_input` in `runpod_jobs.py`. Runpod's documentation host
(`docs.runpod.io`) could not be reached from this session (the host does not resolve here), so nothing could be
opened first-hand. Every name below is written from memory and is UNVERIFIED. Date attempted: 2026-12-16.

| Operation | Query or mutation and fields used | Documentation URL (not opened) | Date | Status |
| --- | --- | --- | --- | --- |
| Account balance | `query { myself { clientBalance } }` | https://docs.runpod.io/sdks/graphql/configurations | 2026-12-16 | UNVERIFIED |
| List pods | `query { myself { pods { id name desiredStatus costPerHr runtime { uptimeInSeconds } } } }` | https://docs.runpod.io/sdks/graphql/manage-pods | 2026-12-16 | UNVERIFIED |
| Create on-demand pod | `mutation Create($input: PodFindAndDeployOnDemandInput) { podFindAndDeployOnDemand(input: $input) { id name desiredStatus costPerHr } }`; input: `cloudType`, `gpuCount`, `gpuTypeId`, `containerDiskInGb`, `volumeInGb`, `volumeMountPath`, `name`, `imageName`, `dockerArgs`, `env [{key, value}]` | https://docs.runpod.io/sdks/graphql/manage-pods | 2026-12-16 | UNVERIFIED |
| Terminate pod | `mutation Terminate($input: PodTerminateInput!) { podTerminate(input: $input) }` with `{podId}` | https://docs.runpod.io/sdks/graphql/manage-pods | 2026-12-16 | UNVERIFIED |
| Stop pod (not used) | `podStop` | https://docs.runpod.io/sdks/graphql/manage-pods | 2026-12-16 | UNVERIFIED |
| Get one pod (not used; the list is filtered instead) | `pod(input: {podId})` | https://docs.runpod.io/sdks/graphql/manage-pods | 2026-12-16 | UNVERIFIED |
| Auth header | `Authorization: Bearer placeholder` (the session proxy supplies the real key) | https://docs.runpod.io/sdks/graphql/configurations | 2026-12-16 | UNVERIFIED |

Count: 0 VERIFIED-IN-DOCS, 7 UNVERIFIED. Before any live use, open the three pages above and correct `_QUERIES`;
then run one read-only query (balance, pod list) first.
