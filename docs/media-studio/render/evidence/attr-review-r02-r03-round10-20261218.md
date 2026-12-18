# Independent attribute review, round 10 limb plates (18 December 2026)

This reviews two stills against the draft contract v3 rows R-ref-R02 and R-ref-R03. It accepts no shot and no film:
the finished shots (overlays, the 2D move, the cut) still need their own review. The reviewer is independent and did not
make the plates. References are named only by id and sha256: R02 `70c84755…83ed`, R03 `b39d04f3…e5246`.

Subjects:
- PL-7: `render/plates7/pl-07_0001.png`, sha256 `479e2f47…cffb`, 1920x1080, shots 23 and 56. Read with its linear EXR.
- PL-8: `r10/run/b8/pl-08_0001.png`, sha256 `2192081d…a02b`, a 960x540 proof (no 1080 plate exists), shot 24. Read with
  its linear EXR. Its spec puts the Sun 1.0 deg below the hard horizon; the brief said 2 deg. This review judges the file
  as rendered (1.0 deg).

Method. Each picture was viewed at full frame, at 2x on the Sun and 4x on the band, and at 390 px wide. Geometry for 400 km
through a 10 deg vertical field: 2.68 px per km at 1080 (1.345 at 540), horizon dip 19.78 deg. Records:
`attr-record-R-ref-R02-round10-20261218.json` and `attr-record-R-ref-R03-round10-20261218.json` (the layering measure is the reviewer's script layers_phys.py, kept outside the repository because it reads the private reference pack; sha256 65a6c1772e2ecbfa358dbef3fee1c21515d77bdd86999e83a7fd66d1e9a84758; its rule is written out in the next section). `eav ref-compare check --no-files` output for both:
"ref-compare: record sound; verdict BELOW (does not pass)", exit 0. The R02 record also passed with its file re-hashed.

## Method decision: layering measured in scale heights, not pixels

The earlier script counted extrema with a fixed step per pixel. Its answer therefore changes with render size, so it is
withdrawn as a pixel artefact. The new measure has no fixed pixel threshold:

- Linearise the sRGB values and take luminance along the normal to the limb. For R03 and PL-8 the image is first rotated
  so the limb is level.
- Measure the observed scale height H in pixels: the e-folding length of the upper fade, fitted between 30 % and 3 % of
  the peak.
- Smooth ln L with a Gaussian of 0.15 H. Count turning points that differ by at least 0.15 in ln L (about 15 %) from
  both neighbours, between the planet's edge and 3 % of the peak. Report them per column and per 10 H.
- Steepness is the largest d ln L per H.

The same rule is applied to each reference at the reference's own scale. Check of invariance: PL-7 at 1080 and resized to
672 wide, which gives the same H as R02 (10 px), returns the same count (1 per column) and the same steepness (3.1 to 3.6).

I chose the thresholds by their physical meaning before seeing the results, and I did not loosen them. Under this rule
PL-7 passes layering and PL-8 does not. H is a display-referred unit: it measured 10.6 to 12 km on the candidates, not
the 8 km Rayleigh scale height, so it is used only as a ruler that is the same for every picture.

| measure | PL-7 | R02 | PL-8 proof | R03 |
|---|---|---|---|---|
| extrema per column | 1 | 0 to 1 | 1 | 2 to 4 |
| extrema per 10 H | 2.1 to 2.5 | 0 to 1.4 | 2.5 | 2.5 to 6.8 |
| steepest rise above the peak, per H | 3.1 to 3.3 | 1.2 to 1.4 | 3.1 to 3.2 | 2.0 to 3.1 |

## R-ref-R02 (PL-7): BELOW

| attribute | verdict | evidence |
|---|---|---|
| realistic sunrise | BELOW | At a glance it reads as a sunrise: Sun on the limb, glare, glow. But the rising Sun and its glow are white to beige: display glow (152,116,79). Light from a Sun seen through 11 to 18 km of tangent air is deep orange to red. The reference holds this attribute. |
| atmospheric layering | COMPARABLE | 1 extremum per column against R02's 0 to 1 (table above). Visible zones: blue, white, pale tan, and two orange stripes at about 3 and 7 km. See defect M1. |
| physically accurate light scattering | BELOW | The air is right: the lowest layer near the Sun is reddened (linear G/R 0.24, B/R 0.04 at x 1600, row 595). The Sun layer is not. Its centre sits 0.45 deg above the hard horizon (48.6 px), so it grazes at about 17.5 km. There, Rayleigh extinction alone, with the shot's own coefficients, gives B/R about 0.18 and G/R about 0.6, and less once ozone is counted. Measured in linear light: centre G/R 0.90 to 1.00, B/R 0.96 to 1.20. The upper disc reaches B/R 1.38, bluer than the unattenuated Sun. The lower disc grazes at about 11 km and measures B/R 0.38, where about 0.04 is expected. The glare and the column below the Sun inherit this colour (G/R 0.61, B/R 0.32). |
| limb thickness | COMPARABLE | Measured hard edge rows 604/597/593/593 at x 200/400/600/800; predicted 606.5/598.9/593.6/590.5. White peak about 18.5 km, white top about 22 km, fade to 3 % at about 46 km. Right for this viewpoint and lens. |
| sunrise edge-on at the limb | COMPARABLE | Half-maximum core x 1342 to 1391, y 532 to 560. That is 50 x 29 px against a 57 px disc: flattened to 0.58, as refraction flattens it. The core sits on the band. |
| light direction agrees with the view | COMPARABLE | Sun centroid at x 1366.6 (3.8 deg right of heading; the spec says 4). Band peak L: 182 at x 40, 211 at 840, 223 at 1160, 254 at the Sun, 232 at 1480, 215 at 1800. |
| limb scale agrees with the view | COMPARABLE | Horizon within 2.5 px (1 km) of prediction at every column measured. Curvature over x 200 to 800 is 11 px against 16 px predicted (0.05 deg). |

Root cause and first proof. The Sun disc and its glare are not extinguished along their own tangent path, while the air
model reddens correctly; the excess blue at the top of the disc may come from refraction dispersion smeared by the bloom.
First proof: re-composite only the Sun layer from the cached arrays, with per-wavelength tangent-path transmission applied
to the disc and the glare. It passes if the scene-linear disc centre reaches B/R ≤ 0.25 and G/R ≤ 0.65, the lower rim is
redder still, and the glow at 2 to 3 deg turns orange to red in the display.

## R-ref-R03 (PL-8 proof): BELOW

| attribute | verdict | evidence |
|---|---|---|
| sophisticated twilight gradients | BELOW | Display run perpendicular to the limb: blue (hue 212) from 56 to 23 km, then a step to neutral white from 15 to 20 km (saturation 0.03 to 0.06, L 220 to 226), pale tan from 9 to 14 km, orange from 2 to 8 km, and a red edge under 1 km. The white slab dominates. Brightness is flat along the limb (1.09:1 between the Sun's azimuth and 8 deg away) and as high as PL-7's sunlit band (227 against 211). Layering: 1 extremum per column against R03's 2 to 4, and the low layers show no cloud-top structure. |
| natural atmospheric glow | COMPARABLE | Smooth fade from 23 to about 56 km: 1.6 to 3.4 code values per row, no reversal, saturation 0.62 to 0.86. No bloom; maximum value 232. |
| restrained, realistic limb without artificial outlines | COMPARABLE | No drawn line. The white top at 21.6 to 23 km rises 3.1 to 3.2 per H, at the top of R03's own range (2.0 to 3.1); at 4x it is crisp but not drawn. The red lower edge is the planet's silhouette. |
| physically thin limb | COMPARABLE | At x 480 the lower edge is within 2 px (1.5 km) of the predicted horizon. Bright band 0 to 23 km, visible blue to about 56 km: as thin as the air is from 400 km through this lens. |
| no neon halo | COMPARABLE | No glow outside the band, nothing clipped, and the blue's saturation falls off smoothly. |

What falls short, and why. The proof looks like a daylight limb with the Sun hidden, not like twilight.

The linear EXR shows the colour physics is mostly present. The 15 to 20 km layer is blue-white (B/R 1.25 to 1.7). The air
reddens steadily below it: G/R 0.66 at 11 km, 0.39 at 7 km, 0.11 at 2 km. The problem is how that is shown:

- With the Sun only 1.0 deg below the hard horizon, almost the whole column is still directly lit, so the bright 15 to 20
  km layer outshines the warm layers by about 1.5 stops.
- The tone curve, together with an exposure of +2, pushes that layer to near-white and washes out the warm layers below it.
- No tropospheric structure is visible: no cloud tops at the 1.0015 R shell along the tangent.

So I judge it mainly a framing, exposure and tone choice, not a lighting-model gap, with a smaller structure gap in the
low layers. This is unlike PL-7, whose Sun layer is a model gap. First proof, at no render cost: re-tone the existing
linear EXR with the hue- and saturation-keeping tone curve this lane used before for a sunset limb, and lower the exposure
so the 15 to 20 km layer sits below the shoulder. Measure hue zones, warm-layer saturation and peak L. If warm saturation
is still short, try the Sun at 2 to 3 deg below the hard horizon at 960x540 before any shot redesign.

## Defects (pixel positions at the file's own size)

| id | grade | file | defect |
|---|---|---|---|
| H1 | High | PL-7 | Sun disc and glare colour not reddened by extinction, as described in the scattering row. Disc x 1342 to 1391, y 532 to 560; glow column x about 1366, rows 600 to 1079; halo rows 0 to 500. |
| M1 | Medium | PL-7 | The white layer looks like a flat painted stripe. From 22 km down to about 11 km it is near-uniform grey-white (rows 528 to 561 at x 300 to 1000), with a near-step top: L about 94 to 188 within 4 rows (1.5 km), steepness 3.1 to 3.3 per H against R02's 1.2 to 1.4. |
| M2 | Medium | PL-8 | 75.6 % of pixels are exactly 0. Space and the night ground are digital black, with no airglow and no faint twilight on the ground just under the limb toward the Sun. |
| L1 | Low | PL-7 | Clipping limited to the Sun: 8,522 px with all channels at 250 or more (x 1297 to 1436, y 503 to 590); 12,419 px with any channel at 250 or more (x 1294 to 1439, y 491 to 608). At 4x this becomes a flat white blob about 560 x 350 px. |
| L2 | Low | PL-7 | Posterisation risk in the dark glow above the Sun: x about 1366, rows 0 to 200, 22 code levels with runs up to 12 px, so about 48 px steps at 4x and after an 8-bit encode. Use 10-bit or dither. |
| L3 | Low | PL-8 | The white top at 21.6 to 23 km is at the top end of R03's range, with a 1-code dip just above it. Not visible at 1x. |
| - | checked, not a defect | PL-7 | A thin bright salmon line hugs the horizon near the Sun: x 1200 row 586 (229,153,113), x 1600 row 598 (229,129,74). It is about 2 km thick and its linear colour (G/R 0.24) is the reddened lowest layer. Physical, not drawn. |
| - | checked, not a defect | PL-7 | The glare halo reaches about 5 deg into black space, plausible veiling glare for a camera at this lens. Its colour falls under H1. |

Nothing else would fail a 4x enlargement: the bands are smooth and carry no fine detail.
