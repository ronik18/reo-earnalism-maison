# Stage 1 inventory: default attack surface reduction

Target: /home/user/reo-earnalism-maison (Earnalism Maison, a Django 5.2 application). Pin: 2a765823a394. Everything below was established by reading the code at the pin; nothing was built, installed or run.

## 1. What the default configuration enables

The settings module (config/settings.py) has two modes. `MAISON_ENV` defaults to `local` (config/settings.py:23-26), which is the development profile: `DEBUG` on, no edge check, staff MFA off, local test fixtures, local file storage. The deployed program runs in `production` mode: the maintenance service sets `MAISON_ENV=production` (deployment/maintenance.render.yaml), and production refuses to start without its required secrets and services. This stage takes as the default configuration **production mode with only the required settings supplied and every optional setting at its default**, served by the Dockerfile's gunicorn command.

| Setting | Default in production mode | Source |
|---|---|---|
| `DEBUG` | off | config/settings.py:38 |
| Staff MFA (`STAFF_MFA_REQUIRED`) | on | config/settings.py:37 |
| India-first launch, guardian authorisation | on | config/settings.py:29, 262-270 |
| Service territories | `IN` only (`MAISON_SERVICE_TERRITORIES` unset) | config/settings.py:31; config/territories.py:10 |
| Edge origin secret check | on, every path except `/api/v1/health/live` | operations/middleware.py:156-171 |
| Territory gate | on, except health and the privacy/terms/contact pages | operations/middleware.py:172-186 |
| Security event logging | on | config/settings.py:388 |
| `FEATURES['reader']`, `FEATURES['email_password']` | on | config/settings.py:349-350 |
| `audio`, `video`, `offline_text_audio`, `email_link`, `google_oauth`, `phone_otp`, `recurring_billing`, `international_checkout`, `gift`, `family`, `minor_profiles`, `timed_recorded_practice`, `clips`, `word_read_along`, `dictionary`, `video_trinity`, `video_download` | all off (`MAISON_<NAME>` unset) | config/settings.py:351-355; contracts/runtime-config.json:106-126 |
| Free access (`MAISON_FREE_ACCESS`) | off | config/settings.py:347 |
| Razorpay checkout and webhooks | off (`RAZORPAY_ENABLED` unset) | config/settings.py:403 |
| Support contact form | off unless `SUPPORT_EMAIL` is set | accounts/views.py:322-323 |
| Cloudflare cache purge | off unless zone and token are set | config/settings.py:399-401; operations/providers.py:25-35 |
| Review standing permission | off (`MAISON_REVIEW_STANDING_FROM` unset) | config/settings.py:335-342 |
| Django admin | mounted at `/admin/` | config/urls.py:5 |
| allauth account, socialaccount and Google provider apps | installed; no allauth URLconf is included | config/settings.py:58-64; config/urls.py |
| Authentication backends | Django `ModelBackend`, then allauth `AuthenticationBackend` | config/settings.py:91-94 |

Note: the live production service is configured outside the target. docs/evidence/release-20261125-revenue-phases-5-9.md:182-184 records that `MAISON_AUDIO=true` was set there on 28 Nov 2026. This stage measures against the code's defaults, not against that environment.

## 2. Entry points

### 2.1 Network listener

- gunicorn WSGI on `0.0.0.0:8000` (Dockerfile:25), application `config.wsgi.application` (config/wsgi.py:1-4). In production every request except `/api/v1/health/live` must carry the edge's origin secret.

### 2.2 HTTP route patterns (189 groups: 188 patterns plus the admin site)

Auth column: **pre** = reachable without login; **member** = verified member session (`json_endpoint` default or `member_required`); **staff** = staff account, and under `/admin/` or `/api/v1/staff/` also a verified authenticator in production. Default column: what the default configuration does with the route.

#### operations/urls.py (2)

| Line | Route | Auth | Default |
|---|---|---|---|
| 3 | `/api/v1/health/live` | pre, edge check exempt | used (liveness) |
| 3 | `/api/v1/health/ready` | probe secret | used (readiness) |

#### accounts/urls.py (39)

