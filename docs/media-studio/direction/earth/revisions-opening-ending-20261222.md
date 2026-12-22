# Earth flagship: opening and ending revisions (oe1), 22 December 2026

Maker's hand-over. **Nothing here is accepted.** The maker does not judge these builds; an independent reviewer does. The accepted
builds, their specs, the contract, the script, captions, timing, `review-state.json` and `source-rulings.json` were read and not
changed. Durations are timing v5's: no frame count changed.

Answers the first-viewer review `first-viewer-review-20261222.md`: E4 (shots 03 and 04), E12 (shots 01 and 02), E16 (shots 64 and
65), and the dwell notes for shots 03 and 04. E23 (shot 64) was not attempted (section 7).

## 1. The builds

All under `production/audiovisual/earth-stops/media/`. Each clip has `shot-NN.manifest.json` and `shot-NN.frame-records.json`
beside it, and the folder has its `.media.json`. Shots 01 to 04: ProRes 422 HQ, yuv422p10le, BT.709, limited range, 24 fps,
1920x1080 (the lane's encoder entry, as the accepted builds). Shot 65: H.264 High, yuv420p, BT.709, limited range, 24 fps (the
vector lane's settings, as the accepted card).

Two tag variants came out of one render (section 2). Shot 01 is the same in both.

| Shot | Frames | `composite-openend-r1/` (review's tags) sha256 | `composite-openend-r1-contract-tags/` (contract v4's tags) sha256 | Revises accepted build |
|---|---|---|---|---|
| 01 | 251 | `shot-01.mov` 65a0a7a38c794b896bddb676ea3a8933fad0d7d9db1c5c55c745ff6e2ce64b01 | same file (tag 'Today' in both) | 8a018dcb…, `composite-moving3` |
| 02 | 107 | `shot-02.mov` 76c28ef3d80e4abee2cd0b4a704744bdd13cd532c2e18eba3e85ed93f2df0176 | `shot-02.mov` 60a959e40c2cc6ac0be01507b4910a7fdff7c5a4f53d160a42e552de62723490 | 0fa17223…, `composite-packageD-r4` |
| 03 | 221 | `shot-03.mov` 4ec416dd41d62a05f799c63898c606117b404fc86d54edc297a1fef36d029637 | `shot-03.mov` 58fab88ee4f1a0958921bfe80c090ac91c5f97a320be9c832655c80e51fd9aa5 | 86c06c1c…, `composite-packageD-r4` |
| 04 | 218 | `shot-04.mov` f65e11f28e46c0f6458690660fd7d7ead67c21e9a1bee1e1836c1b3d5f2d236f | `shot-04.mov` 3312b9340413a5ab49b01b3bcebc5f44241f1e3a62a160d936816dc066ab29e1 | fe711c87…, `composite-packageD` |
| 64 | 196 | not revised: the accepted build cd3713ea… stands | | |
| 65 | 192 | `shot-65-finished.mp4` dd8477ee61910f1b402ebf8d4060cd71b76e84aee00ae6482536250294ddad6f | `shot-65-finished.mp4` 70f2e49698b08d599a7e5145a2a19c9988ae393e795d69a29589b1d8a19fcd5b | 818ba268…, `diagram-clips-fix5` |

Checked after the render: each file's sha256 equals its manifest's, each clip decodes to its frame count, each frame-record file
has one record a frame, and on shots 01 to 04 every pixel away from the overlays equals the picture under them before encoding
(zero differing pixels on every frame, by the lane's frame records). Shot 04 rendered twice gave the same two hashes.

Storage: both folders stored privately with `media-push` (22 and 18 files: the clips and the stills below) and confirmed with
`media-check --sha` ("40 manifest entr(ies) present in R2", "ok").

Shots 64 and 65 needed no pair build: shot 65's dissolve takes its outgoing picture from MV-3 frames that lie after shot 64's last
frame, so both shots keep their own frame counts (196 and 192).

## 2. Two tag variants, and why

The review asks for other corner tags than the frozen contract v4 fixes:

| Shot | Review asks | Contract v4 says |
|---|---|---|
| 02 | no 'Case 1' tag (E12) | es01: "The case tag for shot 02 reads 'Case 1: the ground stops'" |
| 03, 04 | 'The question' in place of 'Today' (E4) | es02: "The case tag on both shots reads 'Today'" |
| 65 | no tag (E16) | es15: "The corner tag 'Today' on shots 64 and 65"; must not show "a shot with no corner tag" |

The contract's notes say the case tag is among the things that bind, and a maker cannot change a frozen contract. So the tag is
laid on last and both variants were written: one folder follows the review, the other keeps the contract's tags and is otherwise
the same picture. **Which variant may be used is a contract decision (a new contract version), not the maker's and not the
reviewer's.** In the review variant of shot 02 the tag 'Today' carries over from shot 01 and leaves as the ground stops.

## 3. Shot 01 (E12: the hook)

Spec `docs/media-studio/render/composite/shots/shot-01-oe1.json`; engine `moving.py`, through `openend.py`.

Changed:
- 'you' and its leader arrive on the third word and stand at full strength for 52 frames (48 asked), leaving before the speed
  readout arrives.
- The disclosures come in after the title has folded into its bar: the credit unit at 2.8 s (frame 67), the time-lapse label 0.4 s
  later with the speed readout (frame 77). In the accepted build the unit stood from frame 0 and the time-lapse label came at 6 s.
- Three text blocks at most on every frame, counted by program (rule in section 9): the question bar; one right-hand column
  (time-lapse label over the credit unit, flush right); and either 'you', the speed readout or the air and sea labels.
- '1,674 km/h' is set at the label size (49 px capitals; was 35) in the lower right, with its leader to the arrow's head.
- 'air moves with you' and 'sea moves with you (schematic)' are one block. The time-lapse label's own leader is gone.

Judged by (full-size stills looked at before the full render): frames 30, 62, 70, 100, 250; then frames 40, 75, 120, 215
from the encoded clip. Stored stills: `shot-01-f0000.png`, `-f0125.png`, `-f0250.png`.

Not fixed, and why:
- The disclosure is at 2.8 s, not "about 2.7 s": the bar's cue was kept where the title's fold ends.
- The time-lapse label cannot arrive with the unit: while the title folds (three rows becoming two) and 'you' still stands, a
  sixth text row would break the lane's five-row rule (R7). It follows 0.4 s later, above the unit, so the block's first line
  arrives last.

Departure declared: lane rule R5 (the credit on every frame of a plate shot). For the first 2.65 s the time-lapse picture carries
no credit. The lane's checker does not measure the unit's strength, so no check fails; it is declared in the spec and here.

## 4. Shot 02 (E12: the stop)

Spec `shots/shot-02-oe1.json`; engine `pkgd.py`, through `openend.py`.

Changed:
- No 'Case 1' tag in the review variant (section 2).
- The question bar stands until the stop and fades over the 0.3 s in which the ground brakes; it no longer sits over the stopped
  Earth.
- The 'arrows: schematic' leader is gone. The qualification itself stays, as the last line of the status block:
  'ground: stopped' / 'air and sea: still moving east' / '(arrows: schematic)'.
- The figure inset is 464 px wide (was 420) and its figure 168 px tall (was 60). It arrives at 0.6 s, after shot 01's carried
  labels have faded and 0.7 s before the stop, so the figure is seen riding the ground, then the ground's ticks stop and the
  figure goes on east with an arrow.
- The cloud leader now points to a cloud west of Brazil, so the two leaders no longer cross.
- Three text blocks at most on every frame (same count rule).

Judged by: frames 4, 26, 106 at full size; then frames 2, 24, 40, 90 of the encoded review variant (the contract variant
differs only in its tag). Stored stills:
`shot-02-f0000.png`, `-f0053.png`, `-f0106.png`.

Not fixed, and why:
- The inset is 24.2 per cent of the width, not "about a third". MV-1 is used 1:1 and the planet's visible edge comes to x 587
  beside the inset; the inset runs from the title-safe edge to 24 px short of the planet. A third of the width would cover the
  planet or need the plate moved, and moving the plate breaks the match with shots 01 and 03.
- '(arrows: schematic)' is full for only 16 frames before the cut (it arrives at 3.6 s, as in the accepted build).
- In the review variant the top left is empty after the stop (tag and bar both gone), as E12 asks.

Departures declared: contract es01 "the question bar … that stays until the stop" is read as "leaves at the stop"; the review
variant's tag (section 2).

## 5. Shot 03 (E4: the question, defined)

Spec `shots/shot-03-oe1.json`; `openend.py` (`frame_03`), overlays through `pkgd.py`.

Changed:
- An invented star field stands behind the still Earth and turns about the Earth's axis at the render's own rate (6 degrees a
  second, about 6 px a frame at the frame's centre). From the word "stop" (frame 37) it brakes on a cosine and is at rest at
  frame 130, before "and leave". The sky has then turned 20.9 degrees. The planet's disc hides the stars behind it; no star is
  shown under the credit, the dial, the Sun icon or their labels.
- The stars are random dots from a seed: no chart, no constellation. The credit unit says 'stars invented'.
- The plate is still MV-1 file 358, unmoved (the accepted build's 2D push in is gone): only the sky moves.
- 'Earth held still for the question' now arrives when the sky has come to rest, as the heading of one panel that then takes
  'gravity: left alone', 'the Moon: left alone', 'our orbit: left alone' on their words.
- 'not the Sun' stands at full strength for 46 frames (about 22 before); the dial label for 68. The dial leaves as the sky stops.
- The credit unit stands where shot 02 (oe1) leaves it, so the cut from shot 02 moves no credit.
- Review variant: tag 'The question'.

Judged by: frames 5, 20, 30, 90, 118, 150, 220 at full size, frame 30 reduced to 640 px wide, and frames 25, 80, 140, 215
from the encoded clip. Stored stills: `shot-03-f0000.png`, `-f0110.png`, `-f0220.png`.

A first attempt had stars too small to see on a small screen (seen on the reduced still). The star sizes were changed (7 per cent
of the stars are now 3.2 to 4.6 px in radius) and the shot rendered again; the hashes above are the second render.

Not fixed, and why:
- From frame 130 to the end (3.8 s) the sky is at rest; the change in that stretch is the panel's four arrivals. The review's test
  (no four seconds without a change in the main picture) is met by 0.2 s only if the sky counts as the main picture.
- Frame of reference: in shots 01 and 02 the camera stands still against the stars and the Earth turns; here the Earth is still
  and the sky turns, as the review asked. A reviewer should say whether that reads as the sentence acted out or as a contradiction
  of shot 02, where the ground has already stopped.

Departures declared: the review variant's tag; plan row 03's "slow 2D push in"; the caption's later arrival (contract es02 lists
the caption, without a time).

## 6. Shot 04 (E4: three cases)

Spec `shots/shot-04-oe1.json`; `openend.py` (`frame_04`).

Changed: the single frozen globe is replaced by three small Earths on black, each a reduction (one crop, one Lanczos pass, scale
0.55) of MV-1 frames, each arriving on its spoken word with its tile under it:
- **Case 1: the ground stops** (on "solid", frame 41): turns at the render's rate, runs into the render's own brake and is at rest
  one frame after "dead" begins (frame 75). From there its cloud shell drifts on to the last frame (the 70 remaining MV-1 frames
  spread over 142 frames). The spin arrow shrinks to nothing at the stop; three short arrows over the ocean come on.
- **Case 2: a slow fade** (on "slow", frame 97): turns at the render's rate until "fade" (frame 106), then slower and slower
  (exponential, 55-frame constant): 45 per cent at frame 150, 13 per cent on the last frame. Its spin arrow's length is its rate.
- **Case 3: no spin left** (on "planet", frame 131): one frame held. Nothing moves and it has no arrow.

Waiting rings mark the three places from "Three". 'Three cases' stands at full strength for 51 frames (about 27 before). All three
tiles hold from frame 137 to the end (3.4 s; 1.5 s asked). The three tile strings are the plan's, word for word, in spoken order.
The credit is two centred lines under the tiles: the Basis credit and 'cloud drift and slow fade: time-lapse illustration, not a
model' (new wording, modelled on shot 02's line, because two of the three Earths are illustrations of a rate).

Measured on the encoded clip (mean change over 12 frames inside each Earth's square; 0 means nothing moves): frames 90 to 102:
12.1, 45.5 (arriving), 0.0; frames 170 to 182: 12.2, 10.6, 0.0; frames 205 to 217: 12.5, 7.8, 0.0.

Judged by: frames 20, 60, 66, 72, 100, 130, 150, 217 at full size; then four frames from the encoded clip (one in each state:
one, two and three Earths on screen, and the last frame).
Stored stills: `shot-04-f0000.png`, `-f0109.png`, `-f0217.png`.

Not fixed, and why:
- Text blocks at the end are four: three tiles and the credit. The lane requires the credit; "three blocks" holds only with the
  credit counted apart.
- A fractional position between two rendered frames is a linear mix of the two (Earth 1 after the stop, Earth 2 while fading). At
  this size no doubling was seen on the stills; a reviewer should look for it in motion.
- The three discs fill 33.6 per cent of the frame only once all three are on screen (from frame 137), so by contract rule R-D4
  the shot may no longer count as plate seconds. The plan's counted plate share stood at 42.9 per cent against a 35 per cent
  target, so the target is not at risk, but the count needs redoing by its owner.

Departures declared: the review variant's tag; contract es02 and plan row 04 (tiles over the held globe with the caption 'Earth
held still for the question'): there is no held globe and no caption, which would be false beside two Earths that turn.

## 7. Shots 64 and 65 (E16), and E23

Shot 65, spec `shots/shot-65-oe1.json` (kept in the composite lane; nothing was added to the vector lane's folders):
- Frames 0 to 11: a dissolve from shot 64's picture to the card. The card's share of frame i is (i + 1) / 12; frame 11 is the card
  alone. The outgoing picture is shot 64's accepted spec rendered on past its last frame (MV-3 frames 420 to 430, overlays in
  their last state), so the first frame of shot 65 continues shot 64's last (mean difference 5.6 of 255 against the accepted
  clip's last frame, one frame's motion).
- The card is the vector lane's own scene 65 and finishing pass with every cue set before frame 0: all five credit lines are
  complete when the dissolve ends and full from frame 11 to frame 179, 169 frames (140 asked).
- Frames 180 to 191: fade to black in equal steps; frame 191 is black (maximum 0 after decoding).
- Review variant: no tag on the card; shot 64's 'Today' leaves with its picture. Contract variant: 'Today' throughout.

Judged by: frames 5 and 100 at full size; frames 0, 8, 100, 186 of the encoded review variant. Stored stills:
`shot-65-f0000.png`, `-f0005.png`, `-f0011.png`, `-f0096.png`, `-f0185.png`.

Not fixed, and why:
- The accepted card built its lines one after another over 2.7 s; here the whole card arrives at once in the dissolve.
- For eleven frames the card's text lies over shot 64's Earth and its labels. That is what a cross-dissolve is; a reviewer may
  prefer a dip through black.
- **This shot 65 fits only the accepted shot 64 (cd3713ea…).** If shot 64 is rebuilt with other overlays, the head of shot 65
  must be rebuilt from it.

Shot 64 was not revised: E16 needs nothing from it, and its accepted build stands.

**E23 (the Moon in step with a marked point): not attempted, OPEN.** The plate is the Earth alone; the Moon cannot be shown to
scale in it, so the request means a new schematic inset in a shot that already holds its text rows by a declared exception. A
Moon in step is also the far-future end state, not today's sky, so the inset would need its own wording and a plan row. That is a
direction decision before it is a build, and rebuilding shot 64 would also mean rebuilding shot 65's head.

## 8. Cuts to the neighbours

- 01 to 02: shot 02 carries shot 01's air and sea labels from the oe1 spec of shot 01 and fades them over ten frames. **Shots 01
  and 02 of this revision go together**; mixing one with the other's accepted build makes labels jump at the cut.
- 02 to 03: same plate frame, credit in the same place. **Shot 03 (oe1) expects shot 02 (oe1) before it** for that reason.
- 03 to 04 and 04 to 05: cuts to a new picture, as before. Shot 05 opens with the tag 'Case 1: the ground stops'; after the
  review variant's 'The question' that is a tag change on a cut, as it was after 'Today'.
- 63 to 64: untouched. 64 to 65: the dissolve above.

## 9. Generator, rules and tests

New files only, in `docs/media-studio/render/composite/`: `openend.py`, `shots/shot-01-oe1.json`, `shot-02-oe1.json`,
`shot-03-oe1.json`, `shot-04-oe1.json`, `shot-65-oe1.json`, `tests/test_openend.py`. No existing file of either lane was edited.
`openend.py` reads the lane's engines inside a context that is undone on leaving (a test pins that), so the accepted specs build
as before.

Block count used for "three text blocks at most": text boxes nearer than 46 px edge to edge are one block; the figure inset with
its label is one block; the corner tag is counted apart. A reviewer may count differently; the rule is stated so that the count
can be redone.

The lane's own checks (`moving.py`, `pkgd.py`: strings, legibility, five rows, 24 px clearance, title-safe, cue order) pass on
the revision specs of shots 01, 02 and 03 with no message; shot 04 and shot 65 have their own checks in `openend.py`, also clean.

Tests, run from the lane folder (whole composite suite): before these files, 25 failed, 549 passed, 4 skipped; with them, 25
failed, 587 passed, 4 skipped. The 25 failures are the same tests by name in both runs, all for plate and clip files of other
shots that are not in this checkout. The 38 added passes are this revision's 25 tests and 13 tests of another revision's test
file that entered the folder between the two runs. A first run with these files had a 26th failure, the kit's pinned-constants
test: the new test module loaded specs at import and left the lane's inset type role registered. The test module now puts the
tables back; no generator file changed. The vector lane has no new file and its suite was not run.

No paid call, no GPU job, no generator model: procedural rendering on one machine.

## 10. Review request

An independent reviewer who has not seen this note's reasoning should watch the clips in order (01, 02, 03, 04, then 64 accepted
into 65), once without sound, at full size and at phone size, and class each finding **FIXED, OPEN or REGRESSED**:

1. **E12** (shots 01, 02). At most three text blocks at once, by the reviewer's own count. Is 'you' readable? Does the figure
   inset read at phone size, and is it understood before the stop? Is anything now missing that a viewer needs?
2. **E4** (shots 03, 04). The review's test: a cold viewer names the three cases without sound; no interval over 4 s without a
   change in the main picture. For shot 03: is the turning sky seen at phone size, and does it read as "turning against the
   stars" or as the Earth flying through space? For shot 04: does each Earth visibly do something different on its word?
3. **E16** (shots 64 into 65). The dissolve, the fade, and credits full for at least 140 frames. Every credit line present and
   word for word as on the accepted card.
4. **E23**: OPEN by the maker's own report.
5. **Dwell notes**: 'not the Sun' (46 full frames), 'Three cases' (51 full frames).
6. **Regressions to look for**: the credit absent for the first 2.65 s of shot 01; the time-lapse label arriving after the unit
   it heads; leaders in shot 02; mixed frames in shot 04 (ghosting in motion); stars against the planet's limb and near labels;
   the 'Earth held still' caption now late in shot 03 and absent from shot 04; banding or flicker in the 12-frame dissolve and
   fade after encoding; continuity at every cut in section 8.
7. **Honesty of the picture**: nothing presents the hypothetical stopped Earth as an observation; the stars are marked invented;
   the three small Earths are marked as illustration; on-screen captions name no agency except on the credit card, which is
   unchanged.
8. **For the contract's owner, not the reviewer**: the tag variant (section 2), the bar leaving at the stop (es01), the caption
   and held globe of es02 and plan row 04, rule R5 in shot 01, the plate-seconds count (R-D4) without shot 04.
