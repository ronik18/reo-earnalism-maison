# Earth flagship: independent review of the revised clips for shots 37, 38, 01 to 04 and 65 (22 December 2026)

Reviewer: an independent agent that made none of these clips. The pictures were judged first; the contract, the timing
and the earlier reviews were read after that, and the two makers' records last. **This is a clip review. ACCEPT AS A CLIP
means only "fit to go into the timeline owner's cut for whole-film review". Nothing here accepts a shot, a passage or the
film**, and the reviewer decides no contract question. Shot 60 was outside this review (its sentence changed again).

## 1. Verdicts

| Shot | Build (sha256, frames) | Verdict | Why, in one line |
|---|---|---|---|
| 37 | `744e0d45…`, 191 | **FIX FIRST** | The causal order is right and reads at full size; at phone size the flow cannot be seen, and the ring is drawn wrongly round the inner core (RV-01, RV-02). |
| 38 | `8a52e0fc…`, 131 | **ACCEPT AS A CLIP** | Opens on a liquid, moving core as the cut needs; lows only, all inherited. |
| 01 | `65a0a7a3…`, 251 (one build, both variants) | **ACCEPT AS A CLIP** | Lows only; one lane-rule departure for its owner (RV-11). |
| 02 | A `76c28ef3…`, B `60a959e4…`, 107 | **FIX FIRST** (one cue) | "(arrows: schematic)" stands 16 frames (RV-13). Variant B also mislabels the turning Earth for 1.4 s (RV-14). |
| 03 | A `4ec416dd…`, B `58fab88e…`, 221 | A: **ACCEPT AS A CLIP**. B: not for the cut | B keeps "Today" on an Earth the same frame calls "held still" (RV-17). |
| 04 | A `f65e11f2…`, B `3312b934…`, 218 | A: **ACCEPT AS A CLIP**. B: not for the cut | B puts "Today" over three hypothetical cases (RV-23). A has one motion item for a person (RV-20). |
| 65 | A `dd8477ee…`, B `70f2e496…`, 192 | A: **ACCEPT AS A CLIP**. B: not for the cut | B keeps "Today" on the credits card (RV-24). |

Every "A" verdict depends on a contract decision that is not the reviewer's (section 6): variant A departs from frozen
contract v4. No clip is REJECT.

## 2. What was checked, and how

- **Integrity, all eleven files: pass.** sha256 equals the manifest, the decoded frame count equals the manifest, no decode
  error. Shot 37 and shots 01 to 04: ProRes 422 HQ, 10 bit, 1920x1080, 24 fps, bt709. Shots 38 and 65: H.264 High, 8 bit.
- **Looked at:** every 6th frame and the first and last 12 frames of every clip at full size and at 480x270; a half-second
  strip of each clip; every frame of the windows named in the findings. Variants A and B were differenced pixel by pixel:
  shots 02 to 04 differ only inside the tag box; shot 65 differs only in the tag.
- **Measured on every decoded frame:** mean luma and its steps, frame-to-frame difference (flicker), on and off frames of
  each text block, planet and sky motion by block matching, the cut steps against the neighbours' boundary frames.
- **Neighbours used, each verified by hash against the review state:** shot 36 `cd49a049…`, shot 39 `e7a0fac9…`, shot 05
  `b018d7b6…`, shot 64 `cd3713ea…`; and for comparison the accepted shot 04 `fe711c87…`, shot 38 `30f32963…` and card
  `818ba268…`.
- **Not changed:** no tracked file. One accepted neighbour folder (shot 05) was fetched again from the private media
  store into the checkout's untracked media folder to measure a cut; its hash matches. No paid call. Nothing committed.
- **Bias, stated:** the task brief named the corrected sentence and the finding ids before the blind pass. The first-viewer
  review, both contracts' scene rows and the makers' records were opened only after the blind notes were written.
- Crops named below are in the review's scratch folder, not in the repository.

## 3. Blind viewing, shot by shot (written before any note was read)

**Shot 37 (7.96 s).** A fully lit Earth turns in the middle of the frame, tag "Today". Left: "rendered from satellite
data, not a live view or a photograph" (10 words, whole shot). Right, from the first frame: the whole spoken sentence in
seven short right-aligned lines (19 words, 191 frames, on screen before it is spoken), and under it a small panel
"schematic, not to scale" with a cut-away about 224 px across. In the panel: the middle band goes from dull to bright orange
(frames 3 to 13); white dashes drift up and down in it (from about 27, whole by 36); a teal ring is drawn round the cream
centre (80 to 95) with a leader and "electric currents" (whole 87 to 190, 104 frames); a small arrow and "magnetic field"
(whole 155 to 190, 36 frames). What I understood: something in the Earth's core flows, a ring of current appears, and that
gives the magnetic field. What I did not see: a magnetic field. It is a word at the end of a chain of labels.

