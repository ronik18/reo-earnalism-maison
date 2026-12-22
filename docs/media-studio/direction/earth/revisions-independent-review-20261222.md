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

## 12. Shot 37 r2 retest and shot 60 v7 first review (22 December 2026)

Same reviewer, same rules as sections 1 to 11: I made neither clip, changed nothing, made no paid call, and looked at the
encoded clips at full size, at 480 wide and frame by frame before opening the makers' record. For shot 60 the brief, the
word times, the ledger rows and the contract rows were read after the blind look; the makers' record last (12.6).

### 12.1 Verdicts

| clip | file | sha256 | frames | verdict |
|---|---|---|---|---|
| shot 37 r2 | `production/audiovisual/earth-stops/media/composite-v6-shot37-r2/shot-37.mov` | `f32c4497…64daf792` (verified) | 191 | **ACCEPT AS A CLIP**: RV-01 and RV-02 fixed; three new lows |
| shot 60 v7 r1 | `production/audiovisual/earth-stops/media/diagram-v7-shot60-r1/shot-60-finished.mp4` | `d8f00e48…223734a7` (verified) | 306 | **ACCEPT AS A CLIP**: every mark is to scale and matches ledger row F-44; five lows; the tag and the plan's numbers table stay the owner's |

ACCEPT AS A CLIP means fit to go into the timeline owner's cut for the whole-film review. It is not acceptance of a film,
of timing v7, of contract v5 or of the narration, and it leaves the owner's questions in 12.5 open.

### 12.2 What was checked

- Both files: sha256 against the values given; every frame decoded (191 and 306); format read (shot 37: ProRes HQ, 10-bit
  4:2:2, bt709; shot 60: h264 High, 8-bit 4:2:0, bt709). Mean luma, frame-to-frame difference and luma steps on every frame.
- Shot 37 r2: every frame compared pixel by pixel with r1 (`744e0d45…`); the cut-away measured (centre, radii, mark runs
  on every second frame from 24 to 60 and at 70 to 190, ring pixels on every frame, labels on every frame); the same
  frames scaled to 480 wide; the cuts against accepted shot 36 (`cd49a049…`) and shot 38 (`8a52e0fc…`).
- Shot 60 v7: the axis, ticks and every bar measured on the last frame; every element's first and whole frame measured on
  all 306 frames; the second beat stepped frame by frame from 190 to 268; the last frame at 480 wide; the cuts against
  accepted shot 59 (`7bc5ebfd…`) and shot 61 (`1abdb668…`), both hashes verified; strings read against the brief
  (`docs/media-studio/direction/earth/shot-60-brief-v7-20261222.md`); values against ledger rows F-42 and F-44 and
  arithmetic A2.22 (`docs/media-studio/flagship/earth-stops/sources.md`) and the fact check's table; word times from
  `production/audiovisual/earth-stops/timing/timing-v7.json` (generator) and the brief's recogniser column.

### 12.3 Shot 37 r2

**Blind look.** The cut-away is larger and now carries two things a phone can see: two white bars with dark gaps that
travel, up on the left and down on the right of the bright centre, and a teal ring that passes behind the centre and in
front of it. The caption has moved out of the panel to below it, in grey. The planet, the tag, the credit and the printed
sentence look as before.

**Measurements.**

