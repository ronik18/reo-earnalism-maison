# Maison API performance benchmark and optimisation report

Date: 2026-12-09. Scope: HTTP API of `/home/user/reo-earnalism-maison` (Django 5.2.19, Python 3.13, PostgreSQL). Read-only review: no application file was changed; nothing was sent to production, Render, Neon, Razorpay or Paddle (one allowed header probe of the production site, section 8).

## 0. Read this first: what the numbers are

* Every number below was **measured locally on synthetic test data, not production**. Local PostgreSQL 16.15 on loopback, 4 vCPU box, DB round trip about 0.1 ms. Production is Render Singapore + Neon (PostgreSQL 18 baseline per AGENTS.md owner amendment of 18 Nov), where each query costs a network round trip (not measured here). **Query count is therefore the portable metric; milliseconds are not.**
* Data set: 152 live editions (150 generated + the 2 local pilot editions), 4 units x 15 paragraphs each, 1 reader format, one member with 25 saved items and 3 lists, 8 published collections of 30 items, 1 order. This is a tiny catalogue: plans that are cheap here (sequential scans) will not stay cheap at thousands of editions. I did not run a scale test; scale claims are labelled extrapolation.
* Latency: Django test `Client` (in-process, no network, no TLS, no gzip), `DEBUG=False`, 40 timed iterations after 3 warm-ups, p50/p95 of wall time per request. Query counts, per-query times and writes come from one extra request under `CaptureQueriesContext` (Django records query time to 1 ms resolution, so "db ms" below 1 ms shows as 0).
* The rate limiter policies were raised to 10^9 inside the benchmark process only (the contract limits would otherwise return 429 after 30 to 180 requests/minute); the limiter's DB work is still executed. Public-cache admission was exercised by setting `PUBLIC_BASE_URL=https://testserver` in the benchmark process and using a cookie-less client.
* Throughput: a real local gunicorn on `127.0.0.1:8099` with the Dockerfile settings (2 workers, gthread, 2 threads; `Dockerfile` CMD line, last line) and a python threaded client sharing the same 4 CPUs. Rate limits were left on; the client rotated through 120 loopback source IPs (anon) or 40 member sessions so most requests got 200 (status mix is reported).
* Not measured at all (and why): success paths of Razorpay verify, Paddle/Xendit verify and webhooks (no provider credentials, no paid calls; could not build a valid Paddle order fixture under the DB check constraints `maison_order_paddle_txn`, `maison_offer_kind_provider`), R2 / presigned URLs / audio / video / media grants (not enabled locally), staff and import endpoints (`/staff/*`), privacy exports and downloads, MFA/TOTP, Google OAuth, guardian routes (all return 410 by design, `accounts/urls.py:23-37`), SSR pages under `web/` (HTML, outside the API scope), and anything on real Neon or Cloudflare. They are listed in the inventory with "not measured".

## 1. Summary: top findings

| # | Finding | Evidence (local) | Fix effort | Gain |
|---|---|---|---|---|
| 1 | `GET /home` runs one catalog query chain per shelf: 43 queries, p50 130 ms (every other API GET is 3 to 25 ms). Under gunicorn (4 concurrent) it served 21 rps at p50 202 ms | section 3.1 | small (batch the shelves) | 43 -> about 10 queries |
| 2 | The DB-backed rate limiter adds 3 queries and 1 write to **every** rate-limited request (BEGIN, SELECT, UPDATE, SELECT, COMMIT) | 3 of 9 queries on a minimal member GET | small (one `INSERT .. ON CONFLICT .. RETURNING`) | -2 round trips/request, no hot-row read-modify-write |
| 3 | Public-cache ledger: each origin hit on an admitted public GET takes `FOR SHARE` on the generation row, re-queries revisions/rights, then `SELECT .. FOR UPDATE` + `UPDATE` on `maison_public_cache_reference` even when nothing changed; a 304 revalidation still computes the full body | catalog p1: 16 queries, 4 writes vs 8 queries without | small to medium | -4 queries and a write per origin hit |
| 4 | Checkout poll `GET /commerce/orders/<id>`: 14 queries, includes a second `auth_user` read (lazy `row.user`) and 4 payment/refund/entitlement queries; ETag is emitted but never honoured | section 4 | small | 14 -> about 8 |
| 5 | `POST /commerce/orders/<id>/verify` for Razorpay calls Razorpay synchronously inside the request (8 s deadline) while a gunicorn thread is held; only 4 threads per instance (2 workers x 2 threads). Paddle/Xendit already queue it | `billing/views.py:146-150`, `billing/checkout.py:173-182`, `billing/provider_http.py:15-16` | medium (needs owner view: it changes the approved verify flow) | protects thread capacity |
| 6 | Catalog/search/collection queries scan `maison_edition_revision` sequentially (no index on `state`; filter on JSON `access_policy`) then probe editions 152 times; 4 to 9 ms at 152 rows, grows linearly with revisions (extrapolation) | EXPLAIN in section 3.2 | small (partial index, verify at scale) | removes O(revisions) scan |
| 7 | No response compression at origin (no GZip middleware, none in `config/settings.py:68-85`); JSON compresses 4 to 8 times (catalog 11 KB -> 2.3 KB, home 27 KB -> 3.6 KB). Only effective if Cloudflare compresses; not verified on the real 200 response | measured gzip sizes | trivial (edge setting) / small | bandwidth |
| 8 | Every member request pays 2 auth reads (session, user) + device read (3 with `DeviceSessionMiddleware`) before the view: 9 queries minimum on the cheapest member GET; `GET /session` and `GET /me/profile` also take `SELECT .. FOR UPDATE` on the user row (13 queries, 2 writes) | `accounts/middleware.py:10-17`, `accounts/views.py:27-31`, `core/services.py:21-27`, `accounts/services.py:350-356` | small | -2 to 4 queries on member GETs |
| 9 | `GET /catalog` is billed to the `search` limiter (30/min per client IP) via `POLICY_ALIASES`; 12 routes (covers, local assets, file downloads) have no OpenAPI rate policy and so no limiter at all | `core/rate_limits.py:35-42`; inventory | owner/contract decision | correctness, not speed |
| 10 | Order list `GET /commerce/orders`: 34 queries (about 4 per order row; one page of 20 -> up to about 80) | measured with 5 orders | small (prefetch/annotate) | 34 -> about 9 |

Smaller items: cover endpoint reads and SHA-256 verifies the whole file per request (`library/views.py:200`, `svc._asset_valid` at `library/services.py:719`; renditions are memoised in-process at `library/cover_renditions.py:86-97`); `/me/saved-items` and `/collections/<id>` cost 12 to 19 queries; `CONN_MAX_AGE=60` is already set (`config/settings.py:167`) but must be re-checked against Neon's pooler (see 6).

## 2. Endpoint inventory (every API route)

