# Attended sandbox qualification runbook

Prepared 4 December 2026 against main `c1c3805d26ef76049fb781affea59afc67a00abf`. Sources: `billing/management/commands/qualify_razorpay_sandbox.py`, `qualify_paddle_sandbox.py`, `qualify_xendit_sandbox.py`, `billing/qualification.py`, `billing/qualification_offer.py`, `billing/gates.py`, `billing/markets.py` and `config/payments.py`.

This preparation ran help only. No command handle, worker, provider request, qualification purchase or refund was run. Future attended commands below mutate test-only offers and sandbox records; they are not read-only diagnostics. Owner and integration execute them in a separately authorized sandbox window. All approvals remain held; no paid-market or live-setting edits are prescribed here.

## Help verified

The actual three Command classes were imported and each invoked with `run_from_argv(['manage.py', command_name, '--help'])` on 4 December 2026. Each printed usage/options and exited 0. A temporary Django 5.2.20 environment used `settings.configure(USE_I18N=False)` only; application settings, database setup and `handle` were not executed. This verifies each command parser, not the deployed runtime (repository lock pins Django 5.2.19; Python 3.13 deployment was not tested).

On the provisioned application runtime, the conventional equivalents are:

```sh
python manage.py qualify_razorpay_sandbox --help
python manage.py qualify_paddle_sandbox --help
python manage.py qualify_xendit_sandbox --help
```

Observed argument signatures:

```text
qualify_razorpay_sandbox --buyer BUYER --unit {month,year} --approver APPROVER --evidence EVIDENCE
qualify_paddle_sandbox --market {US,GB} --buyer BUYER --unit {month,year} --approver APPROVER --evidence EVIDENCE
qualify_xendit_sandbox --market {SG,PH,TH} --buyer BUYER --approver APPROVER --evidence EVIDENCE
```

All accept `--wait-seconds` (1–3600) and `--poll-seconds` (1–60). Default polling: 10 seconds. Default per-wait bound: Razorpay/Xendit 900 seconds, Paddle 1800 seconds. Standard Django options also appear; do not use skip-checks to conceal a failed prerequisite.

## Prerequisites and owner handoff

- Owner supplies credentials only through Claude's secure form; integration checks provider enabled and test/sandbox mode, signing material, canonical origin and approved test offer/finance setup. Do not print environment values or dump configuration.
- Free access must already remain on for other members. There must be exactly one sandbox qualifier: the active, verified owner staff account. Buyer residence must match the command market; approver must be active, verified staff with `billing.approve_refund`. Credentials/identities belong in the private runtime, never committed scripts or logs.
- Razorpay needs its test-only founding plan for the chosen unit. Paddle needs month and year plans, configured prices and merchant approval; buyer has no running Paddle subscription. Xendit creates/activates its test-only offer from owner-supplied price/tax.
- Existing service and paid-market gates must admit the chosen market. Xendit preflight explicitly requires the market in both lists. If absent, stop and return to the integration lane; this document does not authorize or propose a paid-market change. See [review findings](REVIEW_FINDINGS.md).
- Existing evidence file paths are refused before running (exit 1). Choose a fresh dated path; use a separate private run directory if repeating a unit/market on the same day. Do not overwrite evidence.

Private readiness/date acknowledgment: OWNER TO FILL.

## Exact command templates — not ready to paste until private values are supplied

Bind `BUYER` and `APPROVER` through a private, non-recorded runtime input. Disable shell tracing/history/transcript capture according to the private execution procedure; these CLI arguments contain personal identifiers. Do not run the shown placeholders, paste actual identities here or copy process arguments into evidence. `RUN_DATE` must be a fresh YYYYMMDD date. `UNIT` is month or year, selected by owner; run both applicable units in separate evidence directories. Execute from the repository root.

```sh
python manage.py qualify_razorpay_sandbox --buyer "$BUYER" --unit "$UNIT" --approver "$APPROVER" --evidence "docs/evidence/razorpay-sandbox-IN-${RUN_DATE}.json" --wait-seconds 900 --poll-seconds 10
python manage.py qualify_paddle_sandbox --market US --buyer "$BUYER" --unit "$UNIT" --approver "$APPROVER" --evidence "docs/evidence/paddle-sandbox-US-${RUN_DATE}.json" --wait-seconds 1800 --poll-seconds 10
python manage.py qualify_paddle_sandbox --market GB --buyer "$BUYER" --unit "$UNIT" --approver "$APPROVER" --evidence "docs/evidence/paddle-sandbox-GB-${RUN_DATE}.json" --wait-seconds 1800 --poll-seconds 10
python manage.py qualify_xendit_sandbox --market SG --buyer "$BUYER" --approver "$APPROVER" --evidence "docs/evidence/xendit-sandbox-SG-${RUN_DATE}.json" --wait-seconds 900 --poll-seconds 10
python manage.py qualify_xendit_sandbox --market PH --buyer "$BUYER" --approver "$APPROVER" --evidence "docs/evidence/xendit-sandbox-PH-${RUN_DATE}.json" --wait-seconds 900 --poll-seconds 10
python manage.py qualify_xendit_sandbox --market TH --buyer "$BUYER" --approver "$APPROVER" --evidence "docs/evidence/xendit-sandbox-TH-${RUN_DATE}.json" --wait-seconds 900 --poll-seconds 10
```

