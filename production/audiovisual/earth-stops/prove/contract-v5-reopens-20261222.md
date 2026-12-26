# What contract v5 reopens downstream (Earth flagship, 22 December 2026)

Update, 22 December 2026, later: the draft now names script v7.7 (owner's longer day-length line, section AI). Read "v7.6" below
as v7.7 wherever it says what still has to be done (`check-script-v7.7.py` exists and exits 0); the script clearance record for v7.7 is written (`rights/script-clearance.json`,
factual verification HOLD, reopened).

Companion to `contract-v5-change-record-20261222.md`. This is a list for root: nothing below was edited by the
drafting worker. Each row names the file, the place in it, and what has to happen before the row it serves can pass
under v5. "Owner" is the writer registered for the file set in `docs/media-studio/WORKSTREAMS.json` on this date;
check the registry before assigning.

Sentence numbers: the timing file and the plan call the two sentences S44 (shot 37) and S71 (shot 60); the script's
change list calls them S46 and S73 (rows C38 and C39). Both numberings appear below as the files use them.

Order that avoids rework: ledger rows, then script and checker, then the takes (already in progress), then timing,
then captions, plan amendment, shot specs and builds, sound, release files, and the reviews last.

## 1. Evidence ledger: `docs/media-studio/flagship/earth-stops/sources.md`

| Row (line on this date) | What reopens |
|---|---|
| new row, to be added | The 2015 day-length figure has no opened row. Needed: source the US Naval Observatory, IERS Rapid Service/Prediction Center, "Monthly determinations of Delta T (TT - UT1) since 1973" (`https://maia.usno.navy.mil/ser7/deltat.data`) and the "Delta T" page (`https://maia.usno.navy.mil/products/deltaT`), read 22 December 2026; the two values 67.6439 s and 68.1024 s; the arithmetic 1.2562 ms; the rounded "about 1.3 ms". R-A1, R-A2, R-A3, R-B3 and R-F3 cannot pass for this sentence without it. Class to be decided here (S, or D with the calculation): see the change record, provisional bindings |
| new row or rows, to be added | The field-origin sentence rests on NASA Science, "Earth's Magnetosphere: Protecting Our Planet from Harmful Space Energy" (3 August 2021), and NASA, "NASA Researchers Track Slowly Splitting 'Dent' in Earth's Magnetic Field", both read 22 December 2026. The script's tag for the sentence then cites these rows |
| F-23 (line 141) | No longer supports shot 60's sentence: its "about 2 ms" and "since about 1820" are the claims the fact check withdrew. It still supports the next sentence (the day cannot be forecast exactly). Mark what it now supports; do not delete the row |
| F-18.5 (line 176) | No longer cited by the script (the "rapid rotation and molten nickel-iron core" wording is gone). Keep the row; record that no sentence cites it |
| F-18.3 (line 129), F-18.4 (line 159) | Still cited by the new sentence in script v7.6. Re-read against the new wording: the fact check records that F-18.3 and F-18.5 were the support of the old line |
| F-19.2 (line 131), F-19.3, F-34 | Do **not** edit: R-E6 binds these three rows "unchanged". Script v7.6 proposes to cite F-19.2 for the new sentence; decide whether that citation is needed once the NASA rows exist |
| section "Claims popular videos make that we could NOT support" | Add "the day has not been exactly 86,400 s since around 1820" as a claim the film does not make (R-A6 reads this list) |

The contract's R-A5 row list and the class counts in R-CLASSES follow from these rows: when they exist, correct
`A5_ROWS_NEW` and the counts in `make_contract_v5.py`, re-run it, and re-run the tests before the read.

## 2. Script and its checker: `docs/media-studio/flagship/earth-stops/`

| File and row | What reopens |
|---|---|
| `script-v7.6.md` (untracked, PROPOSED), rows C38 and C39 of its change list; line 205 | The tag `UNVERIFIED-2015-MEAN` is replaced by the new ledger row; the tag of the field-origin sentence is settled; the status table's "Factual verification" cell is rewritten for v7.6; the file is finalised and its sha256 recorded |
| `script-v7.6-reading.md` (untracked) | The reading text of the two sentences, with the spoken form of "1.3 milliseconds" |
| `check-script-v7.7.py` (exists) | Exits 0: R-CLASSES, R-A1 and R-A2 of v5 name it. Count line: 1,362 spoken words, 77 tagged sentences, 53 factual, 21 meta, 3 unknown |

## 3. Script clearance: `production/audiovisual/earth-stops/rights/script-clearance.json`

| Field | What reopens |
|---|---|
| `script` (path and sha256 of v7.5) | A new clearance record for script v7.6 by its exact hash; the present file stays as the v7.5 record |
| `factual_verification` (status PASS, 53 SUPPORTED, `reads` naming S46 and S73) | The PASS binds the v7.5 hash and, by its own words, a later wording change reopens it. For v7.6 the two sentences need a factual verdict by an independent reader against the new ledger rows; the other 51 carry over only if the reader says so |
| `originality` (`longest_runs_changed_sentences`, which lists S46 and S73) | The shared-run figures recorded for S46 and S73 are for the old sentences. The two new sentences are measured against their own sources (the two NASA pages; the Delta T pages) |
| `editorial_approval` | The owner's choices of 22 December 2026 (section X) are the editorial decision for the two sentences; record them there |
| `ownership`, `legal_release` | Unchanged in substance (both HOLD); they must name the v7.6 hash |

## 4. Narration: `production/audiovisual/earth-stops/voice/**` (another worker is recording; not touched)

| Item | What reopens |
|---|---|
| passage p08, sentence S44 | A new take or pickup with the new sentence; seen untracked on this date: `takes-20261217/p08-s44-t01.scribe.json`, `p08-t06.scribe.json`, `passages-v7.json`, `gemini-review/r17/` |
| passage p12, sentence S71 | A new take or pickup; seen untracked: `takes-20261217/p12-s71-t01.scribe.json`, `p12-t03.scribe.json` |
| `takes-20261217/takes.json`, `narration-verification.json` | The chosen takes and their verification (two recognisers, meters, the audio review) for the two passages; R-C1 (word error rate at most 3 per cent, no misread number, unit or name) is re-measured on the new master against the v7.6 reading text |
| `audition-plan.md` section 4 (lines 140 and 182) | The pronunciation list has S71's entry as "2015, milliseconds, 86,400, 1820". R-C4 needs an entry for "1.3 milliseconds" (one point three) and no entry for 1820. The audition plan is a dated record: add the entry where the current list is kept |
| R-C2, R-C3, R-C5 | The joins of a pickup inside a passage (level, pace, room) are judged on the new master; an owner's hearing recorded for the old master does not cover the two new sentences |

## 5. Timing: `production/audiovisual/earth-stops/timing/timing-v5.json` (a new version, v6; v5 stays)

| Row | What reopens |
|---|---|
| `inputs_sha256` | Names script v7.5, `passages-v6.json` and the old takes |
| `passages` entry `p08` (131 words, 284.78 to 337.37 s) | 134 words; the new length of the take |
| `passages` entry `p12` (235 words, 441.14 to 525.59 s) | 235 words, with the longer line; the new length of the take |
| `shots` entry shot 37 (S44, frames 6989 to 7129, 291.2083 to 297.0417 s) | 19 words for 16; new in and out |
| `shots` entry shot 38 (S45, frames 7129 to 7260) | Starts where shot 37 now ends |
| `shots` entry shot 60 (S71, frames 11602 to 11934, 483.4167 to 497.25 s, 13.83 s) | 26 words for 26; on timing v7 it is 306 frames (12.75 s), start 11653 |
| every `shots` entry after shot 37, and all after shot 60 | Start and end frames move (on timing v7: 51 frames later after shot 37, 25 frames later after shot 60) |
| `totals` (`master_frames` 12854, `master_s` 535.5833, `last_word_end_s` 525.59) | On timing v7 the master is 12,879 frames, 536.625 s: about one second longer. R-D3 (8:00 to 10:00) still has room; R-D1 (no still interval over 6 s) and the word-anchored cues are re-checked on the new timing |

## 6. Captions: `production/audiovisual/earth-stops/captions/earth-stops-v5.en.srt` (a new version; v5 stays)

| Cue | What reopens |
|---|---|
| 74 (04:51.420 to 04:54.420) and 75 (04:54.460 to 04:57.130) | Carry "Earth's field comes from its fast spin together / with a core of molten iron and nickel." |
| 122 (08:03.620 to 08:10.620), 123 (08:10.660 to 08:15.660) | Carry "By 2015 … about two milliseconds longer …" and "… has not been exactly 86,400 seconds since" |
| 124 (08:15.700 to 08:20.087) | Begins "around 1820." and then carries the start of the next sentence, which stays |
| every cue from 76 on | Times move with the timing; R-F1 (word for word against the final script, within 200 ms) is re-run on the whole file |

## 7. Shot plan: `docs/media-studio/flagship/earth-stops/direction-manifest-v4.md` and its amendments

The plan file is frozen with amendments; amendment 11, `direction-manifest-v4-amendment-11-20261222.md`,
is written for these shots and takes effect with the freeze of v5.

| Row | What reopens |
|---|---|
| shot table, rows 37, 38, 60 (lines 60, 61, 83) | Sentence text, word counts and times |
| picture table, row 37 (line 134) as amended by amendment 2 | The plain text line and its cue order (the old cues are field, spin, molten) become: flow, electric currents, field, each at its words |
| picture table, row 38 (line 135); `direction-manifest-v4-amendment-10-draft.md` (shot 37's inset keeps shot 38's unfilled opening state) | Under v5 the outer core is liquid and moving across the cut, so shot 38 cannot open unfilled and the draft amendment's ruling on the inset has to be redone |
| picture table, row 60 (line 157) | One bar to 1.3 labelled 'about 1.3 ms', the source line, no timeline, no 1820 |
| "On-screen numbers and their rows (R-A2)", line 429: "about 2 ms, 86,400 s, 2015, around 1820 \| F-23" | Becomes about 1.3 ms, 86,400 s, 2015 against the new ledger row; es14 `must_not_show` item 3 fails any figure not listed here. Line 411 (axis from 0 to 3 ms) stays |
| "What is not shown" (the "no field lines" line, about line 478) | Unchanged; it is why the field is shown by label |
| the exact on-screen source string of shot 60 | Set here and in the shot spec; the contract's working string is the floor |

## 8. Shots to rebuild

| Shot | Files | What reopens |
|---|---|---|
| 37 (composite) | `docs/media-studio/render/composite/shots/shot-37.json` (`required_sentence`, the sentence element's lines, the cues); `docs/media-studio/render/composite/moving.py` line 64 (reads the sentence from `contract-v4.json`), `rules.py` lines 24 to 25 (root's ruling quoting the old sentence), `tests/test_moving.py` line 242 | Rebuild with the new line, the three-step inset and the new timing. The code and test read contract v4: they change only when v5 is frozen |
| 38 (vector) | `docs/media-studio/render/vector/shots/shot-38.json` | Opens on a liquid, moving outer core with the flow and currents carried over from shot 37; then the columns |
| 60 (vector) | `docs/media-studio/render/vector/shots/shot-60.json` (`bar_label` "about 2 ms", `not_exact`, `since`, `chart.bars[0].value` 2, `data_row` F-23, `params.timeline_years` [1820, 2015], cues); `docs/media-studio/render/vector/rollout.py` lines 564 to 631 (the 1820 timeline); `tests/test_vector.py` line 109 (asserts the bar value is 2) | Rebuild: bar to 1.3, label, source line, no timeline, 306 frames on timing v7 |
| 36, 39 to 42, 59, 61 to 63 | their finished clips | Not rebuilt for content. Their place on the timeline moves; any clip cut to a frame count that changes is re-cut, and R-D5 is re-checked at the joins with 37, 38 and 60 |

Accepted builds are kept by hash. The clip verdicts recorded for shots 37, 38 and 60 in
`production/audiovisual/earth-stops/assembly/review-state.json` are for the old pictures and do not carry over
(the shot 37 entry is already "FIX NEEDED"). The assembly timeline is Codex's (section V): the new clips and timing
reach it as versioned inputs named by hash.

## 9. Sound

| File and row | What reopens |
|---|---|
| `production/audiovisual/earth-stops/sound/cue-sheet-v4.md` lines 101 and 339 ("about 2 ms (shot 60)") | The tick moves and its label changes |
| same, lines 102 and 340 ("since around 1820 (shot 60)") | The tick has no cue any more: remove it in a new cue sheet |
| same, line 197 (the bed under "two milliseconds … 86,400") | Re-timed to the new shot length |
| `sound/narration-master-v5.json`, the arrangement and mix records | A new narration master from the new takes; the mix and its measurements (R-C6, R-C7, R-C8) are redone on it |

## 10. Release files: `production/audiovisual/earth-stops/release/`

| File and row | What reopens |
|---|---|
| `description-youtube-v1.md` line 160 (F-23, the NASA article on the leap second) | Stays only for what F-23 still supports. Add the R1 credit: US Naval Observatory, IERS Rapid Service/Prediction Center, Delta T series, with its link and the date read |
| same, lines 117 to 119 (F-18.5 "Earth Facts", F-18.3, F-18.4) | F-18.5 leaves the list if no sentence cites it. Add the R2 credit: NASA Science, "Earth's Magnetosphere: Protecting Our Planet from Harmful Space Energy", with its link and the date read |
| `source-labels-v1.json` entries "F-18.5", "F-23" (lines 28 and 40) and new entries | Labels for the new ledger rows |
| `chapters-v1.json` (binds `timing-v5.json` and `contract-v3.json` by hash) | Chapter times after 4:51 move; redo against the new timing and, at the end, against the master |
| `make_chapters.py` line 31, `check_package.py` line 415, `tests/test_check_package.py` line 572 | Default to `contract-v3.json`; point them at the governing contract when v5 is frozen (reported, not changed) |

Credits, as instructed: R1 credits the US Naval Observatory / IERS Rapid Service Delta T series. R2 credits the NASA
Science page on Earth's magnetosphere. **No credit names the US Geological Survey or NOAA for these two lines: their
pages were not read.** On screen, under the unchanged R-E5, neither credit names an agency; both are in the
description and the ledger (see the change record, "Changes not made", item 1, for the open decision).

## 11. Contract rows that must be proved again under v5

| Row | Why |
|---|---|
| R-CLASSES, R-A1, R-A2, R-A3 | New script, new checker, two new or changed ledger rows, a new figure |
| R-A5 | Passage 8 changed: the hedging read of the magnetic-field passage is redone on v7.6 |
| R-A6 | The 1820 statement joins the list of claims the film does not make |
| R-A7 | The independent factual review is for a named script; a review of v7.6 is needed, by a reader who did not write the lines or the fact check |
| R-B3, R-E5, R-E6 | On-screen figures and credits of shots 37, 38 and 60 |
| R-C1 to R-C5 | New takes in two passages |
| R-D1, R-D3, R-D5 | New timing |
| R-F1, R-F3 | Captions and description |
| scene rows es09 and es14 | Judged on the rebuilt shots, on moving footage, by a reviewer who did not build them |

## 12. Records that name v4 as the governing contract

Nothing here needs a change while v5 is a draft: `eav.prove` takes the latest frozen contract. At the freeze, root
updates the state files it owns (`docs/media-studio/CONTINUATION.md`, `CHECKPOINT.json`, the title's
`decisions.jsonl`, `production/audiovisual/earth-stops/prove/README.md`), and the freeze command needs the owner's
words for the ten changes the checker lists (`--owner-quote`).
