# Thread and Tongues site redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the owner's "Thread and Tongues" design for the home page, the twelve inner page families and their phone layouts, beside the present design, and switch the whole site to it in one step.

**Architecture:** A setting, `MAISON_DESIGN` (`bf` today, `tt` for the new design), chooses the page shell and, where one exists, a page template under `templates/web/tt/`. A signed-in staff account can preview `tt` on the live site while everyone else still gets `bf`. New styles live in `static/maison/tt/` with a `tt-` prefix so they cannot collide with the present `bf-` layer. Views, URLs, client scripts and data stay as they are; each new template keeps every form, link, `id` and `data-*` hook of the template it replaces, and a parity test enforces that.

**Tech Stack:** Django 5.2 templates and template tags, plain CSS, static SVG, the existing TypeScript client (esbuild), Django test runner on PostgreSQL, Playwright with axe for the browser pass. No new runtime dependency.

**Spec:** `docs/superpowers/specs/2026-12-22-thread-and-tongues-design.md` (the design record), with the boards in `design-review/prototypes/thread-and-tongues/` and `DESIGN.md`.

**Status:** Tasks 1 to 14 built on 22 December 2026, switched off. The owner approved the home page and its hero, and later that day the inner pages and phone layouts as built. Task 15, the switch, is the owner's and is not done.

## Global Constraints

- **Security policy:** `style-src 'self'` (`operations/middleware.py`). No `style="…"` attribute and no `<style>` element in any `tt` template. Every inline style on a board becomes a class. Fonts, scripts and images come from the site only.
- **Class and token prefix:** `tt-` for classes, `--tt-` for custom properties. Do not edit `bf-`, `bfh-` or `room-` rules.
- **Colours:** paper `#FBF6EC`, paper-deep `#F1E6D2`, rose-wash `#EBD3CF`, binding `#5A1426`, binding-deep `#3A0C18`, ink `#2A0B14`, ink-soft `#5E4148`, gold-text `#7A5A1E`, gold-on-binding `#E9D29A`, gold line `#B58D3F`. Thread: `#B5852F`, `#E2C078`, `#FFF0C6`, `#6E4A1C`. No other colour.
- **Fonts:** Cormorant Garamond, DM Sans, Source Serif 4, Noto Serif Bengali and Noto Sans Bengali as shipped. Hind Siliguri 600 and Bodoni Moda italic 600 are added for the home hero only and are declared in `tt/home.css`, so no other page downloads them.
- **Logo:** `static/maison/logo.png`, unmodified, on paper. Header width 330 px from 900 px up, 206 px below.
- **Text:** interface text is English and comes from `web/i18n.py` through `{% ui 'key' %}`. Bengali text sits in an element with `lang="bn"`. Bengali headings use line-height 1.3 or more.
- **Honest content:** no figure, label, price or action is copied from a board. Each comes from the context the view already provides. A format a title lacks is shown as text, never as a link or button.
- **Parity:** a `tt` page keeps every `id`, every `data-*` attribute, every form (method, action, field names), every `<script src>` and every link inside `<main>` that the `bf` page has for the same request. An item is dropped only by naming it, with the reason, in that page's test.
- **Accessibility:** WCAG 2.2 AA. Touch targets 44 px. One `<h1>` per page. Visible focus: a 3 px outline, 3 px offset, burgundy `#5A1426` on light grounds and gold `#E9D29A` on burgundy (gold `#B58D3F` on paper is only 2.85:1). All animation and transitions off under `prefers-reduced-motion: reduce` and when the page context has `reduced_motion`.
- **Breakpoints:** phone layout below 900 px (drawn at 390 px, must hold from 320 px); desktop from 900 px (drawn at 1440 px, content width 1240 px with 32 px gutters; 20 px gutters on a phone).
- **Size budget:** `tt/tt.css` at most 24 KB, any page stylesheet at most 24 KB, each thread SVG at most 12 KB, each new font file at most 70 KB.
- **Lanes (`AGENTS.md`):** `web/`, `templates/`, `static/`, `client/` belong to the frontend lane. `config/`, `contracts/`, `docs/`, `DESIGN.md` and commits belong to root. `library/` belongs to the media lane. Tasks 1, 3, 4 and 14 touch another lane's files; send the interface change first.
- **Rules that do not change:** adults only; six active regions; "AI translation" and AI-narration labels; purchase links hidden when `request.in_app`; no child data; no new spending.
- **Tests:** run with `MAISON_ENV=test`, a PostgreSQL `DATABASE_URL` and your own `MAISON_TEST_DB_NAME`. Existing tests keep running under `bf` and must stay green; never edit one to make it pass.

## Review Focus

