# Version 7, second pass, lane A (maker's state; no clip here is accepted)

Stage 1 was proof stills. Stage 2 (below) fixes the shots the stills review sent back and renders the accepted ones. No new
asset, fetch or paid call. Frame counts and narration are unchanged; one on-screen label is shorter (shot 13).

## Stills

Folder: `${EAV_SCRATCH}/p2a/stills/` (session scratch, so not durable).

- `compare-sNN.png`: current cut on the left, second pass on the right, one row per frame.
- `phone-sNN.png`: the same pairs at 390 px wide.
- `sNN-fFFFF-{old,new}.png`: 1920x1080. `-new-390.png`: the new still at 390 px.

Composite shots 3, 4, 5, 8 and 13 are stills from the patched chain, not from a finished clip. In two of them one box is
pasted from the current cut, as stage 2 will lay it: shot 3 `stars invented` (version 19 note size) and shot 5 `only the
ground` (version 18, from frame 68).

## Per shot

| Shot (frames) | Findings | Change | Stills (frames) | Not fixed, and why | Code |
|---|---|---|---|---|---|
| 1 (251) | L4 | Satellite note fades in from 0:08 (frame 192). Rebuilt in one encode from the version 18 source; outside that box only encoder noise differs. | 0, 100, 192, 250 | | `shot01_p2.py` |
| 2 (107) | P28, M2 | Walking figure shaded, no face. `air and sea` comes with `ground: stopped` (0.42 s after it: the build refuses two arrivals closer than 0.4 s; the judged stills had 0.25 s). | 0, 34, 40, 70, 106 | `air and sea` is now up about 1 s before those words; contract es01 asks for both labels at `stops`, and the contract is taken over LR-064. | `shot02_p2.py` |
| 3 (221) | P29, M3 (part) | Sun and dial shaded. List lines start on their first spoken word (5.83, 6.79, 7.46 s). | 0, 100, 130, 160, 172, 200, 220 | M3: 2 s earlier would be ahead of the narration (LR-064); the gain is about 0.2 s. | `comp.py` |
| 4 (218) | P12 | The three globes are lit from frame 0. | 0, 60, 217 | | `comp.py` |
| 5 (103) | P12 | Starts at 0.62 size and pushes to full over 30 frames. | 0, 12, 30, 80, 102 | | `comp.py` |
| 6 (258) | P07, L3 | Bus and box shaded; the passenger is a dot shaded as a sphere in both. `east` 20 px left on a soft dark backing. | 0, 60, 150, 200, 257 | | `close_p2.py` |
| 7 (226) | none | Untouched. | | | |
| 8 (234) | P02 | The film's cloudy, lit globe under the same lines, arrows and chart. | 0, 120, 233 | L12 `pole 0`: its word is at 8.28 s; it cannot start earlier. | `comp.py` |
| 9 (185) | P07, L3 | Car, boulder and person shaded. `east` as in shot 6. | 0, 70, 120, 184 | | `close_p2.py` |
| 10 (234) | P09, P11 | Globe over half the frame height, one sun, star field, short opening push; bars and notes moved. One spin angle for shots 10 to 12, so the ground does not turn; ring arrows as before. M7: wind bar cue 3.70 (on 3.55). | 0, 8, 110, 233 | | `diag_p2.py` |
| 11 (157) | P09 | The same larger globe, same fixed angle. | 0, 110, 156 | L6: `speed of the ground` is said at 4.75 s; the label cannot start earlier. | `diag_p2.py` |
| 12 (166) | P09, H3 (part) | Larger globe, same fixed angle. Panel words not shortened. Zoom panel on `weight` (2.85 s), `weight rises` on `rise` (4.13 s), figure on `about` (5.09 s), all held to the cut. | 0, 75, 110, 130, 165 | H3 asked for both lines at about 1.6 s; the figure would then be up 3.5 s before it is said (LR-064). It is readable for 1.8 s, as now. | `diag_p2.py` |
| 13 (142) | P11, H2 | Opening push. New label, one centred line: `Not modelled: friction and coastline effects`. On at 0.07, 1.63 and 2.50 s (on `and`), whole from 2.90 s to the cut. | 0, 12, 45, 66, 80, 141 | The ruling said about 2.59 s for the last part; that leaves 2.93 s whole, so it starts 0.09 s sooner. | `comp.py` |
| 14 (283) | M1, P26 | `schematic, not to scale` at 56 px; black star field. Cutaway art unchanged. | 0, 140, 282 | | `diag_p2.py` |
| 17 (278) | P17 | The film's one globe with today's clouds, carried on from lane c's shot 16 (place, size, sun, turn), then settling. Starts on lane c's final shot 16 values: centre 722,602, radius 478, spin 106.2, drawn by lane c's own globe code (the judged stills, at 690, are stale). Marks come after 0.5 s. | 0, 9, 18, 80, 180, 277 | The audit asked to remove the clouds. They are kept because es04 allows clouds that turn with the ground and lane c's 16 now has them. The note size is already large and is unchanged. | `diag_p2.py` |
| 20 (204) | P26, M1 | Black star field, 8-frame lift from 35 per cent; larger note, clear of the globe. | 0, 4, 100, 203 | | `diag_p2.py` |
| 54 (358) | P07 | Car, boulder and person shaded. `ground: stopped` on its word. `back to the rock` now fades in on its words (13.6 s), not with the arrow. | 0, 120, 290, 335, 357 | L12: `back to the rock` is on screen for less time than now, not more (LR-064 taken over L12). | `shot54_p2.py` |