Source: URL resolver of the running project (135 `api/v1/` route patterns) joined to `contracts/openapi.yaml` (158 operations in 133 paths). The OpenAPI file is JSON despite the `.yaml` extension and is parsed at runtime by the rate limiter (`core/rate_limits.py:16-32`). Auth/DB notes: every API view uses `core/api.py:json_endpoint` (`core/api.py:93-111`); `auth=False` views are anonymous-capable, all others require a session plus verified email. Every request that is not `/health/live` touches the DB at least through the rate limiter (3 queries) unless its path has no rate policy (see finding 9). "Policy" is the OpenAPI `x-rate-limit.policy`; `-` means none.

Prefix `/api/v1`. Methods come from OpenAPI (`?` = route exists in code but has no OpenAPI entry).

| Methods | Path | Owning view | Rate policy |
|---|---|---|---|
| 320 | `/^content/covers/(?P{}[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})/(?P{}[0-9a-f]{64})/w(?P{}160` | `480` | 800)\.jpg$ |
| POST | `/auth/account-capacity` | `accounts.independent_account` | authentication |
| POST | `/auth/email-links/consume` | `accounts.consume_action` | member_write |
| GET | `/auth/google` | `accounts.google_start` | member_read |
| GET | `/auth/google/callback` | `accounts.google_callback` | member_read |
| POST | `/auth/login` | `accounts.login_view` | authentication |
| POST | `/auth/phone-challenges` | `accounts.provider_disabled` | phone_challenge |
| POST | `/auth/phone-challenges/{}/verify` | `accounts.provider_disabled` | member_write |
| POST | `/auth/register` | `accounts.register_view` | registration |
| GET | `/catalog/collections` | `library.collections` | public_read |
| GET | `/catalog/collections/{}` | `library.collection` | public_read |
| GET | `/catalog/editions/{}` | `library.edition` | public_read |
| GET | `/catalog/editions/{}/units` | `library.units` | public_read |
| GET | `/catalog/works/{}` | `library.work` | public_read |
| GET | `/commerce/credit-notes` | `billing.list_credit_notes` | member_read |
| GET | `/commerce/credit-notes/{}` | `billing.get_credit_note` | member_read |
| POST | `/commerce/credit-notes/{}/download` | `billing.download_credit_note` | member_write |
| GET | `/commerce/invoices` | `billing.list_invoices` | member_read |
| GET | `/commerce/invoices/{}` | `billing.get_invoice` | member_read |
| POST | `/commerce/invoices/{}/download` | `billing.download_invoice` | member_write |
| GET | `/commerce/mandates` | `billing.mandates` | member_read |
| DELETE | `/commerce/mandates/{}` | `billing.revoke` | member_write |
| GET | `/commerce/offers` | `billing.offers` | member_read |
| GET/POST | `/commerce/orders` | `billing.orders` | checkout,member_read |
| GET | `/commerce/orders/{}` | `billing.order` | member_read |
| POST | `/commerce/orders/{}/verify` | `billing.verify_payment` | checkout |
| GET | `/commerce/plans` | `billing.disabled` | member_read |
| GET/POST | `/commerce/refunds` | `billing.refunds` | checkout,member_read |
| GET | `/commerce/refunds/{}` | `billing.refund` | member_read |
| GET/POST | `/commerce/subscriptions` | `billing.subscriptions` | checkout,member_read |
| GET | `/commerce/subscriptions/{}` | `billing.subscription` | member_read |
| POST | `/commerce/subscriptions/{}/cancel` | `billing.cancel` | member_write |
| POST | `/commerce/subscriptions/{}/portal` | `billing.portal` | member_write |
| POST | `/commerce/subscriptions/{}/verify` | `billing.verify` | member_write |
| POST | `/contact` | `accounts.contact` | contact |
| GET | `/content/audio-previews/{}` | `library.audio_preview` | public_read |
| GET | `/content/manifests/{}` | `library.manifest` | member_read |
| GET | `/content/mappings/{}` | `library.mappings` | member_read |
| POST | `/content/packages/grants` | `library.packages` | media_grant |
| GET | `/content/previews/{}` | `library.preview` | public_read |
| POST | `/content/switch-position` | `library.switch` | member_write |
| GET | `/content/video-captions/{}` | `library.video_captions` | media_grant |
| POST | `/funnel/events` | `core.funnel_events` | funnel_event |
| GET | `/health/live` | `operations.live` | health |
| GET | `/health/ready` | `operations.ready` | health |
| GET | `/health/security` | `operations.security` | health |
| GET | `/home` | `library.home` | public_read |
| GET | `/learning/attempts/{}` | `learning.attempt` | member_read |
| POST | `/learning/attempts/{}/submit` | `learning.submit` | member_write |
| GET | `/learning/lessons/{}` | `learning.lesson` | member_read |
| POST | `/learning/lessons/{}/complete` | `learning.complete` | member_write |
| GET | `/learning/quizzes/{}` | `learning.quiz` | member_read |
| POST | `/learning/quizzes/{}/attempts` | `learning.start` | member_write |
| GET | `/learning/tracks` | `learning.tracks` | member_read |
| GET | `/learning/tracks/{}` | `learning.track` | member_read |
| GET | `/learning/tracks/{}/questions` | `learning.questions` | member_read |
| GET/POST | `/me/annotations` | `reader.annotations` | member_read,member_write |
| GET/PATCH/DELETE | `/me/annotations/{}` | `reader.annotation` | member_read,member_write |
| GET/PUT | `/me/billing-residence` | `accounts.billing_residence` | member_read,member_write |
| GET/PUT | `/me/completion/{}/{}` | `reader.completion` | member_read,progress |
| GET/PUT | `/me/consents` | `accounts.consents` | member_read,member_write |
| GET | `/me/devices` | `accounts.devices` | member_read |
| DELETE | `/me/devices/{}` | `accounts.revoke_device` | member_write |
| GET/POST | `/me/downloads` | `reader.downloads` | member_read,member_write |
| GET/DELETE | `/me/downloads/{}` | `reader.download` | member_read,member_write |
| POST | `/me/downloads/{}/refresh` | `reader.refresh` | member_write |
| POST | `/me/downloads/{}/renew` | `reader.renew` | member_write |
| GET | `/me/entitlements` | `billing.entitlements` | member_read |
| GET/POST | `/me/guardian/authorizations` | `accounts.unavailable` | member_read,member_write |
| GET | `/me/guardian/authorizations/{}` | `accounts.unavailable` | member_read |
| POST | `/me/guardian/authorizations/{}/claim` | `accounts.unavailable` | member_write |
| POST | `/me/guardian/authorizations/{}/claim-capability` | `accounts.unavailable` | member_write |
| POST | `/me/guardian/authorizations/{}/privacy-requests` | `accounts.unavailable` | member_write |
| GET | `/me/guardian/authorizations/{}/privacy-requests/{}` | `accounts.unavailable` | member_read |
| POST | `/me/guardian/authorizations/{}/privacy-requests/{}/download` | `accounts.unavailable` | member_write |
| GET | `/me/guardian/authorizations/{}/privacy-requests/{}/file` | `accounts.unavailable` | - |
| POST | `/me/guardian/authorizations/{}/withdraw` | `accounts.unavailable` | member_write |
| GET | `/me/guardian/policies` | `accounts.unavailable` | member_read |
| GET/POST | `/me/lists` | `reader.lists` | member_read,member_write |
| GET/PATCH/DELETE | `/me/lists/{}` | `reader.personal_list` | member_read,member_write |
| PUT/DELETE | `/me/lists/{}/items/{}` | `reader.list_edition` | member_write |
| PUT | `/me/lists/{}/order` | `reader.list_order` | member_write |
| POST | `/me/mfa/recovery` | `accounts.mfa_recover` | authentication |
| GET/POST | `/me/mfa/totp` | `accounts.mfa_totp` | authentication |
| POST | `/me/mfa/totp/confirm` | `accounts.mfa_confirm` | authentication |
| POST | `/me/mfa/verify` | `accounts.mfa_verify` | authentication |
| PUT | `/me/pass-interest` | `core.pass_interest` | member_write |
| POST | `/me/password` | `accounts.change_password` | member_write |
| GET/PATCH | `/me/preferences` | `accounts.preferences` | member_read,member_write |
| GET/POST | `/me/privacy/requests` | `accounts.privacy_requests` | member_read,member_write |
| GET | `/me/privacy/requests/{}` | `accounts.privacy_request` | member_read |
| POST | `/me/privacy/requests/{}/cancel` | `accounts.privacy_cancel` | member_write |
| POST | `/me/privacy/requests/{}/download` | `accounts.privacy_download` | member_write |
| GET/PATCH | `/me/profile` | `accounts.profile` | member_read,member_write |
| GET | `/me/progress` | `reader.list_progress` | member_read |
| GET/PUT | `/me/progress/{}/{}` | `reader.progress` | member_read,progress |
| POST | `/me/reauthenticate` | `accounts.reauthenticate` | authentication |
| GET | `/me/saved-items` | `reader.saved_items` | member_read |
| PUT/DELETE | `/me/saved-items/{}` | `reader.saved_item` | member_write |
| POST | `/me/sync` | `reader.sync` | sync |
| GET | `/me/vault` | `reader.vault` | member_read |
| POST | `/media/grants` | `library.media` | media_grant |
| GET | `/search` | `library.catalog` | search |
| GET/DELETE | `/session` | `accounts.session_view` | member_read,member_write |
| POST | `/staff/assets/uploads` | `library.upload` | member_write |
| GET | `/staff/assets/{}` | `library.staff_asset` | member_read |
| POST | `/staff/assets/{}/complete` | `library.complete_upload` | member_write |
| POST | `/staff/books/imports` | `library.intake` | member_write |
| GET | `/staff/draft-covers/{}` | `library.draft_cover` | member_read |
| GET | `/staff/draft-editions/{}` | `library.draft_edition` | member_read |
| GET | `/staff/drafts/{}/document` | `library.draft_document` | member_read |
| GET/POST | `/staff/editions/{}/production-handoffs` | `library.production_handoffs` | member_read,member_write |
| GET | `/staff/editions/{}/review` | `library.staff_review` | member_read |
| POST | `/staff/editions/{}/source-imports` | `library.finalize` | member_write |
| POST | `/staff/guardian/authorizations/{}/review` | `accounts.unavailable` | member_write |
| POST | `/staff/invoices/{}/issue` | `billing.issue_invoice` | member_write |
| POST/GET | `/staff/mandates/{}/provider-identity` | `billing.provider_identity` | member_write |
| POST | `/staff/orders/{}/reconcile` | `billing.reconcile` | member_write |
| POST | `/staff/refunds/{}/approve` | `billing.approve` | member_write |
| POST | `/staff/refunds/{}/credit-note` | `billing.issue_credit_note` | member_write |
| POST | `/staff/refunds/{}/reject` | `billing.reject` | member_write |
| POST | `/webhooks/paddle` | `billing.paddle_webhook` | provider_webhook |
| POST | `/webhooks/razorpay` | `billing.webhook` | provider_webhook |
| POST | `/webhooks/xendit` | `billing.xendit_webhook` | provider_webhook |
Per-route DB use, summarised by group (the table above lists the owner view; DB use measured where shown in section 3):

