Independent review of correction round 3 stills, 17 December 2026. Static stills only. Judged by a model reviewer, not by the owner or an audience.

# Earth reference stills, correction round 3: independent review

Scope: six stills (1920x1080 PNG, Blender Cycles CPU, 48 samples, OpenImageDenoise), scratch `render/final3/ref-r01_0001.png` to `ref-r06_0001.png`, each judged against its private reference (R01 to R06) on the attributes in requirements R-ref-R01 to R-ref-R06 of `production/audiovisual/earth-stops/prove/contract-v1.json`. References are named here only by id. The side-by-side pairs `compare/r0N-round3.jpg` were checked against the PNGs: the right half matches each round-3 PNG (mean absolute difference 0.26 to 0.78 of 255, JPEG only) and differs from the round-2 PNG (1.2 to 12.8). The maker's README and the round-2 review were read only after the verdicts below were written.

Not checked: motion, temporal flicker, cloud movement (an R04 attribute), colour management on a calibrated display, HDR, audio, the claim ledger. All pixel values are 8-bit sRGB from the PNGs (alpha ignored). "Clipped" means at least one channel at 250 or more. Distances in km use the shot specs in `docs/media-studio/render/shots/` (camera altitude, lens) and a 36 mm sensor width.

Scale: MEETS = at or above on every attribute and no high defect; NEAR = below on at most one attribute and no high defect; BELOW = anything else.

## Summary

| View | Verdict | High | Medium | Low | Single most valuable next change |
|---|---|---|---|---|---|
| R01 | BELOW | 0 | 3 | 2 | Replace the subtraction-derived cloud map with a real cloud layer at 8k or more, driven as cloud density (not opacity), with polar cloud and sea ice |
| R02 | BELOW | 1 | 2 | 2 | Atmosphere at real scale: Rayleigh scale height 0.0013 R (8.5 km), shell about 1.013 R, plus a separate thin aerosol layer, so the band is thin and layered |
| R03 | BELOW | 1 | 2 | 1 | Same atmosphere change as R02 (thickness and the hard shell top) |
| R04 | BELOW | 1 | 2 | 0 | Real cloud data at 8k or more and no procedural detail noise inside the clouds |
| R05 | MEETS | 0 | 0 | 3 | Optional: a higher-resolution, recent night-light dataset with less added glow |
| R06 | MEETS | 0 | 4 | 0 | Cloud shell down to 1.0015 R and clean the false-cloud confetti; fix the terminator mottle |

Defect totals: 3 high, 13 medium, 8 low.

## R01

Contract attributes (R-ref-R01): "globe geometry, geography, natural surface colour and cloud coverage on a stable globe".

- Globe geometry: AT. Circle fit to the disc edge: centre (962.5, 539.1), radius 445.4 px; lit extent 890 x 894 px. The limb is soft: at the left limb values fall from 54 (blue) to 0 over about 10 px (r 435 to 445); the reference has a hard 2 to 3 px cut with no atmosphere.
- Geography: AT. Continents, Red Sea, Gulf, Caspian, Madagascar, Novaya Zemlya and Svalbard are where the Blue Marble map puts them; at 14.3 km per screen pixel at disc centre the 10.4 km texel is not magnified, so coastlines are crisp.
- Natural surface colour: BELOW. 2,870 px clipped (2,576 of them in red, 464 at 255), concentrated at x 960 to 1080, y 420 to 480 (Arabian Peninsula): the brightest desert turns flat yellow-cream. The reference has no clipped pixel (max luminance 227). Ocean mean RGB (32, 40, 63) against the reference's (36, 45, 57): comparable.
- Cloud coverage: BELOW. Bright-cloud fraction on the inner 92 percent of the disc 0.23 against 0.27 in the reference, but the difference is morphology: isolated puffs and a convective scatter (Horn of Africa, ITCZ, x 560 to 1000, y 480 to 640) with no organised frontal systems, no thin cirrus, and no cloud poleward of about 70 degrees (top limb, x 700 to 1200, y 95 to 170, open dark sea). Edge rise width (ocean to cloud, luminance 50 to 140) median 4 px, reference 5 px: edges are not the problem.

