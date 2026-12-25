# Release package text for "What Would Happen If Earth Stopped Rotating?" (first draft, v1)

DRAFT v1, not reviewed, not approved. Written on 18 December 2026 (08:45 to 08:59 UTC) by a worker for root, before
any master exists. Everything here is text and checks. Nothing is published, uploaded, scheduled or sent, no image or
video is made, and nothing in this folder is a rights clearance or legal advice. Every fact comes from a file of this
repository; where the files were silent, the gap is listed below and was not filled from memory.

## Files

| file | what it is |
|---|---|
| `description-youtube-v1.md` | The YouTube description. Section A is the exact paste block (4,997 characters as of 22 December 2026, updated to script v7.7 with the Delta T reference; chapter lines at timing v7; the upload code's limit is 5,000 and it refuses angle brackets). Section B is the full source list with addresses, which does not fit. Section C lists the judgement calls. |
| `source-labels-v1.json` | For each of the 56 source rows the script's tags cite, the strings the description must contain; the checker ties each string to the row's own title, publisher or address in `sources.md`. |
| `titles-and-thumbnail-v1.md` | The working title, four alternatives each checked against a script sentence with its over-claiming risk, and the thumbnail brief (no image). |
| `chapters-v2.json`, `chapters-v1.json`, `make_chapters.py` | 14 chapters derived from `timing/timing-v7.json` (v1: timing v5, history) and the contract's scene list. Rebuild: `python3 -I production/audiovisual/earth-stops/release/make_chapters.py --made-at <UTC time>` from the repository root. |
| `instagram-adaptation-plan-v1.md` | A plan for one 9:16 teaser (about 51 s, letterboxed, no crop), the closing card, and caption text. No file is rendered. |
| `synthetic-disclosure-v7.md`, `package-v7-prepared.json` | The prepared (not decided) synthetic-content statement, with the website-list versus social-distribution note; the file hashes of the prepared text with the master hash pending. |
| `check_package.py`, `tests/test_check_package.py` | The fail-closed checker and its 77 tests (one passing package, a failing variant per check, the required-credit cases, and two tests on the real draft). Every `required_credits` string with placement `description` of a row the film uses must appear in the description word for word, and the refusal names the row; an unused row is not demanded. Run `python3 -I production/audiovisual/earth-stops/release/check_package.py`. `--forbidden-names-file` takes a file kept outside the repository, one name per line, which must appear nowhere in this folder. |

Contract rows that govern the package (`prove/contract-v3.json`, frozen 18 December 2026 07:58:50 UTC): R-F2 (title and
thumbnail), R-F3 (sources and illustrative parts), R-E6 (lecture-notes reference), R-E7 (shot 24, NASA credit, no
endorsement), R-E5 (no agency as speaker), R-E1 and R-E2 (rights and attribution), R-E3 (synthetic voice and the
platform label), R-F1 (captions), R-E4, gate c7 and X-C7 (publication is the owner's); X-EF-H6, X-FS-2 and R-B2 for what
the thumbnail may show.

## What must be redone when the master exists

Since 22 December 2026 (script v7.7) the chapter lines follow `chapters-v2.json` (timing v7, PROPOSED); `titles-and-thumbnail-v1.md` was not re-read.

1. Chapter times against the master (rebuild `chapters-v2.json`, paste the new lines into the description). They are the
   plan's times from timing v7 (film end 8:56.6); each label is rounded down to a whole second, so a chapter opens up to
   a second before its first frame.
2. The thumbnail: cut from the accepted master's frame, never from a plate file; reviewed against R-F2 by the principal.
3. The credits against the final rights ledger. The description repeats each attribution line of `rights/assets.json`
   word for word; the checker fails if the ledger changes and the text does not. The music rows are still a draft in
   `sound/music-rights-draft-v1.json` and are not in `rights/assets.json`.
4. Section B's home: the 5,000-character limit forced the description to name most sources by title only (the NOAA pages
   by title and address). Where the full list with addresses lives (a page, the first comment) is the owner's decision;
   no such page exists in the repository.
5. The Instagram teaser's cut points, closing card and phone viewing; the platform labels (below).
6. Re-run the checker and the tests; the description is 3 characters under the limit, so any line added must replace one (the night-lights credit line was added on 18 December 2026 by trimming three sentences of the introduction: a duplicate sentence on what the film separates, a duplicate on drawn diagrams and generated stars, and a longer opening sentence on the unanswered questions; the credits block still carries the same content). The NOAA-initials exemption now covers a line that is word for word either the `attribution` or a description `required_credits` string of a row whose origin is `third_party_published_conditions`, and nothing else.

## Gaps: evidence I could not find or that is not settled (most important first)

1. Rights for a worldwide post. The NASA data rows are `regions: ["US"]`, the night-lights rows `unverified` with no
   region, and the photograph's note says use outside the US, on worldwide platforms and in promotion (thumbnail,
   teaser) is not established (`rights/nasa-iss071e067117-evidence.md` section 8). This package therefore avoids the
   photograph in the thumbnail and the teaser, and the release gate will hold the film for YouTube and Instagram until
   evidence exists. Not decided here.
