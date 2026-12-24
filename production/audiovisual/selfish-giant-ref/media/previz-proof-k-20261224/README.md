# proof-k, previz of f01s010-4 (sealed notes): AWAITING INDEPENDENT RETEST

Do not give this folder to a blind viewer. Give them `proof-k.mp4` alone, or stills cut from it, and nothing else.

Rough staging proof: silent, 960 x 540, 24 fps, 420 frames (17.5 s). Not finished picture; nobody has accepted it.
The maker looked at decoded still frames and enlarged crops only. Real-time picture is UNTESTED; there is no sound.

- Clip sha256: d1957e126e82140e15aa83249d76aabba44a3d61992f72fa36ab015aa97f9cf1 (private store, `.media.json`, read back).
- Scene script: `docs/media-studio/direction/selfish-giant/tools/previz-proof-k/build_shot_k.py`
  (sha256 8481483d600f11b5639f7fb52e27ab7765f54f1ae242e69f9360671a74d97890).
- Check first: `python build_shot_k.py --arms 0-419 --arms-json out.json --dir <scratch>` (exit 4 means it failed).
  Then render: `python build_shot_k.py --frames 0,1,2,... --samples 4 --threads 1 --dir <frames>` for 0 to 419, and
  libx264 preset slow, crf 12, no B-frames, yuv420p, bt709. Local CPU only; no paid call, no new picture.
- Base: proof-j (9091ae04...). Proofs i and j are unchanged beside it.
- Answers `proof-j-retest-20261224.md` (CONDITIONAL) and a second reviewer's hold on GP-54 (pull-request comment
  8021257420, as relayed to the maker; the maker did not read it).

## Findings

"FIXED (maker)" is the maker's reading of stills and of a program check, not an acceptance.

| Finding | What changed | Status |
|---|---|---|
| GP-54 (medium) left arm inside the raised leg, capped hand | left arm rebuilt for every frame: shoulder, elbow out in front of the knee, forearm back to a hand on the raised leg. Penetration check added; it passes all 420 frames and fails proof-j | FIXED (maker), awaiting independent retest |
| GP-55 five digits not countable | hand re-posed with the arm | OPEN: four fingers plain; the thumb is mostly behind the leg, and the reaching forearm still crosses the hand |
| GP-56 hand stiff, on the shin more than the knee | none aimed at it | OPEN: the hand is on the shin, below the knee |
| GP-52 feet drop past the bough, 232-236 | none | OPEN: measured, the bare legs never go more than 6 mm into the bough, so it is not a pass-through; the far foot goes down the far side |
| GP-53 lower blossom still stacked | none | OPEN, unchanged |

## The check, and what it found (`arm-check.json`, beside the script)

Surfaces of both arms and hands against the legs and boots, torso, head, bough, trunk, limb and twigs, and the
child's bare calves and feet against the bough, on every frame. Limit 5 cm (soft contact); 1.2 cm for the child.

| Deepest, metres | proof-k | proof-j, same check |
|---|---|---|
| left forearm in a leg | 0.021 | 0.204, all 420 frames |
| left upper arm in a leg | 0.045 | 0.209 |
| left hand in a leg | 0.046 (it rests there) | 0.114 |
| left arm or hand in the torso | 0 | 0.370 |
| right arm or hand in anything | 0 | 0 |
| child's calf or foot in the bough | 0.006 | 0.006 |

- **Not tested:** the first 60 cm of each upper arm against the torso it grows from, or against a leg where the torso
  covers it.
- **Not failed, only reported:** from frame 0 to 196 the raised knee itself sits up to 19 cm inside the left shoulder
  joint (a ball of 30 cm round the shoulder). This is the body pose carried from earlier proofs, not the arm's route.
- Also measured, outside the script: left arm against right arm, no overlap on any frame; left arm to child, never
  nearer than 0.42 m.

## For the retest to judge (maker-noticed)

- Frames 194 and 383, looked at by eye: a sleeve runs from the shoulder to an elbow out in front and back towards the
  hand. At 194 the elbow passes behind the child, and at both frames the left cuff is partly behind the reaching
  right forearm. A viewer may still have to work out which sleeve is which.
- Frames 0 to 185: the whole arm is plain, the hand gripping the shin low down, elbow well forward. It reads as a
  different, more open pose than proof-j's hand hanging under the beard.
- Frames 173 to 212: as the Giant straightens, the hand moves up the shin and turns from gripping at the side to
  lying across the front. Elbow moves at most 8 cm a frame.
- Frames 270 to 405: the left upper arm, elbow and forearm make a loop round the knee behind the right forearm.

## What changed against proof-j

- Script: the left arm and hand (shoulder to fingertips), and the check. Camera, timing, child, right arm, bough,
  tree and blossom are the same code.
- Picture: all 420 decoded frames compared with proof-j. Differences above 24 of 255 are in three places: the left
  arm and hand (x 314-573, y 160-451), and the rear knee, coat hem and snow below it (x 95-311, y 355-539), where
  the moved arm changes the light; no shape changed there on the crop looked at (frame 419). Outside them at most
  21 pixels in any frame (median 0). The child is fully clothed.
- The script's older numeric check (child, right hand, bough) was not run again: the code it measures is unchanged.
- Proof-i's and proof-j's other open and untested findings stand as recorded in their retests.