| item | r1 | r2 |
|---|---|---|
| panel / cut-away across | 293 px panel, 224 px disc (56 px at 480) | 303 px panel (x 1518 to 1820), about 285 px disc; 71 px at 480 |
| inner core / liquid band edge (radius) | | 25.5 px / about 77 px, centre (1668, 556) |
| flow marks | about 5 x 20 px | two columns 18 px wide at 43 px either side of the centre, inside a fixed 115 px window (y 499 to 614); pieces about 49 px long with 8 px gaps (57 px period) |
| mark motion | | 2.5 px a frame, left column up, right column down, no jump over a period; 0.6 px a frame at 480 |
| marks at 480 wide | about 1 px | 4.5 px wide, luma 245 against about 125 for the liquid; the travelling gap is 1 to 2 px, luma 37 to 100 |
| marks fade in | from about 27, whole 36 | 27 to 35 ("flowing" 29.3 to 37.0) |
| ring | in front of the centre on both arcs | half-width 52 px on the centre line (teal from x 1612 to 1725), 9 px stroke, colour (46, 182, 170); far arc hidden behind the centre and seen in the liquid either side; near arc in front, crossing the centre's lower face at y 570 to 578 |
| ring draws on | 80 to 95 | first teal 82, near arc from 88, closed 92 ("electric" 81.1 to 90.7) |
| "electric currents" + leader | whole 87 to 190 (104) | first 79, whole 86 to 190 (105 frames) |
| arrow + "magnetic field" | first 147, whole 155 to 190 (36) | first 147, whole 154 to 190 (37 frames, 1.54 s; "magnetic" 163.7); the arrow is now about 26 px tall and reads |
| caption "schematic, not to scale" | white, inside the panel | grey (174, 184, 197), under the panel, ascender height 30 px, x-height 25 px; contrast about 10 to 1 |
| mean luma, largest step | | 43.6 to 47.2; 0.05 (no flicker; frame difference 3.47, sd 0.11, no spike) |

**Is the planet side really unchanged?** Yes. On all 191 frames every pixel that differs from r1 by more than 2 of 255
lies inside one box, x 1482 to 1821, y 406 to 925 (the panel, its caption and the two labels). Left of x 1480 the largest
difference on any frame is 0. The footage, tag, credit, printed sentence and spin (2.54 px a frame) are r1's.

**Do the marks read as flow at phone size, frames 27 to 60?** By measurement and stepped frames, yes: at 480 wide the
bars are 4.5 px wide at full contrast and the dark gap moves about one pixel every second frame, opposite ways on the two
sides, from frame 34 on. The directions and the places (vertical, either side of the centre) are those of shot 38's
"columns". What weakens it is the proportion, not the size: each column is lit for 49 px in every 57, so most of the
time it is a solid white bar of fixed length with one small notch travelling through it. Whether that reads as "flowing"
or as "two posts" at speed is for a person; I could not play it (UNTESTED at speed).

**The "H".** It happens in a still: from frame 92 the two bars and the ring's near arc make an H with a dot, and before
that a bar, a dot and a bar. Stepping frames, the notches keep moving and the shape never settles into a letter for more
than the eye's own pause. It is an aesthetic weakness and not a scientific misdirection: nothing false is drawn (no field
lines, no wrong cause, no claimed pattern beyond "moves in the liquid band"), and up-on-one-side, down-on-the-other
agrees with shot 38. RV-29.

**Frames 80 to 95: where the ring is.** Plainly in the liquid outer core: its centre line is 52 px out, about midway
between the inner core's edge (25.5 px) and the band's edge (about 77 px). The far arc is hidden by the centre and shows
as teal in the liquid on both sides (x 1638 to 1704 above the centre line); the near arc is in front of the centre's lower
face. No cream lozenge is left. It agrees with the narration (currents in the outer core, driven by the flow, the field
named by label only) and with shot 38's layer shares. Two small things: the ring is drawn in front of the flow bars on
both arcs although its far arc is behind the centre (only seen enlarged), and RV-27 below.

**Cuts.** 36 to 37: 11.4 to 46.9, +35.5 (r1: +34.9; the larger cut-away). 37 to 38: 43.6 to 15.4, -28.3 (r1: -27.2).
Shot 38 opens on the same cut-away, centred and bare, with the same proportions; marks and ring are gone at the cut and
shot 38 builds "liquid iron" and its cyan columns afresh. Both cuts are as reviewed in section 4; the size of the
36 to 37 step is still for a person at speed.

**Round-one findings that touched shot 37, classed.**

