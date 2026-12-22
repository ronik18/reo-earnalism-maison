# Request for the independent read of contract v5 before its freeze (Earth flagship)

22 December 2026. Contract v5 is a draft (`contract-v5.json`, no `frozen` block). It may be frozen only after a
reader who did not draft it, did not write the two sentences and did not write the fact check has read it and
written a verdict, as was done for v3 (`contract-v3-read-20261218.md`) and v4 (`contract-v4-read-20261218.md`).
A maker may never approve their own output (owner mandate of 22 December 2026, section V).

The reader writes one file, `contract-v5-read-<date>.md`, in this folder: a verdict of FREEZE, FREEZE AFTER FIXES or
DO NOT FREEZE, findings by severity (P0 to P3) with the path of each, and a line for every box below (checked, with
what was run or read; or not checked, with the reason). The reader edits no contract, script, ledger or shot file.

## What to read

| File | sha256 on 22 December 2026 |
|---|---|
| `production/audiovisual/earth-stops/prove/contract-v4.json` (frozen) | `2cf38001d1eb385caef7637b6897b0ccb22e406ce0f7d92c8150424f0775c247` (frozen content hash `d1501cb7acea9aaea8564a6fc099e598aa92846c9cfcf4125e9c3a54edb021f3`) |
| `production/audiovisual/earth-stops/prove/contract-v5.json` (draft) | see `contract-v5-change-record-20261222.md`, "Files"; it changes if the maker is re-run |
| `production/audiovisual/earth-stops/prove/make_contract_v5.py`, `test_contract_v5.py`, `compare_contract_v4_v5.py` | compute on the day |
| `production/audiovisual/earth-stops/prove/contract-v5-change-record-20261222.md`, `contract-v5-reopens-20261222.md` | compute on the day |
| `docs/media-studio/direction/earth/science-corrections-review-20261222.md` | `366e7d8420343fee2e4247a6e39e7c5f26f769853a19b8c16c3756c7973ae3ca` |
| `docs/media-studio/OWNER_AMENDMENTS_20261222.md`, sections V, X and AI | compute on the day (the file is still being added to) |
| `docs/media-studio/flagship/earth-stops/script-v7.7.md` and its checker, `sources.md` | compute on the day |

Commands (from the repository root; no file is written in the repository):

```
python3 -B production/audiovisual/earth-stops/prove/compare_contract_v4_v5.py
python3 -B -m pytest -p no:cacheprovider production/audiovisual/earth-stops/prove/test_contract_v5.py production/audiovisual/earth-stops/prove/test_contract_v4.py
(cd skills/earnalism-audiovisual/software && python3 -B -m eav.cli prove-check --root ../../../production/audiovisual/earth-stops --contract 5)
```

## Part A. Bytes, version and supersession

- [ ] `contract-v2.json`, `contract-v3.json` and `contract-v4.json` are unmodified in git, and `prove-check
      --contract 4` answers "frozen … no problem".
- [ ] `contract-v5.json` has `version` 5, no `frozen` block, and `supersedes` names version 4 with v4's frozen content
      hash.
- [ ] The file equals the maker's output for the `at` it carries (the test does this; confirm by your own diff of the
      two JSON files rather than by trusting the test alone).
- [ ] Your own diff of v4 and v5, written independently of the maker and of the comparison script, finds exactly the
      twenty-one paths of the change record and no other.

## Part B. Nothing is relaxed

- [ ] Scorecard (threshold 90, dimension floor 80 per cent, six weights), the 14 gates with their `owner_only` flags,
      the five budget figures and the 16 rejection criteria are equal to v4.
- [ ] All 43 requirement rows keep id, order, area, kind and mandatory flag; 38 are identical; in the other five the
      six changed fields differ from v4 only in the words the change record lists.
- [ ] R-CLASSES: the measure ("zero class X sentences; zero sentences kept with a warning tag") is word for word v4's.
      Say whether the change to 1,362 words or any change of class count makes the row easier, and why not.
- [ ] R-A5: the list of cited rows lost F-18.5 and gained F-43. Say whether the changed list makes the hedging read easier (the measure,
      every sentence of the two passages stating its limit or found SUPPORTED, is unchanged).
- [ ] Scene es09 `must_show` item 1: everything v4 required is still required; the added order (flow, then currents,
      then field) can be judged on moving footage by a reviewer, with no clause that lets a label alone pass.
- [ ] Scene es09 `must_not_show`: item 0 (field lines) is v4's; item 3 keeps the prohibition word for word.
- [ ] Scene es14 `must_show` item 1: axis, zoom note and mark '2015' are v4's words; the bar is 1.3; the source line's
      conditions (duration, size, readability, never covered) are checkable.
