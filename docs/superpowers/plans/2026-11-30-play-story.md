# One "Play story" player (Film | Audio only): implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Status: DRAFT. Blocked on Task 0, the owner's approval of `docs/superpowers/specs/2026-11-30-play-story-design.md`.** No task after Task 0 starts before that approval is recorded.

**Goal:** Replace the separate Listen and Watch entry points with one **▶ Play story** player that has a **Film | Audio only** switch, at `/<locale>/play/<edition>/`. The title page offers Read and Play story. Old `/listen/` and `/watch/` links redirect with their query intact.

**Architecture:**
- One Django view, `web.views.play`, builds a single bootstrap. Its parts are the existing audio bootstrap (from `player()`), the existing film bootstrap (from `video()`), `initial_mode` and the switch state.
- One React island, `client/story.tsx`, hosts the existing audio and film players as components. The pure mode rules live in `client/story-state.ts`.
- Mode changes use the existing `POST /api/v1/content/switch-position`, which already maps audio↔video through the text.
- The member's last explicit choice is stored in a new `Preferences.play_mode` field.
- There is no new flag, service, provider, storage or grant path. "Film ready" is the title page's existing rule (spec §4.1).

**Tech stack:** Django 5.2, PostgreSQL (local, port 55433), React/TypeScript islands built by `client/build.mjs` (Node 24), Playwright Chromium for browser acceptance.

## Global Constraints

- **Binding documents:** `AGENTS.md` (approved design is binding; adults only; six active regions IN, US, GB, SG, PH, TH; root alone commits and releases), `docs/APPROVED_BASELINE.md` ("Change discipline": no deviation without explicit approval), `docs/UNIFIED_READER_JOURNEY.md` (English interface; Bengali book text kept as is), and the spec above, once approved.
- **Nothing user-visible before approval.**
  - Task 0 is a hard gate.
  - After it, Tasks 1–8 are built and reviewed on this branch. None of them is deployed on its own.
  - Only Task 10 releases, after the Task 9 browser acceptance passes.
  - If the owner changes the spec, Tasks 1–8 follow the change before Task 9.
- **Film availability is not a new flag.** Film mode exists only when all of these hold:
  - `FEATURES['video']` is on;
  - `"video" in edition["formats"]` for the **live** revision (`web/views.py:264-267`, `library/services.py:265-299,400-410`);
  - `edition["published_at"]` is set.

  This is exactly what `attach_audiovisual_film publish` produces. Do not add a setting, column or flag for it. While `MAISON_VIDEO` is off on Render, which is today, production shows Audio only everywhere.
- **Unchanged:** grants, R2 keys, presigned GET lifetimes, captions endpoint, `authorize_revision`, rights, access policies, `FREE_ACCESS_ENABLED`, progress formats (`audio`, `video`), attach commands, publication gates and the service worker cache list. A diff that touches `library/services.py`, `library/timing.py`, `library/storage.py` or `operations/management/commands/attach_audiovisual_*.py` is out of scope. Stop and report it.
- **No deletion** (AGENTS). `templates/web/video.html` and the old route names stay. Old routes become redirects.
- **Zero spend.** No provider calls, no Modal, no new hosts. Browser acceptance runs against the local replica only.
- **Lanes:**
  - Frontend owns `web/`, `templates/`, `static/` and `client/`.
  - Backend owns `accounts/`, `reader/` and `core/`.
  - Media/commerce owns `library/`, `billing/` and `learning/`.
  - Root owns `contracts/`, `config/`, `operations/`, `docs/`, `skills/`, `integration_tests/`, `e2e/` and **all commits**.

  Lanes hand their diffs to root; they do not commit or push.
- **Commands:**
  - `$TEST <labels>` = `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_play_<task> DATABASE_URL='postgres://maison@127.0.0.1:55433/maison?sslmode=disable' .venv/bin/python manage.py test <labels> --noinput`. Use a unique `<task>` per concurrent run (`t2`, `t3`, `t4`…).
  - `$CLIENT` = `npm run check` (typecheck plus `client/test.mjs`, which includes `client/contracts.test.mjs`).
  - `$BUILD` = `npm run build`.
