# Earth flagship private draft V14: independent review, 24 December 2026

Reviewer: an automated reviewer (claude-sonnet-5-6) that did not build V14. Evidence: **decoded frames and meters only**.
Master `production/audiovisual/earth-stops/master-v14/media/private-master-v14.mp4`, sha256
`822418adf58a9efdc8df70fc33122f0d28818f522186111444ef6f5568c6d33e` (checked), 13,323 frames, 24 fps, 1920x1080.
This is not acceptance of the film, factual verification, rights clearance or a release decision.

**Disclosure:** the brief asked for judgement before the maker's notes. While finding how clips are accepted I first read
`v14-fixes-20261224.md`, `v13-independent-review-20261224.md`, part of `v11-picture-fixes-20261223.md` and the
`run_master.py` docstring. After viewing frames I also read the shot 60 brief and contract notes.

## Result

**23 of the 24 shots ACCEPT as clips, 1 HOLD (shot 8). Not ready to publish.**

## Method

- All 24 clip files matched their sha256 and frame count. Every frame was decoded, consecutive frames were compared
  numerically, and frame strips were looked at (sampled, not every frame by eye). No still run over 6 s (longest about 3 s,
  shot 42).
- Each clip matches its position in the master frame for frame (mean absolute difference 0.28-1.38; shot 65 differs only in
  the crossfade into the end hold), so the verdicts apply to the master picture.
- Whole master decoded: no black or blank frame, no single-frame flash; the only near-still run of 2 s or more is the Like
  and Subscribe hold (2.5 s). Looked at: every 48th frame, and the top right corner every 12th frame.

## Clip verdicts

