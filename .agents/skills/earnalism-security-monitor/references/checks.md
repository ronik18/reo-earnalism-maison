# Checks

Every check the monitor runs. The id in the first column is registered in `scripts/monitor.py` (`monitor.py --list`), and a test keeps the two equal. Pass rules read their expected values from `baseline.json`; the monitor never edits that file.

Each result is `{"id","area","severity","status","summary","evidence","needs"}` with `status` one of `pass`, `fail`, `not_run`, `error`. `needs` names the host and the credential environment variable (never its value). A missing credential, an unreachable host, an absent optional tool or `--offline` gives `not_run`, never `pass`.

Severity sets the score over measured checks (critical 25, high 10, medium 4, low 1; `not_run`/`error` excluded and lowering coverage), whether a check that did not run makes the run incomplete (critical and high do) and the alert channel (`alerts.md`: critical and high are urgent). Task column: the plan task that implements the check; until then `monitor.py` reports it `not_run` ("not implemented yet").

## Live site (no credential unless stated)

| Id | Area | Severity | Host | Credential | Pass rule | Task |
|---|---|---|---|---|---|---|
| `tls.cert` | live | high | `theearnalism.com`, assets host | none | Valid chain for the site and assets host, at least `thresholds.tls_min_days_left` days left, TLS 1.2 or newer | E2 |
| `headers.core` | live | high | `theearnalism.com` | none | HSTS at least `headers.hsts_min_seconds`, `nosniff`, Referrer-Policy, X-Frame-Options DENY, Permissions-Policy, CORP `same-origin` on private responses and `cross-origin` on public covers | E2 |
| `headers.csp` | live | high | `theearnalism.com` | none | Directive set equals `csp.directives` plus `csp.when_enabled` hosts only for providers the summary reports enabled; no `'unsafe-inline'`/`'unsafe-eval'`; `frame-ancestors 'none'`; report endpoint present | E2 |
| `cookies` | live | high | `theearnalism.com` | none | `__Host-` names, Secure, HttpOnly session and device cookies, SameSite Lax, no Domain attribute | E2 |
| `robots.sitemap` | live | medium | `theearnalism.com` | none | robots.txt disallows every `robots_disallow` path; sitemap lists only `/titles/` and hub URLs, never `/read/`, `/staff/` or drafts | E2 |
| `access.anonymous` | live | critical | `theearnalism.com` | none | Anonymous manifest, grant, play, key, segment and local-asset calls answer 401/403/404; previews report `full_content_included:false`; a reader page for a non-preview unit shows preview text only | E2 |
| `access.origin_bypass` | live | critical | Render origin host | none | Origin host without the origin header answers 403 `origin_forbidden` | E2 |
| `access.private_bucket` | live | critical | private R2 S3 endpoint | none | Anonymous GET answers 400 or 403 | E2 |
| `grant.expiry` | live | high | `theearnalism.com` | `MONITOR_MEMBER_EMAIL`, `MONITOR_MEMBER_PASSWORD` | Grant then play URL works in-session and fails without cookies; the presigned target is dead after `thresholds.presigned_dead_after_seconds`; the reader window is within `thresholds.reader_window_max_blocks`/`_chars` | E2 |
| `ratelimit.respond` | live | medium | `theearnalism.com` | none | Six failed sign-ins for the reserved monitor identity answer 429 with `RateLimit-*` headers; one `public_read` burst answers 429. The only POST the monitor sends | E2 |

## App security summary (`GET /api/v1/health/security`, header `X-Health-Probe`)

| Id | Area | Severity | Host | Credential | Pass rule | Task |
|---|---|---|---|---|---|---|
| `summary.flags` | app | high | `theearnalism.com` | `MONITOR_PROBE_SECRET` | Summary equals `summary_expected`: debug false; `video_download` false; `offline_text_audio` true accepted only with `offline_text_audio_requires` (encrypted, account-bound, at most 30 days, Task A6); free access and payment modes as expected; logging on; staff MFA required; R2 storage; runtime role not owner; 0 pending migrations; 0 staff without MFA | E2 |
| `summary.activity` | app | medium | `theearnalism.com` | `MONITOR_PROBE_SECRET` | `last_24h` holds, webhook signature failures, CSP reports and pending security alerts at or below `thresholds.activity`; anything above is a finding | E2 |

