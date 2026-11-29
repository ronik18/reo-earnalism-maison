# Stage 2 inventory: early reachability audit

Target: Earnalism Maison, /home/user/reo-earnalism-maison. Pin: 2a765823a394 (every claim below is relative to it). Nothing was built, installed or run; all evidence was read from the checkout with text tools.

## 1. Rule and method

- Reachability rule for the whole audit: every configuration-gated branch is takeable; the options a path needs are recorded, never used to prune. Option sets recorded below are each accepted by config/settings.py (checked against its `ImproperlyConfigured` guards, for example `MAISON_GOOGLE_OAUTH=true` needs `GOOGLE_CLIENT_ID`/`SECRET` at config/settings.py:368-369; `RAZORPAY_ENABLED=true` needs keys and a webhook secret at :419-423; `MAISON_PHONE_OTP`, `MAISON_RECURRING_BILLING`, `MAISON_INTERNATIONAL_CHECKOUT` are rejected in production at :385-386 but accepted with `MAISON_ENV=local|test`).
- Profiles: `MAISON_ENV` unset means `local` (config/settings.py:23-26: DEBUG on, no edge check, no staff MFA, no India-first gate). `MAISON_ENV=production` is the deployed profile and the boundary-maximizing one (staff MFA on, edge secret on).
- Counting unit for LoC: physical source lines of the project's own Python, measured per top-level function or class from its `def`/`class` line to the next top-level statement (blank and comment lines inside included, its own decorators not included). A function counts whole when any execution before the boundary enters it. Third-party code (Django 5.2.19, django-allauth 65.22.1, django-otp 1.7.5, Pillow 13.0.0, PyJWT 2.15.1, requests 2.34.2, jsonschema 4.26.0, boto3 1.44.4, psycopg 3.3.9; requirements.lock) is named, never counted, and was not read (it is not inside the target).
- Complexity: "decision tokens" = occurrences of the words `if elif for while except and or` in the counted lines (grep -o -w), an approximate McCabe count; approximate cyclomatic complexity = decision tokens + units. Allocation, free and pointer-arithmetic sites: n/a (Python). Nesting depth and length/count fields are given per format where one is parsed.
- Core: 24,468 lines = all non-test, non-migration Python in the nine Django packages (accounts, billing, config, core, learning, library, operations, reader, web), management commands included. Without the 32 management commands: 21,283 lines.
- Sensitivity properties (stage definition): S1 parses or decodes attacker input; S2 cryptography on attacker-supplied material; S3 allocation or indexing driven by attacker lengths or counts; S4 credential handling or the authentication decision; S5 persistent session or connection state mutation; S6 privilege operations, process creation or filesystem access influenced by input; S7 runs in the most privileged process (single gunicorn web process, Dockerfile:29, no privilege separation: applies to every item).

## 2. Entry points (re-verified from code; the stage-1 handoff list was used as leads only)

Listener: gunicorn `config.wsgi:application` on 0.0.0.0:8000, 2 workers x 2 threads (Dockerfile:29; config/wsgi.py:1-4). Dispatch: config/urls.py:4-13 (188 route patterns in seven urls.py files plus the Django admin site; 189 route groups). Error handlers: config/urls.py:15-17.

Pre-authentication dispatchable routes (80 = 29 JSON + 49 server-rendered + 2 admin):

| urls.py line | Routes | Gate before the body / configuration |
|---|---|---|
| accounts/urls.py:4 | `/api/v1/session` (GET; DELETE needs a session), `/api/v1/auth/register`, `/api/v1/auth/login` | none |
| accounts/urls.py:5 | `/api/v1/auth/account-capacity` | India-first (production) |
| accounts/urls.py:6 | `/api/v1/auth/<purpose>/request`, `/api/v1/auth/<purpose>/confirm` | purpose allow-list; email-links needs `MAISON_EMAIL_LINK=true` |
| accounts/urls.py:7 | `/api/v1/auth/email-links/consume` | `MAISON_EMAIL_LINK=true` |
| accounts/urls.py:8 | `/api/v1/auth/google`, `/api/v1/auth/google/callback` | `MAISON_GOOGLE_OAUTH=true` + client |
| accounts/urls.py:9 | `/api/v1/auth/phone-challenges`, `.../<uuid>/verify` | stub, always 409 |
| accounts/urls.py:15 | `/api/v1/contact` | `SUPPORT_EMAIL` (production) or local |
| library/urls.py:8-12 | `home`, `catalog`, `search`, `catalog/collections`, `catalog/collections/<id>`, `catalog/works/<id>`, `catalog/editions/<id>`, `catalog/editions/<id>/units`, `content/audio-previews/<id>` (`MAISON_AUDIO=true`), `content/previews/<id>`, `content/covers/<id>`, cover rendition | trusted territory |
| billing/urls.py:6 | `/api/v1/commerce/plans` (stub 409), `/api/v1/webhooks/razorpay` | webhook: `RAZORPAY_ENABLED=true`, HMAC, CSRF-exempt |
| learning/urls.py:3 | `/api/v1/learning/tracks` | none |
| operations/urls.py:3 | `/api/v1/health/live` (edge-exempt), `/api/v1/health/ready` | ready: probe secret |
| web/urls.py:7-19 | `/`, legacy pages, `/journal...`, `/book|reader/<slug>`, `/favicon.ico`, `/robots.txt`, `/sitemap.xml`, `/maison-sw.js`, `/<locale>/offline/`, `/podcast/<locale>.xml`, `/auth/verify/`, `/auth/reset/`, `/auth/sign-in/` | none |
| web/urls.py:20-30, 32 | home, welcome, guardian (India-first), independent-account (India-first), explore, collection, search, title, reader (2), listen preview (`MAISON_AUDIO=true`), watch | none |
| web/urls.py:34-39 | sign-in, email-sign-in (`MAISON_EMAIL_LINK=true`), sign-up, password-reset, password-reset confirm, verify-email | none |
| web/urls.py:45-47, 49-52 | privacy, terms, contact, pass, learn, track, lesson | none |
| web/urls.py:56-57 | staff review page and cover | reject at first lines for visitors |
| web/urls.py:58, 60-66, 69 | certificate, interview, question, series (2), clips, practice, gifts (410), `/<locale>/<state>/` | none |
| config/urls.py:5 | `/admin/login/`, `/admin/logout/` (every other admin URL redirects visitors to login; Django, recalled) | none |

