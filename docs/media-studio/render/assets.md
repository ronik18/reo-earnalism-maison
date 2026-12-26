# Assets and licence ledger (render lane)

## 0. Round 6 dataset record (current, 2026-12-17). Sections 1 to 16 below are history.

Status: licence position recorded. Clearance: recorded, decided in the rights ledger (P0-12). Nothing in this file is a
rights clearance for any region; the owner's rights ledger decides it for IN, US, GB, SG, PH and TH.

Scope of what is claimed: United States copyright position only. NASA's media usage policy speaks of United States
copyright; it is not a statement about any other country's law. No NASA logo, insignia or identifier is used anywhere in the
render path. Credit is a plain source line. There is no endorsement by NASA and no endorsement is implied; there is no claim of
endorsement in any caption. A frame produced here is "rendered by Earnalism from NASA data"; it is never NASA imagery, and no
render, derived map or still may be described as such.

Round 5 and earlier used Wikimedia Commons copies and an estimated cloud map. Those are history only (sections 1 to 16) and no
shot file refers to them any more. Round 6 takes imagery only from NASA hosts.

### 0.1 Policy and listing pages (read first-hand)

| Page | Fetched | Result | sha256 |
|---|---|---|---|
| https://www.nasa.gov/nasa-brand-center/images-and-media/ (media usage policy) | 2026-12-17 11:38 UTC | HTTP 200, 319,095 bytes | `f510ebbdaf6789a39e8684c2124a131c6448ff5e8e0c0c06f4e1c5a9221fa922` |
| https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-map/ (day maps) | 2026-12-17, 11:35 to 11:38 UTC (principal) | HTTP 200, 384,448 bytes, "Page Last Updated Dec 17, 2025" | `617966b786807e02edb789edbed509c242735eeb82a9b59d686e6d48f653276c` |
| https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/ (collection and clouds) | 2026-12-17, 11:35 to 11:38 UTC (principal) | HTTP 200, 332,194 bytes, "Last Updated Dec 18, 2025" | `9ed25f911ae4ced9864893cc297ed40da101262255e78a5605f9f5623e217df1` |

Usage conditions, quoted exactly from the media usage policy page:

- "NASA content – images, audio, video, and media files used in the rendition of 3-dimensional models, such as texture maps and polygon data in any format – generally are not subject to copyright in the United States."
- "NASA content used in a factual manner that does not imply endorsement may be used without needing explicit permission. NASA should be acknowledged as the source of the material."
- "If the NASA material is to be used for commercial purposes, including advertisements, it must not explicitly or implicitly convey NASA's endorsement of commercial goods or services."
- "The NASA Insignia, Logotype, identifiers, and imagery are not in the public domain. The use of the Insignia, Logotype and NASA identifiers is protected by law"
- "NASA occasionally uses copyright-protected material of third parties with permission on its website. Those images will be marked identified as copyright protected with the name of the copyright holder."

What the collection page says about the files: "These images are freely available to educators, scientists, museums, and the
public." and "The cloud image is a composite of two days of imagery collected in visible light wavelengths and a third day of
thermal infra-red imagery over the poles." Neither the base-map page nor the collection page marks the three files as third-party
copyright material. Credit line as the collection page gives it: "NASA Goddard Space Flight Center Image by Reto Stöckli (land
surface, shallow water, clouds). Enhancements by Robert Simmon (ocean color, compositing, 3D globes, animation). Data and
technical support: MODIS Land Group ; MODIS Science Data Support Team ; MODIS Atmosphere Group ; MODIS Ocean Group Additional
data: USGS EROS Data Center (topography); USGS Terrestrial Remote Sensing Flagstaff Field Center (Antarctica); Defense
Meteorological Satellite Program (city lights)." The base-map page showed no separate credit block, so the credit line is taken
from the collection page and applies to the family. Third-party named in that line: USGS (topography, Antarctica) and DMSP (city
lights), as data providers; the page does not mark them as copyright-protected.

Projection of all three files: plate carree (equirectangular), 2:1, longitude -180 to 180 left to right, latitude 90 to -90 top
to bottom, north up. Confirmed by landmarks, not only assumed: `check_registration.py` and `tests/test_registration.py`
test known points (coast, desert, city light) in each map and fail on a half-map shift or a vertical flip.

### 0.2 The three NASA textures in the render path

Common to each row: host assets.science.nasa.gov; Page that lists it is given in the row; fetched 2026-12-17 (UTC times
given); credit line as in 0.1; usage conditions as quoted in 0.1; clearance: recorded, decided in the rights ledger (P0-12).
Pinned in `fetch_earth_map.py` (size, pixel size and sha256 are checked; exit status 1 on any mismatch; a mismatching file is
not kept). Reproduce with `python fetch_earth_map.py <data dir>`.

**world.200401.3x5400x2700.jpg** (Blue Marble Next Generation, January 2004, 5400 x 2700)

| Item | Value |
|---|---|
| URL | https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-base/january/world.200401.3x5400x2700.jpg |
| Page that lists it | https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-map/ |
| Fetched | fetched 2026-12-17, 11:35 to 11:38 UTC (by the principal; Last-Modified Tue, 16 Dec 2025 02:07:50 GMT) |
| HTTP | HTTP 200 |
| Bytes | 1,884,678 |
| Pixel size | 5400 x 2700, RGB JPEG |
| sha256 | `99f5faad74efe985fbf1714c8be7296ca9999759a1215b65f99b7f1df278dde5` |
| Use | day colour map for working copies and registration checks; the renders use the 8192 copy below |

**world.200401.3x21600x10800.jpg** (Blue Marble Next Generation, January 2004, 21600 x 10800)

