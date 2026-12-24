# V18 style pass: D03, N05, D06 (and N13) of the revision 2 review

Maker's hand-off, 24 December 2026. Nothing here is accepted: no independent reviewer has judged these clips or this mix,
nobody has watched them in real time and nobody has listened to the sound. No paid or metered call was made. Nothing was
committed, pushed, uploaded or assembled into a full master. Earlier versions' files and `master-v18/` were not edited.

## Clips (folders under `production/audiovisual/earth-stops/media/`)

| Shot | File | Frames | Bytes | sha256 |
|---|---|---|---|---|
| 6 | `diagram-master-v18-style/shot-06-finished.mp4` | 258 | 8115791 | `4f1641e18f8008e1679d3aa492c0cdbc191b1256e5946a0f188d92d21cdfeb8c` |
| 9 | `diagram-master-v18-style/shot-09-finished.mp4` | 185 | 5506438 | `6aa04ada4240db0125f9d338ee86dafd4f550cc7a45b0c500933fa07bad21525` |
| 30 | `diagram-master-v18-style/shot-30-finished.mp4` | 381 | 9702232 | `3029658ae9566941315bce6794a9a062501634c54928b75d1c77f4d87e434f08` |
| 35 | `diagram-master-v18-style/shot-35-finished.mp4` | 208 | 4533476 | `17c22e08221d222d6f8ac2c91c2481a24539ff02edd3f8de5d4bce2a94ebf211` |
| 54 | `composite-master-v18-style/shot-54.mov` | 358 | 432888954 | `a5990d7bdcd54ad19335025021651adf4199bf01f46e1fc24ddfff00e94bb6b8` |

Frame counts equal timing v7 (packet count read from each file). Words, figures, cues, positions and motion of the v17 clips are
kept, the v17 wording changes included. Each folder has a `.media.json`; the objects are **not** pushed to the private store.

## What changed, shot by shot

- **6 (0:37.50) and 9 (1:07.42), D03.** The smeared flat ground is replaced by a landscape rendered in Blender from our own
  procedural code (`rev_v18_style_plates.py`): a road on the floor line, rocky ground with real cast shadows, distant ridges, a
  dusk sky and a low sun from the left. Shot 6's sea cue cross-fades to the same view with water behind the road. The bus, cube,
  car, rock and person are the v17 lit sprites, unchanged.
- **30 (3:53.79), N05.** The flat half-grey disc is a lit, cratered Moon drawn by code (`rev_v18_style_bodies.py`): maria and
  named craters at approximate published places and sizes, procedural small craters, relief exaggerated to read at this size,
  light fixed from the left with cast shadows, turning once with the ground dot as before. It is a drawing, not a photograph or a
  map. The v17 -178 / +117 °C rewording is kept.
- **35 (4:35.92), D03 and N05.** The striped ball is a lit sphere tilted 15 degrees, with the globes' own light, atmosphere rim
  and halo, and soft streaks turning eastward. Belt edges stay at sin(latitude) = ±1/9, 1/3, 5/9, 7/9 (none at 30 or 60
  degrees); the "schematic" tag, the words and the dimming are unchanged; no wind arrows or continents.
- **54 (7:26.88), D03.** The panel's soil strip is a window on the same lit landscape and the four arrows are shaded as rods.
  Card, words, glyph positions, globe plate and camera are the v17 build's. The voluntary credit stays removed (labels_v15).

No downloaded art, texture or AI-made picture is used in any of them.

## Looked at

Sample frames decoded from the finished clips, at full size or half size; shots 6, 35 and 54 also at 390 px wide beside the
neighbouring globe shots (54 from its first render), shots 9 and 30 there from stills of the same driver and at 480 px from the
clips. Not every frame was looked at. Labels are readable
and nothing on these five shots reaches the emblem's box (top right, x 1760-1872, y 48-160). The first shot 54 render let "back
to the rock" cross the new window's lower rim; the window was shortened and the clip rendered again.

## Sound: D06

New mix: `media/sound-mix7/mix7-master-24bit.wav`, 536.625 s, 48 kHz 24-bit stereo,
sha256 `c4c668f2892c76661e479a391dbe24d8ab41fb9a19489f89ca6e39ec4dd91e2d`. Built by `sound/mix7/build_mix7.py`; figures in `sound/mix7/mix7-record.json`.

