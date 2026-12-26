# Second pass, lane c: proof stills (stage 1)

Maker's record, not a review. No clip has been rendered and nothing here is accepted.

Shots: 15, 16, 18, 19, 26, 27, 29, 36, 37, 38, 42 to 53, 57, 64 (all 24 have a finding and are changed).

- Stills: `proof2/shot-NN-fFFFF.jpg` (1920x1080). Phone copies, last frame mostly: `proof2/390/`.
- Code: `scripts/` (driver `rev2_v22c.py`; stills made by `proofs2_v22c.py`).
- `rev2_v22c.py --check` (every 4th frame: title-safe, emblem, lettering collisions): 0 breaches on all 24 shots.
  Frame counts match the current cut.
- Stage 2 output goes to `media/composite-master-v22c/`. `media/diagram-master-v22c/` holds the current cut's
  clips for 15, 16 and 48 to 52, so it must not be written to.

## For lane a (shot 17) and ruling 1

- "today's clouds, for place only" is on shot 15, bottom right.
- Shot 16 ends on: globe centre (722, 602), radius 478 px, WGS 84 flattening; latitude 8 N facing, longitude
  about 44 W facing (`lon0` 62, `spin` 106.13 deg at frame 361; 106.2 at 17's first frame); spin still easing,
  1.6 deg/s at the end; sun (0.46, 0.30, 0.84); today's cloud map at full opacity, turning with the ground;
  `look_v22c.globe` defaults, black star field.

## One look (all shots)

One globe renderer (`look_v22c.py`): muted film day map, cleared cloud map, thin rim, no clipped cap, black star
field, one sun per scene. Inputs pass `rightsintake`. Notes are 44 px or larger (M1).

Stopped-Earth pole views (42 to 48, 57) carry **no clouds**: es09 names the cloud caption for shot 36 only, and
cloud on a stopped Earth would read as a weather claim. So P16's cloud layer is used on 36 only; the ice and land
texture was raised for the others. Shot 49 starts on 48's cloudless globe and today's clouds come in (0.2 to 1.6 s).

## Lettering timing (LR-064)

Sentences build phrase by phrase, each phrase at most 6 frames before its first spoken word. Figures with their
units stay whole. Fixed captions keep their words.

## Per shot

| Shot | Findings | Change | Stills (f) | Not fixed |
|---|---|---|---|---|
| 15 | P03, P29, M1 | Cloudy film globe, slow spin; shaded dial; "depends how slowly" (was "depends on how slowly"); cloud caption | 0, 40, 140, 168 | none ("how slowly" from 5.6 s, gone 0.9 s into 16) |
| 16 | P03, P04 | Same globe; flat blue disc replaced by a shaded, textured section; same radii and labels | 0, 150, 240, 361 | none |
| 18 | P13, P29 | Textured, lit egg with sea shell; background globe lifted and moved; line builds by phrase | 0, 100, 230, 287 | none |
| 19 | P06, P26 (19 side), L5 | Textured inset globe, shaded sea; lifted background; lines start earlier | 0, 60, 140, 240, 278 | P26: shot 20 is another lane's |
| 26 | P19, H5 | Night-light globe kept readable; inset is a shaded lit sphere; shorter labels (below); provenance first | 0, 50, 90 | H5, see below |
| 27 | P19, P20, H5 | Same; darkening stops with land visible | 0, 20, 40 | H5 |
| 29 | P20, H6 | Same look; panel "Not modelled: its temperatures", whole from frame 34 (2.8 s) | 0, 50, 100 | none |
| 36 | P16, P29 | One pole framing, clouds with their caption; shaded dial | 0, 100, 158 | none |
| 37 | P05, M10, P26, M1 | 3D wedge cutaway on the MV-3 footage, same arrows, ring and labels; sentence builds by clause | 0, 100, 170, 190 | none (the sentence is held on 38) |
| 38 | P05 | Same cutaway with spin arrow, axis, columns | 0, 60, 130 | none |
| 42 | P16 | Stopped Earth, more ice texture, same framing as 43 | 0, 40, 145 | no cloud (above) |
| 43 | P15, P16 | Lunar-data Moon marker; same framing | 0, 110, 172, 210 | none ("far side" from 6.93 s) |
| 44 | P25 | Larger, brighter globe; lunar-data Moon | 0, 100, 195 | none |
| 45 | P15, P16, L7 | Lunar-data Moon; larger globe; "13.7 days" 2.4 s, its header about 3 s | 0, 120, 200, 266 | frame 0 globe fills 0.23 of the frame, then eases larger |
| 46 | P15, P16 | Eases to the large framing; shaded struck Sun marker | 0, 80, 114 | none |
| 47 | P25, P26 | Larger, brighter globe on the same field as 48 | 0, 100, 155 | none |
| 48 | P01, P26 | Matte film look, thin rim, no white cap | 0, 150, 240, 305 | none |
| 49 | P01, P27, L12 | Matte globe; small shaded satellite; "hovers over" from frame 180 | 0, 100, 200, 233 | L12: "one spot" is up 1.4 s |
| 50 | P01, P27 | Same | 0, 140, 260, 340, 361 | none |
| 51 | P01, M11 | Same globe; "of world total energy supply / at 2024 rate" | 0, 140, 300, 381 | none ("2024 rate" 1.7 s) |
| 52 | P01, L8, P26 | First sentence stays to the end (about 5.5 s whole); second below it | 0, 110, 170, 237 | none |
| 53 | P26, M12 | Film globe replaces the old clip's disc; question builds as spoken, larger | 0, 45, 90 | M12: whole for only 1.3 s (the audit's "from frame 0" would break LR-064) |
| 57 | P15 | Lunar-data Moon; pole framing | 0, 40, 81 | none |
| 64 | L11, M1 | MV-3 footage kept, same move; sentence whole from frame 95 (4.2 s); notes larger | 0, 100, 133, 195 | none |

