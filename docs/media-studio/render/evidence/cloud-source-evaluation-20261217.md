# Cloud source for the close Earth views (R04, R03): evaluation, verification, two cheap proofs

Date: 2026-12-17, 20:35 to 21:00 UTC (container clock, `date -u`). Scratch only (session scratch folder, subfolder
`cloudsrc/`): scripts in `cloudsrc/scripts/`, downloads in `cloudsrc/dl/`, renders in `cloudsrc/out/`, derived maps and
comparison sheets in `cloudsrc/work/`. No render-lane file was edited (the lane's `earth_scene.py` and
`earth_spec.py` were imported read-only by `scripts/run_scene.py`, which only swaps the cloud file name). No paid call.
Private reference images R03 and R04 stayed in the scratch reference pack and are named by id only.

## 1. Candidates

| # | Name | Source | Bytes | Pixels | sha256 | Status |
|---|---|---|---|---|---|---|
| A | `cloud_combined_8192.tif` (NASA cloud map, about 5 km/px) | eoimages.gsfc.nasa.gov (Visible Earth 57747) | - | 8192 x 4096 (per record) | - | NOT OBTAINED: connection failed again 20:36:56 UTC (curl code 000); 404 at the same path and at four other 4096/8192 names on assets.science.nasa.gov (20:36:56 to 20:37:03) |
| B | `File:Land ocean ice cloud hires.jpg` original (composite with clouds) | upload.wikimedia.org | 10,240,470 (API) | 8192 x 4096 (API) | Commons sha1 `2c9fc0c990c5951f2897c10789ad77822f2364eb` (API; bytes not held) | NOT OBTAINED: HTTP 429 at 20:36:44 and 20:47:07 UTC (`retry-after: 600`, second try after the wait); host stopped after two 429s |
| C | Commons' own 3840 px thumbnail of B, already pinned by the lane (`fetch_earth_data.py`, assets.md section 8) | upload.wikimedia.org, fetched 2026-12-17 04:44 UTC by the lane | 2,818,328 | 3840 x 1920, RGB JPEG, no ICC | `4dd4d32a751f4efb4f65e1a7d619fc872e65869c6bedf5d5b22479fe7a4b7944` | VERIFIED as NASA's product (section 2); used for the proofs as a scale test only |
| D | `land_ocean_ice_cloud_2048.tif` (NASA composite with clouds) | assets.science.nasa.gov `.../content-feature/bluemarble/images/`, HTTP/2 200, 20:36:47 UTC, Last-Modified Thu, 14 Dec 2023 03:01:58 GMT | 3,987,426 | 2048 x 1024, RGB TIFF LZW | `147d36c3392888b8de391222c961511e2109e68f082835668c00157d85a822dc` | NASA's own bytes; the yardstick for C |
| E | cloud-free composite at 8192 (`File:Land ocean ice 8192.png` / `.jpg`) | Commons API | - | - | - | API answered `missing` for both titles (20:36); other title queries got 429 (four in all on commons.wikimedia.org, 20:35 to 20:36), host stopped |
| F | Other NASA cloud imagery (GIBS, SVS, NEO, Visible Earth, Earth Observatory, images-assets, Worldview) | - | - | - | - | refused by this environment's proxy (HTTP 403 connect_rejected, 20:37:29 UTC); recorded and left |
| - | Synthetic or generated cloud detail | - | - | - | - | not a candidate: row R-ref-R04 asks for real "global cloud patterns", and no contract row allows invented detail |

## 2. Verification of C (and of D as the yardstick)

That C is NASA's product: C reduced to 2048 x 1024 and compared with D (`verify8k.py`): Lanczos correlation 0.9954, PSNR
30.1 dB, mean difference per channel (0.05, -0.06, -0.86); box filter correlation 0.9897, PSNR 26.6 dB. Best alignment at zero
shift (MAE 6.9 at (0,0) against 14.5 at one pixel either way). Differences sit in the mid latitudes (rows 128 to 896 mean
|d| 10 to 12; poles 1 to 3.5) and in cloud texture blocks, which is what a 3840 -> 2048 non-integer resample of a JPEG thumbnail
does; no region shows different weather or a different mosaic. Diff map: `work/diff_commons8192_vs_nasa2048_x8.png`.

