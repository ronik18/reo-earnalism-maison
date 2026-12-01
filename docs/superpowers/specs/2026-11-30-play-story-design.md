# One "Play story" player (Film | Audio only): design

**Status: APPROVED by the owner, 30 Nov 2026 (answers at the end).** Approved 30 Nov 2026; Task 0 done (`c0f6a27`). The plan is `docs/superpowers/plans/2026-11-30-play-story.md`.

Date: 30 November 2026. Author: Root Integration (Claude). Code references are to `b1124a3`.

## 1. Decision log

| Date | Source | Decision |
|---|---|---|
| 30 Nov 2026 | `docs/OWNER_TASKS.md:64`, owner: **"Agreed"** | "Listen is kept as a capability: full audio is the Pass paywall, the trigger for founding-member pricing, and the product for Play Books and licensing. The separate Listen and Watch buttons merge into one **▶ Play story** player with a **Film \| Audio only** switch: Film when the title has an approved film, Audio only otherwise or on low-data/screen-off. The title page offers **Read** and **Play story**. This is an approved design change; its spec (`docs/superpowers/specs/2026-11-30-play-story-design.md`) comes to the owner for approval before it is built." |
| 30 Nov 2026 | Coordinator relay of the audiovisual lane's binding constraint | "Title has an approved, published film" means exactly the film that `attach_audiovisual_film` staged and published on the edition's **live** revision: the same published film revision and evidence the title page reads today. No second flag or setting marks a film as available. Film mode stays unavailable while the film path is switched off (no `MAISON_VIDEO` / `MAISON_VIDEO_PROVIDER` on Render). Section 4.1 shows how the code detects both. |
| 29 Nov 2026 | `AGENTS.md`, owner amendment | Adults only. Six active regions: IN, US, GB, SG, PH, TH. BR, MY and ID are deferred. UAE and Mainland China are out of scope. |
| 17 Nov 2026 | `docs/UNIFIED_READER_JOURNEY.md:3` | "One English interface for every reader … Bengali editions retain their actual Bengali titles/text, fonts and language metadata." |
| 29 Nov 2026 | `docs/superpowers/specs/2026-11-29-first-party-funnel-analytics-design.md:3` | Counting is first-party only: no cookies, no personal data, $0. The `format` field is one of `read`, `listen`, `watch` (spec §2). |
| Revenue plan | `plans/pending/earnalism-revenue-growth.md:133` | Paywall line: "Reading free forever; audio, bilingual, offline and certificates paid". |

Why this exists: audio stays a sellable product, because the Pass, the D2 founding trigger (8–10 titles with full audio), Google Play Books and Storytel/Kuku/Pocket FM licensing all depend on it. Two buttons for one story ("Listen" and "Watch") split attention on the title page. Only audio is live today: বিচারক's audio, plus 7 narration-only titles pending owner approval. The film path (private R2, `VIDEO_PROVIDER`, `attach_audiovisual_film`) is deployed but switched off.

## 2. What exists today (verified in code)

**Routes** (`web/urls.py:30-33`):
- `/<locale>/listen/<edition>/preview/` → `views.audio_preview` (`web:audio-preview`).
- `/<locale>/listen/<edition>/<unit>/` → `views.player` (`web:player-unit`).
- `/<locale>/watch/<edition>/` → `views.video` (`web:video`).
- `/<locale>/listen/<edition>/` → `views.player` (`web:player`).

There is no function named `listen_edition`. `listen_edition` is only the i18n key for the title-page button, "Listen to this edition" (`web/i18n.py:364`).

**Listen view.** `web/views.py:1208-1229`, `player()`:
- It is `@member_required`: signed-out visitors go to sign-in with `return_to` (`web/views.py:128-134`).
- It returns `not_available` 404 when `FEATURES['audio']` is off or there are no chapters.
- Chapters come from `library.services.media_chapters` (`library/services.py:1253-1273`), which calls `authorize_revision(..., 'audio')`. `entitlement_required` from that call surfaces as the generic `not_authorized` page (`web/views.py:94`).
- It honours `?asset=`, `?unit_id=` and `?position_ms=`.
- It renders `templates/web/player.html` (`#player-island`, `player-bootstrap`).

**Audio island.** `client/player.tsx` (795 lines):
- Media Session handlers: play, pause, seek ±15/30 s, seekto (`:342-373`). Metadata and previous/next track (`:380-385`). Position state (`:397-401`).
- `visibilitychange` saves progress when the page is hidden (`:338-341`). Audio keeps playing in the background.
- Chapter markers (`:575`, `:740`). Sentence-level "Follow in text" via `/content/mappings` (`:558-574`).
- A rendition selector for 48/96 kbps (`:680`). `chooseQuality` swaps the rendition for this session only (`:430-439`).
- The server picks the starting rendition from `Preferences.audio_quality_kbps` (`library/services.py:1231-1234`; model `accounts/models.py:60`, constraint `:75`, 48 or 96).
- `Preferences.low_data_mode` exists (`accounts/models.py:62`, API `accounts/services.py:363,386`). Nothing in `client/`, `templates/` or `library/` reads it today.

**Watch view.** `web/views.py:1083-1142`, `video()`:
- It is not `@member_required`. Signed-out visitors get a sign-in button in the island.
- When `FEATURES['video']` is on and `"video" in edition["formats"]`, it authorizes `video` and lists ready `kind=video` assets of `video_provider()`. Each chapter carries `captions_url` `/api/v1/content/video-captions/<asset>` when a ready `video_captions` asset exists (`:1119-1122`).
- It renders `templates/web/video.html` (`#video-island`).

