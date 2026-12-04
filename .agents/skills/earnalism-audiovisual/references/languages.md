# Languages: one set of pictures, one voice chain per language

`make --langs bn,en` produces a title in more than one language without making the pictures twice. The source language
(the export's own language) is made first, in the title root. Every other language is a derived language: it gets a
child root, adopts the source's picked pictures, and runs its own narration, its own listen and its own watch. This page
is what exists in `eav/langtext.py`, `eav/langedit.py`, `eav/narrloop.py` and the derived lane of `eav/make.py`. For the
narration loop itself see [make](make.md).

## The text rule: `translations[lang]` and nothing else

A derived language's text is the export's `translations[lang]` block and nothing else. That block is part of the cleared
export the owner's G1 already covers. The text is aligned to the source plan by anchor: a derived scene keeps the source
scene's id and anchor ids, and a paragraph the source plan split across scenes is split again at the same sentence index.

- **No `translations[lang]`:** status `held_no_text`. Nothing is written, nothing is invented and nothing is taken from
  the source language. There is no wait and no row; `make` prints one info line. The title is not published in that
  language.
- **The text cannot be laid onto the source plan** (different unit ids or anchor order, a paragraph with fewer sentences,
  text mostly outside the language's script): status `unaligned`. The wait is root's and names the anchor. The fix is a
  corrected export through book production, then the owner's `rebase-source`. A scene is never guessed.
- **A missing translated title, author or closing** is root's wait before `split-takes`, naming the field and
  `translations[lang]`.
- eav never translated anything and never will: there is no translation step, machine, model or human workflow in P4,
  so a translation is never translated by this skill, only read. A language whose text must be produced is a book
  production task. The text is `never translated` here.

## The child root

`lang-root --root R --lang L` (run by `make`, and in `MAKE_ALLOWED`) creates `R/langs/<lang>/`. It writes the child's
`make/src.json` (the export-shaped document: the translation's units under the source's identity and clearance, labelled
**AI translation**), runs `init`, and writes `plan.json` from `langtext.derived_plan`. `source.json` in the child carries
`derived_from` (the source root and its `source.json` sha256), so a child is tied to the exact source it was made from.

- The child has its **own ElevenLabs and allowance ledgers** (`langs/elevenlabs-ledger.json`, `langs/allowance-ledger.json`
  in R26's sense: a second root of the same edition never shares the parent's ledger). Monthly credit usage and the title
  Modal caps are therefore not shared; the child builds no GPU picture job.
- The child keeps the source's revision and content sha256 (G1 is the source's). `derived_from` pins the source.
- `state.json`: `langs[i].root` is `langs/<lang>`, `langs[i].status` is one of `pending_p4`, `held_no_text`,
  `unaligned`, `active`, `done` (informational, never read for a gate), and every wait of the derived lane carries
  `waiting.lang`. Its text starts `<lang> (AI translation): `.

## Shared visuals: adopt, R13, and the reviewer's derived shot plan

The pictures are made once, in the source root. A derived language adopts them at 0 CU.

1. **The source's G5 freezes the pictures before reuse.** The derived lane is evaluated only when every source film's G5
   approval is in force and the source's own step is G6 (or there is none). Until then nothing is adopted, so the
   pictures cannot change under a language that already reused them.
2. **A derived shot plan.** `langedit.derive_input` lays the source shots again on the derived language's own measured
   narration timing (same subjects, framing, motion and camera; beats re-mapped by sentence; it never adds or removes a
   shot). `make` writes it only where no input exists, as a proposal. The reviewer reads, edits and approves it per scene
   (G4, `plan-shots --approve`); make never approves it.
3. **R13, the coverage check.** `shotplan.check(..., shared=parent_media)` proves the source's media cover the derived
   timing: a Wan shot needs its render frames plus the chain margin (`CHAIN_MARGIN`, the same rule `adopt` enforces) in the
   source's imported chain; a glide or static shot needs its still (and its depth map unless the glide is flat). An
   approval is refused when R13 fails. The message gives both frame counts and seconds. Without R13 passing nothing is
   adopted.
4. **`adopt`.** After the reviewer's approval and an R13 pass, `make` writes `make/adopt/<scene>.json` and runs
   `adopt --spec` into the child: the source's picked stills, depth maps, Wan chains and the scene's music job, each bound
   to the source's exact sha256 and re-verified on adoption, at 0 CU. `adopt` never takes `--reason`; make never passes it.
   A Wan chain spanning several jobs is refused.
5. **Composed music.** `adopt` accepts composed (VCSL) stems only with their verified `licences.json` record: the file is
   the recorded one (sha256), it holds an owned-composition record for every stem, and each record's samples are the
   verified kit's. The record is copied into the adopted job, so `cue` in the child re-verifies it, and refuses once the
   record is gone.
6. **A changed source pick** after adoption (the spec's sha256s no longer match the source's media) is root's wait naming
   the scene. Nothing is re-adopted and the child film is not built. A child never has a picture job: a build step in the
   child is never handed over.

## The derived lane's waits

For a language with text, in `--langs` order, after the source's own G5, the waits are (each carries `waiting.lang`):

| Wait | On | Gate |
|---|---|---|
| the child's narration (`split-takes`, orders, `score`; root's reserve/issue/generate/settle/import) | root, then owner | the loop of [make](make.md) |
| the language's listen | owner | G3, every time |
| each scene's derived shot plan | reviewer | G4 |
| the child film's episodes plan | operator (root names the episodes) | none |
| the language's watch | owner | G5, every time |
| the bundle step for each root | root, then the owner's rights clearance | G6; the source's comes first |

**Per-language G3 and G5 every time, with no standing approval.** The source language's G3 or G5 never passes the
derived language's: each is the owner's approval of that language's own takes or film. Only G4 may stand.

## The label on every surface

A derived language is **AI translation** wherever it shows: the quote row, `make/state.json`, the `Next:` text, the
narration order (`label`), the child's `source.json`, and the film itself. `film.cards` and the assembled film's END card
draw the label line ("AI translation (<language name>)"); `cli._film_label` reads it from the child's record and there is
no flag that drops it.

R10 is applied (root): a unit of `contracts/earnalism.audiovisual-film-bundle.v1` may carry the optional both-or-neither
`language` and `ai_translation_label`. `bundle-film` writes them on a derived-language film's unit (the label from
`cli._film_label`, the language from the child's record) and nothing on a source-language film, whose bundle is
unchanged; the label must be exactly "AI translation" and the importer refuses any other string, a malformed language,
or the label on a film whose language is the edition's own locale. The label cannot be dropped.

## The quote

The quote prices the visuals once. Each derived language's narration is priced from the exact characters its first-pass
order carries: the takes that `eleven.scene_takes` cuts from the derived plan, plus the spoken frames. The English
narration of the thakurda test title is 1433 credits, not the 1428 its paragraphs alone give. The row says "pictures shared
with <source>: it adds US$0.00 and 0.0 CU". A held language keeps `pending_p4` and its missing line; an unaligned one is
not quoted. The owner's `make-quote --record` binds the languages it names; the allowance for a derived language's
narration is its own row of the decided quote (`narrbudget.approved`).

Goldens: the four existing ones (`the-selfish-giant`, `thakurda`, `text-giant`, `series-tides`) are unchanged and stay on
the pre-P4 narration path; `thakurda-bnen` (31 rows) walks the source and then the en lane (one visual set, two voice sets).
