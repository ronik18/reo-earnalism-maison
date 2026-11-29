# First-Party Funnel Analytics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Count the funnel steps in Maison's own PostgreSQL database as daily aggregate counters, per title and format, with no cookies and no personal data. The steps are: title visit → free preview → sign-in → finished preview or chapter → switch to Listen or Watch. The carousel events are counted in the same table.

**Architecture:**
- **Backend:** a `core.FunnelDailyCount` table holds counters keyed by (day, event, title, card, format, region). It is filled by one CSRF-exempt, same-origin, rate-limited beacon endpoint (`POST /api/v1/funnel/events`), and server-side for `auth_completed` from the `user_logged_in` signal.
- **Frontend:** `client/funnel.ts` (loaded through `shell.ts` on every page) gates on GPC, DNT and the opt-out, de-duplicates per page load and flushes with `sendBeacon`. Server-rendered pages declare their page events as JSON.
- **Report:** a staff-only admin view reads the counters.

**Tech Stack:**
- Django 5.2.19 and PostgreSQL 18 (`python manage.py test`, Django unittest runner);
- TypeScript bundled by esbuild (`npm run check` = `tsc --noEmit` + `node:test`);
- the Django admin site.

**Spec:** `docs/superpowers/specs/2026-11-29-first-party-funnel-analytics-design.md`. Owner choice (b), 29 Nov 2026. It closes ruling 6 of `docs/superpowers/plans/2026-11-27-read-listen-experience.md`.

## Global Constraints

- **Owner decisions:** the three in spec §11 gate Tasks 1, 3 and 10:
  - the CSRF-exempt route;
  - privacy wording A or B (this plan implements **A**);
  - GB under PECR.

  Do not merge those tasks before the owner approves. If the owner picks B, Task 5 and Task 4 add a member `analytics_opt_in` check, and Task 10 changes the wording.
- **Lanes (AGENTS.md):**
  - root: `config/`, `contracts/`, `operations/`, docs, integration tests, final commits;
  - backend: `accounts/`, `reader/`, `core/`;
  - frontend: `client/`, `web/`, `templates/`, `static/`.

  A task edits only its own lane's files and its own tests.
- **Tests:** `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_fa<task> python manage.py test <labels>` on PostgreSQL, with a distinct DB name per task. The client uses `npm run check`. `python manage.py makemigrations --check --dry-run` must stay clean.
- **Spend:** $0. No third-party scripts, services or packages.
- **Interface:** English only. `web/test_english_interface.py` must keep passing.
- **Events:** exactly these nine. Field rules are in spec §2.
  - `title_viewed`
  - `preview_started`
  - `auth_completed` (server only)
  - `chapter_started`
  - `preview_finished`
  - `chapter_finished`
  - `format_switched`
  - `carousel_card_viewed`
  - `carousel_cta_clicked`
- **Field values:** `title` is an Edition UUID4. `card` ∈ `c1`–`c4`. `format` ∈ `read`, `listen`, `watch`. No other field.
- **Limits:**
  - at most 20 events and 4096 bytes per request;
  - 60 requests per 60 s per IP (`check_rate('funnel_ip', ip, 60, 60)`);
  - success is always `204` with no `Set-Cookie`.
- **Day and region:** the day is the UTC date of receipt. The region is `request.territory`, or `ZZ` when that is not in `MAISON_SERVICE_TERRITORIES`.
- **Stored columns:** none for IP, user-agent, user, device, session or URL. There is no raw event table.
- **Exact copy:**
  - Report caption: `Counts are events (once per page load), not people. A step can exceed the step before it. Days are UTC.`
  - Opt-out button, two states: `Don't count my visits` / `Count my visits again`.
  - Opt-out announcement: `Visits from this browser are not counted.`
  - Privacy section heading: `Visit counting`. Its body is the spec §7 paragraph, verbatim.

## Review Focus