**Film island.** `client/video.tsx`:
- It gets a grant from `POST /api/v1/media/grants` (`library/services.py:784-822`, `_film_grant` `:812-822`: one ≤120 s signed GET, Range-capable).
- It plays in a native `<video controls playsInline>` with `<track kind="subtitles" default>` (`client/video.tsx:184`). It renews an expired grant in place (`:107-130`).
- It saves `video` progress, and links to Read (`runReadSwitch`) and to the audio player (`:192`).

**Captions.** `library/services.py:825-836`, `video_captions()`: authorized exactly like the film, serving verified bytes.

**Cross-format mapping.** `library/timing.py:131-171`, `switch_position()`:
- It maps reader↔audio and reader↔video through their own measured maps. It maps audio↔video **through the text**: the source map gives the anchor, the target map gives the time.
- Video needs the feature, rights, access and a live revision.

**Title page.** `templates/web/title.html`:
- `:1` has the AI disclosure (`ai_disclosure_both/audio/film`) and the format row (`read` · `listen` · `film`).
- `:2` has the actions: Read/Preview (`.button`), "Listen to this edition" (`.button.secondary` → `web:player`), "Watch" (`.button.secondary` → `web:video`), "Listen to the free sample" (`.button.secondary` → `web:audio-preview`), Classroom, Save.
- `:3` has the Contents links, which fall back to `web:player` or `web:video` when Read is locked.
- The view builds `title_formats` at `web/views.py:246-250` and passes `audio_available`/`video_available` at `:256`.

**Other producers of Listen/Watch links:**
- The reader format switch, `web/views.py:335-342` and `templates/web/reader.html` (`data-format-switch="listen|watch"`, wired in `client/reader.tsx:1114-1118`).
- The preview ending: `web/views.py:296-305` and `client/media-sheets.tsx:88-98` ("Sign in free to listen/watch", `web/i18n.py:508-509`).
- Series resume, `web/views.py:1071-1072`.
- Home "Continue", `client/home.tsx:13-14`.
- The audio-sample page's `full_player_url`, `web/views.py:1196`.
- The film island's Audio link, `client/video.tsx:192`.
- The rate-limit rule, `core/rate_limits.py:38` (`/(en|bn)/listen/[^/]+/preview/`).
- The production accessibility e2e test, `e2e/production/accessibility.spec.mjs:76`.
- The security monitor: `skills/earnalism-security-monitor/references/baseline.json:83,85` (robots/sitemap) and `scripts/esm/live.py:639` (`SW_FORBIDDEN`).
- The screen contracts: `contracts/screen-contract-matrix.csv` S10 (`/{locale}/listen/...`) and S12 (`/{locale}/watch/...`).

**Places that do not link to Listen or Watch** (checked):
- `contracts/openapi.yaml`: no `/en/listen/` or `/en/watch/` paths. Web pages are not in the API contract.
- The podcast feed links the title page (`web/podcast.py:81`).
- The social kit links the title page (`skills/earnalism-audiovisual/software/eav/social.py:23-35` → `/en/titles/<id>/?utm_…`; `skills/earnalism-social-media/software/esm/catalogue.py:13`).
- Email (`accounts/email_delivery.py`) has no Listen/Watch links.
- The sitemap lists title pages only, and player pages are `noindex` (`allow_index` defaults to False, `web/views.py:73`).
- `robots.txt` (`web/seo.py:203-213`) has no `/listen/` or `/watch/` lines.

The monitor baseline expects `/*/listen/` and `/*/watch/` disallows that `web/seo.py` does not emit. This mismatch predates this design. It is noted here, not fixed here.

**Pass.**
- `PASS_ANCHORS` (`web/views.py:627-631`) are competitor price anchors (Storytel, Kuku FM, SpeakX). They do not change.
- The Pass page (`templates/web/pass.html`) and its strings (`pass_intro` `web/i18n.py:173`, `free_pass_intro` `:415`) do not list what the Pass contains.
- Pass offers grant `formats=['audio','reader']` (`billing/market_pass.py:22`, `billing/founding.py:60`). **They do not include `video`.**
- `library/test_pass_split.py:22-46` proves: free while `FREE_ACCESS_ENABLED`; with it off, `audio: paid` needs a platform Pass entitlement; the Pass never overrides rights.
- Both attach commands set the format policy to `free` today (`attach_audiovisual_film.py:393` `video: free`; `attach_audiovisual_audio` sets `audio=free`). Charging starts by configuration (`paid` policy), per the Pass split.

**Approved visual style.**
- In the app (Peacock Crest theme), `.button` is the primary pill (`static/maison/peacock/maison-theme.css:30`, rose gradient, ivory text, 48 px, 999 px radius). `.button.secondary` is the gold outline (`:30`).
- Toggles in the app use `aria-pressed` with a gold active state (`#parallel-toggle[aria-pressed=true]`, `static/maison/app.css:74`).
- In the approved design (`docs/design/final/index.html:240,781-784`), the title page has one primary action ("Start reading", `.btn-wine`) followed by outline actions (`.btn-line`). Pressed pills (`.house[aria-pressed=true]`, `:213-214`) are the pattern for a two-way choice.
- `DESIGN.md` "Components": primary, secondary and quiet buttons. Disabled is 45 % opacity with no hover.

## 3. User-facing behaviour

### 3.1 Title page: two choices

The actions row (`templates/web/title.html:2`) becomes:

1. **Read** (or **Preview** when only the preview is open). Style `.button`, unchanged.
2. **▶ Play story**. Style `.button.secondary`, the approved secondary gold outline.
   - The ▶ is a decorative glyph in `<span aria-hidden="true">`, so the accessible name is "Play story".
   - It is shown when audio or a published film is ready (§4.1). It replaces "Listen to this edition" and "Watch".
   - "Listen to the free sample" is folded into it for signed-out visitors (§3.2, owner answer Q4).
3. Classroom, Save and Share are unchanged.

Read stays the primary action because reading is the free promise. Play story is never the primary button.