2. Voice and music terms. `voice-magellan` and `model-elevenlabs-v4` say "terms not read" and `commercial_use`
   `unverified`; the ACE-Step music rows are `unverified`, with the model revision and weight hash missing from the
   generation record. The description states what was used (synthetic voice, AI-generated music) and makes no claim of
   authorship or ownership about either.
3. NOAA's "agency identification" clause is a lawyer's question (`rights/script-clearance-v2.md` section 7, still open in
   v3). I applied that record's fail-closed fallback: NOAA pages by title and address only, no agency initials in the
   description (the checker enforces it), and the non-endorsement line names NASA only ("no other agency whose pages are
   listed"). `rights/disclosure.json` still has the line "Neither NASA nor NOAA reviewed or endorsed this film"; that
   line and this draft differ on purpose.
4. Platform labels. YouTube's altered-or-synthetic label is the owner's decision (R-E3; `platform_label` is null).
   Instagram's rules are in no file of the repository. Neither is filled.
5. `rights/disclosure.json` has no field for synthetic music or sound (the draft music record says it is needed) and no
   statement that the script was developed with AI assistance. The description says both; the second rests on the
   owner's statement of 18 December 2026 quoted in `rights/script-clearance-v3.md` section 3. Root should confirm both
   lines, and the voice-credit line, which sits beside the owner's 28 November rule that no narration-voice credit
   appears in a film (`skills/earnalism-audiovisual/references/film-recipe.md`, R9) although `disclosure.json` lists it for the description.
6. Source references that are incomplete or secondary in `sources.md`, written as they stand and not completed: F-35
   (the Royal Society paper) prints no author names; F-28.2 is a Wikipedia page that cites the Energy Institute review,
   and the primary receipt for the 2024 energy figure lives only in `rights/script-clearance-v3.md` section 2a (a
   branch of another worker), not in the register; P-04's NOAA reference was not opened; several rows are Wikipedia
   pages; F-10.7 and the other arXiv rows name authors only as the ledger prints them. The arXiv title of the lecture
   notes is the abstract page's ("Fluid Dynamics ...", capital D), the PDF prints a lower-case d; the first names of
   the two authors come from `rights/script-clearance-v2.md` section 7a, which read the arXiv record.
7. "The script's evidence ledger" is `sources.md` (with the review files); I found no separate v7.5 ledger file.
8. Captions: v5 exists (`captions/`) but R-F1 asks for a human review that has not happened, so the description does not
   say captions are available.
9. The thumbnail brief proposes up to four words (the task) while `skills/earnalism-audiovisual/references/promo.md`
   shapes a thumbnail as the title only; its 390 px legibility numbers (cap height at least 12 per cent of the height,
   contrast 4.5 to 1) are my proposal, no record sets them. Shot 24's caption width in a crop is an estimate (about
   1,700 px); no crop survivor can be named before the shot specifications or the master are measured.