| Shot | Verdict | sha256 | Reason |
|---|---|---|---|
| 1 | ACCEPT | `b0e5b991e13f05644e8fd05fee42fb66c5734aa0d6f8efad905e88a5fb79cd88` | Earth turns eastward; title shrinks to the question bar; labels, disclosures and 'Today' present. A 1-2 frame crossfade ghost near frame 66. |
| 3 | ACCEPT | `64a46cf1672606a399208182402e85828e976d08dad9920379a6013b81ff15bc` | Sky comes to rest near frame 124; 'Earth held still for the question' complete at frame 140 (within 1 s); corner tag whole by frame 6. |
| 8 | HOLD | `c80d3501506a97b5a5a7a7ea22d1d0e2ddc7eab870bc06d030db9ab8e2b1b9ee` | **HOLD.** The x-axis title reads 'cosine of latitude', but the axis is linear latitude (equator, 45°, pole). Values 1,674, 1,184 and 0 are placed correctly. |
| 13 | ACCEPT | `199ff9dff36e8f56791ea9952f6900ab01ddd95574c4cd6e271143cf2ef1a3b6` | Clouds drift east; ground does not turn (slow push-in only); 'Not modelled' reveal left aligned (V13-10 fixed). |
| 16 | ACCEPT | `c98dc6383f7ff341ce0dc8cd4e927c3ad57417b3c112658de169e45198b2b4d7` | 'about 21 km' clear of 'schematic, not to scale'. |
| 24 | ACCEPT | `7b2dc92ed8c1646042eee79b81ffd37288e91cba0979f0273433b0dca416853f` | Caption on every one of 88 frames; inset labelled as a schematic of a stopped Earth. |
| 28 | ACCEPT | `5de7c3d46138efd6d0241a0ea48a2c148d1d0f507187d212df26bb6ba8e40347` | Moon laps eastward; 'about 27 days'. LOW: a dim 'the Moon' label returns near the top from about frame 118. |
| 31 | ACCEPT | `3fbd2d417f019a4eb981d89e0e934f6a10b599f55c7ca860cece93a16efe8b4e` | Motion and labels read correctly. LOW: small grey note (V13-07). |
| 34 | ACCEPT | `883db423b7d3f87ebec9b4cd2888a4309e87e7da0da6ba73f0a808c99ba009b3` | Composite caption on every frame (cap height 32 px at 1080p); strike-through and 'Today'. Movement is a 2D drift of a still composite, not cloud movement; R-ref-R04 and R-E8 are not judged here. |
| 36 | ACCEPT | `34b6a3139c0e87b9639a738241c99adc2bef1e46615b5b2ffc6628649999c271` | Accepted. LOW: the pulse ring right of the question (frames 134-150) reads as unexplained. |
| 37 | ACCEPT | `dc43c076ef003b9466214b3d2f2c2a4783ccdbc0d3fe7927a461937fd326ad8f` | Flow moves inside the outer core from about frame 35, then 'electric currents' (about 86), then 'magnetic field' (about 155); sentence clear of the disclosure (V13-01 fixed). LOW: inset small for a phone. |
| 42 | ACCEPT | `fbe24cfbbc5cdedfb78b3806f3489d016e87a1b426103ef3f2cf11a56c3a2977` | Accepted. LOW: camera move restarts at frames 96-97 without an ease. |
| 43 | ACCEPT | `63d6af077aac1803ba0557c6e77d8bb72c64dadee4778b1100ca533f7239aee4` | Outlines 'near side' and 'far side' present; 'far side' clear of the emblem (V13-08 fixed). LOW: the ring's dark band passes behind the title (about frames 104-165), still legible. |
| 45 | ACCEPT | `77d7fb28ebec608dcd3055b1134d6cf562a53906b79e60cea23a57f8040ecffb` | Moon circles eastward; the bulge follows it; coast marker fixed. |
| 46 | ACCEPT | `80b0202917134826ba817315c696b55fb601de48965dc8e20fa86c3e9b96fdd7` | Orbit ring knocked out around the disclosure; Sun struck. |
| 49 | ACCEPT | `f9911e46c33d4add50ef6d7f006df77f522c4cbea69adb5e27a227f7703517d5` | Satellite holds over one spot; 'Today'. LOW: Earth sits above the ellipse centre (perspective) and may read as off-centre. |
| 50 | ACCEPT | `b36ff57a48c3c47f7f3562decf6643ceef1038c1a1f4a9885cc7668eb3913030` | Ground does not turn; satellite circles once eastward; lap clock 23 h 56 min; 'hovering' struck; Kepler label clear (V13-09 fixed). Same LOW as 49. |
| 56 | ACCEPT | `8a08e3eb122a14e5eb8d80685db4bd57401f1d6add0dbe738bec31f9f99687de` | 'west', Sun arrow, latitude inset; year clock completes a lap. LOW: dials unlabelled (V13-06). |
| 57 | ACCEPT | `0c127180b1c6a601213ddc6a57cbd90eae30188973722a3217712c9bca9e5a08` | Bulge trails the Moon; spin arrow grows counter-clockwise; 'direction only', 'exaggerated'. LOW: no 'not to scale' label (es13 does not require it). |
| 59 | ACCEPT | `5f37015d5325a8e8e720663156a5be1d1d9913a6c2949474476116a9f88f57da` | Time-lapse label and disclosure; eastward motion. |
| 60 | ACCEPT | `ac3eb9d7bb427d8a6b566a747f7899889cef6104ce07b7489e48bbf2f25c332d` | 'In 2015' on every frame; source line from frame 76 to the end; 2015 bar about 1.3 ms; later years below zero as in ledger row F-44 (the 2020 bar, -0.005 ms, is too small to see). |
| 62 | ACCEPT | `d27a67b118b77cc7c27aff471adc47329782f157c8226fe716777d2b7724767e` | Tidal arrows converge on the bulges; spin and brake direction correct; labelled. |
| 64 | ACCEPT | `f37785c8f58a7b895eae219c9ec6f1f6800d3c5fa34c6592e9a04db59e5251c5` | Eastward rotation; 'not at a standstill' on screen about 3.25 s up to the card (contract: at least 3 s). V13-03 wording open. |
| 65 | ACCEPT | `6ac80d7f36d7767e5afc38f6649f72bffa3082bd2d67e47930519789d528f8ad` | Card words start over a dark frame after shot 64's labels have gone (V13-02 fixed); credit lines complete. |

Recorded in `production/audiovisual/earth-stops/assembly/review-state.json`: 23 builds `ACCEPTED_AS_CLIP` (the builds they
replace are marked `SUPERSEDED`), shot 8's build `SENT_BACK`. `plan.review_of` returns ACCEPTED for the 23; the assembly
tests pass (112). `master-v14/inputs/` is left as the record of the V14 build.

## Whole-film findings

