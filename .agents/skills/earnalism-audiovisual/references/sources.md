# Source adapters and language data

## Language constants live in data (Task 11)

No language- or voice-specific number is typed in `eav/`. Each is read from a file, validated on load, and an
unknown language is refused with an error that names the file.

| Constant | File | Read through |
|---|---|---|
| story profile, caption characters per second (default 20), passage-length estimate, script block | `references/languages.json` (`eav.languages/1`) | `eav/languages.py` |
| narrator characters per second (`bn` 10.6, `en` 10.4) | `references/voices-elevenlabs.json`, `<lang>.narrator.cps` | `eleven.narrator_cps(lang)` |
| voicecheck limits (Parler and ElevenLabs), word-check margin, ceiling, minimum takes, jump floor | `references/calibration/voicecheck-limits.json` (`eav.voicecheck-limits/1`, with the calibration notes in `provenance`) | `voicecheck.load_limits()` |

ESTIMATE to re-measure: `languages.json` gives `en` a `passage_cps_estimate` of 13.0. That is the Bengali estimate,
which the code used for every language before the move; it was copied explicitly so that nothing changed. Measure
it on the first English takes and replace it.

`voicecheck.normalise` maps every Unicode decimal digit (category Nd) to its ASCII digit. Bengali digits map exactly
as before; Devanagari and the others are new.

Behaviour that changed on purpose: `split-takes` without `--cps` now uses the narrator's rate for the root's
language, so an English root defaults to 10.4 (it was 10.6 for every language). A provisional quote
(`makequote`) for an English film reads the same roster rate. Adding `cps` to the roster changes its sha256; plans and
imports record `roster_sha256` but do not compare it, so earlier plans keep working.

## Source kinds and how `make` takes each (P2)

`eav make` takes any cleared source with no title-specific code. The kind is detected from the input, never
guessed from a name (`makestate.SOURCE_KINDS = ("maison_export", "text", "series")`).

| Kind | Input | Command | G1 (rights) is passed by |
|---|---|---|---|
| `maison_export` | a Maison edition export `.json` | `make SRC --root R --langs ...` (unchanged from P1) | the export's own clearance evidence |
| `text` | one `.md` or `.txt` file, or a folder of them | `make SRC --root R --slug S --source-lang L --rights RIGHTS.json` | the owner's `eav.source-rights/1` file |
| `series` | an outline `.md` (JSON front matter) with one cited script per episode | `make OUTLINE.md --series --root R --slug S --source-lang L --rights SIGNOFF.json` | the reviewer's fact-check, then the owner's sign-off |

- `--slug` and `--source-lang` (`en` or `bn`) are required for `text` and `series` before `record.json` exists and are
  never inferred; `make` stops and names the missing flag. `--rights` is optional: without it G1 waits on the owner.
- The adapters run in-process, write only `<root>/make/src.json` (the Maison export shape plus `clearance` and
  `adapter`), and `make` feeds that to `init`. Ids are deterministic (`uuid5` of the input sha), so the same input gives
  the same bytes. `edition_id` is `x-<kind>-<slug>`, stable across text edits.
- **Rule: a URL is never a source.** `make` refuses any `://` input and names what it accepts. A `ref` inside rights evidence
  may cite a URL for the reader; it is never opened. No adapter fetches anything.
- **EPUB is not yet supported.** Convert to Markdown or plain text, or use a Maison export.
- Translation is not an adapter step. `--langs bn,en` goes through `make` as before, and the English side stays
  labelled **AI translation** everywhere.

## The Markdown subset (`text` and series scripts)

Accepted: ATX headings `#` to `###` (each heading becomes `kind: "heading"` and opens a scene); blank-line-separated
paragraphs (one paragraph each); `>` blockquote blocks (verse: line breaks kept); `*x*`, `_x_` and `**x**` emphasis
(markers removed); `[text](url)` (the url is dropped and recorded, never opened). A folder gives one unit per file in
natural order (`01`, `02`, `10`). Plain text is split on blank lines. Hidden files are listed as ignored.

