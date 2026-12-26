# Thakurda repair clips, batch h6 (23 December 2026)

Status: PROPOSED. Made for `j4-h5-context-review-20261223.md`. The maker does not accept them; no independent retest has happened. No generator, GPU or paid call was used; everything was painted by hand on existing pictures.

The five clips were compared with the J4-h5 draft on single frames and by measurement. They were not laid in it, and no sound was heard.

| Clip | sha256 | Bytes | Frames (slot) | Film time and frames | Replaces | Condition | Maker's claim |
|---|---|---|---|---|---|---|---|
| `THK-F4-S9-canon-v3` | `998a87433bf98d7ff7df8b8a91bc0920b441eed9a81c0c0c7b7d00992dd777f3` | 4001939 | 156 (132) | 19:52.833-19:58.333, 28628-28759 | THK-F4-S9-canon-v2 | J4H-7, J4H-10 | PARTIAL |
| `THK-F4-S10-ganesh-v4` | `edef131f512b19cbd7d771dca680c1dfe0e9efce60887d12b903b9c3086a7a40` | 3951244 | 207 (183) | 19:58.333-20:05.958, 28760-28942 | THK-F4-S10-ganesh-v3 | J4H-10 | PARTIAL |
| `THK-F4-S12a-pant-v4` | `49e930b84646bcc4589a44d4ab5b7ccf2ba1a4e39b9c0d59334d310ad2a52e08` | 3303790 | 174 (138) | 20:05.958-20:11.708, 28943-29080 | THK-F4-S12a-pant-v3 | J4H-7, J4H-9 | PARTIAL (face), MET (breath) |
| `THK-F4-S13-bow-v3` | `4bc1ecf7fa86b635be06bee0bef5b7683a1180e6f47af3b2ec64b957707b0bf4` | 2356712 | 118 (69) | 20:14.458-20:17.333, 29147-29215 | THK-F4-S13-bow-v2 | J4H-7, J4H-8 | PARTIAL |
| `THK-F4-S14-guest-v4` | `44cf0b86ce6aab636b01c5f7fff28c2f6c42447c2921bba869c1395a73b0b2b6` | 3456490 | 148 (124) | 20:17.333-20:22.500, 29216-29339 | THK-F4-S14-guest-v3 | J4H-10, T-04 | PARTIAL |

1920x1080, 24 fps, silent. In the private store (index `production/audiovisual/thakurda/media/repair-assets-20261223h6/.media.json`); all 5 clips removed locally, pulled back and equal by sha256.

## One face: what differs from the frozen sheet

| Point | Frozen sheet (formal, c2) | S9 before | S12a before | S13 before | After h6 |
|---|---|---|---|---|---|
| Beard | none, bare chin | none | none (a loose white triangle on the cheek was removed in h2) | none | same in all three |
| Moustache | white, medium, strands, thin turned-up points | thick smooth bar, fat curled ends | long wedge, sharp points past the face, no strands | as the sheet | one shape in all three |
| Brows | thick, white, short, arched | thick, slanting up in worry | same as S9 | arched, stray strokes | S13 cleaned; the slant in S9 and S12a is expression and stays |
| Skin (RGB) | 175,112,85 by candle light | 175,108,64 | 167,94,51 | 171,84,40, redder | 175,108,63 / 175,107,63 / 176,104,59 |
| Eyes | almond, brown | almond, black iris | round balls, dot pupils | almond, brown | almond and brown in all three |
| Nose | broad, round tip | long, straight, from the front | very long and bulbous | broad, round | S12a shortened by a fifth; still longest |
| Headwear | large white pagri with a top knot | white, wrapped, no knot | flatter, tilted back, no knot | thick cream bands, no knot | not changed |
| Age | about 70, lined, full cheeks | older, deep folds, thin | older, thin, long neck | younger, smooth, wide face | not changed |
| Collar | standing band | standing band | folded shirt collar | open neck | S12a now a band |

**Not reconciled.** Head shape, face width, the build of the turban and the apparent age still differ between the three drawings. They cannot be brought together without a new picture of S12a (first) or S9. That is the owner's decision.

Outlines are FACE in face.py. Pixels changed outside them by the face functions: 0 in S9, S12a and S13 (measured on the 2x still, before motion). The collar of S12a, the garment of S13 and the room of S9 are separate edits.

## Slot arithmetic

- Rule: first film frame of a shot = round(seconds of all shots before it x 24) + 692. It gives the right frame at 13 of the 14 planned hard cuts visible in the two J4 drafts. The exception is scene 23 shot 14 (planned about 33158, cut seen at 33161); its cause was not established.
- S14 (original) starts at **29242**. The 29241 of batches h to h5 was wrong by one.
- **Last slot frame of S14: 29339.** The next shot starts at 29340 (shot 15 starts at 28647.504, rounded, plus 692).
- Limit: the draft ends at 29276, so 29339/29340 is calculated, not seen; the timeline owner reports the same boundary.
- Lay: S13-v2 or v3: clip frames 12-80 on 29147-29215. S14-v3 or v4: clip frames 12-135 on 29216-29339. S14-v3 needs no re-render for this: clip frames 128-146 decode clean, no step or edge.

