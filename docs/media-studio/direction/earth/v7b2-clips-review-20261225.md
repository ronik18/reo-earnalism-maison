# Version 7, second pass: clip review, lane b (25 December 2026)

Reviewer: an AI model that made none of these clips or their code, working from decoded frames and proof stills; nothing watched in real time or heard.

Independent review of the rendered clips in `composite-master-v22b/`, the end sequence v11 and six new proof stills. The
reviewer made none of them. **Nothing was watched in real time or heard.** Clips: hash, full decode, frame count and
sampled frames. Stills: looked at only.

Against: contract v17, `v7-second-pass-20261225.md`, the version 7 audits, the lane b proof review and its timing
rulings, lessons LR-052 to LR-064, the version 7 word timing, emblem area and title-safe.

All thirteen files match their expected sha256, decode with no error and have the frame count of the same shot in the
version 22 master EDL (the end sequence: 456, as its record says).

## Part 1: clips

| Shot | sha256 | Verdict |
|---|---|---|
| 21 | ea3405635ecf1e9121aeaba91f89290d605bf1b562db092f377022c701bff75f | ACCEPT AS CLIP |
| 22 | c611f2cf245be0a28ead10dce04a3dfb65b1deef04e232c811beeba45849aaa7 | SEND BACK |
| 24 | f8108868a7c07257e0cf91c7df5d645abe23c32169559f72da5eee251b76115e | ACCEPT AS CLIP |
| 25 | abd19b95cbecef5a27b9b58c2039839882c11695581ba35ac96ad0cc6dbbcd15 | ACCEPT AS CLIP |
| 33 | 4eb1473cc2019266b9e2a2ffea5d1055661a876b36a90dcee5a5df9122185f36 | ACCEPT AS CLIP |
| 41 | f27585e9e5b00acf6f7bb6977965103fe497dd5faf4f185f8d63977fb5164ca2 | ACCEPT AS CLIP |
| 55 | 8f8068bc87a0cb73500df7d1fdc337ce16fefb27a942e94aa86f0d001552e480 | ACCEPT AS CLIP |
| 58 | 760377035866d0af32010be87453af94cb546c87f8c742b7b30d272c6b9c4efd | ACCEPT AS CLIP |
| 60 | 67ef23033bf2c129fcb28cc8c381c0ab5aaacd3a6f349ff208933996d14e7bc1 | ACCEPT AS CLIP |
| 62 | 60f48038ab4bbd54238593885bc12a4c99b6c23692823a09f8f4bde14314a657 | ACCEPT AS CLIP |
| 63 | 21fdd8bf245eb58518ac4ba3819cc545f642143ed5b030d2e799e1cd6bb2f024 | ACCEPT AS CLIP |
| 65 | 8c6d98651340f0652f0d9a679b5c58323e5c5783ae47b03da37347aa18fda66d | ACCEPT AS CLIP |

### Why shot 22 goes back

**New fault (LR-064, "nothing moving crosses it").** The enlarged Sun marker passes through the lower half of the label
`fixed stars` on about frames 153 to 197 (1.9 s), at its deepest about 16 px into the letters. The words are drawn on
top and stay legible. The current clip has no overlap: the new version moved this label 16 px down and enlarged the disc.

Smallest fix: put the label back up 16 px (its ascenders then sit at y 55, still title-safe) **and** draw the disc at a
radius of about 20 instead of 27; either change alone leaves it touching. Check every frame from 150 to 200.

Everything else in shot 22 holds: case tag, no turning from frame 0, the short labels keep the meaning of the scene's
items, inset gone in time.

### Accepted clips