| finding | class | evidence |
|---|---|---|
| RV-01 flow marks and cut-away too small for a phone | **FIXED** by measurement and stepped frames (27 to 60 and on to 190); UNTESTED at speed | marks 4.5 px wide at 480, disc 71 px, moving gap visible |
| RV-02 ring in front of and hugging the inner core | **FIXED** | frames 82 to 190: far arc hidden, near arc in front, centre line 52 px out in a 25.5 to 77 px band |
| RV-03 "magnetic field" short, tiny arrow | **OPEN**, narrowed | arrow fixed (about 26 px tall); label whole 37 frames (154 to 190), one more than r1; the timing is E6R-19's |
| RV-04 no word for "liquid iron" or "flow" in the inset | OPEN, left by the maker | frames 0 to 190 |
| RV-05 teal is current here, cyan is flow in shot 38 | OPEN, narrowed | the flow is now white and in shot 38's places; ring (46, 182, 170) against shot 38's cyan (133, 253, 254) |
| RV-06 Earth turns under "Today" with no time-lapse label | OPEN, unchanged | identical pixels to r1 |
| RV-07 words on screen, seven ragged lines | OPEN, unchanged | the same strings as r1, frames 0 to 190 |
| RV-08, RV-09 | UNTESTED here | shot 38's own; shot 38 was not rebuilt |
| E6R-19 (timing of the last label), E6R-18 | OPEN / UNTESTED, as in section 7 | needs the sound |

**New findings, shot 37 r2.**

| id | severity | frames | finding and measurement |
|---|---|---|---|
| RV-27 | low | 79 to 190 | The leader of "electric currents" ends on a dot at about (1668, 577), where the near arc crosses the face of the inner core: 20 px below the core's centre, inside its 25.5 px disc. The dot is whole on frame 86 and the near arc reaches it on frame 92. At 480 wide the leader points at the cream centre with a 2 to 3 px teal line under its end, so the label can be read as naming the solid centre. An end on the ring's side, in the liquid band, would say what the contract draft asks ("drawn in the outer core, where the flow is"). |
| RV-28 | low | 79 to 190 | The grey caption and the label stack as one block: "not to scale" ends at y 798 and "electric currents" starts at y 811, a 42 px pitch against the caption's own 53 px. They are told apart by ink and by side only. At 480 wide: "schematic, / not to scale / electric currents". |
| RV-29 | low (look) | 34 to 190 | The flow marks are heavy: two opaque white bars, 18 px wide in a 115 px window, the same white as the labels and the leader, covering about a quarter of the liquid band's face, lit 49 px in every 57. With the ring a still reads as an H. Shorter pieces with longer gaps, or arrowheads as in shot 38, would carry "flow" with less weight. No scientific fault. |

### 12.4 Shot 60 v7 r1

**Blind look.** A small globe with a dashed ring and a dot at the left; a zoomed chart: title "excess over 86,400 s,
milliseconds", axis 0 to 3, one amber bar under "about 1.3 ms" with "2015" beneath it, the note "zoomed: only the excess
is plotted, the whole day is 86,400 s", a grey source line. Late in the shot a dashed line runs right along zero, six ticks
and "2020 to 2025" arrive, then five small grey-blue bars hang under the line and "slightly shorter" comes in below the
years. The corner tag reads "In 2015" throughout. First impressions: clear and calm; the second beat is small and late;
the tag still says 2015 while the later years are shown; nothing says what happened between 2015 and 2020.