Defects:
1. Medium. Red-channel clipping in Arabia (above). Cause: Standard view transform, a hard clip. Fix: `view_transform` AgX (as R05 already uses) with the Medium High Contrast look, or a further -0.3 EV, then re-grade.
2. Medium. Cloud field lacks synoptic structure and polar cloud. Cause (per `derive_cloud_map.py`): cloud is an estimate from a 2002 composite minus a clear map at 3840 px, faded to zero from 60 to 72 degrees, thin cirrus lost. Fix: a real cloud-fraction layer (Blue Marble cloud layer at 8k/21600 px or a GIBS MODIS/VIIRS cloud product), fed to the cloud shader's density, not to a mix factor.
3. Medium. No sea ice: the Arctic at the top limb is open dark ocean, which reads as wrong for most months. Fix: Blue Marble Next Generation month map with ice, or a sea-ice mask layer composited over the water mask.
4. Low. A 2 px bright rim at the top limb (x 965, y 98 to 99: RGB 66/98/131 to 66/98/135, then 7 at y 93): clouds on the default 1.01 R shell (about 64 km up) stand above the softened limb. Fix: `clouds.shell_radius` 1.0015 to 1.002.
5. Low. An isolated orange streak inside the atmosphere at the right limb, about x 1340 to 1360, y 710 to 770, 60 px long, nowhere else on the limb. Fix: find the source (warm layer or a lit sliver of land at grazing angle) and confine warm scattering to the twilight geometry.

Photograph or model: model at 100 per cent. Tell-tales: puffy clouds without weather organisation, flat uniform navy ocean, cloudless pole. At 480x270 it reads as a clean globe render and the defects mostly vanish except the cloud pattern.

Verdict: BELOW (below on two attributes).

## R02

Contract attributes (R-ref-R02): "edge-on sunrise, atmospheric layering and limb scale; light direction, scattering and limb thickness that agree with the view".

- Edge-on sunrise: AT. Sun disc (core about 22 px, 0.53 degree at 0.0283 degree/px) on the horizon at (960, 812) with bloom.
- Atmospheric layering: BELOW. Column x=1500, from black down: one continuous ramp, (5, 8, 16) at y 690 to (161, 183, 186) at y 840, then cream (255, 213 to 239, 189 to 191) at y 858 to 870, then the surface edge at y 876 to 882. Two zones only: blue ramp and cream. The reference shows separate strata (blue, white, orange, red, then the dark surface) each 5 to 15 px thick at 480 px height.
- Limb scale and thickness: BELOW. Blue band about 190 px (y 689 to 876 at x 1500). At 400 km altitude the horizon is about 2,290 km away and one pixel is about 1.1 km, so the visible atmosphere is about 210 km thick. The spec gives the cause: `atmosphere.scale_height` 0.005 R (32 km, about 4 times the real 8.5 km) and the default shell 1.03 R (191 km).
- Light direction and scattering: AT. The warm band is brightest under the Sun (65 clipped rows at x 960) and falls off with azimuth (green peak 255 at x 800 to 210 at x 60, 206 at x 1860).

Defects:
1. High. Atmosphere 2.5 to 4 times too thick and unlayered (above). Fix: Rayleigh `scale_height` 0.0013, `shell_radius` about 1.013 (85 km) with `density` raised so the integrated optical depth along the limb is kept; a separate Mie aerosol volume (scale height about 0.0002 R, anisotropy 0.7 to 0.8, near-white albedo) under the warm layer; an ozone-like absorption layer centred about 25 km to give the blue-white separation.
2. Medium. Hard top of the atmosphere: at x 1500 values step from (2, 0, 0) at y 688 to (4, 5, 10) at y 689 and then rise linearly; the reference fades over about 20 px with an exponential tail. The shell boundary truncates the density. Fix: shell radius at 8 to 10 scale heights, or multiply density by a smoothstep to zero over the top 10 percent of the shell.
3. Medium. Night-light "pucks": soft cream ellipses about 40 x 10 px on the night surface (x 890 to 930, y 908 to 916; x 1270 to 1320, y 990 to 1005; x 1240 to 1290, y 1030 to 1045; x 1570 to 1610, y 1040 to 1048). The 10.4 km texel is magnified about 10 times at this distance. Fix: no night layer in grazing horizon shots, or VIIRS Black Marble 500 m tiles for the visible region.
4. Low. Red channel clipped across the whole frame width in y 790 to 922 (42,503 px clipped, 41,000 at 255): the warm band has no internal gradation. The reference also clips its band, so this is low. Fix: AgX view transform.
5. Low. The surface below the horizon is a uniform grey-brown haze (luminance 8 to 30) with no cloud or terrain cue.

