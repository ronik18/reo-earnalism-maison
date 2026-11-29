# Stage 1 report: default attack surface reduction

## Flag immediately

These two likely flaws turned up while reading. Treat their details as sensitive. Any reporting or disclosure is for you to do.

- **F102**, web/views.py:663-702 and operations/review.py:193-211: in production, the Monday review page `/en/staff/review/` lets a staff account that signed in with only its password approve or reject pending review items. Neither function checks the staff authenticator (TOTP) that production requires, and `StaffMFAMiddleware` (accounts/middleware.py:50-57) only covers paths under `/admin/` and `/api/v1/staff/`.
- **F103**, config/urls.py:5 with core/rate_limits.py:86-88 and accounts/admin_forms.py:15-22: the Django admin login `/admin/login/` checks a submitted password on every request with no limit on attempts. Every other password route allows five attempts per email per 15 minutes, plus per-IP limits.

Neither item could be sent to the independent check (explained below), so both are unresolved, not confirmed.

## Questions for you

1. F102: is `/en/staff/review/` meant to need the staff authenticator, like `/admin/` and `/api/v1/staff/`? If yes, the gap should be closed. If it was meant to need only the password, record that decision, because an approval there unlocks publication.
2. F103: does the Cloudflare edge rate-limit `/admin/login/`? If yes, the gap is covered outside the code. If no, staff passwords can be guessed without limit.
3. F101: was `MAISON_OFFLINE_TEXT_AUDIO` ever enabled in a deployment? If no, the gate changes nothing any browser uses. If yes, browsers that registered the worker would get 404 on their update checks after the gate and would keep their old worker.
4. No record holds this one: is the container image ever started without `MAISON_ENV=production` (for example a preview service or a manual `docker run`)? The Dockerfile sets no `MAISON_ENV` and binds gunicorn to 0.0.0.0:8000 (Dockerfile:25). Without that variable, the settings fall back to the development profile: DEBUG on, no edge origin check, no staff MFA, local test fixtures (config/settings.py:23-38).

## Target, pin and scope

- Target: Earnalism Maison, a Django 5.2 application, at /home/user/reo-earnalism-maison.
- Pin: 2a765823a394. Every claim is relative to this pin.
- Scope: code that the default configuration makes reachable but that default functionality does not use; reachability traces; gates that leave default behaviour unchanged; a regression suite for those gates. Flaws found along the way are a byproduct.
- Nothing of the target was built, installed, run or probed. No network access was used. The regression suite and the gate have not been run by anyone.
- Default configuration used here: production mode (`MAISON_ENV=production`, the mode the deployed services set; see deployment/maintenance.render.yaml) with only the required settings supplied and every optional setting at its default.
  - Off: DEBUG.
  - On: staff MFA, the India-first launch and guardian authorisation, and the edge origin secret.
  - Service territory: `IN` only.
  - Features: only `reader` and `email_password` are on. Audio, video, offline, email links, Google sign-in, phone codes, recurring billing, international checkout and the other flags are off.
  - Razorpay, free access, the support form and Cloudflare cache purge are off.
  - The full table is in inventory.md, section 1.
- Note: docs/evidence/release-20261125-revenue-phases-5-9.md:182-184 records that the live service has had `MAISON_AUDIO=true` set since 28 Nov 2026. This stage measures against the code's defaults, not that environment.

## What was not examined

- `production/` (6,604 files of audiovisual production data), `skills/` and `.agents/` (626 files of operator tooling), and most of `docs/` (634 files). None of these is served by the web process. Docs were read only where they bear on intent.
- The 32 management commands and the other operator modules. Their entry points were inventoried, but their code was not traced, because the network cannot reach them.
- The client TypeScript, except where it registers the service worker or calls auth endpoints. Most of the templates.
- Code outside the target: Django, django-allauth, django-otp and gunicorn. Claims that depend on them say so.
- The edge (Cloudflare) configuration and the live Render environment, which are not in the target.

## Measurements

"Core" here means every tracked, non-test, non-migration Python file in `accounts`, `billing`, `config`, `core`, `library`, `reader`, `learning`, `operations` and `web`. That is 24,485 lines by `wc -l`.

| Measure | Confirmed (counted) | Unresolved, not counted |
|---|---|---|
| Reduction candidates | 0 | 1 (F101) |
| LoC the gates would make unreachable | 0 (0% of core) | 33 lines, web/views.py:1006-1038 (0.13% of core) |
| Entry points the gates would close | 0 of 189 HTTP route groups | 1 of 189 (`GET /maison-sw.js`) |
| Axis movement | none | F101: default-reachable to explicit opt-in on the configuration axis. With the feature off, code that is reachable before login, with no click, on the first request becomes unreachable. |