## Brightness across the joins (mean luma of 255)

| Join | J4-h5 out, in, step | h6 out, in, step |
|---|---|---|
| before S9 | 72.6, 184.5, +111.9 | 72.6, 158.6, +86.0 |
| S9-S10 | 187.2, 114.7, -72.5 | 162.0, 131.7, -30.3 |
| S10-S12a | 119.7, 158.1, +38.3 | 136.6, 158.4, +21.8 |
| S12a-S12b | 158.7, 170.5, +11.8 | 159.1, 170.5, +11.4 |
| S12b-S13 | 121.6, 120.0, -1.7 | 121.6, 124.4, +2.7 |
| S13-S14 | 119.1, 75.9, -43.2 | 121.8, 95.2, -26.7 |

S13 to S14 in the J4-h5 column uses S14-guest-v3, which the draft did not lay.

## THK-F4-S9-canon-v3

- Source: `stills/adopt-f01s020-stills-7293920326/f01s020-9--c1.png` (`19d6deb914b5710b`)
- Face: brown irises in place of black; the heavy bar of a moustache redrawn thinner, with strands and turned-up points.
- Light: the room behind him is darkened by luma only; he is not. Slot mean 160.6.
- Life in frame: As v2: slow push, breath, two blinks.
- Trim and lay: Trim 12 and 12, hard cuts.
- Remaining defects: The step into this shot from the dark one before it is still large (+86.0). He stares: the lids were not lowered, because he is pleading here.

## THK-F4-S10-ganesh-v4

- Source: `stills/retouch/f01s020-10--c1-1.png` (`22acfe15b1a74c85`)
- Light only: lifted by luma, hue kept. Slot mean 134.1.
- Life in frame: As v3.
- Trim and lay: Trim 12 and 12, hard cuts.
- Remaining defects: Still darker than both neighbours (-30.3 in, +21.8 out). Kurta and door glow are brighter than in v3; nothing was redrawn.

## THK-F4-S12a-pant-v4

- Source: `clip-sources/f01s020-12.png` (`0e26b4c919909c68`)
- Face: nose drawn in by a fifth; round white eyes with dot pupils put under lids as almond eyes with brown irises; the long pointed moustache repainted shorter, with turned-up points; skin tone moved to that of S9; black stub under the ear removed.
- Costume, outside the face mask: the folded shirt collar redrawn as the standing band collar of the sheet.
- The wall uncovered by the shorter moustache is cleaned by a smooth fit.
- The panting now builds from his first frame and is full by 28967; the blinks moved with it. Mean frame-to-frame change over 28943-29012: 1.18 (v3: 0.42).
- Life in frame: Panting, tremble, four blinks, slow push.
- Trim and lay: Trim 12 head and 24 tail, hard cuts.
- Remaining defects: The nose is still longer than in the sheet, and the head and neck thinner. The turban is flatter than in the sheet and has no knot on top. The faster breath was measured, not judged against the voice.

## THK-F4-S13-bow-v3

- Source: `stills/adopt-f01s020-stills-4e44e5212e/f01s020-13--c1.png` (`e2f46558a83374ca`)
- Face: skin tone moved to that of S9; stray strokes on the brows removed. Eyes, nose and moustache as they were: nearest to the sheet.
- Garment: tan to white, the gold edge light kept.
- Dip doubled: the face travels 71 px at the lowest point (v2: 36 px).
- Life in frame: Two dips with lids lowered, slow push.
- Trim and lay: Lay clip frames 12-80 on 29147-29215, then S14 at 29216. The framing is not changed, so a caption still lies on the chin (J4H-5).
- Remaining defects: It is still a dip of head and shoulders, not a bow from the waist, and shows no salaam. The step into S13 is +2.7 (v2: -1.7): no better, no worse to the eye. The open neck shows no band collar. The wall is still cracked stone.

## THK-F4-S14-guest-v4

- Source: `stills/stills-ed96d9b7-c3of4/f01s020-14--c1.png` (`2f8ef8c0f99c0e01`)
- Light: lifted above the level of the coat and cooled in the coloured parts; the coat stays black. Slot mean 96.1 (v3: about 74).
- The speckled far eye is redrawn with a brown iris; the smudge under the ear is now a clean edge of hair; an orange strip under the far eye is skin.
- One frame longer: slot 124.
- Life in frame: As v3.
- Trim and lay: Lay clip frames 12-135 on 29216-29339.
- Remaining defects: Still darker than S13 (-26.7); a man in black fills half of the picture. The room is still lit warm. The step into shot 15 at 29340 was not measured: no picture of it is in the draft.

Full decode results: `repair-assets-20261223h6/checks.json`.
