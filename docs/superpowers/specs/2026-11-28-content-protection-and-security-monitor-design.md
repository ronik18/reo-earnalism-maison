# Content protection ("deter and trace") and the Earnalism security monitor — design

Date: 28 Nov 2026. Status: design for owner review. Plan: `docs/superpowers/plans/2026-11-28-content-protection-and-security-monitor.md`.

## 0. What this can and cannot do

No website can stop an operating-system screenshot, a screen recording, a phone camera pointed at the screen, or someone re-typing a page. Paid DRM (Widevine/FairPlay licensing, forensic watermark vendors) was declined by the owner. This design therefore does three things, at no new cost:

1. **Removes direct access.** Every book text, audio and film byte is reached only through a per-request authorization check; storage is private; links are short-lived, unguessable and never cacheable publicly; no API returns a raw storage location or a whole book at once; the database is reachable only by the app's own least-privilege role.
2. **Deters casual copying.** Copy, print, drag-out and media "Save as" are turned off in the reader and players; audio arrives as encrypted segments, not one MP3; scraping-speed reading is slowed, then paused, and the owner is told.
3. **Traces leaks to an account.** Every signed-in reading page carries a faint visible reference code and invisible marks tied to the account, device and day; a `trace_leak` command turns a leaked screenshot, text file or paragraph into the account (or a short candidate list).

Everything labelled a deterrent below is a deterrent: a technical user who controls their browser can defeat it. The marks and the access ledger are what make that user identifiable afterwards.

## 1. Decision log

#
**Owner answers (28 Nov 2026, binding):** offline reading **kept, encrypted in-app only** (expires after 30 days, tied to the account; this replaces the "off" default for O1); leak-tracing records and marks kept **180 days**, switched on in production only once the privacy/terms wording is live (O2); **least-privilege `maison_app` Neon role: go ahead** (tested on a Neon branch first, Render switched with the old value kept for rollback); alerts by **push and email** (email for urgent items) (O7). O3, O4, O5, O8 keep the spec's defaults until asked.

## Owner decisions (28 Nov 2026, binding)

| # | Decision |
|---|---|
| P1 | Owner's words: "Keep files non-downloadable, no screenshot taking, no direct access to files through database or APIs and any other loopholes measured and protected and secured. Proactively measure, review and secure the earnalism platform from all angles." |
| P2 | Protection level **deter and trace, no new cost**. No paid DRM. The design says plainly that screenshots and screen recording cannot be blocked. Recorded in `docs/OWNER_TASKS.md:44` with the chosen controls: no direct file access, short-lived per-reader signed streams, **encrypted audio segments**, per-reader watermark and invisible marks, copy/print/download blocked in the reader, scraping limits. |
| P3 | Monitoring **daily and after each deploy**: a fresh session runs the monitor, fixes what it safely can on a branch (never deploys, never changes provider settings) and alerts the owner to anything that needs them. |
| P4 | The full attack-surface analysis and vulnerability scan runs separately on a frozen copy (`claude/security-analysis-20261128`); its findings become their own tasks. This design does not repeat that review. |
| P5 | Payments (Razorpay IN, Paddle US/GB) are being built from `docs/superpowers/plans/2026-11-28-paying-accounts-in-us-gb.md` now; tasks here are sequenced around it (plan, "Payments overlap"). |

### Claude's calls (reversible, within the approved design)

