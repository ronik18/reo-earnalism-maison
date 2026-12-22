# Independent read of the draft contract v5 before its freeze (Earth flagship, 22 December 2026)

Reader: a model session that drafted neither the contract, the two sentences nor the fact check, made none of the clips and
edited nothing but this file. No paid call, no network. It freezes nothing and accepts no shot, right or film.

## Verdict: FREEZE AFTER FIXES

**P0: none.** No threshold, gate, weight, budget figure or rejection criterion differs from v4, and no change to v4 lacks the
owner's words. The draft is sound for the two sentences it was written for. It is out of date for the picture: three of its scenes
(es01, es02, es15), and one row of es14, still require corner tags that the accepted clips do not carry. Frozen as it stands, v5
would fail shots 02, 03, 04, 60 and 65 and the owner would have to be asked again.

| Id | Sev. | Where | Finding | Fix |
|---|---|---|---|---|
| V5R-01 | P1 | es01 must_show 6; es02 must_show 4; es14 must_show 5; es15 must_show 3 and must_not_show 5 | The accepted clips fail these rows as drafted (section 1, a and c). | Put the wording of section 1 into the maker and re-run it. These changes have **no owner's words yet**: they are what the freeze request asks for. If the owner refuses, the clips have to be rebuilt instead. |
| V5R-02 | P1 | es14 must_show 1 against must_not_show 3; `direction-manifest-v4.md` lines 15, 429 and 472 | The draft requires 'about 1.3 ms' and also fails any figure the plan's numbers table does not list; the table still lists "about 2 ms … around 1820". The plan also says every shot has "exactly one of" four tags and "a fifth tag is not allowed". So no picture can meet contract and plan together. | Adopt a plan amendment (11) **before** the freeze: contents in section 1 (b). Amendment 9 is the precedent for adding table rows. |
| V5R-03 | P1 for the film; does not block the freeze | R-A3, ledger rows F-42 and F-44 | The row is not met. It is an evidence gap, not a wording fault (section 1, d). | Ledger row for the second institution's series plus a recorded exception. Do not reword R-A3. |
| V5R-04 | P2 | es14 must_show 1 and must_not_show 8 | Three phrases can be read against the accepted shot 60: "a timeline" stands alone in must_not_show 8 (the shot has year ticks); "kept apart" (the later bars share the zero line, which runs to the 2015 bar); the axis is "from 0 to 3" (the later bars hang below 0). | The two replacements in section 1 (b). |
| V5R-05 | P2 | `notes[13]`, `supersedes.reason` | The note says the later-years clause "has had no independent read". Its facts have: `v6-independent-review-20261222.md` part 1 computed the annual means 2016 to 2025 first-hand and found them at or below zero in each year 2020 to 2025. Only the wording was unread. The note also says "the thirteen other scenes" and "thirty-eight" rows are unchanged, "script-v7.7.md is still a proposal", and the plan amendment is "still to be written": false after the fixes, and frozen for good. | Correct the note in the same maker run: list the new changes, say ten scenes are unchanged, the amendment named by number and hash. |
| V5R-06 | P2 | R-D4 | Its 42.9 per cent is a plan figure and is out of date. Recounted here on timing v7 (section 1, c): about **36.7 per cent**, 8.9 s above the 35 per cent line. The row still holds on paper, but losing any one longer plate shot (01, 03, 07, 08, 16, 18, 19, 54, for example) would fail it. | Record the recount in the amendment; count again on the master. No change to the row. |
| V5R-07 | P2 | `script-v7.7.md` | Titled PROPOSED; its status table has editorial approval for the changed sentences but factual verification reopened. The contract names a script that calls itself a proposal. | Root adopts v7.7 as the narration text before the freeze (hash below), without claiming R-A5 or R-A7. |
| V5R-08 | P2 | change record, "For the owner at the freeze", item 3 | It offers a loosening of R-A3 as the alternative. None is needed: R-A3 already allows "a recorded exception approved by the principal". | Strike the proposed loosening; do not put it to the owner. |
| V5R-09 | P3 | change record | Stale: its table "The two sentences" shows the short day-length line as v5's; its "New" text of es14 must_show 1 lacks the later-years clause and cites 'Short line (Recommended)'; its must_not_show 8 bracket is an older one. | Correct when the maker is re-run. |
| V5R-10 | P3 | read request; reopens file | Stale: the request says R-A5's list only "lost F-18.5" (F-43 also joined) and that "section X's two answers are the words available" (AI replaced one of them); the reopens file still expects 1,349 words and `check-script-v7.6.py`. | Correct with the change record. |
| V5R-11 | P3 | RV-27 on shot 37 | es09 asks for the currents "in the outer core, where the flow is". The ring is there; its label's leader ends over the solid inner core. The picture meets the row; the label can be misread. | For the whole-film reviewer. No new build for this alone. |
| V5R-12 | P3 | shot 37, 'magnetic field' label | Whole on frame 154, its word at 164. The row says "at the words that name it, under the plan's cue rule"; that rule lets a label come early for reading time. | For the reviewer with sound. |

