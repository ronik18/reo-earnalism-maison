# Series build: a book manuscript as a series of chapter films

This page is the reference for building a series from a book manuscript, one film per chapter. It follows the work in
order: style pack, scaffold, claims ledger, faceless gate and lint, release order, release pack, weekly feedback.
Everything here is advisory-or-hold: nothing on this page approves, schedules, uploads, pays or calls a service. The
series commands build on [make](make.md) (`--series`), [style packs](style-packs.md) and [sources](sources.md).

## Terms

- **Episode (series)** = one chapter film = an eav **film** (`film-NN`). `season.py` already maps `episodes[].film`.
- **eav `episodes`** = the 3-5 minute parts that `episodes --plan` cuts *inside* a film (gate E1-E4 stays untouched; a
  12-minute chapter film simply has 3-4 parts).
- **Title** = one eav title record for the whole book (data, not code: no title or slug literal lives in the skill).

## Needs the owner

- **Face-gate calibration.** After any edit to `facegate.py`, record the calibration again where the labelled evidence
  lives (a sparse checkout lacks it). From `software/`:
  `python3 -m eav.cli calibrate --gate face --labels ../references/calibration/scene14-labels.json --base <repo root> --record`
  (it records only when there is no false negative). Until then the release pack notes that a faceless pass is a
  screening result.
- **Clearance file.** It must be the owner's (`<title>/clearance.json`, or `--clearance`); the pack stays held without
  one. Its `input_sha256` is the sha256 of the film's own script, the raw bytes of `<title>/episodes/NN.md` (NN as in the
  manifest row's `chapters/NN.txt`), so the clearance covers the script as written; any later edit to that script voids
  the clearance until the owner re-clears. The pack also checks that the film's production record was built from the
  scripts on disk (`script_ok`). Sensitivity clearance (`film-NN/sensitivity.json`) is the owner's too.
- **Decisions.** Choosing the pack, signing off scripts, picking stills, approving, uploading and scheduling.

## 1. Documentary pack

`references/style-packs/political-history-documentary.json` (schema `eav.style-pack/1`, label "Political history
documentary") is the pack for a series about politics and public events. It is a data file in the same layout as
`history.json`; a pack cannot extend another, so every key is written out.

What it allows:

- **Pictures without people.** The prefix asks for archival maps with animated routes, period papers and documents,
  objects (a rifle, a wireless set, a briefcase), architecture and landscapes, hands and the backs of heads at a
  distance, silhouettes, instruments and timelines, in muted ochre, ink-blue and newsprint grey, in wide frames. No word
  of the `visual` block names a face, a portrait, an expression or a likeness (a test holds this).
- **Pacing.** `shot_seconds_hint` is `[5.0, 6.0]` with `cut` and `dissolve` transitions, longer pauses than `history`
  and a slower score (every mood's tempo sits below `history`'s). The hint is advice for `plan-shots`. The upper bound
  is 6 s because rule R1 holds a shot that is not a Wan beat to 6 s.
- **Classification.** `classifier.source_kinds` is `["series"]` only and its cues are political (prime minister,
  parliament, cabinet, viceroy, partition and the like), so a Maison export or a plain text source is never proposed
  this pack and `history` keeps its own sources.

What it does not do:

- **The prefix only steers the look.** `HOUSE_STYLE` (`colab_jobs.py`) appends "expressive faces" to every stills
  prompt, so a pack cannot keep faces out of a picture. The real gates are `facegate --expect-no-face` (section 4) and
  the shot-plan lint L12 (section 4); both exist.
- **Reconstructions are labelled on screen.** Where a picture stages something that was not photographed or filmed (a
  meeting, a speech, a scene reconstructed from a written account), the film shows the label "Reconstruction" on that
  shot. The label is the script's and the shot plan's job, not the pack's (a pack carries look, voices and score
  only), and the reviewer's plan approval checks it.
- **No price.** The pack carries no priced key (`candidates`, `wan_res`, `cap`, `usd` and the rest); pricing comes from
  the quote only.