Projection (`proj.py`): land/sea agreement with the lane's BMNG January day map on clear sky within 60 degrees of the equator
(447,172 pixels at 2048): C 0.9095 at zero shift, best 0.9232 at one row down; D 0.9348 at zero, best 0.944 at one row; a
half-map shift gives 0.44, a vertical flip 0.47, a mirror 0.42. So: equirectangular 2:1, longitude -180 to 180 left to right,
north up, registered to the day map within one 2048 pixel (about 20 km). The one-row best is shared by NASA's own file D, so it
is a property of the 2002 product against the 2004 base, not of the copy.

Commons record of B, read from the Commons API at 20:35 to 20:36 UTC (JSON sha256
`99ae95dd852ebd473b0a6e1d589d2f42310f3e804a45070081a0c211bd7d4835`); the file page itself was not opened (host stopped):
`LicenseShortName` "Public domain"; `UsageTerms` "Public domain"; `Copyrighted` "False"; `AttributionRequired` "false";
categories include "PD NASA", "Files with no machine-readable author", "Files with no machine-readable source", "Blue Marble
2002 images". Uploader `Hymyly~commonswiki`, 2007-01-27T01:06:46Z. No Artist, Credit, Permission or description field.
Page URL: https://commons.wikimedia.org/wiki/File:Land_ocean_ice_cloud_hires.jpg . This is a Commons contributor's tag, not
a NASA statement, and the record names no NASA source URL.

NASA's governing words (https://www.nasa.gov/nasa-brand-center/images-and-media/, HTTP 200, 20:37:43 UTC, 319,375 bytes,
sha256 `fb8b1f0f005021eb2f9d2a31707f0d0de0ed06ae8cda352c26559e3b0dbcf115`, "Page Last Updated: Oct 27, 2026"):
"texture maps and polygon data in any format – generally are not subject to copyright in the United States." and
"NASA content used in a factual manner that does not imply endorsement may be used without needing explicit permission."
The same page also says "The NASA Insignia, Logotype, identifiers, and imagery are not in the public domain." That sentence
sits beside the guideline that frees the imagery for use; how the two read together is a question for a lawyer, not for this
check. The collection page (https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/,
HTTP 200, 20:37:22 UTC, 332,225 bytes, sha256 `952bcb068de033a3c2f2b7850e1ebcb5749848e7f872ec1399f2cb68d173a06f`) still
links only 2048 px files, including D.

What this establishes: C's pixels are NASA's Blue Marble 2002 land, ocean, ice and cloud composite, resampled by Commons;
it is registered like the lane's NASA maps. What it does not establish: any clearance in IN, US, GB, SG, PH or TH. NASA's
notice speaks only of United States copyright; the Commons "Public domain" tag is a third party's statement; neither is
worldwide clearance. The owner's rule asks for NASA's own bytes where possible, and C is a third-party copy: it is evidence of
what the 8192 original contains, and is fit to steer a decision, but it is not proposed for the film.

## 3. Derivation (NASA pixels only): `scripts/derive_cloud8k.py`, run on C

Measured on NASA's own 2048 trio (`fitk.py`), the composite is C = S + (1 - S) a with a = 1 - (1 - g)^K, K = 2.45 (S NASA's
cloud-free `land_ocean_ice_2048.tif`, g NASA's `cloud_combined_2048.tif`; over dark sea the inverted g matches NASA's map
at correlation 0.949, MAE 6.9 grey levels). Function, at the composite's size:
1. S_up = S upsampled bicubically (longitude wrapped). On the channel where S_up is darkest, a = (C - S_up)/(1 - S_up),
   g_hat = 1 - (1 - a)^(1/K).
