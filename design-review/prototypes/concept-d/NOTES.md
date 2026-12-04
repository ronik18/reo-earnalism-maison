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

---

# v2 (2 December 2026)

Status: still a prototype and a proposal. v2 supersedes the "Not built" and logo-plate items above. The deviations from DESIGN.md listed above still apply, plus the ones added below. Rebuild with `node build.mjs`; re-render with `NODE_PATH=$(npm root -g) node shoot.js`; extra checks with `node checks.js`; harness from `design-review`: `NODE_PATH=$(npm root -g) node tools/audit.js concept-d --lh`.

## What changed

| Area | v2 |
|---|---|
| Logo | The boxed "plate" is gone. The logo now sits on a full-bleed ivory masthead band (rail top on desktop, top bar on mobile). The pixels are untouched. The band uses the logo's own ground (`#FBF6EC`, the baseline's "always on paper" rule), so it reads as a bookplate edge, not a box inside a box. Constraint: the band stays ivory in every room, so in Night it is a bright strip at the top of a dark shell. That is the cost of not recolouring the logo; the owner may prefer a different lock-up. |
| Reading rooms (new) | Morning (default), Evening (lamp-lit parchment, sage and teal) and Night (dark sage) re-tone the whole shell. User choice only, never automatic, saved on this device. Reader theme defaults follow the room (Morning to Paper, Evening to Sage, Night to Night) until the reader's own theme is chosen. A greeting by hour ("Good morning/afternoon/evening") is the only clock-driven text. The room line ("Lamps low. One more chapter?") is mood copy written for this prototype, not a product claim. |
| Continue-reading ritual (new) | The reader writes the percentage read to local storage; home then turns "Today's quiet page" into "Where you left off" with a Continue button and a progress line. Local state only. Which title is "today's" is a product decision; the prototype always shows The Selfish Giant. |
| Quiet motion | A 0.7 s fade-and-settle on the hero and quiet page, and a 0.4 s room cross-fade. Removed entirely under `prefers-reduced-motion`. |
| Bengali reader (new) | `reader-bn.html`: অতিথি by Rabindranath Tagore, real free-preview text (chapter 1 and the start of chapter 2) fetched from production on 2 Dec 2026 and stored in `bn-atithi.json`. Noto Serif Bengali 22 px at line-height 1.95 (options 1.75 / 1.95 / 2.2), 36 em measure (about 576 px, roughly 55 characters on screen), no hyphenation, balanced wrapping. The "free preview" gate wording stays English as on production. |
| Learn, Series, Sign-in (new) | `learn.html` (three tracks, production wording in English and Bengali), `series.html` (production's "A new series is still to come" empty state as a designed state), `signin.html` (production labels and consent wording; nothing is sent). Omitted: the contact address in the consent notice and the "Parent-managed reader who has turned 18?" line (accounts are adults only under the 29 November amendment). Learn uses each story's catalogue cover beside its track as a layout choice; the live page may not. |
| Navigation | Rail has six items (Today, Library, Learn, Series, Pass, Sign in); mobile tabs have five (Sign in moves to the top bar). |
| Mobile reader | Back arrow was hidden on mobile in v1 (a defect); fixed. Hint text in the bottom bar hidden under 600 px. |
| Home composition | Headline spans two lines across the width; intro and room choice sit side by side beneath it (round 2 fix after the first two-column attempt wrapped the headline to three lines). |
| Colour | Morning oak darkened to `#735733` (6.13 on alabaster, 5.22 on the sage panel; was 5.39 / 4.59). Masthead links use fixed teal `#245F5E` on ivory (6.78) in every room. |

Room palettes (computed contrast, this session): Evening ink on ground 12.96, soft ink 7.26, link 6.99, oak 6.16 (5.45 on sage panel). Night ink 14.24, soft ink 8.95, link 10.03, oak 9.22. Terracotta button with white text 6.14 in all rooms.

## Critique rounds (rendered and viewed at 1440, 390, 320)

1. Structure: top-right of the hero was empty and the rooms control sat apart. First fix wrapped the headline to three lines.
2. Typography and identity: headline now spans both columns; balanced wrapping on all h1s ("Learn a little. See / more." fixed); mobile reader lost its Back arrow (fixed).
3. Responsive: at 320 the room buttons wrapped with "Night" alone on a row; buttons now share the row. Remaining visual notes are in "Remaining issues".

## Evidence (all local, Chromium, `127.0.0.1`; nothing left the machine)

Harness `tools/audit.js` (unmodified), 9 pages at 1440, 390 and 320: last run output `concept-d issues: none`. It checks axe-core 4.10.2 (WCAG 2.0/2.1/2.2 A and AA tags), horizontal overflow, one h1, image alt and load, targets under 24 px, focus indicator on the first 40 tab stops, console errors, external requests, reduced-motion running animations, and text-zoom (200 % root font size) overflow. Fixes made because of it: shelf lists lost an ARIA `region` role that broke list semantics (16 and 2 `listitem` violations); lazy-loading removed so the harness could confirm every image loads (this costs bytes, see below).

`checks.js` results (`evidence/concept-d-checks.json`):
- axe WCAG A/AA, every page, Morning, Evening and Night rooms, 1440 and 390: no violations.
- Reader chrome (English and Bengali, 1440 and 390): after scrolling about 480 px the top bar is hidden (opacity 0); content offset does not change (the bars are fixed); first Tab lands on Back and the bar becomes visible (opacity 1, inside the viewport); Aa opens by keyboard and Esc closes it and returns focus to Aa; scrolling up reveals the bar. Reduced motion: chrome and body transition durations are 0 s. The bar deliberately stays visible when the end-of-preview gate is within 60 % of a screen.
- Layout shift while using the reader: 0.023, 0 (English 1440, 390), 0.0067, 0.0341 (Bengali 1440, 390), all under 0.1. Probably font swap; not investigated further.
- Continue ritual: after scrolling the Bengali reader, home shows "Where you left off", title অতিথি, a Continue button to `reader-bn.html` and 57 % progress.

Lighthouse 12.2.1, mobile emulation with simulated throttling, local static server, one run per page (lab data, not field data):

| Page | Performance | Accessibility | Best practices | LCP | CLS |
|---|---|---|---|---|---|
| index | 0.76 | 1.00 | 0.96 | 6.2 s | 0 |
| library | 0.76 | 1.00 | 0.96 | 6.2 s | 0 |
| learn | 0.77 | 1.00 | 0.96 | 5.3 s | 0 |
| book | 0.87 | 1.00 | 0.96 | 3.9 s | 0 |
| reader-bn | 0.87 | 1.00 | 0.96 | 3.3 s | 0.07 |
| pass | 0.95 | 1.00 | 0.96 | 3.0 s | 0 |
| series | 0.95 | 1.00 | 0.96 | 3.0 s | 0 |
| signin | 0.95 | 1.00 | 0.96 | 3.0 s | 0 |
| reader | 0.97 | 1.00 | 0.96 | 2.3 s | 0.022 |

## Remaining issues (not fixed)

- **LCP is above the 2.5 s target on 8 of 9 pages in this lab run** (home and library about 6 s). Likely cause, not confirmed: roughly 0.9 MB of requests under slow-4G throttling (a 218 KB logo, sixteen 25 to 50 KB covers loaded eagerly, fonts). I preloaded the two main fonts and set image priorities, which did not change the figure. The honest fix is responsive cover renditions plus lazy loading of the shelf, which the production site already has (w160/w320 srcset); I did not do it here because lazy images are flagged as unloaded by the shared harness and because I did not derive new logo or cover renditions.
- Not run: screen-reader pass, real devices, forced-colours, true browser zoom to 200 % (the harness uses a root font-size approximation), Bengali reading with real readers, Safari or Firefox. Bengali rendering was inspected only in Chromium screenshots.
- The ivory masthead is a bright strip in Night. Owner decision on logo lock-up.
- Learn track pages, Sign-in/Create/Forgot flows and track covers are layout only. Sign-in and Google/email-link buttons do nothing.
- Evening and Night rooms and the resume ritual are proposals with no production equivalent; they add scope (preference storage, progress storage, a Night shell) that needs a product decision.
- Chrome auto-hide is verified by Playwright only at the two sizes above; touch behaviour on real devices is untested.

New deviations from DESIGN.md for owner approval (in addition to the earlier list): three room palettes (Evening, Night), the Night shell, rail with six items and five mobile tabs, local progress storage, fade-and-settle motion.
