Independent review of correction round 5 stills and the first cloud-free plates, 17 December 2026. Static stills only. Judged by a model reviewer, not by the owner or an audience.

# Earth reference stills, correction round 5, and plates PL-3, PL-4, PL-5, PL-6, PL-12: independent review

Scope: six stills (1920x1080 PNG, scratch `render/final5/ref-r01_0001.png` to `ref-r06_0001.png`; surface pass, then the spectral atmosphere pass with multiple scattering in `docs/media-studio/render/atmosphere_pass.py`, AgX), each judged against its private reference (R01 to R06) on the attributes in requirements R-ref-R01 to R-ref-R06 of `production/audiovisual/earth-stops/prove/contract-v1.json`; and five cloud-free plates (scratch `render/plates1/pl-03_0001.png`, `pl-04`, `pl-05`, `pl-06`, `pl-12`), judged against their rows in `docs/media-studio/flagship/earth-stops/direction-manifest-v4.md` (PL-3, PL-4, PL-5, PL-6, PL-12) and the shot files `docs/media-studio/render/shots/pl-0*.json`, `pl-12.json`. References are named here only by id. Side-by-side pairs (reference scaled to 1080 high beside the still) were made in scratch `compare/round5/` only; nothing from the reference pack is in the repository. Every still and plate was looked at whole and in 100 per cent crops, limbs and dark areas also at 3 to 12 times gain; the round-4 stills in `render/final4/` were measured the same way for comparison. Each still is one frame; "frame" below means that PNG.

Method, as in round 4: 8-bit sRGB values from the PNGs; "clipped" means at least one channel at 250 or more; luminance is Rec. 709 weights; R02 at 0.505 km/px at the horizon (85 mm, about 400 km altitude). The maker's notes were read as claims; every figure below is my own measurement unless it says otherwise.

Not checked: motion, flicker, cloud movement (an R04 attribute), a calibrated or HDR display, audio, the edit, the claim ledger, the rights record of the datasets. The cloud layer is still an estimate this round and a real NASA cloud map is due next round; I record the cloud defects I see but do not argue the estimate.

Scale (same as round 4): MEETS = at or above on every attribute and no high defect; NEAR = below on at most one attribute and no high defect; BELOW = anything else.

## 1. Verdicts

| View | Verdict | Reason in one line | Premium documentary as it is? |
|---|---|---|---|
| R01 | BELOW | Geometry and geography at the reference; natural colour fell below (milky pale-blue ocean, blue-tinted forests under a heavier veil) and cloud coverage is still below (thin isolated puffs, no polar cloud, no sea ice) | No |
| R02 | NEAR | Sun now on the horizon and off-centre, lavender gone; but the Sun is a hard white semicircle with a straight bottom, not a reddened flattened disc, and the surface is still near black | No |
| R03 | NEAR | Thin restrained limb, now near-neutral above the orange; the twilight gradient is still short (warm part 11 to 12 rows) and the surface below is near black | No |
| R04 | BELOW | Clouds, the defining attribute, went from cut-out shapes to blurred cotton puffs; ocean flat; a grey sun-glint blob cut by the frame bottom | No |
| R05 | MEETS | Lights from data, restrained (0 clipped); night floor added and the left limb now separable; crescent near-neutral | Only after a motion check, and labelled as a composite |
| R06 | MEETS | Clean day/night separation; confetti and cream tint gone; Atlas clouds are blurred puffs with offset shadows and the bottom-edge blob remains | Yes under an overlay after a motion check; not as a full-frame plate until the bottom-edge blob is framed out |

R01 moves down from NEAR: the colour attribute it held in round 4 is now below.

## 2. Defects per view

### R01 (globe geometry, geography, natural surface colour, cloud coverage)

Attributes: geometry AT (circle fit centre (966.3, 538.6), radius 441.2 px); geography AT (north up, Africa, Arabia, Madagascar placed correctly); natural surface colour BELOW; cloud coverage BELOW. 0 clipped pixels, maximum luminance 202.9.

