# Thakurda repair clips, batch g: Kusum in scene 23 (23 December 2026)

Status: PROPOSED. Made without a generator, GPU or paid call. The maker does not accept these clips; an independent review has not happened.

Cut j is not in the container. Neighbours were judged from the stills on record and the plan's frame numbers. No join in the film, sound or caption was seen or heard. The pictures called shots 4, 5, 6, 8, 13 and 14 are the candidates on record, not frames of cut j.

All clips: 1920x1080, 24 fps, silent, in the private store (index `production/audiovisual/thakurda/media/repair-assets-20261223g/.media.json`). Frames are cut-j frame numbers, both ends included. Each clip has 12 handle frames at each end.

## Ruling

Ruling A, follow the frozen reference (given by the coordinating session after the maker stopped for it). The frozen Kusum sheet, `sheets/sheets-thakurda-20261214-l1of5/anchor-kusum-default--c3.png` (`cc18c7cbe316b84770967a666a21e0df171696074de6b9b0d7ac4fb97a0e3b66`, hashed here and equal to `refs/refs.json`), shows a small black bindi, a long plait, a sleeved blouse and a faded blue sari with a pale border. A frozen sheet binds; departing from it is not the maker's decision.

The picture on record for film shot 8, `stills/stills-ed96d9b7-c4of4/f01s023-8--c1.png` (`6aedb86fc0c77ea40f0ed05caa4018c5f7aa812a70c38770128a13e6d5efe23a`), has no bindi, a bun and a bare shoulder. Shot 8 is therefore the off-model shot, and so were K1-v2 and K2a-v2, which were made from it. S9 and S10 keep the bindi. The adopted shot 7 still (`e08530fa6cca63c9`) has the plait but no bindi, gold hoop earrings and grey cloth: it is off-model too and is replaced here.

## What the run now does

- **S7-v1** (22:38): she has just risen, dry-eyed, on-model.
- **S8-v1** (22:41): closer on her; her lids fill with water across the shot, no tear falls.
- **S9-v2** (22:45): opens on the same brimming face; six tears run down one after another and the shot ends on the picture the old S9 held throughout.
- **S10-v4** (22:47, kept): her eyes, in tears.
- **K1-v3, K2a-v3** (22:51, 22:54): the same tear-marked face, nearer and nearer.

## Clips

| Clip | sha256 | Bytes | Frames (slot) | Film time and frames | Replaces |
|---|---|---|---|---|---|
| `THK-F5-S7-kusum-v1` | `b6d32af3837d3d88fbbfa537427b32348a2a239bd706870287b1709ad1b4f5f9` | 1715897 | 91 (67) | 22:38.292-22:41.083, 32599-32665 | scene 23 shot 7 (adopted still e08530fa: no bindi, gold hoop earrings, grey cloth with gold trim) |
| `THK-F5-S8-kusum-v1` | `ac780c35b17e54bb693b7c945a435617f5cda386a5d99904705ca5a4dc3932f7` | 1553379 | 121 (97) | 22:41.083-22:45.125, 32666-32762 | scene 23 shot 8 (proxy still 6aedb86f: bare forehead, hair in a bun, bare shoulder) |
| `THK-F5-S9-kusum-tears-v2` | `50e5e7f63ca5e3c1ee62bbfb3e0242dd9d09dbc7f09aeae56e66421c65a27916` | 1524417 | 89 (65) | 22:45.125-22:47.833, 32763-32827 | THK-F5-S9-kusum-tears d26b09bb (batch 20261222c), at the same slot and with the same glide |
| `THK-F5-K1-kusum-v3` | `59808f69741f1e0a5d9f677f1b39889fad96d750be0c8d075d21040c7bd09d5f` | 733840 | 101 (77) | 22:51.583-22:54.792, 32918-32994 | THK-F5-K1-kusum-v2 f4562ced (batch 20261222e), which was made from the off-model shot 8 picture |
| `THK-F5-K2a-kusum-close-v3` | `3188d0560021a7707de08fac1ac5c2cc6b3ff9b9fd9277657ea194e1d1591fd4` | 787898 | 87 (63) | 22:54.792-22:57.417, 32995-33057 | THK-F5-K2a-kusum-close-v2 d481b359 (batch 20261222e), which was made from the off-model shot 8 picture |