1. A tab left on the landing page for an hour, with the carousel auto-advancing, must count each card once, not about 500 times. Test: Task 7 `funnel: carousel views dedupe across an hour of auto-advance`.
2. A batch with one valid event and one unknown event must count nothing, not the valid half. Test: Task 4 `test_mixed_batch_counts_nothing`.
3. Many readers behind one carrier-grade NAT IP hit 429. The client must drop the batch without re-queueing, retrying or logging to the console. Test: Task 7 `funnel: 429 drops batch without re-queue`.
4. A title that is withdrawn after its page loaded must be dropped silently with 204. It must not 422 the whole batch. Test: Task 4 `test_unpublished_title_dropped_rest_counted`.
5. A sign-in whose return path is tampered (external URL, `/en/vault/`, an unknown UUID), or a counter-table failure, must never block or slow sign-in. Test: Task 5 `test_counter_failure_never_blocks_sign_in`, `test_tampered_return_counts_untitled`.

---

### Task 0: UI conventions inventory (frontend)

**Files:**
- Create: `docs/superpowers/plans/2026-11-29-funnel-ui-checklist.md`

- [ ] **Step 1:** Run the `ui-consistency:finding-patterns` skill over `templates/web/privacy.html`, `web/legal.py` and the `static/maison` button and live-region styles. Write the checklist for the one new control (spec §8). Task 10's reviewer checks against it.
- [ ] **Step 2:** Commit `docs: funnel opt-out UI conventions checklist`.

### Task 1: Contract — beacon route, schemas, rate policy, table (root)

**Files:**
- Modify: `contracts/openapi.yaml` (JSON):
  - path `/funnel/events` `post`, with operationId `recordFunnelEvents`, tag `Operations`, `security: []`, `x-phase: "P0"`, `x-cache-policy: "private_no_store"` and `x-rate-limit: {policy: "funnel_event"}`;
  - request body `application/json` and `text/plain`, both `$ref FunnelEventBatch`;
  - responses `204` (headers `X-Request-ID`, `Cache-Control`, `RateLimit-*`), and `400`, `403`, `413`, `415`, `422`, `429`, `503`. `415` is a new `components.responses` entry if none exists;
  - `description` stating: CSRF-exempt by owner decision on DATE; requires the same-origin `Origin` / `Sec-Fetch-Site`; never reads the session or cookies;
  - `x-rate-policies.funnel_event = {requests: 60, window_seconds: 60, scope: "IP HMAC"}`;
  - `x-contract-revision-note`: add the 1.1.2 line, and set `info.version` to `1.1.2`.
- Modify: `contracts/payload-examples.json`:
  - add `funnel_events_batch`, with one row of each client event;
  - add `funnel_events_rejected_auth`;
  - add `schema_validation` rows for both.
- Modify: `contracts/api-contracts.md` (a new "Funnel counting" section), `contracts/database.sql`, `contracts/database-model.md`. These add the table from spec §4.
- Test: `client/contracts.test.mjs`.

**Interfaces:**
- Produces:
  - `FunnelEventBatch {events: FunnelEvent[1..20]}`, with `additionalProperties: false`.
  - `FunnelEvent {event: enum[8 client events], title?: uuid4, card?: enum[c1..c4], format?: enum[read, listen, watch]}`, with `additionalProperties: false`.
  - Table `maison_funnel_daily_count` with constraint names `maison_funnel_daily_uq`, `maison_funnel_event_fields`, `maison_funnel_region_code` and `maison_funnel_count_positive`.

- [ ] **Step 1:** Add the failing test `test("Funnel beacon contract: route, schemas, rate policy and examples")`. It asserts:
  - the path exists with `security` deep-equal `[]`;
  - `FunnelEvent.properties.event.enum` equals the 8 client events and excludes `auth_completed`;
  - `FunnelEventBatch.properties.events.maxItems === 20`;
  - `x-rate-policies.funnel_event.requests === 60`;
  - both examples have `schema_validation` rows;
  - `database.sql` contains `NULLS NOT DISTINCT` and `maison_funnel_daily_count`.

  Run `npm test`. Expected: FAIL, "path missing".
