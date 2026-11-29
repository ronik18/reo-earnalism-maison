# Aesop's fables in Bengali and English (কথামালা and Townsend): Read, Listen and films — design

Status: **draft for owner review** (29 Nov 2026). Implementation plan: `docs/superpowers/plans/2026-11-29-aesop-fables.md`. Evidence: the scout pack of 28 Nov 2026 (bn.wikisource and en.wikisource API responses, kept outside the repository until Task 0 of the plan commits them as fixtures). Owner task: `docs/OWNER_TASKS.md:43`.

Four new titles: **কথামালা, প্রথম খণ্ড** (21 fables) and **Three Hundred Æsop's Fables, Volumes I–III** (313 fables). Each fable is one chapter. Text comes from validated (level 4) Wikisource transcriptions through an extended `intake_wikisource`. Harrison Weir's engravings appear beside their fables in the English volumes. All four get narration. About ten well-known fables also get short films in December. Publication follows the normal Monday-page flow. Nothing here authorizes new spending: GPU work runs inside the standing Modal allowance of $30 a month and $6 per title, and November's allowance is already used.

## 1. Decision log

### Owner decisions (28 Nov 2026, binding)

| # | Decision | Consequence |
|---|---|---|
| A1 | Bengali source: Vidyasagar's **কথামালা**, the **1877 25th edition** scan (Sanskrit Press, Calcutta) on bn.wikisource. English source: **Townsend, *Three Hundred Æsop's Fables***, the Routledge printing on en.wikisource (`Index:Three hundred Aesop's fables (Townshend).djvu`, every story page at level 4). | No other edition. The 1856 first edition is not on Wikisource. The 1885 and 1944 scans are not used. |
| A2 | Bengali **Volume 1 = the 21 fables whose pages are all at level 4** (nos. 1–16 and 40–44). The other 47 are held until their pages reach level 4. The eligibility rule stays, and the held list is recorded. | A per-unit eligibility rule and a held-units record (section 4.5). |
| A3 | English: **three volumes holding all 313 fables in book order**: I = 1–105, II = 106–210, III = 211–313. Each is within `MAX_UNITS = 128` (`operations/book_source.py:14`). Duplicate titles stay as printed and are told apart by number. The printed text is kept exactly. | Every unit title carries its book-wide number (C4). Text correction policy: C5. |
| A4 | **Harrison Weir's 1867 engravings** appear in the English volumes beside their fables, cleaned from the scan (public domain; Weir died 1906). | A new `figure` block (section 5). |
| A5 | Covers are designed by Claude in the existing series style, one per book (4 covers), for owner approval on the Monday page. | Same route as the 25 Nov covers (`docs/OWNER_TASKS.md:57`, `library/intake/prayashchitta/cover_provenance.json`). |
| A6 | One title per volume, each fable a chapter (unit). The English and Bengali books are separate originals, not a translation pair. | No `translation.json`. No side-by-side reading. |
| A7 | **Listen for all four books.** English voices come from a short audition: Claude picks two male and two female Indic Parler-TTS English speakers, with a second voice for dialogue, as in the Bengali cast. Bengali uses the chosen cast (Arnav, Arjun, Aditi, Riya) with the expressive layer. Every narration must score at least 80 (`eav score`) before owner review. | English voice support in `eav` (section 7). |
| A8 | **Short films for about 10 well-known fables** (Claude picks, preferring fables in both languages), paid from the **December** Modal budget ($30 a month cap, $6 per title). Each film must score at least 80 (`eav film-score`) before owner review. | Multi-film jobs and an audio gate that does not need a film for every fable (section 8). |
| A9 | The normal flow: intake packet → clearance draft (all 9 regions) → owner approves clearance and cover on the Monday page → draft import → narration → score → owner listen approval → stage and publish with browser acceptance. | Sections 6 and 9. |

### Claude's calls (the owner may change any of them at review)

