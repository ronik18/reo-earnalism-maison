# Release record, 22 Dec 2026: unique badge emblems and the badge-emblem table (`web 0001`)

- **Owner instructions:** "We need it unique, show me samples and do the rest autonomously." then "run the migration and update the contract files." (22 Dec 2026).
- **Later owner instructions (same day):** "merge it when CI is green, then deploy it.", "show me the live badge page once it's deployed.", "make a test badge and show me the page.", "Allow SQL run from Neon by Claude permanently."
- **Pull request:** ronik18/reo-earnalism-maison#150, merged as `419dd76655d9b6d858d1378490c7a466d20839bf` at 07:50 UTC after all four checks passed on its head `d6b1ed39`. The table was created before the merge; the release sections below were added after it.

## Database

- **Restore point (before the change):** Neon project `quiet-cloud-63128335`, branch `production` (`br-nameless-rain-aok6bsea`, the only branch), database `neondb`, `2026-12-22T06:19:07Z`, WAL LSN `0/10BEF910`, 101 applied migrations, none for `web`, no `maison_track_emblem`.
- **Migration:** `web/migrations/0001_initial.py`. Applied as the owner role `neondb_owner` in one transaction: the statement `manage.py sqlmigrate web 0001` prints, and the `django_migrations` row for `web 0001_initial`.

  ```sql
  CREATE TABLE "maison_track_emblem" ("track_id" uuid NOT NULL PRIMARY KEY, "look" smallint NOT NULL UNIQUE CHECK ("look" >= 0));
  ```

- **How it was run:** through the Neon connector's SQL tool, not `manage.py migrate`, because this session holds no database URL and none is to be typed into a chat. The difference from `manage.py migrate`: the `post_migrate` step did not run, so the content type and the four model permissions of `web.TrackEmblem` are not in `django_content_type` and `auth_permission` yet. Nothing uses them (the model has no admin). The next `manage.py migrate` on this database, for any migration, creates them and reports `web 0001_initial` as already applied.
- **Read back afterwards:** 102 applied migrations; table owner `neondb_owner`; constraints `maison_track_emblem_pkey` (primary key on `track_id`), `maison_track_emblem_look_key` (unique on `look`), `maison_track_emblem_look_check` (`look >= 0`); 0 rows; `maison_backup` can read it (default privileges). The database has 3 tracks.
- **Runtime role:** production has no `maison_app` role; the login roles are `neondb_owner` and `maison_backup`. The new table needs no grant for the role the web service uses today. If the least-privilege role of `docs/NEON_SETUP.md` is created later, `configure_runtime_role --apply` covers this table with the others.
- **Rollback:** `DROP TABLE maison_track_emblem;` and `DELETE FROM django_migrations WHERE app = 'web' AND name = '0001_initial';`. Safe while the table is empty; once looks are stored, dropping it lets tracks change emblem.

## Contract

- `contracts/database.sql`: `maison_track_emblem` added. The whole file still executes on a fresh local database (57 `maison_` tables, 56 before).
- `contracts/database-model.md`: a section for the table.
- `integration_tests/test_contract_sql_drift.py`: the table is compared with what the migration builds, like the two core tables.

## Release