- [ ] **Step 2:** Make the edits. Run `npm test`. Expected: PASS. Then run `python operations/validate_contract_sql.py` against the local PostgreSQL. Expected: exit 0.
- [ ] **Step 3:** Commit `contracts: first-party funnel beacon route and daily counter table`.

### Task 2: Counter model and validation (backend)

**Files:**
- Modify: `core/models.py` (add `FunnelDailyCount`).
- Create: `core/migrations/0002_funneldailycount.py`, `core/funnel.py`.
- Test: `core/test_funnel.py`.

**Interfaces:**
- Consumes: Task 1 names and constraints.
- Produces, in `core/funnel.py`:
  - `CLIENT_EVENTS: frozenset[str]` (8 events) and `EVENTS: frozenset[str]` (9 events).
  - `@dataclass(frozen=True) class FunnelEvent: event: str; title: UUID | None; card: str; format: str`. `card` and `format` are `''` when absent.
  - `validate_batch(data: object) -> list[FunnelEvent]`. It raises `DomainError('validation_error', …, 422)` on any rule in spec §2, including `auth_completed`, more than 20 events, or an empty list.
  - `record(events: Iterable[FunnelEvent], *, region: str, day: date) -> int`. It returns the number of rows touched. It does one `INSERT … ON CONFLICT ON CONSTRAINT maison_funnel_daily_uq DO UPDATE SET count = maison_funnel_daily_count.count + EXCLUDED.count`, after summing duplicates.
- Model: `FunnelDailyCount(day: DateField, event: CharField(24), title: UUIDField(null=True), card: CharField(2, default=''), format: CharField(6, default=''), region: CharField(2), count: PositiveBigIntegerField)`, with `db_table='maison_funnel_daily_count'`.
  - Constraints: `UniqueConstraint(..., nulls_distinct=False, name='maison_funnel_daily_uq')`, plus the three check constraints named in Task 1.
  - `maison_funnel_event_fields` encodes the §2 table as one `Q` per event.

- [ ] **Step 1:** Write the failing tests:
  - `test_every_client_event_with_allowed_fields_validates` (one row of §2 each);
  - `test_unknown_event_rejected`;
  - `test_extra_field_rejected` (`user_id`, `url`, `ua`);
  - `test_auth_completed_rejected_from_client`;
  - `test_title_must_be_uuid4`;
  - `test_card_outside_c1_c4_rejected`;
  - `test_format_wrong_for_event_rejected` (`format_switched` with `read`; `title_viewed` with any format);
  - `test_batch_of_21_rejected`;
  - `test_record_sums_duplicates_in_one_batch`;
  - `test_record_increments_existing_row_with_null_title`;
  - `test_db_check_rejects_carousel_row_with_title` (raw insert → `IntegrityError`);
  - `test_model_has_no_personal_columns`: assert the `{f.name for f in FunnelDailyCount._meta.fields}` set equals `{'id','day','event','title','card','format','region','count'}`;
  - `test_concurrent_increments_are_not_lost`: a `TransactionTestCase` with 8 threads × 25 `record()` calls of the same event, expecting `count == 200`.
- [ ] **Step 2:** Run `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_fa2 python manage.py test core.test_funnel`. Expected: FAIL (import error).
- [ ] **Step 3:** Implement the model, migration, `validate_batch` and `record`.
- [ ] **Step 4:** Run the same command. Expected: PASS. Then run `python manage.py makemigrations --check --dry-run`. Expected: `No changes detected`.
- [ ] **Step 5:** Commit `core: daily funnel counters with field-rule constraints`.

### Task 3: Config — routes, paused regions, security-log actor suppression (root)

