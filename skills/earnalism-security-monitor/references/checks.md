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
| `render.deploy` | render | high | `api.render.com` | `MONITOR_RENDER_API_KEY` | Latest deploy live; commit equals `origin/main` or the stated deploy; auto-deploy off; no suspended service. Environment values are never requested | E3 |
| `neon.roles` | neon | high | `console.neon.tech` | `MONITOR_NEON_API_KEY` | Only `neon_roles.allowed`; runtime role not owner; backup role read-only | E3 |
| `neon.endpoints` | neon | medium | `console.neon.tech` | `MONITOR_NEON_API_KEY` | Pooler on; no unexpected endpoints or branches with compute; IP allow-list and protected branches reported `not_available_on_plan` on Launch | E3 |
| `cf.zone` | cloudflare | high | `api.cloudflare.com` | `MONITOR_CLOUDFLARE_TOKEN` | SSL Full (strict); minimum TLS 1.2; the origin-header transform rule is present (its value is never read); cache rules match `cloudflare` | E3 |
| `cost.r2_ops` | cost | medium | `api.cloudflare.com` | `MONITOR_CLOUDFLARE_TOKEN` (Analytics Read) | R2 Class B operations under `thresholds.r2_class_b_warn_fraction` of the free allowance; at the warning no spending without the owner's word | E3 |
| `pay.razorpay` | payments | high | `theearnalism.com` | `MONITOR_PROBE_SECRET` | Summary Razorpay mode matches `payments.razorpay`; key prefix `rzp_test_` while not live-approved (read from the summary, never a secret) | E3 |
| `pay.paddle` | payments | high | `api.paddle.com`, `sandbox-api.paddle.com` | `MONITOR_PADDLE_API_KEY` | Environment matches `payments.paddle`; notification destination is `payments.paddle.notification_url`, active, expected events only | E3 |
| `gh.ci` | github | medium | `api.github.com` | session `gh` access | Last `main` run of the CI workflow succeeded | E3 |
| `gh.alerts` | github | high | `api.github.com` | session `gh` access | No open high or critical Dependabot alerts; code and secret scanning reported `not_enabled` when absent | E3 |
| `gh.branch` | github | low | `api.github.com` | session `gh` access | `main` requires the CI check (reported if not) | E3 |

## Repository (local; network only for advisories)

| Id | Area | Severity | Host | Credential | Pass rule | Task |
|---|---|---|---|---|---|---|
| `repo.secrets` | repo | critical | none | none | Scanner over `git ls-files` finds no secret shapes (`rzp_live_`, `rzp_test_` with secret, `pdl_`, `AGE-SECRET-KEY-1`, private-key blocks, `postgres://…:…@`, Cloudflare/Render/Neon token shapes); reports file, line and pattern name, never the match; skips binary and large files | E4 |
| `deps.python` | repo | high | `pypi.org`, `api.osv.dev` | none | `pip-audit -r requirements.lock` finds no known vulnerabilities; offline or tool absent → `not_run` plus lock changes since baseline | E4 |
| `deps.node` | repo | high | `registry.npmjs.org` | none | `npm audit --omit=dev --audit-level=high` clean; offline or tool absent → `not_run` | E4 |
| `django.deploy` | repo | medium | none | none | `manage.py check --deploy` under a synthetic production environment (fake values) reports only `django_deploy_accepted_warnings` | E4 |
| `repo.sw` | repo | high | none | none | The service worker never caches `/api/`, `/read/`, `/listen/`, `/watch/` | E2 |
