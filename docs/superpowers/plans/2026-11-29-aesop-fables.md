# Aesop's Fables (কথামালা and Townsend) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish four new titles for Read and Listen, and make about ten short fable films for owner review. The titles are **কথামালা, প্রথম খণ্ড** (21 fables from the 1877 25th edition) and **Three Hundred Æsop's Fables, Volumes I–III** (all 313 Townsend fables, with Harrison Weir's engravings beside their fables). Every step goes through the normal Monday-page flow.

**Architecture:** `intake_wikisource` gains named book profiles, so the old code path is byte-identical. It also gains site-derived language, a heading-split multi-unit converter with per-unit level-4 eligibility and a held-units record, and figure blocks. The library gets a `figure` paragraph kind and a `figure` asset, served through a same-origin 307 to a 30-second private URL. `eav` gets English voices and expressive tables (new files, Bengali bytes unchanged), `plan --per-unit`, multi-film jobs (`--films`) and a `produce` list, so audio can ship for all fables while films are made for some.

**Tech Stack:** Python 3.13, Django 5.2, PostgreSQL 18 (local on 55433 for tests), Pillow (already a dependency, `library/cover_renditions.py`), standard-library `eav` skill, Indic Parler-TTS / FLUX.1-schnell / ACE-Step on Modal (December allowance).

