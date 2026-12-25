# Version 7, lane B (worlds and figures): proof round and build

Maker's state. Proof stills, then full clips (last section). Nothing is accepted: the maker does not judge these.

Stills (new and version 6, same frame numbers) are in the session scratch `v7/b/`, named `shot-NN-fFRAME-{new,old}.png`.

Code: `shot30.py`, `shot35.py`, `shot41.py` with `lib.py` (`--stills DIR FRAME...` or `--out`); `rev_v22b.py SHOT`
(`--stills DIR FRAME...`, `--check` or `--out DIR`) for 33, 60 and 63 on the V20 vector recipe. No older folder is edited.
No word, figure, frame count or narration changes.

| Shot | Change | Finding |
|---|---|---|
| 30 | Moon and title at full strength from frame 0. Note bottom right, every frame: "rendered from NASA lunar data, not a photograph". Ground is the diagram `G-space` star field. Moon surface and motion unchanged | G05, G09 |
| 33 | Globe radius 270 to 330; loop, arrow heads and beads heavier; labels moved to suit | small dim loop at 4:19 |
| 35 | Featureless globe lit like the film's diagram globes (soft terminator, blue rim and halo). The same nine belts as flat tint, edge lines and evenly spaced dashes, carried by the globe only, in place of the streaks. Globe and heading at frame 0 | G03, G09 |
| 41 | Venus (cloud deck, thin halo) and Mercury (craters in relief, rays) as lit spheres made by code from seeded noise; no map or image; outline ring removed; a little larger (radius 236 to 256); text lines moved down. Venus and the note at frame 0, now reading "drawings, not photographs · sizes not to scale", Mercury dimmed until named | G02, G09 |
| 60 | Axis, ticks, title, day ring, zoom note and "2015" stand from frame 0; globe radius 165 to 212; the bright seam dot on the day ring removed, the dashed feed starts on the ring | G09, small subject |
| 63 | "1.09 ms per century" and its bar arrive 36 frames (1.5 s) earlier, at about frame 149 | G08 |

## Not done, or for the reviewer

- **33 stays cloudless.** The direction asks for the film's clouds on diagram globes, but es08 forbids today's clouds as
  the weather of a planet with no spin, and shot 33 is tagged Case 3. The contract was followed.
- The sharpness and likeness of the drawn Venus and Mercury, and whether shot 35 still reads as banded, need an
  independent eye. Movement was not checked (stills only).
- Shot 60 before the bar grows has an empty plot area by design.
- Framing: `--check` passes for 33, 60 and 63; the text-box check passes on every fourth frame of 30, 35 and 41. No
  text is under the top-right emblem area in the stills.
- Before an assembly: clip manifests and verdicts, as for any new build. Inputs are those already recorded
  (`media/diagram-master-v21b/`, `media/diagram-master-v20b/`); shot 41 reads none.

## After the proof review (`docs/media-studio/direction/earth/v7b-proof-review-20261225.md`)

- **41:** the note's wording was changed exactly as the review asks (the direction names the older string).
- **60:** the review's fix was **not** applied as written. Moving `C60` x from 380 to 335 puts the day ring outside title-safe
  from frame 0 (x 92 px, less after the push-in; limit 96), and the build refuses it (look spec 11.5). The rule was not
  relaxed. Its aim, no dot that reads as a point at 1 ms, is met by removing the dot; the globe did not move. es14 names
  neither the dot nor the ring. For the clip reviewer to judge.

## Clips (`media/diagram-master-v22b/`)

1920x1080, 24 fps, h264 yuv420p, bt709 tv range: the same probe values and frame counts as the clips named in
`master-v21/edl/edl-v21-master.json`. Each has its `shot-NN.manifest.json` beside it.

| File | Frames | sha256 |
|---|---|---|
| shot-30-finished.mp4 | 381 | `996914bbae6d7220dd4cba4e13ad217503ea8c9daebc5fbb3b150bd949db5071` |
| shot-33-finished.mp4 | 234 | `c6b2fa2c0177bc286abffacf6b561d190b20799b84d8118c7b7241200cc181b7` |
| shot-35-finished.mp4 | 208 | `9f0dbaa0794cf394e879e634f3795c48ab8d9feb76a598a76f2661718f042a21` |
| shot-41-finished.mp4 | 295 | `bc54915d739ba541c3f40722a22cb846c5e16255f16738a9c3dd1af1671274ab` |
| shot-60-finished.mp4 | 306 | `70676358b4882c77c3d7f9dfd7077dcf1c855f620660bd11290b801f89c411ce` |
| shot-63-finished.mp4 | 238 | `7dee96281b411abc5badaeed0cb8609969ed12f37cf8cfe39ebd6a21766711b0` |

Checks on the decoded frames (maker's measurements, not a review):

- First frame of every clip shows its subject (pixels above luma 45: 3.4 to 17 per cent).
- Emblem area (x over 1700, y under 210): at most two pixels above luma 60 in any frame of any clip.
- Shot 35: the dashes in seven rows, frames 0 to 40, 60 to 100 and 150 to 190, each moved 5.8 degrees of longitude, the
  globe's own turn (30 degrees over 207 frames). No drift of their own.

## After the clip review (`docs/media-studio/direction/earth/v7b-clips-review-20261225.md`)

Shots 30 and 41 re-rendered (hashes above); the other four clips are unchanged.

- **30:** note baselines 960 and 1012, right edge 1824; `almost no air` on 1012; Moon radius 340 to 324; tick shortened.
  Also, not named by the review: `+117 °C` reached x 1839, so the right column now ends at 1820 (label edge 1824).
- **41:** note on 1012; text rows 710, 770, 877, 950; globes radius 236, centre y 400; divider ends at 955.
- **Refusal:** the lane's render code now raises if a text box falls outside 5 % title-safe (x 96 to 1824, y 54 to 1026)
  or into the emblem area (x over 1700, y under 210). All six shots, every frame: no breach. It checks boxes from the type
  metrics, not rendered ink. The manifests of 33, 35, 60 and 63 keep the code hashes of their build and record the later
  check-only change under `after_build`.