## Providers (GET only, fixed path allowlist)

| Id | Area | Severity | Host | Credential | Pass rule | Task |
|---|---|---|---|---|---|---|
| `render.deploy` | render | high | `api.render.com` | `MONITOR_RENDER_API_KEY` | Service `render.service_id`: latest deploy live; commit equals the stated deploy commit, else `origin/main` (GitHub, then the local ref); auto-deploy off (`autoDeploy` or `autoDeployTrigger`); no suspended service in the workspace listing. Environment values are never requested (no env-vars path is on the allowlist) | E3 |
| `neon.roles` | neon | high | `console.neon.tech`, `theearnalism.com` | `MONITOR_NEON_API_KEY`, `MONITOR_PROBE_SECRET` | Default branch of `neon_roles.project_id`: only `neon_roles.allowed`, runtime role present; runtime role owns no database and the summary reports `runtime_role_is_owner` false (S30: the Neon API shows no role attributes, so superuser, create-role, create-database and `neon_superuser` membership come from the summary; a `runtime_role` object with any of them true fails); backup role owns no database and is not reported `backup_role_read_only: false` (grants beyond ownership are not visible to the API) | E3 |
| `neon.endpoints` | neon | medium | `console.neon.tech` | `MONITOR_NEON_API_KEY` | Exactly one read-write endpoint, on the default branch, with the pooler on (`pooler_enabled` or `pooler_mode: transaction`); no other endpoints and no other branch with compute; IP allow-list and protected branches reported `not_available_on_plan` on Launch | E3 |
| `cf.zone` | cloudflare | high | `api.cloudflare.com` | `MONITOR_CLOUDFLARE_TOKEN` | SSL Full (strict); minimum TLS 1.2; an enabled request-header transform rule sets `cloudflare.origin_header_name` (only the header name is kept; the value in the response is discarded unread); cache rules match `cloudflare.cache_rules` once it is a recorded list, until then they are listed and reported `unrecorded` | E3 |
| `cost.r2_ops` | cost | medium | `api.cloudflare.com` | `MONITOR_CLOUDFLARE_TOKEN` (Analytics Read) | Month-to-date R2 Class B operations (GraphQL Analytics sent as GET) under `thresholds.r2_class_b_warn_fraction` of the free allowance; at or above it the check fails as a warning (`evidence.level: warn`, `over` past the allowance): no spending without the owner's word | E3 |
| `pay.razorpay` | payments | high | `theearnalism.com` | `MONITOR_PROBE_SECRET` | Summary Razorpay mode matches `payments.razorpay`; key prefix `rzp_test_` while not live-approved (summary field `razorpay.key_prefix` when present, never a secret; `not_reported` otherwise) | E3 |
| `pay.paddle` | payments | high | `theearnalism.com`, `api.paddle.com`, `sandbox-api.paddle.com` | `MONITOR_PROBE_SECRET`; `MONITOR_PADDLE_API_KEY` only when the baseline turns Paddle on | Root ruling (E3 fix round 1): the summary's `paddle.enabled` and `paddle.environment` must match `summary_expected.paddle` / `payments.paddle.environment` (missing `paddle.enabled` fails). Baseline off: disabled passes ("Paddle disabled as expected"), enabled fails. Baseline on: without the Paddle key `not_run`; with it, a `pdl_live_`/`pdl_sdbx_` key for the other environment fails without a call, and there must be exactly one active notification destination at `payments.paddle.notification_url`, no other active destination, subscribed events equal to `expected_events`; the endpoint secret key is never kept | E3 |
| `gh.ci` | github | medium | `api.github.com` | session `gh` access | Last completed `main` run of `github.ci_workflow_file` is named `github.ci_workflow_name` and succeeded | E3 |
| `gh.alerts` | github | high | `api.github.com` | session `gh` access | No open high or critical Dependabot alerts (Dependabot disabled fails; no read access is `not_run`); no open high/critical code scanning alert and no open secret scanning alert (number and type only), each reported `not_enabled` when absent | E3 |
| `gh.branch` | github | low | `api.github.com` | session `gh` access | `main` requires `github.required_check` through branch protection or a ruleset (reported if not) | E3 |

