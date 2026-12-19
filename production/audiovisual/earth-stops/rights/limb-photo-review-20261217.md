# Independent review of two NASA photographs as candidates for the limb shots, 17 December 2026

Filed by root at 2026-12-17T21:42:04Z; the reviewer's text follows unchanged. Outcome: NONE of the six framings passes; both
photographs are BELOW their reference under the same measurements the rendered views were held to. Root's decision:
the photograph route is NOT adopted and is not pursued further (owner instruction E: no repeated failed approach).
Root's own first impression from a contact sheet ("very close to the references") was wrong on the measured
attributes and is withdrawn. The evaluation of sources is `limb-photo-alternatives-20261217.md`.

---

Independent review of two NASA ISS photographs as candidates for the limb shots (R02, R03), 17 December 2026. Static stills only. Judged by a model reviewer, not by the owner or an audience. Rights and adoption are not judged here.

# Limb photographs against R02 and R03: independent review

Scope: six 1920x1080 framings in scratch `limbphotos-proof/`: `r03_1to1.png`, `r03_w2560.png`, `r03_w3840.png` (photo iss071e067117) against reference R03; `r02_1to1.png`, `r02_w2880.png`, `r02_w3840.png` (photo iss070e073828) against reference R02. Rule: rows R-ref-R02 and R-ref-R03 of `production/audiovisual/earth-stops/prove/contract-v2.json` (frozen), threshold COMPARABLE or EXCEEDS. References are named by id only. Side-by-sides at matched frame height (R03 at 360 rows, R02 at 480 rows), 200 per cent crops and 5x gain views were made in scratch `limbphotos-review-tools/out/` only.

Method: the measurements of the round 8b review (`docs/media-studio/render/evidence/earth-ref-stills-review-round8b-20261217.md`), re-implemented in scratch `limbphotos-review-tools/` (`r03.py`, `sun.py`, `r02.py`, `defects.py`) and re-run on the reference first as a check. 8-bit sRGB; luminance Rec. 709; clipped = a channel at 250 or more; the reference's printed labels masked. R03: layer shares (white, warm, blue as a share of frame height) at 15, 30, 50, 70, 85 per cent of the width; colour classes; warm air split by luminance; at 360 rows high-pass RMS (sigma 3), gradient p99, and dark layers per column (local minima whose shallower side rises more than 15 levels within 25 rows). Check: my reference values reproduce round 8b (RMS 14.03, p99 51.7, dark layers 4 to 9 per column, p10 to p90). R02: Sun brilliance at matched frame height (mean colour within 0.01, 0.02, 0.04 H; row width at luminance 220 or more; largest one-pixel step), red glow below the Sun in H units, layer shares. Check: my reference Sun row width 8.5 per cent of H (round 8b: 8.3). Round 8b's numeric proof targets are used where it set them: R02 Sun "within 0.02 H at least (250, 240, 230); within 0.04 H within about 10 levels of the reference; row width 7 to 9 per cent of H; step 16 or less"; R03 "at least 3 dark layers in at least 80 per cent of columns; RMS at least about 10; p99 at least about 35; warm 140 to 200 saturation at least 0.70; pale at most 5.5 per cent", restraint judged by the reference's white-share range (0.0 to 2.8 per cent).

## 1. Verdicts

