# Thread and Tongues: prototype boards

Exported 22 December 2026 from the owner's private design canvas. These files are the picture the build follows. The written record is [the design record](../../../docs/superpowers/specs/2026-12-22-thread-and-tongues-design.md); the build steps are in [the plan](../../../docs/superpowers/plans/2026-12-22-thread-and-tongues.md).

## What is here

| Path | What it is |
|---|---|
| `boards/desktop-*.html` | The twelve inner pages at 1440 px wide. Open in a browser. |
| `boards/phone-*.html` | The home page and the twelve inner pages at 390 px wide. Open in a browser with the window narrowed to 390 px, or in the browser's device view. |
| `home-desktop.source.txt` | The approved desktop home page as authored. It is HTML and CSS with `{{ … }}` placeholders where the canvas filled in the feature tiles and the shelf carousel, and a script section at the end that holds that data. Read it for exact values; it does not open as a page. `boards/phone-home.html` shows the same sections fully drawn. |
| `yarn.py` | The generator for the woollen thread and the knot (pure Python, standard library only). The plan's thread files are built from it. |
| `covers/` | Sixteen sample covers, scaled down. Sample art for the boards only; the site uses its own cover files. |

## How to read the boards

- Every measurement, colour and font size is in the board's own markup as an inline `style`. The site may not ship inline styles (its security policy forbids them), so the build turns each one into a class.
- The boards load their fonts from Google Fonts and so need a network connection. The site ships its own font files.
- Sample content is illustrative: reading progress, Vault notes and lists, lesson counts and some Settings options. Reader and listening boards use real story paragraphs. The Pass board uses the wording on the site on 22 December 2026.
- The social links on the boards are placeholders until the owner confirms each account address.
- Not drawn: checkout, classroom, badge, interview question pages, password reset, the contact form and staff pages. They keep their present body inside the new header and footer.