Do not type `SG|PH|TH` literally in a shell; it is a choice, not a pipe. Evidence destination is caller-supplied: the pattern here is `docs/evidence/<provider>-sandbox-<market>-<YYYYMMDD>.json`. Source help examples use `pass` for Razorpay and lowercase market for Xendit; those are examples, not enforced names. No evidence file is created by this documentation PR.

## What appears and what the owner does at each wait

| Stage / wait | Actual observation and owner action |
|---|---|
| Test offer activation/preflight | Command audits temporary activation. Missing account, price, tax or configuration is a failure, not success. Owner supplies missing private facts; integration resolves before a fresh run. |
| `order_created` | Command runs worker passes until provider identity is recorded. If timeout: owner/integration inspect existing order and job status; do not blindly create another payment request. When ready it prints `/en/checkout/<order UUID>/`. |
| `buyer_paid` | Owner signs into Maison as qualifier and completes one provider test payment from the printed checkout path. Use no real payment. Command waits for API-verified capture/completed transaction, not browser success. Xendit opens its hosted invoice. |
| Razorpay/Xendit `webhook_received`; Paddle `webhook_verified` | Owner checks test notification configuration/delivery privately if it times out. Integration verifies signed/authenticated receipt was applied; never copy callback token or raw payload into evidence. Do not fake a receipt. |
| Paddle `cancel_scheduled` | Command performs buyer cancellation API flow and waits for provider-confirmed period-end cancellation; owner observes, does not click a second cancellation. Timeout needs investigation of the existing request. |
| `refund_processed` (all) | Command itself requests and approves the full test refund using supplied buyer/approver, then runs workers and waits. Owner monitors provider test status; no duplicate manual refund. A pending provider response remains pending. Paddle may take about 10 minutes for sandbox refund approval according to command help; do not turn a timeout into a pass. [Paddle sandbox](https://developer.paddle.com/sdks/sandbox/). |
| Paddle `subscription_cancelled` and cleanup | Command immediately cancels the test-only subscription after refund and also attempts cleanup in finally. Owner/integration verify cleanup evidence; timeout is not proof cancellation succeeded. Production subscriptions use period-end cancellation. |
| `needs_owner` on any wait | Record exact step, sanitized reason and elapsed time; owner supplies missing action/configuration through private channels. Investigate unfinished provider operations and cleanup before a new invocation; the command has no resume flag. |

No separate expiry wait or multi-channel matrix is implemented in Xendit's STEPS. Those remain additional qualification work; do not mark them passed from this command. Paddle renewal is deliberately `not_observed`, `required: false`, because the test subscription is cancelled; this does not block an overall pass and does not prove real renewal.

## Expected outputs and required evidence

Every step prints `<step>: passed`, `failed`, `needs_owner` or `not_observed`; stdout ends with evidence JSON and, on success, one of:

```text
Razorpay test-mode qualification passed (test mode only; no live merchant claim).
Paddle sandbox qualification (US) passed (sandbox only; no live merchant claim).
Paddle sandbox qualification (GB) passed (sandbox only; no live merchant claim).
Xendit test-mode qualification of SG passed (test mode only; no live merchant claim).
```

Xendit substitutes PH/TH as selected. These are expected strings, not observed qualification results.

- Razorpay required stages: activation, preflight, order, buyer payment, webhook, platform entitlement, sandbox invoice, processed refund, revoked entitlement, live refused; final deactivation when opened.
- Xendit adds provider shape verification to the Razorpay-like stages; invoice tax must equal the shown snapshot and net plus tax must equal total. Final deactivation is recorded.
- Paddle: activation, preflight, order, payment, webhook, tax, subscription active, entitlement to period end, portal link, cancellation scheduled, refund, revocation, test subscription cancelled, informational renewal, live refused; inspect finally cleanup too.

JSON contains schema version, timestamp, deployed Git SHA, provider/mode, buyer hash, overall status, step names/statuses/timestamps/sanitized facts, and test-only scope. SHA and mode must match the intended deployment. The writer rejects secret-like/email-like facts and atomically writes the file; stdout JSON also supports ephemeral Render jobs. Retain only inspected sanitized JSON, never a raw session transcript or credentials. Buyer/approver hashes are pseudonymous; keep evidence access controlled.

| Exit | Meaning | Required response |
|---|---|---|
| 0 | All required steps passed | Review each step, cleanup, commit SHA and mode; this certifies sandbox only. |
| 1 | Failed, or required not_observed; validation errors also return 1 | Investigate first failing step; later not_observed stages did not run. |
| 2 | Needs owner | Owner completes the stated action privately; investigate cleanup and existing operations before retry. |

Django parser errors (for example missing required arguments) can also exit 2 before a report exists; require an actual evidence JSON `needs_owner` status before interpreting exit 2 as an attended wait. Informational Paddle renewal does not change overall status. Failure outranks needs_owner in `Evidence.status`. No sandbox pass certifies live tax invoices, merchant approval, rights, devices or production readiness.
