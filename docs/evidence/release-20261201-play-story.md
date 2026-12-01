# Release 1 Dec 2026: Play story (one page, Film | Audio only), Low data, film stays off

- **Owner instruction:** "Yes, ship it (Recommended)" (1 Dec 2026), after the final whole-branch review (no Critical findings, no release blockers). Follow-ups that must be fixed **before film is switched on**, which the owner chose to do after this release: the film opening inside the docked mini player after a soft navigation, and the staff-draft "Coming soon" label.
- **Merge:** ronik18/reo-earnalism-maison#92, merge commit `30fbf8354eed3f245c12e9dd71db9bd1319ce596` on `main`.
  - CI passed on `1efb489`: both `postgres-acceptance` and both `eav-skill-tests` runs.
  - Two CI faults were fixed on the way, neither in the shipped app: Modal cap tests that depended on the calendar month (failed from 1 Dec; pinned in `95a3ae6`, mirrored in `1efb489`), and an intermittent teardown deadlock in the browser tests (`c9f4852`).
- **Included:** Play story (Tasks 1-11), the audiovisual lane's #91 tooling (eav only, not deployed code), ElevenLabs narration tooling Tasks 1-2, and the design and plan documents.

## Database

- **Restore point (before migrating):** Neon project `quiet-cloud-63128335`, default branch, database `neondb`, `2026-12-01T04:38:15Z`, WAL LSN `0/86FD2F0`, 97 applied migrations, `accounts 0010` not applied.
- **Migration:** `accounts/migrations/0010_preferences_play_mode.py` (adds `Preferences.play_mode`, `db_default=''`), applied by the Render pre-deploy command `env MAISON_DATABASE_ROLE=direct python manage.py migrate --noinput`. The command was removed afterwards (read back as empty).
- **After:** 98 applied migrations; `accounts 0010` present; 5 preferences rows, all with the default `play_mode`.

## Static release

- `478cd661aea365b1f4f1f76700953743cddfa1552e63dbd0c7b55b9d5d1efceb`, 233 files, 11,671,453 bytes, from a clean build.
- Uploaded to R2 `reo-earnalism-maison-public` under `static/<release>/` (233 x 200) and verified over HTTPS: 233/233 match sha256, size, MIME type and `public, max-age=31536000, immutable`.
- Render `STATIC_RELEASE_ID` set and read back. The live `/en/` HTML references only this release (31 asset URLs).
- Against the previous release `25e3f9d1…`, 208 of 233 files are byte-identical.

## Deploy

- **Render deploy:** `dep-dc75hoc0916s73el9jeg`, commit `30fbf83`, started 05:19Z, live at 05:33:49Z.
- **Rollback:**
  1. Set `STATIC_RELEASE_ID` back to `25e3f9d19793f7a8c42f2e05d4344879c43d2694ea3d52d17e9d1a745a98d479`.
  2. Redeploy commit `60f969c` (previous deploy `dep-dc6fvvc9v7es73dpcj50`).
  3. The new column is additive and old code ignores it (tested on PostgreSQL). Restore the schema only from the restore point above if ever needed.

## Live checks (https://theearnalism.com, Chromium at 1440x900 and 390x844)

- **HTTP 200:** `/en/`, Explore, Pass, Terms, `/api/v1/health/live`, `/robots.txt`.
- **Headers:** CSP, `strict-transport-security: max-age=31536000`, `x-frame-options: DENY`.
- **Title page (বিচারক):** exactly two actions, "Read the free preview" and "▶ Play story". Titles with no audio yet (e.g. আপদ) show no Play story button.
- **Sample:** `/en/play/<বিচারক>/preview/` returns 200 with the audio element and the title heading. Other titles have no approved sample and return 404 there, as designed.
- **Signed out:** `/en/play/<e>/` goes to sign-in with `return_to=/en/play/<e>/`.
- **Old links:** `/en/listen/<e>/?unit_id=…&return_to=…` returns 302 to `/en/play/<e>/` with the query intact and `mode=audio` added, then to sign-in with the full return path. All 6 live titles checked.
- **Pass page:** loads; no console errors; no horizontal overflow.
- **Console:** 0 errors, 0 HTTP responses >= 400, at both sizes.
- **Film:** off in production (no `MAISON_VIDEO_PROVIDER`), so every title shows Audio only.

## Not certified here

- Signed-in member playback on production (audio and the Settings Low data switch).
- Real iOS and Android lock-screen behaviour.
- R2/CDN delivery beyond the static files above, merchant or payment flows, rights.
- The live robots check will list `/*/play/` as a known gap beside `/*/listen/` and `/*/watch/`: `web/seo.py` emits none of them.
