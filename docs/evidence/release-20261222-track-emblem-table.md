# Database record, 22 Dec 2026: the badge-emblem table (`web 0001`)

- **Owner instructions:** "We need it unique, show me samples and do the rest autonomously." then "run the migration and update the contract files." (22 Dec 2026).
- **Pull request:** ronik18/reo-earnalism-maison#150. Not merged and not deployed when this was written: the table was created ahead of the code. The code now live does not read or write it.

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

## Not done, and found on the way

- **Not deployed.** The emblem change goes live only when the pull request is merged and deployed. A static release is not needed for it (no file under `static/` or `client/` changed).
- **Live readiness not probed.** `/api/v1/health/ready` answers 403 `probe_forbidden` from this session.
- **`operations/validate_contract_sql.py` was already out of step before this change** and is left as it was: it expects 54 tables where the SQL creates 56 (now 57), and it runs the SQL without the `maison_user` table the SQL refers to. `contracts/LLD.md` and `contracts/VALIDATION.md` repeat the figure 54.
