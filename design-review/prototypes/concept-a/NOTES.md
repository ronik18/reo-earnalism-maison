# Concept A · The Grand Literary Athenaeum

Status: prototype, proposal only. It changes nothing in production or in the Maison app. **It deviates from DESIGN.md (palette, navigation chrome, shape language) and needs owner approval before any of it is adopted.**

## Open it

```bash
cd design-review/prototypes && python3 -m http.server 8765 --bind 127.0.0.1
# then http://127.0.0.1:8765/concept-a/index.html
```

Pages: `index.html` (home), `library.html`, `book.html` (`?id=N`; The Selfish Giant by default), `reader.html` (English), `reader-bn.html` (Bengali, অতিথি), `pass.html`. `build.py` regenerates the pages (needs Pillow); `data.js` is its output. Screenshots: `../../screenshots/concept-a/{page}-{1440|390}.png` (plus 320 px and a Bengali reader viewport shot). Evidence: `../../evidence/concept-a.json`, produced by `../../tools/audit.js`.

## Thesis

A library you walk into, not a shop window. The home page is a wall of spines: the books themselves are the navigation. Heritage comes from restraint (forest green, walnut, ivory, brass as a hairline) rather than ornament. Reading happens in a lamp-lit room.

## Signature ideas (not a recoloured baseline)

1. **Wall of spines (home).** All 16 editions stand on a walnut plank with uneven heights. Each spine is a link; hover or keyboard focus pulls its real cover forward into the viewer at top right. Spine colour is taken from the most saturated quarter of that book's real cover, darkened until ivory text passes 5.6:1; each spine carries a small crop of its cover as an emblem. On mobile the wall becomes a stack of books lying down (full-width rows, 56 px tall, offset like a stack), still one link per book.
2. **Catalogue card (library).** Search and filters sit on a library index card with a rod hole. Search plus three facets (language, format, author); six further filters (house, level, minimum and maximum duration, topic, published within) sit behind "More filters" and are marked layout only. Results are shelved by language with a walnut plank under each cover.
3. **Reading room (reader).** Lamp-lit paper page on a dark walnut room with a faint lamp glow (the only gradient, purposeful and subtle); Daylight and Night themes; text size, line spacing; a brass hairline progress bar on the header's lower edge. The notice-board lines in *The Selfish Giant* are set off as a ruled block.
4. **Three arches (home).** The Read / Listen / Learn proposition as three arched niches rather than a card grid. Listen and Learn are marked as not part of this prototype.
5. **Bookplate.** The unmodified logo sits on an ivory bookplate (a visible paper rectangle with a brass hairline) in the forest header; the final call to action uses a double brass-rule frame.

Anti-generic notes: no brass gradients, glass, pill buttons or identical card grids; buttons and plates have 2 px corners; the only large radii are the arches, which are the idea.

## Palette and computed contrast (WCAG 2.x, computed in this session)

| Role | Value | Pair | Ratio |
|---|---|---|---|
| Ivory (page) | `#F6F0E2` | ink `#1D1B16` on it | 15.14 |
| Ink-soft | `#4B463C` | on ivory / ivory-deep `#EBE2CD` | 8.25 / 7.27 |
| Forest (header, bands, primary button) | `#17332B` | ivory on forest | 11.96 |
| Forest-deep (footer) | `#0F231D` | ivory / `#C9CFC4` fine print | 14.46 / 10.33 |
| Walnut band | `#33231A` / arches `#4B3425` | ivory on arch | 10.17 |
| Brass as text on ivory | `#7A5C1F` | on ivory / ivory-deep / paper | 5.47 / 4.82 / 5.77 |
| Brass as text on dark | `#D9BB78` | on forest / walnut-deep / walnut | 7.33 / 8.12 / 6.24 |
| Brass hairline on forest (non-text) | `#B8934A` | vs forest | 4.73 |
| Input border (non-text) | `#6F6552` | vs white | 5.74 |
| Lamp reading theme | `#2A2018` on `#F3E8CE` | text / soft `#5B4B3A` | 13.08 / 6.86 |
| Daylight theme | `#1D1B16` on `#FBF7EC` | text / soft | 16.07 / 8.76 |
| Night theme | `#E9E4D3` on `#14201C` | text / soft `#BBB8A8` | 13.17 / 8.41 |
| Focus ring | forest on ivory / `#F1DDA4` on forest | | 11.96 / 10.11 |

Tightest pair: brass text on ivory-deep (4.82:1, passes AA for normal text). Spine text ivory on spine colour is at least 5.6:1 by construction; spine colours are listed in `index.html` (`--c`).

Type: the approved self-hosted OFL families only (Cormorant Garamond, DM Sans, Source Serif 4, Noto Serif/Sans Bengali). Bengali body 21 px at line-height 2.0 in the reader.

## Real content only

Titles, authors and covers come from `../shared/` (production catalogue, 16 editions). Selfish Giant description and first-page text, and the অতিথি description and preview text, were fetched from the production free-preview pages on 2026-12-02. Pass page and home wording is production wording (no prices, no claims added). The "listen" format appears only on বিচারক, as in production. Only these two editions have a preview in the prototype; other book pages show catalogue data and say the preview is not part of the prototype. Page copy I wrote that is not production wording: the small captions ("On the shelf · 16 editions. Choose a spine.", "Two ways to begin", "From the first page", "Elsewhere on the shelf", "Prototype state shown") and the "not part of this prototype" notes.