- **No choice.** The classifier only proposes. The owner chooses the pack with `make-confirm --choose
  political-history-documentary`; nothing that depends on the pack runs or is priced before that.

## 2. Scaffold the book

`series-scaffold` turns a book manuscript into the series folder the `series` adapter reads. It writes text only:
`outline.md`, `episodes/NN.md`, `chapters/NN.txt` and `manifest.json` (see "The manifest" below). It never writes
`factcheck.json` (the reviewer supplies it) or a rights file (the owner signs the scripts off). It refuses to
overwrite, so use a new `--out` folder.

    series-scaffold --manuscript FILE --heading-re RE --title T --language en --source-ref REF --out DIR
                    [--expect N] [--only N ...] [--story FILE.json]

(`--book` is an alias of `--manuscript`.)

- `--heading-re` is the chapter heading line as a regex with named groups `n` and `title`, for example
  `^CHAPTER (?P<n>[0-9]+): (?P<title>.+)$`. Chapter numbers must strictly increase; text before the first heading is
  front matter, not a chapter. The regex is compiled ASCII-only (`\d` means `[0-9]`): write `[0-9]` and anchor it
  (`^...$`). A body line such as `2. a list item` still matches a regex like `^(?P<n>[0-9]+)\. (?P<title>.+)$`.
- The run first prints one line per chapter: `chapter N  <title, first 60 chars>  P paragraphs  C chars`. Read this
  table before trusting a split: a body line that looks like a heading truncates the chapter before it.
  `--expect N` stops the run (exit 2, nothing written) unless the split gives exactly N chapters; always pass it.
- Chapter N becomes episode N with source `{"n": N, "ref": "REF#chapter-N"}`. Every block of the chapter is copied
  verbatim and ends with `[N]`. A sub-heading becomes a cited heading block. Chapter text shaped like `[digits]` is
  refused.
- `--story` is JSON `{"<chapter>": ["introduction", "re-hook", ..., "pointer"]}`. The first line is the introduction
  and opens the script, before everything else; the last goes at the end, the others before the section headings; each
  becomes a `<!-- story -->` block (no claim, no citation). With no story lines the episode has no introduction.
- An episode therefore reads: the introduction (what the chapter covers; it makes no claim and states no fact the
  chapter does not state), then the chapter-name lines (the chapter's own heading blocks, such as "Chapter One" and the
  title, verbatim and cited), then the chapter, with the re-hooks and the pointer around it. A chapter with no heading
  blocks still starts with the introduction.
- For the treatment: scene 1 of each film should be the chapter-name scene, the introduction plus the "Chapter N" and
  title lines. This is a recommendation for the treatment author; the scaffold does not enforce it.