| Ref | Framing | Attribute | Verdict | Measured (candidate against reference) |
|---|---|---|---|---|
| R03 | 1to1 | twilight gradient | COMPARABLE (narrowly) | Layered structure present: dark layers median 4 per column, at least 3 in 95.1 per cent of columns (ref 6, 100); RMS 10.8 (14.0); p99 41.9 (51.7); all three round 8b proof targets met. Warm 140 to 200 (248, 151, 72) sat 0.71 (0.78), target met; deep base (152, 11, 0) red (ref (108, 31, 7)). Against it: the cool band is pale powder blue, median (132, 177, 219) sat 0.40 against (15, 99, 183) 0.92; warm over 200 (255, 220, 136) sat 0.47 against 0.68 |
| R03 | 1to1 | restrained thin limb, no neon halo or hard outline | BELOW | White 4.8 to 7.6 per cent of H (ref 0.0 to 2.8); pale 15.0 per cent (ref 4.9; target 5.5); white as a share of the whole band about 19 per cent against about 3; clipped 121,690 px, 5.9 per cent of frame (ref 2.9), a blown cream core. No neon line and no hard outline seen |
| R03 | w2560 | twilight gradient | COMPARABLE (narrowly) | Dark layers median 4, at least 3 in 83.5 per cent of columns; RMS 12.2; p99 46.7; warm 140 to 200 sat 0.72. Same cool-band shortfall (blue sat 0.39) |
| R03 | w2560 | restrained thin limb | BELOW | White 3.5 to 5.7; pale 10.9; clipped 3.6 per cent; white share of band about 19 per cent |
| R03 | w3840 | twilight gradient | BELOW | At least 3 dark layers in only 49.2 per cent of columns (median 2; target 80); the band fills about half the reference's frame share, so the layering it has is too fine to read at matched view. RMS 13.5, p99 48.5 pass; blue sat 0.39 |
| R03 | w3840 | restrained thin limb | BELOW (narrowly) | White 2.1 to 3.9 (ref 0.0 to 2.8); pale 7.1 (5.5); clipped 1.7 per cent; white still about 18 per cent of the band. Reads thinner on screen, but the ratio is the photo's own and does not change with framing |
| R02 | 1to1 | edge-on sunrise | BELOW | Sun is a flattened, crisp-edged white ellipse, row width 19.4 per cent of H (target 7 to 9; ref 8.5), height 4.4 (ref 9.0). Within 0.02 H (252, 246, 228), blue under the 230 target; within 0.04 H (253, 222, 177) against ref (253, 239, 223), 46 levels short in blue. Red glow below at least as strong as the reference: 0.03 to 0.08 H (239, 57, 45) against (207, 60, 40); reach 0.307 H against 0.244 |
| R02 | 1to1 | layering, limb scale, light direction, scattering, thickness | BELOW | Layer order and light direction agree. Scale does not: band (luminance over 30) 59 per cent of H against 28; white 11.5 to 11.9, warm 8.8, blue 23 to 26 per cent against 4.2 to 4.6, 2.7 to 2.9, 5.6 to 6.5 (2.5 to 4 times); sky 0.17 to 0.42 H above the Sun is blue (92, 136, 179) against near black (23, 1, 2) |
| R02 | w2880 | edge-on sunrise | BELOW | Within 0.02 H (253, 233, 198); 0.04 H (253, 192, 142); row width 13.0 per cent; largest one-pixel step across the Sun's row 31.7 (target 16 or less): a hard edge. Glow reach 0.196 H, 0.03 to 0.08 H (185, 12, 22): weaker than the reference |
| R02 | w2880 | layering, scale, thickness | BELOW | Band 40 per cent of H; white 7.4 to 7.9, warm 5.7 to 5.9, blue 14.6 to 18.1 |
| R02 | w3840 | edge-on sunrise | BELOW | Within 0.02 H (253, 215, 172); 0.04 H (250, 170, 124), about 50 to 100 levels short in green and blue; row width 9.7; step 39.5 (hard edge); glow reach 0.147 H, 0.03 to 0.08 H (140, 2, 12): a small orange-white lozenge with a short glow, not a blaze |
| R02 | w3840 | layering, scale, thickness | COMPARABLE on scale, BELOW on thickness balance | Band 30 per cent of H (ref 28); white 5.5 to 5.8, warm 4.4 (ref 4.2 to 4.6, 2.7 to 2.9); blue 12.3 to 13.5 against 5.6 to 6.5, twice the reference: a broad soft blue glow over the white |

Overall per reference and framing (all attributes must pass):

| | 1to1 | w2560 / w2880 | w3840 | Best framing |
|---|---|---|---|---|
| R03 | BELOW | BELOW | BELOW | none |
| R02 | BELOW | BELOW | BELOW | none |

Why no framing passes. R03: the photo's pale and white layer is about 18 to 19 per cent of the whole band at every framing against about 3 per cent in the reference, and the cool upper air is pale (saturation 0.39 to 0.40 against 0.92). Zooming out hides the first only by making the layering too fine (w3840 fails the dark-layer target); zooming in passes the structure but shows the thick pale band. R02: the Sun's width relative to the band (about 0.32) is near the reference's (0.30), but the Sun is a refraction-flattened ellipse with a crisp edge and little bloom, so at every framing it misses the round 8b brilliance targets; wider framings also lose the glow reach, tighter ones over-scale the limb. This is the photograph's own optics, not something a crop can fix. A real photograph is not wrong for being different from the reference; it fails here because the frozen rule's attributes, measured the way the renders were measured, are not met.

