Independent review of correction round 4 stills, 17 December 2026. Static stills only. Judged by a model reviewer, not by the owner or an audience.

# Earth reference stills, correction round 4: independent review

Scope: six stills (1920x1080 PNG; Cycles CPU surface pass, 48 samples plus denoise, then the analytic single-scattering atmosphere pass in `docs/media-studio/render/atmosphere_pass.py`, AgX "Medium High Contrast"), scratch `render/final4/ref-r01_0001.png` to `ref-r06_0001.png`, each judged against its private reference (R01 to R06) on the attributes in requirements R-ref-R01 to R-ref-R06 of `production/audiovisual/earth-stops/prove/contract-v1.json`. References are named here only by id. The side-by-side pairs `compare/r0N-round4.jpg` were checked against the PNGs: the right 1920 columns of each pair match the round-4 PNG (mean absolute difference 0.11 to 0.95 of 255, JPEG only) and not the round-3 PNG (1.1 to 44.5). Every still was looked at whole and in 100 per cent crops (R02, R03, R05 limbs also at 3 to 4 times); the round-3 stills in `render/final3/` were measured the same way for comparison.

Method, as in round 3: 8-bit sRGB values from the PNGs; "clipped" means at least one channel at 250 or more; luminance is Rec. 709 weights; km per pixel at the horizon from the shot files in `docs/media-studio/render/shots/` (camera altitude 0.063 R, about 400 km, horizon about 2,290 km away; 36 mm sensor width): R02 85 mm 0.505 km/px, R03 50 mm 0.859 km/px. The maker's README was read as claims; every figure below is my own measurement unless it says otherwise.

Not checked: motion, flicker, cloud movement (an R04 attribute), a calibrated or HDR display, audio, the edit, the claim ledger, and whether the scattering coefficients match the cited papers (the maker took them from memory; the values are the widely used set as far as I recall them, but I did not open the papers either).

Scale (same as round 3): MEETS = at or above on every attribute and no high defect; NEAR = below on at most one attribute and no high defect; BELOW = anything else.

## 1. Verdicts

| View | Verdict | Reason in one line | Premium documentary as it is? |
|---|---|---|---|
| R01 | NEAR | Geometry, geography and colour now at the reference (no clipped pixel); cloud coverage still below (blotchy derived clouds, no polar cloud or sea ice) | No |
| R02 | NEAR | Limb now at real scale and soft-topped; but it is not a sunrise: a white Sun 0.9 degree clear of the limb with a grey glow, where the reference is a reddened Sun on the horizon | No |
| R03 | NEAR | Thin, restrained, soft-topped limb with no halo; the twilight gradient is short of the reference (a 9 km orange line and a lavender layer instead of warm troposphere, white stratosphere and cloud tops) | No |
| R04 | BELOW | Clouds are the defining attribute and read as flat cut-out shapes; ocean flat | No |
| R05 | MEETS | Data-placed lights, restrained (no clipped pixel), now with a physically consistent twilight crescent | Only after a motion check, and labelled as a composite |
| R06 | MEETS | Clean day/night separation, terminator noise gone; false-cloud confetti remains on the Atlantic | No as a full-frame plate until the confetti is removed; yes under an overlay after a motion check |

The maker's verdicts (R01 to R03 NEAR, R04 BELOW, R05 and R06 MEETS) match mine. I differ on some reasons (below).

## 2. Defects per view

### R01 (globe geometry, geography, natural surface colour, cloud coverage)

Attributes: geometry AT (circle fit centre (965.8, 538.8), radius 440.9 px); geography AT (Africa, Arabia, Red Sea, Gulf, Caspian, Madagascar right way round, north up); natural surface colour AT (0 clipped pixels, maximum luminance 202; round 3 had 2,870); cloud coverage BELOW.

1. Medium. Cloud field without synoptic structure and without polar cloud (whole disc, worst x 1040 to 1340, y 600 to 860 and the top limb x 700 to 1200, y 95 to 170). Puffs and scatter, no frontal bands or cirrus; at 100 per cent the southern Indian Ocean shows speckled cumulus "confetti". Attribute: cloud coverage. Data limit.
2. Medium. No sea ice; the Arctic at the top limb is open dark sea. Attribute: geography/natural colour. Data limit.
3. Low. The atmosphere pass puts a blue-grey veil over the whole disc: Central Africa box (x 740 to 820, y 640 to 700) is RGB (59, 75, 88), blue above green, where round 3 was (58, 66, 53); Arabia saturation fell from 0.20 to 0.12; centre ocean (63, 80, 104). Physically defensible (real full-disc photographs carry this haze) and I do not count it against the colour attribute, but against R01 the land reads milkier and the forests blue-grey.
4. Low. A rim at the limb: at x 965 the top edge goes (35, 69, 125) to (115, 120, 156) in one pixel (55.7 levels; round 3 33.6), and the sunward right limb rises to (137, 139, 160) and falls to black in 4 px; the anti-sun left limb is mauve-grey ((14, 12, 23) at x 531). Limb brightening is real, but it reads as a drawn ring at 100 per cent.
5. Low. Clouds slightly warm: brightest 3 per cent in the box above (196, 191, 187), blue/red 0.95 (round 3 1.01). Cause per the README: clouds are lit with the ground-level Sun transmittance.

