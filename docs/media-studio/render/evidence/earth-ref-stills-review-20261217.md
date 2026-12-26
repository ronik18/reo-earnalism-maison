# Earth flagship still plates against R01 to R06: independent picture review, 17 December 2026

Scope: six 1920x1080 stills of our render, judged against the private benchmark images R01 to R06 on the attributes named in the earth-flagship profile of `skills/earnalism-audiovisual/references/cinematic-standards.md`. I read each side-by-side pair and each full-resolution still, wrote the verdicts, and only then read the maker's notes in `docs/media-studio/render/README.md`. No reference or pair image is copied into the repository; the references are described in my own words.

## Verdicts

R01 BELOW, R02 BELOW, R03 BELOW, R04 BELOW, R05 COMPARABLE TO (on emission placement and restraint; tone and clipping flagged), R06 COMPARABLE TO (on day and night separation; one blend artefact flagged).

Defect count: 4 high, 9 medium, 7 low.

## R01 (globe geometry, geography, natural colour, cloud cover): BELOW

What I see. Geography is correct and not mirrored: north is up, Africa, Arabia, the Horn, India, Madagascar and the Caspian sit where they should. Colour is natural for ocean and vegetation. The limb is a thin blue edge, roughly 2 percent of the radius, which is plausible. The ocean glint is the problem: a hard white disc of about 40 px with a soft halo, sitting near the disc centre. A real sun glint on ocean at this distance is a small soft smear, not a flare-like disc. Its position near the centre means the Sun is almost behind the camera, which agrees with the evenly lit disc and absent terminator, so the lighting is consistent; the glint rendering is what is wrong. Clouds are patchy, hard-edged and almost pure white, with little internal structure; the reference has fine, varied swirls with grey in them. The Sahara is a strong yellow-orange, more saturated than the reference's tan. Poles carry no ice or cloud. A still cannot show globe stability.

Defects.
- High: blown glint disc reads as a lens flare or a hole in the ocean.
- Medium: clouds too white and blobby, no tonal range, no cloud shadow on ocean or land.
- Medium: desert saturation and the bright yellow cast.
- Low: globe fills about 58 percent of frame height and sits left; poles empty.

Smallest fix. Raise ocean roughness (about 0.05 to 0.12) and cut the specular strength so the glint peaks below clipping, then add any bloom in compositing, not in the material. Add a low-opacity grey to the cloud alpha (density remap so the cloud albedo tops out near 0.85 and has 3 to 4 tonal steps), and drop Sahara saturation by about 20 percent in a colour-correct node.

## R02 (edge-on sunrise, atmospheric layering, limb scale): BELOW

What I see. A curved horizon with one smooth blue glow, brightest in a white blob at the upper limb near the middle, fading to black over roughly 120 to 150 px. The reference is a razor-thin set of distinct bands (red-orange at the base, white, blue) with a clear Sun disc and a red glare. Ours has no Sun, no warm layer, no banding. The white blob has no visible source, so it reads as a hot spot, not a sunrise. The glow rises above the horizon more like fog than a thin shell: the horizon curvature implies a planet radius of about 4,600 px, so a 120 to 150 px glow is about 3 percent of the radius, roughly twice what the real atmosphere shows at this scale. The dark surface below the limb is lit blue yet carries heavy speckle grain. A few small orange city lights are fine and are on the unlit-looking land, but they are very small.

Defects.
- High: no Sun and no warm scattering, so the light direction cannot be read; the bright blob contradicts a sunrise that is not shown.
- Medium: glow about twice as thick as plausible, soft rather than layered.
- Medium: speckle grain across the surface (undersampling or noise texture).
- Low: lights barely visible.

Smallest fix. Place the Sun just behind the limb, add a small Sun disc plus bloom in compositing, and make the atmosphere density fall by height with a warm (orange to red) low band under the blue (a Rayleigh-weighted gradient, scale height cut by about half). Raise samples or add denoise; check the grain is not baked in a texture.