| Line | Route | Auth | Default |
|---|---|---|---|
| 4 | `/api/v1/session` | pre | used |
| 4 | `/api/v1/auth/register` | pre | used |
| 4 | `/api/v1/auth/login` | pre | used |
| 5 | `/api/v1/auth/account-capacity` | pre | used (India-first, on in production) |
| 6 | `/api/v1/auth/<purpose>/request` | pre | used for verification and reset; `email-links` refused (feature off) |
| 6 | `/api/v1/auth/<purpose>/confirm` | pre | used for verification and reset |
| 7 | `/api/v1/auth/email-links/consume` | pre | refused (feature off, checked first) |
| 8 | `/api/v1/auth/google`, `/api/v1/auth/google/callback` | pre | refused (feature off, checked first) |
| 9 | `/api/v1/auth/phone-challenges`, `.../<uuid>/verify` | pre | stub that always refuses |
| 10-12 | `/api/v1/me/profile`, `preferences`, `consents`, `password`, `reauthenticate`, `devices`, `devices/<id>` | member | used |
| 13-15 | `/api/v1/me/privacy/requests`, `/<id>`, `/cancel`, `/download`, `/file` | member | used; `/file` is local-mode only |
| 15 | `/api/v1/contact` | pre | refused unless `SUPPORT_EMAIL` is set |
| 18 | `/api/v1/me/mfa/totp`, `/confirm`, `/verify`, `/recovery` | member, staff-only in code | used by staff |
| 22-27 | `/api/v1/me/guardian/policies`, `/authorizations`, `/<id>`, `/withdraw`, `/claim-capability`, `/claim` | member | used (India-first) |
| 28 | `/api/v1/staff/guardian/authorizations/<id>/review` | staff | used |
| 31-34 | `/api/v1/me/guardian/authorizations/<id>/privacy-requests` and 3 children | member | used; `/file` local-mode only |

#### library/urls.py (30)

| Line | Route | Auth | Default |
|---|---|---|---|
| 4-7 | `/api/v1/staff/draft-editions/<id>`, `draft-covers/<id>`, `books/imports`, `drafts/<id>/document` | staff | used |
| 8 | `/api/v1/home`, `/api/v1/catalog`, `/api/v1/search` | pre | used |
| 9 | `/api/v1/catalog/collections`, `/<id>` | pre | used |
| 10 | `/api/v1/catalog/works/<id>`, `/editions/<id>` | pre | used |
| 11 | `/api/v1/catalog/editions/<id>/units` | pre | used |
| 11 | `/api/v1/content/audio-previews/<id>` | pre | refused (audio off), after one lookup |
| 11 | `/api/v1/content/previews/<id>` | pre | used |
| 12 | `/api/v1/content/covers/<id>` and the rendition pattern | pre | used |
| 12 | `/api/v1/content/manifests/<id>` | member | used |
| 13 | `/api/v1/content/packages/grants` | member | used |
| 13 | `/api/v1/media/grants` | member | refused (audio and video off, checked first) |
| 14 | `/api/v1/content/local-assets/<id>` | member | local-mode only |
| 14 | `/api/v1/content/mappings/<id>` | member | answers `feature_disabled` (audio off) |
| 15 | `/api/v1/content/switch-position` | member | answers `feature_disabled` (audio off) |
| 15-20 | `/api/v1/staff/editions/<id>/review`, `/production-handoffs`, `/source-imports`, `/<action>`, `/api/v1/staff/assets/uploads`, `/assets/<id>`, `/local-upload`, `/complete` | staff | used; `local-upload` local-mode only |

#### reader/urls.py (18)

| Line | Route | Auth | Default |
|---|---|---|---|
| 3-7 | `/api/v1/me/progress`, `/<ed>/<fmt>`, `/me/completion/<ed>/<fmt>`, `/me/sync`, `/me/annotations`, `/<id>`, `/me/saved-items`, `/<ed>`, `/me/lists`, `/<id>`, `/<id>/items/<ed>`, `/<id>/order`, `/me/vault` | member | used |
| 9, 11 | `/api/v1/me/downloads`, `/<id>`, `/refresh`, `/renew`, `/pieces/<asset>` | member | refused (offline off, checked in the service) |

#### billing/urls.py (29)

| Line | Route | Auth | Default |
|---|---|---|---|
| 3-5 | `/api/v1/commerce/offers`, `/orders`, `/orders/<id>`, `/orders/<id>/verify`, `/me/entitlements`, `/commerce/refunds`, `/refunds/<id>` | member | reachable; checkout is off, so offers list empty and orders are refused |
| 5 | `/api/v1/staff/refunds/<id>/approve` | staff | used |
| 6 | `/api/v1/commerce/plans` | pre | stub that always refuses |
| 6 | `/api/v1/commerce/subscriptions`, `/mandates`, `/invoices` | member | reachable; nothing to list by default |
| 6 | `/api/v1/webhooks/razorpay` | pre, CSRF exempt | refused (Razorpay off, checked first) |
| 9-18 | staff mandate identity, refund reject, order reconcile; member subscription detail, cancel, verify, mandate revoke, invoice detail, download, file | member or staff | reachable; no data by default |
| 22-27 | credit notes list, detail, download, file; staff invoice issue and credit-note issue | member or staff | reachable; no data by default |

