# Thread and Tongues: design record

Written 22 December 2026. This records what the owner decided in the design review of 22 December and what still needs a decision. It adds to `DESIGN.md`; where the two differ, the owner's decisions below are newer.

Boards: `design-review/prototypes/thread-and-tongues/` (see its README). The owner's private canvas holds the same boards as rows 6 to 8.

## Status

| Part | Status |
|---|---|
| Combined direction "Thread and Tongues" (One Thread + Two Tongues) | Owner asked for it and refined it over four rounds, 22 December 2026 |
| Home page, desktop | **Approved**: "Approved for the Home Page" |
| Hero headline | **Approved**: sample 6, "Words on the line" ("Use this as the final Hero Header design on the home page.") |
| App icon "Emblem and name" | **Approved and shipped** (commit `b9916b9d`) |
| Twelve inner pages, desktop | **Approved**, 22 December 2026 ("Approve all pages"), after a PDF of 19 pages of the built site (desktop beside phone, test books, motion off) |
| Phone layouts, home and twelve inner pages | **Approved**, 22 December 2026 ("Approve all pages"), after a PDF of 19 pages of the built site (desktop beside phone, test books, motion off) |
| Build | Built behind `MAISON_DESIGN`, which stays `bf`. The switch to `tt` is a separate decision of the owner and has not been made. |

## The idea

Every story is offered in two languages, and one thread runs through everything a reader does. The thread is a gold woollen strand. A knot on it marks the reader's place. The place is the same whether they read or listen, in Bengali or English, on any screen.

## What stays from `DESIGN.md`

Palette (ivory, burgundy, gold and their tokens), Cormorant Garamond, DM Sans, Source Serif 4, Noto Serif Bengali, the 2 px paper radius, the single shadow, and the rule that the official logo is never altered and always sits on paper.

## What the owner's decisions add or change