| Item | Value |
|---|---|
| URL | https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-base/january/world.200401.3x21600x10800.jpg |
| Page that lists it | https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-map/ |
| Fetched | fetched 2026-12-17, 11:39:35 to 11:39:37 UTC (Last-Modified Tue, 16 Dec 2025 02:07:53 GMT) |
| HTTP | HTTP 200 |
| Bytes | 23,716,627 |
| Pixel size | 21600 x 10800, RGB JPEG |
| sha256 | `c2f2c80a352518cfea23d462dad6f6e778375ddd74bbec5786bcfc85cc49c61d` |
| Use | read directly for the two close views (R04, PL-11 and R06); the source of the 8192 working copy |

**world.200406.3x21600x10800.jpg** (Blue Marble Next Generation, June 2004, 21600 x 10800) - ROUND 7

| Item | Value |
|---|---|
| URL | https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-base/june/world.200406.3x21600x10800.jpg |
| Page that lists it | https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-map/ |
| Fetched | fetched 2026-12-17, 15:17:48 to 15:17:49 UTC (Last-Modified Tue, 16 Dec 2025 13:13:07 GMT) |
| HTTP | HTTP 200 (HTTP/2, content-type image/jpeg) |
| Bytes | 21,793,655 |
| Pixel size | 21600 x 10800, RGB JPEG |
| sha256 | `282608580a290723655bfbe917e69ea2f93f4da068dfa96ff4a152b1c6ec36be` |
| Use | the day map of PL-6 only (the pole-on plate, lit pole in June, the plan's Sun at subsolar 23.44 N); its 8192 working copy `day_8192_june.png` (0.3 below) |

Same host, page, credit line and usage conditions as the January files above. Projection and orientation as 0.1 (plate carree, north up, longitude -180 to 180 left to right).
It is not a sea-ice map and carries no Arctic sea ice (the Arctic Ocean is the same flat dark navy as in January, snow only on land and Greenland); no sea-ice layer is in the render path.

**cloud_combined_2048.tif** (Blue Marble cloud composite, 2048 x 1024)

| Item | Value |
|---|---|
| URL | https://assets.science.nasa.gov/content/dam/science/esd/eo/content-feature/bluemarble/images/cloud_combined_2048.tif |
| Page that lists it | https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/ |
| Fetched | fetched 2026-12-17, 11:35 to 11:38 UTC (by the principal) |
| HTTP | HTTP 200 |
| Bytes | 2,687,040 |
| Pixel size | 2048 x 1024, RGB TIFF (LZW, 72 dpi), grey (R = G = B) |
| sha256 | `cf8624a20779435f70d32372f0ab0c43f2c781e527c1f902c6b3c894d2e0455c` |
| Use | the cloud layer: grey value to cover through a documented curve, no invented detail |

Not obtained: **cloud_combined_8192.tif**, https://eoimages.gsfc.nasa.gov/images/imagerecords/57000/57747/cloud_combined_8192.tif
(eoimages.gsfc.nasa.gov). Attempts: 11:35 UTC and 11:36 UTC by the principal, and 11:39:41 UTC and 11:40:24 UTC by this lane, 30 s
apart; each ended with "curl: (35) Recv failure: Connection reset by peer" and zero bytes. The owner saw "service unavailable"
at the same address. Not worked around and no other source used; the 2048 file is used. The copies on assets.science.nasa.gov
answer 404.

### 0.3 What was derived, and how

| Derived file (in DATA_DIR, not in the repository) | From | Command | Bytes | sha256 |
|---|---|---|---|---|
| `day_8192.png` (8192 x 4096, lossless PNG) ROUND 7, wrap-aware and seam-repaired | the 21600 January file | `python -I derive_day_8k.py world.200401.3x21600x10800.jpg day_8192.png` (Pillow Lanczos on a source padded with wrapped columns, after `repair_seam`, below) | 21,710,282 | `1f5b208b99184812bda367d7211f9196bacad60c905cf1b6cd87d9657d89f87d` |
| `day_8192_june.png` (8192 x 4096, lossless PNG) ROUND 7 | the 21600 June file, same command | `python -I derive_day_8k.py world.200406.3x21600x10800.jpg day_8192_june.png` | 20,767,603 | `c470bdb6c37a017586e9df7333f2f009993058f388774194c62b473b536862fd` |
| (round 6 `day_8192.png`, superseded: 21,708,914 bytes, `1df335cd1c3eb07856bb34d09ed18eaf276e0d3cb2f0a8cd7a28d579fa2cbf11`, plain Lanczos, seam not repaired) | | | | |
| `water_mask.png` (heuristic) | `day_8192.png` | `python derive_water_mask.py day_8192.png water_mask.png`; water fraction 0.649 (real: about 0.71), so it misses shallow seas; it only steers specular glint | 1,642,496 | `8e7cfac923225fdcc42c785e6dd043243cf12bc10b4ec7a3a722e9d66b146e38` |

**The 180 degree meridian seam (round 7, review N11).** Both NASA day files, as fetched, are not continuous across their own left/right edge: the last and first
column differ by a mean 4.7 levels (0.2 between neighbours) and, in the top rows, a bright grey triangle of streaks (row 0 bright from column 14960 to the edge,
narrowing to the last 4 columns by row 100, ending at row 382) lies over the dark Arctic Ocean; rows 0 to 119 (latitude 86.7 N and up) also carry stray bright
pixels. `derive_day_8k.py` `repair_seam` replaces the bright pixels of that region (and of rows 0 to 119) by the same row's median in columns 13000 to 13999
and cross-fades 40 source columns on each side so both edges meet at their mean; nothing is drawn or invented, the downscale is wrap-aware. After it the edge
columns differ by 0.25 (neighbours 0.2 to 0.3) and no pixel above luminance 40 remains in the top 145 rows of the 8192 copy. The 21600 files themselves are
used unchanged (no view now reads them: round 7 reframes R04, R06 and PL-11 so the 8192 copies serve every still).

The cloud map is not resampled or edited. In `earth_spec.cloud_alpha_from_grey` its grey value g becomes cover:
x = g^gamma, r = clamp((x - lo) / (hi - lo), 0, 1), alpha = r times opacity (or 1 - exp(-density r)); the round 6 shots use gamma
1.0, lo 0.03, hi 0.85, opacity 1.0, and add no detail (`detail_strength` 0). The map is sampled bilinearly. The shell sits at
1.0015 R. The estimated cloud maps of rounds 1 to 5 are not in the render path.

Facts about the data that the film must not hide: the ocean in the Blue Marble base map is a flat very dark navy, so the sea
is darker than in rounds 1 to 5; the cloud composite includes a thermal infrared part over the poles, so Antarctica and the Arctic
read as cloud; the 2048 px cloud map is about 20 km per pixel and looks soft in close views.

### 0.4 Night lights and other maps keep their own rows

| Item | Status |
|---|---|
| `night_lights.jpg` (683,992 bytes, sha256 `b4fdd3f53133ca2352d7fb7902ec97e292fa5f61226e22387adfa32bf77b16bb`) | NOT fetched from a NASA host. It is the Commons copy (`File:The earth at night.jpg`, 3840 px thumbnail) of NASA Earth Observatory's Black Marble 2012; the record is in section 10 below. It is therefore outside the round 6 NASA-host rule, kept because the plan needs night lights, and flagged for the rights ledger. A NASA-host copy has not been fetched. |
| `night_soft.png` (sha256 `9285f0bbd7be184751078ce69e50c9691ec1f92584ad871ef6321c501875c16e`) | derived from `night_lights.jpg` by `derive_night_soft.py`; same status as its source. |
| Stars | procedural, from `earth_spec` (no catalogue, no image). |


### 0.5 Sea ice for PL-6 (round 8 part 2, review N4 and P7)

**land_ocean_ice_2048.tif** (The Blue Marble, 2002, land, ocean and sea ice, 2048 x 1024)

| Item | Value |
|---|---|
| URL | https://assets.science.nasa.gov/content/dam/science/esd/eo/content-feature/bluemarble/images/land_ocean_ice_2048.tif |
| Page that lists it | https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/ |
| Fetched | 2026-12-17 19:33:16 UTC by this session's clock (the server's Date header read 17:46:41 GMT with a cache age of 6395 s; the two clocks disagree and both are recorded); Last-Modified Thu, 14 Dec 2023 03:01:57 GMT |
| HTTP | HTTP/2 200, content-type image/tiff |
| Bytes | 2,714,554 |
| Pixel size | 2048 x 1024, RGB TIFF (LZW) |
| Projection | equirectangular (plate carree), 180 W at the left edge, north up; checked against the coastlines of the January 2004 map |
| sha256 | `417bd479fac68003b8cf7e0b8fabc8d51137f14ff7aa76b460fa0ac813eafa88` |
| Use | the northern sea-ice cover of PL-6 only, composited onto the June 2004 working copy by `derive_sea_ice.py` |
| Credit and conditions | as in 0.1 (NASA imagery, credit NASA; no endorsement implied); clearance decided in the rights ledger (P0-12) |