1. **A story with no translation, no audio or no film.** The home spread, the book page and the reader must show a plain "not yet" label or leave the control out. Pinned in Tasks 4, 6 and 7.
2. **An empty shelf.** A region or filter with no titles must give a worded empty state, never a blank band or a broken carousel. Pinned in Tasks 4 and 5.
3. **Guest, member and store-app reader.** Header, tab bar and Pass page differ for each; inside the store app no purchase link may appear. Pinned in Tasks 3 and 10.
4. **Long titles at 320 px.** A long Bengali or English title must wrap inside its card and never push the page wider than the screen. Pinned in Task 14.
5. **The mini player and the tab bar together.** On a phone both sit at the bottom; the player must rest above the tab bar and both must clear the home-indicator area. Pinned in Task 8.

---

## File Structure

| Path | Responsibility |
|---|---|
| `web/design.py` (new) | `active_design()`, `resolve_template()`, `shell_template()` |
| `web/social.py` (new) | Reads `contracts/social-links.json`; returns the confirmed links |
| `web/templatetags/thread.py` (new) | `thread_rule`, `thread_progress`, `thread_knot` tags |
| `web/tt_testing.py` (new) | `TTPageCase`: renders a URL under both designs and checks parity and the security policy |
| `templates/web/base.html` | Becomes one line that extends the chosen shell |
| `templates/web/shell_bf.html` (new) | The present `base.html`, moved unchanged |
| `templates/web/tt/shell.html` (new) | Follow strip, header, navigation, footer, phone tab bar |
| `templates/web/tt/<page>.html` (new) | One per redesigned page; same name as the template it replaces |
| `templates/web/tt/includes/` (new) | `cover_card.html`, `book3.html`, `page_head.html` |
| `static/maison/tt/tt.css` (new) | Tokens, textures, shell, shared components |
| `static/maison/tt/tt.js` (new) | Menu button only (the `bf.js` behaviour for the new shell) |
| `static/maison/tt/{home,library,book,reader,play,pages}.css` (new) | Page styles |
| `static/maison/tt/thread/*.svg` (new) | Built thread and knot artwork |
| `design-review/prototypes/thread-and-tongues/build_thread.py` (new) | Builds the SVG files from `yarn.py` |
| `contracts/social-links.json` (new) | The confirmed account addresses |

---

### Task 1: The design switch

**Files:**
- Create: `web/design.py`, `web/tt_testing.py`, `templates/web/shell_bf.html`, `web/test_tt_switch.py`
- Modify: `config/settings.py` (root lane), `web/views.py` (`context`, `page`), `templates/web/base.html`

**Interfaces:**
- Produces: `web.design.active_design(request=None) -> str`: `"tt"` when `settings.MAISON_DESIGN` is `tt`, or when `request.user.is_staff` and the request carries the cookie `maison_design=tt`; otherwise `"bf"`. `web.design.resolve_template(name: str, design: str) -> str` (`"web/home.html"` → `"web/tt/home.html"` when `design` is `tt` and that file exists, otherwise `name`). `web.design.shell_template(design: str) -> str` (`"web/shell_bf.html"` or `"web/tt/shell.html"`). Context keys `design` and `shell_template` on every page.
- Produces: the staff preview. A staff account that opens any page with `?design=tt` gets the cookie `maison_design=tt` (HttpOnly, SameSite=Lax, Secure outside local, 12 hours); `?design=bf` removes it. The query is ignored for everyone else.
- Produces: `web.tt_testing.TTPageCase(TestCase)` with `setUp` seeding as `web/test_room_home.py` does (`MAISON_LOCAL_FIXTURES=True`, `LOCAL=True`, `seed_local_pilot`), `both(url, user=None) -> tuple[str, str]` (the `bf` HTML and the `tt` HTML), `assert_parity(url, user=None, dropped=())` and `assert_policy_clean(html)`.

- [ ] **Step 1: Write the failing tests** in `web/test_tt_switch.py`

```python
class DesignSwitchTests(TestCase):
    def test_default_design_is_bf_and_serves_todays_shell(self):
        self.assertEqual(active_design(), "bf")
        self.assertIn('class="bf-head"', self.client.get("/en/pass/").content.decode())

    def test_tt_falls_back_to_the_bf_page_when_no_tt_template_exists(self):
        self.assertEqual(resolve_template("web/does_not_exist.html", "tt"), "web/does_not_exist.html")

    def test_tt_page_template_is_chosen_when_present(self):
        with self.settings(TEMPLATES=with_extra_dir(fixture_dir_holding("web/tt/pass.html"))):
            self.assertEqual(resolve_template("web/pass.html", "tt"), "web/tt/pass.html")
            self.assertEqual(resolve_template("web/pass.html", "bf"), "web/pass.html")

    def test_staff_preview_cookie_switches_only_a_staff_account(self):
        # staff + ?design=tt -> Set-Cookie maison_design=tt and the tt shell on the next request;
        # a member or a guest sending the same cookie or query still gets class="bf-head"; ?design=bf clears it

    def test_unknown_design_stops_startup(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_design("blue")

    def test_bf_shell_is_byte_identical_to_the_old_base(self):
        self.assertEqual(sha256(Path("templates/web/shell_bf.html").read_bytes()).hexdigest(), OLD_BASE_SHA256)
```

