# Real NASA photographs as an alternative for the limb shots: evaluation, 17 December 2026

Status: EVALUATION ONLY. Nothing here is adopted, cleared or used in the film. Written by a worker on a cheaper model
for root under the owner's instruction of 17 December 2026 ("evaluate legally cleared alternatives or scientifically
faithful shot redesigns that meet or exceed the existing quality contract"); filed by root at 2026-12-17T21:36:59Z with the worker's
wording kept, except that phrases describing the private reference images were removed. Root's own check: the five
downloaded files exist in the session's scratch store with the byte lengths below; root viewed the side-by-sides and
cut three 1920x1080 framings of iss071e067117 and of iss070e073828 (crop and downscale only) for an independent
review, which is recorded separately. Use of any of these photographs in the film is the owner's decision; an
adopted photograph gets a row in `assets.json` with its own verification first.

---

IMPORTANT DEVIATION. Wikimedia answered HTTP 429 on the very first request to commons.wikimedia.org and on the first to
en.wikipedia.org (shared egress IP, message "Too many requests"). Per the rules both hosts were stopped. So NO Commons file page,
NO Commons licence tag and NO Commons API sha1 was read. Everything below comes from NASA's own site (www.nasa.gov WordPress
REST API and its pages/uploads; science.nasa.gov was used only for one search page). Commons sha1 comparison: NOT DONE.

## Usage conditions as read (https://www.nasa.gov/nasa-brand-center/images-and-media/ , fetched today)
- "NASA content ... generally are not subject to copyright in the United States."
- "NASA content used in a factual manner that does not imply endorsement may be used without needing explicit permission. NASA should be acknowledged as the source of the material."
- "NASA occasionally uses copyright-protected material of third parties with permission ... Those images will be marked identified as copyright protected with the name of the copyright holder."
- "The NASA Insignia, Logotype, identifiers, and imagery are not in the public domain."
- Commercial: "NASA imagery can be generally used editorially within published works that are not promotional in nature. If the NASA material is to be used for commercial purposes, including advertisements, it must not explicitly or implicitly convey NASA's endorsement..."
- Identifiable persons: none of the candidates below shows a person or logo (visually checked at 768 px; not at full size).
Use outside the United States, and whether a monetised YouTube film counts as "commercial", is a lawyer's question. No guarantee given.

## Candidates (all downloaded or listed from www.nasa.gov; scratch dirs under /tmp/claude-0/s/225564268549/scratchpad/limbphotos/<name>/)
Dimensions, bytes, sha256 measured from the downloaded file. "Page credit" is quoted from the NASA page.

| id | need | NASA page | date | page credit (quoted) | px | bytes | sha256 |
|---|---|---|---|---|---|---|---|
| iss068e051172 | R03 | article https://www.nasa.gov/image-article/soft-hues-of-an-orbital-sunrise-above-the-pacific-ocean/ ; file record https://www.nasa.gov/image-detail/gmt041_ehdc1_7548-3/ (media id 930575; upload 2025/12/iss068e051172.jpg) | 2023-02-10 | Article byline "NASA"; text "iss068e051172 (Feb. 10, 2023) ... orbital sunrise ... cloud tops above the Pacific Ocean northeast of New Zealand". The 4928 px file's own record shows NO "Image Credit" line. | 4928x2768 | 917405 | 57d74928be6913a2ab28428d2f7e06e962dbea51e231fc72b5021a787ee52d45 |
| iss071e067117 | R03 | https://www.nasa.gov/image-detail/iss071e067117/ (media 660987) | 2024-05-08 | "Image Credit NASA", "Size 8256x5504px" | 8256x5504 | 1729636 | cd0151a9bc2e1184edf993e7f7913b74068b927ec8570626a2fd0ba2fef2a9dd |
| iss070e073828 | R02 | https://www.nasa.gov/image-detail/iss070e073828/ (media 596581) | 2024-01-18 | "Image Credit NASA", "Size 5568x3712px" | 5568x3712 | 1016885 | d293b55199b5203777081aa2c02641de62010d415a4a9551e6e184627a27d832 |
| iss074e0779393 | R02 | https://www.nasa.gov/image-detail/iss074e0779393/ and image-article/good-morning-earth/ | 2026-06-26 | "Image Credit NASA/Chris Williams" (a NASA astronaut; named individual, see below) | 8256x5504 | 981356 | af4b4151e15da37209b25874792cddfb9f16aafb43465f5994604025cece3479 |
| AS17-148-22727 (Apollo 17) | R04 | https://www.nasa.gov/image-detail/image-of-earth-13-apollo-17-blue-marble-photo-dec-7-1972-as17-148-22727/ (media 629115) | 1972-12-07 | Page text: "The famous Blue Marble image taken by Apollo 17 astronauts". No credit field. | 4579x4579 | 1915552 | cb4c3d2da98ee72130ebfd2ea472fc84ede6726002c2a8c9cabd86e4deea9f0f |

Not downloaded, listed only (all www.nasa.gov, 5568 or 8256 wide, ISS, captions "The last rays of an orbital sunset ..."): iss071e547275 (R02, 4928x2768, red sun), iss071e091223 (R02, 8256, blue-white sun), iss071e553274 (R03-like but station structure in frame: reject), iss068e054893/5/6 (only 1041x585 on nasa.gov: too small), iss069e025337/45 (1041 px: too small), iss072e978997 "Moonlight and Our Atmosphere" (4928x2768, sunset limb with Moon; not evaluated visually).
Rejected as NOT CLEAR: iss073e1198989 (LMC over airglow): its page names JAXA / Kimiya Yui ("for-jaxa" in the slug) = non-NASA credit line. Not used.
Sha1 vs Commons API: not available (Commons 429). Flickr-named uploads on nasa.gov (e.g. 53718923384_92bd85b116_o.jpg) are the same photos as the iss0xx ids (iss071e067117 preview was byte-identical in size to the Flickr-named one at w=768); not compared at full size.
Cloud alternatives seen but not downloaded: DSCOVR EPIC "earth_dscovr_epic.jpg" 1920x1080 (too small for 4K disc); "Earth" 8000x8000 Blue Marble montage (media 511197) = a composite built from satellite data, NOT a photograph; do not present as one.