#### learning/urls.py (9)

| Line | Route | Auth | Default |
|---|---|---|---|
| 3 | `/api/v1/learning/tracks` | pre | used |
| 3-7 | `/api/v1/learning/tracks/<id>`, `/questions`, `/lessons/<id>`, `/complete`, `/quizzes/<id>`, `/attempts`, `/attempts/<id>`, `/submit` | member | used |

#### web/urls.py (61)

| Line | Route | Auth | Default |
|---|---|---|---|
| 7 | `/` | pre | used (redirect) |
| 8-10 | legacy pages `/privacy` and others, `/journal...`, `/book/<slug>`, `/reader/<slug>` | pre | used (apex cutover redirects and 410) |
| 11-13 | `/favicon.ico`, `/robots.txt`, `/sitemap.xml` | pre | used |
| 14 | `/maison-sw.js` | pre | **reachable, unused while offline is off: F101** |
| 15 | `/<locale>/offline/` | pre | used (linked from every status page) |
| 16 | `/podcast/<locale>.xml` | pre | used (owner decision D10, release live checks) |
| 17-19 | `/auth/verify/`, `/auth/reset/`, `/auth/sign-in/` | pre | used; `/auth/sign-in/` refused (email links off) |
| 20-27 | home, welcome, guardian guidance, independent account, explore, collection, search, title | pre | used (guardian and independent account are India-first) |
| 28-29 | reader start and unit | pre (preview) or member | used |
| 30 | `/<locale>/listen/<id>/preview/` | pre | refused (audio off, checked first) |
| 31, 33 | player | member | refused (audio off, checked first) |
| 32 | `/<locale>/watch/<id>/` | pre | renders a "video unavailable" page (video off) |
| 34-40 | sign-in, email sign-in (refused, feature off), sign-up, password reset and confirm, verify email, sign-out | pre (sign-out: member) | used |
| 41-44 | vault, personal list, downloads page, settings | member | used |
| 45-47 | privacy, terms, contact | pre | used |
| 48 | checkout | member | reachable; checkout off |
| 49-52 | pass, learn, track, lesson | pre | used |
| 53-55 | certificate issue, worksheet PDF (teacher), classroom | member | used |
| 56-57 | `/<locale>/staff/review/`, `.../cover/<side>.jpg` | staff | used by the owner: **F102** |
| 58-59 | certificate page (pre), withdraw (member) | pre / member | used |
| 60-63 | interview list and question, series detail and index | pre | used |
| 64-66 | clips, practice, gifts | pre | stub 410 page |
| 69 | `/<locale>/<state>/` | pre | used (status pages) |

#### config/urls.py: Django admin

| Line | Route | Auth | Default |
|---|---|---|---|
| 5 | `/admin/` (login and logout pre-authentication; all other pages staff and, in production, a verified authenticator) | pre for `/admin/login/` | used by staff: **F103** |

### 2.3 Bundled tools (operator-only, not network-reachable)

- 32 management commands: billing (founding_pass, institution_invoice), learning (classroom_report, classroom_teacher), library (attach_production_handoff, licensing_catalogue, qualify_r2_private, rebuild_search_index, seed_local_pilot, store_export, term_check, verify_media_asset), operations (attach_audiovisual_audio, cleanup_retention, configure_database_timeouts, export_audiovisual_source, export_database, funnel_report, intake_cover, intake_translation, intake_wikisource, post_approved, prepare_public_assets, publish_cleared_editions, publish_learning_track, publish_public_assets, qualify_email_transport, queue_intake_packets, resolve_support_case, revenue_report, review_report, run_maintenance).
- Module entry points: `python -m operations.scheduled_export` (deployment/export.render.yaml), `operations.validate_contract_sql`, `operations.backup_restore_local`, `operations.build_production_notebook`, `operations/qualification/*`.
- Operator skills and their Python tooling under `skills/` and `.agents/skills/` (277 and 49 Python files), CI workflows under `.github/`. None of these is served by the web process.

## 3. What a default install uses