- **Commits:** root only, on this branch, one per task. End every message with the session's attribution lines.

## Interfaces fixed by this plan

```python
# web/views.py
def _initial_mode(*, audio_ready: bool, film_ready: bool, requested: str | None, low_data: bool, remembered: str) -> str:
    """'film' | 'audio'. Order: only-one-ready, explicit ?mode, low_data, remembered, default 'film' (spec §4.2)."""

def _audio_bootstrap(request, locale, edition, unit_id=None) -> dict | None   # body of today's player(); None when not ready
def _film_bootstrap(request, locale, edition) -> dict | None                  # body of today's video(); None when not ready/published
def _redirect_to_play(request, locale, edition_id, unit_id=None, mode=None) -> HttpResponseRedirect  # 302, query preserved
@require_GET @member_required @domain_view
def play(request, locale, edition_id, unit_id=None): ...
```

Bootstrap `story-bootstrap`:

```json
{"edition_id": "…", "edition_revision_id": "…", "title": "…", "locale": "bn",
 "initial_mode": "film|audio", "remembered_mode": "|film|audio", "low_data": false,
 "modes": {"film": {"ready": true, "entitled": true, "reason": null},
           "audio": {"ready": true, "entitled": true, "reason": null}},
 "audio": { /* today's player bootstrap, or null */ },
 "film":  { /* today's video bootstrap, or null */ },
 "reader_url": "…", "title_url": "…", "pass_url": "/en/pass/?return_to=…", "preferences_version": 7}
```

```ts
// client/story-state.ts
export type Mode = "film" | "audio";
export function startMode(b: {modes: Record<Mode,{ready:boolean;entitled:boolean}>; initial_mode: Mode}, saveData: boolean | undefined, explicit: boolean): Mode;
export function shouldRemember(trigger: "manual" | "explicit" | "low_data" | "screen_off", bothReady: boolean): boolean;
export function onHidden(s: {mode: Mode; playing: boolean; pip: boolean; audioReady: boolean}): "switch_to_audio" | "none";
export function legacyToPlay(path: string, search: string): string | null; // /en/listen|watch/… → /en/play/…
```

Preferences: `play_mode: "" | "film" | "audio"`, read in `GET /api/v1/me/preferences` and written by `PATCH` with `If-Match` version, as every other preference.

---

### Task 0: Owner approval gate (Root)

**Files:** `docs/OWNER_TASKS.md` and `docs/superpowers/specs/2026-11-30-play-story-design.md` (status line only).

- [ ] **Step 1:** Put the spec link and its four open questions (Q1–Q4) on the Monday page / `docs/OWNER_TASKS.md` under the 30 Nov item.
- [ ] **Step 2:** Wait. Do not start Task 1 until the owner's words are recorded. Quote them exactly, with the date, in `OWNER_TASKS.md`.
- [ ] **Step 3:** Change the spec status to "APPROVED by the owner, <date> (<quote>)". Write each answer into the spec where the question was:
  - **Q1** fixes rule 5 of §4.2.
  - **Q2** decides whether Task 7 Step 4 runs.
  - **Q3** decides whether Task 6 Step 5 runs.
  - **Q4** fixes the signed-out row of §3.2.
- [ ] **Step 4: Commit** `git add docs/OWNER_TASKS.md docs/superpowers/specs/2026-11-30-play-story-design.md && git commit -m "Play story: owner approval and answers recorded; spec approved"`.

### Task 1: Contracts (Root)

**Files:**
- Modify: `contracts/openapi.yaml`:
  - `Preferences` (`:17776`) gets `play_mode` in `properties` and `required` (next to `audio_quality_kbps`, `:17822`, `:17911`);
  - `PreferencesPatch` (`:17919`) gets `play_mode`.
- Modify: `contracts/screen-contract-matrix.csv`: S10 becomes the Play story player at `/{locale}/play/{edition_id}[/{unit_id}]` with the union of the S10 and S12 operations; S12 becomes a redirect to S10 with `mode=film`.
- Modify: `docs/superpowers/specs/2026-11-29-first-party-funnel-analytics-design.md`: append an "Amendment, Play story" note with the four §9 changes and a link to the spec. The event table text above it is untouched.