* No DB: `GET /health/live` (`operations/views.py:18-20`; 0 queries). `GET /health/ready` does `SELECT 1` plus a `MigrationExecutor` migration plan on **every call** (`operations/views.py:28-44`; reads the migrations table; not measured because it needs the probe secret; it is polled by the platform, so the plan computation is worth caching, see 5.7). `GET /health/security` builds a summary from several tables (`operations/security_summary.py`, not measured).
* Anonymous catalog reads (`/home`, `/catalog`, `/search`, `/catalog/**`, `/content/previews`, `/content/covers`, `/learning/tracks`): DB, public-cache eligible only for the contract's admitted shapes (unfiltered first page, exact preview and edition paths); filtered, cursor and search requests are `private, no-store` by contract (`contracts/cache-policy.json`, `cacheable_catalog_page`).
* Member reads and writes (`/me/**`, `/commerce/**`, `/learning/**` except tracks, `/content/manifests`, `/content/mappings`, `/content/packages`, `/media/grants`): DB, session + user + device lookup on every request.
* Staff (`/staff/**`), webhooks (`/webhooks/razorpay|paddle|xendit`), privacy files, MFA, Google OAuth, downloads: DB, not measured here.
* Guardian (`/me/guardian/**`, `/staff/guardian/**`): static 410, no DB beyond the middleware.

## 3. Measured results

Legend for the query split: A = session/user/device (auth) queries, R = rate-limiter queries (BEGIN/SELECT/UPDATE/SELECT/COMMIT counted as they appear in the capture), C = public-cache ledger queries, I = idempotency/audit/outbox, V = view queries. "Writes" counts INSERT/UPDATE/DELETE/SAVEPOINT/`FOR UPDATE|SHARE` statements in the one captured request. Size is body / gzip -6. p50/p95 in ms, in-process, local, test data. Rows with status 404/409/422/503 measured an error path (data or provider not available locally) and are only a floor.

