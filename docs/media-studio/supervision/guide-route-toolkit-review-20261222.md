# Independent review: the geometry-guide toolkit change (22 December 2026)

Reviewer: an independent session that wrote none of the change. Nothing in the repository was edited except this file.

**Verdict: ACCEPT AFTER FIXES.** The freeze gap for reference edits is really closed, and nothing already frozen is
disturbed. GR-01 and GR-02 (P1, the child's picture rule) must be fixed and retested before any guide that shows a
child is registered. GR-03 to GR-08 (P2) should be fixed before the route's first freeze. No P0. A guide with no child
in it (the palm) is not held up by the two P1 findings.

Bytes reviewed (all four matched the hashes given, before and after the review):

| File | sha256 |
|---|---|
| `eav/refsheets.py` | `34b411e3d566a4af94b41d312f2fbd0060a4cbbee6ba357ff5081d9a2c79c8c9` |
| `eav/importcheck.py` | `e0450dfe26ce06d9021ff7aa824b7659893fb397f5c91b80ed66c259ec8c1360` |
| `eav/cli_refpipe.py` | `a8e9b67291bb54aeeed6bba8c4f342cf1e8380631a8862b35078cc95afcaae26` |
| `tests/test_guides.py` | `6bc2d4968f4d97b29e9f1b584e3ff9947da003fa86650cd5e892fdcc0ffd45f7` |

Probes ran against the unmodified package on the test file's own fixtures (a synthetic hand, and a small child seated
on a palm). "Accepted" means the call returned and wrote; "refused" means it raised.

## Findings

### GR-01 (P1) The child's sampling boxes are never reviewed, and swapping them freezes an unclothed child
`_guide_row` checks only that the two boxes lie inside the child's sheet and that their colours are at least 12 apart.
It does not check what they lie on. The reviewer's report need not name them.
- **Probe:** `garment_box` and `skin_box` swapped: registered. A candidate with the garment area painted in skin
  colour then read `child_clothed: pass` (garment share 1.0, skin share 0.0) and **was frozen**. With the boxes the
  right way round the same picture read `fail` and was refused.
- **Probe:** `garment_box` on the sheet's empty background: registered.
- **Fix:** put both boxes and the child sheet's sha256 in the review row; require them to equal the registered ones and
  require the report to state them. Refuse a box that does not lie inside the sheet's own figure (`foreground`).

### GR-02 (P1) The garment matte has no least size and no tie to the child
The only rule is that 95 per cent of it lies inside the figure's matte.
- **Probe:** an 8 by 8 pixel garment matte (the real garment is 200 by 272): registered. An unclothed candidate with a
  16 by 16 white dot there read `pass` at 1.0 and **was frozen**.
- **Probe:** a garment matte lying on the adult's palm, away from the child: registered.
- An empty matte, a missing matte and a box outside the sheet are refused, as they should be. A matte from another
  guide is caught only if it falls outside the figure, or if the reviewer notices: the report must name its sha256.
- **Fix:** require a child matte (the child alone); require the garment to lie inside it and to cover a stated least
  share of it. Refuse a garment that is only a few pixels at the comparison size. Ask the reviewer whether the garment
  matte is this child's whole garment.

### GR-03 (P2) For a near-white garment the clothing rule cannot see pale bare skin or unpainted clay
The rule uses only the a and b colour axes, not lightness.
- **Probe:** with the colours the candidate notes record for boy sheet c1 (smock `#f2efe9`, face `#ecc5b4`, 15.4
  apart), a garment area filled with grey clay, with black, or with pale skin (`#e8d8cf`, `#f0ddd0`) reads `pass` at
  1.0. The face colour itself reads `fail`. The sheet since preferred (c2) was not sampled.
- The module says the rule is "a guard, not proof". That is right, and it must be read that way: for this smock it
  catches only skin close to the sampled tone.
- **Fix:** add lightness, or refuse registration when a neutral grey lies within `CLOTHED_AB` of the garment colour
  unless a reviewer's clothing answer on the **candidate** is made a condition of the freeze.

### GR-04 (P2) Reviewer and maker can be the same, and a failing report registers
The comparison strips the ends and folds case only.
- **Probe:** for maker `previz maker`, these reviewers were accepted: a double space inside the name, a no-break space,
  a Cyrillic look-alike letter, a trailing zero-width space, `previz maker (reviewer)`, and a zero-width space alone.
  Case, outer spaces and an empty reviewer are refused.
- **Probe:** a report reading "Verdict: FAIL, fused digits" that lists the hashes was accepted, because the pass
  comes from the manifest alone. A report that is a symlink out of the repository was accepted too.
