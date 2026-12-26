# Earth V16: the maker's fixes to the V15 candidate (24 December 2026)

Maker's state. Nothing here is accepted. No paid or metered call, no upload, no release build; nothing committed.

## Ready for review now (24 December): shots 23, 56 and end sequence v7

| Item | Path under `production/audiovisual/earth-stops/media/` | New sha256 | Replaces |
|---|---|---|---|
| Shot 23 (75 frames) | `composite-master-v16b/shot-23.mov` | `a7c41c02c55a138d6b47d7da808fd96ab3f671689d2fb71ac6b86d6cc11d477d` | `4a9040802e5e9365621f6bf134817b96747ec5ea8159fda957c2015ed207428d` |
| Shot 56 (159 frames) | `composite-master-v16b/shot-56.mov` | `eb768d9e1be54f88f056ad182a8ac5479f26dafaea6f4a4ddbc8490d3b5ff67a` | `772318cadfd605b6e912feafc4fa9892d9231c74466e54cc9f2f877efe910ef3` |
| End sequence v7 | `end-sequence-v7/earth-end-sequence-v7.mp4` | `37d85d822dcf659a2bc083330c11f7966925897b2fb1748e9962e831e552cfcf` | v6 `47f424135402d7aa8101c4517704b39f270fb1afced5b7b9c95be30659ae63a5` (sent back) |
| Its record | `end-sequence-v7/earth-end-sequence-v7.json` | `0ebd44d436dd06da88a45f968f90f428769b02ed332ce6e3a9a1dbc0db1997bc` | |
| Plate PL-7 behind 23 and 56 | `limb-round13-4k/pl07-4k-r13.png` | `7396ab873b93d08c5723525673883e803e45cf0fa42a296dc26cf21d89b2fd22` | `limb-round12-4k/pl07-4k-r12.png` `6e94edf45c8e071c1712315d2ce88ee262f43e8f778ba5eecdaf7b00008e5316` (kept) |

Shots 23 and 56 are `pending` in `picture-fixes.json`; the edit list points at them; v7 is pinned in `build-inputs.json`.
Shots 09, 19, 34, 37 and 65 were accepted in `release-clips-review-v16-20261224.md` and were not touched; their rows are still
under `pending`: moving them to `rows` with that review is not the maker's step.

**Shots 23 and 56** (R-ref-R02). PL-7 at the plan's 20 degree lens, Sun straight ahead, exposure 2.0 (the spec the independent
reviewer passed on the still; `shots/pl-07.json`, `author_shots.py` round 13, render README). Built by
`master-v15/composite/rev_v16_2356.py` from the V15b specs, with the V15b driver and dropped labels; specs in `specs/v16/`.
The same wrapper with `--old-plate` reproduced the V15b frames (stills of 23 f70 and 56 f150, apart from the dropped labels).
The "west" label and arrow follow the new Sun. Words, cues, credit lines, zoom and frame counts are V15b's. **Two layout moves**
the new Sun forced, to check:
- both shots: the viewpoint caption sits lower (baseline 845, was 722), just above "today's clouds, for place only", because
  the Sun's glow now crosses its old place; the placement check was run on the drawn words only (the two dropped credit lines
  would sit under it);
- shot 56: "at some longitudes..." is 13 px higher and "rises in the western half..." 19 px higher, with their leader ends,
  because at the end of the push the Sun's halo reaches them. Panel and globe unmoved.
Measured: the engine's placement and timing check passes on both (with the two points above); 0 differing pixels away from
overlays before encoding on all 234 frames; no frame with any pixel over 0 % outside luma 20 to 984. Shot 56 still reports the
wrapped-statement exception (b), which asks for a reading at 1920, 480 and 390 px.
Check: R-ref-R02 again on the clips (the night side is now visibly textured); the two moves at full size and 390 px; the Sun
arrow and "west"; shot 23's inset; the hairline and banding at native size. No plate or clip here has been judged by anyone
but the maker, apart from the still of the spec.

**End sequence v7** (review finding E1). Same build as v6 with `--hold-back 0.545`, so the held picture is card frame 179
(decoded difference 0.0 from it in the source; in the encoded ending, frame 0 differs from frame 179 by 0.84 of 255 on
average, v6 by 3.06). Frames 48 to 455 are v6's (mean difference under 0.001); the decoded audio is v6's byte for byte.
E2: the treatment already commits the shot; the still's own record now says so (its sha in the rights row updated).

