# Stage 1 handoff to stage 2

## Target

- Name: Earnalism Maison (Django 5.2, one WSGI process, PostgreSQL)
- Pin: 2a765823a394
- Checkout: /home/user/reo-earnalism-maison
- Nothing was built or run in stage 1.

## What the default configuration enables (production mode, optional settings unset)

- `MAISON_ENV=production` is the deployed mode (config/settings.py:23-26); `MAISON_ENV` unset means the local development profile.
- DEBUG off (config/settings.py:38); staff MFA required (37); India-first launch and guardian authorisation on (29, 262-270).
- Service territories: `IN` only by default (config/territories.py:10); territory gate before session and body (operations/middleware.py:172-186).
- Edge origin secret required on every path except `/api/v1/health/live` (operations/middleware.py:159-165).
- FEATURES on: `reader`, `email_password`. Off: audio, video, offline_text_audio, email_link, google_oauth, phone_otp, recurring_billing, international_checkout, gift, family, minor_profiles, timed_recorded_practice, clips, word_read_along, dictionary, video_trinity, video_download (config/settings.py:349-356).
- Razorpay off (config/settings.py:403); free access off (347); support form off without `SUPPORT_EMAIL` (accounts/views.py:322); Cloudflare purge off without zone and token (operations/providers.py:25-35).
- Django admin mounted at `/admin/` (config/urls.py:5). allauth account, socialaccount and Google apps installed, no allauth URLconf mounted. Backends: ModelBackend then allauth (config/settings.py:91-94).
- Middleware order: config/settings.py:65-81 (request context, security, /bn/ redirect, origin and territory, session, locale, CSRF, auth, allauth, device binding, staff MFA, rate limits, public cache start, messages, X-Frame).

## Entry points

Listener: gunicorn on 0.0.0.0:8000 (Dockerfile:25), `config.wsgi.application`.

Pre-authentication routes:
- operations/urls.py:3 `/api/v1/health/live` (edge check exempt), `/api/v1/health/ready` (probe secret)
- accounts/urls.py:4 `/api/v1/session`, `/api/v1/auth/register`, `/api/v1/auth/login`
- accounts/urls.py:5 `/api/v1/auth/account-capacity`
- accounts/urls.py:6 `/api/v1/auth/<purpose>/request`, `/api/v1/auth/<purpose>/confirm`
- accounts/urls.py:7 `/api/v1/auth/email-links/consume` (feature off)
- accounts/urls.py:8 `/api/v1/auth/google`, `/api/v1/auth/google/callback` (feature off)
- accounts/urls.py:9 `/api/v1/auth/phone-challenges`, `.../<uuid>/verify` (stubs)
- accounts/urls.py:15 `/api/v1/contact` (off without SUPPORT_EMAIL)
- library/urls.py:8 `/api/v1/home`, `/api/v1/catalog`, `/api/v1/search`
- library/urls.py:9 `/api/v1/catalog/collections`, `/<id>`
- library/urls.py:10 `/api/v1/catalog/works/<id>`, `/api/v1/catalog/editions/<id>`
- library/urls.py:11 `/api/v1/catalog/editions/<id>/units`, `/api/v1/content/audio-previews/<id>` (audio off), `/api/v1/content/previews/<id>`
- library/urls.py:12 `/api/v1/content/covers/<id>` and the rendition pattern
- billing/urls.py:6 `/api/v1/commerce/plans` (stub), `/api/v1/webhooks/razorpay` (CSRF exempt; Razorpay off)
- learning/urls.py:3 `/api/v1/learning/tracks`
- config/urls.py:5 `/admin/login/`, `/admin/logout/`
- web/urls.py:7 `/`
- web/urls.py:8-10 legacy pages and `/book|reader/<slug>`
- web/urls.py:11-13 `/favicon.ico`, `/robots.txt`, `/sitemap.xml`
- web/urls.py:14 `/maison-sw.js` (F101)
- web/urls.py:15 `/<locale>/offline/`
- web/urls.py:16 `/podcast/<locale>.xml`
- web/urls.py:17-19 `/auth/verify/`, `/auth/reset/`, `/auth/sign-in/`
- web/urls.py:20-27 home, welcome, guardian, independent-account, explore, collection, search, title
- web/urls.py:28-29 reader (preview for visitors)
- web/urls.py:30 listen preview (audio off); web/urls.py:32 watch (video off, renders a notice)
- web/urls.py:34-39 sign-in, email-sign-in (off), sign-up, password-reset and confirm, verify-email
- web/urls.py:45-47 privacy, terms, contact; web/urls.py:49-52 pass, learn, track, lesson
- web/urls.py:56-57 staff review page and cover (redirect or 404 for visitors)
- web/urls.py:58 certificate page; web/urls.py:60-63 interview, question, series
- web/urls.py:64-66 clips, practice, gifts (410); web/urls.py:69 `/<locale>/<state>/`

