# First-party funnel analytics — design

Owner decision, 29 November 2026, option (b): "Our own counting, no outside service. Events are stored as counts in Maison's own database, with no cookies, no personal data and $0 cost." This closes ruling 6 of `docs/superpowers/plans/2026-11-27-read-listen-experience.md`. Status: APPROVED by the owner, 29 November 2026 ("go with your recommendations on all four"): (1) the counting endpoint is exempt from CSRF and accepts only same-origin requests, never reading the session or a cookie; (2) option A: signed-in members are counted in the totals and the privacy sentence is reworded with the new "Visit counting" paragraph; (3) GB stays paused (`MAISON_FUNNEL_PAUSED_TERRITORIES` defaults to GB) until counsel confirms the statistical-purposes exception and the owner approves the GB notice; (4) each carousel card gets its own link with an opaque `from=c1`–`c4` tag. Accounts are 18+ everywhere from 29 November (owner: no child data anywhere), so no child is counted as a member.

## 1. Goal and funnel

Count, per title and format, how often visitors move through these steps:

1. visit a title page;
2. read the free preview;
3. sign in;
4. finish the preview or a chapter;
5. switch to Listen or Watch.

The landing carousel's measurement (`docs/superpowers/specs/2026-11-22-landing-carousel-design.md`, "Measurement") goes into the same counters. Today `static/maison/room/room.js` only pushes `carousel_card_viewed` and `carousel_cta_clicked` onto `window.maisonEvents`, and nothing reads them.

Non-goals:
- counting people;
- sessions, cohorts, retention curves or A/B assignment;
- dashboards outside Maison;
- third-party scripts;
- any change to the approved visual design apart from the privacy-page control in §8.

## 2. Events and allowed fields

There are three fields, and every field is opaque:
- `title`: an Edition UUID4. The server drops it unless it names a published edition (one with a `live_revision`).
- `card`: one of `c1`–`c4`, the carousel's `data-card` values.
- `format`: one of `read`, `listen`, `watch`.

The server adds `day` (UTC date) and `region` itself. Any other field is rejected, including `user_id`, `session`, `url`, `referrer` and `ua`.

| Event | Sent by | title | card | format | Fired when |
|---|---|---|---|---|---|
| `title_viewed` | page bootstrap | required | — | — | a title page is shown |
| `preview_started` | page bootstrap | required | — | `read` or `listen` | a signed-out reader page shows a preview, or the audio preview page opens |
| `auth_completed` | **server only** | optional | optional | optional | Django `user_logged_in` fires. Title, format and card come from the safe return path. |
| `chapter_started` | page bootstrap | required | optional | `read` | a signed-in, full (non-preview) reader unit opens. The card comes from `?from=cN`. |
| `preview_finished` | reader island | required | — | `read` | the preview boundary scrolls into view |
| `chapter_finished` | reader island | required | — | `read` | the last paragraph of a full unit scrolls into view |
| `format_switched` | click | required | — | `listen` or `watch` | a Listen or Watch link is clicked, either in the reader's format switch or at the preview ending |
| `carousel_card_viewed` | `room.js` via `maisonEvents` | — | required | — | a carousel card becomes active |
| `carousel_cta_clicked` | `room.js` via `maisonEvents` | — | required | — | "Start Chapter 1 free" is clicked |

`auth_completed` is accepted from the server only. A client batch that contains it is rejected, so nobody can inflate sign-ins.

Carousel attribution: `web.views.carousel_links` returns one link per card, not one per title as it does today, and adds `from=cN` to each card's reader target. The target already sits inside `return_to` for guests. The value carries only the card id.

## 3. Ingestion endpoint

`POST /api/v1/funnel/events`, operationId `recordFunnelEvents`, tag Operations, `x-cache-policy: private_no_store`, rate policy `funnel_event`.

- **Body:** `{"events": [FunnelEvent, …]}`, with 1–20 events and at most **4096 bytes** (413 if larger).
  - `Content-Type` may be `application/json` or `text/plain;charset=UTF-8`. The second is what `navigator.sendBeacon(url, string)` sends. Any other type gets 415.
  - Bad JSON gets 400. An unknown event, unknown field, wrong field for the event, or `auth_completed` gets 422.
  - Validation is atomic: one bad event means nothing in the batch is counted.
