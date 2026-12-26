Independent review of correction round 2 stills, 17 December 2026. Static stills only; judged by a model reviewer, not by the owner or an audience.

# Earth reference stills, correction round 2: independent review

Scope: six rendered stills (1920x1080, Blender, satellite data), each compared side by side with its private reference (R01 to R06) on the attributes named in requirements R-ref-R01 to R-ref-R06 of `production/audiovisual/earth-stops/prove/contract-v1.json`. References are named here only by id and attribute. The maker's own notes and earlier reviews were not read before the verdicts were written. Pixel figures come from the full-resolution PNGs (8-bit values, 0 to 255).

Verdict scale used in this review: MEETS (at or above on every attribute), NEAR (below on at most one attribute and no high-severity defect), BELOW (anything else). For the contract's scale, MEETS corresponds to COMPARABLE or EXCEEDS; NEAR and BELOW both mean the contract requirement is not yet passed.

## Summary

| View | Verdict | High | Medium | Low | Most valuable next change |
|---|---|---|---|---|---|
| R01 | BELOW | 2 | 2 | 2 | Replace the specular sun disc with a physically based ocean BRDF (roughness about 0.3 or more, Fresnel only) and lower the sun exposure, so the glint becomes a broad sheen and the deserts stop clipping |
| R02 | BELOW | 2 | 2 | 1 | Make the atmosphere's lower layers wavelength-dependent along the sun path (aerosol/ozone layer, stronger Rayleigh extinction near the surface) and expose for the limb, not the sun |
| R03 | BELOW | 1 | 2 | 1 | Same atmosphere change as R02, plus a soft surface edge (no shading discontinuity where the ground meets the atmosphere shell) |
| R04 | BELOW | 1 | 2 | 1 | Replace the displaced/extruded cloud mesh with a higher-resolution cloud map on a thin translucent shell (or a thin volume) with soft self-shadowing |
| R05 | NEAR | 0 | 2 | 2 | Remove the constant ambient fill on the night side (or tie it to a single moonlight direction) so land does not appear lit against the sun |
| R06 | NEAR | 0 | 3 | 1 | Render the night lights as an emission with falloff from a higher-resolution radiance map, not a thresholded mask, and drop the blue tint in the terminator band |

Defect totals: 6 high, 13 medium, 8 low.

## R01: globe geometry, geography, natural surface colour, cloud coverage on a stable globe

Attributes:
- Globe geometry: AT. The disc is round and evenly framed; limb darkening and the thin blue rim are plausible.
- Geography: AT. Africa, Arabia, the Red Sea, the Gulf, India, Madagascar and the Caspian are correctly shaped and placed.
- Natural surface colour: BELOW. The Sahara and Arabian Peninsula are bleached to a pale cream (Sahara core around RGB 240-255) with little tonal separation; the reference's land colour is more muted and natural. Inland lakes (Caspian, Aral) read as saturated teal.
- Cloud coverage: BELOW. Cloud is sparse and clumped into isolated cotton-wool patches (e.g. over the Horn of Africa and the central African belt) with no large organised weather systems except one southern-ocean swirl; the reference's coverage is denser and organised.

Defects:
- High: the ocean glint east of Socotra is a smooth round white disc (peak about RGB 236) with a symmetrical Gaussian falloff. It reads as a spotlight or a light source sitting on the planet rather than sun reflection on water.
- High: clouds look cheaply computer-generated: soft blotches with no fine structure at their edges, uniform in brightness.
- Medium: desert overexposure, described above; detail is lost across the Sahara.
- Medium: a dark halo line follows the Arabian and Somali coasts (looks like sharpening or bump shading), visible on zoom.
- Low: a thin salmon-coloured sliver on the right limb near the bottom (probably foreshortened Western Australia) reads as a stripe.
- Low: teal lakes are over-saturated.

Verdict: BELOW.

Next change (scene): ocean material. Use a rough, Fresnel-driven water shader so the glint becomes a broad low-contrast sheen, and lower the sun strength/exposure until desert albedo sits below clipping. Second priority: a real cloud dataset at higher resolution.

## R02: edge-on sunrise, atmospheric layering, limb scale, light direction, scattering, limb thickness