Kept, not remade: `THK-F5-S10-kusum-eyes-v4` `a6a31663ff875453f8ede4a10feb7a8b2938f7d049d5d6394dc98fb45b580af5` (batch 20261222e), 22:47.833-22:51.583, frames 32828-32917. S9-v2 ends on the same picture as the old S9, against which S10-v4 was reviewed as a cure; S10-v4 has the bindi and tracks under both eyes. Measured at 32827/32828: mean luma 45.0 out, 38.1 in.

The ids K1-v2 and K2a-v2 are already taken by batch 20261222e (f4562ced, d481b359), so the new clips are K1-v3 and K2a-close-v3.

## How to lay each clip, conditions and what remains

### THK-F5-S7-kusum-v1

- Source: `stills/adopt-f01s023-stills-1872101014/f01s023-7--c1.png` (`e08530fa6cca63c9b59c26942960ef6198aaf4a383059bad890267d963ee3e44`); stills/f01s023-7-onmodel.png
- Words: তৎক্ষণাৎ তক্তা ছাড়িয়া দাঁড়াইল—
- Framing: box [19.57, 11.01, 1324.43, 744.99] to [38.57, 19.52, 1305.43, 732.13] of the 1344x768 still, enlargement up to 1.516
- Lay: Trim 12 head, 12 tail; hard cuts both ends. Same glide as the shot plan (slow drift in, slightly down).
- Conditions: Take with THK-F5-S8-kusum-v1 and THK-F5-S9-kusum-tears-v2. Grade match to the neighbouring film shots: UNTESTED until native frames of cut j arrive.
- Remains:
  - Painted, not redrawn: bindi added, both earrings painted out, a small green stud at the lobe, grey cloth turned faded blue with a pale border. Seen at 3x and 4x; no ring remnant found, but the wall and hair under the old earrings are filled-in colour.
  - Its room is lit warmer and brighter than the S8 to K2a pictures: mean luma 75.5 against 45.2 at the cut 32665/32666 (step of 30 of 255). The step was already in the film between these two drawings; it is not cured here.
  - A different drawing of her from S8 to K2a: rounder face, brown irises, lighter blue cloth. Dry eyes.
  - Flat glide with no parallax. The plank bed, candle stand and mud wall are the still's own; period not rechecked.

### THK-F5-S8-kusum-v1

- Source: `clip-sources/f01s023-10-r2.png` (`cd61f22aab58c6e7c12d387b162db2d23d041aafcbec779840f483a31533c366`); stills/f01s023-9-dry.png and stills/f01s023-9-brim.png (tear layers of the source)
- Words: এবং অশ্রুরুদ্ধ কণ্ঠে রোষের গর্জ্জন আনিয়া
- Framing: box [10.0, 40.0, 810.0, 490.0] to [36.0, 52.0, 796.0, 479.5] of the 1344x768 still, enlargement up to 2.526
- Lay: Trim 12 head, 12 tail; hard cuts both ends. Do not retime: the tear state is tied to the frame number.
- Conditions: Lay with THK-F5-S9-kusum-tears-v2 at 32762/32763: the tear state is the same function of the frame number in both, so the face is identical across the cut (difference 0). Grade match to the neighbouring film shots: UNTESTED until native frames of cut j arrive.
- Remains:
  - Her eyes are not dry at any frame: the lids hold water from about a quarter full at the shot's first slot frame (level 0.28) to full 12 frames before its end. No track runs before S9.
  - Mouth closed and brows lifted in hurt: the plan's cry of rage is not shown, and the words speak of anger in her voice.
  - Enlarged 2.4 to 2.53 times from the still; line edges are soft at 1:1.
  - The narrator is out of frame; the cut to S9 is a pull back on the same drawing (800 to 1344 source pixels wide), not seen in motion.
  - Luma 45.2 out, 39.1 into S9 (the wide frame holds more dark wall).