**Files:**
- Modify: `config/urls.py`. Add `path('api/v1/', include('core.urls'))` before `web.urls`.
- Modify: `config/territories.py`. Add `parse_paused_territories(raw: str | None, service_territories: tuple[str, ...]) -> tuple[str, ...]`:
  - the default is `'GB'`;
  - a code that is not a service territory raises `ImproperlyConfigured`;
  - an empty string means none paused.
- Modify: `config/settings.py`. Add `MAISON_FUNNEL_PAUSED_TERRITORIES = parse_paused_territories(os.getenv('MAISON_FUNNEL_PAUSED_TERRITORIES'), MAISON_SERVICE_TERRITORIES)`.
- Modify: `operations/security_events.py`. In `request_event`, `actor_id` is `None` when `route` starts with `api/v1/funnel/`.
- Tests: `operations/test_security_events.py` (create it if it is missing), and `config` tests in `web/tests.py` style, in a new file `operations/test_funnel_config.py`.

**Interfaces:**
- Produces:
  - `settings.MAISON_FUNNEL_PAUSED_TERRITORIES: tuple[str, ...]`, consumed by Tasks 4, 5 and 8;
  - the `/api/v1/` prefix for `core.urls`.

- [ ] **Step 1:** Write the failing tests:
  - `test_paused_default_is_gb`;
  - `test_paused_empty_string_pauses_none`;
  - `test_paused_code_outside_service_territories_is_improperly_configured`;
  - `test_funnel_route_security_event_has_no_actor_but_keeps_source_ip`;
  - `test_other_routes_keep_actor_id`.
- [ ] **Step 2:** Run `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_fa3 python manage.py test operations.test_funnel_config operations.test_security_events`. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run the same command. Expected: PASS.
- [ ] **Step 5:** Commit `config: funnel routes, paused regions (GB by default), no actor on beacon security events`.

### Task 4: Beacon endpoint (backend)

**Files:**
- Create: `core/views.py`.
- Modify: `core/urls.py` (`urlpatterns=[path('funnel/events', views.funnel_events)]`).
- Modify: `core/funnel.py`. Add:
  - `may_count(request) -> bool`: false on `Sec-GPC: 1`, on `DNT: 1`, or when the region is in `MAISON_FUNNEL_PAUSED_TERRITORIES`.
  - `region_for(request) -> str`.
  - `same_origin(request) -> bool`.
  - `published_titles(ids: set[UUID]) -> set[UUID]`: one query, `Edition.objects.filter(pk__in=ids, live_revision__isnull=False)`.
- Test: `core/test_funnel_endpoint.py`.

**Interfaces:**
- Consumes:
  - Task 2's `validate_batch` and `record`;
  - Task 3's settings and URL prefix;
  - `accounts.services.check_rate`;
  - `core.rate_limits._client_ip`;
  - `core.api.problem`, `api_response` and `DomainError`.
- Produces: `funnel_events(request) -> HttpResponse`, decorated `csrf_exempt` and `require_POST`. The order of checks is:
  1. same origin (403);
  2. content type (415);
  3. size above 4096 (413);
  4. rate limit (429, or 503 with no IP);
  5. JSON (400);
  6. `validate_batch` (422);
  7. `may_count`;
  8. published-title filter;
  9. `record`;
  10. `204`.

  The view never touches `request.user` or `request.session`.

- [ ] **Step 1:** Write the failing tests. Use the Django test `Client` with `HTTP_ORIGIN='http://testserver'` unless the test says otherwise.
  - `test_beacon_text_plain_counts_once`;
  - `test_json_batch_increments_daily_counter`;
  - `test_cross_origin_rejected_403`;
  - `test_missing_origin_with_sec_fetch_same_origin_accepted`;
  - `test_missing_origin_and_fetch_site_rejected`;
  - `test_unsupported_content_type_415`;
  - `test_body_over_4096_bytes_413`;
  - `test_mixed_batch_counts_nothing` (Review Focus 2);
  - `test_gpc_header_counts_nothing_204`;
  - `test_dnt_header_counts_nothing_204`;
  - `test_paused_region_counts_nothing_204` (territory `GB`);
  - `test_unlisted_territory_counted_as_zz`;
  - `test_unpublished_title_dropped_rest_counted` (Review Focus 4);
  - `test_61st_request_in_window_is_429_with_retry_after`;
  - `test_response_has_no_set_cookie_and_session_untouched`: a guest request returns no `Set-Cookie`; a member request leaves `session.modified` false;
  - `test_get_is_405`.
