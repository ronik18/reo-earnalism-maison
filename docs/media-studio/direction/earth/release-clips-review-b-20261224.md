# Release clips review B: the 16 rebuilt diagram shots (24 December 2026)

**Result: all 16 diagram clips ACCEPT AS CLIP. No send-back. No High or Medium finding.** These are clip verdicts, not acceptance of the film or of any reference row. **Watching in real time: UNTESTED. Sound: UNTESTED.**

Reviewer: a model, claude-sonnet-5-6. It made none of these clips. The maker's fix notes were not read before the frames were looked at. The sidecar manifests, label records and build driver were read afterwards, to check hashes and which night-lights file was used. Judged against contract v9 and the type and title rules of look-spec v1.

Scope: the 16 rows of the `pending` list in `master-v15/inputs/picture-fixes.json` with folder `diagram-master-v15`.

## Checked

- sha256 and byte count of each file against its row.
- 1920x1080, 24 fps, H.264 yuv420p, BT.709; decoded frame count equals the row; a full decode gives no error.
- Frames by eye: six per shot beside the accepted clip it replaces, and one per second of every shot. Native size for shot 10's card and the closest text and line spacings in shots 21, 28 and 33. Night sides of the globes enlarged in several shots. Phone width (390 px) for a selection of shots.
- Every frame differenced against the replaced clip (v10; v10-r2 for shot 17; v11 for shots 28, 60 and 62). Outside shot 10's new line no 8x8 block mean differs by more than 14 of 255, which is encode and grain level. No label was added or removed in the other 15 shots.
- Emblem box (x 1760 to 1872, y 48 to 160), every frame: no pixel above 65 of 255 luma, so no text there.
- No black frame; no jump that the replaced clip does not also have, apart from shot 10's line fading in.
- Night lights: `night_3840-v15.png` reproduces exactly from the NASA-hosted 13500 x 6750 file by Lanczos reduction. Lights seen sit on land (North America, Europe, West and East Asia); none seen over ocean or on the Sahara.
- Contract: case and year tags present (R-A4; "In 2015" on shot 60); "schematic, not to scale" on shot 17 (R-B2); no agency named in any on-screen string seen (R-E5).

## Shot 10 source line

"Earth Fact Sheet: top of its listed wind range" matches source row F-04.3 ("Wind speeds: 0 to 100 m/s"). It names no agency (R-E5 holds). Cap height is about 32 px (the look-spec floor is 2.4 per cent, about 26 px), it reads at 480 x 270 and at 390 px, and it overlaps nothing.

## Findings

| Id | Shot, frames | Severity | Status | Finding |
|---|---|---|---|---|
| RB-01 | 10, 95 to 161 | Low | OPEN | The source line stands directly under "more than 4 x", nearer to it than to the wind label, so at a glance it can look like the source of the ratio. Its words ("its listed wind range") point to the wind figure. From frame 162 the ratio is gone and no doubt remains. |
| RB-02 | 12, from about 100 | Low | OPEN (carried) | "per cent" and "percent" are both on screen. |
| RB-03 | 32 and others | Info | OPEN | Some voluntary-looking notes remain, for example "a sense of scale only". None of the 16 clips removed a label. Whether the 24 December disclosure rule should drop any is root's call. |
| RB-04 | all 16 | Info | UNTESTED | The pixels cannot tell the new night lights from the old: the old copy was another reduction of the same NASA file. That the new file was used rests on the build's manifests and driver, whose recorded hashes match the files here. |

## Verdicts

| Shot | sha256 | Verdict |
|---|---|---|
| 10 | `a71dacededec8938d601d69ca736cd1dd1755bf0fe9bcdab0e8836fbd3641250` | ACCEPT AS CLIP |
| 11 | `203928fc3f722711f11784866b2f9b04b7957b523b8a105c56280b4342e22529` | ACCEPT AS CLIP |
| 12 | `835e9c0095312a84b8dd59d8c2fb5d465682af626201ec655837e904cbee19a6` | ACCEPT AS CLIP |
| 17 | `21f2ca66e76928ae9900c155a326e6410503c3992929a2f434c3273600364b24` | ACCEPT AS CLIP |
| 21 | `f09b00f44201448d6150d4911f106bbd7695df24d16c8bf9d23459bdbba93098` | ACCEPT AS CLIP |
| 22 | `9684f3e516fff0e4f18333d99ad7c646367f2749ce25ac93d6765f8e7febeeb9` | ACCEPT AS CLIP |
| 25 | `d8696c0a75a46a6e22e139ab28cb636feb650385488a94d6ddb4bf5e77c912af` | ACCEPT AS CLIP |
| 28 | `24686ffe66a3c27029c9eb5fac97a655e62486790fba8c7b094127b0999de6b0` | ACCEPT AS CLIP |
| 32 | `06d10c4187dbf38247b55f1770e3e9180c1d3d0e548ee7dd948869b5a5aa00dc` | ACCEPT AS CLIP |
| 33 | `12532e3dc8a30991f5e7870fce413074b029496f53c07bac41ff8fdae2534611` | ACCEPT AS CLIP |
| 44 | `98ccde11f115026c45bdc413bfefe6e01413e26724ec0d927a8ef81ac5aef0da` | ACCEPT AS CLIP |
| 47 | `bca01b40f65cd2b0439b4b3735be5c37fbc9fcaf9aa3e5832911fbb1fb898238` | ACCEPT AS CLIP |
| 48 | `7929c0c3a39494e10145559854e510c119fcd9a797a627793ae7f5b33da17630` | ACCEPT AS CLIP |
| 51 | `e83187b06b6a10003e51299d5a69303f3e30d69094b8d16622950ea651fdb652` | ACCEPT AS CLIP |
| 60 | `e4dc974fe5b7cd40418159f5c7284db3d8d952dcb749f3ac1247813605c7ac80` | ACCEPT AS CLIP |
| 62 | `b753f1f4f07a1eba5c4351b4d3b570d084353d52aac77c625effb7208f0ecb6f` | ACCEPT AS CLIP |

## Not inspected

Real-time playback, smoothness of motion and sound. Every frame by eye (between samples, only the frame differences). The assembled master, its cuts, watermark and end sequence. A real phone (only frames reduced to 390 px). Narration fit and timing against the voice. Contract rows that are judged on the master (among them R-D1, R-D4 and X-C7). Night lights pixel by pixel against the source map after projection. Rights and licences. Reference rows.
