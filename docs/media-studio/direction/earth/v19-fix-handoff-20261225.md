# Earth v19 picture fixes: maker's hand-off (revision v4)

Source: `full-master-review-3b5e337fdaae-20261224.md`. Lane: `production/audiovisual/earth-stops/master-v19/`
(driver `composite/rev_v19.py`). 38 clips after the send-backs below, built from the clips master v18 names; each decodes in full with the old
frame count. Each is a pending row in `inputs/picture-fixes.json`. No master was built and no verdict is recorded. No paid call.
Sound, narration, captions, shot timing and figures are unchanged.

## Defects

| Id | Shot | Outcome |
|---|---|---|
| V01 | 7 | Fixed: note at 56 px (v2's size); the rate is on a third line and its leading ";" is dropped. Words unchanged. |
| V02 | 17 | Fixed: "continents shown as today" moved 50 px lower. |
| V03 | 56 | Fixed: the two dials are 1.34x larger, labelled "spin" and "a year". |
| V04 | 60 | Fixed: the lone minus sign is removed. |
| V05 | 37 | Fixed: onset kept at local frame 164 (the spoken cue), fade cut from 8 to 3 frames: full from 166 to 190 (25 frames). |
| V06 | 7 | Partly: from frame 191 the blue arrow lies on top of the equator line. The arrow stays to the end of the shot, so the line is not held until the arrow has gone. |
| V07 | 54 | Fixed: the panel's foot follows its content and only grows. |
| V07 | 34 | Skipped: contract R-E8 requires the lossless composite frames outside the overlay boxes to match the rebuild from the source; editing the decoded clip would break that evidence. |
| V08 | 16 | Open: the enlargement lifted globe pixels; the clip is dropped and shot 16 keeps the v18 clip. |
| V09 | end card | Skipped: it is inside the accepted end sequence. A change needs `inputs/build-inputs.json` `files.end_sequence` (sha256 and `accepted`) and `files.end_sequence_record` re-signed. |

## N12 (type size)

Source and schematic notes were enlarged 1.08x to 1.25x from their own pixels (words unchanged), most grey ones brightened;
none is smaller than before. By estimate from stills they are now about 47 px or more (cap about 7 px at 390 px wide).
Still at about 43 to 45 px:
- shots 20 and 25: enlarging damaged the glow behind the note, so both keep the v18 clip;
- shot 57: both notes (dropped after review), and shot 2's "(arrows: schematic)" (brightened only, 1.0x, to clear a leader line);
- shot 24 (R-E7 photograph) and shot 34 (R-E8): pixel-identity evidence;
- shot 65: the end card, held by the end sequence.
Shots with no entry in `OPS` were judged from one still each, not measured.

## Shot 37 and R-D4

The core's soft shadow now ends at radius 334 px (was 346); `measure_rd4.py` counts it as `BALL[37]`. It also carries V05 and
the N12 note size. Shot 37 counts all 191 frames (cover at most 0.4825).

Whole film with the new clips (`--clips`, stride 3): **by frame 4807, whole shots 4722** of 13323 (4664 needed). Every
rendered shot touched here counts as it did on the v18 clips. Re-run after the last send-back rebuild (shots 16 and 57 on their v18 clips): the same totals.

## Send-backs (reviews v19a, v19b, v19c), 25 December

| Shot | Outcome |
|---|---|
| 2 | Second note back to 1.0x, brightened only: clear of the "air and sea" leader. |
| 16 | Dropped (no certain fix in time): v18 clip stays, V08 open. |
| 17 | Only the letters and their glow move (box 6 px higher); no box edge or ghost in a 7x brightened view at frame 184. |
| 32, 38 | Ground read beside the old note, no negative lettering deltas, no bicubic undershoot: the dark bar and rectangle are gone. |
| 47 | Box foot at y=472, no 16 px rise: the line above the Moon is gone. |
| 54 | The foot carries its own corner arcs across the whole width: no border stubs; the panel still only grows. |
| 55 | Anchor moved right: the gap to "poles" is no smaller than before. |
| 57 | Dropped: v18 clip stays, both notes at their old size. |
| 60 | Erase box widened: the dot is gone on all 306 frames. |
| 22, 48 | Not sent back, but the same dark patch was measured, so rebuilt the same way. They need a fresh review. |

Dark-patch scan of the other clips (every 8th frame, inside the note boxes, at least 5x5 px more than 2 levels of 255 below
what was there): none beyond 22 and 48. Left over: 5x9 px in shot 48 near frame 16 (4 levels) and a 6 px speck in shot 23.
A 1 to 2 px darker rim round some enlarged letters (bicubic undershoot) remains in clips not rebuilt.
The driver now differs for flat diagram notes, so a re-run of an accepted one would not give the same bytes.

## For the reviewer

- Looked at: one late still of each clip, entry stills of the diagram notes, crops against the old clips, 390 px stills and
  frame strips for shots 7, 37, 54 and 56. Not every frame was looked at, and nothing was watched in real time.
- Faint traces may remain in the padding beside a few enlarged diagram notes. Check the note edges on every touched shot.
- Manifests record the driver's hash at the time of each build; later edits changed other shots' boxes.

## Clips

| Shot | File (under `media/`) | sha256 | Frames |
|---|---|---|---|
| 1 | composite-master-v19/shot-01.mov | 529e73c8b91edfdccd7b1adc80b0b3c89bd9b04df835c523f8a7924a80b57363 | 251 |
| 2 | composite-master-v19/shot-02.mov | 85dad3aa628a4a3382f5c945317d6fde69980f54ccf8dc53077a2be407e7074f | 107 |
| 3 | composite-master-v19/shot-03.mov | 96e3410c2ec8014734248623dd57966c6e2148ee6f9cb975f0ea7a66f80e9802 | 221 |
| 7 | composite-master-v19/shot-07.mov | 30ecb9cf4b3d9b5f8c1ce2c4e79b4e3627936d4251fcc696ce29bcf75fa8388b | 226 |
| 10 | diagram-master-v19/shot-10-finished.mp4 | f9ce2f17c80f83f71d96045dbbee3e4128878a4c47f0b927e5c210ed86b663d5 | 234 |
| 14 | diagram-master-v19/shot-14-finished.mp4 | d9ca95857bdfd07ec641f5bd71a794264ee8208d8ebd9a1e7dd6ff829adacfc7 | 283 |
| 17 | diagram-master-v19/shot-17-finished.mp4 | 74df070bb37658e774dadfcc5ec93fe5d1915b68f887375613c32bb230e93d77 | 278 |
| 18 | composite-master-v19/shot-18.mov | 11604f07303d4fe24ffaf97cedb416103bc763c566d8b2541c727becdcd12427 | 288 |
| 19 | composite-master-v19/shot-19.mov | 7663bdd76be5c040ac7b1aa4dd3013e0d2cd7edbbecd273372b53b2f390507c6 | 279 |
| 21 | diagram-master-v19/shot-21-finished.mp4 | 22c7d3dc094cb8c20914664274c40649cedf64b7cde64eb63b9325b2bd4de077 | 263 |
| 22 | diagram-master-v19/shot-22-finished.mp4 | b5acd0409056dc268581e55abcada1aeb1ad339ce22ff0c8ac2f3eb08397bd2c | 302 |
| 23 | composite-master-v19/shot-23.mov | c89973bc4ef2d7a6eb9d5fe284f9d2c8f9cd3d8184d244dbf91629d03620d655 | 75 |
| 26 | composite-master-v19/shot-26.mov | 963bc799ee6cb54b547b94adfb7652c0a7a9d7b505484d4afc6ee5ebc3a46db3 | 91 |
| 27 | composite-master-v19/shot-27.mov | 5f691e3f403cae480e4ba368921cb0b4c84b1f10f6ed6901515b6bd2c8cf09eb | 41 |
| 29 | composite-master-v19/shot-29.mov | 9e320ffe87a87c7f1eb9929d7b5dd0b270087b10112aee45db1379cbf607dee4 | 101 |
| 31 | composite-master-v19/shot-31.mov | 4a8e9b8eacc984dd6d9ba3c5cdfbb9a9a3d0f4f40a6bc7436447628393d31039 | 74 |
| 32 | diagram-master-v19/shot-32-finished.mp4 | e3d97f74f0164c540854419112ce1106ef9e6cf9a5fdd93eb9f114003d8ff827 | 166 |
| 36 | composite-master-v19/shot-36.mov | 555746b2db8e1b5a706182b2199cdac55671091c458a1615260c048a7698cc03 | 159 |
| 37 | composite-master-v19/shot-37.mov | 41c7fe3ad11c48ab1aea311c6c1c08f83e8d1b79813a59a831941a2e7f2dd25b | 191 |
| 38 | diagram-master-v19/shot-38-finished.mp4 | fd303a418158cbc1ddeda393af6db7cdd22b7a274ac0ada27dc578e7a614e29b | 131 |
| 39 | diagram-master-v19/shot-39-finished.mp4 | e7b627e98f49673ab4342be347280f6fcc0bf5dbd7787617285300a0fc9c0bc2 | 273 |
| 40 | composite-master-v19/shot-40.mov | 582c16a98ff0dedb5ccd9b233c0ce47925e6d5f7baa10e115d837526222fe5b2 | 142 |
| 41 | diagram-master-v19/shot-41-finished.mp4 | 4c191cfc54896f7c2f7f2ec2fa7a49373d51398877a92ad53a46018b38422b63 | 295 |
| 43 | composite-master-v19/shot-43.mov | 4daf1d936b06026dba6c9e0546c05db8b765cc7f390709d8197fa8faee54492b | 211 |
| 44 | diagram-master-v19/shot-44-finished.mp4 | ee9e5a9f3fc8ef19f641ca3dd0b25703601bec5153478d9d32681ec17ff2cf87 | 196 |
| 45 | composite-master-v19/shot-45.mov | df2738e97ee4d2bba8ca096953883c257cd838abc7a513d964e29e6c1b5f2e30 | 267 |
| 46 | composite-master-v19/shot-46.mov | 4db85022f8ece2e79b600e0d68d6112286ca97f47fc11fa11ac10a2490c74d46 | 115 |
| 47 | diagram-master-v19/shot-47-finished.mp4 | 6719a1e98898882765a3f235398ac274ae36f3c5f0bee0e60468e6b3c771aeb0 | 156 |
| 48 | diagram-master-v19/shot-48-finished.mp4 | af0cb78e169d6fa8154f141e62d03a76525f771fd43a8dae499a1c57d7558ca4 | 306 |
| 53 | composite-master-v19/shot-53.mov | b7dcb96ae95ed4731321c169c8b1de947bfbe6a8dc5e5420e2e6842d7044dac3 | 91 |
| 54 | composite-master-v19/shot-54.mov | e13bc978a92ca81ce169564795e985e61175570658f33c4f9c6797257c6c2707 | 358 |
| 55 | diagram-master-v19/shot-55-finished.mp4 | d40d7a64676f1e607c95b009f4a494618859e20e337c3183752f02a89d3a1102 | 216 |
| 56 | composite-master-v19/shot-56.mov | 402d0ac4ba1527772888a674c1627834f46ed8527446983b04bdda6f5be9e1ee | 159 |
| 59 | composite-master-v19/shot-59.mov | c46acae73fd120e362e8ed8338137e596621e45c91394ee20b02eecc37fb191f | 69 |
| 60 | diagram-master-v19/shot-60-finished.mp4 | 1d693e58e3950c7e33859218946d677d98f81b1f7277a93f8ec6e14db9354278 | 306 |
| 61 | composite-master-v19/shot-61.mov | dcb264372568872d4b13335bdcbfa73285bcadfc2d2f92cef59eae91b98d5794 | 154 |
| 62 | diagram-master-v19/shot-62-finished.mp4 | e5bdb474c9f31758e0ade84de849f7f66f8ee1d0a8392e9552cb22cd6ac024ec | 140 |
| 64 | composite-master-v19/shot-64.mov | 6dae42286e9a58a8d1d3d2fafc7d1ade0bda3f313318d82dd5ebc596ba99fed1 | 196 |

Assembly preflight (`run_master.py` without `--build`), run before the send-backs and not re-run since: edit list ready with 64 clips, film-check assembly 0 failed, 13323
frames, watermark-over-text runs 0.
