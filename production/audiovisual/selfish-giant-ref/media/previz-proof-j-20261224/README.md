# proof-j, previz of f01s010-4 (sealed notes): AWAITING INDEPENDENT RETEST

Do not give this folder to a blind viewer. Give them `proof-j.mp4` alone, or stills cut from it, and nothing else.

Rough staging proof: silent, 960 x 540, 24 fps, 420 frames (17.5 s). Not finished picture; nobody has accepted it.
The maker looked at decoded still frames and enlarged crops only. Real-time picture is UNTESTED; there is no sound.

- Clip sha256: 9091ae0408e47d9c478cd065c0b7f21ad2fcbb3ed567c40cd81135006a3c8d2b (private store, `.media.json`, read back).
- Scene script: `docs/media-studio/direction/selfish-giant/tools/previz-proof-j/build_shot_j.py`
  (sha256 11a218472b3748e21a2b0d97b9693e160e2222d86af02cf97dcba8f3035aa1d3).
- Rebuild: `python build_shot_j.py --frames 0,1,2,... --samples 4 --threads 1 --dir <frames>` for 0 to 419, then
  libx264 preset slow, crf 12, no B-frames, yuv420p, bt709. Local CPU only; no paid call, no new picture.
- Base: proof-i (cfcc082a...), unchanged beside it. Answers `proof-i-retest-20261224.md` (CONDITIONAL).

## Findings

"FIXED (maker)" is the maker's reading of stills, not an acceptance.

| Finding | What changed | Status |
|---|---|---|
| V-H1 (medium) Giant's left hand never appears | left hand, four fingers and thumb, rests on the raised left knee and shin in every frame, fixed to the leg; left cuff closes on the wrist | FIXED (maker) for the hand and its contact; see the limit below |
| GP-53 bare limb and stacked blossom behind the reaching hand | three separate flowers added on the stick; lower lump opened out | FIXED (maker), a small change; most of the stick is behind the child's arm |
| GP-52 feet snap from on top of the bough to below, 232-236 | none | OPEN: the cure named by the retest moves the far leg to the near side, which changes how the child sits in every frame from 227 to 419 and risks the seating and smock fixes |

## For the retest to judge (maker-noticed)

- Five digits can be counted from frame 0 to about 188. From about 190 the Giant's own reaching forearm crosses
  the left hand, and from about 264 mostly fingertips show below it, with the left cuff above. The shot bible
  places the knee behind that forearm but also asks for five visible fingers for the whole shot.
- Frames 0 to 182: the coat hides the thumb's base, so the thumb shows as a short digit beside the four fingers.
- The fingers lie on the shin (computed from the script's shapes: 2.1 cm in to 0.4 cm off). The thumb hangs
  beside the inner side of the leg and does not touch it.
- Frames 183 to 186: the left sleeve end comes out from under the coat and beard with a ragged sliver.
- Frames 264 to 400: the left sleeve end reads as a round brown cap above the reaching forearm.
- Frames 309 to 419: the warm light on the right thigh and coat hem is slightly darker (the left arm no longer
  sits there to bounce light).

## What changed against proof-i, and nothing else

- Script difference: the Giant's left arm and hand (wrist position, elbow direction, sleeve end, cuff, hand
  shape) and the blossom on the side limb. Camera, timing, child, right arm, bough and tree are the same code.
- Picture: all 420 decoded frames compared with proof-i. Outside three boxes (left hand x 292-456, y 188-432;
  right thigh x 232-302, y 350-482; from frame 268 the side limb x 588-672, y 140-275) at most 13 pixels in any
  frame differ by more than 24 levels of 255 (median 0). Small sampling noise below that level is everywhere.
- The numeric geometry check was not run again: the code it measures is unchanged.
- Proof-i's other open and untested findings stand as recorded in the retest.