## R03 (twilight gradient, restrained thin limb, no neon halo): BELOW

What I see. Same recipe as R02 on a tilted limb: a cyan-white glow along the edge with a hot white patch, no orange-to-blue gradient, a milky grey-blue surface with visible grain. The reference's gradient runs from dark red through orange and white into a deep blue, in separate thin layers. Ours reads close to the neon halo the profile warns against: the rim is a saturated cyan band that glows evenly, and there is no hard outline but the glow is too bright for "restrained".

Defects.
- High: no twilight gradient at all; the attribute is missing.
- Medium: rim glow leans neon cyan and is too wide.
- Medium: milky, grainy surface.

Smallest fix. As R02, plus tune the limb colour: shift the lower band to warm and reduce the blue glow strength and radius; add a thin dark stratum between layers; lift contrast on the surface and remove grain.

## R04 (global cloud patterns, planetary staging, separate layers, restrained optical depth): BELOW

What I see. The framing is the strongest of the set: the Gulf, Oman, Iran relief, the Indian west coast and the south tip all look right, the land texture is sharp, the limb is thin and the star field is faint. The clouds are the weak part. Big masses are blown to pure white, smeared and soft, like cotton or motion blur, with no fine streaks or shadow, and the optical depth is not restrained: the land and sea under them vanish. A glint hot spot sits at the bottom left edge. The reference clouds are crisp, thin and wispy, and the surface shows through. Ocean carries faint speckle. A still shows layers only weakly, and no parallax between cloud shell and surface.

Defects.
- High: overexposed, smeared clouds that read as paint and hide the land.
- Medium: no cloud shadow, so no separation between cloud and surface layers.
- Low: stars nearly invisible; glint hot spot at the frame edge.

Smallest fix. Lower cloud density and albedo, add a threshold plus thin-edge falloff in the cloud texture, add cloud shadow on the surface layer, and render the shell at higher resolution (at least 8k, or a detail noise on top of the 3840 px source). Offset the cloud shell by a small height so parallax can show in motion.

## R05 (night-light emission placed from data, restrained, a composite): COMPARABLE TO

What I see. Lights follow the data: dense along the Nile, the Gulf, India, east China and the Siberian cities, sparse over the Himalaya and the Sahara, and none over ocean. The sunlit crescent at the upper right agrees with a Sun behind and to the upper right, and the lights near that limb are in twilight, which is physically fine. The warm cream tint is restrained, and the dark side has faint land albedo. The reference is a flat map, so only emission placement and restraint can be compared: ours is at least equal there. Weaker points: the Nile and a few coast lines clip to flat cream, so the brightest areas lose detail; the lights are warm where the reference is cool white-blue; land and ocean on the night side are close to the same black, and the globe sits left and slightly high, with a crescent that has a small hard white hot spot at the top.

Defects.
- Medium: clipped highlights on the Nile, the Gulf and Chinese coast.
- Low: warm tint, weak land separation, hot spot on the crescent.

Smallest fix. Compress the emission with a soft roll-off (a filmic highlight curve or an emission strength cut of about 30 percent), and lift night-side land by a few percent so the continents separate.

## R06 (editorial day and night separation in a constructed composite): COMPARABLE TO

What I see. The day and night halves are clearly separated, with the lights only on the dark side, and no lights on the day side. Europe, Iberia, Italy, the Nile and the Red Sea are in the right places. The terminator is a soft gradient, which is correct for a sphere; the reference uses a harder editorial line, and "editorial" does not require a hard line, so I do not count the softness as a failure. Defects: just left of the terminator over the Sahara there is a teal-blue mottled patch, which looks like a blend of day and night textures or noise, and which a lay viewer will read as a stain on the desert. The day side is washed, with a green-yellow cast over the Libyan land and a veil over Europe that hides coast and relief. The cloud blob at the bottom edge is soft and out of focus. Night lights in Europe are sparse next to the reference's dense lights.