### R02 (edge-on sunrise, layering and limb scale; light direction, scattering and thickness agreeing with the view)

Attributes: limb scale and thickness AT (x 1500: visible rows 521 to 701 = 91 km, half maximum 98 px = 49 km; x 300 identical within 1 km; round 3 about 210 km); light direction and scattering AT within the 24-degree field (band peak luminance 216 next to the Sun, 207 at the frame edges; red at the bottom, blue at the top, in that order); atmospheric layering AT with a hue defect (navy, sky blue, lavender, pink-cream, peach, orange-red, dark red: six zones against two in round 3); edge-on sunrise BELOW. Horizon curvature agrees with the geometry (edge at about y 672 at x 960 and y 687 at x 1500; expected sag about 11 to 15 px).

1. Medium. Not a sunrise. The white core (all channels at 250 or more) spans rows 576 to 620, columns 937 to 982, so the disc centre sits about 74 px, 0.9 degree, above the planet edge (about 37 km tangent height): the Sun is clear of the atmosphere and white. The glow is neutral grey ((33, 28, 27) at x 960, y 450; (74, 55, 54) just under the horizon). The reference shows the disc on the horizon, reddened, with a red glare. Attribute: edge-on sunrise. Fixable (Sun direction, glow from the attenuated Sun colour).
2. Medium. Lavender stratum across the whole width: (192, 197, 239) at x 1500, y 631; blue/red 1.24 where photographs read white. Attribute: layering. Cause: single scattering at three wavelengths (maker's diagnosis; I agree it is the likely cause). Fixable without data.
3. Medium. The surface below the horizon is digital black: (0, 0, 0), maximum 0 over x 0 to 600, y 780 to 1080. No cloud tops, terrain or the dark red under-glow of the reference. Round 3's grey haze is gone, not replaced. Reads as a graphic.
4. Low. Red channel clipped in the orange-red stratum: 28,614 px clipped in red (28,680 any channel; round 3 42,503); the reference also clips its band.
5. Low. Exact mirror symmetry: the Sun is at x 960 and columns 300 and 1620 (also 20 and 1900) have identical values to the level. A composed CG tell; the reference is off-centre.

### R03 (twilight gradient; restrained thin limb with no neon halo or hard outline)

Attributes: restrained thin limb AT (x 1000: visible 94 px = 81 km, half maximum 55 px = 47 km; x 300 and x 1700 the same within 3 km; round 3 about 200 km); no neon halo AT (maximum luminance 187, 620 px clipped in red only, round 3 2,205); no hard outline AT at the top (first visible row 642, largest one-pixel step in the first 30 rows 3.7 levels, a smooth ramp, no kink); twilight gradient BELOW. Geometry checks out: the fitted horizon sag over the frame width is 61 px against 62 px expected for 400 km and 50 mm; the band is brightest near the frame centre (peak 187 against 170 to 172 at the sides), where the Sun is, 0.7 degree below the limb by the shot file.

1. Medium. Twilight gradient short of the reference: column x 1000 runs black, navy, sky blue (149, 168, 217), lavender (182, 177, 224), pink (208, 180, 192), orange (240, 127, 75), then the planet edge; the warm part is about 10 px, about 9 km. The reference has a broad yellow-orange troposphere, a white stratospheric layer and cloud silhouettes. Lavender in place of white as in R02. Attribute: twilight gradient.
2. Medium. Surface below the limb is (0, 0, 0) over the whole lower frame (x 1200 to 1900, y 800 to 1080 maximum 0), and there are no cloud tops at the horizon (round-3 low defect 4, not fixed). The frame is a smooth arc on pure black: clean, but a diagram, not a photograph.
3. Low. The planet edge is a saturated red line: (248, 99, 74) at y 735, (222, 44, 1), (121, 2, 0), (9, 0, 0) at y 738: 239 levels in 3 px against about 190 levels in 6 px in the reference (round-3 review figure). Physical in kind, but the line reads as drawn at 100 per cent and at 4 times.

### R04 (global cloud patterns and planetary staging; separate layers, consistent morphology and movement, restrained optical depth)

Attributes: global cloud patterns BELOW; planetary staging AT; separate layers AT (shell 1.0015 R; no dark extruded edges, no floating shadows seen); consistent morphology AT for a still; movement not checked; restrained optical depth AT (0 clipped pixels; thick cloud white, gaps clear). Camera about 5,740 km up, 35 mm: about 3.1 km per pixel at the nearest surface, so each 10.4 km cloud texel spans about 3.4 px.

1. High. Clouds read as flat cut-out shapes (x 150 to 650, y 760 to 1080 and the band x 480 to 1100, y 400 to 1080): uniform cream fill, no internal shading or thickness, soft-blob outlines, no streets, cirrus or fronts. Ocean-to-cloud rise width (luminance 50 to 140) median 6 px, p25 4, p75 12.5 (my round-3 figure on the same box 16 px): the density curve made edges firmer without adding structure, so the shapes now look cut out rather than blurred. Attribute: global cloud patterns. Grain and the grey veil of round 3 are gone.
2. Medium. Flat ocean: luminance standard deviation 0.44 over x 200 to 400, y 620 to 770 (round 3 0.99 including grain), mean (25, 45, 74); no colour variation or broad sheen. Data limit for colour; the sheen is fixable.
3. Medium. Beige clouds: brightest 5 per cent in the lower-left box (187, 181, 175), blue/red 0.94 (round 3 1.02). Clouds are lit through the full ground-level air path; at cloud-top height most of the Rayleigh column is below them, so they should be close to neutral white. Fixable.
4. Low. Invented stars beside a sunlit planet at day exposure (the reference shows stars too, so low).

### R05 (night lights from data, restrained; a composite)

Attributes: placement AT (Nile, Levant, Gulf, Indo-Gangetic plain, eastern China, Japan where the data puts them); restraint ABOVE (0 clipped, p99.9 luminance 158.7, maximum 187); composite AT. The new twilight crescent is physically consistent: the shot's phase angle is 155 degrees (Sun 26 degrees off the anti-camera axis, outside the disc), which predicts a lit crescent about 8 px wide on the sunward limb; the arc measures about 8 to 12 px of red (220, 170, 165) inward of a 4 px blue edge, red below blue as it should be.

1. Low. Glow merges coastal city chains (Levant and Nile, x 590 to 660, y 410 to 530) into continuous strokes. Unchanged in kind (mean difference 4.0 levels from round 3 in that box, from the new grade).
2. Low. DMSP-era 3840 px night data. Data limit.
3. Low. Night hemisphere is digital black; the unlit left limb cannot be separated from space (row 540, x 440 to 560 maximum 0). Partly helped by the crescent on the other side.

### R06 (editorial separation of day and night in a constructed composite)

Attributes: separation AT (terminator through Libya and the Balkans; at y 700 luminance 94 at x 850 to 0 at x 1250, 90 to 10 per cent over x 865 to 1149, smooth, reddened toward night as it should be: (83, 60, 49) at x 970); constructed composite AT.

1. Medium. False-cloud confetti: hard-edged cream flakes 5 to 20 px over open Atlantic (x 60 to 480, y 720 to 1040), from the derived cloud map. Not fixed.
2. Low. Clouds cream-beige (brightest 3 per cent in that box (181, 166, 142), blue/red 0.79; same in round 3), same cause as R04 defect 3; with the flakes it reads as dirty paper cut-outs.
3. Low. Night side is digital black ((0, 0, 0) over x 1500 to 1560, y 880 to 940): land and sea indistinguishable. The reference's night side keeps a dim blue surface; a choice, but the hard zero shows.
4. Low. Limb still firm with a mauve tint: at x 500 the edge ramps over about 9 px, largest one-pixel step 26.5 levels (round 3 89), then (119, 110, 135) at y 510.
5. Low. The blurred cloud blob at the bottom edge (x 700 to 800, y 1000 to 1080) noted in round 2 is still there.

## 3. Round-3 defects, by what I see and measure

| Round-3 defect | Status | Evidence |
|---|---|---|
| R01-1 red clipping in Arabia (M) | Fixed | 0 clipped pixels (2,870); maximum luminance 202 |
| R01-2 cloud structure, polar cloud (M) | Not fixed | Same derived map; no polar cloud |
| R01-3 no sea ice (M) | Not fixed | Open Arctic at top limb |
| R01-4 2 px bright rim at top limb (L) | Not fixed (cause changed) | Cloud no longer stands above the limb, but the atmosphere's limb brightening now makes a sharper rim: 55.7 levels in one pixel (33.6) |
| R01-5 orange streak right limb (L) | Fixed | Box x 1330 to 1370, y 700 to 780: red minus blue at most 12, mean (48, 66, 89) |
| R02-1 atmosphere too thick and unlayered (H) | Partly | Thickness fixed (91 km visible, 49 km half maximum; was about 210 km); six zones now, but the middle one is lavender |
| R02-2 hard top (M) | Fixed | First visible row 517, largest one-pixel step over the next 30 rows 1.7 levels (5.5) |
| R02-3 night-light pucks (M) | Fixed by omission | Night lights off in limb views; surface now zero black (see R02 defect 3) |
| R02-4 red clipped across width (L) | Partly | 28,680 clipped (42,503) |
| R02-5 uniform haze surface, no cue (L) | Not fixed | Now black, still no cue |
| R03-1 atmosphere thickness (H) | Fixed | 81 km visible, 47 km half maximum (about 200 km) |
| R03-2 hard top (M) | Fixed | Smooth ramp from row 642, no kink (largest step 3.7 levels, the ramp slope) |
| R03-3 mottled night surface, light ellipse (M) | Fixed by omission | No volume, no lights; surface zero black |
| R03-4 no cloud tops (L) | Not fixed | No cloud shell in limb views |
| R04-1 clouds read as CG (H) | Partly | Grain and veil gone; shapes now cut-out (edge rise 6 px); still high |
| R04-2 flat ocean (M) | Not fixed | Luminance s.d. 0.44 |
| R04-3 grey veil over India (M) | Fixed | Thick cloud white, gaps clear |
| R05-1 glow merges chains (L) | Not fixed | Unchanged in kind |
| R05-2 DMSP-era data (L) | Not fixed | Data |
| R05-3 uniform black hemisphere (L) | Partly | Twilight crescent on the sunward limb; anti-sun limb still invisible |
| R06-1 terminator mottle (M) | Fixed | Band-pass (3 px mean minus 31 px mean, blue) s.d. 0.51 in the light-free box x 1110 to 1180, y 760 to 840 (round 3 2.74 in the same box); flat night 0.0 to 0.2; no blotches at 2 times. The round-3 box (x 1135 to 1270, y 620 to 810) now reads 4.53 because city lights sit in it, as the maker says |
| R06-2 shadows far from clouds (M) | Fixed | No dark twins visible on the Atlantic at 100 per cent (shell 1.0015 R) |
| R06-3 false-cloud confetti (M) | Not fixed | Visible x 60 to 480, y 720 to 1040 |
| R06-4 hard limb (M) | Partly | Largest step 26.5 levels (89); ramp over about 9 px |

Count: 10 fixed (two of them by switching a layer off), 5 partly, 9 not fixed. Of the 3 round-3 highs: 1 fixed (R03), 2 partly (R02, R04). The maker's table agrees with mine except R01-4 (maker: partly; I see a sharper rim than before, so not fixed) and R02-1 (maker: fixed for thickness, partly for layering; I count the item as partly).

## 4. Better and worse since round 3

Better:
- The atmosphere is now at real scale, soft-topped, layered in the right order (red at the horizon, blue above) and noise-free. This removed both round-3 high atmosphere defects' main content, the shell-top outline in R02 and R03, the R06 terminator mottle, the R01 orange streak and the R02/R03 light pucks.
- One colour pipeline (AgX) for all six: clipping is gone in R01, R04, R05, R06 and much reduced in R02 and R03.
- The terminator in R06 now reddens toward night and is smooth; R05 has a physically consistent crescent.
- Geometry agrees with the shot files: horizon curvature in R03 (61 px against 62 px expected) and R02, band thickness in km, crescent width in R05.

Worse or new tells:
- Lavender stratum (R02, R03; also a mauve tint on the R01, R05 and R06 limbs). New with the analytic pass.
- Digital zero black under the limb views (R02, R03) and on the night side (R05, R06). In round 3 the limb views had a haze or lights there; now the lower half of R02 and R03 is pure (0, 0, 0). This is the strongest "graphic, not photograph" tell in those two frames.
- Cut-out clouds in R04 (firmer edges without structure) and cream/beige cloud tint in R01 and R04 (blue/red down from about 1.0 to 0.94 to 0.95).
- A blue-grey veil over R01's land (forests blue above green).
- R01 limb rim sharper than in round 3.
- R02 composed in exact mirror symmetry, and its Sun is no longer at the horizon in the sense the reference shows.

## 5. What limits the six now, and the three changes that would lift them most

What limits them, in order: (1) the cloud layer (R04 high, R01 and R06 medium); (2) the colour of the scattered light, lavender instead of white, plus warm clouds; (3) the empty dark surfaces (R02, R03 below the limb; R05, R06 night side); (4) source resolution (3840 px day, cloud and night maps).

Three changes, most lift first:
1. Clouds. (a) Needs better source data: a real cloud layer at 8k or more (NASA Blue Marble cloud layer at 8192 or 21600 px, or a GIBS MODIS/VIIRS cloud product for one date), with polar cloud and a matching sea-ice month map. Cloud morphology, polar cloud and sea ice cannot be fixed without it. (b) Can be done now: light clouds with the Sun transmittance evaluated at the cloud shell height (1.0015 R), not at the ground, so they come back to neutral white; remove the confetti with a morphological opening (for example a 2 to 3 texel radius) and a higher floor on the derived map; soften the coverage curve so edges fall off over 2 to 3 texels instead of cutting at the density threshold. These remove two medium defects and the beige tell, but they will not make R04 pass.
2. Scattered-light colour. Replace three-wavelength single scattering with spectral integration (at least about 15 wavelengths from 400 to 700 nm, converted through CIE 1931 colour matching to linear Rec. 709) and add a multiple-scattering term (for example a precomputed second-order or Hillaire 2020-style multiple-scattering table). Fixable without data. Acceptance check: the stratum above the orange layer should read near-neutral (blue/red about 1.0 to 1.1 rather than 1.24) and the limb tints in R01, R05, R06 should stop being mauve.
3. Limb-view dressing. R02: put the Sun's disc on the horizon (lower it by about 0.9 degree) so it is seen through the lower atmosphere and reddened by the pass's own transmittance, and derive the glow colour from the attenuated Sun rather than a neutral spread; break the exact symmetry by an off-centre framing. R02 and R03: render a low cloud shell in the limb views through the pass so cloud tops silhouette against the orange layer (the reference's troposphere), and give the dark surface a non-zero floor from the pass's own sky light and an airglow-level emission so it is not (0, 0, 0). R05 and R06: a small night-side floor that separates land from sea. Fixable without data.

Needs better source data: cloud morphology and polar cloud (R01, R04, R06), sea ice (R01), ocean colour variation (R04, ocean-colour or bathymetry layer), night-light detail (R05, VIIRS Black Marble). Can be fixed now: lavender, cloud tint, confetti (largely), dark-surface floors, R02 Sun position and glow colour, R02 symmetry, R01 and R06 limb rims, R04 sun sheen.

## 6. Which views may be used now

- R01: may be used as the base picture under diagram overlays (axis, spin arrows, labels) at full-disc size. Not as a held hero plate; the cloud field and the open Arctic show on a large screen.
- R05: may be used as a plate and as a base, labelled as a composite from satellite data, after a motion and flicker check.
- R06: may be used as the base under a day/night or terminator diagram, after a motion check. Not as a full-frame plate until the Atlantic confetti is removed (or framed out).
- R03: may be used as the base under an atmosphere-thickness diagram, provided the labels claim only what the model shows (thin layer, warm lowest kilometres, blue above) and not named strata the colours do not separate. Not as a standalone "this is what it looks like" plate.
- R02: must not be used as the sunrise plate; it does not show a sunrise. Acceptable at most as a base for a "the atmosphere is this thin" overlay.
- R04: must not be used, either as a plate or under an overlay. Its subject is the cloud layer, which is the film's central visual (the air keeps moving when the ground stops), and the clouds are the weakest element of all six.

## 7. What I could not judge

Motion, temporal flicker and the stability of the denoised surface pass from frame to frame (the atmosphere pass is deterministic, but the surface pass under it is not bit-reproducible); cloud movement (R04 attribute); how the views sit in the cut, with narration, music or overlays; viewing on a calibrated SDR or HDR display or a television at distance; the accuracy of the scattering coefficients against the cited papers; the claim ledger and the rights clearance of the datasets.

## Counts

High 1, medium 10, low 14 (R01 0/2/3, R02 0/3/2, R03 0/2/1, R04 1/2/1, R05 0/0/3, R06 0/1/4). Round 3: 3 high, 13 medium, 8 low.