## Measured suitability (native pixels, no upscaling unless stated)
Largest native 16:9 crop and scale factor needed to fill 3840x2160 (<=1 none; limit 1.5):
- iss068e051172: 4921x2768 whole frame, factor 0.78 for 4K (0.39 for 1080p). Drift room at 1:1 4K: only 1081 px horizontally, none vertically (frame is already 16:9). A 4.8 s drift of 5 % costs ~1.05x scale: OK. Content: troposphere orange, white stratosphere band, blue upper air, cloud tops below: the full layer sequence of R03, but it is a high-oblique view down onto cloud tops, not a thin edge-on limb. 15.7 % of pixels clipped (>=250) in the glow. No labels or watermark visible. Mean horizontal gradient in sky 0.196 (some noise/JPEG texture; no blocks seen at 768 px preview; full-size block inspection NOT done).
- iss071e067117: 8256x4644 max crop, 4K factor 0.47. 4K window at 1:1 (3840x2160) leaves 4416 px horizontal and 3344 px vertical drift room. Content: very thin limb band (rows 51-57 % of height) in a black frame, orange base, white, blue; layers are only ~326 px thick at native, so at 4K 1:1 the band is a thin line. Can be zoomed 1.5x (window 2560 px) to ~490 px band. Low noise (0.027), 0.3 % clipped.
- iss070e073828: 5568x3132 max crop, 4K factor 0.69; 4K 1:1 window leaves 1728 px horizontal drift. Band 500 px thick, red Sun on horizon with a red ghost flare above (lens artefact), white/blue band. Closest in look to R02. Noise 0.306 (visible grain in the black). 1.9 % clipped.
- iss074e0779393: 8256x4644 max crop, 4K factor 0.47; 4K 1:1 window leaves ample drift. Content: a 400 mm view dominated by a blown-out orange sunburst (11.4 % clipped) with a thin layered limb through it: NOT the R02 composition. Usable only as a different, bolder shot.
- AS17-148-22727: 4579 square; a 16:9 crop is 4579x2576, factor 0.84 for 4K. Whole disc fits 2160 px with factor 0.47 (full frame is square: disc on 16:9 needs pillar/black sides; not a close cloud view like R04). Clouds read at global scale only; Antarctica/Africa/Arabia, South at top; a recognisable "Blue Marble".
JPEG: all NASA uploads share one quantisation table (mean luminance q-step 12.4, i.e. re-encoded by the site, ~1 MB for 8256 px). Fine detail in clouds/limb is probably softened versus the original. NASA originals (eol.jsc.nasa.gov etc.) are on hosts outside the allowed list and were NOT compared.
Side-by-sides (private reference left, 480 px high): limbphotos/_pages/sbs_R03.jpg (ref | iss068e051172 | iss071e067117 crop), sbs_R02.jpg (ref | iss070e073828 | iss074e0779393), sbs_R04.jpg (ref | AS17). Scratch only (they contain the private reference and are not in this repository).

## Ranking
R03 (layered twilight limb): 1) iss068e051172 (visually the full orange/white/blue layering, 4K without upscale; weaknesses: oblique view not a limb, provenance of the 4928 px file is only by filename and article id; I compared it to the article's 1041 px iss068e051172.jpg: mean abs diff 1.3/255 after downscale, i.e. the same picture, but the 1041 px upload is NASA-article-attached and the 4928 px one's record has no credit line); 2) iss071e067117 (clean NASA credit, huge, but thin band).
R02 (sunrise limb with Sun on horizon): 1) iss070e073828 (matches the composition and red Sun; 4K without upscale; some grain); 2) iss074e0779393 (bold and different; Sun is blown out; NASA/named astronaut credit). Option not downloaded: iss071e547275 (4928x2768, small red Sun on a bright limb, 16:9).
R04: 1) AS17-148-22727 only as a "real Earth, whole disc" beat, not as a replacement for a close cloud view; nothing found that is a real close photo of rich cloud patterns at 4K. EPIC is too small.

## Verified vs NOT verified
Verified: pixel dimensions, bytes and sha256 of the files above; the NASA page text and credit lines quoted; the usage-guideline wording quoted; no people/logos seen at preview size.
NOT verified: any Commons licence/sha1 (blocked); that the nasa.gov upload is byte-identical to the NASA/JSC original; full-size inspection for blocks, dust spots and hidden marks; metadata for third-party ownership beyond the credit lines; usage outside the United States or in monetised/promotional uses (lawyer); whether NASA/Chris Williams credit adds a personal-name restriction (the guideline on named astronauts concerns commercial products and promotion; ask a lawyer); the 1972 Apollo photo's page has no credit field.
Not endorsed by NASA; no endorsement may be implied.

## Honest captions
- R03/R02 ISS photos: "Photograph from the International Space Station, NASA, [date]. Today's Earth, shown for place only; not a view of an Earth that stopped rotating." For iss074e0779393: "NASA/Chris Williams".
- AS17: "Photograph taken by Apollo 17 astronauts, NASA, 7 December 1972."
- Never present generated or composited imagery as NASA imagery.