## 1. Answers to the added questions

I checked the sha256 of all eight clip files against the hand-off record (equal) and looked at stills of 02, 03, 04, 37, 60 and 65.

### (a) Shot 60's corner tag "In 2015": v4 and v5 both FORBID it

Deciding row, es14 must_show 5, the same in v4 and v5: "The corner tag 'Today' on every shot (59 to 63)". es14 must_not_show 6 ("A corner tag that names a case other than the one the picture shows, or a shot with no corner tag") does not
save or fail it: 'In 2015' names no case. I agree with the clip review that 'Today' over a 2015 bar would be untrue. New wording:

> The corner tag 'Today' on shots 59 and 61 to 63, and the corner tag 'In 2015' on shot 60, on every frame of its shot (on shot 60 the tag names the year the bar measures; the later years carry their own label)

Every frame still has a tag, so nothing gets easier. RV-33 (the tag names only part of the frame in the last 109 frames) stays a low.

### (b) Shot 60's figures and strings

- **v4 FORBIDS the picture**: es14 must_show 1 requires "one bar 'about 2 ms'" and "the marks '2015' and 'since around 1820'".
- **v5 requires or permits what is new**: "labelled 'about 1.3 ms'", "a source line for the bar", and for the later years "names them as
  2020 to 2025". 'slightly shorter' is no figure; v5 is silent on it, and it repeats the narration. The absent 2 ms and 1820 are what
  v5 must_not_show 8 demands.
- **But es14 must_not_show 3 (same in both) FAILS it until the plan changes**: "Any figure on screen that is not listed in the section 'On-screen numbers and their rows (R-A2)' of direction-manifest-v4.md". This needs a plan
  amendment, **not** a contract change. Rows to add, replacing "about 2 ms, 86,400 s, 2015, around 1820 | F-23":

| On screen | Row |
|---|---|
| about 1.3 ms, 2015 (shot 60) | F-42, A2.21 |
| 86,400 s (shot 60) | definition of the unit used by F-42 |
| 2020 to 2025, with bars to the values of A2.22 and the words 'slightly shorter' (shot 60) | F-44, A2.22 |

The same amendment should carry the source string, the row "axis from 0 to 3 ms" re-pointed from F-23 to F-42, the tag rule (new tags
'The question' and 'In 2015', no tag on part of 02 and on 65), the new plan rows for 02, 03, 04, 37, 38, 60 and 65, and the R-D4 count.

Wording to clear V5R-04 (draft text only; v4 has neither phrase), es14 must_show 1 and must_not_show 8:

> replace "anything drawn for those years is kept apart from the 2015 bar, uses only" with "anything drawn for those years stands clear of the 2015 bar as its own labelled group (it may share the axis's zero line), is drawn at the bar's own scale and so hangs below zero, uses only"

> replace "a timeline, a mark or any text for the year 1820" with "a timeline that starts at or marks the year 1820, a mark or any text for the year 1820"

RV-30 (2016 to 2019 not drawn, on an unlabelled zero line, though those years averaged 1.34, 1.03, 0.69 and 0.39 ms) is not cured by
any row. It stays open for the whole-film review.

### (c) Opening and ending

| Built | Deciding row (v4 and v5 identical) | Answer | Row text that conforms |
|---|---|---|---|
| Shot 02: 'Today' until the stop, then no tag (RV-15) | es01 must_show 6: "The case tag for shot 02 reads 'Case 1: the ground stops'; shot 01 reads 'Today'" | FORBIDS | Shot 01 reads 'Today', and that tag stays on shot 02 while the ground still turns and leaves as the ground stops; after the stop shot 02 carries no corner tag, and the labels 'ground: stopped' and 'air and sea: still moving east' say what the picture shows |
| Shot 02: the question bar fades as the ground brakes | es01 must_show 0: "The title over the turning rendered Earth, shrinking to a question bar that stays until the stop" | PERMITS: it is there until the stop begins | none |
| Shots 03 and 04: 'The question' | es02 must_show 4: "The case tag on both shots reads 'Today'" | FORBIDS | The corner tag on both shots reads 'The question', whole by frame 6 of shot 03 and from the first frame of shot 04, and stays to the end of each shot |
| Caption late on 03 (from frame 140, sky at rest at 130), absent on 04 | es02 must_show 0: "The stopped globe with the caption 'Earth held still for the question'" | SILENT on when and on which shot; the scene has it, on 03. Plan row 03 says "also on shots 04 and 53", so the plan forbids it. | recommended, so no reader has to guess: Shot 03: the stopped globe with the caption 'Earth held still for the question', on screen from no later than half a second after the sky behind it has come to rest to the shot's last frame; shot 04, where two of the three small Earths turn, does not carry that caption |
| Shot 04: three small Earths, not one held globe | es02 must_show 3 (three tiles in spoken order) is met | PERMITS; the plan row differs | none; plan amendment |
| Shot 65: no tag on the card | es15 must_show 3: "The corner tag 'Today' on shots 64 and 65"; must_not_show 5: "A corner tag that names a case other than the one the picture shows, or a shot with no corner tag" | FORBIDS, twice | The corner tag 'Today' on shot 64, which leaves with shot 64's picture in the dissolve; shot 65, the credits card, carries no corner tag of its own // A corner tag that names a case other than the one the picture shows, or a shot with no corner tag, the credits card of shot 65 alone excepted |
| Shot 04 out of the plate count | R-D4: "A shot's seconds count only when the rendered planet fills at least a third of the frame area…" | PERMITS: the rule itself takes it out | none; recount below |
| Shot 01: no disclosure for 3 s, no time-lapse label at the start and end (RV-11) | es01 must_show 1: "The rendered Earth turning west to east, with the label 'time-lapse: about 1,400 times real speed'" | SILENT on duration, so met. R5 is a rule of the composite lane, **not of the contract** | none. The lane's owner (root) rules and records it. Recommendation: accept it as a declared departure, since the disclosure stands for 7.5 s and the owner says not to regenerate accepted clips without a new defect. Not a line for the owner. |