Steps:
- [ ] **Step 1: Failing check.** `$CLIENT`. `client/contracts.test.mjs` should fail once a Task 2 fixture carries `play_mode`. If it does not cover Preferences, add an assertion there in Task 5, because client files are the Frontend lane's. For now record "covered by Task 5".
- [ ] **Step 2: Edit** the schemas: `play_mode: {type: string, enum: ["", "film", "audio"], description: …}`.
- [ ] **Step 3: Run** `$TEST library.test_contract_examples web.test_site_quality` → PASS. These are the existing contract and example checks.
- [ ] **Step 4: Commit** `git commit -m "Contracts: Preferences.play_mode; S10 Play story player, S12 redirect; funnel spec amendment note"`.

### Task 2: `Preferences.play_mode` (Backend)

**Files:**
- Modify: `accounts/models.py`. After `low_data_mode` (`:62`), add `play_mode=models.CharField(max_length=8,default='',blank=True)`. In `Meta.constraints` (`:72-76`), add `models.CheckConstraint(condition=models.Q(play_mode__in=['','film','audio']),name='maison_pref_play_mode')`.
- Create: `accounts/migrations/00NN_preferences_play_mode.py`, generated by `makemigrations accounts`. It contains AddField plus AddConstraint and nothing else.
- Modify: `accounts/services.py`. Add `'play_mode'` to `fields` (`:363`) and `'play_mode':['','film','audio']` to the enum map (`:381`).
- Create: `accounts/test_play_mode.py`.

Tests (class `PlayModePreferenceTests`):
- `test_default_is_empty`: a new member's `GET /api/v1/me/preferences` returns `play_mode == ""`.
- `test_patch_film_then_audio`: PATCH with `If-Match` stores each value and bumps `version`.
- `test_patch_rejects_unknown_value`: PATCH `{"play_mode": "video"}` returns 422 `validation_error`, and the row is unchanged.
- `test_database_constraint`: `Preferences.objects.filter(pk=…).update(play_mode='x')` raises `IntegrityError`. This proves the constraint is enforced on PostgreSQL itself, not only by the service.

Steps:
- [ ] **Step 1:** Write the tests. `$TEST accounts.test_play_mode` → FAIL.
- [ ] **Step 2:** Implement. `$TEST accounts.test_play_mode accounts.tests` → PASS. `.venv/bin/python manage.py makemigrations --check --dry-run` gives no changes.
- [ ] **Step 3:** Hand off to root. **Commit** `git commit -m "Accounts: Preferences.play_mode (''|film|audio) with a database constraint, readable and patchable like other preferences"`.

### Task 3: Rate limit for the new preview path (Backend)

**Files:** modify `core/rate_limits.py:38`, adding `('GET',r'/(?:en|bn)/play/[^/]+/preview/','/api/v1/content/audio-previews/page','any')` beside the listen rule, which stays for the redirect. Test file: `core/test_public_rate_limits.py`.

- [ ] **Step 1:** Add `test_play_preview_shares_the_audio_preview_bucket`. It asserts that `/en/play/<uuid>/preview/` resolves to the same bucket as `/en/listen/<uuid>/preview/`. `$TEST core.test_public_rate_limits` → FAIL.
- [ ] **Step 2:** Implement → PASS.
- [ ] **Step 3: Commit** `git commit -m "Rate limits: /play/<edition>/preview/ shares the audio preview bucket"`.

### Task 4: Server: `play` view, redirects, link producers (Frontend)

**Files:**
- Modify `web/urls.py:30-33`. Add:
  - `path("<str:locale>/play/<uuid:edition_id>/preview/", views.audio_preview, name="play-preview")`
  - `path("<str:locale>/play/<uuid:edition_id>/<uuid:unit_id>/", views.play, name="play-unit")`
  - `path("<str:locale>/play/<uuid:edition_id>/", views.play, name="play")`

  The existing four names stay, pointing at the redirect functions `views.listen_redirect`, `views.listen_unit_redirect`, `views.watch_redirect` and `views.listen_preview_redirect`.