- The 189 route groups are 188 URL patterns plus the admin site. About 80 of them are reachable before login.
- Every route is listed in inventory.md, section 2, with its auth requirement and default status.

## Confirmed findings

None. No independent check could run, so nothing could be confirmed.

## Unresolved items

All three were proven by recorded traces, but the independent check could not be started to confirm them.

- **F101**: the offline service worker script `/maison-sw.js` is served to unauthenticated visitors while the offline feature is off by default. Evidence: findings/F101.md and findings/F101.json.
  - Entry point: web/urls.py:14.
  - What runs: `web.views.service_worker` (web/views.py:1004-1038) has only `@require_GET`. On each request it reads `static/maison/dist/manifest.json`, then reads and SHA-256-hashes the whole public asset list. In the checkout that list is 2,487,695 bytes, plus the built bundles.
  - The response is marked `CDN-Cache-Control: no-store` (operations/middleware.py:63-73), so every request reaches the origin.
  - Nothing in a default install uses it. Only client/shell.ts:43-50 registers the worker, and only when `data-offline-enabled` is "true". That attribute comes from `FEATURES['offline_text_audio']`, which is False by default (templates/web/base.html:20, web/views.py:72).
  - Axes:
    - Authentication: pre-authentication.
    - Interaction: 0-click.
    - Configuration: reachable by default; the gate moves it behind the existing opt-in `MAISON_OFFLINE_TEXT_AUDIO=true`.
    - Session depth: first request.
  - The offline shell page `/<locale>/offline/` is not part of this: every status page links it.
- **F102**: the Monday review page accepts a staff password without the staff MFA. Evidence: findings/F102.md and findings/F102.json. Details are under "Flagged along the way".
- **F103**: the admin login has no attempt limit. Evidence: findings/F103.md and findings/F103.json. Details are under "Flagged along the way".

Unproven: no candidate was left unproven.

Refuted: none.

## Gates

- **gates/unresolved-F101-service-worker-offline-only.patch** (unverified, unresolved, counted nowhere).
  - The first statement of `service_worker` now raises `Http404` unless `FEATURES['offline_text_audio']` is True. With the feature on, the function runs exactly as today.
  - The patch also changes two of the project's own tests so that they enable the feature before requesting the worker: web/tests.py:415 and web/test_unified_language.py:27-29. It adds one test showing the worker is refused while the feature is off.
  - `git apply --check` passes from the root of the checkout.
  - Reviewed by reading:
    - `Http404` and the `django_settings` alias are already imported.
    - `@require_GET` still answers 405 first.
    - The 404 uses the site's normal `handler404`.
    - Nothing else calls the view.
  - It is unresolved because no independent check could test its claim of no change to default behaviour. Do not adopt it until you have run the regression suite before and after applying it.
- A rewrite of this gate, by you or a maintainer, is new code again and needs the same review.

## Regression suite

regression.patch adds `attack-surface-regression/README.md` and `attack-surface-regression/test_default_functionality.py`: 19 Django test methods in 8 classes, using the project's seeded test fixtures. It has not been run. It applies cleanly with `git apply --check`. The README explains how to run it on the ungated checkout and then with the gate applied; it needs `npm run build` first.

What it covers:

- The default configuration: every optional feature flag is at its shipped default.
- 18 visitor pages, the bounded reader preview, and the 404 page with its offline link.
- Redirects: `/`, `/bn/...`, a legacy page, and the 410 for an unknown legacy book.
- robots.txt, sitemap.xml, the podcast feed and the favicon.
- The public JSON API and search, liveness, readiness and the contact form.
- Accounts: registration, verification mail and verification, sign-in by API and by form, profile and preference edits, sign-out, and a password reset.
- Member writes: reader manifest and package grant, progress, an annotation, a saved item, a list with an edition, and the Vault.
- Learning pages.
- Staff: admin login, the admin index and the review page.
- Unconfigured providers keep refusing.
- The offline worker: a default page does not register it, and it is still served when offline is enabled.

What it does not cover: behaviour that only production mode switches on (the edge origin check, the territory gate, India-first and guardian flows, staff MFA). It also does not test the off-by-default features beyond checking that they refuse.

## Flagged along the way

**F102: web/views.py:663-702, operations/review.py:193-211, also web/views.py:592-594 and 637-660 (the cover view)**

- In production, `STAFF_MFA_REQUIRED` is True (config/settings.py:37), and contracts/runtime-config.json:82 states `"privileged_mfa_required": true`.
- `StaffMFAMiddleware` sets `staff_mfa_verified`, but only refuses requests under `/admin/` and `/api/v1/staff/` (accounts/middleware.py:50).
- The review page and `review.decide` check only five things: active, staff, email-verified, the `operations.decide_review` permission, and being signed in. They never check `staff_mfa_verified`.
  - Other staff powers outside those prefixes do check it: library/services.py:124-127 and billing/subscriptions.py:166-167.
