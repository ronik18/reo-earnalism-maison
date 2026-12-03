# Concept B+F · Editorial library, quiet luxury

Owner choice (2026-12-03): structure of Concept B plus the quiet-luxury treatment of F. Approved palette only (Ivory, Dark Burgundy, Gold); no jewel colours; no marbling.

Pages: index, library (B's working filters), book (`book.html?b=N`, B's page with the F finish and Read, Listen and Watch buttons per title), pass (B's content with a bookcloth availability panel), reader (3D paperback with drag, swipe, tap and keyboard; plus `reader-scroll.html`), listen and watch (new; simulated playback, illustrative content). Library and home cards open the Book page. Pass is in the navigation. The header collapses to the menu button at 1040 px and below, and wraps rather than overflows at large text sizes, because seven links no longer fit in one row.

What F adds to B (luxe.css): bookcloth texture and a gilt inner frame on burgundy bands and footer, gold foil bookmarks in the navigation, sentence-case italic section labels in place of tracked capitals, gilt outline on the lead cover, foil shelf ledge, roman-numeral ruled chapter and scene lists, and a burgundy bookcloth panel with gilt frame for the Listener and Video players.
Gaps: no screen-reader or real-device test; Bengali reader text is B's; mobile video frame is compact; not yet re-audited for performance (B's home LCP was the slowest page, 4.7 s in the lab).

## Decisions of record after the 2026-12-03 pixel audit (made on the owner's instruction to decide; owner may overturn)

Where the live site and these mocks differ on purpose, the live behaviour is canonical:
- Italic section labels (eyebrows) use the display serif (Cormorant) on every page, as on Home; the mock's DM Sans italic on Pass is not followed.
- The header keeps its solid paper background above the textured page; the mock's transparent header is not followed.
- The mobile menu keeps left-aligned links plus Sign in and the "Start reading free" button; the mock's centred, links-only panel is not followed.
- Phones (under 640px) open the reader in scroll view, because the paperback is too small to read there; the Book/Scroll toggle stays in Comfort. Wider screens open the book.
- Library and Pass keep their own body weight (400) rather than the mock's 450.
- Guests who tap "Start reading free" return to the page they were on (title, reader, Pass); elsewhere they land on Explore.
Open design work, to be requested as gaps and tested rather than rushed: reader comfort popover, Read/Listen/Watch pills in the reader, scroll-view opening (eyebrow and chapter numeral), custom film controls with captions and speed, Listen speed and sleep as buttons.
