# Concept C · The Bengal Literary Renaissance

Status: prototype, proposal only. Nothing here touches production or the Maison app. **It departs from DESIGN.md in a few places and needs owner approval before any of it is adopted** (see "Deviations").

## Open it

```bash
cd design-review/prototypes && python3 -m http.server 8765 --bind 127.0.0.1
# then http://127.0.0.1:8765/concept-c/index.html
```

Pages: `index`, `library`, `book` (আপদ), `book-en` (The Selfish Giant), `reader` (Bengali), `reader-en`, `pass`. Other titles open `book.html?id=N` with catalogue data only. `python3 build.py` regenerates the pages from `source-texts.json` and `../shared/books.json`. Screenshots: `../../screenshots/concept-c/`.

## Thesis

Bengali is the first typographic line, English the gloss. Every page is laid out like a manuscript leaf: a ruled margin column carrying Bengali numerals and small notes, a main column for the work, and fine ruled lines instead of boxes and cards. Burgundy and brass stay (they are the approved identity); a deep peacock teal replaces the second burgundy band and carries links and focus, which follows the existing Peacock Crest theme in `static/maison/peacock`.

## Signature ideas

1. **Bengali-first hierarchy.** Bengali titles and author names are the large line on shelves, cards, the book spread and the reader. English titles sit in Cormorant at the same weight, never smaller than the Bengali.
2. **The margin.** Home, library and pass sections use a ruled left margin with a Bengali numeral (১, ২, ১৬) and a short label. In the reader the margin holds title, progress and a "Margin note" form, and pinned notes appear in a right margin column beside their paragraph (on narrow screens they drop under it).
3. **Spread-style book page.** A two-leaf spread: cover on the left leaf with its folio line, title, description and facts on the right leaf, divided by a hairline gutter. It stacks on mobile.
4. **Hero Bengali strip.** Five real Bengali titles set as a typographic line of links under the call to action. It gives the first screen Bengali presence without inventing copy.
5. **Reader for long Bengali.** 22 px Noto Serif Bengali at 1.95 line-height, a 30 em measure (measured 54 characters per line on the first paragraph at 1440), a Reading comfort panel (text size, three line spacings, Parchment / White / Lamp), margin notes, and the "TRESPASSERS / WILL BE / PROSECUTED" sign set off as a notice in the English reader.
6. **Interface-language toggle (EN / বাং).** Swaps short interface labels only (navigation, main buttons, library headings). Body copy and the page lede stay English. **The Bengali labels are my own unreviewed wording and need a native-speaker review before use.**
7. **Linework, not stock motif.** One small lozenge on a ruled line under display headings. No mandala, alpona or border clichés.

## Palette (computed WCAG 2.x contrast)

| Role | Pair | Ratio |
|---|---|---|
| Ink on parchment | `#2A1519` on `#F4ECDD` | 14.67 |
| Soft ink on parchment | `#574247` on `#F4ECDD` | 7.86 |
| Soft ink on raised paper | `#574247` on `#FBF6EA` | 8.56 |
| Brass eyebrow text on parchment | `#7A5A1E` on `#F4ECDD` | 5.41 |
| Teal link on parchment | `#1B5256` on `#F4ECDD` | 7.49 |
| Burgundy on parchment | `#6B1D2E` on `#F4ECDD` | 9.72 |
| Button text on burgundy | `#FBF6EA` on `#6B1D2E` | 10.58 |
| Dark-band button (burgundy-deep on brass-light) | `#3A0C18` on `#E3CB8D` | 10.59 |
| Band text on teal-deep | `#FBF6EA` on `#0E373B` | 11.96 |
| Brass-light eyebrow on teal-deep | `#E3CB8D` on `#0E373B` | 8.10 |
| Footer base text on burgundy-deep | `#E9DCC3` on `#3A0C18` | 12.43 |
| Footer headings on burgundy-deep | `#E3CB8D` on `#3A0C18` | 10.59 |
| Control border on raised paper (non-text) | `#80704A` on `#FBF6EA` | 4.49 |
| Focus ring, light pages (non-text) | `#1B5256` on `#F4ECDD` | 7.49 |
| Focus ring, dark bands (non-text) | `#E3CB8D` on `#0E373B` | 8.10 |
| Lamp theme text / soft | `#EFE6D6`, `#CDBFB0` on `#1D1519` | 14.45 / 9.95 |
| White theme text / soft | `#1E1416`, `#4F3F43` on `#FFFFFF` | 18.00 / 9.88 |
| Hairline rules `#BFAB84` on parchment | decorative only, never carries information | 1.91 |

Fonts: the baseline's self-hosted OFL set (Cormorant Garamond, DM Sans, Source Serif 4, Noto Serif/Sans Bengali). No new font licensing. The logo is used unmodified on parchment (it is transparent).

## Audit findings addressed (from `../../01-production-ui-audit.md`)

