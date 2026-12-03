# Concept B+F → production app: shared context (read first, every task)

**Goal.** The Django app (templates/web, static/maison, client/*.tsx) must look, feel and behave like the approved B+F mocks, with no loss of existing function, i18n (en/bn), accessibility, security or tests' intent.

**Source of truth for the mocks** (all in `design-review/`):
- Visual spec: `screenshots/concept-bf/*.png` (1440 and 390; reader3d-* are the 3D reader states). Open the PNGs with the Read tool; compare your result against them by screenshot.
- Markup/CSS/behaviour spec: `prototypes/concept-bf/` — `luxe.css` (all styles, read the whole file; later rules override earlier ones, the last logo block is final), `index.html library.html book.html pass.html reader.html listen.html watch.html reader-scroll.html`, `book.css`+`book.js`+`reader.js` (3D paperback), `bf.js` (player/menu code), `bookpage.js`, `NOTES.md`. Fonts/covers: `prototypes/shared/`. Tokens: `/DESIGN.md` (Ivory/Burgundy/Gold only; no new colours).
- Mock content (16 books, covers) is fixture content. The app shows whatever the database holds (local seed: 2 test titles with placeholder covers). Match structure, styling, spacing, type and behaviour, not the fixture text. Do not hard-code mock book data.

**Binding owner constraints (do not deviate)**
1. Header height must NOT grow: 76px desktop/tablet, 64px phone (≤600px), plus the 1px rule. The logo is enlarged by zoom only: `static/maison/logo.png` is 1400x500 with transparent margin (artwork box x83-1197, y102-383). Show it at img height 114px (desktop, ≥861px), 100px (≤860px), 86px (≤600px) with negative margins that trim the transparent margin (top ≈ -0.204×height, bottom ≈ -0.234×height, left ≈ -0.059×width; width = 2.8×height), inside a header of the heights above. Never re-encode or edit the logo pixels. The mock's final logo rule is at the end of `luxe.css`.
2. Header nav collapses to the Menu button at ≤1199px (see luxe.css); Sign in and the CTA never wrap.
3. Departures from DESIGN.md are not allowed without owner approval; use only its tokens.
4. Adults-only product; no child data; six active regions (IN, US, GB, SG, PH, TH). Do not touch rights/publication logic.

**Environment (already set up; do not reinstall)**
- venv `/tmp/venv`; Postgres 16 running on 127.0.0.1:5432; `export DATABASE_URL=postgresql://maison:maison@127.0.0.1:5432/maison`. DB already migrated and seeded (`seed_local_pilot`): English edition `20000000-0000-4000-8000-000000000001`, unit `40000000-0000-4000-8000-000000000001`; Bengali edition `...0002`/unit `...0002` (same patterns).
- Run your own dev server on YOUR port: `cd /home/user/reo-earnalism-maison && DATABASE_URL=... /tmp/venv/bin/python manage.py runserver 127.0.0.1:<PORT> --noreload` (restart it after template changes; `--noreload` caches templates). Ports: T1 8101, T2 8102, T3 8103, T4 8104, T5 8105, T6 8106, T7 8107. Port 8008 belongs to the controller.
- JS bundle: `npm run build` (node_modules is installed; output `static/maison/dist`, git-ignored). `npm run typecheck` and `npm test` for client code.
- Python tests: `MAISON_TEST_DB_NAME=maison_<yourtaskid> /tmp/venv/bin/python manage.py test web.<module> --parallel 1` (unique DB name per task, never share). Baseline: all 343 `web` tests passed before this work (see `/tmp/web-base.log`); you must leave them passing.
- Screenshots: Playwright is importable (`NODE_PATH=$(npm root -g)`; Chromium preinstalled; do not run `playwright install`). Use viewport 1440x900 and 390x844, full page, wait for fonts and lazy images.
- Audit: `@axe-core/playwright` is in node_modules; zero serious/critical violations on your pages at 1440 and 390, no horizontal scroll at 320, 390, 640, 1100, 1440 and at 200% zoom.

**Rules for every task**
- Edit ONLY the files your task lists as yours. If you need a change elsewhere, stop and report it; do not edit it. Do NOT commit, push, stash, reset or delete other people's files; the controller commits.
- No new dependencies, no external network assets or fonts (self-hosted `static/maison/fonts` only), no inline third-party scripts, keep the existing CSP-safe patterns (check `config/settings.py` CSP and how existing templates load scripts/styles).
- Keep every existing template block, context variable, `data-*` hook, ARIA attribute, form field/name, CSRF token, URL name and `{% ui %}` i18n key that JS or tests rely on. Bengali (`/bn/`) must render correctly. Add new UI strings through the existing i18n mechanism (`web/i18n.py` is NOT yours: if you need a new key, list it in your report with en and bn text, and use `{% ui 'key' %}` only for keys that exist; use the existing keys otherwise).
- Tests that assert the OLD markup/theme must be updated to assert the equivalent B+F behaviour in your lane's test files; never delete a test or weaken what it protects; list every changed assertion in your report.
- Performance: per-page CSS in its own file under `static/maison/bf/`, loaded only on that page via the template's `{% block %}`; no layout-shifting images (width/height set); lazy-load below-fold images; preload only the headline font on a page; keep `content-visibility:auto` patterns from the mocks; prefers-reduced-motion respected; visible focus.
- Verify by evidence: screenshots at 1440 and 390 beside the mock PNG, axe result, test output. Report format: status (DONE / DONE_WITH_CONCERNS / BLOCKED), files changed, commands run with pass/fail, what you could not run, deviations from the mock and why, risks. A worker that reports green without having run a check is wrong.