- **Same origin:** the request needs `Origin` equal to the site origin or a `CSRF_TRUSTED_ORIGINS` entry. If `Origin` is absent, it needs `Sec-Fetch-Site: same-origin`. Otherwise the answer is 403 `cross_origin_rejected`.
- **No CSRF token (owner decision 1):** `sendBeacon` cannot send `X-CSRFToken`. Requiring the token would also force a CSRF cookie onto guests who would otherwise get none.
  - The route is therefore `csrf_exempt`. It never reads the session, the user or any cookie, so a forged request carries no one's authority. The worst it can do is inflate a count, and the origin check blocks that.
  - The approved contract says "Only webhook CSRF exempt", so this route needs the owner's approval.
- **Rate limit:** at most 60 requests per 60 s per client IP.
  - This uses the existing `accounts.services.check_rate('funnel_ip', …)`, which keeps only an HMAC digest of the IP in `maison_rate_limit_bucket` and lets it expire after two windows. This is security processing that the privacy notice already covers.
  - Over the limit, the answer is 429 with `RateLimit-*` and `Retry-After`. The client drops the batch and does not retry.
  - With no trusted client IP in production, the answer is 503 `client_context_unavailable`, as the auth routes do.
- **Success:** 204 with no body and no `Set-Cookie`. The answer is also 204 when nothing was counted, because of GPC/DNT (§9), a paused region (§7) or an unpublished title. Callers learn nothing from it.

## 4. Storage: daily aggregate counters, no raw rows

Table `maison_funnel_daily_count` (`core.FunnelDailyCount`):

| column | type | rule |
|---|---|---|
| `day` | date | UTC date of receipt |
| `event` | varchar(24) | one of the 9 events |
| `title` | uuid NULL | Edition id. A plain UUID, not a foreign key, so history outlives a withdrawn edition. |
| `card` | varchar(2) | `''` or `c1`–`c4` |
| `format` | varchar(6) | `''`, `read`, `listen` or `watch` |
| `region` | char(2) | `^[A-Z]{2}$` |
| `count` | bigint | `>= 1` |

Constraints:
- `UNIQUE (day, event, title, card, format, region) NULLS NOT DISTINCT`. This needs PostgreSQL 15 or later; Neon runs PostgreSQL 18.
- A check constraint per event that encodes the field table in §2. For example, `format_switched` requires format `listen` or `watch`, and a carousel event requires a card and no title or format.

Writes are a single `INSERT … ON CONFLICT ON CONSTRAINT maison_funnel_daily_uq DO UPDATE SET count = maison_funnel_daily_count.count + EXCLUDED.count`. Identical events in one batch are summed first.

No raw event table is needed. Every step is a count of a single event, and no step needs to join events from the same visitor. There are no IP, user-agent, user, device, session, URL, referrer or timestamp-finer-than-a-day columns.

The rows hold no personal data, so they are kept until staff delete them. Expected size is about 9 events × titles × 5 cards × 4 formats × 10 regions per day, which is small.

**Region:**
- The region is `request.territory`, which `OriginMiddleware` sets from the trusted edge header (`IN` locally).
- If that value is not in `MAISON_SERVICE_TERRITORIES`, the region is stored as `ZZ`.
- The client never sends the region.

## 5. "Unique" without personal data

Maison does not count unique visitors. It counts events.

To keep event counts close to visits without any identifier, the client sends each `(event, title, card, format)` combination at most once per page load, using an in-memory set. It uses no `localStorage`, no `sessionStorage` and no cookie. For example, a carousel left turning for an hour counts each card once. A reload counts again.

The report says this in its caption: "Counts are events (once per page load), not people. A step can exceed the step before it."

Ratios are shown as "per 100 of the previous step", never as a percentage of people.

## 6. Staff report

The report lives at `/admin/funnel/` in the existing `PasswordPurposeAdminSite` (`accounts/admin_site.py`). It is behind `admin_view` (active staff) and `StaffMFAMiddleware`. It is read-only, and it is English like the rest of the interface.

- **Filters:** a date range (default the last 28 UTC days, at most 366) and a region (all, or one service territory, or `ZZ`).
- **Table 1, funnel by title and format.** There is one block per title, named by the edition's slug and locale. Each block shows:
  - title views;
  - previews started (read, listen);
  - sign-ins returning to the title;
  - previews finished;
  - chapters started;
  - chapters finished;
  - switched to Listen;
  - switched to Watch.

  Each step also shows its "per 100 of previous step" figure.
- **Table 2, carousel by card:** cards viewed, CTA clicks, sign-ins with that card, and chapters started with that card. This is the carousel spec's per-card success measure.
- The caption text is in §5. It also states that the day is the UTC day.

## 7. Privacy and legal wording, 9 active regions

This section is a drafting position, not legal clearance. It follows the same caveat as `web/legal.py`, and counsel should review it before public launch.

