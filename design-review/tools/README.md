Evidence and optimisation tooling for design-review prototypes (loopback only, no production access).

Pipeline order after regenerating any concept's pages (build.py / build.mjs):
1. `NODE_PATH=$(npm root -g) node tools/optimize-images.js`  (webp srcset, lazy loading, logo)
2. `python3 tools/inline-css.py`                              (inline critical CSS)
3. `python3 tools/fonts-trim.py`                              (preview text in Cormorant; Source Serif only on readers)
Concept C's reader needs its notes-drawer fix kept in build.py (already patched).

Measurement: `audit.js <concept> [--lh]` (axe, overflow, targets, focus, motion, Lighthouse), `imgcheck.js` (scrolls pages, reports 404s),
`lcp.js`/`lcp2.js` (LCP diagnosis), `cls.js` (layout-shift sources), `fonts.js` (font files per page).
Lighthouse numbers are local lab runs with about 0.7 s run-to-run noise; use medians.