Visitors: home, Explore and search (SSR and JSON), collections and series, title pages, the bounded reader preview, covers and cover renditions, Learn, tracks, lessons, interview questions, certificates, Pass, legal pages, the status pages and the offline shell they link, sitemap, robots, favicon, podcast feed, legacy redirects and the `/bn/` redirect.

Members: registration (India-first declarations in production), email verification, password sign-in (SSR and JSON), password reset, sign-out, profile, preferences, consents, password change, reauthentication, devices, privacy export and deletion, guardian authorisations (India-first), reading (manifest, package grants, progress, completion, sync, annotations, saved items, lists, Vault), learning progress and quizzes, certificates.

Staff: the Django admin (login at `/admin/login/`, model admin, password change), TOTP enrolment and verification, the staff JSON API under `/api/v1/staff/`, the Monday review page, staff draft previews.

Background: the maintenance runner (`run_maintenance`) for outbox jobs, email delivery, retention and cache purges; the scheduled export.

## 4. Candidates considered

| # | Item | Reachable by default | Used by default | Result |
|---|---|---|---|---|
| 1 | `GET /maison-sw.js` (web/views.py:1004-1038) | yes, pre-auth, 0-click | no: only client/shell.ts:43-50 registers it, and only when offline is on | **F101**, gate drafted; outcome unresolved |
| 2 | `/<locale>/offline/` (web/views.py:992-1001) | yes | yes: templates/web/status.html:2 links it | not a candidate |
| 3 | `/podcast/<locale>.xml` (web/podcast.py:57-103) while audio is off | yes | yes: owner decision D10 (docs/OWNER_TASKS.md:59) and release live checks request it with audio off (docs/evidence/release-20261125-revenue-phases-5-9.md:10, 16, 35, 60, 69) | not a candidate; a gate would be `waiting-` |
| 4 | `/<locale>/watch/<id>/` while video is off (web/views.py:862-909) | yes | linked only when video is on | not gated: with video off it runs only `edition_detail` and a template, the same code as the title page |
| 5 | `/api/v1/content/audio-previews/<id>` (library/audio_preview.py:77-81) | yes | no | not gated: one indexed lookup runs before the audio check in `_authority` (line 35); nothing else |
| 6 | Email sign-in request (`/api/v1/auth/email-links/request`, `/<locale>/email-sign-in/` POST) | yes | no | not gated: the view checks the feature first (accounts/services.py:151, web/views.py:429), but `MemberRateLimitMiddleware` parses the body and writes two rate buckets first (core/rate_limits.py:61-80); the parser and buckets are the ones every sign-in uses, so no extra code is exposed |
| 7 | Google sign-in start and callback (accounts/google.py:226-258) | yes | no | already gated: `_enabled()` is the first statement |
| 8 | Razorpay webhook and payment verification (billing/views.py:82-108) | yes | no | already gated: `qualified_mode()` runs first |
| 9 | Contact API (accounts/views.py:320-328) | yes | no unless `SUPPORT_EMAIL` | already gated in production: checked first |
| 10 | Phone challenges, `/commerce/plans`, clips, practice, gifts | yes | no | stubs that only refuse; nothing to gate |
| 11 | Local-mode routes (local assets, local upload, privacy and guardian privacy files, offline pieces) | refused in production | no | already gated by `settings.LOCAL`, checked first after login |
| 12 | Media grants, downloads, timing maps, switch position | member only | no | already refused by their feature checks; no extra code beyond shared authorisation |
| 13 | Order creation (billing/views.py:26-31) | member only | no (checkout off) | not gated: JSON-schema validation runs before the checkout check, but the same validator serves enabled endpoints |
| 14 | Subscriptions, mandates, invoices, credit notes | member only | no | not gated: with no rows by default they answer empty or 404 |
| 15 | Django admin login `/admin/login/` (config/urls.py:5) | yes | yes (staff sign-in route in tests and helpers) | not a candidate; **F103** flagged (no attempt limit) |
| 16 | Monday review page (web/views.py:663-702) | staff | yes (owner) | not a candidate; **F102** flagged (no MFA check) |
| 17 | allauth socialaccount and Google provider apps, `AccountMiddleware` | middleware runs on every request; no allauth route is mounted | Google off | not claimed: what the middleware does lives in allauth, which is not in the target |
| 18 | allauth `AuthenticationBackend` beside `ModelBackend` (config/settings.py:91-94) | every failed password check falls through to it | incidentally: it makes the case-sensitive admin login match other letter cases | not claimed: removing it changes admin sign-in, and what it accepts (for example stale `EmailAddress` rows) rests on allauth code not in the target |
| 19 | Public cache capture (operations/cache.py:26-167) | yes, on anonymous public GETs | yes: it emits the edge caching headers | not a candidate |
| 20 | robots.txt naming `/admin/` and `/en/staff/` (web/seo.py:201-217) | yes | yes (crawler exclusion) | not gated |
| 21 | `/api/v1/session` `features` block (accounts/services.py:275) | yes | yes (client feature switches) | not gated |
| 22 | Container started without `MAISON_ENV` (Dockerfile:25; config/settings.py:23-26, 38, 52) | not in the production default | n/a | open question; lead for stage 3 |
| 23 | `/api/v1/auth/account-capacity` (accounts/enrollment.py:52-94) | yes (India-first) | yes | not gated; observation: it checks the password with its own per-email bucket (accounts/enrollment.py:69), separate from sign-in's (accounts/services.py:244), so each email can take five guesses per 15 minutes on each route |