| # | Call | Why |
|---|---|---|
| C1 | Encrypted audio uses **HLS with AES-128 segment keys** (6 s segments), keys fetched per authorized session from the app; the browser plays it natively (Safari, iOS) or through a pinned, bundled `hls.js` light build. | P2 names encrypted segments. LLD §111 (`contracts/LLD.md:111`) already reserves "a separate manifest/segment implementation and acceptance decision"; P2 is that decision. Fits R2 + the existing redirect pattern (`library/audio_preview.py:86`); no new service. |
| C2 | Every private byte request goes **through an app URL that answers 307 to a 30-second R2 presigned URL** (playlist segments, reader packages, previews already do this). Django never streams media bytes. | Gives per-request session/device/rights checks, rate limits and an access ledger without breaking "do not proxy large files through Django" (`contracts/LLD.md:181`). |
| C3 | The SSR reader serves a **bounded window** of a unit (at most 60 blocks or 15,000 characters), with "Continue reading" to the next window. | A single-unit book is currently one full-text HTML response (`library/services.py:431-441`, `web/views.py:253`). S08 already allows "scroll/paginated" reading (`contracts/screen-contract-matrix.csv:9`). |
| C4 | Copy is **blocked**, not shortened: the clipboard receives a one-line notice with the title and the reader's reference code. Selection stays on, because notes and highlights need it (S08 "selection"; `client/reader.tsx:553-583`). | Follows P2 literally. Open question O3 asks whether short student quotations should be allowed. |
| C5 | Invisible text marks are **never inserted inside a paragraph**. They live in an `aria-hidden` folio element *between* paragraphs, built only from U+200B, U+2060 and U+2063. | Reader offsets, notes and highlights read paragraph `textContent` and rebuild paragraph children (`client/reader.tsx:95`, `:531`); Bengali needs U+200C/U+200D for conjuncts, so those are never used; search inside a paragraph and screen readers are unaffected. |
| C6 | The visible watermark shows **"Earnalism · ref XXXX-XXXX · 28 Nov 2026"**, not the reader's email or name. | A shared screenshot must not publish the reader's personal data; the reference resolves to the account through `trace_leak` only. |
| C7 | **No per-listener inaudible audio mark.** It needs a re-encode per listener or two pre-encoded variants of every segment (A/B marking): double storage and a custom packager. Audio leaks are traced through the access ledger (who received which chapter's key, when). | Honest limit under "no new cost". Revisit if a real audio leak happens. |
| C8 | Scraper response is graduated: **slow down (429), then a 24-hour soft hold, then an owner alert**. Holds expire on their own; staff are counted and alerted but never held. | Avoids locking out a fast honest reader; the owner decides anything permanent. |
| C9 | The monitor reads the app's own effective settings through a **probe-secret security summary endpoint** (`/api/v1/health/security`, same secret pattern as readiness) instead of reading Render environment values. | The app's real configuration is the truth; a Render key that can read secrets is not needed for flag checks. |
| C10 | Offline text/audio downloads and video downloads **stay off** (`MAISON_OFFLINE_TEXT_AUDIO`, `MAISON_VIDEO_DOWNLOAD` false; `config/settings.py:351-355`) and the monitor fails if either turns on, until the owner answers O1. | P1 says "non-downloadable"; the approved offline licence (`contracts/LLD.md:119-121`) is a downloaded copy. |

### Open questions for the owner

| # | Question | Default until answered |
|---|---|---|
| O1 | The approved design includes licensed offline reading/listening (24 h, `contracts/LLD.md:119`). "Keep files non-downloadable" conflicts with it. Keep offline off for good, or allow the in-app 24 h licence (bytes are on the device; it is a licence, not DRM)? | Off (C10). |
| O2 | The reading ledger and reference codes are personal data about reading behaviour. Retain 180 days (same as security logs, `docs/SECURITY_LOG_RETENTION_DECISION.md`) and add one paragraph to the privacy notice and terms (watermarking, copy protection, automated scraping pauses)? The copy goes through the payments plan's notice change (`PRIVACY_NOTICE_VERSION`, payments Task 10). | 180 days; ledger and marks built but **not switched on in production** until the notice ships. |
| O3 | Allow short quotations (up to 200 characters, with attribution and reference) for students, or keep copy fully blocked? | Fully blocked (C4). |
| O4 | Restrict `/admin/`, `/api/v1/staff/` and `/{en,bn}/staff/` at the Cloudflare edge to India (free WAF custom rule), or to your own IP if it is stable? | No edge rule; staff MFA (Task D1) still applies. |
| O5 | Encrypted audio stays inside Cloudflare R2's free monthly operations at today's traffic (about 300 reads per 30-minute chapter play; 10 M free reads ≈ 33,000 chapter plays a month). Beyond that R2 bills $0.36 per million reads. Accept that metered cost when traffic grows, with the monitor warning at 70% of the free allowance? | Accept, with the warning; no spending without your word at the warning. |
| O6 | The monitor needs read-only credentials (§9.3): a Neon API key (or the Neon connector), a read-only Render API key, a Cloudflare read token, a Paddle read-only key, the existing probe secret, and optionally a dedicated free test member. Create them through the secure credential form? | Checks needing a missing credential report `not_run`, never pass. |
| O7 | Alerts: push notification to your phone for every run that needs you, and email only if you ask? | Push only. |
| O8 | Audiobook films published publicly (YouTube) contain the whole narration; Maison's audio protection cannot cover a title whose full film is public. Keep films private/unlisted, or accept that for those titles? | Informational; no change here. |

## 2. Current state (studied 28 Nov 2026, commit 3e75dbe)

### 2.1 Where content lives and how it is served

| Item | Where | Observed |
|---|---|---|
| Book text | `library/models.py:129-142` (`Paragraph.text`, PostgreSQL) | Served by SSR `web/views.py:253` → `library/services.py:431` `get_reader_document`, **a whole unit per response**; reader packages (JSON per unit) are private R2 objects granted by `library/services.py:740` (1–10 units per grant). |
| Private objects | `library/storage.py:16-19` keys `revisions/…`/`exports/…`, UUID4 asset ids | Private bucket only; `private_url` presigns ≤120 s with `ResponseCacheControl=private, no-store` (`library/storage.py:66-73`); **no `ResponseContentDisposition`**. Presigned URLs are bearer URLs: anyone holding one can fetch until expiry. |
| Settings | `config/settings.py:279-307` | Production requires R2; private S3 endpoint and `r2.dev` refused as public hosts; public assets on a dedicated CDN host. |
| Full audio | `library/services.py:768-790` `media_grant` → `_signed_asset` (`:721-737`) | Returns the **presigned R2 MP3 URL itself**; the player sets `audio.src` to it (`client/player.tsx:198`). The whole chapter MP3 is fetchable by anyone who copies the URL within 120 s. Grants are user/device/rights-checked and rate-limited (`media_grant` 60/min, member+device+IP). |
| Audio previews | `library/audio_preview.py:77-110` | Separate ≤120 s/≤2 MiB object; app 307s to a presigned URL (the pattern reused by C2). |
| Film | `library/stream.py:187-210` | Cloudflare Stream signed JWT ≤120 s, `downloadable: False`, country access rule; iframe with `allowFullScreen` (`client/video.tsx:138`). Feature `video` off. |
| Offline | `reader/download_services.py`, `/api/v1/me/downloads*` | Licensed offline copies; feature `offline_text_audio` off. |
| Local transport | `library/views.py:233-277` | Development only, refused in production. |
| Caching | `operations/middleware.py:11-92`, `operations/cache.py:26-49` | Anything with cookies/Authorization is `private, no-store`, CDN `no-store`; only exact public catalog/cover/preview URLs can be edge-cached. |
| Service worker | `web/views.py:1005`, `static/maison/offline-worker.js` | Precaches public shell assets only; protected text is not precached (`contracts/LLD.md:121`). |
| robots/sitemap | `web/seo.py:203-218` | Disallows `/api/` (except covers), `/admin/`, `/en/staff/`; **not `/bn/staff/`**; reader pages carry `noindex` (`templates/web/base.html:4`). |
| Staff exports | `library/store_export.py:35` (Play Books export), `operations/management/commands/export_audiovisual_source.py`, `export_database.py` | Run as Render jobs; book exports write full text to a directory and are **not audited**. |
| Admin | `library/admin.py:82-91` | Paragraphs/assets editable only in draft; reached only via `/admin/` with staff MFA. |

### 2.2 Existing security controls

| Control | Where | Observed |
|---|---|---|
| Origin lock | `operations/middleware.py:156-171` | Constant-time `X-Maison-Origin` check; trusted country and client IP come only from the edge. |
| CSP | `operations/middleware.py:95-120` | No `unsafe-inline`; `frame-ancestors 'none'`; Razorpay/Stream hosts only when enabled. Paddle hosts are added by payments Task 3. **No `report-uri`, no `Permissions-Policy`, no `Cross-Origin-Resource-Policy`.** |
| Cookies/session | `config/settings.py:202-213` | `__Host-` cookies, Secure, HttpOnly session, SameSite Lax, HSTS 1 year (no includeSubDomains/preload), 14-day member sessions. |
| Device binding | `accounts/middleware.py:9-37` | Session bound to a device cookie hash and session epoch; staff idle timeout 30 min, staff device cookie 8 h. |
| Staff MFA | `accounts/middleware.py:39-57`, `config/settings.py:37` | Enforced for `/admin/` and `/api/v1/staff/` only. **`/{en,bn}/staff/review/` (`web/views.py:663-700`) decides publication review items without MFA.** |
| Rate limits | `core/rate_limits.py:10-111`, `contracts/openapi.yaml` `x-rate-policies` | Member and auth policies enforced. **`public_read` (120/min/IP) and `search` are defined but not enforced; SSR reader pages have no limit.** |
| Webhooks | `billing/views.py:84-96`, `billing/webhooks.py:11-15` | HMAC verified before parsing; dedupe on `X-Razorpay-Event-Id` with body-hash mismatch → 409. **The event-id header is not covered by Razorpay's signature**, so the same signed body under a new id is a new event row (processing is guarded by `maison_order_entitlement_once`, but it should not get that far). |
| Entitlements | `billing/models.py:111-114` | Unique per order, free once per revision, window and scope checks; payments Task 1 adds the paid-entitlement trigger. |
| Audit | `core/models.py:49-60` `AuditEvent` | Staff content actions audited; 180-day retention. |
| Security logs | `operations/security_events.py`, `docs/SECURITY_LOG_RETENTION_DECISION.md` | Redacted request events to stdout, archived 180 days in private R2. Not queryable by a monitor. |
| Database | `config/settings.py:125-200` | `verify-full` TLS, timeouts, pooled runtime, direct maintenance alias; read-only backup role exists. **Whether the runtime role is the schema owner is not enforced.** Neon Launch plan: no IP allow-list or protected branches (Scale features). |
| Secrets | `.gitignore`, `config/settings.py` | Env-only; production refuses weak/missing secrets. **CI has no secret scan, no dependency audit, no `check --deploy`; `requirements.lock` has no hashes; Actions pinned by tag** (`.github/workflows/checks.yml`). |

## 3. A — No direct file access

**A1. Private delivery hardening** (`library/storage.py`, `library/services.py`).
- `private_url` always sets `ResponseContentDisposition='inline'`; expiry per kind: reader package 30 s, HLS segment 30 s, piece manifest 30 s, preview ≤120 s (unchanged).
- A test walks every non-staff JSON endpoint's response for `storage_key`, `r2.cloudflarestorage.com` outside a grant `url`, bucket names, and `revisions/` paths; none may appear.
- Asset and revision ids stay UUID4; numeric ordinals never address content without an edition UUID.

**A2. Per-request authorized redirect for full audio** (applies to the current MP3 path; B4 reuses the same hop for segments).
- `POST /api/v1/media/grants` returns `transport: "app_redirect"` and a same-origin URL `/api/v1/media/play/{token}` instead of the presigned URL. `token` is `signing.dumps` of `{asset, user, device, revision, territory, exp}` (exp ≤ chapter duration + 15 min, capped by rights end), salt `maison-media-play`.
- `GET /api/v1/media/play/{token}` requires the same signed-in user and device (cookie-bound, `accounts/middleware.py:13-16`), re-runs `authorize_revision` and the hold check (B2), records the ledger, then answers `307` to a 30-second presigned URL. Range requests repeat this hop, so a copied app URL fails outside the session, and a copied R2 URL dies in 30 s.
- Residual: within 30 s a determined user can fetch the whole MP3 from the R2 URL. B4 closes that by never having a whole MP3 on the playback path.

**A3. Bounded reader windows.** `get_reader_document(user, edition_id, unit_id, territory, start_anchor=None)` returns at most 60 blocks or 15,000 characters from the start anchor, plus `next_anchor_id`. The SSR page renders the window and a "Continue reading" link (`?anchor=`); existing `anchor`/`offset` restore keeps working. The SSR reader route counts against `member_read` (180/min) through `core/rate_limits.py` `_policy_path`, and every window is recorded in the ledger (B2). Package grants are unchanged in shape (1–10 units) but each grant is ledger-recorded.

**A4. Staff exports gated and audited.** `store_export` and `export_audiovisual_source` require `--reason`, refuse output outside `MAISON_EXPORT_ROOT` (default `.local/exports`), write an `AuditEvent('content.export', …)` with edition, revision, byte count and SHA-256 of the output, and print the audit id. The admin keeps paragraph text visible only to staff with MFA (already true).

**A5. Least-privilege database access.** New `configure_runtime_role` command (direct connection, owner role) creates/updates `maison_app` with `CONNECT`, `USAGE` on `public`, `SELECT/INSERT/UPDATE/DELETE` on all tables and `USAGE` on sequences, no `CREATE`, no ownership; default privileges follow new tables. Migrations keep running as the owner role through the Render pre-deploy command (as in `docs/evidence/release-20261125-revenue-phases-5-9.md`). `check_runtime_role` (used by readiness and the monitor summary) reports `runtime_role_is_owner: false`. Root rotates `DATABASE_URL` to the new role (Neon role creation is free). Backups stay in the separate private bucket with the existing read-only role; app credentials cannot delete backups (unchanged). Neon IP allow-list and protected branches are **not available on the Launch plan**; the monitor reports them as `not_available_on_plan`, not as passes.

## 4. B — Download deterrence

**B1. Enforce the public rate policies.** `MemberRateLimitMiddleware` also applies `public_read` (120/min/IP) to `/api/v1/content/previews/*`, `/api/v1/content/audio-previews/*` and anonymous SSR reader/preview pages, and `search` (30/min, IP + member) to `/api/v1/catalog`, `/api/v1/search` and `/{locale}/search/`. Exceeding gives the existing 429 problem or the readable SSR page.

**B2. Access ledger, scraper signals and soft holds** (`reader/protection.py`, `reader/models.py`).
- `ContentFetch(user, device, kind, edition_id, revision_id, unit_id, ordinal, chars, at)`, kinds `reader_window`, `package_grant`, `media_grant`, `media_key`. HLS segments are not logged one by one (only the key fetch and playlist).
- `record_fetch(...)` runs in the same request, counts recent rows (index `(user, at)`) and applies:

| Signal | Slow down (429, Retry-After) | Hold 24 h + alert |
|---|---|---|
| S1 reader windows per 30 min | > 20 | > 40 |
| S2 distinct editions with full-text windows per 24 h | — | > 30 |
| S3 devices fetching content in 15 min | — | > 3 (alert only) |
| S4 consecutive in-order windows/units with median gap < 10 s | — | ≥ 15 |
| S5 media grants + key fetches per hour | > 90 | > 180 |

Thresholds are module constants (a human reads about 250 words a minute; one window is ≤15,000 characters). A hold (`ContentHold`) makes reader windows, package grants, media grants and key fetches answer `429 content_hold` ("Reading is paused on this account for a while. If this is a mistake, contact support."). Staff are counted and alerted, never held. One `security_alert` outbox job per user per signal per 24 h emails `SECURITY_ALERT_EMAIL` through the existing SMTP sender. `release_content_hold` (command) lifts a hold with an audit event. Ledger and holds are switched on by `MAISON_CONTENT_LEDGER` (default false in production until O2).

**B3. Reader and player deterrents** (labelled deterrents in code comments).
- Reader: `copy`/`cut`/`dragstart` on `#reading-text` are cancelled and the clipboard gets `«Copying is turned off for this book.» — {title}, Earnalism · ref {code}`; selection, notes and highlights keep working. `@media print` hides the reading text and shows a one-line notice; `contextmenu` is left alone on text (browser translation and spell tools need it).
- Player: `<audio controlsList="nodownload noremoteplayback" disableRemotePlayback>` and `contextmenu` cancelled on the audio element; video: `contextmenu` cancelled on the overlay; Stream already refuses downloads (`library/stream.py:203`).
- Accessibility check: screen readers, zoom, reader themes, keyboard selection and notes unchanged; the cost is that a reader cannot paste text into a translator (O3).

**B4. Encrypted HLS audio** (C1).
- Preparation (inside `attach_audiovisual_audio`, which already uploads chapter MP3s with ffmpeg in the image): ffmpeg segments the verified chapter into 6 s MPEG-TS/AAC-in-MP3 segments encrypted with AES-128; key = first 16 bytes of `HMAC-SHA256(MAISON_MEDIA_KEY_SECRET, asset_id + ":" + key_version)`, IV = segment sequence number (HLS default). Segments go to `revisions/{revision}/hls/{asset}/{n:05}.ts` with `put_private_file`; a private JSON manifest (`kind='audio_hls_manifest'`, like offline piece manifests at `library/storage.py:268-293`) lists each segment's duration, bytes and SHA-256 and the total equals the chapter's measured duration. The original MP3 stays private for offline (if O1 allows) and re-preparation.
- Playback: `POST /api/v1/media/grants` returns `transport: "hls_aes128"` and `url: /api/v1/media/playlists/{token}.m3u8`. The app renders the playlist per request: `#EXT-X-KEY:METHOD=AES-128,URI="/api/v1/media/keys/{token}"` and segment URIs `/api/v1/media/segments/{token}/{n}`; each segment request is authorized like A2 and 307s to a 30 s presigned URL; the key request returns the 16 bytes `private, no-store`, ledger-recorded and rate-limited (S5).
- Player: native HLS when `audio.canPlayType('application/vnd.apple.mpegurl')`, else `hls.js` (exact pinned version, light build, bundled by `client/build.mjs`; CSP unchanged because everything is same-origin plus the existing R2 host; `media-src blob:` already allowed). Position, speed, chapter switching and text/audio switching keep using times; timing maps are unaffected.
- What it buys: there is no whole-chapter file on the playback path; copying needs the key plus 300 segments and session cookies. What it does not: a technical user can still reassemble the audio, and anything playing through the speakers can be recorded.
- Cost and complexity: storage roughly the same again per chapter (the MP3 is kept); R2 free tier covers today's traffic (O5); about one app request per 6 s per listener; a new npm dependency and a new preparation step with its own tests; offline audio is unchanged.

## 5. C — Traceability

**C1. Reference codes.** `TraceMark(code, user, device, issued_on)`, unique `(user, device, issued_on)` and unique `code`; `code` is 40 random bits shown as Crockford base32 `XXXX-XXXX`. `reader.trace.code_for(user, device)` returns today's code, creating it once. Retention 180 days (O2).

**C2. Marks.**
- Visible: a folio line in the reader margin (fixed, bottom of the paper) and repeated every 8 blocks as a centered folio between paragraphs: DM Sans 0.75rem, `--ink-soft` at 0.55 opacity, `letter-spacing .08em`, `aria-hidden="true"`, `user-select: none`, text "Earnalism · ref XXXX-XXXX · 28 Nov 2026". It reads as a page folio, matching the bound-book design (`DESIGN.md`), and survives cropping better than a single margin line. Player and film pages show the same line under the media; the film page lays a slowly drifting, 12% opacity line over the video in a wrapper element (pointer-events none).
- Film fullscreen: the iframe loses `allowFullScreen`; a Maison fullscreen button fullscreens the wrapper so the overlay stays on top. Stream's own fullscreen control is hidden by that permission.
- Invisible: each between-paragraph folio also carries `U+2063` + 48 bits (code + CRC-8) as `U+200B`=0 / `U+2060`=1 + `U+2063`, inside the same `aria-hidden` element (C5). Clipboard notices (B3) carry the visible code.
- Not marked: anonymous previews (no account), audio (C7), Stream bytes (overlay only).

**C3. `python manage.py trace_leak`.** Inputs: `--text FILE` (finds invisible frames and visible `ref` codes), `--code XXXX-XXXX` (typed from a screenshot), `--paragraph FILE` (no marks: matches paragraph text to edition/revision/anchor, then lists accounts whose ledger shows that unit window in `--since/--until`, ranked by volume). Output JSON: matched codes, account `public_id`, device id, issued day, ledger rows; email only with `--reveal-email`, which writes an `AuditEvent('security.trace_reveal')`. Audio leaks: `--asset UUID --since --until` lists accounts that fetched that chapter's key.

## 6. D — Payments, accounts and APIs (items not covered by the payments plan or the parallel analysis)

The parallel analysis may report some of these too; the orchestrator merges duplicates.

- **D1 Staff MFA everywhere privileged.** `StaffMFAMiddleware` treats `^/(en|bn)/staff/` as privileged (review decisions and cover previews).
- **D2 Razorpay replay.** Dedupe also on `(provider, body_sha256)` (unique constraint; a signed body under a new event-id header is the same event), and reject events whose payload `created_at` is older than 72 h with `400 webhook_too_old` (Razorpay retries for 24 h; reconciliation by GET remains the authority). Paddle's signed timestamp, 300 s tolerance and `event_id` dedupe are payments Task 3.
- **D3 Headers and reporting.** `Permissions-Policy: camera=(), microphone=(), geolocation=(), usb=(), payment=(self)` plus provider hosts when their payment flag is on; `Cross-Origin-Resource-Policy: same-origin` on private responses (`cross-origin` on public covers); CSP `report-uri /api/v1/security/csp-reports` and `Reporting-Endpoints`; the report endpoint accepts ≤8 KiB, keeps only directive + blocked origin (no paths, no queries), counts per day (`CspReportCount`) and is IP-rate-limited. Robots adds `/bn/staff/`, `/*/read/`, `/*/listen/`, `/*/watch/`, `/*/vault/`.
- **D4 Staff sign-in alert.** A staff sign-in from a new device queues a `security_alert` to the owner.
- **D5 Supply chain.** CI runs the monitor's secret scanner on the tree, `pip install --require-hashes` from a hashed `requirements.lock`, Actions pinned by commit SHA, `.github/dependabot.yml` (pip, npm, actions; weekly). GitHub secret scanning and push protection for private repositories are paid (GitHub Secret Protection) and are not bought.
- **Already covered elsewhere:** Paddle webhook verification, idempotency and the paid-entitlement trigger (payments Tasks 1, 3, 5); Paddle CSP hosts (payments Task 3); magic-link/login/registration limits (`core/rate_limits.py:61-80`, existing).
- **Review points handed to the parallel analysis (not tasks here):** outbound fetches in `library/book_import_client.py`, `operations/management/commands/intake_wikisource.py` and `library/stream.py:109` (SSRF: fixed hosts, redirects, timeouts); image decoding in `library/cover_renditions.py` (decompression bombs, `Image.MAX_IMAGE_PIXELS`); staff uploads `library/views.py:337-379` (type/extension/size checks exist); allauth Google callback; annotation quote length; `HEALTH_PROBE_SECRET` defaulting to `SECRET_KEY` locally only.

## 7. Monitor data the app exposes

`GET /api/v1/health/security` (C9), authorized exactly like readiness with `HEALTH_PROBE_SECRET` in constant time, `private, no-store`, no personal data:

```json
{"schema_version":1,"commit":"<sha>","static_release_id":"<sha256>","environment":"production",
 "debug":false,"features":{"audio":false,"video":false,"offline_text_audio":false,"video_download":false},
 "free_access":true,"razorpay":{"enabled":false,"mode":"test"},"paddle":{"enabled":false,"environment":"sandbox"},
 "security_event_logging":true,"staff_mfa_required":true,"media_storage":"r2","content_ledger":false,
 "runtime_role_is_owner":false,"pending_migrations":0,
 "staff":{"active":2,"without_confirmed_mfa":0},
 "last_24h":{"rate_limited":{"member_read":0,"public_read":3},"content_holds_new":0,"content_holds_active":0,
             "webhook_signature_failures":0,"csp_reports":{"script-src https://example.test":1},"security_alerts_pending":0}}
```

## 8. Alerts the owner receives

Push notification (O7) and the run's final message, at most 12 lines:

```
Earnalism security — 29 Nov 2026 daily — score 92 (was 96)
Needs you:
1. [high] Dependabot: Django 5.2.19 has a security fix in 5.2.20. Fix is on branch security-monitor/2026-11-29 (PR #81, tests passed). Say "merge and deploy #81".
2. [medium] Neon: role maison_app can CREATE in public. Run configure_runtime_role (Root) — no cost.
Fixed on a branch: robots.txt now disallows /bn/staff/ (PR #81).
Watching: 3 CSP reports for https://cdn.paddle.com (sandbox only).
Report: docs/evidence/security-monitor-2026-11-29.json
```

Content-hold alerts (B2) are separate, immediate emails from the app: account public id, signals, counts, hold expiry, and the `release_content_hold` command.

## 9. E — The monitoring skill

### 9.1 Layout

```
skills/earnalism-security-monitor/
  SKILL.md                       name, when to use, run steps, stop conditions, autofix policy
  references/checks.md           every check: id, area, severity, host, credential, pass rule
  references/baseline.json       expected values (headers, CSP directives, flags, robots, roles, hosts)
  references/alerts.md           alert format and wording rules (plain words, exact next action)
  references/autofix.md          what may be fixed on a branch, what never
  references/hosts-and-credentials.md
  references/after-deploy.md
  scripts/monitor.py             CLI: --trigger daily|after_deploy|manual [--deploy-id] [--offline] [--out]
  scripts/esm/{http.py,live.py,providers.py,repo.py,secrets.py,report.py,baseline.py,autofix.py}
  scripts/tests/test_*.py        stdlib unittest; all network replaced by recorded fixtures
.agents/skills/earnalism-security-monitor/   byte-identical mirror (as earnalism-audiovisual)
```

Standard library only (`urllib`, `ssl`, `http.client`, `json`, `hmac`); optional tools (`pip-audit`, `npm`, `gh`) are detected and reported `not_run` when absent. A test asserts the mirror is byte-identical (pattern: `skills/earnalism-audiovisual/software/tests/test_skill_files.py`), and CI runs the tests (`.github/workflows/checks.yml`).

### 9.2 Checks

| Area | Check (id) | Pass rule (from `baseline.json`) |
|---|---|---|
| Live | `tls.cert` | Valid chain for theearnalism.com and assets host, ≥14 days left, TLS ≥1.2 |
| Live | `headers.core` | HSTS ≥31536000, nosniff, Referrer-Policy, X-Frame-Options DENY, Permissions-Policy, CORP on private |
| Live | `headers.csp` | Directive set equals baseline (Paddle/Razorpay hosts only when the summary says enabled); no `unsafe-inline`/`unsafe-eval`; `frame-ancestors 'none'` |
| Live | `cookies` | `__Host-` names, Secure, HttpOnly session, SameSite Lax |
| Live | `robots.sitemap` | Robots disallows the baseline paths; sitemap lists only `/titles/` and hub URLs, no `/read/`, `/staff/`, drafts |
| Live | `access.anonymous` | Anonymous manifest/grant/play/key/segment/local-asset calls → 401/403/404; preview `full_content_included:false`; reader page for a non-preview unit returns preview text only |
| Live | `access.origin_bypass` | Render origin host without origin header → 403 `origin_forbidden` |
| Live | `access.private_bucket` | Anonymous GET to the private S3 endpoint → 400/403 |
| Live | `grant.expiry` (needs test member) | Grant → play URL works in-session, fails without cookies; presigned target dead after 35 s; reader window ≤ limits |
| Live | `ratelimit.respond` | Six failed sign-ins for the reserved monitor identity → 429 with `RateLimit-*`; one public_read burst → 429 |
| App | `summary.flags` | Summary equals baseline: debug false, offline/video download off (C10), free access/payment modes as expected, logging on, MFA required, R2, runtime role not owner, 0 pending migrations, staff without MFA 0 |
| App | `summary.activity` | Holds, webhook signature failures, CSP reports, pending alerts above thresholds → finding |
| Render | `render.deploy` (read key) | Latest deploy live, commit equals `origin/main` or the stated deploy id; auto-deploy off; no suspended service |
| Neon | `neon.roles` | Only baseline roles; runtime role not owner; backup role read-only |
| Neon | `neon.endpoints` | Pooler on, no unexpected endpoints/branches with compute; IP allow / protection → `not_available_on_plan` on Launch |
| Cloudflare | `cf.zone` (read token) | SSL Full (strict), min TLS 1.2, origin-header transform rule present (value never read), cache rules match baseline |
| Payments | `pay.razorpay` | Summary mode matches baseline; key prefix `rzp_test_` while not live-approved (from summary, not secrets) |
| Payments | `pay.paddle` (read key) | Environment matches baseline; notification destination is `https://theearnalism.com/api/v1/webhooks/paddle`, active, expected events only |
| GitHub | `gh.ci` | Last `main` run of `Local-first application checks` succeeded |
| GitHub | `gh.alerts` | Open Dependabot alerts: none high/critical; code/secret scanning reported `not_enabled` if absent |
| GitHub | `gh.branch` | `main` requires the CI check (reported if not) |
| Repo | `repo.secrets` | Secret scanner finds nothing in tracked files (patterns: `rzp_live_`, `rzp_test_` with secret, `pdl_`, `AGE-SECRET-KEY-1`, private-key blocks, `postgres://…:…@`, Cloudflare/Render/Neon token shapes) |
| Repo | `deps.python` | `pip-audit -r requirements.lock` no known vulnerabilities (network); offline → `not_run` + list of lock changes since baseline |
| Repo | `deps.node` | `npm audit --omit=dev --audit-level=high` clean (network); offline → `not_run` |
| Repo | `django.deploy` | `manage.py check --deploy` under a synthetic production env (fake values) has only baseline-accepted warnings |
| Repo | `repo.sw` | Service worker never caches `/api/`, `/read/`, `/listen/`, `/watch/` |
| Cost | `cost.r2_ops` (Cloudflare token with analytics read) | R2 Class B operations under 70% of the free tier (O5) |

### 9.3 Hosts and credentials (for the orchestrator to request)

| Need | Hosts | Credential | Without it |
|---|---|---|---|
| Live checks | `theearnalism.com`, `assets-maison.theearnalism.com`, `reo-earnalism-maison-qa.onrender.com`, `<account>.r2.cloudflarestorage.com` | none | — |
| App summary | `theearnalism.com` | existing `HEALTH_PROBE_SECRET` (header) | `summary.*` not_run |
| Grant expiry | `theearnalism.com` | dedicated free test member (email + password), not staff | `grant.expiry` not_run |
| Render | `api.render.com` | read-only API key | `render.*` not_run |
| Neon | `console.neon.tech` | Neon API key (read) or the Neon connector | `neon.*` not_run |
| Cloudflare | `api.cloudflare.com` | token: Zone Read, Zone Settings Read, Analytics Read (no R2 object access) | `cf.*`, `cost.*` not_run |
| Paddle | `api.paddle.com`, `sandbox-api.paddle.com` | read-only API key | `pay.paddle` not_run |
| GitHub | `api.github.com` | the session's GitHub access (`gh`) | `gh.*` not_run |
| Dependencies | `pypi.org`, `files.pythonhosted.org`, `api.osv.dev`, `registry.npmjs.org` | none | `deps.*` not_run |

The probe's own country must be a service territory; otherwise the edge answers `service_region_unavailable` and the monitor reports `probe_region_unavailable` instead of failing every live check.

### 9.4 Report, score and baseline

`docs/evidence/security-monitor-<YYYY-MM-DD>[-after-deploy-<dep id>].json`:

```json
{"schema_version":1,"run_id":"<uuid4>","trigger":"daily","started_at":"…Z","finished_at":"…Z",
 "commit":"<main sha>","live_commit":"<summary commit>","deploy_id":null,
 "score":92,"previous_score":96,"counts":{"pass":31,"fail":2,"not_run":3,"error":0},
 "checks":[{"id":"headers.csp","area":"live","severity":"high","status":"pass","summary":"…","evidence":{…},
            "needs":{"host":"theearnalism.com","credential":null}}],
 "alerts":[{"severity":"high","text":"…","action":"…"}],
 "autofix":{"branch":"security-monitor/2026-11-29","pr":81,"changes":["requirements.lock: django 5.2.19→5.2.20"],"tests":"passed"}}
```

Score = 100 − Σ(failed: critical 25, high 10, medium 4, low 1), floor 0; `not_run` does not score but is listed. Evidence is redacted: no cookies, tokens, presigned queries, environment values outside the summary's booleans/modes, emails. `baseline.json` changes only through a reviewed PR; the monitor never edits it.

### 9.5 Safe fixes (on a branch only)

Allowed, each with the full PostgreSQL test suite passing: dependency patch/minor bumps that close a reported advisory (lock files only, no major versions); restoring a robots/header/CSP value to the baseline when a test in this plan defines it; removing a newly committed secret from the working tree **and** alerting the owner to rotate it (history is never rewritten; no force push). Branch `security-monitor/<date>`, a draft PR, never merged by the monitor.

Never: deploys, merges, Render/Neon/Cloudflare/GitHub/Razorpay/Paddle setting changes, credential creation or rotation, baseline edits, publication or content changes, data deletion.

## 10. F — Scheduling

- **Daily:** one scheduled task (fresh session each run) at 09:41 IST (`CRON_TZ=Asia/Kolkata 41 9 * * *`, outside the busy 6–9 AM Pacific window), push notifications on, in an environment allowing the §9.3 hosts. The prompt (verbatim, set by Root in Task F2):

> Run the Earnalism security monitor. Read AGENTS.md, then skills/earnalism-security-monitor/SKILL.md and follow it exactly: `python3 skills/earnalism-security-monitor/scripts/monitor.py --trigger daily --out docs/evidence/`. Fix only what references/autofix.md allows, on branch security-monitor/<today's UTC date>, run the stated tests, push the branch and open a draft PR. Never deploy, merge, or change Render, Neon, Cloudflare, GitHub, Razorpay or Paddle settings. Commit the report on the same branch. End with the alert text from references/alerts.md; if nothing needs the owner, say "No action needed" and the score.

- **After each deploy:** Root's release procedure (new `docs/RELEASE_CHECKLIST.md`, Task F1; deploys are recorded in `docs/evidence/release-*.md`) fires the same scheduled task within 15 minutes of the deploy going live, passing `after_deploy <dep-id> <commit>` as the extra message, and records the score in the release record. A critical finding after a deploy is reported to the owner with the previous image/static release as the rollback option; the monitor does not roll back.

## 11. Testing

Every Django task runs on PostgreSQL 18: `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_sec_<task> DATABASE_URL='postgres://maison@127.0.0.1:55433/maison?sslmode=disable' .venv/bin/python manage.py test <labels> --noinput`. Client changes run `npm run check` and `npm run build`. Skill tests run with `python -m unittest discover` and no network. Local tests never certify R2, Cloudflare, Stream, Neon roles or live headers; those are certified by the first monitor run after deploy.
