# Independent review: S41 of script v7.3, plan amendment 2, contract v2 draft (17 December 2026)

Reader: independent reviewer; wrote none of the files reviewed. Read only, except this file. No paid or provider call.

## Verdicts

- Part 1 (S41): SUPPORTED (two low notes, no wording change required)
- Part 2 (plan amendment 2): ACCEPT WITH CHANGES (0 high, 3 medium, 3 low)
- Part 3 (contract v2 draft): ACCEPT WITH CHANGES (1 high, 2 medium, 3 low); fix finding 9 before the freeze

Opened or run: the NOAA page (HTTP 200 through the session proxy); `check-script-v7.3.py` (exit 0); `prove.validate_contract`
on v2 (returns `[]`). Not opened: nothing the brief named. Cue and word checks were made by my own script in the scratchpad,
not by `check-manifest.py` (which still checks against script v7).

## Part 1: S41 "The textbook picture is that, without rotation, air would simply flow back and forth between the equator and the poles." [F-17.4, S]

Page `https://oceanservice.noaa.gov/education/tutorial_currents/04currents1.html`, read 17 December 2026. Caption: "If the Earth
did not rotate on its axis, the atmosphere would only circulate between the poles and the equator in a simple back-and-forth
pattern." Body: "If the Earth did not rotate and remained stationary, the atmosphere would circulate between the poles (high
pressure areas) and the equator (a low pressure area) in a simple back-and-forth pattern." Body credit: "(Ross, 1995)". The page
contains neither "textbook" nor any word beginning "heat".

(a) No more, no less. "without rotation" = "did not rotate"; "air" = "the atmosphere"; "simply ... back and forth" folds "only" and
"simple back-and-forth pattern"; both ends kept (order swapped, no change in meaning). Nothing added: no direction, speed, heating
or pressure claim. One loss: "circulate" (a loop) becomes "flow back and forth", which a listener could hear as sloshing in time;
the page's own "back-and-forth pattern" has the same ambiguity, so it is not a misstatement (finding 1).
(b) "The textbook picture" is fair: an education tutorial crediting a textbook, presenting the standard simplified non-rotating
case. No source is named in speech.
(c) Class S on F-17.4 alone carries it: the sentence reports what the simplified picture says, and the page says it. The row's
claim cell ("NOAA's textbook picture") and note ("uniform heating") are stale; the pass-8 defect line near sources.md line 408
records it. S41 makes no heating claim, so the defect does not reach it (finding 2).
(d) The pair reads correctly: "That is a picture of..." points back at "The textbook picture". S42's "heated as ours is today" is
now plainly the narrator's scope note, no longer hearable as NOAA's words; the page's pole-high / equator-low labels are
consistent with today's equator-warm heating.
(e) Longest run shared with the page: 3 words ("back and forth"). No run of 4 or more.

Verdict S41: SUPPORTED. Failing words: none. Optional, only to remove the sloshing reading: "The textbook picture is that, without
rotation, air would simply circulate between the equator and the poles." (longest shared run still 3; checked).
For the recording: `production/audiovisual/earth-stops/voice/passages-v4.json` carries the v7.3 wording; `passages-v3.json` still
carries v7.2 ("NOAA's textbook picture ... in its words"). Record from v4 only.

## Part 2: plan amendment 2 (`direction-manifest-v4-amendment-2.md`)

Checked by script: plan v4 table-2 cues for all 65 shots against the v7.3 words of each shot's span (v7 numbers mapped: S34 to
v7.3 S34-S36, later +2). Result: 16 plan cues in 8 shots are no longer spoken (25, 30, 33, 35, 37, 48, 55, 61), exactly the
amendment's count; every other shot's cues are spoken and in order. Every cue the amendment adds (10, 25, 30, 33, 35, 37, 55, 61)
is spoken in that shot's v7.3 words and in spoken order. Word counts "v7 to v7.3" match for all twelve rows. Agency strings in
plan v4: shots 10, 25 (cue only), 30, 33, 34, 37, 60, 61 and the end card 65; all but 65 are covered, 65 is the kept credit.
Phobos: shot 48 only, covered. Amendment 1 adds no agency string. No missed shot on screen.
Numbers (item 6): none added, dropped or changed; '100 m/s', '2015' and every figure keep their values.
Shot 37 (item 5): "Earth's field: fast spin together with a core of molten iron and nickel" is carried by F-18.5 (NASA: "rapid
rotation and molten nickel-iron core give rise to a magnetic field") as a joint cause; F-18.3 lists rotation as one of three
requisites, so it is consistent. Supported as written (finding 6 is wording only).

## Part 3: contract v2 draft against v1

Every difference (JSON diff): `version` 1 to 2; `frozen` removed; `supersedes` added; `audience.source`; `journey[5]` (NOAA's
dropped); notes [2], [4], [7] extended and note [9] added; R-CLASSES threshold and procedure, R-A1 and R-A2 procedures (checker
name); R-A5 threshold (row list and paraphrase clause); scenes [2] (shot 10 label, wind-speed wording, agency rule added),
[6] (shot 30 '(NASA)' dropped, agency rule), [7] (expectation, shot 33, 34, 35 strings, two must_not_show added), [8] (shot 37
line, field claim wording, agency rule), [9] (Phobos inset removed, Phobos ban added), [12] (shot 55), [13] (shot 60, 61,
agency rule). Nothing else: no gate, budget, scorecard weight, rejection criterion or threshold figure differs.
Strings (item 3): every amendment string is in v2 character for character, except the cue-only short form 'fastest wind listed:
100 m/s', which v1 did not quote either. R-CLASSES counts (item 4): 1,362 words, 77 sentences, 53 factual (S 17, D 22, P 12,
M 2), 21 meta, 3 unknown: equal to the checker's output. `validate_contract` (item 6): `[]` for v2 (and for v1).

