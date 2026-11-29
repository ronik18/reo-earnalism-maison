# Content Protection and Security Monitor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make every Earnalism book text, audio and film byte reachable only through a per-request authorization check, deter copying and downloading in the reader and players, make every leak traceable to an account, and run a security monitor daily and after each deploy that fixes safe items on a branch and alerts the owner to the rest — with no new paid service.

**Architecture:** Everything stays inside the one Django app plus the existing R2/Stream/Cloudflare setup. Private bytes are reached through same-origin app URLs that check session, device, rights and holds on every request and answer 307 to a 30-second R2 presigned URL (the existing preview pattern); full audio becomes AES-128 HLS segments. A `reader` access ledger drives scraper signals and soft holds; `reader.trace` issues per-account/device/day reference codes used by visible folios and invisible marks; `trace_leak` resolves leaks. The monitor is a standard-library skill under `skills/earnalism-security-monitor/` that reads a probe-secret security summary from the app plus read-only provider APIs, writes `docs/evidence/security-monitor-<date>.json`, and runs from a daily scheduled task.

**Tech Stack:** Python 3.13, Django 5.2, PostgreSQL 18 (local 55433 for tests), ffmpeg (already in the image), `cryptography`/`hmac` (already locked), React/TypeScript islands built by `client/build.mjs`, `hls.js` (new, pinned, light build), stdlib-only monitor scripts.

