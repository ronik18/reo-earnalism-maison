Independent matched-view review of one still against reference R04, by a model reviewer (not the owner, not an audience). It accepts no shot and no film; a person's watch of the moving shot is still owed.

# R-ref-R04: NASA composite (Suomi NPP VIIRS, 4 January 2012, western hemisphere) as the picture for shot 34

Written 2026-12-18, about 09:45 UTC (corrected by root on filing the contract: the first text said 'about 10:30 UTC', which was wrong; the review was filed at 09:49 UTC). Row `R-ref-R04` of `production/audiovisual/earth-stops/prove/contract-v3.json` (read only): "meets or exceeds reference R04 for: global cloud patterns and planetary staging; separate layers, consistent cloud morphology and movement, restrained optical depth". Threshold: COMPARABLE or EXCEEDS; BELOW and INSUFFICIENT EVIDENCE do not pass. Procedure: side by side at matched view and resolution, independent reviewer; stills support still attributes only. No framing waiver. Comparison method in the contract: matched view (the `ref-compare` checker only takes attribute-method rows and refuses this one, so no record JSON is written).

## 0. What was judged

- Source: `bluemarbleearth_npp_8000.jpg`, 8000x8000, sha256 `a2d98cb05cb99433027d24290ef4742aeff58ebb1b7b51ec3c51bdb581cdedd2` (verified). A composite of VIIRS swaths from several orbits on 4 January 2012, projected onto a globe; not a single photograph.
- My crop (section 1, box E): x 0, y 936, w 3328, h 1872, Lanczos to 1920x1080 (sha256 `2c636e92…e7`), 3840x2160 (`bd8efd0a…6f`), 1024x576 and 390x219. Only crop and resampling; no rotation, flip, padding, grading or painted pixels.
- Reference: R04 from the private pack, 1024x576, by id only, sha256 verified equal to the manifest.
- Stopped render: `production/audiovisual/earth-stops/media/second-host-evidence-v2-20261218/ref-r04-close_0001.png`, on disk, sha256 `2e288c3e…a4a9` (verified).
- Method: the earlier review's scripts reused (`geom.py` limb fit, the edge-rise rule of `edge.py`, the classes of `metrics.py`, the crop sheet of `crops.py`); where I changed something it is said below. All three pictures viewed whole side by side at 1024 and 390, the 1920 crop at 1:1 in four tiles, the native crop at 1:1 in six tiles, the 3840 crop at 1:1 over the limb and the ocean, plus a high-pass noise map of the native crop to find swath edges. The finder's tiles were located in the source by correlation (0.90 to 0.99) so their defects could be placed in my crop.

## 1. Is the view matched?

The limb is a circle centred near the middle of the source (my fit: centre (3995, 3900), radius 3392 to 3416 native at luminance 15 to 30; the upper-left limb that the frame uses, with the outer glow, fits (3995, 3993) radius 3466). Black space beyond the limb is about 600 native px on every side. Rotation therefore cannot help: whatever the rotation, the frame would need the same space beyond the limb, which the source does not hold. I did not rotate.