- [ ] **Step 2:** Run `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_fa4 python manage.py test core.test_funnel_endpoint`. Expected: FAIL (404).
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run the same command, and also `core accounts.test_rate_email`. Expected: PASS.
- [ ] **Step 5:** Commit `core: same-origin funnel beacon endpoint`.

### Task 5: `auth_completed` from sign-in (backend)

**Files:**
- Modify: `core/funnel.py`. Add:
  - `attribution_from_path(path: str | None) -> tuple[UUID | None, str, str]`, returning `(title, format, card)`. It parses `/(en|bn)/read/<uuid>/…` → `read`, `/listen/<uuid>/…` → `listen`, `/watch/<uuid>/` → `watch`, and `/titles/<uuid-or-slug>/` → `''`. It reads `from=c1..c4` from the query. Anything else gives `(None, '', '')`.
  - `count_auth_completed(request) -> None`. It takes the return path from the first of these that is present: `request.POST['return_to']`, `request.GET['return_to']`, `getattr(request, '_maison_google_state', {}).get('next')`. It keeps the title only if `published_titles` confirms it, applies `may_count`, and calls `record` inside `try/except DatabaseError` with a `transaction.atomic()` savepoint, so a failure is logged at warning level and swallowed.
- Modify: `accounts/signals.py` `on_login`. Call `count_auth_completed(request)` after `bind_device`.
- Test: `accounts/test_funnel_signin.py`.

**Interfaces:**
- Consumes: Task 4's `may_count`, `region_for` and `published_titles`, and Task 2's `record`.
- Produces: `auth_completed` rows with the format and card attribution that Task 6's report reads.

- [ ] **Step 1:** Write the failing tests:
  - `test_password_sign_in_returning_to_reader_counts_read`;
  - `test_return_with_from_card_records_card`;
  - `test_email_link_return_to_listen_counts_listen`;
  - `test_google_state_next_is_used`;
  - `test_tampered_return_counts_untitled` (external URL, `/en/vault/`, unknown UUID: all three count as `title=None`, `format=''`);
  - `test_gpc_on_sign_in_counts_nothing`;
  - `test_counter_failure_never_blocks_sign_in`: patch `core.funnel.record` to raise `DatabaseError`, and assert that the sign-in still redirects with 302 and that the session is authenticated (Review Focus 5).
- [ ] **Step 2:** Run `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_fa5 python manage.py test accounts.test_funnel_signin`. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run the same command, plus `accounts`. Expected: PASS.
- [ ] **Step 5:** Commit `accounts: count auth_completed from the safe return path`.

### Task 6: Staff report (backend)

**Files:**
- Create: `core/funnel_report.py`, `core/templates/core/funnel_report.html` (extends `admin/base_site.html`).
- Modify: `accounts/admin_site.py`. `PasswordPurposeAdminSite.get_urls()` prepends `path('funnel/', self.admin_view(funnel_report_view), name='funnel-report')`.
- Test: `core/test_funnel_report.py`.