`OLD_BASE_SHA256` is the hash of `templates/web/base.html` at the commit before this task; record it in the test.

- [ ] **Step 2: Run** `python manage.py test web.test_tt_switch` and confirm it fails on the missing module.
- [ ] **Step 3: Implement.** `MAISON_DESIGN = os.getenv("MAISON_DESIGN", "bf")` in `config/settings.py`, rejected at start-up unless `bf` or `tt`. Move `base.html` to `shell_bf.html` with `git mv`; the new `base.html` is `{% extends shell_template|default:'web/shell_bf.html' %}`. `context()` adds `design` and `shell_template`; `page()` passes its template name through `resolve_template` and sets or clears the preview cookie. `assert_parity` compares, for the two renders of one URL: the set of `id` values, the set of `data-*` attribute names on `<body>` and inside `<main>`, each form as (method, action, sorted field names), script file names with the content hash removed, and `href` values inside `<main>`; everything in the `bf` set must be in the `tt` set unless listed in `dropped`. `assert_policy_clean` fails on `style="` or `<style`.
- [ ] **Step 4: Run** `python manage.py test web` and confirm the whole suite passes (the move must change nothing under `bf`).
- [ ] **Step 5: Commit.**

### Task 2: Thread artwork, tokens and thread tags

**Files:**
- Create: `design-review/prototypes/thread-and-tongues/build_thread.py`, `static/maison/tt/thread/{rule,rule-knot,hero-line,seam-knot,strand,knot}.svg`, `static/maison/tt/tt.css`, `web/templatetags/thread.py`, `web/test_tt_thread.py`

**Interfaces:**
- Consumes: `yarn.thread`, `yarn.wave_knot`, `yarn.knot_points` from `design-review/prototypes/thread-and-tongues/yarn.py`.
- Produces: `{% thread_rule knot="none|left|centre|right" %}` → `<span class="tt-rule tt-rule--centre" aria-hidden="true"><img …></span>`; `{% thread_progress done total label %}` → `<span class="tt-progress tt-p-45" role="img" aria-label="{label}">…</span>` with the fraction rounded to the nearest 5; `{% thread_knot %}` → the knot image, decorative.
- Produces in `tt.css`: the tokens above; `.tt-wrap` (1240 px, 32/20 px gutters), `.tt-laid`, `.tt-linen`, `.tt-foil`, `.tt-eyebrow`, `.tt-h1` (72/40 px), `.tt-h2` (44/30 px), `.tt-h3` (28/24 px), `.tt-btn` with `--primary`, `--gold`, `--ghost`, `--block`, `.tt-chip` with `.is-on`, `.tt-seg`, `.tt-card`, `.tt-tag`, `.tt-field`, `.tt-book3`, `.tt-rule`, `.tt-progress`, `.tt-p-0` to `.tt-p-100` in steps of 5, `.tt-vthread`.

SVG sizes: `rule.svg` and `rule-knot.svg` 2400×58 (knot radius 15, strand width 5.5); `hero-line.svg` 2400×240 with the sag `y = 104 + 62·cos((x − 1200)/1200 · π/2)` and strand width 6.5; `seam-knot.svg` 2400×160 (radius 36, width 9.5); `strand.svg` 1200×16 straight; `knot.svg` 64×64. Presentation attributes only: no `style` attribute, no script, no external reference.

- [ ] **Step 1: Write the failing tests**