**Scale and values (last frame; the camera's slow push has enlarged the chart by about 2.7 per cent by then).** Axis ticks
0, 1, 2, 3 at y 718, 550, 382, 215: 167.7 px for one millisecond.

| mark | measured | in ms | ledger (F-42, F-44, A2.22) | result |
|---|---|---|---|---|
| 2015 bar (x 740 to 791) | top edge 499.5, 218.5 px | 1.30 | about 1.3 (1.26 computed) | to scale |
| 2020 slot (tick at x 1057) | tick, no bar | 0 | -0.005 (0.8 px at this scale; the zero row is 3 px) | honest at this scale; see RV-31 |
| 2021 (x 1090 to 1126) | 29.5 px below the row | -0.176 | -0.18 | within 1 px |
| 2022 (x 1142 to 1177) | 41.5 px | -0.247 | -0.25 | within 1 px |
| 2023 (x 1193 to 1229) | 12.5 px | -0.075 | -0.08 | within 1 px |
| 2024 (x 1244 to 1280) | 16.5 px | -0.098 | -0.10 | within 1 px |
| 2025 (x 1296 to 1331) | 12.5 px | -0.075 | -0.08 | within 1 px |

The five bars are to the same scale as the 2015 bar, with no magnification and no inset; one pixel is 0.006 ms. The later
bars are 36 to 37 px wide and the 2015 bar 52 px; the values are carried by height and depth only, so this does not
mislead. The axis has no ticks below zero; the title and unit cover both directions.

**The questions on accuracy.**

- *2020.* A tick with nothing under it. That is the true picture of 0.005 ms on this axis. A cold viewer cannot tell
  "zero" from "no value", and the label beside it counts 2020 among the "slightly shorter" years (true by the ledger:
  -0.005 from the monthly series, -0.004 from the daily one). RV-31.
- *2016 to 2019.* Nothing is drawn for them, which is a truthful omission in the drawing's own terms: the row is dashed
  and unticked there, solid and ticked under the years that are plotted. But nothing on screen says years are left out,
  and those years were not near zero: +1.34, +1.03, +0.69 and +0.39 ms, the first of them above 2015 itself. The gap is
  also not a count of years: from the 2015 bar's centre to the 2020 tick is 291.5 px, 5.67 of the later group's 51.4 px
  pitches for five years. So the picture does not assert zero for those years, and it does not rule that reading out.
  RV-30.
- *"Today", "now", trend, cause, forecast.* None is written or drawn: no arrow, no fitted line, no cause, nothing after
  2025, no word for the present. The layout does imply that the excess fell between 2015 and 2020; that is true. The five
  bars show no direction among themselves and none is suggested. The next sentence (shot 61, tag "Today") speaks of the
  spin slowing on average and makes no claim about the present length of day.
- *"Several years since then".* Supported by what is drawn: five visible bars under the line, in a group named
  "2020 to 2025".
- *"Shorter than that".* On the chart "shorter" is below zero on an axis titled "excess over 86,400 s", so the picture
  fixes the meaning as shorter than 86,400 s.

**Legibility at 480 wide.** The bars are 9 px wide and 8, 11, 3 to 4, 4 to 5 and 3 to 4 px deep, luma about 155 on a
ground of 7: a cold viewer can tell "a little under the line" at once. Which year is which cannot be told at any size:
there are no year marks on the bars, only the range; and five bars stand beside a label for six years. The dashed part of
the row is about 1 px with luma up to 85: faint. "2020 to 2025": digit height 46 px (11 px at 480), white. "slightly
shorter": 45 px ascender (11 px), grey-blue (138, 160, 184). Source line: capital height 32 px (the 'Source and credit'
minimum is 25.9), x-height 25 px, luma 184 on 8, about 10 to 1; I could read it in the 480-wide picture. It is whole from
frame 77 to the last frame and never covered.

**Timing against the words** (shot frames; word starts are the brief's recogniser column / timing v7's generator).

| element | first seen | whole | word | word starts | my reading |
|---|---|---|---|---|---|
| tag "In 2015" | 0 | 0 to 305 | "In" | 4 / 3 | with the word |
| title, axis, note | 2 to 7 | 11 | | | under "In 2015" |
| mark "2015" | 7 | 15 to 17 | "2015" | 10 / 9 | follows by a quarter second |
| bar grows | 42 | 69 | "average" | not in the brief / 43.6 | on the word |
| "about 1.3 ms", source line | 71 | 78 / 77 | "1.3" | 73 / 76 | on the word |
| "86,400 s" turns amber; the day ring brightens (peak luma 87 to 170) | 134 | 146 | "86,400" | 134 / 138 | on the word |
| "2020 to 2025", ticks, dashed row, solid row | 197 | 204 (row drawn 200 to 209) | "but" | 200 / 201 | on the word |
| "slightly shorter" | 251 | 258 to 305 (48 frames) | "slightly" | 269 / 268 | 11 frames early |
| five bars | 256 | full depth 268 to 305 (38 frames) | "slightly" | 269 / 268 | on the word |

The maker's cue frames are confirmed to within one or two frames. *A label that precedes its word:* not a problem here.
"slightly shorter" comes in under "has averaged", inside the same clause, 0.46 s before it is heard; it gives nothing away
that the bars are not already showing, and it is whole for 2.0 s. What is tight is the other end: RV-32.

**Pacing.** Counting every visible change, the longest stretch with none is frames 78 to 134, 2.3 s (start to start,
71 to 134: 2.6 s). If the cue at 134 is not counted, it is frames 78 to 197: 119 frames, 4.96 s. Both are under the
6.0 s rule. Which would the eye count: the cue at 134 changes two things at once, the amber on "86,400 s" in the note and
the brightening of the dashed day ring round the globe, both on the spoken number. It is a weak change (no new shape, no
movement) but a real one, and I would count it. Through the whole shot the camera also pushes slowly (the axis moves
20 px left, the globe 30 px) and the globe turns a little (about 6 px in 24 frames on its lit side, the push included), so
the frame is never dead.