## Clips of the first round (paths under `production/audiovisual/earth-stops/media/`)

| Shot | New clip | New sha256 | Replaces (V15 sha256) |
|---|---|---|---|
| 09 | `diagram-master-v16/shot-09-finished.mp4` | `03c9765a4a327c3b581cc18f16577724bdc6658bf54cab71376db8cae2d3c197` | `59a4c53bada96b1a63202f58f01772d5dcf608d61afa484f768defc008c6a16b` |
| 19 | `composite-master-v16/shot-19.mov` | `4f572446c995877903311c3c41a63ee7f0b6277bfeb48565c19bd5809bc7186a` | `17c313fb3c1ba68f4f38a061a5fc59451d0cacf2e4889766d27fd866195f78dd` |
| 34 | `composite-master-v16/shot-34.mov` | `602ce8d47db03fbb4c4fd4588b938322a3116a73a6d3efddd929cfb9961ed5c3` | `883db423b7d3f87ebec9b4cd2888a4309e87e7da0da6ba73f0a808c99ba009b3` |
| 37 | `composite-master-v16/shot-37.mov` | `d871f63760114b6453c950649bc9c5d5fb351e7f31fd11b861859e881817168a` | `dc43c076ef003b9466214b3d2f2c2a4783ccdbc0d3fe7927a461937fd326ad8f` |
| 65 | `composite-master-v16/shot-65-finished.mp4` | `b7671c2742ddb1d63ae80307769cc96f38e4002dcf865a96b42413d92eaad255` | `0c10e3aa8bbfee80f0fcc6bd1dfab2ce42beafac6548cee8c3bd1d3f8d6e67df` |

End sequence (no V15 clip replaced by it in the shot list; pinned in `master-v15/inputs/build-inputs.json`):

| Item | Path | New sha256 | Replaces |
|---|---|---|---|
| End sequence v6 (superseded by v7) | `end-sequence-v6/earth-end-sequence-v6.mp4` | `47f424135402d7aa8101c4517704b39f270fb1afced5b7b9c95be30659ae63a5` | v5 `e90e9e00f071d0f0e552413dc52d615b4d80f891eb78fe6336184e262d8dadb9` |
| Its glimpse clip | `end-sequence-v6/glimpse-ocean-render.mp4` | `8db3f8ef6d1424af00379fbb5080e48d68ef5b6668a3ade636c1a929452f0d8b` | `end-sequence-v4/glimpse-shot64-disc.mp4` |

`release_build.sh` refuses while any clip is `pending`.
The new `.media.json` files list local files only: **nothing is in the private store yet** (`eav media-push` is yours).

## What changed, what was measured, what to check

**Shot 09** (V15F-05, V14-02). The "east" arrow and word stand 50 px lower; nothing else. `1718-1802` is removed from `mark_off_frames`,
so the emblem stays on. Driver `master-v15/composite/rev_v16_09.py`.
Check: the marker is clear of the emblem on the finished master, frames 1618-1802, at phone width too.

**Shot 19** (V15F-01). The inset is smaller: panel 240,268-810,770 (was 150,192-900,852); ellipse, leader and the two lower labels moved
with it. Words, timings and dissolve unchanged. Driver `rev_v16_19.py`, spec `specs/v16/shot-19.json`.
Measured on all 279 frames: radius 510-530 px, fill at least 0.39; panel plus the opening 3D ball cover at most 0.39 of the disc
(at most 0.41 with every other box counted). Under 0.5 through the dissolve.
Why the old build record said 29 per cent and the review 55: `pkgc.planet_fill` samples about nine frames and divides by the *lit*
pixels only; the panel lies mostly on the night side. Do not use that figure for R-D4.
Check: inset, labels, leader, arrowheads and the dissolve from shot 18. The build lists two waived engine checks of the same kind as
V15's (panel over the lit planet; at frame 22 the sea within 24 px of plate content). Neither is a pass.

