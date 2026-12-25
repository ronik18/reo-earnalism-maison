# Version 7, lane A ("ground"): proof stills (maker's state; nothing here is accepted)

Stills: `<scratchpad>/v7/a/shot-NN-fFRAME-{new,old}.png`, 1920x1080. No full clip is rendered. Cues, strings, frame
counts and cloud phase are those of the clips in use. No new asset, fetch or paid call.

| Shot | Finding | Change | Proof frames |
|---|---|---|---|
| 2 | W06 | Stick-line figure in the inset is now a solid, sun-lit silhouette over a ground bar; after the stop it leans with its momentum and leaves a short trail. Same box, label and cues | 0, 72, 99 |
| 6 | icons on the planet | The globe lifts (frames 4 to 36, from shot 05's framing) and the Newton diagram (body, bus, passenger, forces) stands in a bordered `schematic` strip under it. `Newton's first law` heads the strip. The bus rolls in at 6.0 s so the strip is not empty. Air and sea arrows stay on the globe | 0, 90, 230 |
| 7 | W02 | The globe glides to the right (frames 0 to 30, from shot 06's end framing); every speed line stands on black beside it. The equator arrow is kept, on the visible side | 0, 50, 200 |
| 9 | icons on the planet | Car, boulder and person are in the strip on one ground bar, with equal arrows and `same starting speed`; all three slide at one speed. The shot opens on the full globe, which lifts as the strip arrives. The equator line stays on the globe | 0, 130 |
| 17 | F03 | The top spin arrow fades in at full length instead of drawing on from a detached dash | 0, 92, 210 |
| 20 | G06 | Layer arrows removed; layer flow and cloud drift set to zero. Each layer is lit by a still band as its name is spoken; bands go out at `spin: none` | 0, 100, 180 |

Run: `shots_close.py 6|7|9`, `shot17.py --out`, `shot20.py --out`, `shot02.py --out DIR` (all `python -B`, `EAV_SCRATCH`
set). Clips go to `media/diagram-master-v22a/`.

## Not done, or for the reviewer

- No clip is rendered: motion (the two globe moves, the trail, the bands) is unjudged, and `shot02.py --out` has not
  been run. Shot 02's new stills come from the still path, with the same voluntary-label filter, not from the encoder.
- Shots 6, 7 and 9 keep the MV-2 view's plain black sky; no star field was added.
- Shot 17's globe shows cloud (unchanged from the clip in use), while es04 says "no cloud layer" for that scene's
  plates. Whether the row reaches this vector-drawn globe needs a reading; it was not changed here.
- At 390 px the strip's `schematic` note is small.
- The car, boulder and person are still line glyphs; only their place changed.