| Topic | `DESIGN.md` today | Decision of 22 December 2026 |
|---|---|---|
| Hero fonts | The five approved families only | Hero Bengali line in **Hind Siliguri 600**; hero English tags in **Bodoni Moda italic 600**. Used in the home hero only. Both are open-licence (OFL) and are shipped from the site, not from Google. |
| Motion | One moment on load; hover changes colour only | "Use some texture, 3D effects, soft transitions, carousels": hero tags sway gently on the line, books turn slightly on hover, sections rise in once, the shelf is a carousel. All of it stops under `prefers-reduced-motion`. |
| Shape | 2 px, with 999 px for pill toggles | Round follow buttons drawn as raised 3D buttons; round icon buttons in the follow strip. |
| Logo size | Logo in the header | Logo enlarged so the wordmark and tagline are readable: 330 px wide on desktop, 206 px on a phone. |
| Social links | None on the site | A follow strip above the header on every page, and a "Follow the thread." section on the home page with six raised buttons. 23 December 2026: the strip is left out on a phone held sideways (touch, landscape, at most 500px high). Later that day, after the owner found it redundant beside the follow section: it slides away while all six of its links can be seen further down (the home page's follow section or the footer) and comes back otherwise. |
| Install | Button in the footer | "Install the app" in the header on every page and a home section showing five screen types. Tracked in the install plan of 22 December. |
| Footer | Burgundy band | Paper footer with the logo, three link columns and a copyright bar. |
| Phone navigation | Menu button only | A bottom tab bar: Library, Listen, Learn, Vault, You. |

## Building blocks

- **Woollen thread.** Two-ply gold strand with a soft fuzz, drawn as SVG by `yarn.py`. Colours: base `#B5852F`, ply `#E2C078`, highlight `#FFF0C6`, edge `#6E4A1C`. Used as the section divider, the hero line, the seam between the two language panels and the progress line.
- **Knot.** An overhand knot tied in the same strand. It appears once per divider at most, and on progress lines at the reader's place.
- **Progress line.** Wool from the start to the knot, a dotted gold line from the knot to the end, with a text label such as "minute 12 of 28".
- **Follow strip.** Dark burgundy bar (`#3A0C18`), sticky at the top. Desktop: the line "Good books. Wider horizons.", then a gold Subscribe pill for YouTube and five round outline icons. Phone: the pill and the five icons only.
- **Header.** Laid-paper texture, the logo, "Install the app", "Sign in" and "Start reading free" (or Vault and the account icon when signed in), then the navigation row: Library, Read, Listen, Watch, Learn, Earnalism Pass.
- **Bands.** Paper sections alternate with burgundy "linen" sections that carry a woven texture.
- **3D book.** A cover with a spine and page edge that turns a few degrees on hover.
- **Cards, chips, segmented controls, buttons.** As drawn on the boards; 44 px minimum touch size.
- **Footer.** Logo, the list of open countries, three link columns (Library, Help, Follow), then "© 2026 Earnalism · operated by Reo Enterprise. Public-domain works and licensed editions keep their own terms." and "A Reo Enterprise venture."

## Home page (approved)

In order:

1. Follow strip and header.
2. Hero: the Bengali line "এক গল্প, দুই ভাষা।" above a sagging woollen line; three paper tags hang from it reading "One story," "two tongues," "one thread." (the last on burgundy).
3. Two-language spread: one story shown as its Bengali edition on paper and its English edition on linen, each with its cover, length and a read button, joined by a knot at the seam.
4. One line: "The knot is your place. Switch language, switch from page to voice, switch device: it stays tied where you stopped."
5. "Everything on the thread": eight features called out (Read, Listen, Two languages, Learn, Watch, Your Vault, Every device, Free to start).
6. "Turn through the shelf": a carousel of covers.
7. "One reading room, on every screen you own.": phone, tablet, notebook, laptop and desktop, each screen showing a different pair of covers, with three install steps and the install button.
8. "Follow the thread.": six raised buttons (YouTube, Instagram, Facebook, X, LinkedIn, Threads).
9. Closing invitation: "Make room for another chapter." with "Start reading free".
10. Footer.

On a phone the three hero tags hang at two heights so all three fit, the spread stacks, the eight features form a two-column grid, the device set splits into two rows and the follow buttons sit in two rows of three.

## Inner pages (approved as built, 22 December 2026)

| Board | Site pages it covers | What it shows |
|---|---|---|
| Library | Library, search, a collection, a personal list | "Pick up your thread" card, search, filter chips, a six-column cover grid (two columns on a phone), shelves |
| Book page | A title | 3D cover, language switch, read / listen / watch actions with honest "not yet" states, "Your knot" band, edition facts, "The other tongue", more on the shelf |
| Reader | The reader | Burgundy top bar, Bengali / Side by side / English switch, the thread down the page with the knot at the reader's place, highlight and note. On a phone, "Side by side" alternates the two languages paragraph by paragraph. |
| Listening | The play page | Cover on linen, progress line, round play button, speed, sleep timer, read-along with the spoken sentence marked, the AI-narration notice |
| Series | Series list and a series | Series header and a list of stories strung on a vertical thread with finished, current and unread states |
| Learn | Learn, a track, a lesson | Reading-guide cards with progress, a lesson with a quick check, the interview-preparation band |
| Earnalism Pass | The Pass page | The current free-access offer, the reference prices with their notice, what the Pass opens |
| Sign in | Sign in, create account, email link | Form on paper beside a burgundy panel of reasons |
| Your Vault | Vault, downloads | Continue cards with progress lines, highlights and notes, lists, downloads |
| Settings | Settings | Reading, listening, language and account panels |
| Help and policies | Privacy, terms, contact, refunds | Section chips, an "on this page" list and the policy text |
| Offline, not found, not open here | Offline page, error pages, the region page | Three message cards, each with a thread motif and one clear action |

## Rules that the build must keep

- **Honest content.** The boards' sample progress, notes, lists, lesson counts and prices are illustrations. Every figure, label and action on the built pages comes from the site's real data and existing wording. A format a story lacks is shown as unavailable, never as a working button.
- **Nothing a reader can do today is lost.** Every form, action and link on a page today is still there after its redesign.
- **English interface.** Interface text stays English. Bengali appears as story content, edition names and the hero line, each marked as Bengali for screen readers.
- **Adults only, six regions, the "AI translation" and AI-narration labels, purchase links hidden inside the store app.** Unchanged.
- **Accessibility.** WCAG 2.2 AA: text contrast, visible focus, 44 px targets, headings in order, motion off when the reader asks for less.
- **Security policy.** No inline styles and no outside fonts or scripts.

## Not designed

Checkout, classroom, badge, interview question pages, password reset, the contact form, the welcome page, the store-app membership page and staff pages. They take the new header, footer and tab bar and keep their present body.

## Decisions for the owner

1. **Approve the inner pages and the phone layouts.** Done: approved by the owner on 22 December 2026 from the built pages.
2. **Confirm the six account addresses** for YouTube, Instagram, Facebook, X, LinkedIn and Threads. Done: confirmed by the owner on 22 December 2026 as recorded in `skills/earnalism-video/references/SOCIAL_BRAND.json` at commit `f116d0cd`, and filled in `contracts/social-links.json`. The boards already show these six addresses; until this confirmation they were placeholders there. A link without a confirmed address is left out.
3. **The learning-series shelf** added to the home page on 10 December is not on the approved home board. Recommendation: keep it, between the shelf carousel and the install section. The essay "Read a page, not a feed." and the four steps are replaced by the new sections.
4. **Feature labels** on the home page ("Free", "Earnalism Pass", "Coming soon") will follow what is true on the day, which may differ from the board.
5. **When to switch.** The plan builds the new design beside the present one and switches the whole site at once. Before the switch the owner can see the new design on the live site through a preview that only a signed-in staff account gets; readers keep seeing the present design until the owner says go.