**Shot 34** (V15F-03; contract v10, R-E8 and es08). The lower third reads "textbook picture: assumes today's heating" (no line through
it), then "a day that lasts a year: not that picture". The inset is 96,252-648,510 (35 px wider, 34 px shorter) so it stays on black.
Picture, caption, credit, "Today" tag and cue times unchanged. Driver `rev_v16_34.py`, spec `specs/v16/shot-34.json`.
Measured by the build: 0 differing pixels away from overlays on all 156 frames; under the inset the picture's level is at most 2 of 255.
Check: every clause of R-E8 at full size and 390 px wide, and the two new line breaks.

**Shot 37** (V15F-01). The planet is drawn larger (radius 480.8 px, was 464.6); the labels moved to stay clear; type not scaled.
Driver `rev_v16_37.py`, spec `specs/v16/shot-37.json`. Measured on all 191 frames: fill at least 0.350 (the floor is 0.333), no panel
on the disc. Check: limb, inset, labels, schematic note and watermark through the move.

**Shot 65** (V15F-02, V15F-06). Same words and line breaks by group, now 48 px (was 44), hero 66. Behind them, this film's own plates
(the eight that accepted shots are built on) drift slowly in two rows at 34 per cent. No generated picture, photograph or composite.
Measured: worst text contrast 4.75 to 1. Driver `rev_v16_65.py`; plate hashes are in `shot-65.labels.json`.
Check: legibility on a phone, and that the background does not pull the eye from the credits.

**Coming next** (V15F-04). A still rendered by `docs/media-studio/render/earth_scene.py` (PL-1's camera and sun turned to 160 W, so the
disc is mostly Pacific): `production/audiovisual/ocean-turned-fresh/stills/ocean-glimpse-earth-render-v1.png`, with its spec and record.
Rights row `render-earth-still-ocean-glimpse` (commercial use unverified, like the other renders). Caption "Picture from the next film".
It is a slow push, made into a clip first because `end_sequence.py` ignores `--glimpse-crop` for a still and laid the title over the globe.
Check: it reads as a rendering, not a photograph, and the caption is truthful.

## Measured on the successor (V15 master plus the new clips)

**With shots 23, 56 and end sequence v7** (preflight, `run_master.py` without `--build`, after all three): 65 shots ready, none
missing or stale, film-check assembly 4 ran and 0 failed, 13323 frames, no text under the watermark, -14.1 LUFS, -1.9 dBTP,
edit list sha256 `a8c1fd0b932c36e406cff7576aa6fafcd9d302a58308ad1944ff56416d003361` (it changes with its build time). The
decoded audio of this preflight's sound track has the V15 master's sha256 (below): **sound unchanged**. R-D4 on 23 and 56 read
from the new clips, every frame: all 75 and all 159 frames count, as the V15b ones did, so the totals below stand. The night
side under the horizon is the planet counted there.


- **R-D4** (`master-v15/measure_rd4.py`, every third frame; 19 and 37 read from their new clips, the rest from the V15 master;
  4664 frames of 13323 needed): frame by frame **4807 = 36.08 %** (margin 1.08 points). Counting only shots whose every sample
  passes: **4722 = 35.44 %** (margin 0.44 points). The full run printed 4804 and 4563: in it one sample of shot 56 (frame 150) was
  a misfit; shot 56 run alone counts 159 of 159, and the script now flags such a lone misfit. Not counted: shot 45 (all 267 frames,
  radius 375 px) and, whole-shot, shot 46 (its first 30 frames are under a third). V15 measured the same way: about 4361 = 32.7 %.
  The ball of shots 18 and 19 was located by eye and is counted on every frame of them.
- **Sound:** identical. The decoded audio (s16le) of the successor's preflight sound track, with end sequence v6, and of the V15
  master `0db88f85…` have the same sha256 `60b38ca0f903cd6f1bcbdaa638f702d8f0cf07db2ab09a2cc82564ea3e157a3f` (106,586,112 bytes).
  The master itself was not built.
- **Preflight** (`run_master.py` without `--build`): 65 shots ready, film-check assembly 4 ran and 0 failed, no text under the
  watermark, -14.1 LUFS, -1.9 dBTP, 13323 frames. It rewrote `edl/edl-v15-master.json`, `records/timing-check-v15.json` and the
  two merged inputs files; V15's own are in git.

## Captions v7.6: five cue times (R-F1), no word and no audio changed