None of these texts lowers a threshold. R-A4 (each case labelled on screen and in speech) still holds: 'Case 1' is named on shot 04 and
tagged on 05 to 14.

R-D4 recount (plan's fill estimates, timing v7, 12,879 frames): 5,566 frames in the plan's "yes" shots; less shot 24 (88), 34 (156), 45
(267) and 46 (115), which earlier records already take out, and less 04 (218): **4,722 frames, 196.8 s, 36.66 per cent**; 35 per cent is
4,508 frames. The disc of 45 at 383 px radius is 22 per cent of the frame, which agrees. This is a paper count, not the master.

### (d) R-A3

Exact text, same in v4 and v5: "Each claim the script leans on is supported according to its class (R-CLASSES): two independent sources, or one NASA, NIST or NOAA reference constant, or a recorded exception approved by the principal. Esri and Gizmodo count as one lineage." Threshold: "every leaned-on claim has the support its class requires; every exception is recorded and approved by the principal".

Evidence in the repository for both figures:

- US Naval Observatory `deltat.data`, first-hand (F-42, F-44): 1.2562 ms for 2015. I re-ran A2.21 and A2.22 from the ledger's twelve
  Delta T values: 1.256; then 1.340, 1.027, 0.692, 0.386, −0.005, −0.178, −0.248, −0.079, −0.103, −0.076. All as recorded.
- US Naval Observatory `finals2000A.data`, first-hand by the v6 reviewer: 1.2549 ms, and −0.004 to −0.25 for 2020 to 2025. Same
  institution, so not a second source.
- **IERS C04, a second institution's series, second-hand**: read from a redistributed package by the fact check: 1.2563 and 1.255 ms for
  2015, and an annual table that crosses zero in 2020. The ledger row mentions it only as a cross-check it replaced, and its file hash is recorded only
  in shortened form. The two series share observations, so independence is partial.
- **Against it**: F-23, NASA's own article of June 2015, says "about 86,400.002 seconds". It is a rounded popular figure and the measured
  series contradict it, but R-A3 gives weight to a NASA constant, so the exception must name it and say why it is not followed.

**It is an evidence gap to close, not a row to reword.** Shortest route: (1) add a ledger row for C04 with the full file hash, labelled
second-hand; (2) the principal records an exception for F-42 and F-44 that names the partial independence and F-23; (3) read C04 at its own
host if that host is ever allowed. (2) alone would meet the row's words. Until then R-A3 is NOT MET and the film cannot pass it.

## 2. Every difference between frozen v4 and draft v5

My own comparison, written before the maker or the comparison script was opened, finds 15 places, the change record's fifteen. Two
places are split below because parts differ in class: 18 lines. **NAMED CHANGE WITH AUTHORITY: 15. NAMED CHANGE WITHOUT AUTHORITY: 0. RELAXATION: 0
(line 11b is one in form, with the owner's choice behind it). TIGHTENING: 3.**

| # | Row | v4 text | v5 text | Authority | Class |
|---|---|---|---|---|---|
| 1 | `version` | 4 | 5 | "Contract V5 independent disposition and freeze." (section AL) | NAMED CHANGE WITH AUTHORITY (bookkeeping) |
| 2 | `audience.source` | script-v7.5.md front matter (unchanged from script-v7.md); draft contract E4; AGENTS.md owner amendment of 29 November 2026 | script-v7.7.md front matter (unchanged from script-v7.md); draft contract E4; AGENTS.md owner amendment of 29 November 2026 | section X: "Reviewer's line (Recommended)"; section AI: "Longer line (Recommended)" (the script that speaks them) | NAMED CHANGE WITH AUTHORITY |
| 3 | R-CLASSES threshold | Every factual sentence of script v7.5 (docs/media-studio/flagship/earth-stops/script-v7.5.md) carries a class in S, D, P or M; zero class X sentences; zero sentences kept with a warning tag. Count recorded for v7.5 on 18 December 2026 (check-script-v7.5.py): 1,359 spoken words, 77 tagged sentences, 53 factual (S 17, D 22, P 12, M 2), 21 meta, 3 unknown. | Every factual sentence of script v7.7 (docs/media-studio/flagship/earth-stops/script-v7.7.md) carries a class in S, D, P or M; zero class X sentences; zero sentences kept with a warning tag. Count recorded for v7.7 on 22 December 2026 (check-script-v7.7.py): 1,362 spoken words, 77 tagged sentences, 53 factual (S 16, D 23, P 12, M 2), 21 meta, 3 unknown. | as row 2 | NAMED CHANGE WITH AUTHORITY (pass mark word for word the same) |
| 4 | R-CLASSES procedure | Run check-script-v7.5.py (exit 0 required; it checks tags, classes, opened rows and the count block) and an independent reviewer checks each sentence's class against the register and the step sentence of every class P. Replaces the wording of A1 and A3 of the draft; A1 and A3 below carry that wording. | Run check-script-v7.7.py (exit 0 required; it checks tags, classes, opened rows and the count block) and an independent reviewer checks each sentence's class against the register and the step sentence of every class P. Replaces the wording of A1 and A3 of the draft; A1 and A3 below carry that wording. | as row 2 | NAMED CHANGE WITH AUTHORITY |
| 5 | R-A1 procedure | Script-to-register diff by script (check-script-v7.5.py) and the reviewer lists any sentence whose row is search-excerpt or not found. | Script-to-register diff by script (check-script-v7.7.py) and the reviewer lists any sentence whose row is search-excerpt or not found. | as row 2 | NAMED CHANGE WITH AUTHORITY |
| 6 | R-A2 procedure | Number audit by script (regex on the narration and on the on-screen text) against the register; check-script-v7.5.py covers the narration, the on-screen text needs its own pass over the shot plan. | Number audit by script (regex on the narration and on the on-screen text) against the register; check-script-v7.7.py covers the narration, the on-screen text needs its own pass over the shot plan. | as row 2 | NAMED CHANGE WITH AUTHORITY |
| 7 | R-A5 threshold | every sentence of script v7.5 in the sections 'The weather' and 'The magnetic field' (they cite F-17.4, F-17.5, F-17.6, P-04, F-18.3, F-18.4, F-18.5, F-19.2, F-19.3, F-34, F-20.2, F-20.5) states its limit, is a source statement, quoted, or paraphrased where an independent reader has found the paraphrase SUPPORTED by the opened row, saying no more and no less than its quoted words (the reader's record named in the evidence), or is a framing sentence that narrows the scope; the three sentences tagged [unknown] are spoken | every sentence of script v7.7 in the sections 'The weather' and 'The magnetic field' (they cite F-17.4, F-17.5, F-17.6, P-04, F-18.3, F-18.4, F-43, F-19.2, F-19.3, F-34, F-20.2, F-20.5) states its limit, is a source statement, quoted, or paraphrased where an independent reader has found the paraphrase SUPPORTED by the opened row, saying no more and no less than its quoted words (the reader's record named in the evidence), or is a framing sentence that narrows the scope; the three sentences tagged [unknown] are spoken | section X: "Reviewer's line (Recommended)" (F-18.5 out with the old sentence, F-43 in with the new) | NAMED CHANGE WITH AUTHORITY (measure unchanged, twelve cited rows before and after) |
| 8 | R-C4 text | Pronunciation of every unit, number and proper name that is spoken, from the pronunciation list of voice/audition-plan.md section 4, is correct (among them '30,000 years' and the units of speed, length and time; WGS 84 is shown on screen only). Deguen, Lasbleis and Phobos, also in that list, are not spoken in script v7.5: the two authors' names are shown on screen instead (R-E6). | Pronunciation of every unit, number and proper name that is spoken, from the pronunciation list of voice/audition-plan.md section 4, is correct (among them '30,000 years' and the units of speed, length and time; WGS 84 is shown on screen only). Deguen, Lasbleis and Phobos, also in that list, are not spoken in script v7.7: the two authors' names are shown on screen instead (R-E6). | as row 2 | NAMED CHANGE WITH AUTHORITY |
| 9a | es09 must_show 1, the printed line | The plain text line 'Earth's field comes from its fast spin together with a core of molten iron and nickel', not set as a quotation and with no speaker named, and a cross-section inset captioned 'schematic, not to scale', then the cross-section with spin arrow, liquid iron and convection columns along the axis | The plain text line 'Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of our magnetic field', not set as a quotation and with no speaker named, and a cross-section inset captioned 'schematic, not to scale', then the cross-section with spin arrow, liquid iron and convection columns along the axis | section X: "Reviewer's line (Recommended)" | NAMED CHANGE WITH AUTHORITY |
| 9b | es09 must_show 1, added clause | (absent) | and the picture of shots 37 and 38 shows what that line says, in the order the narration says it and as cause and effect, not as labels laid over an unchanged picture: (1) first the flow: the liquid outer core of the cross-section drawn as liquid, set apart from the inner core, with motion that can be seen inside it; (2) then the electric currents: drawn in the outer core, where the flow is, labelled 'electric currents', and appearing only after the flow is seen moving; (3) then the field: named by the label 'magnetic field', appearing only after the currents; each of the three comes in at the words that name it, under the plan's cue rule, none comes in before the one it follows, and the flow and the currents are still on screen when the field is named; the field is shown by its label and by no field lines (must_not_show item 0 of this scene is unchanged); across the cut from shot 37 to shot 38 the outer core stays liquid and moving, so shot 38 does not open on an empty or a still core (owner, 22 December 2026, docs/media-studio/OWNER_AMENDMENTS_20261222.md section V: 'Ensure visuals demonstrate the explanation instead of simply decorating the narration.'; the line is the wording the owner chose with 'Reviewer's line (Recommended)', section X) | section V: "Ensure visuals demonstrate the explanation instead of simply decorating the narration." (none needed to tighten) | TIGHTENING |
| 10 | es09 must_not_show 3 | A claim that rotation alone creates the field (the line names the spin and the molten core together) | A claim that rotation alone creates the field (the line names the flow in the liquid outer core and the electric currents it drives; what rotation does is said by the next sentence, on the columns) | section X: "Reviewer's line (Recommended)" | NAMED CHANGE WITH AUTHORITY (prohibition unchanged; its bracket described the old line) |
| 11a | es14 must_show 1, the bar | one bar 'about 2 ms' | one bar drawn to 1.3 on that axis and labelled 'about 1.3 ms' (the rounded figure the narration speaks) | section AI: "Longer line (Recommended)" | NAMED CHANGE WITH AUTHORITY |
| 11b | es14 must_show 1, the 1820 mark | the marks '2015' and 'since around 1820' | the mark '2015' | section AI: "Longer line (Recommended)"; the chosen sentence has no 1820 claim, and the record of section X says of the option chosen then: with the "since around 1820" claim dropped | NAMED CHANGE WITH AUTHORITY (a must-show removed, so a relaxation in form; it was a false claim and row 12 forbids it) |
| 11c | es14 must_show 1, added clauses | (absent; the axis and the zoom note are the same words in both) | and a source line for the bar, on screen from the frame the bar's label is complete to the shot's last frame, at no less than the 'Source and credit' size of look-spec-v1.md section 4, readable at 480 x 270 and never covered, which says that the figure comes from the measured record of Earth's rotation and that the full reference is in the description (the working string is 'source: measured record of Earth's rotation, Delta T series; full reference in the description'; the exact string is set in the shot spec and in the plan amendment that carries shot 60 under this version, and no later string may say less); under R-E5, which is unchanged, the line names no agency on screen; the bar is the average of the year 2015 alone: it carries no other year, and it is not joined to the per-century chart of shot 63 by an arrow, a sum or a shared axis; the mark '2015' stays for as long as the bar is on screen, and never only in the corner tag; the sentence the owner chose with 'Longer line (Recommended)' (docs/media-studio/OWNER_AMENDMENTS_20261222.md section AI) goes on to say that several years since then averaged slightly shorter, and anything drawn for those years is kept apart from the 2015 bar, uses only the values of ledger row F-44, names them as 2020 to 2025 and is never shown as the present day | section V: "Ensure visuals demonstrate the explanation instead of simply decorating the narration." (none needed to tighten) | TIGHTENING |
| 12 | es14 must_not_show 8 | (absent) | On shot 60: a bar labelled 'about 2 ms' or drawn to 2 on the axis, a timeline, a mark or any text for the year 1820 ('since around 1820'), or the text 'not exactly 86,400 s' (the 2015 figure is about 1.3 ms, and the film says nothing about since when the day had not equalled 86,400 s) | section AI: "Longer line (Recommended)" (none needed to tighten) | TIGHTENING |
| 13 | `notes[13]` | (absent; notes 0 to 12 equal) | the note "The two narration corrections (version 5)…", full text in the draft | explanation only; no test rests on it | NAMED CHANGE WITH AUTHORITY (bookkeeping; to be corrected, V5R-05) |
| 14 | `supersedes` | version 3, sha256 34192c2d…, its reason, at 2026-12-18T10:27:53Z | version 4, sha256 d1501cb7…, its reason, at 2026-12-22T10:03:28Z; `by` stays root | "Contract V5 independent disposition and freeze." (section AL) | NAMED CHANGE WITH AUTHORITY (bookkeeping) |
| 15 | `frozen` | the v4 freeze block (root, 2026-12-18T10:29:19Z) | (absent: draft) | "Contract V5 independent disposition and freeze." (section AL) | NAMED CHANGE WITH AUTHORITY (bookkeeping) |