- Modify `web/views.py`:
  - Extract `_audio_bootstrap` from `player()` (`:1208-1229`) and `_film_bootstrap` from `video()` (`:1083-1142`). Each catches `entitlement_required`/`access_denied`/`email_verification_required` and reports `entitled: False` instead of raising.
  - `_film_bootstrap` returns None unless `media_formats_ready(edition)[1] and edition["published_at"]`, or the staff draft case: `?mode=film` on an unpublished edition for a reviewer.
  - Add `_initial_mode`, `play()` and `_redirect_to_play()`. `play()` reads `request.user.preferences.low_data_mode` and `.play_mode`. It returns `not_available` 404 when neither mode is ready. It renders the Pass panel context when neither ready mode is entitled.
  - `title()` `:246-256`: one `{"kind": "play", …}` format, URL `web:play`, plus `media_label` (`format_film_and_audio` / `audio` / `film`).
  - `preview_ending` `:296-305`: one `play_sign_in_url`, with `formats.play` in place of listen/watch.
  - Reader `:335-342`: `player_url` → `web:play`. `format_switch` becomes one `{"kind": "play", "url": play?unit_id=…&mode=<initial>}`.
  - Series resume `:1072`: `web:play` with `mode=audio`.
  - `audio_preview` `:1196-1204`: `full_player_url` becomes `web:play?unit_id=…&mode=audio`.
- Modify `web/i18n.py`: add the strings listed in spec §12 (English in both slots, as at `:508-509`).
- Create `web/test_play_story.py`. Update `web/test_player_bootstrap.py`, `web/test_video.py`, `web/test_video_film.py`, `web/test_audio_preview.py` and `web/tests.py` where they `reverse('web:player'|'web:video')` and assert a 200 page, so that they assert the redirect and then the `/play/` page.

Tests in `web/test_play_story.py`. Fixtures come from `reader.test_journey.make_book`, plus a ready `kind=video`, `provider=r2` asset and captions, built the way `web/test_video_film.py` builds them.

| Test | Asserts |
|---|---|
| `test_audio_only_title_offers_read_and_play_story` | Title HTML has exactly one `.button.secondary` with the text "Play story" linking to `/en/play/<e>/`, and no "Listen to this edition" or "Watch". |
| `test_audio_only_starts_in_audio_with_film_disabled` | Bootstrap `initial_mode == "audio"`, `modes.film.ready is False`. |
| `test_film_and_audio_start_in_film` | `@override_settings(FEATURES={…,'video':True})`, published film → `initial_mode == "film"`. |
| `test_film_is_not_ready_when_video_feature_off` | Same title with `video: False` → `modes.film.ready is False`, and the title page shows no film suffix. |
| `test_film_is_not_ready_on_a_draft_for_readers` | An unpublished film revision (staged only) gives a reader-facing `modes.film.ready is False`. A staff reviewer with `?mode=film` gets a film bootstrap. Without `mode`, the reviewer gets none. |
| `test_film_is_not_ready_with_other_provider` | `VIDEO_PROVIDER='stream'` with only r2 assets → not ready. |
| `test_low_data_preference_starts_audio` | `low_data_mode=True` → `"audio"`. With `?mode=film` → `"film"`. |
| `test_remembered_choice_wins_over_default` | `play_mode='audio'` → `"audio"`. |
| `test_explicit_mode_ignored_when_not_ready` | `?mode=film` on an audio-only title → `"audio"`. |
| `test_neither_mode_is_404` | No media → 404 `not_available`. |
| `test_signed_out_redirects_to_sign_in_with_play_return` | `return_to` is the full `/en/play/<e>/?unit_id=…` path. |
| `test_no_pass_shows_pass_panel` | `FREE_ACCESS_ENABLED=False`, `audio: paid`, no entitlement → 200 with `pass_url` and `modes.audio.entitled is False`, not 403. |
| `test_deferred_region_is_unavailable` | Trusted territory `BR` → the same page as the title (`content_unavailable`). |
| `test_legacy_listen_redirects_with_query` | `/en/listen/<e>/?unit_id=U&position_ms=5000&return_to=%2Fen%2Fvault%2F` → 302 to `/en/play/<e>/?unit_id=U&position_ms=5000&return_to=%2Fen%2Fvault%2F&mode=audio`. |
| `test_legacy_listen_unit_redirects` | `/en/listen/<e>/<u>/` → `/en/play/<e>/<u>/?mode=audio`. |
| `test_legacy_watch_redirects_to_film_mode` | `/en/watch/<e>/?position_ms=1` → `/en/play/<e>/?position_ms=1&mode=film`. |
| `test_legacy_redirect_keeps_existing_mode` | `/en/watch/<e>/?mode=audio` → `mode` is not duplicated. |
| `test_legacy_preview_redirects` | `/en/listen/<e>/preview/` → `/en/play/<e>/preview/`. |
| `test_redirects_reveal_nothing` | Unknown edition UUID → 302 (not 404), and the target then 404s. |
| `test_reader_switch_has_one_play_item` | The reader for a signed-in member has exactly one `data-format-switch="play"`. |
| `test_preview_ending_offers_play_sign_in` | The signed-out preview has `play_sign_in_url` with return `/en/play/…`. |
| `test_play_pages_are_noindex` | `<meta name="robots" content="noindex…">` on `/play/` and `/play/…/preview/`. |
| `test_bengali_titles_untouched` | Bengali edition title and part titles appear verbatim with `lang="bn"`. |