| Finding | Response |
|---|---|
| 1 Explore opens on a 12-field form | Search plus Language, Format, Author; the other seven fields sit in "More filters" (marked layout-only). |
| 2 Tiny covers, repeated label and button | Covers 190–230 px wide on shelves, no repeated labels; the card is the link. |
| 3 Form and grid do not share an edge | One main column inside the margin grid. |
| 5 Five identical sections on home | Hero with figure, ruled excerpt, staggered shelf, ruled list of verbs, teal band. |
| 6 Faint value strip | Folded into the lede and the three verbs. |
| 7 Carousel | Removed; one excerpt block plus a visible shelf. |
| 9 Mobile gate | Gate is a ruled block with 2 rem heading and 18 px copy; the title is in the bar and the side column. |
| 10 Notice-board | Set off in a double-ruled notice in the English reader. |
| 11 Small targets | Harness reports none under 24 px; interactive controls are built at 44 px. |

## Deviations from DESIGN.md that need owner approval

1. Parchment `#F4ECDD` replaces Ivory `#FBF6EC` as the page colour (Ivory is kept as the raised surface).
2. Peacock teal (`#1B5256`, `#0E373B`) for links, focus ring and the closing band instead of burgundy bands.
3. The margin-column page grid and Bengali-numeral labels.
4. Reader themes Parchment / White / Lamp (the Lamp and White themes are new).
5. Interface-language toggle (labels need review).
6. Buttons and panels use 2 px corners; no 14 px frames.

## Checks actually run

`tools/audit.js concept-c --lh` against a local server, 7 pages x 3 widths (1440, 390, 320), output in `../../evidence/concept-c.json`:

- axe-core 4.10.2, tags wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa: **no violations** on any page at any width.
- Horizontal overflow: none at 1440, 390 or 320. Text zoom approximated at 200 % root font size at 1440: no overflow.
- One `<h1>` per page, no image missing `alt`, no broken image, no console errors, no external requests during page load.
- Targets under 24 px: none. Focus indicator on the first 40 Tab stops of each page: all visible.
- Reduced-motion emulation: no running animations.
- Lighthouse 12.2.1, local server, simulated mobile throttling (lab data only, not field data):

| Page | Performance | Accessibility | Best practices | LCP | CLS |
|---|---|---|---|---|---|
| index | 0.85 | 1.00 | 0.96 | 4130 ms | 0.024 |
| library | 0.84 | 1.00 | 0.96 | 4288 ms | 0 |
| book | 0.94 | 1.00 | 0.96 | 3003 ms | 0 |
| book-en | 0.89 | 1.00 | 0.96 | 3608 ms | 0 |
| reader | 0.93 | 1.00 | 0.96 | 2855 ms | 0 |
| reader-en | 0.97 | 1.00 | 0.96 | 2553 ms | 0.011 |
| pass | 0.97 | 1.00 | 0.96 | 2477 ms | 0 |

Also by hand: Bengali interface mode on home and library passes axe with no violations (screenshot `index-1440-bn-mode-viewport.png`); keyboard-only path from home to the reader works in 18 Tab presses; Bengali conjuncts (ক্ষু, শ্চ, গ্ব) rendered correctly in the shots I looked at; 320 px reflow viewed on reader and library.

## Critique passes

1. Structure and IA: fixed cropped covers (a `height` attribute overrode the aspect ratio), moved reader controls into a Reading comfort dropdown (the always-visible bar took four lines on mobile), folded margin notes into a disclosure on narrow screens, hid the library margin text on mobile.
2. Typography and identity: added the Bengali title strip, ornament rule, larger excerpt; fixed Bengali-mode headings (UI sans at display size with 1.75 line height).
3. Responsive and accessibility: narrowed the Bengali measure from 63 to 54 characters per line, replaced the CSS `@import` with link and preload for fonts (LCP and CLS improved; reader-en CLS 0.289 became 0.011), fixed a wrapping inline-flex link, a missing reader h1.
4. "Anything generic" pass: removed the card look from the library and home verb list; the pass page is still plain (see below).

## Unresolved

- **LCP is above 2.5 s in the lab on index, library, book and book-en (2.5 to 4.3 s).** The covers are the shared 320 x 480 JPEGs at about 50 KB each; no smaller renditions were made. Real field data and a CDN would differ.
- The pass page is a statement plus ruled list with a large empty right half. It is faithful to production wording but is the weakest screen.
- Library and home both rely on a cover grid; the library is a conventional grid with group headings.
- Only the first lede line and short labels are translated in Bengali mode; native-speaker review is required for all Bengali interface text.
- The spread's "Also on the shelf" link and the margin note pinning are simple prototypes; pinned notes are lost on reload.
- Not run: screen reader, real device, 200 % browser zoom (approximated only), Lighthouse on field data, any browser other than Chromium, Bengali long-form reading with real readers.
- Only আপদ and The Selfish Giant have description and reader text; other titles show catalogue data only. The Hungry Stone and Selfish Giant covers are the only English covers.
- Text taken from production: the আপদ preview (about 5,700 characters) and the Selfish Giant preview, both public-domain free previews. No translations, blurbs, prices or statistics were invented.
