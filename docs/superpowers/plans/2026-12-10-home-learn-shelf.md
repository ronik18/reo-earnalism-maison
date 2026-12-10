# Home learning shelf Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task.

**Goal:** Add a "Learning series" thumbnail section to the Earnalism home page (`/en/`) showing the published free learning tracks as cover thumbnails, with an honest "arriving soon" state, and sign off the whole home page with a design critique.

**Architecture:** `web.views.home` builds `learn_cards` (up to 6) from published learning tracks (`learning.services.list_tracks`, which already applies access and territory rules) enriched with edition covers (`library.services.catalog_cards_for`). `templates/web/home.html` renders a new `bfh-learn` section between "Read. Listen. Learn." and the "Knowledge series" steps. Styles go in `static/maison/bf/home.css` using existing `bfh-*` tokens.

**Tech Stack:** Django 5.2 templates, plain CSS (no new JS, no new dependencies).

**Spec:** Owner request 10 Dec 2026 (conversation) plus approved Maison visual design (`DESIGN.md`). No separate spec file.

## Global Constraints

- Only files in web/, templates/, static/ (Experience lane) plus tests as web/test_*.py. Do NOT edit learning/, library/, billing/, accounts/, core/, config/.
- Honest data only: never fabricate videos, durations, counts or ratings. A track card shows only title, language, lesson count, "Free" and its edition cover if one exists. No play-button overlay (these are reading guides, not videos).
- Existing `bfh-*` class naming, fonts and colour variables (`--h-*`); no new fonts or libraries.
- Accessible: section has `aria-labelledby`, list scrolls sideways on small screens with `tabindex="0"` and an `aria-label`, every thumbnail has alt text or an aria-label, focus rings visible, touch target at least 44px, `prefers-reduced-motion` respected.
- Images: `width`/`height` set to reserve the 2:3 box, `loading="lazy"`, `decoding="async"`, use `cover_src`/`cover_srcset` template filters like the shelf wall.
- Bengali titles carry `lang="bn"`.
- When there are no learn cards, show an "arriving soon" state (like `bfh-wall-soon`), never an empty gap.
- No push, no PR, no deploy.

## Review Focus

- Track whose edition is unpublished or has no cover: card renders with a typographic placeholder, no crash.
- Territory/free-access gating returns zero tracks: arriving-soon state shows.
- More than 6 tracks: only 6 shown, "See all" link goes to the Learn page.
- Anonymous and signed-in users both get the section; no N+1 queries (bounded query count).

### Task 1: Home context `learn_cards`

**Files:**
- Modify: `web/views.py` (function `home`)
- Test: `web/test_home_learn.py` (create; follow the style of existing web tests)

**Interfaces:**
- Produces: template variable `learn_cards`: list of dicts `{track_id, title, locale, lesson_count, free: bool, cover: dict|None, url}` (at most 6), where `url` is `reverse("web:track", args=[ui_locale, track_id])` and `cover` is the catalog card cover dict (`url`, `alt`, width/height) or None.

- [ ] **Step 1:** Write failing tests: home returns `learn_cards` with a published free track and its cover when the edition has a live card; track without live edition card gets `cover=None`; unpublished track excluded; cap of 6.
- [ ] **Step 2:** Run the new tests, see them fail.
- [ ] **Step 3:** Implement `_learn_cards(request, locale)` in `web/views.py`: set `request.user.request_territory` the same way the `learn` view does, call `learning.services.list_tracks(request.user)`, keep the first 6, load their editions in one query, resolve covers with `catalog_cards_for(editions, territory=trusted_territory(request))`, return the dicts above; pass as `learn_cards` in `home`.
- [ ] **Step 4:** Run the new tests plus existing web home tests, see them pass.
- [ ] **Step 5:** Commit `Add learning tracks to the home page context`.

### Task 2: Learning shelf section (template + CSS)

**Files:**
- Modify: `templates/web/home.html`, `static/maison/bf/home.css`
- Test: `web/test_home_learn.py` (extend)

**Interfaces:**
- Consumes: `learn_cards` from Task 1; `{% url 'web:learn' ui_locale %}`.

- [ ] **Step 1:** Add failing tests: rendered home contains `id="h-learn"`, each card links to its track page, the Learn page link, `lang="bn"` on Bengali titles, and the arriving-soon text when there are no tracks.
- [ ] **Step 2:** Run, see them fail.
- [ ] **Step 3:** Add the `bfh-learn` section after the `bfh-ways` section. Eyebrow "Learning series", heading "Learn one idea at a time.", short intro, a horizontally scrolling `<ul class="bfh-learn-row" tabindex="0" aria-label="Learning series, scrolls sideways on small screens">` of cards (cover thumbnail 2:3 with lesson-count badge and "Free" tag, title, language label), a "See every series" link to `web:learn`. Cards focus/hover lift subtly (disabled under reduced motion). Fallback list with two placeholders when empty.
- [ ] **Step 4:** Run tests; render the page with the Django test client to confirm 200.
- [ ] **Step 5:** Commit `Add the learning series shelf to the home page`.
