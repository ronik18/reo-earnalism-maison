# Contract v5 of the Earth flagship: change record against frozen v4 (DRAFT, not frozen)

Written 22 December 2026 by the drafting worker for root. Contract v5 is a draft: `contract-v5.json` has no `frozen`
block, and contract v4 keeps governing until root freezes v5 after an independent read. Contracts v2, v3 and v4 were
not edited (v4 file sha256 `2cf38001d1eb385caef7637b6897b0ccb22e406ce0f7d92c8150424f0775c247`, frozen content hash
`d1501cb7acea9aaea8564a6fc099e598aa92846c9cfcf4125e9c3a54edb021f3`, both checked by `test_contract_v5.py`).
`supersedes.by` says `root`, as in v2 to v4, because root opens and freezes contract versions; the draft is root's
to adopt or reject.

## Result in one paragraph

Fifteen paths differ from v4. Ten are content: six requirement fields in five rows (the script named, v7.6 for v7.5),
`audience.source` (the same naming), and four scene items in two scenes (three changed in place, one added). Five are
bookkeeping: `version`, `supersedes`, the missing `frozen` block, and one added note. No scorecard figure, gate, weight,
budget figure or rejection criterion differs, no requirement row is added, removed or moved, and no requirement's pass
mark differs. One required on-screen element is taken out (the mark "since around 1820", with the old bar value) and
is forbidden instead. `prove-check` lists seven changes to frozen standards, so the freeze needs the owner's words.

## Authority

- The owner's choices of wording of 22 December 2026, `docs/media-studio/OWNER_AMENDMENTS_20261222.md` **section X**:
  "Short line (Recommended)" for the day-length line and "Reviewer's line (Recommended)" for the magnetic-field line.
  Those two answers are the owner's own words. The sentences are the options' wording as section X records it.
- The same file, **section V**: "Verify the attached science corrections against authoritative sources and the actual
  recorded narration before adoption." and "Ensure visuals demonstrate the explanation instead of simply decorating
  the narration."
- The choices are editorial. They are not a factual attestation, a rights clearance or an acceptance of any take or
  shot (owner clarifications of 17 December 2026, section A: these decisions are separate).
- Both changes alter a fact, a figure or a claim's hedging, so the standing authority for minor narration refinements
  (section D) does not cover them. They rest on section X.

## Evidence

- `docs/media-studio/direction/earth/science-corrections-review-20261222.md`,
  sha256 `11340a1205c983ab7a4c14acf0f581a15b7af7d076e3a5c400c12cabe493c93f` (23,459 bytes), including its section
  "First-hand re-read after hosts were allowed".
- R1: the US Naval Observatory's Delta T file, read first-hand, gives 67.6439 s (1 January 2015) and 68.1024 s
  (1 January 2016): (68.1024 − 67.6439) × 1000 ÷ 365 = 1.2562 ms, which rounds to 1.3 ms. The statement about 1820 is
  not supported by the measured series.
- R2: two NASA pages read first-hand carry every part of the line. Pages of the US Geological Survey and of NOAA
  answered 403 and were not read: nothing here rests on them and no credit names them.

## The two sentences

