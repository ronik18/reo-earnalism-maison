# Independent review: fix-pass-3 diagram clips 10, 17, 35 and 62

Earth flagship, "What would happen if Earth stopped rotating?". 1920 x 1080, 24 fps, no audio track.
Reviewer: an independent review agent that did not make these clips. Written 2026-12-18.
Clips: `production/audiovisual/earth-stops/media/diagram-clips-fix3/shot-NN-finished.mp4` for NN = 10, 17, 35, 62.
The sha256 of each file matches the value in the README's "Fix pass 3" section. Frame counts (by decoding) are
10: 234, 17: 278, 35: 208, 62: 140. Each equals its spec's `frames`.
Findings checked: V64, V105, V106, V107, V108 from `evidence/review-fix2-clips-20261218.md`.

## Read this first

- This review accepts or rejects single clips only. It does not accept a scene, the cut or the film, and it is
  not a release decision.
- All numbers below are my own measurements on decoded frames, not the maker's.

## Method

- Each fix-3 clip and its fix-2 clip were decoded once, side by side. For every frame I measured the mean
  frame-to-frame luma step, any pixel at luma 120 or more at y 929 and below (the caption zone), and where the
  fix-3 frame differs from the fix-2 frame.
- I looked at every 12th frame, every cue frame from the spec, and the frames 6, 12 and 24 after each cue, on
  contact sheets with the title-safe box (x 96-1824, y 54-929) drawn in, and at full size where it mattered.
- The cue times in the four specs are unchanged from fix pass 2 (the only spec change is the flattening value in
  shot 17), so timing was checked against the same cues: no label arrives at a different frame than before.
- Whole-clip results: no pixel at luma 120 or more in the caption zone in any frame of any clip. Largest mean
  frame step: 10: 4.17, 17: 4.52, 35: 3.87, 62: 4.36. The largest steps are at cue frames (fades) and none is
  a jump.
- Shot 10: the fix-3 frames differ from fix 2 only around the unit label (x about 258-413, y 569-627) apart
  from grain. The rest of the clip is the clip that was reviewed in fix pass 2.

## Findings

| Finding | Shot | Status | My measurement |
|---|---|---|---|
| V64 | 10 | CLOSED | Ink runs on the unit row, frames 24, 120 and 233: `m/s` ends at x 390 / 375 / 363 and `0` starts at x 422 / 407 / 395. Gap 31-32 px on all three (fix 2: 9 px). It reads `m/s 0`. Left edge of `m/s` is x 259 or more, inside title-safe. |
| V105 | 17 | CLOSED | Ellipse fitted to the whole limb (outermost edge on rays every 1 degree; rays through the side arrows, the spin arrow and the caption text left out; median fit residual 0.6-1.3 px). Width x height in px: f0 571.8 x 564.1 (0.986); f48 573.0 x 566.9 (0.989); f96 573.8 x 571.8 (0.997); f144 581.2 x 575.9 (0.991); f192 584.9 x 581.1 (0.994); f240 592.8 x 581.8 (0.981); f277 595.0 x 581.8 (0.978). The same method on the fix-2 clip gives 0.911 (f0), 0.919 (f96), 0.905 (f240). On frame 0, which has no arrows, a plain threshold box gives 560 x 560. So the globe is now drawn round to within about 2 per cent, against 9 per cent before. The method cannot resolve the 0.34 per cent of the WGS 84 flattening (2 px on this globe), and the night limb is faint, so the small scatter is measurement, not a sign of exaggeration. R-B1 is met in the clip as far as a frame can show; the render-parameter record (0.99664718933 in the spec) is the maker's. |
| V106 | 17 | CLOSED | Right centrifugal arrow ink (with glow) ends at x 961 on frames 180, 240 and 277. `one estimate` starts at x 1025: gap 64 px (fix 2: arrow to x 996, text at x 1015, 19 px). The arrow no longer points into the word. |
| V107 | 35 | CLOSED | `schematic` ink y 757-804 (no descenders). The amber line's ink starts at y 868: 64 px apart (fix 2: about 20 px). They read as two separate items. |
| V108 | 62 | CLOSED | Title `TIDES: THE MAIN BRAKE` ink x 112-838, y 197-231. Nearest planet limb pixel to the title's ink: 51 px at frame 84, 49 px at 90, 41 px at 108, 30 px at 139 (the camera pushes in). The title stands clear of and to the left of the planet; it no longer sits on the limb. The README's "about 65 px" does not match my measurement; the smallest gap is 30 px, at the last frame. It still passes the maker's 24 px rule. |