| Scenario | Request | HTTP | p50 | p95 | Queries | A/R/C/I/V | Writes | Size (raw / gzip) | Cache-Control | ETag |
|---|---|---|---|---|---|---|---|---|---|---|
| health.live | GET `/health/live` | 200 | 0.58 | 0.83 | 0 | A0/R0/C0/I0/V0 | 0 | 70 B / 88 B | `private, no-store` | N |
| session (anon) | GET `/session` | 200 | 0.5 | 0.62 | 2 | A0/R0/C0/I0/V2 | 0 | 343 B / 239 B | `private, no-store` | N |
| session (member) | GET `/session` | 200 | 5.55 | 6.76 | 13 | A3/R3/C0/I0/V7 | 2 | 600 B / 395 B | `private, no-store` | N |
| home | GET `/home` | 200 | 130.45 | 157.84 | 43 | A0/R3/C4/I0/V36 | 4 | 26.3 KB / 3.5 KB | `public,max-age=0,must-revalidate` | Y |
| catalog p1 | GET `/catalog` | 200 | 25.11 | 28.15 | 16 | A0/R3/C4/I0/V9 | 4 | 10.8 KB / 2.3 KB | `public,max-age=0,must-revalidate` | Y |
| catalog limit=100 | GET `/catalog` | 200 | 20.25 | 22.46 | 8 | A0/R3/C0/I0/V5 | 1 | 21.8 KB / 3.8 KB | `private, no-store` | N |
| catalog house filter | GET `/catalog` | 200 | 18.96 | 26.11 | 8 | A0/R3/C0/I0/V5 | 1 | 9.1 KB / 1.8 KB | `private, no-store` | N |
| search q=river | GET `/search` | 200 | 17.74 | 20.55 | 11 | A0/R3/C0/I0/V8 | 1 | 687 B / 414 B | `private, no-store` | N |
| search q=perf book | GET `/search` | 200 | 16.11 | 21.29 | 9 | A0/R3/C0/I0/V6 | 1 | 132 B / 124 B | `private, no-store` | N |
| collections | GET `/catalog/collections` | 200 | 3.09 | 3.72 | 7 | A0/R3/C1/I0/V3 | 1 | 1.3 KB / 441 B | `private, no-store` | N |
| collection detail | GET `/catalog/collections/90000000-0000-4000-8000-000000000001` | 200 | 22.33 | 25.12 | 19 | A0/R3/C4/I0/V12 | 4 | 782 B / 450 B | `public,max-age=0,must-revalidate` | Y |
| work | GET `/catalog/works/f92133dd-76a0-406e-9bf0-60a2efd1d649` | 200 | 10.68 | 16.28 | 21 | A0/R3/C4/I0/V14 | 4 | 909 B / 417 B | `public,max-age=0,must-revalidate` | Y |
| edition | GET `/catalog/editions/036d0dda-14f9-481a-9f4e-37f6af59c1b9` | 200 | 12.45 | 15.42 | 19 | A0/R3/C4/I0/V12 | 4 | 864 B / 451 B | `public,max-age=0,must-revalidate` | Y |
| edition units | GET `/catalog/editions/036d0dda-14f9-481a-9f4e-37f6af59c1b9/units` | 200 | 7.37 | 12.28 | 10 | A0/R3/C0/I0/V7 | 1 | 983 B / 311 B | `private, no-store` | N |
| preview text | GET `/content/previews/7b891cf9-2ce4-4c18-a11a-1277cc0f7065` | 404 | 4.06 | 7.99 | 8 | A0/R3/C1/I0/V4 | 1 | 249 B / 178 B | `private, no-store` | N |
| cover (unversioned) | GET `/content/covers/12e32661-512a-4f5b-b587-ff9e6058d3b0` | 200 | 4.41 | 4.82 | 5 | A0/R0/C1/I0/V4 | 0 | 4.3 KB / 1.2 KB | `private, no-store` | N |
| manifest | GET `/content/manifests/7b891cf9-2ce4-4c18-a11a-1277cc0f7065` | 200 | 7.43 | 9.15 | 13 | A2/R3/C0/I0/V8 | 1 | 1.7 KB / 745 B | `private, no-store` | N |
| mappings | GET `/content/mappings/7b891cf9-2ce4-4c18-a11a-1277cc0f7065` | 200 | 5.3 | 6.27 | 10 | A2/R3/C0/I0/V5 | 1 | 105 B / 112 B | `private, no-store` | N |
| me/vault | GET `/me/vault` | 200 | 8.65 | 10.35 | 14 | A2/R3/C0/I0/V9 | 1 | 893 B / 335 B | `private, no-store` | N |
| me/saved-items | GET `/me/saved-items` | 200 | 16.95 | 19.66 | 12 | A2/R3/C0/I0/V7 | 1 | 2.6 KB / 877 B | `private, no-store` | N |
| me/lists | GET `/me/lists` | 200 | 6.69 | 8.01 | 13 | A2/R3/C0/I0/V8 | 1 | 814 B / 307 B | `private, no-store` | N |
| me/progress | GET `/me/progress` | 200 | 3.87 | 4.4 | 9 | A2/R3/C0/I0/V4 | 1 | 53 B / 69 B | `private, no-store` | N |
| me/annotations | GET `/me/annotations` | 200 | 5.01 | 5.81 | 9 | A2/R3/C0/I0/V4 | 1 | 53 B / 69 B | `private, no-store` | N |
| me/downloads | GET `/me/downloads` | 409 | 4.05 | 4.85 | 8 | A2/R3/C0/I0/V3 | 1 | 241 B / 180 B | `private, no-store` | N |
| me/entitlements | GET `/me/entitlements` | 200 | 5.24 | 6.58 | 9 | A2/R3/C0/I0/V4 | 1 | 53 B / 69 B | `private, no-store` | N |
| me/profile | GET `/me/profile` | 200 | 5.21 | 5.96 | 13 | A3/R3/C0/I0/V7 | 2 | 203 B / 173 B | `private, no-store` | Y |
| me/preferences | GET `/me/preferences` | 200 | 5.04 | 5.61 | 13 | A3/R3/C0/I0/V7 | 2 | 482 B / 289 B | `private, no-store` | Y |
| me/devices | GET `/me/devices` | 200 | 5.2 | 6.71 | 9 | A3/R3/C0/I0/V3 | 1 | 1.9 KB / 502 B | `private, no-store` | N |
| me/consents | GET `/me/consents` | 200 | 6.26 | 8.48 | 13 | A3/R3/C0/I0/V7 | 2 | 159 B / 142 B | `private, no-store` | Y |
| me/billing-residence | GET `/me/billing-residence` | 200 | 5.68 | 6.1 | 9 | A2/R3/C0/I0/V4 | 1 | 203 B / 143 B | `private, no-store` | Y |
| me/privacy/requests | GET `/me/privacy/requests` | 200 | 4.83 | 8.68 | 9 | A2/R3/C0/I1/V3 | 1 | 53 B / 69 B | `private, no-store` | N |
| commerce/offers | GET `/commerce/offers` | 200 | 7.13 | 9.26 | 11 | A2/R3/C0/I0/V6 | 1 | 53 B / 69 B | `private, no-store` | N |
| commerce/orders list | GET `/commerce/orders` | 200 | 25.07 | 41.12 | 54 | A2/R3/C0/I0/V49 | 1 | 4.1 KB / 678 B | `private, no-store` | N |
| ORDER GET razorpay (poll) | GET `/commerce/orders/7c4727fd-2c8f-4789-9216-e8a541188db8` | 200 | 7.87 | 9.96 | 14 | A2/R3/C0/I0/V9 | 1 | 464 B / 291 B | `private, no-store` | Y |
| ORDER verify razorpay (unconfigured) | POST `/commerce/orders/7c4727fd-2c8f-4789-9216-e8a541188db8/verify` | 503 | 4.71 | 5.44 | 9 | A2/R3/C0/I0/V4 | 1 | 255 B / 188 B | `private, no-store` | N |
| commerce/refunds | GET `/commerce/refunds` | 200 | 4.66 | 4.98 | 9 | A2/R3/C0/I0/V4 | 1 | 53 B / 69 B | `private, no-store` | N |
| commerce/subscriptions | GET `/commerce/subscriptions` | 200 | 4.13 | 5.68 | 9 | A2/R3/C0/I0/V4 | 1 | 53 B / 69 B | `private, no-store` | N |
| commerce/mandates | GET `/commerce/mandates` | 200 | 4.7 | 5.59 | 9 | A2/R3/C0/I0/V4 | 1 | 53 B / 69 B | `private, no-store` | N |
| commerce/invoices | GET `/commerce/invoices` | 200 | 6.27 | 7.02 | 9 | A2/R3/C0/I0/V4 | 1 | 53 B / 69 B | `private, no-store` | N |
| commerce/credit-notes | GET `/commerce/credit-notes` | 200 | 4.86 | 5.99 | 9 | A2/R3/C0/I0/V4 | 1 | 53 B / 69 B | `private, no-store` | N |
| learning/tracks | GET `/learning/tracks` | 200 | 2.29 | 2.62 | 1 | A0/R0/C0/I0/V1 | 0 | 366 B / 253 B | `private, no-store` | N |
| learning/track | GET `/learning/tracks/80000000-0000-4000-8000-000000000001` | 200 | 8.17 | 8.68 | 13 | A2/R3/C0/I0/V8 | 1 | 538 B / 308 B | `private, no-store` | N |
| learning/lesson | GET `/learning/lessons/81000000-0000-4000-8000-000000000001` | 200 | 6.42 | 7.74 | 12 | A2/R3/C0/I0/V7 | 1 | 486 B / 281 B | `private, no-store` | Y |
| learning/quiz | GET `/learning/quizzes/82000000-0000-4000-8000-000000000001` | 200 | 7.99 | 9.84 | 13 | A2/R3/C0/I0/V8 | 1 | 465 B / 211 B | `private, no-store` | Y |
| learning/questions | GET `/learning/tracks/80000000-0000-4000-8000-000000000001/questions` | 200 | 7.02 | 9.34 | 10 | A2/R3/C0/I0/V5 | 1 | 806 B / 457 B | `private, no-store` | N |
| PUT saved-item | PUT `/me/saved-items/036d0dda-14f9-481a-9f4e-37f6af59c1b9` | 200 | 9.37 | 12.81 | 16 | A3/R3/C0/I2/V8 | 3 | 116 B / 123 B | `private, no-store` | N |
| POST funnel event | POST `/funnel/events` | 422 | 2.54 | 3.8 | 5 | A0/R3/C0/I0/V2 | 1 | 254 B / 184 B | `private, no-store` | N |
| POST lists | POST `/me/lists` | 409 | 7.31 | 8.04 | 15 | A3/R3/C0/I1/V8 | 2 | 237 B / 175 B | `private, no-store` | N |
Notes on the table:

* "preview text" returned 404 on the benchmark edition (no preview cut seeded) and "POST funnel event" returned 422 (my payload was not a valid event batch): those two rows are floor values for error paths, the success paths are **not measured**. `ORDER verify razorpay (unconfigured)` returns 503 before any provider call (no Razorpay config locally): it measures only the DB work before the provider call.
* Cache-Control: only admitted shapes become `public, max-age=0, must-revalidate` (with `Cloudflare-CDN-Cache-Control: public, max-age=30, ...` set by `operations/middleware.py:63-95`); everything else is `private, no-store` as the approved contract requires. The `home`, `catalog p1`, `collection detail`, `work`, `edition` rows are the admitted ones.
* A fresh `/session` request sets a CSRF cookie; once a client carries any cookie, every later public GET is downgraded to `private, no-store` (`operations/middleware.py:63-65`, `operations/cache.py:27`). I hit this myself in the first benchmark run. For real traffic it means the cookie-bearing SPA never benefits from edge caching of catalog JSON after its first `/session` call; this is by design (contract: bypass if Cookie present), but it makes the CDN-hit-rate assumption worth checking against real RUM data.

### 3.0 Fixed per-request cost (middleware, session, logging)

* `GET /health/live`: 0 queries, p50 0.4 ms in process; through gunicorn 1,417 rps with 4 client threads, p50 2.6 ms (client and server share the CPUs). That is the floor of the middleware stack (`config/settings.py:68-85`).
* `/session` anonymous: 2 queries, 0.5 ms. Member: 13 queries (A3 + R3 + V7), 2 writes, 5.6 ms, because `session_data` calls `locked_actor` (`SELECT .. FOR UPDATE` on the user row, `core/services.py:27`, `accounts/services.py:353-356`) and `Preferences.objects.get_or_create`. `profile_data` is wrapped in `@transaction.atomic` and does the same (`accounts/views.py:26-31`): a **read** endpoint holding a row lock and a transaction.
* Every authenticated request: `django_session` read, `auth_user` read, `maison_device` read (`accounts/middleware.py:12`), staff only: extra `staff_last_seen` session write on each request (`accounts/middleware.py:23-25`; staff traffic is low, not measured).
* Rate limiter, measured as R3 on every limited request: `core/rate_limits.py:146-175` calls `accounts/services.py:61-72` (`atomic` -> `get_or_create` -> `UPDATE count=count+1` -> `refresh_from_db`). The rate-limit key is the same row for all requests of one IP/member in the same window, so concurrent requests of one client serialise on the row lock. `_policy()` itself costs 23 to 113 microseconds per request (143 compiled rules; `_policy_path` is re-evaluated inside the loop, `core/rate_limits.py:72-76`), negligible against the 3 queries.
* Other middleware measured in microseconds (micro-benchmark, 3,000 iterations): `content_security_policy()` 2.7 us, the security-event dict 8.5 us. `SECURITY_EVENT_LOGGING` defaults to on in production (`config/settings.py:406`) and writes one JSON line to stdout per non-liveness request (`operations/middleware.py:161-164`); I did not measure the stdout cost under Render's log pipeline. `RedactQueryFilter` (`operations/logging.py`) is attached to `django.server` and the security handler only, not to gunicorn access logs.
* No gzip middleware and no Django cache backend are configured (`config/settings.py` has no `CACHES` and no `GZipMiddleware`). Compression and all response caching therefore rely on Cloudflare. I could not confirm that from production (section 8).

