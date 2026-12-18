# Shot board (paper, 2026-12-18 20:21:43 UTC)

Machine-readable twin: `shot-board-20261218T2021Z.json` (65 rows; earlier boards are kept beside it as history). Timing v5: 12,854 frames. Built by `plan.py --board` from the stored media manifests (hashes, container packet counts, decoded counts), `review-state.json` (sha256 `fbb51b7e5b2d3fa0...`) and `source-rulings.json`. A clip acceptance is never a shot or film acceptance: sound, real-time playback by a person, cuts and real screens were not judged. This board is paper; it is not a master and not a release candidate.

## Counts

| State | Shots | Which |
|---|---|---|
| READY-ACCEPTED (an independent review accepted this exact build as a clip) | 46 | 1 2 3 4 6 9 10 11 12 14 15 17 18 20 21 22 24 25 28 29 30 31 32 33 34 35 37 38 39 41 44 47 48 51 52 53 55 56 57 58 59 60 61 62 63 65 |
| READY-TAKEN (root's ruling takes the build; no clip verdict) | 0 | - |
| READY-UNREVIEWED (built and stored, with a reviewer or never reviewed) | 5 | 36 40 42 43 45 |
| IN-FIX (every stored build was sent back; a fix pass is under way) | 9 | 8 16 19 23 26 27 46 49 50 |
| MISSING (no usable clip stored (a moving clip incomplete, or no composite)) | 5 | 5 7 13 54 64 |
| STALE (a changed file, wrong frame count, or a build the review did not name) | 0 | - |
| AMBIGUOUS (several builds and no ruling) | 0 | - |

51 of 65 shots are READY (a stored, hash-checked clip with exactly the timing's frames); 46 of them are accepted as clips. Frame exactness: every READY shot decodes to the timing's count and has the same packet count in its container; mismatches: 0.

## Why the not-ready shots are not ready (first reason the planner gives)

- 08 IN-FIX: SENT_BACK: package C group B review: FIX NEEDED. R08-01 Medium (from 'forty-five' the amber highlight covers t
- 16 IN-FIX: SENT_BACK: package C group A review: FIX NEEDED. R16-01 Medium ('about 21 km' and 'schematic, not to scale' 26
- 19 IN-FIX: SENT_BACK: package C group A review: FIX NEEDED. R19-01 High (science): from the cue 'heaped' the inset's sea 
- 23 IN-FIX: SENT_BACK: independent clip review: FIX NEEDED, three Mediums (R23c-01 the disclosure lines are 27 px tall, 5.
- 26 IN-FIX: AMBIGUOUS: 3 different clips stored for this shot; root rules in source-rulings.json
- 27 IN-FIX: AMBIGUOUS: 3 different clips stored for this shot; root rules in source-rulings.json
- 46 IN-FIX: AMBIGUOUS: 3 different clips stored for this shot; root rules in source-rulings.json
- 49 IN-FIX: SENT_BACK: package C group B review: FIX NEEDED. R49-01 Medium (the true-perspective ring reads as an off-cent
- 50 IN-FIX: SENT_BACK: package C group B review: FIX NEEDED. R50-01 High: the satellite completes its lap at frame 295 and
- 05 MISSING: INCOMPLETE: 1 of the 103 frames 1-103 of MV-2 are stored (first missing 2)
- 07 MISSING: INCOMPLETE: 2 of the 226 frames 1-226 of MV-2 are stored (first missing 2)
- 13 MISSING: INCOMPLETE: 1 of the 142 frames 39-180 of MV-2 are stored (first missing 39)
- 54 MISSING: NO_CLIP: no clip stored for this shot
- 64 MISSING: NO_CLIP: no clip stored for this shot
- 36 READY-UNREVIEWED: 
- 40 READY-UNREVIEWED: 
- 42 READY-UNREVIEWED: 
- 43 READY-UNREVIEWED: 
- 45 READY-UNREVIEWED: 

## Rehearsal and master are different states

A rehearsal of that morning's inputs was built from an EDL written earlier the same day (45 clips, 20 slates: 1 2 5 7 8 13 26 27 36 37 40 42 43 45 46 49 50 54 57 64). It is a flow check only: every frame carries `REHEARSAL - NOT A MASTER`, and its file and hashes live in scratch, not in git. The board above is newer than that EDL (review state and rulings moved while it encoded); a master needs all 65 shots READY, none a raw plate, every clip review-accepted, and the mix, none of which exists yet.