## Words changed, for the reviewer to confirm (contract v17, note on label text)

| Shot | Was | Now |
|---|---|---|
| 15 | depends on how slowly | depends how slowly |
| 26, 27, 29 | composite built from satellite data, not a live view | satellite composite, not live |
| 26, 27 | rises in the western half of the horizon | rises in the western sky |
| 26, 27 | at some longitudes, depends on how Earth stopped | some longitudes: depends how it stopped |
| 26, 27 | about half the year (text) | removed; the narration says it and the year clock still shows the two halves |
| 29 | how hot and how cold that world would get | its temperatures |
| 51 | of the world's total energy supply at the 2024 rate | of world total energy supply at 2024 rate |

es06 quotes the first three of the 26/27 wordings in its item, so they are the ones to check hardest.
"today's lights, for place only", "today's clouds, for place only", "night side lightened", shot 37's sentence and
the "rendered from satellite data ..." credit are unchanged.

## Reading times still short (need = words / 3 + 1 s), proposed as open under section DD

- H5 (26, 27): 5.5 s for about 29 words even after shortening; the fixed captions, tag and rules alone need over 8 s.
- M12 (53): the whole question holds 1.3 s.
- Smaller: "one spot" (49).

## Contract R-D4

The proof frames sampled on the measured shots pass the `measure_rd4.py` per-frame test (fill at least 1/3, cover
under 1/2), except 45 frame 0. In the current clip no frame of 45 counts, so this is no loss. Highest cover: 37 at
0.48 (the current clip's figure too). This is a sample of stills; the full measurement needs the rendered clips.

## After the proof review (`v7-second-pass-proof-review-20261225.md`, "Lane c")

- 16: the noise tile is now cut from a periodic window (`s_core._noise`, 256 to 768) and wraps exactly; no seams. The
  same tile draws the cut in 18, 37 and 38.
- 43: "near side" is the upper row and "exaggerated" the lower, so the leaders do not cross; "far side" from 6.93 s.
- 15 (and its fading copy on 16): "depends how slowly".
- M10: shot 37's sentence stays on shot 38 to 2.00 s and is gone by 2.33 s.
- 53: the credit moved 14 px down (the title-safe check refused 20).
- New stills: 15, 16, 43. The review's timing table stands for what stays open.

## Stage 2: clips rendered (maker's build, nothing accepted; no clip watched in play)

All 24 are in `media/composite-master-v22c/` as `shot-NN-finished.mp4` with `shot-NN.manifest.json`: 1920x1080,
24 fps, frame counts equal to the current cut, decode clean, manifest sha256 and code hashes match the files.
While rendering, unchanged globe and section patches were cached per worker (`_globe_patch`, `_section_patch`);
six test frames were pixel-identical before and after. Three frames of each clip were looked at by the maker.

R-D4 sample (every 8th frame of the clips, not the full measurement): all sampled frames pass on 15-43, 53, 57 and 64.
45 falls below a third of the frame for sampled frames 0 to 64 (fill from 0.23; the current clip counts none of 45),
and 46 does at frame 0 (0.332).

## Send-backs re-rendered (reviews v7c2 and v7c3, 25 December)

| Shot | Change | New sha256 (first 8) |
|---|---|---|
| 19 | inset solid is shaded, lit rock with no coastlines, wider than tall; ring, arrows, labels, timing unchanged ; shot 18's "schematic, not to scale" line held until the full caption is up | 4cc10df8 |
| 27, 29 | the Sun now turns eastward (azimuth -50 + 180u), so night comes in from the west; first frame and shot 26 unchanged | ba93cf25, 741803cc |
| 44, 45 | `MARK_LAT` 28 to 55 (55 N 130 W, British Columbia coast; the marker is ground-fixed, so it is on that coast in every frame) | f8424a5f, 22568d11 |
| 49 | "not to scale" restored, top centre as in shot 50, from 2.0 s | 996b230e |

Current cut: its 27 is a held night view and its 29 a plain dissolve to night; neither had a westward-moving night.

The manifests of the accepted clips record the code at their render; s_case2, s_night, s_moon and s_sat have changed
since. One composed frame each of 15, 16, 18, 26, 36, 42, 43, 46-48, 50-52 and 57 matches its clip apart from codec
edge noise. The six re-rendered clips above still need review.