- **Render service:** `srv-dbunbd8jo6nc73akbng0`. Previous live deploy: `dep-dcgo3h0m7kps739dhvgg`, commit `17d2560c` (15 Dec 2026).
- **Deploy 1:** `dep-dcl2nrrtqb8s73ctrai0`, commit `419dd766`, live at 07:57:39 UTC. No migration was pending.
- **Gap found on the first browser load, older than this change:** the page asked for `maison/dist/shell-K5ZY7OD4.js`, which returned 404, and the badge page was unstyled (the emblem drew about 35 px wide). Static release `41d0879ef5837e8f1209d349c52bebed4d9ab5073eb84c8093b17dc63419774d` was built before the certificate sheet was replaced by badges: its `bf/pages.css` has no badge rules, and its client files carry other names. The client, static and template files of `17d2560c` and `419dd766` are identical, so the deploy of 15 Dec served the same mismatch. The statement in the first version of this record that no static release was needed was wrong for that reason: none was needed for this pull request, one was owed from before.
- **Static release `88ddcc480a4121ded97a588fb923cd88b4ed4ef16dffe831d0f73580d11fde41`:** built by the rule in `docs/PROJECT_STATE.md` section 7 from `git archive origin/main` (`419dd766`), `npm ci`, `npm run build`, `manage.py prepare_public_assets`. 245 files, 11,838,259 bytes. Its `shell` file is `shell-K5ZY7OD4.js`, the name the live image serves. Uploaded to the existing public bucket `reo-earnalism-maison-public` under `static/88ddcc48.../` through the Cloudflare API with `If-None-Match: *` (245 created, none overwritten). Verified 245/245 over `https://assets-maison.theearnalism.com` by SHA-256, length, `Content-Type` and the immutable `Cache-Control`. One file (`maison/app.css` at its address without a query) answered a cached 404 for about three minutes, because that address had been probed before the upload; it verified once the cached answer expired.
- **`STATIC_RELEASE_ID`:** set to `88ddcc48...` on the Render service and read back.
- **Deploy 2:** `dep-dcl3v1rncjis73eo3c20`, commit `419dd766`, live at 09:18:17 UTC.
- **Browser check after deploy 2:** nine pages (`/en/`, the test badge, two track pages, `/en/sign-in/`, `/en/explore/`, `/bn/`, `/en/pass/`, `/en/learn/`) loaded with release `88ddcc48`, no failed request and no script error.
- **Rollback of the code:** redeploy commit `17d2560c`. The table can stay; that code does not read it.
- **Rollback of the static release:** set `STATIC_RELEASE_ID` back to `41d0879ef5837e8f1209d349c52bebed4d9ab5073eb84c8093b17dc63419774d` and redeploy. That brings back the missing scripts and the unstyled badge page.

## Test badge (production data, created and removed the same day)

- **Row:** `maison_certificate.id = 0d8bb42d-273f-4200-9188-4eb13d37d5aa`, `display_name = 'Test badge'`, `lessons_completed = 4`, track `d0f6fe7a-a895-4698-8088-441803742566` (Reading The Selfish Giant), `user_id = 1` (an active staff account), issued 2026-12-22T09:05:20Z. Inserted with one SQL statement through the Neon connector; it was the first certificate in the database. No lesson progress was recorded for the account: the badge is not evidence that the lessons were completed.
- **Page:** `https://theearnalism.com/en/badges/0d8bb42d-273f-4200-9188-4eb13d37d5aa/` (public to anyone with the link).
- **First stored look:** drawing the badge created the first `maison_track_emblem` row: that track has look 141 (motif 9, accent 2, bead pattern 0). The other two tracks get theirs when a badge of theirs is first drawn.
- **Removed** at the owner's instruction ("Remove test badge") at 2026-12-22T09:28:12Z: `DELETE FROM maison_certificate WHERE id = '0d8bb42d-273f-4200-9188-4eb13d37d5aa'` through the Neon connector, one row. Read back: 0 certificates; the badge page and its `badge.svg` answer 404; the track page and the home page answer 200. The stored look stays with the track (`maison_track_emblem` has 1 row, look 141), which is intended: the next real badge on that track draws the same emblem.

## Claude settings

- `.claude/settings.json` (merged with the pull request) allows the Neon connector's `run_sql` tool without a prompt, for every Claude session on this repository. The separate transaction tool still asks.

## Not done, and found on the way

- **Live readiness not probed.** `/api/v1/health/ready` answers 403 `probe_forbidden` from this session.
- **After-deploy security monitor not run.** `skills/earnalism-security-monitor/references/after-deploy.md` expects a scheduled task to be fired after a deploy; the account has no such task, and `docs/RELEASE_CHECKLIST.md`, which it names, is not in the repository.
- **`operations/validate_contract_sql.py` was already out of step before this change** and is left as it was: it expects 54 tables where the SQL creates 56 (now 57), and it runs the SQL without the `maison_user` table the SQL refers to. `contracts/LLD.md` and `contracts/VALIDATION.md` repeat the figure 54.