## Deviations from DESIGN.md that need owner approval

1. Palette: forest, walnut, ivory and brass replace Ivory / Dark Burgundy / Gold; burgundy and gold foil are not used.
2. The header is a forest band with a bookplate-framed logo; the baseline has the logo on paper with centre pill navigation.
3. Spine, catalogue-card, arch and bookplate motifs replace the baseline's folio, spine-accordion and specimen-card components.
4. Reader gains Lamp / Daylight / Night themes (baseline specifies none).
5. The logo sits on a visible ivory plate. Pixels are unmodified, but a plate behind a logo may not be acceptable branding.

## Critique and refinement passes (each re-rendered and viewed)

1. **Structure / IA.** First render overflowed horizontally (spine row wider than its column) and left the hero's right side empty. Moved the cover viewer beside the headline, made the wall full width with proportional spine widths; found and fixed spine custom properties set on the wrong element, which had stopped the spines filling the wall. Spines made taller after the title truncated.
2. **Typography / identity / emotion.** Real cover crops as spine emblems; richer hues from each cover; plank and shelf rules; essay section gets a drop cap, a marginal note and the Bengali excerpt beside the English; UI links no longer inherit the Bengali serif font.
3. **Responsive / accessibility.** Radio facet inputs were 1 px (flagged by the harness: nine targets under 24 px); each is now a full-size invisible control over its label. Duplicate "end of preview" text in the Bengali gate fixed. Mobile spine thumbnails no longer distort. Added `<link rel="icon">` (console error from the favicon 404), small 160 px cover renditions with `srcset`, small spine emblems, first four covers eager and the rest lazy.
4. **Generic-look hunt.** Replaced the flat brown-grey spines with hues from the covers; removed a repeated intro line on Pass; Pass terms are shown with the "Every offer shows its own terms" lead-in instead of a list that read as contradictory.

## Checks actually run (harness `tools/audit.js concept-a --lh`, Chromium, local server)

Per page at 1440, 390 and 320 px:

- axe-core (wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa tags): **0 violations** on all six pages at all three widths.
- Horizontal overflow: none at any width, and none with root font-size forced to 200 % at 1440.
- One `<h1>` per page, no images missing `alt`, none broken, no console errors, no requests outside the local server.
- Interactive targets under 24 px: none. Under 44 px at 390: none on any page (harness column `under44`).
- Keyboard: visible focus indicator on every tab stop tested (up to 40 stops per page, none without an outline of at least 2 px or a box-shadow). Reduced motion emulated at 1440: no running animation over 50 ms or infinite on any page.
- Manual keyboard path (Playwright): Tab nine times from load reaches the Selfish Giant spine, Enter opens its page, Tab reaches "Read the free preview", Enter opens the reader, Tab reaches "Reading comfort", Enter opens the panel; choosing Night and larger text works (22 px).
- By eye (screenshots): Bengali reader shapes conjuncts correctly at 21 px/2.0 and reads comfortably in a 44 rem page; 320 px reflow shows no horizontal scroll (index, library and Bengali reader checked).

Lighthouse (lab, simulated mobile throttling, local server with no compression or caching headers; scores vary by several points between runs, so treat as ranges):

| Page | Performance | Accessibility | Best practices | LCP | CLS | TBT |
|---|---|---|---|---|---|---|
| index.html | 0.85 | 1.00 | 1.00 | 3906 ms | 0 | 0 ms |
| library.html | 0.82 | 1.00 | 1.00 | 4578 ms | 0 | 0 ms |
| book.html | 0.85 | 1.00 | 1.00 | 4056 ms | 0 | 0 ms |
| pass.html | 0.99 | 1.00 | 1.00 | 1953 ms | 0 | 0 ms |
| reader.html | 0.96 | 1.00 | 1.00 | 2403 ms | 0.048 | 0 ms |
| reader-bn.html | 0.92 | 1.00 | 1.00 | 3005 ms | 0.009 | 0 ms |

Earlier runs of the same pages in this session ranged from 0.76 to 0.87 for library and 0.78 to 0.85 for index.

## Unresolved issues

- **LCP is above the 2.5 s target on four of six pages in lab runs** (index, library, book, reader-bn). FCP is about 2 s, dominated by render-blocking CSS and font requests on throttled lab conditions. Not fixed; a production build would inline critical CSS, compress, cache and serve modern image formats. No field data exists.
- Reader CLS 0.048 (below 0.1) from font swap; not eliminated.
- Not tested: screen readers, real 200 % browser zoom (approximated by font-size forcing), real devices, other browsers, Windows forced-colours, Bengali long-form reading beyond the preview, the comfort panel with a screen reader.
- The spine emblem crop is a 36 px square from the cover's upper area; for some covers it shows mostly texture. The wall depends on hover or focus for the cover viewer, which is not available on touch (mobile uses the stack instead; a tablet at 860 to 1100 px width gets the wall without hover).
- Spine titles are vertical text; Bengali vertical titles were checked by eye on the home screenshot at 1440 only.
- The "More filters" controls do not filter (layout only, labelled). The prototype has no Learn, Series, Vault, audio or real sign-in.
- Logo ivory plate and the full palette change need owner approval (above).