**Interfaces:**
- Produces:
  - `title_funnel(start: date, end: date, region: str | None) -> list[dict]`. There is one dict per title, `{title, slug, locale, views, formats: {read|listen|watch: {preview_started, auth_completed, preview_finished, chapter_started, chapter_finished}}, switched: {listen, watch}}`.
  - `card_funnel(start, end, region) -> list[dict]`, with `{card, viewed, cta_clicked, auth_completed, chapter_started}` for `c1`–`c4`.
  - `per_hundred(step: int, previous: int) -> int | None`. It returns `None` when `previous == 0`, and otherwise rounds half up.
  - `funnel_report_view(request) -> HttpResponse`. The GET params are `start`, `end` (ISO dates; the default is the last 28 UTC days; a span above 366 days or `end < start` gets a 400 form error) and `region`.

- [ ] **Step 1:** Write the failing tests:
  - `test_report_requires_staff` (guest → admin login redirect; a non-staff member is refused);
  - `test_report_totals_by_title_and_format`;
  - `test_card_table_by_card`;
  - `test_per_hundred_none_when_previous_zero`;
  - `test_region_filter_limits_rows`;
  - `test_caption_says_events_not_people`, using the exact caption in Global Constraints;
  - `test_span_over_366_days_rejected`.
- [ ] **Step 2:** Run `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_fa6 python manage.py test core.test_funnel_report`. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run the same command. Expected: PASS.
- [ ] **Step 5:** Commit `core: staff funnel report`.

### Task 7: Client beacon module (frontend)

**Files:**
- Create: `client/funnel.ts`, `client/funnel.test.ts`.
- Modify: `client/shell.ts` (call `installFunnel(window, document)`), `client/test.mjs` (bundle `client/funnel.test.ts` alongside `state.test.ts`).

**Interfaces:**
- Consumes: the Task 1 contract shape; `<meta name="maison-funnel" content="on|off">` and `<script type="application/json" id="funnel-page">{"events":[…]}</script>` (Task 8).
- Produces:
  - `type FunnelEvent = {event: ClientEvent; title?: string; card?: "c1"|"c2"|"c3"|"c4"; format?: "read"|"listen"|"watch"}`.
  - `countingAllowed(nav: {globalPrivacyControl?: boolean; doNotTrack?: string | null}, optedOut: boolean, pageOn: boolean): boolean`.
  - `class FunnelQueue { add(e: FunnelEvent): boolean; drain(): FunnelEvent[] }`. `add` returns false for a key already seen on this page load. `drain` returns at most 20 events, and their `JSON.stringify` stays at or below 4096 bytes.
  - `FUNNEL_OPT_OUT_KEY = "maison.funnel.off"`.
  - `optedOut(storage: Pick<Storage,"getItem"> | null): boolean`. A throw counts as false.
  - `window.maisonCount(e: FunnelEvent): void`.
  - `installFunnel(win, doc): void`. It:
    - reads the page events;
    - forwards existing and future `window.maisonEvents.push({event, card})` entries, wrapping `push` and keeping the array;
    - handles delegated clicks on `[data-funnel-event]` (attributes `data-funnel-title` and `data-funnel-format`);
    - flushes on `pagehide`, on `visibilitychange` to hidden, and at 20 queued events, using `navigator.sendBeacon("/api/v1/funnel/events", body)` (text/plain). The fallback is `fetch(…, {method: "POST", keepalive: true, credentials: "omit", headers: {"Content-Type": "application/json"}})`.
    - on a 429 or any failure, drops the batch.

- [ ] **Step 1:** Write the failing `node:test` cases:
  - `funnel: GPC true blocks counting`;
  - `funnel: DNT "1" blocks counting`;
  - `funnel: opt-out flag blocks counting`;
  - `funnel: page meta off blocks counting`;
  - `funnel: storage that throws is treated as not opted out`;
  - `funnel: same event+title+card+format added once per page`;
  - `funnel: carousel views dedupe across an hour of auto-advance`: 514 pushes over 4 cards drain to 4 events (Review Focus 1);
  - `funnel: drain returns at most 20 and stays under 4096 bytes`;
  - `funnel: maisonEvents entries pushed before and after install are forwarded with card only`;
  - `funnel: 429 drops batch without re-queue`: a stub fetch returns 429, the next drain is empty and `console.error` is not called (Review Focus 3).