- [ ] Scene es14: the mark 'since around 1820' left `must_show`. Decide whether the new `must_not_show` item 8 fully
      replaces it, so that no shot that passed v4's item could pass v5 while showing the withdrawn claim. Record
      this as a relaxation in form if you judge it one; it then rests on sections X and AI.
- [ ] Scene es14 `must_show` item 4 (the per-century chart, 1.78 and 1.09) and `must_not_show` item 1 (two charts never
      one measurement) are v4's, and nothing in item 1 lets the 2015 bar be read as the long-term rate.
- [ ] The ten lines `prove-check` prints are these changes and no other; none is a lowered pass mark.
- [ ] The list "Changes not made" in the change record is complete: look for any other place where the new wording
      would pass something v4 would have failed.

## Part C. Provisional bindings (each must be true on the day of the freeze)

- [ ] `script-v7.7.md` is final, carries the two sentences exactly as sections X and AI record them, and has no
      `UNVERIFIED` tag. Record its sha256.
- [ ] `check-script-v7.7.py` exists and exits 0, and its count line equals the figures in R-CLASSES (spoken words,
      tagged sentences, factual by class, meta, unknown). `test_contract_v5.py` then runs its count test instead of
      skipping it.
- [ ] The date in R-CLASSES ("recorded for v7.7 on …") is the date the count was recorded.
- [ ] The ledger has opened rows for the 2015 figure and for the field-origin pages, and the rows R-A5 lists are
      exactly the rows the two passages cite (the test compares them).
- [ ] The class of the day-length sentence is settled (S or D), R-A3 is met for it without a new exception or with a
      recorded one, and the class counts in R-CLASSES match.
- [ ] If any of these changed the maker's constants, the maker was re-run, the tests pass, and the change record's
      hashes were updated.

## Part D. Truthfulness and authority

- [ ] Sections X and AI exist in `docs/media-studio/OWNER_AMENDMENTS_20261222.md` and record the two answers word for word
      ("Reviewer's line (Recommended)", section X; "Longer line (Recommended)", section AI, which replaced the short line); the contract presents the sentences as the
      options' wording as recorded there, not as the owner's dictation.
- [ ] The two section V quotations are word for word in that file.
- [ ] The contract's note does not present the owner's choice as a factual attestation, a rights clearance or an
      acceptance of a take or a shot.
- [ ] The fact check's file hash matches; its figures (67.6439, 68.1024, 1.2562 ms) are the ones the note gives; "about
      1.3" is a fair rounding of 1.2562 and "about two" was not.
- [ ] The fact check is independent of whoever proposed the two sentences. If it is not, say so: R-A7 then needs
      another reader for these two sentences.
- [ ] "most of our magnetic field" against the source's "Nearly all": state whether R-A5's "no more and no less than
      its quoted words" is met, as a finding for the R-A5 reader (the contract does not decide it).
- [ ] No credit, row or note names the US Geological Survey or NOAA as a source for these two lines.
- [ ] No personal name was added by v5 (the only personal names in the contract are the two authors R-E6 already
      credits).

## Part E. Decisions the draft left to root or the owner (give a recommendation on each)

- [ ] **Agency name on screen.** The draft's source line on shot 60 names no agency, because R-E5 and es14 forbid
      it; the full credit is in the description. If the source line should name the observatory on screen, R-E5 and
      es14 `must_not_show` item 7 need a new exception: say whether that is a relaxation needing the owner's words.
- [ ] **Field lines.** The field is shown on shots 37 and 38 by its label. Say whether a label, after visible flow
      and currents, is enough to "demonstrate the explanation", or whether item 0 of es09 should be clarified for
      today's Earth (a contract change, not made here).
- [ ] **`supersedes.by` and the freeze.** The draft says `root`. Confirm root adopts it; the freeze needs the owner's
      words for the ten lines (`--owner-quote`). Section X's answer (magnetic field), section AI's (day length) and
      section AN's (the freeze, with the six corner-tag and caption rows) are the words available.
- [ ] **The plan amendment** for shots 02, 03, 04, 37, 38, 60 and 65 is `direction-manifest-v4-amendment-11-20261222.md`. Say whether it is enough, given
      es14 `must_not_show` item 3 fails any on-screen figure the plan's table does not list.

## Part F. Downstream

- [ ] `contract-v5-reopens-20261222.md` is complete: search the repository yourself for the old strings ("two
      milliseconds", "about 2 ms", "1820", "fast spin", "molten iron and nickel", "86,400") and for `contract-v4`,
      and list anything the file misses.
- [ ] No evidence recorded under v4 for shots 37, 38 and 60, for passages 8 and 12, or for the script's factual PASS
      is carried into v5 without being measured again.
- [ ] Code and tests that read `contract-v4.json` or the old values (listed in the change record, "Pinned files") are
      changed only with the freeze, by their owners.
