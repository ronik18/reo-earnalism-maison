# 06 · Concept comparison and recommendation

Scores are provisional expert judgements on a 0-10 scale using the brief's weights. They are not user-test results. Only part of the production site was visually reviewed (see 01), accessibility was only partly measured, and no real-device, screen-reader, zoom, Lighthouse or Core Web Vitals runs were done. Treat all accessibility and performance scores as unverified.

| Category (weight) | Production | B Editorial Library | D Sanctuary |
|---|---|---|---|
| Visual sophistication (15) | 6 | 7.5 | 8 |
| Brand identity and originality (15) | 6 | 7 | 7 |
| Usability and navigation (15) | 5 | 8 | 8 |
| Reading and typography (15) | 6 | 7.5 | 7.5 |
| Mobile and responsive (10) | 6 | 7.5 | 7.5 |
| Accessibility (10) | 5 | 7 | 7.5 |
| Trust and conversion clarity (10) | 6 | 8 | 7 |
| Performance / feasibility (10) | 7 | 8 | 7 |
| **Weighted /100** | **58.5** | **75.5** | **74.8** |

## Reasoning
- **Production 58.5.** Strong palette and type, but a 12-field filter wall, small covers and a repeated section pattern (audit findings 1, 2, 5). Accessibility is 5 because it is unmeasured, not because it failed.
- **B 75.5.** Same palette and fonts as DESIGN.md, so adoption needs no design deviation. Covers are the hero, the shelf comes before filters, home sections vary. Highest feasibility (the existing CSS and tokens carry over) and the strongest trust scores, since it keeps the identity owners approved. Dark and Light reader themes are additions needing approval.
- **D 74.8.** The calmest, most distinctive layout: left rail, "today's quiet page", fading reader chrome. It also changes the identity, which is a deviation (palette, navigation model, logo on an ivory plate). Highest visual and accessibility scores here, but lower feasibility and trust, because it moves further from the approved brand and the legacy nav.
- The 0.7-point gap is inside the noise of this method. It does not rank the two.

## Checks actually run (per concept NOTES.md)
No horizontal overflow, one h1 per page, no missing alt, no console errors, computed contrast pairs, focus outline visible, interactive controls exercised, local-only network. Not run by either: screen reader, Lighthouse, 200% zoom, real devices, emulated reduced motion, Bengali long-form reading. Open issues are listed in each NOTES.md (B: "Learn" nav 41 px wide and the comfort panel is not sticky; D: the logo ivory plate, oak eyebrow on sage at 4.59:1).

## Recommendation
Adopt **B as the base**, and borrow from D only where D is clearly better and does not change the identity: the "today's quiet page" focal block on home, and the reader with fading chrome. Everything else in D (palette, left rail) stays a proposal unless you want a rebrand. Decisions for the owner:
1. Approve B, B plus those two D ideas, or D.
2. Approve or reject the reader Dark/Light themes.
3. Confirm whether Explore and Search should be one destination (audit finding 4).
4. If D is chosen, decide the logo treatment (plate or alternative).

Nothing here is implemented in production or in the Maison app. Next step after approval: a token and component mapping into `static/maison/app.css` through the owning lane.