The format row (`title.html:1`) changes from `Read · Listen · Film` to `Read · Play story`:
- When both media exist, a fine-print suffix reads "Film and audio".
- With audio only, it reads "Audio".
- With film only, it reads "Film".
- When neither exists, the item is "Play story · Coming soon", like today's `format-row-soon`.

The AI disclosure lines (`ai_disclosure_both/audio/film`) are unchanged and keep following the same `audio_available`/`video_available` booleans.

The Contents fallback (`title.html:3`) links each unit to `/play/<edition>/?unit_id=<unit>` instead of `web:player` or `web:video`.

### 3.2 Behaviour per case

"Film ready" and "audio ready" are defined in §4.1. "Mode" is the switch position.

| Case | Title page | `/en/play/<edition>/` | Switch |
|---|---|---|---|
| **Audio only** (বিচারক today; the 7 narration-only titles once approved) | Read + ▶ Play story; row suffix "Audio" | The audio player as today, with every control from `client/player.tsx` | `Film` is shown but disabled (`aria-disabled="true"`), with the fine text "No film for this story yet". `Audio only` is pressed. |
| **Film only** (a title whose film is published and has no audio) | Read + ▶ Play story; suffix "Film" | The film player as today: captions on, native controls | `Audio only` is disabled with "No narration for this story yet". Low-data and screen-off cannot switch modes. Low data shows the notice "Film uses more data" and does not autoplay. When the screen is hidden, the film pauses wherever the browser pauses it, and progress is saved (today's `client/video.tsx:153`). |
| **Both** | Read + ▶ Play story; suffix "Film and audio" | Starts in the mode chosen by §4.2 | Both enabled. Changing mode keeps the place (§4.3). |
| **Neither** (no ready media, or `FEATURES['audio']` and `FEATURES['video']` both off) | No Play story button. The row shows "Play story · Coming soon" when the edition offers a media format whose assets are not ready, and is hidden otherwise. | 404 `not_available`, as `player()` does today (`web/views.py:1215-1219`) | n/a |
| **Signed out** | ▶ Play story opens the approved public audio sample (`/play/<e>/preview/`) where one exists; otherwise it links to sign-in with `return_to=/en/play/<edition>/`. | `/play/` itself stays members-only (`@member_required`): a redirect to sign-in with `return_to` set to the full `/play/` path, query included (`web/views.py:128-134`). Only the public sample under `/play/<e>/preview/` is open. | n/a |
| **No Pass while free access is off** (`FREE_ACCESS_ENABLED=False`, policy `paid`, no entitlement) | ▶ Play story is still shown, because the format exists. | The player shell shows a Pass panel instead of the `not_authorized` page: "Play story (audio) is part of the Pass." with `.button` "See the Pass" → `/en/pass/?return_to=/en/play/<edition>/`, and "Read" as `.button.secondary`. Rendered only when audio is ready and `authorize_revision` raises `entitlement_required` for it and for every other ready mode (film is free, Q2). A film-only title that is not entitled gets the `not_authorized` page, as `/watch/` did. If one mode is entitled and the other is not, the entitled mode plays and the other is disabled with "Part of the Pass". | as above |
| **Deferred or out-of-scope region** (BR, MY, ID, AE, CN, any non-whitelisted territory) | Unchanged. `edition_detail` raises `content_unavailable` and the existing region/404 page shows (`library/services.py:404-405`, `available_formats` needs `current_right`). | Same 404/region page. A redirected `/listen/` or `/watch/` link lands there too. | n/a |
| **Staff reviewing a draft** | Unchanged (draft notice) | Film can be opened only with an explicit `?mode=film` on a draft, as `/watch/` allows today. This keeps the pre-publish browser acceptance that `attach_audiovisual_film publish` requires (`attach_audiovisual_film.py:48`). A draft film is never the default and never counts as "published". This staff path is exempt from the low-data rule (§4.2 rule 3): it is an internal acceptance check, not reader playback, and drafts offer no audio. | Audio is never offered on a draft, which is unchanged (`library/services.py:166`). |

> **Amended 1 Dec 2026 (episodic films design §9; owner: "Go with 'Episode markers on one film per title'", 30 Nov 2026).** Film-only row: low data also means **no auto-continue at episode markers**. Under `Preferences.low_data_mode` or `navigator.connection.saveData`, the player shows no countdown at a marker; it pauses at the marker and offers "Episode n · <name> · Play" (`docs/superpowers/specs/2026-11-30-episodic-films-design.md` §7.3).

### 3.3 Inside the player

- One page, one heading: the edition title (`lang="bn"` for Bengali editions), the eyebrow "Play story" and the current part title.
- The switch `Film | Audio only` sits directly under the heading, above the media.
- In audio mode, every existing audio control stays: speed, sleep timer, end of part, markers, Follow in text, 48/96 kbps, mini player, downloads where enabled, conflict resolution and Switch to Read.
- In film mode, every existing film control stays: native controls, captions track, part list, grant renewal, Read here and conflict resolution.
- The film island's separate "Audio" link (`client/video.tsx:192`) and the audio player's lack of a film link are both replaced by the switch.
- "Read" in both modes opens the reader at the mapped place (`runReadSwitch`). This is the transcript (§7).

> **Amended 1 Dec 2026 (episodic films design §9; owner: "Go with 'Episode markers on one film per title'", 30 Nov 2026).** In film mode, when the part has an episode list, **the part list becomes the episode rail** ("Episode 2 · <name> · 4:12", the current episode `aria-current`, earlier ones "Watched", acts as `lang="bn"` group headings; choosing one seeks inside the same `<video>`). The player adds the **"Next episode in 5 s · Cancel" countdown** (playback continues straight through; Cancel pauses at the next marker), a **skippable 10–15 s recap** shown only on resume after a gap of more than 12 hours inside episode 2 or later, never written to Progress, and an **end card** on the last episode ("Read the story"; "Hear the full narration" only when Audio only is ready and checkout is on). Details: `docs/superpowers/specs/2026-11-30-episodic-films-design.md` §7.3.

## 4. Rules

### 4.1 What "audio ready" and "film ready" mean (no new flag)

Both use the existing single rule `media_formats_ready(edition)` (`web/views.py:264-267`), the rule the title page uses today.

**Film ready = `FEATURES['video']` and `"video" in edition["formats"]` and `edition["published_at"]`:**
- `FEATURES['video']` is `MAISON_VIDEO` on Render (`config/settings.py:343-349`). When it is off, Film mode does not exist. The grant also refuses with `feature_disabled` (`library/services.py:814`), and so do captions (`:827`) and `switch_position` (`library/timing.py:146`).
- `edition["formats"]` for a reader is `available_formats(live_revision)` (`library/services.py:295-299`, called at `:410`). It includes `video` only when:
  - (a) the live revision has a `state=ready`, `kind=video` asset whose `provider == video_provider()`, which is `MAISON_VIDEO_PROVIDER` (`library/services.py:265-273`, `config/settings.py:369`);
  - (b) `access_policy['video'] != 'deny'`;
  - (c) a current `video` read right exists for the territory (`_offered`, `library/services.py:291-292`).
- Exactly those rows are what `attach_audiovisual_film stage` writes (`attach_audiovisual_film.py:344-347` assets, `:393` policy, plus rights and `publication_clearance`). They become the live revision only through its `publish` with a passing browser report (`attach_audiovisual_film.py:6,48`).
- `published_at` excludes the staff-review path, where `_edition_detail` adds `video` for a reviewer's draft (`library/services.py:406-408`).

So "approved, published film" is the film that `attach_audiovisual_film` published on the live revision, read through the same `edition_detail` the title page uses. No setting, column or flag is added.

**Audio ready = `FEATURES['audio']` and `"audio" in edition["formats"]`.** This is unchanged, from the same function.

### 4.2 The starting mode

Rule 1 comes first. Rule 3 (low data) then wins over every starting mode that a server or link supplies (rules 2, 4 and 5). Otherwise the first rule that applies wins.

1. **Only one mode is ready:** that mode.
2. **Explicit `?mode=film|audio`** in the URL (from a redirected `/watch/` or `/listen/` link, the reader switch, or Home "Continue"): that mode, if it is ready and rule 3 does not apply. An explicit mode is **not** remembered.
3. **Low data:** Audio only when either of these holds:
   - `Preferences.low_data_mode` is true (the Settings switch, owner answer Q3; server-side, `accounts/models.py:62`); or
   - the browser reports `navigator.connection.saveData === true`. This is client-side, Chromium-only. Safari and Firefox do not expose it, so there the server preference is the only signal.
   - Low data wins over every starting mode that a server or link supplies, including `/watch/` redirects (`?mode=film`), Home "Continue" and the reader link. Only the reader's own tap on the switch inside the player overrides it, and only for that session.
   - One exception: staff opening a draft film with an explicit `?mode=film` (§3.2 staff row) is exempt, because it is an internal acceptance check, not reader playback, and drafts offer no audio.
   - A mode the server writes into a reader-switch link is not explicit for this rule: the reader applies Save-Data first (plan Task 6).
   - **Amended 1 Dec 2026 (episodic films design §9; owner: "Go with 'Episode markers on one film per title'", 30 Nov 2026):** low data also stops at **every episode marker**. A film that plays under low data (the reader's own tap on Film) never auto-continues into the next episode: no countdown, a pause at the marker and a Play offer (`docs/superpowers/specs/2026-11-30-episodic-films-design.md` §7.3).
4. **Remembered choice:** the member's last explicit choice (§4.4).
5. **Default:** Film, when the title has an approved, published film. Owner answer Q1: Film everywhere; no region default.

The server computes rules 1, 2, 3 (preference half), 4 and 5 into `initial_mode` in the bootstrap. The client then applies the `saveData` half of rule 3 before requesting any grant, so no film bytes are fetched on a Save-Data connection.

### 4.3 Switching while playing

**Manual switch.** The reader presses Film or Audio only. The client:
1. saves the current format's progress (the existing `persist`/`save` calls);
2. calls `POST /api/v1/content/switch-position` with `from_location {format: audio|video, unit_id, position_ms}` and `to_format`. The service already composes audio↔video through the text (`library/timing.py:131-171`);
3. on `mapped`, opens the other mode at `to_location.position_ms` and keeps playing if it was playing;
4. on `unmapped` or `unreleased`, opens the other mode at the start of the same part and says so in the live region: "Exact place unavailable; starting this part from the beginning."

Each format keeps its own `Progress` row (`audio`, `video`), which is unchanged.

**Screen hidden or locked** (`document.visibilitychange` with `document.hidden === true`), while Film is playing:

What a web page can and cannot do:
- **It can detect** that the page became hidden: tab switch, app switch, screen lock on iOS Safari and Android Chrome. It **cannot** tell a screen lock from a tab switch.
- **It is not hidden** while the film is in Picture-in-Picture. If `document.pictureInPictureElement` is set, nothing switches.
- **What the browser does to the `<video>`:**
  - iOS Safari pauses inline video when the page is backgrounded or the screen locks.
  - Android Chrome may pause it, or drop the video track and keep audio, depending on version and power state.
  - Desktop browsers keep playing.
  - None of this can be overridden from a page.
- **Starting audio while hidden is best-effort.** A page may call `play()` only on a media element that was already started by a user gesture. So the player uses **one `<audio>` element created and primed (`play()` then `pause()`) during the reader's first Play tap**, and later changes its `src`. If the browser refuses the hidden `play()` (`NotAllowedError`) or the mapping request does not complete before the page is suspended, nothing plays in the background.
- **Not possible:** keeping a film playing with the screen locked on iOS, waking a suspended page, or switching modes without a prior user gesture.

Behaviour:
1. Save film progress (as today).
2. Map film → audio (`switch-position`).
3. Start the primed audio element at the mapped time.
4. Switch the UI to Audio only and set Media Session metadata, so lock-screen controls show the story.

If any step fails, the film stays paused at its saved place. When the page is visible again, the player shows Audio only at the mapped position, paused, with the status "Switched to Audio only while the screen was off. Press play to continue." When the page becomes visible again, the player **stays** in Audio only, and the reader can tap Film. An automatic switch is **not** remembered as the reader's choice.

When the reader leaves the page entirely (navigation, `pagehide`), nothing switches. Progress is saved, which is the existing behaviour.

**Low-data change while playing.** `saveData` can flip mid-session (`navigator.connection` `change` event). The player does not switch away from a film that is already playing. It shows the notice "Data saver is on. Switch to Audio only to use less data." with the switch focused. The rule applies at start, not as an interruption.

### 4.4 What is remembered, and where

**Choice: a new `Preferences.play_mode` field** (`''` = no choice yet, `'film'`, `'audio'`), saved through the existing `PATCH /api/v1/me/preferences` (`updatePreferences`, `accounts/services.py:363,381`). It is **not** `localStorage`.

Reasons:
- **The player is members-only** (`@member_required`). `play()` creates the row on first visit, like the preferences API, so there is no anonymous case to cover.
- **It works across devices.** The choice follows the member from phone to laptop, as the reader's typeface and layout already do.
- **No terminal storage.** The funnel spec deliberately uses no `localStorage` or `sessionStorage` (`…funnel-analytics-design.md:100`). In GB, PECR reg. 6 covers any storage on the device (`…:140`). A server preference that the member sets by pressing a control is ordinary account data, so the player needs no new device-storage paragraph in the privacy notice.
- **The server can pick the mode** (rule 4) before the page loads. No film grant is requested and then thrown away, and the switch never flashes from Film to Audio.
- **It sits next to the related settings.** `low_data_mode` and `audio_quality_kbps` already live on `Preferences`.

Cost: one nullable-free `CharField(max_length=8, default='')` with a `CheckConstraint` (`play_mode IN ('', 'film', 'audio')`), one migration in `accounts/`, two OpenAPI schema fields, and one allowed key in `accounts/services.py`.

Remembered: only a manual press on the switch, and only when both modes were ready at that moment. Not remembered: explicit `?mode=`, low-data starts, automatic screen-off switches, and single-mode titles.

If the `PATCH` fails (offline, or a 412 version conflict), the switch still changes mode for this page and nothing is retried. The player never blocks playback on saving the preference.

## 5. URLs

**New canonical routes** (Frontend, `web/urls.py`):
- `/<locale>/play/<edition_id>/` → `views.play`, name `web:play`.
- `/<locale>/play/<edition_id>/<unit_id>/` → `views.play`, name `web:play-unit`.
- `/<locale>/play/<edition_id>/preview/` → `views.audio_preview`, name `web:play-preview`. Same view, same public preview boundary.

Query parameters (all optional, validated as today):
- `mode=film|audio`;
- `unit_id`;
- `asset`;
- `position_ms` (integer, clamped to the part as in `web/views.py:1132-1134,1222-1225`).

The old route names (`web:player`, `web:player-unit`, `web:video`, `web:audio-preview`) are kept as **redirect routes**, so every `reverse()` in the codebase is changed on purpose and none breaks silently:

| Old | New | Status |
|---|---|---|
| `/<l>/listen/<e>/` | `/<l>/play/<e>/?mode=audio&<original query>` | 302 in the first release, 301 after acceptance (plan Task 10) |
| `/<l>/listen/<e>/<u>/` | `/<l>/play/<e>/<u>/?mode=audio&<original query>` | same |
| `/<l>/watch/<e>/` | `/<l>/play/<e>/?mode=film&<original query>` | same |
| `/<l>/listen/<e>/preview/` | `/<l>/play/<e>/preview/?<original query>` | same |

Redirect rules:
- **The whole query string is preserved**, including `return_to`, `unit_id`, `position_ms`, `asset` and `utm_*`. `mode` is added only when the original query lacks it.
- `return_to` values are not rewritten. They are re-checked by `safe_return` when used. A `return_to` that still points at `/listen/` resolves through the same redirect after sign-in.
- **Anchors (`#…`)** never reach the server. Browsers re-apply the original fragment when the `Location` has none (RFC 9110 §10.2.2), so the redirect sets no fragment. A browser test proves this (plan Task 9).
- **The redirects do no access check.** The target `/play/` does its own check: sign-in, rights, region. A redirect never reveals whether a title has media.
- **Why 302 first:** a 301 is cached by browsers indefinitely. If the release is rolled back, cached 301s would send old links to a route that no longer exists. After the owner accepts the release, the redirects become 301 (one-line change, Task 10).

Sign-in and Pass links built by the new view use `/play/` (`return_to=/en/play/<e>/…`).

Not indexed: `/play/` pages render with `allow_index=False` (the default, `web/views.py:73`). The sitemap is unchanged (title pages only). The security-monitor baseline adds `/play/` to `sitemap_forbidden_substrings` and `robots_disallow` (as `/*/play/`), and `SW_FORBIDDEN` adds `/play/`. The old entries stay, because the redirects still exist.

## 6. Entitlement and Pass wording

**Access logic is unchanged.** Film mode calls `authorize_revision(..., 'video')` and audio mode calls `authorize_revision(..., 'audio')`, through the existing `media_chapters`, `media_grant`, `_film_grant` and `video_captions`. Rights always win: `library/test_pass_split.py:48-54` stays green unchanged.

**Pass wording.** Wherever the Pass names the media it adds, the text is **"Play story (audio)"**. Films are free for now (owner Q2). Film joins the Pass only by a new owner decision and new offer versions. Concretely:
- a new string `pass_includes`, "Reading stays free. The Pass adds Play story (audio).", shown once under `pass_intro` on the paid Pass page (`templates/web/pass.html`, non-free branch) and in the Pass panel of §3.2;
- the free page (`free_pass_intro`, "Read, listen and learn for free …") is unchanged, because free access covers everything live.

`PASS_ANCHORS` (`web/views.py:627-631`) do not change. Founding-member pricing (D2) is unaffected. Its trigger counts titles with full audio, which this design does not change.

## 7. Accessibility

**Keyboard:**
- Play story is a link.
- The switch is a `<div role="group" aria-label="Playback mode">` holding two `<button type="button" aria-pressed>`, reachable with Tab and operated with Enter or Space.
- After a mode change, focus stays on the pressed switch button. The new media element must not take focus.
- Existing player shortcuts and controls are unchanged.

**Screen reader:**
- The group label is "Playback mode". The buttons are "Film" and "Audio only".
- A disabled option uses `aria-disabled="true"` (it stays focusable, so the reason can be found) and is described by its reason text via `aria-describedby`.
- Each mode change, manual or automatic, is announced once in the existing `role="status" aria-live="polite"` region, for example "Now playing audio only from 12:34." or "Switched to Audio only while the screen was off."
- The media elements keep their labels: the `aria-label` is the part title on `<audio>` (`client/player.tsx:606`) and the `title` on `<video>`.

**Captions:**
- Film mode always loads the synced WebVTT track as `kind="subtitles" default` when `captions_url` is present (`client/video.tsx:184`).
- `attach_audiovisual_film stage` stores a VTT for every MP4 it stages (`attach_audiovisual_film.py:347`), so a published R2 film has captions.
- No extra readiness rule is added, because §4.1 binds Play story to the title page's rule. If a ready film part has no captions asset (the view computes `captioned` at `web/views.py:1119`), Film still plays, and the player says "Captions are not available for this part." The browser acceptance (plan Task 9) fails a release in which any published film part lacks captions.

**Transcript = Read:**
- There is no separate transcript. "Read" in the player opens the reader at the mapped paragraph (`runReadSwitch`, `/content/switch-position`).
- Follow in text (sentence timing) stays in audio mode.

**Motion:** the mode change has no animation beyond the existing cross-fade, and `prefers-reduced-motion` removes even that.

**Contrast and size:** the switch uses the approved 48 px pill with a gold pressed state (`app.css:74` pattern) and meets 3:1 against `--raised`. The disabled state follows `DESIGN.md` (45 % opacity, no hover).

> **Amended 1 Dec 2026 (episodic films design §9; owner: "Go with 'Episode markers on one film per title'", 30 Nov 2026): the episode overlays** (`docs/superpowers/specs/2026-11-30-episodic-films-design.md` §7.3).
> - **Keyboard:** Cancel, Skip recap, the rail buttons and the end-card actions are reachable with Tab and work with Enter or Space. An overlay never takes focus from the video or a control, and focus is never trapped.
> - **Live region:** each overlay is announced once through the existing polite live region. The rail buttons' names include the episode number, name and length.
> - **Reduced motion:** under `prefers-reduced-motion`, no countdown ring, no fades and no slide-ins; the text appears and disappears.
> - **Contrast and captions:** overlay text holds at least 4.5:1 with the caption halo treatment and never covers the captions track.
> - **Fullscreen and Picture-in-Picture:** where overlays cannot render (iOS native fullscreen, Picture-in-Picture), playback simply continues and the rail is restored on exit.

## 8. Language

- The interface is English only (`docs/UNIFIED_READER_JOURNEY.md:3`). New strings go into `web/i18n.py`. Following the current pattern for English-only additions (for example `web/i18n.py:508-509,512`), the second tuple slot repeats the English.
- **Bengali text is kept as is:** edition titles, part titles, author names, marker titles, captions and narration stay in Bengali with `lang="bn"` and Noto Bengali fonts, exactly as `player.tsx`/`video.tsx` render them today. Nothing is transliterated or translated.
- "Play story", "Film" and "Audio only" are English interface labels and are not translated.
- **Amended 1 Dec 2026 (episodic films design §9; owner: "Number + phrase", 30 Nov 2026):** new English strings `episode`, `next_episode_in`, `cancel_autoplay`, `previously`, `skip_recap`, `watched`, `read_the_story` and `hear_full_narration`. Episodes are named "Episode N · <phrase from the text>": "Episode" is an English interface label, and the phrase stays in the edition's language; Bengali names and act headings are kept as is with `lang="bn"`, never transliterated, translated or truncated.

## 9. Analytics (first-party funnel)

The funnel ingestion (`POST /api/v1/funnel/events`, `core.FunnelDailyCount`) is **approved but not yet built**. `grep` finds no `format_switched` outside the spec and `contracts/screen-contract-matrix.csv`.

`operations/management/commands/funnel_report.py` reports `STAGES = ('signed_up','verified','started_reading','completed_story','pass_started')` (`accounts/attribution.py:20`) from account, `Progress`, `Completion` and subscription rows. **It needs no change:** `Progress` keeps its `audio` and `video` formats, and `started_reading` already counts any format.

Amendments to the approved funnel spec, so that they are built once when it is built (included in this approval):
- **The `format` vocabulary stays `read | listen | watch`.** Here `listen` means Play story in Audio only and `watch` means Play story in Film. The database check constraint and the field table stay valid.
- **`format_switched`** fires when **▶ Play story** is clicked (title page, reader switch, preview ending). Its `format` is the mode the player will open in: `initial_mode` from the bootstrap, or `listen` if not yet known.
- **`preview_started`** with `format=listen` fires on `/play/<e>/preview/`, as it would have on `/listen/<e>/preview/`.
- **New event `play_mode_changed`:** `title` required, `format` `listen|watch` (the new mode), sent by the player island on a **manual** switch only. Automatic low-data or screen-off switches are not sent, because they are not reader choices, and the event set stays small.
- **`auth_completed` path parsing** maps `/play/` to `format=watch` when the return path carries `mode=film`, and to `listen` otherwise.

There are no new fields, no identifiers and no storage. These remain once-per-page-load events.

## 10. contracts/openapi.yaml changes (Root)

1. `components.schemas.Preferences` (`contracts/openapi.yaml:17776`): add `play_mode: {type: string, enum: ["", "film", "audio"], description: "Last Film | Audio only choice on Play story; empty until the member chooses."}` and list it in `required` beside `audio_quality_kbps` (`:17911`).
2. `components.schemas.PreferencesPatch` (`:17919`): add the same `play_mode` property (optional).
3. When the funnel endpoint is added: the `FunnelEvent.event` enum gains `play_mode_changed`.

No path changes:
- Web pages are not in the API contract.
- `grantMedia`, `content/video-captions`, `content/switch-position` and `content/mappings` keep their shapes.

`contracts/screen-contract-matrix.csv`: S10 and S12 merge into one S10 row, "Play story player (Film | Audio only)", `/{locale}/play/{edition_id}[/{unit_id}]`, with the union of both rows' operations. S12 becomes "Redirect to S10 (mode=film)".

## 11. What does NOT change

- **Storage and delivery:** private R2 objects, keys (`revisions/<draft>/<asset>.mp3|mp4|vtt`), `put_private_file`, presigned ≤120 s GETs, Range support, `local_signed` in development, Stream support and `VIDEO_PROVIDER`.
- **Grants and protection:** `media_grant`, `_asset_grant`, `_film_grant`, `video_captions`, `prepared_audio` checks, sha256 verification in the client (`approvedFilmURL`, `approvedAudioPreviewURL`), and no video download (`library/services.py:180-181`).
- **Content protection:** the existing protection rules (`docs/superpowers/plans/2026-11-28-content-protection-and-security-monitor.md`) and the service worker, which never caches media routes.
- **Publication:** `attach_audiovisual_audio`, `attach_audiovisual_film` (stage, publish, browser-report gates), clearance evidence, the six-region whitelist and the Monday-page approval. Play story never publishes or shows a draft to readers.
- **Access:** `authorize_revision`, rights per territory, free/paid policy per format, `FREE_ACCESS_ENABLED` and `library/test_pass_split.py`.
- **Progress, completion and downloads:** separate `audio`/`video` rows, offline audio downloads (`client/downloads.tsx`), and completions.
- **Other surfaces:** the podcast feed, social kit links, email, the sitemap, `robots.txt` content, `PASS_ANCHORS` and founding pricing.
- **The audio player's capabilities:** Media Session, background audio, markers, sentence timing, speed, sleep timer and the 48/96 kbps choice. `audio_quality_kbps` keeps choosing the starting rendition. Low data starts audio at the lower quality, 48 kbps (owner Q3, `_preferred_kbps`; plan Task 4).
- **Amended 1 Dec 2026 (episodic films design §9; owner: "Go with 'Episode markers on one film per title'", 30 Nov 2026):** the episode list rides in the film asset's revision evidence (`validation_evidence.media_assets[<video asset id>]`) with **no new asset kind**, no migration and no OpenAPI change, under `contracts/film-episodes.schema.json`. Progress stays one `video` row per edition; the episode is derived from `position_ms`.

## 12. Files touched, by lane

| Lane | File | Change |
|---|---|---|
| Frontend | `web/urls.py` | Add `play`, `play-unit`, `play-preview`. Turn `player`, `player-unit`, `video` and `audio-preview` into redirect routes. |
| Frontend | `web/views.py` | New `play()` and helpers `_audio_bootstrap`, `_film_bootstrap`, `_initial_mode` and `_redirect_to_play`. `title()` formats (`:246-256`). `preview_ending` (`:296-305`). Reader `player_url`/`format_switch` (`:335-342`). Series resume (`:1072`). `audio_preview` URLs (`:1196-1204`). `player()`/`video()` become redirects. |
| Frontend | `web/i18n.py` | Strings `play_story`, `play_mode`, `mode_film`, `mode_audio`, `no_film_yet`, `no_audio_yet`, `film_uses_data`, `data_saver_on`, `switched_screen_off`, `now_playing_audio`, `now_playing_film`, `exact_place_unavailable`, `play_part_of_pass`, `see_pass`, `pass_includes`, `preview_play_free` ("Sign in free to play the story"), `format_film_and_audio`. |
| Frontend | `templates/web/title.html` | Actions row, format row, Contents fallback. |
| Frontend | `templates/web/player.html` | Kept for the free sample; the Play story shell is the new `templates/web/play.html`. |
| Frontend | `templates/web/video.html` | No longer rendered. It is kept, not deleted (AGENTS: no deletion), and listed for later removal with approval. |
| Frontend | `templates/web/reader.html` | One `data-format-switch="play"` item instead of listen/watch. |
| Frontend | `templates/web/pass.html` | `pass_includes` line (§6). |
| Frontend | `client/story.tsx` (new), `client/story-state.ts` (new), `client/story-state.test.ts` (new), `client/test.mjs` | Island and pure mode rules (§4.2–4.4) with tests. |
| Frontend | `client/player.tsx`, `client/video.tsx` | Export `AudioPlayer`/`FilmPlayer` components with start, `onPlace` and `primedAudio` props. Remove the film island's Audio link. Keep `mount()` only for the story island. |
| Frontend | `client/reader.tsx`, `client/media-sheets.tsx`, `client/home.tsx`, `client/build.mjs` | Play switch, preview ending, Continue URLs, island entry. |
| Frontend | `static/maison/app.css` | `.play-mode` switch (reuses the existing pill/aria-pressed tokens; no new colours). |
| Backend | `accounts/models.py`, `accounts/migrations/00NN_preferences_play_mode.py`, `accounts/services.py`, `accounts/test_play_mode.py` (new) | `play_mode` field, constraint, PATCH validation. |
| Backend | `core/rate_limits.py` | Add `/(en|bn)/play/[^/]+/preview/` beside the listen rule (`:38`). Test in `core/test_public_rate_limits.py`. |
| Media/commerce | `library/test_pass_split.py` | Add a `video` paid case: today's Pass formats do not open film, and a `['reader','audio','video']` entitlement does (documents that film is not in the Pass, owner Q2). No change to access logic. |
| Media/commerce | `billing/market_pass.py:22`, `billing/founding.py:60` | Not in this release (owner Q2). Film joins the Pass only by a later owner decision, as new offer versions with `video` (existing offers are immutable). |
| Media/commerce | `library/services.py` `_preferred_kbps` | Low data starts audio at 48 kbps (owner Q3; plan Task 4). |
| Frontend | `client/state.ts`, `client/api.ts`, `client/account.tsx` | The Settings "Low data" switch, which writes `Preferences.low_data_mode` (owner Q3). |
| Frontend | `static/maison/room/room.css` | Styles for the Settings "Low data" switch. |
| Root | `contracts/openapi.yaml`, `contracts/screen-contract-matrix.csv` | §10. |
| Root | `docs/superpowers/specs/2026-11-29-first-party-funnel-analytics-design.md` | §9 amendment note. |
| Root | `skills/earnalism-security-monitor/references/baseline.json`, `scripts/esm/live.py` | `/play/` entries. |
| Root | `integration_tests/test_read_listen.py`, `integration_tests/test_film_playback.py`, `e2e/production/accessibility.spec.mjs` | New URLs, mode switch, redirects. |
| Root | `docs/OWNER_TASKS.md`, `docs/evidence/…` | Approval record, browser evidence, release record. |

The coordinator confirmed that no other lane is editing the listen/film views in `web/views.py`, `templates/web/*` player/video templates, `client/*player*` or the `library/services.py` media grants.

> **Amended 1 Dec 2026 (episodic films design §9; owner: "Go with 'Episode markers on one film per title'", 30 Nov 2026): files for the episodes.**
> - **Frontend:** `client/video.tsx`, `client/story.tsx`, `client/story-state.ts` and its tests, `web/views.py` (`_film_bootstrap` adds `episodes` and `acts` to each chapter, and a story-boot checkout flag), `web/i18n.py`, `web/test_video_film.py`, `static/maison/app.css`: rail, countdown, recap, end card, the low-data stop at markers, strings. They start after the contract lands.
> - **Media/commerce:** `library/film_episodes.py` (new) and its tests: the validator and `episodes_for`; `library/services.py` (`clone_revision` skip-kinds for rollback). No migration.
> - **Root:** `contracts/film-episodes.schema.json` and its golden example (first); `operations/management/commands/attach_audiovisual_film.py` (the `episodes` pair, `add-film`, `rollback-film`); `integration_tests/test_film_playback.py`; `e2e/production/accessibility.spec.mjs`.

## 13. Open questions for the owner

Answered 30 Nov 2026; see the final section.

- **Q1. Audio only by default in low-data regions?** In regions where mobile data is costly (for example IN, PH, TH), should Play story start in **Audio only** even when a published film exists? The reader would choose Film themselves. Or should Film stay the default everywhere, unless the member's low-data setting or the browser's data saver says otherwise (rule 3)?
- **Q2. Is film inside the Pass?** The wording "Play story (audio and film)" implies the Pass opens film. Today's Pass offers grant only reader and audio. When charging starts, should:
  - (a) film be paid and the Pass add film (new offer versions; billing lane), or
  - (b) film stay free while audio is paid?

  Until you decide, the wording appears only while every film is free.
- **Q3. A visible "Low data" setting?** `low_data_mode` exists in the account API but is not on the Settings screen. Should Settings gain a "Low data: start stories in Audio only" toggle? That is a new control on an approved screen. Or should the rule rely only on the browser's data saver (Chrome/Edge/Android only) plus the API field?
- **Q4. Signed out: sample first or sign-in first?** For a signed-out visitor, should ▶ Play story open the free audio sample where one exists (today's "Listen to the free sample" page, with sign-in at its end), or go straight to sign-in? Either way the title page shows only Read and Play story.

## Owner approval and answers (30 Nov 2026)

The owner approved this design ("Agreed"; "Once the design is ready, use /superpowers:subagent-driven-development to get the implementation completed and deployed") and answered the open questions:

- **Q1, starting mode:** "Film everywhere". Start in Film when a published film exists. Use Audio only when the reader has low data on (Settings or the browser's data saver) or chose Audio only before. No region-based default.
- **Q2, film and the Pass:** "Film free for now". Audio stays the paid part, and films are free. The Pass says "Play story (audio)". Film joins the Pass later only through a new offer version, by owner decision.
- **Q3, low-data switch:** "Yes, add the switch". Add one "Low data" toggle in Settings, which writes `Preferences.low_data_mode`. When on, Play story starts in Audio only and uses the lower audio quality. The browser's data saver is also respected.
- **Q4, signed-out visitors:** "Free sample, then sign-in". Where the title has an approved public audio sample, Play story plays it with a sign-in prompt. Otherwise it goes straight to sign-in.