Refused, with the line number, never dropped: tables, images, raw HTML, fenced or inline code, footnotes, horizontal
rules and setext headings, a link-only line, headings deeper than `###`, a visible file that is not `.md` or `.txt`, and
text that is not in the language given by `--source-lang`.

## The owner's rights evidence (`eav.source-rights/1`)

**The owner writes this file. Claude never fills `basis`, `by`, `quote`, `at` or `input_sha256` for the owner, never
writes a sign-off, and never copies an example into a title.** One exception (owner, 12 Dec 2026: "Write the
Kabuliwala rights file for me."): when the owner, in their own message, tells Claude to write the rights file of a
named title, Claude may write it from the owner's own words already given (their clearance approval as `quote`, the
instruction as `owner_approval`), with `by` stating that Claude wrote it on the owner's explicit instruction, and logs
the instruction in that title's decisions.jsonl. Never without such a message, never for a title it does not name,
never with words the owner did not write. `make` prints the input's sha256 and what is missing.
The file is a template here (`sourcerights.TEMPLATE_FIELDS`: schema, basis, by, quote, at, input_sha256, regions,
evidence, licence, owner_approval):

- `basis` is one of `public_domain`, `owner_licence`, `owned_original`. It has no default; a missing, null or unknown
  basis is refused.
- `by`, `quote` and `at` are the owner's name, words and time; empty is refused. `owner_approval` is optional but
  refused if present and empty.
- **Draft rule:** a capital `DRAFT` anywhere in the file (for example `DRAFT_PENDING_OWNER_APPROVAL`) refuses it. An
  unapproved draft is never evidence.
- `input_sha256` must equal the adapter's input sha, so the evidence is bound to the exact text.
- `regions` must give a status for every code in the `whitelist` of `contracts/publication-policy.json` (IN, US, GB, SG,
  PH, TH today; the code reads the list from the policy and never types it). The status must match the basis:
  `public_domain` for `public_domain`, `licensed` for `owner_licence`, `owned` for `owned_original`. Extra listed codes
  are recorded under `ignored_regions` and never count as clearance. A missing or unreadable policy fails closed. If the
  whitelist changes, G1 reopens.
- `evidence` is a non-empty list of `{path, sha256, ref}`; each file must exist (relative paths resolve against the
  evidence file) and match its sha256. `owner_licence` also needs `licence: {path, sha256}`.
- A `series` accepts only `owned_original`.