**What is processed:**
- Event counts are aggregates with no identifier, so they are not personal data under any of the nine regimes below.
- The only personal data touched is transient. The IP is read in memory and its HMAC is kept in the rate-limit bucket for at most two minutes. The existing security request log records the route, with no event content.
- For this route, the security log sets `actor_id` to null. This keeps the log from becoming a member-level trail of beacons. `source_ip` stays, for its existing security purpose and retention.

**Access to the device:** the beacon script runs in the visitor's browser. It reads page state and `navigator.globalPrivacyControl`, and it stores nothing on the device. The opt-out in §8 stores only the visitor's own request not to be counted, which is strictly necessary to honour that request.

| Region | Regime | Does cookieless aggregate counting need a notice? |
|---|---|---|
| IN | DPDP Act 2023 and DPDP Rules 2025 (phased in); IT Act 2000 and SPDI Rules 2011 | No: there is no personal data in the counts. Add the general paragraph below for transparency. |
| US | No federal law; state laws such as CCPA/CPRA exclude deidentified and aggregate data. COPPA applies only to personal information. | No. Honour GPC (§9). Use the general paragraph. |
| **GB** | UK GDPR and **PECR reg. 6**, which covers storing or accessing information on terminal equipment by any technology, not only cookies | **Yes.** A script that reads device state in the browser falls under PECR even without cookies. The Data (Use and Access) Act 2025 adds a PECR exception for statistical purposes, provided clear information and a simple free way to object are given. **Owner decision 3:** confirm with counsel that this exception is in force before counting GB. Until then GB is paused (§7, setting below). |
| BR | LGPD; anonymised data is outside it (Art. 12) | No. General paragraph. |
| SG | PDPA 2012 | No. General paragraph. |
| MY | PDPA 2010, amended 2024 | No. General paragraph. |
| ID | PDP Law 27/2022 | No. General paragraph. |
| PH | Data Privacy Act 2012 | No. General paragraph. |
| TH | PDPA 2019 | No. Its cookie guidance concerns cookies, and none are used. General paragraph. |

**Paused regions:** setting `MAISON_FUNNEL_PAUSED_TERRITORIES` (env, comma-separated, default `GB`). Every code must be a service territory.
- In a paused region, pages render `<meta name="maison-funnel" content="off">`, so no beacon is sent.
- The endpoint and the `auth_completed` hook also count nothing for a paused region.

**General privacy paragraph.** This is a new section in `web/legal.py` `PRIVACY`, under the heading "Visit counting":

> Earnalism counts how often title pages, free previews, sign-ins, finished previews or chapters and switches to Listen or Watch happen, for each title, format, country and day. Only these totals are kept, in Earnalism's own database. No cookie, account, device identifier, IP address or browser details are stored with them, and no outside analytics service is used. If your browser sends Global Privacy Control or Do Not Track, nothing is counted. You can also turn counting off for this browser on this page.

**Amended sentence (owner decision 2).** The approved notice currently says: "Optional analytics and marketing require their separate preferences". The proposed wording is:

> Optional person-level analytics and marketing email require their separate preferences. The visit totals described under "Visit counting" are not person-level analytics.

**GB territory section.** This is added to `contracts/territory-notices.json` `GB.sections`, and it is used only once GB is unpaused:

> In the United Kingdom, visit counting relies on the exception for statistical purposes in the Privacy and Electronic Communications Regulations, as amended by the Data (Use and Access) Act 2025. You can object at any time, free of charge, with Global Privacy Control, Do Not Track or the "Don't count my visits" control on this page.

## 8. Opt-out control

The privacy page gets one control under "Visit counting": a button that reads "Don't count my visits". Once pressed, it reads "Count my visits again".
- It uses the existing button pattern and works with a keyboard and a screen reader. A live region announces "Visits from this browser are not counted."
- It stores `maison.funnel.off = "1"` in `localStorage`, inside try/catch. If storage is blocked, the control says that counting cannot be turned off here and that the browser's Global Privacy Control setting can be used instead.

## 9. Do-Not-Track and Global Privacy Control

**Client:** the client sends nothing if any of these holds:
- `navigator.globalPrivacyControl === true`;
- `navigator.doNotTrack === "1"` (or `window.doNotTrack === "1"`);
- the opt-out flag in §8 is set;
- the page meta says `off`.

**Server:** the server counts nothing if `Sec-GPC: 1` or `DNT: 1` is on the request. This applies to the endpoint and to the sign-in request behind `auth_completed`. The answer is 204 either way.

## 10. Lanes (AGENTS.md)