Steps:
- [ ] **Step 1:** Write the tests. `$TEST web.test_play_story` → FAIL.
- [ ] **Step 2:** Implement.
- [ ] **Step 3:** `$TEST web.test_play_story web.test_player_bootstrap web.test_video web.test_video_film web.test_audio_preview web.test_free_pass web.tests web.test_english_interface web.test_unified_language web.test_podcast web.test_site_quality` → PASS.
- [ ] **Step 4:** `$TEST library.test_film_switch library.test_film_delivery library.test_pass_split reader` → PASS (unchanged behaviour).
- [ ] **Step 5:** Hand off. **Commit** `git commit -m "Web: /play/<edition>/ Play story view (Film | Audio only), title page Read + Play story, 302 from /listen/ and /watch/ with query kept"`.

### Task 5: Client: the story island (Frontend)

**Files:**
- Create `client/story-state.ts` with the pure functions from "Interfaces".
- Create `client/story-state.test.ts` and register it in `client/test.mjs` (`entryPoints`, beside `client/state.test.ts`).
- Create `client/story.tsx`. It mounts on `#story-island`, reads `story-bootstrap` and renders the `role="group"` switch. It renders `<AudioPlayer>` or `<FilmPlayer>`, does the switch-position handover, primes one `<audio>` element on the first user Play, and handles `visibilitychange` per spec §4.3 (skipped when `document.pictureInPictureElement` is set). It sends `PATCH /me/preferences {play_mode}` on manual switches only, never blocks playback on it, and announces every switch in the polite status region.
- Modify `client/player.tsx`: export `AudioPlayer({boot, start, primedAudio, onPlace})`. Keep every control. `mount()` no longer self-mounts on `#player-island`.
- Modify `client/video.tsx`: export `FilmPlayer({boot, start, onPlace})`. Remove the `player_url` "Audio" link (`:192`). Add the "Captions are not available for this part" line when `captions_url` is null.
- Modify `client/build.mjs`: add the `story` entry. The `player` and `video` entries stay only if other pages import them (check with `grep -rn "island_script 'player'\|island_script 'video'" templates`).
- Modify `client/reader.tsx:1114-1118`: bind `[data-format-switch="play"]` (and keep `listen`/`watch` selectors for cached HTML). The handler sends the reader position through `runListenSwitch` (mode audio) or the watch switch (mode film), according to `data-mode`.
- Modify `client/media-sheets.tsx:88-98`: one `playUrl` button, "Sign in free to play the story".
- Modify `client/home.tsx:13-14`: Continue links to `/play/<e>/?unit_id&position_ms&mode=audio|film`, with the mode taken from the progress format.
- Modify `client/contracts.test.mjs`: assert that `Preferences.play_mode` is in the contract (completes Task 1 Step 1).

