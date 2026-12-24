# Earth revision 3: picture fixes (one maker's share), 24 December 2026

Maker's hand-off. **Nothing here is accepted.** Every clip below is a maker's build and needs an independent reviewer before it
can become an accepted row. Built with local programs only: no paid or metered call, no GPU, no generated picture. Narration,
captions, sound and the frozen contract (version 11) are unchanged. No master was built.

Review answered: `full-master-review-b8f9d20deafd-20261224.md`. Earlier builds: `v17-fix-handoff-20261224.md`.

## Build lane

`production/audiovisual/earth-stops/master-v18/` (a copy of `master-v17`, repointed). Drivers, all new:

- `composite/rev_v18_labels.py`: text changes laid over the revision 2 composite clips.
- `composite/rev_v18_labels_shot07.py`: shot 7.
- `composite/rev_v18_labels_shot37.py`: shot 37.
- `composite/rev_v18_labels_diagrams.py`: the diagram scene changes; shots 12, 17 and 38 are re-rendered from the vector scenes.
- `composite/rev_v18_labels_overlay.py`: shots 22, 32, 33, 47, 48, 55 and 60, where only the new marks are drawn, with the
  same scene, camera and finish, over the revision 2 clip. Each such clip has had one more encode than its source.

New clips are in `media/composite-master-v18/` and `media/diagram-master-v18/` (each with `.media.json`). They are listed as
`pending` in `inputs/picture-fixes.json`; `apply_verdicts.py accept <review>.md` moves a clip to the accepted rows. To pin
the other maker's clips as well, name every new folder, for example
`apply_verdicts.py pending composite-master-v18 diagram-master-v18 composite-master-v18-style diagram-master-v18-style`
(rows are set for the shots found in the folders named, a later folder winning for the same shot; other rows stay). `run_master.py` and `measure_rd4.py` need a Python that has `cv2`.

The shot 7 "mark off" row (frames 1278-1383) is removed from `inputs/picture-fixes.json`, so the emblem stays on. The end-card
row (13131-13322) stays.

## By defect

| Defect | What changed | Shots |
|---|---|---|
| N01 | Turning flow arrows in the liquid outer core from the first frame, fading as the columns arrive | 38 |
| N02 | The small inset is replaced by a large core cut-away (diameter 640 px of 1080), with flow from frame 0, then `electric currents` (frame 81), then `magnetic field` (frame 164), flow and currents still on screen; `schematic, not to scale` stays. The contract's plain line stays word for word, built up beside the picture in three phrases, one with each step, instead of as one typed paragraph | 37 |
| N03 | The zoomed weight bar stands upright and grows upward, with an arrow and `weight rises` | 12 |
| N04 | `continents shown as today`, under the 22-hour figure instead of over the globe | 17 |
| N06 | An outward arrow at the Moon and `moving away` | 47 |
| N08 | `using the Moon only for scale` | 32 |
| N09 | The dial is named `spin` | 15, 18, 19, 55 |
| N10 | `only the ground`; `fixed stars`; `equator` and `pole` at the two hollow rings; the "single days vary" box stands with the dots from the start | 5, 22, 33, 61 |
| N11 | The speed card is gone; one note panel carries both notes | 7 |
| N12 | Small notes larger or brighter (source and credit lines in the light note colour) | 1, 18, 19, 29, 31, 48, 60, 61; credit lines also on 22, 32, 33, 47, 55 |
| D09 | No card in the emblem's corner on shot 7, so the emblem stays on | 7 |
| D15 | The 2020 to 2025 bars are bracketed apart from the 2015 bar; unlettered ticks above and below zero and a minus sign. The `In 2015` tag stays on every frame, as the contract requires | 60 |
| D19 | Not changed: contract scene es11 requires `hovering` struck out. Shot 50 is the revision 2 clip | none |

## Clips (full sha256)