| Lane | Owns in this feature |
|---|---|
| Root | **`contracts/openapi.yaml`:** path, `FunnelEventBatch`/`FunnelEvent` schemas, `x-rate-policies.funnel_event`, `security: []` and the CSRF-exempt note. **Other contract files:** `payload-examples.json`, `api-contracts.md`, `database.sql`, `database-model.md`, `territory-notices.json` (GB section). **Config:** `config/urls.py` (include `core.urls`), `config/settings.py` and `config/territories.py` (`MAISON_FUNNEL_PAUSED_TERRITORIES`). **Operations:** `operations/security_events.py` (actor suppression). **Finish:** the integration test and the final commits. |
| Backend | `core/models.py`, `core/migrations/0002_*`, `core/funnel.py`, `core/views.py`, `core/urls.py`, `core/funnel_report.py`, `core/templates/core/funnel_report.html`, `accounts/signals.py`, `accounts/admin_site.py`, and their tests |
| Frontend | `client/funnel.ts`, `client/shell.ts`, `client/reader.tsx`, `client/test.mjs`, `web/views.py`, `web/legal.py`, `templates/web/{base,home,title,reader,player,privacy}.html`, plus their tests. `static/maison/room/room.js` is unchanged, because `shell.ts` forwards `maisonEvents`. |
| Media | none |

Interface order: root's contract and config come first, then the backend endpoint, then the frontend. The frontend depends only on the contract shape and on the `maison-funnel` and `funnel-page` markup that the frontend itself renders.

## 11. Owner decisions

1. **CSRF-exempt beacon route** with a same-origin check (§3). The alternative keeps the CSRF token, but then guests need a CSRF cookie set for counting, and `sendBeacon` must post form-encoded data.
2. **Privacy wording and the `analytics_opt_in` preference** (§7).
   - (A), recommended: aggregate counts are not person-level analytics, so signed-in members are counted. `analytics_opt_in` stays reserved for any future person-level analytics.
   - (B): members with `analytics_opt_in = false` (the default) are not counted. This leaves the sign-in, finish and switch steps nearly empty.
3. **GB under PECR:** confirm that the statistical-purposes exception is in force and approve the GB text. Until then GB stays paused.

## 12. Tests

- **Backend (PostgreSQL):**
  - validation of every row of §2;
  - atomic rejection;
  - 413, 415, 403 and 429;
  - GPC/DNT and paused regions count nothing;
  - no `Set-Cookie`, and the session is not read;
  - unpublished titles are dropped;
  - region mapping;
  - a model-field allowlist (no IP, user-agent or user column);
  - concurrent increments are not lost;
  - `auth_completed` from each return-path shape, and a counter failure never blocks sign-in;
  - the report requires staff, its totals, its ratios and its caption.
- **Frontend:**
  - node tests for consent gating, per-page dedupe, batch size and bytes, no re-queue after 429, and `maisonEvents` forwarding;
  - Django tests for the page markup, the `from=` links, the privacy section and control, and `web/test_english_interface.py`.
- **Contract:** a `client/contracts.test.mjs` test for the path, schemas, rate policy and examples, plus the contract SQL validation.
- **Integration (root):** carousel CTA → sign-in → chapter → switch, and the counters read back.

## Amendment, Play story (30 Nov 2026)

Owner-approved with the Play story design ([`2026-11-30-play-story-design.md`](2026-11-30-play-story-design.md), §9 and its "Owner approval and answers" section). Listen and Watch become one Play story player with a Film | Audio only switch. The event table in §2 is left as written; build it with these changes:

- **The `format` vocabulary stays `read | listen | watch`.** `listen` means Play story in Audio only and `watch` means Play story in Film. The database check constraint and the field table stay valid.
- **`format_switched`** fires when **▶ Play story** is clicked (title page, reader switch, preview ending). Its `format` is the mode the player will open in: `initial_mode` from the bootstrap, or `listen` if not yet known.
- **`preview_started`** with `format=listen` fires on `/play/<e>/preview/`, as it would have on `/listen/<e>/preview/`.
- **New event `play_mode_changed`:** `title` required, `format` `listen|watch` (the new mode), sent by the player island on a **manual** switch only. Automatic low-data or screen-off switches are not sent. When the funnel endpoint is added, the `FunnelEvent.event` enum gains `play_mode_changed`.
- **`auth_completed` path parsing** maps `/play/` to `format=watch` when the return path carries `mode=film`, and to `listen` otherwise.

There are no new fields, no identifiers and no storage. These remain once-per-page-load events. `operations/management/commands/funnel_report.py` needs no change.