2. Weight w = 1 where min(S_up) <= 0.10, falling to 0 at 0.30 (desert, snow, ice give no detail), times a latitude fade to 0
   between 60 and 66 degrees (the polar part of NASA's map is thermal infrared), times clamp((base - 0.02)/0.10, 0, 1).
3. base = NASA's 2048 cloud map upsampled; detail = g_hat - up(down(g_hat)); out = clamp(base + w * detail, 0, 1).
No noise or synthesis: every value is a function of the three NASA products. Output `work/cloud_derived_3840.png`
(3840 x 1920, 8-bit grey, 4,661,452 bytes, sha256 `e8366657116494f64b1a80ad3851e9e5dc66234aab65fe2e4db24c40941cfe05`).

Faithfulness, reduced to 2048 against NASA's `cloud_combined_2048.tif` (corr, MAE in grey levels):
| Region (share of map) | Raw g_hat | Final layer |
|---|---|---|
| all | 0.630, 31.1 | 0.997, 3.1 |
| within 60 degrees of the equator | 0.957, 9.6 | 0.995, 3.3 |
| open sea (41 %) | MAE 8.3, bias +2.1 | MAE 3.6 |
| desert and arid land, within 40 degrees (5 %) | MAE 6.3, bias +2.1 | MAE 2.2 |
| snow and ice, bright neutral (24 %) | MAE 87.5, bias -65.7 | MAE 2.4 |
| polar, 60 degrees and over (33 %) | MAE 73.9, bias -46.9 | MAE 2.7 |
The final layer matches NASA's map at 2048 by construction (low frequencies are NASA's map); the raw column is the real test
of where the detail comes from, and shows the inversion is wrong over snow, ice and the poles (cloud over a white surface
cannot be separated), which is why w removes detail there. Clear sky stays clear: 0.0 % of pixels with base < 0.02 exceed
cover 0.10 (0.13 % before the cloud gate). Sun glint: none in the 2002 composite (a mosaic), so none in the layer. Error map
`work/cloud_derived_3840_err2048_x4.png`. Detail added: RMS 15.8 grey levels, 24.0 where w > 0.5 (43 % of the map).

## 4. Proofs (960 x 540, lane scene code read-only, `nice -n 10`, at most two processes; box shared with other workers)

R04 proof: the round 6 close oblique staging (35 mm, Arabian Sea toward South Asia, from commit aebcdcc6), round 7 surface grade,
no stars (`scripts/proof-r04.json`). Limb radius 606 px (fit rms 0.7), about 10.5 km/px at the limb; the R04 reference's limb
radius is 950 px at 1024 wide (rms 0.3), about 6.7 km/px. Matched ground scale = the proof resized by 950/606 (1505 px wide).
Measure: the reviewers' cloud-edge rise (`compare/round7/rv/edge.py`, `rises`, mask luminance > 20), run unchanged.
| Measure | Reference R04 | Round 7 value | Proof, NASA 2048 map | Proof, C-derived 3840 layer | Inside? |
|---|---|---|---|---|---|
| Edge rise median (p25, p75), frame-matched 1024 px | 7 (3, 12) | 9 (5, 17), full disc | 13 (6, 25) | 9 (4.5, 17) | no / no |
| Edge rise median, matched ground scale | 7 (3, 12) | not measured | 17 (8, 32) | 12 (6, 25) | no / no |
Note: the brief's "reference median 4 px" is R01's reference; the R04 reference by the same rule is 7 (it was printed by
`edge.py` as "R04 ref"). Wall time: 2048 proof 127 s (surface 53 s, atmosphere 38 s); 3840 proof 194 s (surface 115 s, the box
was loaded by other workers; atmosphere 39 s). Images: `out/r04_2048/`, `out/r04_3840/`, side by side `work/r04_pair.png`,
3x crop `work/r04_crop_pair.png` (the 3840 layer shows broken cloud fields and gaps; no blocks or surface texture leak seen).
Trend: source 1.875x finer gave 17 -> 12 px (exponent about 0.56). Extrapolated, not measured: an 8192 NASA source (2.13x finer
than C) would give about 8 px against the reference's 7. Only the real 8192 bytes can show it.

