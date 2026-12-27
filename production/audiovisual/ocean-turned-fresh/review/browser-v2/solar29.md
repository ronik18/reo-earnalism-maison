# Shot 25 · R02 private retest

[Shot](cuts29/25.mp4) · [receipt](cuts29/25.json) · [numerical results](sessions/v29/sun/rays.csv) · [reference, v28 and v29](sessions/v29/sun/compare.png) · [native and encoded](sessions/v29/sun/crops.png)

The R02 implementation gap identified in review28.md is addressed in this shot. This is a local engineering and visual retest. Independent film scoring remains open.

## What reaches the pixels

The normal build in sun29.py compiles sun29.cpp without test flags. In each of 102 frames, prepare fills a fresh two-dimensional table using solve, then camera samples skyLight at the actual pixel's tangent height and solar azimuth. The atmospheric term enters the RGB exponential display mapping before branding and encoding. No fitted atmospheric glow remains. The inherited orbit27.cpp provides vector operations, radius and extinction profile. Its old scatter routine is superseded here by the spherical solver with explicit azimuth, midpoint columns and an opaque Earth.

A 430 km observer sees a spherical Earth of radius 6378.137 km. With nadir angle θ the closest approach is b = (R + 430) sin θ. The registered photographic edge defines zero height. Camera motion and perspective match v28. The Sun moves from −18 to +8 km in projected tangent units. The disc uses angular radius 0.00465 radians and spherical angular separation, replacing the fitted vertical squash. The resolved beam uses exp(−τ) and vanishes behind Earth. Lens bloom and the vertical streak now respond to the integral of transmitted red across visible solar chords.

For unit normal solar irradiance the first-order sky radiance is the integral along the entire atmospheric chord of

    exp(−τ_eye − τ_sun) × (β_R P_R + 0.9 β_M P_HG) ds

Earth blocks a solar ray if its closest point ahead is inside R. The view path uses 4 km midpoint steps across ±1280 km. The solar path uses a separate cumulative table at 2 km spacing and 0.1 km in impact height. Bilinear sky samples span 0–120 km by 0.25 km and 0–0.20 rad by 0.005 rad. Ground pixels retain the photographed foreground.

Physical basis follows the local orbit27.cpp and verification27.md model. Beer–Lambert extinction includes Rayleigh molecular scattering with sea-level RGB coefficients (0.0058, 0.0135, 0.0331) per km and 8 km scale height, aerosol extinction 0.021 per km with 1.2 km scale height and 0.9 scattering albedo, and absorbing ozone (0.00065, 0.00188, 0.000085) per km weighted by a triangle from 10 to 40 km peaking at 25 km. The normalized Rayleigh phase is 3(1+μ²)/(16π). Henyey–Greenstein aerosol phase is (1−g²)/(4π(1+g²−2gμ)^(3/2)), with g=0.76 and μ the dot product of viewing and solar directions. The much greater blue extinction along low tangent rays explains the warm emerging disc and cooler upper band.

This validates full-path **single scattering** for the stated clear-air model. It uses straight rays, a central solar direction for diffuse illumination, RGB bands and idealized density profiles. Multiple scattering, refraction and measured weather are outside this model. The plate already contains atmospheric light. The photographic grade, separate sky and beam exposures, lens response and tone mapping are photographic choices. Absolute radiometry of the composite and the actual geography of a polar event cannot be inferred.

## Numerical and image checks

The independent Python implementation constructs Cartesian rays from the observer and integrates each solar ray by 16-node Gauss–Legendre quadrature split at closest approach and density knots. It uses 1 km view steps and no C++ optical or sky tables. The CSV compares the production interpolation and direct transmission against that solution for 195 rays across frames 0, 51 and 101, 13 heights from 0 to 91.15 km and five azimuths from 0 to 0.165 radians, including off-grid values.

| Maximum absolute difference | Red | Green | Blue |
|---|---:|---:|---:|
| Scattered radiance per unit irradiance | 0.0002020 | 0.00000605 | 0.00000482 |
| As fraction of respective sampled peak | 0.3034% | 0.0474% | 0.0131% |
| Direct transmission | 0.00001948 | 0.00000108 | 0.00000526 |

Worst radiance difference occurs at frame 101, 0.38 km, zero azimuth. Red was 0.017266 versus 0.017064. Refining the independent view step to 0.25 km on every seventeenth case changed radiance by at most 0.00000345. These are numerical errors within the model.

A separately compiled NO_SCATTER_TEST control disables only skyRadiance. At frame 101, scattering changes 59.49% of pixels across the full width at rows 390–649, raising RGB by 6.49, 6.22 and 9.71 codes on average. Decoded delivery differs from that control by 7.87 codes on average versus 1.43 from the actual native image. The contribution survives encoding.

For frames 0, 6, 35, 51, 54, 75, 99 and 101 in that band, native versus decoded RGB PSNR ranges from 42.10 to 44.20 dB. The 99th percentile absolute error stays at or below six codes. Across all 101 successive sunrise pairs mean absolute change ranges from 1.72 to 2.03 codes. The native crops show slight grain smoothing in delivery, with no conspicuous new blocking or banding. The comparison uses the hash-checked local R02 review sheet and frames 6, 54 and 99. The warm rim, cool layers, limb scale, alignment and dark clouds remain close to v28. The disc emerges more clearly at midpoint and remains more sharply defined than the softer, redder reference. Reference imagery is excluded from rendering.

## Integration

H.264 BT.709 yuv420p, 1920×1080, 210 frames at 24 fps, 8.75 seconds, no audio, time base 1/24000. All frame timestamps advance by 1000 ticks from zero. Greenland starts at frame 102, copied at the v28 keyframe. All 108 decoded RGB frames match v28 exactly, combined SHA-256 d6de5915925f97571abe33f3a37a222a1f96bfb861cd1493f5f8db3e1ec42231. The composition digest uses the same original cuts27 Greenland input as sun28.py.

Register sun29 as original sun29.cpp using the receipt source digest. Retain orbit27, rise28 and 13472 under existing terms. No label, logo or credit changes. Preserve “Model   /   First polar winter” for 4.25 s and “Today   /   Greenland” for 4.50 s. Keep rights28.md for ISS067-E-264803 and the acknowledgement “Image courtesy of the Earth Science and Remote Sensing Unit, NASA Johnson Space Center”. Greenland attribution remains unchanged.

Local dependencies are clang++ C++17, Python 3 with Pillow and NumPy, FFmpeg with libx264, ffprobe, the registered v28 sunrise and terms, development cut9/20.png and earth-Inter-Bold.otf, cuts27/25.mp4 and cuts28/25.mp4. From browser-v2 run python3 sun29.py "$DEVELOPMENT" validate or append retest instead of validate. The no-mode build refuses an existing delivery. The review-only comparison depends on reference28.json and sessions/v28/comparisons/R02.jpg.
