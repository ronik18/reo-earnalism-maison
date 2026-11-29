# Release 29 Nov 2026: security hardening, paying-accounts code (checkout off), quality gates, Aesop intake

- **Owner instruction:** "Yes, go ahead with your recommendation to ship the release" (29 Nov 2026).
- **Merge:** ronik18/reo-earnalism-maison#85, merge commit `d897f9d` on `main` (head `1af0f2c`).
  - CI passed on `0141dfe`, the last commit that changes code: both "Local-first application checks" runs (push and pull_request), including the Django suite on PostgreSQL, the eav suite and the security-monitor suite.
  - Later commits touch only `production/` records and `docs/OWNER_TASKS.md`.
- **Included reviews:**
  - payments Task 10 fix `da411bb` (scoped re-review APPROVED, `billing web` 543 OK);
  - security P1 fixes from ronik18/reo-earnalism-maison#84, merged as `b8bf182` after review, with review finding I1 fixed in `da64463` and `0141dfe` (`accounts core` 275 OK; auth/web 61 OK).
- **Not in this release:** adults only and six regions (ronik18/reo-earnalism-maison#86). It is owner-approved for a second release, which also needs `MAISON_SERVICE_TERRITORIES=IN,US,GB,SG,PH,TH` set on Render first.

## Database

- **Restore point (before migrations):** Neon project `quiet-cloud-63128335`, default branch, database `neondb`, `2026-11-29T10:58:17Z`, WAL LSN `0/7A60290`, 81 applied migrations.
- **Billing tables before migrating:** empty (0 offers, orders, payments, entitlements, subscriptions, refunds, plans, invoices), checked on Neon before the release.
- **Migrations:** 11 applied by the Render pre-deploy command (`env MAISON_DATABASE_ROLE=direct python manage.py migrate --noinput`). The pre-deploy command was removed afterwards (read back as empty).
  - accounts: `0008_billing_residence`
  - billing: `0016_markets_and_paddle` through `0023_refund_payout_earnings`
  - library: `0011_guard_search_path`
  - reader: `0005_guard_search_path`
- **After the deploy:** 92 applied migrations.

## Static release

- **Release:** `06c589bf3a8d49e59dc6185e82183678da3ae95fc7dc4e633c21f92f803752c2`, 228 files, 11,616,744 bytes.
  - Built from a clean `static/maison/dist`: the first attempt carried stale chunks from earlier local builds and was discarded.
  - Against the live `efe9bcff…`, 224 files are byte-identical. The four that changed are `dist/account-KQO25MXI.js`, `dist/commerce-KT4TWGGT.js`, `dist/manifest.json` and `room/room.css`.
- **Upload:** to R2 `reo-earnalism-maison-public` under `static/<release>/` (228 × 200), then verified over HTTPS: 228/228 match sha256, size, MIME type and `public, max-age=31536000, immutable`.
- **Binding:** Render `STATIC_RELEASE_ID` set and read back. The live `/en/` HTML references only this release (31 asset URLs).

## Deploy

- **Render deploy:** `dep-dc60b04ipgvc73bcja30`, commit `d897f9d`, started 10:59:12Z, live at 11:12:38Z.
- **Rollback:**
  1. Set `STATIC_RELEASE_ID` back to `efe9bcff6780576ad5b3ec9227314b4cb21c01e513cc18919d847c173b443664`.
  2. Redeploy commit `d61b158` (the previous live deploy, `dep-dc5efvei0phs73dfe950`).
  3. If the schema must go back too, restore Neon to the restore point above.

## Live checks (11:15Z onwards, https://theearnalism.com)

- **HTTP:**
  - 200: `/en/`, `/en/explore/`, `/en/pass/`, `/en/terms/`, `/en/privacy/`, `/api/v1/health/live`, `/robots.txt`, a published title page and its reader.
  - `/bn/` returns 302 to `/en/`, by design: the interface is English-only (`web/seo.py:17`).
  - `/en/staff/review/`, signed out, returns 302 to sign-in with `return_to`.
  - `/api/v1/health/security` without the probe secret returns 403.
- **Headers:** CSP, `strict-transport-security: max-age=31536000` and `x-frame-options: DENY` are present.
- **Browser (Chromium, desktop 1440×900 and phone 390×844):** `/en/`, `/bn/`, Explore, Pass, Terms, Privacy and Sign-in load with no console errors and no horizontal overflow.
  - Terms shows the free-access wording and no "Paid plans" section.
  - Pass shows "Access now free · No payment details" with no checkout button: checkout stays off.
  - A guessed `/en/library/` path returned 404. It is not a route; the check script was wrong, not the site.

## Still open

- **Before free access is turned off:** check the Paddle buyer-terms link in a browser.
- **Payments:** attended sandbox runs (Step 6 in `docs/superpowers/plans/2026-11-28-paying-accounts-in-us-gb.md`) and Task 11.
- **Security:**
  - fixes for review E2: the rate-limit window and the member-session client;
  - the eight minor findings in the #84 review;
  - the remaining protection-plan tasks;
  - the least-privilege runtime role switch, an attended step.
- **HSTS:** `includeSubDomains` now and preload later. This is the owner decision item in `docs/OWNER_TASKS.md`.