Pinned in `derive_sea_ice.py` (bytes, sha256 and pixel size are checked; exit 1 on a mismatch) and in `tests/test_round8b.py`.

Mask rule, on the ice file's own pixels: ICE where the darkest channel is at least 200 and the channels differ by at most
40 (bright and near-neutral; the file's ocean is dark navy and its land green or tan), and the pixel centre is at or
poleward of 50 degrees north. The 0/1 mask is resampled bilinearly (longitude wraps) to 8192 x 4096 and multiplied by the
water mask (section 11), so land, Greenland and the June map's land snow are untouched; the ice colour is the ice file's
own colour resampled the same way. On the 2048 map 172,093 pixels pass the rule; at 8192, 2,310,604 pixels have cover above
0.5; the pole rows have cover 0.980.

Derived file: `day_8192_june_ice.png`, 20,893,209 bytes, sha256
`a3d25be59e0b599d0ec4136257ac88f5889348b76c3fb6dfb0cfe50aad3c506f` (scratch data folder, not in the repository).

What it shows: a composite of the 2002 file's sea ice on a 2004 base, at the ice file's 2048 px (about 20 km per pixel at the
equator). It shows that composite's ice extent; it is not a measured June extent and must not be captioned as one.

### 0.6 Round 8e records (17 December 2026; text only, measured by the render lane)

**Sea ice for PL-13 (review S5, S6), opt-in for that shot.** The same file and rule as 0.5, composited onto the JANUARY 2004
working copy instead of the June one: `python -I derive_sea_ice.py ice2002/land_ocean_ice_2048.tif day_8192.png water_mask.png
day_8192_ice.png` (172,093 ice pixels on the 2048 map; 2,310,604 pixels with cover above 0.5 at 8192; pole rows 0.980). Derived
file `day_8192_ice.png`, 21,847,942 bytes, sha256 `e8b8441a66b1d41dbbbbaee214304042ff1d13ba9ff4b40589e1949b2faecf26` (scratch
data folder, not in the repository); registered as `day_8k_ice` in `earth_spec.DATA_FILES`. The lane still has no January sea-ice
field: this shows the 2002 composite's extent on a January base, not January's measured extent. Proposed plate credit (exact
string): "Sea ice: NASA Blue Marble (2002) land, ocean and sea-ice composite, laid over NASA Blue Marble Next Generation
(January 2004). The ice shows that 2002 composite, not the measured January sea-ice extent. Imagery NASA Goddard Space Flight
Center; no NASA endorsement implied." Side effect to keep in mind: the cover is multiplied by the water mask, which marks January
land snow as water (below), so north of 50 N the composite's white can also replace snow-covered land texels; both are white.

**Water mask: the pinned file and today's derivation (verified in round 8e, not taken on trust).**
- The pinned `water_mask.png` (png sha256 `8e7cfac923225fdcc42c785e6dd043243cf12bc10b4ec7a3a722e9d66b146e38`, 1,642,496 bytes,
  decoded 8192 x 4096 mode L sha256 `14f0fc7f93fb1fdd6536b1d93e269cc82638d178bdb24f8b53caaeed86526313`) carries the file time
  2026-12-17 11:42:01Z in the scratch data folder; `day_8192.png` (sha256 `1f5b208b…` as in 0.3) carries 15:25:03Z. So the pinned
  mask was derived before the day map was regenerated, from the day map as it then was (the file times are the evidence; the
  earlier day map's bytes are not kept).
- `derive_water_mask.py` on today's pinned `day_8192.png` gives a mask whose decoded sha256 is
  `c8dad674499c904b097a0473563c637e5cbed72bf67f9449c5923227f526040e` (png sha256 `a2074b22…` with this Pillow); it differs from
  the pinned mask in 5,866 of 33,554,432 pixels.
- `pins/water_mask-pinned.patch.json` (5,866 index/value pairs, base `c8dad674…`, target `14f0fc7f…`) applied to today's
  derivation gives the pinned decoded bytes exactly (sha256 `14f0fc7f…` recomputed).
- The mask marks snow as water (round 8d finding, my numbers on the pinned mask, texels at or above 0.5): western Siberia
  (55 to 65 N, 60 to 90 E) 60.9 per cent, mean day-map colour of those texels (163, 174, 182); central Siberia (55 to 70 N, 90 to
  120 E) 45.9 per cent, (172, 181, 190); Canada (50 to 65 N, 120 to 80 W) 39.8 per cent, (121, 131, 139). Open ocean for
  comparison: North Pacific (30 to 50 N, 160 to 140 W) 100.0 per cent at (2, 5, 20); southern Indian Ocean (30 to 50 S, 60 to
  90 E) 99.6 per cent at (2, 5, 20). The colour rule (blue above red, blue not below green) passes January snow, which is
  bright and slightly blue.
- PROPOSAL (no change made): views not yet passed take a second mask, a new file under a new registry name, with the same rule
  plus a brightness cap (water only where the day map's largest channel is at most 100). Measured on today's day map: the cap
  removes 98.9 per cent of the water-marked texels in western Siberia and 99.6 per cent in central Siberia (65.8 per cent in the
  Canada box), and leaves the water share between 40 S and 40 N at 69.68 per cent against 69.69; the whole-map water share
  falls from 64.88 to 61.83 per cent. The pinned `water_mask.png` and its registry name stay as they are, so R01, R05 and R06
  (and every other delivered file) keep their bytes; a view moves to the new mask only in its own shot file, with a re-render.

**Night lights from NASA's own bytes.** NASA's 13500 x 6750 Black Marble 2012 file was fetched from NASA's host and hashed by
both agents (the fetch is the other agent's record; this lane had no network): `dnb_land_ocean_ice.2012.13500x6750.jpg`,
7,813,537 bytes, sha256 `43b8c6cb6fdab028cb24478e431022df2e01fc62b39e5a01be004d4130cc01f2`; I re-hashed the copy in the session scratch (`codex-e1/night/`)
and got the same sha256, and its sha1 `56e946df013b79d2abed501f06d9533b4f75667e` equals Commons' record of the original of
`File:The earth at night.jpg` (section 10). So the lane's `night_lights.jpg` (the Commons 3840 px thumbnail) is a downscale of
the same picture. Measured: a Pillow Lanczos downscale of NASA's bytes to 3840 x 1920 differs from the Commons thumbnail by a mean
of 1.34 levels per channel (99th percentile 22, maximum 160; 30.8 per cent of pixels differ at all; mean RGB (6.69, 11.12, 43.89)
against (6.95, 11.24, 43.94)), so the two are not interchangeable byte for byte.
Derivation that views still to render need (PROPOSAL, not done): (1) pin NASA's file (bytes, sha256, size) in the fetch script;
(2) a lossless, wrap-aware Lanczos working copy (as `derive_day_8k.py` does for the day map), 3840 x 1920 to keep the present
scale or 8192 x 4096 to match the day map; (3) `derive_night_soft.py` run on that copy; (4) both under NEW registry names, chosen in
the shot file of a view that is re-rendered. The existing `night` and `night_soft` names keep pointing at the present files, so no
passing file (R01, R05, R06) and no delivered plate changes; the credit becomes NASA Earth Observatory's own record instead of the
Commons copy.

### 0.7 Round 8f record: the second (brightness-capped) water mask (17 December 2026; measured by the render lane)

The 0.6 proposal, made under a NEW name; the pinned `water_mask.png` (decoded `14f0fc7f…`) and its registry name are untouched, so no
delivered file changes.
- Derivation: `python -I derive_water_mask.py day_8192.png water_mask_capped.png --max-channel 100` (the same colour rule, plus: water only
  where the day map's largest channel is at most 100), run on the pinned `day_8192.png` (sha256 `1f5b208b99184812bda367d7211f9196bacad60c905cf1b6cd87d9657d89f87d`).
  Without `--max-channel` the script's output is today's derivation as in 0.6 (decoded `c8dad674…`, re-checked in this round).
- Output: `water_mask_capped.png` (scratch data folder, not in the repository), 759,100 bytes, png sha256
  `120ae3bf71f3f13d72635b808c2522852c4a8c9dabb9e38b7bceccfa12e483e0`, decoded 8192 x 4096 mode L sha256
  `7a7b54cde8f060a9687c56ed68815fe87fbaf1528c5a3b71c6b5c36b6f2a7f15`; registry `water_mask_capped` in `earth_spec.DATA_FILES`, chosen per
  shot by `maps.water_mask` (the scene now loads the mask the spec names for the water lift, the glint and the night-light suppression).
- Measured (texels at or above 128): western Siberia (55 to 65 N, 60 to 90 E) 60.9 -> 0.2 per cent water; central Siberia (55 to 70 N,
  90 to 120 E) 45.9 -> 0.0; Canada (50 to 65 N, 120 to 80 W) 39.8 -> 13.5; North Pacific 100.0 -> 100.0; whole map 64.88 -> 61.79. Over
  the 2002 composite's Arctic ice texels (north of 70 N) the capped mask is still water in 99.7 per cent: the January base shows open
  dark sea there, so this mask does not keep the water lift off PL-13's ice.
- Use: none. The PL-10 proof with this mask (README "Earth scene, round 8f") did not hold the Siberia box, so no shot names it.

---

# History: rounds 1 to 5 (superseded by section 0)

Status: licence recorded, clearance pending. Nothing here is a rights clearance. Clearance for
publication is the owner's decision. All times are UTC from `date -u` on the render box on 2026-12-16.

## 1. Files used

| Item | Value |
|---|---|
| Role | Earth colour map (land, shallow water, ocean colour, ice, topographic shading) |
| Commons title | `File:Land shallow topo 2048.jpg` |
| Commons page | https://commons.wikimedia.org/wiki/File:Land_shallow_topo_2048.jpg (from API field `descriptionurl`; the page itself was not opened) |
| Original URL (API `url`) | https://upload.wikimedia.org/wikipedia/commons/9/91/Land_shallow_topo_2048.jpg |
| Original size (API) | 21600 x 10800 px, 57,631,470 bytes, image/jpeg |
| Commons sha1 (of the original) | `fea08a183c2edf2e832b7f34ece58e5efc54e654` |
| Exact URL fetched | https://upload.wikimedia.org/wikipedia/commons/thumb/9/91/Land_shallow_topo_2048.jpg/3840px-Land_shallow_topo_2048.jpg (Commons' own 3840 px thumbnail, not the original) |
| Fetched file | 3840 x 1920 px, 1,105,175 bytes, HTTP 200, fetched 2026-12-16 14:46:15 UTC |
| My sha256 of the fetched bytes | `2259add157c46894faab34646ec1a4cb3c3bd3ca9de4753300a58899ef2fbdf6` (pinned in `fetch_earth_map.py`) |
| Commons API record fetched | 2026-12-16 14:46:02 UTC, `prop=imageinfo&iiprop=url|size|sha1|mime|extmetadata` |
| `LicenseShortName` | `Public domain` |
| `UsageTerms` | `Public domain` |
| `Permission` | none (field empty) |
| `Copyrighted` / `AttributionRequired` | `False` / `false` |
| `Artist` | `Reto Stöckli/NASA GSFC (land surface, shallow water, clouds); Robert Simmon (ocean color, compositing, 3D globes, animation); MODIS Land Group; MODIS Science Data Support Team; MODIS Atmosphere Group; MODIS Ocean Group; USGS EROS Data Center (topography); USGS Terrestrial Remote Sensing Flagstaff Field Center (Antarctica); Defense Meteorological Satellite Program (city lights).` |
| `Credit` (HTML stripped) | `https://visibleearth.nasa.gov/view.php?id=57752 (image link)`; the link target is `https://eoimages.gsfc.nasa.gov/images/imagerecords/57000/57752/land_shallow_topo_21600.tif` |
| Stated NASA source | NASA Visible Earth record 57752 (page not opened: host not allowed here) |

The Commons description says the land and coastal ocean are based on surface observations from June to
September 2001 (MODIS, Terra), with topographic shading from GTOPO 30. City lights are mentioned in the
description; I did not check whether this particular colour file contains them.

Width is 3840 px, below the 4096 to 8192 px that was wanted. Commons serves only its standard thumbnail
widths without a throttle; the 57 MB original was not requested.

## 2. Clouds: not obtained on 2026-12-16 (superseded in part by section 9 on 2026-12-17)

No separate cloud map was found. Guessed titles for the "Cloud combined" map and a night-lights map did
not exist on Commons (many `missing` replies); the Commons search endpoint answered "too busy" once and
HTTP 429 three times. The only candidate found was `File:Land ocean ice cloud hires.jpg` (8192 x 4096,
10,240,470 bytes, Commons sha1 `2c9fc0c990c5951f2897c10789ad77822f2364eb`, `LicenseShortName` "Public
domain", no Artist or Credit in the record). It has clouds baked into the colour image, so it is not a
usable cloud shell without a derivation step. Its download returned HTTP 429 at 14:46:25 UTC and again
after a 60 s wait at 14:47:32 UTC, so I stopped, as instructed. Nothing from it is used.

Also seen, not used: `File:Land ocean ice 2048.jpg` (2048 x 1024) is tagged `CC BY-SA 3.0` on Commons
with `Credit` http://visibleearth.nasa.gov/view.php?id=57730 (uploaded by a Commons user). The same kind of
NASA imagery carries a different licence tag on a different Commons copy. This is one more reason the owner
should look at the NASA record itself before clearing anything. It was not downloaded.

Result: the cloud shell in the film is procedural noise (`earth_spin.py` without `--clouds`). `--clouds` is
implemented and was exercised only with a synthetic test image, not with real data.

## 3. NASA's own usage guidance

- URL: https://www.nasa.gov/nasa-brand-center/images-and-media/ (HTTP 200, no redirect)
- Fetched: 2026-12-16 14:46:25 UTC
- sha256 of the HTML: `eb6378d594835d1bb30f128382b08c04cf6bfc9153f6470c3e3085b6e34fbaec` (317,613 bytes)

Quoted exactly from the page text:

> The NASA Insignia, Logotype, identifiers, and imagery are not in the public domain. The use of the Insignia, Logotype and NASA identifiers is protected by law, and imagery is made available for use consistent with Media Usage Guidelines.

> NASA content – images, audio, video, and media files used in the rendition of 3-dimensional models, such as texture maps and polygon data in any format – generally are not subject to copyright in the United States. You may use this material for educational or informational purposes, including photo collections, textbooks, public exhibits, computer graphical simulations and Internet Web pages.

> NASA content used in a factual manner that does not imply endorsement may be used without needing explicit permission. NASA should be acknowledged as the source of the material.

> NASA occasionally uses copyright-protected material of third parties with permission on its website. Those images will be marked identified as copyright protected with the name of the copyright holder. NASA's use does not convey any rights to others to use the same material. Those wishing to use copyright protected material of third parties must contact the copyright holder directly.

Commercial use, quoted:

> If the NASA material is to be used for commercial purposes, including advertisements, it must not explicitly or implicitly convey NASA's endorsement of commercial goods or services.

> For use of NASA images clearances may be necessary for images that include any NASA logos or NASA employees to be used as cover art or in promotional content. Otherwise, NASA imagery can be generally used editorially within published works that are not promotional in nature.

The same page has a section on "Super Intelligence (SI) Applications" (generative AI). It says, among
other things, "NASA does not permit our Insignia (i.e., NASA Meatball, Worm logotype, or Seal) to appear
with SI generated imagery". This film's Earth is a deterministic Blender render, not generated imagery, but
the owner should read that section before deciding on the film's credits and on any AI-labelled use.

Note the word "generally": the guidance does not say "public domain" or "no restrictions". It says NASA
content is generally not subject to copyright in the United States. Rights outside the United States are
not addressed by what I read.

## 4. Attribution line the film should carry

Suggested end-card or description text:

> Earth imagery: NASA Earth Observatory / Visible Earth "Blue Marble" (Reto Stöckli, Robert Simmon; MODIS; USGS), via Wikimedia Commons. Rendered by Earnalism.

Rules from the NASA text above: acknowledge NASA as the source; do not imply NASA endorses the film, the
channel or any product; do not show the NASA insignia, meatball, worm or seal.

## 5. Not verified

- The NASA Visible Earth item page (record 57752) was not opened. Its host (visibleearth.nasa.gov) is not
  allowed in this environment and I did not probe it. The Commons record is a secondary record of NASA's
  terms, written by a Commons contributor, not NASA.
- I did not open the Commons file page or its edit history; only the API record was read.
- The Commons `sha1` is for the 21600 px original. I did not download the original, so the fetched
  thumbnail's bytes are not matched to any Commons-published hash; only my own sha256 is pinned.
- Whether the thumbnail is a faithful downscale of the original was not checked.
- No legal review. Rights outside the United States were not assessed.
- Whether the film counts as "educational or informational" or "commercial" use under NASA's text is a
  call for the owner (a monetised YouTube film may be viewed as commercial).
- Stars, atmosphere rim and procedural clouds are generated in `earth_spin.py`; no third-party asset.
- Fonts, Blender (GPL) and Manim (MIT) are tools only; their licence texts were not audited.

## 6. Network record

Requests to commons.wikimedia.org and upload.wikimedia.org: 13 (5 returned data, 7 returned HTTP 429,
1 was a "search too busy" reply). One request to www.nasa.gov. Generic User-Agent
`render-lane-fetch/1.0 (automated; low volume)` throughout. Two search requests were sent seconds apart
before the first 429 was understood; later retries waited at least 60 s. NASA image hosts and
naturalearthdata.com were not contacted.

## 7. Principal's own checks (16 Dec 2026, 15:19 to 15:21 UTC)

Run by the principal after the worker's report, on this machine.

- `fetch_earth_map.py` run over the network into an empty name: one HTTP 429, a 60 s wait, then HTTP 200; 1,105,175 bytes,
  sha256 `2259add157c46894faab34646ec1a4cb3c3bd3ca9de4753300a58899ef2fbdf6`, equal to the pin. Exit 0.
- Projection and orientation, sampled from the downloaded pixels at ten known places (longitude -180 at the left edge,
  0 at the centre, north at the top): Gulf of Guinea 0 E 0 N, mid Pacific 150 W 0 N and Indian Ocean 80 E 30 S are ocean
  blue; Congo basin 22 E 0 N and Amazon 62 W 4 S are forest green; Sahara 10 E 23 N and central Australia 134 E 25 S are
  desert colours; Greenland 40 W 72 N is white; Tibet 88 E 33 N is brown; 0 E 85 S is Antarctic grey-white. All ten are
  where an equirectangular map centred on Greenwich puts them. The file is not mirrored and not shifted.
- Commons page revision, read from the Commons API with one request: `lastrevid` 909934140, revision time
  2024-08-15T21:30:27Z. The supervisor's independent reader reports the same revision, the same original size
  (21600 x 10800) and the same credit, and that the Commons page carries the NASA United States public-domain notice.
- Four frames (1, 49, 97, 144) rendered again with the committed script and the pinned map, Cycles on the CPU at
  1280 x 720: each differs from the worker's frame by at most 0.006 of 255 (mean absolute difference per channel).
- Looked at the contact sheet: north is up, South America is left of Africa, the surface moves west to east, and the
  ground has stopped by frame 100 while the cloud shell still differs between frames 100 and 144.

What these checks do not show:

- A United States public-domain notice is not a worldwide clearance. Publication clearance is a separate gate and has
  not been given by anyone.
- `File:Land ocean ice cloud hires.jpg` (8192 x 4096) is a still picture with cloud already in it. It is not a
  cloud-only layer and is not moving cloud. It is not used, and nothing here describes it as a cloud map.
- The cloud shell in the test shot is procedural noise. It is an illustration and it looks like one: soft white
  patches, not real weather. It is below film quality. For the film, the shot is rendered without the shell, or with
  real cloud data under terms that have been read; that choice belongs to the film's own acceptance (package G2).
- The 3840 px file is a Commons-made reduction of the 21600 px original. It is enough for a 720p or 1080p globe that
  fills part of the frame, not for a close pass over the surface.


---

# Added 2026-12-17 (Earth scene, `earth_scene.py`). Licence recorded, clearance pending.

All times UTC from `date -u` on the render box. Nothing below is a rights clearance; clearance is the owner's decision.
Generic User-Agent `render-lane-fetch/1.0 (automated; low volume)`. No TLS or proxy setting was changed.

## 8. Dataset summary

| Role | File in DATA_DIR | Source (Commons title) | Bytes | sha256 |
|---|---|---|---|---|
| Day colour map | `land_shallow_topo_3840.jpg` | `File:Land shallow topo 2048.jpg` (section 1) | 1,105,175 | `2259add157c46894faab34646ec1a4cb3c3bd3ca9de4753300a58899ef2fbdf6` |
| Cloud composite (input only) | `raw/cloud_composite_3840.jpg` | `File:Land ocean ice cloud hires.jpg` | 2,818,328 | `4dd4d32a751f4efb4f65e1a7d619fc872e65869c6bedf5d5b22479fe7a4b7944` |
| Night lights | `night_lights.jpg` | `File:The earth at night.jpg` | 683,992 | `b4fdd3f53133ca2352d7fb7902ec97e292fa5f61226e22387adfa32bf77b16bb` |
| Cloud cover (derived) | `clouds_map.png` | derived from the two maps above by `derive_cloud_map.py` | 3,396,868 | `1b577b30699c5485c99c9882a91b275978c041e19d32f8bb25fd0c2a3ceade59` (round 2, floor 0.12; round 1 was 3,573,718 bytes, `ebd1270b81d11ba83ac4aa70b5d2d380a8b9f942bc17e25ef118b559588dafcd`) |
| Cloud cover, cleaned (derived, round 5) | `clouds_map_r5.png` | `clouds_map.png` above cleaned by `clean_cloud_map.py` (section 16) | 1,551,887 | `e85757d5ef2ff48fc90b553cec5dbf9ebc393e78c4546726023ff167910ec45c` |
| Water mask (derived) | `water_mask.png` | derived from the day map by `derive_water_mask.py` | 179,299 | `0effdef30924cbe8836375b6dee5d2e401564c7cd4aa6f04c5aa0220d7aab85f` |

The three downloaded files are pinned in `fetch_earth_data.py` (it checks size and sha256, exits non-zero on mismatch).
The two derived files depend on the Pillow 13.0.0 / numpy 2.5.5 versions in the render venv; their hashes are recorded
here, not pinned in code. All three downloads are Commons' own 3840 px thumbnails, the largest standard thumbnail width.

## 9. Cloud cover: real pixels, derived, with an honest limit

- Source: `File:Land ocean ice cloud hires.jpg`, 8192 x 4096, 10,240,470 bytes, Commons sha1 `2c9fc0c990c5951f2897c10789ad77822f2364eb`,
  API `LicenseShortName` and `UsageTerms` "Public domain", `Copyrighted` False, `AttributionRequired` false, `Artist`, `Credit`,
  `Permission` and description empty (API record read 2026-12-17 04:35 UTC). Thumbnail 3840 px fetched 2026-12-17 04:44:23 UTC, HTTP 200.
  The image is the NASA Blue Marble land, ocean, ice and cloud composite (a single still, not a time series). The record carries no
  NASA credit text; the attribution in section 4 covers the Blue Marble family. This weak provenance is a reason for the owner to
  look at the NASA record before clearing.
- What the film needs is a cloud-only layer. NASA's Blue Marble page lists "Clouds - multiple resolutions available on Visible Earth"
  (page https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/ , HTTP 200,
  fetched 2026-12-17 04:56 UTC, sha256 of the HTML `c99b16b73235f254f9d2adda91c13bb150061a8796bae4a453ec70528ae42ad7`, 332,190 bytes).
  The image files themselves are on NASA hosts (`visibleearth.nasa.gov`, `eoimages.gsfc.nasa.gov`, `assets.science.nasa.gov`) which
  this environment's proxy refuses (HTTP 403). Not worked around. I did not find a cloud-only copy on Commons in the searches that
  were not rate limited (the Commons API answered "too many requests" for most of the session).
- Therefore `clouds_map.png` is an ESTIMATE of cloud cover obtained from the composite and the cloud-free day map: for each pixel
  `a = (C - S) / (W - S)` in linear light, with C the cloudy pixel, S the clear surface, W = 0.96, using the channel where S is
  darkest, floor 0.12 (round 2; round 1 used 0.06), no cloud where the clear surface is already bright (ice) and a fade to zero between 60 and 72 degrees of
  latitude (method and weaknesses are in the docstring of `derive_cloud_map.py`). Mean alpha 0.211 (round 2; 0.224 in round 1). It is not NASA's own cloud layer.
  Visible faults: edges of cloud over desert and coast are noisy, thin cirrus is under-estimated, and there are no clouds poleward of
  about 70 degrees. The pattern (swirls, fronts, tropical clusters) is real weather from the composite's date, not invented.
- Resolution: 3840 px wide. Close views look soft (section 12).

## 10. Night lights

- `File:The earth at night.jpg`, 13500 x 6750, 7,813,537 bytes, Commons sha1 `56e946df013b79d2abed501f06d9533b4f75667e`,
  `LicenseShortName` "Public domain", `Copyrighted` False, `AttributionRequired` false, `Artist` "NASA Earth Observatory",
  `Credit` link https://earthobservatory.nasa.gov/NaturalHazards/view.php?id=79765 , description: composite from Suomi NPP data
  (VIIRS day-night band) over nine days in April 2012 and thirteen in October 2012; `DateTimeOriginal` 2012-11-27. API record read
  2026-12-17 04:35 UTC. Thumbnail 3840 px fetched 04:42 UTC, HTTP 200. This is the NASA "Black Marble 2012" colour map; it has a
  dark-blue background and blue-tinted land, so the scene keeps only pixels above a luminance floor and tints them warm
  (`night_lights.floor`, `ceiling`, `gamma`): the tint is a choice, not data.
- NASA's maps page (https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/, HTTP 200, 04:56 UTC, sha256
  `6e7d6bf9a4c957e8b068531eca377509715718745eff8134d727d52a0d308ab6`) lists a 2016 Black Marble at 3km (13500 x 6750); its files
  are on refused hosts. Commons has `File:BlackMarble20161km.jpg` (43200 x 21600, 279 MB, "Public domain"); it was not requested
  (size, and Commons does not serve a 3840 px thumbnail of a file that large without throttling).
- The reference R05/R06 pack names NASA/NOAA night-light data; this is the same family but not the same file.

## 11. Water mask and an 8k day map

- Water mask: derived from the day map by a colour rule (`derive_water_mask.py`). Water fraction 0.666 (real: about 0.71).
  Shallow turquoise coasts and some lakes are missed, so glint is weaker there. No coastline dataset was used or checked.
- 8k day map: NOT obtained. The 21600 x 10800 original (`Land_shallow_topo_2048.jpg`, 57.6 MB) is served only through the same
  throttled path that answered HTTP 429 on every attempt (see section 13); Commons thumbnails above 3840 px are not available.
  `maps.day = "day_8k"` therefore refuses to run (fail closed). All six stills use the 3840 px map.

## 12. Resolution limits that follow

3840 px over 360 degrees is 0.094 degrees per pixel, about 10.4 km at the equator. A 1920 x 1080 view that fills the frame with
about 1000 km of surface puts one source pixel across about 2 to 3 output pixels (R04 and R06 views): visibly soft, no sharper
than the 3840 px source allows. Full-disc views (R01, R05) are near 1:1.

## 13. Network record, 2026-12-17

Commons API: many requests answered HTTP 429 "too many requests" or "search too busy" throughout 04:28 to 05:00 UTC; the ones that
returned data are the title lookups above. Originals on upload.wikimedia.org (night 7.8 MB, day 57 MB, cloud 10 MB) answered 429 on
every attempt, a background retry with 100 s gaps was still failing when this was written; 3840 px thumbnails returned 200 after
at most one 429. NASA hosts `assets.science.nasa.gov` and `svs.gsfc.nasa.gov` returned HTTP 403 from the proxy (one request each);
`science.nasa.gov` returned 200 for the two pages above. No host was probed beyond that. Attribution line (section 4) is unchanged
and should now also credit NASA Earth Observatory for the night lights ("Earth at night", Suomi NPP VIIRS).

## 14. Round 2 data attempts, 2026-12-17

One polite single attempt per original, no retry loop, no other host tried:

| Time (UTC) | File | Request | Result |
|---|---|---|---|
| 05:35:57 | day map original (21600 px, 57.6 MB) | upload.wikimedia.org | HTTP 429 |
| 05:37:27 | night map original (13500 px, 7.8 MB) | upload.wikimedia.org | HTTP 429 |
| 05:38:58 | cloud composite original (8192 px) | upload.wikimedia.org | HTTP 429 |

NASA image hosts remained refused by the proxy (HTTP 403, round 1); not retried and not worked around. Outcome: no 8k day map and no cloud-only
layer. The derived cloud layer is kept but rebuilt with a higher floor (0.12): the round-1 floor let desert speckle through as thin cloud
alpha, which produced the teal mottled patch at the R06 terminator. The scene adds fine detail noise on top of the derived alpha
(`clouds.detail_scale`, `detail_strength`); that detail is invented texture, not data, and is recorded as art-directed in the README.
Water mask unchanged (`water_mask.png`, sha256 `0effdef3...` as in the table in section 8).

## 15. Round 3 data record, 2026-12-17

- Wikimedia originals, one request each, 95 s apart, descriptive User-Agent without personal details: day map original (21600 px) at 07:37:09Z answered HTTP 429;
  cloud composite original (8192 px) at 07:38:44Z answered HTTP 429. Stopped there; no other source, host or machine was used, and the NASA image hosts (HTTP 403 in
  round 1) were not retried. Outcome unchanged: no 8k day map, no cloud-only layer; the derived cloud layer (table in section 8, sha256 `1b577b30...`) is kept.
- New derived file `night_soft.png` (3840 x 1920, 8-bit grey, 474,753 bytes, sha256 `9285f0bbd7be184751078ce69e50c9691ec1f92584ad871ef6321c501875c16e`), made by
  `derive_night_soft.py` from `night_lights.jpg`: linear-light luminance, floor 0.02, ceiling 0.6, plus a 2 px and a 6 px Gaussian glow. Presentation, not data beyond the
  placement of the lights; it adds no light further than about 20 km from a lit pixel. Licence follows the night map (section 10): public domain, NASA Earth Observatory.

## 16. Round 5 data record, 2026-12-17

- No network request was made this round (instruction: the data hosts are refused or rate-limited). No new source data.
- New derived file `clouds_map_r5.png` (3840 x 1920, 8-bit grey, 1,551,887 bytes, sha256
  `e85757d5ef2ff48fc90b553cec5dbf9ebc393e78c4546726023ff167910ec45c`), made by `clean_cloud_map.py` from `clouds_map.png`
  (sha256 `1b577b30...`, kept unchanged; specs that name `maps.clouds` "clouds" still use it): an extra floor of 0.10, a grey-scale
  morphological opening with a disc of radius 2.5 texels (removes bright specks narrower than about 5 texels, 50 km: the false-cloud
  "confetti"), then a Gaussian blur of sigma 1.2 texels (edges fall off over 2 to 3 texels). Made with Pillow 13.0.0 and numpy 2.5.3
  (the test venv). Mean cover 0.2107 -> 0.1410; texels above 0.5: 20.1 -> 12.9 per cent. Cost, stated: real small cumulus fields and
  thin frontal lines narrower than about 50 km are removed together with the false ones (the 3840 px estimate cannot tell them apart),
  and every cloud edge is softer than the data. Nothing is invented: every value is a filtered value of the derived estimate.
  Licence follows the two NASA inputs (section 9).
- Spectral tables used by `atmosphere_pass.py` are not data files: the CIE 1931 colour matching functions come from the Wyman, Sloan and
  Shirley 2013 analytic fit and the ozone cross-sections from Bruneton's 2017 reference implementation, both typed from memory and
  tested against known anchors (README, round 5). The Sun's spectrum is a black body at 5772 K (IAU 2015 Resolution B3).