Photograph or model: model. Tell-tales: one smooth thick blue ramp with a crisp top, smeared light pucks. At 480x270 it reads as a plausible sunrise; the thickness remains visible.

Verdict: BELOW.

## R03

Contract attributes (R-ref-R03): "twilight gradient and a restrained thin limb with no neon halo or hard outline".

- Twilight gradient: AT. Column x=1000: orange (255, 174, 100) at y 856, cream-grey at y 840, pale blue (100, 134, 154) at y 820, navy, black at y 712. High-pass residual in the band 0.58 (7x7 window, luminance): no noise and no visible banding. The reference has more warm strata (yellow, white, brown) than ours, which has orange then blue.
- Restrained thin limb: BELOW. The orange layer is thin (about 20 px, about 27 km at 1.37 km/px for a 28 mm lens from 400 km), but the blue band is 144 px (y 716 to 860), about 200 km. Same cause as R02.
- No neon halo: AT. Maximum luminance 192; 2,205 px clipped, all red, in the orange layer (x 768 to 1302, y 822 to 893); not saturated cyan or magenta.
- No hard outline: BELOW. The top of the band begins with a step: 0 at y 712, (1, 4, 10) at y 716, (4, 11, 21) at y 720, then a linear ramp; the kink against pure black reads as an outline along the whole arc at full size and at 480x270. The planet's own edge (luminance drop of about 214 in 8 px at y 856 to 864) is consistent with real limb photographs (the reference drops 253 to 64 in 6 px) and is not counted as a defect.

Defects:
1. High. Atmosphere thickness (as R02 defect 1). Fix: as R02.
2. Medium. Hard top of the shell (above). Fix: as R02 defect 2.
3. Medium. The night surface is mottled with dark blotches 8 to 15 px (x 560 to 1120, y 860 to 1000) and carries one smeared light ellipse about 30 x 8 px at x 710 to 735, y 1040 to 1050. Fix: hide night lights at grazing angles; more samples or denoiser albedo/normal passes for the dim surface.
4. Low. No cloud shell in limb views (`layers.clouds` false), so the horizon is a perfectly smooth arc with no tropospheric cloud tops, which the reference shows.

Photograph or model: model; the tell-tale is the uniform blue ramp with a drawn top edge.

Verdict: BELOW.

## R04

Contract attributes (R-ref-R04): "global cloud patterns and planetary staging; separate layers, consistent cloud morphology and movement, restrained optical depth".

- Global cloud patterns: BELOW. Clouds are soft blobs 100 to 330 px across (x 150 to 630, y 880 to 1080) and scattered flecks, with a fine procedural grain inside every cloud (spec `clouds.detail_scale` 250, `detail_strength` 0.6). No cloud streets, cirrus filaments or frontal bands; the reference shows streaked, organised cloud. Ocean-to-cloud rise width median 13 px (p25 7, p75 21) against 9 px in the reference at 1024 px; per frame width the softness is similar (0.68 against 0.88 percent), so the deficit is morphology, not focus. The camera is about 5,700 km up with 35 mm, about 2.8 km per pixel at the nearest surface, so each 10.4 km cloud texel spans about 4 screen pixels.
- Planetary staging: AT. Oblique quarter globe, star field, soft limb: row 540 falls from (166, 173, 183) at x 1004 to (5, 13, 24) at x 1018.
- Separate layers: AT. Cloud shell at 1.002 R; no dark extruded edges seen.
- Consistent cloud morphology: AT for the still (one texture throughout). Movement: not checked.
- Restrained optical depth: AT. Opacity 0.6; only 9 px clipped in the frame. Over India the cloud is a translucent grey veil (defect 3).

Defects:
1. High. Cloud field reads as computer-generated at full size and on a phone: grainy sponge interiors, blob outlines, no weather structure (above). Fix: real cloud data at 8k or more; remove or reduce the detail noise to a strength below 0.15; drive density, not opacity, so thin cloud stays white rather than grey.
2. Medium. Flat ocean: residual 0.54 and standard deviation 1.0 over x 200 to 400, y 620 to 770, uniform navy with no colour variation, glint gradient or shallow-water tone away from coasts. Fix: a bathymetry or ocean-colour layer, and roughness 0.3 to 0.4 so a broad sheen appears toward the Sun.
3. Medium. The 60 percent opacity over India (x 640 to 1120, y 380 to 680) greys the land into a dirty veil instead of white cloud with clear gaps. Fix: as defect 1.