What the photographs do better than the current renders (round 8b): R03's layered structure (RMS 10.8 to 13.5 against the render's 1.79; dark layers 2 to 4 against 0) and warm saturation; R02's red glow and a white Sun core (the render's S1 peach Sun). They do not reach the references on the attributes above.

## 2. Defects (at native size, 1920x1080 crops)

| Id | Grade | Defect | Evidence |
|---|---|---|---|
| LP1 | High | 4K upscale needed at the tighter framings | The 1to1 framings are 1920 native pixels: a 3840 master needs 2x upscale (over the 1.5 limit). R03 w2560 needs 1.5x (at the limit); R02 w2880 1.33x. Only the w3840 framings are native at 4K, and those are the weakest on the attributes |
| LP2 | Medium | JPEG 8x8 blocks in dark areas at native size | Block-boundary ratio of horizontal differences in areas under luminance 60: R03 1to1 2.73 (x) and 2.29 (y), R02 1to1 3.16 and 2.95 (1.0 = none); visible at 5x gain as a block lattice in the black ground. Diluted by downscaling (1.1 to 1.5 at w2560 to w3840). NASA's site re-encodes (one shared quantisation table); originals not compared |
| LP3 | Medium | Soft detail at native size | Gradient p99 in the band at native 1080: R03 1to1 19.8, w3840 30.3; R02 1to1 5.7. At 200 per cent the R03 band edges and cloud streaks are smeared (compression and focus); on a television at 1:1 or upscaled it will read soft beside sharp renders |
| LP4 | Medium | Clipped highlights | R03: blown cream core, 1.7 to 5.9 per cent of frame clipped. R02: Sun and the white band clipped (75,764 to 176,093 px at 1080), with a crisp ellipse edge (step 31.7 to 39.5 at w2880 and w3840). Clipping carries no detail to grade |
| LP5 | Medium | Lens ghost and flare (R02) | Red ghost disc in the dark sky above the limb (visible in all three framings, plainest at w2880 and w3840) and a red flare tail to the lower right of the Sun. On a phone the ghost reads as a blemish |
| LP6 | Low | Grain in dark areas | Luminance noise SD 0.47 to 0.78 levels, chroma 0.46 to 0.99 in areas under 20: invisible at normal level, visible at 5x gain as mottled, coloured grain; under the AgX look's lift of shadows it may show on a television |
| LP7 | Low | Banding | Longest run of one identical luminance in smooth dark sky 11 to 40 px: no banding seen |
| LP8 | Not found | Dust spots, hot pixels | None seen by eye at 100 to 200 per cent crops of the band and sky; no automated search of the full 8256 and 5568 px sources |

## 3. Fitness for the film

Shots of 3.6 to 4.8 s, slow 2D drift, small overlays, between AgX-graded renders.
- Colour: R03 photo's cool band is pale blue-grey and its core blown cream; R02's sky glows a broad cyan-blue; both have a deep, nearly black ground. Beside AgX renders (which roll highlights off softly and keep the deep blue) the photos will look harder in the highlights and paler in the blue. A grade can lift blue saturation but cannot restore clipped cores.
- Grain and sharpness: at the w3840 framings, native at 4K, grain is mild and blocks dilute; at the tighter framings the image is soft and, at 4K, upscaled. Beside clean, grain-free renders a photograph will read as a different medium. A slow drift will make the JPEG lattice and grain shimmer slightly in the dark ground (not verified, stills only).
- Judgement: the photographs would jar as straight cuts within a run of renders; they sit better as a deliberately marked insert ("a real photograph") than as a match to the renders.
- Honest caption needed (on screen for the shot, not only in the description): "Photograph from the International Space Station, NASA, [date]. Today's Earth, for comparison: not the stopped Earth imagined in this film." Credit NASA; imply no endorsement. The date per photo: iss071e067117 8 May 2024; iss070e073828 18 January 2024 (as recorded in `limbphotos/evaluation.md`, not re-verified here).

## 4. Not judged from stills

Motion: how grain, blocks and the clipped edges behave under drift and scaling; flicker. The appearance after an AgX-matched grade (no grade was tried). 4K output (no 4K crop was examined beyond the w3840 1080p files). The full-size sources outside the crops (not scanned for dust or marks). A calibrated or HDR display. Rights, provenance and caption wording beyond the honesty point above.
