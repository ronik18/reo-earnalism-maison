# Bookends: the start and the end of every film

Every Earnalism film opens and closes the same way, whatever tool made the middle. Consistency is the brand.

| Card | When | Content | Fields |
|---|---|---|---|
| Hook | before the story, ≤ 3.5 s | one spoken-style hook line | `hook_line` |
| Title | after the hook | story title, author | `title`, `author` |
| Credits | before the subscribe card | author | `author` |
| End sequence (see below) | last 20 s or less | Bengali appeal, red Subscribe pill, the website address only while contracts/public-site.json makes it public (shot.js removes `#site` otherwise), right third empty for YouTube end-screen elements | `appeal_heading`, `appeal_line` |

**Logo watermark (owner rule, 23 December 2026; every film, every format).** The approved production lockup, logo and
text (2400×720 PNG, `thumbnail/lockup.png`), stays top-right for the whole video and on the thumbnail: 40% of the
frame width (owner, 23 December: big enough to read; the small lines still cannot read on an upright phone), 2.5% margin, one size and position throughout, no backing box, a soft **golden** glow behind it, with "Where Learning
Becomes Earning" and "A REO ENTERPRISE VENTURE" reading clearly (owner, 23 December; shape what is behind each
line, never the logo's pixels). The one
exception is the full-screen logo video in the end sequence, where the logo is the picture. Never a redrawn logo: a
generator that redraws it is rejected and the asset inserted. The glow must never turn into a grey or dirty patch on a
bright frame: the ivory glow it replaces was made lighten-only for that reason (`film._logo_glow_graph`, Thakurda
critique round 4, 12 Dec 2026). No face sits under the mark. **Mandatory, every frame of every film (owner, 23 December 2026): the watermark
never covers on-screen text** (caption, label, credit, title, chart, tag or lettering in the picture). The text or
framing moves; where it cannot be moved, the mark is left off for those frames. A master with any text under the
mark fails.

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


## End sequence: next glimpse, logo video, Like and Subscribe (owner rule, 23 December 2026; every film)

Every film in every language ends with this, in this order, as the closing high point. It never interrupts the
story: the last story or credits frame holds first.

| Step | 16:9 | Content |
|---|---|---|
| 1. Hold | 2 s | the story's last beat (or the credits card), untouched |
| 2. Next glimpse | 6 s | the next video **of the same line**: its title and real footage of it, or a title card (below) |
| 3. Logo video | 3 s | the owner's approved `skills/earnalism-video/software/assets/standard-intro/v1/landscape.mp4`, unchanged |
| 4. Like and Subscribe | 8 s | that video's last frame held; Like button and Subscribe pill with the pointer animation; one appeal line in the film's language |

- Steps 2 to 4 are 17 s, inside the last 20 s where YouTube lets end-screen buttons sit. Keep the areas those buttons
  cover empty in step 4.
- Reels and Shorts (9:16): logo video `portrait.mp4`, then 3 s with Like and Follow; a glimpse of 2 s at most.
- The glimpse uses only shots with no open defect, never an invented or generated teaser, never the next film's ending,
  and no release date unless one is fixed. With no footage of the next video yet, make a still it **will really use**
  (owner, 23 December), file it as that video's asset, and show it under "Coming next" and the title.