1. Medium. Milky pale-blue ocean. Open ocean mean (58.8, 86.4, 119.7) in round 5 against (45, 67, 93) in round 4; the reference's ocean reads about (42, 52, 64), dark and slate. Centre ocean (43, 74, 116). The whole disc looks seen through frosted glass. Attribute: natural surface colour.
2. Medium. Land blue-tinted: Central Africa box (x 740 to 820, y 640 to 700) is (61, 85, 109), blue above green, saturation 0.447 coming from the blue cast, not from green; Arabia saturation 0.126. The forests read blue-grey, not green. Attribute: natural surface colour.
3. Medium. Cloud cover thin and without structure: in the Indian Ocean box (x 1000 to 1340, y 560 to 960) the share of pixels above luminance 120 is 0.157 (round 4 0.259); what is left is isolated soft cotton blobs with no frontal bands, no cirrus, no ITCZ line; no polar cloud at the top limb. Confetti gone. Attribute: cloud coverage (estimate; not argued).
4. Medium. No sea ice; the Arctic at the top limb is open dark sea. Attribute: geography/natural colour. Data limit.
5. Low. Rim at the top limb: largest one-pixel step at x 965 is 43.3 levels (round 4 55.7). Still reads as a drawn ring at 100 per cent.

### R02 (edge-on sunrise, layering and limb scale; light direction, scattering and thickness)

Attributes: limb scale AT (visible band rows 523 to 687 at x 960, about 83 km); layering AT (brightest stratum (232, 239, 249), blue/red 1.07 to 1.12, near-neutral); light direction AT; edge-on sunrise BELOW (closer than round 4). Symmetry broken (columns 300 and 1620 differ by 2.03 levels on average).

1. Medium. The Sun is on the horizon and off-centre (white core rows 644 to 674, columns 1236 to 1281), but it is a hard-edged white semicircle with a straight bottom edge: not reddened, not flattened by refraction, no limb darkening, so it reads as a disc cut by a horizontal line. An orange glow spreads below the horizon and a dim maroon halo sits above it ((31, 9, 1) at y 500). The reference shows a reddened, flattened disc with red glare. Attribute: edge-on sunrise.
2. Medium. Surface below the horizon near digital black: mean (1.6, 1.3, 0.5), maximum 8 over the lower frame, with only faint blurred blobs at high gain. No cloud tops or under-glow. Reads as a graphic.
3. Low. Red channel clipped in the orange-red stratum: 28,542 px (round 4 28,614).
4. Low. Maroon halo above the Sun (y 450 to 600 around x 1260) is a dull brown-red, not glare; it dirties the dark sky beside the Sun.

### R03 (twilight gradient; restrained thin limb, no neon halo or hard outline)

Attributes: restrained thin limb AT; no neon halo AT (maximum luminance 231.5, 625 px clipped); no hard outline at the top AT; twilight gradient BELOW. The frame is now rolled: the horizon runs from lower left to upper right (x 300 at rows 855 to 866, x 1700 at rows 662 to 672).

1. Medium. Twilight gradient short: the warm part is 11 to 12 rows (x 300: rows 855 to 866; x 1000: 726 to 737; x 1700: 662 to 672), about 10 km. Above it the stratum is now near-neutral ((226, 232, 243), blue/red 1.08, 1.15 at x 300), so the lavender is gone, but there is still no broad yellow-orange troposphere and no cloud silhouettes. Attribute: twilight gradient.
2. Medium. Surface below the limb near black: box x 1200 to 1900, y 800 to 1080 maximum 14, mean (5.2, 4.6, 3.7). At 12 times gain faint cloud structure shows, with 8-bit contouring; at normal viewing the lower frame is black.
3. Low. Planet edge still a saturated line: (169, 51, 0) to (46, 14, 16) within 3 px; the blue channel is 0 along the orange line. A dark sliver breaks the line at x 1290 to 1320, y 691 to 694.
4. Low. 625 pixels clipped along the brightest part of the band.

### R04 (global cloud patterns and planetary staging; separate layers, consistent morphology, restrained optical depth)

Attributes: global cloud patterns BELOW; planetary staging AT; separate layers AT; consistent morphology AT for a still; restrained optical depth AT (cloud top 5 per cent (182.8, 184.5, 187.4), blue/red 1.025: neutral).

