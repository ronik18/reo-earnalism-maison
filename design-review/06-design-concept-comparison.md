# 06 · Concept comparison and recommendation (four concepts, measured)

Updated 2026-12-02. Scores are expert judgements on the brief's weights, informed by measurements. They are not user-test results. **No concept reaches 90, and the evidence does not support claiming it** (see "Why not 90").

| Category (weight) | Production | A Athenaeum | B Editorial | C Bengal | D Sanctuary | B+F |
|---|---|---|---|---|---|---|
| Visual sophistication (15) | 6 | 8.5 | 8 | 8.5 | 8 | 8.5 |
| Brand identity and originality (15) | 6 | 8.5 | 7.5 | 9 | 7.5 | 8 |
| Usability and navigation (15) | 5 | 8 | 8.5 | 8 | 8 | 8.5 |
| Reading and typography (15) | 6 | 8 | 8.5 | 8.5 | 8 | 8 |
| Mobile and responsive (10) | 6 | 8 | 8 | 8 | 8 | 8 |
| Accessibility (10) | 5 | 8.5 | 8.5 | 8.5 | 8.5 | 8 |
| Trust and conversion clarity (10) | 6 | 7 | 8.5 | 7 | 7 | 8.5 |
| Performance and feasibility (10) | 7 | 6 | 6.5 | 6.5 | 6 | 6.5 |
| **Weighted /100** | **58.5** | **79.0** | **80.2** | **81.0** | **76.8** | **80.5** |

