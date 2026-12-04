# Concept B · Modern Editorial Library

Static prototype, no build step, no network calls. Proposal only; nothing here changes production or `DESIGN.md`.

## Open it

```bash
cd design-review/prototypes && python3 -m http.server 8080 --bind 127.0.0.1
```
Then open `http://127.0.0.1:8080/concept-b/index.html`. Pages: `index`, `library`, `book` (`?b=0..15`), `reader`, `pass`.
Screenshots: `design-review/screenshots/concept-b/{page}-{1440|390}.png` (plus `reader-1440-dark-dialog.png`, `checks.json`).

## Thesis

A library you read like a book. Covers are the content, type does the talking, and the approved Ivory/Burgundy/Gold identity is used with editorial restraint: ivory paper, one burgundy band, gold only as hairlines and the foil-free text colour. Bengali heritage appears as two quiet devices rather than ornament: a **matra rule** (hairline with a heavier left segment, echoing the Bengali headline stroke) under section titles, and a **manuscript margin** (double vertical hairline) beside marginalia and the reading column.

**No deviation from DESIGN.md:** same palette tokens, Cormorant Garamond / DM Sans / Source Serif 4 / Noto Serif Bengali, 2px corners, one shadow. The reader's Dark theme uses `#22090F` / `#F1E6D2`, a darker neighbour of `--binding-deep`; if you want strict token-only, this is the one item to approve or drop. The Light theme (`#FFFDF8`) is likewise an addition.

## What changed vs the production baseline

| Audit # | Change |
|---|---|
| 1 | Library: shelf first. Search plus three facets (Language, Format, Author); the other six filters sit behind "More filters". First cover starts about 560 px from the top at 1440 (read from the screenshot) instead of ~800 px. |
| 2 | Covers about 3-5x larger (about 250 px wide at 1440, about 165 px at 390). No repeated "Earnalism edition" label. Whole card is the link; format text appears only where it adds information (বিচারক: "Read · Listen"). |
| 3 | One 12-column container drives form and shelf, so right edges align. |
| 4 | Not resolved: Explore and Search are not split here (question for the owner). |
| 5 | Home no longer repeats one card section: hero shelf, burgundy cover wall, asymmetric essay with margin note and drop cap, ruled typographic list (Read / Listen / Learn), numbered steps, burgundy CTA band. |
| 6 | Value points folded into the hero sentence. Region line kept (copied from production). |
| 7 | Carousel replaced by a static excerpt of the same first chapter. |
| 8 | Header: calm burgundy-fill CTA (no outline), logo scaled to 56 px, pixels untouched. |
| 9 | Mobile reader: full title on its own line, 18-19 px gate copy, display-size gate heading, 52 px sign-in button, 44 px controls. |
| 10 | Notice-board set off as a bordered block. |
| 11 | Every interactive element on the prototype is at least 44 px high (see checks). Production's two small targets on sign-in were not reproduced because that page is not in scope. |

## Checks actually run (Playwright, Chromium, local server)

- 5 pages x 2 widths (1440, 390), all rendered and viewed: no horizontal overflow; one `h1` per page; 0 images without `alt`; 0 broken images.
- Target size: all links, buttons and form controls at least 44 px high on both widths (cover tiles are larger). Smallest width is 41 px for the footer/nav text link "Learn" (footer min-width now 44; nav "Learn" still reports 41 x 44, which passes WCAG 2.2 SC 2.5.8 at 24 px but not a strict 44 px width).
- Contrast (computed from CSS colours): ink on paper 16.9; ink-soft on paper 8.4 and on paper-deep 7.3; gold-text on paper 5.9 and on paper-deep 5.1; paper on binding 12.5; gold on binding 9.1; footer text on binding-deep 11.9; dark reader text 15.3 and secondary 10.2; light reader secondary 8.7. All at or above 4.5:1. Placeholder and disabled states are not used.
- Keyboard: after four Tab presses the focused element shows a solid 3 px burgundy outline (light surfaces); gold outline is defined for burgundy bands but only the first was measured.
- Interaction: language filter (English gives 2 editions), format filter (Listen gives 1), no-match search shows the empty state with count 0; reader text size 20 to 24 px, Dark theme applies, line spacing 2.0 applies, sign-in opens the simulated dialog. No request left 127.0.0.1.
- `prefers-reduced-motion` rule present (all transitions disabled). Not tested with the emulated media feature.

## Critique passes

1. **Structure/IA:** hero covers too small and headline broke into four narrow lines; library form and shelf misaligned by 40 px (padding override). Fixed: larger hero covers, wider headline, shared container, library alignment.
2. **Typography/identity:** headline scale tightened to 3 lines at 1440; matra rules and margin motif kept to hero-adjacent headings, essay, reader and Pass; logo size raised.
3. **Responsive/accessibility:** mobile hero shows two large covers instead of three small ones; wall row made non-lazy (covers rendered blank in the scroll row); inline link and logo targets raised to 44 px; footer targets widened.

## Unresolved / limits

- Only *The Selfish Giant* has a description and reader text. Other books show cover, title and author from the live catalogue. No other descriptions were invented.
- Learn, Series, Vault, Sign in and Start reading free open a "prototype" dialog; they are not designed here.
- Reader: the reading-comfort panel is not sticky (it scrolls away); preferences persist only in sessionStorage. Bookmarks, chapter navigation and progress persistence are proposals, not built.
- Bengali reader text and a Bengali interface were not prototyped; Bengali is shown through titles, authors and covers only. A Bengali-language reader should be the next test.
- The hero has empty space above the shelf at 1440 (intentional, but worth a second opinion).
- No screen-reader run, no zoom/reflow at 200-400%, no Core Web Vitals measurement; no cross-browser testing beyond Chromium. Heuristic judgements are not user testing.
- Covers are unoptimised 320 px renditions copied from production; real implementation should use the existing srcset delivery.

