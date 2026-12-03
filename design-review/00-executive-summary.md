# Executive summary

Updated 2026-12-03. Scope: audit of production plus four concepts (A to D) built around the approved DESIGN.md baseline. Production was only read; nothing was changed or deployed.

## Final scores (expert judgement on the brief's weights, informed by measurements; not user-test results)

| Production | A Athenaeum | B Editorial | C Bengal | D Sanctuary |
|---|---|---|---|---|
| 58.5 | 79.0 | 80.2 | 81.0 | 76.8 |

**No concept reaches 90, and the evidence does not support claiming it.** Scores were not raised after the font fix: lab LCP improved a little, but single runs carry about +/-0.7 s noise and performance is only 10% of the total. Category breakdown and reasons are in `06-design-concept-comparison.md`.

## Measured (local lab, Lighthouse simulated slow 4G; not field data)

- axe-core WCAG 2.2 A/AA: 0 violations on every page of all four concepts at 1440, 390 and 320 px. Lighthouse accessibility 1.00 everywhere. No overflow, no console errors, no failed image loads.
- LCP (target 2.5 s): single runs range 1.9 to 4.7 s. Only D's book page (2.3 s) and the Pass pages are clearly under; several readers sit within noise of the line. B's home (4.7 s) and library (4.0 s) are weakest and uninvestigated.
- CLS is 0 except readers, worst 0.07 (D, Bengali), under the 0.1 line.

## Deliverables

- Audit: `01-production-ui-audit.md` (70 captures, 11 findings; partly visual review, partial measurements).
- Concepts: `prototypes/concept-{a,b,c,d}/`, each with pages at desktop and mobile and a `NOTES.md`; screens in `screenshots/`; gallery `comparison-gallery/index.html`; evidence in `evidence/`; tooling in `tools/` (see its README).
- Comparison and recommendation: `06-design-concept-comparison.md`.

## Recommendation

Use **B as the base**: no identity change, best trust and usability. Borrow from C the Bengali-first titles and margin-notes reader, and from D "today's quiet page" and fading reader chrome. A, C and the rest of D need an owner decision on rebrand (they depart from the Ivory/Burgundy/Gold identity). First fix B's slow home and library pages.

## Not done / needs owner or outside evidence

- Native-speaker review of C's Bengali labels; screen-reader, real-device, non-Chromium and 400% zoom testing; a small real-user test; field performance data; median-of-three Lighthouse runs.
- Documents 02-05 and 07-11 and formal design-token files were out of the agreed scope.
- A full regeneration of pages from `build.py`/`build.mjs` with the post-processing pipeline has not been tested end to end.

Nothing here is implemented in production or in the Maison app.