### THK-F5-S9-kusum-tears-v2

- Source: `clip-sources/f01s023-10-r2.png` (`cd61f22aab58c6e7c12d387b162db2d23d041aafcbec779840f483a31533c366`); tear layers of the source
- Words: আমার মুখের উপর সজল বিপুল কৃষ্ণচক্ষের
- Framing: box [0, 6, 1344, 762] to [100, 30, 1250, 676.875] of the 1344x768 still, enlargement up to 1.67
- Lay: Trim 12 head, 12 tail; hard cuts both ends. Do not retime.
- Conditions: Lay with THK-F5-S8-kusum-v1 before it and THK-F5-S10-kusum-eyes-v4 a6a31663 after it. Grade match to the neighbouring film shots: UNTESTED until native frames of cut j arrive.
- Remains:
  - Opens on brimming lids. Tracks run in this order (cut-j frames): left inner 32769-32798, right 32774-32802, left outer 32783-32810, right thread 32788-32815, right drop 32800-32811, left drop 32806-32823. The last 5 slot frames and the tail hold the adopted picture exactly (painted still against the adopted still: difference 0; clip against the old S9 on frames 73 to 88: mean 0.6 of 255).
  - The tears are revealed downward with a small bead at the head of each track. Nothing else in her face moves: no blink, no breath.
  - At this width the tracks are a few pixels wide; on a phone the arrival may be hard to see.
  - Mean luma rises 39.1 to 45.0 across the shot as the frame closes on the doorway (largest step between frames 0.18).

### THK-F5-K1-kusum-v3

- Source: `clip-sources/f01s023-10-r2.png` (`cd61f22aab58c6e7c12d387b162db2d23d041aafcbec779840f483a31533c366`)
- Words: “আমার দাদামশায় তোমাদের কি করেছেন—
- Framing: box [215.0, 88.0, 775.0, 403.0] to [220.6, 91.15, 769.4, 399.85] of the 1344x768 still, enlargement up to 3.499
- Lay: Trim 12 head, 12 tail; hard cuts both ends. Holds 24 frames, then eases in.
- Conditions: Follows THK-F5-S10-kusum-eyes-v4. Grade match to the neighbouring film shots: UNTESTED until native frames of cut j arrive.
- Remains:
  - Enlarged 3.4 to 3.5 times; soft at 1:1.
  - Frozen for its first 24 slot frames (one second) by its recipe, as K1-v2 was, before it eases in; nothing in the picture moves in that second.
  - She looks down and to her right, mouth closed, while the words are her accusation.
  - The lit doorway fills the right third: mean luma 39.2 out of S10-v4, 53.7 in (step of 14.5 of 255).
  - Tears do not move in this shot.

### THK-F5-K2a-kusum-close-v3

- Source: `clip-sources/f01s023-10-r2.png` (`cd61f22aab58c6e7c12d387b162db2d23d041aafcbec779840f483a31533c366`)
- Words: কেন তোমরা তাঁকে ঠকাতে এসেচ—
- Framing: box [272.0, 103.0, 692.0, 339.25] to [277.0, 105.8, 687.0, 336.43] of the 1344x768 still, enlargement up to 4.683
- Lay: Trim 12 head, 12 tail; hard cuts both ends.
- Conditions: Follows THK-F5-K1-kusum-v3. Grade match to the neighbouring film shots: UNTESTED until native frames of cut j arrive.
- Remains:
  - Enlarged 4.6 to 4.7 times, the most of the set: lines are soft and slightly rounded at 1:1.
  - Same drawing and expression as K1-v3, closer; mouth closed.
  - Tears do not move in this shot.

### THK-F5-S10-kusum-eyes-v4 (kept)

