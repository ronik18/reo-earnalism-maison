# Neon setup and audit — 18 November 2026

The owner approved retaining PostgreSQL 18 in the existing Singapore project and updating the LLD baseline. This is a version baseline approval, not a claim that compatibility and launch acceptance have completed.

## Installed configuration

- Installed global Neon CLI 9.6.0 using `npm i -g neon@latest`.
- Ran the requested `neon init -y --org-id org-misty-dew-00335964 --project-id quiet-cloud-63128335 --branch production --services postgres` in this dedicated repository.
- Init created `neon.ts` (Postgres only, Auth disabled), an ignored `.neon` project link, and added `@neon/config` and `@neon/env` package dependencies. Existing frontend scripts and concurrent work are preserved; a private pre-init snapshot is retained under ignored `.local/neon-init-preimage/`.
- Init installed user-level neon-postgres plugin 3.0.9 for Codex, Claude Code, Claude Desktop, Cursor and VS Code, plus Neon skills/MCP configuration for GitHub Copilot CLI. Existing configuration was retained. No duplicate project MCP server was added.
- Fetched the requested skill from [Neon](https://neon.com/.well-known/agent-skills/neon/SKILL.md). Its SHA-256 is `e8309b1ae5166a702c2b23dd5e05d25410f13d8c1475d8971762ee22e7a1f2e3`, byte-identical to the installed plugin skill.
- The installed plugin configures OAuth MCP at `https://mcp.neon.tech/mcp`, with no embedded API key. MCP tools are not exposed in this already-running session, so installation/configuration is verified but an MCP tool call is not claimed. Authenticated CLI access works.
- Completed browser-backed `neon login`. `neon config plan` and `neon deploy` report no infrastructure changes and only Postgres utilized. Deploy pulled five variables into ignored `.env.local`, permission 0600. The Functions hostname variable does not enable Functions.
- Added ignored env-file patterns, optional explicit dotenv loading, pooled/direct connection selection and full TLS verification in Django. Env values and credentials remain untracked.

## Verification

The original certificate lookup and unsupported pooled startup-timeout failures are resolved. The app uses a trusted platform CA bundle and full certificate/hostname verification. A direct-only setup command provisions current-role/database timeout defaults; fresh pooled connections report5s/2s/10s, and a six-second query was cancelled after5.08seconds.

All37 migrations are applied to PostgreSQL18.7 with zero pending. The actual draft book browser journey passes against Neon using the local private-media adapter. Full evidence, exact IDs, parallel-lane status and remaining public-launch qualifications are in [NEON_VALIDATION_HANDOFF.md](NEON_VALIDATION_HANDOFF.md).

No new paid infrastructure, public publication, cutover or legacy changes occurred. Django/psycopg remain the runtime; Node is build/config tooling only. No Neon Functions, Auth, object storage, AI gateway or realtime service was added. MCP installation/configuration was checked, but an MCP tool call is not claimed in this existing session.

## Least-privilege runtime role (Task A5, owner-approved 28 November 2026)

The web service's pooled `DATABASE_URL` runs as `maison_app`, which reads and writes rows in `public` but cannot create, alter or drop schema objects. The direct URL (`DATABASE_URL_UNPOOLED`/`DATABASE_DIRECT_URL`) stays the owner role: migrations, `configure_database_timeouts` and `configure_runtime_role` run only with `MAISON_DATABASE_ROLE=direct`, so `maison_app` never runs migrations.

- Create `maison_app` by SQL as the owner (`CREATE ROLE maison_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD …`), not in the console, which may grant `neon_superuser`. The password is generated for that one statement and entered only in the Render `DATABASE_URL`; it is never written to the repository, a release record or chat.
- `env MAISON_DATABASE_ROLE=direct python manage.py configure_runtime_role --role maison_app --print` shows the grants; `--apply` runs them: `CONNECT`, `USAGE` on `public`, no `CREATE`, `SELECT/INSERT/UPDATE/DELETE` on all tables, `USAGE, SELECT` on all sequences, `ALTER DEFAULT PRIVILEGES FOR ROLE <owner>` so tables later created by migrations follow, and the 5s/2s/10s timeouts for the new role. It refuses a role that is still owner-like.
- `/api/v1/health/ready` reports `runtime_role_is_owner` (owner of objects, superuser, CREATEROLE, CREATEDB, `neon_superuser` membership, CREATE on `public` or the database); it is reported, never a readiness failure. The security monitor reads the same check.
- Rehearse on a Neon branch before production, and keep the previous `DATABASE_URL` in Render's history and the release record (by reference, never the value) for rollback.