One example per basis (placeholders in angle brackets are the owner's to fill):

`public_domain`
```json
{
  "schema": "eav.source-rights/1",
  "basis": "public_domain",
  "by": "<the owner's name>",
  "quote": "<the owner's own words clearing this text>",
  "at": "<ISO time>",
  "input_sha256": "<sha256 of the input, as make prints it>",
  "regions": {
    "IN": {
      "status": "public_domain"
    },
    "US": {
      "status": "public_domain"
    },
    "GB": {
      "status": "public_domain"
    },
    "SG": {
      "status": "public_domain"
    },
    "PH": {
      "status": "public_domain"
    },
    "TH": {
      "status": "public_domain"
    }
  },
  "evidence": [
    {
      "path": "evidence.txt",
      "sha256": "<sha256 of that file>",
      "ref": "<where the evidence came from; never opened>"
    }
  ]
}
```

`owner_licence`
```json
{
  "schema": "eav.source-rights/1",
  "basis": "owner_licence",
  "by": "<the owner's name>",
  "quote": "<the owner's own words clearing this text>",
  "at": "<ISO time>",
  "input_sha256": "<sha256 of the input, as make prints it>",
  "regions": {
    "IN": {
      "status": "licensed"
    },
    "US": {
      "status": "licensed"
    },
    "GB": {
      "status": "licensed"
    },
    "SG": {
      "status": "licensed"
    },
    "PH": {
      "status": "licensed"
    },
    "TH": {
      "status": "licensed"
    }
  },
  "evidence": [
    {
      "path": "evidence.txt",
      "sha256": "<sha256 of that file>",
      "ref": "<where the evidence came from; never opened>"
    }
  ],
  "licence": {
    "path": "licence.txt",
    "sha256": "<sha256 of the licence file>"
  }
}
```

`owned_original` (the sign-off of a series' scripts)
```json
{
  "schema": "eav.source-rights/1",
  "basis": "owned_original",
  "by": "<the owner's name>",
  "quote": "<the owner's own words clearing this text>",
  "at": "<ISO time>",
  "input_sha256": "<sha256 of the input, as make prints it>",
  "regions": {
    "IN": {
      "status": "owned"
    },
    "US": {
      "status": "owned"
    },
    "GB": {
      "status": "owned"
    },
    "SG": {
      "status": "owned"
    },
    "PH": {
      "status": "owned"
    },
    "TH": {
      "status": "owned"
    }
  },
  "evidence": [
    {
      "path": "evidence.txt",
      "sha256": "<sha256 of that file>",
      "ref": "<where the evidence came from; never opened>"
    }
  ]
}
```

## A changed text needs new rights

The evidence binds the exact input. If the text changes after `init`, G1 reopens and `make` waits on the owner: the
owner writes new evidence for the new `input_sha256` and passes it with `--rights`. `make` then refreshes
`<root>/make/src.json`; **the owner runs `rebase-source`** (the command `make` prints; `make` never runs it) to move the
edition to the corrected revision; a revision that changes a word is taken only with `--against <saved real source
text> --against-name "<which printing>"`, and only when every changed reading stands in that text (owner, 16 Dec 2026;
[record](production-record.md), Correcting a published text). A changed policy whitelist reopens G1 the same way. A forged `make/state.json`
never passes G1: the gate is re-derived from the evidence and the record.

## The series outline

`outline.md` is a JSON object between two `---` lines (no YAML), then free notes that are never spoken:

```
---
{"schema": "eav.series-outline/1", "title": "...", "language": "en",
 "episodes": [{"n": 1, "title": "...", "script": "episodes/01.md"}],
 "sources": [{"n": 1, "ref": "<what the claim rests on>"}]}
---
```

- Each episode script uses the Markdown subset. The adapter emits the episode heading itself; a script must not repeat
  it.
- **Citation rule:** every paragraph carries a citation `[n]` naming an outline source (several allowed, `[1][3]`),
  unless it is narrative framing marked by `<!-- story -->` alone on the line above it. The marker `[n]` is stripped
  from the spoken text and kept in `citations`. An uncited paragraph is refused with its line number.
- **Fact-check (reviewer):** `factcheck.json` beside the outline, schema `eav.series-factcheck/1`, `scripts_sha256`
  (outline plus every script, in order), `by`, `"role": "reviewer"`, and one claim per (paragraph, citation) pair:
  `{anchor_index, n, verdict, note}`, verdict `supported`, `unsupported` or `unclear`. `anchor_index` is the 0-based
  position among all emitted paragraphs, episode headings included. Only `supported` passes; a pair with no verdict is
  unreviewed and G1 waits on the reviewer. A changed script invalidates it through `scripts_sha256`.
- **Sign-off (owner):** after the fact-check passes, G1 waits on the owner's `owned_original` evidence whose
  `input_sha256` is the scripts sha. Claude never writes it.

## Hand-over

Book production (not `make`) imports an adapter source into Maison; publishing stays gate G6, the owner's. A dry run
certifies the order of waits, not rights or providers.

## Still pending

The title-literal guard (`tests/test_title_literals.py`, `tests/fixtures/title_literals_pending.json`) lists 13 remaining
pending entries. All are in `eav/cast.py` (the Parler speaker names per language, request R1): that file is the
integration line's, so root moves them into the voice rosters. Nothing else in `eav/` names a title.