## New or changed defects found in this pass

| Id | Grade | Shot | Frames | What |
|---|---|---|---|---|
| V118 | Low | 35 | 155-207 | The amber line moved down 23 px. Its descenders now end at y 927, 2 px above the caption zone (y 929). It is inside the rule, but with no margin: a platform caption or a phone crop will sit right on the takeaway. Moving it up 10-15 px would still keep 50 px under `schematic`. |
| V119 | Low | 35 | all | The disc is drawn smaller (the maker gives R 215 against 230). That works against V99 (still open, Medium partly open): the planet was already under the asked size. Not a new failure, but the fix made V99 worse. |
| V120 | Low | 62 | 139 | Accuracy of the maker's note only: the title-to-limb gap is 30 px at the last frame, not about 65 px. No change needed in the clip. |
| V121 | Low | 17 | 92-277 | The spin arrow above the north pole sits about 4-6 px above the top limb, and its glow touches the limb. This was the same in fix 2 (both the arrow and the limb moved up together), so it is not new. Listed so it is not lost. |

Checked and found clean:

- Shot 17: `about 22-hour day` ends at x 1816, inside title-safe (1824), 8 px in (fix 2: 1804). `schematic, not to
  scale` ink ends at y 924 (fix 2: 916), 5 px above the caption zone. Both are inside the rules; both moved
  closer to the edge, but by small amounts. The left arrow is clear of the limb. Reading order is unchanged:
  marker, `600 million years ago`, `one estimate` (frame 173), `about 22-hour day` (frame 225).
- Shot 35: the eyebrow `TODAY'S WIND BELTS` ink ends at y 231. The top of the dashed axis is about y 250 (19 px;
  it was 6 px in fix 2) and the spin arrow's top about y 264 (33 px). The leader from `the planet's turning`
  now ends at the arrowhead and runs about 25-30 px clear of the right limb. So the crowding at the top of
  the shot (V112) is better.
- Shot 62: `not to scale` ends at x 1819 at frame 139, inside title-safe. `biggest influence` (baseline about y
  150) is clear of the upper-right tide arrow (about 60 px). The cue order is unchanged: the Moon and
  `biggest influence` at 78, the title at 87.
- Shot 10: nothing new. The carried items from fix 2 are unchanged.

## Verdicts

| Shot | Verdict | Why |
|---|---|---|
| 10 | ACCEPT AS A CLIP | V64 is closed. No new defect. |
| 17 | ACCEPT AS A CLIP | V105 and V106 are closed. Only lows: V121 (carried), V103 and V102 (carried). V99 is carried (Medium partly open) and stays with root's earlier ruling on V99; it is not a new defect of this pass. |
| 35 | ACCEPT AS A CLIP | V107 is closed. New lows only: V118, V119. V99 is carried as in 17. |
| 62 | ACCEPT AS A CLIP | V108 is closed. Only lows: V120, V67 (carried), V114 (carried). |

Note on V99: this review does not close or re-grade V99. If root holds V99 at Medium for shots 17 and 35, those
two clips stay under that earlier open item, whatever this pass says. This pass did not make 17 worse; it made
35 a little worse (V119).

## What I could not judge

- Sound, the narration and how picture and voice play together. The clips have no audio.
- The cuts in and out of the neighbouring shots, and grading against the plates.
- A real phone or television screen, colour on a calibrated display, or a platform re-encode. I did not
  repeat the 390 px phone check in this pass.
- The flattening to better than about 1-2 per cent. A rendered frame cannot show the 0.34 per cent of WGS 84
  directly; I can only say the globe is round within the precision of the measurement and no longer
  squashed by 8-9 per cent.
- Every frame by eye: I measured every frame by script and looked at about one frame in twelve plus the cue
  frames and the frames after them.
- Facts, sources, rights or clearance.