- Mix 6 is bit-identical up to 526.68 s (last word ends 526.63 s), so every narration sample is unchanged; it is also identical
  after 530.125 s. Length unchanged.
- From 526.68 s the end sequence's own score stem (already in the film) is carried: a hush 8 dB under the card level through
  the closing hold, rising into the card; it hands over to the join's copy of the same samples at 528.625-530.125 s. The join
  plan is unchanged.
- Measured on the joined sound (`master-v17/join_end.py ... audio`, AAC 256k): **-14.1 LUFS integrated, true peak -1.9 dBTP,
  LRA 2.9** (mix 6 joined the same way: the same three figures). The 2.0 s silence at 526.63-528.63 s is gone at both -60 and
  -50 dB. Three silences of 0.3-0.45 s remain (104.0, 233.5 and 545.0 s), identical in mix 6.
- `eav audio-check` was not re-run: nothing under or before the narration changed, so R-C2's narration floor and R-C3 read as
  mix 6's record. A lane should still run it on mix 7.

**For root to read.** Contract v11, scene es15, says the closing text stays "through the silent closing hold", and `join_end.py`
documents that hold as silent on that row. Mix 7 reads "silent" as "without words". If root does not accept that reading, keep
mix 6 and leave D06 open; a frozen row is not edited.

## N13 (stems): not done

The mix 6 narration and music stems are not on disk. Exporting them needs mix 5 reproduced (`master-v7/mix5.py` arrange_mix,
then arrange_mix3 with `--fast-gap-at 416.46`) and then `sound/mix6/build_mix6.py --repro DIR --out OUT`, which writes the
music stem and refuses unless the narration stem matches mix 5's record. It was not run: the CPU was taken by the renders.

## How a lane pins this

- `inputs/picture-fixes.json`, `pending` rows: `shot`, `folder`, `file`, `sha256`, `bytes`, `frames` from the table (these replace
  the v17 rows for shots 6, 9, 30, 35 and 54). They have no acceptance yet; an independent review of these hashes comes first.
- `run_master.py`: `B.MIX = B.EARTH / "media/sound-mix7/mix7-master-24bit.wav"`, `B.MIX_SHA` = the hash above, and its
  "mix 6" messages renamed. Nothing else changes.

## Left open

- Independent review of the five clips and the mix.
- Shots 32 and 62 use the same accepted Moon drawing code as shot 30 did before; they were not in this pass's list and are
  unchanged, so their Moon no longer matches shot 30's.
- The plates and sprites are still plainly rendered props, not photographic; nobody has judged whether they now reach the globes'
  standard.
- Media objects and the plates are local only.

## Code and plates (sha256)

| File | sha256 |
|---|---|
| `production/audiovisual/earth-stops/master-v15/composite/rev_v18_style.py` | `89be19fe5da3b8e4683ca4b77c65de9441216b29d84a22d95f9f5aaf92e9e21f` |
| `production/audiovisual/earth-stops/master-v15/composite/rev_v18_style_bodies.py` | `99dae1a6f8ecc6be2591e5866d976c8f02d8ea86af8aede89263cf5e78914abf` |
| `production/audiovisual/earth-stops/master-v15/composite/rev_v18_style_plates.py` | `7b282533c7cf43304a30a915807b73918dc9d000f8be0c54f8ca634fb2f9d4af` |
| `production/audiovisual/earth-stops/master-v15/composite/rev_v18_style_54.py` | `77378a9387702c6a033229f7e5a9462e593acd0e4270f98835b7616d2cd273ef` |
| `production/audiovisual/earth-stops/sound/mix7/build_mix7.py` | `01faf4c2fe4357521e5366d16bb79ec6700078fe94521f16846296d4e697e89d` |
| `production/audiovisual/earth-stops/sound/mix7/mix7-record.json` | `b8ec31c6489fd6b5b176cdfe01bffb3df85acb314c4fe2330de7c99e9a60f29a` |
| `stage-land.png` | `ffe64066d8e937dc1d54e2b8a6f46c75a42cdd9e31011ef9e43b159da5d62a59` |
| `stage-sea.png` | `03ce29bafa2e02b74d75e48ccba377a7e66ce01d58f54a79b5399dd672d3f27c` |