| Id | Status | Severity | Finding |
|---|---|---|---|
| V14-01 | OPEN | holds shot 8 | 'cosine of latitude' sits where the x-axis title goes. The axis is latitude, and speed against the cosine of latitude would be a straight line, so the chart reads as wrong (R-B3). The words are direction manifest v4's label for the curve (row 08); earlier reviewers rated the placement Low (R08-04, D08-3) and accepted the older build; I do not. Fix in `docs/media-studio/render/composite/shots-v11/shot-08.json`: set the words against the curve (two lines fit under it) and title the axis 'latitude'. CPU rebuild, no spend. |
| V14-02 | OPEN | Low | Frames 1618-1717 (shot 9): 'east' comes within about 4 px of the emblem at 1080p. No overlap; on a phone they may look joined. Move the label down about 20 px. |
| note | - | Negligible | Frame 10746: the emblem's lower edge crosses the corner of a panel that is just fading in (almost invisible, no lettering). Mark-off starts on the next frame. |

- Emblem over lettering: none seen. Text over text: none seen in the sampled frames and clip strips.
- Shots 37, 43, 50, 13, 24, 34, 64, 65: no new defect above Low.
- End sequence: credits card, next-film glimpse (6 s, titled, marked 'AI-generated'), approved logo video (3 s; matches
  `standard-intro/v1/landscape.mp4`), Like and Subscribe (8 s, one appeal line, buttons animate). No emblem on the last two.

| V13 finding | Status |
|---|---|
| 01 (shot 37 column), 02 (card over labels), 08 ('far side'), 09 (Kepler label), 10 (shot 13 reveal) | FIXED |
| 03 ('braking ends' wording), 04 (shot 7 box), 05 (shot 5 line), 06 (shot 56 dials), 07 (small grey notes) | OPEN |

## UNTESTED

Real-time playback of the picture; all sound (listening, mix, speech against music, sync) beyond the meters (-14.2 LUFS
integrated, -2.2 dBFS true peak); captions on a player; narration word error rate; a real phone; the platform encode; facts
beyond the on-screen values named above; rights; the reference rows (including R04) and the R-E8 source rebuild.

## Next steps

1. Fix shot 8's chart labels, rebuild that clip and have it reviewed.
2. In the next build move the accepted rows below from `pending` to `rows` in `picture-fixes.json`; left in `pending`, the
   build marks them `WITH_REVIEWER` again. Then build without `--allow-unreviewed-clips`.
3. Still needed after that: a whole-master review with sound in real time, the contract's remaining rows, rights evidence and
   the owner's release decision.