- [ ] **Step 2:** Run `npm run check`. Expected: FAIL (module missing).
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run `npm run check` and `npm run build`. Expected: PASS, and `static/maison/asset-manifest.json` updated.
- [ ] **Step 5:** Commit `client: first-party funnel beacon (GPC/DNT aware, once per page load)`.

### Task 8: Page events and attributed links (frontend)

**Files:**
- Modify: `web/views.py`:
  - `context()` adds `funnel_on: bool`. It is false when `trusted_territory(request)` is in `MAISON_FUNNEL_PAUSED_TERRITORIES`.
  - `page()` passes the `funnel_page: list[dict]` extra through.
  - `title()` → `[{"event":"title_viewed","title":edition_id}]`.
  - `reader()`:
    - in preview → `preview_started`/`read`;
    - signed in and not a preview → `chapter_started`/`read`, plus `card` when `request.GET["from"]` ∈ `c1`–`c4`; any other value is ignored.
  - `audio_preview()` → `preview_started`/`listen`.
  - `carousel_links()` returns one link per card, `{"c1": …, "c2": …, "c3": …, "c4": …}`. Today it returns one link per title (`giant`, `bicharak`), and three cards share `giant`. Each card's link is its book's reader target plus `?from=<card>`. The cards map to books as follows: c2 → বিচারক; c1, c3 and c4 → The Selfish Giant.
- Modify: `templates/web/home.html` (each CTA uses `carousel.c1`…`carousel.c4`), `templates/web/base.html` (the meta tag, and `{{ funnel_page|json_script:'funnel-page' }}` when present), `templates/web/reader.html` and `templates/web/player.html`. The reader's format-switch links and the preview-ending Listen/Watch links gain `data-funnel-event="format_switched" data-funnel-title="{{ edition.edition_id }}" data-funnel-format="listen|watch"`.
- Test: `web/test_funnel_pages.py`.

**Interfaces:**
- Consumes: Task 3's setting; Task 7's markup contract.
- Produces: the `funnel-page` JSON and the `data-funnel-*` attributes that Task 7 reads.

- [ ] **Step 1:** Write the failing tests:
  - `test_title_page_emits_title_viewed`;
  - `test_guest_reader_emits_preview_started_read`;
  - `test_member_reader_emits_chapter_started_with_card_from_query`;
  - `test_invalid_from_is_ignored`;
  - `test_audio_preview_emits_preview_started_listen`;
  - `test_format_switch_links_carry_data_funnel`;
  - `test_preview_ending_listen_watch_links_carry_data_funnel`;
  - `test_carousel_links_carry_from_card` (guest: inside `return_to`; member: on the target);
  - `test_paused_territory_page_meta_is_off`;
  - `test_pages_set_no_new_cookie_for_guests`: a guest GET of the title and reader pages gives a response with no `Set-Cookie`, the same as before this change.
- [ ] **Step 2:** Run `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_fa8 python manage.py test web.test_funnel_pages web.test_room_home web.test_english_interface`. Expected: FAIL on the new tests.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run the same command. Expected: PASS.
- [ ] **Step 5:** Commit `web: declare funnel page events and attribute carousel and format-switch links`.

### Task 9: Reader finish events (frontend)

**Files:**
- Modify: `client/reader.tsx`. Next to the existing `IntersectionObserver` (~:469):
  - observe `.preview-boundary` (~:1349) when `boot.preview`;
  - otherwise observe the last child of `#reading-text`.

  Each sends once per page load through `window.maisonCount`.
- Modify: `client/funnel.ts`. Add `finishEvent(boot: {preview?: boolean; edition_id: string}): FunnelEvent`.
- Test: `client/funnel.test.ts`.

**Interfaces:**
- Consumes: Task 7's `maisonCount` and `FunnelQueue` dedupe.
- Produces: `preview_finished`/`read` and `chapter_finished`/`read`.