- **Fix:** normalise (NFKC, drop format characters, collapse spaces) and refuse non-ASCII identities or use declared
  worker ids; require a fixed machine-readable verdict line and the reviewer's identity in the report; resolve the
  report path and require it to stay inside the repository.

### GR-05 (P2) The freeze trusts the registry file as it stands
`_import_rows_hold` reads `refs/guides.json` and does not rebuild the row.
- **Probe:** each of these still froze: the review report edited after registration (`--check` does report it); the
  registry's reviewer hand-edited to the maker; the guide's clay file overwritten; the registry row replaced after the
  job was built.
- **Fix:** at the freeze, compare the item's `row_sha256` with the registry row and with the last
  `refs/guides_registered` event (all three are already recorded), and hash the report again. The pictures may be
  absent from a checkout, so their absence alone need not refuse.

### GR-06 (P2) A guide's own bytes can be frozen under an anchor's name
Every spelling of a `guide-…` name tried is refused by `section` (upper case, trailing space or newline, Unicode hyphen,
full-width letter, path form, `--clay` suffix). The name `anchor-guide-hand-palm` is accepted as an ordinary anchor.
The bytes are not checked:
- **Probe:** the registered clay itself was **frozen** as `anchor-hand-palm` from a sheets job, from a touch-up job and
  from an ordinary edit job (each with a check-line report that calls it clean).
- **Probe:** a stripped guided item whose clay was re-encoded (same pixels, other sha256) was frozen as an ordinary fix
  with a folded-finger candidate. Unaltered bytes are refused. So is a depth map as source (existing test).
- **Probe:** a guide's clay used as a **reference** of an ordinary edit passed. A stripped job also froze once
  `refs/guides.json` was deleted.
- These need a planted file or a job not made by the builder. `--check-job` catches the re-encoded case by member name.
- **Fix:** for every kind of job, refuse a candidate whose bytes or decoded pixels are a registered map; apply the same
  pixel comparison to the source and the references; reject `anchor-guide-…`; and take the known guides from the
  record's events as well as from the file.

### GR-07 (P2) The repaint row passes a clay coloured by regions and fails a mostly white figure
- **Probe on the studio's own clays:** one warm tint fails, as designed (correlation 0.990 to 0.9996). The same tint
  with a darker second tint over the upper half, all the clay's shading kept, **passes** on every one tested (chroma
  16 to 24, correlation -0.08 to 0.54). A clay with its lightness inverted passes. On the synthetic hand, a tint with
  strong grain reads 0.953, just failing.
- **Probe:** a figure painted mostly in the white smock's colour reads a chroma of 3.25 and **fails**. The floor cannot
  be lowered and nothing overrides the row, so a guide for the boy alone could never be frozen.
- Smooth one-colour skin that follows the clay's light reads 0.99 and fails. A two-tone cel along the same light reads
  0.70 to 0.92 and passes.
- Division by zero and empty areas: an empty matte is `unreviewed` (refused). A NaN, boolean or lower floor is refused.
  A flat region gives either rounding noise (constant clay with a tint reads 1.0, fail) or 0.0 on a very small matte,
  which **passes**. A constant clay registers although its shading cannot be tested.
- **Fix:** measure the correlation in local windows or per colour region, on its absolute value; return `unreviewed`
  when either side has no lightness spread; judge neutral garments outside the garment matte. Until then the row means
  "not a plain tint" and a reviewer answers whether the surface was repainted.

### GR-08 (P2) The paste rule can now refuse an honest fix, with no way round
`ref_paste` fails when the candidate correlates 0.40 or more with a reference and more than with its source, by any
margin.
- **Probe:** an unmasked fix that removes a large dark defect, with a frozen picture of the same subject as reference:
  source 0.57, reference 1.0, `fail`. This shows the rule's limit on a synthetic picture; no real case was found.
- At the pick the owner can override this. At the freeze nothing can. The refusal is the safe direction and the
  threshold is not changed, but the result of a legitimate fix would be a dead end.
- **Fix:** keep the refusal, and give it a recorded exit: a named, independent review of that sha256 saying it is not a
  paste (not a flag), or a masked edit. If root prefers none, the skill's text should say so.

### GR-09 (P3) The report that stands in for a missing zip is taken at its word
A version-4 report edited to drop `guided` and `source_sha256` and to read `pass` was accepted (it needs a deliberate
edit; the mask check trusts reports in the same way). **Fix:** refuse a current row with no `source_sha256`, and record
the report's sha256 at import.