```python
class ThreadFilesTests(SimpleTestCase):
    def test_each_thread_file_is_small_safe_svg(self):
        for name in ("rule", "rule-knot", "hero-line", "seam-knot", "strand", "knot"):
            text = (THREAD / f"{name}.svg").read_text()
            self.assertLessEqual(len(text.encode()), 12_000)
            for banned in ("style=", "<script", "href=\"http", "<foreignObject"):
                self.assertNotIn(banned, text)

    def test_build_is_repeatable(self):
        self.assertEqual(build_all(), {p.name: p.read_text() for p in THREAD.glob("*.svg")})

class ThreadTagTests(SimpleTestCase):
    def test_progress_rounds_to_the_nearest_five_and_carries_its_label(self):
        html = render("{% load thread %}{% thread_progress 12 28 'Minute 12 of 28' %}")
        self.assertIn('class="tt-progress tt-p-45"', html)
        self.assertIn('role="img" aria-label="Minute 12 of 28"', html)

    def test_progress_clamps_and_survives_a_zero_total(self):
        self.assertIn("tt-p-100", render("{% load thread %}{% thread_progress 40 28 'x' %}"))
        self.assertIn("tt-p-0", render("{% load thread %}{% thread_progress 3 0 'x' %}"))

    def test_rule_is_decorative_and_has_no_inline_style(self):
        html = render("{% load thread %}{% thread_rule knot='centre' %}")
        self.assertIn('aria-hidden="true"', html); self.assertNotIn("style=", html)

class TokenTests(SimpleTestCase):
    def test_stylesheet_fits_its_budget_and_uses_only_the_palette(self):
        css = (STATIC / "tt/tt.css").read_text()
        self.assertLessEqual(len(css.encode()), 24_000)
        self.assertLessEqual(set(re.findall(r"#[0-9A-Fa-f]{6}\b", css.upper())), PALETTE)

    def test_every_five_percent_step_exists(self):
        for step in range(0, 101, 5): self.assertIn(f".tt-p-{step}{{", css)
```

`PALETTE` is the Global Constraints colour list plus `#FFFDF7` (card paper) and `#1B050A` (button shadow), both taken from the boards.

- [ ] **Step 2: Run** `python manage.py test web.test_tt_thread`; expect failure on missing files.
- [ ] **Step 3: Implement** `build_thread.py` with `build_all() -> dict[str, str]` and a `__main__` that writes the files; then `tt.css` and the tags. The progress line is the `strand.svg` background clipped to `var(--p)`, the knot placed at `var(--p)`, and a 2 px dotted `#7A5A1E` line for the rest (`#E9D29A` on linen).
- [ ] **Step 4: Run** the test module; expect pass.
- [ ] **Step 5: Commit.**

### Task 3: The shell: follow strip, header, footer, phone tab bar

**Files:**
- Create: `contracts/social-links.json` (root lane), `web/social.py`, `templates/web/tt/shell.html`, `static/maison/tt/tt.js`, `web/test_tt_shell.py`
- Modify: `web/views.py` (`context` adds `social_links`), `web/i18n.py` (new keys), `static/maison/tt/tt.css`

**Interfaces:**
- Consumes: `shell_template(design)`, `TTPageCase`, the thread tags.
- Produces: `web.social.social_links() -> list[dict]` with keys `key`, `name`, `url`, `action` (`"Subscribe"` for YouTube, `"Follow"` otherwise), in the order youtube, instagram, facebook, x, linkedin, threads. An entry is returned only when its URL starts with `https://` and its host is that network's own. Context key `social_links`.
- Produces: `tt/shell.html` with the same blocks as `shell_bf.html` (`title`, `description`, `early_theme`, `bootstrap`, `scripts`, `body_class`, `header_class`, `header_tools`, `header_after`, `main_class`, `content`), the same `<body>` data attributes, the icon sprite, the skip link, `#connection-status`, `#main`, `[data-install-app]`, `[data-install-ios]`, and the `focused`, `site_header` and `site_footer` behaviour. It loads `typography.css`, `app.css`, `room.css`, `bf.css`, then `tt.css`, so pages not yet redesigned keep their body styles.
- Produces: `contracts/social-links.json` = `{"schema": "social-links/v1", "confirmed": {"by", "date", "source", "commit", "words"}, "links": {"youtube", "instagram", "facebook", "x", "linkedin", "threads"}}`. Filled on 22 December 2026 with the six addresses the owner confirmed (decision 2). No address is shown without a complete confirmation.

Shell content: follow strip (sticky, `#3A0C18`; desktop shows "Good books. Wider horizons." and "Follow us"; with no confirmed link the strip shows the line only on desktop and is left out on a phone). Header on laid paper: logo; `Install the app` (hidden until `client/install.ts` reveals it); guests see `Sign in` and `Start reading free`, members see `Vault` and the account link; navigation Library, Read, Listen, Watch, Learn, Earnalism Pass with the present URLs and `aria-current` rules, and no Pass link when `request.in_app`. Below 900 px the navigation is behind the menu button. Footer: logo, `open_countries` sentence where the page has it, columns Library / Help / Follow, then the copyright bar "© {year} Earnalism · operated by Reo Enterprise. Public-domain works and licensed editions keep their own terms." and "A Reo Enterprise venture." Phone tab bar (below 900 px, not on focused pages): Library → `web:explore`, Listen → `web:explore` with `?format=audio`, Learn → `web:learn`, Vault → `web:vault`, You → `web:settings`; a guest's Vault and You go to `web:sign-in` with `return_to`; the current section carries `aria-current="page"`. `<main>` gets bottom padding of the bar height plus `env(safe-area-inset-bottom)`.

