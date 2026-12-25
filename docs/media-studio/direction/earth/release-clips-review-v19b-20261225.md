Reviewer: independent model reviewer (clip review b)

Earth revision 4, shots 26, 27, 29, 31, 32, 36, 37, 38, 39, 40, 41, 43, 44. Each new file matches its pending sha256.

| shot number | full sha256 | verdict | reason |
|---|---|---|---|
| 26 | 963bc799ee6cb54b547b94adfb7652c0a7a9d7b505484d4afc6ee5ebc3a46db3 | ACCEPT AS CLIP | Both notes about 1.25x in ink, words unchanged, no ghost at 10x gain; Sun arrow, inset and longitude label stay clear; no jump or drop. |
| 27 | 5f691e3f403cae480e4ba368921cb0b4c84b1f10f6ed6901515b6bd2c8cf09eb | ACCEPT AS CLIP | Three notes larger, all words unchanged, lines separated; no ghost at 10x gain; present on every frame. |
| 29 | 9e320ffe87a87c7f1eb9929d7b5dd0b270087b10112aee45db1379cbf607dee4 | ACCEPT AS CLIP | Composite and lights notes larger, grown upward, clear of the corner tag; 'Not modelled' panel unchanged in stills. |
| 31 | 4a8e9b8eacc984dd6d9ba3c5cdfbb9a9a3d0f4f40a6bc7436447628393d31039 | ACCEPT AS CLIP | 'rendered from satellite data' note larger and clean; 'Earth: atmosphere today' and the globe unchanged in stills. |
| 32 | 1c01973e90e5f791961a41cdd72e973eff368b21c231a4d7037d1dadae2efae2 | SEND BACK | Hard-edged dark trace where the old note was: a flat bar about 12 px wide left of 'a sense of scale only' (x 1297-1308, luma 4-5 against 9, frame 165), and a thin line right of 'only'. Faint at 1080p, but a patch edge. The note itself is larger and reads well. Fix in `master-v19/composite/rev_v19.py` `grow()` for this diagram note: take the flat row background from plain pixels just outside the old note (not the 25th percentile of the box) and zero negative luma deltas (`d[d < 0] = 0`) before both the erase and the paste; rebuild this shot; no pixel beside the note may sit more than 2 levels (8-bit) below the surrounding background. |
| 36 | 555746b2db8e1b5a706182b2199cdac55671091c458a1615260c048a7698cc03 | ACCEPT AS CLIP | 'schematic' larger, clean; nothing else changed. |
| 37 | 41c7fe3ad11c48ab1aea311c6c1c08f83e8d1b79813a59a831941a2e7f2dd25b | ACCEPT AS CLIP | Core shadow: new/bare-globe ratio is 1.00 from radius 334 px about (1046, 546) (frames 0, 95, 190; old ran to 346). 'magnetic field' first shows at the same frame (164) and is full from 166, not 171, to 190 (25 frames, was 20); the arrow and the left-hand phrase fade with it. Notes larger, clean, no blink. |
| 38 | e8d8925f2f28d01f40331832e854927ee9d72913e185462f94e43044d86965de | SEND BACK | Plain dark rectangle left of 'schematic, not to scale' (solid at x 672-688, y 860-884, luma about 5 against 10), seen at near native size in the early and middle frames; flat dark traces run round the letters. Fix in `master-v19/composite/rev_v19.py` `grow()` for this diagram note: take the flat row background from plain pixels just outside the old note (not the 25th percentile of the box) and zero negative luma deltas (`d[d < 0] = 0`) before both the erase and the paste; rebuild this shot; no pixel beside the note may sit more than 2 levels (8-bit) below the surrounding background. |
| 39 | e7b627e98f49673ab4342be347280f6fcc0bf5dbd7787617285300a0fc9c0bc2 | ACCEPT AS CLIP | Both notes larger and clean (no hard edge at 9x gain), fade-in smooth. Note: the gap between '30,000 years' and the source line falls from 63 to 33 px at the end; they stay distinct by colour, size and baseline. |
| 40 | 582c16a98ff0dedb5ccd9b233c0ce47925e6d5f7baa10e115d837526222fe5b2 | ACCEPT AS CLIP | Both notes larger, words unchanged, no ghost at 10x gain; the four labels and their order unchanged in stills. |
| 41 | 4c191cfc54896f7c2f7f2ec2fa7a49373d51398877a92ad53a46018b38422b63 | ACCEPT AS CLIP | 'schematic' larger and brighter, no hard edge at 9x gain; cards and figures unchanged in stills. |
| 43 | 4daf1d936b06026dba6c9e0546c05db8b765cc7f390709d8197fa8faee54492b | ACCEPT AS CLIP | Three side labels larger, leaders intact, no ghost. Note: their left edges, aligned before, now differ by up to 6 px ('near side' sits in slightly); not harmful. |
| 44 | ee9e5a9f3fc8ef19f641ca3dd0b25703601bec5153478d9d32681ec17ff2cf87 | ACCEPT AS CLIP | 'exaggerated, not to scale' larger and brighter, no hard edge at 9x gain; tide label unchanged in stills. |

## What was checked

- Every frame of each new and old clip was decoded with no error; frame counts are equal. Each new frame was differenced against the old one. Beyond the named fixes, only small scattered differences of a few frames were seen, taken as encoder noise from their size.
- Changed regions were compared side by side on sampled frames; note brightness and ink were followed on every frame for the larger regions (the only jumps are shot 37's intended 3-frame fade).
- No clip has lettering or a changed pixel inside the emblem box (x 1760-1872, y 48-160); the emblem itself is not in these clips.
- Stills of the last frame at 390 px wide: no label is smaller than before; the enlarged notes are small but legible. Wording and figures are unchanged, and no contract v11 must_show or must_not_show item was seen to change (es06, es07, es09, es10).

## Not inspected

- Nothing was watched in real time and nothing was heard; cue timing against the narration was not re-checked (only that shot 37's onset frame is unchanged).
- Not every frame was looked at by eye. Joins with neighbouring shots, the assembled master, the emblem over these clips, R-D4 for the whole film and the maker's manifests (beyond shot 37's) were not checked.