Attributes:
- Edge-on sunrise: AT. Sun disc on the horizon, partly occluded, with the planet edge-on.
- Atmospheric layering: BELOW. The layers run white to pale pink to blue; there is no deep orange/red lower band, so the reference's distinct layering is missing.
- Limb scale and limb thickness: AT. The blue band above the horizon (about 100 px at the centre) is in a plausible proportion to the curvature.
- Light direction and scattering: BELOW. The limb is clipped pure white (255,255,255) along roughly 1,500 px of the arc, from x≈400 to x≈1880. Brightness hardly falls off with angle from the sun, which is not how forward scattering at sunrise behaves.

Defects:
- High: blown highlight band along most of the horizon, as measured above; at the sun itself, about 60 rows are flat white.
- High: a thin dark cloud streak floats above the bright horizon line to both sides of the sun, like a lid. It reads as a separate flat sheet, not clouds in the lower atmosphere.
- Medium: small greenish-white elliptical blobs on the night surface (around x 910 y 912, x 1300 y 1025, x 1580 y 1045). They look like light leaks or smeared lights, not cities.
- Medium: no colour in the lower atmosphere; the sunrise reads as a cold white flare.
- Low: soft grey glow on the surface directly below the sun.

Verdict: BELOW.

Next change (scene): atmosphere model. Add the lower aerosol/ozone layering and stronger near-surface extinction so the sun path reddens, and set exposure for the limb (allow the sun disc alone to clip).

## R03: twilight gradient, restrained thin limb, no neon halo, no hard outline

Attributes:
- Twilight gradient: BELOW. Mostly blue haze over a thin pale pink band; the reference's broad warm-to-cool gradient is absent.
- Restrained thin limb: AT. The bright band is only a few pixels thick and mostly unclipped.
- No neon halo: AT. The blue haze is soft and dim (about RGB 22-60 above the limb); it is not neon.
- No hard outline: BELOW. Brightness drops from 255 to about 36 in 8 px at the planet edge (column x=1000, y 856 to 864), with a green-cyan fringe on the edge itself (about RGB 190,210,178). It reads as a drawn outline.

Defects:
- High: the hard, colour-fringed planet edge described above, visible along the whole arc.
- Medium: the limb clouds are a smeared, stretched sheet (left third of the frame) that looks like a projected texture.
- Medium: the gradient is short of warm colours, so the view reads as a desaturated night limb rather than twilight.
- Low: one isolated greenish spot on the night surface near x 720 y 1045.

Verdict: BELOW.

Next change (scene): the atmosphere change named for R02, and remove the shading discontinuity at the ground/atmosphere boundary (for example, by letting atmosphere density reach the surface instead of starting at a hard shell, or by stopping the surface material from contributing a rim term).

## R04: global cloud patterns, planetary staging, separate layers, consistent morphology, restrained optical depth

Attributes:
- Global cloud patterns: BELOW. Clouds are fragmented into isolated clumps over the Arabian Sea and a smeared white wash over India; no coherent system-scale pattern.
- Planetary staging: AT. Good framing of a quarter globe with limb, atmosphere rim and star field.
- Separate layers: BELOW. The clouds cast dark under-edges that make them look extruded from the surface (popcorn or embossed), not a separate thin layer above it.
- Consistent cloud morphology: BELOW. Soft, blurry, low-resolution blobs at the bottom left sit next to fine-scale flecks elsewhere; the textures disagree.
- Restrained optical depth: BELOW. Many clumps are fully opaque white with hard silhouettes.

Defects:
- High: blobby, cotton-wool clouds with dark extruded edges (bottom left and lower centre). This is the most obviously computer-generated detail in the set.
- Medium: the glint at the bottom centre again reads as a soft round lamp.
- Medium: the cloud texture over India is low resolution and smeared at this scale.
- Low: the star field is visible next to a sunlit planet, which a real exposure would not show. This is acceptable as a stylistic choice, but it adds to the rendered look.

Verdict: BELOW (below on four of five attributes).

Next change (scene): cloud data and material. Use a higher-resolution cloud map on a thin, partly transparent shell, or a shallow volume with density from that map, with soft shadows; drop displacement on the clouds.

## R05: night lights placed from data, restrained brightness, a composite and not a real-time view

