# Earth V11 picture fixes (23 December 2026)

Maker's record. Nothing here is accepted. Against `fv1-full-master-review-320dc5033544.md`,
`watermark-collisions-20261223.md` and the owner's larger logo (section BG: 40 % of the width, lockup rectangle at
1080p x 1104-1872, y 48-278). Zero spend, no GPU. Clips are in `production/audiovisual/earth-stops/media/`, pushed to
the private store (`media-check` ok). Each has the frame count, size, fps, codec, pixel format and colour tags of the
clip it replaces. Frame numbers are clip frames from 0.

## Rebuilt clips

| Clip | Change | Frames | sha256 |
|---|---|---|---|
| composite-master-v11/shot-03.mov | struck Sun and "not the Sun" to the left column; plate credit to the lower left | 221 | 64a46cf1672606a399208182402e85828e976d08dad9920379a6013b81ff15bc |
| composite-master-v11/shot-08.mov | V10-M3: upright axis "ground speed, km/h", "45°" under the 1,184 point; chart starts lower | 234 | c80d3501506a97b5a5a7a7ea22d1d0e2ddc7eab870bc06d030db9ab8e2b1b9ee |
| composite-master-v11/shot-16.mov | spheroid inset smaller, right and lower; "6,357 km" beside its upper left | 362 | c98dc6383f7ff341ce0dc8cd4e927c3ad57417b3c112658de169e45198b2b4d7 |
| composite-master-v11/shot-24.mov | schematic inset to the left under the corner tag; NASA photograph and caption not touched (R-E7) | 88 | d37cdf4ca30841225ffea15af21a9c0fa0967cd442a1e8b2c1af49ea9c258720 |
| diagram-master-v11/shot-28-finished.mp4 | V10-M5: "the Moon" rides beside its marker; it fades out while it would pass under the lockup | 133 | 5de7c3d46138efd6d0241a0ea48a2c148d1d0f507187d212df26bb6ba8e40347 |
| composite-master-v11/shot-36.mov | V10-M2: sea-ice plate PL-16 | 159 | 34b6a3139c0e87b9639a738241c99adc2bef1e46615b5b2ffc6628649999c271 |
| composite-master-v11/shot-37.mov | outer-core sentence, word for word, to the left column | 191 | 91019867d13b02d6281f649d305e9013648fe689631c519c25b2f8c290232261 |
| composite-master-v11/shot-42.mov | V10-M2: PL-15 | 146 | fbe24cfbbc5cdedfb78b3806f3489d016e87a1b426103ef3f2cf11a56c3a2977 |
| composite-master-v11/shot-43.mov | V10-M2: PL-6b; labels not moved (mark off, below) | 211 | 13b262268ec246ded3dbb6dfd24d271c6558f5cc3ac04ee6ff355c799b713ffd |
| composite-master-v11/shot-45.mov | V10-M2: PL-17 | 267 | 77d7fb28ebec608dcd3055b1134d6cf562a53906b79e60cea23a57f8040ecffb |
| composite-master-v11/shot-46.mov | V10-M2: PL-17; struck Sun icon down | 115 | 80b0202917134826ba817315c696b55fb601de48965dc8e20fa86c3e9b96fdd7 |
| composite-master-v11/shot-56-variant.mov | speed dial and year clock down | 159 | 8a08e3eb122a14e5eb8d80685db4bd57401f1d6add0dbe738bec31f9f99687de |
| composite-master-v11/shot-57-tide.mov | V10-M2: PL-6b; "direction only" 60 px left | 82 | 0c127180b1c6a601213ddc6a57cbd90eae30188973722a3217712c9bca9e5a08 |
| composite-master-v11/shot-59.mov | "time-lapse" label down, in four narrower lines | 69 | 5f37015d5325a8e8e720663156a5be1d1d9913a6c2949474476116a9f88f57da |
| diagram-master-v11/shot-60-finished.mp4 | chart title in three lines left of the lockup; note blocks lower | 306 | ac3eb9d7bb427d8a6b566a747f7899889cef6104ce07b7489e48bbf2f25c332d |
| diagram-master-v11/shot-62-finished.mp4 | "biggest influence" in two lines left of the Moon, clear of the arrows | 140 | d27a67b118b77cc7c27aff471adc47329782f157c8226fe716777d2b7724767e |

Sea ice (V10-M2): `render/derive_sea_ice_v3.py` lowers the water mask under the ice so the renderer's water gain no
longer clips it, with a wider soft edge. The source ice pixels are saturated, so there is **no surface texture** to
recover; the ice is near Greenland's brightness but smooth. The sea-ice disclosure line is unchanged. Plates:
`plates-4k-v11/`.

Drivers (accepted specs and modules not edited): `render/composite/rev_v11.py`, `rev_v11_08.py`, `shots-v11/`,
`render/vector/rev_v11_28.py`, `rev_v11_vec.py`.

## Checks

- Each changed lane check passes. Shot 56 passes on the limb check's wrapped-statement exception (b) (5 items, 8 plain
  baselines, 45 words): it needs an independent reading at 1920, 480 and 390 px and a person's real-time viewing.
- `film-check --stage clip` `watermark_clear` passes on 03, 08, 16, 24, 28, 36, 37, 42, 56, 59, 60.
- It still flags 45 (43-266), 46 (0-114), 57 (4-81) and 62 (37-139). The frames looked at show the globe, orbit
  rings or a tide arrow under the lockup, no lettering. One frame each was looked at, not every frame.
- Frames were looked at with the mark on at 1920 and reduced sizes. No independent review, no real-time viewing.

## Mark left off (the label has no place), clip frames

- Shot 43, all frames 0-210: the two-line title and "far side" would break the lane's five-text-row limit or cross the
  drawn ring.

## Open: shots not rebuilt that now fail `watermark_clear` under the 40 % lockup

Candidates from the program, clip frames; not looked at one by one, so some may be picture detail and not text. Each
needs a label move or a mark-off decision. The assembler must add each shot's start frame.

1: 69-250. 2: 0-106. 4: 0-61. 7: 124-225. 9: 2-184. 10: 163-233. 11: 12-156. 14: 180-269. 15: 152-168.
18: 238-287. 19: 17-31. 20: 144-184. 22: 43-45. 30: 12. 31: 30-73. 34: 0-142. 38: 80-130. 39: 232-249.
44: 98-195. 49: 51-233. 50: 205-361. 51: 12-381. 54: 25-357. 55: 145-215. 63: 0-237. 64: 48-127.

Shot 07 cannot be rebuilt here (its accepted clip's build is not in this checkout). Shot 34 was not to be touched.

## Shot 65 (credits card): not final

The owner now wants much smaller type in a face not yet picked. No shot 65 clip is delivered in v11.
`render/composite/rev_v11_65.py` is the working driver (it reads the card's words from the vector spec unchanged); its
sizes and face are to be changed when the pick arrives.

## Not changed

V10-M4 and M7: not done. V10-M6 (empty openings of shots 9 and 12): a timing change. V10-M8 (shot 17): no free place
for the label. Shot 06: not mine.