Tests in `client/story-state.test.ts`:
- `startMode`:
  - only audio ready → audio;
  - both ready, `initial_mode` film, `saveData` true, not explicit → audio;
  - same but explicit → film;
  - both ready but film not entitled → audio.
- `shouldRemember`: manual with both ready → true; explicit / low_data / screen_off → false; manual with one ready → false.
- `onHidden`: film playing and audio ready → `switch_to_audio`; PiP → `none`; paused → `none`; audio mode → `none`; no audio → `none`.
- `legacyToPlay`:
  - `/en/listen/<e>/?unit_id=u` → `/en/play/<e>/?unit_id=u&mode=audio`;
  - `/en/watch/<e>/` → `/en/play/<e>/?mode=film`;
  - other paths → null.

Steps:
- [ ] **Step 1:** Write the tests. `$CLIENT` → FAIL.
- [ ] **Step 2:** Implement. `$CLIENT` → PASS. `$BUILD` → `static/maison/dist/manifest.json` lists `story`.
- [ ] **Step 3:** Hand off. **Commit** `git commit -m "Client: Play story island with Film | Audio only switch, place-keeping handover, screen-off and data-saver rules, remembered choice"`.

### Task 6: Templates and style (Frontend)

**Files:**
- `templates/web/title.html`:
  - `:1` format row: `read` · `play` with the media suffix.
  - `:2` actions: Read `.button`; `<a class="button secondary" href="{% url 'web:play' … %}"><span aria-hidden="true">▶</span> {% ui 'play_story' %}</a>`. Remove the Listen, Watch and sample buttons (the sample is reached through Play story for signed-out visitors, per the Q4 answer).
  - `:3` Contents fallback to `web:play` with `?unit_id=`.
- `templates/web/player.html`: `#story-island` and `story-bootstrap`; `{% island_script 'story' %}`. The Pass panel is server-rendered inside the island host for no-JS.
- `templates/web/reader.html`: a single `data-format-switch="play"` item labelled "Play story".
- `static/maison/app.css`: `.play-mode` group. It reuses the existing 48 px pill, the gold `aria-pressed=true` state from `#parallel-toggle` (`:74`), and disabled per `DESIGN.md`. No new colour tokens.
- (Q3 = yes only) `templates/web/settings.html` / `client/account.tsx`: a "Low data: start stories in Audio only" toggle bound to `low_data_mode`.

Tests (add to `web/test_play_story.py`):
- `test_play_story_button_uses_secondary_style_and_hidden_glyph`;
- `test_title_has_at_most_two_story_actions`;
- `test_switch_markup_is_a_labelled_group`. This test renders the no-JS shell and the island markup fixture used by `web/test_player_bootstrap.py:37` for the gold focus ring.

Steps:
- [ ] **Step 1:** Write the tests → FAIL.
- [ ] **Step 2:** Implement.
- [ ] **Step 3:** `$TEST web.test_play_story web.test_peacock_theme web.test_gold_contrast_and_back web.test_w5_quality` → PASS. `$CLIENT` → PASS.
- [ ] **Step 4:** Hand off. **Commit** `git commit -m "Templates: title page Read + ▶ Play story (approved secondary style), Play story shell, reader switch"`.

### Task 7: Pass wording and the film-in-Pass condition (Frontend, Media/commerce)

**Files:**
- `web/i18n.py`: `pass_includes`, `play_part_of_pass`, `see_pass`.
- `templates/web/pass.html`: in the non-free branch, after `pass_intro`, `{% if pass_includes_true %}<p>{% ui 'pass_includes' %}</p>{% endif %}`.
- `web/views.py` `pass_page` (`:771-789`): `pass_includes_true` holds when either:
  - no live revision has `access_policy['video'] == 'paid'`; or
  - every latest Pass plan's offer `formats` includes `video`.
- `library/test_pass_split.py` (Media lane):
  - `test_todays_pass_does_not_open_a_paid_film`: policy `video: paid`, the existing `pass_entitlement()` with `['reader','audio']`, gives `entitlement_required`.
  - `test_a_pass_with_video_opens_a_paid_film`: an entitlement with `['reader','audio','video']` passes.
