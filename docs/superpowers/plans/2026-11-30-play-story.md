# One "Play story" player (Film | Audio only): implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Status: APPROVED spec; Task 0 done (owner approval and answers, commit `c0f6a27`).** Revised 30 Nov 2026 after the pre-flight scan (`.superpowers/sdd/2026-11-30-play-story/preflight.md`, 50 rows, 26 rulings, all accepted by the coordinator). Code references were re-checked at `c0f6a27`.

**Goal:** Replace the separate Listen and Watch entry points with one **▶ Play story** player that has a **Film | Audio only** switch, at `/<locale>/play/<edition>/`. The title page offers Read and Play story. Old `/listen/` and `/watch/` links redirect with their query intact.

**Owner answers (binding, spec "Owner approval and answers (30 Nov 2026)"):**
- **Q1 Film everywhere.** Start in Film when a published film exists. Use Audio only when low data is on (the Settings switch or the browser's Save-Data) or the member chose Audio only before. No region default. An explicit `mode` that the **server** wrote into a reader-switch link must not override the data saver (see Task 6, reader switch).
- **Q2 Film free for now.** The Pass wording is "Play story (audio)". There is no film-in-Pass condition and no billing change.
- **Q3 Yes, add the switch.** A visible "Low data" toggle in Settings writes `Preferences.low_data_mode`. When it is on, Play story starts in Audio only **and uses the lower audio quality** (48 kbps). Save-Data is also respected.
- **Q4 Free sample, then sign-in.** A signed-out visitor's Play story opens the approved public audio sample (the existing `audio_preview` page, which ends in a sign-in prompt) where one exists. Otherwise it goes straight to sign-in with `return_to=/en/play/<e>/`.

**Architecture:**
- One Django view, `web.views.play`, builds a single bootstrap from the existing audio bootstrap (today's `player()`), the existing film bootstrap (today's `video()`), `initial_mode` and the switch state. It renders a new shell, `templates/web/play.html`.
- One React island, `client/story.tsx`, hosts the existing audio and film players as components. The pure rules live in `client/story-state.ts`.
- The free sample keeps its own page: `templates/web/player.html` and `client/player.tsx` `mount()` on `#player-island` stay, for `audio_preview` only.
- Mode changes use the existing `POST /api/v1/content/switch-position`, which already maps audio↔video through the text.
- The member's last manual choice is stored in a new `Preferences.play_mode` field.
- There is no new flag, service, provider, storage or grant path. "Film ready" is the title page's existing rule (spec §4.1), held in one helper, `story_modes_ready`.

**Tech stack:** Django 5.2, PostgreSQL (local, port 55433), React/TypeScript islands built by `client/build.mjs` (Node 24), Playwright Chromium for browser acceptance.

## Global Constraints

- **Binding documents:** `AGENTS.md` (approved design is binding; adults only; six active regions IN, US, GB, SG, PH, TH; root alone commits and releases), `docs/APPROVED_BASELINE.md` ("Change discipline": no deviation without explicit approval), `docs/UNIFIED_READER_JOURNEY.md` (English interface; Bengali book text kept as is), and the approved spec `docs/superpowers/specs/2026-11-30-play-story-design.md` **as amended by its final "Owner approval and answers" section**. Where the spec body still carries pre-answer text (Task 1 lists the seven places), the answers win.
- **Nothing user-visible before the release task.**
  - Tasks 1–10 are built and reviewed on this branch, one commit each. None is deployed on its own.
  - Only Task 12 releases, after the Task 11 browser acceptance passes.
  - If the owner changes the spec, Tasks 1–10 follow the change before Task 11.
- **Film availability is not a new flag.** Film mode exists only when all of these hold:
  - `FEATURES['video']` is on;
  - `"video" in edition["formats"]` for the **live** revision (`web/views.py:262-265` `media_formats_ready`, `library/services.py:265-299,400-410`);
  - `edition["published_at"]` is set.

  This is exactly what `attach_audiovisual_film publish` produces. Do not add a setting, column or flag for it. While `MAISON_VIDEO` is off on Render, which is today, production shows Audio only everywhere.
- **Unchanged:** grants, R2 keys, presigned GET lifetimes, captions endpoint, `authorize_revision`, rights, access policies, `FREE_ACCESS_ENABLED`, Pass offers and `billing/`, progress formats (`audio`, `video`), attach commands, publication gates and the service worker cache list. A diff that touches `library/services.py`, `library/timing.py`, `library/storage.py` or `operations/management/commands/attach_audiovisual_*.py` is out of scope. Stop and report it, **with one exception:**
  - **Coordinator-approved exception (Q3), 30 Nov 2026:** Task 4 may change `_preferred_kbps` in `library/services.py` (today `:1231-1234`) and add its tests. Nothing else in `library/services.py` changes: no grant, storage, R2, rights or timing code. Any other hunk in that file is still a stop-and-report.
- **No deletion** (AGENTS). `templates/web/video.html`, `templates/web/player.html` and the old route names stay. Old routes become redirects.
- **Zero spend.** No provider calls, no Modal, no new hosts. Browser acceptance runs against the local replica only.
- **Lanes** (exclusive; lanes hand diffs to root and do not commit or push):
  - **Frontend:** `web/`, `templates/`, `static/`, `client/`.
  - **Backend:** `accounts/`, `reader/`, `core/`.
  - **Media:** `library/`.
  - **Root:** `contracts/`, `config/`, `operations/`, `skills/` (and its tracked mirror `.agents/skills/earnalism-security-monitor/`), `docs/`, `integration_tests/`, `e2e/`, and **all commits**.
- **Commands:**
  - `$TEST <labels>` = `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_play_<task> DATABASE_URL='postgres://maison@127.0.0.1:55433/maison?sslmode=disable' .venv/bin/python manage.py test <labels> --noinput`. Every task's tests run on PostgreSQL. Use a unique `<task>` per concurrent run (`t2`, `t3`, `t4`…).
  - `$CLIENT` = `npm run check` (typecheck plus `client/test.mjs`, which bundles `client/state.test.ts` and runs `client/contracts.test.mjs` and `client/worker.test.mjs`).
  - `$BUILD` = `npm run build` (writes the untracked `static/maison/dist/manifest.json`; `{% island_script %}` raises for a name the manifest lacks).
- **Commits:** root only, on this branch, one per task. End every message with the session's attribution lines.

## Interfaces fixed by this plan

```python
# web/views.py
def story_modes_ready(edition) -> tuple[bool, bool]:
    """(audio_ready, film_ready). audio_ready = media_formats_ready(edition)[0];
    film_ready = media_formats_ready(edition)[1] and bool(edition["published_at"]).
    The one rule for title(), preview_ending(), the reader switch and play()."""

def _initial_mode(*, audio_ready: bool, film_ready: bool, requested: str | None, low_data: bool, remembered: str) -> str:
    """'film' | 'audio'. Order: only-one-ready, explicit ?mode, low_data, remembered, default 'film' (spec §4.2)."""

def _audio_bootstrap(request, locale, edition, unit_id=None) -> dict | None   # body of today's player() (:1209-1230); None when not ready
def _film_bootstrap(request, locale, edition, unit_id=None) -> dict | None    # body of today's video() (:1082-1142); path unit_id wins over GET['unit_id']
def _redirect_to_play(request, locale, edition_id, unit_id=None, mode=None, preview=False, permanent=False) -> HttpResponseRedirect  # query preserved
def listen_redirect(request, locale, edition_id): ...           # thin wrappers over _redirect_to_play
def listen_unit_redirect(request, locale, edition_id, unit_id): ...
def watch_redirect(request, locale, edition_id): ...
def listen_preview_redirect(request, locale, edition_id): ...
@require_GET @member_required @domain_view
def play(request, locale, edition_id, unit_id=None): ...
```

`play()` reads preferences with `Preferences.objects.get_or_create(user=request.user)` (the same lazy creation as `accounts/views.py:29` and `accounts/services.py:356,376`), never `request.user.preferences`, because `domain_view` turns `ObjectDoesNotExist` into a 404 (`web/views.py:113-114`).

Bootstrap `story-bootstrap`:

```json
{"edition_id": "…", "edition_revision_id": "…", "title": "…", "locale": "bn",
 "initial_mode": "film|audio", "explicit_mode": false, "remembered_mode": "|film|audio", "low_data": false,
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
export function persistAction(current: {editionId?: string; revisionId?: string; preview?: string} | null, boot: {edition_id: string; edition_revision_id: string}, mode: Mode): "take" | "close_and_take" | "continue_existing" | "release";
export function switchModel(modes: Record<Mode,{ready:boolean;entitled:boolean;reason:string|null}>, mode: Mode): {mode: Mode; label: string; pressed: boolean; disabled: boolean; reasonKey: string | null}[];
export function savePlayMode(deps: {patch: (body: {play_mode: Mode}, version: number) => Promise<{version:number}>}, mode: Mode, version: number | null): Promise<"saved" | "failed">; // never throws, never retries
```

There is no client `legacyToPlay`: the server 302 is the one redirect rule (ruling 16).

Preferences: `play_mode: "" | "film" | "audio"`, read in `GET /api/v1/me/preferences` and written by `PATCH` with `If-Match` version, as every other preference.

### i18n strings (exact English; second slot repeats the English, as at `web/i18n.py:508-509,512`)

| Key | Task | Text |
|---|---|---|
| `play_story` | 5 | Play story |
| `play_mode` | 5 | Playback mode |
| `mode_film` | 5 | Film |
| `mode_audio` | 5 | Audio only |
| `no_film_yet` | 5 | No film for this story yet |
| `no_audio_yet` | 5 | No narration for this story yet |
| `part_of_pass` | 5 | Part of the Pass |
| `film_uses_data` | 5 | Film uses more data |
| `data_saver_on` | 5 | Data saver is on. Switch to Audio only to use less data. |
| `switched_screen_off` | 5 | Switched to Audio only while the screen was off. Press play to continue. |
| `now_playing_audio` | 5 | Now playing audio only from (the client appends ` 12:34.`) |
| `now_playing_film` | 5 | Now playing film from (the client appends ` 12:34.`) |
| `exact_place_unavailable` | 5 | Exact place unavailable; starting this part from the beginning. |
| `captions_unavailable` | 5 | Captions are not available for this part. |
| `play_part_of_pass` | 5 | Play story (audio) is part of the Pass. |
| `see_pass` | 5 | See the Pass |
| `pass_includes` | 5 | Reading stays free. The Pass adds Play story (audio). |
| `preview_play_free` | 5 | Sign in free to play the story |
| `format_film_and_audio` | 5 | Film and audio |
| `format_audio` | 5 | Audio |
| `low_data_mode` | 8 | Low data: start stories in Audio only |

The format-row suffix for film only reuses the existing `film` key ("Film", `web/i18n.py:512`). The existing `audio` key reads "Listen" (`web/i18n.py:230`) and is **not** used for the suffix. Task 5 adds every row marked 5; Task 9 only consumes `pass_includes` and `play_part_of_pass`; Task 8 adds `low_data_mode`.

### Old → new task numbers

| Old | New | Change |
|---|---|---|
| 0 | 0 | Done (`c0f6a27`). |
| — | 1 | New: Root reconciles the spec body with the answers (ruling 3). |
| 1 + 2 | 2 | Merged: contract and field land together (ruling 1). |
| 3 | 3 | Rate limit; commit notes the double count (ruling 22). |
| — | 4 | New: low data uses 48 kbps, `_preferred_kbps` (Q3, ruling 10). |
| 4 | 5 | Server view only; template-dependent tests moved to Task 7 (ruling 11). |
| 5 | 6 | Client island; adds `state.ts`, `api.ts`, persistence, test import fix. |
| 6 | 7 | Entry points and templates; owns title/reader/preview-ending view changes with their templates. |
| — | 8 | New: Settings "Low data" toggle (Q3, ruling 9). |
| 7 | 9 | Pass wording for Q2; billing step removed (ruling 4). |
| 8 | 10 | Monitors, fixture, mirror, ops test (rulings 20, 21). |
| 9 | 11 | Browser acceptance with Q3, Q4 and mini-player checks. |
| 10 | 12 | Release; live checks match auth state (ruling 23). |

---

### Task 0: Owner approval gate (Root) — DONE

Completed in `c0f6a27`: `docs/OWNER_TASKS.md:64` quotes the owner's approval and four answers, and the spec carries the "Owner approval and answers (30 Nov 2026)" section. Nothing further in this task. The in-place spec text fixes are Task 1.

- [x] **Step 1:** Spec and Q1–Q4 put to the owner.
- [x] **Step 2:** Owner's words recorded with the date in `docs/OWNER_TASKS.md`.
- [x] **Step 3:** Spec status set to approved; answers appended.
- [x] **Step 4:** Committed (`c0f6a27`).

### Task 1: Spec body matches the owner's answers (Root, docs)

Records the owner's decisions where implementers read them. It changes no design (ruling 3).

**Files:** modify `docs/superpowers/specs/2026-11-30-play-story-design.md` only.

- [ ] **Step 1:** Edit each superseded line to the answer, keeping the section numbers:
  - status line: remove "Nothing in this document is built or shipped until the owner approves it" and "Its Task 0 is the approval gate"; say "Approved 30 Nov 2026; Task 0 done (`c0f6a27`)";
  - §3.1: "(§3.2, open question Q4)" → "(§3.2, owner answer Q4)";
  - §3.2 signed-out row: "Play story opens the approved public audio sample (`/play/<e>/preview/`) where one exists; otherwise it links to sign-in with `return_to=/en/play/<edition>/`." `/play/` itself stays members-only;
  - §3.2 no-Pass row and §6: "(audio and film)" → "(audio)"; delete the §6 "Honesty condition" paragraph and its Q2 rule; add "Films are free for now (owner Q2). Film joins the Pass only by a new owner decision and new offer versions.";
  - §4.2 rule 3: low data comes from the Settings switch or Save-Data; add "A mode the server writes into a reader-switch link is not explicit for this rule: the reader applies Save-Data first (plan Task 6)." Rule 5: replace the Q1 sentence with "Owner answer Q1: Film everywhere; no region default.";
  - §4.4 "Every viewer of /play/ has a Preferences row" → "`play()` creates the row on first visit, like the preferences API";
  - §11: "Low data does not change kbps automatically" → "Low data starts audio at the lower quality, 48 kbps (owner Q3, `_preferred_kbps`; plan Task 4)";
  - §12: billing row → "Not in this release (owner Q2)"; `templates/web/player.html` row → "Kept for the free sample; the Play story shell is the new `templates/web/play.html`"; add rows for `library/services.py` `_preferred_kbps`, `client/state.ts`, `client/api.ts`, `client/account.tsx`, `static/maison/room/room.css`;
  - §13: "Not decided here." → "Answered 30 Nov 2026; see the final section."
- [ ] **Step 2: Check.** `grep -n "audio and film\|Open question Q\|until the owner answers\|does not change kbps\|Only if the owner answers" docs/superpowers/specs/2026-11-30-play-story-design.md` finds only the §13 question texts and the quoted decision log.
- [ ] **Step 3: Commit** `git commit -m "Spec: Play story body updated to the owner's 30 Nov answers (Q1-Q4)"`.

### Task 2: `Preferences.play_mode`, contract and field together (Root + Backend, one commit)

The contract and the field land as one unit (ruling 1): both schemas are `"additionalProperties": false` (`contracts/openapi.yaml:17778`, `:17921`) and `update_preferences` validates `PreferencesPatch` first (`accounts/services.py:371`). Either half alone leaves `accounts.tests` red.

**Files:**
- Root, `contracts/openapi.yaml` (JSON-formatted at these lines):
  - `Preferences` (`:17776`) gets `"play_mode": {"type": "string", "enum": ["", "film", "audio"], "description": "Last Film | Audio only choice on Play story; empty until the member chooses."}` in `properties` (beside `audio_quality_kbps`, `:17822`) and in `required` (`:17911`);
  - `PreferencesPatch` (`:17919`) gets the same property, not required.
- Root, `contracts/screen-contract-matrix.csv`: S10 becomes "Play story player (Film | Audio only)" at `/{locale}/play/{edition_id}[/{unit_id}]` with the union of the S10 and S12 operations; S12 becomes "Redirect to S10 (mode=film)".
- Root, `docs/superpowers/specs/2026-11-29-first-party-funnel-analytics-design.md`: append an "Amendment, Play story" note with the §9 changes and a link to the spec. The event table text above it is untouched.
- Backend, `accounts/models.py`: after `low_data_mode` (`:62`), `play_mode=models.CharField(max_length=8,default='',blank=True)`. In `Meta.constraints` (`:72-76`), `models.CheckConstraint(condition=models.Q(play_mode__in=['','film','audio']),name='maison_pref_play_mode')`.
- Backend, create `accounts/migrations/0010_preferences_play_mode.py` with `makemigrations accounts` (latest today is `0009_merge_0007_reader_theme_system_0008_billing_residence`). AddField plus AddConstraint, nothing else.
- Backend, `accounts/services.py`: `'play_mode'` in `fields` (`:363`); `'play_mode':['','film','audio']` in `choices` (`:378-380`).
- Backend, create `accounts/test_play_mode.py`.

Tests (class `PlayModePreferenceTests`):
- `test_default_is_empty`: a new member's `GET /api/v1/me/preferences` returns `play_mode == ""`, and the response validates against `Preferences` (the field is `required`).
- `test_patch_film_then_audio`: PATCH with `If-Match` stores `film`, then `audio`; each response has the value and `version` one higher than before.
- `test_patch_rejects_unknown_value`: PATCH `{"play_mode": "video"}` returns 422 `validation_error`; `play_mode` and `version` are unchanged in the database.
- `test_stale_version_is_412`: PATCH with an old `If-Match` returns 412 `version_conflict` and does not write.
- `test_database_constraint`: `Preferences.objects.filter(pk=…).update(play_mode='x')` inside `transaction.atomic()` raises `IntegrityError` on PostgreSQL.

Steps:
- [ ] **Step 1:** Backend writes the tests. `$TEST accounts.test_play_mode` → FAIL (no field).
- [ ] **Step 2:** Root applies the contract edits; Backend implements the model, migration and service, on one branch.
- [ ] **Step 3:** `$TEST accounts.test_play_mode accounts.tests library.test_contract_examples web.test_site_quality` → PASS. `.venv/bin/python manage.py makemigrations --check --dry-run` → no changes. `$CLIENT` → PASS (unchanged).
- [ ] **Step 4: Commit** (root) `git commit -m "Preferences.play_mode (''|film|audio): contract, database constraint, GET/PATCH; S10 Play story, S12 redirect; funnel spec amendment note"`.

### Task 3: Rate limit for the new preview path (Backend)

**Files:** `core/rate_limits.py:38`: add `('GET',r'/(?:en|bn)/play/[^/]+/preview/','/api/v1/content/audio-previews/page','any')` beside the listen rule, which stays for the redirect. Test file `core/test_public_rate_limits.py`.

- [ ] **Step 1:** Add `test_play_preview_shares_the_audio_preview_bucket`: `/en/play/<uuid>/preview/` and `/en/listen/<uuid>/preview/` resolve to the same bucket key, and `/en/play/<uuid>/` resolves to none. `$TEST core.test_public_rate_limits` → FAIL.
- [ ] **Step 2:** Implement → PASS.
- [ ] **Step 3: Commit** `git commit -m "Rate limits: /play/<edition>/preview/ shares the audio preview bucket (a legacy /listen/.../preview/ hit counts twice: once before and once after its 302; accepted)"`.

### Task 4: Low data starts audio at the lower quality (Media; coordinator-approved exception)

**Files:**
- `library/services.py` `_preferred_kbps` (`:1231-1234`) only:

  ```python
  def _preferred_kbps(user):
      from django.core.exceptions import ObjectDoesNotExist
      try:
          prefs=user.preferences
          return 48 if prefs.low_data_mode else int(prefs.audio_quality_kbps)
      except (ObjectDoesNotExist,AttributeError):return 96  # anonymous user or no preferences row
  ```

  `chosen_audio` (`:1242`) uses it for `media_chapters` and for `library/timing.py:65`, so the chosen rendition, its markers (`:1259-1271`) and switch-position all follow the same asset. No grant, storage, R2 or timing code changes.
- `library/test_media_providers.py` `ServingRenditionsTests` (helpers `add_rendition`, `prefer` at `:111-121`).

Tests:
- `test_low_data_picks_the_48_rendition`: a unit with 48 and 96 renditions, `prefer(96)`, `low_data_mode=True` → `media_chapters` returns the 48 asset and `quality_kbps == 48`.
- `test_low_data_off_keeps_the_quality_preference`: same fixture, `low_data_mode=False` → the 96 asset.
- `test_low_data_with_only_96_plays_96`: only a 96 rendition → it plays (nearest rule), never empty.
- `test_low_data_mappings_follow_the_48_rendition`: as `test_mappings_cap_and_choice_follow_the_chosen_rendition` (`:220`), the mapping's asset is the 48 one under low data.

Steps:
- [ ] **Step 1:** Write the tests. `$TEST library.test_media_providers` → FAIL.
- [ ] **Step 2:** Implement → PASS. Also `$TEST library.test_film_switch library.test_film_delivery library.test_pass_split` → PASS.
- [ ] **Step 3:** `git diff library/services.py` shows only the `_preferred_kbps` hunk. **Commit** `git commit -m "Library: low data starts audio at 48 kbps (owner Q3; _preferred_kbps only)"`.

### Task 5: Server: `play` view, redirects, link producers (Frontend)

All tests in this task run without a client build and without Task 7's templates.

**Files:**
- `web/urls.py:30-33`. Add:
  - `path("<str:locale>/play/<uuid:edition_id>/preview/", views.audio_preview, name="play-preview")`
  - `path("<str:locale>/play/<uuid:edition_id>/<uuid:unit_id>/", views.play, name="play-unit")`
  - `path("<str:locale>/play/<uuid:edition_id>/", views.play, name="play")`

  The existing four names stay and point at `views.listen_redirect`, `views.listen_unit_redirect`, `views.watch_redirect` and `views.listen_preview_redirect`, thin wrappers over `_redirect_to_play(..., permanent=False)`.
- `web/views.py`:
  - Add `story_modes_ready` beside `media_formats_ready` (`:262`).
  - Extract `_audio_bootstrap` from `player()` (`:1209-1230`) and `_film_bootstrap(…, unit_id=None)` from `video()` (`:1082-1142`). Each catches `entitlement_required`/`access_denied`/`email_verification_required` and reports `entitled: False` with `reason` instead of raising.
  - `_film_bootstrap` returns None unless `story_modes_ready(edition)[1]`, except the staff draft branch: an explicit `?mode=film` on an unpublished edition for a reviewer (as `/watch/` allows today).
  - Add `_initial_mode`, `play()` and the redirect helpers. `play()` uses `Preferences.objects.get_or_create`, puts `preferences_version`, `low_data`, `remembered_mode` and `explicit_mode` in the bootstrap, returns `not_available` 404 when neither mode is ready, and renders the Pass panel context (`pass_url` with `return_to`, `play_part_of_pass`) when no ready mode is entitled.
  - Series resume (`:1072`): `web:play` with `mode=audio`.
  - `audio_preview` (`:1185-1206`): `full_player_url` = `web:play?unit_id=…&mode=audio`. It still renders `web/player.html` with `player-bootstrap` (unchanged sample page, ruling 6).
  - `player()` and `video()` bodies are replaced by the helpers; their route names now resolve to the redirect wrappers.
- Create `templates/web/play.html`: extends `web/base.html`; Back link; `<div id="story-island">` holding `<p class="eyebrow">{% ui 'play_story' %}</p><h1 lang="{{ edition.locale }}">{{ edition.title }}</h1>`, the no-JS Pass panel when `pass_panel` is set, and `{% ui 'loading' %}`; `{{ bootstrap|json_script:'story-bootstrap' }}`. **No `{% island_script %}` yet**: Task 7 adds it after Task 6 creates the `story` build entry.
- `web/i18n.py`: every string marked Task 5 in the table above.
- Modify `web/test_player_bootstrap.py`, `web/test_video.py`, `web/test_video_film.py`, `web/test_audio_preview.py`, `web/test_free_pass.py` and `web/tests.py` where they GET `/listen/` or `/watch/` (or `reverse('web:player'|'web:player-unit'|'web:video')`) and assert a 200 page: assert the 302 and then the same facts on the `/play/` bootstrap (`response.context["bootstrap"]["audio"]`/`["film"]`).
- Create `web/test_play_story.py`.

Fixtures: `reader.test_journey.make_book` for text and audio; for film, the asset and captions helpers that `web/test_video_film.py` uses (from `library.test_media_providers`), on the same edition.

| Test | Asserts |
|---|---|
| `test_story_modes_ready_matches_title_rule` | Published audio-only → `(True, False)`; published film + audio with `video` on → `(True, True)`; same with `published_at` cleared → film False. |
| `test_audio_only_starts_in_audio_with_film_disabled` | `initial_mode == "audio"`, `modes.film.ready is False`, `film is None`. |
| `test_film_and_audio_start_in_film` | `@override_settings(FEATURES={…,'video':True})`, published film → `initial_mode == "film"`, both `ready`. |
| `test_film_is_not_ready_when_video_feature_off` | `video: False` → `modes.film.ready is False`, `film is None`. |
| `test_film_is_not_ready_on_a_draft_for_readers` | Staged-only film: a member gets `modes.film.ready is False`. A staff reviewer with `?mode=film` gets a film bootstrap; without `mode`, none. |
| `test_film_is_not_ready_with_other_provider` | `VIDEO_PROVIDER='stream'` with only r2 assets → not ready. |
| `test_film_unit_path_opens_that_part` | `/en/play/<e>/<u2>/?mode=film` → the film bootstrap's start chapter is `u2`, not the first part. |
| `test_member_without_preferences_row_gets_the_player` | Delete the member's `Preferences` row → 200 (not 404), `initial_mode` from defaults, a row now exists and `preferences_version` equals its `version`. |
| `test_low_data_preference_starts_audio` | `low_data_mode=True` → `"audio"`. With `?mode=film` → `"film"` and `explicit_mode is True`. |
| `test_remembered_choice_wins_over_default` | `play_mode='audio'` → `"audio"`, `remembered_mode == "audio"`. |
| `test_explicit_mode_ignored_when_not_ready` | `?mode=film` on an audio-only title → `"audio"`. |
| `test_neither_mode_is_404` | No media → 404 `not_available`. |
| `test_signed_out_play_redirects_to_sign_in_with_play_return` | Signed out `/en/play/<e>/?unit_id=U` → 302 sign-in, `return_to == "/en/play/<e>/?unit_id=U"`. |
| `test_no_pass_shows_pass_panel` | `FREE_ACCESS_ENABLED=False`, `audio: paid`, no entitlement → 200, `modes.audio.entitled is False`, `pass_url` has `return_to=/en/play/<e>/`, HTML has "Play story (audio) is part of the Pass." and "See the Pass", not the `not_authorized` page. |
| `test_deferred_region_is_unavailable` | Trusted territory `BR` → the same page as the title (`content_unavailable`). |
| `test_legacy_listen_redirects_with_query` | `/en/listen/<e>/?unit_id=U&position_ms=5000&return_to=%2Fen%2Fvault%2F` → 302 to `/en/play/<e>/?unit_id=U&position_ms=5000&return_to=%2Fen%2Fvault%2F&mode=audio`. |
| `test_legacy_listen_unit_redirects` | `/en/listen/<e>/<u>/` → `/en/play/<e>/<u>/?mode=audio`. |
| `test_legacy_watch_redirects_to_film_mode` | `/en/watch/<e>/?position_ms=1` → `/en/play/<e>/?position_ms=1&mode=film`. |
| `test_legacy_redirect_keeps_existing_mode` | `/en/watch/<e>/?mode=audio` → exactly one `mode`, value `audio`. |
| `test_legacy_preview_redirects` | `/en/listen/<e>/preview/?utm_source=x` → `/en/play/<e>/preview/?utm_source=x`; the target is 200 with the `player-bootstrap` preview. |
| `test_redirects_reveal_nothing` | Signed in: an unknown edition UUID and a known title without media both give 302 with the same `Location` shape; following each gives 404. |
| `test_preview_full_player_url_is_play_audio` | The sample bootstrap's `full_player_url` is `/en/play/<e>/?unit_id=<u>&mode=audio`, and `sign_in_url`'s `return_to` is that URL. |
| `test_series_resume_uses_play` | Audio progress → `resume_url` starts `/en/play/<e>/?` and has `mode=audio`. |
| `test_play_pages_are_noindex` | `<meta name="robots" content="noindex…">` on `/play/` and `/play/…/preview/`. |

Steps:
- [ ] **Step 1:** Write the tests. `$TEST web.test_play_story` → FAIL.
- [ ] **Step 2:** Implement.
- [ ] **Step 3:** `$TEST web.test_play_story web.test_player_bootstrap web.test_video web.test_video_film web.test_audio_preview web.test_free_pass web.tests web.test_english_interface web.test_unified_language web.test_podcast web.test_site_quality` → PASS.
- [ ] **Step 4:** `$TEST library.test_film_switch library.test_film_delivery library.test_pass_split reader` → PASS (unchanged behaviour).
- [ ] **Step 5:** Hand off. **Commit** `git commit -m "Web: /play/<edition>/ Play story view (Film | Audio only), one readiness rule, 302 from /listen/ and /watch/ with query kept"`.

### Task 6: Client: the story island (Frontend)

**Files:**
- Create `client/story-state.ts` with the pure functions from "Interfaces".
- Create `client/story-state.test.ts`. Register it by adding `import "./story-state.test.ts";` to `client/state.test.ts`, next to `import "./media-state.test.ts";` (`:521`). **Do not touch `client/test.mjs`**: it bundles one entry point to one `outfile`, and esbuild refuses several entry points with `outfile`.
- Create `client/story.tsx`. It mounts on `#story-island` and reads `story-bootstrap`:
  - applies `startMode(boot, navigator.connection?.saveData, boot.explicit_mode)` **before** mounting a player, so no film grant is requested on Save-Data;
  - renders the `role="group"` switch from `switchModel()` (`aria-label` "Playback mode", `aria-pressed`, `aria-disabled` plus `aria-describedby` reason);
  - renders `<AudioPlayer>` or `<FilmPlayer>`, does the switch-position handover, primes one `<audio>` element on the first user Play, and handles `visibilitychange` per spec §4.3 (skipped when `document.pictureInPictureElement` is set);
  - calls `savePlayMode` on manual switches only when `shouldRemember` is true; a 412 or offline failure keeps the new mode for this page and is not retried;
  - announces each switch in the polite status region (`now_playing_audio`/`now_playing_film` plus the clock, `switched_screen_off`, `exact_place_unavailable`);
  - **owns the persistent mini player in Audio mode** (ruling 7): it moves the `client/player.tsx:762-794` block here, acting on `persistAction(...)`: set `data-persistent-player`, `data-edition-id`, `data-revision-id`, `data-preview="false"` on the host, append it to `#persistent-media` (`templates/web/base.html:68`), add `has-persistent-player`; replace a second host for the same story with `player_continues`; close a different story's player. In Film mode (`release`) it removes those datasets and the body class, so `client/navigation.ts` does a plain navigation, as today for film.
- Modify `client/player.tsx`: export `AudioPlayer({boot, start, primedAudio, onPlace})` with every control. `mount()` stays and still self-mounts on `#player-island` for the free sample page (`audio_preview`), with its persistence block unchanged.
- Modify `client/video.tsx`: export `FilmPlayer({boot, start, onPlace})`. Remove the `player_url` "Audio" link (`:192`). Show `captions_unavailable` when `captions_url` is null.
- Modify `client/build.mjs`: add `story: "client/story.tsx"`. The `player` entry stays (the sample page). The `video` entry stays because `templates/web/video.html` is kept.
- Modify `client/state.ts` (ruling 8): `runListenSwitch` (`:595-613`) builds `${playerUrl}?unit_id=…&position_ms=…&mode=audio`; `runWatchSwitch` (`:616-634`) builds `${videoUrl}?unit_id=…&position_ms=…&mode=film`. Update the existing `state.test.ts` destination assertions.
- Modify `client/reader.tsx:1114-1118`: bind `[data-format-switch="play"]` (keep the `listen`/`audio`/`watch` selectors for cached HTML). The handler reads the link's `data-audio-ready`, `data-film-ready` and `data-initial-mode`, picks the target with `startMode({modes, initial_mode}, navigator.connection?.saveData, false)`, and calls `runListenSwitch` (audio) or `runWatchSwitch` (film) with the link's pathname. So the explicit `mode` in the resulting URL already reflects Save-Data (Q1). On `unmapped`/`failed` it follows the link, whose href carries no `mode`.
- Modify `client/home.tsx:13-14`: Continue links to `/play/<e>/?unit_id&position_ms&mode=audio|film`, mode from the progress format.
- Modify `client/api.ts:92-103` `interface Preferences`: add `low_data_mode: boolean` and `play_mode: "" | "film" | "audio"`.
- Modify `client/contracts.test.mjs:13` (the existing `Preferences`/`PreferencesPatch` enum test): also assert `play_mode` with enum `["", "film", "audio"]` in both schemas and in `Preferences.required`.

Tests in `client/story-state.test.ts`:
- `startMode`: only audio ready → audio; both ready, `initial_mode` film, `saveData` true, not explicit → audio; same but explicit → film; `saveData` undefined → film; film not entitled → audio.
- `shouldRemember`: manual with both ready → true; explicit / low_data / screen_off → false; manual with one ready → false.
- `onHidden`: film playing and audio ready → `switch_to_audio`; PiP → `none`; paused → `none`; audio mode → `none`; no audio → `none`.
- `persistAction`: no current player + audio → `take`; same edition and revision → `continue_existing`; different edition → `close_and_take`; current is a preview (`preview="true"`) of the same edition → `close_and_take`; film → `release`.
- `switchModel`: audio-only → Film `disabled` with `reasonKey "no_film_yet"`, Audio only `pressed`; labels are "Film" and "Audio only" from the catalogue keys; film not entitled → `reasonKey "part_of_pass"`.
- `savePlayMode`: success → `"saved"` with the new version; a rejected 412 → `"failed"`, `patch` called exactly once; `version` null → `"failed"` without calling `patch`.

Tests in `client/state.test.ts`: `runListenSwitch` mapped → URL ends `&mode=audio`; `runWatchSwitch` mapped → `&mode=film`; unmapped → no navigation.

Steps:
- [ ] **Step 1:** Write the tests. `$CLIENT` → FAIL.
- [ ] **Step 2:** Implement. `$CLIENT` → PASS. `$BUILD` → `static/maison/dist/manifest.json` lists `story`, `player` and `video`.
- [ ] **Step 3:** `$TEST web.test_audio_preview` → PASS (the sample page still renders `player-bootstrap`).
- [ ] **Step 4:** Hand off. **Commit** `git commit -m "Client: Play story island with Film | Audio only switch, place-keeping handover, Save-Data and screen-off rules, persistent mini player in audio, remembered choice"`.

### Task 7: Entry points and templates (Frontend)

Each view change lands with the template that renders it, so every test here passes inside this task. Needs Task 6's build (`$BUILD` first).

**Files:**
- `web/views.py` `title()` (`:239-259`): `audio_ready, film_ready = story_modes_ready(edition)`. One `{"kind": "play", …}` format with `media_label` (`format_film_and_audio` / `format_audio` / `film`). Its URL, and the `play_url` passed to the template, follow Q4 (ruling 5):
  - signed in: `web:play`;
  - signed out, `sample.get("audio")` present (`public_preview_data`, `:239`): `web:play-preview`;
  - signed out, no sample: sign-in with `return_to=/en/play/<e>/`.

  `audio_available`/`video_available` for the AI disclosure come from the same helper.
- `web/views.py` `preview_ending` (`:297-307`): `formats = {"play": audio_ready or film_ready}` and one `play_sign_in_url`: the sample page when one exists, otherwise sign-in with `return_to=/en/play/<e>/`.
- `web/views.py` reader (`:333-342`): `player_url` → `web:play`. `format_switch` becomes one `{"kind": "play", "url": play?unit_id=<u>, "audio_ready": …, "film_ready": …, "initial_mode": …}` where `initial_mode` = `_initial_mode(requested=None, …)` from the member's preferences. The URL carries **no** `mode` (Q1, ruling 8).
- `templates/web/title.html`:
  - `:1` format row: `read` · `play` with the suffix from `media_label`; `play_story` · `coming_soon` when an offered media format is not ready.
  - `:2` actions: Read `.button`; `<a class="button secondary" href="{{ play_url }}"><span aria-hidden="true">▶</span> {% ui 'play_story' %}</a>`. Remove the Listen, Watch and sample buttons.
  - `:3` Contents fallback: `web:play` with `?unit_id=` (members) or the same Q4 target (signed out).
- `templates/web/reader.html`: one `<a data-format-switch="play" data-audio-ready=… data-film-ready=… data-initial-mode=…>` labelled `play_story`; the preview-fallback section uses `preview_play_free`.
- `client/media-sheets.tsx:85-100` `PreviewEnding`: one `playUrl` button, `preview_play_free`, replacing the listen/watch buttons.
- `templates/web/play.html`: add `{% island_script 'story' %}` after the bootstrap.
- `static/maison/room/room.css` (ruling 19): `.room-focused .play-mode` group using the existing pill geometry, `aria-pressed=true` gold state and `:focus-visible{outline-color:var(--gold-on-dark)}`, disabled at 45 % opacity with no hover (`DESIGN.md`). No new colour tokens. `static/maison/app.css` changes only if shared pill geometry is missing.
- Tests: add to `web/test_play_story.py`; update `web/test_free_pass.py:137-160` (listen/watch preview-ending tests → `play`).

| Test | Asserts |
|---|---|
| `test_title_has_exactly_one_play_story_action` | Exactly one `.button.secondary` whose text is "Play story", its glyph in `<span aria-hidden="true">`, and the Read `.button` present when the reader is offered. No "Listen to this edition", "Watch" or "Listen to the free sample". |
| `test_title_format_row_suffix` | Audio-only → "Play story" with "Audio" (not "Listen"); both → "Film and audio"; neither but offered → "Coming soon". |
| `test_signed_out_play_story_opens_the_sample` | Signed out, published sample → Play story `href` is `/en/play/<e>/preview/`. |
| `test_signed_out_play_story_without_sample_goes_to_sign_in` | Signed out, no sample → sign-in with `return_to=/en/play/<e>/`. |
| `test_signed_in_play_story_links_to_play` | `href` is `/en/play/<e>/`. |
| `test_contents_fallback_uses_play` | Read locked → each unit links `/en/play/<e>/?unit_id=<u>`. |
| `test_reader_switch_has_one_play_item_without_mode` | Exactly one `data-format-switch="play"`, its `href` has no `mode=`, and its `data-initial-mode` is `audio` when `low_data_mode` is on. |
| `test_preview_ending_offers_play` | Signed-out reader preview: `formats == {"play": True}`; `play_sign_in_url` is the sample page when one exists, otherwise sign-in with `return_to=/en/play/…`; HTML says "Sign in free to play the story". |
| `test_bengali_titles_untouched` | The Bengali edition title and part titles appear verbatim with `lang="bn"` on the title page and in the `/play/` shell. |
| `test_play_shell_loads_the_story_island` | `/play/` HTML has `#story-island`, `story-bootstrap` and the `story` module script. |
| `test_play_mode_switch_styles` | `room.css` has the `.room-focused .play-mode` pressed rule and a `:focus-visible` rule with `--gold-on-dark`. |

Steps:
- [ ] **Step 1:** `$BUILD`. Write the tests → FAIL.
- [ ] **Step 2:** Implement.
- [ ] **Step 3:** `$TEST web.test_play_story web.test_free_pass web.tests web.test_peacock_theme web.test_gold_contrast_and_back web.test_w5_quality web.test_player_bootstrap` → PASS. `$CLIENT` → PASS.
- [ ] **Step 4:** Hand off. **Commit** `git commit -m "Title page Read + ▶ Play story (sample first when signed out), reader Play story switch, preview ending, Play story shell and switch style"`.

### Task 8: Settings "Low data" toggle (Frontend; owner Q3)

**Files:**
- Create `client/settings-state.ts`: `export function settingsPatchBody(form: Pick<FormData,"get">): {theme: string; reduced_motion: boolean; low_data_mode: boolean}`.
- `client/account.tsx:153-212`: the online submit PATCHes `settingsPatchBody(form)` with the existing `version` flow. Add, after the reduced-motion checkbox, `<label className="check-label"><input type="checkbox" name="low_data_mode" defaultChecked={prefs?.low_data_mode || false} disabled={!online} />{t("low_data_mode")}</label>`. The offline branch (`:160-167`) stays as it is: low data is server-only and is not stored locally.
- `web/i18n.py`: `"low_data_mode": ("Low data: start stories in Audio only", "Low data: start stories in Audio only")`.
- Register `client/settings-state.test.ts` with `import "./settings-state.test.ts";` in `client/state.test.ts`.
- `templates/web/settings.html` does not change (it only hosts `#account-island`).

Tests:
- `client/settings-state.test.ts`: box checked → `low_data_mode: true`; absent → `false`; `theme` and `reduced_motion` unchanged from today's body.
- `web/test_play_story.py` `test_settings_ships_the_low_data_label`: the signed-in Settings page's `ui-catalogue` JSON has `low_data_mode` = "Low data: start stories in Audio only".
- `web/test_play_story.py` `test_low_data_patch_starts_play_in_audio`: PATCH `{"low_data_mode": true}` through the API, then `/play/` on a both-modes title → `initial_mode == "audio"` and the audio chapter is the 48 kbps rendition (Task 4).

Steps:
- [ ] **Step 1:** Write the tests. `$CLIENT` and `$TEST web.test_play_story` → FAIL.
- [ ] **Step 2:** Implement → PASS. `$BUILD` → PASS.
- [ ] **Step 3:** Hand off. **Commit** `git commit -m "Settings: Low data switch (starts stories in Audio only at the lower audio quality)"`.

### Task 9: Pass wording for "Play story (audio)" (Frontend + Media tests; owner Q2)

Films are free for now, so the wording is always true and has no condition (ruling 4).

**Files:**
- `templates/web/pass.html`: in the non-free branch, directly after `pass_intro`, `<p>{% ui 'pass_includes' %}</p>` with no condition. The free branch (`free_pass_intro`) is unchanged.
- `web/test_pass_page.py`: `test_paid_pass_page_says_play_story_audio` (`FREE_ACCESS_ENABLED=False` → "Reading stays free. The Pass adds Play story (audio)." present, and "film" absent from that line); `test_free_pass_page_has_no_includes_line` (`FREE_ACCESS_ENABLED=True` → the line is absent).
- Media, `library/test_pass_split.py`: give `pass_entitlement` a `formats=('reader','audio')` parameter (`:27-31`), then add:
  - `test_todays_pass_does_not_open_a_paid_film`: policy `video: paid`, `pass_entitlement()` → `entitlement_required` for `video`;
  - `test_a_pass_with_video_opens_a_paid_film`: `pass_entitlement(formats=('reader','audio','video'))` → authorized.

  These document why "(audio)" is the true claim. No `billing/` change.

Steps:
- [ ] **Step 1:** Write the tests. `$TEST library.test_pass_split web.test_pass_page` → FAIL (the template line).
- [ ] **Step 2:** Implement → PASS. Also `$TEST web.test_pass_markets web.test_free_pass` → PASS.
- [ ] **Step 3:** Hand off. **Commit** `git commit -m "Pass: 'Reading stays free. The Pass adds Play story (audio).'; Pass split tests document that film is outside today's Pass"`.

### Task 10: Monitors, integration and e2e (Root)

**Files:**
- `skills/earnalism-security-monitor/references/baseline.json:83,85`: add `/*/play/` to `robots_disallow` and `/play/` to `sitemap_forbidden_substrings`. Keep the existing entries.
- `skills/earnalism-security-monitor/scripts/esm/live.py:639`: `SW_FORBIDDEN = ("/api/", "/read/", "/listen/", "/watch/", "/play/")`.
- `skills/earnalism-security-monitor/scripts/tests/fixtures/live/baseline_site.json:124`: add `Disallow: /*/play/\n` to the robots body after the `/*/watch/` line, so `test_robots_and_sitemap_rules` (`test_live.py:310`) keeps passing.
- `skills/earnalism-security-monitor/scripts/tests/test_live.py`: add `test_service_worker_forbidden_paths_include_play`: `"/play/" in SW_FORBIDDEN`, and a fixture service worker whose cache list holds `/en/play/x/` is reported.
- **Mirror:** `.agents/skills/earnalism-security-monitor/` is a tracked copy, not a symlink. Apply the same four edits there. `diff -r --exclude=__pycache__ skills/earnalism-security-monitor .agents/skills/earnalism-security-monitor` → no output. (Replacing the copy with a symlink is a separate Root decision, not this task.)
- `operations/test_audiovisual_commands.py:1243`: GET `/en/listen/<e>/preview/` → assert 302 to `/en/play/<e>/preview/`, then follow it and assert the same `bootstrap["preview"]` asset and sha256.
- `integration_tests/test_read_listen.py`, `integration_tests/test_film_playback.py`: navigate to `/en/play/…`, assert the mode in the bootstrap and the switch-position handover, and keep one legacy-URL case each.
- `e2e/production/accessibility.spec.mjs:76`: `/en/play/${edition.edition_id}/`. The `.player-panel audio` selector (`:78`) must still match inside the story island.

Steps:
- [ ] **Step 1:** Update them. `(cd skills/earnalism-security-monitor/scripts && python3 -m unittest discover -s tests)` → PASS (112 tests today, plus the new one). Same command in `.agents/skills/earnalism-security-monitor/scripts` → PASS.
- [ ] **Step 2:** `$TEST operations.test_audiovisual_commands integration_tests.test_read_listen integration_tests.test_film_playback` → PASS (PostgreSQL).
- [ ] **Step 3:** Record in the release-note draft: the live robots check will list `/*/play/` as a known gap beside `/*/listen/` and `/*/watch/`, because `web/seo.py:203-213` emits none of them (spec §2; robots content is unchanged by this design).
- [ ] **Step 4: Commit** `git commit -m "Monitors and integration: /play/ in the security baseline, fixture and mirror; sample, read/listen and film tests on Play story"`.

### Task 11: Browser acceptance on the local replica (Root)

Run the local server bound to 127.0.0.1 with the replica database. Build fresh first (`$BUILD`, then `collectstatic`). Use Playwright Chromium at **desktop 1440×900** and **phone 390×844** (`isMobile`, `hasTouch`). Use two local fixture titles:
- বিচারক's audio, with its public sample (Audio only);
- one local-only film fixture with captions on a **live** fixture revision, with `MAISON_VIDEO=1` and `MAISON_VIDEO_PROVIDER=r2` set **for the local run only** (Both).

The production video flag is not touched.

Checks, at both viewports unless marked:

1. **Title page:** exactly two story actions, Read (`.button`) and ▶ Play story (`.button.secondary`). No horizontal overflow. A screenshot of each matches the approved style (`docs/design/final/title-desktop.png` composition: one primary, then outline actions).
2. **Signed out (Q4):** on বিচারক, Play story opens `/en/play/<e>/preview/`; the sample plays 3 s; its end offers sign-in whose `return_to` is `/en/play/<e>/?unit_id=…&mode=audio`; after sign-in the member lands there in Audio only. On a title without a sample, Play story goes straight to sign-in with `return_to=/en/play/<e>/`.
3. **Audio-only title:** Play story opens Audio only. Film is disabled and its reason is readable by `getByRole('group',{name:'Playback mode'})`. Playback advances 3 s, seek works, Media Session metadata is set, and Read lands on the timing paragraph.
4. **Both:** it opens in Film with the captions track `default` and showing cues. Pressing Audio only keeps the place within ±2 s via switch-position, then continues playing. Reload → Audio only (remembered). Pressing Film → film at the mapped place. Reload → Film.
5. **Explicit and low data:**
   - a. `?mode=film` opens Film even with `play_mode=audio`; a reload without `mode` returns to the remembered choice.
   - b. **Settings switch (Q3):** in Settings, tick "Low data: start stories in Audio only" and Save; then `/play/` on the Both title opens Audio only and the playing rendition is 48 kbps (bootstrap `quality_kbps` and the grant request). Untick → Film again.
   - c. Emulating `navigator.connection.saveData=true` (init script) gives Audio only, and the network log shows **no** `/media/grants` request for a video asset.
   - d. **Reader switch with Save-Data (Q1):** from the reader on the Both title, with Save-Data emulated, Play story lands on `/play/…&mode=audio` at the mapped place, and no video grant is requested.
6. **Screen off (desktop Chromium):** while Film plays, dispatch `visibilitychange` with `document.hidden=true` (CDP `Emulation.setFocusEmulationEnabled` plus `page.evaluate` override). The audio element plays from the mapped place and the status announces the switch. Back to visible: still Audio only. The remembered choice is unchanged. Record in the evidence that real iOS and Android lock-screen behaviour is **not** certified by this run (AGENTS: no real-device acceptance implied).
7. **Mini player persists (ruling 7):** Audio playing on `/play/`, click an in-app link (Explore) → the page changes, `#persistent-media [data-persistent-player]` is still connected and `currentTime` keeps advancing. In Film mode the same click does a full navigation and nothing keeps playing.
8. **Redirects:** `/en/listen/<e>/?unit_id=…&return_to=%2Fen%2Fvault%2F#part-2` and `/en/watch/<e>/#x` land on `/en/play/…` with the query intact and `location.hash` preserved. Signed out, `/en/watch/<e>/` → sign-in → after sign-in → `/en/play/<e>/?mode=film`.
9. **No Pass** (local `MAISON_FREE_ACCESS=0`, `audio: paid` fixture): the Pass panel, "Play story (audio) is part of the Pass.", and See the Pass with `return_to`. The paid Pass page shows "Reading stays free. The Pass adds Play story (audio)."
10. **Deferred region** (trusted territory BR on the local server): the title and `/play/` show the unavailable page.
11. **Keyboard only** (desktop): Tab reaches Play story, then the switch buttons. Enter toggles. Focus stays on the pressed button. The switch meets 3:1 on the focused dark surface. axe-core finds no serious or critical issues on the title page, `/play/` in both modes, the sample page, Settings and the Pass panel.
12. **Phone:** the switch and controls fit at 390 px. Tap targets are ≥ 44 px. The Bengali title wraps without clipping.
13. **No console errors.** Media responses are 200/206 with the right content type. Neither the service worker cache nor the sitemap contains `/play/`.

- [ ] **Step 1:** Write the run as `e2e/local/play-story.spec.mjs` (Root), and output `docs/evidence/publication-browser-20261130-play-story.json` (`status`, `checks{…}`, viewport list, screenshots under `docs/evidence/play-story-20261130/`).
- [ ] **Step 2:** Every check passes. Fix forward in the owning lane and re-run. Never edit the evidence by hand.
- [ ] **Step 3:** Send the owner the screenshots (title page at both sizes, the player in both modes, the Settings switch) for a look before release. This is a courtesy check on the approved visual design, not a new approval.
- [ ] **Step 4: Commit** `git commit -m "Evidence: Play story browser acceptance at 1440x900 and 390x844 (local replica)"`.

### Task 12: Release and 301 follow-up (Root)

- [ ] **Step 1:** Full suites: `$TEST accounts core reader library web billing learning operations integration_tests` with a unique DB name, then `$CLIENT` and `$BUILD` → PASS. `makemigrations --check` gives no changes. The monitor suite in both copies → PASS.
- [ ] **Step 2:** Release through the normal release record. The `accounts` migration (AddField with a default, plus AddConstraint) is safe on a live table. There is no production flag change: `MAISON_VIDEO` stays off, so production shows Audio only.
- [ ] **Step 3:** Live read-only checks (ruling 23), recorded in `docs/evidence/release-20261130-play-story.md`:
  - signed out, `/en/titles/bicharak/` shows Read + Play story, and Play story opens বিচারক's sample page (Q4);
  - signed out, `/en/listen/<bicharak>/` 302 → `/en/play/<bicharak>/?mode=audio` → sign-in;
  - signed out, `/en/watch/<bicharak>/` 302 → `/en/play/<bicharak>/?mode=film` → sign-in;
  - signed in with the dedicated test account (read-only): `/en/play/<bicharak>/?mode=film` opens Audio only with Film disabled, because film is not ready in production;
  - the known robots gap from Task 10 Step 3;
  - follow-up for the owner: Home's featured "Listen to the free sample" link (`templates/web/home.html:23`, `web:audio-preview`) still works through the 302 and keeps its approved wording; any change is a separate owner decision (ruling 26).
- [ ] **Step 4: Commit** `git commit -m "Release record: Play story live (Audio only in production while film is off)"`.
- [ ] **Step 5 (after the owner accepts the live release, Frontend):** change the `_redirect_to_play` default to `permanent=True`, so the four wrappers return 301. Update the four legacy-redirect tests to expect 301. `$TEST web.test_play_story operations.test_audiovisual_commands` → PASS. **Commit** `git commit -m "Web: legacy /listen/ and /watch/ redirects become permanent (301)"`.

## Rulings applied (preflight.md)

| Ruling | Where |
|---|---|
| 1 contract + field together | Task 2 |
| 2 no 404 without a Preferences row | Interfaces; Task 5 `test_member_without_preferences_row_gets_the_player` |
| 3 spec body fixed in place | Task 1 |
| 4 Pass wording for Q2, no billing | Task 9; Global Constraints |
| 5 Q4 on the Play story button | Task 7; Task 11 check 2; Task 12 Step 3 |
| 6 sample keeps `player.html` | Architecture; Tasks 5, 6 |
| 7 mini player in Audio mode | Task 6 `persistAction`; Task 11 check 7 |
| 8 reader links carry the right mode | Task 6 (`state.ts`, `reader.tsx`); Task 7 reader item; Task 11 check 5d |
| 9 Settings Low data task | Task 8 |
| 10 lower audio quality | Task 4; Global Constraints exception |
| 11 template tests where they pass | Task 5 / Task 7 split |
| 12 one readiness helper | Interfaces `story_modes_ready`; Tasks 5, 7 |
| 13 `_film_bootstrap(unit_id)` | Interfaces; Task 5 `test_film_unit_path_opens_that_part` |
| 14 `format_audio` | i18n table; Task 7 `test_title_format_row_suffix` |
| 15 strings in one task | i18n table (Task 5; Task 8 adds `low_data_mode`) |
| 16 no `legacyToPlay` | Interfaces |
| 17 test registered by import | Tasks 6, 8 |
| 18 real tests | Tasks 6, 7 (`switchModel`, exactly-one, CSS in `room.css`) |
| 19 switch style on the focused surface | Task 7 `room.css` |
| 20 unassigned legacy-URL tests | Task 5 (`web/test_free_pass.py`); Task 10 (`operations/…:1243`) |
| 21 monitor path, fixture, mirror | Task 10 |
| 22 double rate count accepted | Task 3 commit message |
| 23 live checks by auth state | Task 12 Step 3 |
| 24 `preferences_version`, 412 | Interfaces; Task 6 `savePlayMode` |
| 25 redirect wrappers | Interfaces; Task 5; Task 12 Step 5 |
| 26 Home sample link | Task 12 Step 3 follow-up |

## Self-review

- **Spec coverage:**
  - §3 cases: Tasks 5, 7, 11.
  - §4.1 detection: `story_modes_ready`; Task 5 tests on feature off, draft and provider.
  - §4.2–4.4 rules and memory: Tasks 2, 5, 6, 8, 11.
  - §5 URLs: Tasks 3, 5, 10, 12.
  - §6 wording: Task 9 (Q2 "(audio)").
  - §7 accessibility: Tasks 6, 7, 11.
  - §9 analytics: Task 2 note; built with the funnel plan.
  - §10 contracts: Task 2.
  - §11 "unchanged": Global Constraints stop rule, with the one `_preferred_kbps` exception (Q3).
  - Owner answers: Q1 Tasks 5, 6, 11 (5c, 5d); Q2 Tasks 1, 9; Q3 Tasks 4, 8, 11 (5b); Q4 Tasks 7, 11 (2), 12.
- **Ordering:** Task 0 is done. Tasks 1–10 are commits on this branch, none deployed. Task 12 releases only after Task 11's passing evidence. Task 7 needs Task 6's build; Task 8's last test needs Task 4.
- **Independent testing:** every task names its own PostgreSQL `$TEST` labels (or `$CLIENT`), and each is expected to pass at the end of that task.
- **Not certified here:** real iOS and Android lock-screen behaviour, R2/CDN film delivery in production, and any merchant or paid path (AGENTS).
