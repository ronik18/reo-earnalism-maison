# Concept D · Intellectual Sanctuary

Status: prototype, proposal only. It changes nothing in production or in the Maison app. **It deviates from DESIGN.md and needs owner approval before any of it is adopted.**

## Open it

```bash
cd design-review/prototypes && python3 -m http.server 8765 --bind 127.0.0.1
# then http://127.0.0.1:8765/concept-d/index.html
```

Pages: `index.html` (home), `library.html`, `book.html` (The Selfish Giant; `?id=N` for other titles shows only catalogue data), `reader.html`, `pass.html`. `build.mjs` regenerates the HTML (`node build.mjs`). Screenshots: `../../screenshots/concept-d/{page}-{1440|390}.png` plus `reader-panel-night-1440.png` (Aa panel open, Night page, 24 px, Airy).

## Thesis

A place to sit down in, not a shop window. One quiet page a day, large covers, little chrome. Navigation lives in a left rail on desktop (bottom tabs on mobile) so the page itself is free for books. In the reader the controls fade away; the text does the work.

## Palette (computed WCAG 2.x contrast; script run in this session)

| Role | Value | Pair checked | Ratio |
|---|---|---|---|
| Alabaster surface | `#F7F5EF` | ink `#1E2926` on it | 13.76 |
| Ink-soft | `#47544F` | on alabaster / sage-tint / linen | 7.27 / 6.19 / 6.60 |
| Sage tint panel | `#DDE6D9` | ink on it | 11.71 |
| Linen (rail, invite) | `#EEEADF` | ink-soft on it | 6.60 |
| Terracotta (the only primary action) | `#A2452A` | white text | 6.14 (hover `#843720`: 8.24) |
| Muted teal (links, focus) | `#245F5E` | on alabaster / sage-tint | 6.70 / 5.71 |
| Oak (eyebrows) | `#7D5F3B` | on alabaster / sage-tint | 5.39 / 4.59 (passes AA, little margin) |
| Sage (tick marks) | `#3F5E4C` | non-text vs alabaster | 6.60 |
| Input border | `#8E8573` | non-text vs field | 3.53 |
| Oak line (decorative rules only) | `#CDBB9C` | vs alabaster | 1.72, so never used to carry information |
| Sage reading theme | `#1B2622` on `#E3EAE0` | text / soft text | 12.70 / 7.33 |
| Night reading theme | `#E6E9E3` on `#151B19` | text / soft / link & focus `#8FD0CC` | 14.24 / 8.56 / 10.03 |

Type: the baseline's self-hosted OFL families only (Cormorant Garamond, DM Sans, Source Serif 4, Noto Serif/Sans Bengali), so no new font licensing. Bengali titles use Noto Serif Bengali at line-height 1.5–1.6.

## What changed vs the baseline, and why

Finding numbers refer to `../../01-production-ui-audit.md`.

| Audit finding | Concept D response |
|---|---|
| 1 Explore opens on a 12-field form | Library opens with search plus three facets (Language, Format, Access). The other eight are behind "More filters". Books are visible without scrolling past a form. |
| 2 Covers tiny, repeated "EARNALISM EDITION" and "Read" on every card | Covers are 184–208 px wide on the shelf, no repeated labels; a note appears only where it differs ("Read and listen" on বিচারক). Whole row or card is the link. |
| 3 Form and grid do not share an edge | One content column; finder, groups and footer share both edges. |
| 4 Explore and Search look identical | One Library destination with the search box inside it; rail keeps a "Search the library" link. Needs product confirmation. |
| 5 Five repeated card sections on home | Five different compositions: statement, sage focal panel, horizontal shelf, typographic hairline columns, linen invitation band. No card grid. |
| 6 Value-prop icon strip is faint | The three propositions are the h1 sentence and the "Three ways in" columns, in display type. |
| 7 Carousel hides content | Replaced by one "Today's quiet page" focal block plus a native-scroll shelf (arrow buttons are optional; keyboard and touch scroll work). |
| 9 Mobile gate small and grey, title truncated | Gate is a bordered block with display-size heading, 18 px copy and one button. Title is shown in the top bar and again as the h1. |
| 10 Notice-board lost its typography | Set off as a centred block with hairlines. |
| 11 Small targets | All interactive targets measured at 44 px or more (see checks). |

## Deviations from DESIGN.md that need owner approval

1. Palette: alabaster, sage, muted teal, oak and a terracotta primary action replace Ivory / Dark Burgundy / Gold. The burgundy binding band and gold foil are not used.
2. Navigation model: left rail (desktop) and bottom tab bar (mobile) replace the header with centre pill navigation.
3. Shape: 4 px buttons, square panels, no 999 px pills. The baseline allows pills only for toggles, so this mostly follows it, but the 14 px folio and media frames are not used.
4. No sweeping burgundy band between sections, and no gold-foil "one sculpted mark per view".
5. The logo is unmodified and sits on an ivory plate (`#FBF6EC`) so its pixels are never recoloured. The plate is a visible rectangle in the rail; this may not be acceptable branding-wise.
6. Reading themes Paper / Sage / Night, line spacing Snug / Easy / Airy and text size 16–30 px are proposed reader features, not existing ones.

## Checks run (Playwright / Chromium, 1440 and 390, this session)

| Check | Result |
|---|---|
| Horizontal overflow, 5 pages × 2 widths | none |
| One `<h1>` per page | pass, 10 of 10 |
| Images without `alt` | 0 |
| Console errors / failed requests while loading | none |
| Touch targets under 44 px (links, buttons, inputs, summary; radio inputs excluded because their 44 px label is the target) | 0 after one fix (footer "Terms" was 42 px wide) |
| Keyboard focus visible (first six tab stops on home) | 3 px outline on each |
| Reader: Aa panel opens; A+ twice → 24 px; Airy → line-height 46.8 px; Night theme applied; Esc closes panel and returns focus to Aa | pass |
| Library: English → 2 editions; Read and listen → 1; nonsense search → 0 and empty message shown | pass |
| `book.html?id=3` shows Bengali title | pass |
| Contrast pairs | table above |

## Not checked or unresolved

- Not run: screen-reader pass, real-device touch, Lighthouse/Core Web Vitals, forced-colours mode, 200 % zoom, Bengali long-form reading (the reader sample is English only), reduced-motion behaviour beyond the CSS rule being present.
- Chrome auto-hide in the reader is exercised only by code reading and one panel interaction, not by an automated scroll test. Tapping the text toggles it; focus always reveals it.
- Fixed bars are made static in full-page screenshots, so those images show the reader's bottom bar and the mobile tab bar at the end of the page, not pinned to the screen.
- Opening line of The Selfish Giant is the production text "EVERY afternoon"; it is shown with the first word in letterspaced capitals because Source Serif 4 (as subset here) has no real small-caps feature.
- The Access filter's "Free preview" option and the "More filters" disclosure fields are layout only; the production Access options are not known. Only Language, Format, Author and the search box filter results.
- Learn / Series and sign-in are not built. Pass page uses only wording from production; its "not on sale in your country" state is what the live site showed on 2 Dec 2026.
- The oak eyebrow on the sage panel (4.59:1) clears AA by a small margin; darken `--oak` slightly if the panel colour changes.
- The rail logo plate is a visible box; a refined logo treatment needs the owner's decision.
- Only English text and the 16 production covers were used; no new artwork, copy claims, testimonials, statistics or prices.