With the left edge pinned at x 0, the only free choices are crop width (apparent planet size) and y. There is a trade-off between where the limb runs and how big the planet is. I searched it (limb error over 40 rows against R04's fitted circle):

| Crop (native x, y, w, h) | Apparent radius vs R04 | Worst limb error at 1024 | Disc share | 1920 / 3840 scale |
|---|---|---|---|---|
| Finder's A: 0, 1065, 3614, 2033 | 1.03x | 88 px (limb left of R04 at every row) | 0.668 | 0.53 / 1.06x enlarge |
| Same size, better y: 0, 800, 3616, 2034 | 1.03x | 66 px | 0.607 | 0.53 / 1.06x |
| **Recommended E: 0, 936, 3328, 1872** | **1.12x** | **43 px** | **0.594** | **0.58 / 1.15x enlarge** |
| Limb-first: 0, 1128, 2992, 1683 | 1.25x | 20 px | 0.581 | 0.64 / 1.28x |

E is the largest planet size whose limb stays inside the 0 to 45 px band that the earlier review accepted as "composition matched". The finder's crop is not the best at its own scale: moving it up to y 800 removes a quarter of its error.

Matched-view table (same measures as the earlier review; R04 figures are the published ones):

| Measure | R04 (1024x576) | Candidate E (scaled to 1024x576) |
|---|---|---|
| Limb circle fit, centre / radius | (1197, 803) / 952, residual 0.29 | (1230, 942) / 1068, residual 0.29 |
| Limb x at rows 0, 144, 288, 432, 572 | 684, 509, 395, 319, 272 | 727, 521, 386, 292, 229 (errors +43, +12, -9, -27, -43) |
| Disc share of frame | 0.588 | 0.594 |
| Ground scale near frame centre | about 1.8 E-W and 2.8 N-S km per px at 1920 (+/-25 %) | about 1.6 km per px at 1920, from Lake Tahoe to Great Salt Lake and Great Salt Lake to the Colorado delta (1.77 in crop A, x 3328/3614), +/-15 % |
| Region | subtropical NE Atlantic, Iberia, Morocco, Sahara | western North America, Baja California, Gulf of California, eastern Pacific |
| Light | near front lighting, no terminator, no glint, limb lit all along | the same in appearance: a mosaic of early-afternoon swaths, no terminator, ocean glint suppressed in processing, limb lit all along |
| Space | black with faint stars | black (p99 0.007), no stars |

Verdict on the match: composition matched (limb within 43 px, disc share within 0.006), size 12 % larger, ground scale at or slightly finer than R04's (so fine-scale attributes are judged on terms no easier than R04's own). Region differs, as it did for the render. The residual mismatch does not stop any still attribute from being judged. It does cost the drift its room (section 7).

## 2. Attributes

| Attribute | Verdict | Evidence |
|---|---|---|
| (a) Global cloud patterns | COMPARABLE | Real weather on one day from data: a mid-latitude frontal cloud band arcing along the whole limb, open-cell stratocumulus with visible cells west of it, cumulus clusters off central California with inner structure, a thin cloud line with its own shadow over New Mexico, broken cloud and snow over the Rockies, clear desert south-west. Structure at large, middle and fine scale, as R04 has. Bright neutral cloud by the old class 61 % of disc against R04's 10 %, but that class also catches bright tan desert and snow here; by a stricter white class (saturation under 0.12, luminance over 0.55) 21 %. A different regime from R04's mostly clear scene, not a fault. Snow on the Sierra, Wasatch and Rockies reads like cloud at 1920; it is surface, and true. |
| (b) Planetary staging | COMPARABLE | Same diagonal close-limb staging, planet on the right, space upper left, limb crossing the frame edges within 43 px of R04's at 1024, same disc share. Front-lit like R04 (disc luminance median 0.557 against 0.584); no glint smudge to pull the eye. Against: the planet is 12 % larger; no stars (R04 has faint ones; not required); the limb wears a broad soft blue glow instead of R04's narrow rim (defect D2), which is the weakest part of the staging. |
| (c) Separate layers | COMPARABLE (narrowly) | For: cloud is above the surface because it is measured reflectance, not a derived map: no surface glint through cloud, no land texture inside cloud, thin cloud over the ocean shows the sea through it, a haze veil over the Great Basin and Wyoming reads aloft, and the New Mexico cloud line and a cloud sliver in the limb band carry dark offset shadows (plain at native 1:1, faint at 1920). Against: at the limb, where this view puts the eye, there is no distinct thin atmosphere over the cloud: the cloud texture runs out to the edge and then fades into a wide dim blue glow (D2), and the outermost cloud is streaked (D1), so the limb does not read as shells. No parallax in a still (cannot be judged). This is the closest call of the five still attributes: a reviewer who weights the limb above the disc could call it BELOW. |
| (d) Consistent cloud morphology | COMPARABLE (narrowly) at 1920 | Edge rise, the earlier review's rule unchanged (luminance 75 to 155, every 7th line, four directions, bright end saturation under 0.25): candidate 5/2/9 (median/p25/p75) at 1024 (n 1167), 5/2/9 at matched disc radius (913 wide, n 971), 5/2/10 at 1920 (n 3141); R04 4/2/8 (n 410). With the bright end tightened to saturation under 0.18 and 0.15, to keep tan desert out: candidate 5/2/9 and 4/2/9, R04 4/2/7 and 4/2/7. Mid-disc the cloud is real fine structure: open cells, filaments, cloud streets, cumulus with inner structure; no smooth round blobs (R04-6 absent), no combed stratocumulus deck (R04-7 absent), no land floor (R04-5 absent). Against: the outer band of the disc is stretched and streaked (D1; about 7 % of the disc in frame within 60 px of the limb at 1920, the tangential stretch reaching about 170 px, 21 %): at 1920 most of it reads as foreshortened frontal cloud, but the outermost 40 to 60 px show fine parallel scan-line streaks and torn tatters, and at 3840 those read as artificial. A brushed, smeared thin-cloud field lies in the lower centre (D4), mostly under the lower-third panel. Doubt: a stricter white-cloud rule (saturation under 0.12, high end 170) gives candidate 7/3/13 against R04 3/2/8, but R04 has only 100 such edges there (its clouds over navy ocean are tinted), so I weight the rule that the earlier review used. |
| (e) Restrained optical depth | COMPARABLE | Clipped pixels in the disc: 12 (0.0035 %), against R04's 2.2 % (mostly desert). Thick cloud not blown (white cloud luminance median 0.66, p95 0.83; R04 0.81, 0.92 by the same class); thin cloud translucent over the ocean; cloud neutral (bright cloud R-B -1, G-B +2 levels). Mid-grey neutral class 9 % of disc against R04 4 %: part of it is the true haze veil over the interior West, which slightly greys the land. The ocean is brighter and flatter than R04's (water luminance p10/p90 38/58 against 7/49, 8-bit) and teal-cyan rather than navy (mean RGB 24, 64, 97 against 27, 30, 81). Not an optical-depth fault; noted as D6. |
| (f) Movement | INSUFFICIENT EVIDENCE | A still cannot show it, and the row says stills support still attributes only. The planned shot is this still with a slow 2D drift: that shows rigid translation only, with no cloud motion, no motion of cloud relative to surface, no parallax between cloud, surface and limb, and no rotation. What would decide it: the moving shot 34 at delivery resolution and frame rate, full length, beside R04's source moving imagery (not available offline; I do not know what it shows). If R04's moving imagery shows cloud motion or a turning globe, a 2D drift of one composite cannot match it and (f) would be expected to come out BELOW; if R04's motion is itself a slow camera move over static cloud, a drift could be comparable. Also to be checked on the moving shot: shimmer or aliasing of the limb streaks (D1) and of JPEG block edges (D5) under sub-pixel motion. |