### 3.1 Findings in detail

**F1. `GET /home` (N+1 across shelves).** `library/views.py:61-77`: `catalog_cards(limit=1)` for the hero, then for up to 6 published collections it copies the request and calls `collection_detail` (`library/collections.py:63-70`), which builds a full `catalog_queryset` with `paginate_queryset` per shelf. The capture shows 7 editions queries, 7 cover-asset prefetches, 7 rights prefetches, 7 collection reads, 2 revision reads and 2 rights reads: 36 view queries, 43 total, p50 130 ms (db about 60 ms of it), 27 KB body. In gunicorn (2x2, 4 concurrent clients) the endpoint managed 21 rps, p50 202 ms, p95 292 ms (all 200). Production impact: it is `max-age=0, s-maxage=30` so only edge misses reach the origin, but every PoP/key miss pays this cost and the page is the landing route.
Fix (no design change, still approved shapes): one query for the six shelves, e.g. fetch `CatalogItem` rows for the six collection ids with `sort_order < 12` in a single query, then one `catalog_queryset(...).filter(pk__in=ids)` (already supports prefetch of covers/rights) and slice per collection in Python. Also drop the extra `_catalog_ttl` query (`library/views.py:58`) by reusing the `_catalog_rights` prefetch already attached to each row (as `page_ttl` does, `library/catalog_query.py:156-168`). Expected: about 8 to 10 queries. Needs a test with `assertNumQueries` (the repo already has query-budget tests, e.g. `reader/test_journey.py`).

**F2. Rate limiter.** See 3.0. Replace the three statements with one atomic statement (needs `RawSQL`/`cursor`, the table is `maison_rate_limit_bucket` with unique index `maison_rate_bucket_uq (key_hash, purpose, window)`):
```sql
INSERT INTO maison_rate_limit_bucket (key_hash, purpose, "window", count, expires_at)
VALUES (%s, %s, %s, 1, %s)
ON CONFLICT (key_hash, purpose, "window") DO UPDATE SET count = maison_rate_limit_bucket.count + 1
RETURNING count;
```
That is 1 round trip instead of 3, no explicit transaction, and no read-modify-write window. The bucket table also has no index on `expires_at`, although the cleanup job filters on it (`accounts/services.py:78`; `pg_indexes` on the local DB shows only the primary key and `maison_rate_bucket_uq`). Add: `CREATE INDEX CONCURRENTLY maison_rate_bucket_expiry_idx ON maison_rate_limit_bucket (expires_at);` (Django: `models.Index(fields=['expires_at'], name='maison_rate_bucket_expiry_idx')` in `accounts` or wherever the model lives). Table growth: one row per client per policy per window (60 s windows for most policies), so a member poller creates about 1 row/minute; cleanup is bounded to 1,000 rows per run (`core/rate_limits.py:RATE_CLEANUP_BATCH`), confirm the schedule keeps up.
An in-process counter would remove the DB round trip entirely but is a different semantics (per worker, not per fleet) and a design deviation: **needs owner approval**, not recommended.

**F3. Public-cache ledger on each origin hit.** `operations/cache.py:142-167` (`finalize_public_response`) runs inside every admitted public response: `SELECT epoch .. FOR SHARE` (`cache.py:19`), `_dependencies()` which parses the JSON body, re-queries revisions with `prefetch_public_rights` (`cache.py:123-125`), then `select_for_update()` on the `PublicCacheReference` row and `row.save()` (`cache.py:158-163`) even when the row already exists and is still valid. Measured: `catalog p1` 16 queries/4 writes/25 ms vs 8 queries/1 write/20 ms for the same query in a non-admitted shape (`catalog limit=100`). The cover path already has the right pattern, a read-only check `public_cover_covered` that skips the write when an unexpired row covers the dependencies (`cache.py:181-196`, called from `operations/middleware.py:34-40`); `finalize_public_response` does not. Also, `cache_headers` computes the ETag from the full body and returns 304 only after the entire view and ledger ran (`operations/middleware.py:84-93`): a CDN revalidation saves bandwidth, not origin CPU or DB time.
Fix: before opening the transaction, do a read-only check like `public_cover_covered` (row exists, `expires_at` covers `now + ttl`, dependency set is a subset, epoch unchanged) and skip the lock and write. Because `queue_catalog_purge` takes `FOR UPDATE` on the same generation row (`cache.py:243-246`) all in-flight `FOR SHARE` readers block publication for their duration; fewer, shorter ledger transactions also shorten that window. Correctness of this path is security-relevant (purge on withdrawal): any change needs the existing `operations/test_cache.py` suite to pass plus a concurrency test.

**F4. Checkout order poll.** Section 4.

**F5. Synchronous provider call in Razorpay verify.** Section 4.

**F6. Catalog query plan.** `library/catalog_query.py:67-130` builds 6 `Exists` subqueries per request (right and asset per format) and orders by `work.title`. `EXPLAIN (ANALYZE, BUFFERS)` of the slowest query of `catalog p1` and `home` (152 editions): `Seq Scan on maison_edition_revision` filtered by `state='live'` and the JSON `access_policy` expressions (152 rows, 483 shared buffers), then 152 index probes into `maison_edition` by `live_revision_id` (`maison_edition_live_revision_id_e16d2f9b`), sort, limit; 3.7 to 4.1 ms execution, 2,574 buffers hit. Cost is proportional to the number of revisions of **every state** (drafts and retired revisions included) because there is no index that makes `state='live'` selective: extrapolation, not measured at scale. The indexes present on the tables involved were read from `pg_indexes`: `maison_edition(live_revision_id)`, `maison_edition(work_id)`, `maison_asset(revision_id)`, `maison_rights_record(revision_id)`, `maison_search_document` GIN (document) + trigram + prefix, none on revision `state`. Candidate (verify with EXPLAIN on a 5,000+ edition copy before adding; it is only a candidate):
```sql
CREATE INDEX CONCURRENTLY maison_revision_live_idx ON maison_edition_revision (edition_id) WHERE state = 'live';
-- Django: models.Index(fields=['edition'], condition=Q(state='live'), name='maison_revision_live_idx')
```
Pagination is bounded everywhere I looked: catalog/search `maximum` 100/50 (`library/catalog_query.py:171-177`), keyset on member lists (`core/pagination.py:35`, default max 100, scan cap 500), `/catalog/editions/<id>/units` slices a full in-memory list with a signed offset cursor (`library/views.py:29-43`; list is per-edition so bounded by units). `/catalog/works/<id>` loops up to 500 editions calling `catalog_card` per edition (`library/views.py:109-114`), which is a per-edition query chain: 21 queries for a work with ONE edition (the benchmark work); a work with 30 editions (cap at line 114) would multiply it, **not measured** with multiple editions. Use `catalog_queryset(...).filter(work_id=...)` (already prefetches covers and rights) instead of `catalog_card` per row.