- [ ] **Step 1: Write the failing tests**

```python
class SocialLinkTests(SimpleTestCase):
    def test_only_confirmed_https_links_on_their_own_host_are_returned(self):
        links = social_links({"youtube": "https://www.youtube.com/@x", "instagram": "", "facebook": "http://facebook.com/x",
                              "x": "https://evil.example/x", "linkedin": "https://www.linkedin.com/company/x/", "threads": "javascript:alert(1)"})
        self.assertEqual([l["key"] for l in links], ["youtube", "linkedin"])
        self.assertEqual(links[0]["action"], "Subscribe")

@override_settings(MAISON_DESIGN="tt")
class ShellTests(TTPageCase):
    def test_shell_keeps_every_hook_of_the_bf_shell(self):
        self.assert_parity("/en/pass/")          # a page with no tt template yet: only the shell differs

    def test_no_inline_styles(self):
        self.assert_policy_clean(self.client.get("/en/pass/").content.decode())

    def test_guest_sees_sign_in_and_start_and_member_sees_vault(self): ...
        # guest: href to /en/sign-in/ and /en/sign-up/ in <header>; member: /en/vault/ and /en/settings/, no sign-up link

    def test_store_app_reader_gets_no_pass_link_in_header_or_tab_bar(self): ...
        # request whose user agent contains "EarnalismApp/": "/en/pass/" absent from <header> and from nav[aria-label="Sections"]

    def test_tab_bar_marks_the_current_section_and_is_absent_on_focused_pages(self): ...
        # /en/learn/: the Learn tab has aria-current="page"; a reader URL: no nav[aria-label="Sections"]

    def test_strip_without_confirmed_links_has_no_empty_anchor(self): ...
        # with the shipped empty contract: no <a href=""> and no nav[aria-label="Follow Earnalism"]

    def test_external_links_open_safely(self): ...
        # each social anchor: target="_blank" rel="noopener", aria-label "Earnalism on <name>"

    def test_copyright_bar_names_the_operator_and_the_current_year(self): ...
```

- [ ] **Step 2: Run** `python manage.py test web.test_tt_shell`; expect failure.
- [ ] **Step 3: Implement** the contract, `web/social.py`, the shell and `tt.js` (the menu behaviour of `static/maison/bf/bf.js` for `.tt-menu-btn` and `#tt-nav`, switching at 900 px).
- [ ] **Step 4: Run** `python manage.py test web` and `npm run check`; expect pass.
- [ ] **Step 5: Commit.**

### Task 4: Home page

**Files:**
- Create: `templates/web/tt/home.html`, `static/maison/tt/home.css`, `static/maison/tt/home.js`, `static/maison/fonts/hind-siliguri-bengali-600-normal.woff2`, `static/maison/fonts/bodoni-moda-latin-600-italic.woff2` and their OFL licence files, `templates/web/tt/includes/{cover_card,book3}.html`, `web/test_tt_home.py`
- Modify: `library/services.py` (media lane), `web/views.py` (`home`), `web/i18n.py`, `static/maison/fonts/font-manifest.json`, `static/maison/asset-manifest.json`

**Interfaces:**
- Produces: `library.services.translation_pair(cards: list[dict], territory: str) -> tuple[dict, dict] | None`: the first card in `cards` that is an original whose live translation is available in `territory`, with that translation as a catalogue card (`catalog_cards_for`). `home` adds `pair` (that tuple or `None`) and `home_features` to the context.
- Produces: `home_features`: eight dicts `{key, icon, name, tag}` in the order read, listen, languages, learn, watch, vault, devices, free. `tag` rules: `listen` is "Free now" when `free_access_available`, else "Earnalism Pass"; `watch` is "Coming soon" unless `FEATURES["video"]`; `vault` and `devices` are "Free account"; `free` is "No card".

Sections, in order, each matching `boards/phone-home.html` and `home-desktop.source.txt`: hero; two-language spread; knot line; "Everything on the thread"; "Turn through the shelf" (`cards[:8]`; the existing member block `bfh-member` hooks stay so `client/home.tsx` still fills "Your reading"); the learning-series shelf from `learn_cards` with its "arriving soon" state (decision 3); install section; "Follow the thread." (left out when `social_links` is empty); closing invitation. Fonts: fetch `@fontsource/hind-siliguri` and `@fontsource-variable/bodoni-moda` from the npm registry the way `font-manifest.json` records, keep only the two files named above, and add them with version, size and SHA-256 to both manifests.

