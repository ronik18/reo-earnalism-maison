# Performance review: Concept B+F (frontend and backend hot paths)

Scope: the B+F prototype under `prototypes/concept-bf/` and a read-only look at the backend catalog and progress paths. No backend files were edited (they belong to other lanes).

## How it was measured
Chromium (Playwright), CPU throttled 4x, frame times from `requestAnimationFrame` deltas, style and layout time from CDP `Performance.getMetrics`. Script: `tools/jank.js`. These are lab numbers on a software-rendered headless browser. They show relative change, not what a real phone will do. Lighthouse lab runs carry about ±0.7 s noise.

## Frontend results

| Test | Before | After |
|---|---|---|
| Desktop reader, 4 page turns: frames over 33 ms | 69 of 233 (30%) | 8 of 294 (3%) |
| Desktop reader: 95th-percentile frame | 33.4 ms | 16.8 ms |
| Desktop reader: style recalculation | 303 ms | 47 ms |
| Mobile reader, 4 page turns: frames over 33 ms | 1 of 300 | 1 of 300 |
| Home scroll (desktop, mobile): frames over 33 ms | 0 | 0 |

> **Correction:** an earlier pass of this document reported 5 of 296 slow frames. That run was measured while a `contain:strict` rule had collapsed the page text to nothing, so it was invalid. The rule was fixed and every number here was re-measured with text visible.

## What caused the jank and what changed
1. **Page turn animated a registered custom property (`@property --a`).** That runs on the main thread and recalculated style on every frame. Now the leaf uses a `transform` transition, which the compositor handles. Shading uses an opacity animation, and during a drag the angle and shade are set directly from the pointer.
2. **The site-wide paper-texture overlay** (multiply blend, above the 3D scene) was the largest remaining cost. Removing it alone took the run from 73 slow frames to about 6. It is now off on the reader, which has its own paper and desk textures. Other pages keep it; it cost nothing on scroll, and four variants (multiply, normal, none, WebP tile) were indistinguishable there.
3. **Pre-rendered WebP texture tiles** (95 KB) gave no benefit over the inline SVG and were deleted.
4. **Virtualised pages.** Each page face used to hold a full copy of the text flow. Now only leaves within two of the current position hold text, and the rest are emptied. This excerpt has only 5 leaves, so the saving here is small (the DOM is 596 nodes against 547 before, because of the added shade and page-shell elements). It matters for full-length books, which I have not measured.
5. **Less script and fewer font preloads.** `bf.js` went from 10.3 KB to 6.4 KB by removing library and reader code that Listen and Watch never ran. Each page now preloads only the fonts it shows above the fold.
6. **Accessibility fix found by the audit:** the reader page had no `h1`. It now has one.

## Home and library LCP (added later)

Lab, Lighthouse simulated mobile, median of 3 runs (runs agreed within ~10 ms). The "before" runs used a plain server that does not compress; the "after" runs used `tools/serve-gzip.js`, which gzips text as production would, so part of the gain is compression and not only the page changes.

| Page | LCP before | LCP after | FCP after | Perf score | Transfer |
|---|---|---|---|---|---|
| Home | 4.8 s | 3.0 s | 1.95 s | 0.81 to 0.93 | 721 KB to 404 KB |
| Library | 4.2 s | 3.16 s | 2.25 s | 0.84 to 0.91 | 793 KB to 487 KB |

Changes: preload only the headline font (Cormorant) so the other fonts stop competing for bandwidth; `content-visibility:auto` on below-the-fold home sections and on library cards after the first row (their fonts and images are not fetched during first load); two more library covers lazy-loaded. Like-for-like on the plain server, the preload and deferral changes alone took home from 4.8 s to 3.3 s. Library filters, search and the empty state, layout at 1440, 390 and 320 px, and image loading were re-checked after the change.

**Both pages are still over the 2.5 s target.** The remaining gap is mostly first paint (FCP about 2 s), which comes from the HTML, then stylesheet, then paint chain over the simulated slow connection. Tried and reverted: inlining `luxe.css` into the pages improved home first paint by about 150 ms, left LCP unchanged (home 3.0 s, library 3.16 s) and added about 12 KB of duplicated CSS per page. Lighthouse reported no render-blocking resources and did not name the LCP element, so the cause of the remaining time is not identified. **Decision (owner): accept these numbers for the prototype.** Not tried: trimming the large inline style block in each page, inspecting the trace for the LCP candidate, and measuring on a real device or the production CDN.

## Not done or not verified
- Real-device and real-GPU testing. Headless software rendering understates what a phone GPU does well and overstates what it does badly.
- Lighthouse scores were not re-compared in this pass beyond the audit run; compare them only with the noise caveat above.
- Full-length books with virtualisation.
- Reader text is a hand-typed excerpt; Bengali text in the 3D reader is untested.

## Backend: read-only findings and recommendations
Looked at `library/catalog_query.py`, `library/services.py`, `reader/views.py`, `config/settings.py` and `contracts/`. Nothing was run against a database, so these are code-reading findings, not measurements.

**Good as built**
- Catalog pages are paginated with a bounded size (50 search, 100 list) and fetch one extra row to detect more.
- Covers and rights are prefetched after the limit, so card building does not add a query per edition.
- `catalog_cards_for` batches many editions into one query.
- Cover renditions have immutable cache headers and ETags; there is a documented shared-cache TTL derived from rights expiry.
- Database connections are reused (`CONN_MAX_AGE` 60 with health checks).

**Recommendations (for the owning lanes to decide)**
1. **Verify the catalog query plan on realistic data.** It adds an `Exists` subquery for the right and the asset for each of the formats, and uses them in both the select list and the filter. Run `EXPLAIN (ANALYZE)` against a few thousand editions before launch.
2. **Check indexes.** `Asset` and `Rights` define no composite index in the models; lookups filter by revision plus kind/state and format. The foreign-key index may be enough for small revisions, but confirm it with the plan above. `work.house`, topic and level filters have no index.
3. **Compression at the origin.** Django has no compression middleware. The contracts budget 48 KiB gzip for public JSON and HTML, which assumes the CDN compresses. Confirm that holds in the real deployment, or the budget is not enforced.
4. **Progress writes.** `list_progress` is paginated, and progress uses versioned writes. Keep the Reader's progress sync debounced on the client so page turns do not each produce a request.
5. **Keep the reader chunk budget** (64 KiB gzip per chunk) as the main protection against slow first page on mobile networks.

## Honest summary
The desktop reader's page-turn jank is fixed under throttled lab conditions, with the main cause being a decorative overlay rather than the 3D itself. The backend looks sound from reading, with two items worth verifying with real data (query plan and indexes) and one to confirm in deployment (compression).