**F7. Compression.** Measured gzip sizes: home 27 KB -> 3.6 KB, catalog p1 11 KB -> 2.3 KB. Check that Cloudflare compresses `application/json` for this zone (Cloudflare does by default for cacheable and proxied responses; I could not verify on a 200 response). If it does not, add the setting at the edge; do not add Django's `GZipMiddleware` (it would break the `ETag`/cache-header handling and BREACH considerations with CSRF tokens in `/session`).

**F8. Auth overhead.** See 3.0. The saving is in avoiding `locked_actor` for read endpoints (`/session`, `/me/profile`, `/me/preferences`, `/me/consents`: 13 queries and 2 writes each) by using a plain read inside a non-atomic path and keeping the lock only on writes.

**F10. Order list.** `billing/views.py:32-34` -> `order_data` (`billing/services.py:79-84`) per row: refund `SUM`, latest payment, `entitlements.values_list`, and through `checkout_data` -> `purchase_gate(row.user, ...)` (`billing/services.py:90`) a lazy `row.user` load plus `resolve_market(order.user, ...)` (`billing/gates.py:66-70`, a `maison_billing_residence` read). Result: 5 extra queries per order row (user, refund sum, payment, residence, entitlements). Measured 34 queries with 6 orders and 59 with 10 orders; pages may hold up to 100 orders (`core/pagination.py:35`, `maximum=100`), so the worst case is about 500 queries. Fix: `select_related('offer','user')`, prefetch `payments` and `entitlements`, compute the refund sum with one annotated query over the page, load the member's residence once per request.

### 3.2 Throughput under gunicorn (local, 2 workers x 2 threads, client on the same CPUs)

| Scenario | Concurrency | Result |
|---|---|---|
| `GET /health/live` | 4 | 1,417 rps, p50 2.6 ms, p95 5.0 ms |
| `GET /home` (anon, 4 source IPs) | 4 | 21.0 rps, p50 202 ms, p95 292 ms, all 200 |
| `GET /catalog` p1 (anon, 120 source IPs) | 4 | 110 rps, p50 34.6 ms, p95 56.6 ms, all 200 |
| `GET /catalog/editions/<id>` (anon) | 4 | 225 rps, p50 16.8 ms, p95 28.0 ms, all 200 |
| `GET /commerce/orders/<id>` (40 sessions) | 4 | 290 rps incl. 429s; 72 rps of 200 (p50 11.6 ms over all responses, 30 ms p95) |
| same | 16 | 205 rps incl. 429s; about 146 rps of 200; p50 73.9 ms, p95 128.9 ms |
| same | 40 | 189 rps incl. 429s; about 152 rps of 200; p50 212 ms, p95 258 ms (queueing, 4 threads) |

The first catalog/edition runs from one IP were mostly 429 (the `search`/`public_read` budgets work as designed); the table above is the re-run with source-IP rotation. The poll rows mix 200 and 429 because my generator exceeded 180 polls/minute per member; the 200-only rates are derived from the status counts.

## 4. Checkout flow: poll and verify

`client/commerce.tsx:206-226`: while the order is `creating|created|pending|paid` and access is not granted, an interval fires every 3,000 ms for at most 20 attempts (60 s), skipping when offline, then stops; it also fetches once on mount and after verification (`:166`, `:403`). The verify POST is sent right after the provider handler (`:171`, `:292`, `:315`).

**`GET /commerce/orders/<id>`** (`billing/views.py:37-41`, `billing/services.py:79-106`): 14 queries (A2, R3, V9, where the V9 include a second `auth_user` read), 1 write (rate limiter), p50 7.9 ms, p95 10.0 ms locally, 464 bytes, `Cache-Control: private, no-store`, a strong `ETag: "v<version>"` that no code path honours (`If-None-Match` is never evaluated, so a poll that finds no change still costs all 14 queries). View queries: order+offer, refund `SUM`, latest payment (two separate queries on the same table, `billing/services.py:80-81`), `purchase_gate`, `maison_billing_residence` (`billing/gates.py:69` via `checkout_data`), entitlement ids, and the second `auth_user` read caused by `row.user` not being in `select_related('offer')` (`billing/views.py:39`).
Fixes, ranked by gain/ease: (1) `select_related('offer','user')`, or pass `request.user` into `checkout_data`: -1 query; (2) merge refund sum and latest payment into one query: -1; (3) skip `entitlement_ids` and `checkout_data` queries when the order is terminal: -2 to -3 on the final polls; (4) `If-None-Match` early return (the version is on the Order row): a poll then costs auth + rate limiter + one order read = about 6 queries. These touch `billing/` (media/commerce lane): per AGENTS.md send the interface change, do not edit.

**`POST /commerce/orders/<id>/verify`** (`billing/views.py:128-150`): for `provider=paddle|xendit` it only inserts/gets an `OutboxJob` (`billing/paddle_checkout.py:159-169`; correctly asynchronous, no provider call in the request, **not measured** because I could not construct a valid Paddle fixture). For Razorpay it validates the signature then runs `reconcile_payment` (`billing/checkout.py:173-182`) which calls `RazorpayClient().fetch_payment` **synchronously** (`billing/razorpay.py:60`) with a 3 s connect timeout and an 8 s total deadline (`billing/provider_http.py:15-16`), holding one of the 4 gunicorn threads per instance (Dockerfile: 2 workers x 2 threads). If the provider is slow, 4 simultaneous verify requests stall an instance for up to 8 s while polls queue behind them. Success-path latency is **not measured** (no provider). The failure path before the provider call (unconfigured) cost 9 queries, 4.7 ms. Mitigation inside the approved design: Razorpay already also arrives by webhook and `process_payment_event` reconciles from the outbox (`billing/checkout.py:185-208`), so verify could queue the same reconciliation like Paddle/Xendit and let the 3 s poll observe it. That changes the approved verify flow: **needs owner approval**. Cheaper interim: raise to `--threads 4` (see 6) so 8 s provider stalls consume less of the pool.

**Is poll load a concern?** At launch scale no. One local gunicorn instance (2x2) sustained about 150 successful polls/s at 16 to 40 concurrent pollers with the generator on the same CPUs, which is about 450 simultaneous checkouts per instance at 0.33 req/s each; the contract says 2 to 6 instances. What would change it: (a) on Neon each of the 14 queries costs a round trip (unmeasured; at an assumed 2 ms it is about 28 ms thread time per poll, which is a quarter of the local capacity, so measure on staging), (b) the poll adds a write per request through the rate limiter, (c) 20 polls per checkout, so 1,000 checkouts per hour is only about 6 req/s. The per-user `member_read` budget (180/min) is never reached by a single poller (20/min). Cutting 14 queries to about 6 and adding the 304 path is cheap and removes the concern; a client back-off after the first few polls (3 s, 3 s, 5 s, 10 s) is in the frontend lane (`client/`) and would need an interface message.