Photograph or model: model; tell-tale is the cloud texture. At 480x270 it reads acceptably as a render.

Verdict: BELOW (high defect on the defining attribute).

## R05

Contract attributes (R-ref-R05): "night-light emission placed from data with restrained brightness; a composite, not a real-time view".

- Emission placed from data: AT. Nile valley and delta, Levant, Gulf, Indo-Gangetic plain, Indian coasts, eastern China and Japan sit where the source map puts them; detail per degree is comparable to the reference at 1024 px.
- Restrained brightness: ABOVE. No clipped pixel; luminance 99th percentile 74, 99.9th 157, maximum 229 (AgX view transform); the reference reaches 255.
- Composite, not real-time: AT. All lights shown at once on a dark hemisphere, consistent with a composite; the labelling is the edit's job.

Defects:
1. Low. The added glow (core plus 2 px and 6 px blurs in source texels) merges coastal city chains into continuous strokes (Levant and Nile, x 590 to 660, y 410 to 530) at 100 per cent. Fix: halve the 6 px glow term.
2. Low. The source is the older DMSP-era "earth at night" composite at 3840 px; VIIRS Black Marble is more recent and finer.
3. Low. The dark hemisphere is uniform black: land and ocean are indistinguishable and the unlit left limb (x 466 to 560) cannot be separated from space.

Photograph or model: at 480x270 it could pass as a photograph, which is exactly why it needs the "composite from satellite data" label.

Verdict: MEETS.

## R06

Contract attributes (R-ref-R06): "editorial separation of day and night in a constructed composite; not a single photograph or an exposure benchmark".

- Editorial separation of day and night: AT. Day/night split runs through Libya and the Balkans. Terminator at y 700: luminance 101 at x 950 falling to 43 at x 1115, then 43 to 13 over x 1115 to 1142, lights beginning beyond; no hard line (largest 3 px step about 6 levels). The reference uses a band about 40 px wide at 1024 px.
- Constructed composite: AT. Simultaneous lights and daylight read as constructed.

Defects:
1. Medium. Mottle in the twilight band just past the terminator (x 1135 to 1270, y 620 to 810): blue-grey blotches 10 to 15 px. Band-pass (3 px mean minus 31 px mean, blue channel) standard deviation 3.0 at mean 22, peak-to-peak 21.6; a flat night area measures 0.19. Fix: as the README found, the atmosphere volume drives it; render the atmosphere as a separate pass/view layer at many more samples (it is smooth, so 512 to 1024 samples at half resolution and upscaling is cheap), or denoise it with OIDN prefilter Accurate and albedo/normal passes.
2. Medium. Cloud shadows stand far off their clouds (default shell 1.01 R, about 64 km): over the Atlantic (x 90 to 460, y 760 to 1020) each flake has a dark twin offset 15 to 30 px toward the night side, so clouds look like floating cut-outs. Fix: `clouds.shell_radius` 1.0015 to 1.002 as in R04.
3. Medium. False-cloud "confetti": hard-edged white flakes 5 to 20 px scattered over open ocean in the same area, consistent with the cloud-map method's documented leak of ocean colour differences. Fix: real cloud layer, or a morphological opening and a higher floor on the derived map.
4. Medium. Hard limb: at x 500 the edge goes (1, 2, 5) at y 498, (22, 25, 27) at y 499, (110, 115, 111) at y 500: 88 levels in one pixel, where limb clouds meet space with almost no haze (atmosphere density 5). Fix: restore the haze with a correctly thin atmosphere (R02 fix) rendered as its own pass; lower the cloud shell.

Photograph or model: model at 100 per cent (floating clouds, confetti); at 480x270 it reads as a good composite.

Verdict: MEETS by the scale above (AT on both attributes, no high defect), with four medium defects that still stop it going into the film as is.

## What limits all six, ordered by how much fixing it would lift the result