Feature text: the eight names and sentences are those in the script section of `home-desktop.source.txt`, added to `web/i18n.py` as `tt_feature_<key>_name` and `tt_feature_<key>_body`. Before the commit, check each sentence against the product and strike any claim that is not true today; list what was struck in the pull request.

Script and motion: without script, the eight features and the shelf are sideways scroll-snap rows in which every card is readable and every cover is a link. `home.js` (plain script, at most 4 KB, no dependency) adds, from 900 px up, the two pages of four features with previous/next buttons and the eight knots as page buttons (`aria-pressed`), and the shelf coverflow: previous/next, a click on a side cover centres it, and the detail panel (`aria-live="polite"`) shows that story's title, author, length and summary from `data-*` attributes on the cover. Cover positions are set with a `data-off` attribute from `-3` to `3` and CSS rules for each value, never with inline styles. Motion is CSS only: hero tags sway (6 s, 1.2° either way), books turn 6° on hover, sections rise 16 px once through `animation-timeline: view()` inside `@supports`; all of it is off under reduced motion.

Without a pair the spread shows `featured` alone on paper and, on the linen half, the heading "More stories are being translated." with a link to the library. Without any card the spread and shelf are replaced by the present "arriving soon" wording.

- [ ] **Step 1: Write the failing tests**

```python
class TranslationPairTests(TestCase):
    def test_pair_is_an_original_and_its_available_translation(self): ...
    def test_no_pair_when_the_translation_is_not_available_in_the_territory(self): ...
    def test_no_pair_for_an_empty_shelf(self): self.assertIsNone(translation_pair([], "IN"))

@override_settings(MAISON_DESIGN="tt")
class HomeTests(TTPageCase):
    def test_hero_has_one_h1_with_the_bengali_line_marked_as_bengali(self):
        page = self.client.get("/en/").content.decode()
        self.assertEqual(page.count("<h1"), 1)
        self.assertRegex(page, r'<[^>]+lang="bn"[^>]*>এক গল্প, দুই ভাষা।')
        for tag in ("One story,", "two tongues,", "one thread."): self.assertIn(tag, page)

    def test_sections_appear_in_the_approved_order(self):
        # ids: tt-hero, tt-spread, tt-features, tt-shelf, tt-learn, tt-install, tt-follow, tt-open
    def test_eight_features_with_true_labels(self): ...
        # FEATURES video off -> "Coming soon"; FREE_ACCESS_ENABLED on in an open territory -> listen tag "Free now"
    def test_spread_without_a_pair_offers_the_library_and_no_dead_button(self): ...
    def test_empty_shelf_says_arriving_soon(self): ...
    def test_follow_section_is_absent_without_confirmed_links(self): ...
    def test_install_hooks_are_present_once_each(self): ...     # [data-install-app], [data-install-ios]
    def test_page_is_complete_without_script(self): ...
        # all eight feature names and sentences and every shelf cover link are in the HTML; previous/next buttons carry `hidden`
    def test_coverflow_uses_data_off_rules_and_no_inline_style(self): ...
        # home.css has a rule for each data-off value -3..3; home.js contains no ".style." and no "setAttribute('style'"
    def test_hero_fonts_are_declared_only_in_the_home_stylesheet(self): ...
    def test_parity_and_policy(self):
        self.assert_parity("/en/", dropped=DROPPED_HOME); self.assert_policy_clean(self.both("/en/")[1])
```

`DROPPED_HOME` lists the ids of the two replaced sections (`h-essay`, `h-steps`) with the design record as the reason.

- [ ] **Step 2: Run** `python manage.py test web.test_tt_home`; expect failure.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `python manage.py test web library` and `npm run check`; expect pass.
- [ ] **Step 5: Look** at `/en/` at 1440 px and 390 px beside the boards (`MAISON_DESIGN=tt python manage.py runserver 127.0.0.1:8000`), with reduced motion on and with scripts off. Record the screenshots in the pull request.
- [ ] **Step 6: Commit.**

### Tasks 5 to 13: one page family each

Each task has the same five steps: write the failing test module; run it and see it fail; build the templates and styles from the named boards; run `python manage.py test web` and `npm run check`; look at 1440 px and 390 px beside the boards, then commit. Each test module is a `TTPageCase` under `@override_settings(MAISON_DESIGN="tt")` and always includes `assert_parity` and `assert_policy_clean` for every URL in the family, for a guest and for a member, plus the tests listed. Interfaces: each task consumes the shell, the thread tags, `cover_card.html` and `book3.html`, and produces only its own templates.

