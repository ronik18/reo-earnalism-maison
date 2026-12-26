# Thakurda: independent review of the second set of repair clips (22 December 2026)

**Reviewer.** An independent agent on Claude Opus 5.6 (`claude-opus-5-6`), which made none of these clips. It read the maker's index first, so this is not a blind review.
**Scope.** The fourteen clips of `repair-assets-20261222b.md`. Nothing here accepts a cut or the film, and no register row closes on it.
**CURES** = in its own slot the clip removes its part of the stated fault and adds no high defect. **UNTESTED** = the fault itself could not be confirmed.

## Method and limits

- All 14 clip hashes and source hashes match the records. All 1,701 frames were decoded and each compared with a separate resample of its still: mean difference 1.39 to 2.38 of 255, worst 24-pixel block 5.9, largest brightness step 0.22, no repeated frame. So nothing changes inside a clip, and a fault in the still is on every frame.
- Looked at by eye: slot-first frames at 1920x1080, slot-last frames at 640 wide, selected details enlarged, and the stills behind neighbouring shots. Other frames were checked by measurement only.
- **Not possible here:** watching in real time, hearing anything, or seeing a join. Cut j is not in the container; its neighbours are read from the recorded picks.
- No clip shows a readable hand. W3's small standing man has hands too small to count.

## Verdicts (clip frames count from 0; the slot starts at frame 12)

| Clip (THK-) | sha256 | Row | Verdict | Frames that show it |
|---|---|---|---|---|
| F1-W1-lane | `16002074` | F1 high | **CURES** its part | 12, 102: courtyard, no person |
| F1-W2-elder | `064e4fed` | F1 high | **CURES** its part | 12, 184: one elder, white moustache, clean chin, no hand |
| F1-W3-mansion | `c87dfacc` | F1 high | **CURES** its part, but replace the picture (B-02) | 12, 95: no elder; a young dark-haired man |
| F1-W4-houses | `175dab88` | F1 high | **CURES** its part | 12, 59: two houses, no person |
| F1-W5-window | `6128134e` | F1 high | **CURES** its part | 12, 124: two windows, no person |
| F5-S10-kusum-eyes | `c21975ab` | F5-F, F5 high | **DOES NOT CURE** as placed (B-01) | 12, 101: face is undistorted, but it repeats j's shot 9 |
| F6-S3-canon | `742fde8b` | F6 high | **CURES** its part, all five canon clips together | 12, 76: bald crown, side tufts, moustache, clean chin |
| F6-S8-canon | `513691ca` | F6 high | **CURES** its part, same condition | 12, 138: same man as S6 canon; no black band |
| F6-S15-canon | `b4de9de9` | F6 high | **CURES** its part, same condition | 12, 146: same type of head; hands and feet out of frame |
| F3-R-speaker | `8d17f708` | F3-R high | **CURES** the wrong face, if the timeline owner lifts the hold | 12, 118: the man of scene 10 shot 1; no beard, no fan |
| RF-0824-elder-hookah | `3c7b60ea` | R-FACES medium | **DOES NOT CURE** (B-03) | 12, 85: clean chin, between two bearded neighbours |
| NB-s010-5 | `c622451a` | N-BANDS low | **UNTESTED**; clip has no band | 12, 141 |
| NB-s023-6 | `8d5428ce` | N-BANDS low | **UNTESTED**; clip has no band | 12, 100 |
| NB-s028-13 | `34c89c85` | N-BANDS low | **UNTESTED**; clip has no band | 12, 50 |

## Findings

| Id | Clip | Sev. | Finding | Smallest fix |
|---|---|---|---|---|
| B-01 | F5-S10 | **high** | The recorded pick for j's shot 9 (`5067420a`), directly before this slot, is the same drawing of the same face, with a boy in the background and washed-out hair. Laid in, the face stays for about 6 s while the boy vanishes and the hair turns black at the cut. The maker warned only about K2b. | Change shot 9 in the same edit. The later plan gave shot 9 another still (`cd61f22a`), which is not in this container; then look at 9, 10 and K1 together |
| B-02 | F1-W3 | medium | This still is the recorded pick for j's first story picture (scene 1 shot 1, from 00:28.8), about 11 s after this slot ends. The direction named a different still, scene 10 shot 16: the decayed, empty mansion, which also suits "debt-ridden family" better. The index does not mention the swap. The man is about 160 pixels tall, not "very small", and a wheelchair-like object stands beside him. | Re-render from `stills/stills-ed96d9b7-c2of4/f01s010-16--c1.png` |
| B-03 | RF-0824 | medium | The change of face stays at both cuts: scene 9 shot 1 has a short grey beard and shot 3 a goatee. His sad, closed-mouth look also works against "fine, brother, fine tobacco", where j's man smiles with a pipe. | Do not use it. Leave the row to matched pictures |
| B-04 | F1-W2, RF-0824, F3-R | medium | One still would serve 00:07, 08:24, 09:13 (j's own) and 09:39. In F3-R it returns about 20 s after shot 1 ends. | Drop RF-0824; accept the other uses or find another picture |
| B-05 | F5-S10 to K1 | medium | Flat drawing, bright orange room and no bindi, then K1's darker room, rounder face and wide eyes. The makers measured the same pair of stills at 23 of 255 and called it a change of look. | Judge on the cut |
| B-06 | F6-S15 | medium | Yellow button shirt with a Western collar, paler skin and a rounder moustache than S3 and S8. It is his third dress in the scene (row F6-N1). | Owner accepts it, or a picture edit |
| B-07 | F6-S3, F6-S8 | medium | Each returns soon in another clip: S3's still again after 7.6 s (S5a), S6's still again after 5.0 s (S8). | Timeline owner judges the rhythm |
| B-08 | F3-R | low | Softest of the set (3.1x). His mouth is closed and his look is mournful for a practical remark about heat and food. | Accept, or keep the hold |
| B-09 | F1-W1, F1-W4 | low | Modern-looking items for 1895: wires and switch-like plates (W1), a wall lamp, cables and a meter-like box (W4). W1's lamp both hangs from a chain and stands on a foot. The production's own check had flagged the W1 still for electric cable. | Paint out on the stills |
| B-10 | F6-S8 | low | The single drop on the forehead is still there (about x 835, y 62 at frame 12). The decisions log calls this retouch clean; it is not. | Paint out, re-render S8 and S6 together |
| B-11 | F1-W2 | low | The direction describes a "faint smile"; the face is sad. Soft at 2.5x. | Accept; correct the description |
| B-12 | NB-s028-13, F6-S15 | low | Slivers enter late: bright lattice at the left edge (NB, frame 50) and a teal vase at the right edge (S15, frame 146). | Stop each move slightly earlier |

## What this means for the register

- **F1:** no welcome clip shows a second elder. The title collage (00:24.7-00:28.8) lies inside the row's span and was not supplied, so the row stays OPEN and the collage is UNTESTED.
- **F5 and F5-F:** S10 does not touch the smiling-elder cut; that depends on K1 and K2a, not judged here. F5-F stays UNTESTED because the animated take was not available.
- **F6:** with S4, S5a canon, S5b and S6 canon, these three meet the earlier review's condition on the old man's face. The embrace is still not shown (F6-G), and his dress still changes.
- **F3-R:** a truthful substitute exists; using it reverses a recorded hold, so that choice is the timeline owner's.
- **N-BANDS:** the source stills do have black bands and these clips crop them out. Whether bars ever showed needs cut j.
- Every row still needs the repaired cut reviewed with sound and in real time.
