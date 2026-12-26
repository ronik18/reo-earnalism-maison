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

## Retest of the fixes

Same reviewer, same day. The four files matched the hashes given for the retest, before and after:
`eav/refsheets.py` `628e69a093d85748ba0b8b2f6a2eac166c172b02af349239f26619f609cd2c6a`,
`eav/importcheck.py` `14077e9bd2f540ae6bd61828068096060af7dc7adf0fc01cb5106f9f535e89d8`,
`eav/cli_refpipe.py` `639d0b4a3da65bc160dc40ef65e3dd0883dca60c585a1e75e402d9e0ab96e595`,
`tests/test_guides.py` `74f55fe9ff7a8e12808d01a3a9ea976a280c7adb59cf91427575dc145fa86171`.

**Verdict: ACCEPT AFTER FIXES.** Every probe that succeeded in the first pass, run again as it was, is now refused,
apart from the residues stated below. Two new P2 findings (GR-11, GR-12), each a small change, come first for guides
that show a child.

- **May the palm guide (no child) be registered? Yes**, once its own independent review passes it in the form the tool
  reads (`guide-review: <name> PASS by <reviewer>`, with the maps' sha256).
- **May a guide that shows a child be registered? Not yet.** Fix GR-11 and GR-12 and retest those two.

### The ten findings

| Finding | Class | What the retest showed |
|---|---|---|
| GR-01 boxes | **FIXED** | Swapped boxes, a garment or skin box on the ground, a skin box on the garment, and a report naming other boxes: all refused. On the boy's real frozen sheet the right boxes pass (garment 0.60 of the figure, skin 0.24) and the swapped pair fails (0.24 against 0.69). Residue: GR-13 |
| GR-02 garment matte | **FIXED** as probed | An 8 by 8 matte, a matte on the adult's palm, a hollow outline (0.27) and a top alone (0.29) are refused, and so is the whole figure given as the child. The first pass's unclothed child with a white dot cannot be reached, because its guide no longer registers. Residue: GR-11 |
| GR-03 pale skin | **FIXED** | Grey clay and black now fail for the white smock. Pale skin and very light grey still pass the colour row, as the maker says, and the freeze then refuses without a reviewer's answer on that sha256. Residue: GR-12, GR-14 |
| GR-04 identities, FAIL report | **FIXED** | All six look-alikes are refused, and so are a FAIL report, a report with both lines, and a linked report (by its test). Limit: a plainly different alias (`previz rnaker`, `p.maker`) is accepted; no text comparison can catch that |
| GR-05 registry trusted | **FIXED** | Report edited or removed, registry edited or deleted, clay overwritten: all refused. An absent clay is accepted, as intended |
| GR-06 guide's own bytes | **FIXED** for the same picture | See the list below |
| GR-07 repaint row | **FIXED** as a test for a plain tint | See the figures below |
| GR-08 paste rule | **FIXED** in code | The refusal now names the way on (a masked edit, or the fix without the look-alike reference). The skill text is open and harmless: it changes no gate |
| GR-09 report in place of the zip | first half **FIXED**, second half **OPEN** | A row that does not say its source is refused. Recording the report's sha256 at import waits on another maker's file. Harmless until then: it takes a deliberate forgery, and the zip is used whenever it is present |
| GR-10 crashes | **FIXED** | A damaged zip member and a malformed registry are stated refusals |

None regressed, and none is untested.

**GR-06, what is caught.** As a candidate from a sheets or touch-up job, and as the source of an edit whose guide block
was stripped: the same file, re-encoded, with an alpha channel added, saved as grey, and the depth map are all refused.
**Not caught, a named limit:** the clay resized by one pixel, flipped, or with one pixel changed was frozen from both
kinds of job, and passed as a stripped source. The rule knows a picture, not a likeness of it. This needs a deliberate
alteration plus a check line that calls grey clay clean. The names `anchor-guide-…` and `plate-guide-…` are refused.

**GR-07, on five of the studio's real clays.** One tint, two tints, inverted lightness, gamma 0.5, gamma 2 and a
grainy tint fail on all five. Two-step and three-step cel paint laid along the clay's own light passes on all five
(correlation 0.80 to 0.94, so three steps leave little room). A smooth figure lit as the clay was still fails, and one
flat tone is `unreviewed`; both are refused at the freeze, which accepts only `pass`. A tint cut into coarse grey steps
passes on three of the five. The row therefore means "not a plain tint", as its text now says, and a reviewer still has
to answer whether the surface was repainted.

### New findings

**GR-11 (P2, before any child guide). Nobody is asked whether the `child` map is the whole child.** The garment floor is a
share of that map, so an undersized map defeats it. These registered: the garment itself given as the child; a 160 by
160 patch given as both child and garment; and a square of the adult's palm given as both. With the patch, an unclothed
child with a white patch read `child_clothed: pass`. The freeze refused it for want of an answer, and **froze it once a
false yes was recorded**. So people's answers now carry this, not the floor. Even dots or stripes over the child also
register (share 0.50 and 0.66); they still sample the whole child, so they are odd rather than dangerous.
*Fix:* add the review answer `child_matte_is_whole_child` (required true), and refuse a child map that is the garment
map or equal to it within a small margin.

**GR-12 (P2, before any child guide). A contrary line in another form is ignored.** A report holding
`- child-clothed: <sha> NO by …`, then `child-clothed: <sha> NO, bare chest by …`, then a clean YES line, was recorded as
YES. In the same way `- guide-review: <name> FAIL (fused) by …` beside a PASS line registered a guide.
*Fix:* count every line that contains the label and the subject, and refuse unless there is exactly one and it is in
the exact form.

**GR-13 (P3). Some box and sheet choices rest on the reviewer alone.** A skin box on the boots (test sheet) or on the
hair (the boy's real sheet) passes, and so does an adult's frozen sheet named as the child's. The report must state the
boxes and the sheet's sha256, so a reviewer can see it. A white object beside an underdressed child on the sheet also
counted as garment (0.70). *Fix:* have the review say what each box lies on and whose sheet it is.

**GR-14 (P3). The clothing answer is not tied to the record.** An answer written by hand into the registry, with a
report but no `child_answer` event, was accepted. The answerer must differ from the guide's maker, but not from whoever
ran the candidate's job or freezes it. *Fix:* compare the answer with its event, as is done for guides, and name the
candidate's maker in the check.

**GR-15 (P3). There is no way to withdraw a guide.** Once a guide is registered, a missing or edited registry stops every
freeze of that title, unrelated sheets included. That is the safe direction, but a rejected guide can only be replaced,
not retired. *Fix:* a recorded withdrawal that keeps the picture hashes known.

### The questions put for the retest

- **Can a guide lower the garment floor?** No. 0.3 and NaN are refused; 0.6 is accepted.
- **Can a top alone, or underwear, reach 0.45?** Not on a child seen whole with an honest child map: a top alone reads
  0.29 on the fixture and about 0.29 down to the hip on the boy's own sheet. That child's smock would have to reach
  about knee height to come to 0.43. It can if the legs are out of sight: from the same picture's areas, a top over
  hidden legs would be about 0.49. This is an estimate, not a run. A seated child whose bare legs are behind the
  fingers is therefore a case for the reviewer.
- **Can the maker answer for themself?** Not under the same name in any spelling tried. An alias is the limit.
- **Can an answer be reused or survive a changed picture?** No. An answer copied to another candidate was refused, and
  so was a picture changed after its answer. The report line itself is plain text: it is evidence only as far as the
  repository's history shows who wrote it.
- **Sheet jobs and sheets already frozen:** unchanged. With no guide registered the new checks do nothing for a sheets
  job. On a scratch copy of the Selfish Giant reference title, `anchor-boy-plain` resolved to its frozen sha256,
  `refs.json` was not rewritten by reading it, and freezing the same pick again gave a byte-identical file. The command
  passes the repository to the freeze; without it only a guided candidate is refused.

### Tests

| File | Result |
|---|---|
| `test_guides.py` | 59 passed (113 subtests) |
| `test_title_literals.py` | 15 passed |
| `test_defect_taxonomy_v2.py`, `test_defectmap.py` | 13, 20 passed |
| `test_edit.py`, `test_fix_safety.py` | 52, 53 passed |
| `test_learning_consumers.py`, `test_learnrules.py` | 9, 12 passed |
| `test_reference_fixes.py`, `test_reference_gates.py` | 15, 25 passed |
| `test_refsheets.py`, `test_sheetgate.py` | 41 passed; 27 passed, 1 skipped |
| **Total** | **341 passed, 1 skipped, 0 failed** |

**Each fix removed in a scratch copy, one at a time.** The matching test failed every time: the box check (GR-01), the
garment floor and the garment-on-child rule (GR-02), the clothing answer (GR-03), the identity comparison (GR-04), the
candidate picture check (GR-06) and the windowed shading reading (GR-07). The fixes for GR-05, GR-08, GR-09 and GR-10
were not removed in this way.

### Not checked in the retest

The builder branch and the pick's refusal (still not built); any real guided candidate; whether any existing child
guide's clay, child matte or garment matte is right; the guides' licences; the new command by a separate probe beyond
the change's own tests.

## Retest of GR-11 and GR-12

By the same independent reviewer, on `eav/refsheets.py` `2f7e77ef…`, `eav/importcheck.py` `aa57649c…`,
`eav/cli_refpipe.py` `831cbd4e…` and `tests/test_guides.py` `a40a3c97…`; the hashes matched the ones given.

**Verdict on the whole change: ACCEPT.** No P0, P1 or P2 is open. It may be mirrored and committed. The palm guide and a
child guide may both be registered under it, each after its own independent review passes that very guide. For a child
guide the reviewer must also lay the child map over the clay (see the limit under GR-11).

| Finding | Class | Reading |
|---|---|---|
| GR-11 | **FIXED**, one limit | The reviewer is now asked, and the answer is bound to the child map's sha256. A patch, or the garment, given as both maps is refused (1.0) |
| GR-12 | **FIXED**, limits below | Every line with the label and the guide's name is counted, in any form tried; a second one is refused |

**GR-11, the limit.** The bounds 0.45 to 0.85 still admit a cropped child map. A map of head and top only, with the
child's bare legs left out, reads 0.59 and registers; a torso alone with its garment at 0.80 registers; so does the
garment with a ring of 12 pixels or more (0.82; rings of 4 and 8 pixels are refused). In a full run the guide with
the bare legs then gave a candidate whose `child_clothed` row passed. The freeze still refused it for want of the
clothing answer on that candidate. So against a cropped map no measurement helps. The controls are people: the guide
reviewer's answers (whole child, whole garment, clothed in every map), then the reviewer's answer on the candidate.

**GR-11, honest guides that are refused.** These are a nuisance, not a safety fault.

- A long sleeved gown with head, hands and feet showing passes (0.75). With a small head it is refused by a hair
  (0.851), and a hooded gown is refused (0.91). The boy's smock is far from this.
- **A child partly behind a finger is refused when the finger cuts the map in two** (largest region 0.58). This can
  happen in a lift pose. Do not draw a false bridge to pass the check; change the view, or bring the rule back for review.

**Two children in one guide.** Apart, they are refused. Touching, both clothed, they register. Touching, with a smaller
bare one, they also register (0.58), so the reviewer is again the only control. Until the rule covers it, keep to one
child per guide.

**GR-12, what is still not seen.** All of these stood beside a clean PASS line and the guide registered:

- the subject and its NO on separate lines, or a contrary line that names the guide by a map's sha256, by its map file's
  name (`<guide>--clay.png`), in another spelling, or not at all;
- "not passed", "does not pass", "REJECT" and "HOLD" without the label (with the label, "REJECT" and "not passed" are refused);
- NO or FAIL with an accented, full-width or look-alike letter, without the label;
- a FAIL in a second report file: only the report the row names is read.

A PASS line inside a code block or a multi-line HTML comment also counts as the verdict (**GR-16, P3, new**), so a report
must never quote the line as an example. These need a report that contradicts its own formal PASS, or a reviewer who does
not write the line as told. A text rule cannot read prose, so I do not hold the change for them. Windows line ends work,
and a bulleted FAIL is still caught with them.

**The two false refusals are acceptable.** A bulleted or indented sole PASS line, and an honest "<guide> has no fused
fingers", are refused. Both fail closed, the message names the line, and rewording cures them.

**Tests.** `test_guides.py` 65 passed (147 subtests); `test_title_literals.py` 15 passed. In scratch copies, removing the
0.85 ceiling, the one-region rule or the whole-child answer each made its own GR-11 test fail; removing the contrary-line
rule made the GR-12 tests fail. No other test file was run on these hashes.

**Still open, all P3:** GR-13, GR-14, GR-15, GR-16 and the second half of GR-09. **Not checked:** the same items as
before, and whether any real child guide's maps are right; none was found to test.