M1 for the credits drawn inside the composite chain (shots 1, 2, 3, 5, 6, 9 and 13): sizes are not changed.

## Stage 2

Rendered and decoded in full with no error, each with its exact frame count (sha256):

| Shot | Frames | File under `media/` | sha256 |
|---|---|---|---|
| 1 | 251 | `composite-master-v22a/shot-01.mov` | `b8f7382dc74c65377771c8ddae2dae07d2c2ec9cc4b40fc30b241d60de3b528d` |
| 2 | 107 | `diagram-master-v22a/shot-02.mov` | `d0e6144eb1a0121f1e1a995b97e9371d9518e5de2e011eb6763b4a215da33f66` |
| 3 | 221 | `composite-master-v22a/shot-03.mov` | `509f924335550eb5989131d0c4b0f5c5067808fb596bb44206c377b046034275` |
| 4 | 218 | `composite-master-v22a/shot-04.mov` | `1cfe883bc5a7948dd0a98f5f4fc618ea64145a6f54d199efcc56be80e68dfa95` |
| 5 | 103 | `composite-master-v22a/shot-05.mov` | `1574457c212e3d5ca34049d23d745d915233e497fe556206edb9269769ddfee7` |
| 8 | 234 | `composite-master-v22a/shot-08.mov` | `6a7245b02c24815f9093fee4e1e4914dc5f69589e50c5df672b22bbb39d6aee2` |
| 9 | 185 | `diagram-master-v22a/shot-09-finished.mp4` | `d7c7f65776839c0604f1369934580316a884621960ae36dcbc3f7e551fc93799` |
| 14 | 283 | `diagram-master-v22a/shot-14-finished.mp4` | `1d4430ef589e4015252f9fecc797e983fa5c73eef72c149f67d8c096b3a5fdd0` |
| 17 | 278 | `diagram-master-v22a/shot-17-finished.mp4` | `f113cdf466c4424e473b86446e5e0c2490f664a89c8bc479c15bea0e957a86b4` |
| 20 | 204 | `diagram-master-v22a/shot-20-finished.mp4` | `86e64e7a188eddd39513c61f70561dfd418f7ecbe2766f0c9abeb3160bed4c42` |
| 54 | 358 | `diagram-master-v22a/shot-54-finished.mp4` | `752357e50622db7f9fc2287aef5196f481d9161abb95d5d1a3809599116d6d70` |

- A first stage 2 build of shot 1 (lossless x264) did not decode cleanly (248 of 251 frames). It is replaced by the file
  above; do not use `56cad976...`. A frame count from the stream header did not show the fault: decode every frame.