R03-like proof: the lane's current `ref-r03.json` (360 mm, Sun 0.1 degree above the limb) at 960 x 540, cloud map swapped only.
Measure: high-pass RMS of luminance in the air (warm R - B > 40 or blue B - R > 40 with luminance > 30), image resized to 720 wide,
minus a Gaussian blur of sigma 3; this definition reproduces the round 8 figures (lane round 8 still 1.37 against the review's
1.35; reference 14.6 against 14.4). Gradient p99 on the same mask.
| Measure | Reference R03 | Round 8 value | Proof, NASA 2048 map | Proof, C-derived 3840 layer | Inside? |
|---|---|---|---|---|---|
| High-pass RMS (sigma 3, 720 wide) | 14.6 | 1.35 (review), 1.37 (here) | 1.21 | 1.84 | no / no |
| Gradient p99 | 54.9 | 6.6 (review), 8.6 (here) | 6.3 | 8.4 | no / no |
Wall time: 276 s each, run in parallel (surface 52 to 54 s, limb pass 160 to 164 s). Images `out/r03_2048/`, `out/r03_3840/`,
`work/r03_pair.png`. A finer cloud map adds a few thin dark cloud silhouettes in the warm band and lifts the measure by half,
but it stays about one eighth of the reference; at 360 mm the shell at 1.0015 R is seen edge-on and has no height. R03's
missing structure is not a cloud-map resolution problem: it needs lit cloud tops with height in the troposphere (scene
content), or a redesign. More NASA pixels will not close Q3 and R03-2.

## 5. Redesign question (R04)
Neither proof meets the reference's cloud edges at the R04 staging, so: can any R04 staging with the 2048 map meet row
R-ref-R04 at a matched view? No. At matched ground scale the 2048 map gives 17 px against 7 (and 13 at frame scale); the round 7
full disc reaches 9 only because it is a different, far view (about 17 km/px), which is not the reference's staging. Judging
R04 on a full disc would be a different view, not the row met; that remains an owner decision (round 7 P4), not proposed here.

## 6. Proposed `assets.md` rows (text for the principal to place; nothing here is a clearance)
- `land_ocean_ice_cloud_2048.tif`: https://assets.science.nasa.gov/content/dam/science/esd/eo/content-feature/bluemarble/images/land_ocean_ice_cloud_2048.tif ;
  page: the Blue Marble collection page; fetched 2026-12-17 20:36:47 UTC, HTTP/2 200, image/tiff, Last-Modified Thu, 14 Dec 2023
  03:01:58 GMT; 3,987,426 bytes; 2048 x 1024 RGB TIFF LZW; sha256 `147d36c3392888b8de391222c961511e2109e68f082835668c00157d85a822dc`;
  plate carree, 180 W left, north up (land/sea agreement 0.935 with the January 2004 map); use: verification yardstick and the
  composite fit (K = 2.45) only; credit and conditions as section 0.1.
- `cloud_derived_3840.png` (scratch, not in the render path): derived as section 3 from the pinned Commons thumbnail
  (`4dd4d32a...`) and NASA's two 2048 files; HELD: third-party copy, scale test only.
- Network: eoimages.gsfc.nasa.gov failed 20:36:56 UTC; upload.wikimedia.org 429 at 20:36:44 and 20:47:07 UTC; commons.wikimedia.org
  four 429s 20:35 to 20:36; GIBS, SVS, NEO, Visible Earth, Earth Observatory, images-assets and Worldview refused (403) 20:37:29 UTC.

## 7. Open, and who can close it
- NASA's own `cloud_combined_8192.tif` (or the 21600 hemisphere files): bytes from eoimages.gsfc.nasa.gov when it answers, via
  the second agent's open request or the owner's machine. This is the one item that can close R04-1 with NASA bytes.
- Whether the real 8192 map reaches 7 px at the R04 staging: one 960 x 540 proof (about 2 to 3 minutes) once the bytes exist.
- Clearance for IN, US, GB, SG, PH, TH of any Blue Marble use, and how NASA's "imagery are not in the public domain" sentence
  reads beside its usage guideline: the owner's rights ledger, with a lawyer where needed.
- If the owner would accept a verified third-party copy: B's 8192 original from Commons (sha1 above) when the host stops
  throttling, verified as C was. The owner's rule says NASA sources; that is the owner's call.
- R03: lit cloud tops with height (scene content) or a scientifically faithful redesign; principal and render lane.

## 8. Recommendation
NOT YET for R04: no NASA-hosted cloud source finer than 2048 is reachable here; the 2048 map cannot meet the R04 edges at the
reference staging (17 px against 7), and the verified NASA-derived 3840 scale test improves it to 12 px, so finer NASA pixels
converge but are not yet in hand. Get NASA's 8192 bytes, run the one proof. Do NOT pursue a cloud source for R03: fix its scene.
