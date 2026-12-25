# Version 7, lane A ("ground"): proof stills and clips (maker's state; nothing here is accepted)

Stills: `<scratchpad>/v7/a/shot-NN-fFRAME-{new,old}.png`, 1920x1080. Cues, strings, frame
counts and cloud phase are those of the clips in use. No new asset, fetch or paid call.

| Shot | Finding | Change | Proof frames |
|---|---|---|---|
| 2 | W06 | Stick-line figure in the inset is now a solid, sun-lit silhouette over a ground bar; after the stop it leans with its momentum and leaves a short trail. Same box, label and cues | 0, 72, 99 |
| 6 | icons on the planet | The globe lifts (frames 4 to 36, from shot 05's framing) and the Newton diagram (body, bus, passenger, forces) stands in a bordered `schematic` strip under it. `Newton's first law` heads the strip. The bus rolls in at 6.0 s so the strip is not empty. Air and sea arrows stay on the globe. Review fixes applied: bus starts at x 1120, the air and sea arrows move 10 degrees east (and one more air arrow moves west, off the `east` legend); the `schematic` note is 52 px (also shot 9) | 90, 145, 150, 160, 230, 250 |
| 7 | W02 | The globe glides to the right (frames 0 to 30, from shot 06's end framing); every speed line stands on black beside it. The equator arrow is kept, on the visible side | 0, 50, 200 |
| 9 | icons on the planet | Car, boulder and person are in the strip on one ground bar, with equal arrows and `same starting speed`; all three slide at one speed. The shot opens on the full globe, which lifts as the strip arrives. The equator line stays on the globe | 0, 130 |
| 17 | F03 | The top spin arrow fades in at full length instead of drawing on from a detached dash | 0, 92, 210 |
| 20 | G06 | Layer arrows removed; layer flow and cloud drift set to zero. Review fix applied: no bands are added | 0, 100, 155, 180 |
| 54 | R-D4 | Globe radius 490 px (was 392), left of frame; strip, labels and arrows on the right. Same maps, clouds, light, rim, strings and cues (`shot54.py`, which imports v21a read only). The navy wash is replaced by the composite shots' near-black sky with faint stars: against navy the R-D4 tool found no limb | 0, 150, 340 |

Run: `shots_close.py 6|7|9`, `shot17.py --out`, `shot20.py --out`, `shot02.py --out DIR` (all `python -B`, `EAV_SCRATCH`
set); `shot01.py`. Clips go to `media/diagram-master-v22a/` (shot 1: `media/composite-master-v22a/`).

## Clips (`media/diagram-master-v22a/`, not committed)

| File | Frames | Format | sha256 |
|---|---|---|---|
| composite-master-v22a/shot-01.mov | 251 | H.264 yuv422p10le | 60e4cef32f64c151f0c984808e93e9793abc879d41392892e34a5ac53fb5c5b8 |
| shot-02.mov | 107 | ProRes 10-bit 4:2:2 | 182bb5f28df2452b3b1b854e8e1759617f7efca54dca4645eba1dbe15f152251 |
| shot-06-finished.mp4 | 258 | H.264 yuv422p10le | 22165ab75366914399d0aa247bc9c1340d204c29e40f66f72bfa571282dc8808 |
| shot-07-finished.mp4 | 226 | H.264 yuv422p10le | e4e643cfa6a8d39b6d51a8cf994b13c4e82ce20ecf9eb1a54563f1863fe2c0b2 |
| shot-09-finished.mp4 | 185 | H.264 yuv422p10le | e194f20ec7dfd05455568deb74a38c0a677738fb008a186f6d6d5907e96c0119 |
| shot-17-finished.mp4 | 278 | H.264 yuv420p | ed218a8b59385a420e723547194e06524fb06087fa015b98c918db0e7ed03104 |
| shot-20-finished.mp4 | 204 | H.264 yuv420p | 569b2047884faffe4fd1ab69f116135e976ee2e1ba07cf739f458da4a6a3604e |
| shot-54-finished.mp4 | 358 | H.264 yuv422p10le | b4d01ef4bdfd174d615220eb476ccd1ce390cce74eef5a3a8c2926630d237602 |

All 1920x1080, 24 fps, bt709 tv range; frame counts counted by decoding. First, middle and last decoded frame of each
clip were looked at: none is empty and no text or mark of ours is under the emblem area.

R-D4 (`master-v21/measure_rd4.py --clips --only 2 7 54 --clip ...`; exit 2 because `--only` gives no film verdict):

| Shot | Frames counted | Radius px | Least planet fill | Most overlay cover |
|---|---|---|---|---|
| 2 | 107 of 107 | 493.8 to 494.0 | 0.369 | 0.008 |
| 7 | 226 of 226 | 795.2 to 882.4 | 0.399 | 0.0 |
| 54 | 358 of 358 | 499.2 to 502.7 | 0.378 | 0.0 |

Shot 17 is `manim` in the EDL, not `earth-scene`, so the tool does not count it. The film-wide share was not run.

## Clip review fixes: title-safe (x 96 to 1824, y 54 to 1026)

`safe.py` now stops the render if the ink of any lettering leaves title-safe or enters the emblem area (x 1760 to 1872,
y 48 to 160). It reads the call that paints the letters (`lib.text`, the case tag, the vector engine's painter with the
push-in applied). Shots 2, 6, 7, 9, 17, 20 and 54 passed it on every frame; 20 and 54, re-rendered into scratch with it on,
give the same files byte for byte. Shot 1 is not painted by code (its credit is moved pixels): its build measures the
finished credit on every frame.

| Shot | Change |
|---|---|
| 1 | Credit 24 px left, nothing else (`shot01.py`). Ink x 1464 to 1823; 7 px from the planet at the closest |
| 2 | Credit 18 px left. Ink x 1466 to 1823; 9 px from the planet. Decoded against v21a, it differs only in the credit and the inset |
| 6 | Strip keeps its top (y 692) and is cut by 28 px at the foot; `schematic` rises with the foot. Raising the whole strip 28 px, as the review wrote, would have covered the lowest sea arrow by 16 px (frame 179). Now 12 px clear at the closest, as in the reviewed clip; no frame touches it |
| 7 | Both credit lines 12 px up |
| 9 | Whole strip 28 px up, as written. Its top is now y 664; shot 6's stays 692 |
| 17 | Found by the check, not by the review: the push-in carried `-hour day` 1 faint pixel past x 1824 at the end. The amber line stands 3 px left |

Shot 1 proof (`shot01.py --prove`): the old shift rebuilds the accepted file byte for byte (529e73c8...); before encoding,
no sample of 251 frames differs outside the credit rectangle (1454, 290, 1858, 536). After encoding the two files differ
elsewhere only by x264 noise (mean 0.34 ten-bit codes against the accepted clip, whose own coding error is 0.58).

## Not done, or for the reviewer

- Motion, fades and cloud drift were not watched in real time.
- Shot 54's sky is now near-black; shot 55, which follows it, keeps the navy wash.
- Shots 6, 7 and 9 keep the MV-2 view's plain black sky; no star field was added.
- Shot 17's globe shows cloud (unchanged from the clip in use), while es04 says "no cloud layer" for that scene's
  plates. The proof review ruled it a vector-lane globe, not a plate.
- The car, boulder and person are still line glyphs; only their place changed.
