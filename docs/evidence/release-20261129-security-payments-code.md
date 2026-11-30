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

## Second release, 29 Nov 2026: adults-only accounts and six active regions (#87)

- **Owner instruction:** "Yes, merge it after #85" (29 Nov 2026). This merges ronik18/reo-earnalism-maison#86 on top of #85, with the conflicts resolved in `c0f849b` and the nine-region leftovers removed in `e45654a`.
- **Merge:** ronik18/reo-earnalism-maison#87, merge commit `c3d0fd7` on `main`. CI passed on `677ec28`, the last commit that changes code; later commits are documents only.
- **Review:** an independent review APPROVED the merge with no code defects (`accounts web billing` 839 OK; territory, publication and licensing 33 OK). The implementer ran the full suite: 1825 tests, only the two PG17/18-only checks failing locally.
- **Production read-only checks before deploy (Neon):**
  - 5 accounts, 0 guardian-managed, 0 billing residences;
  - 0 active BR/MY/ID download licences, cache references or queued purges;
  - every live title's approved rights cover all six regions.
- **Restore point:** `2026-11-29T16:19:19Z`, WAL LSN `0/7C56D60`, 92 migrations. No migrations in this release.
- **Render settings:** `MAISON_SERVICE_TERRITORIES` changed from `IN,US,GB,BR,SG,MY,ID,PH,TH` to `IN,US,GB,SG,PH,TH`, set before the deploy. The new code refuses to start with BR, MY or ID.
- **Static release:** `3304046e5ce1236ffd5990e0962da0afc5b70009eff407943a28665d70fba3ae`, 228 files, clean build. It differs from `06c589bf…` in `dist/support-MYGGJK2R.js` and `dist/manifest.json`. Uploaded 228 × 200 and verified 228/228.
- **Deploy:** `dep-dc6514p7lnhs73e1h7fg`, commit `c3d0fd7`, live at 16:31:37Z.
- **Rollback:**
  1. Set `MAISON_SERVICE_TERRITORIES` back to the nine-region value and `STATIC_RELEASE_ID` back to `06c589bf3a8d49e59dc6185e82183678da3ae95fc7dc4e633c21f92f803752c2`.
  2. Redeploy `d897f9d`. The old code accepts both territory values.
- **Live checks:**
  - **HTTP:** `/en/`, Explore, Terms, Privacy, Sign-up, Contact and `/api/v1/health/live` return 200, and every page loads only the new static release.
  - **Browser (desktop 1440×900, phone 390×844):** Sign-up and Terms carry the 18+ wording, with no overflow and no console errors.
  - **Privacy:** says accounts are for adults aged 18 or older in every country served.
  - **Contact:** shows the email address only, because the support form is not configured in production. The adult notice belongs to the form and appears only with it.
- **Not certified here:** the deferred-region 403 from a real BR, MY or ID connection. A request with a hand-set country header can't fake Cloudflare's country, so it proves nothing. The behaviour is covered by the reviewed tests.

## Third release, 30 Nov 2026: narration-only Listen, audiovisual tooling, per-title Modal caps (#89, #90)

- **Owner instruction:** "Yes, ship when green" (30 Nov 2026).
- **Merges:**
  - ronik18/reo-earnalism-maison#89: merge `608edfa`; CI passed on its head `0166178`.
  - ronik18/reo-earnalism-maison#90: merge `60f969c`.
- **First build failed:** deploy `dep-dc6ffcs9v7es73dnvarg` (`608edfa`) failed in the Docker frontend stage.
  - Cause: `npm run check` hit ENOENT. Client tests from #88 read `contracts/payload-examples.json`, `contracts/api-contracts.md`, `contracts/sentence-split-golden.json`, `static/maison/app.css` and `static/maison/room/room.css`, but the stage copied only `openapi.yaml` and `offline-worker.js`.
  - Effect: production stayed on `c3d0fd7`, and no migrations ran.
  - Fix (#90): the frontend stage copies `contracts/` and `static/`. A copy of exactly what the stage receives gave 111/111 client checks passing.
  - `STATIC_RELEASE_ID` was set back to the previous release while the fix was prepared.
- **Restore point:** `2026-11-30T04:11:28Z`, WAL LSN `0/7FC6428`, 92 migrations.
- **Migrations:** 5, applied by the pre-deploy command, which was then removed (97 in total):
  - `accounts 0007_reader_theme_system`, `accounts 0009_merge_…`;
  - `library 0008_r2_film_assets`, `library 0009_timingmap_chapters`, `library 0012_merge_…`.
- **Static release:** `25e3f9d19793f7a8c42f2e05d4344879c43d2694ea3d52d17e9d1a745a98d479`, 229 files from a clean build. Uploaded 229 × 200 and verified 229/229.
- **Deploy:** `dep-dc6fvvc9v7es73dpcj50`, commit `60f969c`, live at 05:02:55Z.
- **Rollback:**
  1. Set `STATIC_RELEASE_ID` to `3304046e5ce1236ffd5990e0962da0afc5b70009eff407943a28665d70fba3ae` and redeploy `c3d0fd7`.
  2. The five new migrations are additive. Roll back the schema only from the restore point.
- **Live checks (Chromium, desktop 1440×900 and phone 390×844):**
  - These all return 200 with no console errors and no overflow: `/en/`, Explore, Pass, Terms, the বিচারক and Selfish Giant title pages, and the Selfish Giant reader.
  - `/en/listen/<বিচারক>/` signed out redirects to sign-in.
  - `/en/staff/review/` signed out returns 302.
  - Every page loads the new static release.
  - **Not certified:** signed-in member audio playback on production.
- **Monday page:**
  - Dry run `job-dc6g7gdg1s2s73cet84g`, then `job-dc6g8mou01pc73c9qng0`, queued 7 pending clearance items: `audiovisual-clearance-<slug>-20261130.json` for thakurda, madhyabartini, megh-o-roudra, samapti, prayashchitta, apad and manbhanjan. Each is labelled with its duration, score and take prefix.
  - বিচারক's approved audio record and its film record were skipped.
  - Nothing is staged or published until the owner approves each item.
- **Film path:** shipped but off. No `MAISON_VIDEO_PROVIDER` / video flag is set on Render.
