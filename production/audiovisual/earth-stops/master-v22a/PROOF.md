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
set). Clips go to `media/diagram-master-v22a/`.

## Clips (`media/diagram-master-v22a/`, not committed)

| File | Frames | Format | sha256 |
|---|---|---|---|
| shot-02.mov | 107 | ProRes 10-bit 4:2:2 | dcc747b7d7cfb9552188910e61d907290de43d22fb613f8ed7d973097b13c9bb |
| shot-06-finished.mp4 | 258 | H.264 yuv422p10le | 99dafc42c4281efd95a62a8f1de21fba945ac8a1fe2f8b9a93c5df89090613ce |
| shot-07-finished.mp4 | 226 | H.264 yuv422p10le | cea1113d46857633d9bdf220bdb039de6228f5e55999614632a5bf45cf814e52 |
| shot-09-finished.mp4 | 185 | H.264 yuv422p10le | 05734f1840d30bf94e49cc9d6a11b5e71b2cd15c266791eee4f4ef82393b317a |
| shot-17-finished.mp4 | 278 | H.264 yuv420p | ea56fecf990e3fbdb1ac8f5fcc1dcbd14ddaa5a09f1338105eb90890e1ff1aaf |
| shot-20-finished.mp4 | 204 | H.264 yuv420p | 569b2047884faffe4fd1ab69f116135e976ee2e1ba07cf739f458da4a6a3604e |
| shot-54-finished.mp4 | 358 | H.264 yuv422p10le | b4d01ef4bdfd174d615220eb476ccd1ce390cce74eef5a3a8c2926630d237602 |

All 1920x1080, 24 fps, bt709 tv range; frame counts counted by decoding. First, middle and last decoded frame of each
clip were looked at: none is empty and no text or mark of ours is under the emblem area.

R-D4 (`master-v21/measure_rd4.py --clips --only 2 7 54 --clip ...`; exit 2 because `--only` gives no film verdict):

| Shot | Frames counted | Radius px | Least planet fill | Most overlay cover |
|---|---|---|---|---|
| 2 | 107 of 107 | 493.8 to 494.0 | 0.369 | 0.008 |
| 7 | 226 of 226 | 796.4 to 882.5 | 0.399 | 0.0 |
| 54 | 358 of 358 | 499.2 to 502.7 | 0.378 | 0.0 |

Shot 17 is `manim` in the EDL, not `earth-scene`, so the tool does not count it. The film-wide share was not run.

## Not done, or for the reviewer

- Motion, fades and cloud drift were not watched in real time.
- Shot 54's sky is now near-black; shot 55, which follows it, keeps the navy wash.
- Shots 6, 7 and 9 keep the MV-2 view's plain black sky; no star field was added.
- Shot 17's globe shows cloud (unchanged from the clip in use), while es04 says "no cloud layer" for that scene's
  plates. The proof review ruled it a vector-lane globe, not a plate.
- The car, boulder and person are still line glyphs; only their place changed.