**B+F (added 2026-12-03, owner's chosen direction)** is scored by the same judge on the same weights, so it is not independent of the builder. It first scored 79.5; after the Book and Pass pages were rebuilt in B+F it scores **80.5**, level with B (80.2) within the noise of an expert judgement. The differences from B are:
- Reading and typography 8 (B 8.5): the 3D paperback reader is less comfortable for long reading than plain scrolling (small two-page spreads), its text is an excerpt typed from memory, and Bengali text in the 3D reader is untested. A plain scroll view is offered as the alternative.
- Accessibility 8 (B 8.5): axe finds 0 violations and Lighthouse accessibility is 1.00, and the book has keyboard, slider and button controls, but the 3D stage is hidden from assistive technology and replaced by a note pointing to the scroll view. No screen-reader test was done.
- Trust and conversion clarity 8.5 (B 8.5; was 7.5 before the rebuild): the Book and Pass pages are rebuilt in B+F with B's content and copy unchanged, library and home cards open the Book page, the Book page offers Read, Listen and Watch where the title has them, and Pass is in the navigation. The Pass page still states that the Pass is not on sale in the visitor's country, and no prices or offers are shown, as in B.
- Visual sophistication 8.5 (B 8): bookcloth, gilt frame, foil bookmarks, paper texture and the 3D reader add craft and keep the approved palette.
- Brand identity 8 (B 7.5): a physical-book identity within Ivory, Burgundy and Gold. Held at 8 because the texture, 3D reader and foil details are departures from DESIGN.md that need owner approval.
- Performance and feasibility 6.5 (same as B): home LCP 3.0 s, library 3.16 s and book 2.63 s are improved but over 2.5 s (pass 1.73 s is under), page-turn smoothness is good in the lab (8 of 294 slow frames), but real-device behaviour of the CSS 3D reader is untested.
Listen and Watch are not separately scored; their playback is simulated. Concepts E, F and G are not scored.

Production's performance score is not measured here; its other scores rest on the partial review in 01.

## Measured evidence (tools/audit.js, tools/imgcheck.js; evidence/*.json)
Local lab, loopback server, no compression, Lighthouse simulated slow-4G mobile. Not field data.
- axe-core WCAG 2.2 A/AA: 0 violations on every page of all four concepts at 1440, 390 and 320 px.
- No horizontal overflow (also at 200% text), one h1 per page, no target under 24 px, visible focus indicator on all tab stops tested, reduced-motion respected, no console errors, no external requests.
- All 342 images load on scroll with zero failed requests. Some lazy images never load because they are hidden by design (B's cover wall items 9+) or sit in a horizontal shelf (D); the harness's broken-image rule was tightened to count only failed loads (documented in tools/audit.js).
- Lighthouse accessibility 1.00 on every page. Performance 0.80 to 1.00.
- LCP in seconds, latest single run after the font trim (Source Serif 4 now loads on reader pages only; target 2.5 s; noisy, see below):

| Page | A | B | C | D |
|---|---|---|---|---|
| Home | 2.9 | 4.7 | 3.2 | 2.9 |
| Library | 3.6 | 4.0 | 3.7 | 2.9 |
| Book | 2.7 | 2.9 | 2.9 / 2.7 (en) | 2.3 |
| Pass | 1.9 | 1.9 | 2.4 | 2.0 |
| Reader | 2.4 / 2.9 (bn) | 2.6 / 3.8 (bn) | 2.6 (en) / 2.9 (bn) | 2.4 / 3.3 (bn) |

Lighthouse performance score per page: A 0.90 to 1.00, B 0.82 to 1.00, C 0.88 to 0.98, D 0.87 to 0.99. Reader CLS is at most 0.07 (D, Bengali; A English 0.048, B Bengali 0.063), below the 0.1 "good" line; every other page is 0.
Only D's book page (2.3 s) and the Pass pages are under 2.5 s in this run. B's home (4.7 s) is the weakest and has not been investigated further. These are single runs, so no page can be called a confirmed pass or fail.

Resolved: C's reader layout shift (0.285 in one Lighthouse run) came from a script collapsing the notes drawer after first paint on mobile. The drawer state is now set during parsing; Lighthouse CLS is 0 on both readers and a throttled-browser measurement gives 0.006 (English) and 0.013 (Bengali) on mobile.

Cover optimisation, CSS inlining and the approved 560 px logo rendition (36 KB instead of 138 KB, applied to all concepts) each moved LCP by roughly 0 to 0.5 s, which is inside the noise: repeated Lighthouse runs on the same unchanged A home page gave 3.8 s and 3.2 s (an earlier single run of 2.1 s was not reproducible and should be disregarded). Treat any single LCP figure here as plus or minus about 0.7 s; a proper comparison needs the median of several runs and field data.
The remaining weight on content pages is fonts on the critical path: A's home loads about 330 KB of fonts (Source Serif 4 120 KB, Noto Serif Bengali 68 KB, Noto Sans Bengali 46 KB, DM Sans 61 KB, Cormorant 37 KB) because it shows both English and Bengali text.

## Why not 90
- Performance is 10% of the score. Even a perfect 10 adds only about 3 points to any concept.
- Accessibility, reading and mobile are capped by evidence not available here: screen-reader, real-device, other-browser and 400% zoom testing, native-speaker review of Bengali text, and real-user testing.
- Brand and trust are lower for A, C and D because they depart from the approved Ivory/Burgundy/Gold identity.

## What would move the scores
1. (Done, approved 2026-12-03) A 560 px lossless rendition of the official logo is used everywhere; `logo.png` and the full-size WebP are untouched.
2. Approve serving fewer font files on the first screen (subset or swap Source Serif 4 on non-reader pages), or accept a different typeface for excerpts. Subsetting Noto or Source fonts needs a licence check of the OFL reserved font names.
3. Native-speaker review of C's Bengali interface labels.
4. A small real-user test with a screen reader and a phone.

## Recommendation
Use **B as the base**: it needs no identity change and has the best trust and usability scores. Borrow from C the Bengali-first title treatment and the margin-notes reader, and from D the "today's quiet page" focal block and fading reader chrome. A and the rest of D remain proposals unless the owner wants a rebrand.

Nothing here is implemented in production or in the Maison app.