Member routes (91): accounts/urls.py:10-15 (12, without contact), :18 (4, MFA endpoints), :22-27 (6), :31-34 (4); library/urls.py:12-15 (6: manifests, packages, media (`MAISON_AUDIO` or `MAISON_VIDEO`), local-assets (local only), mappings, switch); billing/urls.py (21); learning/urls.py:3-7 (8); reader/urls.py (18); web/urls.py:31, 33, 40-44, 48, 53-55, 59 (12).

Staff routes (19 plus the admin site): library/urls.py:4-7, 15 (review), 16-20 (12); billing/urls.py:5 (approve), 9-11, 26-27 (6); accounts/urls.py:28 (1). StaffMFAMiddleware protects these by prefix (`/api/v1/staff/`, `/admin/`).

Configuration-only listeners and routes: none open a second listener. Local-only bodies: `content/local-assets` (library/views.py:234), `staff/assets/<id>/local-upload` (:384), privacy and guardian file downloads (accounts/views.py:308).

Background inputs processed automatically: the scheduled `run_maintenance` every minute (deployment/maintenance.render.yaml:22-23) runs core/jobs.py:20-87 over outbox jobs, including jobs that pre-authentication requests create (`email_action`, `contact_support`, `payment_event_reconcile`); the daily export (deployment/export.render.yaml:14-15). 32 management commands are operator-run, not network-reachable.