- (Q2 = (a) only, Media/commerce) `billing/market_pass.py:22` and `billing/founding.py:60`: new offer **versions** with `formats` including `video`. Existing offers are never edited. Add tests in `billing/` for the new versions.

Steps:
- [ ] **Step 1:** Tests: the library tests above, plus `web.test_pass_page`:
  - `test_pass_includes_line_shown_while_films_free`;
  - `test_pass_includes_line_hidden_when_paid_film_not_in_pass`.

  `$TEST library.test_pass_split web.test_pass_page` → FAIL.
- [ ] **Step 2:** Implement → PASS. Also `$TEST web.test_pass_markets web.test_free_pass billing` → PASS.
- [ ] **Step 3:** Hand off. **Commit** `git commit -m "Pass: 'Play story (audio and film)' wording, shown only while it is true; Pass split tests cover film"`.
- [ ] **Step 4 (Q2 = (a) only):** billing offer versions. **Commit** `git commit -m "Billing: new Pass offer versions include film"`.

### Task 8: Monitors, integration and e2e (Root)

**Files:**
- `skills/earnalism-security-monitor/references/baseline.json:83,85`: add `/*/play/` to `robots_disallow` and `/play/` to `sitemap_forbidden_substrings`. Leave the existing entries.
- `skills/earnalism-security-monitor/scripts/esm/live.py:639`: `SW_FORBIDDEN` gains `"/play/"`. Add or update the monitor's own test for the tuple.
- `integration_tests/test_read_listen.py`, `integration_tests/test_film_playback.py`: navigate to `/en/play/…`, assert the mode switch, and keep one legacy-URL case each.
- `e2e/production/accessibility.spec.mjs:76`: `/en/play/${edition_id}/`.

