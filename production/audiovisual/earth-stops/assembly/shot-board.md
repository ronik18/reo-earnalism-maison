# Shot board (paper, 18 December 2026, 12:08 UTC)

Machine-readable twin: `shot-board-20261218T1208Z.json` (65 rows). Timing v5: 12,854 frames. Built by `plan.py --board`
from the stored media manifests (hashes, container packet counts, decoded counts), `review-state.json` and `source-rulings.json`.
No encode and no rehearsal build was run. A clip acceptance is never a shot or film acceptance: sound, cuts and real screens
were not judged by those reviews, and nobody has watched the film.

## Counts

| State | Shots | Frames | Which |
|---|---|---|---|
| READY-ACCEPTED | 20 | 4,283 | 9 10 11 12 14 18 21 25 28 29 30 31 32 33 39 41 51 58 60 62 |
| READY-UNREVIEWED | 1 | 88 | 24 (revision 2, by root's ruling; reviewed without a clip verdict; revision 3 is with a reviewer) |
| IN-FIX | 11 | 2,401 | 6 20 22 34 38 44 47 48 52 55 63 (sent back; the stored clip is the maker's earlier state) |
| MISSING | 27 | 5,079 | 1 2 3 4 5 7 8 13 15 16 19 26 27 36 37 40 42 43 45 46 49 50 54 57 59 61 64 |
| STALE | 1 | 91 | 53 (a proof on the old plate; no range tag) |
| AMBIGUOUS | 5 | 912 | 17 35 (four builds each), 23 56 (roll-out 1 and revision 2b), 65 (first build and revision 2) |

Frame exactness: every READY shot (21) decodes to the timing's count and has the same packet count in its container. No mismatch.
Of the 55 stored video candidates, only two superseded fix-pass-1 builds miss the timing's count (shot 39: 272 against 273; shot 62: 141 against 140); both are ruled out by root's rulings.
Fifteen of the 21 READY clips carry no colour tags and rest on colour declarations by hash in `source-rulings.json`.

## Standing between today and a first full rehearsal build (every shot a real picture), in order

1. Moving clips MV-1, MV-2, MV-3 (earth-render lane; the second host for MV-3 and MV-2): 12 shots depend on them (01 02 05 07 13 37
   59 61 64, and 03 04 53 through frame 358 of MV-1). MV-1: 274 of the 370 rendered frames exist in render scratch, 48 are stored (a tar);
   none is a stored frame folder the plan can read. MV-3 and MV-2 frames are provisional on the second host until its admission
   conditions are met. Owner: earth-render lane and root (storing frames with manifests).
2. Finished composite clips for the 27 MISSING shots (composite lane): 9 moving shots (overlay, crops of 05, 13, 37 and 64 on the
   frames) and 18 still-plate shots (03 04 08 15 16 19 26 27 36 40 42 43 45 46 49 50 54 57). Shots 03, 04 and 53 need PL-2, which is
   MV-1 frame 358.
3. The composite lane's open builds: shot 34 revision 2 (revision 1 sent back), 53 rebuilt on PL-2, and the answers to the
   re-review of 24 revision 3, 23 and 56 revision 2b. Owner: composite lane, then an independent reviewer.
4. The diagram lane's fix pass for the 11 sent-back clips (22 38 44 47 48 52 55 63 06 20 and card 65 revision 3). Owner: diagram lane.
5. Root's rulings (`source-rulings-PROPOSED.json` proposes the first): 17 and 35 (the roll-out 2 builds that re-review C
   accepted), then 23, 56, 65 and 24 once their reviews answer; nothing is chosen silently.
6. Root's decision whether a rehearsal may play sent-back clips: `--include-rebuilt-clips` plays only rebuilt ones, so shots in
   IN-FIX slate; to see the flow with maker's-state clips a new switch is needed (not built).

## Three biggest risks for a frame-true assembly

1. The moving shots carry the whole critical path and arrive from three places (this container, the second host, a tar). A clip
   rendered on one host must not be mixed with another, admission can fail and return a whole clip, and the assembler reads only
   complete PNG folders; getting 1,058 frames stored, hash-listed and turned into finished 1080 clips is the longest chain.
2. Hash-bound acceptance against rebuilds: shots 17 and 35 have four stored builds each and 23, 56, 24, 65 several; every rebuild
   after a review silently makes a different file. The board stops that only if root's rulings and `review-state.json` are updated
   with each filing, and the EDL is rebuilt before any master (the master refuses an EDL hash that differs).
3. Re-timing: any narration repair for the mix-3 problem (the phrase heard on one recogniser only) that moves word times would
   change shot lengths, and every finished clip is frame-exact to timing v5; this is my inference from the lane's design, not a
   statement from the narration lane. Colour is the second thread of the same risk: 15 of 21 READY clips are declared (BT.601,
   limited), not tagged, so a wrong declaration shows at every cut between them and the tagged clips.