```json
[
 {"shot": 1, "folder": "composite-master-v11", "file": "shot-01.mov", "sha256": "b0e5b991e13f05644e8fd05fee42fb66c5734aa0d6f8efad905e88a5fb79cd88", "bytes": 239959368, "frames": 251, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 3, "folder": "composite-master-v11", "file": "shot-03.mov", "sha256": "64a46cf1672606a399208182402e85828e976d08dad9920379a6013b81ff15bc", "bytes": 207566397, "frames": 221, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 13, "folder": "composite-master-v14", "file": "shot-13.mov", "sha256": "199ff9dff36e8f56791ea9952f6900ab01ddd95574c4cd6e271143cf2ef1a3b6", "bytes": 202788389, "frames": 142, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 16, "folder": "composite-master-v11", "file": "shot-16.mov", "sha256": "c98dc6383f7ff341ce0dc8cd4e927c3ad57417b3c112658de169e45198b2b4d7", "bytes": 366952167, "frames": 362, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 24, "folder": "composite-master-v14", "file": "shot-24.mov", "sha256": "7b2dc92ed8c1646042eee79b81ffd37288e91cba0979f0273433b0dca416853f", "bytes": 65790691, "frames": 88, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 28, "folder": "diagram-master-v11", "file": "shot-28-finished.mp4", "sha256": "5de7c3d46138efd6d0241a0ea48a2c148d1d0f507187d212df26bb6ba8e40347", "bytes": 2845902, "frames": 133, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 31, "folder": "composite-master-v11", "file": "shot-31.mov", "sha256": "3fbd2d417f019a4eb981d89e0e934f6a10b599f55c7ca860cece93a16efe8b4e", "bytes": 51034337, "frames": 74, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 34, "folder": "composite-master-v14", "file": "shot-34.mov", "sha256": "883db423b7d3f87ebec9b4cd2888a4309e87e7da0da6ba73f0a808c99ba009b3", "bytes": 307340217, "frames": 156, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 36, "folder": "composite-master-v11", "file": "shot-36.mov", "sha256": "34b6a3139c0e87b9639a738241c99adc2bef1e46615b5b2ffc6628649999c271", "bytes": 142642273, "frames": 159, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 37, "folder": "composite-master-v14", "file": "shot-37.mov", "sha256": "dc43c076ef003b9466214b3d2f2c2a4783ccdbc0d3fe7927a461937fd326ad8f", "bytes": 247188680, "frames": 191, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 42, "folder": "composite-master-v11", "file": "shot-42.mov", "sha256": "fbe24cfbbc5cdedfb78b3806f3489d016e87a1b426103ef3f2cf11a56c3a2977", "bytes": 137167587, "frames": 146, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 43, "folder": "composite-master-v14", "file": "shot-43.mov", "sha256": "63d6af077aac1803ba0557c6e77d8bb72c64dadee4778b1100ca533f7239aee4", "bytes": 240173781, "frames": 211, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 45, "folder": "composite-master-v11", "file": "shot-45.mov", "sha256": "77d7fb28ebec608dcd3055b1134d6cf562a53906b79e60cea23a57f8040ecffb", "bytes": 218873246, "frames": 267, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 46, "folder": "composite-master-v11", "file": "shot-46.mov", "sha256": "80b0202917134826ba817315c696b55fb601de48965dc8e20fa86c3e9b96fdd7", "bytes": 130678689, "frames": 115, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 49, "folder": "composite-master-v11", "file": "shot-49.mov", "sha256": "f9911e46c33d4add50ef6d7f006df77f522c4cbea69adb5e27a227f7703517d5", "bytes": 64261489, "frames": 234, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 50, "folder": "composite-master-v14", "file": "shot-50.mov", "sha256": "b36ff57a48c3c47f7f3562decf6643ceef1038c1a1f4a9885cc7668eb3913030", "bytes": 120688949, "frames": 362, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 56, "folder": "composite-master-v11", "file": "shot-56-variant.mov", "sha256": "8a08e3eb122a14e5eb8d80685db4bd57401f1d6add0dbe738bec31f9f99687de", "bytes": 141952827, "frames": 159, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 57, "folder": "composite-master-v11", "file": "shot-57-tide.mov", "sha256": "0c127180b1c6a601213ddc6a57cbd90eae30188973722a3217712c9bca9e5a08", "bytes": 96180015, "frames": 82, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 59, "folder": "composite-master-v11", "file": "shot-59.mov", "sha256": "5f37015d5325a8e8e720663156a5be1d1d9913a6c2949474476116a9f88f57da", "bytes": 82844212, "frames": 69, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 60, "folder": "diagram-master-v11", "file": "shot-60-finished.mp4", "sha256": "ac3eb9d7bb427d8a6b566a747f7899889cef6104ce07b7489e48bbf2f25c332d", "bytes": 9252407, "frames": 306, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 62, "folder": "diagram-master-v11", "file": "shot-62-finished.mp4", "sha256": "d27a67b118b77cc7c27aff471adc47329782f157c8226fe716777d2b7724767e", "bytes": 4640543, "frames": 140, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 64, "folder": "composite-master-v11-emblem", "file": "shot-64.mov", "sha256": "f37785c8f58a7b895eae219c9ec6f1f6800d3c5fa34c6592e9a04db59e5251c5", "bytes": 229295866, "frames": 196, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"},
 {"shot": 65, "folder": "composite-master-v14", "file": "shot-65-finished.mp4", "sha256": "6ac80d7f36d7767e5afc38f6649f72bffa3082bd2d67e47930519789d528f8ad", "bytes": 179882845, "frames": 192, "accepted_by": "independent automated clip review, 24 December (claude-sonnet-5-6; decoded frames only, not watched in real time)", "evidence": "docs/media-studio/direction/earth/v14-independent-review-20261224.md", "sha_listed_in": "docs/media-studio/direction/earth/v14-independent-review-20261224.md"}
]
```