| Shot | Checked | Noted, not charged |
|---|---|---|
| 21 | `Today`, both day lengths on their words, `angle exaggerated`, `not to scale`, larger globe | none |
| 24 | Caption word for word on the sampled frames; picture outside the overlay areas identical to the current clip on frames 0, 44 and 87; inset tagged schematic; no corner tag | `a year` comes early (same cue as the current clip) |
| 25 | `Today`, check sum complete with its mark, larger turning globe | drift labels lead `drift` by about 1 s (same cue) |
| 33 | Case 3 tag, cloudless globe, one cell, `textbook picture: no rotation`, `back and forth`, no heat band, last 8 frames fade | none |
| 41 | Case 3 tag, drawings note, Venus and Mercury lines, note inside title-safe | `weaker than ours` slightly ahead of `weaker` (same cue) |
| 55 | Case 2 tag, `schematic, not to scale`, bulges shrink, `a faster collapse`, water toward the poles | `the rock keeps pace` leads `rock` by about 0.9 s (same cue); dim but not empty opening frame |
| 58 | `Today`, dim Earth behind, `Not a forecast` (same meaning as the spoken sentence) | the card starts about 1 s before `forecast`, as ruled in the proof review |
| 60 | `In 2015` on every sampled frame, excess-only note and whole-day figure, `about 1.3 ms`, source line whole, `2020 to 2025` as its own group below zero | the dashed guide ring grazes the foot of one axis figure; it stays legible |
| 62 | `Today`, Moon from lunar data, `not to scale`, brake arrow on `brake`, both labels | `biggest influence` slightly ahead (same cue) |
| 63 | `Today`, axis from zero, both rates with their spans, `a little under 2` | the `1.09 ms per century` label is about 1.6 s ahead of `shorter` (same cue) |
| 65 | Two pages; every credit line of the current card, word for word, whole and legible; the contract line of scene es15 is split across the pages with its words unchanged; inside title-safe; emblem area clear; fades to black | first frames dissolve from shot 64 |

## End sequence

**ACCEPT AS CLIP**: `earth-end-sequence-v11.mp4`, sha256 016d29fc139770f471c2c842a1f5cfecf36afcfd127c34d7e41c53f8aa626a34.

The hold is page B of shot 65. `Coming next` is larger, with the title and `Picture from the next film` inside
title-safe. The 24-frame dissolve lands on the logo video's first frame. The logo video is unchanged (frames 192 to 263
match its source within encode noise). Frames 192 to 455 match v10, and the decoded sound is identical to v10's (by
hash, not heard). Nothing sits in the emblem area. The pointer passes over the Like and Subscribe words as it presses
them: that is the press animation, unchanged from v10.

For the assembler: the master script still pins the previous shot 65 card, and the build inputs still name the previous
end sequence. Both need the new hashes.

## Reading time still open (listed, no new fault)

| Shot | Item | Severity |
|---|---|---|
| 24 | Fixed caption and inset in 3.7 s: owner-accepted open finding | high |
| 22 | `against fixed stars` | low |
| 58 | Card | low |
| 60 | `slightly shorter` | low |
| 65 | End card credits: owner-accepted exception | not scored |
| End | The logo video's two small taglines: owner-accepted exception | not scored |

## Part 2: new proof stills

A proof verdict accepts no clip.

| Shot | Verdict | Checked |
|---|---|---|
| 23 | ACCEPT PROOF | View caption shortened and whole from frame 0; cloud line unchanged; case tag and schematic inset |
| 28 | ACCEPT PROOF | `the Moon` beside its marker and outside the ring on frames 41 to 89; the render script removes it after 89, before `about 27 days` |
| 32 | ACCEPT PROOF | `for scale only` starts on `only` (frame 113) and stays to the end; inside title-safe |
| 34 | ACCEPT PROOF | `year-long day: not that picture` from frame 92; caption word for word as in row R-E8, about 43 px clear of the tightened inset and clear of the limb; composite outside the overlays unchanged but for encode noise; `Today` |
| 35 | ACCEPT PROOF | Featureless globe, no real geography; no band edge at 30 or 60 degrees; `schematic`, turn arrow, bands dimmed; `change the rotation,` from `change`, `pattern changes` from `pattern` |
| 56 | ACCEPT PROOF | Same view caption as shot 23, whole from frame 0; both statements, Sun arrow on `west`, year clock, case tag |

Notes for the renders, none blocking:

- 35: the bands are up from frame 0 but `schematic` fades in from frame 33, as in the current clip. Showing it from frame 0
  would close that gap.
- 23: `west` still comes before the word is spoken (same cue as the current clip).
- Reading time stays short on 23 and 56 (medium) and on 34's last statement (medium), as in the proof review.
