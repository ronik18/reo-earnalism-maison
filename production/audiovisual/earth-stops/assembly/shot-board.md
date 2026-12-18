# Shot board (paper, 18 December 2026, 14:40 UTC)

Machine-readable twin: `shot-board-20261218T1440Z.json` (65 rows; the 12:08 board is kept beside it as history). Timing v5:
12,854 frames. Built by `plan.py --board` from the stored media manifests (hashes, container packet counts, decoded counts),
`review-state.json` and `source-rulings.json`. No encode and no rehearsal build was run. A clip acceptance, or a clip taken by
root's ruling, is never a shot or film acceptance: sound, real-time playback by a person, cuts and real screens were not judged.

## Counts

| State | Shots | Which |
|---|---|---|
| READY-ACCEPTED (an independent review accepted the build as a clip) | 28 | 9 10 11 12 14 17 18 20 21 25 28 29 30 31 32 33 35 38 39 41 44 47 51 55 58 60 62 65 |
| READY-TAKEN (root's ruling takes the build as the clip; the review gave no clip verdict) | 4 | 23 (rev 2b), 24 (rev 4), 34 (rev 2b), 56 (rev 2c) |
| IN-FIX (every stored build sent back; a further pass is with the maker) | 5 | 6 22 48 52 63 |
| MISSING | 27 | 9 wait on a moving clip (1 2 5 7 13 37 59 61 64); 3 and 4 wait on MV-1 frame 358 (PL-2); 16 wait on a plate composite (8 15 16 19 26 27 36 40 42 43 45 46 49 50 54 57) |
| STALE | 1 | 53 (a proof on the old plate, no range tag; needs PL-2) |
| AMBIGUOUS | 0 | |

Frame exactness: all 32 READY shots decode to the timing's count and have the same packet count in their container; no mismatch.
Open items are carried in `review-state.json` (`open_items`, `pending_prove_defects`) and are not acceptance: shot 34 has S34-01 (Medium
crowding, for a person's viewing), R-E8 viewing with sound, the defect records D1, D2, D4 and the cut findings at 269.42 s and
275.92 s to enter with `eav prove-defect` when the master version is registered, R-ref-R04 movement on MV-3 footage, and its rights row on HOLD;
shot 24 has Low R24-03; shot 56 has R56-06 flagged for a person's viewing.

## Standing between today and a first full rehearsal build (every shot a real picture), in order

1. Moving clips (earth-render lane, the second host for MV-3 and MV-2): 12 shots depend on them (01 02 05 07 13 37 59 61 64; 03 04 53
   through MV-1 frame 358). Stored are 48 MV-1 frames in a tar and MV-3 frames 1 to 216 in four tars (provisional); the plan reads only
   frame folders. Owner: earth-render lane and root (unpacking and listing frames with manifests).
2. Finished composite clips for the 27 MISSING shots and a rebuilt 53 (composite lane): 11 on moving frames (overlay, crops of 05, 13, 37, 64),
   16 on still plates.
3. The diagram lane's sixth pass for 6 22 48 52 63, then one independent review.
4. The person's real-time viewing that several open items wait for (34, 24, 56), and the whole-film review. Owner: owner/root.
5. Root's decision whether a rehearsal may play maker's-state or sent-back clips (`--include-rebuilt-clips` plays only rebuilt ones).

## Three biggest risks for a frame-true assembly

1. The moving shots carry the critical path and arrive from three places (this container, the second host, tars); a clip rendered on one
   host must not mix with another, MV-3's temporal admission is still partial, and the assembler reads only complete PNG folders.
2. Hash-bound acceptance against rebuilds: shots 22, 48, 52, 63 and 06 now have two stored builds each, and 17 and 35 four; every
   rebuild after a review is a different file, so rulings and `review-state.json` must be updated with each filing and the EDL rebuilt
   before any master.
3. Re-timing and colour: any narration repair that moves word times would change shot lengths (my inference, not the narration lane's);
   and an untagged clip rests on a colour declaration by hash (15 of the 32 READY clips), so a wrong declaration would show at every cut to a tagged clip.