## Findings

1. Low. `script-v7.3.md` S41, "flow back and forth": loses "circulate" (a loop). Keep, or use the optional wording in Part 1.
2. Low. `sources.md` row F-17.4: claim cell "NOAA's textbook picture" and note "uniform heating" stale in place (defect recorded near
   line 408). No effect on S41; point the row at the defect line at the next register pass.
3. Medium. Amendment 2, shot 33: label `textbook picture: no rotation, equator heated as today` and the heat band 'heated as today'
   land together on `[textbook]`, word 2 of S41, before any heating is spoken. Placed on the textbook cell, the label reads as a
   condition of the textbook picture; the page states none (sources.md near line 408: the clause "is the narrator's, not
   NOAA's"). This puts back on screen what C26 took out of the speech. Do: label `textbook picture: no rotation`; drop the heat
   band from shot 33, or show it only under S42 in shot 34. Change the same words in contract-v2 scenes[7] must_show[0] and
   must_not_show[0].
4. Medium. Amendment 2, shot 34: `The textbook picture assumes heating as today`: "assumes" again gives the textbook an assumption
   it does not state. S42 is the film's own reading. Do: `a picture of a planet heated as ours is today` (S42's words), struck,
   then 'a day that lasts a year: not that picture'. Same change in contract-v2 scenes[7] must_show[1].
5. Medium. Amendment 2, shot 35: "a plain disc with unlabelled latitude bands". The bands draw "wind belts", the very words the
   v7.2 read found not carried (review-v7.2.md M3, S43 PARTLY): F-17.4 says rotating air is deflected into curved paths; P-04 says
   Coriolis influences large-scale winds; neither says winds form latitude bands. Unlabelled and tagged 'schematic' they add no
   name or number, but a band count at 30/60 degrees would draw the three-cell model, which no opened row carries. Do: either
   drop the bands (disc plus turn arrow plus the line), or fix in the plan and contract that the bands are evenly spaced, not
   three per hemisphere and not at 30/60 degrees, and on `[change]` dim but do not vanish (a vanishing band says what replaces
   the pattern, which P-04's step says is not claimed). Also accepting S43 as PARTLY stays the owner's open item.
6. Low. Amendment 2, shot 37: the line has no verb ("Earth's field: fast spin together with...") and can read as "the field is
   fast spin". Do: `Earth's field comes from fast spin together with a core of molten iron and nickel`, or the spoken sentence.
7. Low. Amendment 2 "Why", point 2 and the intro: "Fourteen sentences changed against script v7": my count is 11 v7 sentences
   (13 v7.3 sentences, since S34 became three). Correct the figure. Plan v4 internal text still quotes old words (table 1
   "Line" column for shots 33, 35, 37, 60, 61; moving-clip table line 278 "Earth's rapid rotation"); not on screen; note it.
8. Low. Amendment 2, shot 61: the caption 'individual days vary, size not shown' lands on `[cannot]` ("cannot be forecast
   exactly"); acceptable (F-23), but 'single days vary, size not shown' would follow the spoken words.
9. High. `contract-v2.json` R-A5 threshold: "a source statement (quoted, or paraphrased with the paraphrase checked against the
   opened row by an independent reader)". This is a lowering: "checked" is met by any check, whatever it finds. S43, read by an
   independent reader and found PARTLY (review-v7.2.md M3), would satisfy the words as written; under v1 ("is a source statement
   as quoted") it could not. Do: "is a source statement, quoted, or paraphrased where an independent reader has found the
   paraphrase SUPPORTED by the opened row, saying no more and no less than its quoted words (the reader's record named in the
   evidence)". The note [9] sentence "No threshold figure ... is changed" and `supersedes.reason` "No threshold is lowered"
   must then stay true; as drafted they are not.
10. Medium. `contract-v2.json` scenes[6] must_show[1] still quotes the day bar 'about 29.5 of our days'. Amendment 1 item 4 says shot
   30 "must read "29.5 Earth days" (not "of ours")"; the built spec `docs/media-studio/render/vector/shots/shot-30.json` says
   'about 29.5 Earth days'; v7.3 speaks "Earth days". Carried from v1, but v2 is where to fix it. Do: 'about 29.5 Earth days'.
11. Medium. `contract-v2.json`: the agency rule ("An on-screen string that names an agency as the speaker or owner...") is added to
   scenes [2], [6], [7], [8], [13] only. The amendment's rule covers every on-screen string; scenes [0], [1], [3], [4], [5], [9],
   [10], [11], [12], [14] lack it. Do: make it one mandatory requirement (with the imagery-credit exception), or add it to every
   scene.
12. Low. `contract-v2.json` requirement on pronunciation ("among them Phobos, Deguen and Lasbleis..."): Phobos is no longer spoken
   in v7.3 (and `voice/audition-plan.md` section 4 lists it for S57 shot 48). Do: drop "Phobos" from the example list, or say it
   is not spoken in v7.3.
13. Low. `contract-v2.json` note [9] says it lists the changes "in full" but omits the edits to notes [2], [4], [7] and the new
   agency rule and must_not_show items as such ("scene items named in the note above" covers them only loosely);
   `supersedes.reason` names "the re-recorded narration", which no field of v2 identifies (no file, take set or timing version).
   Do: name the edits and the narration take set (and timing version) in the note.
14. Low. `contract-v2.json` scenes[7]: nothing says how shot 35 ends; with finding 5, add "the bands dim but stay visible".

Counts: high 1 (9); medium 5 (3, 4, 5, 10, 11); low 8 (1, 2, 6, 7, 8, 12, 13, 14).