| Task | Templates to create under `templates/web/tt/` | Stylesheet | Boards | Test module and its own tests |
|---|---|---|---|---|
| 5 Library and series | `search.html`, `collection.html`, `list.html`, `series.html` | `tt/library.css` | `library`, `series` | `web/test_tt_library.py`: grid is a list of `cover_card` with real minutes and marks; filters keep their query names; "Pick up your thread" card only for a member with a saved place; an empty result shows the present empty-state text; a series row shows finished / current / unread from real progress and one action per row |
| 6 Book page | `title.html` | `tt/book.css` | `book` | `web/test_tt_book.py`: read / listen / watch each render as a link only when that format exists for the title, otherwise as text; "The other tongue" appears only with an available translation and carries the "AI translation" label; "Your knot" band only for a member with a saved place; edition facts come from the edition |
| 7 Reader | `reader.html` | `tt/reader.css` | `reader` | `web/test_tt_reader.py`: language switch has "Side by side" only when `web/test_parallel_reader.py`'s conditions hold; `data-parallel`, `data-parallel-row`, `data-parallel-head` and the `parallel-*` classes are unchanged; below 900 px each row stacks original then translation; the thread and knot are decorative (`aria-hidden`); `room.css` stays the source of reader widths |
| 8 Listening | `play.html` | `tt/play.css` | `listen` | `web/test_tt_play.py`: every control `client/story.tsx` and `client/player-ui.tsx` look up is present; the AI-narration sentence is shown; the mini player sits above the tab bar (`bottom` is the bar height plus the safe-area inset) and keeps a 44 px target |
| 9 Learn | `learn.html`, `track.html`, `lesson.html` | `tt/pages.css` | `learn` | `web/test_tt_learn.py`: a track card shows title, language, lesson count and "Free" only; progress line only for a member with progress; the quiz form posts to the same action with the same fields; the interview band appears only when the interview route is offered today |
| 10 Earnalism Pass | `pass.html` and the `market_offer`, `founding_offer` includes | `tt/pages.css` | `pass` | `web/test_tt_pass.py`: every state `web/test_pass_page.py`, `test_pass_markets.py` and `test_free_pass.py` cover renders with the same wording and the same actions; no price, reference value or notice text differs from the `bf` page; no purchase link when `request.in_app` |
| 11 Sign in | `auth.html` | `tt/pages.css` | `signin` | `web/test_tt_auth.py`: for each `auth_mode` the form, its fields, hidden inputs and error text are unchanged; the adults-only sentence is present; Google sign-in appears only when enabled and never in the store app |
| 12 Vault and settings | `vault.html`, `downloads.html`, `settings.html` | `tt/pages.css` | `vault`, `settings` | `web/test_tt_account.py`: mount points and bootstrap data for `client/account.tsx` and `client/downloads.tsx` are unchanged; settings shows only the options the page offers today; the legal links block under settings is kept |
| 13 Help and system pages | `privacy.html`, `terms.html`, `contact.html`, `status.html`, `offline.html`; restyle `region_unavailable.html` in place through a linked stylesheet | `tt/pages.css` | `help`, `states` | `web/test_tt_help.py`: policy text is byte-identical to the `bf` page's text content; the "on this page" list matches the headings actually rendered; each error key shows its present title and text with one action; the offline page still works from the service worker's cache |

Review Focus pins inside these tasks:

- Task 5, empty shelf: `test_filter_with_no_titles_shows_the_worded_empty_state` requests `/en/explore/?format=video` with no films and asserts the present empty-state text and no carousel markup.
- Task 6, missing formats: `test_title_without_audio_or_film_has_no_listen_or_watch_link` asserts no `href` to the play route and the "not yet" label for each.
- Task 7, no translation: `test_title_without_translation_has_no_language_switch`.
- Task 8, player and tab bar: `test_mini_player_clears_the_tab_bar_and_safe_area` reads `tt/play.css` for the `bottom` rule and the 44 px minimum, as `web/test_audit_polish.py` does for the present player.
- Task 10, three readers: `test_guest_member_and_store_app_reader_each_get_their_own_actions`.

### Task 14: Whole-site checks and records

**Files:**
- Create: `web/test_tt_rerun.py`, `web/test_tt_site.py`, `e2e/local/tt-pages.spec.mjs`
- Modify: `web/views.py` (`offline_shell` precache names), `DESIGN.md` and `docs/IMPLEMENTATION_STATUS.md` (root lane)

**Interfaces:**
- Consumes: every earlier task.

- [ ] **Step 1: Write the failing tests**