Defects.
- High: mottled teal patch at the terminator on the Sahara.
- Medium: washed, hazy day side, with Europe muddy.
- Low: soft cloud blob at the bottom edge; sparse European lights; clipped Nile lights.

Smallest fix. Find where the night map's albedo or noise is multiplied into the day texture across the terminator (blend by a smoothstep on the Sun-facing term, not a mix of both albedos) and remove it; reduce atmospheric haze on the day side and pull the yellow-green cast in colour correction.

## Where I differ from the maker

- R01, R02, R03 and R06: the maker also says BELOW for R06. I put R06 at COMPARABLE, because the attribute is separation of day and night in a composite, which is met; the maker's reasons (soft terminator, lights at the frame edge) are not faults in my reading, since lights fill about the right 40 percent of the frame. The yellow wash I agree with.
- R04: the maker says "AT, slightly below". I say BELOW. Blown, smeared clouds that hide the land are a gate-level visual defect in my reading, and the maker does not mention the smearing or the loss of surface.
- R05: the maker says "AT on restraint, BELOW on tone". I agree on restraint and score the attribute (emission from data, restrained) as COMPARABLE; I add that the clipped highlights are medium, which the maker did not list.
- The maker does not mention the speckle grain visible on the ocean and dark surface in R02, R03 and R04, the unsourced hot spot in R02 and R03, or the teal patch in R06. I count these.
- R01 globe size (58 percent against 85 percent): a composition point, not an attribute failure; it matters only if the plate is meant to fill the frame.
- The maker's note that R02 shows "cloud shadows on the dark ground": I read these as dark cloud shapes under a blue wash, not shadows.

## Overall

Usable now as a still plate under vector overlays: R04 (as a land and coast plate, if the white cloud mass is lowered or masked out of the label area) and R05 and R06 (night and terminator, with the R06 patch fixed or cropped). R01 is usable only after the glint is lowered, and then only as a distant orientation plate. R02 and R03 are not usable: they claim sunrise and twilight and show neither.

Three corrections, in order of effect:
1. Build a real Sun and atmosphere: place the Sun, add a disc and bloom in compositing, give the atmosphere a height-dependent colour (warm lower band, blue above, thin), cut the glow thickness, and drop the unsourced hot spots. This fixes R02 and R03 and the R01 glint.
2. Rebuild the clouds: lower the density and albedo, add thin edges and fine detail, cast shadows on the surface, and use a higher-resolution source. This fixes R04 and R01 and the haze in R06.
3. Remove the speckle grain and the terminator blend patch, and roll off the highlights: more samples or denoise, a smoothstep terminator blend, a filmic curve on emission and glint. This fixes R06, R05 and the grain in R02 to R04.

## What this review cannot establish

- Motion, flicker, stability over time, or rotation smoothness: stills only. Globe stability in R01 and layered parallax in R04 need decoded footage.
- Colour on other displays, or after any grade or compression; I judged one rendering on one screen.
- Rights, licence clearance and provenance of the references or maps.
- Fine accuracy of geography beyond the visible placement of major coasts; I did not overlay the data.
- The grain: I cannot tell from stills whether it comes from low sampling or a texture.
- Any pass or hold decision: this is a picture opinion, not acceptance, and the owner's gates are untouched.

## Principal's note (2026-12-17T05:35Z)

The count line above says 4 high defects; the per-view sections list five (R01 glint, R02 no Sun or warm scattering, R03 no twilight gradient, R04 blown clouds, R06 blend patch at the terminator). Five is the figure used. Disposition: the review is accepted. The set is not at reference level: R01 to R04 are BELOW; R05 and R06 are rated COMPARABLE by this reviewer and R06 BELOW by the maker, so R06 is treated as not yet passed until its patch is fixed and it is looked at again. No still from this round is accepted for the film. A correction round follows; its stills get a fresh independent comparison.