1. Atmosphere model. Scale height 0.005 R (4 times real), a 1.03 R shell that truncates the density, one smooth Rayleigh volume plus an art-directed warm layer, no aerosol or ozone strata, and noise near the terminator that forced R06 down to density 5. It causes R02 and R03 high defects, the shell-top edge in both, the hard R06 limb and part of the R06 mottle. Fix in Cycles: real scale heights, separate Rayleigh, Mie and ozone volumes, shell at 8 to 10 scale heights, atmosphere in its own view layer at high samples.
2. Cloud layer. A difference estimate from one 2002 composite at 3840 px, faded to zero toward the poles, driven as opacity with procedural grain, on a shell up to 64 km high. It causes the R04 high defect and medium defects in R01 and R06.
3. Data resolution. All maps are 3840 x 1920 (about 10.4 km per texel); fine for a full disc (R01, R05), magnified about 4 times in R04 and about 10 times at the R02/R03 horizon (light pucks, soft clouds). An 8k day and cloud map and VIIRS night tiles for close views would remove these. The README records that larger maps could not be fetched (Wikimedia 429).
4. Colour pipeline. Standard view transform on five of six views: channel clipping with hue shift in R01, R02 and R03. AgX on all views, graded together, is a small change.
5. Sampling. 48 samples plus denoise is adequate for surface-only regions (R02/R03 band residual about 0.5, R04 ocean 0.5) but not for dim volume light (R06 mottle, R03 surface blotches). This matters less than items 1 to 3 if the atmosphere is rendered as a separate pass.

## Comparison with round 2 (written after the verdicts above)

Round-2 high defects:
- R01 glint lamp: gone; no disc visible.
- R01 cheap clouds: remains (morphology unchanged).
- R02 blown horizon along about 1,500 px: the pure-white count fell to the Sun area, as the maker says, but the red channel is still clipped across the full width (42,503 px clipped, 41,000 at 255). Reduced, not gone.
- R02 cloud lid: gone (no cloud shell).
- R03 hard fringed planet edge: the green-cyan fringe is gone; the remaining planet-edge step is physical, I agree with the maker. A different hard outline remains at the top of the atmosphere shell, in R02 as well.
- R04 extruded clouds: the dark under-edge is gone; the cloud field is still the dominant tell (now grain and blobs).
Round-2 medium defects gone: R01 Sahara clip (but Arabia still clips, see below), R02 colourless lower atmosphere (partly: cream, not orange-red), R03 smeared cloud sheet, R03 missing warm colour, R04 glint, R05 lit night-side land, R06 decal lights, R06 daylight albedo on the night side. Remaining: R02 light blobs, R04 low-resolution cloud over India, R05 cut-out land (now black on black), R06 terminator tint, now a mottle. I did not see the round-2 R01 dark coastline halo at 100 per cent crops of the Arabian and Somali coasts; I did not measure it. The R01 salmon limb sliver remains (my R01 defect 5).

Where I disagree with the maker's verdicts:
- R01: the README says no pixel of the Sahara patch is at 250 or more. True for the Sahara, but the frame still has 2,870 clipped pixels in Arabia; I rate colour BELOW, not near-comparable.
- R02: the maker rates layering COMPARABLE. I measure two zones (blue ramp, cream band) against the reference's four or five strata: BELOW. The maker's own table records the scale height as exaggerated; I count the resulting thickness as a high defect.
- R03: the maker says NEAR and "thinner than the reference". The orange layer is thinner, but the blue band is about 200 km thick and has a hard top: BELOW.
- R06: the maker calls the terminator speckle faint; I measure a mottle 16 times the flat-night level and count it medium. On the other side, by this review's scale R06 reaches MEETS while the maker says NEAR.

New in round 3:
- Not new but not reported in round 2: the hard top of the atmosphere shell. The round-2 R02 still already had its blue band start at about y 690 to 700 at x 1500 (under a faint glow); round 3 removed that glow, so the step now sits directly against black.
- Hard R06 limb from the lower atmosphere density (round 2 also stepped at x 500, 30 to 133 in one pixel; round 3 22 to 110, so similar and not cured).
- Procedural grain inside R04 clouds (finer detail noise).
- R06 relative mottle rose: band-pass 3.0 at mean 22 in round 3 against 2.5 at mean 65 in round 2 in the same box, because the band is now darker.
## Could any view go into the film as it is?

R05 only, as a still or slow beat, labelled as a composite from satellite data, and only after a motion and flicker check that this review did not do. R06 meets the contract wording, but its terminator mottle, floating clouds and confetti would be visible on a large screen; it needs defects 1 to 3 fixed first. R01, R02, R03 and R04 should not go into the film in this state.