- Drift check: `bookseries.verbatim_problems(script_text, chapter_text)` requires each spoken script block to equal a
  chapter block under `claims.norm` (NFC and whitespace runs only; curly quotes, dashes and no-break spaces are not
  folded). Story blocks are skipped. With `strict=True` it also reports every chapter paragraph missing from the
  script (a cited paragraph rewritten as a story block counts, so the book's hedge sentence cannot vanish quietly),
  spoken blocks out of chapter order, and a chapter paragraph used twice.
- Verify mode: `series-scaffold --manuscript FILE --heading-re RE --verify DIR/episodes` writes nothing and runs the
  strict check on every `NN.md` against chapter NN. It prints one line per problem, led by the file name, and exits 2
  (0 when clean). Run it after any hand edit of a script and before the reviewer starts.
- After scaffolding: the reviewer writes `factcheck.json` beside `outline.md`, the owner signs the scripts off, then
  `source ... --series` builds the export.

### The manifest

The scaffold also writes, for each chapter it scaffolds, `chapters/NN.txt` (NN padded like `episodes/NN.md`): exactly
the chapter text the scripts were verified against, as UTF-8 bytes with no newline translation. Last of all it writes
`manifest.json` (schema `eav.series-manifest/1`; written last, so an interrupted run leaves none):

    {"schema": "eav.series-manifest/1", "title": T, "source_ref": REF,
     "manuscript_sha256": "<sha256 of the manuscript file's bytes>",
     "chapters": [{"n": 14, "file": "chapters/14.txt", "sha256": "<sha256 of that file's bytes>"}]}

`--only` writes only the chosen chapters' texts and rows (the outline lists only those episodes too). Like the scripts, an existing `chapters/NN.txt` or
`manifest.json` is never overwritten, and everything is checked before anything is written. Film N is chapter N (the
title holds one film per chapter, `film-14` is chapter 14), and the manifest is what binds a film's claims ledger to
that chapter: copy `manifest.json`, `outline.md`, `chapters/` and `episodes/` unchanged into the title root, point the ledger's `source.path` at
`chapters/NN.txt` and pin its sha256 (the manifest row's). The binding is the sha256, not the path. The scaffold
prints this copy step; with `--out DIR`, from wherever DIR is named:

    cp -r DIR/manifest.json DIR/outline.md DIR/chapters DIR/episodes <title root>/

Known limits of batched scaffolds (documented, not fixed: the scaffold never overwrites, and merging would edit another
file's rows):

- Each `--only` batch needs its own new `--out`: its `outline.md` and `manifest.json` cannot be shared with another
  batch's. To build one title from several batches, scaffold every chapter in one run (`--only` is for a trial), or
  merge the batches' `episodes` and `sources` entries into one `outline.md` and their `chapters` rows into one
  `manifest.json` by hand (keep `title`, `source_ref` and a 64-hex `manuscript_sha256`) before the copy step.
- `manuscript_sha256` is an audit field. Nothing recomputes it (the manuscript is not in the title root); it must only be
  64 lowercase hex digits and is recorded in `release-pack.json`. The binding is the chapter row's `sha256`.
- The release pack re-hashes only film N's chapter row and file, the one row that film's ledger is bound to. Another
  chapter's file in `chapters/` is not read by film N's pack, so a missing or edited text of another chapter holds that
  chapter's own pack, not this one.

What is checked (a present manifest alone proves nothing; a hand-typed stub fails): `claims` and `series-pack` require
the schema, a non-empty `title` and `source_ref`, a `manuscript_sha256` of 64 lowercase hex digits (the library
function may record null when no manuscript bytes were given; such a manifest never binds), and every row with a whole
number `n`, a 64-hex `sha256` and `file` equal to `chapters/<digits>.txt` naming that `n` (any zero padding). The
release pack also re-hashes `<title root>/chapters/NN.txt` against the row and holds when the file is missing or
changed, and records the manifest's path, its sha256 and its `manuscript_sha256` in `release-pack.json` (`manifest`).

## 3. Claims ledger

Every date, number, quotation and map label a film puts on screen must trace to the book. The ledger lives at
`film/film-NN/claims.json` (schema `eav.claims/1`):

    {"schema": "eav.claims/1", "film": 14,
     "source": {"path": "chapters/14.txt", "sha256": "<sha256 of the chapter file's raw bytes>"},
     "people": ["<real people the book names>"],
     "claims": [{"id": "c1", "shot": "<scene_id>-<n>", "kind": "date|number|quote|label",
                 "text": "<exactly what is shown>", "cite": "<verbatim sentence(s) of the chapter>",
                 "hedge": null}]}

`source.path` is relative to the title root (or absolute). `film` is a whole number and `people` a list of names. Run

    python3 -m eav.cli claims --root R --film N [--manifest PATH]

It prints one line per problem and exits 5 when there is any; a missing ledger, an unreadable chapter text or a film not
in `plan.json` exits 2. It also prints the shot lint's `L12?` advice for `people`. It never edits a ledger or a plan.

Manifest binding: with `--manifest PATH`, or `<root>/manifest.json` when that file exists, the ledger's
`source.sha256` must equal the manifest's sha256 of chapter N (film N). A different text, a film with no chapter row or
anything "The manifest" (section 2) lists as checked is a problem line (exit 5); a named manifest that is missing or
unreadable is one too. With no manifest at all, `claims` prints "claims: no manifest.json; the
release pack will hold until the source is bound" and its exit status is unchanged, but the release pack holds: it
requires the manifest.

Rules (all by comparison with the book's own words):

- The cite must occur verbatim in the chapter text. Only runs of ASCII whitespace are collapsed; curly quotes, dashes
  and no-break spaces are never folded (a straight-quote cite against curly-quote text fails). The sha256 is of the
  file's bytes (a CRLF file hashes as on disk).
- `text` must be a whole token of its cite ("1,000" is not in "11,000" or "1,000,000"; "998" is not in "1998").
- Hedge rule: the book's hedges (reported, reportedly, claimed, alleged, according to, estimated, said to, about,
  nearly, roughly) are read from the WHOLE chapter sentence(s) the cite touches, never from the cite alone, so a
  trimmed cite cannot drop one. Every such hedge must be declared in `hedge` (several: comma-separated, e.g.
  `"reportedly, about"`); a hedge the book does not use is refused. The skill never adds a fact the book lacks and
  never drops the book's hedge.
- The screen keeps the hedge: the shot's subject must carry each declared hedge as a word (a card reading "3,000
  KILLED" with hedge "reportedly" fails).
- Every on-screen literal of a shot's subject needs a claim for that shot. The literals err on the safe side
  (anything that may read as a fact on screen):
  - Every number of any length, 1 and 2 digits included ("26", "40"): digits with commas or dots inside ("3,000",
    "1.5", "26.11.08"); a number grouped with spaces, no-break or thin spaces, such as "5 000", is one number. It is
    covered only by a claim whose text holds the same number (same digits, thousands separators ignored, so "5 000" is
    never "3,000"). Shot numbers and ordinals written in a subject ("shot 3", "the 2nd reel") are literals too, by
    design: leave them out of the subject or cite them. Digits of other scripts are digits (a Bengali "১৯৭১" is a
    literal and is covered only by the same digits).
  - A date or ratio written with slashes ("26/11", "26/11/2008", "5,000/10,000", "1.26/11") is ONE literal, covered
    only by a claim text holding it as a whole token ("26/11" is not covered by "26" or by "26/11/2008", and the
    numbers 26 and 11 of a claim's "26/11" do not cover a lone "26").
  - A double-quoted fragment ("..." or curly double quotes) is covered by any claim text that contains it. So is a
    single-curly-quoted span (‘...’) whose opening mark does not follow a letter or digit, whose closing mark is not
    followed by one, and which holds a space or 2+ letters: the apostrophe of "don’t" or "India’s" never opens a span
    ("India’s 1998 test" has only the literal 1998).
  - A straight-single-quoted span ('...') follows the same rules (the opening mark not after a letter or digit, the
    closing mark not before one, a space or 2+ letters inside). A straight apostrophe cannot be told from a closing
    mark inside a word, so the span ends at the first mark not followed by a letter or digit: 'don't go' is one span,
    "India's 1998 test" has only the literal 1998. This errs on the side of flagging more.
  - A dotted abbreviation of capitals (U.S., U.S.A., U.K, M.P.: two or more capitals joined by dots, the last dot
    optional) is a label, covered by a claim text holding it as a whole token (U.S.A. is not in "U.S.A.S."). Lowercase
    "e.g." and "i.e." are not flagged.
  - An ALL-CAPS token of 3+ ASCII capitals (NATO, ISRO, DRDO) is a label, covered by a claim text holding it as a
    whole token, case-sensitive ("Nato" in the book does not cover NATO on screen). "I", "TV" and other 2-letter
    tokens are not labels. An ALL-CAPS hedge word on screen ("REPORTEDLY") is a label too and the book's
    "Reportedly" cannot cite it: write the hedge in the book's case.
  - Production jargon in a shot subject counts too: a lens size ("35mm" gives 35), an aspect ratio ("16:9" gives 16
    and 9), screenplay capitals (EXT, DAY, POV, INT) are on-screen literals under these rules. Rewrite the subject so
    the jargon is not in it (camera notes belong in the plan's framing and camera fields), or cite it.
- `kind` is one of date, number, quote, label; ids are unique; `shot` must be a shot of the film's approved shot
  plans. A missing, unreadable or unapproved shot plan is a problem line.

Known strictness (by design):

- "about" in the cite's sentence is a mandatory hedge: declare it in `hedge`, and it must then appear on screen.
  "est." does not satisfy "estimated" (hedges are matched as whole words).
- Lakh grouping must be written the same way in the claim text and on screen ("1,50,000" is not "150,000"; a spaced
  "5 000" equals "5,000", but Indian grouping equals neither).
- Sentence detection deliberately over-merges. A sentence (the hedge scope) ends at `.` `?` `!` only when the end of
  the text, a capital letter or an opening quote follows AND the word before it is a lowercase word of 3+ letters (not
  an abbreviation such as retd, etc, approx, dept, govt), a number, or a closing quote or bracket. A capitalised or
  ALL-CAPS word (Mr., Goa., NDRF.), a dotted or hyphenated token (M.P., Lt.-Gen.), a short word and any ellipsis never
  end one, so a hedge in a neighbouring clause may be demanded. Paraphrase the cite, declare the hedge, or add a blank
  line (it always ends a sentence). A lowercase abbreviation outside the list can still end one early.

## 4. Faceless gate and L12 lint

### Faceless gate (exists)

    python3 -m eav.cli facegate <still|folder> ... [--out <dir>] [--fresh] --expect-no-face

This is for documentary stills that must show no person (maps, documents, objects, the back of a head). The existing
face gate runs unchanged. A file in which it judges a face (an eye white on skin with an iris or pupil) FAILS with "a
face was found where none is allowed". An image that cannot be read FAILS ("could not be judged"); it never passes as
faceless. Each `<key>.face.json` records `expect_no_face` and `faces_found` (the number of sampled frames with a face
judged). A pass proves only that this classical eye-on-skin detector FOUND no face, not that none exists (a mask, a
profile or a heavily stylised face can slip through), so the owner's pick and review of the sheet stay the gate.
`--expect-no-face` cannot be combined with `--expect-face` (exit 2). A cached `face.json` is reused only when its
`expect_no_face` value matches the request. The L12 lint lines for the film's shot plans are shown beside the faceless
verdicts in the `series-pack` output (section 6).

### Shot-plan lint L12 (exists)

`shotlint.lint(sp, names=())` adds the advice code `L12?` when a shot subject asks for a face or names a real person.

- Face words (whole words): face, faces, portrait, likeness, lookalike, smiling, frowning, grimacing, expression, eyes,
  "close-up of a man", "close-up of a woman".
- Names: any whole name token of 4+ letters (case-insensitive) of a real person in `names`; `claims` passes the
  ledger's `people`.
- L12 is advice, never a refusal. Silhouettes, maps and "the back of a head" do not trigger it. It is broad on
  purpose ("eyes of a needle", "the north face of a hill" and a name that is also a word, such as "Will", flag too):
  read each flag and decide.

### Trap: where the release pack's face verdicts come from

The release pack reads `qc/faces/<scene>/<key>.face.json`, where `<key>` is the shot key `<scene>-<n>` for a still (a
clip keeps its own take key), and accepts it only when it was judged with `expect_no_face` and records the sha256 of the
current pick. `facegate` names each verdict after the file's stem and has no `--key` option, and a pick is a candidate
file named `<key>--cN`, so gating the picks themselves writes `<key>--cN.face.json`, which the pack never reads. Gate
the assembled stills instead: `film --shots` links every picked still into `film/film-NN/stills/` as `<scene>-<n>`
(a hard link, else a copy, so its sha256 equals the pick's). From `software/`, like every command here:

    python3 -m eav.cli facegate <title>/film/film-NN/stills/<scene>-<n>.png ... --out <title>/qc/faces/<scene> --expect-no-face

(or the whole `<title>/film/film-NN/stills/` folder; verdicts of other scenes' stills then land in that folder too and are
ignored). For a Wan shot, gate the picked chain's clips (`<title>/film_clips/<job>/clips/<k>.mp4`) into the same folder. Never
rename a pick to `<scene>-<n>`: the pick record names `<key>--cN`, and a renamed pick stops every reader of the picks.
Re-run `film --shots` first when a pick changed since the last assembly (the old link would be judged, and the pack
then calls the verdict stale).

Which command writes the faceless verdict: only `facegate --expect-no-face --out <title>/qc/faces/<scene>`. When that
`--out` is a `qc/faces/<scene>` folder, `facegate` prints a `NOTE` for every file whose stem is not `<scene>-<n>` (or a
clip's take key, `<scene>-<n>` plus letters, or `-cK`) and so would write a verdict the pack never reads, such as a pick
named `<key>--cN`; the pack's own "no face verdict" reason also lists the other verdict files it found there. A rerun
of `qc` rewrites the same verdict files, and it keeps the faceless declaration: a key whose existing verdict has
`expect_no_face` true is judged again as faceless (a face still fails it), unless the shot plan names a character for
that shot (then `expect_face` wins and the pack holds). A shot never judged with `--expect-no-face` is still judged as
an ordinary shot by `qc`, and the pack holds it until `facegate --expect-no-face` has run. To drop a declaration,
delete that verdict file.

An unreadable image fails (`faces_found=n/a (unreadable: no frame was judged)` is printed, never a count of 0); without
`--expect-no-face` an unreadable file is `NOT RUN` and counts as a failure.

## 5. Season release order (optional)

`eav season` normally releases episode `n` in weekly slot `n`. The season input may carry an optional
`"release_order": [n, ...]`, a permutation of `1..N` in release sequence (`[2, 3, 1]` releases episode 2 first). The
order is a hypothesis the owner and analytics revise; the planner only validates it.

- Episode `n`'s release date is the first slot date plus (its position in `release_order` minus 1) weeks; its two
  Shorts follow that date. `n`, `next` (always `n + 1`), the Shorts' `ends_on` rules and `check_short` are unchanged,
  and each language's playlist `episodes` list stays chronological.
- With `release_order`, every episode also carries `release_index` (its 1-based release position) and
  `pointer_unreleased` (true when its `next` episode goes out later). When it is true, change the Short's pointer or
  the order before posting.
- A repeat, an omission, an invented number, a non-list or a non-integer raises a ValueError naming the problem.
  Without the key the output has no `release_index` or `pointer_unreleased`.

## 6. Release pack and hold

    python3 -m eav.cli series-pack --root <title> --film N [--clearance F] [--sensitivity F]

reads one film and writes `film/film-NN/release-pack.json` (`eav.release-pack/1`). Its `status` is exactly `held` or
`ready_for_owner_review`; it never says approved, published or scheduled, spends nothing, calls no provider and edits
none of the owner's files.

Exit codes: 0 only when the status is `ready_for_owner_review`; 5 when `held` (the reasons are printed and stored in
the pack, the same convention as `claims`, so an exit-code gate never reads a hold as success); 2 when there is no
`record.json`, the film is not in `plan.json` or `references/series-sensitivity.json` is malformed.

The pack holds unless all five pass:

| Key | Passes when |
| --- | --- |
| `claims_ok` | the claims gate (section 3) finds no problem: ledger present, every shot plan approved and unchanged, and the series manifest (`<title>/manifest.json`, required: a missing or unreadable one holds) binds the ledger's source to film N's chapter |
| `faceless_ok` | every CURRENT picked medium (the picked still of a still shot, every clip of a Wan chain, as `film --shots` would assemble them now) has a `qc/faces/<scene>/<key>.face.json` judged with `expect_no_face`, passing, no review finding, `faces_found` 0, at least one frame sampled, AND recording the sha256 of that very file. A replaced still (its old verdict is "stale"), a pick with no verdict ("missing"), a chain with only some clips judged ("partly judged"), an unreadable image or verdict, a pick the reader cannot find, and a verdict made by another face gate than the current one (its `version`, `code_sha256` or `thresholds` differ from `facegate`'s own, or are missing: "judge it again") all hold |
| `sensitivity` | every item of `references/series-sensitivity.json` is `cleared`; the owner clears them in `film-NN/sensitivity.json` as `{"cleared": [ids], "by", "quote"}` (a missing or malformed file clears nothing) |
| `clearance_ok` | the owner's clearance file (default `<title>/clearance.json`, an `eav.source-clearance/1` block) verifies against its evidence and the policy and covers every active region (IN, US, GB, SG, PH, TH), and its `input_sha256` equals the sha256 of the film's own script (`<title>/episodes/NN.md`, raw bytes; a missing script or any edit after clearing holds, and the pack records it as `clearance_binding {script, sha256}`); a missing or malformed file holds, with a reason starting "clearance" |
| `script_ok` | the film's production record was built from the scripts now on disk: `<title>/record.json` holds `source.adapter.input_sha256` (what `make --series` records) as 64 lowercase hex digits, and it equals `series.scripts_sha256(<title>/outline.md)` (the outline and every episode script it names) as the files are now. A missing, unreadable or malformed record, a missing or non-hex hash of any type, a missing or unhashable outline or script, and a script edited since the film was built all hold, with a reason starting "script:"; the film must then be rebuilt from, and re-signed against, the edited scripts, and the owner's clearance re-bound. The pack records `script_binding {recorded, now}` |

The sensitivity items: contested figures keep the book's graded wording; no private conversation is dramatised; no
partisan framing of a living leader; Kashmir, 1984, the Emergency and communal violence use the book's wording only;
reconstructions are labelled on screen; the platform's synthetic-media disclosure is the owner's step at upload; the
defamation and speech-law read for the six active regions is the owner's clearance.

`face_gate.thresholds_calibrated` and `notes` carry the calibration status. The pack recomputes it from the
calibration record for the current gate (`calibrate.status`: the record must match the thresholds, the labels and the
gate's own code sha256) and never reads the verdict file's `thresholds_calibrated`; it is true only when every
verdict is clean. `face_gate` also records the gate `version` and `code_sha256` the pack compared. While the thresholds
are uncalibrated, a faceless pass is a screening result, not certification, and the pack says so (a note, not a hold).
The pack does not re-run the gate: it trusts a verdict's recorded sha256 only if the verdict was made by the current
gate (version, code, thresholds), so after any gate change rerun `facegate --expect-no-face`. The shot lint's `L12?`
lines for the film's plans (with the ledger's `people`) are printed in the pack's notes, beside the faceless result,
and kept in `release-pack.json` as `l12_advice`; they are advice and never hold.
`ready_for_owner_review` means only that the owner may now review; approval, upload, publishing and scheduling stay
with the owner.

## 7. Weekly feedback loop

1. The owner exports the YouTube Studio CSV (content table) and drops it where root can read it. Signups, if wanted,
   come from Maison's `funnel_report` as a JSON map.
2. Root runs

       python3 -m eav.cli analytics --root <title root> --csv <export.csv> --week <YYYY-Www> [--signups <map.json>] --record

   - `--record` needs `--week`. It writes the report to `<root>/analytics/<week>.json` and appends ONE row to
     `<root>/decisions.jsonl` (`kind: "other"`, `what: "analytics <week>: keep|repackage|stop"`, `evidence:` the report
     path). Under 10 videos the row's `what` carries the noise caution.
   - Without `--record` the decision log is untouched and `<root>/analytics/` is not created (the report goes to
     `make/analytics/<week>.json` or `--out`).
   - Re-running the same week appends no second row (the report file is rewritten); a damaged log line is skipped.
3. The decision is advice for the owner; nothing is changed, posted or unpublished.
4. Root writes lessons from a week's outcome (`references/lessons.md`, with an `outcome` row in the log). `evolve` is
   not fed by analytics.