**Cuts.** 59 to 60: 40.8 to 8.5, -32.3; the frame holds only the tag and the small globe until the chart fades in on
frames 2 to 13, with "In 2015" heard on frames 4 to 13. 60 to 61: 20.0 to 39.1, +19.1, six frames after the last word
ends. The tag goes "Today", "In 2015", "Today" across the two cuts, in the same place and style. The globe of shot 60 is
half in night with city lights between two fully lit full-disc shots; that is as in the two v6 builds of this shot on
disk and is not new. Both cuts work on paper; the first is as large as the film's other cuts into a diagram
(37 to 38: -28.3) and is for a person at speed.

**Strings, word for word.** "In 2015"; "excess over 86,400 s, milliseconds"; "0", "1", "2", "3"; "about 1.3 ms";
"zoomed: only / the excess is plotted, / the whole day / is 86,400 s"; "2015"; "2020 to 2025"; "slightly shorter";
"source: measured record of Earth's rotation, Delta T series; / full reference in the description". The source line is the
brief's exactly. No agency name, no initials, no personal name. The brief's other orders are met: "2015" stays under its
bar from frame 15 to the end; the later group stands 236 px clear of the 2015 bar; the years are named; nothing reads as
the present; no join to shot 63.

**Against contract v4 row es14 and the v5 draft (named, not ruled on).**

- *v4 (frozen).* It asks for a bar "about 2 ms", the mark "since around 1820" and the tag "Today". The picture has none
  of the three. The first two are the figures the fact check found wrong; a picture that met the row would be untrue.
- *v5 draft, must_show.* Met as written for shot 60: bar to 1.3 labelled "about 1.3 ms", the note, the mark "2015" for as
  long as the bar is up, a source line from the frame the label is complete (78; the line is whole on 77) to the last
  frame at the stated size, readable at 480 and never covered, no agency; the later years apart from the 2015 bar, F-44's
  values only, named 2020 to 2025, never shown as the present. Not met: "The corner tag 'Today' on every shot (59 to
  63)": the tag is "In 2015".
- *must_not_show, both versions.* "Any figure on screen that is not listed in the section 'On-screen numbers and their
  rows (R-A2)'" of the plan: the plan's table has "about 2 ms, 86,400 s, 2015, around 1820" and the axis 0 to 3. Not in
  it: "about 1.3 ms" and "2020 to 2025" (and the words "slightly shorter" and the source line, which are not figures).
  The v5 draft's own shot 60 item (no "about 2 ms", no 1820, no "not exactly 86,400 s") is met.
- *Is the picture truthful with them?* Yes. "about 1.3 ms" is F-42's figure and the bar is drawn to it; "2020 to 2025"
  and the bars are F-44's. "In 2015" is true of the bar it stands over; "Today" would not be (2015 is not today, and the
  ledger records 2026 so far as longer than 86,400 s again). One wrinkle for the owner with the tag question: RV-33.
  The ledger itself records that row R-A3 is not met for these figures (one institution); that is not a picture question.

**Findings, shot 60 v7 r1.**

| id | severity | frames | finding and measurement |
|---|---|---|---|
| RV-30 | low | 200 to 305 | The stretch for 2016 to 2019 is an unlabelled gap: 236 px of dashed zero row that draws on from the 2015 bar to the later group (frames 200 to 209), with no break mark and no words, on a spacing that is not a year scale (5.67 pitches for five years). Those years averaged +1.34, +1.03, +0.69 and +0.39 ms. The drawing does not say they were zero, but a row running along zero between the two groups lets it be read so, and at 480 wide the dashes all but vanish. A break mark on the row, or the later group set off without a joining row, would close it. A new mark or string is the plan's and the owner's. |
| RV-31 | low | 198 to 305 | 2020 is a tick with no bar (0.8 px at this scale). Honest, but it reads as missing or as zero, and the label counts it as "slightly shorter". Five bars beside "2020 to 2025" can also be taken as one year per bar from 2020 to 2024. |
| RV-32 | low | 268 to 305 | The finished second beat (five bars at full depth with both labels) holds for 38 frames, 1.58 s, of which the last six follow the last word. It passes the 1.5 s reading rule by two frames. This is the new information of the longer line; the timing is the timeline owner's (v7 is proposed). |
| RV-33 | low | 197 to 305 | For 109 frames the corner tag "In 2015" stands over a picture that also shows 2020 to 2025. Nothing false is said, since the group carries its own label, but the tag then names only part of the frame. |
| RV-34 | low | 251 to 305 | "slightly shorter" starts 41 px right of the end of the source line's first row and shares rows 815 to 826 with it (10 px apart at 480). Both stay legible and differ in size and ink; the corner is crowded while the lower third of the frame is empty. |