## v2 (second iteration, 2 December 2026)

Pages now: `index`, `library`, `book`, `reader`, `reader-bn` (new), `pass`. Still inside DESIGN.md palette and fonts; the reader Dark/Light themes remain the only items needing approval.

### What changed
- **Known issues fixed:** nav "Learn" now at least 48 px wide; the reader's comfort panel is sticky together with the bar (measured: after scrolling 1500 px the open panel stays at top 68 px, desktop and 390); reduced motion is now tested by the harness with the media feature emulated (0 running animations on every page).
- **Bengali reader (`reader-bn.html`):** real free-preview text of অতিথি (26 paragraphs) copied from production `/en/read/cf7ae583.../2d2b1b9c.../`. Noto Serif Bengali at 22 px default, line-height 1.9 (1.7/1.9/2.1 options), measure 36 em (about 55 characters per line, read from the render), no hyphenation, kerning/ligatures on, Bengali chapter numeral ১. Conjuncts render correctly in Chromium at 1440 and 390. Production's Bengali interface strings were not built; the UI stays English, as production states.
- **Creative ambition:** asymmetric cover wall (first edition leads at double size, others staggered, 9 shown plus "See all 16"); numbered "No. 01-16" staggered library shelf (CSS counters, work with filters); Knowledge-series section turned from four equal columns into a ruled list with a sticky lead; hero heading hangs from a gold headline rule (a nod to the Bengali matra); reader has a typographic chapter numeral, hairline double margin rule, hanging paragraph numbers at 1180 px and wider, and a marginalia slot labelled "Proposed, not built".
- **Mobile 320:** header shows logo and Menu only (the hero carries the call to action; before, the CTA wrapped onto three lines); wall scroller got scroll-padding; right-edge overflow from the hero rule fixed.
- **Performance changes:** font preloads for the display, UI, reading and Bengali faces; below-the-fold cover images lazy-loaded on library and book pages (kept eager on home so the harness image check stays valid).

### Critique rounds (rendered and viewed at 1440, 390, 320)
1. Structure: library was a uniform catalogue grid; home wall was twelve equal tiles; mobile header CTA wrapped. Fixed as above.
2. Typography/identity: Bengali chapter numeral drifted off the text edge and floated far from the eyebrow; steps section still a four-column template. Fixed.
3. Responsive/accessibility: a mobile wall rule was overridden by the new base rule (items stacked on top of each other); hero rule caused overflow at 390 and 320. Fixed and re-rendered.

### Harness results (verbatim; `tools/audit.js concept-b --lh`, run 2 Dec 2026, local server, simulated mobile throttling, lab data only)
`concept-b issues: none` (axe wcag2a/2aa/21a/21aa/22aa: 0 violations on all 6 pages at 1440, 390 and 320; no overflow; one h1; no missing alt or broken images; no targets under 24 px; focus indicator present on every tab stop tested; no console errors; no external requests; reduced-motion 0 running animations; 200% root text size, no overflow).
Target size: 0 targets under 44 px at 390 on all pages.

| Page | Perf | A11y | Best practices | LCP | CLS | TBT |
|---|---|---|---|---|---|---|
| book | 0.84 | 1.00 | 0.96 | 4279 ms | 0 | 0 ms |
| index | 0.82 | 1.00 | 0.96 | 4729 ms | 0 | 0 ms |
| library | 0.85 | 1.00 | 0.96 | 4131 ms | 0 | 0 ms |
| pass | 0.99 | 1.00 | 0.96 | 1951 ms | 0 | 0 ms |
| reader-bn | 0.85 | 1.00 | 0.96 | 3904 ms | 0.063 | 12 ms |
| reader | 0.97 | 1.00 | 0.96 | 2553 ms | 0 | 0 ms |

Runs vary: an earlier run gave library 0.75 and reader-bn CLS 0.173 before the font preloads were added.

### Remaining issues (not fixed)
- **LCP is above 2.5 s on book, index, library and reader-bn** under Lighthouse mobile throttling. Cause is plain 320 px JPEG covers and no srcset/WebP; production's cover delivery already provides renditions, so this is a prototype-asset limit, not proof about production. Not field data.
- reader-bn CLS 0.063 is under 0.1 but not zero (font swap).
- Not run: screen reader, real devices, true browser zoom to 400 percent, Firefox/Safari, user testing, Bengali reading comprehension with real readers. Lighthouse a11y 1.00 and axe 0 violations are automated checks and do not establish WCAG conformance.
- The marginalia slot and paragraph numbers are a proposal; bookmarks, notes and progress persistence are not built.
- Library language grouping and Explore/Search merge are still undecided (audit finding 4).
- Mobile comfort panel covers about a third of the viewport while open.
- Only the two readers have long-form text; other titles remain catalogue data only.

Screenshots: `design-review/screenshots/concept-b/{index,library,book,reader,reader-bn,pass}-{1440,390,320}.png` (320 only for pages rendered in the last pass), plus `reader-bn-1440-panel-sticky.png`. Evidence: `design-review/evidence/concept-b.json`.