## 3. Overall verdict

R-ref-R04 for this candidate: **INSUFFICIENT EVIDENCE** by the row's own rule (no still attribute BELOW at 1920; movement mandatory and not evidenced). It does not pass. On the still attributes alone it reaches COMPARABLE at 1920, two of them narrowly ((c) at the limb, (d) at the limb band). At 3840 I would expect (d) to fall to BELOW unless the limb band is cropped out or hidden, because the outermost streaks read as artificial at 1:1 there (D1). Not softened because the picture is real or NASA's; not hardened because it is a composite.

## 4. The image's own defects

Positions are in the 1920x1080 crop E. Severity for a viewer at 1920 full screen / at 3840 (1.15x enlargement) / at 390 px wide.

| Id | Defect | Where (1920) | 1920 | 3840 | 390 |
|---|---|---|---|---|---|
| D1 | Projection stretch near the limb: cloud texture stretched along the limb; the outermost 40 to 60 px show fine parallel scan-line streaks and torn stair-stepped tatters; the stretch reaches about 170 px in. Inherited from draping flat swaths on the globe. | the whole limb, from (1363, 0) through (723, 540) to (425, 1080), inward about 60 px (strong) to 170 px (mild) | Medium | High | Not visible |
| D2 | Wide soft blue glow outside the limb: luminance falls from half the disc level to 8 over about 25 px at 1024 (about 47 at 1920, 94 at 3840), dim blue (mean RGB about 11, 34, 56), no bright thin layer at the surface. R04's rim is narrow. It is not a hard outline and not neon; it is a diffuse halo several times wider than R04's and wider than a real atmosphere seen at this scale, and it reads as processed glow rather than air. By the eye that held other limb shots to "restrained, realistic limb without artificial outlines" and "no neon halo": passes the "no outline, no neon" part, fails "realistic" in width and structure. | outside the limb along its whole length, widest-looking in the upper-centre (1000 to 1400, 0 to 200) | Medium | Medium | Low (reads as soft haze) |
| D3 | Dark flecks beside small cloud fragments and a curved swath edge in the ocean (the finder's "ocean" tile). In crop E they lie at the very bottom edge only; in the finder's crop A they were inside the frame. | below y about 1072, x about 890 to 1040; the rest of the field is outside E | Low (hidden under the panel) | Low | Not visible |
| D4 | Brushed, directionally smeared thin cloud: a broad patch with low fine-scale energy and comb-like strokes, consistent with off-nadir swath-edge resampling (it may partly be real fibrous cirrus; a still cannot tell). Shows as a rounded low-detail region in the noise map. | about (710 to 1160, 880 to 1080), lower centre | Medium if uncovered; Low under the panel | Medium if uncovered | Not visible |
| D5 | JPEG blocking: 8-px block-step ratio in the native crop 1.26 horizontal and 1.25 vertical over the disc, 1.31 and 1.41 over smooth ocean; chroma blocking over smooth ocean 2.1 and 2.3. At 1920 not visible; at 3840 faint mottling in smooth ocean, visible only with contrast pushed. Grading or video compression could bring it up. | smooth ocean, e.g. around (1080 to 1200, 720 to 800) and the Gulf of California | Low | Low (Medium if the ocean is graded up) | None |
| D6 | Colour: ocean teal-cyan and flat against R04's navy; land slightly greyed by haze. Cloud neutral. Plausible for VIIRS true colour; different from R04's look. | all ocean | Low | Low | Low |
| D7 | Faint straight light diagonal lines over the Colorado Plateau, possibly contrails or swath-edge lines. | about (1585 to 1770, 335 to 365) | Low | Low | None |
| D8 | No stars; the row does not require them. | space | Low | Low | None |

Not seen in E: no repeated tiles, no spacecraft parts, no sunglint stripes, no hard seam over land, no clipped highlights. Counts: high 0 at 1920 (1 at 3840), medium 3 (D1, D2, D4 if uncovered), low 5.

## 5. Better than the stopped render?

Render figures are the earlier review's, re-measured where marked.

| Attribute | Candidate E against the render | Why |
|---|---|---|
| (a) Global cloud patterns | Better | Real systems at about 1.6 km per px against about 5 km per px; no smooth blobs. |
| (b) Planetary staging | Better | Matched size 1.12x against the render's 0.66x of R04's radius; front-lit like R04 against a 70-degree phase with a glint smudge. Worse only at the rim: the render's thin rim is closer to R04 than the candidate's wide glow (D2). |
| (c) Separate layers | Better | No glint through cloud, no land texture in the cloud layer, real cloud shadows. Worse at the limb atmosphere (D2). |
| (d) Consistent cloud morphology | Better | Edge rise at matched disc radius 5/2/9 against 6/4/12 (re-measured at 1024: both 5/2-3/9, the render's disc being smaller); real filaments and cells; no blobs or combed deck. Its own defects (D1, D4) are confined to the limb band and the lower centre. |
| (e) Restrained optical depth | Better | No clipping in either; grey veil 9 % against 23 % of disc; whites slightly brighter (p95 0.78 against 0.73, old class). Ocean flatness about equal. |
| (f) Movement | Worse in what it can become | Neither is evidenced. A 3D render can show cloud drift, rotation and parallax; a 2D drift of a single composite cannot. |
| Overall | Better on every still attribute; worse on the movement the shot can show. | |

## 6. Truthfulness on screen

- Composite taken for a photograph: the caption says "Composite of NASA/NOAA Suomi NPP satellite data … projected as a globe", which is accurate. Nothing in the picture contradicts it. The glow (D2) and the globe view are processing; the caption's "projected as a globe" covers the view but not the added glow. Low risk.
- Evenly lit, no night side: true of a mosaic of early-afternoon swaths. A viewer sees a fully lit hemisphere, as in R04; it does not show day and night, and the narration does not claim it does. It does not mislead about a stopped Earth: it is the rotating planet, and the swaths were themselves gathered as the Earth turned. Low.
- 2012 under a 'Today' tag: the tag stands for the present-day case, not the date. With the date in the caption a viewer may read "Today" and "4 January 2012" as a contradiction. Low risk; it depends on the tag's wording and placement, not on the picture.
- January: snow on the western mountains reads like cloud at 1920; it is true and not misleading for "heated as ours is today".
- No NASA endorsement is implied by the caption. The full credit line on NASA's pages ends with an individual's name, not written here. NOAA's own terms are unchecked (outside this row).
- The lower-third panel (bottom fifth, y 864 to 1080, a quarter of the disc in frame) hides the brushed thin-cloud patch (D4), the bottom edge where the fleck field starts (D3), southern Baja and the lowest stretch of the limb band (x 425 to 520). It leaves exposed the limb glow (D2) and most of the limb streaks (D1), the two defects that matter most here. It hides no layer or morphology evidence that the verdicts rely on.

## 7. Room for a slow drift to the right

Crop E starts at the source's left edge (x 0), and any crop that keeps the limb within about 45 px of R04 must start there too (the best crop leaves x 0 only at widths of 2,900 native or less, that is at 1.29x R04's radius or more).

- If "drift to the right" means the frame window moves right over the picture (the picture slides left on screen): the source holds 4,672 native px to the right, about 2,700 output px at 1920 and 5,400 at 3840, so there is no source limit. Nothing new is exposed within a few per cent of frame width: the right edge brings in more of the Rockies and the High Plains (snow, broken cloud, the New Mexico cloud line), no seam or fleck field. The limit is the match: the drift moves the limb left by the drift distance, and E's bottom-row error is already -43 px at 1024 (-81 at 1920). Starting from E, the drift has about 2 px at 1024 (4 at 1920, 8 at 3840) before the bottom row leaves the 45 px band; a drift of 2 % of frame width (38 px at 1920, 77 at 3840) ends at about -63 px at 1024, about the finder's crop's mismatch. Room can be bought only with a larger planet, whose limb curve matches R04's better over the frame: start crop 0, 1040, 3136, 1764 (1.19x R04's radius, errors +28 to -29) leaves about 16 px at 1024 (30 at 1920, 60 at 3840); start crop 0, 1128, 2992, 1683 (1.25x, errors +17 to -18) leaves about 27 px at 1024 (51 at 1920, 101 at 3840, 2.6 % of width), at a ground scale of about 1.5 km per px, finer than R04's, and 1.28x enlargement at 3840.
- If it means the picture slides right on screen (the window moves left): there is no room at all from E; the window would leave the source at once. To make room the start crop must shift right by the full drift, which spends the match in the same way.
- Vertically, 936 native px of room above and 5,192 below; moving the window down brings the fleck field (D3) into the bottom edge at once (it starts at source y about 2,794; E ends at 2,808).
- At 3840 the room in source pixels is the same; in output pixels it is 2.3 times that at 1920 (0.87 native px per output px), but the image is enlarged 1.15x, so D1 and D5 grow with it.

## 8. What I could not assess

- Movement (f) on any footage, and R04's own moving imagery (offline; unknown what it shows).
- The shot as it will be graded and encoded; the panel, tag and caption as laid out (I judged their coverage, not the layout).
- A calibrated or HDR display; anything beyond 8-bit.
- Whether the brushed patch (D4) is resampling or real cirrus; whether the limb streaks (D1) are scan-line artefacts or foreshortened real cloud near the edge in every place (at 1:1 the outermost tatters are artefacts).
- R04's exact camera and ground scale beyond the published estimates (+/-25 %); the candidate's ground scale is from two landmark distances (+/-15 %).
- Rights, terms and attribution of the composite (NOAA part unchecked), which belong to other rows and the release gate.

## 9. Doubts, most important first

1. Movement: the row cannot pass on this still, and a 2D drift of one composite may not be able to meet R04's movement at all; if R04's moving imagery shows cloud motion or rotation, this route ends BELOW on (f).
2. (c) is narrow and rests on the mid-disc; the limb, where the view puts the eye, has a processed glow and no distinct atmosphere layer.
3. (d) holds at 1920, not at 3840: the outermost limb streaks read as artificial at 1:1 at 3840. Delivery resolution decides the verdict.
4. The match is bought with a 12 % larger planet, and E leaves almost no drift inside the 45 px band (about 4 px at 1920); a usable drift needs a 1.19x to 1.25x planet (section 7) or acceptance that the drift ends at about the finder's mismatch.
5. A stricter edge-rise rule favours R04 (7/3/13 against 3/2/8), on a small R04 sample.

Scripts and pictures stay in the reviewer's scratch folder; nothing was written to the repository, no network was used, nothing was paid.