`captions/make_captions_v76.py` and `check_captions_v76.py`; v7.5 is untouched. SRT sha256
`4e5ff8d8f02dbd4645fbf739c02132fab72d38f37fe728ad38c5a3edd54c5cea`, VTT `70421ae41cb7f25eb160a21e5164e86a218aac982ee5663be5e64a38a7f61ea1`.
Onsets re-read from the narration-alone audio by signal energy (20 ms spectrum, 5 ms step, master time = narration + 14.9 ms),
by eye on the spectrum, not by a forced aligner. Nobody listened.

| Cue | Was | Now | Onset by energy / by recogniser | Offset now |
|---|---|---|---|---|
| 111 start | 431.380 | 431.300 | about 431.36 ("at", after a dip) / 431.18 | -60 / +125 ms |
| 130 start | 490.959 | 490.820 | about 490.93 ("than", a closure; release 490.99) / 490.64 | -110 / +180 ms |
| 17 end | 75.220 | 75.083 | voice gone by about 74.93; shot 10 starts 75.125 | ends before the cut, 16.3 characters/s |
| 110 end | 431.340 | 431.260 | 40 ms gap kept | |
| 129 end | 490.919 | 490.780 | 40 ms gap kept; "longer" is still being spoken by energy | |

The recogniser's two earlier times fall, by the spectrum, inside the word before; both cues are inside 200 ms of either reading.
`check_captions_v76.py`: PASS on its machine rules (140 cues, text equals script v7.7, worst offset 200 ms). `run_master.py`,
`inputs/captions.sha256` and `release/make_shorts.py` now read v7.6, and the preflight was run again: film-check 4 ran, 0 failed,
exit 0 (the edit list's sha changed only by its build time). `release/make_pack.py` is still pinned to master V14 and v7.5: the
successor's package builder must take v7.6.

**Text unchanged from V15** (V15 used v7.5, sha256 `cfa0a9c5c0aa37d73b8e46bad3f777e92b7058d4f0bbbc2a4b5eaec525eb47a6`): 140 cues in
both, every cue's text identical, in SRT and VTT. The whole diff is these five timings:

| Cue | v7.5 | v7.6 |
|---|---|---|
| 17 | 00:01:10,230 to 00:01:15,220 | 00:01:10,230 to 00:01:15,083 |
| 110 | 00:07:06,020 to 00:07:11,340 | 00:07:06,020 to 00:07:11,260 |
| 111 | 00:07:11,380 to 00:07:13,340 | 00:07:11,300 to 00:07:13,340 |
| 129 | 00:08:05,679 to 00:08:10,919 | 00:08:05,679 to 00:08:10,780 |
| 130 | 00:08:10,959 to 00:08:13,771 | 00:08:10,820 to 00:08:13,771 |


## Other changes

- `run_master.py`: `SHOT65` is the new card. `build-inputs.json`: contract **v11** (frozen content hash
  `0acfaee391e0910788cb827eef4c566889cbb8159ad15f459b23aec55354decd`; the pin is the file's sha256,
  `b3d613cd48cfa391569f2fdb77facb98a18dfc6d55a06bafea8174f72355ac6e`, which is what the build compares), end
  sequence v7 and its record. The package checkers `release/check_package_v*.py` still name contract v7: not changed.
- `release/make_shorts.py`: Short 1 no longer requires the next-film still it does not show. Not run.
- `rights/assets.json`: the new still; used-in notes for shot 34 and the plates behind the credits.
- New: `master-v15/measure_rd4.py`, which measures R-D4 from the pictures.
- Shot 34's and the other accepted V15 files are untouched.

## Still open

- Acceptance of shots 23 and 56 and end sequence v7 by someone who did not make them.
- Shots 45 and 46 were **not** enlarged. Shot 45's Moon marker circles the globe and must stay 48 px inside the frame, which holds the
  radius at about 380 px; it cannot fill a third without breaking that. So the R-D4 margin is about one point frame by frame, under half a point by whole shots, not two.
- The `description-youtube` and package files were not re-checked against these changes.
- R-ref-R02: the spec passed on the still (second proof round, 1920x1080 sha256
  `2fbb02bbb29a45fc7701306e0332db2f4bf7273c94c59b0b411855f2ffc0955a`); the 3840 plate differs from that still by 0.18 of 255 on
  average when reduced (99th percentile 1, maximum 9). The clips are not judged. `credits.py` and `limbshots.py` still name the
  round 12 plate: whoever accepts the new one enters its sha256 there (the wrapper does it for its own run only).
