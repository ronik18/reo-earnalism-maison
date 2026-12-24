# Master v15 shot review: five changed clips and 25 older clips (24 December 2026)

**Result: shots 8, 26, 27, 29 and 40 ACCEPT AS CLIP. Shot 8's hold is cured. 25 older unchanged clips ACCEPT AS CLIP, now named by full hash.** No High or Medium finding. These are clip verdicts, not acceptance of the film or of any reference row. **Watching in real time: UNTESTED. Sound: UNTESTED.**

Reviewer: a model, claude-sonnet-5-6. It made none of these clips. Pictures were looked at before any maker fix note; the maker's v15 fix notes were not read. Judged against contract v7, direction manifest v4 with its amendments, the narration of script v7.7 and the timing of captions v7.5, the file the build pins.

## Changed clips

| Shot | sha256 | Verdict |
|---|---|---|
| 8 | `34896fcb2d6ba64f08c1ce097b0eacf6486678bc0dcd6605336a6fae3b48f0bf` | ACCEPT AS CLIP (one Low) |
| 26 | `3f382ced9d017c49243b13ebfd901369848b07cd1abcd8a561c2492afadc01c6` | ACCEPT AS CLIP |
| 27 | `71a88bd88f00aacda1d4224d5eb54ae1bdd7896994335e5e3f58f1e4834374af` | ACCEPT AS CLIP |
| 29 | `1075d0942032f33283fde3507f50c9243c5639f975e2fe4f4f583ca88a3e83cd` | ACCEPT AS CLIP (one Low) |
| 40 | `833ddb4409ea6ac0f240163f1a392c1c508a62746d0a74c83ae54db3d09ef01a` | ACCEPT AS CLIP |

Film times: shot 8 57.67 to 67.42 s; 26 218.54 to 222.33 s; 27 222.33 to 224.04 s; 29 229.58 to 233.79 s; 40 316.00 to 321.92 s.

Checked: sha256; 1920x1080, 24 fps, ProRes 10-bit, BT.709; frame counts 234, 91, 41, 101, 142; sampled frames by eye, several at native size; every frame differenced against the clip it replaces (8 against the last accepted v7 row-08 clip, 26 and 27 against packageB rev6, 29 and 40 against v9): changes are confined to the chart (8), the credit block and night lights (26, 27, 40) and night lights (29); frame-to-frame differences for jumps and flicker; filmcheck text-under-mark on all frames (none; top right is empty sky or globe); neighbours 7, 9, 25, 28, 30, 39, 41.

- **Shot 8, the v14 hold: FIXED.** "cosine of latitude" now sits inside the plot, with a leader up to the curve. The x axis carries only "equator", "45°", "pole 0". It no longer reads as an axis title. 1,674, 1,184 at 45° and 0 at the pole arrive with their words. No text touches text.
- **Night lights (26, 27, 29, 40): plausible and correctly placed** (Nile, Levant, Gulf, India, China coast, Japan, Europe) on the same geography as before; somewhat sparser than the old map in places. No banding or blocks seen. Shot 27 flicker measure is no worse than the old clip.
- **Removed "rendered, not a photograph" (26, 27, 40): no contract v7 row needed it.** v7 requires that credit only on shot 31 (es07) and shot 59 (es14) and forbids it on 24 (and on 34). Shots 26 and 27 keep the es06 label "composite built from satellite data, not a live view", "today's lights, for place only" and, on 27, "night side lightened". Nothing is presented as a photograph. Direction manifest v4 amendment 6 had asked for the credit on every plate shot; the owner's disclosure rule of 24 December comes after it.

## Findings

| Id | Shot, time | Severity | Status | Finding |
|---|---|---|---|---|
| V9-01 | 29, about 231.8 to 232.4 s (frames 52 to 63) | Low | OPEN | During the dissolve the night view's city lights lie over the day view, including over the Sahara, where there are none. |
| V15-01 | 8, whole chart | Low | OPEN | The leader's dot is at the label end and the line stops about 10 px short of the curve. |
| V15-02 | 29, whole shot; also 8 | Info | OPEN | The voluntary "or a photograph" wording stays on 29 (and on 8 and other plate shots) while 26, 27 and 40 dropped it: uneven under the 24 December rule. Root's call. |
| V15-03 | 8, from about 65 s | Info | OPEN | The north-pole marker sits about 16 px from the top edge. |

## Older unchanged clips the film-check refused

The film-check (accept_hash) refused 27 rows of `master-v15/inputs/fix-clips.json`: the 25 below, and the v9 builds of 29 and 40, which the v15 clips replace (no new verdict given for the v9 builds). The version 10 diagram retest of 23 December had named the 25 by short prefix only. For each: sha256 equals the row; every 18th frame and the last looked at, at quarter size; all frames differenced for jumps and black frames (none black, no unexplained jump); filmcheck text-under-mark on all frames (none). Not every frame was looked at by eye, and only a few at native size (14, 22, 30, 38, 51, 35). Narration fit and contract wording were checked by eye on those frames, not row by row.

