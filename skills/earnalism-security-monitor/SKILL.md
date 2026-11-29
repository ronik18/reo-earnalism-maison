---
name: earnalism-security-monitor
description: Use when running the Earnalism security monitor (daily or after a deploy), or when asked to check theearnalism.com headers, CSP, cookies, private-file access, rate limits, the app security summary, Render/Neon/Cloudflare/payment/GitHub settings, secrets or dependencies. Read-only checks, a scored JSON report, safe fixes on a branch only, and a short alert for the owner.
---

# Earnalism security monitor

The monitor measures the live platform against an approved baseline and tells the owner, in plain words, what needs them. It is read-only. It **never deploys**, never merges, and never changes Render, Neon, Cloudflare, GitHub, Razorpay or Paddle settings. Provider calls are GET only. A check whose credential, host or tool is missing reports `not_run`, **never pass**.

Design: `docs/superpowers/specs/2026-11-28-content-protection-and-security-monitor-design.md` §7–§10 (owner answers of 28 Nov 2026 are binding). Read `AGENTS.md` first; Root Integration owns this skill, the baseline and every commit.

## When to use

- **Daily** scheduled run (fresh session, `--trigger daily`).
- **After each deploy**, within 15 minutes of it going live (`--trigger after_deploy --deploy-id <id> --commit <sha>`). See `references/after-deploy.md`.
- **Manual** spot checks (`--trigger manual --only <id>[,<id>]`).

Not for: the full attack-surface analysis or a vulnerability scan (that runs separately on a frozen copy), fixing provider settings, rotating credentials, or editing the baseline.

## Files

| File | What it holds |
|---|---|
| `references/checks.md` | Every check: id, area, severity, host, credential, pass rule |
| `references/baseline.json` | Expected values: hosts, headers, CSP, cookies, robots, summary flags, Neon roles, Render, Cloudflare, payments, accepted Django deploy warnings, thresholds |
| `references/alerts.md` | Alert format and wording (push and email; urgent = critical or high) |
| `references/autofix.md` | What may be fixed on a branch, and what never |
| `references/hosts-and-credentials.md` | Hosts the session must reach and the read-only credentials, by environment variable |
| `references/after-deploy.md` | The after-deploy run and how its score enters the release record |
| `scripts/monitor.py` | The command-line entry point |
| `scripts/esm/` | Check modules: `providers.py` (E3: the GET-only allowlisted provider client and the Render, Neon, Cloudflare, payment and GitHub checks); `secrets.py` and `repo.py` (E4: secret scan, dependency audits, Django deploy check); `http.py` and `live.py` (E2: the GET-only live client and the live-site, app-summary and service-worker checks) |
| `scripts/tests/` | Standard-library tests; all network replaced by recorded fixtures |

## Run

From the repository root:

```bash
python3 skills/earnalism-security-monitor/scripts/monitor.py --list
python3 skills/earnalism-security-monitor/scripts/monitor.py --trigger daily --out docs/evidence/
python3 skills/earnalism-security-monitor/scripts/monitor.py --trigger after_deploy --deploy-id <id> --commit <sha> --out docs/evidence/
python3 skills/earnalism-security-monitor/scripts/monitor.py --trigger manual --only repo.secrets --offline
```

Options: `--trigger {daily,after_deploy,manual}` (required unless `--list`), `--deploy-id ID`, `--commit SHA`, `--only ID[,ID]`, `--offline` (no network: network checks are `not_run`), `--out DIR`.

Exit codes (Root ruling, E1 fix round 1: a run that measured little must never read as healthy): `1` any measured check failed (takes precedence); `2` incomplete run (coverage below 50%, or any critical or high check `not_run` or `error`; stderr says `monitor incomplete`) or monitor error (bad arguments, unknown check id, crash; stderr says `monitor error`); `0` only for a complete run with no failures.

The report is `docs/evidence/security-monitor-<YYYY-MM-DD>[-after-deploy-<deploy id>].json` (schema in spec §9.4). Score is computed over measured checks only: 100 × passed weight ÷ measured weight (critical 25, high 10, medium 4, low 1), rounded; `not_run` and `error` are excluded from the denominator and listed; `null` when nothing was measured. The report adds `coverage` (measured ÷ total), `coverage_by_severity` and `status` (`complete` | `incomplete`; incomplete = coverage below 0.5 or any critical/high check not measured).

## Steps

1. Read `AGENTS.md`, this file and `references/checks.md`. Confirm the working tree is clean on `main` (or the stated deploy commit).
2. Check credentials by name only (`references/hosts-and-credentials.md`). Never print, log or commit a value. A missing one is `not_run` for its checks; tell the orchestrator which variable and host.
3. Run `monitor.py` with the trigger. Do not edit `references/baseline.json` to make a check pass.
4. Read the report. For every `fail`, decide with `references/autofix.md`:
   - allowed fix: make it on branch `security-monitor/<UTC date>`, run the stated tests, push the branch, open a **draft** PR; never merge;
   - anything else: it goes to the owner under "Needs you" with the exact next action.
5. Commit the report on the same branch, exact paths only (`git add docs/evidence/security-monitor-<date>.json`); no `git add .`, no force push, no history rewrite.
6. End with the alert text from `references/alerts.md` (at most 12 lines). Say "No action needed" and the score only for a complete run with no failures. An incomplete run says "Incomplete: N of M checks ran (coverage X%)" and lists what was not checked and why; never "No action needed".

## Read-only rules

- HTTP: GET and HEAD only, redirects off, 8 s timeout, 1 MiB response cap. The single allowed POST is the rate-limit sign-in probe to `/api/v1/auth/login` with the reserved monitor identity (`ratelimit.respond`).
- Providers: method GET only, paths from a fixed allowlist per host; any other request raises before it is sent.
- Render environment values are never requested; the app's own settings come from the probe-secret summary `GET /api/v1/health/security`.
- Evidence is redacted: no cookies, tokens, presigned queries, emails or environment values beyond the summary's booleans and modes.

## Stop conditions

Stop the run (or the affected checks) and report; never work around them:

- **probe region unavailable** — the home page answers 403 `service_region_unavailable`. Every live check is `not_run` with reason `probe_region_unavailable`; the probe must run from a service territory. Do not retry through another proxy.
- **credential missing** — the checks that need it are `not_run`, naming the environment variable and host. Never substitute another credential, never ask for a secret in chat; the orchestrator requests it through the secure credential form.
- **provider write attempted** — any code path that would send a non-GET to a provider, or a request outside the allowlist, is a monitor bug: stop, exit 2, report the call that was refused. Never retry it.
- **secret found** — `repo.secrets` reports file and line and pattern name, never the value. Remove it from the working tree on the branch (per `references/autofix.md`) and alert the owner to rotate it now. Never rewrite history.
- **critical finding** — stop autofix, put it first under "Needs you" with the rollback option (after a deploy: the previous image and static release). The monitor never rolls back.

## Autofix policy (summary)

Allowed on a branch, with the full PostgreSQL test suite passing: dependency patch/minor bumps that close a reported advisory (lock files only); restoring a robots, header or CSP value to the baseline where a test defines it; removing a newly committed secret from the tree and alerting the owner to rotate it. Never: deploys, merges, provider setting changes, credential creation or rotation, baseline edits, publication or content changes, data deletion. Full rules: `references/autofix.md`.