## 5. Findings and their records

| Id | Kind | Outcome | Evidence | Gate |
|---|---|---|---|---|
| F101 | reduction candidate | unresolved | findings/F101.md, findings/F101.json | gates/unresolved-F101-service-worker-offline-only.patch (counted nowhere) |
| F102 | flagged along the way | unresolved | findings/F102.md, findings/F102.json | none (flagged items get no patch) |
| F103 | flagged along the way | unresolved | findings/F103.md, findings/F103.json | none |

All three are unresolved because no independent check could be started: this stage agent's session offers no tool that launches the `claude-security:attack-surface-verifier` agent.

## 6. Measurements

"Core" is every tracked, non-test, non-migration Python file in the nine Django packages `accounts`, `billing`, `config`, `core`, `library`, `reader`, `learning`, `operations` and `web`: 24,485 lines by `wc -l` (test files are those named `test*.py` or `tests.py`). It leaves out `skills/`, `.agents/`, `production/`, `client/` (TypeScript) and `static/`.

| Measure | Confirmed (counted) | Unresolved, not counted |
|---|---|---|
| Candidates | 0 | 1 (F101) |
| LoC the gates would make unreachable | 0 (0% of core) | 33 lines, web/views.py:1006-1038 (0.13% of core) |
| Entry points the gates would close | 0 of 189 route groups | 1 of 189 (`GET /maison-sw.js`) |
| Per-request work removed | none | reading and SHA-256 hashing of the worker's asset list: 2,487,695 bytes in the checkout, plus the built bundles |

Axis movement (F101, unresolved): configuration gating, default-reachable to explicit opt-in (`MAISON_OFFLINE_TEXT_AUDIO=true`); with the feature off, pre-authentication 0-click first-request code becomes unreachable.

## 7. Regression suite

regression.patch adds `attack-surface-regression/README.md` and `attack-surface-regression/test_default_functionality.py` (19 test methods in 8 test classes). It has not been run. Coverage by functionality:

| Functionality | Checks |
|---|---|
| Default configuration | every optional feature flag is at its shipped default |
| Front end (visitor) | 18 public pages render; home and title show the seeded edition; the reader preview is bounded; the 404 page links the offline shell |
| Redirects | `/`, `/bn/...`, a legacy page, the 410 for a legacy book slug |
| Feeds and SEO | robots.txt, sitemap.xml, the English podcast feed, favicon |
| Public API and search | session, home, catalog, search, collections, edition detail and units, learning tracks, liveness, readiness, contact |
| Accounts | JSON registration, verification mail, verification, JSON sign-in, profile and preference edits, sign-out; password reset request and confirm; SSR sign-in, Vault, Settings, sign-out |
| Member content (API writes) | full reader text, manifest, package grant, progress write, annotation, saved item, list with an edition, Vault |
| Learning | track, lesson, interview list, interview question |
| Staff | admin login, admin index, Monday review page |
| Unconfigured providers | email links, Google, phone, plans, Razorpay webhook keep refusing |
| Offline opt-in | default pages do not register the worker; with offline on, pages ask for it and `/maison-sw.js` is served |

Not covered: production-only behaviour (edge origin check, territory gate, India-first enrolment and guardian flows, staff MFA), and the off-by-default features beyond their refusals.

## 8. Refused tool calls during this stage

- A Bash call that gave `sed` a script built from shell variables was refused by the plugin's hook; the same reading was then done with `head` and `tail`.
- A Bash call that included `awk` was refused by the plugin's hook; it was repeated without `awk`.
