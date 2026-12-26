# Earth v17b: re-review of the rebuilt clips, 24 December 2026

Reviewer: an automated model reviewer (claude-sonnet-5-6, a subagent that made none of these clips; the same one that wrote release-clips-review-v17-20261224.md). It heard no sound and watched nothing in real time: it judged decoded frames, crops, a phone-width still and pixel measurements. Perceived motion, pacing and audio are judged by nobody here.

Result: shots 6, 13, 60, 65 and end sequence v8 are ACCEPT AS CLIP. This replaces only their SEND BACK verdicts in the v17 review. A clip verdict is not acceptance of the film.

| shot | file | full sha256 | verdict | notes |
|---|---|---|---|---|
| 6 | diagram-master-v17/shot-06-finished.mp4 | a046a63283502d7f580466af322481e1a0eab60fa731e4c9858a2c45af25477b | ACCEPT AS CLIP | Fixed: the cube now meets its shadow, with no lit ground between them (looked at every 12th frame or closer from 0 to 120). Ground, sea, bus, words and frame count (258) show nothing worse. |
| 13 | composite-master-v17/shot-13.mov | dc87a3f0b84827cc12723c2ccb63bb0a467b022ddd78a16d00198f87aa2a982c | ACCEPT AS CLIP | Fixed: every frame from 34 to 69 and 82 to 111 inspected. The panel grows at 37-45, 54-62 and 88-96 and each new line fades in afterwards, always inside it. Only those growth frames differ from v1. 142 frames. |
| 60 | diagram-master-v17/shot-60-finished.mp4 | 0e12f01db015dc44faec4d6ce94b74ee5545beb7d2d9cb82858d6849a0ff04cc | ACCEPT AS CLIP | Fixed: the "−0.25" lettering is gone; the unlabelled axis stub and dotted line remain. "In 2015" is present and unchanged on all 306 frames; source line from 72-77 to the end; "2015" is clear of other lettering. |
| 65 | composite-master-v17/shot-65-finished.mp4 | 2440c97491b54b9bec384623d4d0b7d96ada7880f154269c6f250b84179841a2 | ACCEPT AS CLIP | Fixed: credits back to 48 px, heading larger (68), panel translucent with its top at about 178 px, so the emblem box is clear of it. Readable at 390 px (cap height about 7 px). Five contract lines word for word plus the night-lights line. The collage moves less visibly than in v1 (median frame change 0.25 against 0.55) but moves on every frame. |
| end sequence v8 | end-sequence-v8/earth-end-sequence-v8.mp4 | 242ef6ca0740bfd5671cff64c4dc52b60739e74ef95aeb30d03997b912b99dee | ACCEPT AS CLIP | Carries the corrected card. 456 frames; picture differs from v7 only in frames 0-191; "Picture from the next film" stays larger; logo and Like/Subscribe unchanged. Audio packets and decoded audio hash equal v7's. |

I accept end sequence v8 as a hand-off (mp4 242ef6ca0740bfd5671cff64c4dc52b60739e74ef95aeb30d03997b912b99dee, record 64cf32f1ccbd3c7518eac25f567fc84225544981a81857396ba0cbfe9b89733a).

Files are under production/audiovisual/earth-stops/media/. Frame numbers are clip frames from 0. Hashes were computed from the files; the four shot hashes are the ones picture-fixes.json names.

Still open, neither a reason to send back: the card's 88 words are fully visible for about 8.7 s, too short to read them all, as in v1 (no contract row sets a reading time); the truth of the night-lights attribution was not checked (no source access).

The join from shot 65 (cut at its frame 179) to v8 frame 0 shows no visible jump (0.02 per cent of pixels change by more than 24 levels).
