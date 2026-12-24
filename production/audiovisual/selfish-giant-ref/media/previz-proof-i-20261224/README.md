# proof-i, previz of f01s010-4 (sealed notes) — AWAITING INDEPENDENT RETEST

Do not give this folder to a blind viewer. Give them `proof-i.mp4` alone, or stills cut from it, and nothing else.

Rough staging proof: silent, 960 x 540, 24 fps, 420 frames (17.5 s). Not finished picture; nobody has accepted it.
The maker looked at decoded still frames and enlarged crops only. Real-time picture is UNTESTED; there is no sound.

- Clip sha256: cfcc082ae85580549e85a7cc79187639cd3201508ddd064d4da0a7ea72f7aabc (private store, `.media.json`, read back).
- Scene script: `docs/media-studio/direction/selfish-giant/tools/previz-proof-i/build_shot_i.py`
  (sha256 dfa89ed6c00ac318b896f9a05d972424e8ccdf0e9fc1f7e0b1ba50b99a005656).
- Rebuild: `python build_shot_i.py --frames 0,1,2,... --samples 4 --dir <frames>` for 0 to 419 (Blender `bpy`
  5.3.1, numpy, scipy, pillow; CPU only), then libx264 preset slow, crf 12, no B-frames, yuv420p, bt709.
- Base: proof-h (f420a2d9...), unchanged beside it. Motion, camera and timing are as in proof-h, so the sounded
  check of proof-h still applies to event times. No paid call, no GPU, no new picture.
- Geometry check on every third frame: no new interpenetration against proof-h's figures. The far arm misses its
  target by up to 0.127 m in the transition near frame 219 (0.074 before).

## Findings from the proof-h retest and stills viewing

"FIXED (maker)" is the maker's reading of stills, not an acceptance.

| Finding | What changed | Status |
|---|---|---|
| GP-46 footprints not visible | a walked line of prints, deeper and shaded | FIXED (maker) |
| GP-09 contact shadow | stronger shade under the feet; small effect | OPEN |
| Pale blobs like bubbles (262-265) | smaller snow | FIXED (maker); in motion UNTESTED |
| GP-47 bird never folds its wing | folded wing from frame 384 | FIXED (maker) |
| V-H11 bird reads as a robin | duller, more spread breast colour | OPEN; the read is UNTESTED |
| GP-48 nearest finger apart, creases dark | less curl, lighter creases; the finger still sits lower | OPEN (reduced) |
| GP-49 child's far arm invisible (157-217) | far hand rests on the knee; reads as a small pink patch | OPEN (partly) |
| GP-50 / V-H6 how he sits unclear | shade on the smock at the bough; barely visible | OPEN |
| GP-51 / V-H9 sleeve crosses blossom; small hand lost (404-411) | blossom and bare twigs behind the arm removed | FIXED (maker) |
| Oversized flower cluster at the fork | bough flowers scaled to 0.72 | FIXED (maker) |
| GP-33, GP-34, GP-38 boxy lap, ragged and arched hem | none | OPEN |
| GP-20 fingers cannot be counted | none (camera angle) | OPEN |
| V-H1 Giant's far arm, V-H2 start hand palm up, V-H3 child on fingertips, V-H4 legs vanish under gown | none | OPEN |
| Sits down too fast; weight; push against locked ending | none | UNTESTED (needs real-time viewing) |
| GP-13, 15, 16-19, 21-26, 30, 35 | none; several concern guide files, which do not exist | UNTESTED |

## For the retest to judge (maker-noticed, new in proof-i)

- The limb behind the reaching hand now carries much less blossom: a dark stick with a tuft at its end.
- The bough he sits on has smaller blossom. Does "the tree flowered because he sat in it" still read?

## Why the cloth findings remain

The child's smock is one blended solid shaped frame by frame, not cloth. GP-33, 34 and 38 do not come out by
adjusting it (eight versions in). Removing them needs either the garment rebuilt as simulated cloth (local, free,
a new method, not attempted here) or finished pictures, which need generation. The proof-h retest advised against
another proof round before the guides.