- How an attacker uses it:
  1. Obtain the password of a reviewer or superuser account.
  2. Sign in at `/en/sign-in/` or `/admin/login/`.
  3. GET `/en/staff/review/` to list the pending item ids.
  4. POST `item=<id>` and `decision=approved` or `rejected`.
- Why it matters: per operations/review.py:10-12 and docs/OWNER_TASKS.md:10, approving a clearance item and its cover is the owner's approval, which leads to publication.
- Stage agent's rating before any check: MEDIUM.
- Suggested fix: require `staff_mfa_verified` when `STAFF_MFA_REQUIRED` is set, both in the view and in `decide`. Alternatively, add `/en/staff/` to the middleware's privileged prefixes.

**F103: `/admin/login/` (config/urls.py:5)**

- `MemberRateLimitMiddleware` builds its policies only for `/api/v1/` contract paths and five server-rendered auth forms (core/rate_limits.py:14-32). For any other path it passes the request through unchecked (line 88).
- The admin login form calls Django's authentication with no `check_rate` (accounts/admin_forms.py:15-22).
- Parts that rest on knowledge rather than code in the target:
  - Django's login form and view, and allauth's backend, add no throttling of their own.
  - The admin form answers a correct non-staff password with the same error as a wrong one, so only staff accounts can be signed in through it.
  - Whether the edge limits this path is unknown.
- What a correct guess gives: a staff session. That session still needs the authenticator for `/admin/` pages and `/api/v1/staff/`, but not for F102.
- Stage agent's rating before any check: LOW.
- Suggested fix: count admin attempts in the existing sign-in buckets. This refuses attempts that are accepted today, so it is your decision.

**Chain: F103 → F102.** `/admin/login/` allows unlimited guessing of staff passwords. A correct guess yields a password-only staff session, which `/en/staff/review/` accepts without the authenticator. Any leaked staff password works the same way.

**Other observations (no flaw claimed; see inventory.md, section 4):**

- The public rate limiter parses the request body and writes two counters before the disabled email-link endpoints check their feature flag (core/rate_limits.py:61-80).
- `/api/v1/auth/account-capacity` checks passwords in a per-email bucket of its own (accounts/enrollment.py:69). Each email therefore gets five guesses per 15 minutes on that route as well as five on sign-in.
- The Dockerfile's missing `MAISON_ENV` is question 4 above, and a lead for stage 3.

## Independent check

This stage agent's session offers no tool that can launch the `claude-security:attack-surface-verifier` agent. These claims were prepared but could not be sent: F101, F101-gate, F102 and F103. Each one is recorded word for word in its findings/*.md file. No independent agent started, so none answered, and no agent named a refused call. All four claims are therefore unresolved, and no count includes them.

## Refused tool calls and process notes

- The plugin's hook refused a Bash call that gave `sed` a script containing shell variables. The same read was redone with `head` and `tail`.
- The hook refused a Bash call that included `awk`. It was repeated without `awk`.
- One search command put its `--include` and `--exclude-dir` options after `--`, so they were treated as file names. That search may also have read this run's own output folder and the run's top-level analysis.json. Its results listed only target files, and nothing from it was used except the target paths it found.
- The user's checkout was not changed. `git ls-files -t -m -d -o --exclude-standard` and `git diff --cached --name-status` both print nothing.

## Files

- /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage1-default-attack-surface-reduction/inventory.md
- /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage1-default-attack-surface-reduction/findings/ (F101, F102 and F103, each as .md and .json)
- /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage1-default-attack-surface-reduction/gates/unresolved-F101-service-worker-offline-only.patch
- /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage1-default-attack-surface-reduction/regression.patch
- /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage1-default-attack-surface-reduction/handoff.md

<!-- message -->
Stage 1 read Earnalism Maison at pin 2a765823a394. Nothing was built or run. No independent check could be started, so none of these items was confirmed by one.

- F102 (flagged, unresolved): `/en/staff/review/` approves or rejects review items with a staff password alone, without the staff authenticator that production requires (web/views.py:663-702, operations/review.py:193-211).
- F103 (flagged, unresolved): `/admin/login/` checks passwords with no attempt limit (core/rate_limits.py:86-88, accounts/admin_forms.py:15-22).
- F101 (unresolved): `/maison-sw.js` is served to anyone while the offline feature is off. Its gate patch is delivered as unresolved-F101-service-worker-offline-only.patch and is unverified.

Chain: F103 → F102. Unlimited guessing at `/admin/login/` can yield a password-only staff session, and `/en/staff/review/` accepts that session without the authenticator.

Question: is the container image ever started without `MAISON_ENV=production`? If so, it runs the development profile (DEBUG on, no edge check, no staff MFA) on 0.0.0.0:8000.
<!-- end message -->