Steps:
- [ ] **Step 1:** Update them. Run `(cd skills/earnalism-security-monitor && python3 -m unittest discover -s tests)` (or the suite's documented command) → PASS.
- [ ] **Step 2:** `$TEST integration_tests.test_read_listen integration_tests.test_film_playback` → PASS (PostgreSQL).
- [ ] **Step 3: Commit** `git commit -m "Monitors and integration: /play/ in the security baseline; read/listen and film integration tests on Play story"`.

### Task 9: Browser acceptance on the local replica (Root)

Run the local server bound to 127.0.0.1 with the replica database. Build fresh first (`$BUILD`, then `collectstatic`). Use Playwright Chromium at **desktop 1440×900** and **phone 390×844** (`isMobile`, `hasTouch`). Use two local fixture titles:
- বিচারক's audio (Audio only);
- one local-only film fixture with captions on a **live** fixture revision, with `MAISON_VIDEO=1` and `MAISON_VIDEO_PROVIDER=r2` set **for the local run only** (Both).

The production video flag is not touched.

Checks, at both viewports unless marked:

1. **Title page:** exactly two story actions, Read (`.button`) and ▶ Play story (`.button.secondary`). No horizontal overflow. A screenshot of each matches the approved style (`docs/design/final/title-desktop.png` composition: one primary, then outline actions).
2. **Audio-only title:** Play story opens Audio only. Film is disabled and its reason is readable by `getByRole('group',{name:'Playback mode'})`. Playback advances 3 s, seek works, Media Session metadata is set, and Read lands on the timing paragraph.
3. **Both:** it opens in Film with the captions track `default` and showing cues. Pressing Audio only keeps the place within ±2 s via switch-position, then continues playing. Reload → Audio only (remembered). Pressing Film → film at the mapped place. Reload → Film.
4. **Explicit and low data:** `?mode=film` opens Film even with `play_mode=audio`, and a reload without `mode` returns to the remembered choice. With `low_data_mode=true`, Audio only. Emulating `navigator.connection.saveData=true` (init script) gives Audio only, and the network log shows **no** `/media/grants` request for a video asset.
5. **Screen off (desktop Chromium):** while Film plays, dispatch `visibilitychange` with `document.hidden=true` (CDP `Emulation.setFocusEmulationEnabled` plus `page.evaluate` override). The audio element plays from the mapped place and the status announces the switch. Back to visible: still Audio only. The remembered choice is unchanged. Record in the evidence that real iOS and Android lock-screen behaviour is **not** certified by this run (AGENTS: no real-device acceptance implied).
6. **Redirects:** `/en/listen/<e>/?unit_id=…&return_to=%2Fen%2Fvault%2F#part-2` and `/en/watch/<e>/#x` land on `/en/play/…` with the query intact and `location.hash` preserved. Signed out, `/en/watch/<e>/` → sign-in → after sign-in → `/en/play/<e>/?mode=film`.
7. **No Pass** (local `MAISON_FREE_ACCESS=0`, `audio: paid` fixture): the Pass panel, "Play story (audio and film) is part of the Pass", and See the Pass with `return_to`.
8. **Deferred region** (trusted territory BR on the local server): the title and `/play/` show the unavailable page.
9. **Keyboard only** (desktop): Tab reaches Play story, then the switch buttons. Enter toggles. Focus stays on the pressed button. axe-core finds no serious or critical issues on the title page, `/play/` in both modes and the Pass panel.
10. **Phone:** the switch and controls fit at 390 px. Tap targets are ≥ 44 px. The Bengali title wraps without clipping.
11. **No console errors.** Media responses are 200/206 with the right content type. Neither the service worker cache nor the sitemap contains `/play/`.

- [ ] **Step 1:** Write the run as `e2e/local/play-story.spec.mjs` (Root), and output `docs/evidence/publication-browser-20261130-play-story.json` (`status`, `checks{…}`, viewport list, screenshots under `docs/evidence/play-story-20261130/`).
- [ ] **Step 2:** Every check passes. Fix forward in the owning lane and re-run. Never edit the evidence by hand.
- [ ] **Step 3:** Send the owner the screenshots (title page at both sizes, the player in both modes) for a look before release. This is a courtesy check on the approved visual design, not a new approval.
- [ ] **Step 4: Commit** `git commit -m "Evidence: Play story browser acceptance at 1440x900 and 390x844 (local replica)"`.

### Task 10: Release and 301 follow-up (Root)

- [ ] **Step 1:** Full suites: `$TEST accounts core reader library web billing learning operations integration_tests` with a unique DB name, then `$CLIENT` and `$BUILD` → PASS. `makemigrations --check` gives no changes.
- [ ] **Step 2:** Release through the normal release record. The `accounts` migration (AddField with a default, plus AddConstraint) is safe on a live table. There is no production flag change: `MAISON_VIDEO` stays off, so production shows Audio only.
- [ ] **Step 3:** Live read-only checks:
  - signed-out `/en/titles/bicharak/` shows Read + Play story;
  - `/en/listen/<bicharak>/` 302 → `/en/play/<bicharak>/?mode=audio` → sign-in;
  - `/en/watch/<bicharak>/` 302 → `/en/play/…?mode=film`, which opens Audio only because film is not ready.

  Record them in `docs/evidence/release-20261130-play-story.md`.
- [ ] **Step 4: Commit** `git commit -m "Release record: Play story live (Audio only in production while film is off)"`.
- [ ] **Step 5 (after the owner accepts the live release):** Change the four redirect functions from 302 to 301 (one `permanent=True` each, Frontend). Update the four redirect tests to expect 301. `$TEST web.test_play_story` → PASS. **Commit** `git commit -m "Web: legacy /listen/ and /watch/ redirects become permanent (301)"`.

## Self-review

- **Spec coverage:**
  - §3 cases: Tasks 4, 6, 9.
  - §4.1 detection: Task 4 tests on feature off, draft and provider.
  - §4.2–4.4 rules and memory: Tasks 2, 4, 5, 9.
  - §5 URLs: Tasks 3, 4, 8, 10.
  - §6 wording: Task 7.
  - §7 accessibility: Tasks 6, 9.
  - §9 analytics: Task 1 note; built with the funnel plan.
  - §10 contracts: Task 1.
  - §11 "unchanged": Global Constraints stop rule.
- **Ordering:** Task 0 gates everything. No task deploys before Task 10, which needs Task 9's passing evidence.
- **Not certified here:** real iOS and Android lock-screen behaviour, R2/CDN film delivery in production, and any merchant or paid path (AGENTS).