Member routes: accounts/urls.py:10-15, 18, 22-27, 31-34; library/urls.py:12-15; reader/urls.py:3-11; billing/urls.py:3-27 (non-staff); learning/urls.py:3-7; web/urls.py:31, 33, 40-44, 48, 53-55, 59.

Staff routes: `/admin/` (config/urls.py:5); accounts/urls.py:28; library/urls.py:4-7, 15-20; billing/urls.py:5, 9-11, 26-27; web/urls.py:56-57.

Bundled tools (not network-reachable): 32 management commands under */management/commands/; `python -m operations.scheduled_export` and other operations modules; skills/ and .agents/ tooling.

Full table with auth and default status per route: inventory.md, section 2.

## Summary numbers

- 189 HTTP route groups (188 patterns plus the admin site); about 80 reachable before login.
- Core: 24,485 lines of non-test, non-migration Python in the nine Django packages.
- Candidates confirmed: 0. Candidates unresolved: 1 (F101). Flagged flaws: 2 (F102, F103), both unresolved.
- Counted reduction: 0 LoC, 0 of 189 entry points. Unresolved and not counted: F101's gate would remove 33 lines (0.13% of core) and close 1 of 189.

## Candidates (none confirmed)

- F101 (unresolved): `GET /maison-sw.js` (web/views.py:1004-1038) runs pre-auth, 0-click, reading and hashing the public asset list on each request, while only an offline-enabled page registers it (client/shell.ts:43-50). Movement with the gate: default-reachable to explicit opt-in (`MAISON_OFFLINE_TEXT_AUDIO=true`).

## Gates designed

- gates/unresolved-F101-service-worker-offline-only.patch: 404 from `service_worker` unless `FEATURES['offline_text_audio']`; also updates web/tests.py and web/test_unified_language.py. Unverified, unresolved, counted nowhere.

## regression.patch

Adds attack-surface-regression/README.md and test_default_functionality.py (19 Django test methods, test profile, seeded fixtures). Not run. Covers visitor pages, redirects, feeds, public API, accounts, member writes, learning, staff admin and review page, provider refusals, offline opt-in.

## Leads for stage 2 (to re-prove, not facts)

- Staff MFA is enforced by path prefix only (accounts/middleware.py:50): `/admin/` and `/api/v1/staff/`. `/en/staff/review/` (web/views.py:663-702) and `operations.review.decide` (operations/review.py:193-211) never check `staff_mfa_verified` (F102).
- `/admin/login/` has no attempt limit (core/rate_limits.py:14-32, 86-88; accounts/admin_forms.py:15-22) (F103).
- `MemberRateLimitMiddleware` parses request bodies and writes rate buckets for public auth paths before the views' feature checks (core/rate_limits.py:61-80), including the disabled email-link endpoints.
- `/api/v1/health/live` skips the edge check, but every later middleware (session, device binding, rate limits) still runs for it (operations/middleware.py:159).

## Open items

- F101, F102, F103: unresolved; no independent check could be started (no tool to launch the verifier agent in the stage session).
- Question: was `MAISON_OFFLINE_TEXT_AUDIO` ever enabled in a deployment? (bears on F101's gate for browsers that registered the worker)
- Question: is `/en/staff/review/` meant to need the staff authenticator? (F102)
- Question: does the Cloudflare edge rate-limit `/admin/login/`? (F103)
- Question: is the container image ever started without `MAISON_ENV=production`? The Dockerfile sets no `MAISON_ENV` and binds 0.0.0.0:8000, and settings then default to the development profile (DEBUG on, no edge check, no staff MFA). Lead for stage 3.