The changes section 1 adds (es01, es02, es14 must_show 5, es15) are not in the draft. They would be **NAMED CHANGE WITHOUT AUTHORITY** until
the owner answers. With them the checker lists ten lines, not seven: R-CLASSES, R-A1, R-A2, R-A5, R-C4, es01, es02, es09, es14, es15. I
built that version in memory from this text: `validate_contract` finds no problem.

## 3. The request's boxes

**A.** Checked: v2, v3, v4 unmodified in git; `prove-check` says "frozen … no problem" for each. Checked: version 5, no `frozen`, supersedes v4's
content hash. Checked: maker's output equals the file (test) and my own diff agrees. Checked: fifteen paths, no other.

**B.**
- Scorecard, 14 gates, budget, 16 rejection criteria: checked, equal. 43 rows, 38 identical: checked.
- R-CLASSES: checked. Same measure; the new count makes nothing easier, since the row tests classes and not the number of words.
- R-A5: checked. F-18.5 left and F-43 joined; the test is per sentence of the two passages, so the list does not change its reach.
- es09 must_show 1: checked. All of v4's demands remain; motion is required for the flow, and a label alone cannot pass.
- es09 must_not_show 0 and 3: checked, prohibitions word for word.
- es14 must_show 1: checked. Conditions are checkable; three phrases need V5R-04.
- The 1820 mark: checked. must_not_show 8 catches any showing of the withdrawn claim by its year or by 'not exactly 86,400 s'. A relaxation in form only.
- es14 must_show 4 and must_not_show 1: checked, unchanged; the 2015 bar may not be joined to the per-century chart.
- The seven checker lines: checked, none is a lowered pass mark.
- "Changes not made" complete: checked. I found no other place where v5 passes what v4 failed, beyond the two sentences and the bar.

