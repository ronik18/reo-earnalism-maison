# 01 · Production UI audit (baseline)

Source: Playwright (Chromium) against https://theearnalism.com, 2026-12-02. Read-only; no sign-in, purchase or mutation.
Evidence: `screenshots/production/{route}-{width}.png` (10 routes x 7 widths = 70 captures, all HTTP 200) and `screenshots/production-metrics.json`.

## Coverage and limits

| Surface | Captured | Visually reviewed in this pass |
|---|---|---|
| Home, Explore, Learn, Series, Search, Pass, Sign-in, Title, Reader (free preview) | yes, 7 widths | Home 1440, Explore 1440, Reader 390 |
| Vault | redirects to sign-in (auth-gated) | no |
| Authenticated reader, account, settings, loading/error states | not reachable without an account | no |

Everything not in the "reviewed" column is captured but still needs a visual pass. Findings below are limited to what was actually seen or measured.

## Measured (automated, all 70 captures)

- No horizontal overflow at any width (scrollWidth == clientWidth).
- One `<h1>` per page; no images missing an `alt` attribute.
- Sign-in/Vault: 2 interactive elements under 24x24 px (WCAG 2.2 target-size minimum, SC 2.5.8). Not yet identified which ones.
- Not measured: contrast, keyboard order, focus visibility, Core Web Vitals. These need dedicated runs; no claim is made here.

## What works and must be kept (observed)

1. Ivory / burgundy / gold palette is coherent and matches DESIGN.md; the burgundy "Make room for another chapter" band is the strongest moment on the home page.
2. Cormorant display type on paper reads as literary, not SaaS.
3. Bengali covers and titles render correctly in the shelf; Bengali and English titles sit together without breaking layout.
4. Mobile reader (390): single column, serif body at comfortable size, roughly 40 characters per line, no overflow, clear "end of free preview" gate with a single primary action.

## Findings

Severity: P1 = hurts the core journey; P2 = noticeable craft/usability gap; P3 = polish. "Heuristic" means expert judgement, not measured user behaviour.

| # | Route / viewport | Observation | Why it matters | Sev | Direction |
|---|---|---|---|---|---|
| 1 | /en/explore 1440 | The page opens with a 12-field filter form (language, format, house, min/max duration, level, author, topic, access, published-within) before any book. The first cover appears roughly 800 px down. | Delays discovery; Hick's Law and progressive disclosure (heuristic). | P1 | Show shelf first; keep search plus 3 primary facets (language, format, access); move the rest behind a "More filters" disclosure. |
| 2 | /en/explore 1440 | Book cards: cover is about 55 px wide inside a roughly 230 px card; every card repeats "EARNALISM EDITION" and a gold "Read" button. Covers are the strongest asset and are the smallest element. | Weak book presentation; repeated label adds noise without information (heuristic). | P1 | Larger covers (about 3x), drop the repeated edition label, make the whole card the link and keep one quiet action. |
| 3 | /en/explore 1440 | Card grid ends with one orphan card; filter form fields stop short of the right column edge (about 722 of 807 px), so the form and grid do not share a right edge. | Alignment and rhythm (observed). | P2 | Shared 12-column grid for form and shelf. |
| 4 | /en/explore, /en/search | Explore and Search return pages of identical height at every width (3189 / 6295 px); they appear to be the same view. | Possible duplicate route, split navigation affinity (inference from metrics, not confirmed). | P2 | Confirm with product; merge or differentiate. |
| 5 | /en/ 1440 | Home repeats one section pattern (small gold eyebrow, serif heading, right-aligned grey intro, paper cards on a tinted band) five times: Swap one scroll, Read/Listen/Learn, shelf, listening room, series steps. | Monotone rhythm; reads as templated (heuristic). | P2 | Vary composition: one full-bleed cover wall, one asymmetric essay-style section, steps as a typographic list. |
| 6 | /en/ 1440 | Hero sub-strip of four icons plus text (Bengali and English classics, read or listen, ...) is small, low-contrast and visually detached. | Key value propositions are the least visible content (heuristic). | P2 | Fold into hero copy or make it a single confident line. |
| 7 | /en/ 1440 | Carousel band ("Swap one scroll for one story") has autoplay-style controls (dots, pause) around one card; only one story is previewed at a time. | Hides content behind interaction; carousels have low engagement (heuristic). Pause control present, which is good. | P3 | Show 3 starting points side by side. |
| 8 | /en/ 1440 | Header: logo lockup with flag and tagline, centre pill nav, search icon, "Sign in", gold "Start reading free" outlined in near-black. The logo lockup is dense and the gold CTA outline is heavy against the rest. | Hierarchy in the header is crowded (heuristic). | P3 | Quiet the CTA outline; keep official logo pixels untouched per AGENTS.md. |
| 9 | /en/read 390 | Preview ends with a card, "7 minutes left to read", and a gold "Sign in free" button, which is clear. But the card text is small, grey and low-contrast on paper, and the top bar truncates the title ("The Selfish ...") next to a bordered "Reading comfort" pill. | Readability of the gate and title context (observed; contrast not measured). | P2 | Larger gate copy; show full title on a second line; single-line reading-comfort control. |
| 10 | /en/read 390 | Hard-line breaks in the notice-board ("TRESPASSERS / WILL BE / PROSECUTED") render as plain paragraphs. | Loses a typographic moment the text asks for (observed). | P3 | Treat as a set-off block. |
| 11 | Sign-in / Vault | 2 targets under 24 px (measured). | WCAG 2.2 SC 2.5.8. | P2 | Identify and enlarge. |

## Open questions for the owner

- Are Explore and Search meant to be separate destinations (finding 4)?
- Is the flag in the logo lockup part of the official logo? AGENTS.md protects official logo pixels, so concepts will leave the lockup untouched.

## Next

Phase III-VI: two concepts built around the approved baseline (see `06-design-concept-comparison.md` when written). Concept designs are proposals only; any palette or type change from DESIGN.md is flagged as a deviation requiring owner approval.