**Shot 38 (5.46 s).** The same cut-away, large, on a dark grained ground; the orange band streams from the first frame. A
spin arrow over the top (about 18 to 32), "liquid iron" with a leader (whole from 64), "columns" and "axis" (whole from
82), six blue up and down arrows. Clear and calm. The outer red band looks as hot and molten as the one called liquid.

**Shot 01 (10.46 s).** A large Earth turning; the title stands large for 2.5 s, then folds into a two-line boxed bar at the
top left (frames 64 to 67) and stays. "you" with a dot on the equator (18 to 69). Then an arrow and "1,674 km/h" (81 to
159), "time-lapse: about 1,400 times real speed" (81 to 197), two grey disclosures at the right (72 to 250), then "air
moves with you" (172 to 250) and "sea moves with you (schematic)" with three blue arrows (210 to 250). I understood: I am
on that dot, moving east very fast, and the air and sea move with me. Frames 66 to 82 are busy: five things change.

**Shot 02 (4.46 s).** The same picture goes on without a visible cut. The ground stops between frames 30 and 36; the
clouds keep sliding east to the last frame. A panel at the left shows a stick figure sliding east over a ruler that has
stopped. "ground: stopped" (36 to 106), "air and sea: still moving east" (70 to 106), "(arrows: schematic)" (91 to 106).
This is the best idea in the passage and it reads. In variant B the tag already says "Case 1: the ground stops" while the
Earth is still turning.

**Shot 03 (9.21 s).** The same Earth, now frozen, clouds too. Stars come up behind it. A small dial "turning against the
stars" (59 to 127), a struck-through Sun "not the Sun" (115 to 160), then a box "Earth held still for the question" (140 to
220) that takes "gravity: left alone", "the Moon: left alone", "our orbit: left alone" (184 to 220). In the frames I saw
the stars as a backdrop that fades in; I did not register that they drift and stop until I measured it (RV-18).

**Shot 04 (9.08 s).** Cut to black with only the tag; three ring outlines and "Three cases"; then three small Earths arrive
left to right, each with its tile: one whose ground stops while clouds drift, one whose arrow shrinks as it slows, one that
does not move. Two grey credit lines under the tiles. I could name the three cases from the tiles alone.

**Shot 65 (8.0 s).** Shot 64's Earth dissolves over half a second into a card: "Earnalism" and five centred credit lines;
the last half second fades to black. Calm, and the right way to end. The card is a lot to read.

## 4. Measurements

**Text dwell (full strength, frames at 24 a second).**

| Shot | Text | Full frames | Seconds | Note |
|---|---|---|---|---|
| 37 | the printed sentence, 19 words | 191 | 7.96 | from frame 0 |
| 37 | "electric currents" | 104 | 4.33 | ring whole from 95 |
| 37 | "magnetic field" | 36 | 1.50 | whole at 155; the word starts at 164 |
| 38 | "liquid iron" / "columns", "axis" | 67 / 49 | 2.8 / 2.0 | "axis" 27 frames ahead of its word |
| 01 | large title / "you" | 60 / 52 | 2.5 / 2.17 | earlier build: "you" 27 |
| 01 | time-lapse label | 117 | 4.88 | the Earth turns at that rate for all 251 frames |
| 01 | "sea moves with you (schematic)" | 41 | 1.71 | carried about 10 frames into shot 02 |
| 02 | "ground: stopped" | 71 | 2.96 | |
| 02 | "air and sea: still moving east" | 37 | 1.54 | six words; the point of the hook |
| 02 | "(arrows: schematic)" | **16** | **0.67** | cannot be read |
| 03 | dial label / "not the Sun" | 68 / 46 | 2.8 / 1.9 | earlier build: about 22 |
| 03 | "our orbit: left alone" | 37 | 1.54 | |
| 04 | "Three cases" / all three tiles together | 52 / 81 | 2.2 / 3.4 | |
| 65 | all five credit lines, 49 words | 171 | 7.1 | frames 10 to 180; about 7 words a second |

Smallest text everywhere: about 33 px x-height band at 1080 (about 8 px at 480 wide), above the contract's 'Source and
credit' size, inside the title-safe area (left edge at 100 px or more, right text edge at 1820, bottom at 926).