**C.**
- Script: **not met** as to "final" (V5R-07). Both sentences exact, no `UNVERIFIED` tag on a sentence. sha256 `c43fea7908e2a3b6bae604a26c39f3cc52ee5496a2373f628900686dd4fd07e0`.
- Checker: exits 0; 1,362 words, 77 tagged, 53 factual, S 16, D 23, P 12, M 2, 21 meta, 3 unknown. Equal to the row. `test_contract_v5.py` and `test_contract_v4.py`: 33 passed, none skipped.
- Date 22 December: checked. Ledger rows F-42, F-43, F-44 opened: checked. R-A5's rows match the tags: checked (test).
- Class settled as D: checked. R-A3: **not met** (V5R-03).
- Maker re-run and hashes: the contract's file hash equals the change record's (`374a0a12…69eb`). It must be re-run for V5R-01, 04 and 05.

**D.**
- Sections X and AI: checked; the answers are "Short line (Recommended)" and "Reviewer's line (Recommended)", then "Longer line (Recommended)", which replaces the first for 08:03. **The freeze must quote AI, not X, for that line.** The contract presents the sentences as option wording.
- Section V quotations: checked. The note claims no attestation, clearance or acceptance: checked.
- Fact check's hash: checked. 1.2562 rounds to 1.3, not to 2: checked.
- Independence: the fact check is **not** independent of the field line. The v6 review is the independent read of that line and of the 2015 figure. For the later-years wording, this read finds it SUPPORTED by F-44 and A2.22 (six years, 2020 by only 0.005 ms); I recomputed from the ledger and did not open the source. R-A7 and R-A5 on the whole script stay owed.
- "most": finding for the R-A5 reader: met by F-43's page (b), "the bulk of the field comes from the core", more exactly than by "Nearly all".
- No USGS or NOAA as source for these lines: checked (the note names them only as unread). No new personal name: checked.

