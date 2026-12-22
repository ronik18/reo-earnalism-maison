# Contract v5 of the Earth flagship: change record against frozen v4 (DRAFT, not frozen)

Written 22 December 2026 by the drafting worker for root. Contract v5 is a draft: `contract-v5.json` has no `frozen`
block, and contract v4 keeps governing until root freezes v5 after an independent read. Contracts v2, v3 and v4 were
not edited (v4 file sha256 `2cf38001d1eb385caef7637b6897b0ccb22e406ce0f7d92c8150424f0775c247`, frozen content hash
`d1501cb7acea9aaea8564a6fc099e598aa92846c9cfcf4125e9c3a54edb021f3`, both checked by `test_contract_v5.py`).
`supersedes.by` says `root`, as in v2 to v4, because root opens and freezes contract versions; the draft is root's
to adopt or reject.

## Second revision of the draft (22 December 2026, later): script v7.7

The owner chose the longer day-length line (amendments section AI, which replaces section X for that sentence): "In 2015
the average day was about 1.3 milliseconds longer than 86,400 seconds, but in several years since then it has averaged
slightly shorter than that." The draft now names script v7.7 (1,362 spoken words; the class counts stay S 16, D 23, P 12,
M 2). es14 `must_show` item 1 gains two demands (the mark '2015' stays as long as the bar; anything drawn for later years
is apart from the bar, from row F-44 only, named 2020 to 2025, never shown as the present) and no demand is removed.
Correction (finding E6R-06): the fact check of 22 December was written by the drafter of the adopted field-origin line and
is not independent. The independent read of the field sentence and of the 2015 figure is
`v6-independent-review-20261222.md` part 1; the added clause has had none; R-A7 and R-A5 on v7.7 are owed.

## For the owner at the freeze: two picture decisions and one support rule (none is made in the draft)

1. **Shot 60's corner tag "In 2015" instead of "Today".** es14 `must_show` item 5 (kept from v4) reads "The corner tag
   'Today' on every shot (59 to 63)", and `must_not_show` item 6 refuses a tag that names a case other than the one the
   picture shows, or no tag. The shot 60 revision B carries "In 2015" because "Today" beside a 2015 bar reads as the
   present figure, which it is not. Using it needs item 5 changed to except shot 60 and name "In 2015" there.
2. **Opening and ending tags, variant A** (`revisions-opening-ending-20261222.md` sections 2 and 10, point 8): no
   'Case 1' tag on shot 02 (es01 `must_show` requires 'Case 1: the ground stops'), 'The question' instead of 'Today' on
   shots 03 and 04 (es02 requires 'Today'), no tag on shot 65 (es15 requires 'Today' on 64 and 65 and refuses a shot with
   no tag). es01, es02 and es15 are equal to frozen v4 in this draft. Using variant A needs those three rows changed;
   keeping the contract's tags needs nothing.
   The independent clip review (`revisions-independent-review-20261222.md` section 6) recommends variant A and does not
   decide it, and names what else a new version would have to say for it: es02's caption 'Earth held still for the
   question' is late in shot 03 (from frame 140) and absent from shot 04 (move it or drop it); the question bar leaves at
   the stop (es01); shot 04 can then no longer count as plate seconds, so R-D4 has to be recounted; and RV-11 (shot 01's
   turning Earth carries no disclosure for its first 3 s and no time-lapse label at its start and end, against lane rule
   R5) is the rule owner's to decide. None of this is in the draft.
4. **The narration and timing the draft is written against** (PROPOSED): narration master v7, audio sha256
   `e8040f400b4327772896d8f1ab071928ec1512b29533f3e234e814ce4cb51bb7`, and `timing/timing-v7.json`, sha256
   `0eaf4895c05f99fde979d00dae9a10a0752f3e6be2ff549326805ebdf0cc6207`, 12,879 frames; both are named in the draft's note.