**Spec:** `docs/superpowers/specs/2026-11-29-aesop-fables-design.md` (owner decisions A1–A9; Claude's calls C1–C14; open questions O1–O5).

## Global Constraints

- Owner decisions (28 Nov 2026): the 1877 25th-edition কথামালা scan and Townsend's Routledge printing only. Bengali Volume 1 = fables 1–16 and 40–44; the other 47 are held. English I = 1–105, II = 106–210, III = 211–313. Weir engravings are in the English volumes. There are four Claude-designed covers. The English and Bengali books are separate originals. Listen covers all four books. There are about 10 films, paid from December Modal. Narration and film scores must each be at least 80 before owner review.
- Slugs: `kathamala-1`, `aesop-townsend-1`, `aesop-townsend-2`, `aesop-townsend-3`. Unit keys are `fable-NNN` (the book-wide number, zero-padded). Unit title = `"<number>. <printed title>"`, with Bengali digits for Bengali. The first block of each unit is a `heading` with the printed title.
- The printed text is kept exactly. Only a scan-verified `source_correction` approved on the Monday page may change a transcription. #208's title follows the printed heading, "The Weasel and the Mice", because the doubled "the" exists only in the Wikisource contents.
- Regression: every earlier Wikisource packet must rebuild byte for byte through the no-profile path (`operations/test_wikisource_regression.py`). No existing converter rule changes behaviour without a profile.
- Rights: the 9 active territories `IN US GB BR SG MY ID PH TH`, from `contracts/publication-policy.json`. Clearance drafts stay `DRAFT_PENDING_OWNER_APPROVAL`, and nothing is approved by Claude. Text: `reader` with `read`/`preview`. Audio needs its own audiovisual clearance record. Video is not attached to Maison (Stream stays held).
- Figures: private R2 only, keys `revisions/{revision}/figures/{asset_id}.png`. They are delivered only through `GET /api/v1/content/figures/{anchor_id}` → `307` to a presigned URL of at most 30 s, with `Cache-Control: private, no-store` and `Referrer-Policy: no-referrer`. DTOs never contain a storage key or presigned URL. Offline packages carry the caption only.
- Spending: there is no new spending. Modal: $30 per UTC month, $6 per title for life (`eav/budget.py:31-33`). November is used up ($29.60). Every GPU task runs in December, after the owner's answer to O1. The CLI forecast and reservation are the only authority, and a job over a cap is not built. Covers use the owner's existing ElevenLabs Creator plan (as on 25 Nov) and Cloudinary.
- No real network in tests. Network fetches happen only in Task 0 (root, attended, bn/en.wikisource with UA `maison-intake/1.0` and 1.5 s pacing, honouring `Retry-After`) and in Task 7 (Wikimedia image files). Their outputs are committed fixtures, and every command reads saved files.
- Lane ownership (AGENTS.md): Root = `operations/`, `contracts/`, `docs/`, `skills/` and the `.agents/skills/` mirror, `production/audiovisual/`, packets written under `library/intake/` by root commands, and all commits. Media/commerce = `library/` code and migrations. Frontend = `templates/`, `static/`, `client/`, `web/`. Backend = `reader/`, `core/` (not touched). `billing/`, `accounts/` and `config/` are not touched. Interface changes are sent to the owning lane before editing.
- Shared files: `contracts/openapi.yaml` is shared with payments and protection. `library/services.py`, `library/views.py`, `library/urls.py`, `Asset.KINDS` and library migrations are shared with protection A1–A3 and B4. `static/maison/app.css` and the reader templates are shared with protection B3/C2. Root sequences merges. This plan's library migration is `0012_figure_blocks.py` after protection's `0011_audio_hls_manifest.py`; if that has not landed, it is renumbered 0011.
- Test commands:
  - `$TEST <labels>` = `MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_aesop_<task> DATABASE_URL='postgres://maison@127.0.0.1:55433/maison?sslmode=disable' .venv/bin/python manage.py test <labels> --noinput` (a distinct `MAISON_TEST_DB_NAME` per concurrent run).
  - `$EAV <modules>` = `(cd skills/earnalism-audiovisual/software && python3 -m unittest <modules>)`. The full eav suite is `python3 -m unittest discover -s skills/earnalism-audiovisual/software/tests -t skills/earnalism-audiovisual/software`.
- Commit messages end with the session attribution lines from the system reminder. Root commits; lanes never commit or push.

## Review Focus

1. **Byte identity of earlier packets.** Any change to `_page_text`, `pages_to_paragraphs` or `build_packet` must leave the no-profile path identical. Test: `test_every_earlier_packet_rebuilds_byte_for_byte` (Task 1).
2. **A held fable's text never leaks into a packet.** Text from level-3 pages must not appear in `source.json`, its sha256 or the clearance, even on a page shared with an eligible fable. Test: `test_shared_boundary_page_keeps_only_the_eligible_fable` (Task 2).
3. **Heading order.** A missing, extra or misspelled heading must stop the build. It must never silently merge two fables. Tests: `test_extra_heading_is_unit_order_mismatch`, `test_title_toc_mismatch_needs_an_override` (Tasks 2–3).
4. **Figure delivery.** Anonymous access outside the preview, another territory, a draft revision or a non-figure anchor gets 404, never a 307. Every presign lasts at most 30 s. Test: `test_figure_route_refuses_outside_rights` (Task 5).
5. **Bengali jobs unchanged.** `voices.json`/`expressive.json` bytes, Bengali job identities and every existing eav test must be unchanged. Test: `test_bengali_tables_and_job_identity_unchanged` (Task 11).
6. **The audio gate.** `bundle-audio` with `produce_films` set still refuses a missing narration or score in any unit, and still refuses a produced film that is not assembled or scores below 80. Test: `test_bundle_audio_produce_list_gates` (Task 12).

---

### Task 0: Commit pinned Wikisource fixtures (Root, attended network)

**Files:**
- Create: `operations/fixtures/wikisource/README.md` (what each file is, how it was fetched, the date)
- Create: `operations/fixtures/wikisource/<slug>-api-pages.json` for every earlier packet whose clearance record has `books[*].scan_pages` (found by script; expected: kshudhita-pashan, bicharak, didi, megh-o-roudra and the other Bengali pipeline packets)
- Create: `operations/fixtures/wikisource/kathamala-1877-api-pages.json` (scan pages 1–91, `prop=revisions|proofread`)
- Create: `operations/fixtures/wikisource/townsend-routledge-api-pages.json` (pages 1–204)
- Create: `operations/fixtures/wikisource/townsend-routledge-work.json` (`action=parse&page=Three Hundred Æsop's Fables&prop=wikitext`, for the 313-entry contents)
- Create: `operations/fixtures/wikisource/kathamala-1877-index.json` (the Index page wikitext)

**Interfaces:**
- Each `*-api-pages.json` has exactly the shape `api_pages()` reads (`operations/management/commands/intake_wikisource.py:23-34`): `query.pages[].{title, revisions[0].{revid,timestamp,slots.main.content}, proofread.quality}`. Earlier packets are fetched by `revids=` from their clearance `scan_pages`, so the bytes match what was converted. Each file's `proofread.quality` is overwritten from the clearance's recorded `quality` for that page, because the API returns current quality and not quality at that revision. The README records this.

- [ ] **Step 1:** Write the fetch helper in the scratchpad (not committed): sequential, 1.5 s pacing, `Retry-After` honoured, UA `maison-intake/1.0`, `formatversion=2`, at most 20 titles or revids per call.
- [ ] **Step 2:** Run it for every packet listed above. Verify each earlier packet's fixture with `python3 -c` by checking that each page's revid equals the clearance's `scan_pages[].revision`.
- [ ] **Step 3:** Check the Aesop fixtures against the evidence pack: 1877 is 36 pages at level 4 and 55 at level 3; Townsend is 192 at level 4 and 12 at level 0; the work-page contents have 313 entries.
- [ ] **Step 4: Commit** `git add operations/fixtures/wikisource && git commit -m "Intake fixtures: pinned Wikisource responses for earlier packets, কথামালা 1877 and Townsend"`

### Task 1: Site language and the all-packets regression gate (Root)

**Files:**
- Modify: `operations/intake/wikisource.py` (`SITES`, `site_language`, the `language` parameter of `build_packet`)
- Modify: `operations/management/commands/intake_wikisource.py` (language from `--source-ref`)
- Create: `operations/test_wikisource_regression.py`
- Modify: `operations/test_intake_wikisource.py` (the ক্ষুধিত পাষাণ test reads the committed fixture; skip only if absent)

**Interfaces:**
- `SITES = {'bn.wikisource.org': ('bn', 'Bengali Wikisource'), 'en.wikisource.org': ('en', 'English Wikisource')}`
- `site_language(source_ref: str) -> tuple[str, str]`: `(language, site_label)` from the URL host; any other host raises `IntakeError('SITE_UNSUPPORTED', host)`.
- `build_packet(..., language=None)`: with `None` the language comes from `site_language(source_ref)`. `source.language`, `edition.language` and the attribution `f'{title} by {creators[0]}; {site_label} transcription and its contributors.'` all use it. For `bn` the output bytes are unchanged.

- [ ] **Step 1: Write failing tests**
  - `test_wikisource_regression.py::test_every_earlier_packet_rebuilds_byte_for_byte`: for each `operations/fixtures/wikisource/<slug>-api-pages.json` of an earlier packet, call `intake_wikisource` with that packet's manifest and clearance arguments (title, source_ref, source_edition, house, description, first_published, author_died, creators, keep_hyphen_after taken from its clearance `review_notes`/the test table) into a temp root. Assert that the sha256 of `source.json` equals the manifest's `source.sha256`. For kshudhita-pashan it must instead equal `ab59291c…15ccf`, the pre-correction text.
  - `test_intake_wikisource.py::test_language_comes_from_the_site`: `site_language('https://en.wikisource.org/w/index.php?title=X&oldid=1')` gives `('en','English Wikisource')`, `bn.wikisource.org` gives `('bn','Bengali Wikisource')`, and `https://example.org/…` raises `SITE_UNSUPPORTED`.
  - `test_english_packet_language_and_attribution`: an inline English page fixture (no profile; one title page in a form the test supplies) produces `source.language == 'en'`, `manifest.edition.language == 'en'` and an attribution containing `English Wikisource transcription`.
- [ ] **Step 2: Run** `$TEST operations.test_wikisource_regression operations.test_intake_wikisource`. Expected: the new English tests FAIL. The regression test PASSES on the old code; this pins the baseline before any change.
- [ ] **Step 3: Implement.** Do not touch any rule used without a profile.
- [ ] **Step 4: Run** `$TEST operations.test_wikisource_regression operations.test_intake_wikisource operations.test_source_correction operations.test_publish_packets`. Expected: PASS.
- [ ] **Step 5: Commit** `git add operations/intake/wikisource.py operations/management/commands/intake_wikisource.py operations/test_wikisource_regression.py operations/test_intake_wikisource.py && git commit -m "Intake: language from the Wikisource site; every earlier packet rebuilt byte for byte"`

### Task 2: Multi-unit split, per-unit eligibility, held record and the কথামালা profile (Root)

**Files:**
- Create: `operations/intake/profiles.py` (profile registry: heading patterns and markup maps)
- Modify: `operations/intake/wikisource.py` (`pages_to_units`, `build_book_packet`)
- Create: `operations/intake/specs/kathamala-1877.json` (68 units from the 1877 contents)
- Modify: `operations/management/commands/intake_wikisource.py` (`--book`, `--select`, `--hold-ineligible`)
- Test: `operations/test_intake_book.py`

**Interfaces:**
- `BOOK_SPEC_SCHEMA = 'earnalism.wikisource-book-spec.v1'`. `load_book_spec(name) -> dict` reads `operations/intake/specs/<name>.json`. It validates the keys (spec §4.1), unique consecutive numbers 1..N, non-empty titles and `story_pages` [first, last].
- `profiles.PROFILES: dict[str, Profile]`, where `Profile = NamedTuple(heading: re.Pattern, header: re.Pattern | None, rewrite: Callable[[str], str], figures: bool)`. `'kathamala-1877'` is registered here and `'townsend-routledge'` in Task 3.
- `pages_to_units(pages, spec, *, select: set[int], hold_ineligible: bool, figures=None) -> tuple[list[dict], list[dict]]` returns `(units, held)`. Each unit is `{'key': 'fable-NNN', 'title': '<n>. <title>', 'kind': 'chapter', 'paragraphs': [...]}` and each held entry is `{'number', 'title', 'scan_pages', 'levels'}`. Error codes: `UNIT_ORDER_MISMATCH` (page, expected, found), `TITLE_TOC_MISMATCH`, `UNIT_HELD`, `NO_UNITS_SELECTED`, `UNKNOWN_MARKUP` (existing).
- `build_book_packet(slug, book, pages, *, select, hold_ineligible, title, source_ref, source_edition, house, description, first_published, author_died, creators, figures=None, today=None) -> {'source','manifest','clearance','held'}`. The clearance adds `books[slug].units`, `books[slug].held_units_ref` (when held is non-empty) and `review_notes`.
- `HELD_SCHEMA = 'earnalism.intake-held-units.v1'`. The command writes `library/intake/<slug>/held_units.json` with `--write` and adds it to the clearance `rights_evidence_refs`.
- The command takes `--book <name>` (mutually exclusive with the single-unit path), `--select 1-16,40-44` or `1-68`, and `--hold-ineligible`. Without `--book` it behaves as today.

- [ ] **Step 1: Write failing tests** (`operations/test_intake_book.py`, inline page fixtures modelled on 1877 scan pages 8, 17–19, 25, 29 and 57):
  - `test_kathamala_headings_and_ornament`: `{{C|→♦← }}` then `{{center|{{x-larger|'''বাঘ ও বক'''}}}}` gives unit `fable-001`, title `১. বাঘ ও বক`, first block `{'kind':'heading','text':'বাঘ ও বক'}`, and no ornament text.
  - `test_dhr_section_and_moral`: `<section begin="A" />…{{dhr}}…{{gap}}{{smaller|কাহারও উপর …}}\n{{dhr}}\n{{rule|3em}}\n{{dhr|3em}}\n<section end="A" />` gives body paragraphs plus the moral as a separate `paragraph`, and no markup remains.
  - `test_verse_moral_with_smaller_inside_poem`: the scan-25 block gives one `verse` block `'অহঙ্কার করিলেই পড়িতে হয়।\nনাহঙ্কারাৎ পরো রিপুঃ।'`.
  - `test_fable_spanning_pages_joins_with_existing_rules`: a fable split over two pages with `{{nop}}` joins as one paragraph, exactly as `pages_to_paragraphs` would.
  - `test_shared_boundary_page_keeps_only_the_eligible_fable`: page A (L3) ends fable 39 and page B (L4) holds the end of 39 then the heading of 40. Selecting 39–40 with `hold_ineligible` gives units = [40] and held = [39 with levels [3,4]]. No word of fable 39 appears in `source_bytes(source)`.
  - `test_held_selected_unit_fails_without_hold_flag`: selecting 39 without `--hold-ineligible` raises `UNIT_HELD`.
  - `test_extra_heading_is_unit_order_mismatch`: an unexpected `{{C|{{x-larger|'''X'''}}}}` raises `UNIT_ORDER_MISMATCH` naming the page.
  - `test_ffank_is_a_gap`: `{{ফাঁক}}` gives a block break.
  - `test_profile_rules_do_not_touch_the_no_profile_path`: `pages_to_paragraphs` on the `{{C|→♦← }}` fixture still raises `TITLE_LINE_MISSING`.
  - `test_book_packet_validates_and_records_held`: the manifest validates, the clearance has `units` (21 entries for the real spec, in the fixture test 2) and `held_units_ref`, and `read_source_bytes(source_bytes(source))` passes.
  - `test_real_kathamala_volume_1`: with the committed `kathamala-1877-api-pages.json`, `--select 1-68 --hold-ineligible` gives exactly units 1–16 and 40–44 (21) and held = the 47 others (numbers 17–39, 45–68). The test pins the source sha256 recorded in Task 8.
- [ ] **Step 2: Run** `$TEST operations.test_intake_book`. Expected: FAIL.
- [ ] **Step 3: Implement** the profile, splitter and command options. Apply the profile rewrite to a unit's text only (never to a held unit's).
- [ ] **Step 4: Run** `$TEST operations.test_intake_book operations.test_intake_wikisource operations.test_wikisource_regression`. Expected: PASS (`test_real_kathamala_volume_1` pins the hash once Task 8 records it; until then it asserts the unit and held sets only).
- [ ] **Step 5: Commit** `git add operations/intake operations/management/commands/intake_wikisource.py operations/test_intake_book.py && git commit -m "Intake: multi-unit books split at headings, per-fable level-4 eligibility, held record, কথামালা 1877 profile"`