**E. Recommendations.**
- Agency on screen: keep it off. Naming one needs a wider exception in R-E5 and es14, which is a relaxation needing the owner's words.
- Field lines: leave the ban. A label after visible flow and currents is enough for the row; whether it is enough for a viewer is for the whole-film review.
- `supersedes.by` root: right, once root adopts the file. Words available: X (field line), AI (day-length line), AL ("Contract V5 independent disposition and freeze."). None covers the tags; hence the request in the appendix.
- Plan amendment: **the freeze should wait for it** (V5R-02). It is short.

**F.**
- Reopens file: not complete. It also misses: `render/composite/README.md` lines 678 to 679 (old field sentence, v4), `render/vector/README.md` lines 270 and 987 and `templates.py` lines 925 to 926 (1820 mark), `sound/retime_cues.py` line 156 (the old cue table; the file already renames it from timing v6 on), `render/composite/tests/test_rev6.py` line 361 (pins `contract-v4.json` and timing v5), `flagship/earth-stops/open-questions.md` Q10, `release/chapters-v2.json` (binds contract v3), the acceptance field of WS-A1 in `WORKSTREAMS.json` (names contract v2), and shots 01 to 04 and 65. Historical reviews and dated records need no change.
- No v4 evidence carried over: checked for the clearance (HOLD) and `assembly/review-state.json`, which still lists only the **old** builds as accepted for 01, 02, 03, 04, 37, 38, 60 and 65. The eight new hashes must be entered before an assembly uses them.
- Code reading v4 changes only with the freeze: checked, not yet changed.