**Motion.** Shot 37: the planet moves 2.54 px a frame at the disc's centre on every frame (standard deviation 0.026), no
vertical drift, no repeated frame. Shot 01: about 2.7 px a frame, continuous into shot 02, where the ground stops at about
frame 34 and the clouds go on at 2.75 px a frame to the end. Shot 03: the planet and clouds do not move; the stars move 7 px
a frame to the right (frames 12 to 60), 3 px at frame 80, 1 px at frame 100, and are at rest by frame 120. Shot 38: the
outer core's frame-to-frame difference is 17.0 from frame 0 (grain elsewhere: 3.6). Shot 65: under the dissolve the Earth
keeps turning (17 px over frames 0 to 10), so no frozen Earth stands under the last sentence.

**Flicker, banding, damage.** No luma step above 0.6 inside any clip except the title fold in shot 01 (+1.39 at frame 67)
and the designed fades. No flicker spike. The grain of shots 38 and 65 moves like the accepted shot 39's (same house
ground). Faint banding on shot 01's night-side ocean shows only at six times gain through an 8-bit decode: not a finding;
the 10-bit signal was not inspected on a 10-bit display. No block damage seen.

**Cuts (last frame to first frame, mean luma of 255).**

| Cut | Step | What changes |
|---|---|---|
| 36 to 37 | 11.4 to 46.3, **+34.9** | dark pole-on globe, "Case 3" to lit full disc, "Today". Brightest pixels do not rise (99th percentile 239 to 222). Crop `CUT-36-to-37.png`. |
| 37 to 38 | 42.6 to 15.4, -27.2 | lit planet to dark diagram; the inset's core becomes the big core, liquid orange on both sides. `CUT-37-to-38.png`. |
| 38 to 39 | 19.2 to 18.8, -0.4 | |
| 01 to 02 (A) | 0.0 | identical frame; B: +1.3, the tag changes on the cut. `CUT-A01-to-B02.png`. |
| 02 to 03 | A -5.8, B -7.1 | same globe pose; clouds freeze, overlays go. |
| 03 to 04 | -27.0 | to a nearly black frame (luma 1.0) for about six frames. `CUT-A03-to-A04-f0-12.png`. |
| 04 to 05 | +38.5 | accepted shot 04 gave +35.7 against the same shot 05. |
| 64 to 65 | -0.5 | the dissolve's first frame continues shot 64. |

## 5. Shot 37: the five questions

1. **Is the causal chain readable in silence?** At full size, yes, in the right order: liquid (3 to 13), flow (27 to 36),
   currents (80 to 95), field (147 to 155), each after the one before, flow and ring still moving when the field is named.
   But only the last two links have words in the picture; "liquid iron" and "flowing" are a colour change and small
   dashes, and a viewer gets them from the printed sentence. At 480 px wide the dashes are about 1 px by 5 px and
   cannot be seen, so the chain on a phone is: glowing core, teal ring "electric currents", "magnetic field". The flow, the
   first cause, is lost. No cold viewer was used: that test is UNTESTED.
2. **Is the inset big enough at phone size?** No. The cut-away is 56 px across at 480 wide; the ring is a small teal
   ellipse; the dashes vanish. Crops `RV-s37-phone-f0190.png`, `RV-s37-phone-right-4x.png`.
3. **Does the spin read as one continuous Earth?** By measurement yes (constant rate, no held or repeated frame, no step).
   I measured every frame; I did not watch it play.
4. **Does "most of" appear truthfully?** Yes. "most of our magnetic field" is in the printed sentence on every frame; no
   string says "all"; the two labels claim nothing stronger than the sentence.
5. **Is the +35 step at 36 to 37 a flash?** INSUFFICIENT EVIDENCE. It is a cut from a dark picture to a bright one with no
   white frame and no rise in peak brightness, and it is smaller than the accepted 04 to 05 step. Whether it flashes in a
   dark room is for a person watching at speed. Not a pass.

## 6. Variant A or B, and the contract

**Variant A serves the viewer better in every shot where the two differ.** Variant B, which follows the frozen wording,
puts a tag on screen that the picture contradicts:

- shot 02: "Case 1: the ground stops" for frames 0 to about 33 while the ground is still turning and "air moves with you"
  still stands (and before any case has been introduced);
- shot 03: "Today" beside the box "Earth held still for the question";
- shot 04: "Today" over three hypothetical Earths, each with its own case tile;
- shot 65: "Today" on a page of credits.

Frozen contract v4 fixes those tags (es01, es02, es15), and its own scenes also forbid "a corner tag that names a case
other than the one the picture shows". On these four shots the two rules pull against each other, so the question is worth
putting to the owner as one contract change. What variant A departs from, for whoever writes the new contract version:

1. es01: shot 02's tag 'Case 1: the ground stops' (A carries 'Today' to the stop, then no tag for frames 35 to 106);
2. es02: 'Today' on shots 03 and 04 (A: 'The question'; no tag on shot 03's frames 0 to 3);
3. es15: 'Today' on shot 65, and "a shot with no corner tag" (A: none on the card);
4. both variants: es02's caption 'Earth held still for the question' is late in shot 03 (from frame 140) and absent from
   shot 04; the question bar leaves at the stop; shot 04 can no longer count as plate seconds (R-D4 needs recounting).

The reviewer recommends A and does not decide it. If B is kept, RV-14 has to be fixed in it.

## 7. Earlier findings, classed

| Finding | Class | Evidence |
|---|---|---|
| **E3** (high): field passage never explains | **OPEN, narrowed** | FIXED: currents are named and drawn (shot 37 frames 80 to 190); the pointer to the empty limb is gone; the order is flow, currents, field. OPEN: the field is still only a word (field lines are forbidden by es09, a contract decision); the printed sentence stays (the contract requires it); the demonstration fails at phone size (RV-01). UNTESTED: the cold-viewer answer. |
| **E4** (high): frozen Earth, "Today" against "held still", cases as a list | **A: FIXED. B: OPEN** | A: tag 'The question'; a turning sky behind the still Earth; three Earths arriving on their words and held 3.4 s. The longest stretch with no change in shot 03 is under 4 s only if the sky and the text arrivals count as the picture; the Earth itself is still for all 221 frames. B: the tag contradiction stays (RV-17, RV-23). UNTESTED: a cold viewer naming the cases; whether the sky's turn is seen (RV-18). |
| **E12** (medium): crowded hook | **A: FIXED in the main, three parts OPEN. B: OPEN** | FIXED: no 'Case 1' tag (A); the bar leaves at the stop; the leader is gone; "you" 52 full frames (was 27); disclosures arrive at frame 72, after the title folds; the figure is 168 px tall, readable at 480 wide, on screen from about frame 17, before "stops" (frame 31). OPEN: "at most three text blocks" by a viewer's count (RV-12); two disclosure blocks in shot 02 where one was asked; the inset is 24 per cent of the width, not a third. UNTESTED: a viewer predicting what moves next. |
| **E16** (medium): hard cut to credits, tag on, abrupt end | **A: FIXED. B: OPEN on the tag** | 12-frame dissolve, 12-frame fade to black (last frame luma 0), no tag (A). The card's five lines are word for word the accepted card's (`RV-s65-accepted-vs-A-vs-B-f96.png`), full for 171 frames against 140 asked. UNTESTED: the sound tail. |
| **E23** (low): Moon in step at the end | **OPEN** | not attempted (maker's own report); shot 64 unchanged. |
| **E6**, **E7** (medium): shots 39 and 41 | **OPEN** | not part of these clips; nothing changed. |
| **E6R-18** (low): beats close to the cuts | **UNTESTED** | as built: shot 37's core lights on frames 3 to 13; shot 38's spin arrow on 18 to 32. Needs a person at speed. |
| **E6R-19** (low): field label before its word | **OPEN, unchanged** | first at 147, whole at 155, word at 164. Its effect with the sound is UNTESTED. |
| **R37-01** (medium, accepted build): inset contradicts shot 38 across the cut | **FIXED** | outer core liquid orange and moving on both sides of the cut. Residue: the ring and dashes vanish at the cut (RV-05, low). |
| Dwell notes of the v6 review | mixed | FIXED: "you" 27 to 52; time-lapse label 49 to 117; "not the Sun" about 22 to 46; "Three cases" about 27 to 52; last credit 140 to 171. OPEN: shot 02 "air and sea" still 37; "(arrows: schematic)" still about 16 (RV-13). |
| Cut 36 to 37 (review state, for a person) | **UNTESTED** | +34.9; section 5, question 5. |
| S05-08, cut 04 to 05 (review state, for a person) | **UNTESTED** | +38.5 with the new shot 04, +35.7 with the accepted one. |

Nothing is REGRESSED. Two things are new costs of the revisions and are listed as findings, not regressions: the
near-black opening of shot 04 (RV-21) and the uneven sharpness of its small Earths (RV-20).

## 8. New findings

| Id | Severity | Shot, frames | Finding | Smallest fix |
|---|---|---|---|---|
| RV-01 | medium | 37, 27 to 190 | The flow marks (about 5 px by 20 px) and the 224 px cut-away are too small: at 480 wide the motion that is the first cause cannot be seen, so the contract v5 draft's "motion that can be seen inside it" holds at full size only. Crops `RV-s37-phone-right-4x.png`, `RV-s37-inset-timeline.png`. | Fewer, thicker, longer marks (at least 3 px wide at 480), and the cut-away as wide as the column allows (caption under the panel, not inside it). If that is not enough, give the planet less of the frame: here the cut-away is the subject. |
| RV-02 | medium | 37, 84 to 190 | The ring is drawn in front of the inner core on its far side as well as its near side, so the inner core becomes a cream lozenge inside a teal ellipse, and the ring hugs the inner core, so "electric currents" can be read as a ring round the solid centre and not as currents in the liquid. Crop `RV-s37-inner-core-4x-f60-90-120-186.png`. | Far arc behind the inner core; ring radius in the middle of the outer core. |
| RV-03 | low | 37, 147 to 190 | "magnetic field", the subject of the passage, has the least time (36 full frames) and the arrow that joins it to "electric currents" is a few pixels long. | A longer, heavier arrow. The timing is E6R-19's and is for a person with the sound. |
| RV-04 | low | 37 | The first two links have no word in the picture; orange has to be guessed as liquid iron. | Only if the row limit allows: a short "liquid iron" label on the band, as shot 38 has. |
| RV-05 | low | 37 to 38 | Teal means current in shot 37; a near hue (cyan arrows) means flow in shot 38 one cut later; the ring and dashes vanish at the cut. | A hue for the ring that shot 38 does not use for flow. |
| RV-06 | low | 37 | The Earth turns about 43 degrees in 8 s under "Today" with no time-lapse label (shots 01 and 59 to 63 carry one). Inherited; es09 does not ask for it. | For the contract's owner. |
| RV-07 | low | 37 | Up to 37 words on screen in 8 s while the same sentence is spoken; the sentence is seven ragged short lines. Contract-required. | For the contract's owner (the first viewer asked for it to go). |
| RV-08 | low | 38 | The mantle band's red mottled texture reads as molten as the band labelled "liquid iron" (the first viewer said so of the earlier build). Inherited. | A cooler, flatter mantle. |
| RV-09 | low | 38, 82 to 109 | "axis" is whole 27 frames before its word. Inherited. | None needed in a 5.5 s shot. |
| RV-10 | low | 01, 64 to 82 | The title folds into the bar with a reflow and a small luma step (+1.39 at frame 67) while four other things change within 16 frames. Crop `RV-A01-title-shrink-f60-82.png`. | For a person at speed; if it pops, lengthen the fold by 6 frames. |
| RV-11 | low | 01, 0 to 80 and 198 to 250 | A photoreal turning Earth carries no disclosure for the first 3 s (the makers' declared departure from lane rule R5) and no time-lapse label for the first 3.4 s or the last 2.2 s. The label and credit are whole for 4.9 s and 7.5 s in between. | The rule's owner decides; keeping the time-lapse label to frame 250 costs nothing. |
| RV-12 | low | 01, about 81 to 159; 02, 70 to 106 | By a viewer's count there are six separate texts at once in shot 01 (tag, bar, time-lapse, two disclosures of 24 words, speed) and four or five in shot 02. The makers' count of three groups neighbours. | One disclosure unit where two stand. |
| RV-13 | **medium** | 02, 91 to 106 | "(arrows: schematic)" is on for 16 frames: a line that pops in and is cut away before it can be read, on the shot that carries the hook. Inherited timing. | Bring it in with "air and sea: still moving east", or drop it (shot 01's carried label and the panel already say "schematic"). |
| RV-14 | **medium, B only** | 02, 0 to 33 | The tag "Case 1: the ground stops" stands while the ground is still turning, and overlaps the planet's dark limb. | If B is kept: change the tag at the stop (frames 32 to 34), not at the cut. |
| RV-15 | low, A only | 02, 35 to 106 | No corner tag after the stop. A viewer does not miss it ("ground: stopped" says it). | Contract decision (section 6). |
| RV-16 | low | 02, 70 to 106 | "air and sea: still moving east" has 1.54 s for six words. | Cue it on "and the air" (about frame 58). |
| RV-17 | **medium, B only** | 03, all | "Today" on an Earth held still. | Variant A's tag. |
| RV-18 | low, for a person | 03, 12 to 120 | The sky's turn and stop is the shot's only demonstration, and in frames at 6-frame spacing I took the stars for a backdrop. The stars are sparse (about 25 bright pixels in a quarter of the 480 px frame). The direction is right (the stars drift the way the ground was moving). Also: shot 02 has just stopped the ground for a fixed camera; here the sky turns again and stops again. | INSUFFICIENT EVIDENCE either way. A person should say whether it reads as "against the stars" or as the Earth drifting. |
| RV-19 | low | 02 to 03 cut | The clouds, moving to shot 02's last frame, freeze on the cut; the reason ("held still for the question") arrives 5.8 s later. | None needed if A's tag 'The question' is used: it is whole by frame 6. |
| RV-20 | low, medium if seen in motion | 04, 75 to 217 | Cases 1 and 2 are slowed by mixing two rendered frames, so sharp and soft frames alternate (edge measure 12.9, 10.1, 12.7, 10.1 on frames 150 to 153 for Case 1). In stills there is no doubling; a 12-a-second soft pulse in the clouds is possible. Crop `RV-A04-case1-case2-f150-153-2x.png`. | Sample so that every frame has the same mix (a quarter-frame phase), so none is a pure frame beside a half mix. |
| RV-21 | low | 03 to 04 cut, 04 frames 0 to 5 | The cut lands on a nearly black frame with only the tag, a quarter second before the rings appear: a dip, then +38 into shot 05 nine seconds later. | Rings on from frame 0. |
| RV-22 | low | 04, 46 to 217 | The two credit lines (21 words) sit 3 px apart; Case 1 and Case 3 look alike in a still and differ only by motion and three small arrows. | A little more leading. |
| RV-23 | **medium, B only** | 04, all | "Today" over three hypothetical Earths. | Variant A's tag. |
| RV-24 | **medium, B only** | 65, all | "Today" on the credits card. | Variant A (no tag). |
| RV-25 | low | 65, 10 to 180 | 49 words in 7.1 s cannot all be read in one viewing. Every line is there, including "No NASA endorsement implied.", and the time is longer than on the accepted card. | For the rights owner: whether a card readable on pause is enough. |
| RV-26 | low, for a person | 65, 0 to 10 | For 11 frames the card's text lies over shot 64's labels. | A person at speed; a dip through black is the alternative the maker names. |

Notes that are not findings: the card's wording differs from the credits wording in contract v4's es15, but it is the
accepted card's wording unchanged; the photograph's number is printed as the source's own credit line prints it; shot 65's
head fits only the accepted shot 64 (`cd3713ea…`) and must be rebuilt if shot 64 changes; shots 01 and 02 of this revision
go together, and shot 03 expects this shot 02.

## 9. Honesty of the picture

Nothing in these clips presents the stopped Earth as an observation. The rendered views say "rendered from satellite data,
not a live view or a photograph" (late in shot 01, RV-11); the stars say "stars invented"; the drifting clouds and the
slow fade say "time-lapse illustration, not a model"; the cut-aways say "schematic, not to scale". No agency is named
outside the credits card, and the card says no endorsement is implied. No field line is drawn anywhere.

## 10. Not assessed, and what only a person can judge

- **No sound was heard.** Sync was checked against the timing files' word times only. Whether the cues feel on the word,
  and E6R-18 and E6R-19, need a person with the sound.
- **Nothing was watched at speed.** Motion was measured frame by frame, not seen. For a person in real time: the 36 to 37
  step (flash or not); the 03 to 04 dip and the 04 to 05 step; the title fold in shot 01; whether the sky's turn in shot 03
  reads, and as what; the soft pulse in shot 04's small Earths; the dissolve into the card; whether shot 37's spin feels
  like the same Earth as shot 36's.
- **No cold viewer.** The first-viewer tests (name the three cases in silence; say how the field is made; predict what
  moves next) are UNTESTED: the reviewer knew the sentence.
- Not inspected: the 10-bit signal on a 10-bit display, a delivery or platform encode, captions in a player, a real phone
  or television, the master, rights. The accepted shot 37 was not re-measured beside the new one.

## 11. Retest of round oe2 (22 December 2026): shots 02 and 04, variant A

Same reviewer, same role: independent, made neither clip, fixed nothing, committed nothing, no paid call. The two clips
were looked at and measured first; the maker's account (sections 11 to 14 of `revisions-opening-ending-20261222.md`) was
read after that. **A clip retest, not an acceptance of a shot or of the film.**

### 11.1 Verdicts

| Shot | Build (sha256, frames) | Verdict | Why, in one line |
|---|---|---|---|
| 02 | oe2 `c01c4799…`, 107 | **ACCEPT AS A CLIP** | RV-13 and RV-16 are fixed; nothing else moved; two lows stay open (RV-12, RV-15), one of them a contract decision. |
| 04 | oe2 `e2288605…`, 218 | **ACCEPT AS A CLIP** | RV-20 is fixed by measurement and in stepped frames; RV-21 is fixed; RV-22 stays open. |

Both verdicts still wait on the contract decision about variant A's tags (section 6), and on a person's viewing at speed.

### 11.2 What was checked

- **Integrity: pass.** Both sha256 values equal the ones given and the manifests'; 107 and 218 frames decoded with no error;
  ProRes 422 HQ, 10 bit, 1920x1080, 24 fps, bt709. Neighbours re-verified by hash: shot 01 `65a0a7a3…`, shot 03 (A)
  `4ec416dd…`, shot 05 `b018d7b6…`; shot 65 (A) `dd8477ee…` is unchanged.
- **Every frame of both clips** was decoded and compared with the round-one clip of the same shot, pixel by pixel; mean
  luma, frame-to-frame difference, text strength, arrow pixels, edge sharpness and motion were measured on every frame.
  Looked at: a 15-frame strip of each clip, consecutive frames 150 to 155 of shot 04 at twice size, the left column of shot
  02 at full size and at 480 wide, the three Earths of the last frame at full size and at twice size.
- "In motion" here means stepped frames and consecutive-frame measurements. **Nothing was played at speed.**

### 11.3 Findings that touched shot 02 or shot 04, classed

| Finding | Class | Evidence (frames of the oe2 clips) |
|---|---|---|
| RV-12 (low): six separate texts at once | **OPEN**, not better | Shot 02: from frame 63 six texts stand together for 44 frames (round one: six for 16 frames, five for the 21 before). The count's peak is unchanged; its duration is the price of RV-13. Shot 01 was not rebuilt. |
| RV-13 (medium): "(arrows: schematic)" 16 frames | **FIXED** | First seen on frames 56 to 57, whole on 63 to 106: 44 frames, 1.83 s, with the two lines above it. Readable at 480 wide (ascender 33 px at 1080, the size of the right-hand units). |
| RV-14 (medium, B only) | **UNTESTED** | Variant B was not rebuilt and is kept as a comparison only. |
| RV-15 (low, A only): no tag after the stop | **OPEN** | Frames 0 to 56 are pixel for pixel round one's; the tag leaves on 32 to 34. Contract decision. |
| RV-16 (low): six words in 1.54 s | **FIXED** | 37 to 44 whole frames. The block is first seen on frame 56, the spoken "and" starts on frame 58.1, the block is whole on 63, "air" starts on 65.8. |
| RV-19 (low): clouds freeze on the 02 to 03 cut | **OPEN**, unchanged | Cut step -5.9; none needed with the tag 'The question'. |
| RV-20 (low, medium if seen): sharp and soft frames alternate | **FIXED** by measurement and in stepped frames; at speed **UNTESTED** | Case 1 (frames 100 to 217): frame-to-frame step of the edge measure 12.4 per cent of its level in round one, 0.2 per cent now. Case 2 (112 to 217): 13.0 per cent to 3.5 per cent, largest step 7.5 per cent; late in the shot a slow swell of about 8 per cent over six frames remains. At twice size, frames 150 to 155 look alike; at three times size the softest and the sharpest late frame of Case 2 (213, 198) cannot be told apart. Round one's alternation was plain in the same crops. |
| RV-21 (low): near-black opening | **FIXED** | Rings, heading and tag are whole on frame 0 (heading at full strength on frames 0 to 59; round one: from frame 12). |
| RV-22 (low): credit lines 3 px apart; Cases 1 and 3 alike in a still | **OPEN**, unchanged | Line rows 841 to 882 and 885 to 925, as in round one. |
| RV-23 (medium, B only) | **UNTESTED** | As RV-14. |

Nothing is REGRESSED.

### 11.4 The questions put to the retest

**(a) Shot 02.**

- *Is "(arrows: schematic)" readable for long enough?* Yes, at full size and at 480 wide. The claim of 44 whole frames and
  eight words in 1.83 s is confirmed by my own measure (4.4 words a second; tight, and the voice says the same thing at the
  same time).
- *Does the cue sit right against the narration (timing v7)?* Yes. Timing v7's words for this shot are those of v5. The
  block fades in over the spoken "and" (58.1) and is whole three frames before "air" (65.8). It states "still moving east"
  about a second before the voice ends "do not" (88.8 to 107): a label read slightly ahead, not a conflict.
- *The line stands before its arrows.* On the encoded clip the sea arrows are first visible on frame 84 and whole on 94, on
  the end of "sea" (79.2 to 85.0). The line is therefore whole 21 frames before the first arrow shows and 31 before the
  arrows are whole. **The maker's record says frame 78 and "about 14" and "22"; the clip does not show an arrow before
  frame 84.** For those 0.9 s the only arrow on screen is the one in the panel, which is itself labelled "schematic". A
  small oddity, not a misreading and not a reason to hold the clip; a person at speed may prefer the arrows cued on "air".
- *Is the left column crowded?* Dense, not broken. From frame 63: four lines (rows 295 to 519) and the panel 42 px under
  them, all readable at 480 wide. The first line is a separate statement but sits at the same spacing as the others (gaps of
  24, 22 and 12 px); its own leader keeps it apart. Dropping the disclosure line would bring the count down by one; that is
  a disclosure decision, not the reviewer's.
- *Does any leader or arrow touch text?* No, on every frame from 57 to 106. Least distance from a leader to any text: 12.2
  px by my mask (the leader's own start beside "east"); to the disclosure line 23 px. In round one the same leader ran
  through the closing bracket of that line, which I had not listed; it is cured.

**(b) Shot 04.**

- *Is the sharpness flicker gone?* Yes for Case 1. For Case 2 it is cut to about a quarter (my measure) and is not visible in
  stepped frames; see RV-20 above. My figures differ in scale from the maker's (another box, another edge measure); the
  direction and the size of the change agree.
- *Is the cost acceptable: Cases 1 and 2 evenly softer than Case 3?* Yes. At full size the three Earths of the last frame
  look equally sharp to me; at twice size, side by side, Case 3's clouds are slightly crisper than Case 2's. A still Earth
  that is a little crisper than two moving ones misleads nobody, and at this size it does not read as a defect. It is far
  less than round one's pulse.
- *Does Case 2 ending a quarter degree short show?* No. Against Case 3's pose the surface is about 1.3 px off at full size
  (0.3 px at 480 wide); it cannot be seen without differencing.
- *Rings and heading on frame 0?* Whole. *The cuts?* 03 (A) to 04: 28.6 to 2.4, a step of -26.2 onto a dark slate that now
  carries the tag, the heading and the three rings from its first frame. 04 to 05: 25.6 to 63.4, +37.8, as before. Both
  work on paper; whether the two steps nine seconds apart are comfortable is for a person at speed.

**(c) Anything new, on every frame.**

- Shot 02: frames 0 to 56 are identical to round one. On frames 57 to 106 every difference lies inside one box at the
  left block and its leader (x 112 to 704, y 364 to 611). The disclosure line is now grey and one size down, the size of the
  right-hand units. No luma step, flicker spike, repeated frame or change to the planet, the panel or the sea arrows.
- Shot 04: outside the three Earths nothing differs after frame 9 (frames 0 to 9 differ by the rings and heading now being
  whole). Case 3 is unchanged. Case 1 arrives about three rendered frames behind round one's pose and its ground stops
  three frames later: the spin arrow collapses on frames 73 to 78 (was 71 to 75) and the three small arrows come on frame 86
  (was 83), still inside the spoken "dead," (73.6 to 90.8). Case 2 arrives about one rendered frame off round one's pose
  with the same slowing curve. These are changes, not faults.
- One thing to watch at speed, measured and not seen: after Case 1's stop the amount of change from frame to frame
  alternates (whole-Earth difference 2.9, 2.35, 2.9, 2.35), because each frame is a mix of a pair. The clouds' measured
  travel alternates only between 0.72 and 0.65 px a frame, so the drift itself is even to 0.07 px. I do not expect it to
  show.
- No luma step in either clip other than the designed fade-ins; no repeated frame in a moving Earth.

**A correction to section 4 of this review.** The cut table called shot 02's first frame "identical" to shot 01's last. The
luma step is 0.0; the picture continues by one frame's motion (mean difference 3.6). Shot 02's first frame is unchanged in
oe2, so the cut is as reviewed.

### 11.5 Not inspected in this retest

- **Sound: the clips carry none.** Cue-to-word timing was checked against timing v7's word times only.
- **Playback at speed by a person is still owed** for: the disclosure line ahead of its arrows; any pulse or doubling in
  Cases 1 and 2; the cut from shot 03 onto the slate and the step into shot 05; Case 1's stop on "dead".
- Variant B (not rebuilt). Shots 01, 03 and 65 (unchanged; their round-one findings stand as classed). A 10-bit display, a
  delivery encode, a real phone, a cold viewer.
