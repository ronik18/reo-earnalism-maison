# Executive summary

Updated 2026-12-03. Scope: audit of production plus four concepts (A to D) built around the approved DESIGN.md baseline, then the owner's chosen direction **B+F** (structure of B, quiet-luxury finish of F) with a 3D paperback reader. Production was only read; nothing was changed or deployed.

## Final scores (expert judgement on the brief's weights, informed by measurements; not user-test results)

| Production | A Athenaeum | B Editorial | C Bengal | D Sanctuary |
|---|---|---|---|---|
| 58.5 | 79.0 | 80.2 | 81.0 | 76.8 |

**No concept reaches 90, and the evidence does not support claiming it.** Scores were not raised after the font fix: lab LCP improved a little, but single runs carry about +/-0.7 s noise and performance is only 10% of the total. Category breakdown and reasons are in `06-design-concept-comparison.md`.

## Chosen direction: Concept B+F (owner choice, 2026-12-03)

Screens built: Home, Library with filters, Book, Pass, Reader (3D paperback with drag, swipe, tap and keyboard; plus a plain scroll view), Listener, Video. Approved palette only; paper texture on pages; no jewel colours or marbling. Files: `prototypes/concept-bf/`; mocks in `screenshots/concept-bf/` (`reader3d-*.png` are the 3D reader).

**Rubric score: 80.5 out of 100** (B 80.2, C 81.0, A 79.0, D 76.8, production 58.5). This is an expert judgement by the same judge on the same weights, not a user-test result, and it is not independent of the builder. B+F is level with B (80.2) within the noise of an expert judgement. It scores higher on visual sophistication and brand, and lower on reading and accessibility because the 3D reader is less comfortable for long reading and its stage is hidden from assistive technology and was not screen-reader tested. Its trust and conversion score was 7.5 until the Book and Pass pages were rebuilt in B+F, and is now 8.5. The category breakdown and reasons are in `06-design-concept-comparison.md`. **It does not reach 90, and the evidence does not support claiming it.**

Measured on B+F (local lab; Lighthouse simulated mobile; not field data):

| Page | Perf | A11y | Best practices | LCP | CLS |
|---|---|---|---|---|---|
| Home | 0.93 | 1.00 | 0.96 | 3.0 s | 0 |
| Library | 0.91 | 1.00 | 0.96 | 3.16 s | 0 |
| Reader (3D) | 0.94 | 1.00 | 0.96 | 3.1 s | 0.009 |
| Reader (scroll) | 0.97 | 1.00 | 0.96 | 2.6 s | 0 |
| Listen | 0.92 | 1.00 | 0.96 | 3.2 s | 0 |
| Watch | 0.99 | 1.00 | 0.96 | 2.2 s | 0.005 |
| Book | 0.96 | n/a | n/a | 2.63 s | n/a |
| Pass | 1.00 | n/a | n/a | 1.73 s | n/a |

- Book and Pass were measured later with a median of 3 runs on the gzip server; their Lighthouse accessibility, best-practices and CLS were not run, but the axe and layout audit of all eight B+F pages found no issues. Book LCP is 2.63 s (runs 2.33, 2.63, 2.63), just over the 2.5 s target.
- Home (4.8 s before, 3.0 s now) and library (4.2 s before, 3.16 s now) LCP improved but are still over the 2.5 s target. Home and library figures are medians of 3 runs on a gzip server; the other rows are single earlier runs on an uncompressed server, so they are not directly comparable. See `08-performance-review.md`.
- axe-core and layout audit of all eight B+F pages (home, library, book, pass, reader, scroll reader, listen, watch) found no issues at 1440, 390 and 320 px, 200% text and reduced motion. The audit earlier flagged a missing `h1` on the reader and a header overflow at 200% text after the Pass link was added; both are fixed.
- Page-turn smoothness, 4x CPU throttle, 4 turns: desktop 8 of 294 frames over 33 ms (was 69 of 233 before optimization); mobile 1 of 300; home scroll 0. Details, causes and the backend review are in `08-performance-review.md`. An earlier figure of 5 of 296 was invalid and has been corrected there.
- Listen and Watch playback is simulated. Reader text is an excerpt typed from memory.

## Measured for A to D (local lab, Lighthouse simulated slow 4G; not field data)

- axe-core WCAG 2.2 A/AA: 0 violations on every page of all four concepts at 1440, 390 and 320 px. Lighthouse accessibility 1.00 everywhere. No overflow, no console errors, no failed image loads.
- LCP (target 2.5 s): single runs range 1.9 to 4.7 s. Only D's book page (2.3 s) and the Pass pages are clearly under; several readers sit within noise of the line. B's home (4.7 s) and library (4.0 s) are weakest and uninvestigated.
- CLS is 0 except readers, worst 0.07 (D, Bengali), under the 0.1 line.

## Deliverables

- Audit: `01-production-ui-audit.md` (70 captures, 11 findings; partly visual review, partial measurements).
- Concepts: `prototypes/concept-{a,b,c,d}/` and the chosen `prototypes/concept-bf/` (home, library, book, pass, reader, scroll reader, listen, watch), each with pages at desktop and mobile and a `NOTES.md`; screens in `screenshots/`; gallery `comparison-gallery/index.html` (production, A to D and B+F side by side, plus the B+F-only Listen, Watch and 3D reader screens); evidence in `evidence/`; tooling in `tools/` (see its README).
- Comparison and recommendation: `06-design-concept-comparison.md` (A to D and B+F; E, F and G are not scored).
- Performance and backend review: `08-performance-review.md`.

## Recommendation

The owner has chosen **B+F**. Before implementation: get owner approval for the deviations from DESIGN.md listed below, and re-measure home and library LCP (3.0 s and 3.16 s, accepted for the prototype but over the 2.5 s target) on a real device or the production CDN. For reference, the earlier recommendation was to use **B as the base**: no identity change, best trust and usability. Borrow from C the Bengali-first titles and margin-notes reader, and from D "today's quiet page" and fading reader chrome. A, C and the rest of D need an owner decision on rebrand (they depart from the Ivory/Burgundy/Gold identity).

## Not done / needs owner or outside evidence

- B+F: native-speaker review of Bengali labels; Bengali text in the 3D reader; real-device and real-GPU testing of the 3D reader; full-length books (page virtualization is only exercised on a 5-leaf excerpt); screen-reader testing; the owner's approval of any departure from DESIGN.md (bookcloth texture, 3D reader, foil details).
- Native-speaker review of C's Bengali labels; screen-reader, real-device, non-Chromium and 400% zoom testing; a small real-user test; field performance data; median-of-three Lighthouse runs.
- Documents 02-05 and 07-11 and formal design-token files were out of the agreed scope.
- A full regeneration of pages from `build.py`/`build.mjs` with the post-processing pipeline has not been tested end to end.

Nothing here is implemented in production or in the Maison app.