| # | Call | Why |
|---|---|---|
| C1 | **New rules run only under a named book profile** (`kathamala-1877`, `townsend-routledge`). Existing packets convert through today's code path with no profile, and a regression test rebuilds every earlier Wikisource packet byte for byte from pinned page revisions. | This is the existing regression rule (`operations/test_intake_wikisource.py:366`), extended to every earlier packet. |
| C2 | **The language comes from the site**: `bn.wikisource.org` gives `bn` and `en.wikisource.org` gives `en`. Any other host is refused (`SITE_UNSUPPORTED`). The attribution names the site's transcription. | Today language and attribution are hard-coded Bengali (`operations/intake/wikisource.py:190,202,243`). |
| C3 | **Units are split at the printed fable headings, in table-of-contents order.** Each heading must match the next expected title. Section tags (`<section>`) are ignored. | Pages hold two or three fables (678 section tags in the English scan), and fables start mid-page. Matching against the expected title catches a missed or extra heading. |
| C4 | **Unit title** = book-wide number + printed title, for example `67. The Kid and the Wolf` or `৮. সিংহ ও ইঁদুর` (Bengali digits). The Bengali number is the fable's position in the 1877 table of contents, so the gaps in Volume 1 show which fables are held. Each unit's first block is a `heading` with the printed title, without the number, and it is narrated. Unit key is `fable-NNN`. | Owner decision A3 (number to disambiguate). The narrator announces each fable. |
| C5 | **Text correction policy** (as for ক্ষুধিত পাষাণ, `operations/test_source_correction.py`): the level-4 transcription is reproduced exactly. A transcription error is changed only through a scan-verified `source_correction` approved on the Monday page. An error in the printed book itself is kept. **"the the" is not in the printed book**: it is only in the Wikisource work-page contents (#208). The printed heading on scan page 141 reads `THE WEASEL AND THE MICE.`, so the unit title follows the printed heading (`208. The Weasel and the Mice`) and nothing is corrected. The `{{sic}}` marks occur only in the printed index (scan pages 195–198), which is not converted. | This keeps the printed text exactly without inventing a correction. |
| C6 | **Title case.** The English printed headings are set in italic capitals. The title text takes its letter case from the Wikisource contents, accepted only when it equals the printed heading ignoring case, the final full stop and italics. Any other difference fails the build (`TITLE_TOC_MISMATCH`) unless the book spec carries an override with a reason. The only expected override is #208. | Capitals and small capitals are typesetting. The text already stores small-caps words in mixed case (`{{sc|Fox}}` → `Fox`). |
| C7 | **Italic emphasis inside body text is dropped and its words kept.** There are 10 occurrences in two fables: #251 *The Goods and the Ills* (`''Goods''`, `''Ills''`) and #283 *The Rose and the Amaranth* (`''immortal''`). The clearance review notes list them. | The source schema has no inline formatting (`operations/book_source.py:139`). Refusing would hold two fables for typography. |
| C8 | The English **Preface and Life of Æsop** (scan pages 11–34) and the printed index are **not included**. In Bengali, the বিজ্ঞাপন and the title-page matter are not included. | Owner: each fable is a chapter (A6). |
| C9 | **Figures in the reader are served the way protected media is served.** A same-origin URL checks the session or the preview right and answers `307` to a 30-second private R2 URL. Offline (downloaded) reading shows the figure's caption without the image. | Owner A4 together with the protection design (§3 A2, C2), even though the engravings are public domain. The offline package stays text only (`contracts/LLD.md:121`). |
| C10 | **English voices are stored in their own files**: `references/voices-en.json` and `references/expressive-en.json`. The Bengali `voices.json` and `expressive.json` stay byte-identical. | The expressive table digest is part of every Bengali job's identity (`eav/cast.py:187-214`). Editing those files would change the identity of new Bengali jobs and make the record harder to read. |
| C11 | **Film choice** (section 8.4): ten English films (Volume I: 1, 2, 12, 16, 55; Volume II: 116, 192, 196; Volume III: 216, 229) and nine Bengali films (the same fables where Volume 1 has them, plus বাঘ ও বক). That makes 19 films. | "Prefer fables in both languages": 8 of the 10 are in both. *The Fox and the Grapes* and *The Town Mouse and the Country Mouse* are too well known to leave out, but Bengali Volume 1 does not have them. Volume I gets 5 films (not 6) to keep a margin under its $6 cap. |
| C12 | **Covers.** Painted scene in the series style, with deterministic lettering, made through the `earnalism-covers` skill and Krea 3 on the owner's existing ElevenLabs Creator plan, as on 25 Nov. The three English volumes share one design: a different fable scene and the volume numeral on each. | The series style and A5. Weir's engravings stay in the text, and the cover art is original. |
| C13 | Houses: English volumes `classics`, Bengali `golpo`. Slugs: `kathamala-1`, `aesop-townsend-1`, `aesop-townsend-2`, `aesop-townsend-3`. | These follow the existing packets (`library/intake/selfish-giant-en.json`, Bengali stories). |
| C14 | **Text goes live before audio**, under the standing instruction (`docs/OWNER_TASKS.md:10`): a volume whose clearance and cover are approved is imported, accepted in the browser and published for Read. Narration then follows as a staged clone (`attach_audiovisual_audio`), the same as বিচারক. | The owner's flow A9 is kept for audio. Reading does not wait for December GPU time. |

### Open questions for the owner

**Owner answers (29 Nov 2026, binding):** Volume 1 has **22 fables (1–16 and 40–45), 46 held** (the scout's page ranges wrongly included each next fable's first page; owner approved 22 on 29 Nov; this supersedes 21/47 wherever it appears). O1 December budget: **Aesop first** (about $18.70: narration for all four volumes, the English audition and the films), the remainder starts films for the published Bengali titles, the rest moves to January. O2 **19 films** (English 10 + Bengali 9). O4 titles **approved** as written. Root rulings: O3 the English source is described as "George Routledge and Sons, London and New York, undated printing (Wikisource index: 1887)"; O5 a volume's score redos stop at its $6 title cap and are reported, never forced past it.

- **O1 December Modal allocation.** Aesop is forecast at about **$19 of the $30 December cap** (section 10). November is used up: $29.60 of $30 is recorded in `production/audiovisual/allowance-ledger.json`. Other titles' December work (stills and music for the 12 pipeline titles) competes for the remaining ~$11. Which comes first? The default is: Aesop narration, then the pipeline titles' work, then Aesop films.
- **O2 Films.** Is it 19 films (C11: each chosen fable in both languages where possible), or 10 films in total, one language each (about $3 less)?
- **O3 English exact edition.** The scanned title page carries no year. The Index metadata (typed by a Wikisource editor) says 1887, and the work page says 1867, the first publication. The clearance will describe the edition as "Routledge printing, undated (Wikisource Index metadata 1887), of the 1867 translation, with Harrison Weir's illustrations". Is that wording acceptable as the exact-edition statement?
- **O4 Volume titles.** Are **"Three Hundred Æsop's Fables, Volume I"** (with "Fables 1–105" in the description) and **"কথামালা, প্রথম খণ্ড"** acceptable?
- **O5 Per-title cap headroom.** English Volume I is forecast at $5.16 of its $6 lifetime cap, leaving about $0.84 for score redo rounds. If redo rounds use that up, the ledger refuses further jobs for that title. Do you want to fix a fallback now (drop film 55 or 16, or raise that title's cap, which is a spending decision), or decide if it happens?

## 2. Current state (studied 29 Nov 2026, commit bc2adca)

- **Converter** (`operations/intake/wikisource.py`, 252 lines). It joins all pages into one stream, so there is a single unit, `chapter-001` (lines 132–173, 190–192). It requires quality 4 on every page (line 134) and a title block on the first page in Bengali forms only (lines 62–73). It refuses any other `{{`, `<tag>`, `[[` or `''` as `UNKNOWN_MARKUP` (line 18). Language `bn` and the attribution "Bengali Wikisource transcription" are fixed (lines 190, 202, 243). Every one of the 68 কথামালা fables fails with `TITLE_LINE_MISSING`: the 1877 headings are `{{center|{{x-larger|'''TITLE'''}}}}` or `{{C|{{x-larger|'''TITLE'''}}}}` in bold, after a `{{C|→♦← }}` ornament.
- **Command** (`operations/management/commands/intake_wikisource.py`). It takes a saved MediaWiki API JSON (no network), one slug and one title, and writes `library/intake/<slug>/{source,manifest}.json` plus `docs/evidence/publication-clearance-<slug>-draft.json`, queued as kind `clearance` on the Monday page (lines 83–90).
- **Regression**. Only ক্ষুধিত পাষাণ is rebuilt byte for byte, from an untracked file under `.superpowers/` (gitignored) (`operations/test_intake_wikisource.py:366-395`). The other Bengali packets (didi, bicharak, megh-o-roudra and others) have no saved API response.
- **Schema** (`operations/book_source.py`). It allows `en`/`bn`, up to 128 units, and paragraph kinds `paragraph|heading|verse|note`, with paragraph keys exactly `{kind, text}` (lines 118–145).
- **Library** (`library/models.py`). `Paragraph.kind` has the choices paragraph/heading/verse/note (line 134; `note` was added by migration 0009 in commit b1b7489). `Asset.KINDS` (line 146) has no image or figure kind. `Asset.unit` exists. Storage keys must be scoped to their revision (line 178).
- **Reader**. `templates/web/includes/reader_paragraph.html`, `templates/web/classroom.html:3` and `client/downloads.tsx:363` render `heading`/`verse`/`note`. `paragraph_dto` (`library/services.py:427`) returns `{anchor_id, text, kind, ordinal}`. The preview counts paragraph and verse words, stops at 10 units and 100 blocks, and protects the edition's last body block (`library/services.py:445-530`).
- **Timing**. A measured map must cover every paragraph of its unit exactly (`library/timing.py:27`).
- **eav**. The plan groups the whole title as one film, or one film per unit when the estimated narration is over 2,400 s (`eav/scenes.py:100-122`). Narration, stills and music jobs are built per film target `film-NN` (`eav/cli.py:728, 4368-4381`). `bundle-audio` requires every planned film assembled and a passing qc (`eav/cli.py:3767-3770`). It builds each chapter's audio from the narration takes, not from the film (`_write_audio_bundle`, `cli.py:3813-3900`). The audition is Bengali only (`cli.py:2024`, `cast.py:29`, `references/voices.json` language `bn`). `expressive.json` templates say "standard Bengali". English sentence splitting already works (`eav/text.py:4`). The English story text has no abbreviations (`Mr.`, `St.` and so on), uses only straight double quotes, and has 11 dashes.
- **Budget** (`eav/budget.py:31-33`, `production/audiovisual/rates.json`). Modal caps are $30 a month and $6 per title over the title's life. Measured rates: narration 8.2 s per voice unit and stills 3.0 s per step × 4 steps; overhead is 900 + 120 s per job or chunk, × 1.15 margin; chunks are at most 3,600 s. Prices: L4 $0.000222/s and L40S $0.000542/s, × 1.25 (`eav/modal_run.py:25-32`).

## 3. Sources and volumes

### 3.1 কথামালা (1877, 25th edition)

`নির্ঘণ্ট:কথামালা - ঈশ্বরচন্দ্র বিদ্যাসাগর (১৮৭৭).pdf` (Progress V, British Library scan, 91 pages). The title page reads "পঞ্চবিংশ সংস্করণ … সংস্কৃত যন্ত্র … সংবৎ ১৯৩৩", and the colophon reads "PRINTED BY PI′TA′MBARA VANDYOPA′DHYA′YA, AT THE SANSKRIT PRESS … 1877". There are 68 fables in its contents (scan pages ৫–৭). Level 4: scan pages 1–29 and 57–63. Level 3: 30–56 and 64–91.

**Volume 1 (`kathamala-1`)**: nos. 1–16 (scan 8–29) and 40–45 (scan 57–63), that is 22 units (owner-approved 29 Nov; fable 45 is scans 61–63, all level 4), about 19,100 characters or 3,125 words. Fable 12 ends with a verse moral (`{{Block center|<poem>{{smaller|…}}</poem>}}`, scan 25).

**Held (46)**: nos. 17–39 and 46–68. Fable 17 sits partly on level-4 pages but has a level-3 page. `library/intake/kathamala-1/held_units.json` records each one's number, title, scan pages and levels; the clearance draft references it and lists the held numbers (§4.4). A later Volume 2 is built from the same spec once its pages reach level 4.

### 3.2 Townsend (Routledge printing)

`Index:Three hundred Aesop's fables (Townshend).djvu`: 204 pages, 192 at level 4 and 12 blank leaves at level 0. Story pages are scan 37–194 (printed 31–188; scan = printed + 6). There are 313 fables in the work page's contents. Repeated titles: #67/#198, #74/#202, #131/#246, #141/#190, #207/#239. Fifty story illustrations sit on story pages, and the List of Illustrations (scan 35–36) gives a title and printed page for each.

| Volume | Slug | Fables | Printed pages | Characters / words (approx.) | Figures |
|---|---|---|---|---|---|
| I | `aesop-townsend-1` | 1–105 | 31–82 | 64,500 / 12,030 | from the List of Illustrations, by fable |
| II | `aesop-townsend-2` | 106–210 | 82–136 | 65,200 / 12,160 | " |
| III | `aesop-townsend-3` | 211–313 | 137–188 | 65,000 / 12,040 | " |

The boundary pages 82 (#105/#106) and 136 to 137 are split at the headings. The Index Pages field marks 1–6 and 199–204 as blank. The pages below level 4 (2–6, 10 and 199–204) carry no story text and are never inputs.

## 4. Intake extension

### 4.1 Book spec

A committed JSON file per book, `operations/intake/specs/<book>.json` (schema `earnalism.wikisource-book-spec.v1`):

```json
{"schema": "earnalism.wikisource-book-spec.v1", "book": "townsend-routledge",
 "site": "en.wikisource.org", "index": "Index:Three hundred Aesop's fables (Townshend).djvu",
 "page_title_prefix": "Page:Three hundred Aesop's fables (Townshend).djvu/",
 "story_pages": [37, 194], "profile": "townsend-routledge",
 "units": [{"number": 1, "title": "The Lion and the Mouse"}, "... 313 entries ..."],
 "title_overrides": {"208": {"title": "The Weasel and the Mice",
   "reason": "Printed heading (scan 141) reads THE WEASEL AND THE MICE.; the Wikisource contents doubles 'the'."}},
 "figures": {"list_pages": [35, 36]}}
```

`units[].title` comes from the work-page contents (English) or the scan contents (Bengali). `volumes` are not in the spec: the command takes `--select 1-105`.

### 4.2 Splitting and eligibility (`pages_to_units`)

1. The input is every page in `story_pages`, in order, each with its revision, quality and wikitext (as `api_pages` reads it today).
2. `<noinclude>…</noinclude>` is removed from every page (existing). The profile's **heading pattern** finds each heading and the page it is on. The headings, in order, must equal `units[].title`, compared as in C6. A missing, extra or out-of-order heading fails with `UNIT_ORDER_MISMATCH` and names the page.
3. A unit's **pages** run from its heading's page to the page of the next unit's heading. That last page is excluded when the next heading opens it with nothing before it. The last unit ends at the last story page, and the book-end marker is dropped (existing).
4. **Eligibility.** A unit is eligible only when every one of its pages is at quality 4. Held units are reported with their pages and levels and never converted. Their text never enters the packet, the hash or the clearance.
5. A **selected** unit that is held fails the build (`UNIT_HELD`), unless the command is asked to list the held units instead (`--hold-ineligible`). Volume 1 uses `--select 1-68 --hold-ineligible`, and the English volumes use `--select 1-105` and so on, with no holding allowed.
6. Each eligible unit's text, from its heading to the next heading, goes through the existing page-join rules (`{{nop}}`, hyphen join, `keep_hyphen_after`) and then the profile's markup map. Its paragraphs are a `heading` block (C4), then the figure (English, section 5.1), then the body.

### 4.3 Markup map

Anything not listed stays `UNKNOWN_MARKUP`, as today.

**`kathamala-1877`**

| Construct | Result |
|---|---|
| `{{C|→♦← }}` ornament line | dropped |
| `{{C|{{x-larger|'''T'''}}}}`, `{{center|{{x-larger|'''T'''}}}}` | unit heading `T` |
| `{{dhr}}`, `{{dhr|3em}}` | block break |
| `{{gap}}`, `{{ফাঁক}}` | block break (existing gap rule) |
| `{{rule|3em}}` own line | block break (existing) |
| `{{smaller|M}}` as a whole block (the moral) | paragraph `M` |
| `{{Block center|<poem>{{smaller|…}}</poem>}}` | one verse block, `smaller` removed |
| `<section begin=…/>`, `<section end=…/>` | removed |

**`townsend-routledge`**

| Construct | Result |
|---|---|
| `{{c|''THE T.''}}`, `{{center|''THE T.''}}`, `{{C|…}}`, `''THE T''.` | unit heading (C6) |
| `{{center|THE {{larger|FABLES OF ÆSOP.}} {{rule}}{{rule}} [[File:…]] ''THE LION AND THE MOUSE''.}}` (scan 37, exact) | the book header is dropped. The figure and heading inside it are kept. |
| `[[File:Page N illustration to Three hundred Aesop's fables (Townshend).png|…]]` | figure of the **next** heading on the same page; there is no next heading → `FIGURE_UNPLACED` |
| `{{sc|X}}`, `{{Sc|X}}`, `{{small-caps|X}}`, `{{smaller|X}}` inline, `{{sp|X}}` | `X` |
| `{{hws|a|ab}}` (page end) + `{{hwe|b|ab}}` (page start), and `{{hyphenated word start/end|…}}` | `ab` once, with no space at the join |
| `''x''` inside body text | `x` (C7), counted in the review notes |
| `<includeonly>…</includeonly>` | removed |
| `{{nopt}}` | same as `{{nop}}` |
| `<section …/>` | removed |
| `{{rule|3em}}` between fables | block break (existing) |

The moral line is an ordinary paragraph in both books.

### 4.4 Packet

- `source.json`: `language` from the site (C2), and units `fable-NNN` of kind `chapter`, in book order.
- `manifest.json`: unchanged schema. `creators`: Bengali `["ঈশ্বরচন্দ্র বিদ্যাসাগর"]`; English `["George Fyler Townsend (translator)", "Harrison Weir (illustrator)"]`. `source_ref` is the Index page with its `oldid`. `source_edition` is the exact-edition statement (O3).
- **Term screen.** It takes the latest death year among the creators: Bengali `{author_died: 1891, first_published: 1856}`; English `{author_died: 1906, first_published: 1867}`. The repo screen has been run for 1891 and 1900 (pass in all 9 regions). The plan's test asserts 1906 passes as well.
- **Clearance draft**: as today (status `DRAFT_PENDING_OWNER_APPROVAL`, the 9 territories, `reader`, `read`/`preview`), plus `books[slug].units` (key, number, title, scan pages), `held_units_ref` (Bengali), `figures` (English, section 5.2) and `review_notes` listing C5–C8 for that volume. The licence text names "English Wikisource transcription" for English.
- `held_units.json` (Bengali, schema `earnalism.intake-held-units.v1`): `{slug, rule, source_ref, units: [{number, title, scan_pages, levels}]}`.

### 4.5 Regression rule

Task 0 of the plan commits, under `operations/fixtures/wikisource/`, the API responses for the pages and revisions that each earlier packet's clearance record lists (`books[*].scan_pages`). They are fetched by `revids=`, so each one is exact. A test rebuilds every earlier Wikisource packet with no profile, and each must equal the bytes of its approved `source.json`. ক্ষুধিত পাষাণ is compared against its 25 Nov text, since its committed source differs only by the approved correction. The four Aesop fixtures are committed the same way.

## 5. Figures (English volumes)

### 5.1 Source block

The new paragraph kind is `figure`. Its `text` is the alt text: `Harrison Weir engraving for "<printed title>"`, where the title comes from the List of Illustrations entry. Only a figure may carry an optional `image` key:

```json
{"kind": "figure", "text": "Harrison Weir engraving for \"The Lion and the Mouse\"",
 "image": {"path": "figures/p031.png", "sha256": "<64 hex>", "bytes": 81234,
           "width": 1000, "height": 760, "content_type": "image/png"}}
```

Rules (in `operations/book_source.py`): a figure needs `image`, `image.path` matches `figures/[a-z0-9-]+\.png`, the dimensions are 1–4,000 px, the size is at most 2 MiB, and every other kind refuses `image`. A figure counts as no words, cannot carry a note, and is never the only block of a unit.

### 5.2 Images and provenance

The originals are the Wikisource crops `File:Page N illustration to Three hundred Aesop's fables (Townshend).png`. Root fetches each one once with its file-page revision and licence template into `operations/fixtures/wikisource/townsend-figures/`. `upload.wikimedia.org` was not tested from this environment (risk R2).

**Cleaning** (`operations/intake/figures.py`, Pillow, deterministic): convert to 8-bit grayscale; apply an auto-contrast with 0.5% cutoff; apply a 3×3 median filter (despeckle); trim the white border to a 2% margin; scale the long side down to at most 1,200 px with LANCZOS; save as PNG with no metadata. Each figure's provenance records the original's sha256 and the cleaned file's sha256 and dimensions. Neither the cover image nor the frontispiece is used.

Each figure is placed beside its fable using the List of Illustrations: the printed page in the figure's file name must equal its fable's start page, and the entry's title must match that fable (C6). Every one of the 50 must be placed, or the build fails with `FIGURE_LIST_MISMATCH`.

The clearance gets `books[slug].figures: [{unit_key, path, sha256, bytes, width, height, source_file, source_file_revision, source_licence, original_sha256, derivation}]`. When the owner approves the clearance on the Monday page, that approval covers these exact hashes, the "ready-asset hash map" (`docs/BOOK_PUBLICATION_POLICY.md`).

### 5.3 Library (Media/commerce lane)

- `Paragraph.kind` gains `figure`, in a migration that only widens the choices, as 0009 did.
- `Asset.KINDS` gains `figure`, and `Asset` gets a nullable `paragraph` FK (`PROTECT`, `related_name='figure_assets'`). Check constraint `maison_figure_asset_identity`: `kind='figure'` holds exactly when `paragraph IS NOT NULL AND unit IS NOT NULL AND provider='r2' AND content_type IN ('image/png','image/jpeg','image/webp') AND bytes <= 2097152`. A unique constraint allows one figure asset per paragraph. `clean()` checks that the paragraph belongs to the asset's unit and the unit to its revision.
- **Import** (`library/general_import.py`): a figure block creates its Paragraph and a `figure` Asset, stored privately at `revisions/{revision}/figures/{asset_id}.png`. The bytes are read from the packet folder and their sha256 must equal the block's `image.sha256`.
- **Validation** (`library/services.py:915` `validate_revision`): `mark-ready` fails unless every figure paragraph has exactly one `ready` figure asset.
- **Timing**: figure paragraphs are exempt from coverage (`library/timing.py:27` compares against the non-figure paragraphs only).
- **Preview**: a figure counts nothing, is not a body block (it is never the protected end), and is dropped when it would trail.
- **Delivery**: `GET /api/v1/content/figures/<anchor_id>` (library). The live revision's figure paragraph is authorized for the signed-in reader by `authorize_revision`. For anyone else it is allowed only when its unit lies inside the current public preview with the `reader`/`preview` right in the request territory. The answer is `307` to `storage.private_url(key, 30, content_type)` with `Cache-Control: private, no-store` and `Referrer-Policy: no-referrer`, and the local backend uses the existing local-asset token route. Anything else gets a plain 404. The route is rate-limited like media grants and recorded in the access ledger once protection B2 exists.
- `paragraph_dto` adds `figure: {url, width, height}` for figures (same-origin URL, never a presigned URL). The OpenAPI `Paragraph`/`PreviewPackage` kind enums and the new field change in `contracts/openapi.yaml` (Root).

### 5.4 Reader (Frontend lane)

`reader_paragraph.html` and `classroom.html` render `<figure class="fable-figure"><img src="{{ paragraph.figure.url }}" width height alt="{{ paragraph.text }}" loading="lazy" decoding="async" draggable="false"></figure>`. The `alt` comes from the block and there is no visible caption (the heading is right above it). CSS: centred, `max-width: min(100%, 28rem)`, `height: auto`. In the dark theme the engraving is not inverted; it is shown as printed on a paper-toned frame (`--surface` background, `--line` border, 0.75rem padding). The protection deterrents (B3) apply. `client/downloads.tsx` renders an offline figure as `<p class="figure-caption" role="img" aria-label=…>` caption only (C9).

### 5.5 Narration and films

`eav` skips `figure` blocks when it plans scenes, builds voice units and checks that the spoken text reproduces each paragraph (`scenes.py:_plan_unit_scenes`, `cli.py:_write_audio_bundle`). `export_audiovisual_source` already exports `kind`. Timing segments never name a figure (5.3). A film may use a fable's engraving as a look reference in its world bible, but the film stills are generated, not engravings.

## 6. Packets, clearance, covers and publication

1. **Bengali Volume 1** (Task 8): `intake_wikisource kathamala-1 --book kathamala-1877 --api-json operations/fixtures/wikisource/kathamala-1877-api-pages.json --select 1-68 --hold-ineligible --title "কথামালা, প্রথম খণ্ড" …`. This writes the packet, `held_units.json` and the draft, and queues them.
2. **English Volumes I–III** (Task 9): `intake_figures townsend-routledge` prepares the cleaned figures first. Then `intake_wikisource aesop-townsend-N --book townsend-routledge --select A-B --figures operations/fixtures/wikisource/townsend-figures/cleaned.json …`, which copies the selected figures into `library/intake/aesop-townsend-N/figures/`.
3. **Covers** (Task 10): four pairs, designed through `earnalism-covers` (C12), uploaded to the owner's Cloudinary, fetched with `intake_cover <slug> --front … --back …`, and queued as kind `cover`.
4. **Monday page**: four clearance items and four cover items. Nothing is approved by Claude.
5. **After approval** (Task 15): `publish_cleared_editions` imports each packet as a draft. The import stage now also attaches the figure assets. Then come browser acceptance (desktop and mobile; English with figures), evidence and publish, per C14.
6. **Audio** (Tasks 16–17): narration, `eav score` ≥ 80, the owner's listen approval, an audiovisual clearance record (like `docs/evidence/audiovisual-clearance-bicharak-20261128.json`: format `audio`, actions `read`/`preview`, 9 territories), `bundle-audio`, `attach_audiovisual_audio stage`, a fresh browser acceptance, then `publish`.
7. **Films** (Task 18, December): owner review only. Stream video stays held (`skills/earnalism-audiovisual/SKILL.md:80`). Films go to owner review and the social destinations the owner names.

## 7. English voices and the expressive layer

- `references/voices-en.json` (schema `eav.voices/1`, language `en`). Speakers: male `Thoma, Raghav, Kabir`, female `Mary, Tisha, Priya`. These are Indic Parler-TTS English speakers. The model card recommends Thoma and Mary, and Raghav, Mary and Tisha are already in the voice roster. The card does not state genders, so they are assumed (risk R4) and confirmed by listening. `description_template` is the approved `en_tisha::story` description with the name substituted: "{speaker} speaks with a natural Indian English accent in a warm, mellow voice, with a moderate pitch and slightly expressive intonation, in a relaxed, even manner, at a moderate pace, with calm, gently expressive storytelling. The recording is of very high quality, with very clear audio and the speaker's voice sounding very close up, with no background noise." The file starts with `status: "placeholder"`.
- `eav/cast.py`: `LANGUAGES = ("bn", "en")`. `voices_path(language)`: `bn` gives `voices.json`, unchanged, and `en` gives `voices-en.json`. `SPEAKERS` becomes language-keyed. `load_voices(path=None, language="bn")` keeps the existing call signature for Bengali callers.
- `references/expressive-en.json` (schema `eav.expressive/1`, language `en`). It has the same quality clause, tone values, moods, emotions, pauses, segment gaps and room tone as the Bengali table. The templates are: narrator "{speaker} narrates a {atmosphere} story with a natural Indian English accent, in a warm, clear voice with a moderate pitch and {expressivity} intonation, {mood}, at a {pace} pace. {quality}" and character "{speaker} speaks with a natural Indian English accent in a {emotion} conversational tone, with a moderate pitch and {expressivity} intonation, at a {pace} pace. {quality}". `expressive.load(path=None, language="bn")` and `table_sha256(language)` follow the same pattern. English punctuation is the same set: `?!`, trailing `...…—–`, and closers including `"` (the text uses only `"`).
- `eav audition` runs in any root whose language is in `LANGUAGES`, using that language's voices (`cli.py:2024`). It takes 6 speakers × 3 passages from the volume's cast story, and `--style-audition` likewise. It runs in the `aesop-townsend-3` root, because that volume has the most cap headroom.
- **Claude picks** the English cast from the audition: the takes' `eav score` signal (per take), no truncation suspects, a median rate in the normal band, and listening notes for each take (clarity, accent consistency, pitch separation between primary and secondary). The choice is recorded in `voices-en.json` (`chosen_by: "Claude (owner decision 28 Nov 2026: Claude picks; owner hears the result)"`, `audition_job_id`, and `male`/`female` as [primary, secondary]). The owner then hears the 4-line style audition. If the owner rejects it, Claude picks again from the same audition at no cost.
- **Word rate.** `voices-en.json.measured_wpm` is the median words per minute of the chosen voices' audition takes. English roots run `eav plan --wpm <measured_wpm>`. That value is only used for scene-length estimates. The qc and score medians are taken per voice (`eav/qc.py:28-60`), so they adapt to English speech as they are.
- **Cast files**: `production/audiovisual/aesop-townsend-N/specs/cast.json`, one per volume. Claude writes them. Each has a narrator gender, the characters keyed by fable (`"Lion (1)"`, `"Mouse (1)"`; each gender from the text's pronouns, male unless the text says otherwise), dialogue segments that join exactly, `tone`, sparing `narration_moods`, and an emotion on every character segment. The narrator alternates between primary and secondary across volumes (`narrator_voice`): I primary, II secondary, III primary. Bengali Volume 1 does the same with the Bengali cast. Its dialogue has no quotation marks (speech follows `কহিল,`), so segment boundaries are authored by hand and validated by the join rule (`cast.validate`).

## 8. Many-unit narration and films

### 8.1 Plan grouping

`eav plan --per-unit` makes one planned film per unit, whatever the length, and records `plan["grouping"] = "per_unit"`. Without the flag the plan is exactly as today. All four Aesop roots use it. Without it, Bengali Volume 1 (about 26 min) would be one 21-fable film, and the English volumes would be split per unit anyway.

### 8.2 Multi-film jobs

`eav job <narration|stills|music> --films 1-105` (or `--films 1,2,12,16,55`) builds **one** job for the listed films. Its target is `films-001-105` (consecutive runs collapsed, otherwise `films-001.002.012.016.055`). The items are those films' items in film order, and the job is chunked by the existing `MAX_CHUNK_SECONDS = 3600` rule. `job.json` lists `films`. Resolution helpers: `_narration_job(rec, film_no)` returns the newest imported, non-retired, non-stale narration job whose `films` contain the film, a single-film job being one that names one film. Redo jobs (`-uK`) attach to their parent as today. `_stills_view` and the music lookup likewise include multi-film jobs. Every reader of `_latest_job(rec, "narration", film-NN)` (film assembly, qc, score, bundle-audio) uses the helper. `--film N` keeps working unchanged.

### 8.3 Audio without a film for every fable

`eav plan --produce 1,2,12,16,55` records `plan["produce_films"]`. `bundle-audio` then requires the listed films assembled, with current film scores of at least 80 or owner acceptance (`--accept-film-score`), and a passing qc. For **every** film it requires narration imported, the truncation gate and the narration score gate. Without the key, every film must be assembled, exactly as today. An empty list (`--produce none`) means an audio-only title. This implements A7 and A8: Listen for all fables, films for about ten.

### 8.4 Films chosen (C11)

| Fable | English (volume, no.) | Bengali Volume 1 (no.) |
|---|---|---|
| The Lion and the Mouse / সিংহ ও ইঁদুর | I, 1 | 8 |
| The Wolf and the Lamb / ব্যাঘ্র ও মেষশাবক | I, 2 | 6 |
| The Hare and the Tortoise / খরগস ও কচ্ছপ | I, 12 | 11 |
| The Dog and the Shadow / কুকুর ও প্রতিবিম্ব | I, 16 | 5 |
| The Shepherd's Boy and the Wolf / রাখাল ও ব্যাঘ্র | I, 55 | 13 |
| The Wolf and the House-dog / ব্যাঘ্র ও পালিত কুকুর | II, 116 | 10 |
| The Crow and the Pitcher / কাক ও জলের কুজো | II, 192 | 15 |
| The Fox and the Grapes | II, 196 | none |
| The Dog, the Cock, and the Fox / কুকুর, কুক্কুট ও শৃগাল | III, 216 | 9 |
| The Town Mouse and the Country Mouse | III, 229 | none |
| বাঘ ও বক (The Wolf and the Crane) | not filmed in English (cap headroom) | 1 |

Each film is one fable, 30–90 s per scene and usually 1–2 scenes. It is made from that fable's own narration takes (no new narration). It gets a world-bible plus keyframe stills job and one music cue, both shared multi-film jobs per volume. Assembly is `eav film --film N`, then `film-score` ≥ 80 before owner review.

## 9. Order

Intake extension (Tasks 0–7) → Bengali Volume 1 packet (8) → English packets (9) → covers (10) → **owner approval** → text import and publish (15) → English voice support (11–13, can run before approval) → audition (14, December) → narration, score and listen approval (16–17, December) → films (18, December).

## 10. December budget (forecast from measured rates; item counts are estimates)

Formula: `(items × s_per_item + chunks × 1020) × 1.15` s × GPU $/s × 1.25. Narration items are voice units plus dialogue segments: about 800 per English volume and about 230 for Bengali (belief, R5). Stills: about 8 per film. Music: 180 s per cue.

| Title | Narration | Stills | Music | Audition | Total | of $6 |
|---|---|---|---|---|---|---|
| kathamala-1 | $0.93 (1 chunk) | 72 stills $1.47 | 9 cues $0.82 | none | **$3.22** | 54% |
| aesop-townsend-1 | $3.40 (4 chunks) | 40 stills $1.17 | 5 cues $0.59 | none | **$5.16** | 86% |
| aesop-townsend-2 | $3.40 | 24 stills $1.02 | 3 cues $0.48 | none | **$4.90** | 82% |
| aesop-townsend-3 | $3.40 | 16 stills $0.94 | 2 cues $0.42 | $0.70 | **$5.46** | 91% |
| **All** | $11.13 | $4.60 | $2.31 | $0.70 | **$18.74** | of $30 Dec |

Each job is forecast and reserved by the CLI before it is built. Over a cap, the CLI stops with exit 3 and writes nothing. The figures above are planning numbers, not authority. The $6 per-title cap covers every job of a title root over its life, however many films it has. That is why stills and music are batched per volume (8.2): one stills job per film would pay about $0.79 of overhead per film.

## 11. Ownership and sequencing with the other plans

| Area | Lane | Shared with |
|---|---|---|
| `operations/intake/*`, `operations/management/commands/intake_*.py`, `operations/book_source.py`, `operations/fixtures/wikisource/`, `contracts/openapi.yaml`, `contracts/database-model.md`, `skills/earnalism-audiovisual/**` and its `.agents/` mirror, `docs/`, packets under `library/intake/` (written by root's commands), `production/audiovisual/aesop-*` | Root | `contracts/openapi.yaml`: **payments** (Tasks 2–6) and **protection** (A2, A3, B4). Root merges each enum or field edit. |
| `library/models.py`, `library/migrations/0012_figure_blocks.py`, `library/general_import.py`, `library/timing.py`, `library/services.py` (`paragraph_dto`, preview), `library/views.py`, `library/urls.py` | Media/commerce | **Protection** A1 (`library/storage.py`, `library/services.py`), A2/A3 (`library/views.py`, `library/urls.py`, `library/services.py`) and B4 (`library/migrations/0011_audio_hls_manifest.py`, `Asset.KINDS`). This plan's migration is numbered after 0011. If B4 has not landed, it becomes 0011 and B4 renumbers, and root decides. The figure route reuses A1's `SHORT_GRANT_SECONDS` when it exists. |
| `templates/web/includes/reader_paragraph.html`, `templates/web/classroom.html`, `static/maison/app.css`, `client/downloads.tsx`, `web/tests.py` | Frontend | **Protection** B3/C2 (`templates/web/reader.html`, `reader_folio.html`, `app.css`) and **payments** Task 9 (`web/`). This plan touches neither `web/views.py` nor `web/legal.py`. |
| `billing/`, `accounts/`, `config/` | not touched | none |

## 12. Testing

- Converter unit tests with inline fixtures for every row of 4.3 and every failure code. The earlier packets are rebuilt byte for byte. The four Aesop packets are rebuilt from the committed fixtures and their sha256 is pinned.
- Library tests on PostgreSQL: the figure constraint, validation, timing exemption, preview counting and the figure route (anonymous inside and outside the preview, another territory, a draft revision, the 30-second presign).
- Frontend: the figure markup, alt text, no figure image offline and the dark theme.
- eav unit tests: English voices and expressive table loading with Bengali bytes unchanged, an English audition, `--per-unit`, `--films`, `--produce` and figure skipping. Every existing eav test stays green.
- Browser acceptance per volume before publication (desktop and mobile; English with figures), and again for each staged audio revision.

## 13. Risks

- **R1** The kathamala and Townsend headings may have variants the scout census missed. `UNIT_ORDER_MISMATCH` stops the build and names the page; the fix is a profile rule plus a test, never a skipped fable.
- **R2** `upload.wikimedia.org` may be blocked by the session proxy. Then the figures cannot be fetched and the English volumes wait. The environment change is proposed only when the fetch is refused (a concrete need).
- **R3** The figures come from a scan that is not dated (O3). Weir's 1867 engravings are in the 1867 first edition, and the screen uses Weir's 1906 death year, so the rights outcome does not depend on the printing date.
- **R4** The English speakers' genders are assumed and the audition settles them. A speaker who turns out to be the other gender is moved in `voices-en.json` before the pick.
- **R5** The per-volume item counts are estimates. If the real forecast for Volume I goes above its cap, O5 applies.
- **R6** Bengali Volume 1 is 21 short fables, so the 25% preview (minimum 400 words) covers about 5 fables, and English about 10 (`PREVIEW_MAX_UNITS = 10`). That is accepted as the policy's behaviour.