1. High. Clouds read as blurred cotton puffs: ocean-to-cloud rise (luminance 75 to 155) median 10 px, p25 6, p75 33.5, n = 59 (round 4 4 / 6 / 15.5). The cut-out edge became a soft smear with no internal shading, no cloud streets, cirrus or fronts; at 100 per cent they look out of focus against a sharp ocean and coast. Attribute: global cloud patterns (estimate; not argued, but the look is recorded).
2. Medium. Flat ocean: mean (37, 65, 104), luminance standard deviation 0.92; no colour variation.
3. Medium. A broad grey-white sun-glint hotspot at x 600 to 800, y 1000 to 1080, maximum (192, 193, 196), cut by the frame bottom: it reads as a smudge on the lens, not a specular sheen, and the bottom edge slices it.
4. Low. Stars beside a sunlit planet at day exposure (the reference also shows stars).

### R05 (night lights from data, restrained; a composite)

Attributes: placement AT; restraint ABOVE (0 clipped, p99.9 luminance 164.9); composite AT. The left limb is now separable from space at row 540; the crescent is near-neutral ((138, 162, 197) at the edge, (174, 170, 182) inside), no longer red under blue.

1. Low. The night side reads as a dimmed day map: Sahara and Arabia land box (14.8, 10.2, 2.8), brown, where the sea is (0.3, 0.2, 0.2). The reference's night side is a dark blue-violet; here the desert shows as a dim brown day picture.
2. Low. Grey clouds show on the night side ((13.4, 13.0, 12.3)) and dim and blur the lights beneath them; in a night composite they read as smoke.
3. Low. DMSP-era night data. Data limit.

### R06 (editorial separation of day and night in a constructed composite)

Attributes: separation AT (terminator at row 700 smooth); constructed composite AT. Atlantic nearly cloud-free, ocean (44, 67, 99); Atlas cloud top 3 per cent (149, 150, 154), blue/red 1.033: neutral.

1. Medium. Atlas clouds (x 600 to 800, y 580 to 720) are blurred puffs, softer than the terrain under them, with dark shadows offset beside them: at 100 per cent they read as smudges laid on a sharp map.
2. Low. The blurred cloud blob at the bottom edge (x 650 to 780, y 1030 to 1080, (121, 120, 122)), noted since round 2, is still there.
3. Low. Night floor reads as a dimmed day map: (10.5, 6.7, 2.4) at x 1500 to 1560, y 880 to 940 (land brown), eastern Mediterranean about 1. Same as R05 defect 1.

## 3. Round-4 defects, by what I see and measure