3. **R-A3 is not met for the day-length figures (F-42, F-44).** R-A3 asks support "according to its class"; class D stands
   on class S constants, and a leaned-on class S claim needs two independent sources or one NASA, NIST or NOAA reference
   constant. The constants are the US Naval Observatory's alone and no exception is recorded. First choice, no rule change:
   read a second institution's series (the IERS C04 series of the Paris Observatory; its hosts `hpiers.obspm.fr` and
   `datacenter.iers.org` are refused to this session and need allowing; the two series share observations, which the
   reader must weigh). Otherwise, a named change to R-A3 the owner sees at freeze, adding to its text: "; or, for a figure
   derived from a national observatory's measured Earth-orientation series read first-hand, that series alone, where a
   second product of it gives the same rounded figure and the register says it is one institution". It is a loosening and
   is therefore not written into `contract-v5.json`.

## Result in one paragraph

Fifteen paths differ from v4. Ten are content: six requirement fields in five rows (the script named, v7.7 for v7.5),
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
  sha256 `366e7d8420343fee2e4247a6e39e7c5f26f769853a19b8c16c3756c7973ae3ca` (23,893 bytes), including its section
  "First-hand re-read after hosts were allowed".
- R1: the US Naval Observatory's Delta T file, read first-hand, gives 67.6439 s (1 January 2015) and 68.1024 s
  (1 January 2016): (68.1024 − 67.6439) × 1000 ÷ 365 = 1.2562 ms, which rounds to 1.3 ms. The statement about 1820 is
  not supported by the measured series.
- R2: two NASA pages read first-hand carry every part of the line. Pages of the US Geological Survey and of NOAA
  answered 403 and were not read: nothing here rests on them and no credit names them.

## The two sentences

| | v4 (script v7.5) | v5 (script v7.7, proposed) |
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
| `audience.source` | script-v7.5.md | script-v7.7.md | the script the film speaks |
| `R-CLASSES.threshold` | script v7.5; script-v7.5.md; "for v7.5 on 18 December 2026 (check-script-v7.5.py)"; 1,359 spoken words | script v7.7; script-v7.7.md; "for v7.7 on 22 December 2026 (check-script-v7.7.py)"; 1,362 spoken words | the day-length sentence stays at 26 words, the field-origin sentence goes from 16 to 19: 1,359 + 3 = 1,362. "(S 17, D 22, P 12, M 2)" becomes "(S 16, D 23, P 12, M 2)" because the day-length figure is derived (F-42, A2.21); "77 tagged sentences, 53 factual", "21 meta, 3 unknown" and "zero class X sentences; zero sentences kept with a warning tag" are unchanged |
| `R-CLASSES.procedure` | check-script-v7.5.py | check-script-v7.7.py | the checker of the named script |
| `R-A1.procedure` | check-script-v7.5.py | check-script-v7.7.py | same |
| `R-A2.procedure` | check-script-v7.5.py | check-script-v7.7.py | same |
| `R-A5.threshold` | script v7.5; "F-18.5," in the list of cited rows | script v7.7 | the field-origin sentence no longer cites F-18.5 in script v7.7 and cites F-43 instead, which joins the list (v2 dropped rows from this list the same way) |
| `R-C4.text` | "not spoken in script v7.5" | "not spoken in script v7.7" | the script named |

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
old: production/audiovisual/earth-stops/prove/contract-v4.json (version 4, frozen True)
new: production/audiovisual/earth-stops/prove/contract-v5.json (version 5, frozen False)

-- scorecard
equal      scorecard.threshold (90)
equal      scorecard.dimension_floor_pct (80)
equal      scorecard.dimensions: ids and order
equal      scorecard.dimension source_accuracy (weight 25)
equal      scorecard.dimension visual_fidelity (weight 20)
equal      scorecard.dimension motion_continuity (weight 20)
equal      scorecard.dimension story_learning (weight 15)
equal      scorecard.dimension voice_music_captions (weight 10)
equal      scorecard.dimension platform_composition (weight 10)
equal      scorecard: whole object

-- gates
equal      gates: ids and order (14)
equal      gate fact (owner_only False)
equal      gate rights (owner_only False)
equal      gate pixels (owner_only False)
equal      gate defects (owner_only False)
equal      gate inspected (owner_only False)
equal      gate regression (owner_only False)
equal      gate human (owner_only True)
equal      gate c1 (owner_only False)
equal      gate c2 (owner_only False)
equal      gate c3 (owner_only False)
equal      gate c4 (owner_only False)
equal      gate c5 (owner_only False)
equal      gate c6 (owner_only False)
equal      gate c7 (owner_only True)