- [ ] **Step 1:** Write the failing tests:
  - `funnel: finishEvent is preview_finished for a preview`;
  - `funnel: finishEvent is chapter_finished for a full unit`.
- [ ] **Step 2:** Run `npm run check`. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run `npm run check` and `npm run build`. Expected: PASS.
- [ ] **Step 5:** Commit `reader: count finished previews and chapters`.

### Task 10: Privacy notice and opt-out control (frontend + root)

**Files:**
- Modify (frontend):
  - `web/legal.py` `PRIVACY`: add the "Visit counting" section (spec §7, verbatim), and replace the sentence "Optional analytics and marketing require their separate preferences…" with the spec §7 amended sentence. This is wording A; it needs owner decision 2.
  - `templates/web/privacy.html`: add the control under that section. It is a `<button type="button" id="funnel-opt-out" aria-pressed>` with a `role="status"` live region, and its copy is in Global Constraints.
  - `client/funnel.ts`: add `bindOptOut(doc, storage)`, called from `installFunnel` when `#funnel-opt-out` exists.
- Modify (root): `contracts/territory-notices.json` `GB.sections`. Append the spec §7 GB section. This needs owner decision 3.
- Tests: `web/test_funnel_pages.py`, `client/funnel.test.ts`, `web/test_territory_notices.py`.

**Interfaces:**
- Consumes: `FUNNEL_OPT_OUT_KEY` from Task 7.

- [ ] **Step 1:** Write the failing tests:
  - `test_privacy_page_has_visit_counting_section`;
  - `test_privacy_page_has_opt_out_button_and_status_region`;
  - `test_old_analytics_sentence_replaced`;
  - `funnel: opt-out button toggles storage, aria-pressed and both labels`;
  - `funnel: opt-out with blocked storage shows the GPC fallback message`;
  - `test_gb_notice_mentions_statistical_exception_and_objection` (in `web/test_territory_notices.py`).
- [ ] **Step 2:** Run `npm run check` and `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_fa10 python manage.py test web.test_funnel_pages web.test_legal web.test_territory_notices web.test_english_interface`. Expected: FAIL.
- [ ] **Step 3:** Implement. The frontend commits its files and root commits the JSON row; neither edits the other's file.
- [ ] **Step 4:** Run the same commands. Expected: PASS.
- [ ] **Step 5:** Commit `web: visit-counting notice and opt-out` (frontend) and `contracts: GB visit-counting notice` (root).

### Task 11: Integration journey and release check (root)

**Files:**
- Create: `integration_tests/test_funnel_flow.py`.

**Interfaces:**
- Consumes: everything above.

- [ ] **Step 1:** Write the failing test `test_carousel_to_switch_journey_counts_each_step_once`. It is a Django test `Client` run on PostgreSQL that:
  1. GETs the home page;
  2. posts a beacon with `carousel_card_viewed`/`c1` and `carousel_cta_clicked`/`c1`;
  3. signs up or signs in with `return_to` set to the reader target with `from=c1`;
  4. GETs the reader page and posts `chapter_started` (card `c1`), `chapter_finished` and `format_switched`/`listen`;
  5. asserts that `card_funnel(...)['c1']` equals `{viewed: 1, cta_clicked: 1, auth_completed: 1, chapter_started: 1}` and that the title's `switched.listen == 1`.

  Also write `test_gpc_journey_counts_nothing`.
- [ ] **Step 2:** Run `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_fa11 python manage.py test integration_tests.test_funnel_flow`. Expected: PASS. If it fails, fix the owning lane through that lane's task, not here.
- [ ] **Step 3:** Run the full suite (`python manage.py test`, `npm run check`, `makemigrations --check --dry-run`, `operations/validate_contract_sql.py`). Expected: all pass.
- [ ] **Step 4:** Commit `maison: first-party funnel counting integrated`.