Client or agent paths: the target is a server; every remote path is 0-click. The browser client (client/*.ts) and offline worker (static/maison/offline-worker.js) were not examined.

## 3. Authentication boundary locations (one per mechanism)

| Mechanism | Decision | Crossing recorded |
|---|---|---|
| M1 Password sign-in (API and SSR) | accounts/services.py:245 `authenticate` | accounts/services.py:249 `login`; accounts/signals.py:8 `bind_device` (accounts/services.py:222-240) |
| M2 Django admin sign-in | accounts/admin_forms.py:20 `super().clean()` (Django `authenticate`) | Django admin `login`; accounts/signals.py:8 |
| M3 Email sign-in link (`MAISON_EMAIL_LINK=true`) | accounts/services.py:177, 184 (token signature and hash) | accounts/services.py:171 `login` |
| M4 Google OIDC (`MAISON_GOOGLE_OAUTH=true`) | accounts/google.py:196 (RS256 verification), :199 (nonce) | allauth login; accounts/signals.py:8 |
| M5 Per-request session validation | Django session auth hash (accounts/models.py:45-46, includes `session_epoch`) and accounts/middleware.py:16 (device binding, expiry, epoch) | accounts/middleware.py:25 logout on failure, :27-28 operation authority |
| M6 Staff second factor (TOTP or recovery code) | accounts/mfa.py:51 (`verify_token`), :114 (recovery-code hash lookup) | accounts/mfa.py:88, 102, 118 `django_otp.login`; consulted at accounts/middleware.py:48 |
| M7 Member reauthentication (5-minute freshness) | accounts/views.py:159 `check_password`; Google reauth accounts/google.py:144 | accounts/views.py:161; accounts/google.py:146 |
| M8 Password confirmation without sign-in (independent account) | accounts/enrollment.py:70, 79 | none by design (logs the session out at :93) |
| M9 Email action capability tokens (verification, reset) | accounts/services.py:177, 184 | no sign-in; email verification rotates at :200 |
| M10 Peer authentication (not a user) | edge secret operations/middleware.py:162; readiness probe operations/views.py:24; Razorpay webhook billing/services.py:262; checkout callback billing/services.py:252 | per request |
| Phone OTP | stubs only (accounts/views.py:96-98) | none |

No mechanism is satisfiable without a secret. The staff MFA boundary is configuration-created: `STAFF_MFA_REQUIRED = not LOCAL` (config/settings.py:37); with `MAISON_ENV` unset or `test` it does not exist.

## 4. Implemented state machine (implicit; variables and write sites)

No state enum. State is spread over session keys, user fields and rows:

- Session (django_session): Django auth keys, written by `login` at accounts/services.py:171, 249, the Django admin view and allauth; cleared by accounts/services.py:262 and accounts/middleware.py:25. `device_id`, `session_epoch`, `reauthenticated_at`, `staff_last_seen`: accounts/services.py:237; refreshed at accounts/middleware.py:24 (staff idle), accounts/views.py:161, 179, accounts/google.py:146, accounts/admin_site.py:27. `otp_device_id`: accounts/mfa.py:88, 102, 118 (via django-otp). allauth OAuth state: accounts/google.py:248, consumed :216. Session key rotation: Django `login`, accounts/services.py:200.
- Cookies: device binding `__Host-earnalism_device` set at accounts/middleware.py:33-34 from accounts/services.py:239, deleted :35; CSRF token via `get_token` (accounts/services.py:274) and `rotate_token` (:200; accounts/google.py:146).
- User (auth_user): `is_verified` (accounts/services.py:167, 192; accounts/signals.py:24, 28; accounts/google.py:174), `session_epoch` (accounts/views.py:173; accounts/services.py:211; accounts/admin_site.py:23), `guardian_managed` (accounts/enrollment.py:87), `is_staff` (admin only).
- Device rows: created accounts/services.py:235; revoked :231, 213, 258; accounts/views.py:175, 203.
- Lifecycles: EmailActionToken (created :92-94, consumed :170, 197, 214); ReviewItem pending to approved/rejected (operations/review.py:206-208); GuardianAuthorization; Revision draft to ready to live; OutboxJob pending to claimed to done/blocked/dead/cancelled; PaymentEvent received to applied.

Dispatch structure: one Django URL resolver; JSON views wrapped by `json_endpoint` (core/api.py:93-111: method, then `auth`, then `verified`, then handler); server-rendered views by `require_GET`/`require_http_methods`, `domain_view` (web/views.py:97-114) and `member_required` (:127-133). Staff gating is a middleware prefix list plus in-handler permission checks.

Guards that consult state: core/api.py:100, 102; web/views.py:130; accounts/middleware.py:13-30 (device), :44-57 (staff MFA by prefix); accounts/views.py:34-38 and accounts/mfa.py:25-28 (freshness); accounts/google.py:65-79 (OAuth intent); library/services.py:126-129 (draft review with MFA); billing/subscriptions.py:166 (MFA); accounts/guardian.py:76-77, 136-150 (MFA); web/views.py:592-594, 672 and operations/review.py:196 (review permission, no MFA); operations/middleware.py:159-186 (edge, territory); core/rate_limits.py:86-105; learning/services.py:15-19 (free-access sign-in).

## 5. Required ordering per message type and comparison

| Message type | Required earliest state (source, label) | Implemented earliest state | Result |
|---|---|---|---|
| Member resources (`/api/v1/me/*`, reader, member billing and learning, member SSR pages) | signed in, device-bound, verified email (contracts/api-contracts.md:25; contracts/database-model.md:13; spec-verified) | same (core/api.py:100-103; accounts/middleware.py:13-30; web/views.py:127-133) | no gap found |
| Staff operations (admin, `/api/v1/staff/*`, publication and review transitions) | staff MFA verified (contracts/api-contracts.md:25; contracts/LLD.md:55; docs/FREE_ACCESS_ROLLOUT.md:7; spec-verified) | MFA enforced for the two prefixes and four in-handler checks; Monday review page and cover: password-only staff session | gap, missing state guard: F201 (unresolved) |
| Step-up to MFA-verified | session rotates on privilege change (contracts/database-model.md:13; spec-verified) | session key, CSRF token and device binding unchanged (accounts/mfa.py:88, 102, 118) | bookkeeping defect: F203 (unresolved) |
| MFA enrol, confirm, recovery | fresh password confirmation within 5 minutes (code-reconstructed: accounts/mfa.py:25-28 message, contracts/LLD.md:55) | same (accounts/mfa.py:63, 75, 108) | no gap |
| Learning lesson body, interview model answer and rubric | member (contracts/screen-contract-matrix.csv:17-19, S16-S18; contracts/openapi.yaml:7798, 7896, 8121; spec-verified) | API: member; server-rendered pages: none when free access is off | gap, unintended-early on authentication: F202 (unresolved) |
| Email action consume | valid, unexpired, single-use token; reset revokes sessions and tokens (contracts/LLD.md:51; spec-verified) | accounts/services.py:176-218 | no gap |
| Google callback | state, then code exchange, then ID token with nonce (RFC 6749 section 10.12 and OIDC Core 3.1.3.7, spec-recalled; accounts/google.py:208-223 code-reconstructed) | state lock and one-use marker before allauth's exchange (exchange order inside allauth recalled) | no gap found |
| Razorpay webhook | signature before parse and apply (billing/services.py:256-257 docstring, code-reconstructed) | billing/views.py:88-91 | no gap |
| Checkout callback | signature before reconcile (billing/services.py:248 docstring, code-reconstructed) | billing/views.py:106-107 | no gap |
| Refund approve/reject, order reconcile, privacy requests, guardian withdraw | fresh authentication (contracts/api-contracts.md:93; spec-verified) | require_fresh at billing/views.py:70, 114, 122; accounts/views.py:242, 260, 281, 307; accounts/guardian_views.py:29, 38 | no gap |
| Registration, reset and verification requests | pre-authentication, generic answer (contracts/LLD.md:51; spec-verified) | accounts/services.py:100-157 | intended |
| Readiness probe | probe secret before database (contracts/api-contracts.md:121; spec-verified) | operations/views.py:23-25 | no gap |
| Edge secret and territory | before session, authentication and body collection (operations/middleware.py:176-177 comment, code-reconstructed; contracts/LLD.md:31 order) | OriginMiddleware is 4th; RequestContext, Security and the `/bn/` redirect (web/middleware.py:5-15) run first | no gap claimed (the redirect is not among the LLD's named steps) |
| Public catalog, previews, covers, certificates, feeds | none (screen matrix S03, S07, S08; spec-verified) | none | unconstrained |
| Rate-limit body parse vs CSRF | unconstrained in the target's text (Django runs CSRF in `process_view`, after middleware `__call__`, recalled) | rate limiter parses and writes buckets first | no requirement, no gap |

Gaps by shape: missing state guard 1 (F201); parse before state check 0; out-of-order or repeated transitions 0 (checked: OAuth state one-use marker accounts/google.py:219-220; webhook event id plus body hash billing/webhooks.py:14-16; review decisions only on `pending` operations/review.py:200; MFA confirm only on unconfirmed devices accounts/mfa.py:80, enrol refused when confirmed :67).

## 6. Ranked audit inventory

Ranking: exposure tier first (tier 1: pre-authentication and 0-click; tier 2: 0-click, after the password, before the staff MFA transition), then sensitivity-property count, then counted lines. "Units" are functions or classes. Totals overlap where items share helpers.

| Rank | Item | Tier | Boundaries early against | Configuration | Sensitivity | Units / lines / decision tokens | Intent |
|---|---|---|---|---|---|---|---|
| E01 | Google OIDC start and callback | 1 | auth, interaction | `MAISON_GOOGLE_OAUTH=true` + client id/secret | S1 S2 S3 S4 S5 S7 (6) | 14 / 240 / 118 | intended |
| E02 | Razorpay webhook | 1 | auth, interaction | `RAZORPAY_ENABLED=true` + keys + secret | S1 S2 S3 S4 S5 S7 (6) | 7 / 72 / 33 | intended |
| E03 | Registration | 1 | auth, interaction | none | S1 S2 S4 S5 S7 (5) | 22 / 228 / 74 | intended |
| E04 | Email action consumption | 1 | auth, interaction | magic sign-in: `MAISON_EMAIL_LINK=true` | S1 S2 S4 S5 S7 (5) | 16 / 187 / 51 | intended |
| E05 | Password sign-in (API and SSR) | 1 | auth, interaction | none | S1 S2 S4 S5 S7 (5) | 15 / 178 / 32 | intended |
| E06 | Independent-account password declaration | 1 | auth, interaction | `MAISON_ENV=production` | S1 S2 S4 S5 S7 (5) | 7 / 115 / 30 | intended |
| E07 | Django admin sign-in | 1 | auth, interaction | none | S1 S2 S4 S5 S7 (5) | 7 / 88 / 21 | intended; F204 flagged |
| E08 | Public catalog, search, collections, title pages | 1 | auth, interaction | none | S1 S2 S3 S7 (4) | 69 / 942 / 410 | intended |
| E09 | Public covers and Pillow renditions | 1 | auth, interaction | none | S1 S5 S6 S7 (4) | 25 / 318 / 139 | intended |
| E10 | Public-auth rate limiter | 1 | auth, interaction | none | S1 S3 S5 S7 (4) | 11 / 132 / 53 | intended |
| E11 | Audio preview delivery | 1 | auth, interaction | `MAISON_AUDIO=true` | S1 S3 S6 S7 (4) | 7 / 126 / 73 | intended |
| E12 | Email action requests | 1 | auth, interaction | email-links: `MAISON_EMAIL_LINK=true` | S1 S2 S5 S7 (4) | 12 / 121 / 36 | intended |
| E13 | Session validation and device binding | 1 | auth, interaction | none (staff part: production) | S1 S4 S5 S7 (4) | 7 / 95 / 34 | intended |
| E14 | SEO, feeds, legal, service worker, offline shell, error pages, shared page rendering | 1 | auth, interaction | none | S1 S6 S7 (3) | 57 / 779 / 311 | intended |
| E15 | Request and response middleware chain, public cache ledger | 1 | auth, interaction | ledger: production base URL | S1 S5 S7 (3) | 21 / 429 / 251 | intended |
| E16 | Outbox worker on pre-auth-created jobs (second order) | 1 | auth, interaction | scheduled job | S1 S5 S7 (3) | 6 / 154 / 76 | intended |
| E17 | Contact form | 1 | auth, interaction | `SUPPORT_EMAIL` set or local | S1 S5 S7 (3) | 5 / 83 / 34 | intended |
| E18 | Edge origin secret and territory gate | 1 | auth, interaction | `MAISON_ENV=production` | S1 S4 S7 (3) | 1 / 32 / 14 | intended |
| E19 | Health probes | 1 | auth, interaction | none | S1 S4 S7 (3) | 3 / 22 / 3 | intended |
| E20 | Reader preview cut (paywall boundary) | 1 | auth, interaction | none | S1 S7 (2) | 16 / 258 / 111 | intended |
| E21 | Public learning outlines | 1 | auth, interaction | none | S1 S7 (2) | 19 / 217 / 118 | intended |
| E22 | Server-rendered learning content for visitors | 1 | auth, interaction | `MAISON_FREE_ACCESS` unset or false | S1 S7 (2), plus a content-authorization decision | 13 / 119 / 52 | unintended-early: F202 (unresolved) |
| E23 | Session bootstrap | 1 | auth, interaction | none | S5 S7 (2) | 2 / 19 / 6 | intended |
| E24 | Public certificate page | 1 | auth, interaction | none | S1 S7 (2) | 2 / 17 / 3 | intended |
| E25 | Staff MFA verification endpoints | 2 | protocol state (MFA), interaction | `MAISON_ENV=production` | S1 S2 S4 S5 S7 (5) | 15 / 126 / 36 | intended |
| E26 | Monday review page and cover route | 2 | protocol state (MFA), interaction | `MAISON_ENV=production` | S1 S5 S6 S7 (4) | 23 / 402 / 256 | unintended-early: F201 (unresolved) |

Audit-attention list (intended-early items, cannot be moved, in rank order): E01-E21, E23, E24, E25.

### Item traces and per-item measures

E01 Google OIDC. Entry accounts/urls.py:8. accounts/views.py:363-378 -> accounts/google.py:226-248 `start` (`_enabled` :54-62; parameter allow-list :229-230; `request.session.create()` for a visitor :232; nonce; adult declaration :234-242; `_bound_intent` :65-79; allauth redirect with PKCE :246-248) and :251-258 `callback` (parameter bounds :253-254) -> `MaisonGoogleCallback._get_state` :208-223 (session row lock, allauth state pop, one-use marker in RateLimitBucket :219-220) -> allauth code exchange through `BoundedGoogleSession` :85-115 (URL allow-list :88, 131,072-byte cap :95, :108, deadline) -> `_decode_id_token` :193-204 (alg pre-check via unverified header, signature, azp/aud, nonce, email_verified, exp, sub) -> `pre_social_login` :133-164 -> `save_user` :165-181 -> allauth login -> accounts/signals.py:8. Formats: query (state <= 512, code <= 4,096 chars), provider JSON <= 128 KiB, JWT (3 parts). State written before identity: django_session row, RateLimitBucket marker; on sign-up auth_user, SocialAccount, EmailAddress, Preferences, Consent, AuditEvent. Third-party closure: allauth OAuth2 views and client, requests, PyJWT.

E02 Razorpay webhook. Entry billing/urls.py:6. billing/views.py:82-96: `qualified_mode` (billing/checkout.py:13-14 -> billing/razorpay.py:176-183), raw body (<= 1 MiB, config/settings.py:215, 218) -> billing/services.py:256-263 HMAC-SHA256 with up to 2 secrets -> `json.loads` -> event id header <= 128 -> billing/webhooks.py:11-35 (`PaymentEvent` get_or_create and lock, body hash match, fields `event`, `payload.payment.entity.{id,order_id}`, `payload.token.entity.{id,customer_id}`: nesting depth 4, 5 fields, `provider_id` regex) -> OutboxJob. CSRF-exempt (billing/views.py:82).

E03 Registration. Entry accounts/urls.py:4, web/urls.py:36. accounts/views.py:50-55 (JSON, 10 allowed fields, depth 1) -> accounts/password_consent.py:118-122 -> accounts/services.py:100-129 (`adult_declaration` accounts/enrollment.py:26-35; `_email`; `_password` with Django's four validators; `check_rate` 3/3600 per email plus 3/3600 per IP in the middleware; existing-user checks; `create_user` accounts/models.py:13-26 with password hashing; `ensure_email_address` accounts/email_identity.py:5-12; Preferences, Consent; `_create_action` :89-97; audit; consent receipt; `record_adult`; attribution accounts/attribution.py:164-186 with `parse_qs` max 20 fields). SSR: web/views.py:359-387 refuses adult-only territories before reading the body (:366-368). Persistent state written before identity: 9 tables (auth_user, account_emailaddress, Preferences, Consent, EmailActionToken, OutboxJob, AuditEvent, SignupAttribution, RateLimitBucket).

E04 Email action consumption. Entries accounts/urls.py:6-7; web/urls.py:17-19, 38-39. accounts/views.py:83-93 -> accounts/services.py:176-186 (`Signer.unsign`, UUID, user row lock, token row lock, expiry, consumed, active, email match, hash compare) -> :189-204 verification (guardian binding accounts/guardian.py:373-389, `cycle_key`, `rotate_token`) | :207-218 reset (password, epoch, session and device revocation, tokens, licences) | :160-173 magic sign-in (`login`). SSR twins web/views.py:440-495 (`verify_landing`, `reset_landing`, `email_link_landing` accept POST with the token in the query string). State written: 8 tables.

E05 Password sign-in. Entries accounts/urls.py:4, web/urls.py:34. accounts/views.py:67-72 (4 fields) -> accounts/services.py:243-251 (`check_rate` login 5/900 per email, plus the middleware's identity and IP buckets) -> `authenticate` (ModelBackend, then allauth backend) -> verified-email check :247 -> `login` -> accounts/signals.py:7-13 -> `bind_device` :222-240 (core/services.py:21-43 `locked_actor`; Session lookup; Device revoke and create; licences; session keys; expiry 8 h staff / 14 days) -> consent receipt -> `session_data` :265-275. SSR web/views.py:320-356.

E06 Independent-account declaration. Entries accounts/urls.py:5, web/urls.py:23. accounts/views.py:58-64 -> accounts/enrollment.py:52-94 (`check_rate` 5/900; `authenticate` :70; household row locks :76-78; `check_password` :79; guardian withdrawals :81-90; `_revoke_child_sessions` accounts/guardian.py:481-491; consent; logout of the same user :93).

E07 Django admin sign-in. Entry config/urls.py:5. accounts/middleware.py:51 exempts `/admin/login/` from the MFA redirect; core/rate_limits.py:86-88 finds no policy; Django admin login view -> accounts/admin_forms.py:15-22 -> Django `authenticate` -> staff-only login (Django `AdminAuthenticationForm`, recalled) -> accounts/signals.py:7-13 (device binding, consent receipt). No attempt counting anywhere in the target's code (F204).

E08 Public catalog. Entries library/urls.py:8-11; web/urls.py:20, 24-27, 32, 62-63. library/views.py:18-131 (`context` :18-26 trusted territory; `page` :28-42 with `signing.loads` of the attacker-supplied cursor, max age 3,600 s, `limit` 1-100) -> library/catalog_query.py:26-192 (`_numeric_filters` :49-63; `catalog_queryset`; `catalog_page` :170-185 -> core/pagination.py:10-79 signed keyset cursor <= 1,024 chars) -> library/search.py:57-113 (normalize, <= 120 chars, <= 16 aliases, full-text and trigram queries) -> library/services.py catalog and edition helpers (rights per territory `current_right` :79-96, `available_formats`, `public_ttl`, reviewer branch `can_review_draft` :126-129) -> library/collections.py:11-93 -> SSR web/views.py:155-248, 783-797, 822-909. 16 route patterns; 14 catalog query parameters.

E09 Public covers. Entry library/urls.py:12. library/views.py:169-210 (`_public_cover`: no query string, trusted territory, ready cover asset, live revision) -> library/services.py:672-677 -> library/storage.py:145-148 `read_verified` -> :94-123 `verify_private` (R2 GET or local read; size and SHA-256 check) -> library/cover_renditions.py:191-217 (process-wide 32 MiB memo shared by all requests) -> :171-188 `_derive` (Pillow decode of the stored, verified original; resize; JPEG encode) -> operations/middleware.py:23-60 and operations/cache.py:173-224 ledger. The decoded bytes are staff-uploaded and hash-verified, not attacker-supplied.

E10 Public-auth rate limiter. core/rate_limits.py:83-111: `_policy` :46-49 over contract rules :14-25 and the five form aliases :28-32 -> `_public_auth_limit` :61-80: trusted IP :52-58 -> IP bucket via accounts/services.py:61-72 -> body parse core/api.py:30-47 (JSON <= 256 KiB) or `request.POST` -> normalized email -> identity bucket. Applies to contract operations `/auth/register` (registration), `/auth/login` and `/auth/account-capacity` (authentication), `/auth/{email-verifications,password-resets,email-links}/request` (email_action). Runs before Django's CSRF view check (recalled) and before the views' feature checks, so with the default `MAISON_EMAIL_LINK=false` it still parses and counts `/api/v1/auth/email-links/request` and `/en/email-sign-in/` POSTs (accounts/services.py:151 and web/views.py:429 refuse afterwards): reachable by default and unused by default functionality, a candidate for gating in a future stage-1 run. State: up to 2 RateLimitBucket rows per request.

E11 Audio preview. Entries library/urls.py:11, web/urls.py:30. library/views.py:163-167 -> library/audio_preview.py:77-105 (`Asset` lookup :79 runs before the feature check at :35) -> `_authority` :33-63 (feature, live, policy, `prepared_clip` :20-30 evidence checks, rights in every territory, `publication_clearance_matches`) -> R2 presigned URL (library/storage.py:66-75) or local `Range` parse :90-99 (regex <= 10 digits each).

E12 Email action requests. Entries accounts/urls.py:6, web/urls.py:35, 37. accounts/views.py:75-80 (3 fields) -> accounts/services.py:132-157 (`check_rate` 3/900 per email; user row lock; `_create_action` :89-97: previous tokens consumed, new token, OutboxJob) -> E16 sends mail to the address. 0-click delivery to a third-party mailbox, rate-limited.

E13 Session validation. Django session and authentication middleware (third-party; session auth hash includes `session_epoch`, accounts/models.py:45-46) -> accounts/middleware.py:13-30 (Device by session `device_id`, expiry, epoch, HMAC of the device cookie :16; guardian-managed availability accounts/guardian.py:470-480; staff 30-minute idle :20-24; logout :25; `last_seen_at` update :29-30) -> :41-57 staff MFA flag and prefix gate (accounts/mfa.py:36-41).

E14 SEO and shared rendering. web/urls.py:7-16, 20-22, 45-47, 49, 64-66, 69; config/urls.py:15-17. web/views.py:44-89 (`context`, `page` with web/seo.py:110-158 `page_meta`), web/i18n.py:368-542, web/templatetags/maison.py:9-83, web/seo.py:159-218 (favicon, sitemap scans live editions, robots), web/podcast.py:83-129 (scans every live edition, XML build), web/legal.py:33-86, web/legacy_redirects.py:16-26, web/views.py:1004-1038 (service worker reads and hashes the static tree per request; stage 1's F101), :992-1001, :923-945, :1041-1060.

E15 Middleware chain. config/settings.py:65-81. operations/middleware.py:123-145 (request id parse :128-130; response finalization :136-144: `cache_headers` :63-92 -> operations/cache.py:142-167 `finalize_public_response` -> `_dependencies` :75-139 parses the response JSON <= 1 MiB and queries rights; PublicCacheReference create or update :157-164; CSP :95-120; security event log operations/security_events.py:11-37) ; web/middleware.py:5-15 (`/bn/` redirect, reflects path and query into a relative Location, runs before the edge check; no flaw claimed); operations/middleware.py:148-153 -> operations/cache.py:26-58 (`_candidate` with operations/providers.py:38-68). State: one ledger row per distinct anonymous public URL carrying `territory` (any extra query parameters create new rows, bounded by TTL and cleanup operations/cache.py:262-265).

E16 Outbox worker. deployment/maintenance.render.yaml:22-23 -> core/jobs.py:20-87 -> accounts/services.py:318-337 -> accounts/email_delivery.py:43-56 (`deliver_action`: rebuilds the token, link to /auth/...) and :12-40 (`submit_message`, SMTP); contact jobs mail the visitor's text to `SUPPORT_EMAIL` (:331-336); billing/checkout.py:112-126 for webhook events.

E17 Contact form. accounts/urls.py:15 -> accounts/views.py:320-328 (support configured check :322; 5 fields; `check_rate('contact', <submitted email>, 5, 3600)` :325; validation; OutboxJob with the visitor's text <= 5,000 chars) -> E16.

E18 Edge and territory gate. operations/middleware.py:156-187 (health/live exemption :159; `X-Maison-Origin` <= 512 compared in constant time with `ORIGIN_SHARED_SECRET` :160-165; `X-Maison-Country` and `CF-Connecting-IP` :168-171; territory gate :172-186 before session and body).

E19 Health probes. operations/urls.py:3 -> operations/views.py:17-34 (`X-Health-Probe` compared in constant time; `SELECT 1`; migration graph load). Every later middleware, including session and rate-limit code, runs for `/api/v1/health/live` too.

E20 Reader preview cut. web/urls.py:28-29, library/urls.py:11 -> web/views.py:253-291 -> library/services.py:572-583 -> :557-562 -> :479-539 `preview_cut` over :551-554 (64-paragraph pages; reads up to 6,000 words) -> :565-569; library/views.py:134-160 (`descriptor` library/audio_preview.py:66-74). Limits: 1,500 words, 10 units, 100 blocks per unit.

E21 Public learning outlines. learning/urls.py:3; web/urls.py:50-51, 60 -> learning/views.py:8-12; learning/services.py:11-73, 88-100; web/views.py:572-589, 774-780; learning/classroom.py:21-25.

E22 Server-rendered learning content for visitors: see findings/F202.md (trace, sources, measures).

E23 Session bootstrap. accounts/urls.py:4 -> accounts/views.py:41-47 -> accounts/services.py:265-275 (CSRF cookie via `get_token`).

E24 Public certificate. web/urls.py:58 -> web/views.py:744-752 -> learning/services.py:134-140 (display name, track, date; owner compared to the session user).

E25 Staff MFA endpoints. accounts/urls.py:18 -> accounts/views.py:331-353 -> accounts/mfa.py:15-119 (staff check, freshness for enrol/confirm/recovery, six-digit check, `check_rate` 10/600 or 5/600 or 5/3600, row locks, django-otp `verify_is_allowed`/`verify_token`, recovery-code HMAC lookup :114, crossing :88, 102, 118). State: TOTPDevice, MFARecoveryCode, AuditEvent, RateLimitBucket, session `otp_device_id`.

E26 Monday review page and cover route: see findings/F201.md.

## 7. Measurements

- Entry points inventoried: 1 listener; 189 route groups (188 patterns plus the admin site); 80 dispatchable before authentication (29 JSON, 49 server-rendered, 2 admin); 91 member; 19 staff plus the admin site; 1 scheduled worker that processes pre-authentication input.
- LoC reachable before authentication (any accepted configuration): 4,391 lines in 336 units across 48 files = 17.9% of core (20.6% of the 21,283 lines without management commands). Decision tokens: 1,814.
- LoC reachable before authentication, production profile with every optional feature at its default (Google, Razorpay, audio, email links off; `SUPPORT_EMAIL` unset): about 4,029 lines = 16.5% of core (function-granular: 194 Google, 40 Razorpay, 64 audio, 54 email-link and 10 contact lines removed; the first lines of a gated function that do run are not counted).
- LoC reachable before the staff MFA transition (code that needs staff status), production profile: 528 lines = 2.2% of core: 126 lines of MFA verification (intended) and 402 lines of the Monday review path including bundle verification (F201, unresolved). Every member path is also reachable by a password-only staff session, as for any member. With `MAISON_ENV` unset or `test` the MFA boundary does not exist (configuration-created); all staff code then runs after the password alone (not measured).
- Interaction boundary: every remote path is 0-click (server); 26 of 26 items are 0-click.
- Items per boundary: before authentication 24 (E01-E24); before the staff MFA transition 2 (E25, E26); 0-click 26.
- Items per intent class: intended-early 24; unknown 0; unintended-early confirmed 0 (2 recorded as unresolved, excluded from counts: E22/F202, E26/F201).
- State-ordering findings by shape (confirmed): missing guard 0, parse before check 0, out-of-order or repeated 0. Recorded but unresolved: 1 missing guard (F201).
- Unintended-early and bookkeeping findings by boundary (confirmed): 0. Recorded but unresolved: authentication 1 (F202); protocol state (MFA) 1 missing guard (F201) and 1 bookkeeping (F203). Flagged along the way, unresolved: 1 (F204).
- The reachability totals above include the code of F201 and F202 (159 and 119 lines of their own functions), because reachability is traced either way; only their classification as unintended is unresolved.

## 8. Unproven items (excluded from every claim and count)

- U1 allauth `AccountMiddleware` (config/settings.py:74) runs on every request before authentication; its code is outside the target, so its trace was not completed.
- U2 Django admin URLs other than login and logout (redirect of visitors to the login page) and Django's admin login view internals: outside the target; only the project's form and signal were traced.
- U3 allauth's internal OAuth callback order (state pop before code exchange): recalled, not read; E01 is inventoried on the project's part of the trace only.

## 9. Security enforcement points recorded (seed for stage 3)

| Point | Location | What it enforces |
|---|---|---|
| Profile switch | config/settings.py:23-38 | `MAISON_ENV` unset = local: DEBUG on, no staff MFA, no edge check, India-first off |
| Edge secret | operations/middleware.py:159-165 | all paths except `/api/v1/health/live`; production only |
| Territory gate | operations/middleware.py:172-186 | India-first on; exempt health and `/(en|bn)/(privacy|terms|contact)/` |
| `/bn/` redirect before the edge check | web/middleware.py:5-15 | runs for every `/bn/` path, unauthenticated |
| Session and device binding | accounts/middleware.py:13-30 | device, expiry, epoch, cookie HMAC, staff idle 30 min |
| Staff MFA by prefix | accounts/middleware.py:44-57 | `/api/v1/staff/`, `/admin/` (except login, logout); `STAFF_MFA_REQUIRED` |
| In-handler staff MFA | library/services.py:129; billing/subscriptions.py:166; accounts/guardian.py:77, 147 | drafts, mandate identities, guardian review |
| Review permission without MFA | web/views.py:593, 672; operations/review.py:196 | Monday review |
| JSON auth and verified email | core/api.py:100, 102 | every `json_endpoint` without `auth=False` |
| Server-rendered member guard | web/views.py:127-133 | `member_required` views only |
| Freshness (5 min) | accounts/views.py:34-38; accounts/mfa.py:25-28 | privacy, refunds, reconcile, guardian, MFA changes |
| Rate limits (middleware) | core/rate_limits.py:10-11, 83-111 | member policies when signed in; `authentication`, `registration`, `email_action` for `/auth/` contract paths and five form aliases. Contract policies `public_read`, `search`, `contact`, `phone_challenge`, `health`, `provider_webhook` are not applied by this middleware; `/admin/login/` is not covered (F204) |
| Rate limits (in code) | accounts/services.py:103, 134, 143, 153, 244; accounts/enrollment.py:69; accounts/views.py:155, 325; accounts/mfa.py:63, 75, 94, 108 | per purpose; contact keyed by the submitted email, 5/3600 (contract `contact`: 3/3600, IP plus identifier) |
| Free-access learning gate | learning/services.py:15-19 | sign-in for learning only when `MAISON_FREE_ACCESS=true` |
| Free-purchase guard | billing/checkout.py:17-19 | no purchases when free access is on |
| Webhook and callback signatures | billing/services.py:247-263 | HMAC before parse and before reconcile |
| Readiness probe | operations/views.py:23-25 | header secret |
| OAuth intent binding | accounts/google.py:65-79, 208-223 | same browser session, one-use state, reauth freshness for linking |
| Feature flags | config/settings.py:349-386 | provider features rejected in production at :385-386 |
| Body limits | config/settings.py:215-218; core/api.py:31-32 | 1 MiB upload memory, 256 KiB JSON, 1 MiB webhook |
| Draft review | library/services.py:126-129 | staff, perm, verified, MFA when required |
| Public cache ledger | operations/cache.py:26-49, 142-167 | anonymous GET only, exact URL, territory match |