- Shot 8 keeps the credit lines in its spec (the build's credit check reads them) and leaves them off the picture, as the
  clip in use does. Its spec's `sha1080` fields name the plate without clouds; the spec notes say so.
- Shots 3 and 5 are x264 crf 8 (10-bit 4:2:2), as the version 18 and 19 text steps encode them. Shots 4 and 8 are ProRes,
  as their chain builds them. Shot 1 is lossless x264.
- **Shot 5, needs a ruling.** The accepted push starts the globe small behind the standing `Case 1` card, so the card
  straddles the limb on frames 0 to about 16. The build's surface rule refuses that. `comp.py` records that one refusal,
  for the push's frames only, in `shot-05.manifest.json` (`declared_needs_ruling`) and builds; every other check runs. No
  push size passes the rule while the card is centred (0.8 and 0.9 were tried). Shot 13's write path does the same.
- 6, 10, 11, 12 and 13 are rendered after the reviewer accepted their stills (frames decoded in full, no error):
  - 6 (258) `diagram-master-v22a/shot-06-finished.mp4` `a17f326ba2e40429b9f3552ef340d718d8f7b457adca30b82d54ac24cc60a120`
  - 10 (234) `diagram-master-v22a/shot-10-finished.mp4` `079ea8ec96f582fc7a117dc8ba908e61ca5f7912a226a49fb7ea0d5f7da17924`
  - 11 (157) `diagram-master-v22a/shot-11-finished.mp4` `57fafc2a8417d2b49b49eb27906890f543ecefbf56ac73f0f7d751408c6bfcee`
  - 12 (166) `diagram-master-v22a/shot-12-finished.mp4` `4e425eef584ea48d5139576be3e567440d162b632500ace2dce598f05c5cb3e0`
  - 13 (142) `composite-master-v22a/shot-13.mov` `0253bb5b7ed144333e7c280902a6c87cfea78b03f2ed0384e78398ac30db60cd`
- Shot 13's panel is in the lower third (es03; y 721 to 792), by the coordinator's ruling. It supersedes the mid-height
  stills and the build `e922e476...`. `Not modelled:` begins at frame 40, not 36: the limb rule still refused frames 37 to
  39 (20 to 23 px inside the edge; it asks for more than 24). The rule was not waived. `friction and coastline effects`
  begins at frame 49 (`friction` is spoken at 2.02 s; the earlier build had it at 1.63 s, ahead of the word). Both stay to
  the cut; the whole line is full from about 2.4 s. The backing widens just before the second part's words. The credit
  unit, which is not drawn, is moved in the spec so that its box does not meet the panel's.
- The table row for shot 13 above describes stage 1.
- Shot 7 is untouched. The 16 to 17 cut is to be checked once
  lane c's final shot 16 clip exists (checked here against lane c's code only).
- `comp.py N` now writes full clips. Shots 6 and 9 need the fit file rebuilt (about two minutes; `mv2_synth.py fit` writes it to `$EAV_SCRATCH/v6a`, `close_p2.py` reads it from `$EAV_SCRATCH/p2a`).

## Stills commands

From this folder, with `EAV_SCRATCH` set and `python -B`: `comp.py N --stills DIR F ...`, `diag_p2.py N --stills DIR F ...`,
`close_p2.py N --stills DIR F ...`, `shot01_p2.py --stills DIR F ...`, `shot02_p2.py --still DIR F ...`,
`shot54_p2.py --stills DIR F ...`. Full clips: `comp.py N`, `diag_p2.py N --out`, `close_p2.py N`, `shot01_p2.py`,
`shot02_p2.py --out DIR`, `shot54_p2.py`.

## Committed copy

`specs/comp/shot-08.json`: the rendered manifest hashes the file as used (sha256 `77040b75dc62f2ce50d1e6e1210b7217fd97b882eb6151f59f771561569f1227`). The committed copy differs only in `plate.path`, where the session folder is written as `${EAV_SCRATCH}`.