| Round-4 defect | Status | Evidence |
|---|---|---|
| R01-1 cloud structure, polar cloud (M) | Partly | Confetti gone; isolated soft blobs, coverage 0.157 (0.259); no polar cloud |
| R01-2 no sea ice (M) | Unchanged | Open Arctic at top limb |
| R01-3 blue-grey veil (L) | Worse | Ocean (58.8, 86.4, 119.7) from (45, 67, 93); Central Africa (61, 85, 109) from (59, 75, 88); now counted as medium defects R01-1 and R01-2 |
| R01-4 limb rim 55.7 levels (L) | Partly | 43.3 levels |
| R01-5 warm clouds (L) | Fixed | Top 5 per cent (199.6, 199.9, 198.2), neutral |
| R02-1 not a sunrise (M) | Partly | Sun on the horizon at x 1236 to 1281; hard white semicircle, not reddened |
| R02-2 lavender stratum (M) | Fixed | (232, 239, 249), blue/red 1.07 to 1.12 |
| R02-3 surface digital black (M) | Unchanged in effect | Mean (1.6, 1.3, 0.5), maximum 8 |
| R02-4 red clipped (L) | Unchanged | 28,542 (28,614) |
| R02-5 mirror symmetry (L) | Fixed | Columns 300 and 1620 differ by 2.03 on average; Sun off-centre |
| R03-1 twilight gradient short (M) | Unchanged | Warm part 11 to 12 rows; lavender above it fixed |
| R03-2 black surface, no cloud tops (M) | Partly | Maximum 14, faint cloud structure only at 12 times gain |
| R03-3 saturated red edge line (L) | Unchanged | Blue 0 along the line; dark sliver x 1290 to 1320 |
| R04-1 cut-out clouds (H) | Partly | Cut-out became blur (edge rise median 10 px, from 6); still high |
| R04-2 flat ocean (M) | Unchanged | s.d. 0.92 |
| R04-3 beige clouds (M) | Fixed | Blue/red 1.025 |
| R04-4 invented stars (L) | Unchanged | Stars present |
| R05-1 glow merges city chains (L) | Not re-measured | Lights look the same in kind at 100 per cent; not counted |
| R05-2 DMSP data (L) | Unchanged | Data |
| R05-3 black night hemisphere (L) | Fixed | Night floor; left limb separable at row 540 (new defect R05-1 from the floor's colour) |
| R06-1 confetti (M) | Fixed | Atlantic nearly cloud-free |
| R06-2 cream clouds (L) | Fixed | Blue/red 1.033 |
| R06-3 black night side (L) | Fixed | Floor (10.5, 6.7, 2.4) on land |
| R06-4 limb mauve and firm (L) | Partly | (152, 159, 172) at x 500, less mauve |
| R06-5 bottom-edge blob (L) | Unchanged | x 650 to 780, y 1030 to 1080 |

Count: 9 fixed, 7 partly, 7 unchanged, 1 worse, 1 not re-measured. The one round-4 high (R04-1) is partly fixed and still high.

## 4. Better and worse since round 4

Better:
- The spectral pass with multiple scattering removed the lavender (R02, R03) and the mauve limb tints; clouds are neutral white everywhere (R01, R04, R06).
- R02 has its Sun on the horizon and is no longer symmetric.
- R05 and R06 night sides have a floor; R05's left limb can be told from space.
- The R06 confetti is gone.

Worse or new tells:
- A heavier milky veil over R01 (and all five plates): pale-blue ocean, blue forests. R01 drops from NEAR to BELOW on it.
- Clouds now blurred rather than cut out (R04, R06 Atlas): the edges went soft without gaining structure, and they look out of focus against a sharp surface.
- The night floor shows the day map dimmed (brown desert at night) rather than a night surface.
- R02's Sun is an unreddened white semicircle with a straight bottom; R04 has a lens-smudge sun glint cut by the frame bottom.

## 5. What limits them now, and the three changes that would lift the most views

What limits them, in order: (1) the cloud layer (R04 high, R01 and R06 medium); (2) the veil on day-side surface colour (R01 and every plate); (3) the dark and night surfaces (R02, R03 below the limb; R05, R06 night side as a dimmed day map).

Three changes, most lift first:
1. The real cloud layer due next round, rendered with cloud-edge sharpness matching the surface (no blur past the source texel) and at least 8k, with polar cloud and a sea-ice map for the same month. Lifts R04 (high), R01 and R06; nothing else moves R04.
2. Reduce the aerosol or haze term of the atmosphere pass over the disc, or composite it so the day-side ocean returns to slate (target near (42, 52, 64) at the disc centre in R01) and forests to green above blue, while keeping the limb. Lifts R01 back to its round-4 colour and all five plates with it.
3. Dark-surface dressing: R02 and R03, a low cloud shell lit through the pass so tops silhouette against the orange layer and the lower frame is not black; R02, a Sun disc attenuated and flattened by the pass's own transmittance and refraction so its lower part reddens; R05 and R06, a night floor tinted toward blue-violet with clouds dark, not a dimmed day map. Lifts R02 and R03 to MEETS candidates and clears the R05/R06 lows.

## 6. Plates (cloud-free)

All five are 1920x1080, not the 3840x2160 the manifest plans for stills; all have 0 clipped pixels; all carry the same milky veil as R01 (pale-blue ocean, blue-tinted land). Geography and geometry are at the level; surface colour is below R01's reference level on every plate.

| Plate | Usable as a still base? | Geography and lighting | At reference level? |
|---|---|---|---|
| PL-3 | Yes, with named fix: the equator lies in the caption zone (reframe or crop for shots 08 and 54), and the veil | Disc x 445 to 1474, y 28 to 1054 (95 per cent of frame height); north up; Europe, Africa, Atlantic correct; no pole pinch; Sun behind camera, evenly lit | Geometry yes; colour no (Atlantic (47, 80, 122), central Europe (67, 94, 107), blue above green) |
| PL-4 | Yes | Centred on 0N 0E; lit from the left; the right limb darkens with the terminator at the limb (x about 1400), which agrees with the Sun 40 degrees left | Geometry yes; colour no (Congo (43, 70, 94), blue-tinted); ocean flat |
| PL-5 | Yes (credit the lightened night side) | Vertical terminator at x 930 to 960, Sun 90 degrees right; India, Arabia, East Africa placed correctly; the lightened night side shows them in dim day colours; night sea 0 | Geometry yes; colour no; haze edge is a straight vertical line |
| PL-6 | No, as rendered (fix: a night-side floor or a dim disc so the whole rim shows) | Orientation correct: UK at 6 o'clock, Canada left, Siberia right, no pole pinch; subsolar latitude puts the upper globe on the night side at floor 0 | No: the visible shape is a flattened, cut-off dome |
| PL-12 | Yes | Globe 246x260 px (24 per cent of frame height) at (969, 545); north up; lit from the right; left limb dark; the 6.6 R ring (about plus or minus 860 by 493 px) fits the frame | Geometry yes; small and soft at 4 times; colour no |

Plate defects:

- PL-all-1. Medium. Resolution 1920x1080 against the planned 3840x2160 for stills (manifest stills note). Every plate.
- PL-all-2. Medium. Same veil as R01: pale-blue oceans and blue-tinted land on all five (values in the table).
- PL-3-1. Medium. The equator lies at y about 975 to 990 (Gulf of Guinea coast y 930 to 960, Lake Victoria at (1100, 975)), inside the caption zone (y 929 on). Shot 08's equator arrow and shot 54's push toward the equator would put the subject under the captions.
- PL-4-1. Low. Flat ocean: runs of 127 px at one value.
- PL-5-1. Low. The haze on the lit side ends in a straight vertical line at the terminator, ramping up from x about 950; at 100 per cent it reads as an edge.
- PL-6-1. High. The upper part of the globe, y 45 to about 270, is unlit night side at floor 0; across columns the top of the visible shape sits at y about 269 to 392 where the circle puts it at y 45. The globe reads as a flattened dome, and the rim the plan's bulge outlines need (shots 43, 45, 46, 57) is invisible on its top half.
- PL-6-2. Low. One-level banding on the ocean: whole rows identical, steps about every 13 rows. Arctic open sea, no ice.
- PL-12-1. Low. Soft at 4 times; the globe has little surface detail at 246 px.

## 7. Which views and plates may be used now

- R05: plate and base, labelled as a composite from satellite data, after a motion and flicker check.
- R06: base under a day/night or terminator diagram after a motion check; as a full-frame plate only with the bottom edge framed out.
- R03: base under an atmosphere-thickness diagram, labels claiming only what is shown; not a standalone plate.
- R02: base for a "the atmosphere is this thin" overlay at most; not the sunrise plate.
- R01: base under small diagram overlays only; not a held hero plate (veil, thin clouds, open Arctic). Below round 4 for this use.
- R04: not to be used.
- PL-3: base for shots 08 and 54 only after reframing so the equator sits above y 929.
- PL-4: base for shots 15 and 16.
- PL-5: base for shots 18, 19 and 36, with the lightened night side credited.
- PL-6: not to be used for shots 42, 43, 45, 46, 57 until the whole rim shows.
- PL-12: base for shots 49 and 50.
All plates: as bases under diagrams, not as held hero plates, until the veil is reduced and they are rendered at the planned size.

## 8. What I could not judge

Motion, flicker and frame-to-frame stability; cloud movement (R04 attribute); how the views and plates sit in the cut with narration and overlays; a calibrated SDR or HDR display or a television at distance; the scattering coefficients against the cited papers; the rights record of the datasets; whether the plates' framing matches the overlays planned on them beyond the caption-zone and rim checks above.

## Counts

High 2, medium 14, low 15. Views: high 1, medium 11, low 11 (R01 0/4/1, R02 0/2/2, R03 0/2/2, R04 1/2/1, R05 0/0/3, R06 0/1/2). Plates: high 1, medium 3, low 4 (all 0/2/0, PL-3 0/1/0, PL-4 0/0/1, PL-5 0/0/1, PL-6 1/0/1, PL-12 0/0/1). Round 4: 1 high, 10 medium, 14 low.