Attributes:
- Night-light emission placed from data: AT. The Nile valley and delta, the Gulf coast, the Indo-Gangetic plain, the Indian coasts, eastern China and Japan are where the data puts them.
- Restrained brightness: AT. Few pixels clip (175 in the frame, mostly the Cairo/delta area); most lights are soft, warm points.
- Composite, not real-time: BELOW. The globe is lit as a physical night hemisphere with a sunlit crescent at the upper right, so it presents as a single real moment. The reference's composite character is explicit; ours is implicit and depends on the label.

Defects:
- Medium: night-side land is visibly lit in daylight colours. Africa and Arabia average about RGB 18,14,6, against 8,6,3 at the centre and near 0 for the ocean, and the brightest land is on the left limb, away from the sun. The ambient fill contradicts the crescent's light direction.
- Medium: because the oceans are pure black, the dimly lit land reads as cut-out shapes.
- Low: the Cairo/delta lights clip into a flat blob.
- Low: lights over the Indo-Gangetic plain are sparse dots where the data would suggest a denser continuous glow; this may be a resolution limit.

Verdict: NEAR.

Next change (scene): set the night-side ambient to zero, or make it a single weak moonlight from a stated direction, so the only light on the dark hemisphere is the emission and the sunlit crescent.

## R06: editorial separation of day and night in a constructed composite

Attributes:
- Editorial separation of day and night: AT. A clear, readable division runs through Libya/Egypt; day and night are unmistakable.
- Constructed composite, not a single photograph or exposure benchmark: AT. The near-straight terminator band and the simultaneous city lights read as constructed.

Defects:
- Medium: the night lights are flat cream fills with hard edges and no falloff. The Nile reads as a painted stroke, and the Arabian and Levant lights look like decals.
- Medium: a cold blue-grey tint lies across the desert in the transition band (x≈1100-1250). It looks like a colour grade, not twilight.
- Medium: night-side land still shows daylight albedo (brown Sudan and Arabia), which weakens the separation.
- Low: a blurred cloud blob sits at the bottom edge (around x 750-900).

160 samples against 48 samples: no visible difference at normal viewing or on zoomed crops. The mean absolute difference is 0.6 of 255 and the 99th percentile is 6; fine-detail noise measured in the same regions is equal within measurement (night region 12.3 against 12.4). Sample count is not the limiting factor in this view.

Verdict: NEAR. It is below on no attribute, but three medium defects keep it short of MEETS. Strictly by the definitions above it would qualify as MEETS; it is held at NEAR because the decal-like lights are the first thing a viewer's eye goes to on the night side.

Next change (scene): drive night emission from a higher-resolution radiance map with a soft falloff (no threshold mask), and remove the blue tint from the terminator blend.

## Cross-cutting answers

(a) Would a general viewer take any of the six for a photograph? R02, R03 and R05 could pass as photographs for a general viewer: dark frames with a limb or lights carry few tells at viewing size. R05 matters most, because it shows a cloud-free night hemisphere that cannot be photographed in one exposure. R05 needs the "rendered from satellite data, not a photograph" label most prominently, with R02 and R03 next. R01, R04 and R06 look rendered (glint disc, cotton clouds, decal lights), so they are less at risk of being mistaken for photographs but still need the label.

(b) At 1920x1080 on a phone: these vanish or fade: the coastline halo in R01, the salmon limb sliver in R01, the teal lakes, the small night-surface blobs in R02 and R03, the cloud-texture resolution over India in R04, the sparse Indo-Gangetic lights in R05, and any 48/160-sample difference in R06. These remain: the R01 and R04 glint discs, the cotton-wool clouds in R01 and R04, the clipped white horizon in R02, the hard fringed edge in R03 (it shrinks to a crisp line but stays), the lit night-side land in R05 and R06, the Nile stroke and decal lights in R06, and the lack of warm twilight colour in R02 and R03.

## Round 2 against round 1 (looked at after the verdicts above were written)

- R01: improved. The globe is larger and better framed, and the glint is less hot, but the glint is still a disc and cloud quality is unchanged.
- R02: much improved. Round 1 had no sun and a daylit, blue-washed foreground; round 2 has a proper edge-on sunrise, though it is still blown and colourless.
- R03: improved. Round 1 had a bright blue neon-like glow; round 2 is restrained, but it gained a hard fringed edge.
- R04: mixed. Round 1 clouds were overexposed white smears; round 2 clouds are less blown but now extruded and blobby.
- R05: essentially unchanged.
- R06: essentially unchanged; it is slightly cleaner at the limb.