## 4. Not checked

Sound, playback at speed and a real phone; the Delta T, NASA and C04 sources at first hand; the clips frame by frame (I used the review's
measurements and stills); the R-A5 and R-A7 reads of the whole script; any right or clearance; the master; the wording of the credits card
against es15 must_show 2 (the accepted card's text, unchanged by the revision, which the clip review noted differs in wording).

## Appendix. DRAFT freeze request, for the integration owner. NOT SENT.

To be sent only after V5R-02, 04, 05 and 07 are done and the revised draft passes its tests.

> May I freeze version 5 of the Earth film's acceptance contract? Changes from version 4:
> 1. Day length (08:03): your longer line; the bar shows "about 1.3 ms" with a source line, and "about 2 ms" and "since around 1820" go, because they were wrong.
> 2. Magnetic field (04:51): your chosen line; the picture must now show flow, then currents, then the field.
> 3. The fact rows name script v7.7, its word and class counts and its sources, because it speaks those two lines.
> 4. Shot 60's corner tag reads "In 2015", not "Today", because the bar is a 2015 figure.
> 5. Shot 02 keeps "Today" until the ground stops and then has no tag, because "Case 1" would sit over a still-turning Earth.
> 6. Shots 03 and 04 are tagged "The question", not "Today"; "Earth held still" comes later in 03 and leaves 04, where two Earths turn.
> 7. The credits card has no corner tag, because it shows no Earth.
> Unchanged: 90 of 100 overall, 80 per cent in every mandatory dimension, no open high defect, every hard gate, no regression, exact provenance.
> This does not accept the film, clear any rights or permit publication. One evidence rule for the day-length figures is still open and stays required.
> If you agree, please answer: "Approved: freeze contract v5 with changes 1 to 7."

# Re-read of the fixes (22 December 2026, third revision of the draft)

Same reader, same limits. Read: `contract-v5.json` sha256 `fd26166f2b058c340825c3e75306e759b405ad3d1ef585be3719d41ca4ad9bfe`, the change record
`e8cf1c82…7a5d`, plan amendment 11 `197e1a15…9f563`, `sources.md` pass 13, the two new `decisions.jsonl` rows and the script status file.

## Verdict: READY FOR THE OWNER'S FREEZE WORDS

No P0 or P1 is open against the contract text. One sentence should go into note 13 before the freeze command runs (V5R-07 below). It
changes no row, so it does not hold up the question to the owner. The freeze request in the first appendix is replaced by the one below.

**Run by me:** the compare script exits 0 with scorecard, gates, budget and rejection criteria all equal and 38 rows identical. The v5 and v4
tests: 36 passed. `prove-check` 5: draft, ten named changes and nothing else. `prove-check` 4: frozen, no problem. v2, v3 and v4 have the
hashes of the first read. My own comparison finds 21 places, with no change beyond the first read's fifteen and the six rows
awaiting the owner. The script checker exits 0.

| Finding | Class | What I found |
|---|---|---|
| V5R-01 | **FIXED** in the draft; authority awaited | Five of the six rows are my wording exactly; es02 must_show 0 has the principal's one second. The six are marked as resting on no owner words. |
| V5R-02 | **FIXED** | See "Plan amendment 11". |
| V5R-03 | **FIXED** for F-42 and F-44 | See "R-A3". |
| V5R-04 | **FIXED** | Both replacements are in, word for word. |
| V5R-05 | **FIXED** | Note 13 and `supersedes.reason` say truthfully what was and was not read. |
| V5R-06 | **FIXED** on paper; the master is **UNTESTED** | The recount is in amendment 11 as a paper count. |
| V5R-07 | **OPEN**, P2, one sentence | See "The script's title". |
| V5R-08 | **FIXED** | No loosening of R-A3 is offered. |
| V5R-09 | **FIXED** | The stale texts now match the draft. One new counting slip: V5R-13. |
| V5R-10 | **OPEN**, P3 | The read request and the reopens file are unchanged. The omissions I listed under part F still apply to the reopens file. |
| V5R-11, V5R-12 | **UNTESTED**, P3 | For the whole-film review with sound. No new build. |
| V5R-13 (new) | **OPEN**, P3 | The change record says "nine scene items" and "Sixteen are content", with "five paths" of bookkeeping. It is ten scene items (es01 1, es02 2, es09 2, es14 3, es15 2), 17 content and 4 bookkeeping. The total, 21, is right. "Six of the nine" should be six of the ten. |

Nothing REGRESSED.

**The one-second ruling: accepted.** I measured the star area at the left of the accepted shot 03 frame by frame. The last pixel change is into
frame 130 and there is none from 131 on; by frame 120 the change is already small. So the build's count is the exact one and the clip
review's is the point where a viewer stops seeing drift. The caption is whole at 140, 0.4 s after the first and 0.8 s after the second. One
second passes both and is still stricter than v4, which has no limit.

**Plan amendment 11.** es14 must_not_show 3 is unchanged and names the numbers section of the main plan. Amendment 11 replaces rows in that
section, as amendment 9 did, and note 13 names it by hash and says it does so. Every figure I saw on the accepted shot 60 (0 to 3, about 1.3 ms,
86,400 s, 2015, 2020 to 2025) is now listed, so the row passes. Nothing else became permitted: the new rows are tied to shot 60,
"about 2 ms" and 1820 leave the table, no other shot's plan row uses 86,400 s, and the two new tags are tied to their shots. Its seven
start frames and lengths equal timing v7. I did not check every cue frame in its table 2.

**R-A3.** The words are **MET for F-42 and F-44**, by "a recorded exception approved by the principal". The exception is in the register and in
`decisions.jsonl`, with the same text. It is truthful: it says there is one first-hand institution, that its two products are not independent,
that C04 is second-hand and overlaps, that no second independent first-hand source is on file, and that NASA's figure differs and why
it is not followed. It is complete for these two rows and limited to them. I recomputed F-45 from the kept file: the hash and all eleven annual
means are as recorded, and 2020 to 2025 are each below zero. I can confirm that the approval is recorded, not who typed it. Two limits:
this is my read of three register rows, **not** the register review R-A3 asks for, so the row as a whole stays unproven; and 2020 is below
zero by only 0.004 to 0.005 ms, which F-44 says.

**The script's title.** The status file is truthful, but the contract note names it without a hash, does not give the script's hash, and does
not say why a frozen contract names a script titled PROPOSED. A frozen note cannot be corrected later. Exact sentence for note 13, in place of
"The status of the script's five separate decisions is …":

> The narration text of this version is script-v7.7.md with sha256 c43fea7908e2a3b6bae604a26c39f3cc52ee5496a2373f628900686dd4fd07e0; that file's title and front matter still call it PROPOSED because other records bind its bytes, and its status is the one in docs/media-studio/flagship/earth-stops/script-v7.7-status-20261222.md (sha256 2f4c0418eb4f189273d01feba8d7f73e6a8a417c80ca4b56d7fa1bcc2fcb03db): adopted as the text this version is written against, with factual verification of the whole script (R-A5, R-A7), originality, ownership and legal clearance still open.

With that sentence the title is no obstacle.

**The owner's answer has to name the tags.** Note 13 says the six rows rest only on "an owner quotation in this file's own frozen block
that names them". "Changes 1 to 7" alone names nothing once the question is out of sight. The reply line below therefore names them, and the
freeze should quote the reply together with the numbered question.

**Not checked in this re-read:** the first-read list still stands (sound, playback, a real phone, first-hand sources, the master, rights, the
R-A5 and R-A7 reads). I did not run a trial freeze or check that shot 65's dissolve uses the plate files amendment 11 names.

## Final DRAFT of the freeze request, for the integration owner. NOT SENT.

> May I freeze version 5 of the Earth film's acceptance contract? Changes from version 4:
> 1. Day length (08:03): your longer line; the bar shows "about 1.3 ms" with a source line; "about 2 ms" and "since around 1820" go, because the measurements do not support them.
> 2. Magnetic field (04:51): your chosen line; the picture must now show flow, then currents, then the field.
> 3. The fact rows name script v7.7, its counts and its sources, because it speaks those two lines.
> 4. Shot 60's corner tag reads "In 2015", not "Today", because the bar is a 2015 figure.
> 5. Shot 02 keeps "Today" until the ground stops, then has no tag, because "Case 1" would sit over a still-turning Earth.
> 6. Shots 03 and 04 are tagged "The question", not "Today". "Earth held still" appears in shot 03 within one second of the sky stopping, and not in shot 04, where two Earths turn.
> 7. The credits card (shot 65) has no corner tag, because it shows no Earth.
> Unchanged: 90 of 100 overall, 80 per cent in every mandatory dimension, no open high defect, every hard gate, no regression, exact provenance.
> This does not accept the film, clear any rights or permit publication.
> If you agree, please answer: "Approved: freeze contract v5 with changes 1 to 7, including the new corner tags on shots 02, 03, 04, 60 and 65 and the 'Earth held still' caption on shot 03 only."