### GR-10 (P3) Two refusals are crashes
A damaged zip member raises `BadZipFile` and a malformed `guides.json` (a list, or a row that is a list) raises
`AttributeError`. Nothing is frozen, but the message is not a stated reason. **Fix:** catch both as `RefStop`.

## Answers to the eight questions

1. **Guide as a reference:** not by name; yes by bytes (GR-06).
2. **Maker and reviewer:** defeated by look-alike identities and by a failing report. A report that omits a map's hash,
   or was changed before registration, is refused. A later edit is seen by `--check`, not by the freeze (GR-04, GR-05).
3. **Freezing with a failed row:** no way found short of editing the evidence. Refused: a pasted candidate with the zip
   and without it; no zip and no report; report versions 2, 3, "4", none and 5; a row for other bytes; `owes` emptied and
   a row dropped; `guided` removed; the zip repacked with another source and no references. No override flag reaches
   it: `freeze` has no such parameter. **The regression test is real:** with the one new call removed in a scratch copy,
   `test_a_pasted_reference_is_no_longer_frozen` fails ("RefStop not raised"), with six other freeze tests.
4. **Child guide:** see GR-01 to GR-03. `CLOTHED_MIN`, `BARE_MAX`, `GUIDE_MIN` and `SHADING_MAX` are constants no guide
   can raise or lower (an extra field is refused). The repaint floor may be raised and not lowered. If maker and reviewer
   both state that a child guide shows no child, the tool believes them; that answer rests on people. The tool also
   cannot see whether the clay itself is clothed: that rests on the reviewer's yes.
5. **Repaint:** GR-07.
6. **Regressions:** below.
7. **Paths, names, thresholds:** writes stay in the title's `refs/` and record; the one read outside it is the review
   report in the repository (GR-04 for the symlink). No personal name, private path or secret in the new text. No
   existing threshold is lowered. Guide pictures under `production/` are ignored by git.
8. **The maker's flagged items:** below.

### What worked on the committed code and is refused now

| Freeze | Now | Right? |
|---|---|---|
| Reference edit whose candidate is a pasted reference | refused | yes; GR-08 for the honest near-reference case |
| Reference edit, no readable inputs.zip, report of version 3 | refused until the zip is back | yes; the version bump alone causes it, and no recorded report is of version 3 |
| Reference edit whose source or a reference cannot be read from the zip | refused (`unreviewed`) | yes |
| Edit from a registered guide's unaltered map without its guide block | refused | yes |
| Sheets jobs and touch-up jobs | unchanged, frozen as before | yes (GR-06 aside) |
| An ordinary honest reference edit, with its zip or a version-4 report | unchanged | yes |

Sheets already frozen are not read again and still resolve. All 17 recorded import-check reports are of version 2, which
the committed code already treated as out of date. The two plates of the other title frozen from an edit job keep their
entries; freezing them **again** without their zip was already refused before this change.

### The maker's flagged items

| Item | Ruling |
|---|---|
| Nothing overrides at the freeze | acceptable for the guide and child rows; for the paste row see GR-08 |
| No zip and a report older than version 4 cannot be frozen | acceptable |
| Jobs bind the guide's row hash, not the file's | acceptable and better than the file's hash, but the freeze does not compare it (GR-05) |
| Start values not grounded in a real guided result | acceptable for the proof only; the repaint row must not be called proof of repainting (GR-07) |

## Tests run

Only the files named were run, never the whole folder; other makers' uncommitted files were in the tree and caused no
failure.

| File | Result |
|---|---|
| `test_guides.py` | 39 passed (76 subtests) |
| `test_title_literals.py` | 15 passed |
| `test_defect_taxonomy_v2.py`, `test_defectmap.py` | 13, 20 passed |
| `test_edit.py`, `test_fix_safety.py` | 52, 53 passed |
| `test_learning_consumers.py`, `test_learnrules.py` | 9, 12 passed |
| `test_reference_fixes.py`, `test_reference_gates.py` | 15, 25 passed |
| `test_refsheets.py`, `test_sheetgate.py` | 41 passed; 27 passed, 1 skipped |
| **Total** | **321 passed, 1 skipped, 0 failed** |

## Not checked

- The builder branch, the pick's refusal and the printed rows: not built, so the full route was not exercised. Until the
  pick is patched, the freeze is the only place the guide rows bind.
- No real guided candidate exists; every threshold was tried on synthetic pictures and on altered clays only.
- Section 9 (reservation) is a design and was read, not tested. The guides themselves, their licences and whether any
  child guide is clothed were not judged here.
- Command-line behaviour was checked through the change's own tests, not by separate probes.
- The import command's own handling of a damaged zip member was not run.