-- budget
equal      budget.colab_cu_max (60)
equal      budget.hosted_credits_max (11700)
equal      budget.iterations_max (3)
equal      budget.modal_usd_max (0)
equal      budget.wall_hours_max (96)

-- rejection criteria
equal      rejection criteria: ids and order (16)
equal      rejection criterion X-C1
equal      rejection criterion X-C2
equal      rejection criterion X-C3
equal      rejection criterion X-C4
equal      rejection criterion X-C5
equal      rejection criterion X-C6
equal      rejection criterion X-C7
equal      rejection criterion X-EF-H1
equal      rejection criterion X-EF-H2
equal      rejection criterion X-EF-H3
equal      rejection criterion X-EF-H4
equal      rejection criterion X-EF-H5
equal      rejection criterion X-EF-H6
equal      rejection criterion X-EF-H7
equal      rejection criterion X-FS-1
equal      rejection criterion X-FS-2

-- other top-level keys
equal      journey
equal      production_prompt
equal      promise
equal      schema
equal      section
equal      section_profiles
equal      title
note       version 4 -> 5; supersedes names version 4, sha256 d1501cb7acea (v4 frozen sha256 d1501cb7acea: equal)
equal      audience.active_regions
equal      audience.language
equal      audience.pillar
equal      audience.source  [differs only in the script binding]
equal      audience.who
note       notes: v4 has 13, v5 has 14; the first 13 equal v4: equal

-- requirements
equal      requirement ids and order (43 rows)
binding    requirement R-CLASSES.procedure differs only in the script binding; words out ['check-script-v7.5.py'], words in ['check-script-v7.7.py']
binding    requirement R-CLASSES.threshold differs only in the script binding; words out ['v7.5', '(docs/media-studio/flagship/earth-stops/script-v7.5.md)', 'v7.5', '18', '(check-script-v7.5.py):', '1,359', '17,', '22,'], words in ['v7.7', '(docs/media-studio/flagship/earth-stops/script-v7.7.md)', 'v7.7', '22', '(check-script-v7.7.py):', '1,362', '16,', '23,']
binding    requirement R-A1.procedure differs only in the script binding; words out ['(check-script-v7.5.py)'], words in ['(check-script-v7.7.py)']
binding    requirement R-A2.procedure differs only in the script binding; words out ['check-script-v7.5.py'], words in ['check-script-v7.7.py']
binding    requirement R-A5.threshold differs only in the script binding; words out ['v7.5', 'F-18.5,'], words in ['v7.7', 'F-43,']
binding    requirement R-C4.text differs only in the script binding; words out ['v7.5:'], words in ['v7.7:']
equal      38 of 43 requirement rows are identical in every field (text, threshold, procedure, area, kind, mandatory and the rest)
equal      every row keeps its id, area, kind and mandatory flag
rows whose fields differ only in the script binding: R-CLASSES.procedure, R-CLASSES.threshold, R-A1.procedure, R-A2.procedure, R-A5.threshold, R-C4.text

-- scenes (required and forbidden on-screen content; no numeric pass mark lives here)
equal      scene ids and order (15)
equal      13 of 15 scenes are identical: es01, es02, es03, es04, es05, es06, es07, es08, es10, es11, es12, es13, es15
equal      scene es09.expectation
changed    scene es09.must_show: 7 -> 7 items; items changed in place [1]; items added []; items removed 0
changed    scene es09.must_not_show: 7 -> 7 items; items changed in place [3]; items added []; items removed 0
equal      scene es14.expectation
changed    scene es14.must_show: 6 -> 6 items; items changed in place [1]; items added []; items removed 0
changed    scene es14.must_not_show: 8 -> 9 items; items changed in place []; items added [8]; items removed 0

