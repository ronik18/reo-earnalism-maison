# Earth flagship: opening and ending revisions (oe1), 22 December 2026

Maker's hand-over. **Nothing here is accepted.** The maker does not judge these builds; an independent reviewer does. The accepted
builds, their specs, the contract, the script, captions, timing, `review-state.json` and `source-rulings.json` were read and not
changed. Durations are timing v5's: no frame count changed.

Answers the first-viewer review `first-viewer-review-20261222.md`: E4 (shots 03 and 04), E12 (shots 01 and 02), E16 (shots 64 and
65), and the dwell notes for shots 03 and 04. E23 (shot 64) was not attempted (section 7).

**Second pass (oe2), same day: sections 11 to 14.** After the independent review of these builds
(`revisions-independent-review-20261222.md`) shots 02 and 04 were rebuilt in the review's tag variant; shots 01, 03 and 65 were
not touched. Sections 1 to 10 are the first pass as handed over and are left as written.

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

## 11. Second pass (oe2): shots 02 and 04

Maker's hand-over of the corrections. **Nothing here is accepted either**: the oe2 clips have been seen by their maker only, in
stills and by measurement, not in motion.

**The director's ruling after the review.** The review's tag variant (section 2's first folder, "variant A") is the one for the
cut. The contract-tag variant ("B") is kept only as the contract-literal comparison and gets no further work: the reviewer found
that B, by following the frozen wording, names in its tag a case the picture does not show. A's departures from contract v4 go to
the contract's owner as one item at the v5 freeze (section 13). Until then every A clip is **accepted as a clip pending a
contract decision**, nothing more. Review verdicts: 01, 03, 04 and 65 (A) accept as a clip; 02 (A) fix first.

| Shot | Frames | `composite-openend-r2/` sha256 | Revises |
|---|---|---|---|
| 02 | 107 | `shot-02.mov` c01c4799347fc091102e8702e352b80bcd80640451d999959fc4ff66950c2442 | oe1 76c28ef3… (`composite-openend-r1`) |
| 04 | 218 | `shot-04.mov` e2288605ce672b2baaac9e709dfe76c363330105dc0cce6a9fdfced55f07f455 | oe1 f65e11f2… (`composite-openend-r1`) |

Unchanged and checked byte for byte after this pass: shot 01 (65a0a7a3…), shot 03 A (4ec416dd…), shot 65 A (dd8477ee…), and the
two oe1 clips that oe2 revises (kept, not overwritten). `openend.py` is unchanged (its hash is the one in the oe1 manifests), so
those manifests still describe the code that made them.

Checked after the render: each file's sha256 equals its manifest's; 107 and 218 frames decoded, one frame record a frame; ProRes
422 HQ, yuv422p10le, BT.709, limited range, 24 fps, 1920x1080, as before; every pixel away from the overlays equals the picture
under them before encoding. Stored privately with `media-push` (8 files) and confirmed with `media-check --sha` ("8 manifest
entr(ies) present in R2", "ok"). Frame counts are timing v5's.

### Shot 02 (RV-13 medium, RV-16 low)

RV-13: "(arrows: schematic)" stood 16 frames. It now belongs to the block above it and arrives with it: the block
"air and sea: / still moving east / (arrows: schematic)" is cued on the spoken "and" of "and the air" (frame 58).

| | oe1 | oe2 |
|---|---|---|
| "air and sea: still moving east" (6 words) at full strength | 37 frames (1.54 s) | 44 frames (1.83 s), frames 63 to 106 |
| "(arrows: schematic)" (2 words) at full strength | 16 frames (0.67 s) | 44 frames (1.83 s), the same frames |
| the block's 8 words | never whole together for more than 16 frames | 44 frames: 4.4 words a second |
| "ground: stopped" at full strength | 71 frames | 71 frames |
| text blocks at once (the lane's count) | 3 at most | 3 at most |

- **A departure from the instruction, stated.** The instruction was to bring the line in with line 2 at frame 70. At frame 70 the
  eight words would have had 37 frames (5.2 words a second). The review's own RV-16 asks for the cue on "and the air", about
  frame 58, so both findings are met by the one earlier cue. The cue is a spoken word of the shot ("and", 2.42 s); nothing was
  moved by hand, and the retiming log is empty.
- **Found in this pass's proof stills, and fixed.** With the line at the size of the lines above it, the cloud leader ran through
  its right end (by the same geometry it did so in oe1 too, while the line showed). The line is now set at the disclosure size (the size of the two
  disclosure units on the right, 32 against 35) and 2 px higher; over the 51 frames on which both show, the leader comes no
  nearer than 13.9 px. The spec carries this as a rule (10 px or more) and the check fails below it.
- **At 480 wide** (the maker's own look at a reduction of frame 80): the left column is three lines of status, the disclosure
  line and the panel; the disclosure reads at the size of the right-hand units. It is one line more than oe1 showed for most of
  the shot, and the same picture oe1 showed on frames 91 to 106. The maker does not find it too crowded; that is the reviewer's
  to say. **If it is, the alternative is the review's own second option: drop the line**, because the panel's "schematic" label
  and shot 01's carried disclosure stay on screen. That is a disclosure decision and is not taken here.
- **Declared: the line names arrows that are not there yet.** The three arrows arrive on "sea" (frame 79), so the line is whole
  about 14 frames before the first arrow starts to draw (frame 78) and 22 before the arrows are whole. If that reads oddly the other alternative is to bring the arrows in on the same
  word; the arrows were left on "sea" because the narration names the sea there.
- **Declared: RV-12 is not better.** By a viewer's count the left column's texts now stand together from frame 58 instead of 70.
- Cuts: frame 0 is identical to oe1's (mean difference 0.0), so the 01 to 02 cut is as reviewed. The last frame differs from
  oe1's only in the disclosure line; the luma step into shot 03 is -5.8 (was -5.8).

Judged by the maker on: frames 60, 66, 80, 100 and 106 at full size, and frame 80 reduced to 480 wide.

### Shot 04 (RV-20 low, RV-21 low)

**RV-20.** In oe1 the two moving Earths were slowed by mixing two rendered frames at whatever phase the rate gave, so a pure
frame (sharp) stood beside a half mix (soft). Each Earth is now sampled in time the same way on every frame:

- Case 1 (the ground stops): a pair of neighbouring frames at a fixed quarter-frame phase, the reviewer's proposal. Every frame
  is the same 75/25 mix; no frame is pure and none is a half mix.
- Case 2 (a slow fade): the rate changes on every frame, so no fixed phase exists. Three neighbouring frames are mixed with
  quadratic B-spline weights, whose spread in time is the same at every phase (and whose weights are never negative).
- Case 3 (no spin left): one rendered frame, as before.

The edge measure (mean absolute difference of neighbouring luma values in a 500 px box on each Earth, on the **encoded** clips;
the scale differs from the reviewer's, the alternation is the same one):

| | oe1 | oe2 |
|---|---|---|
| Case 1, frames 150 to 153 | 11.49, 10.40, 11.42, 10.40 | 10.71, 10.71, 10.71, 10.70 |
| Case 1, mean and largest frame-to-frame step, frames 80 to 217 | 0.602, 1.197 | 0.006, 0.068 |
| Case 2, frames 150 to 153 | 10.68, 11.24, 10.48, 11.84 | 10.55, 10.64, 10.47, 10.65 |
| Case 2, mean and largest frame-to-frame step, frames 115 to 217 | 0.537, 1.353 | 0.091, 0.191 |
| Case 3, frames 180 to 217 | 11.64 on every frame | 11.64 on every frame |

What this cost, declared:

- Every frame of Cases 1 and 2 is now a mix, so both are evenly a little softer than Case 3 (10.7 and 10.5 against 11.6 on this
  measure). It is a standing difference between a still Earth and two moving ones, not a pulse. In oe1 every second frame was
  this soft.
- Case 2 keeps a small residue (a mean step of 0.9 per cent of the measure from frame to frame, against 4.9 before): the
  three-frame mix is equal in spread, not identical in content.
- Case 1's ground comes to rest on frame 78 (oe1: 75). The quarter phase needs the clouds to drift exactly half a rendered frame
  a film frame, and that fits MV-1's last frame only from frame 78. The brake still falls inside the spoken "dead" (frames 73.6
  to 92.8). The cloud drift after the stop is 0.50 rendered frame a film frame (oe1: 0.49).
- Case 2 ends its fade a quarter of a degree short of Case 3's pose (rendered frame 282, not 283), because a three-frame mix
  centred on 283 would draw in the first braking frame.
- Mixed frames can double fine detail. Neighbouring rendered frames differ by 0.25 degree (about 1.2 px at the disc's centre at
  this size; the outer two of Case 2's three by twice that, at small weights); the maker saw no doubling in 2x crops of frames
  150 to 153. **Not watched in motion**: whether any pulse or doubling is
  seen at speed is the reviewer's.

**RV-21.** The near-black opening was a fault, not an intended dip: the rings and the heading were cued on the spoken "Three"
(frame 4) with the lane's fade, so the cut landed on the tag alone. Both are now whole on frame 0.

| | oe1 | oe2 |
|---|---|---|
| mean luma, frames 0 to 8 | 1.0 rising to 2.2 | 2.4 on every frame |
| luma step at the 03 to 04 cut | -27.0 | -25.6 |
| "Three cases" at full strength | 51 frames | 60 frames (it leaves where it left) |

The step down at the cut stays, in kind: the shot opens on a dark slate of three empty rings by design, and each Earth arrives
on its spoken word. Only the ramp after the cut is gone.

**The 04 to 05 cut.** The last frame's mean luma is 25.1 in both builds; the step into shot 05's first frame is +37.9 in both,
by the maker's measure on the encoded clips (the reviewer measured +38.5 on oe1). Unchanged in kind.

Nothing else moved: the tag, the three case tiles and their frames (all three together for the same hold as oe1), the arrows,
the credit unit and every string are oe1's, and a test pins it.

Judged by the maker on: frames 0, 60, 79 and 217 at half size, and 2x crops of frames 150 to 153 of both encodes.

## 12. Each remaining low finding of the review on these five shots

| Finding | Where | Disposition |
|---|---|---|
| RV-10 | 01, title fold | **Needs a person's viewing** at speed. Left: shot 01 stays byte for byte this round. If it pops, the fold is lengthened by 6 frames. |
| RV-11 | 01, no disclosure in the first 3 s; no time-lapse label in the first 3.4 s and the last 2.2 s | **Needs a contract decision** (lane rule R5; section 13). Left: shot 01 stays byte for byte. Holding the time-lapse label to frame 250 is a small change once decided. |
| RV-12 | 01 and 02, texts by a viewer's count | **Left, with the reason**: the two disclosure units are carried from shot 01 into 02 and must match at the cut, so merging them is one change to both shots and waits on RV-11's decision about the same units. In 02 the count is no lower in oe2 (section 11). |
| RV-13 | 02 (medium) | **Fixed now** (section 11). |
| RV-15 | 02, no tag after the stop | **Needs a contract decision** (es01; section 13). |
| RV-16 | 02, six words in 1.54 s | **Fixed now**: cued on "and the air"; 44 frames. |
| RV-18 | 03, the sky's turn | **Needs a person's viewing**: "against the stars" or the Earth drifting. Left. |
| RV-19 | 02 to 03, clouds freeze on the cut | **Left, with the reason**: none needed with the review's tag, which is the one for the cut; 'The question' is whole by frame 6. |
| RV-20 | 04, sharp and soft frames | **Fixed now** by measurement; in motion it **needs a person's viewing**. |
| RV-21 | 04, near-black opening | **Fixed now**: a fault, not a dip. |
| RV-22 | 04, credit lines 3 px apart; Cases 1 and 3 alike in a still | **Left, with the reason**: the credit unit ends at the title-safe floor with the caption zone under it and the case tiles above it, so more leading means moving the Earth row, which this round was told not to disturb. Cases 1 and 3 differ by motion by design: **a person's viewing**. |
| RV-25 | 65, 49 words in 7.1 s | **Needs a person**: the rights owner's decision whether a card readable on pause is enough. |
| RV-26 | 65, text over shot 64's labels for 11 frames | **Needs a person's viewing** at speed; a dip through black is the alternative. |
| RV-14, RV-17, RV-23, RV-24 | contract-tag variant only | No work: that variant is kept as the comparison only. |

## 13. What the owner is asked at the v5 freeze

One item, for the contract's owner. The maker and the reviewer do not decide any of it.

| Row | Contract v4 says | The clips for the cut show | Asked |
|---|---|---|---|
| es01 (shot 02) | the case tag reads 'Case 1: the ground stops'; the question bar stays until the stop | 'Today' carried from shot 01 and leaving as the ground stops; no tag after it (RV-15); the bar fades as the ground brakes | Accept the review's tags and the bar's exit for shot 02? |
| es02 (shots 03, 04) | the case tag on both shots reads 'Today' | 'The question' on both | Accept 'The question'? |
| es15 (shot 65) | the corner tag 'Today' on shots 64 and 65; no shot without a corner tag | no tag on the credits card | Accept the card without a tag? |
| es02 and plan row 04 | the caption 'Earth held still for the question' with the held globe on both shots | the caption arrives late in shot 03 and is absent from shot 04, where it would be false beside two Earths that turn | Accept the caption moved in 03 and dropped from 04? |
| R-D4 (plate-seconds count) | a plate shot counts when the rendered planet fills a third of the frame | shot 04's three small Earths reach a third only once all three are on screen | May shot 04 leave the plate count, or count from that frame? |
| lane rule R5 (RV-11) | a rendered Earth carries its disclosure while it is on screen | shot 01 has no disclosure for its first 3 s, and no time-lapse label for its first 3.4 s and last 2.2 s | Accept the clean opening, or hold the labels longer? |

## 14. Second pass: generator, tests, review request

- `docs/media-studio/render/composite/openend2.py` is new and holds everything of this pass; it patches the first pass inside a
  context and puts it back, so `openend.py` is byte for byte the file the standing builds name. Specs:
  `shots/shot-02-oe2.json`, `shots/shot-04-oe2.json`. The checks it adds fail a build when: a moving Earth's mix differs from
  frame to frame, a mixed frame reaches past the plate's frames or into the wrong part of the brake, two consecutive frames are
  the same, the rings or the heading are not whole on frame 0, the disclosure or the line above it stands under 40 frames, or
  the cloud leader comes within 10 px of the disclosure.
- Tests: `tests/test_openend2.py`, 24 passed. The whole lane suite after this pass: 25 failed, 620 passed, 4 skipped; the 25
  failures are, name for name, the ones the suite had before the first pass (none is in these files), and the passes rose by this
  pass's 24 and by other work in the lane.
- No paid call, no GPU job, no generator model.

For the independent retest (a reviewer who did not make these): class RV-13, RV-16, RV-20 and RV-21 as FIXED, OPEN or REGRESSED
on the two oe2 clips, watched in motion at full size and at phone size, in sequence with their neighbours (01, **02**, 03,
**04**, then the accepted 05). To look for: the disclosure line read in time, and whether it reads oddly ahead of its arrows;
the left column's crowding at 480 wide; any pulse or doubling in Cases 1 and 2; Case 3 looking crisper than the other two; the
ground's stop in Case 1 three frames later than before; the cut from shot 03 onto the slate.