| Shot | File (under `production/audiovisual/earth-stops/media/`) | sha256 | frames |
|---|---|---|---|
| 1 | `composite-master-v18/shot-01.mov` | `dc1177eac161d0565c0c02be41b3a3a6f79e506eed4367ea65feca3421df13c4` | 251 |
| 5 | `composite-master-v18/shot-05.mov` | `0bac91905cd89068cc7ceb60e9d7f8e631386870b3ef01f28f77ad8112f82523` | 103 |
| 7 | `composite-master-v18/shot-07.mov` | `7dac745b629fae2cd90d5e66f00376f01a2c466306043cab4afd61f659358686` | 226 |
| 12 | `diagram-master-v18/shot-12-finished.mp4` | `031d3614eb636d966c11e2fa977de06d5972b9f6fef7ba262ed5c0cc9b895650` | 166 |
| 15 | `composite-master-v18/shot-15.mov` | `d3314749b6dcba075b3cfc54983a2b6fb469fb98d400a28023ee2b144328a32a` | 169 |
| 17 | `diagram-master-v18/shot-17-finished.mp4` | `777cfddc19bcff370563a3e2eaa6c26f8136dd75a555fe6df0c57b71b4e57fee` | 278 |
| 18 | `composite-master-v18/shot-18.mov` | `c861a5db271f2f5e60074ec8fcf04fc584e3078eb277dbcc7b6c794852adfb06` | 288 |
| 19 | `composite-master-v18/shot-19.mov` | `37be203a33e5b5b5d32106e250d07503cc7b36677f8be35af6dfa1edd43c9308` | 279 |
| 22 | `diagram-master-v18/shot-22-finished.mp4` | `2383a04947acdd7907571fc00ab377b927e4af5bf35fdb0c6164a88c9332b8f7` | 302 |
| 29 | `composite-master-v18/shot-29.mov` | `eb354c19c6c59b975757cc5a17e33f7a484ec5125432a450185b5cb4133b2b10` | 101 |
| 31 | `composite-master-v18/shot-31.mov` | `c0b2fd5d050ad10d86e7eebb83642cefacd95e0bc38a34bb895a773f672467fb` | 74 |
| 32 | `diagram-master-v18/shot-32-finished.mp4` | `f4b683659ded1cf827419b2295768ff0c4170f7a950e390cac81116599f1dfd4` | 166 |
| 33 | `diagram-master-v18/shot-33-finished.mp4` | `2961d21a0269234fb0416feac282c95692bccc2a01bdc4b4a25a1c2757d214cf` | 234 |
| 37 | `composite-master-v18/shot-37.mov` | `1860bda94827b68efd04913c82a30ce18748e8922d65a5c338fc3e110f318191` | 191 |
| 38 | `diagram-master-v18/shot-38-finished.mp4` | `9edb5d86180eb020374c7cd8c99a832d6344a8e013aeac57c31b03a2346430eb` | 131 |
| 47 | `diagram-master-v18/shot-47-finished.mp4` | `90bdaafcb53a1cb9505fbede72a85b924c2fc87f051b070d65289158304f3f1c` | 156 |
| 48 | `diagram-master-v18/shot-48-finished.mp4` | `7af8f4a53220f5e18c3567c84f02af7a1de11699006565dbfd9b65ad6217c2bb` | 306 |
| 55 | `diagram-master-v18/shot-55-finished.mp4` | `4a317b06b2479be1aa12d52be09a4c54f982550f2963aedeecacf20977d28986` | 216 |
| 60 | `diagram-master-v18/shot-60-finished.mp4` | `f3d782ef07860e87228758ca9a55bce1d8efc7c546db1761a50221d41e776840` | 306 |
| 61 | `composite-master-v18/shot-61.mov` | `b09b9823baf98558b9b502e1ba2f24765402c1547bb17fea9bd2b1c43dc7d4f4` | 154 |

## Left open

- **N02.** The review's "drop the paragraph" is not followed: contract scene es09 requires the plain line. A reviewer should
  judge whether the line built up in three phrases with the larger cut-away answers the finding, at full size and at 390 px.
- **N07 not drawn.** The review asks for field lines that fade. Contract scene es09 (shots 36 to 42) says it must not show field
  lines or any picture of the field fading or surviving on a stopped Earth. Shots 39 and 40 are unchanged.
- **D19 skipped.** It conflicts with scene es11 (`hovering` struck out).
- **D15.** No negative figure is added to the axis: on-screen figures are only those the direction manifest registers. The sign
  and the ticks carry it. A reviewer may still find the scale below zero weak.
- **N12 is not complete for every small mark.** Source and credit lines on shots not rebuilt here keep their earlier colour and
  size.
- **D03, N05, D06, N13** belong to the other maker and were not touched.
- The whole-film checks need the full master, which was not built.

## Checks run on these builds

- **Decode.** All 20 clips decode in full with no error and with the slot's frame count.
- **Preflight** (`run_master.py` without `--build`, with the 20 clips pending): exit 0; 65 shots ready, none missing or stale;
  film-check assembly 4 run, 0 failed (5 others not run, their inputs not given); watermark over text: 0 runs; picture-fixes
  `FILLED`. EDL `master-v18/edl/edl-v18-master.json`, sha256 `2b56cdf43459ef75e7d1032a71bee69153e918213db972ca6787d7f6c6ccfa2f`.
  The sound is revision 2's. This EDL changes when the other maker's clips are pinned: run preflight again then.
- **R-D4, partial measurement.** `measure_rd4.py` was run on the ten rebuilt composite clips only (shots 1, 5, 7 at every third
  frame; 15, 18, 19, 29, 31, 37, 61 at every sixth): every sampled frame counts. No other composite clip changed here, so the
  counted frames cannot be fewer than revision 2's 4,807 (needed: 4,664). The other maker's composite replacements are not
  covered, and the full measurement was not re-run.
- **Looked at by the maker:** selected stills at reduced and 390 px sizes. No clip was watched in real time, and not every frame
  was looked at. This is not a review.

## What a program could have caught at picture stage

| Defect | Check to add |
|---|---|
| N12 | Every text primitive and every overlay: cap height at least 30 px at 1080p and a contrast floor against the pixels behind it |
| D09 | Every text or panel box of every clip, every frame, intersected with the emblem box; fail the build instead of switching the mark off |
| N09, N10 | Every dial, ring, dot row or free curve primitive must name a label key that is visible within a set time and distance |
| N01 | For a shot whose scene says "not a still core": mean optical change inside the named region over the first 12 frames |
| N02 | The smallest labelled inset in a frame, scaled to 390 px, must keep its text at a readable cap height |
| N03, N06 | Each contract scene lists the words or direction marks it requires (`rise`, `away`); search the on-screen strings for them |
| N08 | On-screen strings that begin with a bare verb are listed for a wording read (a flag, not a fail) |
| N04 | Not reliably: two true labels that read as a contradiction need a reader |
| D15 | An axis with bars below zero must have a mark or label below zero |

One more, found while building: the first composite builds were h264 10-bit 4:2:2 in a QuickTime container, which the muxer
tagged as AVC-Intra, so most frames would not decode although the file length and frame count looked right. **Every built clip
should be fully decoded and its decoded frame count compared before it is pinned.** Counting packets (as `apply_verdicts.py`
does) does not see it.