| Shot | sha256 | Frames | Verdict | Note |
|---|---|---|---|---|
| 6 | `c717c9f4ad8be7a8094ddc8bae80be270f0be14ce135694f1ec46363699d8831` | 258 | ACCEPT AS CLIP | No defect seen. |
| 9 | `59a4c53bada96b1a63202f58f01772d5dcf608d61afa484f768defc008c6a16b` | 185 | ACCEPT AS CLIP | No defect seen. |
| 10 | `eb13adaa39b4e75d32899950dc6c500431ea332d5a4a90257418042690ced3d9` | 234 | ACCEPT AS CLIP | No defect seen. |
| 11 | `3bc04cc5601659f876fb225990b01ae46fa97055760303f3cf56db8994dd3827` | 157 | ACCEPT AS CLIP | No defect seen. |
| 12 | `a6ac93e07197c1842724f01ebccc7f4b02170dc9d4f28ce79be4c9ef2876ece8` | 166 | ACCEPT AS CLIP | "per cent" and "percent" both on screen (Low, open). |
| 14 | `e7d0bf129830db73fd269dcba9c25cbfed5b952f01b2506b9278ee81678b7195` | 283 | ACCEPT AS CLIP | No defect seen. |
| 20 | `5b7769432db78af8b924d781da4ac13d8f427ffcc4f641d8703557c48199dd50` | 204 | ACCEPT AS CLIP | "schematic, not to scale" crosses the globe glow (Low, open). |
| 21 | `cf2a3ba02213d6ae32763a99101798a3e98e94b9b70f95b6317d8c461062478c` | 263 | ACCEPT AS CLIP | No defect seen. |
| 22 | `32a9ef57cb7b3c4fd40feec7156acc9a5fb03cda4e39ed0a2eba051ad30f228f` | 302 | ACCEPT AS CLIP | No defect seen. |
| 25 | `c6e6ddd88aeb380b0e5dc986807a035000331d83c1660a7c3ef6ccd091207516` | 152 | ACCEPT AS CLIP | No defect seen. |
| 30 | `d02a975b9a241071a5394d7d658e95fc29facfe42b8d4ef978d0c410fb08b963` | 381 | ACCEPT AS CLIP | No defect seen. |
| 32 | `a74e972edf43225115dc99a9953aa128ad7beb8284340704b253d1b4ca9dd0a0` | 166 | ACCEPT AS CLIP | No defect seen. |
| 33 | `140f74bb9ee0a5d42fec919796e6eac6049a396715b0bef8a3cb06c33380daf9` | 234 | ACCEPT AS CLIP | No defect seen. |
| 35 | `6f425b5f1d38b4e8b856dc7a33997be7109139a2760bc17cda1385e1394dd233` | 208 | ACCEPT AS CLIP | axis line starts just under the heading, no overlap (Info). |
| 38 | `a68586865af6f6412f8025ed93b90b67d148defa212ac68c2961f781f61fb071` | 131 | ACCEPT AS CLIP | No defect seen. |
| 39 | `7993b90b84f5552a6042e62e5f317ec39395262ae6f108c6d9435bb7120338f0` | 273 | ACCEPT AS CLIP | No defect seen. |
| 41 | `f7112fc57cc4f4f135c50927ec483bfed7ef74ac9c6477f41928fa020d397169` | 295 | ACCEPT AS CLIP | No defect seen. |
| 44 | `fbbd04c3e705255bc2765b1ce8eba1deeb63aaef6821ec7ee95b3c8b1beaa970` | 196 | ACCEPT AS CLIP | No defect seen. |
| 47 | `25f40c871730c7ac5ad0e59187f830c28d81a81081697d5494816f88f12189e2` | 156 | ACCEPT AS CLIP | No defect seen. |
| 48 | `c03f60331f92ff2566012f699fb6856d5718d9d977097eef39fffd48e1dedfe8` | 306 | ACCEPT AS CLIP | No defect seen. |
| 51 | `6a9130af3e4fb909281c8fde31d8ac40029f341b87ec598006df52f6074771ad` | 382 | ACCEPT AS CLIP | No defect seen. |
| 52 | `a745497e59c63e9daae676068156a3c7debf4715094469a969c084ffed5f8ba4` | 238 | ACCEPT AS CLIP | No defect seen. |
| 55 | `cafbd340b76192efe199974d5eab685a716bdeb7db67817c3f9e20b58e9ca37b` | 216 | ACCEPT AS CLIP | No defect seen. |
| 58 | `b628bc8d8af22b1d5dc2de65f3e617b8131079ee40566f489810d0389c934414` | 44 | ACCEPT AS CLIP | No defect seen. |
| 63 | `5b19b0f6307d8fece434190c63c9f00e0dcc1dc1cfd74f3ceea0430e70f05a38` | 238 | ACCEPT AS CLIP | No defect seen. |

None of the 25 is left unreviewed. Separately, `assembly/review-state.json` still lags the build inputs for the stored builds of shots 7, 17, 18, 19 and 54; other reviews name them, the film-check does not refuse them, and they were not re-viewed here. The film-check passes these once a fix row lists this file as its `evidence` or `sha_listed_in` (root's step; this reviewer changed no assembly input).

## Not inspected

Real-time playback and sound; the assembled master, its cuts, watermark and end sequence; 3840x2160; phone playback (only reduced frames); night lights pixel by pixel against the source file; rights and licences; reference rows R05 and R06; human caption review.