- Remains:
  - A different drawing from S9: thinner tracks (two fine lines an eye against broad tracks and drops), brown irises against black, an angrier brow. The state agrees; the drawing style of the tears does not.
  - Review finding E-05 (hair nearly solid black) is unchanged.
  - Grade match to the neighbouring film shots: UNTESTED until native frames of cut j arrive.

## Checks run

- Every clip decoded: frame counts as in the table, no repeated frame in S7, S8, S9 and K2a; K1 is left out of that count because its recipe holds it still for 24 slot frames; largest luma step between frames 0.18 of 255.
- Tear state at 32762 and at 32763: identical (difference 0). Painted end state against the adopted shot 9 still: identical after rounding.
- S9-v2 against the old S9 on frames 73, 77, 82, 88: mean difference 0.58 to 0.61 of 255, largest 17 (encoding).
- Cuts, last slot frame against first slot frame (mean luma out, in; distance of mean Lab colours):
  - S7 to S8: 75.5, 45.2; 17.8
  - S8 to S9: 45.2, 39.1; 6.8
  - S9 to S10: 45.0, 38.1; 5.5
  - S10 to K1: 39.2, 53.7; 15.0
  - K1 to K2a: 53.5, 45.1; 6.9
- Looked at: every clip's first and last slot frame, the tear arrival frame by frame at 3x, S8, K1 and K2a at 1:1, both earring areas of S7 at 3x and 4x.

## Method

One drawing (cd61f22a, the adopted shot 9 still, on-model) carries S8, S9, K1 and K2a. Its tears were separated into layers (two lid pools, four tracks, two drops) over a reconstructed dry face; the layers come back as a function of the cut-j frame number and end exactly on the adopted picture. Shot 7 is the adopted shot 7 still painted toward the sheet. The sheet itself was not used as a picture source: its plait falls on the other side and its cloth is lighter. Builder: repair-assets-20261223g/make.py.

Two methods were set aside on the way: enlarging with a Lanczos base and three sharpening passes (it drew halos along the lines), and a first earring paint-out that smeared the jaw line (the ring is now masked by its place and the jaw line left alone).

## Other Kusum shots of scene 23, not remade

- **Shot 4** (`stills/stills-ed96d9b7-c4of4/f01s023-4--c1.png`, `50a77cd4b4157393`): she lies on the bed with her head covered; too small to read a bindi. Not judged off-model; listed as unchecked.
- **Shot 5** (`stills/stills-ed96d9b7-c4of4/f01s023-5--c1.png`, `428f3de228cf05a4`): hand and plait; forehead hidden. The still the adoption names for shot 5 (d6d02242) is not in the container and was not seen.
- **Shot 6** (`stills/stills-ed96d9b7-c4of4/f01s023-6--c1.png`, `42673706e1fcbdc1`): OFF-MODEL: no bindi, bun, hanging earring, reddish blouse. Its plan has her tear-streaked already, before S9.
- **Shot 13** (`stills/stills-ed96d9b7-c4of4/f01s023-13--c1.png`, `fadf2fcc6d23cc98`): OFF-MODEL: no bindi, a different earring, grey-green cloth, an older face.
- **Shot 14** (`stills/stills-ed96d9b7-c4of4/f01s023-14--c1.png`, `5c0e50e43de4f2f9`): OFF-MODEL: back view with a bare back and a red strap, and a white border round the frame.

Shots 1, 2, 3, 11, 12 and 15 do not show her.

## Open

- Independent review of all five clips and of the run S7, S8, S9, S10, K1, K2a in motion.
- Grade match to cut j's neighbours (shot 6 before S7; the shot after K2a at 33058): UNTESTED.
- The brightness step from S7 to S8 (30 of 255) and from S10 to K1 (14.5).
- One drawing is on screen for about 12.6 of the 16.3 seconds from 32666 to 33057; S10-v4 is the only relief.
- Shots 6, 13 and 14 are off-model and not remade; shots 4 and 5 were not checked against cut j.
- The plan has her tear-streaked from shot 6; this batch starts her tears in S9. If shot 6 keeps its tears, S7 and S8 contradict it.