Provider client (`scripts/esm/providers.py`): GET only, hosts and paths from its fixed `ALLOWED` list (no `.` or `..` path segment), GitHub through `gh api --method GET`; Render's service listing follows its cursor up to 10 pages of 100 (more is an error); a Cloudflare response without `success: true`, and an analytics answer without account data or `r2OperationsAdaptiveGroups`, is an error, never a pass; any other request raises `ProviderRefused` before it is sent and the run stops with exit 2. An unreachable host, or `gh` absent or unauthenticated, is `not_run`; an HTTP refusal of the credential is `error`.

## Repository (local; network only for advisories)

| Id | Area | Severity | Host | Credential | Pass rule | Task |
|---|---|---|---|---|---|---|
| `repo.secrets` | repo | critical | none | none | Scanner over `git ls-files` finds no secret shapes (`rzp_live_`, `rzp_test_` with secret, `pdl_`, `AGE-SECRET-KEY-1`, private-key blocks, `postgres://…:…@`, Cloudflare/Render/Neon token shapes); reports file, line and pattern name, never the match; skips binary and large files | E4 |
| `deps.python` | repo | high | `pypi.org`, `api.osv.dev` | none | `pip-audit -r requirements.lock` finds no known vulnerabilities; offline or tool absent → `not_run` plus lock changes since baseline | E4 |
| `deps.node` | repo | high | `registry.npmjs.org` | none | `npm audit --omit=dev --audit-level=high` clean; offline or tool absent → `not_run` | E4 |
| `django.deploy` | repo | medium | none | none | `manage.py check --deploy` under a synthetic production environment (fake values) reports only `django_deploy_accepted_warnings` | E4 |
| `repo.sw` | repo | high | none | none | The service worker never caches `/api/`, `/read/`, `/listen/`, `/watch/` | E2 |

Repository checks (`scripts/esm/secrets.py`, `scripts/esm/repo.py`, Task E4):

- `repo.secrets` reads the working-tree copy of every `git ls-files` path; symlinks, binary files (a NUL byte in the first 8 KiB) and files over 2 MiB are skipped and counted. Pattern names: `razorpay_live_key`, `razorpay_test_key_with_secret` (a `rzp_test_` key id within 5 lines of a 24-character secret), `paddle_api_key`, `age_secret_key`, `private_key_block`, `postgres_url_with_password` (a literal password; loopback, service-container and reserved example hosts and templated passwords are not reported), `cloudflare_api_token`, `cloudflare_r2_secret`, `render_api_key`, `neon_api_key`, `github_token`. A finding is file, line and pattern name; the matched text is never kept, printed or logged. `scripts/tests/fixtures/repo/.secret-scan-allow` lists the synthetic fixture findings (`<fixture path> <pattern name>`); an entry applies only inside that fixture directory, in the skill or its `.agents` mirror, never elsewhere.
- `deps.python` runs `pip-audit -r requirements.lock --format json`; `deps.node` runs `npm audit --omit=dev --json` and fails on any high or critical advisory. Both are run only when the tool is installed (nothing is installed by the monitor), with monitor credentials removed from the child environment. Offline, tool absent or registry unreachable is `not_run` with `lock_changes_since_baseline`: the pinned production packages that differ from the lock file at `baseline_commit`, the commit that last changed `baseline.json`.
- `django.deploy` runs `manage.py check --deploy` (the checkout's `.venv` interpreter when it has Django, else the monitor's; neither is `not_run`) in an environment built from scratch: `MAISON_ENV=production`, `ALLOWED_HOSTS=theearnalism.com`, random 64-hex secrets generated per run, a 32-hex R2 account, `MEDIA_STORAGE_BACKEND=r2`, SMTP to `smtp.invalid` and a database under `db.invalid` (never reached). Nothing is inherited from the monitor's environment. Any warning id outside `django_deploy_accepted_warnings`, any error id or a non-zero exit fails; settings refusing the synthetic environment is `error`.