## 5. Optimisations ranked by (latency gain x ease)

| Rank | Change | Where | Gain | Approval |
|---|---|---|---|---|
| 5.1 | Batch the `/home` shelves into one catalog query | `library/views.py:61-77`, `library/collections.py:63` | 43 -> about 10 queries, about 100 ms locally | none, Lane C |
| 5.2 | Single-statement rate limiter (`INSERT .. ON CONFLICT .. RETURNING`) and `expires_at` index | `accounts/services.py:61-72`, accounts migration | -2 queries and no row read-modify-write on every limited request | none, Lane A (`accounts/`) |
| 5.3 | Read-only fast path in `finalize_public_response` (like `public_cover_covered`) | `operations/cache.py:142-167` | -4 queries and no write on admitted origin hits | root; keep purge semantics |
| 5.4 | Order GET: `select_related('user')`, merge payment queries, terminal-state shortcuts, `If-None-Match` early return | `billing/views.py:37-41`, `billing/services.py:79-106` | 14 -> about 6 queries | none, Lane C |
| 5.5 | Order list: batch per-row queries | `billing/views.py:32-34` | 59 -> about 9 queries at 10 rows | none, Lane C |
| 5.6 | Stop `locked_actor` (`FOR UPDATE`) on read endpoints (`/session`, `/me/profile`, `/me/preferences`, `/me/consents`) | `accounts/views.py:26-31`, `accounts/services.py:350-356` | -2 writes/locks, shorter transactions | none, Lane A (care: `locked_actor` also validates active/guardian state) |
| 5.7 | `/health/ready`: cache the migration plan for 30 to 60 s in process (readiness is polled constantly) | `operations/views.py:28-44` | removes a migration-table scan per probe | none, root; not measured |
| 5.8 | Work detail: use the batched catalog queryset instead of `catalog_card` per edition | `library/views.py:109-114` | O(editions) -> constant | none, Lane C |
| 5.9 | Partial index on live revisions (verify at scale first) | migration in `library/` | removes revision seq scan (extrapolation) | none, Lane C |
| 5.10 | Compression at Cloudflare for `application/json` | edge | 4 to 8 times smaller JSON | edge setting; verify |
| 5.11 | Cover endpoint: add `If-None-Match` handling before reading/hashing the file (the view builds `ETag` but always reads and verifies bytes first, `library/views.py:196-200`) | `library/views.py:196-211` | 304s skip the disk read and SHA-256 (renditions already memoised, `library/cover_renditions.py:86-97`) | none, Lane C |

HTTP/CDN caching rules: I propose none beyond the approved contract. `contracts/cache-policy.json` fixes 30 s edge TTL, `stale-while-revalidate=0`, `stale-if-error=0` for the catalog class and requires bypass for any cookie, so raising TTLs or enabling stale-while-revalidate for `/home` would be an approved-contract change: **needs owner approval** (it would also cut the origin load of F1 by the largest factor). Static assets and the R2 asset host were not benchmarked.

## 6. Connection pooling and gunicorn

* `CONN_MAX_AGE=60`, `CONN_HEALTH_CHECKS=True`, `DISABLE_SERVER_SIDE_CURSORS=True`, `prepare_threshold=None` are already set (`config/settings.py:166-169` and `database_options`), which is the correct combination for a PgBouncer-style pooler such as Neon's. Each gthread thread holds one connection, so connections per instance = workers x threads = 4; with 2 to 6 instances that is 8 to 24 connections, comfortably inside a Neon pooler. Keep `-pooler` for the app and the direct URL for migrations/exports as already enforced (`config/settings.py:173-204`). Not measured on Neon.
* The `statement_timeout=5000`, `lock_timeout=2000` options are only applied on non-pooled endpoints (`config/settings.py` near `database_options`): on the pooled endpoint they must be set as role defaults on the database, as the comment says; confirm that this was done, otherwise a slow query is unbounded on the pooled path (not verifiable locally).
* `Dockerfile` CMD: `--workers 2 --worker-class gthread --threads 2 --timeout 30 --max-requests 2000`. The Render plan size is not recorded in the files I read (`deployment/` holds only export and maintenance YAML), so I cannot say whether 2 workers fit the plan's CPU. Because requests are mostly waiting on the DB over the network, raising threads (for example `--threads 4`, 8 connections per instance) is the lower-risk first step; worker count should follow vCPU. This is a deployment/config change for root; the numbers above (about 150 polls/s per 2x2 instance on 4 shared CPUs) are the only capacity evidence and are not Render's.
* The 8 s provider deadline (`billing/provider_http.py:15`) is below the 30 s gunicorn timeout, so no worker kill, but see F5 for pool exhaustion.

## 7. Index review (what exists vs what the queries need)

From migrations/models and `pg_indexes` of the migrated local DB:

* Present and used: member keyset indexes on `maison_order (user,-created_at,-id)` (`billing/models.py:73`), `maison_progress`, `maison_completion`, `maison_saved`, `maison_annotation`, `maison_list`, `maison_device (user,revoked_at,last_seen_at)`, `maison_public_cache_reference` unique `url_sha256` + GIN on `dependencies` + `expires_at`, search GIN/trigram/prefix on `maison_search_document`.
* Missing (verified in `pg_indexes`): `maison_rate_limit_bucket(expires_at)` (F2), anything selective on `maison_edition_revision(state)` (F6, candidate only).
* Not checked: indexes on tables only touched by staff/webhook/subscription paths.

## 8. What I could not measure or do

* Production: one read-only GET of `https://theearnalism.com/api/v1/catalog?locale=en&territory=IN` (headers only) returned `403 application/problem+json`, `cache-control: private, no-store`, `cf-cache-status: DYNAMIC`, `server: cloudflare`, `x-render-origin-server: gunicorn`, `ratelimit-limit: 30` (I did not read the body; the most likely cause is the territory gate for an egress region outside the served territories, `operations/middleware.py:192-203`, but that is an inference). It therefore says nothing about the 200 response headers, compression or CDN hit rate. I did no further requests.
* Real Neon latency, Render CPU size, Cloudflare behaviour, R2, Razorpay/Paddle/Xendit, real devices, large catalogue, concurrency beyond one local instance, memory/GC, cold-start cost, background workers (outbox processing, `core/jobs.py`), `SECURITY_EVENT_LOGGING` I/O cost.
* SSR pages (`web/`), staff/import/privacy-export/media-grant/download/webhook/MFA/OAuth endpoints: inventory only.
* Measuring tools (all under `/tmp/perf`, scratch database `perf_9787415225` on local PostgreSQL, loopback only): `common.py`, `seed.py`, `bench.py`, `load.py`, `inventory.py`, `mw.py`, `explain.py`. No application file, migration or fixture in the repository was modified.