### Task 3: Townsend profile and figure placement (Root)

**Files:**
- Modify: `operations/intake/profiles.py` (`townsend-routledge`)
- Create: `operations/intake/specs/townsend-routledge.json` (313 units from `townsend-routledge-work.json`, the #208 override, `figures.list_pages: [35, 36]`)
- Modify: `operations/intake/wikisource.py` (figure blocks, title-case rule C6)
- Test: `operations/test_intake_townsend.py`

**Interfaces:**
- Townsend headings: `\{\{(?:c|center|C)\|''THE (?P<t>[^']+?)\.?''\.?\}\}` and `''THE LION AND THE MOUSE''.` inside the scan-37 header. `header` matches the scan-37 `{{center|THE {{larger|FABLES OF ÆSOP.}} …}}` block exactly.
- `title_matches(printed: str, expected: str) -> bool` compares casefolded, strips the final `.`, italics and surrounding spaces, and leaves `Æ` as is.
- A figure is the `[[File:Page (?P<page>\d+) illustration to Three hundred Aesop's fables \(Townshend\)\.png\|[^\]]*\]\]` line. It belongs to the next heading on the same page, else `FIGURE_UNPLACED`. In the unit it becomes `{'kind':'figure','text': f'Harrison Weir engraving for "{title}"', 'image': figures[page]}` placed directly after the heading. `figures` (from Task 7) maps printed page to the image dict. With `figures=None` the figure is recorded in `missing_figures` and the build fails with `FIGURES_REQUIRED`.
- `list_of_illustrations(pages) -> dict[int, str]` maps printed page to title, parsed from scan 35–36 tables. Every placed figure's page must exist in it, and its title must `title_matches` the fable title (the list omits the leading "The"; the comparison allows a missing leading `the `). Otherwise the build fails with `FIGURE_LIST_MISMATCH`.

- [ ] **Step 1: Write failing tests** (inline fixtures modelled on scan 37, 38, 39, 75–76, 141–142, 164 and 179):
  - `test_scan_37_header_dropped_figure_and_first_heading_kept`: gives unit 1 = heading `The Lion and the Mouse`, then a figure, then a body that starts `A Lion was awakened`.
  - `test_three_fables_on_one_page_with_sections`: scan 38 gives the end of unit 1, then units 2 and 3. `<section>` and `<includeonly>{{rule|3em}}</includeonly>` leave no text behind.
  - `test_small_caps_and_sp_and_inline_smaller`: `{{small-caps|A Lion}}` gives `A Lion`, `A {{sc|Fox}}` gives `A Fox`, `{{sp|rich}}` gives `rich`, and `A {{smaller|FAMISHED}} Wolf` gives `A FAMISHED Wolf`.
  - `test_hws_hwe_join_across_pages`: `…a {{hws|Mon|Monkey}}` + `{{hwe|key|Monkey}} sat` gives `…a Monkey sat`.
  - `test_body_italics_dropped_and_counted`: `''Goods''` gives `Goods`, and `review_notes` names fable 251 with the count.
  - `test_title_toc_mismatch_needs_an_override`: printed `THE WEASEL AND THE MICE.` against contents `The Weasel and the the Mice` raises `TITLE_TOC_MISMATCH` without an override. With the spec override the unit title is `208. The Weasel and the Mice`.
  - `test_duplicate_titles_disambiguated_by_number`: units 67 and 198 have the titles `67. The Kid and the Wolf` and `198. The Kid and the Wolf`.
  - `test_figure_without_following_heading_is_unplaced`.
  - `test_figure_list_mismatch`: a figure on printed page 33 whose list entry names another fable raises `FIGURE_LIST_MISMATCH`.
  - `test_real_townsend_volumes`: with the committed fixture (and fake `figures` dicts holding 50 entries), `--select 1-105`, `106-210` and `211-313` give 105, 105 and 103 units, the sum of placed figures is 50, and no `UNKNOWN_MARKUP` occurs.
- [ ] **Step 2: Run** `$TEST operations.test_intake_townsend`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST operations.test_intake_townsend operations.test_intake_book operations.test_wikisource_regression`. Expected: PASS.
- [ ] **Step 5: Commit** `git add operations/intake operations/test_intake_townsend.py && git commit -m "Intake: Townsend Routledge profile, printed-heading titles and Weir figure placement"`

### Task 4: `figure` block in the source schema and contracts (Root; interface note to Media/commerce and Frontend first)

**Files:**
- Modify: `operations/book_source.py` (`validate_source`: kind `figure`, `image`; `reader_derivative` unchanged; `reader_batches` counts a figure like any block)
- Modify: `contracts/openapi.yaml` (`Paragraph.kind` and `PreviewPackage` paragraph `kind` enums add `figure`; optional `figure: {url, width, height}`; new path `/content/figures/{anchor_id}` `get`, `x-rate-limit: {policy: public_read}`, responses `307`/`404`)
- Modify: `contracts/database-model.md` (`paragraph_anchor` lists the figure; `asset` lists the `figure` kind bound to one paragraph)
- Test: `operations/test_book_source.py`

**Interfaces:**
- `FIGURE_IMAGE_KEYS = ('path','sha256','bytes','width','height','content_type')`. `FIGURE_PATH = re.compile(r'figures/[a-z0-9-]+\.png\Z')`. `MAX_FIGURE_BYTES = 2 * 1024 * 1024`. `MAX_FIGURE_SIDE = 4000`.
- Error codes: `SOURCE_FIGURE_IMAGE_REQUIRED`, `SOURCE_FIGURE_IMAGE_INVALID`, `SOURCE_IMAGE_ONLY_ON_FIGURE`, `SOURCE_NOTE_PLACEMENT_INVALID` (a note after a figure), `SOURCE_UNIT_FIGURE_ONLY` (a unit with no other block).

- [ ] **Step 1: Write failing tests:** `test_figure_block_valid`, `test_figure_needs_image`, `test_image_refused_on_paragraph`, `test_figure_image_bounds` (path, sha, bytes over 2 MiB, side 0 or 4001, content type `image/gif`), `test_note_after_figure_refused`, `test_unit_of_only_a_figure_refused`, `test_existing_sources_still_validate` (every `library/intake/*/source.json`).
- [ ] **Step 2: Run** `$TEST operations.test_book_source`. Expected: FAIL.
- [ ] **Step 3: Implement.** Send the interface note (block shape, DTO field, route) to Media/commerce and Frontend before Task 5 and Task 6 start.
- [ ] **Step 4: Run** `$TEST operations.test_book_source integration_tests`. Expected: PASS. The contract tests load the YAML.
- [ ] **Step 5: Commit** `git add operations/book_source.py operations/test_book_source.py contracts/openapi.yaml contracts/database-model.md && git commit -m "Contracts: figure block (alt text plus private image) in sources, paragraphs and previews"`

### Task 5: Library figure paragraphs, assets, validation, timing, preview and delivery (Media/commerce)

**Files:**
- Modify: `library/models.py` (`Paragraph.kind` adds `figure`; `Asset.KINDS` adds `figure`; `Asset.paragraph` FK; constraints)
- Create: `library/migrations/0012_figure_blocks.py` (depends on the latest library migration at merge time)
- Modify: `library/general_import.py` (figure Paragraph plus private figure Asset from the packet bytes)
- Modify: `library/services.py` (`paragraph_dto`; preview treats a figure like a heading; `validate_revision` figure check; `figure_redirect(user, anchor_id, territory)`)
- Modify: `library/timing.py:27` (coverage over non-figure paragraphs)
- Modify: `library/views.py`, `library/urls.py` (`content/figures/<uuid:anchor_id>`)
- Test: `library/test_figures.py`

**Interfaces:**
- `Asset.paragraph = ForeignKey('library.Paragraph', null=True, blank=True, on_delete=PROTECT, related_name='figure_assets')`.
- Constraints: `maison_figure_asset_identity` (`kind='figure'` holds exactly when `paragraph` and `unit` are not null, `provider='r2'`, `content_type__in=['image/png','image/jpeg','image/webp']` and `bytes__lte=2097152`); `maison_figure_asset_once` (unique `paragraph` where `kind='figure'`).
- `paragraph_dto(p)` adds `'figure': {'url': f'/api/v1/content/figures/{p.anchor_id}', 'width': a.width, 'height': a.height}` for figures. Width and height come from the import-time image dict, stored in two new nullable `PositiveIntegerField`s on Asset, `width`/`height`, which are required for `figure`.
- `figure_redirect(user, anchor_id, territory) -> str`: it finds the figure Paragraph in an edition's **live** revision. A user authorized by `authorize_revision`, or anyone whose unit is in the current `preview_cut` with the `reader`/`preview` right current in the territory, gets the location. Everyone else gets `DomainError('not_found', …, 404)`. The location is `storage.private_url(asset.storage_key, SHORT_GRANT_SECONDS if defined else 30, asset.content_type)`; the local backend uses the existing local-asset token URL.
- View: `GET /api/v1/content/figures/<anchor_id>` → `HttpResponseRedirect` with status 307, `Cache-Control: private, no-store` and `Referrer-Policy: no-referrer`.

- [ ] **Step 1: Write failing tests** (`library/test_figures.py`, PostgreSQL, R2 client patched with `patch('library.storage._client')`):
  - `test_figure_asset_constraint`: a figure asset without a paragraph, with `provider='stream'`, with `image/gif` or over 2 MiB raises `IntegrityError`; a second figure asset for the same paragraph raises.
  - `test_import_creates_figure_paragraph_and_private_asset`: a two-unit source with one figure, imported through `general_import`, gives Paragraph kind `figure`, an Asset with key `revisions/<rev>/figures/<id>.png` and a sha256 equal to the block's. A wrong sha256 in the packet refuses the import.
  - `test_mark_ready_needs_ready_figure_asset`.
  - `test_timing_map_ignores_figures`: a map covering every non-figure paragraph validates.
  - `test_preview_counts_no_figure_words_and_never_ends_on_one`.
  - `test_figure_route_redirects_for_reader_with_30_second_presign`: the captured `ExpiresIn` is at most 30, the status is 307, and the headers are as above.
  - `test_figure_route_refuses_outside_rights`: anonymous with the unit outside the preview, anonymous in `AE`, a draft-only revision, a paragraph anchor that is not a figure and an unknown anchor all get 404.
  - `test_dto_has_no_storage_location`: the reader document JSON contains no `revisions/` and no bucket host.
- [ ] **Step 2: Run** `$TEST library.test_figures`. Expected: FAIL.
- [ ] **Step 3: Implement.** Run `makemigrations library --name figure_blocks` and then check the migration only widens choices and adds the nullable columns and constraints.
- [ ] **Step 4: Run** `$TEST library.test_figures library.tests library.test_preview_cut library.test_general_import reader.test_journey` and `.venv/bin/python manage.py makemigrations --check --dry-run`. Expected: PASS and "No changes detected".
- [ ] **Step 5: Commit** (root) `git add library/ && git commit -m "Library: Weir figures as figure blocks with private assets, 30-second redirects, preview and timing rules"`

### Task 6: Reader, classroom and offline rendering of figures (Frontend)

**Files:**
- Modify: `templates/web/includes/reader_paragraph.html`, `templates/web/classroom.html`
- Modify: `static/maison/app.css` (`.fable-figure`, `.figure-caption`)
- Modify: `client/downloads.tsx` (caption only offline)
- Test: `web/tests.py` (`FigureRenderingTests`), `client/state.test.ts` (offline figure case; run by `node client/test.mjs`)

**Interfaces:**
- Markup: `<figure class="fable-figure" id="anchor-{{ paragraph.anchor_id }}" data-anchor="{{ paragraph.anchor_id }}"><img src="{{ paragraph.figure.url }}" width="{{ paragraph.figure.width }}" height="{{ paragraph.figure.height }}" alt="{{ paragraph.text }}" loading="lazy" decoding="async" draggable="false"></figure>`. The companion (parallel) variant uses `data-companion-anchor` as the other kinds do.
- Offline: `<p className="figure-caption" role="img" aria-label={p.text}>{p.text}</p>`.

- [ ] **Step 1: Write failing tests:** `test_reader_renders_figure_with_alt_and_size` (signed-in reader of a live edition with a figure: `<img` with the alt, width/height and the same-origin URL; no `revisions/`); `test_classroom_renders_figure`; `test_preview_page_shows_figure_inside_preview_only`; the client test `offline figure renders caption only, no img`.
- [ ] **Step 2: Run** `$TEST web.tests.FigureRenderingTests` and `npm test`. Expected: FAIL.
- [ ] **Step 3: Implement.** CSS: `.fable-figure{margin:1.5em auto;max-width:min(100%,28rem);background:var(--surface);border:1px solid var(--line);padding:.75rem}.fable-figure img{display:block;width:100%;height:auto}`. No inversion in the dark theme.
- [ ] **Step 4: Run** the same tests, then `npm run build`. Expected: PASS.
- [ ] **Step 5: Commit** (root) `git add templates/web/includes/reader_paragraph.html templates/web/classroom.html static/maison/app.css client/downloads.tsx web/tests.py client/state.test.ts && git commit -m "Reader: Weir figures beside their fables; caption only offline"`

### Task 7: Fetch and clean the Weir figures (Root, attended network)

**Files:**
- Create: `operations/intake/figures.py` (`clean_figure`, `prepare_figures`)
- Create: `operations/management/commands/intake_figures.py`
- Create: `operations/fixtures/wikisource/townsend-figures/originals/p<NNN>.png` (50 files) and `originals.json` (per file: Commons/Wikisource file title, file-page revision, licence template text, sha256, bytes, dimensions)
- Create: `operations/fixtures/wikisource/townsend-figures/cleaned/p<NNN>.png` and `cleaned.json`
- Test: `operations/test_intake_figures.py`

**Interfaces:**
- `clean_figure(raw: bytes) -> tuple[bytes, dict]` is deterministic: `ImageOps.grayscale` → `ImageOps.autocontrast(cutoff=0.5)` → `ImageFilter.MedianFilter(3)` → trim to the bounding box of pixels darker than 245, with a 2% margin → long side scaled down to at most 1,200 px with LANCZOS → PNG `optimize=True` with no metadata. It returns the bytes and `{width, height, sha256, bytes, derivation}`. `Image.MAX_IMAGE_PIXELS = 40_000_000` is enforced, and larger images are refused (`FIGURE_TOO_LARGE`).
- `prepare_figures(originals_json) -> dict[int, dict]` maps printed page to the image dict for Task 3 and the provenance for the clearance.
- `manage.py intake_figures townsend-routledge [--write]` reads `originals/` and writes `cleaned/` plus `cleaned.json`. It makes no network call.

- [ ] **Step 1:** Fetch (attended, scratchpad helper): for each of the 50 `File:` names, get `action=query&prop=imageinfo|revisions&iiprop=url|sha1|size|mime&rvprop=ids|content` from en.wikisource (the file may live on Commons; follow `imagerepository`). Download from `upload.wikimedia.org`. **If the proxy refuses `upload.wikimedia.org`, stop.** Read the session's environment documentation and propose the single host; the English packets wait (spec R2). Check each SHA-1 against `imageinfo.sha1`, and record the licence template (it must be a PD template such as `PD-old`, `PD-1923` or `PD-US-expired`); anything else holds that figure and goes to the owner.
- [ ] **Step 2: Write failing tests:** `test_clean_is_deterministic` (same bytes twice), `test_clean_output_bounds` (long side ≤ 1200, grayscale `L`, no `info` metadata), `test_oversized_input_refused`, `test_prepare_maps_50_pages` (on the committed originals).
- [ ] **Step 3: Run** `$TEST operations.test_intake_figures`. Expected: FAIL. Then implement and run again. Expected: PASS.
- [ ] **Step 4:** Run `manage.py intake_figures townsend-routledge --write`. Look at 5 cleaned figures side by side with their originals; there must be no lost line work. If any looks worse, adjust the parameters once, for all figures, and record that in the derivation.
- [ ] **Step 5: Commit** `git add operations/intake/figures.py operations/management/commands/intake_figures.py operations/fixtures/wikisource/townsend-figures operations/test_intake_figures.py && git commit -m "Intake: Weir engravings fetched with provenance and cleaned deterministically"`

### Task 8: Bengali Volume 1 packet (Root)

**Files:**
- Create (by command): `library/intake/kathamala-1/{source.json,manifest.json,held_units.json}`, `docs/evidence/publication-clearance-kathamala-1-draft.json`
- Modify: `operations/test_intake_book.py` (pin the sha256)

- [ ] **Step 1: Dry run:** `.venv/bin/python manage.py intake_wikisource kathamala-1 --book kathamala-1877 --api-json operations/fixtures/wikisource/kathamala-1877-api-pages.json --select 1-68 --hold-ineligible --title "কথামালা, প্রথম খণ্ড" --source-ref "<Index URL with oldid>" --source-edition "কথামালা, ঈশ্বরচন্দ্র বিদ্যাসাগর; পঞ্চবিংশ সংস্করণ, সংস্কৃত যন্ত্র, কলিকাতা, সংবৎ ১৯৩৩ (1877); British Library scan on Bengali Wikisource, level-4 pages only" --house golpo --description "<one paragraph: Vidyasagar's selected Aesop fables, fables 1–16 and 40–44 of the 1877 edition>" --first-published 1856 --author-died 1891 --creator "ঈশ্বরচন্দ্র বিদ্যাসাগর"`. Expected: `kathamala-1: 21 units, … term screen screen_pass, 47 held`.
- [ ] **Step 2: Read the text against the scan** for 5 fables (1, 8, 12 with its verse, 16 and 44). Check every unit's first and last sentence against its page. Record what was checked in the clearance `review_notes`. Any transcription error becomes a `source_correction` proposal for the owner, never a silent edit.
- [ ] **Step 3:** Run the same command with `--write`. The clearance is queued on the Monday page. Pin the source sha256 in `test_real_kathamala_volume_1`.
- [ ] **Step 4: Run** `$TEST operations.test_intake_book operations.test_publish_packets`. Expected: PASS.
- [ ] **Step 5: Commit** `git add library/intake/kathamala-1 docs/evidence/publication-clearance-kathamala-1-draft.json operations/test_intake_book.py && git commit -m "কথামালা, প্রথম খণ্ড: 21 level-4 fables packaged, 47 held, clearance draft for the Monday page"`

### Task 9: English Volumes I–III packets (Root)

**Files:**
- Create (by command): `library/intake/aesop-townsend-{1,2,3}/{source.json,manifest.json,figures/*.png}`, `docs/evidence/publication-clearance-aesop-townsend-{1,2,3}-draft.json`
- Modify: `operations/management/commands/intake_wikisource.py` (`--figures <cleaned.json>`: copies the selected figures into the packet and adds them to the clearance `figures`)
- Modify: `operations/test_intake_townsend.py` (pin three sha256 values)

- [ ] **Step 1: Dry run** per volume: `.venv/bin/python manage.py intake_wikisource aesop-townsend-1 --book townsend-routledge --api-json operations/fixtures/wikisource/townsend-routledge-api-pages.json --select 1-105 --figures operations/fixtures/wikisource/townsend-figures/cleaned.json --title "Three Hundred Æsop's Fables, Volume I" --source-ref "<Index URL with oldid>" --source-edition "Three Hundred Æsop's Fables, literally translated from the Greek by the Rev. Geo. Fyler Townsend, M.A., with fifty illustrations by Harrison Weir; London: George Routledge and Sons, undated printing (Wikisource Index metadata 1887) of the 1867 translation; English Wikisource scan transcription, all story pages validated" --house classics --description "<fables 1–105 …>" --first-published 1867 --author-died 1906 --creator "George Fyler Townsend (translator)" --creator "Harrison Weir (illustrator)"`. Volumes II (`106-210`) and III (`211-313`) are the same. Expected: 105, 105 and 103 units; figure totals summing to 50; term screen `screen_pass`.
- [ ] **Step 2:** Add `test_term_screen_passes_for_1906_and_1867`: `library.term_check.screen({'author_died':1906,'first_published':1867}, 2026)['verdict'] == 'screen_pass'`, with all 9 territories public domain.
- [ ] **Step 3: Read against the scan** for 3 fables per volume plus #208, and check that the review notes list C5–C8.
- [ ] **Step 4:** Run with `--write` for each volume (all three are queued), pin the hashes, then run `$TEST operations.test_intake_townsend operations.test_publish_packets operations.test_book_source`. Expected: PASS.
- [ ] **Step 5: Commit** `git add library/intake/aesop-townsend-* docs/evidence/publication-clearance-aesop-townsend-* operations/management/commands/intake_wikisource.py operations/test_intake_townsend.py && git commit -m "Three Hundred Æsop's Fables I–III: 313 fables with Weir figures packaged, clearance drafts for the Monday page"`

### Task 10: Four covers in the series style (Root, owner plan credits)

**Files:**
- Create (by `intake_cover`): `library/intake/<slug>/{front.jpg,back.jpg,cover_provenance.json}` for the four slugs

- [ ] **Step 1:** Load the `earnalism-covers` skill. Read the existing series pairs (`library/intake/prayashchitta`, `apad` and `selfish-giant` covers) for dimensions, type and layout.
- [ ] **Step 2:** Generate lettering-free painted art with Krea 3 on the owner's ElevenLabs Creator plan: Volume I *The Lion and the Mouse*, II *The Crow and the Pitcher*, III *The Town Mouse and the Country Mouse*, and কথামালা *বাঘ ও বক*. Make one generation per side, and a second only if the first fails inspection. Set the lettering deterministically: Source Serif 4 for English; Noto Serif Bengali and Noto Sans Bengali for Bengali. The title, author and translator are exactly as in the manifests, the volume numeral goes on the English covers, and there is no invented ISBN or endorsement.
- [ ] **Step 3:** Inspect each cover at full and card size for spelling, clipping and contrast. Upload to the owner's Cloudinary (`earnalism/covers/front|back/`).
- [ ] **Step 4:** For each slug run `.venv/bin/python manage.py intake_cover <slug> --front <public_id> --back <public_id> --owner-statement-date 2026-11-28 --owner-statement-text "Owner, 28 Nov 2026: covers are Claude-designed in the existing series style, one per book, for approval on the Monday page."`. This queues kind `cover`.
- [ ] **Step 5: Commit** `git add library/intake/kathamala-1 library/intake/aesop-townsend-* && git commit -m "Covers for কথামালা and Three Hundred Æsop's Fables I–III, for Monday-page approval"`

**Gate: the owner approves the four clearances and four covers on the Monday page. Nothing after Task 15 starts before that.** Tasks 11–13 are code and may proceed in parallel.

### Task 11: English voices and expressive table (Root)

**Files:**
- Create: `skills/earnalism-audiovisual/references/voices-en.json` (status `placeholder`)
- Create: `skills/earnalism-audiovisual/references/expressive-en.json`
- Modify: `skills/earnalism-audiovisual/software/eav/cast.py` (`LANGUAGES`, `voices_path`, language-keyed `SPEAKERS`, `load_voices(path=None, language="bn")`, `job_cast(..., language="bn")`)
- Modify: `skills/earnalism-audiovisual/software/eav/expressive.py` (`load(path=None, language="bn")`, `table_sha256(path=None, language="bn")`)
- Modify: `skills/earnalism-audiovisual/software/eav/cli.py` (audition language check at line 2024; pass `plan["language"]` to every `load_voices`, `expressive.load`, `table_sha256` and `job_cast` call)
- Modify: `skills/earnalism-audiovisual/SKILL.md`, `references/earnalism-voice.md`; mirror both into `.agents/skills/earnalism-audiovisual/`
- Test: `skills/earnalism-audiovisual/software/tests/test_cast.py`, `test_expressive.py`, `test_cli.py`, `test_skill_files.py`

**Interfaces:**
- `cast.LANGUAGES = ("bn", "en")`; `cast.voices_path(language) -> Path`; `cast.SPEAKERS = {"bn": {"male": ("Arjun","Tapan","Arnav"), "female": ("Aditi","Rashmi","Riya")}, "en": {"male": ("Thoma","Raghav","Kabir"), "female": ("Mary","Tisha","Priya")}}`.
- `voices-en.json` has the `voices.json` keys plus `language: "en"` and `measured_wpm: null` (filled by Task 14). `description_template` is the `en_tisha::story` description with `{speaker}` in place of the name (spec §7).
- `expressive-en.json` holds the spec §7 templates, with every other key equal in value to `expressive.json`.

- [ ] **Step 1: Write failing tests:**
  - `test_bengali_tables_and_job_identity_unchanged`: the sha256 values of `voices.json` and `expressive.json` equal the committed values (pinned in the test), and `cast.job_cast` for the existing Bengali test cast gives the same dict as before (golden).
  - `test_english_voices_load_and_validate`: placeholder raises `VoicesNotChosen`; a chosen fixture with `Thoma`/`Raghav` and `Mary`/`Tisha` resolves; `Arjun` in the English file raises `ValueError`.
  - `test_english_descriptions_compose`: the narrator and character descriptions for `Mary` contain `natural Indian English accent` and never `Bengali`.
  - `test_audition_runs_in_an_english_root`: an English fixture root with a cast gives an audition job of 6 speakers × 3 passages, with each unit's description from `voices-en.json`.
  - `test_audition_refuses_other_languages`: `language: "hi"` raises `Stop`.
  - `test_skill_files` mirror equality.
- [ ] **Step 2: Run** `$EAV tests.test_cast tests.test_expressive tests.test_cli tests.test_skill_files`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the full eav suite. Expected: PASS, including every existing Bengali test.
- [ ] **Step 5: Commit** `git add skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual && git commit -m "eav: English Indic Parler voices and expressive table; Bengali tables and jobs unchanged"`

### Task 12: Per-unit plans, multi-film jobs and the produce list (Root)

**Files:**
- Modify: `skills/earnalism-audiovisual/software/eav/scenes.py` (`plan_film(source, wpm=120, per_unit=False)`; skip `figure` blocks)
- Modify: `skills/earnalism-audiovisual/software/eav/cli.py` (`plan --per-unit`; the anchor coverage check ignores figures; `job --films`; `_narration_job`, `_stills_for`, `_music_for` helpers replacing `_latest_job(rec, kind, film-NN)` reads; new `produce` command; `bundle-audio` gate; figure skip in `_write_audio_bundle`)
- Modify: `skills/earnalism-audiovisual/software/eav/colab_jobs.py` (`films_target(numbers) -> str`; `job.json` `films`)
- Modify: `skills/earnalism-audiovisual/SKILL.md`, `references/production-record.md`, `references/compute-budget.md` (multi-film jobs and the per-title cap); mirror
- Test: `tests/test_scenes.py`, `tests/test_cli.py`, `tests/test_colab_jobs.py`, `tests/test_chunks.py`

**Interfaces:**
- `plan --per-unit`: `plan["grouping"] = "per_unit"`, one film per unit, scenes numbered within each film.
- `job <narration|stills|music> --films SPEC`: SPEC is `A-B` or a comma list, all in the plan. It cannot be combined with `--film`/`--reel`. The target is `films_target(sorted(set(numbers)))`: consecutive runs give `films-001-105`, otherwise `films-001.002.012`. Items are the films' items in order. Narration and stills chunk by `MAX_CHUNK_SECONDS`. `--redo-units` and `--replace-chunk` work on these jobs unchanged.
- `_narration_job(rec, n) -> job | None`: the newest imported, non-retired, non-stale narration job whose `films` include `n` (single-film jobs have `films == [n]`). It is used by `cmd_film`, `qc`, `score`, `bundle-audio` and `_current_films`.
- `eav produce <SPEC|none|all> --root <dir>` writes `plan["produce_films"]`, a list of film numbers or `[]`. `all` removes the key. It never changes scenes, so it is allowed after jobs exist.
- `bundle-audio`: `films_required = plan.get("produce_films", all)`. Every required film must be in `_current_films` with a passing film score or an accepted one. Every film's narration must be imported and pass the truncation and score gates. Paragraphs of kind `figure` are skipped by the spoken-text check and the timing.

- [ ] **Step 1: Write failing tests:**
  - `test_per_unit_plan_short_title`: a 3-unit, 5-minute source with `per_unit=True` gives 3 films; without it, 1 film (unchanged).
  - `test_figure_blocks_are_not_planned_or_voiced`: a source with a figure has no scene block for it, and the plan coverage check passes.
  - `test_films_target_names`: `[1,2,3]` gives `films-001-003`; `[1,2,12]` gives `films-001.002.012`.
  - `test_narration_job_for_many_films_chunks_and_reserves_once`: 105 fake films give one group with `n` chunks, each chunk ≤ 3600 s, and one ledger reservation summing the chunks.
  - `test_film_uses_multi_film_narration`: `cmd_film --film 2` reads its units from the `films-001-003` job.
  - `test_produce_command_does_not_replan`.
  - `test_bundle_audio_produce_list_gates`: with `produce_films=[1]`, film 1 assembled with score 85 and films 2–3 narrated, `bundle-audio --dry` writes 3 chapters. Film 1 with score 70 and no acceptance exits 5. A missing narration for film 3 refuses. No key with film 2 unassembled refuses (unchanged).
  - `test_stills_job_for_several_films`: stills keys of films 1 and 12 are in one job, and `_stills_view(rec, "film-12")` sees them.
- [ ] **Step 2: Run** `$EAV tests.test_scenes tests.test_cli tests.test_colab_jobs tests.test_chunks`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the full eav suite. Expected: PASS.
- [ ] **Step 5: Commit** `git add skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual && git commit -m "eav: per-unit plans, multi-film narration/stills/music jobs, produce list for audio without every film, figures skipped"`

### Task 13: Library side of audio for many units (Media/commerce + Root)

**Files:**
- Modify: `operations/management/commands/export_audiovisual_source.py` (export figure blocks with `kind`; no image)
- Modify: `operations/management/commands/attach_audiovisual_audio.py` (segments cover non-figure paragraphs; accept up to 128 units in one bundle)
- Test: `operations/test_audiovisual_commands.py`

- [ ] **Step 1: Write failing tests:** `test_export_includes_figure_kind_without_image`; `test_stage_bundle_with_figure_paragraphs` (timing without figure anchors validates); `test_stage_bundle_with_105_units`.
- [ ] **Step 2: Run** `$TEST operations.test_audiovisual_commands`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `$TEST operations.test_audiovisual_commands library.test_figures library.test_production_handoff`. Expected: PASS.
- [ ] **Step 5: Commit** `git add operations/management/commands/export_audiovisual_source.py operations/management/commands/attach_audiovisual_audio.py operations/test_*.py && git commit -m "Audio staging: figure-aware export and timing, many-unit bundles"`

### Task 14: English audition and voice pick (Root, December Modal, after O1)

**Files:**
- Create: `production/audiovisual/aesop-townsend-3/` (eav `init` from the exported draft or live revision)
- Modify: `skills/earnalism-audiovisual/references/voices-en.json` (chosen voices and `measured_wpm`); mirror

- [ ] **Step 1:** `export_audiovisual_source aesop-townsend-3` (live revision, or `--revision <draft>`), then `eav init`, `eav plan --per-unit --root production/audiovisual/aesop-townsend-3`, and write `specs/cast.json` (spec §7).
- [ ] **Step 2:** `eav audition --root … --rates production/audiovisual/rates.json`. Check the printed forecast (about $0.40). Then `modal-request`, `import`, and `score` on the audition job.
- [ ] **Step 3:** Pick: for each speaker, the takes' scores, truncation suspects, rate and listening notes. Choose 2 male and 2 female as [primary, secondary], record `chosen_by`, `chosen_at`, `audition_job_id` and `measured_wpm` (median words per minute of the 4 chosen voices' takes), and add a short reason per voice in `note`.
- [ ] **Step 4:** Run `eav audition --style-audition`, import, and give the owner the 4-line style audition with the pick. If the owner rejects it, re-pick from the same audition.
- [ ] **Step 5: Commit** `git add skills/earnalism-audiovisual/references/voices-en.json .agents/skills/earnalism-audiovisual/references/voices-en.json production/audiovisual/aesop-townsend-3 production/audiovisual/allowance-ledger.json && git commit -m "English cast chosen from the Indic Parler audition (Claude's pick, owner heard)"`

### Task 15: Import and publish the text (Root, after the Monday approval)

**Files:**
- Modify: `operations/management/commands/publish_cleared_editions.py` (the import stage attaches figure assets from `library/intake/<slug>/figures/` bound to the clearance `figures` hashes)
- Create: `docs/evidence/browser-acceptance-<slug>-<date>.json` (four)
- Test: `operations/test_publish_cleared_editions.py` (`test_figures_attach_only_with_approved_hashes`)

- [ ] **Step 1:** Write the failing test. A figure file whose sha256 differs from the approved clearance gets `FIGURE_HASH_MISMATCH` and nothing is imported. Run `$TEST operations.test_publish_cleared_editions`, which is expected to FAIL, then implement and rerun it to PASS.
- [ ] **Step 2:** On the target database: `publish_cleared_editions import --slug <slug>` for the four slugs, then `queue_intake_packets` if production.
- [ ] **Step 3: Browser acceptance** on the draft, desktop 1440 and mobile 390: the contents shows the numbered fables; the English volumes show figures with alt text; dark theme; preview as a signed-out visitor (the figure route works inside the preview and gives 404 outside); no console errors.
- [ ] **Step 4:** `publish_cleared_editions evidence` and then `publish` for each slug. Record the live revision ids in `docs/OWNER_TASKS.md`.
- [ ] **Step 5: Commit** `git add operations docs/evidence docs/OWNER_TASKS.md && git commit -m "কথামালা and Three Hundred Æsop's Fables I–III live for Read"`

### Task 16: Narration, score and redo (Root, December Modal)

**Files:**
- Create: `production/audiovisual/{kathamala-1,aesop-townsend-1,aesop-townsend-2}/` (and continue `aesop-townsend-3`), each with `specs/cast.json`

- [ ] **Step 1:** For each root, `export_audiovisual_source <slug>`, then `eav init`, then `eav plan --per-unit` (English with `--wpm <measured_wpm>`), then `eav produce <films from spec §8.4 for this volume>`. Write the cast files: Bengali narrator primary; English narrator I primary, II secondary, III primary.
- [ ] **Step 2:** For each root, `eav job narration --films 1-<N> --rates production/audiovisual/rates.json`, with `--spec` carrying the expressive tone. Check that each forecast fits the spec §10 table. A forecast over cap exits 3 and goes to the owner (O5).
- [ ] **Step 3:** For each chunk: `modal-request`, `import`, `modal-settle`.
- [ ] **Step 4:** `eav score <group>`. Below 80, run `score --redo --rates …` (at most `quality.MAX_REDO_ROUNDS`) until it passes. Only `listen` lines remain for the owner.
- [ ] **Step 5: Commit** per root, `git add production/audiovisual/<slug> production/audiovisual/allowance-ledger.json && git commit -m "<title>: narration imported, score <s> (gate 80)"`

### Task 17: Owner listen approval and audio staging (Root)

**Files:**
- Create: `docs/evidence/audiovisual-clearance-<slug>-<date>.json` (four), `docs/evidence/browser-acceptance-<slug>-audio-<date>.json`

- [ ] **Step 1:** For each title, make listening clips for the owner: a 60-second sample per voice, every `listen` line, and the first and last fable. Record the owner's words for each title.
- [ ] **Step 2:** `eav bundle-audio --out <dir> --score-dir <beds> --score-route <route>`. The produce list requires the produced films; until those exist in December, use `eav produce none` for a title whose films come later, and set it back before the films are assembled. Then `attach_audiovisual_audio stage <slug> --publisher <id> --bundle <dir> --evidence <audiovisual clearance>`.
- [ ] **Step 3:** Browser acceptance of the staged revision: the player and the text sync on 3 fables, including one with a figure.
- [ ] **Step 4:** `attach_audiovisual_audio publish <slug> --publisher <id> --browser-report <json>`.
- [ ] **Step 5: Commit** `git add docs/evidence docs/OWNER_TASKS.md && git commit -m "<title>: narration live after owner listen approval"`

### Task 18: Films for the chosen fables (Root, December Modal)

**Files:**
- Modify: `production/audiovisual/<slug>/` (stills and music specs, films, `quality/film-NN.json`)

- [ ] **Step 1:** For each root, write the world bible and keyframe stills spec for its produced films. Then `eav job stills --films <produced> --spec …` (one job per volume), `modal-request`, `import`.
- [ ] **Step 2:** `eav job music --films <produced> --spec …` (one cue per film), `modal-request`, `import`.
- [ ] **Step 3:** For each produced film, `eav film --film N --logo … --end-card … --score-route ace-step:<job>`, then `film-score N`. Fix findings (`regenerate_still` stills jobs are batched per volume; `retouch` for small defects) until the score is at least 80.
- [ ] **Step 4:** `eav qc`, then give the owner a review export of each film. Record the owner's verdict for each film. No Maison video upload.
- [ ] **Step 5: Commit** per root, `git add production/audiovisual/<slug> production/audiovisual/allowance-ledger.json && git commit -m "<title>: films for <list> scored ≥ 80, ready for owner review"`

---

## Self-review

- Spec coverage: §4 maps to Tasks 0–3, 8 and 9; §5 to 4–7; §6 to 8–10, 15 and 17; §7 to 11 and 14; §8 to 12, 13, 16 and 18; §10 to the Task 16/18 forecasts.
- The open questions O1–O5 block only the Modal tasks (14, 16 and 18), the cover and title wording (10; O4) and the exact-edition statement (9; O3). Tasks 0–7 and 11–13 can start now.
