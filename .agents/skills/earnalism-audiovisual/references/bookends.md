# Bookends: the start and the end of every film

Every Earnalism film opens and closes the same way, whatever tool made the middle. Consistency is the brand.

| Card | When | Content | Fields |
|---|---|---|---|
| Hook | before the story, ≤ 3.5 s | one spoken-style hook line | `hook_line` |
| Title | after the hook | story title, author | `title`, `author` |
| Credits | before the subscribe card | author | `author` |
| Subscribe end card | last 20 s | Bengali appeal, red Subscribe pill, theearnalism.com, right third empty for YouTube end-screen elements | `appeal_heading`, `appeal_line` |

**Logo.** The approved production lockup (2400×720 PNG, `thumbnail/lockup.png`) sits top-right on every card, in the
film, and in the thumbnail: 19% of the frame width, 2.5% margin, no backing box, the soft ivory glow behind it
(`thumbnail/glow.png`). Never a redrawn logo: a generator that redraws it is rejected and the asset inserted.

**Palette.** Maison maroon `#7a0a0a`, cream `#fff7ea`, gold `#e6c27a`; Subscribe pill `#c8102e`. Bengali text
always checked in the render (shaping), in the Maison font, not a generic fallback.

**Canva.** The four cards live as one editable Canva design (named fields above, set with `update_autofill_field`
so a brand template or `autofill-design` can fill them per title). Per title: copy the design (or autofill),
set the fields, read the design back, export PNGs at 1280×720, bring them in as stills to the film. The Canva
IDs are in `tool-routing.json` → `canva.bookend_templates`.

**Language.** English titles get the English appeal line; Bengali titles the Bengali one. The hook line is the
language of the narration.

**Published.** Brand template `EAHdP6V5474` (source design `DAHdP8v1J38`), fields `hook_line`, `title`, `author`,
`appeal_heading`, `appeal_line`. Autofill it per title, read the design back (official lockup top-right, Bengali shaped),
export PNGs at 1280x720.