**Spec:** `docs/superpowers/specs/2026-11-28-content-protection-and-security-monitor-design.md` (owner decisions P1–P5; Claude's calls C1–C10; open questions O1–O8).

## Global Constraints

- Owner decisions 28 Nov 2026: deter and trace, **no new cost**, no paid DRM; screenshots/screen recording cannot be blocked and no copy may claim otherwise; monitor daily + after each deploy, fixes only on a branch, never deploys or changes provider settings.
- The parallel attack-surface analysis (`claude/security-analysis-20261128`) owns vulnerability findings; do not re-run it here. Merge duplicates with its tasks.
- Django never streams media bytes in production: app endpoints answer `307` to an R2 presigned URL (≤30 s for packages/segments/manifests, ≤120 s previews). Local transports stay loopback-only.
- No API, page or bootstrap returns a storage key, bucket name, private S3 host (outside a grant `url`), or a whole multi-window unit.
- Invisible marks use only U+200B, U+2060, U+2063, inside `aria-hidden` elements **between** paragraphs. Never U+200C/U+200D, never inside a `[data-anchor]` element.
- Visible watermark text is `Earnalism · ref XXXX-XXXX · <d Mon yyyy>`; never an email or name.
- Offline text/audio and video downloads stay off (`MAISON_OFFLINE_TEXT_AUDIO`, `MAISON_VIDEO_DOWNLOAD` false) until owner question O1 is answered.
- `MAISON_CONTENT_LEDGER` defaults to false in production until the privacy/terms paragraph (O2) ships; tests set it true.
- Holds: slow down first (429 + `Retry-After`), then a 24 h `ContentHold`, then one alert per user per signal per 24 h. Staff are counted and alerted, never held.
- Every user-facing string goes through `web/i18n.py` in English and Bengali.
- Secrets only via Render environment or the secure credential form; never in chat, repository, evidence, test fixtures or monitor output. Monitor evidence is redacted (no cookies, tokens, presigned queries, emails, env values beyond summary booleans/modes).
- Monitor: standard library only; optional tools (`pip-audit`, `npm`, `gh`) detected; a missing host or credential gives `not_run`, never `pass`. Only GET requests to providers; an allowlist in code refuses anything else.
- Monitor safe fixes: lock-file patch/minor bumps closing an advisory, restoring a baseline robots/header/CSP value that a test here defines, removing a newly committed secret from the working tree (plus owner alert to rotate). Never deploy, merge, force-push, rewrite history, edit `baseline.json`, change provider settings or content.
- Lane ownership (AGENTS.md): Media/commerce = `billing/`, `library/`, `learning/`; Backend = `accounts/`, `reader/`, `core/`; Frontend = `client/`, `web/`, `templates/`, `static/`; Root = `config/`, `contracts/`, `operations/`, `docs/`, `skills/`, `.agents/`, `.github/`, dependencies and **all commits**. Send interface changes to the owning lane before editing.
- Payments overlap: a file marked **[PAY Tn]** is also edited by `docs/superpowers/plans/2026-11-28-paying-accounts-in-us-gb.md` Task n. Rebase onto the payments change and edit only the named functions/lines; never reformat a shared file.
- Test command (`$TEST <labels>`): `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_sec_<task> DATABASE_URL='postgres://maison@127.0.0.1:55433/maison?sslmode=disable' .venv/bin/python manage.py test <labels> --noinput`, a distinct `MAISON_TEST_DB_NAME` per concurrent run (e.g. `maison_test_sec_a1`).
- After any model change: `.venv/bin/python manage.py makemigrations --check --dry-run` → "No changes detected".
- Client tasks also run `npm run check && npm run build`.
- Commit trailer (root commits): `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_018ZyitBaCYZfmR3M6bDQBkv`.

## Payments overlap (for sequencing)

| File | This plan | Payments plan | Rule |
|---|---|---|---|
| `config/settings.py` | B2, B4, C1, D3 (new settings only, appended block) | T3, T10 | After payments T3 and T10; append a `# Content protection` block at the end, no edits above it |
| `operations/middleware.py` | D3 (`content_security_policy` report directive, new `permissions_policy`) | T3 (Paddle hosts) | After T3 |
| `web/views.py` | A3 (`reader`), C2 (`reader`, `player`, `video` bootstraps) | T9 (`pass_page`) | Different functions; rebase after T9 if both open |
| `web/i18n.py` | A3, B2, B3, C2 (new keys only, appended) | T9 | Append keys; rebase after T9 |
| `web/legal.py` | G1 (privacy/terms paragraph, O2) | T10 | After T10 |
| `billing/views.py`, `billing/webhooks.py` | D2 (`webhook`, `receive_event`) | T3 (`paddle_webhook`), T5 | After T5 |
| `billing/migrations/` | D2 `0018_payment_event_body_unique` | T1 `0016`, T2 `0017` | After T2; depends on `0017` |
| `contracts/openapi.yaml`, `contracts/runtime-config.json` | G1 | T11 | After T11 |
| `docs/APPROVED_BASELINE.md`, `docs/OWNER_TASKS.md`, `docs/IMPLEMENTATION_STATUS.md` | G1 | T11 | After T11 |

No other file in this plan is touched by the payments plan.

## Review Focus

1. A copied `/api/v1/media/play/{token}`, playlist, segment or key URL replayed without the session cookie, from another account, on a revoked device, after rights withdrawal or during a hold: 403/404/429, never a 307. Tests `test_play_url_refuses_other_user_and_revoked_device` (A2) and `test_segment_and_key_refuse_without_session` (B4).
2. A single-unit book: no response contains more than one window (60 blocks / 15,000 characters). Test `test_single_unit_book_is_windowed` (A3).
3. Marks never change paragraph `textContent`, offsets, notes, highlights, Ctrl+F inside a paragraph, or Bengali conjuncts. Tests `test_marks_live_outside_anchor_elements` (C2) and client `reader marks keep anchor text and offsets` (C2).
4. A fast but human reader (one window a minute for an hour) is never slowed or held; a bot (40 windows in 10 minutes) is held once and alerted once. Tests `test_human_pace_never_slowed` and `test_bot_pace_holds_once_and_alerts_once` (B2).
5. The monitor never sends a non-GET to a provider, never writes a secret, and reports `not_run` when a credential is missing. Tests `test_provider_client_refuses_non_get`, `test_report_redacts_secrets`, `test_missing_credential_is_not_run` (E3, E5).

---

### Task A1: Private delivery hardening (Media/commerce)

**Files:**
- Modify: `library/storage.py` (`private_url`: `ResponseContentDisposition='inline'`; per-kind expiry ceiling)
- Modify: `library/services.py` (`_signed_asset` passes `max_seconds=30` for `reader_package`)
- Modify: `reader/download_services.py` (`_serialize` piece manifest URL ≤30 s) (Backend; send interface note)
- Test: `library/test_private_delivery.py`

**Interfaces:**
- `storage.private_url(key, expires_seconds=120, content_type=None)` unchanged signature; always sets `ResponseContentDisposition='inline'` and `ResponseCacheControl='private, no-store'`.
- New constant `library.storage.SHORT_GRANT_SECONDS = 30`.

- [ ] **Step 1: Write failing tests** (`library/test_private_delivery.py`, R2 client patched with `patch('library.storage._client')`):
  - `test_presign_is_inline_and_private`: captured `Params` include `ResponseContentDisposition='inline'` and `ResponseCacheControl='private, no-store'`.
  - `test_reader_package_grant_expires_in_30_seconds`: with `MEDIA_STORAGE_BACKEND='r2'` (override settings) a package grant presigns `ExpiresIn<=30`.
  - `test_public_dtos_never_carry_storage_locations`: for a live fixture edition, GET `/api/v1/home`, `/catalog`, `/catalog/editions/<id>`, `/catalog/editions/<id>/units`, `/content/previews/<rev>`, and signed-in `/content/manifests/<rev>`; assert the JSON text contains none of `storage_key`, `revisions/`, `r2.cloudflarestorage.com`, the bucket name.
- [ ] **Step 2: Run** `$TEST library.test_private_delivery` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST library.test_private_delivery library.tests library.test_stream reader.test_downloads` → PASS.
- [ ] **Step 5: Commit** (root) `git add library/storage.py library/services.py library/test_private_delivery.py reader/download_services.py && git commit -m "Content: inline private presigns, 30-second package grants, no storage locations in DTOs"`

### Task A2: Per-request authorized audio redirect (Media/commerce + Frontend)

**Files:**
- Modify: `library/services.py` (`media_grant` audio branch returns `transport='app_redirect'`, `url='/api/v1/media/play/<token>'`; new `play_token`, `resolve_play_token`)
- Modify: `library/views.py` (new `media_play`), `library/urls.py` (`media/play/<str:token>`)
- Modify: `client/media-state.ts` (`approvedAudioURL` accepts `app_redirect` same-origin `/api/v1/media/play/` only), `client/media-state.test.ts` (Frontend)
- Test: `library/test_media_play.py`

**Interfaces:**
- `library.services.play_token(user, asset, device_id, revision, territory, expiry) -> str` (`signing.dumps(..., salt='maison-media-play', compress=True)`), payload `{asset, user, device, revision, territory, exp}`; `exp = min(now + duration_ms/1000 + 900, access_ends(...))`.
- `library.services.resolve_play_token(request, token) -> Asset` raises `DomainError('invalid_grant',…,403)` on user/device/expiry mismatch; re-runs `authorize_revision(user, asset.revision, 'audio', 'read', territory)`. (B2 later adds the `reader.protection` hold check and ledger call here.)
- `GET /api/v1/media/play/<token>` → `307`, `Location` = `storage.private_url(key, 30, 'audio/mpeg')`, `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`; local backend → existing `_local_audio_stream`.
- Grant JSON keeps every existing field; `transport` gains value `app_redirect` (contract update in G1).

- [ ] **Step 1: Write failing tests** (`library/test_media_play.py`, audio fixture from `library/test_media_providers.py` helpers, `FEATURES['audio']=True`, R2 patched):
  - `test_grant_returns_same_origin_play_url`: `transport=='app_redirect'`, URL path starts `/api/v1/media/play/`, no `r2.cloudflarestorage.com` in body.
  - `test_play_redirects_in_session_with_30_second_presign`: same client GET → 307, captured `ExpiresIn==30`.
  - `test_play_url_refuses_other_user_and_revoked_device`: other signed-in member → 403; same member after `Device.revoked_at` set → 403 (session logged out → 401/403).
  - `test_play_refuses_after_withdrawal`: withdraw the revision, GET → 403/404.
  - `test_play_token_tampered_is_403`.
- [ ] **Step 2: Run** `$TEST library.test_media_play` → FAIL.
- [ ] **Step 3: Implement** server side; Frontend lane updates `approvedAudioURL` (same expiry/sha/duration checks; `app_redirect` requires `url.origin===page.origin && url.pathname.startsWith('/api/v1/media/play/')`) with cases in `client/media-state.test.ts`: accepts same-origin play URL; rejects cross-origin `app_redirect`; rejects `r2_s3_presigned` when not https.
- [ ] **Step 4: Run** `$TEST library.test_media_play library.test_media_providers library.test_audio_preview web.tests` → PASS; `npm run check && npm run build` → PASS.
- [ ] **Step 5: Commit** `git add library/ client/media-state.ts client/media-state.test.ts && git commit -m "Audio: per-request authorized play URL with 30-second redirect"`

### Task A3: Bounded reader windows and SSR rate limit (Media/commerce + Frontend + Backend)

**Files:**
- Modify: `library/services.py` (`get_reader_document(..., start_anchor=None)` returns a window + `next_anchor_id`; constants `READER_WINDOW_BLOCKS=60`, `READER_WINDOW_CHARS=15000`)
- Modify: `web/views.py` (`reader` passes `request.GET.get('anchor')`, sets `bootstrap['next_window_url']`) **[PAY T9: different function]**
- Modify: `templates/web/reader.html` ("Continue reading" link when `document.next_anchor_id`)
- Modify: `web/i18n.py` (key `continue_reading` EN/BN, appended) **[PAY T9]**
- Modify: `core/rate_limits.py` (`_policy_path`: `/(en|bn)/read/<uuid>/<uuid>/` GET → `/api/v1/content/manifests/{id}` policy `member_read`)
- Test: `library/test_reader_window.py`, `core/test_reader_rate_limit.py`

**Interfaces:**
- `get_reader_document` return adds `window: {start_anchor_id, next_anchor_id|None, blocks, chars}`; the first window starts at the unit's first paragraph; a `start_anchor` not in the unit → first window.
- A window never splits a paragraph; a single paragraph longer than 15,000 characters is its own window.

- [ ] **Step 1: Write failing tests:**
  - `library/test_reader_window.py`: `test_single_unit_book_is_windowed` (a 150-paragraph single-unit fixture → 3 windows, each ≤60 blocks/≤15,000 chars, chained by `next_anchor_id`); `test_window_starts_at_anchor`; `test_unknown_anchor_starts_at_beginning`; `test_long_paragraph_is_own_window`; `test_rendered_page_has_continue_link` (signed-in GET `/en/read/<e>/<u>/` contains `continue_reading` text and `?anchor=<next>`; HTML has ≤60 `data-anchor` elements).
  - `core/test_reader_rate_limit.py`: `test_ssr_reader_counts_against_member_read` (181st GET in a minute → 429 readable page).
- [ ] **Step 2: Run** `$TEST library.test_reader_window core.test_reader_rate_limit` → FAIL.
- [ ] **Step 3: Implement.** Keep `anchor`/`offset` restore: when `anchor` is in a later window, render that window.
- [ ] **Step 4: Run** `$TEST library.test_reader_window core.test_reader_rate_limit reader web library.tests` → PASS; `npm run check && npm run build` → PASS.
- [ ] **Step 5: Commit** `git add library/services.py library/test_reader_window.py web/views.py web/i18n.py templates/web/reader.html core/rate_limits.py core/test_reader_rate_limit.py && git commit -m "Reader: bounded windows per response and member rate limit on SSR reading"`

### Task A4: Audited staff content exports (Media/commerce + Root)

**Files:**
- Modify: `library/store_export.py`, `library/management/commands/store_export.py` (`--reason` required, output under `settings.MAISON_EXPORT_ROOT`, `AuditEvent('content.export')`)
- Modify: `operations/management/commands/export_audiovisual_source.py` (same) (Root)
- Modify: `config/settings.py` (`MAISON_EXPORT_ROOT`, appended block) **[PAY T3/T10: append only]**
- Test: `library/test_store_export_audit.py`, `operations/test_export_audit.py`

**Interfaces:**
- `library.store_export.audit_export(actor, kind, edition, revision, path) -> AuditEvent` with `detail={'reason','bytes','sha256','revision_id'}`; actor is the staff user named by `--actor-email` (must be active staff with `library.publish_revision`).

- [ ] **Step 1: Write failing tests:** `test_export_requires_reason`, `test_export_refuses_outside_export_root` (`--out /tmp/x` → `CommandError`), `test_export_writes_audit_with_hash` (one `AuditEvent` with output SHA-256), same three for `export_audiovisual_source`.
- [ ] **Step 2: Run** `$TEST library.test_store_export_audit operations.test_export_audit` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST library.test_store_export_audit operations.test_export_audit library.test_store_export operations.test_audiovisual_commands` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Exports: reason, fixed export root and audit record for staff book exports"`

### Task A5: Least-privilege runtime database role (Root; provider step attended)

**Files:**
- Create: `operations/runtime_role.py` (`grant_statements(role)`, `runtime_role_is_owner(connection) -> bool`)
- Create: `operations/management/commands/configure_runtime_role.py` (`--role maison_app --apply|--print`; requires `MAISON_DATABASE_ROLE=direct`)
- Test: `operations/test_runtime_role.py`

**Interfaces:**
- `grant_statements('maison_app')` returns, in order: `GRANT CONNECT ON DATABASE …`, `GRANT USAGE ON SCHEMA public`, `REVOKE CREATE ON SCHEMA public FROM maison_app`, `GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public`, `GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public`, `ALTER DEFAULT PRIVILEGES … GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO maison_app`, same for sequences. No password handling: the role and password are created in Neon by Root through the console/API; the command only grants.
- `runtime_role_is_owner(connection)` = `current_user` owns any table in `public` or has `CREATE` on `public`.

- [ ] **Step 1: Write failing tests** (real PostgreSQL): create role `maison_test_app` in the test DB (skip with a clear message if the test user lacks `CREATEROLE`; CI user `maison` is superuser), apply grants, connect as it: `test_runtime_role_can_read_write_rows`, `test_runtime_role_cannot_create_or_alter`, `test_runtime_role_is_owner_detects_owner` (owner connection → True; app role → False), `test_print_mode_changes_nothing`.
- [ ] **Step 2: Run** `$TEST operations.test_runtime_role` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST operations.test_runtime_role operations.test_database_setup` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Database: least-privilege runtime role grants and owner detection"`
- [ ] **Step 6 (attended, Root, free, after owner go-ahead):** Neon restore point recorded; create role `maison_app` in Neon (password via secure form/Render only); `env MAISON_DATABASE_ROLE=direct python manage.py configure_runtime_role --role maison_app --apply` as a Render job; switch pooled `DATABASE_URL` to `maison_app` (direct URL stays owner for pre-deploy migrations); deploy; readiness 200; record in a release record.

### Task B1: Enforce public_read and search rate policies (Backend)

**Files:**
- Modify: `core/rate_limits.py` (`PUBLIC_POLICIES={'public_read','search'}` applied by IP, plus member when signed in for `search`; SSR aliases for anonymous `/(en|bn)/read/…`, `/(en|bn)/listen/<id>/preview/`, `/(en|bn)/search/`)
- Test: `core/test_public_rate_limits.py`

**Interfaces:** policies come from `contracts/openapi.yaml` `x-rate-policies` (no new numbers). No client IP (non-local, no edge attestation) → `503 client_context_unavailable` for these routes, as for auth.

- [ ] **Step 1: Write failing tests:** `test_preview_api_limited_per_ip` (121st GET in a minute → 429 + `RateLimit-*`), `test_audio_preview_limited_per_ip`, `test_search_limited_per_ip_and_member`, `test_anonymous_reader_page_limited`, `test_catalog_cache_headers_unchanged_under_limit` (a 200 under the limit keeps its public cache headers).
- [ ] **Step 2: Run** `$TEST core.test_public_rate_limits` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST core.test_public_rate_limits core.tests operations.test_cache library.test_catalog_query web.tests` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Rate limits: enforce contract public_read and search policies"`

### Task B2: Access ledger, scraper signals, soft holds and owner alerts (Backend + Media/commerce + Root)

**Files:**
- Create: `reader/protection.py`, Modify: `reader/models.py` (`ContentFetch`, `ContentHold`), Create: `reader/migrations/0005_content_protection.py` (Backend)
- Create: `reader/management/commands/release_content_hold.py` (Backend)
- Modify: `core/jobs.py` (job kind `security_alert` → `reader.protection.send_alert`) (Backend)
- Modify: `library/services.py` (`get_reader_document`, `package_grant`, `media_grant`, `resolve_play_token` call `record_fetch`) (Media/commerce)
- Modify: `config/settings.py` (`MAISON_CONTENT_LEDGER = bool_setting(..., LOCAL)`, `SECURITY_ALERT_EMAIL`, appended) **[PAY T3/T10: append only]**
- Modify: `web/i18n.py` (`content_hold` EN/BN, appended) **[PAY T9]**
- Modify: `operations/management/commands/cleanup_retention.py` (delete ledger/marks older than 180 days in bounded batches) (Root)
- Test: `reader/test_protection.py`

**Interfaces:**
- `ContentFetch(id UUID, user FK, device FK null, kind CharField(16) in {'reader_window','package_grant','media_grant','media_key'}, edition_id UUID, revision_id UUID, unit_id UUID null, ordinal int null, chars int default 0, at DateTimeField(db_index))`, index `(user, at)`, `db_table='maison_content_fetch'`, CheckConstraint on kind.
- `ContentHold(id, user FK, reason CharField(32), signals JSON, created_at, expires_at, released_at null, released_by FK null)`, partial unique index one active hold per user, `db_table='maison_content_hold'`, CheckConstraint `expires_at > created_at`.
- `reader.protection.record_fetch(user, device, kind, *, edition_id, revision_id, unit_id=None, ordinal=None, chars=0) -> None` raises `DomainError('content_slow_down','…',429)` (with `rate_limit` metadata for `Retry-After`) or `DomainError('content_hold','…',429)`; no-op when `MAISON_CONTENT_LEDGER` is false.
- `reader.protection.check_hold(user) -> None` raises `content_hold`.
- Thresholds (module constants): `S1_SLOW=20`, `S1_HOLD=40` per 30 min; `S2_HOLD=30` editions per 24 h; `S3_ALERT=3` devices per 15 min; `S4_HOLD=15` consecutive in-order with median gap < 10 s; `S5_SLOW=90`, `S5_HOLD=180` per hour. Hold length 24 h.
- `security_alert` payload `{kind:'content_hold'|'staff_new_device'|…, user_public_id, signals, expires_at}`; email subject `Earnalism security: <kind>`; body has no reading content, only counts and the release command.

- [ ] **Step 1: Write failing tests** (`reader/test_protection.py`, `override_settings(MAISON_CONTENT_LEDGER=True, SECURITY_ALERT_EMAIL='owner@example.test')`, time via `patch('django.utils.timezone.now')`):
  - `test_human_pace_never_slowed`: 60 windows, one per minute → no 429, no hold.
  - `test_bot_pace_holds_once_and_alerts_once`: 41 windows in 10 min → 429 `content_slow_down` from the 21st, `content_hold` from the 41st; exactly one `ContentHold`, one `OutboxJob(kind='security_alert')`; further fetches add no second alert.
  - `test_sequential_bulk_fetch_holds`: 15 units in ordinal order 3 s apart → hold reason `sequential_bulk`.
  - `test_many_editions_hold`, `test_many_devices_alert_without_hold`, `test_media_grant_pace_holds`.
  - `test_staff_counted_but_not_held`.
  - `test_hold_blocks_reader_grants_and_play`: during a hold, SSR reader 429 page, package grant 429, media grant 429, play URL 429.
  - `test_hold_expires_and_release_command_audits`.
  - `test_ledger_off_records_nothing`.
  - `test_alert_email_has_no_content` (sent mail body contains no paragraph text and no email of the reader).
- [ ] **Step 2: Run** `$TEST reader.test_protection` → FAIL.
- [ ] **Step 3: Implement** (model, migration, service, job handler, hooks, i18n, retention cleanup).
- [ ] **Step 4: Run** `$TEST reader core library.test_media_play library.test_reader_window operations.test_retention_commands` → PASS; `makemigrations --check --dry-run` → no changes.
- [ ] **Step 5: Commit** `git commit -m "Protection: content access ledger, scraper signals, soft holds and owner alerts"`

### Task B3: Reader and player deterrents (Frontend)

**Files:**
- Modify: `client/reader.tsx` (`copy`/`cut`/`dragstart` handlers on `#reading-text`; clipboard notice with title and `boot.trace_code`)
- Modify: `client/player.tsx` (`controlsList="nodownload noremoteplayback"`, `disableRemotePlayback`, `onContextMenu` prevent on `<audio>`)
- Modify: `client/video.tsx` (`onContextMenu` prevent on the overlay/wrapper)
- Modify: `static/maison/app.css` (`@media print` hides `#reading-text`, `.reader-actions`, players; shows `.print-notice`)
- Modify: `templates/web/reader.html` (`<p class="print-notice" hidden>`), `web/i18n.py` (`copy_blocked`, `print_blocked` EN/BN, appended) **[PAY T9]**
- Test: `client/protection.test.ts` (new, wired into `client/test.mjs`), `web/test_reader_deterrents.py`

**Interfaces:** the reader bootstrap gains `trace_code` (C1; until C1 lands, `null` and the notice omits the ref). Comments in code say "deterrent, not protection".

- [ ] **Step 1: Write failing tests:** client `copy is replaced by the notice` (dispatch a `copy` event with a fake `clipboardData`; `setData('text/plain', …)` called with the notice, `preventDefault` called; selection still captured for notes), `dragstart is cancelled`, `audio has nodownload controls`; Django `test_reader_page_has_print_notice_and_css_rule` (page has `.print-notice`; `app.css` contains the print rule), `test_title_in_notice_is_escaped`.
- [ ] **Step 2: Run** `npm test` and `$TEST web.test_reader_deterrents` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `npm run check && npm run build` and `$TEST web.test_reader_deterrents web.tests web.test_site_quality` → PASS. Manual browser check (local, desktop + phone viewport): select text and add a note in EN and BN; Ctrl+F inside a paragraph; VoiceOver/NVDA reads paragraphs unchanged; print preview shows only the notice.
- [ ] **Step 5: Commit** `git commit -m "Reader/player: copy, print, drag and media save deterrents"`

### Task B4: Encrypted HLS audio (Root + Media/commerce + Frontend)

Owner basis: P2 "encrypted audio segments" (`docs/OWNER_TASKS.md:44`); recorded as a baseline amendment in G1. Cost guard: O5.

**Files:**
- Create: `library/hls.py` (`segment_key(asset_id, key_version) -> bytes`, `render_playlist(manifest, token) -> str`, `HLS_SEGMENT_SECONDS=6`) (Media/commerce)
- Modify: `library/models.py` (`Asset.KINDS` adds `'audio_hls_manifest'`), Create: `library/migrations/0011_audio_hls_manifest.py` (choices only) (Media/commerce)
- Modify: `library/services.py` (`media_grant` returns `transport='hls_aes128'`, `url='/api/v1/media/playlists/<token>.m3u8'` when a ready HLS manifest exists, else A2's `app_redirect`)
- Modify: `library/views.py`, `library/urls.py` (`media/playlists/<token>.m3u8`, `media/segments/<token>/<int:n>`, `media/keys/<token>`)
- Modify: `operations/management/commands/attach_audiovisual_audio.py` (after the verified chapter upload: ffmpeg `-hls_time 6 -hls_playlist_type vod -hls_key_info_file`, upload segments with `put_private_file`, write the private manifest JSON, create the `audio_hls_manifest` asset) (Root)
- Modify: `config/settings.py` (`MAISON_MEDIA_KEY_SECRET` ≥32 chars required when `FEATURES['audio']` in production; appended) **[PAY T3/T10: append only]**
- Modify: `client/player.tsx`, `client/media-state.ts` (`approvedAudioURL` accepts `hls_aes128` same-origin playlist; native HLS when `canPlayType('application/vnd.apple.mpegurl')`, else dynamic import of `hls.js/dist/hls.light.mjs`), `package.json`, `package-lock.json` (`hls.js` exact pinned version) (Frontend; dependency added by Root)
- Test: `library/test_hls.py`, `operations/test_hls_preparation.py`, `client/media-state.test.ts`

**Interfaces:**
- Manifest JSON (private, `revisions/<rev>/hls/<asset>/manifest-<sha>.json`): `{asset_id, asset_sha256, key_version, segment_seconds, duration_ms, segments:[{n, duration_ms, bytes, sha256, storage_key}]}`; Σ`duration_ms` within ±50 ms of the chapter's measured duration, else preparation fails.
- `segment_key` = first 16 bytes of `HMAC-SHA256(MAISON_MEDIA_KEY_SECRET, f'{asset_id}:{key_version}')`; IV = segment sequence number (HLS default, no `IV=` attribute).
- Playlist: `#EXTM3U`, `#EXT-X-VERSION:3`, `#EXT-X-TARGETDURATION:6`, `#EXT-X-PLAYLIST-TYPE:VOD`, `#EXT-X-KEY:METHOD=AES-128,URI="/api/v1/media/keys/<token>"`, `#EXTINF` + `/api/v1/media/segments/<token>/<n>` lines, `#EXT-X-ENDLIST`; `Content-Type: application/vnd.apple.mpegurl`, `private, no-store`.
- Segment: authorize (A2 rules + `check_hold`) → 307 to `private_url(segment.storage_key, 30, 'video/mp2t')`. Key: authorize → 16 raw bytes `application/octet-stream`, `private, no-store`, ledger `media_key`.

- [ ] **Step 1: Write failing tests:**
  - `library/test_hls.py`: `test_playlist_lists_app_segment_urls_only` (no R2 host, no storage key), `test_segment_redirects_with_30_second_presign`, `test_segment_and_key_refuse_without_session`, `test_key_refuses_other_user_and_hold`, `test_key_is_stable_per_asset_and_version`, `test_grant_falls_back_to_app_redirect_without_manifest`.
  - `operations/test_hls_preparation.py` (ffmpeg present in CI): a 20 s synthetic tone chapter → 4 segments; decrypting each with the derived key (`cryptography` AES-CBC, IV = n) yields valid MPEG-TS; manifest durations sum within 50 ms; a re-run uploads nothing new (create-once keys).
  - `client/media-state.test.ts`: accepts same-origin `hls_aes128` playlist; rejects cross-origin.
- [ ] **Step 2: Run** `$TEST library.test_hls operations.test_hls_preparation` and `npm test` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST library.test_hls operations.test_hls_preparation library.test_media_play operations.test_audiovisual_commands` → PASS; `npm run check && npm run build` → PASS (bundle report: hls.js chunk loaded only on the player page, not in other islands). Manual browser check: Safari (native) and Chrome (hls.js) play, seek, change speed, switch chapter, resume position; text↔audio switching still lands on the mapped sentence.
- [ ] **Step 5: Commit** `git commit -m "Audio: AES-128 HLS segments with per-session keys and app-authorized segments"`

### Task C1: Reference codes (Backend + Root)

**Files:**
- Create: `reader/trace.py` (`code_for(user, device) -> str`, `encode_marks(code) -> str`, `decode_marks(text) -> list[str]`, `CODE_RE`)
- Modify: `reader/models.py` (`TraceMark`), Create: `reader/migrations/0006_trace_mark.py`
- Test: `reader/test_trace.py`

**Interfaces:**
- `TraceMark(code CharField(9) unique, user FK, device FK null, issued_on DateField, created_at)`, unique `(user, device, issued_on)`, `db_table='maison_trace_mark'`.
- `code` = 40 random bits (`secrets.token_bytes(5)`) as Crockford base32 `XXXX-XXXX`; collision → retry.
- `encode_marks(code)` = `'⁣' + ''.join('​' if bit==0 else '⁠' for bit in bits(code40 + crc8)) + '⁣'`; `decode_marks` returns every valid code found (CRC checked).
- `code_for` returns `None` when `MAISON_CONTENT_LEDGER` is false.

- [ ] **Step 1: Write failing tests:** `test_code_stable_per_user_device_day`, `test_new_day_new_code`, `test_marks_roundtrip`, `test_marks_use_only_allowed_codepoints` (set ⊆ {U+200B, U+2060, U+2063}), `test_decode_ignores_corrupted_crc`, `test_decode_finds_marks_inside_bengali_text_without_touching_zwj_zwnj`.
- [ ] **Step 2: Run** `$TEST reader.test_trace` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST reader.test_trace reader` → PASS; `makemigrations --check --dry-run` → no changes.
- [ ] **Step 5: Commit** `git commit -m "Trace: per-account, device and day reference codes with invisible mark codec"`

### Task C2: Visible folios, invisible marks and film overlay (Frontend)

**Files:**
- Modify: `web/views.py` (`reader`, `player`, `video`: `trace_code` and `trace_date` in context/bootstrap for signed-in members) **[PAY T9: different functions]**
- Create: `templates/web/includes/reader_folio.html` (`<p class="reader-folio" aria-hidden="true">Earnalism · ref {{ code }} · {{ date }}<span class="tm">{{ marks }}</span></p>`)
- Modify: `templates/web/reader.html` (folio after every 8th block in both single and parallel layouts, outside `[data-anchor]`; fixed margin folio), `templates/web/player.html`, `templates/web/video.html`
- Modify: `client/video.tsx` (wrapper with overlay, `allowFullScreen` removed, Maison fullscreen button on the wrapper), `static/maison/app.css` (`.reader-folio`, `.media-folio`, overlay drift with `prefers-reduced-motion` static)
- Modify: `web/i18n.py` (`fullscreen` EN/BN if absent, appended) **[PAY T9]**
- Test: `web/test_reader_marks.py`, `client/protection.test.ts` (extend)

**Interfaces:** marks string from `reader.trace.encode_marks`; template filter not needed (pass precomputed). Folio styles: DM Sans 0.75rem, `--ink-soft`, opacity .55, `letter-spacing:.08em`, `user-select:none`, centered; film overlay opacity .12, `pointer-events:none`.

- [ ] **Step 1: Write failing tests:**
  - `web/test_reader_marks.py`: `test_marks_live_outside_anchor_elements` (parse HTML: no U+200B/U+2060/U+2063 inside any `[data-anchor]`/`[data-companion-anchor]` element; folios carry `aria-hidden="true"`), `test_folio_every_eight_blocks`, `test_folio_has_code_not_email`, `test_anonymous_preview_has_no_folio`, `test_parallel_layout_marks_outside_cells_text`, `test_marks_decode_to_member_code` (decode page text → today's `TraceMark` for that member/device).
  - `client/protection.test.ts`: `reader marks keep anchor text and offsets` (render fixture DOM with folios; paragraph `textContent` and computed offsets equal those without folios; highlight rebuild leaves folios in place), `video overlay stays in wrapper fullscreen`.
- [ ] **Step 2: Run** `$TEST web.test_reader_marks` and `npm test` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST web.test_reader_marks web.tests web.test_site_quality web.test_w5_quality` and `npm run check && npm run build` → PASS. Visual check against `DESIGN.md` (four reader themes, EN/BN, phone width): folio reads as a page folio, not an overlay banner.
- [ ] **Step 5: Commit** `git commit -m "Trace: reader folios, invisible marks between paragraphs, film overlay"`

### Task C3: `trace_leak` command (Root)

**Files:**
- Create: `operations/management/commands/trace_leak.py`, `operations/leak_trace.py`
- Test: `operations/test_trace_leak.py`

**Interfaces:**
- `python manage.py trace_leak (--text FILE | --code XXXX-XXXX | --paragraph FILE | --asset UUID) [--since ISO] [--until ISO] [--reveal-email --actor-email EMAIL]` → JSON on stdout: `{matches:[{code, user_public_id, device_id, issued_on}], candidates:[{user_public_id, fetches, first_at, last_at}], paragraph:{edition_id, revision_id, unit_id, anchor_id}|null}`.
- `--reveal-email` requires an active staff actor with MFA confirmed and writes `AuditEvent('security.trace_reveal')`.

- [ ] **Step 1: Write failing tests:** `test_text_with_marks_finds_account`, `test_typed_code_finds_account`, `test_paragraph_without_marks_lists_ledger_candidates_ranked`, `test_asset_lists_key_fetchers`, `test_reveal_email_requires_staff_and_audits`, `test_unknown_code_returns_empty_not_error`.
- [ ] **Step 2: Run** `$TEST operations.test_trace_leak` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST operations.test_trace_leak reader.test_trace` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Trace: trace_leak resolves marks, codes, paragraphs and audio keys to accounts"`

### Task D1: Staff MFA on SSR staff routes (Backend)

**Files:**
- Modify: `accounts/middleware.py` (`StaffMFAMiddleware`: `privileged` also matches `^/(en|bn)/staff/`)
- Test: `accounts/test_staff_mfa_routes.py`

- [ ] **Step 1: Write failing tests** (`override_settings(STAFF_MFA_REQUIRED=True)`): `test_staff_review_page_requires_mfa` (verified-email staff without MFA → redirect `/en/settings/?mfa=required`; POST decisions → no `ReviewItem` change), `test_staff_review_cover_requires_mfa`, `test_bn_staff_route_requires_mfa`, `test_mfa_verified_staff_unchanged`.
- [ ] **Step 2: Run** `$TEST accounts.test_staff_mfa_routes` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST accounts.test_staff_mfa_routes accounts.test_mfa operations.test_review web.tests` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Accounts: require staff MFA on SSR staff review routes"`

### Task D2: Razorpay webhook body-hash dedupe and event age (Media/commerce) — after payments T5

**Files:**
- Modify: `billing/webhooks.py` (`receive_event` looks up by `(provider, body_sha256)` first; rejects `created_at` older than 72 h) **[PAY T5]**
- Modify: `billing/models.py` (`PaymentEvent` unique `(provider, body_sha256)` named `maison_payment_event_body_once`) **[PAY T1]**
- Create: `billing/migrations/0018_payment_event_body_unique.py` (depends on `0017_residence_lock`) **[PAY T1/T2]**
- Modify: `billing/views.py` (`webhook` passes parsed `created_at`) **[PAY T3]**
- Test: `billing/test_webhook_replay.py`

- [ ] **Step 1: Write failing tests:** `test_same_body_new_event_id_is_same_event` (second POST with a new `X-Razorpay-Event-Id` → `{received:true}`, one `PaymentEvent`, no second outbox job), `test_old_event_rejected` (`created_at` 73 h ago → 400 `webhook_too_old`), `test_fresh_event_accepted`, `test_existing_mismatch_still_409`.
- [ ] **Step 2: Run** `$TEST billing.test_webhook_replay` → FAIL.
- [ ] **Step 3: Implement** (migration first checks for duplicate `(provider, body_sha256)` rows and fails with a clear message if any exist; production holds none while payments are off).
- [ ] **Step 4: Run** `$TEST billing.test_webhook_replay billing.test_webhooks billing` → PASS; `makemigrations --check --dry-run` → no changes.
- [ ] **Step 5: Commit** `git commit -m "Billing: dedupe Razorpay webhooks on signed body and reject stale events"`

### Task D3: Permissions-Policy, CORP, CSP reports and robots (Root + Frontend) — after payments T3

**Files:**
- Modify: `operations/middleware.py` (`content_security_policy()` appends `report-uri /api/v1/security/csp-reports; report-to csp`; new `permissions_policy()`; `RequestContextMiddleware` sets `Permissions-Policy`, `Reporting-Endpoints: csp="/api/v1/security/csp-reports"`, `Cross-Origin-Resource-Policy` = `cross-origin` for `/api/v1/content/covers/` and static, else `same-origin`) **[PAY T3]**
- Modify: `operations/views.py`, `operations/urls.py` (`security/csp-reports` POST, ≤8 KiB, accepts `application/csp-report` and `application/reports+json`, keeps directive + blocked origin only, IP-limited 60/min, `204`)
- Modify: `operations/models.py`, Create: `operations/migrations/0003_csp_report_count.py` (`CspReportCount(day, directive, blocked_origin, count)`, unique `(day, directive, blocked_origin)`)
- Modify: `web/seo.py` (robots adds `Disallow: /bn/staff/`, `/*/read/`, `/*/listen/`, `/*/watch/`, `/*/vault/`) (Frontend)
- Test: `operations/test_security_headers.py`, `web/test_robots_protection.py`

**Interfaces:** `permissions_policy()` = `camera=(), microphone=(), geolocation=(), usb=(), payment=(self)` plus `"https://checkout.razorpay.com"` when `RAZORPAY_ENABLED` and the Paddle checkout frame host when Paddle is enabled (host constant from payments T3's `content_security_policy`).

- [ ] **Step 1: Write failing tests:** `test_permissions_policy_default`, `test_permissions_policy_adds_payment_hosts_only_when_enabled`, `test_corp_same_origin_on_private_and_cross_origin_on_covers`, `test_csp_has_report_uri`, `test_csp_report_keeps_origin_only` (report with `blocked-uri https://x.test/a?b=c` stores `https://x.test`), `test_csp_report_size_and_rate_limited`, `test_robots_disallows_reader_and_bn_staff`.
- [ ] **Step 2: Run** `$TEST operations.test_security_headers web.test_robots_protection` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST operations.test_security_headers web.test_robots_protection operations.tests web.test_site_quality` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Headers: Permissions-Policy, CORP, CSP reporting; robots keeps readers and staff out"`

### Task D4: Staff new-device sign-in alert (Backend) — after B2

**Files:**
- Modify: `accounts/services.py` (at the `Device.objects.create` in the sign-in path, `accounts/services.py:235`, for staff users: queue `security_alert` kind `staff_new_device` when the user had no unrevoked device with the same label in 90 days)
- Test: `accounts/test_staff_device_alert.py`

- [ ] **Step 1: Write failing tests:** `test_staff_first_device_alerts`, `test_staff_known_device_no_alert`, `test_member_sign_in_never_alerts`.
- [ ] **Step 2: Run** `$TEST accounts.test_staff_device_alert` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST accounts.test_staff_device_alert accounts.tests accounts.test_mfa reader.test_protection` → PASS.
- [ ] **Step 5: Commit** `git commit -m "Accounts: alert the owner when a staff account signs in on a new device"`

### Task D5: Supply chain checks in CI (Root)

**Files:**
- Modify: `.github/workflows/checks.yml` (Actions pinned to commit SHAs with the tag in a comment; `pip install --require-hashes -r requirements.lock`; step `python skills/earnalism-security-monitor/scripts/monitor.py --only repo.secrets --offline`; skill tests step)
- Modify: `requirements.lock` (regenerated with `--generate-hashes` from `requirements.in`, same versions)
- Create: `.github/dependabot.yml` (pip, npm, github-actions; weekly; open-pull-requests-limit 5)
- Test: CI run on the branch; local `pip install --require-hashes -r requirements.lock` in a fresh venv

- [ ] **Step 1:** Depends on E1 + E4 (scanner). Regenerate the lock with hashes; diff shows only added `--hash` lines.
- [ ] **Step 2: Run** fresh venv install with `--require-hashes` → PASS; `python skills/earnalism-security-monitor/scripts/monitor.py --only repo.secrets --offline` → pass.
- [ ] **Step 3: Commit** `git commit -m "CI: hashed Python lock, pinned actions, secret scan and Dependabot config"`; push the branch and confirm both CI runs pass.

### Task E1: Monitor skill skeleton, references and mirror (Root)

**Files:**
- Create: `skills/earnalism-security-monitor/SKILL.md`, `references/{checks.md,baseline.json,alerts.md,autofix.md,hosts-and-credentials.md,after-deploy.md}`, `scripts/monitor.py`, `scripts/esm/__init__.py`, `scripts/tests/__init__.py`, `scripts/tests/test_skill_files.py`
- Create: `.agents/skills/earnalism-security-monitor/` (byte-identical mirror)
- Modify: `.github/workflows/checks.yml` (step `python -m unittest discover -s skills/earnalism-security-monitor/scripts/tests -t skills/earnalism-security-monitor/scripts`)

**Interfaces:**
- `SKILL.md` frontmatter `name: earnalism-security-monitor`, description starting "Use when running the Earnalism security monitor (daily or after a deploy)…", < 200 lines; names stop conditions: `probe region unavailable`, `credential missing`, `provider write attempted`, `secret found`, `critical finding`.
- `monitor.py --trigger {daily,after_deploy,manual} [--deploy-id ID] [--commit SHA] [--only ID[,ID]] [--offline] [--out DIR]`; exit 0 when no critical/high failures, 1 otherwise, 2 on monitor error.
- `baseline.json` keys: `hosts`, `headers`, `csp`, `cookies`, `robots_disallow`, `summary_expected`, `neon_roles`, `render`, `cloudflare`, `payments`, `django_deploy_accepted_warnings`, `thresholds`.

- [ ] **Step 1: Write failing tests** (`test_skill_files.py`, pattern of `skills/earnalism-audiovisual/software/tests/test_skill_files.py`): frontmatter, every reference exists and is linked from SKILL.md, stop conditions named, `baseline.json` parses with all keys, mirror byte-identical (`.agents/skills/earnalism-security-monitor`), every check id in `checks.md` is registered in `monitor.py --list`.
- [ ] **Step 2: Run** `python -m unittest discover -s skills/earnalism-security-monitor/scripts/tests -t skills/earnalism-security-monitor/scripts` → FAIL.
- [ ] **Step 3: Implement** the text (from the spec §9) and a `monitor.py` that registers check ids with `not_run` stubs.
- [ ] **Step 4: Run** the same command → PASS.
- [ ] **Step 5: Commit** `git commit -m "Security monitor skill: entry point, references, baseline and mirror"`

### Task E2: Live site checks and app security summary (Root + Backend)

**Files:**
- Create: `skills/earnalism-security-monitor/scripts/esm/http.py` (GET/HEAD only client, browser-like User-Agent, 8 s timeout, redirects off, response size cap 1 MiB), `esm/live.py` (`tls.cert`, `headers.core`, `headers.csp`, `cookies`, `robots.sitemap`, `access.anonymous`, `access.origin_bypass`, `access.private_bucket`, `grant.expiry`, `ratelimit.respond`, `repo.sw`)
- Create: `operations/security_summary.py`, Modify: `operations/views.py`, `operations/urls.py` (`health/security`, `X-Health-Probe` constant-time, `private, no-store`) (Root)
- Create: `skills/earnalism-security-monitor/scripts/tests/fixtures/live/*.json` (recorded, redacted responses), `scripts/tests/test_live.py`
- Test: `operations/test_security_summary.py`

**Interfaces:**
- Summary JSON exactly as spec §7; `runtime_role_is_owner` from A5; holds from B2 (0 when ledger off); CSP counts from D3 (empty before D3).
- Every check returns `{'id','area','severity','status','summary','evidence','needs'}`; `status ∈ {'pass','fail','not_run','error'}`.
- `probe_region_unavailable`: when the home page answers 403 `service_region_unavailable`, all live checks are `not_run` with that reason.

- [ ] **Step 1: Write failing tests:** Django `test_summary_requires_probe_secret`, `test_summary_has_no_personal_data` (no `@`, no UUIDs of users), `test_summary_reports_flags`; skill `test_headers_pass_on_recorded_production_fixture`, `test_csp_drift_fails`, `test_anonymous_grant_200_is_critical_fail`, `test_origin_bypass_200_is_critical_fail`, `test_region_unavailable_is_not_run`, `test_http_client_refuses_post_except_signin_probe` (the only POST allowed is the rate-limit sign-in probe to `/api/v1/auth/login` with the reserved monitor identity).
- [ ] **Step 2: Run** `$TEST operations.test_security_summary` and the skill tests → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** both → PASS.
- [ ] **Step 5: Commit** `git commit -m "Security monitor: live site checks and probe-secret security summary"`

### Task E3: Provider checks (Root)

**Files:**
- Create: `skills/earnalism-security-monitor/scripts/esm/providers.py` (`render.deploy`, `neon.roles`, `neon.endpoints`, `cf.zone`, `cost.r2_ops`, `pay.razorpay`, `pay.paddle`, `gh.ci`, `gh.alerts`, `gh.branch`), `scripts/tests/fixtures/providers/*.json`, `scripts/tests/test_providers.py`

**Interfaces:**
- Credentials from environment only: `MONITOR_RENDER_API_KEY`, `MONITOR_NEON_API_KEY`, `MONITOR_CLOUDFLARE_TOKEN`, `MONITOR_PADDLE_API_KEY`, `MONITOR_PROBE_SECRET`, `MONITOR_MEMBER_EMAIL`/`MONITOR_MEMBER_PASSWORD`; GitHub via `gh api` (GET). Missing → `not_run` naming the variable and host.
- Provider client allowlist: method `GET` only; paths matched against a fixed list per host; any other request raises before sending.
- Render env values are never requested (C9); `render.deploy` reads service and deploy metadata only.

- [ ] **Step 1: Write failing tests:** `test_provider_client_refuses_non_get`, `test_unlisted_path_refused`, `test_missing_credential_is_not_run`, `test_neon_owner_runtime_role_fails`, `test_neon_ip_allow_on_launch_is_not_available_on_plan`, `test_render_autodeploy_on_fails`, `test_paddle_webhook_destination_mismatch_fails`, `test_dependabot_high_alert_fails`, `test_r2_ops_above_70_percent_warns`.
- [ ] **Step 2: Run** skill tests → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** skill tests → PASS.
- [ ] **Step 5: Commit** `git commit -m "Security monitor: read-only Render, Neon, Cloudflare, payment and GitHub checks"`

### Task E4: Repository checks (Root)

**Files:**
- Create: `skills/earnalism-security-monitor/scripts/esm/secrets.py` (pattern scanner over `git ls-files`, skips binary/large files, reports file:line and pattern name, never the match), `esm/repo.py` (`repo.secrets`, `deps.python`, `deps.node`, `django.deploy`), `scripts/tests/test_repo.py`, `scripts/tests/fixtures/repo/` (synthetic files with fake secrets in clearly fake shapes, listed in a `.secret-scan-allow` inside fixtures)

**Interfaces:**
- `django.deploy` runs `manage.py check --deploy` in a subprocess with a synthetic production environment (fake 64-char secrets, `ALLOWED_HOSTS=theearnalism.com`, fake R2 account matching the regex, `MEDIA_STORAGE_BACKEND=r2`, SMTP backend with fake host) and compares warning ids with `django_deploy_accepted_warnings`.
- `deps.python`: `pip-audit -r requirements.lock --format json` when available and online; `deps.node`: `npm audit --omit=dev --json`; offline → `not_run` plus `lock_changes_since_baseline`.

- [ ] **Step 1: Write failing tests:** `test_scanner_finds_each_pattern_without_echoing_value`, `test_scanner_clean_on_repository` (runs on the real tree; must pass), `test_django_deploy_check_runs_with_synthetic_env`, `test_pip_audit_absent_is_not_run`, `test_npm_audit_high_fails`.
- [ ] **Step 2: Run** skill tests → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** skill tests → PASS.
- [ ] **Step 5: Commit** `git commit -m "Security monitor: secret scan, dependency audit and Django deploy check"`

### Task E5: Report, score, baseline diff, alerts and safe fixes (Root)

**Files:**
- Create: `skills/earnalism-security-monitor/scripts/esm/report.py` (score, redaction, JSON writer), `esm/baseline.py` (diff against `baseline.json` and the previous report), `esm/autofix.py` (branch `security-monitor/<date>`, allowed fix kinds only, runs the stated tests, `gh pr create --draft`), `scripts/tests/test_report.py`, `scripts/tests/test_autofix.py`

**Interfaces:**
- Report path `docs/evidence/security-monitor-<YYYY-MM-DD>.json` or `…-after-deploy-<deploy id>.json`; schema as spec §9.4.
- Score = 100 − Σ(critical 25, high 10, medium 4, low 1) over `fail`, floor 0.
- Alert text per `references/alerts.md`: ≤12 lines, sections "Needs you", "Fixed on a branch", "Watching", each line with severity, plain description and the exact next action.
- `autofix.apply(findings, repo) -> {'branch','pr','changes','tests'}`; allowed kinds `dep_bump`, `baseline_restore`, `secret_removal`; anything else is listed as "Needs you".

- [ ] **Step 1: Write failing tests:** `test_score_weights`, `test_not_run_does_not_score`, `test_report_redacts_secrets` (tokens, cookies, `X-Amz-Signature`, emails replaced by `[redacted]`), `test_alert_text_at_most_12_lines_and_names_actions`, `test_autofix_refuses_disallowed_kind`, `test_autofix_never_pushes_to_main` (git commands recorded by a fake runner), `test_autofix_runs_tests_before_pr`, `test_baseline_never_modified`.
- [ ] **Step 2: Run** skill tests → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** skill tests → PASS; `python skills/earnalism-security-monitor/scripts/monitor.py --trigger manual --offline --out .local/esm` (ignored directory) writes a report with live/provider checks `not_run` and repo checks run.
- [ ] **Step 5: Commit** `git commit -m "Security monitor: report, score, baseline diff, owner alert and branch-only fixes"`

### Task F1: Release checklist with the after-deploy run (Root)

**Files:**
- Create: `docs/RELEASE_CHECKLIST.md` (restore point; migrations via pre-deploy then removed; static release; deploy; live checks; **fire the security monitor scheduled task with `after_deploy <dep-id> <commit>` within 15 minutes; record score and report path in the release record; critical → tell the owner with the rollback option**)
- Modify: `skills/earnalism-security-monitor/references/after-deploy.md` and mirror (link to the checklist)

- [ ] **Step 1:** Write the checklist from the steps already used in `docs/evidence/release-20261125-revenue-phases-5-9.md`.
- [ ] **Step 2: Run** skill tests (mirror) → PASS.
- [ ] **Step 3: Commit** `git commit -m "Release checklist: security monitor after every deploy"`

### Task F2: Daily scheduled monitor (Root; attended)

- [ ] **Step 1:** Request the read-only credentials (O6) through the secure credential form and the environment hosts in spec §9.3 (one environment proposal, exact hosts, no wildcards).
- [ ] **Step 2:** Create one scheduled task, fresh session per run: name `Earnalism security monitor`, cron `CRON_TZ=Asia/Kolkata 41 9 * * *`, push notifications on (email only if the owner asks, O7), connectors only those the owner names (Neon if chosen), prompt exactly as spec §10.
- [ ] **Step 3:** Fire it once manually; confirm the report lands on `security-monitor/<date>` and the alert text reaches the owner; record the trigger id in `docs/OWNER_TASKS.md` (after payments T11).
- [ ] **Step 4: Commit** `git commit -m "Security monitor: daily scheduled run recorded"`

### Task G1: Contracts, baseline amendment and notices (Root + Frontend) — after payments T10 and T11

**Files:**
- Modify: `contracts/openapi.yaml` (`/media/play/{token}`, `/media/playlists/{token}.m3u8`, `/media/segments/{token}/{n}`, `/media/keys/{token}`, `/security/csp-reports`, `/health/security`; `MediaGrant.transport` enum adds `app_redirect`, `hls_aes128`; problem codes `content_slow_down`, `content_hold`, `webhook_too_old`; `x-rate-limit` on each) **[PAY T11]**
- Modify: `contracts/runtime-config.json` (`MAISON_CONTENT_LEDGER`, `SECURITY_ALERT_EMAIL`, `MAISON_MEDIA_KEY_SECRET`, `MAISON_EXPORT_ROOT`) **[PAY T11]**
- Modify: `docs/APPROVED_BASELINE.md` (owner amendment 28 Nov 2026: encrypted HLS audio replaces progressive full-chapter delivery on the online path; per-account trace marks; reader windows) **[PAY T11]**
- Modify: `web/legal.py` (privacy and terms paragraph on watermarking, copy protection, automated pauses and 180-day retention, once O2 is answered) **[PAY T10]**
- Modify: `docs/OWNER_TASKS.md`, `docs/IMPLEMENTATION_STATUS.md` **[PAY T11]**
- Test: `client/contracts.test.mjs` (extend), `integration_tests/test_protection_contracts.py`

- [ ] **Step 1: Write failing tests:** every new route is in `openapi.yaml` with an `x-rate-limit` policy; `MediaGrant.transport` enum matches `library.services`; runtime-config lists each new setting with its production default.
- [ ] **Step 2: Run** `$TEST integration_tests.test_protection_contracts` and `npm test` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** both → PASS; full suite `$TEST` (all labels) → PASS.
- [ ] **Step 5: Commit** `git commit -m "Contracts and records: content protection routes, settings and owner amendment"`

## Owner actions this plan waits on

| Needed for | Action |
|---|---|
| Switching the ledger, holds and marks on in production (B2, C1, C2) | O2: retention and the privacy/terms paragraph |
| Ever enabling offline downloads | O1 |
| Short quotations (B3 variant) | O3 |
| Edge restriction of staff routes (no code) | O4: Cloudflare WAF custom rule (free), done by Root |
| Encrypted audio at scale | O5: accept metered R2 reads beyond the free tier |
| Monitor provider checks (E3, F2) | O6: read-only credentials via the secure form; dedicated free test member |
| Alert channel (F2) | O7 |
| A5 step 6 | Go-ahead to switch the app to the `maison_app` role (free) |

## Order of execution

A1 → A2 → A3 → A4 → A5 (highest risk first; A5 step 6 attended). Then B1 → B2 → B3 → B4 (B4 needs A2). Then C1 → C2 (needs B3's bootstrap field) → C3 (needs B2 + C1). Then D1, D4 (after B2), D2 (after payments T5), D3 (after payments T3). E1 → E2 → E3 → E4 → E5 can start in parallel with B/C (Root lane; E2's summary fields fill in as A5/B2/D3 land); D5 after E4. F1 after E5; F2 after F1 and the owner's credentials. G1 last, after payments T10/T11. Each task reviewed before the next in the same lane; lanes run in parallel with distinct `MAISON_TEST_DB_NAME` values.