-- the checker's own list (eav.prove.validate_supersession names every change to a frozen standard, stricter or not)
  mandatory requirement R-CLASSES changed: threshold "Every factual sentence of script v7.5 (docs/media-studio/flagship/earth-stops/… -> "Every factual…
  mandatory requirement R-A1 changed: procedure "Script-to-register diff by script (check-script-v7.5.py) and the reviewer list… -> "Script-to-register…
  mandatory requirement R-A2 changed: procedure "Number audit by script (regex on the narration and on the on-screen text) agai… -> "Number audit by sc…
  mandatory requirement R-A5 changed: threshold "every sentence of script v7.5 in the sections 'The weather' and 'The magnetic … -> "every sentence of …
  mandatory requirement R-C4 changed: text "Pronunciation of every unit, number and proper name that is spoken, from the p… -> "Pronunciation of every …
  scene es09 changed: must_show ["The title 'The magnetic field' over the pole-on stopped globe, then the quest… -> ["The title 'The magnetic field' ov…
  scene es14 changed: must_show ["Today's Earth turning slowly on the full-disc view, with the label 'time-laps… -> ["Today's Earth turning slowly on t…
  method_problems: none
  validate_contract(new): no problem

RESULT: scorecard, gates, budget and rejection criteria: ALL EQUAL
RESULT: requirement pass marks: 38 rows identical, 6 fields differ only in the script binding, 0 fields differ otherwise
RESULT: no scorecard figure, gate, weight, budget figure or rejection criterion changed, and no requirement pass mark changed (the fields listed as binding differ only in the script they name, its recorded count and class split, and the ledger rows cited)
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
`skills/earnalism-audiovisual/software`): `contract v5 (draft, sha256 7916e5425d1a): 7 problem(s)`, exit 1. The seven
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

## Provisional bindings (checked again at the freeze; see the read request, part C)

- `script-v7.7.md` is marked PROPOSED (sha256 `c43fea7908e2a3b6bae604a26c39f3cc52ee5496a2373f628900686dd4fd07e0`). Its day-length sentence cites F-42, F-44, A2.21 and A2.22.
- `check-script-v7.7.py` exits 0 with 1,362 spoken words and S 16, D 23, P 12, M 2, the figures in R-CLASSES.
- The row list in R-A5 follows the tags of `script-v7.7.md`; `test_contract_v5.py` fails by design when they disagree.
- The plan amendment for shots 37, 38 and 60 is still to be written.

## Pinned files found and left alone

- `docs/media-studio/render/composite/moving.py` line 64 and `tests/test_moving.py` line 242 read the shot 37 sentence
  from `contract-v4.json`; `rules.py` lines 24 to 25 quote the old sentence in root's ruling.
- `docs/media-studio/render/vector/tests/test_vector.py` line 109 asserts the shot 60 bar value is 2.
- `production/audiovisual/earth-stops/release/check_package.py` line 415, `make_chapters.py` line 31 and
  `release/tests/test_check_package.py` line 572 default to `contract-v3.json`; `chapters-v1.json` binds v3 by hash.
- No test pins a list of contract versions or names v4 as "latest". `eav.prove` takes the latest frozen contract as
  governing, so the draft changes no verdict.

## Tests run on the draft (22 December 2026, second revision)

- `production/audiovisual/earth-stops/prove` tests: 33 passed. `compare_contract_v4_v5.py`: scorecard, gates, budget and
  rejection criteria all equal; no pass mark changed.

## Files

| File | Role |
|---|---|
| `contract-v5.json` | the draft (file sha256 `374a0a12acae821ca7b5ade68e45fde894bc5e44063a0dc928e178b9801769eb`, canonical content hash beginning `7916e5425d1a`, `supersedes.at` 2026-12-22T10:03:28Z) |
| `make_contract_v5.py` | the maker: builds v5 from v4 and asserts everything else equal |
| `test_contract_v5.py` | tests of the draft and the maker |
| `compare_contract_v4_v5.py` | the mechanical comparison |
| `contract-v5-change-record-20261222.md` | this record |
| `contract-v5-reopens-20261222.md` | what v5 reopens downstream |
| `contract-v5-read-request-20261222.md` | the request for the independent read before the freeze |

Rerunning the maker with another `--at` changes both hashes of `contract-v5.json`; the test compares the file with
the maker's output for the `at` the file carries.
