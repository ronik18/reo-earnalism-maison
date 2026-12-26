Independent review of one still against reference R04, by a model reviewer (not by the owner and not by an audience). It accepts no shot and no film.

# Earth flagship: R-ref-R04 matched-view proof of 18 December 2026

Written 2026-12-18, about 08:55 UTC. Row: `R-ref-R04` in `production/audiovisual/earth-stops/prove/contract-v3.json` (read only). Threshold: COMPARABLE or EXCEEDS passes; BELOW and INSUFFICIENT EVIDENCE do not. R04 has no framing waiver, so it is judged side by side at R04's view.

## 0. What was judged

- Proof: one still, 1920x1080, PNG sha256 `2e288c3e61176767f9996d7da998d7b97e414fa6fbbc359a3923a0058e0ae4a9` (verified). Shot file `docs/media-studio/render/shots/ref-r04-close.json`, sha256 `94bb357f…9d45` (verified equal to the maker's record). Cloud map `production/audiovisual/earth-stops/media/second-host-20261218/clouds_composite_8192.png`, sha256 `edf908c0…3f09` (verified). The maker's records (`r04-matched-proof-20261218.json`, `r04-independent-review-20261218.json`, `cloud-composite-provenance-20261218.json` on the second host's earth-support branch of 17 December) were read as claims; every number below is my own measurement unless marked as the maker's.
- Reference: R04 from the private pack, 1024x576, named here by id only. Nothing from it is copied into this repository.
- Method: both pictures viewed whole, side by side at 1024x576 (R04's own size) and at 390 px wide, and the proof in 640x400 crops at 1:1. Cloud map and its source composite viewed at 1:1 over the Gulf of Mexico and the Galapagos. Measurements: limb circle fits, brightness classes, band power, clipped pixels, the earlier reviews' edge-rise rule (luminance 75 to 155, every 7th line, four directions), coastline and land-floor checks on the map, a glint check from the shot's own geometry. Scripts and dumps in scratch only, deleted after use.

## 1. Is the view matched?

| Measure | R04 (1024x576) | Proof (scaled to 1024x576) |
|---|---|---|
| Limb circle fit, centre / radius | (1197, 803) / 952 px, residual 0.29 px | (950, 594) / 633 px, residual 0.26 px |
| Limb x at rows 0, 144, 288, 432, 572 | 684, 509, 395, 319, 272 | 729, 505, 396, 338, 317 |
| Disc share of frame | 0.588 | 0.576 |
| Ground scale near frame centre | about 3.3 km/px E-W, 5.3 N-S (from coast-to-coast distances, about +/-25 %) | 9.9 E-W, 8.7 N-S (from the shot geometry; 5.3 and 4.7 at native 1920) |
| Sub-camera region | subtropical NE Atlantic, about 30 to 35 N, 10 to 15 W: Iberia, Morocco, Sahara | 14 N 106 W (view-centre hit); camera nadir 6 S 82 W: Mexico, Gulf, Central America, eastern Pacific |
| Sun | near front lighting: no terminator, no glint, limb lit all along | subsolar 10 N 124 W, 70 degrees between view and Sun directions; Sun 18 degrees from the zenith at the view centre; specular point 0.7 S 95.8 W, frame (1187, 903) |
| Space | black with faint stars (p99 luminance 0.004) | black, no stars |

Composition is matched: the limb runs the same diagonal and crosses the frame edges within 0 to 45 px of R04's at 1024, the planet fills the same share and runs off three edges. Scale is not matched: the proof's planet has two thirds of R04's apparent radius, so it curves more and each pixel holds 1.6 to 3 times more ground. Region and light differ (a cloudy tropical scene at phase 70 degrees against a mostly clear desert-and-ocean scene lit from near the camera). The attributes can still be judged, but on easier terms for the proof: its clouds are seen at a coarser ground scale than R04's, so any morphology shortfall here would be larger at R04's true scale.

## 2. Attributes

| Attribute | Verdict | What is on the pixels |
|---|---|---|
| (a) Global cloud patterns | COMPARABLE | First: a deep tropical cloud field across the lower half, scattered trade cumulus over the Gulf and Caribbean, convection over Yucatan and Central America, clear gaps between. These are real weather systems from data, placed correctly (Galapagos fall on the projected position within 30 px), with structure at large and middle scales as R04 has. Bright neutral cloud 39 % of the disc (R04 10 %, its scene is mostly clear Sahara): a different regime, not a fault. Fine-scale shortfalls are judged under (d). |
| (b) Planetary staging | COMPARABLE (narrowly) | Same diagonal close-limb staging; black level clean (median 0, p99 0). The disc is darker (disc median luminance 0.35 against 0.58) because of the 70-degree phase, which is physically consistent. What the eye meets first in the lower centre is a beige smudge at the glint (R04-3), not the clouds; the limb rim is thinner than R04's. Scale mismatch as in section 1 (R04-8). |
| (c) Separate layers | BELOW (narrowly) | For: relief shading and shadow-like dark offsets beside clouds in the left third, consistent with the cloud shell at 1.0015 R (about 9.6 km). Against: (1) the surface glint shows through bright cloud: cloud above luminance 150 within 60 px of the specular point has R minus B 8.6 levels, at 250 to 400 px 0.5; no dark gap survives within 120 px (R04-3); (2) Yucatan's land outline and texture are inside the cloud layer itself (visible in the map at 1:1), and a thin grey veil lies over all land in frame, which reads painted on rather than above (R04-5). R04 shows thin cloud plainly over ocean and a veil over the Atlas that reads aloft. |
| (d) Consistent cloud morphology | BELOW | Edge rise at matched disc radius (proof at 1540 px wide): median 6 px, p25 4, p75 12, n 3115; R04 4, 2, 8, n 410 (at 1024: 5, 3, 9; at native 1920: 8, 4, 15). Round 6 was 16 px, so this is a large improvement, but R04's fine filaments and wisps are absent. Isolated cumulus render as smooth round white discs with no inner structure (Gulf of Mexico, near 18 N 88 W, Caribbean; R04-6). The stratocumulus deck west of the Galapagos reads combed: parallel brush-stroke striations across the lower third (R04-7). Both are present in the source composite at 1:1, so they are inherited, not added. JPEG 8x8 block periodicity in the map is faint (block-boundary step ratio 1.09 horizontal, 1.07 vertical) and not visible in the frame. No repeated tiles (the map is one global image). No coastline-locked cloud edges over the frame region (cloud-gradient ratio on coast against 20 to 40 px away 1.05; Mexico and Gulf 0.96), but the land floor of R04-5 is land-shaped. |
| (e) Restrained optical depth | COMPARABLE (narrowly) | No clipped pixel in the disc (R04: 10,088 at 1024, 79 % of them desert). Thick cloud is not blown (cloud luminance median 0.61, p95 0.73; R04 0.81, 0.94: the proof's whites are grey and dull at this phase and exposure), thin cloud lets the ocean show. But mid-grey neutral veil covers 23 % of the disc against 4 % in R04, part of it the land floor of R04-5, which greys Mexico. Open ocean is flat (gaps p10 to p90 luminance 30 to 44 against R04's 22 to 86; R04-2 carried). |
| (f) Movement | INSUFFICIENT EVIDENCE | A still cannot show it. The row's own words ("stills support still attributes only") mean the row cannot pass on any still. Evidence needed: the moving shot 34 (the hold on this view, 6.5 s drift per the plates review) at delivery resolution and frame rate, full length, judged beside R04's source moving imagery for: cloud motion relative to the surface, no texture crawl, shimmer or popping at cloud edges, consistent parallax and shadow motion as the camera drifts, a glint that moves with the geometry. A single static map gives only rigid drift of the whole cloud shell; whether that reads as weather movement is to be judged on the moving shot. |

## 3. Verdict

R-ref-R04: **BELOW.** Morphology (d) and layer separation (c) are below R04; movement (f) is not evidenced; the view is matched in composition but not in scale. Not softened for the improvement over round 7 and round 6; not hardened for the different region or the absence of stars, which R04 does not require.

## 4. Scientific accuracy

- Sun: subsolar 10.0 N 124.0 W (computed from the shot file with the renderer's own `subsolar_point`). Declination +10 degrees occurs about 16 April and about 27 August, so this light is possible; P4K-04 (overhead at 33.7 N) does not apply to this shot. It still applies to PL-11 as rendered until PL-11 is re-authored to this view. Local solar time at the view centre about 13:10.
- Month consistency (R04-9, low): the day map is January 2004, the cloud layer is the 2002 multi-day Blue Marble composite, the Sun is April or August. In this tropical frame the visible effect is small (Mexico's dry-season browns under an April or August Sun), but no single date fits all three.
- Cloud against surface: no cloud locked to coastlines in the frame region, but the land floor (R04-5) is the derived map's tell: on clear land the map's 10th percentile is 0.035 to 0.071 against 0.000 to 0.027 on adjacent clear water (Yucatan 0.063 against 0.027; Sonora 0.071 against 0.000; Cuba 0.035 against 0.020; Florida 0.012 against 0.000); Yucatan's coastline is visible in the map. Outside the frame, Greenland's interior (mean 0.51) and the Antarctic plateau (0.83) read as cloud; deserts do not (Sahara 0.008, Arabia 0.031).
- The single cloud shell at about 9.6 km puts low stratocumulus (1 to 2 km in nature) five to ten times too high, which exaggerates shadow offsets and limb parallax (R04-10, low, risk only: not separable in a still from cloud gaps without an A/B render).

## 5. Open defects on this view

| Id | Severity | Status | Defect |
|---|---|---|---|
| R04-1 | High | PARTLY (16 px in round 6, 9 px full disc in round 7, now 6 px against 4) | Cloud edges soft and fine wisps absent at matched view; decides (d). |
| R04-5 | Medium | New | Land texture and a land-shaped floor in the cloud layer; grey veil over land. |
| R04-6 | Medium | New | Smooth round blob clouds with no inner structure (source-inherited). |
| R04-7 | Medium | New | Combed, brush-stroke striation in the stratocumulus deck (source-inherited). |
| R04-3 | Medium | Re-opened in a new form | Glint seen through bright cloud as a beige smudge that draws the eye. |
| R04-8 | Medium | New (replaces P4 for this view) | Composition matched, scale not: two thirds of R04's disc radius, 1.6 to 3 times R04's ground per pixel. |
| R04-2 | Medium | Not fixed | Flat open ocean. |
| R04-9 | Low | New | January surface, April or August Sun, 2002 multi-day cloud. |
| R04-10 | Low | New, risk | All cloud on one shell at about 9.6 km. |

Closed for this view: P4K-04 (Sun latitude now possible), R04-4 (no stars beside a sunlit planet). Counts: high 1, medium 6, low 2.

## 6. Root causes

- (d) and R04-1: data resolution and the map's nature. The map holds at best about 4.9 km per texel at the equator, and its fine detail is a residual estimated from a 90 % quality JPEG of a multi-day mosaic; coverage comes from the 2048 base (about 20 km per texel). At the proof's own scale (3.6 to 5.3 km per output pixel at 1920) the map is already at or past 1:1; at R04's ground scale (about 1.8 to 2.8 km per output pixel at 1920) it would be magnified 1.7 to 2.7 times. Real 2 to 3 km cloud structure is not in the data; sharpening would invent it.
- R04-6 and R04-7: the source composite itself (both are visible in the 8192 JPEG at 1:1).
- R04-5: the derivation. The residual is taken against a clear reference four times coarser (2048 upsampled to 8192), so land detail finer than 20 km survives as "cloud" wherever the clear reference is dark enough to pass the weight gate (s under 0.10 gets full weight).
- R04-3: the transfer from map to opacity. Opacity is the map value itself (opacity 1.0, gamma 1.0); a brightness estimate is used as if it were optical depth, so a map value of 0.5 passes half the surface glint.
- R04-8: framing. The shot reuses the round 1 to 6 camera (0.9 R altitude, 35 mm) mirrored; R04's camera is closer.

Can a change to the map's processing reach R04? No. Gates, gamma or sharpening cannot add information finer than about 5 km, cannot remove the blobs and striations without inventing cloud, and cannot remove the land floor while the clear reference is coarser than the composite. In the owner's words, "change the underlying method rather than spending additional attempts on minor parameter variations".

The method change, either of:
1. A verifiable finer cloud source for the region in frame: a single-date NASA true-colour scene (for example a MODIS or VIIRS corrected-reflectance scene, 250 to 500 m native) resampled onto the 21600 grid of the film's own day map, with cloud derived against that same-grid clear surface (about 1.85 km per texel, at or past R04's ground scale, and no resolution mismatch), blended into the global map outside the frame; month chosen to match the Sun (fixes R04-9); opacity taken from a separate optical-depth curve that saturates thick cloud (fixes R04-3). Its bytes, provenance and terms are verified as section A of the owner's 17 December clarifications requires, and it is credited as a derived estimate, never as NASA imagery.
2. A shot redesign that pulls back to the map's resolution. R04 has no framing waiver, so this needs the owner's decision; I do not recommend it as a route to passing this row.

Cheapest convergence proof before another full render: with method 1, a border render of two 640x360 windows of the same 1920x1080 camera (one centred on the frame centre, one on the specular point (1187, 903)) at 16 samples. It converges when: edge rise at matched disc radius (window scaled by 0.80) median 4 px or less and p75 8 or less; clear-land minus clear-water map 10th percentile 0.01 or less, with no coastline visible in the cloud map at 1:1 over Yucatan; bright cloud (luminance above 150) within 60 px of the specular point within 2 levels of R minus B of cloud 250 to 400 px away; no isolated bright cloud of 10 to 60 px area whose 1 px high-pass RMS is under half the cloud-field median. Only then the full frame, then the moving shot.

## 7. Building on this proof for shot 34

The camera, Sun and composition can be built on (possible Sun, matched composition), after R04-8 is settled. The cloud layer cannot: the row is BELOW and the fix is a change of source and transfer, not a re-render of this one. Even a later still that passes (a) to (e) leaves the row at INSUFFICIENT EVIDENCE until the moving shot 34 is judged for (f).

## 8. Not assessed

Motion of any kind; the linear EXR (only the 8-bit PNG exists); 3840 output; a calibrated or HDR display; whether the shadow-like offsets are cast shadows or gaps (needs an A/B render); the exact phase angle and camera of R04 (estimated only); R04's ground scale beyond the two coast-to-coast estimates (+/-25 %); rights and clearance of the composite (outside this row); the maker's transcription of the derivation (its correlation and MAE figures were not re-derived; only the output bytes were checked).