| | v4 (script v7.5) | v5 (script v7.6, proposed) |
|---|---|---|
| R1, passage 12, shot 60 (S71 in the timing file, S73 in the script's change list) | By 2015 the average day was about two milliseconds longer than 86,400 seconds, and scientists estimate it has not been exactly 86,400 seconds since around 1820. | In 2015 the average day was about 1.3 milliseconds longer than 86,400 seconds. |
| R2, passage 8, shot 37 (S44 in the timing file, S46 in the script's change list) | Earth's field comes from its fast spin together with a core of molten iron and nickel. | Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of our magnetic field. |

## Every changed row

### Scene es09 (shots 36 to 42), `must_show` item 1

Old: The plain text line 'Earth's field comes from its fast spin together with a core of molten iron and nickel', not
set as a quotation and with no speaker named, and a cross-section inset captioned 'schematic, not to scale', then the
cross-section with spin arrow, liquid iron and convection columns along the axis

New: The plain text line 'Liquid iron flowing in Earth's outer core drives electric currents, and those currents make
most of our magnetic field', not set as a quotation and with no speaker named, and a cross-section inset captioned
'schematic, not to scale', then the cross-section with spin arrow, liquid iron and convection columns along the axis;
and the picture of shots 37 and 38 shows what that line says, in the order the narration says it and as cause and
effect, not as labels laid over an unchanged picture: (1) first the flow: the liquid outer core of the cross-section
drawn as liquid, set apart from the inner core, with motion that can be seen inside it; (2) then the electric currents:
drawn in the outer core, where the flow is, labelled 'electric currents', and appearing only after the flow is seen
moving; (3) then the field: named by the label 'magnetic field', appearing only after the currents; each of the three
comes in at the words that name it, under the plan's cue rule, none comes in before the one it follows, and the flow
and the currents are still on screen when the field is named; the field is shown by its label and by no field lines
(must_not_show item 0 of this scene is unchanged); across the cut from shot 37 to shot 38 the outer core stays liquid
and moving, so shot 38 does not open on an empty or a still core (owner, 22 December 2026, section V: 'Ensure visuals
demonstrate the explanation instead of simply decorating the narration.'; the line is the wording the owner chose with
'Reviewer's line (Recommended)', section X)

Reason: v4 quotes the old sentence as the text shot 37 must carry. Everything v4 asked for is still asked for, word
for word, with the sentence swapped; the ordered demonstration is added. Stricter. The item keeps the phrase the shot
code reads the sentence from (`plain text line '…', not set as a quotation`).

### Scene es09, `must_not_show` item 3

Old: A claim that rotation alone creates the field (the line names the spin and the molten core together)

New: A claim that rotation alone creates the field (the line names the flow in the liquid outer core and the electric
currents it drives; what rotation does is said by the next sentence, on the columns)

Reason: the prohibition is word for word the same. Its bracket described the old line and would now be false.

### Scene es14 (shots 59 to 63), `must_show` item 1

Old: The amber chart with axis 'excess over 86,400 s, milliseconds' from 0 to 3, one bar 'about 2 ms', the note 'zoomed:
only the excess is plotted, the whole day is 86,400 s' and the marks '2015' and 'since around 1820'

New: The amber chart with axis 'excess over 86,400 s, milliseconds' from 0 to 3, one bar drawn to 1.3 on that axis and
labelled 'about 1.3 ms' (the rounded figure the narration speaks), the note 'zoomed: only the excess is plotted, the
whole day is 86,400 s', the mark '2015', and a source line for the bar, on screen from the frame the bar's label is
complete to the shot's last frame, at no less than the 'Source and credit' size of look-spec-v1.md section 4, readable
at 480 x 270 and never covered, which says that the figure comes from the measured record of Earth's rotation and that
the full reference is in the description (the working string is 'source: measured record of Earth's rotation, Delta T
series; full reference in the description'; the exact string is set in the shot spec and in the plan amendment that
carries shot 60 under this version, and no later string may say less); under R-E5, which is unchanged, the line names
no agency on screen; the bar is the average of the year 2015 alone: it carries no other year, and it is not joined to
the per-century chart of shot 63 by an arrow, a sum or a shared axis (the wording the owner chose with 'Short line
(Recommended)', section X, speaks of 2015 only)

Reason: v4 requires the wrong figure and the unsupported 1820 mark. The axis, the zoom note and the mark '2015' are
kept word for word. The bar's height is now stated, a source line is added, and the bar is kept apart from the
per-century chart. The mark 'since around 1820' is no longer required: see the next row.

### Scene es14, `must_not_show` item 8 (added; items 0 to 7 are v4's, unchanged)

New: On shot 60: a bar labelled 'about 2 ms' or drawn to 2 on the axis, a timeline, a mark or any text for the year
1820 ('since around 1820'), or the text 'not exactly 86,400 s' (the 2015 figure is about 1.3 ms, and the film says
nothing about when the day last equalled 86,400 s)

Reason: without it a shot that kept the old timeline beside a corrected bar would meet `must_show`. The removed
element becomes a forbidden one.

### The script the fact rows name (six fields in five rows, and `audience.source`)

Outside the words listed, each field is character for character v4's (asserted by the maker, by
`test_contract_v5.py` and by `compare_contract_v4_v5.py`). This is what v3 did for v7.3 to v7.5.

| Path | Words out | Words in | Reason |
|---|---|---|---|
| `audience.source` | script-v7.5.md | script-v7.6.md | the script the film speaks |
| `R-CLASSES.threshold` | script v7.5; script-v7.5.md; "for v7.5 on 18 December 2026 (check-script-v7.5.py)"; 1,359 spoken words | script v7.6; script-v7.6.md; "for v7.6 on 22 December 2026 (check-script-v7.6.py)"; 1,349 spoken words | 26 words become 13 (R1), 16 become 19 (R2): 1,359 − 13 + 3 = 1,349. "77 tagged sentences, 53 factual (S 17, D 22, P 12, M 2), 21 meta, 3 unknown" and "zero class X sentences; zero sentences kept with a warning tag" are unchanged |
| `R-CLASSES.procedure` | check-script-v7.5.py | check-script-v7.6.py | the checker of the named script |
| `R-A1.procedure` | check-script-v7.5.py | check-script-v7.6.py | same |
| `R-A2.procedure` | check-script-v7.5.py | check-script-v7.6.py | same |
| `R-A5.threshold` | script v7.5; "F-18.5," in the list of cited rows | script v7.6 | the field-origin sentence no longer cites F-18.5 in script v7.6 (v2 dropped rows from this list the same way) |
| `R-C4.text` | "not spoken in script v7.5" | "not spoken in script v7.6" | the script named |

### Bookkeeping

| Path | Change |
|---|---|
| `version` | 4 to 5 |
| `supersedes` | names version 4 by its frozen content hash `d1501cb7…21f3`, with the reason, `by` and `at` |
| `frozen` | absent: this is a draft |
| `notes[13]` | added; `notes[0]` to `notes[12]` are v4's, unchanged |

## No threshold changed: the mechanical comparison

Script: `production/audiovisual/earth-stops/prove/compare_contract_v4_v5.py` (reads both files, writes nothing).
Run from the repository root on 22 December 2026, exit code 0. It prints 110 lines; the lines that are not `equal`:

```
binding    requirement R-CLASSES.procedure differs only in the script binding; words out ['check-script-v7.5.py'], words in ['check-script-v7.6.py']
binding    requirement R-CLASSES.threshold differs only in the script binding; words out ['v7.5', '(docs/media-studio/flagship/earth-stops/script-v7.5.md)', 'v7.5', '18', '(check-script-v7.5.py):', '1,359'], words in ['v7.6', '(docs/media-studio/flagship/earth-stops/script-v7.6.md)', 'v7.6', '22', '(check-script-v7.6.py):', '1,349']
binding    requirement R-A1.procedure differs only in the script binding; words out ['(check-script-v7.5.py)'], words in ['(check-script-v7.6.py)']
binding    requirement R-A2.procedure differs only in the script binding; words out ['check-script-v7.5.py'], words in ['check-script-v7.6.py']
binding    requirement R-A5.threshold differs only in the script binding; words out ['v7.5', 'F-18.5,'], words in ['v7.6']
binding    requirement R-C4.text differs only in the script binding; words out ['v7.5:'], words in ['v7.6:']
changed    scene es09.must_show: 7 -> 7 items; items changed in place [1]; items added []; items removed 0
changed    scene es09.must_not_show: 7 -> 7 items; items changed in place [3]; items added []; items removed 0
changed    scene es14.must_show: 6 -> 6 items; items changed in place [1]; items added []; items removed 0
changed    scene es14.must_not_show: 8 -> 9 items; items changed in place []; items added [8]; items removed 0
RESULT: scorecard, gates, budget and rejection criteria: ALL EQUAL
RESULT: requirement pass marks: 38 rows identical, 6 fields differ only in the script binding, 0 fields differ otherwise
RESULT: no scorecard figure, gate, weight, budget figure or rejection criterion changed, and no requirement pass mark changed (the fields listed as binding differ only in the script they name, its recorded count and the ledger rows cited)
```

Printed `equal`: scorecard threshold 90, dimension floor 80 per cent, the six dimensions and weights (25, 20, 20, 15,
10, 10); all 14 gates with their `owner_only` flags; the five budget figures (iterations 3, Colab units 60, Modal 0,
hosted credits 11,700, wall hours 96); all 16 rejection criteria; the production prompt, promise, journey, section and
section profile; the ids, order, area, kind and mandatory flag of all 43 requirement rows; 38 rows in every field;
13 of 15 scenes; the `expectation` of es09 and es14.

Limits of the comparison. It proves equality of figures and lists. It cannot judge whether a reworded scene item asks
for more or for less: that is the independent reader's question (read request, part B). The fields named `threshold`
in R-CLASSES and R-A5 do differ in text, in the words shown above and nowhere else.

## What the contract checker says

`python3 -B -m eav.cli prove-check --root production/audiovisual/earth-stops --contract 5` (run from
`skills/earnalism-audiovisual/software`): `contract v5 (draft, sha256 1dc53d114d35): 7 problem(s)`, exit 1. The seven
are R-CLASSES, R-A1, R-A2, R-A5, R-C4, scene es09 and scene es14, each marked "a relaxation: prove-freeze needs
--owner-quote with the owner's own words". The checker names every change to a frozen standard and cannot tell a
stricter wording from a looser one (its own documentation says so); v4's freeze recorded three such lines.
`validate_contract`, `freeze_holds` and `method_problems` return nothing. `--contract 4` still answers
`contract v4 (frozen, sha256 d1501cb7acea): no problem`.

A freeze tried on a scratch copy outside the repository was refused without owner words and went through with a
placeholder string, recording the seven lines. Nothing was frozen in the repository.

## Changes not made, because each would make a row easier to pass

1. **R-E5 is not widened.** The brief asks for a source credit on shot 60 and names the US Naval Observatory / IERS
   series. R-E5 forbids an on-screen string that names an agency "as the speaker or owner of a statement or figure",
   and scene es14 forbids the same (its example is a bracketed agency name). Plan amendment 2 removed "NASA, 2015"
   from this very shot for that reason. The draft therefore asks for a source line that names the record and no
   agency, and leaves the full credit to the description, which R-E5 allows. Letting the line name the agency needs a
   new exception in R-E5 and in es14: that is root's and the owner's decision, not made here.
2. **The ban on field lines stays** (es09 `must_not_show` item 0, and the plan's "What is not shown"). The field on
   shots 37 and 38 is shown by its label. If field lines on today's Earth are wanted to show the field, that reading
   of item 0 has to be decided first.
3. **R-A3 gets no exception.** The 2015 figure rests on one institution's series and is computed from two values.
   It needs class D with its arithmetic in the ledger, or two independent sources, or an exception recorded and
   approved by the principal.
4. **R-A5's "no more and no less than its quoted words" is not softened.** The fact check found the film's "most"
   more cautious than the source's "Nearly all". Whether that meets the wording is the R-A5 reader's call.
5. **R-E6's "sources.md rows F-19.2, F-19.3 and F-34 unchanged" is not loosened**, although script v7.6 proposes to
   cite F-19.2 for the new sentence. The ledger gets new rows; those three are not edited.
6. **No timing tolerance is added.** R-D1 (no still interval over 6 s), R-D3 (8:00 to 10:00), R-F1 (captions within
   200 ms) and R-C1 (word error rate at most 3 per cent) apply to the retimed film as they are.
7. **es14 `must_not_show` item 3 is not reworded.** It still requires every on-screen figure to be listed in the
   plan's numbers table, so the new figure needs a plan amendment before any shot is built.

One place where v5 asks for less on screen than v4: the mark 'since around 1820'. It is removed because the claim
is not supported, and it is forbidden by the new item, so a shot that shows it fails. A reader may still call this
a relaxation in form; the owner's choice in section X is the authority for it.

## Provisional bindings (true only when these exist; see the read request, part C)

- `script-v7.6.md` is marked PROPOSED and is another worker's file (sha256 at the time of drafting
  `c310656cd36abb720966918c60b08d723b2ddbf670b512e94699a29b85b5a8bf`). Its day-length sentence is tagged
  `UNVERIFIED-2015-MEAN`, because the ledger has no row for it yet.
- `check-script-v7.6.py` does not exist. R-CLASSES, R-A1 and R-A2 name it. `test_contract_v5.py` skips its count test
  until the file exists.
- The class counts "S 17, D 22" assume the day-length sentence stays class S. If the ledger records it as a
  derivation (class D), they become S 16, D 23 and the maker's constants change.
- The row list in R-A5 follows the tags of `script-v7.6.md` today. New ledger rows for the field-origin pages would
  change it; `test_contract_v5.py` fails by design when the script's tags and the list disagree.
- The date "22 December 2026" in R-CLASSES is the date the count is recorded; correct it if the checker runs later.

## Pinned files found and left alone

- `docs/media-studio/render/composite/moving.py` line 64 and `tests/test_moving.py` line 242 read the shot 37 sentence
  from `contract-v4.json`; `rules.py` lines 24 to 25 quote the old sentence in root's ruling.
- `docs/media-studio/render/vector/tests/test_vector.py` line 109 asserts the shot 60 bar value is 2.
- `production/audiovisual/earth-stops/release/check_package.py` line 415, `make_chapters.py` line 31 and
  `release/tests/test_check_package.py` line 572 default to `contract-v3.json`; `chapters-v1.json` binds v3 by hash.
- No test pins a list of contract versions or names v4 as "latest". `eav.prove` takes the latest frozen contract as
  governing, so the draft changes no verdict.

## Tests run on the draft (22 December 2026, real results)

- `test_contract_v5.py` and `test_contract_v4.py` together: 32 passed, 1 skipped (the count test, no
  `check-script-v7.6.py`).
- `skills/earnalism-audiovisual/software/tests/test_prove.py`, `test_prove_freeze_refusals.py`,
  `test_release_record.py`: 152 passed, 14 subtests passed.
- `production/audiovisual/earth-stops/release/tests`: 77 passed.
- `docs/media-studio/render/composite/tests/test_moving.py -k "contract or sentence"`: 10 passed, 77 deselected.
- `docs/media-studio/check_workstreams.py`: 12 workstreams, no problem.
- Not run: the rest of the repository's suites.

## Files

| File | Role |
|---|---|
| `contract-v5.json` | the draft (file sha256 `57518b144c772c5f8169b3f7f73702380b197a2063ef6358979b5e187f592548`, canonical content hash `1dc53d114d358479a3fd30b6762351a136a2867ecb6a75501243ca6392c66ccd`, `supersedes.at` 2026-12-22T05:39:41Z) |
| `make_contract_v5.py` | the maker: builds v5 from v4 and asserts everything else equal |
| `test_contract_v5.py` | tests of the draft and the maker |
| `compare_contract_v4_v5.py` | the mechanical comparison |
| `contract-v5-change-record-20261222.md` | this record |
| `contract-v5-reopens-20261222.md` | what v5 reopens downstream |
| `contract-v5-read-request-20261222.md` | the request for the independent read before the freeze |

Rerunning the maker with another `--at` changes both hashes of `contract-v5.json`; the test compares the file with
the maker's output for the `at` the file carries.