Not a finding, noted: the globe carries no credit and no time-lapse line; it is the same globe as in both v6 builds of
this shot, and whether the contract's credit item reaches this small view is for the contract's owner. The background
grain (frame-to-frame 4.1 of 255 on empty ground) is the same as on accepted shot 38.

### 12.5 Open with the owner or another owner (not ruled on here)

- The corner tag "In 2015" on shot 60 against 'Today' in contract v4 and the v5 draft (and RV-33).
- The plan's numbers table: "about 1.3 ms" and "2020 to 2025" are not in it; "slightly shorter" and the source line are
  new strings.
- A break mark or words for 2016 to 2019 (RV-30), if wanted, is a new on-screen mark.
- Timing v7 is proposed; RV-32 and RV-03 are timing questions.
- Row R-A3 for the day-length figures, as the ledger records.

### 12.6 The makers' record, read last

`docs/media-studio/direction/earth/revisions-37-38-60-20261222.md`, the sections "Shot 37, revision 2" and "Shot 60 for
timing v7". Its cue tables, its scale, its strings and its pacing counts agree with my measurements. Differences:

- Shot 37, mark size: the record gives 18 x 34 px (4.5 x 8.6 px at 480). On the clip each piece is lit for about 49 px
  along its column with 8 px gaps (about 12 px at 480); 34 px is presumably the straight part without the round ends. The
  "heavy" in the record's own list of weaknesses is therefore a little heavier than its table says.
- Shot 37, planet side: the record says the largest mean pixel difference is 0.016 of 255 on the frames compared; I find
  no differing pixel left of x 1480 on any of the 191 frames.
- Shot 37, ring: the record gives first 80, whole 95; I see the first teal on 82 and the ring closed on 92. "magnetic
  field": 36 whole frames in the record, 37 by my threshold.
- Shot 60, scale: the record gives 163.33 px a millisecond and bars of 29.4, 40.8, 13.1, 16.3 and 13.1 px; on the last
  frame I measure 167.7 px and 29.5, 41.5, 12.5, 16.5, 12.5. The difference is the camera's push (about 2.7 per cent by
  the last frame); in milliseconds the two agree.
- Cut steps differ from the record's by 0.2 to 0.7 of 255 (36 to 37: +35.5 against +35.29; 37 to 38: -28.3 against
  -27.62; 59 to 60: -32.3 against -31.8; 60 to 61: +19.1 against +18.6): a decoding difference, not a picture difference.
- The record lists as known weaknesses what I found as RV-28, RV-29, RV-31, RV-34 and the early label. It does not
  mention RV-27 (where the leader ends), RV-30 (the gap is unlabelled and not a year scale) or RV-33 (the tag over the
  later years).

### 12.7 Not inspected

- **Sound: neither clip carries any.** Cues were checked against word times on paper only; whether "slightly shorter" is
  heard as shorter than 86,400 s, and whether the last labels of either shot have time enough, need a listener.
- **Playback at speed by a person**: whether shot 37's marks read as flowing or as two posts; the "H"; the steps at
  36 to 37 and 59 to 60; whether the second beat of shot 60 can be taken in before the cut.
- **A real phone and a cold viewer.** 480 wide here is a scaled picture on a desk, enlarged for measuring.
- A 10-bit display, a delivery encode, the description's reference text, the narration take, timing v7 as a whole, and
  shots 38, 59 and 61 beyond their first or last frames.