- **Each line previews its own next video (owner, 23 December 2026).** Earth science line: after the rotation film,
  "What If the Ocean Turned Fresh Overnight?" (owner's choice, 23 December) until the owner says otherwise. Story line:
  Thakurda, then The Selfish Giant, then the next approved story. An Earth film never previews a story, or the reverse.
- **References and credits card (owner, 23 December 2026):** a stylish serif (Cormorant Garamond, the Maison font) at a
  smaller size; every required credit complete and legible.
- Sound: the logo video's own sound, then a passage of the film's own score. A spoken appeal only where an approved
  take exists.
- No reward, pressure or false urgency for a like or a subscription. The logo pixels are never redrawn.
- No video is declared "made for kids" (owner, 23 December 2026). Every film is made and packaged for a general adult
  audience so that this is true. A film that is in fact directed at children is held before publication and brought
  to the owner; it is never published with a false audience declaration.
- The master's sidecar records the end sequence's source files and hashes; a master without it is not complete.

## No plain black or dark opening or closing (owner rule, 10 Dec 2026)

A film never opens or closes on a plain black, dark or empty colour card. Wherever a film shows a title or credits
card (the title right after the welcome, the credits before the subscribe end card), the card sits over a **moving
collage of the film's own approved stills**: the important characters on one row, the important places on the
other, the two rows drifting in opposite directions, dimmed under a soft dark panel so the text reads. The title
drifts left and the credits drift right, and the credits use a different mix of tiles, so the two do not repeat.
The cream hook card and the cream subscribe end card are not plain dark cards and stay as they are.

- Build with `python3 software/scripts/bookend_collage.py` (stills dir, two rows of still names, title, optional
  author, seconds, direction, optional `--audio film.mp4 --audio-ss S` to keep the score under the card). Nothing is
  generated; every tile is an approved film still, chosen by the producer (no still with a gate failure).
- Fade only the text in (0.3 s to 1.0 s). The first frame already shows the collage; never fade up from black.
- The card replaces the old card second for second, so burned-in captions and the score stay in sync.
- Every Bengali string is shaped with raqm (Pillow) or a browser; an ffmpeg `drawtext` or `subtitles` filter breaks
  the vowel signs.
- Check on a contact sheet at three instants per card (start, middle, end) before the film is sent. A first
  frame that is mostly black is a fail.

## Opening and closing order (Thakurda, as built 10 Dec 2026)

hook card 3.5 s (a short verbatim line of the author, no invented plot, shown in quotation marks with the real title and author as the byline underneath, so it can never be read as a different title) -> welcome voice-over 20 s over slow moves
on the film's stills, captions burned -> title over the collage -> story -> credits over the collage -> 3 s
standard logo video with the tap-to-subscribe hand and the Bengali appeal (captions at the top, because the
hand passes the bottom). Join the segments with a stream copy only when every segment has the same codec, profile,
frame rate, time base and audio rate; cut the story on key frames (the cards are scene cuts, so they are).
Pad each segment's audio to its video length first or the audio drifts at the seam.

## The hook card never contradicts the title (owner check, 10 Dec 2026)

The hook line is a quotation, never the title. Show it in quotation marks and put the exact book title and author
beneath it as the byline ("ঠাকুর্দ্দা — রবীন্দ্রনাথ ঠাকুর"). The first build showed the phrase large with only the author
beneath, which reads as a rival title. Before a hook card is sent, compare its title text, the title card, the welcome
voice-over, the thumbnail and the YouTube title: one title everywhere, and the quoted phrase checked word for word
against the source text.

## The welcome's music bed (10 Dec 2026)

Under the welcome voice-over, use the film's own bed: a 21 s passage of the film's VCSL score (Thakurda: `score/vcsl/56704ee3-...wav`, 285 to 306 s), `volume=+4dB` (about -31.9 LUFS), a 1.5 s fade in and a 2.5 s fade out, sidechain-ducked under the voice (`sidechaincompress`, ratio 3, release 600 ms). The mix measured -16.3 LUFS with a -4.4 dBFS peak. `loudnorm` with a true peak of -12 is out of range (the minimum is -9): use the plain gain. A generic passage that nobody has listened to is a draft: the owner's listen decides.

## Caption sidecars for the film with a lead-in (10 Dec 2026)

The master `film-01.srt` and `.vtt` are master-timed: they start at the story. The live film adds a hook, a welcome and a title card first, so a player needs `film-01-live-1080p-full.srt` and `.vtt`: welcome cues at +3.5 s (the hook), story cues at +the measured lead-in, end-card cues at +the lead-in plus the story length plus the credits card. Measure the lead-in; do not add up segment lengths. Thakurda's was 24.80 s (frame match 24.792 s, audio cross-correlation 24.826 s) against a sum of 24.7 s: the body copy starts two frames early. Check by two methods, write both in the `decisions.jsonl` row, and send the sidecar beside the mp4.
