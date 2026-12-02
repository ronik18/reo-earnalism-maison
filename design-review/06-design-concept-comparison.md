# 06 · Concept comparison and recommendation (four concepts, measured)

Updated 2026-12-02. Scores are expert judgements on the brief's weights, informed by measurements. They are not user-test results. **No concept reaches 90, and the evidence does not support claiming it** (see "Why not 90").

| Category (weight) | Production | A Athenaeum | B Editorial | C Bengal | D Sanctuary |
|---|---|---|---|---|---|
| Visual sophistication (15) | 6 | 8.5 | 8 | 8.5 | 8 |
| Brand identity and originality (15) | 6 | 8.5 | 7.5 | 9 | 7.5 |
| Usability and navigation (15) | 5 | 8 | 8.5 | 8 | 8 |
| Reading and typography (15) | 6 | 8 | 8.5 | 8.5 | 8 |
| Mobile and responsive (10) | 6 | 8 | 8 | 8 | 8 |
| Accessibility (10) | 5 | 8.5 | 8.5 | 8.5 | 8.5 |
| Trust and conversion clarity (10) | 6 | 7 | 8.5 | 7 | 7 |
| Performance and feasibility (10) | 7 | 6 | 6.5 | 6.5 | 6 |
| **Weighted /100** | **58.5** | **79.0** | **80.2** | **81.0** | **76.8** |

Production's performance score is not measured here; its other scores rest on the partial review in 01.

## Measured evidence (tools/audit.js, tools/imgcheck.js; evidence/*.json)
Local lab, loopback server, no compression, Lighthouse simulated slow-4G mobile. Not field data.
- axe-core WCAG 2.2 A/AA: 0 violations on every page of all four concepts at 1440, 390 and 320 px.
- No horizontal overflow (also at 200% text), one h1 per page, no target under 24 px, visible focus indicator on all tab stops tested, reduced-motion respected, no console errors, no external requests.
- All 342 images load on scroll with zero failed requests. Some lazy images never load because they are hidden by design (B's cover wall items 9+) or sit in a horizontal shelf (D); the harness's broken-image rule was tightened to count only failed loads (documented in tools/audit.js).
- Lighthouse accessibility 1.00 on every page. Performance 0.80 to 1.00.
- LCP after WebP covers, lazy loading, inlined critical CSS (target 2.5 s):

| Page | A | B | C | D |
|---|---|---|---|---|
| Home | 3.8 | 4.7 | 3.2 | 4.6 |
| Library | 4.5 | 4.1 | 3.7 | 4.2 |
| Book | 3.6 | 3.9 | 2.9 / 3.6 | 3.6 |
| Pass | 1.9 | 1.9 | 2.5 | 2.4 |
| Reader | 2.6 / 2.9 (bn) | 2.6 / 3.9 (bn) | 2.4 (en) / 2.9 | 2.4 / 3.3 (bn) |

Cover optimisation and CSS inlining each moved LCP by only 0 to 0.3 s. A trial with a 560 px lossless logo took A's home from 3.8 s to 2.1 s, but it did not change A's library or B's pages. The remaining weight on those pages is two fonts on the critical path: Source Serif 4 (122 KB) and Noto Serif Bengali (70 KB), plus the 138 KB full-size logo.

## Why not 90
- Performance is 10% of the score. Even a perfect 10 adds only about 3 points to any concept.
- Accessibility, reading and mobile are capped by evidence not available here: screen-reader, real-device, other-browser and 400% zoom testing, native-speaker review of Bengali text, and real-user testing.
- Brand and trust are lower for A, C and D because they depart from the approved Ivory/Burgundy/Gold identity.

## What would move the scores (needs owner decisions)
1. Approve a 2x-scale rendition of the official logo (a resized copy; the original file is untouched). Trial file `prototypes/shared/logo-560.webp` (36 KB, lossless) is unused until approved. This would bring A's home under 2.5 s.
2. Approve serving fewer font files on the first screen (subset or swap Source Serif 4 on non-reader pages), or accept a different typeface for excerpts. Subsetting Noto or Source fonts needs a licence check of the OFL reserved font names.
3. Native-speaker review of C's Bengali interface labels.
4. A small real-user test with a screen reader and a phone.

## Recommendation
Use **B as the base**: it needs no identity change and has the best trust and usability scores. Borrow from C the Bengali-first title treatment and the margin-notes reader, and from D the "today's quiet page" focal block and fading reader chrome. A and the rest of D remain proposals unless the owner wants a rebrand.

Nothing here is implemented in production or in the Maison app.
