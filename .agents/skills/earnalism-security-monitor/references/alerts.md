# Alerts

The owner receives every run that needs them by **push notification and email** (owner answer O7, 28 Nov 2026; preflight S7). The scheduled task is created with notifications `{push: true, email: true}`; the run's final message is the alert text below, and that message is what both channels carry.

**Urgent** means a failed check of severity **critical or high** (`baseline.json` `thresholds.urgent_severities`). Urgent items are listed first under "Needs you", critical before high. Content-hold alerts from the app (B2) are separate, immediate emails sent by the app itself, not by this monitor.

## Format (at most 12 lines)

```
Earnalism security — 29 Nov 2026 daily — score 92 (was 96)
Needs you:
1. [high] Dependabot: Django 5.2.19 has a security fix in 5.2.20. Fix is on branch security-monitor/2026-11-29 (PR #81, tests passed). Say "merge and deploy #81".
2. [medium] Neon: role maison_app can CREATE in public. Run configure_runtime_role (Root) — no cost.
Fixed on a branch: robots.txt now disallows /bn/staff/ (PR #81).
Watching: 3 CSP reports for https://cdn.paddle.com (sandbox only).
Not checked: render.deploy, pay.paddle (credential missing: MONITOR_RENDER_API_KEY for api.render.com; MONITOR_PADDLE_API_KEY for api.paddle.com).
Report: docs/evidence/security-monitor-2026-11-29.json
```

Line 1: product, date (`D Mon YYYY`), trigger (`daily`, `after deploy <id>`, `manual`), score and the previous score when a previous report exists.

Sections, in this order, each omitted when empty:

1. **Needs you:** one numbered line per item: `[severity]`, the provider or area in plain words, what is wrong, and the **exact next action** (what to say, which command, who runs it, the cost if any). Urgent first.
2. **Fixed on a branch:** what the monitor changed and the draft PR. Never "fixed" without a branch and passing tests.
3. **Watching:** below-threshold activity worth knowing (CSP reports, R2 operations near the warning).
4. **Not checked:** every `not_run` and `error` check id with its reason (credential variable and host, `probe_region_unavailable`, tool absent, offline). A run with unchecked items never says the platform is secure.
5. **Report:** the report path.

An **incomplete** run (report `status: incomplete`: coverage below 50%, or any critical or high check `not_run`/`error`) never says "No action needed". It says `Incomplete: <n> of <m> checks ran (coverage <x>%)` after any "Needs you" items, then the "Not checked" lines grouped by reason, urgent (critical/high) ids first. An incomplete run is itself urgent and goes by push and email.

Only a **complete** run with no failures says `No action needed — score <n>`, then any "Not checked" lines, then the report path. When the alert would exceed 12 lines, the last body line becomes `… N more lines in the report` and the report path is kept.

## Wording rules

- Plain words; no internal ids in the "Needs you" text except where the owner must type them (PR number, command).
- One action per item, the smallest one that resolves it. Name the cost: "no cost" or the exact amount and that spending needs the owner's word.
- Never include a secret, token, cookie, presigned URL, email address, member id or environment value. Secrets found: "file `x`, line `n`, pattern `name` — rotate it now".
- After a deploy, a critical item names the rollback option (previous image and static release); the monitor does not roll back.
- `not_run` is never reported as a pass, and a missing credential is never described as "OK".