```python
# web/test_tt_rerun.py: the design-independent suites must also pass under the new design.
RERUN = [test_site_quality, test_english_interface, test_unified_language, test_no_child_data, test_parallel_reader,
         test_free_pass, test_pass_markets, test_territory_notices, test_magic_signin, test_funnel_pages, test_legal]
# For each TestCase in each module, define a subclass wrapped in override_settings(MAISON_DESIGN="tt").
# A test that pins a bf-only class name is excluded by name in BF_ONLY with its reason; the original still runs under bf.

@override_settings(MAISON_DESIGN="tt")
class WholeSiteTests(TTPageCase):
    def test_every_public_page_is_policy_clean_and_has_one_h1(self): ...     # each named route in web/urls.py that renders a page
    def test_every_bengali_run_sits_inside_lang_bn(self): ...
    def test_long_titles_do_not_widen_the_page(self): ...
        # a fixture title of 120 Bengali characters and one of 120 Latin characters; every card class that holds a title
        # has overflow-wrap:anywhere and min-width:0 in its stylesheet
    def test_stylesheets_fit_their_budgets_and_the_palette(self): ...
    def test_motion_stops_for_reduced_motion(self): ...
        # each tt stylesheet that has an animation or transition also has a prefers-reduced-motion block naming it
    def test_offline_shell_precaches_the_tt_shell_files_when_tt_is_active(self): ...
        # tt/tt.css, tt/tt.js and the thread files join the list only when settings.MAISON_DESIGN is tt (not for a staff preview)
```

`e2e/local/tt-pages.spec.mjs` (Playwright, against a local server with `MAISON_DESIGN=tt`): for each of the thirteen pages at 1440 px and 390 px, no horizontal scrolling (`scrollWidth <= clientWidth`), no console error, no blocked-by-policy report, zero axe violations at WCAG 2.2 AA, and a full-page screenshot saved for the owner's review. Also at 320 px: no horizontal scrolling.

- [ ] **Step 2: Run** `python manage.py test web.test_tt_rerun web.test_tt_site`; expect failures; fix the pages, not the tests.
- [ ] **Step 3: Run** the Playwright file with `--trace off`; fix what it finds.
- [ ] **Step 4: Record.** Amend `DESIGN.md` with the "What the owner's decisions add or change" table from the design record; add the release note to `docs/IMPLEMENTATION_STATUS.md`.
- [ ] **Step 5: Run** the full suite, `npm run check` and `npm run build`; expect pass. Commit.

### Task 15: Owner's review and the switch (root, on the owner's word)

No code. There is no staging service today, so the review uses the staff preview from Task 1; nothing new is provisioned.

- [ ] **Step 1:** After each page task is deployed (production still serves `bf` to everyone), root opens the page with the staff preview on a phone and a laptop and sends the owner the Task 14 screenshots.
- [ ] **Step 2 (owner):** The owner signs in with a staff account, opens `/en/?design=tt`, reviews every page on their own phone and laptop. The six account addresses were confirmed on 22 December 2026 and are recorded in `contracts/social-links.json`.
- [ ] **Step 3 (owner's go-ahead):** Root sets `MAISON_DESIGN=tt` on production and runs `e2e/production`. To go back, set `MAISON_DESIGN=bf`; nothing else changes.
- [ ] **Step 4:** After two weeks without a rollback, write a separate clean-up plan to remove the `bf` templates and styles and move their tests.

---

## Order and size

Tasks 1, 2, 3 in order. Task 4 next. Tasks 5 to 13 are independent of each other once Task 3 is in, and can be built in parallel by page family; each merges on its own because production stays on `bf`. Task 14 after all of them. Task 15 last.

Work on a new branch from `main` after pull request 140 merges, one pull request per task.

## What this plan does not cover

- The pages listed as "Not designed" in the design record. They get the new shell only.
- Install: this plan builds the header button and the home section from Task 4 of `2026-12-22-install-from-browser.md`. That plan keeps the first-visit phone sheet, the iPhone instructions, install counting and the real-device check.
- Removing the `bf` layer: a later plan (Task 15, step 4).
- Any store listing, any new service and any spending.

## Limits

- The inner pages and phone layouts were approved as built on 22 December 2026; a later change to one is a new change, not part of this plan.
- The six social addresses were confirmed on 22 December 2026 and are filled in; the follow strip and the follow section show them under `tt` only.
- The boards were checked by eye in a desktop browser at 1440 px and 390 px. Nothing has been tried on a real phone.
- The two hero fonts' package versions and file sizes are read from the registry in Task 4; if a file exceeds the 70 KB budget it is subset to the characters the hero uses.