10. No hashtags are used (the allowance is three); the person who photographed shot 24 is not named anywhere, and the
    checker's `--forbidden-names-file` exists so root can add the name without writing it in the repository.

## Records that disagree

- `production/audiovisual/earth-stops/README.md` still says contract v2 governs and names script v7.4; contract v3 (frozen
  18 December) names v7.5.
- The photograph's id is "ISS071-E-067117" in the owner's words and the contract, "ISS071-E-67117" in NASA's archive and in
  the rights row's required courtesy line. I used the rights row's form, because the line must match it word for word.
- The timing file numbers sentences differently from the script: shot 36 is sentences 42 and 43 there but S44 and S45 in
  the script, and the last shot is S75 against S77. This package uses the script's numbers (the review files use them).
- R-E5 lets the description carry a line that no agency reviewed or endorsed the film, while R-E7 says no "wording of
  endorsement" in the description. I read R-E7 as meaning wording that claims endorsement; a reviewer should confirm.
- `direction-manifest-v4.md` row 65 (end card, 4.5 s, "via Wikimedia Commons") and row 59 ("rendered from satellite data,
  not a photograph") are older than amendments 5 and 7, which replace the first and exclude the second from shot 24.

22 December 2026: `chapters-v2.json` (timing v7, PROPOSED; film end 8:56) is the current list and the description's chapter
lines follow it; `chapters-v1.json` (timing v5) is kept as history. `make_chapters.py` now writes version 2 from timing v7.

## Pack for private master V13 (24 December 2026)

A maker's draft for V13, which is not a release master; rebuild against the accepted master. Nothing is published.

| file | what it is |
|---|---|
| `description-youtube-v5.md`, `check_package_v5.py` | the description (contract v7 checks) |
| `chapters-v3.json`, `earth-stops.en.srt` | chapters checked against V13's shot cuts; the caption file |
| `make_shorts.py`, `make_thumbnails.py`, `make_pack.py` | rebuild the Shorts, thumbnails and covers, and the metadata |
| `media/` | two Shorts, three thumbnails, two covers (private store; `.media.json` is the index) |
| `metadata/` | one file per asset and platform; `demand.json` says demand was not researched |

Upload settings on every asset: not made for kids; altered or synthetic content: yes; no website link.

## Restamp to private master V14 (24 December 2026)

Current files: `upload-checklist-20261224.md` (start here), `description-youtube-v6.md` with `check_package_v6.py`
(names the music model), `synthetic-disclosure-v8.md` (discloses the AI next-film image), `chapters-v4.json`,
`metadata/`, `short-equivalence-v14.json` (the Shorts, cut from V13, were not re-cut) and `web/` (poster and text for the
Learn page; the site plays the film from YouTube). V14 is not a release master and the release gate is HOLD.

At the owner's request (24 December 2026) the words on `thumb-1-if-earth-stopped.jpg` and `web/poster.jpg` are set in
Cormorant Garamond SemiBold capitals, as on the site; later the same day, at the owner's request, so are the words on
the other two thumbnails and both Shorts covers.

## Current package: version 7 (master-v22), 25 December 2026

Start at `v7-readiness.md`. Current files: `description-youtube-v11.md`, `upload-sheet-v4.md`,
`upload-checklist-20261225-v3.md`, `synthetic-disclosure-v10.md`, `earth-stops.en.srt` / `.vtt`, `metadata/youtube-film.json`,
`check_package_v10.py`, `repin_final.py` (the pending steps: sha, chapters, thumbnail). Earlier files above are history.
Run the tests with `python -B -m pytest -p no:cacheprovider` on `release/tests`; the "real package" test now checks the
current package (the v1 draft it used to check predates the current rights rows).
